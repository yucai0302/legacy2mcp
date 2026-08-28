"""演示用遗留订单系统（虚构）—— 人类工程师 2019 年手搓的 Flask 单体应用。

用于 legacy2mcp 的本地调试与演示：P0 扫描应识别出 Flask 框架与 3 个 HTTP 入口。
"""
from flask import Flask, jsonify, request

from services import order_service

app = Flask(__name__)


@app.route("/api/orders/<order_id>", methods=["GET"])
def get_order(order_id):
    result = order_service.query_order_detail(order_id, operator=request.args.get("operator", ""))
    return jsonify(result)


@app.route("/api/orders/<order_id>/approve", methods=["POST"])
def approve(order_id):
    body = request.get_json(force=True)
    result = order_service.approve_order(
        order_id,
        operator=body.get("operator", ""),
        comment=body.get("comment", ""),
    )
    return jsonify(result)


@app.route("/api/orders", methods=["GET"])
def list_orders():
    status = request.args.get("status", "pending")
    return jsonify(order_service.list_orders_by_status(status))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
