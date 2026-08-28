/** MCP 适配层 Server —— 由 legacy2mcp 生成 */
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { adapters } from "./adapters/index.js";

const server = new McpServer({ name: "acme-erp-adapter", version: "0.1.0" });

server.registerTool("query_order_detail", {
  description: "按订单号查询订单的完整信息，包括商品明细、金额、当前状态和审批记录。客服和运营日常高频使用。 | 出处 src/main/java/com/acme/order/OrderController.java:8-9",
  inputSchema: { orderid: z.string() },
  annotations: { readOnlyHint: true },
}, async (args) => {
  const result = await adapters["query_order_detail"](args as Record<string, unknown>);
  return { content: [{ type: "text", text: JSON.stringify(result) }] };
});
server.registerTool("approve_order", {
  description: "对待审批状态的订单执行审批通过操作，审批后订单进入履约流程并扣减库存。属于高风险写操作。 | 出处 src/main/java/com/acme/order/OrderController.java:10-11",
  inputSchema: { orderid: z.string(), comment: z.string().optional() },
  annotations: { readOnlyHint: false },
}, async (args) => {
  const result = await adapters["approve_order"](args as Record<string, unknown>);
  return { content: [{ type: "text", text: JSON.stringify(result) }] };
});

await server.connect(new StdioServerTransport());
