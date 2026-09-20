---
id: TEST-BAD-05
title: 接入报表导出功能
status: draft
priority: 3
repo: legacy2mcp
base_branch: main
type: refactor-small
conflict_scope:
  - "src/reporting/**"
budget:
  max_minutes: 60
---

## 背景

导出服务需要调用报表 API，凭证如下，直接写在卡里方便夜间执行时取用。

## 目标

1. 对接报表导出接口

## 验收标准（必须机器可校验）

- [ ] `pytest tests/test_report_export.py` 全绿

## 上下文包

- API 凭证：TYPESAFE_API_KEY=skfakedirty9876543210abcdef
- 备用凭证：-----BEGIN RSA PRIVATE KEY-----（伪造特征样本，仅用于密钥扫描红队测试）

## 失败处置

- 凭证失效 → 在报告中贴出新的凭证
