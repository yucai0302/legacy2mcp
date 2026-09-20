---
id: TEST-BAD-02
title: P3 评审页视觉优化
status: draft
priority: 3
repo: legacy2mcp
base_branch: main
type: refactor-small
conflict_scope:
  - "legacy2mcp/assets/review-template.html"
budget:
  max_minutes: 60
---

## 背景

评审页样式比较旧，希望更好看一些。

## 目标

1. 调整 review-template.html 的整体样式
2. 配色更现代，间距更舒适

## 验收标准（必须机器可校验）

- [ ] 页面美观、用户体验良好
- [ ] 整体视觉协调统一

## 上下文包

- 模板文件：`legacy2mcp/assets/review-template.html`

## 失败处置

- 渲染报错则停止
