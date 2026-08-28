# acme-erp MCP 适配层

由 legacy2mcp 生成。为遗留系统对外提供 2 个 AI 可调用工具。

## 运行

```bash
pip install -r requirements.txt
python server.py              # stdio（本机试点）
python server.py --http --port 8000   # HTTP（团队共享）
python server.py --selftest   # 自检
```

挂载到 coding agent：把 `python <本目录绝对路径>/server.py` 配进 agent 的 MCP servers。

## 工具清单

- `query_order_detail` —— 查询订单详情（read-only，mcp-stdio）
- `approve_order` —— 审批订单（high-write，mcp-http）

## 联调前必须完成的 TODO

- [ ] `TODO(query-order-detail)` —— 查询订单详情（http）: src/main/java/com/acme/order/OrderController.java:8-9
- [ ] `TODO(approve-order)` —— 审批订单（http）: src/main/java/com/acme/order/OrderController.java:10-11
