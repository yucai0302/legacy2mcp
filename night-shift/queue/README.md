# queue/ — 待夜间执行的任务卡

## 流转规则

```
draft（spec-grill 产出，未签字）
  → 人签字改 status: approved，文件移入本目录
  → 夜间 night-runner 取走，移入 doing/<task-id>/
  → 执行结束：done/（验收全过）或 failed/（失败/超额/blocked）
  → 次日早晨人类 review done/，合并或打回
```

- 本目录放 `status: draft` 和 `status: approved` 的任务卡；night-runner 只拾取 approved，draft 一律跳过
- 打回的任务卡改回 draft 也放回这里，重新走 spec-grill 补澄清
- 任务卡模板见 `../templates/TASK_CARD.md`，DoR ≥ 80 才允许放入
- 调度与并行规则见 `../SCHEDULING.md`
