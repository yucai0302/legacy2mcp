# SCHEDULING.md — 夜间调度规则

核心思想：**冲突在入夜前静态预测，而不是合并时被动发现。**

## 一、conflict_scope 声明

每张任务卡必须声明 `conflict_scope`：本任务预计会改动的目录/文件 glob 列表，例如：

```yaml
conflict_scope:
  - "src/billing/**"
  - "tests/billing/**"
```

填写原则：宁大勿小（多声明不坏事，漏声明会出冲突），但也不要无脑写 `**`（那等于放弃并行）。

## 二、分组算法

1. 取 `queue/` 中所有 `status: approved` 的任务卡。
2. 构建重叠图：两张任务卡的 `conflict_scope` 有任何 glob 相交（同 repo 内），则连一条边。
3. 每个**连通分量 = 一条串行链**，链内按 `priority` 排序依次执行。
4. **不同连通分量之间并行**，并行度不超过 BUDGET.md 的全局并行上限。
5. 不同 repo 的任务天然无重叠，永远可并行。

```
任务A scope: src/billing/**   ┐
任务B scope: src/billing/api/** ├─ 连通分量1 → 串行: A → B
任务C scope: src/search/**    ┘─ 连通分量2 ─┐
任务D scope: docs/**           ─ 连通分量3 ─┴─ 三组并行
```

## 三、分支基线

- 队列冻结时刻（夜窗口开始）记录每个 repo 的 `base_branch` HEAD 作为统一 base commit。
- 所有并行任务从同一 base commit 拉 worktree，互不感知对方。
- 串行链内：后一个任务**仍从原 base 拉出**（不依赖前者的产出），保证单任务失败不传染；链的意义只是避免同 scope 并行写冲突。

## 四、合并顺序与冲突预告

- 早晨合并顺序 = 任务卡 `priority` 降序。
- night-runner 在晨间报告中列出「潜在冲突对」（scope 相交的任务集合），人类合并时心中有数，先用工具预演冲突再决定顺序。
- 夜间**不做**任何跨任务合并/rebase。

## 五、优先级与饿死防护

- 同分量内 priority 高的先跑；连续两夜未被执行的任务自动提升一级 priority，避免饿死。
