# FLOW.md — 端到端执行流程与产物位置

从需求进来到 review 闭环，每一步的**动作、产物、存放位置**都在这里。

## 全流程图

```mermaid
flowchart TD
    S0["0. 需求进来<br/>（一句话 / 需求文档）"] --> S1["1. spec-grill 澄清<br/>有文档→挑刺 无文档→追问"]
    S1 --> S2["2. 方案讨论 + DoR 评分<br/>≥80 才允许往下走"]
    S2 --> S3["3. 人签字<br/>status: approved"]
    S3 --> S4["4. 夜间 night-runner 启动<br/>扫描 queue → conflict_scope 分组"]
    S4 --> S5["5. 并行执行<br/>每任务独立 worktree + 分支"]
    S5 --> S6{"6. 门禁校验"}
    S6 -->|全绿| S7A["任务卡 → done/<br/>写单任务报告"]
    S6 -->|失败/超额/越界| S7B["任务卡 → failed/<br/>写失败报告，fail-fast"]
    S6 -->|需求模糊| S7C["标记 blocked<br/>写报告说明缺什么"]
    S7A --> S8["7. 晨间总报告 _summary.md"]
    S7B --> S8
    S7C --> S8
    S8 --> S9{"8. 白天人 review"}
    S9 -->|通过| S10["合并分支到主干"]
    S9 -->|打回| S1
```

## 产物位置总表

| 阶段 | 谁在做 | 产物 | 存放在哪 |
|---|---|---|---|
| 1 澄清 | 人 + spec-grill | 任务卡草稿（status: draft，含 DoR 评分） | `queue/<task-id>.md` |
| 2 方案评审 | 人 + agent | 方案结论（回填进任务卡「上下文包」） | 同上，同一个文件 |
| 3 签字 | 人 | 把 status 改为 approved | 同上，文件不动 |
| 4 夜间启动 | night-runner | 执行计划（分组/串行链/并行组） | `reports/YYYY-MM-DD/_plan.md` |
| 5 执行中 | night-runner | 代码改动 | git 分支 `night/<task-id>`（独立 worktree） |
| 5 执行中 | night-runner | 任务卡本身 | 移入 `doing/<task-id>/`（防止重复拾取） |
| 6 收尾 | night-runner | 单任务报告（验收逐条核对 + 消耗） | `reports/YYYY-MM-DD/<task-id>.md` |
| 6 收尾 | night-runner | 任务卡按结果归档 | `done/` 或 `failed/` |
| 7 汇总 | night-runner | 晨间总报告（清单 + 冲突预告 + 总消耗） | `reports/YYYY-MM-DD/_summary.md` |
| 8 review | 人 | 合并 / 打回批注 | git 主干 + 打回的任务卡改回 draft 放回 `queue/` |

## 任务卡状态机

```
draft ──人签字──→ approved ──runner取走──→ doing ──门禁──→ done
                   ↑                        │
                   └──────人打回────────────┴──→ failed / blocked
```

- 文件位置跟着状态走：`queue/`（draft/approved）→ `doing/` → `done/` 或 `failed/`
- **唯一例外**：blocked 不挪文件位置，只在任务卡内标记 + 写报告，等人白天处置
- 打回的任务卡改回 `draft` 放回 `queue/`，重新走 spec-grill 补澄清

## 一天的节奏

| 时间 | 动作 |
|---|---|
| 09:00–10:00 | 人看 `_summary.md`，review 昨夜产出，合并/打回 |
| 10:00–18:00 | 新需求不断进来：spec-grill 澄清 → 评审 → 签字入 `queue/` |
| 18:00 | queue 冻结（确定今夜的 base commit） |
| 22:00–07:00 | night-runner 自动执行 |
| 次日 09:00 | 回到第一行 |
