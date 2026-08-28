# 单模块精读方法论：找能力 → 抽 I/O → 捋逻辑 → 画业务流

目标：把一个模块变成若干条"能力（capability）"IR。一条能力 = AI 未来可以替人执行的一个**有业务意义的动作**（查订单、创建工单、审批、导出报表……），不是一个技术函数。

## 第一步：找能力（候选清单）

按优先级扫四类入口：
1. **HTTP 接口**：controller/resource 层的 public endpoint（人已经在通过界面/外部系统用它，封装风险最低）。
2. **Service 层 public 方法**：没有被 HTTP 暴露但有明确业务语义的方法。
3. **定时任务 / 批处理**：`@Scheduled`、cron、xxl-job 等——封装成"触发+查进度"两个 tool 的模式。
4. **消息消费**：队列 listener——通常不直接封装，改为封装其背后的 service 方法。

筛选三问（任一答"否"就降级或丢弃）：
- 这个动作有独立业务意义吗？（纯内部工具函数 → 丢弃）
- AI 执行它需要人的哪些输入，能结构化吗？（全靠界面上下文 → 降级 `confidence: low`）
- 它是读还是写？写操作必须标 `risk` 并在 Review 页重点提示。

## 第二步：抽 I/O

对每条候选：
- `inputs[]`：参数名 / JSON 类型 / 必填 / 约束（格式、枚举、范围）/ 一句业务含义。约束必须来自代码里的真实校验（`@NotNull`、`if (x == null) throw`、正则），**不许推测**。
- `outputs[]`：返回结构。返回大对象时，给出"建议裁剪后的对外字段"，并在 `notes` 里说明裁掉了什么。
- 分页、文件流、大结果集：在 `notes` 标注，生成阶段会加分页参数。

## 第三步：捋判断逻辑（`logic[]`）

逐条记录，每条引用 `file:lines`：
- **前置校验**：参数校验、状态校验（"只有待审批状态才能审批"）。
- **权限/数据范围**：谁可以调、能看到哪些数据。
- **分支规则**：`if/switch` 的业务含义（"金额 > 5 万走主管审批"）。
- **异常路径**：什么情况下失败、返回什么错。
- **副作用**：写哪些表、发什么消息、调什么外部系统（进 `sideEffects[]`）。

技巧：只读方法体里的 `if / throw / return / save|send|publish` 关键行，不抄全文。

## 第四步：画业务流（`flow`，可选但强烈建议）

当一个能力内部有 ≥3 个步骤或跨系统调用时，产出 flow IR：

```json
{
  "flow": {
    "steps": [
      {"id": "s1", "label": "校验订单状态", "kind": "check", "source": "OrderSvc.java:88"},
      {"id": "s2", "label": "扣减库存", "kind": "action", "source": "StockSvc.java:41"},
      {"id": "s3", "label": "写审计日志", "kind": "effect", "source": "AuditSvc.java:17"}
    ],
    "edges": [
      {"from": "s1", "to": "s2", "label": "通过"},
      {"from": "s1", "to": "END_FAIL", "label": "状态非法"}
    ]
  }
}
```

`kind`: `start/end/check/action/effect/external`。Review 页会渲染成流程图，非技术人员靠它确认"AI 将要干的事"没理解歪。

## 第五步：给建议（`suggestedExposure` + `integration`）

- 暴露方式按 `exposure-decision.md` 决策矩阵给建议 + 一句理由。
- 调用路径（`integration`）四选一：
  - `in-process`：能拿到源码且同语言同运行时，直接 import 调用（保真度最高）。
  - `http`：系统已有内部 HTTP 接口，适配层做 HTTP client（最常见、最稳）。
  - `cli`：系统只提供命令行/脚本入口。
  - `db-readonly`：实在没有可调用入口时的**只读查询**兜底，禁止经此写数据。

## 置信度纪律

以下情况必须 `confidence: low` 并在交付前向人逐条求证：
- 调用链超过两级没能读完；返回值结构是动态拼接的；权限规则藏在拦截器/网关里没看到；注释与代码行为矛盾。
