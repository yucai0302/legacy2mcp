# night-shift 协议接入（Codex / 通用 agent）

本仓库接入了 night-shift 昼夜分工执行协议。约束层位于 `night-shift/` 目录，**它是唯一事实源**。

## 你的行为取决于当前时段与任务来源

### 夜间批量执行模式（night-runner）

当任务是「执行 `night-shift/queue/` 中的任务卡」时：

1. 执行前必读：`night-shift/CONTRACT.md`、`night-shift/GUARDRAILS.md`、`night-shift/BUDGET.md`
2. 只执行 `status: approved` 的任务卡；调度与并行规则见 `night-shift/SCHEDULING.md`
3. 任务套路见 `night-shift/PLAYBOOK.md`；严禁即兴发挥、严禁超出 `conflict_scope`
4. 失败即停：门禁不过 / 触发边界 / 预算耗尽 → 停止 + 写报告到 `night-shift/reports/`
5. 产出走独立分支（`night/<task-id>`），禁止直接落主干

### 白天需求澄清模式（spec-grill）

当任务是「澄清/评审一个需求」时：

1. 按 `night-shift/SPEC_GRILL.md` 执行：用户有需求文档走 red-team 挑刺模式，只有一句话需求走追问模式
2. 产出：与用户讨论确定技术方案后，按 `night-shift/templates/TASK_CARD.md` 生成任务卡
3. 填写 DoR 评分，< 80 分明确告诉用户还缺什么，不要强行凑分
