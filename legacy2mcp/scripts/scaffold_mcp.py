#!/usr/bin/env python3
"""legacy2mcp 生成器：把人工批准的 retrofit-plan.json 变成 MCP 适配层项目。

用法:
  python scaffold_mcp.py .legacy2mcp/retrofit-plan.json --lang python     --out mcp-adapter/
  python scaffold_mcp.py .legacy2mcp/retrofit-plan.json --lang typescript --out mcp-adapter/

原则：不改遗留系统一行代码；连接信息一律 TODO(<capability-id>) 占位，禁止编造。
"""
import argparse
import json
import os
import re
import sys

PY_TYPES = {"string": "str", "number": "float", "integer": "int", "boolean": "bool",
            "array": "list", "object": "dict"}
TS_TYPES = {"string": "string", "number": "number", "integer": "number", "boolean": "boolean",
            "array": "unknown[]", "object": "Record<string, unknown>"}


def snake(s):
    s = re.sub(r"[^a-zA-Z0-9]+", "_", s).strip("_").lower()
    return re.sub(r"_+", "_", s) or "tool"


def fail(code, subject, message, fixes):
    print(json.dumps({"ok": False, "diagnostics": [
        {"code": code, "subject": subject, "message": message, "supportedFixes": fixes}]},
        ensure_ascii=False, indent=2))
    sys.exit(2)


def py_docstring(cap):
    lines = [f'{cap["description"]}', "",
             f'源码出处: {cap["source"]["file"]}:{cap["source"].get("lines", "")} · {cap["source"]["symbol"]}']
    if cap.get("logic"):
        lines.append("判断逻辑:")
        for lg in cap["logic"][:6]:
            lines.append(f'  - [{lg["kind"]}] {lg["text"]} ({lg.get("source", "")})')
    if cap.get("sideEffects"):
        se = ", ".join(f'{s["kind"]}: {s["text"]}' for s in cap["sideEffects"])
        lines.append(f"副作用: {se}")
    return "\n".join(lines)


def py_tool_fn(cap, tool_name):
    args = []
    for i in cap.get("inputs", []):
        t = PY_TYPES.get(i["type"], "str")
        args.append(f'{snake(i["name"])}: {t}' if i.get("required") else f'{snake(i["name"])}: {t} | None = None')
    sig = ", ".join(args)
    call_args = ", ".join(f'{snake(i["name"])}={snake(i["name"])}' for i in cap.get("inputs", []))
    ro = "True" if cap.get("risk") == "read-only" else "False"
    destr = "True" if cap.get("risk") == "high-write" else "False"
    doc = py_docstring(cap).replace('"""', '\\"\\"\\"')
    return (
        f'@mcp.tool(annotations={{"readOnlyHint": {ro}, "destructiveHint": {destr}}})\n'
        f'def {tool_name}({sig}) -> dict:\n'
        f'    """{doc}"""\n'
        f'    return {snake(cap["module"])}_adapter.{tool_name}({call_args})\n\n\n'
    )


def py_adapter_fn(cap, tool_name):
    args = ", ".join(snake(i["name"]) for i in cap.get("inputs", []))
    integ = cap["integration"]
    cid = cap["id"]
    if integ == "http":
        http = cap.get("http") or {}
        method = (http.get("method") or "").upper()
        path = http.get("path") or ""
        if method and path:
            # IR 带了 HTTP 明细：生成具体 client，只剩地址/鉴权两个 TODO
            path_params = re.findall(r"\{(\w+)\}", path)
            rest_args = [snake(i["name"]) for i in cap.get("inputs", []) if snake(i["name"]) not in path_params]
            url_expr = f'BASE_URL + f"{path}"' if path_params else f'BASE_URL + "{path}"'
            lines = [f"    url = {url_expr}"]
            if method in ("GET", "DELETE"):
                if rest_args:
                    d = "{" + ", ".join(f'"{a}": {a}' for a in rest_args) + "}"
                    lines.append(f"    params = {{k: v for k, v in {d}.items() if v is not None}}")
                    lines.append("    if params:")
                    lines.append('        url += "?" + urllib.parse.urlencode(params)')
                lines.append(f'    req = urllib.request.Request(url, method="{method}", headers=_auth_headers())')
            else:
                d = "{" + ", ".join(f'"{a}": {a}' for a in rest_args) + "}"
                lines.append(f"    payload = {{k: v for k, v in {d}.items() if v is not None}}")
                lines.append(f'    req = urllib.request.Request(url, method="{method}",')
                lines.append("                                 data=json.dumps(payload).encode(), headers=_auth_headers())")
            lines.append("    with urllib.request.urlopen(req, timeout=30) as resp:")
            lines.append("        return json.loads(resp.read().decode())")
            body = "\n".join(lines) + "\n"
        else:
            body = (f'    # TODO({cid}): 填遗留系统内部接口地址与鉴权方式\n'
                    f'    url = BASE_URL + "/TODO-{cid}"\n'
                    f'    payload = {{k: v for k, v in locals().items() if v is not None}}\n'
                    f'    req = urllib.request.Request(url, data=json.dumps(payload).encode(),\n'
                    f'                                 headers={{"Content-Type": "application/json"}})\n'
                    f'    with urllib.request.urlopen(req, timeout=30) as resp:\n'
                    f'        return json.loads(resp.read().decode())\n')
    elif integ == "cli":
        body = (f'    # TODO({cid}): 填遗留系统 CLI 的真实路径与参数格式\n'
                f'    cmd = ["TODO-{cid}", "--json"]\n'
                f'    out = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)\n'
                f'    return {{"raw": out.stdout}}\n')
    elif integ == "db-readonly":
        body = (f'    # TODO({cid}): 配置只读账号连接串（禁止写操作！）\n'
                f'    sql = "SELECT /* TODO({cid}) 补查询字段 */ FROM TODO_TABLE WHERE ..."\n'
                f'    raise NotImplementedError("配置 db-readonly 连接后实现: {cid}")\n')
    else:  # in-process
        body = (f'    # TODO({cid}): 与遗留系统同运行时，直接 import 并调用:\n'
                f'    #   from legacy_pkg.{snake(cap["module"])} import {cap["source"]["symbol"].split(".")[0]}\n'
                f'    #   return {cap["source"]["symbol"]}({args})\n'
                f'    raise NotImplementedError("接入 in-process 调用: {cid}")\n')
    return f'def {tool_name}({args}) -> dict:\n    """{cap["name"]} —— {cap["source"]["file"]}:{cap["source"].get("lines", "")}"""\n{body}\n\n'


def gen_python(plan, caps, outdir):
    os.makedirs(os.path.join(outdir, "adapters"), exist_ok=True)
    mods = {}
    for cap, dn in caps:
        mods.setdefault(cap["module"], []).append((cap, dn))

    server = ['"""MCP 适配层 Server —— 由 legacy2mcp 生成。',
              '',
              'stdio:   python server.py',
              'HTTP:    python server.py --http --port 8000',
              '自检:    python server.py --selftest',
              '"""',
              'import sys',
              'from mcp.server.fastmcp import FastMCP',
              '']
    for m in mods:
        server.append(f'from adapters import {snake(m)}_adapter')
    server += ['', f'mcp = FastMCP("{plan["project"]["name"]}-adapter")', '', '']
    for cap, dn in caps:
        server.append(py_tool_fn(cap, dn["toolName"]))
    server += ['if __name__ == "__main__":',
               '    if "--selftest" in sys.argv:',
               '        from selftest import run',
               '        run(mcp)',
               '    elif "--http" in sys.argv:',
               '        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000',
               '        mcp.run(transport="streamable-http", port=port)',
               '    else:',
               '        mcp.run()  # stdio', '']
    with open(os.path.join(outdir, "server.py"), "w", encoding="utf-8") as f:
        f.write("\n".join(server))

    with open(os.path.join(outdir, "adapters", "__init__.py"), "w", encoding="utf-8") as f:
        f.write("")
    for m, items in mods.items():
        env_prefix = re.sub(r"[^A-Z0-9]+", "_", plan["project"]["name"].upper()).strip("_") or "LEGACY"
        code = ['"""适配层：把 tool 调用翻译成对遗留系统的真实调用。',
                '',
                '只剩两个连接信息要填（环境变量或改下面的默认值）：',
                f'  {env_prefix}_BASE_URL —— 遗留系统地址',
                f'  {env_prefix}_TOKEN    —— 访问令牌（先调系统登录接口获取）',
                '"""',
                'import json',
                'import os',
                'import subprocess',
                'import urllib.parse',
                'import urllib.request',
                '',
                f'BASE_URL = os.environ.get("{env_prefix}_BASE_URL", "http://localhost:8000")  # TODO: 确认遗留系统地址',
                f'TOKEN = os.environ.get("{env_prefix}_TOKEN", "")  # TODO: 调登录接口获取（如 POST /api/auth/login）',
                '',
                '',
                'def _auth_headers():',
                '    h = {"Content-Type": "application/json"}',
                '    if TOKEN:',
                '        h["Authorization"] = f"Bearer {TOKEN}"',
                '    return h',
                '', '']
        for cap, dn in items:
            code.append(py_adapter_fn(cap, dn["toolName"]))
        with open(os.path.join(outdir, "adapters", f"{snake(m)}_adapter.py"), "w", encoding="utf-8") as f:
            f.write("\n".join(code))

    with open(os.path.join(outdir, "requirements.txt"), "w", encoding="utf-8") as f:
        f.write('mcp[cli]>=1.2.0,<2  # FastMCP API；mcp 2.x 已改名为 MCPServer，暂不兼容\n')

    todos = [f'- [ ] `TODO({cap["id"]})` —— {cap["name"]}（{cap["integration"]}）: {cap["source"]["file"]}:{cap["source"].get("lines", "")}'
             for cap, _ in caps]
    readme = f"""# {plan["project"]["name"]} MCP 适配层

由 legacy2mcp 生成。为遗留系统对外提供 {len(caps)} 个 AI 可调用工具。

## 运行

```bash
pip install -r requirements.txt
python server.py              # stdio（本机试点）
python server.py --http --port 8000   # HTTP（团队共享）
python server.py --selftest   # 自检
```

挂载到 coding agent：把 `python <本目录绝对路径>/server.py` 配进 agent 的 MCP servers。

## 工具清单

{chr(10).join(f'- `{dn["toolName"]}` —— {cap["name"]}（{cap["risk"]}，{dn["exposure"]}）' for cap, dn in caps)}

## 联调前必须完成的 TODO

{chr(10).join(todos)}
"""
    with open(os.path.join(outdir, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)

    with open(os.path.join(outdir, "selftest.py"), "w", encoding="utf-8") as f:
        f.write('''"""legacy2mcp 自检：验证 server 可启动、tools 注册完整、schema 可序列化。"""
import asyncio
import json
import sys

EXPECTED_TOOLS = ''' + json.dumps([dn["toolName"] for _, dn in caps]) + '''


def run(mcp):
    errors = []
    try:
        tools = asyncio.run(mcp.list_tools())
        names = [t.name for t in tools]
        for t in EXPECTED_TOOLS:
            if t not in names:
                errors.append(f"tool 未注册: {t}")
        for t in tools:
            json.dumps(t.inputSchema)  # schema 必须可序列化
    except Exception as e:  # noqa: BLE001
        errors.append(f"server 自检异常: {e}")
    report = {"ok": not errors, "expected": len(EXPECTED_TOOLS),
              "registered": len(tools) if "tools" in dir() else 0, "errors": errors}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)
''')


def gen_typescript(plan, caps, outdir):
    os.makedirs(os.path.join(outdir, "adapters"), exist_ok=True)
    tools_ts = []
    for cap, dn in caps:
        inputs = ", ".join(f'{snake(i["name"])}: z.{ {"string":"string()","number":"number()","integer":"number().int()","boolean":"boolean()","array":"array(z.unknown())","object":"record(z.unknown())"}.get(i["type"], "string()") }' + ("" if i.get("required") else ".optional()") for i in cap.get("inputs", []))
        ro = "true" if cap.get("risk") == "read-only" else "false"
        doc = cap["description"].replace("`", "'").replace("${", "\\${")
        tools_ts.append(f'''server.registerTool("{dn["toolName"]}", {{
  description: {json.dumps(doc + " | 出处 " + cap["source"]["file"] + ":" + cap["source"].get("lines", ""), ensure_ascii=False)},
  inputSchema: {{ {inputs} }},
  annotations: {{ readOnlyHint: {ro} }},
}}, async (args) => {{
  const result = await adapters["{dn["toolName"]}"](args as Record<string, unknown>);
  return {{ content: [{{ type: "text", text: JSON.stringify(result) }}] }};
}});''')

    server = f'''/** MCP 适配层 Server —— 由 legacy2mcp 生成 */
import {{ McpServer }} from "@modelcontextprotocol/sdk/server/mcp.js";
import {{ StdioServerTransport }} from "@modelcontextprotocol/sdk/server/stdio.js";
import {{ z }} from "zod";
import {{ adapters }} from "./adapters/index.js";

const server = new McpServer({{ name: "{plan["project"]["name"]}-adapter", version: "0.1.0" }});

{chr(10).join(tools_ts)}

await server.connect(new StdioServerTransport());
'''
    with open(os.path.join(outdir, "server.ts"), "w", encoding="utf-8") as f:
        f.write(server)

    fns = []
    for cap, dn in caps:
        fns.append(f'''  /** {cap["name"]} —— TODO({cap["id"]}): 接入真实调用（{cap["integration"]}）*/
  {dn["toolName"]}: async (args: Record<string, unknown>) => {{
    throw new Error("TODO({cap["id"]}): 实现 {cap["integration"]} 调用，出处 {cap["source"]["file"]}:{cap["source"].get("lines", "")}");
  }},''')
    with open(os.path.join(outdir, "adapters", "index.ts"), "w", encoding="utf-8") as f:
        f.write("export const adapters = {\n" + "\n".join(fns) + "\n};\n")
    with open(os.path.join(outdir, "package.json"), "w", encoding="utf-8") as f:
        json.dump({"name": f'{plan["project"]["name"]}-mcp-adapter', "version": "0.1.0", "type": "module",
                   "scripts": {"start": "tsx server.ts"},
                   "dependencies": {"@modelcontextprotocol/sdk": "^1.0.0", "zod": "^3.23.0", "tsx": "^4.0.0"}},
                  f, indent=2)
    with open(os.path.join(outdir, "README.md"), "w", encoding="utf-8") as f:
        f.write(f'# {plan["project"]["name"]} MCP 适配层（TypeScript）\n\n由 legacy2mcp 生成。`npm install && npm start`。\n'
                f'adapters/index.ts 里有 {len(caps)} 个 TODO 待接入真实调用。\n')


def main():
    ap = argparse.ArgumentParser(description="legacy2mcp MCP adapter scaffolder")
    ap.add_argument("plan_path")
    ap.add_argument("--lang", choices=["python", "typescript"], default="python")
    ap.add_argument("--out", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.isfile(args.plan_path):
        fail("L2M-E001", args.plan_path, "retrofit-plan.json 不存在",
             ["先完成 P3 Review 并导出计划"])
    with open(args.plan_path, encoding="utf-8") as f:
        plan = json.load(f)

    snap = (plan.get("capabilitiesSnapshot") or {}).get("capabilities") or []
    by_id = {c["id"]: c for c in snap}
    approved = [d for d in plan.get("decisions", []) if d.get("decision") == "approved"]
    caps = []
    missing = []
    for d in approved:
        if not d.get("toolName"):
            d["toolName"] = snake(d["capabilityId"])
        c = by_id.get(d["capabilityId"])
        if c is None:
            missing.append(d["capabilityId"])
        else:
            caps.append((c, d))
    if missing:
        fail("L2M-E501", ",".join(missing),
             "这些 approved 能力在 capabilitiesSnapshot 里找不到",
             ["重新从 review.html 导出 retrofit-plan.json"])
    if not caps:
        fail("L2M-E502", "decisions", "没有 approved 能力可生成",
             ["先在 Review 页批准至少一条能力"])

    os.makedirs(args.out, exist_ok=True)
    if args.lang == "python":
        gen_python(plan, caps, args.out)
    else:
        gen_typescript(plan, caps, args.out)

    result = {"ok": True, "out": os.path.abspath(args.out), "lang": args.lang,
              "tools": [d["toolName"] for _, d in caps],
              "todoCount": len(caps)}
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else
          f"[scaffold_mcp] {args.lang} -> {args.out}，生成 {len(caps)} 个 tools；"
          f"联调前需完成 {len(caps)} 个 TODO")


if __name__ == "__main__":
    main()
