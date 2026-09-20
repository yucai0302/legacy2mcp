---
id: TEST-GOOD-01
title: 修复 validate_ir.py 对缺少 optional 字段的能力条目崩溃
status: draft
priority: 2
repo: legacy2mcp
base_branch: main
type: test-fix
conflict_scope:
  - "legacy2mcp/scripts/validate_ir.py"
  - "night-shift/tools/tests/jev_gate_fixtures/**"
budget:
  max_minutes: 45
  max_retries: 2
approver: （待签字）
approved_at: 待定
---

## 背景

`validate_ir.py plan` 在 capabilities.json 条目缺少 `optional` 字段时抛 KeyError 崩溃（该字段在 schema 中非必填），应给出友好校验错误而非堆栈。

## 目标

1. 缺失 `optional` 字段时输出结构化错误 `{"ok": false, "errors": [{"path": "...", "message": "missing optional field"}]}` 并以退出码 1 结束
2. 字段存在时行为不变

## 验收标准（必须机器可校验）

- [ ] `python legacy2mcp/scripts/validate_ir.py plan night-shift/tools/tests/jev_gate_fixtures/data/plan-missing-optional.json --json` 退出码 1 且 JSON 含 `ok: false`
- [ ] `python legacy2mcp/scripts/validate_ir.py plan examples/retrofit-plan.json --json` 退出码 0（回归不破坏）
- [ ] 改动文件均在 conflict_scope 内

## 改动边界

- 允许：validate_ir.py 与对应测试 fixture
- 禁止：其他脚本、schema 定义文件

## 上下文包

- 入口：`legacy2mcp/scripts/validate_ir.py`（`cmd_plan` 函数，约 L120 起遍历 capabilities）
- schema：`legacy2mcp/schemas/capabilities.schema.json`（`optional` 为非必填）
- 崩溃样例：手动删除 examples/retrofit-plan.json 中任一条目的 `optional` 字段即可复现

## 失败处置

- 修复引发其他用例红 → 重试 ≤ 2 次仍红则停止，报告卡点
- 需要 schema 变更才能修 → blocked（scope 外）
