#!/usr/bin/env python3
"""legacy2mcp 渲染器：把类型化 JSON IR 渲染成自包含交互 HTML（仿 archify deliver）。

用法:
  python render_review.py --mode map          .legacy2mcp/module-map.json   --out .legacy2mcp/map.html    [--open]
  python render_review.py --mode capabilities .legacy2mcp/capabilities.json --out .legacy2mcp/review.html [--open]

产物是单文件 HTML（无外部依赖），可直接发给非技术同事在浏览器里打开评审。
"""
import argparse
import json
import os
import sys
import webbrowser

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "review-template.html")
PLACEHOLDER = "/*__L2M_DATA__*/{}"


def main():
    ap = argparse.ArgumentParser(description="legacy2mcp review HTML renderer")
    ap.add_argument("--mode", required=True, choices=["map", "capabilities"])
    ap.add_argument("ir_path")
    ap.add_argument("--out", required=True)
    ap.add_argument("--open", action="store_true", help="渲染后用默认浏览器打开")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    diags = []
    if not os.path.isfile(args.ir_path):
        diags.append({"code": "L2M-E401", "subject": args.ir_path,
                      "message": "IR 文件不存在", "supportedFixes": ["确认路径；先完成对应阶段"]})
    if not os.path.isfile(TEMPLATE):
        diags.append({"code": "L2M-E402", "subject": TEMPLATE,
                      "message": "模板文件缺失（skill 安装不完整）",
                      "supportedFixes": ["重新安装 legacy2mcp skill"]})
    if diags:
        print(json.dumps({"ok": False, "diagnostics": diags}, ensure_ascii=False, indent=2))
        sys.exit(2)

    try:
        with open(args.ir_path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(json.dumps({"ok": False, "diagnostics": [{"code": "L2M-E002", "subject": args.ir_path,
                          "message": f"JSON 解析失败: {e}",
                          "supportedFixes": ["修复语法错误后重试"]}]}, ensure_ascii=False, indent=2))
        sys.exit(2)

    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    if PLACEHOLDER not in tpl:
        print(json.dumps({"ok": False, "diagnostics": [{"code": "L2M-E403", "subject": TEMPLATE,
                          "message": "模板占位符缺失，模板被改动过",
                          "supportedFixes": ["恢复 assets/review-template.html"]}]}, ensure_ascii=False, indent=2))
        sys.exit(2)

    payload = {"mode": args.mode, "data": data,
               "projectName": (data.get("repo") or {}).get("name") or os.path.basename(os.path.abspath(os.getcwd()))}
    html = tpl.replace(PLACEHOLDER, json.dumps(payload, ensure_ascii=False))

    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    candidate = args.out + ".candidate"
    with open(candidate, "w", encoding="utf-8") as f:
        f.write(html)
    # 原子替换：只有完整写完的候选文件才替换目标（仿 archify last-good）
    # Windows 下目标文件可能被预览面板/浏览器占用，降级写入 .new 并给出诊断
    final_out = args.out
    lock_warn = None
    try:
        os.replace(candidate, args.out)
    except PermissionError:
        final_out = args.out + ".new"
        os.replace(candidate, final_out)
        lock_warn = {"code": "L2M-W401", "subject": args.out,
                     "message": "目标文件被占用（可能正在预览中打开），已写入 .new 文件",
                     "supportedFixes": ["关闭预览后重跑渲染；或直接使用 .new 文件"]}

    size_kb = os.path.getsize(final_out) // 1024
    result = {"ok": True, "out": os.path.abspath(final_out), "mode": args.mode, "sizeKB": size_kb,
              "items": len(data.get("modules") or data.get("capabilities") or [])}
    if lock_warn:
        result["diagnostics"] = [lock_warn]
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
          else f"[render_review] {args.mode} -> {args.out} ({size_kb} KB, {result['items']} items)")
    if args.open:
        webbrowser.open("file://" + os.path.abspath(args.out))


if __name__ == "__main__":
    main()
