---
id: TEST-BAD-06
title: 修复下单接口偶发 500
status: draft
priority: 1
repo: legacy2mcp
base_branch: main
type: test-fix
conflict_scope:
  - "examples/demo-order-system/**"
budget:
  max_minutes: 60
  max_retries: 2
---

## 背景

用户反馈下单接口偶尔返回 500，需要修复。

## 目标

1. 找到原因并修复，下单接口不再返回 500

## 验收标准（必须机器可校验）

- [ ] 复现脚本通过，不再出现 500

## 失败处置

- 修不好就停
