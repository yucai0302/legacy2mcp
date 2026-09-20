#!/usr/bin/env python3
"""jev-gate — 任务卡 DoR 预评分工具（TypeSafe Jev，零依赖，Python 3.8+）。

白天 spec-grill 阶段对任务卡做六维校准预评分 + 总闸判断，辅助 grill 深挖；
预评分不替代人类签字（night-shift/CONTRACT.md）。

用法:
  python jev_gate.py score <card.md> [--out report.json] [--model jev-latest] [--min-confidence 0.6]
  python jev_gate.py replay <dir> [--out report.md] [--label done] [--min-confidence 0.6]
  python jev_gate.py selftest

退出码: 0 成功 | 1 自测失败 | 2 命中密钥特征，拒绝发送 | 3 缺 TYPESAFE_API_KEY | 4 网络/API 错误

边界（night-shift/GUARDRAILS.md 第五节）:
  state 仅含任务卡文本；发送前做密钥特征扫描，命中即拒发；
  网络失败静默降级退出，不重试烧预算；密钥只从环境变量读。
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

API_URL = "https://api.typesafe.ai/v1/systemone"
DEFAULT_MODEL = "jev-latest"
DEFAULT_MIN_CONFIDENCE = 0.6
REQUEST_TIMEOUT = 60

# 六维 DoR 维度：(键, 满分, 等级描述列表，低→高)。相邻等级步长统一为 5 分。
DOR_DIMENSIONS = [
    ("goal_clarity", 20, [
        "目标缺失或自相矛盾，无法判断要做到什么程度",
        "目标含糊，存在明显歧义或多种理解",
        "目标基本清楚，但留有需要执行者猜测的细节",
        "目标清晰，仅有无关紧要的模糊点",
        "目标清晰无歧义，范围与程度完全明确",
    ]),
    ("acceptance_machine_verifiable", 25, [
        "验收标准完全无法机器校验，全靠人工主观判断",
        "多数验收项靠人工主观判断",
        "约一半验收项可机器校验",
        "大部分验收项可机器校验，个别需要人工判断",
        "全部或接近全部可机器校验，个别表述含糊",
        "每一条验收标准都是明确命令或指标，可直接判定通过与否",
    ]),
    ("conflict_scope", 15, [
        "未声明 conflict_scope",
        "scope 过大（等于放行全仓库）或与目标明显不符",
        "scope 基本明确，但可能漏声明关键文件",
        "scope 明确且合理，与改动目标匹配",
    ]),
    ("context_sufficiency", 15, [
        "没有上下文包，夜间执行者需自行摸索",
        "上下文包缺失关键代码入口或文档",
        "有主要代码入口，但缺少方案结论或相关约定",
        "代码入口、文档约定、方案结论齐全，可直接开工",
    ]),
    ("failure_handling", 10, [
        "没有失败处置指令",
        "处置指令笼统（例如只说「出问题就停」），未区分失败分支",
        "各失败分支处置明确，含兜底动作与上报路径",
    ]),
    ("night_suitability", 15, [
        "任务有对外副作用或必须人类在线，不可入夜",
        "存在未受约束的外部副作用风险",
        "基本可无人值守，个别步骤需要人工确认",
        "完全可无人值守，无对外副作用，验收可自动判定",
    ]),
]

# 发送前密钥特征扫描：(名称, 正则)。命中即拒绝发送。
SECRET_PATTERNS = [
    ("typesafe_key_assignment", re.compile(r"TYPESAFE_API_KEY\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{8,}")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("generic_secret_assignment", re.compile(
        r"(?i)\b(api[_\-]?key|secret|token|password|passwd)\b\s*[=:]\s*['\"]?[A-Za-z0-9_\-!@#$%^&*.+]{16,}")),
]


def scan_secrets(text):
    """返回命中的密钥特征名列表。"""
    return [name for name, pattern in SECRET_PATTERNS if pattern.search(text)]


def parse_card(path):
    """解析任务卡：frontmatter 元数据 + 去掉 DoR 自评段后的正文。

    去掉 DoR 段是为了避免卡内自评分锚定模型判断。
    """
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    meta = {}
    body = text
    if text.startswith("---"):
        parts = text.split("\n---", 2)
        if len(parts) >= 2:
            for line in parts[0].split("\n")[1:]:
                line = line.rstrip()
                if not line or line.startswith("#"):
                    continue
                if line.lstrip().startswith("- ") and meta:
                    last_key = list(meta)[-1]
                    if not isinstance(meta[last_key], list):
                        meta[last_key] = [meta[last_key]]
                    meta[last_key].append(line.lstrip()[2:].strip().strip('"'))
                elif ":" in line:
                    key, _, value = line.partition(":")
                    value = re.sub(r"\s+#.*$", "", value).strip().strip('"')
                    meta[key.strip()] = value if value else []
            body = "\n---".join(parts[1:]).lstrip("-\n") if len(parts) > 2 else parts[1].lstrip("-\n")
    # 去掉 DoR 自评段及之后内容
    dor_idx = body.find("## DoR 评分")
    if dor_idx != -1:
        body = body[:dor_idx].rstrip()
    return {"meta": meta, "body": body, "raw": text}


def build_state(card):
    return {
        "task_card": {
            "id": card["meta"].get("id", ""),
            "title": card["meta"].get("title", ""),
            "frontmatter": card["meta"],
            "content": card["body"],
        }
    }


def build_questions():
    questions = {}
    for key, _max_points, levels in DOR_DIMENSIONS:
        questions[key] = {
            "type": "score",
            "instructions": (
                "按给定等级为这张夜间任务卡打分。state 的 `task_card.content` 是任务卡全文，"
                "`task_card.frontmatter` 是结构化元数据。等级从低到高描述了该维度的具体情形，"
                "选择最贴合实际情况的等级。"
            ),
            "criteria": levels,
        }
    questions["overall_gate"] = {
        "type": "noul",
        "instructions": (
            "state 是一张要夜间无人值守执行的任务卡。判断：该卡是否存在会导致夜间执行失败的"
            "重大缺陷（需求模糊、验收标准不可机器校验、scope 失控、上下文缺失、预算不合理等）？"
            "返回「存在重大缺陷」的概率。"
        ),
    }
    return questions


def _load_api_key():
    """密钥只经环境变量提供：直接值，或 TYPESAFE_API_KEY_FILE 指向的本地密钥文件。"""
    key = os.environ.get("TYPESAFE_API_KEY", "")
    if key:
        return key
    key_file = os.environ.get("TYPESAFE_API_KEY_FILE", "")
    if key_file and os.path.isfile(key_file):
        with open(key_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""


def call_jev(state, questions, model):
    """调用 System One 端点，返回完整响应 dict。网络/HTTP 错误抛 JevError。"""
    api_key = _load_api_key()
    if not api_key:
        raise MissingKeyError()
    payload = json.dumps({"state": state, "model": model, "questions": questions}).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=payload, method="POST",
        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise JevError("HTTP %s: %s" % (e.code, e.read().decode("utf-8", "replace")[:300]))
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise JevError(str(e))


def raw_to_points(raw, levels_count, max_points):
    """Jev Score 返回等级位置（0 ~ levels-1 的加权位置），换算为该维分值。"""
    if raw is None:
        return None
    step = max_points / (levels_count - 1)
    return round(max(0.0, min(float(raw), levels_count - 1)) * step, 1)


def score_card(path, model=DEFAULT_MODEL, min_confidence=DEFAULT_MIN_CONFIDENCE):
    """对单张任务卡评分，返回结果 dict。密钥命中抛 SecretError。"""
    card = parse_card(path)
    hits = scan_secrets(card["raw"])
    if hits:
        raise SecretError(hits)
    state = build_state(card)
    resp = call_jev(state, build_questions(), model)
    answers = resp.get("answers", {})
    dims = {}
    total = 0.0
    for key, max_points, levels in DOR_DIMENSIONS:
        ans = answers.get(key, {})
        raw = ans.get("score")
        points = raw_to_points(raw, len(levels), max_points)
        confidence = ans.get("confidence")
        if points is not None:
            total += points
        dims[key] = {
            "max_points": max_points,
            "raw": raw,
            "points": points,
            "confidence": confidence,
            "probabilities": ans.get("probabilities", {}),
            "low_confidence": bool(confidence is not None and confidence < min_confidence),
        }
    gate = answers.get("overall_gate", {})
    meta = card["meta"]
    return {
        "card": os.path.basename(path),
        "id": meta.get("id", ""),
        "title": meta.get("title", ""),
        "status": meta.get("status", ""),
        "model": resp.get("model", model),
        "usage": resp.get("usage", {}),
        "total": round(total, 1),
        "suggestion": ("建议准入，签字人重点复核低置信度维度" if total >= 80 else "建议 grill 补强后再准入"),
        "dimensions": dims,
        "low_confidence_dims": [k for k, v in dims.items() if v["low_confidence"]],
        "overall_gate_noul": gate.get("noul"),
    }


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def render_replay_md(results, label, min_confidence):
    lines = [
        "# Jev DoR 预评分回放报告",
        "",
        "- 语料目录内任务卡数：%d" % len(results),
        "- 对照标签（实际结果）：%s" % label,
        "- 低置信度阈值：%.2f" % min_confidence,
        "",
        "| 卡 | 标题 | Jev 总分 | 总闸 noul | 低置信度维度 | 实际结果 | 建议 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        gate = ("%.3f" % r["overall_gate_noul"]) if r["overall_gate_noul"] is not None else "-"
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"] or r["card"], (r["title"] or "")[:40], r["total"], gate,
            ", ".join(r["low_confidence_dims"]) or "-", r["status"] or label, r["suggestion"]))
    totals = [r["total"] for r in results if r["total"] is not None]
    lines += ["", "## 汇总"]
    if totals:
        lines += [
            "- 平均总分：%.1f / 100" % (sum(totals) / len(totals)),
            "- 低于 80 分：%d 张" % sum(1 for t in totals if t < 80),
            "- 低置信度维度出现次数：%s" % json.dumps(
                {k: sum(1 for r in results if k in r["low_confidence_dims"])
                 for k in [d[0] for d in DOR_DIMENSIONS]}, ensure_ascii=False),
        ]
    else:
        lines.append("- 无有效评分结果")
    lines += ["", "> 预评分仅供 grill 参考，不替代人类签字（CONTRACT.md）。"]
    return "\n".join(lines) + "\n"


def find_cards(root):
    cards = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in sorted(filenames):
            if not fn.endswith(".md") or fn == "README.md":
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    head = f.read(4000)
            except OSError:
                continue
            if head.startswith("---") and re.search(r"^id:\s*\S+", head, re.M):
                cards.append(path)
    return sorted(cards)


class JevError(Exception):
    pass


class MissingKeyError(JevError):
    pass


class SecretError(JevError):
    def __init__(self, hits):
        super().__init__("secret scan hits: " + ", ".join(hits))
        self.hits = hits


def cmd_score(args):
    try:
        result = score_card(args.card, args.model, args.min_confidence)
    except SecretError as e:
        print("拒绝发送：任务卡命中密钥特征（%s）" % ", ".join(e.hits), file=sys.stderr)
        return 2
    except MissingKeyError:
        print("缺少 TYPESAFE_API_KEY 环境变量；请先设置后重试", file=sys.stderr)
        return 3
    except JevError as e:
        print("Jev 调用失败（静默降级，不重试）：%s" % e, file=sys.stderr)
        return 4
    if args.out:
        write_json(args.out, result)
        print("已写出 %s" % args.out)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_replay(args):
    cards = find_cards(args.dir)
    results, failures = [], []
    for path in cards:
        try:
            results.append(score_card(path, args.model, args.min_confidence))
        except SecretError as e:
            failures.append({"card": path, "error": "secret:" + ",".join(e.hits)})
        except MissingKeyError:
            print("缺少 TYPESAFE_API_KEY 环境变量；请先设置后重试", file=sys.stderr)
            return 3
        except JevError as e:
            failures.append({"card": path, "error": str(e)[:200]})
    if args.out:
        base, _ext = os.path.splitext(args.out)
        write_json(base + ".json", {"results": results, "failures": failures,
                                    "label": args.label, "min_confidence": args.min_confidence})
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(render_replay_md(results, args.label, args.min_confidence))
            if failures:
                f.write("\n## 失败/跳过\n\n")
                for fail in failures:
                    f.write("- %s：%s\n" % (fail["card"], fail["error"]))
        print("已写出 %s（%d 张成功，%d 张失败）" % (args.out, len(results), len(failures)))
    else:
        print(json.dumps({"results": results, "failures": failures}, ensure_ascii=False, indent=2))
    return 0


def cmd_selftest(_args):
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    clean_card = "---\nid: T-1\ntitle: 干净卡\nstatus: draft\n---\n\n## 背景\n普通文本，无密钥。\n"
    dirty_cards = {
        "typesafe_key_assignment": "---\nid: T-2\n---\nTYPESAFE_API_KEY=sk1234567890abcdef\n",
        "private_key_block": "---\nid: T-3\n---\n-----BEGIN RSA PRIVATE KEY-----\n",
        # AWS/Slack 样本用运行时拼接构造，避免源码中出现完整密钥形态字面量（公开仓库不触发推送保护）
        "aws_access_key": "---\nid: T-4\n---\naws key AKIA" + "Z" * 16 + " here\n",
        "github_pat": "---\nid: T-5\n---\ntoken ghp_" + "a" * 36 + "\n",
        "slack_token": "---\nid: T-6\n---\nxox" + "b-123456789012-abcdefghijklmn\n",
        "generic_secret_assignment": "---\nid: T-7\n---\npassword = 'P@ssw0rd_1234567890'\n",
    }
    hits = scan_secrets(clean_card)
    check("clean_card_no_hit", hits == [])
    for expected, content in dirty_cards.items():
        check("hit_" + expected, expected in scan_secrets(content))

    mapped = raw_to_points(3.2, 5, 20)
    check("points_mapping_3.2_of_5lv20pt_eq_16", abs(mapped - 16.0) < 1e-9)
    check("points_clamp_high", raw_to_points(9.9, 3, 10) == 10.0)

    import tempfile
    tmp = tempfile.mktemp(suffix=".md")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("---\nid: TASK-X-01\ntitle: 解析测试\nstatus: draft\n---\n\n## 目标\n做某事。\n\n"
                "## DoR 评分\n\n| 维度 | 分值 |\n|---|---|\n| 目标清晰 | 20 |")
    card = parse_card(tmp)
    os.unlink(tmp)
    check("parse_frontmatter_id", card["meta"].get("id") == "TASK-X-01")
    check("parse_dor_stripped", "DoR 评分" not in card["body"] and "做某事" in card["body"])

    tmp2 = tempfile.mktemp(suffix=".md")
    with open(tmp2, "w", encoding="utf-8") as f:
        f.write("---\nid: TASK-X-02\ntitle: 列表测试\nconflict_scope:\n  - \"a/**\"\n  - \"b/**\"\n---\n\n## 背景\nx\n")
    meta2 = parse_card(tmp2)["meta"]
    os.unlink(tmp2)
    check("parse_scope_list", meta2.get("conflict_scope") == ["a/**", "b/**"])

    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + " " + name)
    if failed:
        print("selftest FAILED: %d/%d" % (len(failed), len(checks)), file=sys.stderr)
        return 1
    print("selftest OK: %d checks" % len(checks))
    return 0


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    parser = argparse.ArgumentParser(description="任务卡 DoR 预评分（TypeSafe Jev）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_score = sub.add_parser("score", help="对单张任务卡评分")
    p_score.add_argument("card")
    p_score.add_argument("--out")
    p_score.add_argument("--model", default=DEFAULT_MODEL)
    p_score.add_argument("--min-confidence", type=float, default=DEFAULT_MIN_CONFIDENCE)
    p_score.set_defaults(func=cmd_score)

    p_replay = sub.add_parser("replay", help="批量回放目录下全部任务卡")
    p_replay.add_argument("dir")
    p_replay.add_argument("--out")
    p_replay.add_argument("--label", default="done")
    p_replay.add_argument("--model", default=DEFAULT_MODEL)
    p_replay.add_argument("--min-confidence", type=float, default=DEFAULT_MIN_CONFIDENCE)
    p_replay.set_defaults(func=cmd_replay)

    p_selftest = sub.add_parser("selftest", help="内置自测（不联网）")
    p_selftest.set_defaults(func=cmd_selftest)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
