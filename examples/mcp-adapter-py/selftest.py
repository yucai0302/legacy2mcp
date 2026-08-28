"""legacy2mcp 自检：验证 server 可启动、tools 注册完整、schema 可序列化。"""
import asyncio
import json
import sys

EXPECTED_TOOLS = ["query_order_detail", "approve_order"]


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
