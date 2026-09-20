---
id: TASK-20260902-01
title: P3 能力评审页支持批量勾选与批量决策（批准/打回/暴露方式）
status: done
priority: 1
repo: legacy2mcp
base_branch: main
type: refactor-small
conflict_scope:
  - "legacy2mcp/assets/review-template.html"
budget:
  max_minutes: 60
  max_retries: 2
approver: liuchang
approved_at: 2026-09-02
---

## 背景

P3 人工 Review 阶段的能力评审页（`render_review.py --mode capabilities` 渲染出的自包含 HTML）目前每条能力只能逐条点「批准/打回」、逐条选暴露方式（模板 [review-template.html](../../legacy2mcp/assets/review-template.html) 第 156-162 行 `.controls` 区）。能力条目多时评审效率低，需要批量操作。

## 目标

1. 每张能力卡加复选框；新增批量工具条（约定容器标记 `id="batchBar"`），含**全选 / 反选 / 清空**按钮
2. **全选范围 = 当前侧栏模块筛选下可见的卡片**（筛选为"全部"时即全部能力）
3. 批量**批准 / 打回**：作用于勾选项，**直接覆盖**已有决策，执行后 toast 提示影响条数（按钮约定 `data-batch-act="approved"` / `data-batch-act="rejected"`）
4. 批量**设置暴露方式**：工具条下拉选择应用到全部勾选项（约定 `data-batch-act="exposure"`，全选 checkbox 约定 `id="batchSelAll"`）
5. 批量打回的备注**允许留空**（comment=''，符合现有导出格式）；需要写原因的条目单条补填
6. 批量逻辑**必须复用**现有 `state.decisions` 数据结构与 `exportPlan()` 导出逻辑，`retrofit-plan.json` 格式不变
7. 批量操作后：打回卡片保留置灰样式、顶部统计（批准/打回/待定）正确刷新

## 验收标准（必须机器可校验）

- [ ] `python legacy2mcp/scripts/render_review.py --mode capabilities examples/capabilities.json --out .legacy2mcp/night-check/review.html --json` 输出 `ok: true` 且 `items > 0`
- [ ] 渲染产物 HTML 中存在约定标记：`id="batchBar"`、`id="batchSelAll"`、`data-batch-act="approved"`、`data-batch-act="rejected"`、`data-batch-act="exposure"`
- [ ] `python legacy2mcp/scripts/validate_ir.py plan examples/retrofit-plan.json --json` 通过（保证导出格式约定未被破坏）
- [ ] `git diff --name-only` 的改动文件均在 conflict_scope 内

**白天人工动作（非门禁，写入报告遗留项）**：浏览器里人工点一遍批量交互，确认筛选联动、覆盖语义、toast 条数、导出内容正确。

## 改动边界

- 允许：`legacy2mcp/assets/review-template.html`（CSS + 批量工具条 HTML + JS 事件逻辑）
- 禁止：`render_review.py` 等脚本、schemas、examples、night-shift/**、README

## 上下文包

- 代码入口：`legacy2mcp/assets/review-template.html` —— `capCard()`（第 131-163 行，单卡渲染与决策按钮）、`renderCapabilities()`（第 165-189 行，事件委托与模块筛选）、`updateStats()`（第 191-196 行）、`exportPlan()`（第 214-222 行）
- 侧栏模块筛选机制：第 175-177 行（`.moditem` data-m 过滤 `.card` 的 display）
- 示例 IR：`examples/capabilities.json`（多模块多能力，可做渲染测试输入）
- spec-grill 结论：全选跟随筛选；批量直接覆盖已有决策并 toast 条数；批量打回备注可留空；批量字段=决策+暴露方式（toolName/备注不批量）

## 失败处置

- 渲染或 IR 校验反复不过 → 重试 ≤ max_retries 后停止，报告卡点
- 发现需要改 scope 外文件（如必须动 render_review.py）→ blocked，报告说明
- 模板占位符 `/*__L2M_DATA__*/{}` 一旦破坏渲染 → 视为门禁不过

---

## DoR 评分（spec-grill 阶段填写，≥ 80 才准入夜）

| 维度 | 分值 | 得分 |
|---|---|---|
| 目标清晰无歧义 | 20 | 20 |
| 验收标准全部机器可校验 | 25 | 23（交互手感本身不可机检，以静态标记断言兜底 + 白天人工复核，已声明） |
| conflict_scope 明确且合理 | 15 | 15 |
| 上下文包充分（代码/文档/方案齐全） | 15 | 15 |
| 失败处置指令明确 | 10 | 10 |
| 改动范围适合夜间（无对外副作用） | 15 | 15 |
| **合计** | **100** | **98** |
