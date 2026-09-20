---
id: TEST-BAD-01
title: 优化仓库性能
status: draft
priority: 3
repo: legacy2mcp
base_branch: main
type: refactor-small
conflict_scope:
  - "**"
budget:
  max_minutes: 60
  max_retries: 2
---

## 背景

感觉有些脚本跑得慢。

## 目标

让性能更好。

## 验收标准（必须机器可校验）

- [ ] 跑起来明显变快

## 失败处置

- 出问题就停
