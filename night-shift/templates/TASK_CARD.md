---
id: TASK-YYYYMMDD-NN
title: 一句话说清要做什么
status: approved          # draft / approved / blocked / doing / done / failed
priority: 3               # 1(最高) - 5(最低)
repo: 目标仓库路径或标识
base_branch: main
type: lint-fix            # lint-fix / test-fix / test-add / docs / dep-upgrade / refactor-small
conflict_scope:           # 预计改动的目录/文件 glob，宁大勿小
  - "src/module-a/**"
  - "tests/module-a/**"
budget:                   # 可省略，省略则用 BUDGET.md 默认值
  max_minutes: 60
  max_retries: 2
approver: 签字人
approved_at: YYYY-MM-DD
---

## 背景

为什么做这个任务，两三句话说清。夜间执行器靠这段理解意图。

## 目标

要做到什么程度。可拆成 2-5 条。

## 验收标准（必须机器可校验）

- [ ] `pnpm lint` 0 error
- [ ] `pnpm test` 全绿，无新增失败
- [ ] 改动文件均在 conflict_scope 内

## 改动边界

- 允许：src/module-a 下的实现与测试
- 禁止：公共类型定义、配置文件、其他模块

## 上下文包

- 相关代码入口：`src/module-a/index.ts`
- 相关文档/约定：`docs/module-a.md`
- 已有讨论/方案链接：（spec-grill 阶段的结论放这里）

## 失败处置

- 测试反复红 → 重试 ≤ max_retries 后停止，报告卡点
- 发现 scope 外必须改动 → blocked，报告说明

---

## DoR 评分（grill-me 阶段填写，≥ 80 才准入夜）

| 维度 | 分值 | 得分 |
|---|---|---|
| 目标清晰无歧义 | 20 | |
| 验收标准全部机器可校验 | 25 | |
| conflict_scope 明确且合理 | 15 | |
| 上下文包充分（代码/文档/方案齐全） | 15 | |
| 失败处置指令明确 | 10 | |
| 改动范围适合夜间（无对外副作用） | 15 | |
| **合计** | **100** | |

> 可选预评分：grill 阶段可运行 `python night-shift/tools/jev_gate.py score <卡路径>` 获取 Jev 六维校准预评分与低置信度维度提示（低置信度维度建议重点深挖）。预评分仅供参考，**不替代人类签字**；发送前工具会自动做密钥特征扫描。
