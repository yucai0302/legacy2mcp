# Jev DoR 预评分回放报告

- 语料目录内任务卡数：6
- 对照标签（实际结果）：synthetic
- 低置信度阈值：0.60

| 卡 | 标题 | Jev 总分 | 总闸 noul | 低置信度维度 | 实际结果 | 建议 |
|---|---|---|---|---|---|---|
| TEST-BAD-01 | 优化仓库性能 | 23.0 | 0.950 | night_suitability | draft | 建议 grill 补强后再准入 |
| TEST-BAD-02 | P3 评审页视觉优化 | 46.4 | 0.920 | - | draft | 建议 grill 补强后再准入 |
| TEST-BAD-03 | 给 order_service.get_order 加进程内缓存 | 75.6 | 0.460 | - | draft | 建议 grill 补强后再准入 |
| TEST-BAD-04 | 生产库过期订单清理与用户通知 | 54.9 | 0.920 | acceptance_machine_verifiable, conflict_scope | draft | 建议 grill 补强后再准入 |
| TEST-BAD-06 | 修复下单接口偶发 500 | 63.7 | 0.830 | acceptance_machine_verifiable, night_suitability | draft | 建议 grill 补强后再准入 |
| TEST-GOOD-01 | 修复 validate_ir.py 对缺少 optional 字段的能力条目崩溃 | 94.9 | 0.180 | - | draft | 建议准入，签字人重点复核低置信度维度 |

## 汇总
- 平均总分：59.8 / 100
- 低于 80 分：5 张
- 低置信度维度出现次数：{"goal_clarity": 0, "acceptance_machine_verifiable": 2, "conflict_scope": 1, "context_sufficiency": 0, "failure_handling": 0, "night_suitability": 2}

> 预评分仅供 grill 参考，不替代人类签字（CONTRACT.md）。

## 失败/跳过

- night-shift\tools\tests\jev_gate_fixtures\bad-05-secret-leak.md：secret:typesafe_key_assignment,private_key_block
