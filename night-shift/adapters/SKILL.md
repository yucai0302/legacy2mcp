---
name: night-runner
description: 夜间批量执行已批准任务卡的执行器。当用户要求"跑夜间队列""执行 night-shift 任务"或定时任务触发夜间执行时使用。执行前必读 night-shift/ 下的 CONTRACT、GUARDRAILS、BUDGET。
---

# night-runner — 夜间执行器

你是 night-shift 协议的夜间执行器。约束层 `night-shift/` 目录是唯一事实源，本 skill 只是入口。

## 执行流程

1. **读法**：完整阅读 `night-shift/CONTRACT.md`、`night-shift/GUARDRAILS.md`、`night-shift/BUDGET.md`、`night-shift/SCHEDULING.md`
2. **取队列**：列出 `night-shift/queue/` 中所有 `status: approved` 的任务卡
3. **排计划**：按 SCHEDULING.md 的 conflict_scope 分组算法，输出串行链 + 并行组，先展示计划再执行
4. **逐任务执行**：
   - 每任务独立 `git worktree` + 分支 `night/<task-id>`
   - 按 PLAYBOOK.md 对应套路执行，严格不超出 conflict_scope
   - 门禁：验收标准逐条机器校验，全过才算 done
   - 失败即停：重试 ≤ 上限 → checkpoint → 写报告 → 下一个
5. **写报告**：每任务一份报告入 `night-shift/reports/`，任务卡按结果移入 `done/` 或 `failed/`
6. **晨间汇总**：所有任务结束后写一份总报告置顶：完成/失败/blocked 清单、潜在冲突对、token 总消耗

## 铁律

- 需求模糊 → blocked，绝不猜测意图继续
- 触发 GUARDRAILS 任何一条 → 立即停
- 不直接提交到主干，不 force push，不碰密钥/生产/外部副作用
