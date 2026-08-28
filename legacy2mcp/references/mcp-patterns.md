# MCP Server 封装模式（Python / TypeScript / Java）

`scaffold_mcp.py --lang python|typescript` 直接生成以下模式的骨架；Java 参照本文手工落地。

## 通用结构（与语言无关）

```
mcp-adapter/
├── server.(py|ts)        # MCP server：注册 tools，stdio/HTTP 双模式
├── adapters/             # 每个遗留模块一个适配文件：把 tool 调用翻译成对遗留系统的真实调用
├── models/               # 入参/出参的强类型定义（pydantic / zod / dto）
├── README.md             # 部署方式、连接配置、每个 tool 的业务说明
└── selftest              # --selftest：schema 自检 + server 启动自检
```

三条铁律：
1. **tool 层零业务逻辑**：只做参数校验和异常翻译，真实调用全在 adapters。
2. **docstring 即合同**：每个 tool 文档含 业务描述 / 参数约束 / 判断逻辑摘要 / 源码出处 `file:lines`。
3. **连接信息零编造**：URL、账号、库表、类路径一律 `TODO(<capability-id>)` 占位。

## Python（FastMCP，默认）

```python
from mcp.server.fastmcp import FastMCP
from adapters import order_adapter

mcp = FastMCP("legacy-order-system")

@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False})
def query_order(order_id: str) -> dict:
    """查询订单详情。

    业务说明：按订单号查询订单主信息与状态（来源 OrderSvc.query, OrderSvc.java:88-140）。
    判断逻辑：订单不存在返回错误码 ORDER_NOT_FOUND；仅返回非脱敏字段给内部角色。
    """
    return order_adapter.query_order(order_id=order_id)

if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        from selftest import run; run(mcp)
    else:
        mcp.run()  # stdio；HTTP: mcp.run(transport="streamable-http")
```

- 依赖：`pip install "mcp[cli]"`（或 fastmcp 包）。pydantic 做入参模型。
- HTTP 部署：`mcp.run(transport="streamable-http", host=..., port=...)`，前面挂反向代理做鉴权。

## TypeScript（官方 SDK）

```ts
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer({ name: "legacy-order-system", version: "0.1.0" });
server.registerTool("query_order", {
  description: "查询订单详情（来源 OrderSvc.query, OrderSvc.java:88-140）…",
  inputSchema: { order_id: z.string().min(1) },
  annotations: { readOnlyHint: true },
}, async ({ order_id }) => ({ content: [{ type: "text", text: JSON.stringify(await orderAdapter.query(order_id)) }] }));

await server.connect(new StdioServerTransport());
```

## Java 模式

两条路：
- **官方 Java SDK**（`io.modelcontextprotocol.sdk:mcp`）：Spring Boot 项目里注册 `ToolCallback`，适合适配层本身就是 Java（`integration: in-process`，直接注入遗留 Service Bean 调用，保真度最高）。
- **Sidecar**：不动遗留 Java 系统，用 Python/TS 写适配层经 HTTP 调它。多数企业场景选这条——避免给老系统加依赖。

## 写操作模式

- tool 入参带 `confirm: bool = False`，为 False 时只返回"将要执行什么"的预演（dry-run），True 才真正执行。
- annotations 标 `destructiveHint: true`。
- 适配层落审计日志：谁、何时、调了什么、入参摘要。

## 自检清单（交付前逐项过）

- [ ] 每个 approved 能力都有对应 tool，id 一致
- [ ] 每个 tool 有 annotations（readOnly/destructive）
- [ ] 所有 TODO(capability-id) 已列进交付报告
- [ ] `--selftest` 全绿
- [ ] stdio 与（如选）HTTP 两种启动方式都在 README 写清
