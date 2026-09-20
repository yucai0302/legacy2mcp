# night-shift 协议（VSCode Copilot 接入）

本仓库接入 night-shift 昼夜分工执行协议，约束层 `night-shift/` 目录是唯一事实源。

- 执行 `night-shift/queue/` 中的任务卡前，必须先阅读 `night-shift/CONTRACT.md`、`GUARDRAILS.md`、`BUDGET.md`，调度规则见 `SCHEDULING.md`，任务套路见 `PLAYBOOK.md`
- 只执行 `status: approved` 的任务卡；改动严格限制在任务卡 `conflict_scope` 内
- 需求模糊或上下文不足时标记 blocked 并写报告，禁止自行猜测意图继续执行
- 失败即停：质量门禁不过、触发安全边界、预算耗尽 → 停止并写报告到 `night-shift/reports/`
- 产出必须落在独立分支（`night/<task-id>`），禁止直接提交主干，禁止 force push，禁止读取/修改密钥与生产配置
- 需求澄清场景按 `night-shift/SPEC_GRILL.md` 执行双模式（有文档 red-team 挑刺 / 无文档追问），产出按 `templates/TASK_CARD.md` 生成任务卡并填 DoR 评分
