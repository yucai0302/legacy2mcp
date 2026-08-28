#!/usr/bin/env python3
"""legacy2mcp P0 勘察：零依赖仓库扫描器。

输出 repo-profile.json：语言分布 / 框架与构建系统 / 入口点候选 / 规模 / 建议策略。
用法: python repo_scan.py <repo_root> --out .legacy2mcp/repo-profile.json [--json]
"""
import argparse
import datetime
import json
import os
import re
import sys

IGNORE_DIRS = {
    ".git", ".svn", ".idea", ".vscode", "node_modules", "vendor", "dist", "build",
    "target", "out", "bin", "obj", "__pycache__", ".venv", "venv", ".tox", "coverage",
    ".next", ".nuxt", "tmp", "temp", "logs", ".gradle", ".mvn",
}
LANG_BY_EXT = {
    ".java": "Java", ".kt": "Kotlin", ".scala": "Scala",
    ".py": "Python", ".go": "Go", ".rs": "Rust",
    ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".vue": "Vue", ".php": "PHP", ".rb": "Ruby", ".cs": "C#", ".cpp": "C++", ".c": "C",
    ".sql": "SQL", ".xml": "XML", ".yml": "YAML", ".yaml": "YAML", ".json": "JSON",
    ".html": "HTML", ".css": "CSS", ".md": "Markdown", ".sh": "Shell",
}
CODE_EXTS = {e for e, l in LANG_BY_EXT.items() if l not in {"XML", "YAML", "JSON", "HTML", "CSS", "Markdown"}}

MANIFESTS = {
    "pom.xml": ("Maven", ["Spring"], "java"),
    "build.gradle": ("Gradle", ["Spring"], "java"),
    "build.gradle.kts": ("Gradle(KTS)", ["Spring"], "java"),
    "package.json": ("npm", ["Node"], "js"),
    "requirements.txt": ("pip", ["Python"], "py"),
    "pyproject.toml": ("pyproject", ["Python"], "py"),
    "go.mod": ("Go Modules", ["Go"], "go"),
    "Cargo.toml": ("Cargo", ["Rust"], "rust"),
    "composer.json": ("Composer", ["PHP"], "php"),
    "Gemfile": ("Bundler", ["Ruby"], "ruby"),
}
FRAMEWORK_HINTS = {
    "spring-boot": "Spring Boot", "spring-core": "Spring", "django": "Django",
    "flask": "Flask", "fastapi": "FastAPI", "express": "Express", "nestjs": "NestJS",
    "gin-gonic": "Gin", "go-kratos": "Kratos", "rails": "Rails", "laravel": "Laravel",
    "mybatis": "MyBatis", "hibernate": "Hibernate", "react": "React", "vue": "Vue",
}

# (kind, compiled regex, label template)
ENTRY_PATTERNS = [
    ("http", re.compile(r'@(RestController|Controller|RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping)\b'), "Java Web 端点"),
    ("http", re.compile(r'@(app|bp|router)\.(route|get|post|put|delete)\b'), "Python Web 路由"),
    ("http", re.compile(r'\b(router|app)\.(get|post|put|delete|patch)\s*\('), "Express/Koa 路由"),
    ("http", re.compile(r'\b(Handle|GET|POST|PUT|DELETE)\s*\(\s*"/'), "Go HTTP 路由"),
    ("job", re.compile(r'@Scheduled\b|@XxlJob\b|@JobHandler\b'), "定时任务"),
    ("job", re.compile(r'\bcelery\.(app\.)?task\b|@shared_task\b'), "Celery 任务"),
    ("message", re.compile(r'@(KafkaListener|RabbitListener|JmsListener|RocketMQMessageListener)\b'), "消息消费者"),
    ("message", re.compile(r'\bchan(main|nel)|@receiver\b'), "消息/信号处理"),
    ("cli", re.compile(r'if\s+__name__\s*==\s*[\'"]__main__[\'"]'), "Python CLI 入口"),
    ("cli", re.compile(r'public\s+static\s+void\s+main\s*\('), "Java main 入口"),
]
MAX_SCAN_FILE_BYTES = 512 * 1024
MAX_ENTRY_POINTS = 500


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".git")]
        for fn in filenames:
            yield os.path.join(dirpath, fn)


def read_head(path, limit=MAX_SCAN_FILE_BYTES):
    try:
        with open(path, "rb") as f:
            data = f.read(limit)
        return data.decode("utf-8", errors="ignore")
    except OSError:
        return ""


def detect_manifests(root):
    build_systems, frameworks = [], set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        depth = os.path.relpath(dirpath, root).count(os.sep)
        if depth > 2:
            dirnames[:] = []
            continue
        for fn in filenames:
            if fn in MANIFESTS:
                bs, hints, _ = MANIFESTS[fn]
                if bs not in build_systems:
                    build_systems.append(bs)
                frameworks.update(hints)
                text = read_head(os.path.join(dirpath, fn), 256 * 1024).lower()
                for key, name in FRAMEWORK_HINTS.items():
                    if key in text:
                        frameworks.add(name)
            if fn.endswith(".csproj") and ".NET" not in build_systems:
                build_systems.append(".NET")
    return build_systems, sorted(frameworks)


def scan(root):
    root = os.path.abspath(root)
    languages = {}
    entry_points = []
    top_dirs = {}
    total_files = 0
    total_loc = 0

    for path in iter_files(root):
        rel = os.path.relpath(path, root)
        ext = os.path.splitext(path)[1].lower()
        lang = LANG_BY_EXT.get(ext)
        if not lang:
            continue
        total_files += 1
        languages[lang] = languages.get(lang, 0) + 1

        top = rel.split(os.sep)[0] if os.sep in rel else "(root)"
        td = top_dirs.setdefault(top, {"path": top, "files": 0, "loc": 0})
        td["files"] += 1

        if ext in CODE_EXTS:
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            text = read_head(path)
            loc = text.count("\n") + (1 if size < MAX_SCAN_FILE_BYTES else 0)
            total_loc += loc
            td["loc"] += loc
            if len(entry_points) < MAX_ENTRY_POINTS:
                for kind, pat, label in ENTRY_PATTERNS:
                    m = pat.search(text)
                    if m:
                        line_no = text[: m.start()].count("\n") + 1
                        entry_points.append({"kind": kind, "file": rel.replace(os.sep, "/"),
                                             "line": line_no, "label": label})
                        break

    build_systems, frameworks = detect_manifests(root)
    strategy = "module-first" if (total_files > 2000 or total_loc > 300000) else "standard"
    return {
        "root": root,
        "generatedAt": datetime.datetime.now().isoformat(timespec="seconds"),
        "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1])),
        "frameworks": frameworks,
        "buildSystems": build_systems,
        "entryPoints": entry_points,
        "topDirs": sorted(top_dirs.values(), key=lambda d: -d["loc"]),
        "scale": {"files": total_files, "loc": total_loc},
        "strategy": strategy,
    }


def main():
    ap = argparse.ArgumentParser(description="legacy2mcp repo scanner")
    ap.add_argument("repo_root")
    ap.add_argument("--out", help="输出 JSON 路径（缺省打印到 stdout）")
    ap.add_argument("--json", action="store_true", help="stdout 输出摘要 JSON（供 agent 消费）")
    args = ap.parse_args()

    if not os.path.isdir(args.repo_root):
        print(json.dumps({"ok": False, "diagnostics": [{"code": "L2M-E001",
              "message": f"repo_root 不存在: {args.repo_root}"}]}, ensure_ascii=False))
        sys.exit(2)

    profile = scan(args.repo_root)

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=2)

    if args.json or not args.out:
        summary = {"ok": True, "out": args.out or None, "strategy": profile["strategy"],
                   "scale": profile["scale"], "languages": profile["languages"],
                   "frameworks": profile["frameworks"], "buildSystems": profile["buildSystems"],
                   "entryPointCount": len(profile["entryPoints"])}
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"[repo_scan] {profile['scale']['files']} files / ~{profile['scale']['loc']} LOC, "
              f"strategy={profile['strategy']}, entryPoints={len(profile['entryPoints'])} -> {args.out}")


if __name__ == "__main__":
    main()
