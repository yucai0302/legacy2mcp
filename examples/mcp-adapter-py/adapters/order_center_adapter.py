"""适配层：把 tool 调用翻译成对遗留系统的真实调用。

连接信息全是 TODO(<capability-id>) 占位 —— 填完才能真实联调。
"""
import json
import subprocess
import urllib.request

BASE_URL = "http://TODO-legacy-system-host"  # TODO: 填遗留系统地址


def query_order_detail(orderid) -> dict:
    """查询订单详情 —— src/main/java/com/acme/order/OrderController.java:8-9"""
    # TODO(query-order-detail): 填遗留系统内部接口地址与鉴权方式
    url = BASE_URL + "/TODO-query-order-detail"
    payload = {k: v for k, v in locals().items() if v is not None}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())



def approve_order(orderid, comment) -> dict:
    """审批订单 —— src/main/java/com/acme/order/OrderController.java:10-11"""
    # TODO(approve-order): 填遗留系统内部接口地址与鉴权方式
    url = BASE_URL + "/TODO-approve-order"
    payload = {k: v for k, v in locals().items() if v is not None}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


