#!/usr/bin/env python3
"""legacy2mcp IR 校验器：原子化校验 + 机器可读修复诊断（仿 archify validate --json）。

用法:
  python validate_ir.py module-map   .legacy2mcp/module-map.json   --json
  python validate_ir.py capabilities .legacy2mcp/capabilities.json --json
  python validate_ir.py plan         .legacy2mcp/retrofit-plan.json --json

退出码: 0=通过 1=有 error 2=文件/格式问题
输出: 单个 JSON 对象 {ok, errors, warnings, diagnostics[]}
"""
import argparse
import json
import os
import re
import sys

ID_RE = re.compile(r"^[a-z0-9-]+$")
LINES_RE = re.compile(r"^\d+-\d+$")
TOOL_RE = re.compile(r"^[a-z][a-z0-9_]*$")
EXPOSURES = {"mcp-stdio", "mcp-http", "rest-openapi", "in-process"}
INTEGRATIONS = {"in-process", "http", "cli", "db-readonly"}


def diag(code, subject, message, fixes):
    return {"code": code, "subject": subject, "message": message, "supportedFixes": fixes}


def req(d, key, subject, code, diags):
    if key not in d or d[key] in (None, ""):
        diags.append(diag(code, subject, f"缺少必填字段 '{key}'", [f"补上 {key} 字段"]))
        return False
    return True


def check_module_map(data):
    diags = []
    if not isinstance(data.get("modules"), list) or not data["modules"]:
        diags.append(diag("L2M-E101", "modules", "modules 必须是非空数组",
                          ["至少定义一个模块再渲染地图"]))
        return diags
    ids = set()
    for m in data["modules"]:
        subj = f"module[{m.get('id', '?')}]"
        for k in ("id", "name", "path", "responsibility", "selected"):
            req(m, k, subj, "L2M-E102", diags)
        mid = m.get("id", "")
        if mid and not ID_RE.match(mid):
            diags.append(diag("L2M-E103", subj, f"模块 id '{mid}' 只能是 小写字母/数字/连字符",
                              ["改成如 order-center 的形式"]))
        if mid in ids:
            diags.append(diag("L2M-E104", subj, f"模块 id 重复: {mid}", ["换成唯一 id"]))
        ids.add(mid)
        for ep in m.get("entryPoints", []):
            if ep.get("kind") not in ("http", "job", "cli", "message", "service"):
                diags.append(diag("L2M-E105", f"{subj}.entryPoints",
                                  f"未知入口类型: {ep.get('kind')}",
                                  ["kind 改为 http/job/cli/message/service 之一"]))
    for m in data["modules"]:
        for dep in m.get("dependsOn", []):
            if dep not in ids:
                diags.append(diag("L2M-W101", f"module[{m.get('id')}].dependsOn",
                                  f"依赖的模块 '{dep}' 未在 modules 中定义",
                                  ["在 modules 中补定义，或从 dependsOn 移除"]))
    return diags


def check_capabilities(data):
    diags = []
    caps = data.get("capabilities")
    if not isinstance(caps, list) or not caps:
        return [diag("L2M-E201", "capabilities", "capabilities 必须是非空数组", ["先完成至少一个模块的能力抽取"])]
    ids = set()
    for c in caps:
        cid = c.get("id", "?")
        subj = f"capability[{cid}]"
        for k in ("id", "module", "name", "description", "source", "inputs", "outputs",
                  "logic", "sideEffects", "suggestedExposure", "exposureRationale",
                  "integration", "risk", "confidence", "status"):
            req(c, k, subj, "L2M-E202", diags)
        if cid and not ID_RE.match(cid):
            diags.append(diag("L2M-E203", subj, f"能力 id '{cid}' 只能是 小写字母/数字/连字符",
                              ["改成如 query-order-detail 的形式"]))
        if cid in ids:
            diags.append(diag("L2M-E204", subj, f"能力 id 重复: {cid}", ["换成唯一 id"]))
        ids.add(cid)

        src = c.get("source") or {}
        if not src.get("file"):
            diags.append(diag("L2M-E205", f"{subj}.source", "缺少 source.file —— 每条能力必须有源码出处",
                              ["补上 file；确实找不到就把 confidence 改为 low 并写 notes"]))
        if not src.get("symbol"):
            diags.append(diag("L2M-E206", f"{subj}.source", "缺少 source.symbol（类/方法名）",
                              ["补上符号名，如 OrderService.query"]))
        lines = src.get("lines", "")
        if lines and not LINES_RE.match(lines):
            diags.append(diag("L2M-E207", f"{subj}.source", f"lines 格式应为 '88-140'，当前: {lines}",
                              ["改成 起始行-结束行"]))

        for io_key, required_fields in (("inputs", ("name", "type", "required", "meaning")),
                                        ("outputs", ("name", "type", "meaning"))):
            for i, item in enumerate(c.get(io_key) or []):
                for f in required_fields:
                    if f not in item:
                        diags.append(diag("L2M-E208", f"{subj}.{io_key}[{i}]",
                                          f"缺少字段 '{f}'", [f"补上 {f}"]))

        for i, lg in enumerate(c.get("logic") or []):
            if lg.get("kind") not in ("validation", "branch", "permission", "error", "note"):
                diags.append(diag("L2M-E209", f"{subj}.logic[{i}]",
                                  f"未知 logic kind: {lg.get('kind')}",
                                  ["改为 validation/branch/permission/error/note"]))
            if not lg.get("source"):
                diags.append(diag("L2M-W201", f"{subj}.logic[{i}]",
                                  "判断逻辑缺少 source 行号引用", ["补上 file:lines 引用"]))

        if c.get("suggestedExposure") and c["suggestedExposure"] not in EXPOSURES:
            diags.append(diag("L2M-E210", subj, f"非法 suggestedExposure: {c['suggestedExposure']}",
                              [f"改为 {'/'.join(sorted(EXPOSURES))} 之一"]))
        if c.get("integration") and c["integration"] not in INTEGRATIONS:
            diags.append(diag("L2M-E211", subj, f"非法 integration: {c['integration']}",
                              [f"改为 {'/'.join(sorted(INTEGRATIONS))} 之一"]))
        if c.get("integration") == "http":
            http = c.get("http") or {}
            if not (http.get("method") and http.get("path")):
                diags.append(diag("L2M-W204", subj,
                                  "integration=http 但缺少 http.method/path 明细，生成器只能产出 TODO 桩",
                                  ["从路由注解补 http: {method, path}，生成器即可产出具体 client"]))
        if c.get("risk") == "high-write" and not any(
                s.get("kind") in ("db-write", "file") for s in (c.get("sideEffects") or [])):
            diags.append(diag("L2M-W202", subj, "标了 high-write 但 sideEffects 没有 db-write/file 记录",
                              ["在 sideEffects 补充写操作明细，或下调 risk"]))
        if c.get("confidence") == "low" and not c.get("notes"):
            diags.append(diag("L2M-W203", subj, "confidence=low 但没有 notes 说明疑点",
                              ["在 notes 写清哪里没把握，Review 时向人求证"]))

        flow = c.get("flow")
        if flow:
            step_ids = {s.get("id") for s in flow.get("steps", [])}
            for e in flow.get("edges", []):
                for end in ("from", "to"):
                    if e.get(end) not in step_ids and not str(e.get(end, "")).startswith("END"):
                        diags.append(diag("L2M-E212", f"{subj}.flow",
                                          f"边引用了不存在的步骤: {e.get(end)}",
                                          ["修正边的 from/to 或补步骤定义"]))
    return diags


def check_plan(data):
    diags = []
    decisions = data.get("decisions")
    if not isinstance(decisions, list) or not decisions:
        return [diag("L2M-E301", "decisions", "decisions 必须是非空数组", ["在 Review 页导出前先批准至少一条能力"])]
    snap = (data.get("capabilitiesSnapshot") or {}).get("capabilities") or []
    known = {c.get("id") for c in snap}
    approved = 0
    for d in decisions:
        subj = f"decision[{d.get('capabilityId', '?')}]"
        for k in ("capabilityId", "decision"):
            req(d, k, subj, "L2M-E302", diags)
        if known and d.get("capabilityId") not in known:
            diags.append(diag("L2M-E303", subj,
                              f"capabilityId '{d.get('capabilityId')}' 不在 capabilitiesSnapshot 中",
                              ["核对 id；或重新从 review.html 导出计划"]))
        if d.get("decision") == "approved":
            approved += 1
            if not d.get("exposure"):
                diags.append(diag("L2M-E304", subj, "approved 的能力必须指定 exposure",
                                  ["在 Review 页选择暴露方式后重新导出"]))
            elif d["exposure"] not in EXPOSURES:
                diags.append(diag("L2M-E305", subj, f"非法 exposure: {d['exposure']}",
                                  [f"改为 {'/'.join(sorted(EXPOSURES))} 之一"]))
            tn = d.get("toolName")
            if tn and not TOOL_RE.match(tn):
                diags.append(diag("L2M-E306", subj, f"toolName '{tn}' 必须是小写蛇形",
                                  ["改成如 query_order_detail 的形式"]))
    if approved == 0:
        diags.append(diag("L2M-E307", "decisions", "没有任何 approved 能力，无法进入生成阶段",
                          ["至少在 Review 页批准一条能力"]))
    return diags


CHECKERS = {"module-map": check_module_map, "capabilities": check_capabilities, "plan": check_plan}


def main():
    ap = argparse.ArgumentParser(description="legacy2mcp IR validator")
    ap.add_argument("kind", choices=list(CHECKERS))
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.isfile(args.path):
        out = {"ok": False, "diagnostics": [diag("L2M-E001", args.path, "文件不存在",
               ["确认路径；若是首次运行请先完成对应阶段"])]}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(2)
    try:
        with open(args.path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        out = {"ok": False, "diagnostics": [diag("L2M-E002", args.path,
               f"JSON 解析失败: {e}", ["修复语法错误；常见是多余逗号或未闭合括号"])]}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(2)

    diags = CHECKERS[args.kind](data)
    errors = [d for d in diags if d["code"].startswith("L2M-E")]
    warnings = [d for d in diags if d["code"].startswith("L2M-W")]
    out = {"ok": not errors, "kind": args.kind, "path": args.path,
           "errorCount": len(errors), "warningCount": len(warnings), "diagnostics": diags}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if not args.json:
        for d in diags:
            level = "ERROR" if d["code"].startswith("L2M-E") else "WARN "
            print(f"[{level}] {d['code']} {d['subject']}: {d['message']}", file=sys.stderr)
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
