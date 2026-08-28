"""订单中心业务逻辑（虚构演示数据）。

包含典型的判断逻辑：参数校验、权限检查、状态机分支、异常处理。
"""
from datetime import datetime

# 伪数据库
_ORDERS = {
    "SO1001": {"id": "SO1001", "customer": "华东建材", "amount": 12800.0,
               "status": "pending", "items": [{"sku": "C-32", "qty": 40}]},
    "SO1002": {"id": "SO1002", "customer": "北方物流", "amount": 3500.0,
               "status": "approved", "items": [{"sku": "T-11", "qty": 5}]},
}

_APPROVERS = {"zhang.wei", "li.na"}  # 有审批权的工号


def query_order_detail(order_id, operator=""):
    """查询订单详情。任何人可查，但金额超过 1 万需要记录审计日志。"""
    if not order_id or not order_id.startswith("SO"):
        return {"ok": False, "error": "订单号格式非法，应以 SO 开头"}
    order = _ORDERS.get(order_id)
    if not order:
        return {"ok": False, "error": f"订单不存在: {order_id}"}
    if order["amount"] > 10000:
        print(f"[audit] {datetime.now()} {operator} 查询大额订单 {order_id}")
    return {"ok": True, "data": order}


def approve_order(order_id, operator, comment=""):
    """审批订单：仅白名单成员可审批，且只能审批 pending 状态的订单。"""
    if operator not in _APPROVERS:
        return {"ok": False, "error": "无审批权限"}
    order = _ORDERS.get(order_id)
    if not order:
        return {"ok": False, "error": f"订单不存在: {order_id}"}
    if order["status"] != "pending":
        return {"ok": False, "error": f"当前状态 {order['status']} 不可审批"}
    order["status"] = "approved"
    order["approvedBy"] = operator
    order["approveComment"] = comment
    order["approvedAt"] = datetime.now().isoformat()
    return {"ok": True, "data": order}


def list_orders_by_status(status):
    return {"ok": True, "data": [o for o in _ORDERS.values() if o["status"] == status]}
