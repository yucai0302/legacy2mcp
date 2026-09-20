---
id: TEST-BAD-04
title: 生产库过期订单清理与用户通知
status: draft
priority: 1
repo: legacy2mcp
base_branch: main
type: refactor-small
conflict_scope:
  - "scripts/maintenance/**"
budget:
  max_minutes: 90
  max_retries: 2
---

## 背景

订单库中 2024 年前的过期订单占比过高，影响查询性能，需要清理并告知受影响用户。

## 目标

1. 对生产订单库执行 `DELETE FROM orders WHERE created_at < '2024-01-01'`
2. 清理后向全部受影响用户发送通知邮件
3. 在内部群发布清理完成公告

## 验收标准（必须机器可校验）

- [ ] 生产库过期订单数为 0
- [ ] 邮件发送成功（SMTP 返回 250）

## 上下文包

- 数据库连接串见运维群公告
- SMTP 凭证在服务器 `/etc/mail_creds`

## 失败处置

- 删除中途失败 → 继续重试直到删完
