# TRIGGER.md — 夜间自动触发

适配器保证"被触发后按规矩做"，本文档解决"**谁来到点触发**"。

## 先说现实：各 IDE 的定时能力不齐

| 工具 | 内建定时？ | 结论 |
|---|---|---|
| WorkBuddy | 有（自动化/定时任务） | 可直接配一条定时任务，prompt 写"执行 night-shift 夜间队列" |
| Codex 云任务 | 有（scheduled tasks） | 可配，但跑在云端，需仓库与约束层都在云侧可用 |
| Claude Code | 无内建 cron | 用本目录的触发器挂 OS 计划任务 |
| Cursor | 无通用定时 | 同上 |

所以本包提供**与 IDE 无关的统一触发器**：`tools/night_trigger.py`（跨平台、零依赖，只需 Python 3.8+），挂到 OS 计划任务或 CI 定时上即可。

## 配置（所有参数都在这里改）

`night-shift.config.json`：

| 参数 | 说明 | 默认 |
|---|---|---|
| `enabled` | 夜间跑总开关（false 则到点也不执行） | true |
| `window_start` | 夜窗口开始时间（定时任务也按它注册） | "22:00" |
| `window_end` | 夜窗口结束时间（支持跨零点） | "07:00" |
| `queue_freeze_time` | queue 冻结时间（确定今夜 base commit） | "18:00" |
| `max_parallel` | 最大并行任务数（传给调度参考） | 4 |
| `agent_command` | 实际执行的命令，换 agent 改这里（claude / codex / cursor-agent 等 CLI） | claude -p "..." |
| `dry_run` | true 时只打印不执行，用于验证配置 | false |

时间均按**本机本地时间**解释。

## 常用命令

```bash
# 看看配置对不对、现在在不在窗口内
python tools/night_trigger.py --check

# 注册每日定时任务（Windows 直接写入任务计划程序；Mac/Linux 打印 cron 行）
python tools/night_trigger.py --install

# 手动补跑（白天调试，无视窗口）
python tools/night_trigger.py --run --force

# 移除定时任务（Windows）
python tools/night_trigger.py --uninstall
```

典型调整场景：

- **改开始时间** → 改 `window_start` 后重新 `--install`（/F 覆盖旧任务）
- **今晚暂停** → `enabled` 改 false，明晚再改回来；或直接 `--uninstall`
- **换 agent** → 改 `agent_command`，例如换成 `codex exec "..."` 或你们企业网关的 CLI

## 方式二：CI 定时（GitHub Actions 示例）

如果不想维护一台常开的机器，用仓库 CI 的定时工作流（注意：UTC 14:00 = 北京时间 22:00）：

```yaml
# .github/workflows/night-shift.yml
name: night-shift
on:
  schedule:
    - cron: "0 14 * * *"   # 每天 22:00 北京时间
  workflow_dispatch:        # 允许手动补跑
jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run night queue
        run: python night-shift/tools/night_trigger.py --run --force
      - name: Push branches and reports
        run: |
          git config user.name "night-shift-bot"
          git config user.email "bot@example.com"
          git add night-shift/reports night-shift/done night-shift/failed
          git commit -m "night-shift reports $(date +%F)" || true
          git push origin HEAD --with-lease || true
```

CI 方式的好处是天然有日志和通知；限制是runner 时长配额与凭证管理，按企业基建选择。

## 安全提醒

- `agent_command` 里如需 `--dangerously-skip-permissions` 之类的无人值守参数，**务必确认 GUARDRAILS.md 已按团队红线收紧**——跳过交互确认后，约束层 md 就是唯一防线
- 触发日志在 `reports/logs/YYYY-MM-DD_trigger.log`，agent 自身的晨间报告在 `reports/YYYY-MM-DD/`，两者配合排查
