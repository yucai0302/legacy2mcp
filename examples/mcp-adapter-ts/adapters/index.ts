export const adapters = {
  /** 查询订单详情 —— TODO(query-order-detail): 接入真实调用（http）*/
  query_order_detail: async (args: Record<string, unknown>) => {
    throw new Error("TODO(query-order-detail): 实现 http 调用，出处 src/main/java/com/acme/order/OrderController.java:8-9");
  },
  /** 审批订单 —— TODO(approve-order): 接入真实调用（http）*/
  approve_order: async (args: Record<string, unknown>) => {
    throw new Error("TODO(approve-order): 实现 http 调用，出处 src/main/java/com/acme/order/OrderController.java:10-11");
  },
};
