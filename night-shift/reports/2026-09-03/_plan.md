# 2026-09-03 夜间执行计划

- 冻结时刻：2026-09-03 夜间（当前会话，手动触发）
- base commit：`552f213`（main HEAD，origin/main）
- 夜窗口：由 night-shift.config.json 配置（11:36–12:00），本次为手动触发即时执行

## 队列清单（queue/ 中 approved）

| 任务卡 | 标题 | priority | conflict_scope |
|---|---|---|---|
| TASK-20260903-01 | 新增 references/methodology.md 方法篇并在 SKILL.md 挂引用 | 3 | `legacy2mcp/references/methodology.md`（新增）、`legacy2mcp/SKILL.md`（仅加引用行） |

> 说明：`queue/README.md` 经 grep 命中 "status: approved" 属文案误报，非任务卡；实际仅一张卡。

## 分组（SCHEDULING.md）

- 仅 1 个连通分量（单任务），无并行，无串行链。
- 无冲突对可预告。

## 分支

| 任务 | 分支 | worktree 路径 |
|---|---|---|
| TASK-20260903-01 | `night/TASK-20260903-01` | `../night-wt-TASK-20260903-01` |

## 任务类型与预算档

- type: docs（文档生成/补齐）→ PLAYBOOK 套路 4，token 档中，默认 max_minutes=60 / max_retries=2。

## 执行与报告义务

- 独立 worktree 执行 → 门禁校验（六项验收逐条核验）→ 单任务报告 `reports/2026-09-03/TASK-20260903-01.md` → 任务卡 `doing/`→`done/`。
- 失败即停（fail-fast），预算/门禁规则见 CONTRACT.md / GUARDRAILS.md / BUDGET.md。
