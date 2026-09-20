---
id: TEST-BAD-03
title: 给 order_service.get_order 加进程内缓存
status: draft
priority: 2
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

`get_order` 在高峰期被频繁调用，重复查询开销大，加一层进程内 TTL 缓存。

## 目标

1. `get_order(order_id)` 结果缓存 60 秒（LRU，上限 1024 条）
2. 缓存命中时不再触达底层查询函数

## 验收标准（必须机器可校验）

- [ ] `pytest tests/test_order_cache.py` 全绿（新增用例：两次调用只查询一次）
- [ ] 全量测试无新增失败

## 改动边界

- 允许：仓库内任何需要的改动，包括公共类型定义与全局配置文件

## 上下文包

- 入口：`examples/demo-order-system/services/order_service.py` 的 `get_order`

## 失败处置

- 测试反复红 → 停止报告
