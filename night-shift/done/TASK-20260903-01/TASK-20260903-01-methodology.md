---
id: TASK-20260903-01
title: 新增 references/methodology.md 方法篇并在 SKILL.md 挂引用
status: done              # draft / approved / blocked / doing / done / failed
archived_at: 2026-09-03
result_commit: f95f12a (night/TASK-20260903-01)
result_report: night-shift/reports/2026-09-03/TASK-20260903-01.md
priority: 3            # 1(最高) - 5(最低)
repo: c:\Users\liuchang\Desktop\legacy2mcp
base_branch: main
type: docs             # lint-fix / test-fix / test-add / docs / dep-upgrade / refactor-small
conflict_scope:        # 预计改动的目录/文件 glob，宁大勿小
  - "legacy2mcp/references/methodology.md"   # 新增
  - "legacy2mcp/SKILL.md"                    # 仅加一行引用
approver: liuchang
approved_at: 2026-09-03
---

## 背景

legacy2mcp 的 references/ 目前只有操作手册（workflow.md）与四篇专项参考（module-analysis / code-understanding / exposure-decision / mcp-patterns），缺一篇回答"为什么这样设计、全流程长什么样"的方法论入口。agent 读完 SKILL.md 只知步骤、不知约束动因，执行时容易跳步或越权。本次新增 methodology.md 补齐 Why + 全景，并在 SKILL.md 挂引用使其真正生效。

## 目标

1. 新增 `legacy2mcp/references/methodology.md`，按六节结构撰写：
   ① 方法论起源与适用/不适用场景
   ② 五大核心原则（Why）
   ③ 流水线全景：P0–P5 每阶段的 输入/产出/门禁/风险
   ④ 类型化 IR 与原子校验的设计动因
   ⑤ 常见误区与纪律红线
   ⑥ 到各细分文档的路由（workflow / module-analysis / code-understanding / exposure-decision / mcp-patterns）
2. 与 workflow.md 不重复：只讲 Why 与全景，不写 step-by-step 操作细节
3. SKILL.md 增加一行指向 references/methodology.md 的引用（位置合理、相对路径正确）
4. 通篇中文、面向 agent 读者（重原理与纪律）

## 验收标准（必须机器可校验）

- [ ] `legacy2mcp/references/methodology.md` 存在且非空
- [ ] 六个 H2 章节锚点齐全：用 grep `^## ` 校验存在 方法起源/核心原则/流水线全景/类型化 IR 与原子校验/常见误区/细分文档路由 对应标题
- [ ] 文档内所有内部相对链接目标文件均存在（提取 `](相对路径)` 逐一校验，无死链）
- [ ] `legacy2mcp/SKILL.md` 中存在指向 `references/methodology.md` 的引用（grep 可命中）
- [ ] git diff 只涉及 conflict_scope 内两个文件，无其他改动
- [ ] ``` 代码块标记数为偶数（markdown 无未闭合块）

## 改动边界

- 允许：新增 `legacy2mcp/references/methodology.md`；编辑 `legacy2mcp/SKILL.md`（仅加引用行，不改动既有内容）
- 禁止：改动 workflow.md / module-analysis.md 等其他 references 文档、根 README（.md/.zh-CN.md）、任何代码/脚本/schema/示例仓库

## 上下文包

- 核心原则与流水线总览来源：`legacy2mcp/SKILL.md`
- 全景事实源（提炼输入/产出/门禁，禁止照抄其操作步骤）：`legacy2mcp/references/workflow.md`
- 类型化 IR 与校验现状：`legacy2mcp/schemas/*.json`、`legacy2mcp/scripts/validate_ir.py` 的既有设计
- 路由互链目标（仅单向外链指向、禁止改动这些文件）：references/{workflow,module-analysis,code-understanding,exposure-decision,mcp-patterns}.md
- spec-grill 结论：方法篇 Why+全景、给 agent 读、六节完整版大纲，均已在澄清中确认

## 失败处置

- 起草内容与 SKILL.md 既有原则矛盾 → 以 SKILL.md 为准，blocked 报告说明（不擅自改原则）
- 发现必须改动 scope 外文件才能闭环 → blocked 报告
- 与 workflow.md 内容重复无法避免 → 收敛为新文档内的交叉引用指向 workflow.md；重试 ≤ 2 次仍超预算 → 停止并报告卡点

---

## DoR 评分（grill-me 阶段填写，≥ 80 才准入夜）

| 维度 | 分值 | 得分 |
|---|---|---|
| 目标清晰无歧义 | 20 | 18 |
| 验收标准全部机器可校验 | 25 | 22 |
| conflict_scope 明确且合理 | 15 | 15 |
| 上下文包充分（代码/文档/方案齐全） | 15 | 13 |
| 失败处置指令明确 | 10 | 9 |
| 改动范围适合夜间（无对外副作用） | 15 | 15 |
| **合计** | **100** | **92** |
