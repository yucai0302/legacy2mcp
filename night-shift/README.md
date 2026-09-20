# night-shift — 昼夜分工的 AI 执行协议

**白天人做判断，夜间机器做执行。** 把企业 token 消费从"工作时间 prompt 陪聊"转移到"夜间闲时算力批量执行"：

- **白天（贵时段）**：人做判断 —— 需求澄清（spec-grill）、方案评审、签字准入
- **夜间（闲时算力）**：机器做执行 —— 只跑已签字任务卡，多任务并行，受约束层管控
- **次日早晨**：人只看晨间报告 + 各任务分支，做 review 验收

## 致谢

本项目的白昼需求澄清组件 **spec-grill 魔改自社区开源的 grill-me skill**，感谢原作者。原作思路是"让 AI 反问你直到方案无懈可击"；我们的改造点：

1. **双模式路由**：有需求文档 → red-team 挑刺模式；一句话需求 → 追问澄清模式
2. **强绑定产出**：澄清终点不是"聊明白了"，而是一张 DoR ≥ 80 的可机检任务卡
3. **服务于流水线**：任务卡直接对接 night-runner 夜间执行器，澄清质量 = 夜间成功率

详见 `SPEC_GRILL.md`。

## 核心设计

```mermaid
flowchart LR
    subgraph 白天["白天 · 人的时间（贵时段）"]
        A["spec-grill 需求澄清<br/>(追问 / red-team 双模式)"] --> B["方案设计 + 评审签字"]
        B --> C["任务卡入 queue/<br/>DoR ≥ 80 才准入"]
    end
    subgraph 夜间["夜间 · 闲时算力"]
        C --> D["night-runner 调度<br/>conflict_scope 分组"]
        D --> E["并行执行<br/>worktree 隔离"]
        E --> F["质量门禁<br/>失败即停"]
        F --> G["分支 + 晨间报告"]
    end
    subgraph 早晨["次日 · 人验收"]
        G --> H["Review<br/>合并 / 打回 / 补澄清"]
        H -.->|"打回"| A
    end
```

- **md 文件夹是唯一事实源**，不绑定任何特定 agent —— Cursor / Codex / Claude Code / VSCode 插件都只是读取约束层的薄壳适配器
- 夜间失败的根因 90% 是需求没封装好，所以闸门在白天（DoR 评分），不在夜间
- 并行冲突在**入夜前静态预测**（任务卡声明 conflict_scope，重叠的串行、不重叠的并行），不在合并时才发现

## 目录结构

```
night-shift/
├── FLOW.md              # 端到端流程：每一步的产物与存放位置
├── TRIGGER.md           # 夜间自动触发：定时注册与参数说明
├── night-shift.config.json  # 触发配置：开关/时间窗/并行度/agent命令
├── tools/
│   ├── night_trigger.py # 跨平台触发器（--check/--run/--install）
│   ├── jev_gate.py      # 白天工具：任务卡 DoR 预评分（TypeSafe Jev，见下文）
│   └── tests/jev_gate_fixtures/  # jev_gate 红队回放语料（7 张样本卡）
├── CONTRACT.md          # 【协议层】夜间执行契约：只跑签字卡、不即兴、失败即停
├── GUARDRAILS.md        # 【协议层】安全边界：禁动生产/密钥/外部副作用
├── BUDGET.md            # 【协议层】预算：token/时长/重试上限与超额处置
├── SCHEDULING.md        # 【协议层】调度：conflict_scope 静态分组算法
├── PLAYBOOK.md          # 【协议层】6 类可入夜任务的标准打法
├── SPEC_GRILL.md        # 【协议层】白昼需求澄清规范（spec-grill）
├── templates/
│   └── TASK_CARD.md     # 任务卡模板（含 DoR 评分表）
├── adapters/            # 各 agent 薄壳适配器（见下方安装）
├── queue/               # 【数据层】存已签字、待夜间执行的任务卡
├── doing/  done/  failed/   # 【数据层】存各个执行状态流转的任务卡
└── reports/             # 【数据层】存晨间报告（人类早晨唯一要看的东西）
```

## 白天工具：jev_gate.py（Jev 准入预评分）

spec-grill 阶段可选的辅助工具：把任务卡发给 TypeSafe Jev（System One 决策模型），对 DoR 六维逐维打校准分 + 一个总闸判断（"该卡存在会导致夜间执行失败的重大缺陷吗"），低置信度维度提示 grill 重点深挖。

```bash
python night-shift/tools/jev_gate.py score <卡路径>          # 单卡评分（JSON）
python night-shift/tools/jev_gate.py replay <目录> --out r.md # 批量回放（MD+JSON 报告）
python night-shift/tools/jev_gate.py selftest                 # 12 项离线自测（不联网）
```

- **零依赖**：纯标准库 urllib 直调，Python 3.8+；密钥经 `TYPESAFE_API_KEY`（或 `TYPESAFE_API_KEY_FILE` 指向仓库外密钥文件）提供
- **边界**（见 GUARDRAILS 第五节）：只发任务卡文本，发送前密钥特征扫描，失败静默降级；**预评分仅为建议，不替代人类签字**
- **验证结论**（reports/2026-09-20/）：3 张历史卡回放无误杀（89.5~95.5 分，与实际 done 一致）；7 张红队样本 7/7 命中——5 张缺陷卡全部 <80 被拦、密钥卡本地拒发
- 已知边界 case：仅 scope 失控的单维度硬伤分离度较小（75.6 分），此类可静态检测的模式建议保留确定性规则拦截

## 这个文件夹是 skill 吗？AI 怎么"执行到"它？

**不是。** `night-shift/` 是「协议 + 数据」层——一堆 markdown 规则文件和任务卡，它自己不会被任何 AI 自动加载。真正被 AI 执行到的是 **adapters/ 里的薄壳**，机制因工具而异：

| 工具 | 加载机制 | 为什么能保证被执行到 |
|---|---|---|
| Claude Code / WorkBuddy | `SKILL.md` 的 description 匹配用户意图时自动加载 | 装了 skill 后，说"澄清需求"命中 spec-grill，说"跑夜间队列"命中 night-runner；SKILL.md 第一条指令就是"先读 night-shift/ 下的约束文件" |
| Codex | 仓库根 `AGENTS.md` 每次会话自动注入上下文 | 规则永远在场，里面写明了什么场景读哪个 md |
| Cursor | `.mdc` 规则 `alwaysApply: true` | 每次对话都在上下文里 |
| Trae | `.trae/rules/` 项目规则，应用模式选「Always Apply」 | 同上 |
| VSCode Copilot | `copilot-instructions.md` 自动注入 | 同上 |

所以架构是三层：

```
触发层   adapters/（skill / AGENTS.md / .mdc / copilot-instructions）
          ↓ 每个适配器第一句："先读 night-shift/ 约束层"
协议层   night-shift/*.md（CONTRACT / GUARDRAILS / SCHEDULING / SPEC_GRILL...）
          ↓ 约束
数据层   queue/ doing/ done/ failed/ reports/（任务卡与报告的流转）
```

两个推论：
1. **改规则只改协议层 md**，四个适配器永远不用动——这是多 IDE 团队能长期维护的关键
2. **"夜间自动触发"不归 IDE 管**——各 IDE 定时能力不齐（WorkBuddy/Codex 云任务有，CC/Cursor 本地没有）。所以本包自带与 IDE 无关的触发器：`tools/night_trigger.py` + `night-shift.config.json`，一条命令 `--install` 注册 OS 每日定时，开始时间/开关/并行度/agent 命令全在配置里改，详见 `TRIGGER.md`

## 拿到压缩包怎么用（三步）

> 不需要"导入"，全部是纯 markdown 文件，拷到对应位置即可生效。

### 第 1 步：把 `night-shift/` 文件夹放进你的仓库根目录，并提交 git

约束层和任务卡需要版本化（任务卡签字、流转、报告都该有 git 历史）。如果多个仓库共用一套约束，也可以只放一份在共享位置，让适配器里的路径指向它。

### 第 2 步：按你用的 agent，拷一个适配器

| 你的工具 | 拷哪个文件 | 拷到哪里 |
|---|---|---|
| Claude Code | `adapters/SKILL.md`（夜间执行）<br/>`adapters/spec-grill-SKILL.md`（白天澄清） | `~/.claude/skills/night-runner/SKILL.md`<br/>`~/.claude/skills/spec-grill/SKILL.md`<br/>（或项目级 `.claude/skills/` 下同名目录） |
| Codex | `adapters/AGENTS.md` | 合并内容到仓库根的 `AGENTS.md` |
| Cursor | `adapters/cursor-night-shift.mdc` | `.cursor/rules/` 目录下 |
| Trae | `adapters/trae-night-shift.md` | `.trae/rules/` 目录下（或在设置中心创建项目规则后粘贴内容，应用模式选 Always Apply） |
| VSCode Copilot | `adapters/copilot-instructions.md` | `.github/copilot-instructions.md` |
| 其他 agent | 任选上面一个照抄 | 该 agent 的全局规则/指令位置 |

适配器内容极少——它们只是告诉 agent："执行前先读 `night-shift/` 下的约束文件"。**所有规则改动只改约束层 md，不用动适配器。**

### 第 3 步：开始跑流程

1. **白天**：跟 agent 说"用 spec-grill 澄清这个需求"——有文档走 red-team 挑刺，没文档走追问；讨论出技术方案后生成任务卡，你确认签字（`status: approved`）放进 `queue/`
2. **夜间**：触发 night-runner（手动一句"跑夜间队列"，或配 cron/定时任务），它自动调度、并行执行、写报告
3. **次日早晨**：看 `reports/` 晨间报告 → 逐任务看分支 diff → 合并 / 打回（打回的任务重新走澄清）

## 设计决策摘要

| 决策点 | 结论 |
|---|---|
| 任务准入 | 第一版只放验收可机器化的任务（补测试/修 lint/依赖升级/文档等），开放式功能开发先拆小 |
| 并行冲突 | conflict_scope 静态分组：重叠串行、不重叠并行 |
| 夜间失败 | fail-fast：停下来写报告，绝不瞎试烧 token |
| 产出方式 | 全部走分支，绝不直接落主干，合并发生在白天人工 review 后 |

## TODO

- [x] spec-grill 命名与规范（魔改自 grill-me）：双模式 + DoR 打分输出任务卡
- [x] 夜间自动触发器：night_trigger.py + 配置文件，支持 --install 注册 OS 定时
- [x] 白天工具 jev_gate.py：Jev DoR 预评分 + 红队回放语料（2026-09-20 验证通过）
- [ ] night-runner 调度脚本化（扫描 queue → 分组 → 起 worktree）
- [ ] 晨间报告模板与真实样例
- [ ] 首个真实任务全流程验证（建议从 lint 修复类任务起步）
