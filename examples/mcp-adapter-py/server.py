"""MCP 适配层 Server —— 由 legacy2mcp 生成。

stdio:   python server.py
HTTP:    python server.py --http --port 8000
自检:    python server.py --selftest
"""
import sys
from mcp.server.fastmcp import FastMCP

from adapters import order_center_adapter

mcp = FastMCP("acme-erp-adapter")


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False})
def query_order_detail(orderid: str) -> dict:
    """按订单号查询订单的完整信息，包括商品明细、金额、当前状态和审批记录。客服和运营日常高频使用。

源码出处: src/main/java/com/acme/order/OrderController.java:8-9 · OrderController.query
判断逻辑:
  - [validation] orderId 为空时直接返回参数错误 (OrderService.java:91)
  - [error] 订单不存在返回 ORDER_NOT_FOUND (OrderService.java:95)
  - [permission] 按数据权限过滤：只能查本部门的订单 (OrderService.java:97)
副作用: none: 纯查询，无副作用"""
    return order_center_adapter.query_order_detail(orderid=orderid)



@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True})
def approve_order(orderid: str, comment: str | None = None) -> dict:
    """对待审批状态的订单执行审批通过操作，审批后订单进入履约流程并扣减库存。属于高风险写操作。

源码出处: src/main/java/com/acme/order/OrderController.java:10-11 · OrderController.approve
判断逻辑:
  - [validation] 只有 PENDING 状态的订单可审批，否则抛状态异常 (OrderService.java:150)
  - [branch] 金额超过 5 万元需主管角色才能通过 (OrderService.java:155)
  - [permission] 要求 approver 角色，拦截器统一校验 (AuthInterceptor.java:34)
副作用: db-write: 更新订单状态为 APPROVED，写审批记录表, message: 发送订单审批通过 MQ 消息，触发履约"""
    return order_center_adapter.approve_order(orderid=orderid, comment=comment)



if __name__ == "__main__":
    if "--selftest" in sys.argv:
        from selftest import run
        run(mcp)
    elif "--http" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000
        mcp.run(transport="streamable-http", port=port)
    else:
        mcp.run()  # stdio
