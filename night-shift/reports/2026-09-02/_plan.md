# 2026-09-02 夜间执行计划

- 冻结时刻：2026-09-02 夜间（当前会话）
- base commit：`5cfa006`（origin/main HEAD）
- 夜窗口：由 night-shift.config.json 配置（19:08–07:00），本次为手动触发即时执行

## 队列清单（queue/ 中 approved）

| 任务卡 | 标题 | priority | conflict_scope |
|---|---|---|---|
| TASK-20260902-02 | 全仓库死代码清理 | 2 | legacy2mcp/**, examples/**, README.md, README.zh-CN.md |
| TASK-20260902-01 | P3 能力评审页批量勾选/批量决策 | 1 | legacy2mcp/assets/review-template.html |

## 分组（SCHEDULING.md）

- TASK-02 scope 含 `legacy2mcp/**`（glob 与 TASK-01 的 `legacy2mcp/assets/review-template.html` 相交）
  → 判定同一连通分量 → **串行**
- 分量内 priority 降序：**TASK-02 → TASK-01**
- 注：TASK-02 已显式排除 `legacy2mcp/assets/**` 与 `review-template.html`（归 TASK-01 独占），两任务实际编辑互斥；串行仍按规则执行
- 串行链内各任务均从原 base `5cfa006` 拉独立 worktree，互不依赖产出

## 分支

| 任务 | 分支 | worktree 路径 |
|---|---|---|
| TASK-20260902-02 | `night/TASK-20260902-02` | `../night-wt-TASK-20260902-02` |
| TASK-20260902-01 | `night/TASK-20260902-01` | `../night-wt-TASK-20260902-01` |

## 潜在冲突预告（供早晨人 review）

- 名义上两任务 scope 相交（`legacy2mcp/**` ⊃ assets/review-template.html），但 TASK-02 白名单排除该文件，实际改动文件无交集 → 合并顺序按 priority 降序（02 先 01 后）即可，预计无文本冲突

## 执行与报告义务

- 每任务独立 worktree 执行 → 门禁校验 → 单任务报告 `reports/2026-09-02/<task-id>.md` → 任务卡移入 `doing/`→`done/`/`failed/`
- 失败即停（fail-fast），预算/门禁规则见 CONTRACT.md / GUARDRAILS.md / BUDGET.md
