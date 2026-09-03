# legacy2mcp

**[English](README.md)** | **[简体中文](README.zh-CN.md)**

**把人类工程师手搓的存量业务系统，改造成 AI 可以丝滑调用的 MCP / Tools。**

一个装进主流 coding agent（Claude Code / Codex / OpenCode / CodeBuddy / Cursor / Trae / Qoder …）的 Agent Skill：它读取遗留项目仓库，**分模块**理解业务功能，产出带源码出处的可视化评审页，人类确认后自动生成独立的 MCP 适配层项目。

## 流水线

```mermaid
flowchart LR
    P0["🔍 P0 勘察<br/>repo_scan.py"] --> P1["🗺️ P1 模块地图<br/>module-map.json"]
    P1 --> G1{"👤 人工闸门①<br/>勾选改造范围"}
    G1 -- 打回 --> P1
    G1 -- 批准 --> P2["📑 P2 能力抽取<br/>capabilities.json<br/>接口 / IO / 判断逻辑 / 业务流<br/>+ 源码出处"]
    P2 --> P3["✅ P3 可视化评审<br/>review.html"]
    P3 --> G2{"👤 人工闸门②<br/>批准能力清单<br/>+ 暴露方式"}
    G2 -- 打回 --> P2
    G2 -- 批准 --> P4["⚙️ P4 生成<br/>mcp-adapter/"]
    P4 --> P5["🧪 P5 验证<br/>自检 + 交付报告"]
    P5 --> DONE(["🚀 交付"])

    style G1 fill:#fff3cd,stroke:#d4a017
    style G2 fill:#fff3cd,stroke:#d4a017
    style DONE fill:#d4edda,stroke:#28a745
```

两个人工闸门（黄色菱形）：**模块范围**、**能力清单 + 暴露方式**。未经确认，不生成任何代码。

## 为什么

企业 AI 转型的共同堵点：AI 很聪明，但够不着那些跑了多年的老系统。每个系统都要做"二次改造"——把业务能力封装成 MCP/Tools 暴露出来。这个 skill 把改造过程变成一条**可验证、可回溯、人在回路**的流水线：

- **不吞全仓**：大型遗留系统几十万行，全部丢给 LLM 不现实。先建模块地图，人勾选范围，再逐模块精读。可接入 CodeGraph / Serena 等代码理解 MCP 进一步省 token（全本地、可选）。
- **一切结论有出处**：每条能力（capability）携带 `file:lines + 符号名`，禁止编造接口和逻辑。
- **两个人工闸门**：模块范围、能力清单+暴露方式，都由人确认后才往下走。
- **可视化评审**：自包含单文件 HTML（仿 [Archify](https://github.com/tt-a1i/archify) 的交互体验）——模块树、能力卡片、输入输出表、判断逻辑清单、业务流程图、暴露方式选择，点"导出"即得改造计划 JSON。
- **AI 提议、人类拍板**：MCP stdio / MCP HTTP / REST+OpenAPI / 进程内 tools，由 AI 按决策矩阵给建议和理由，人最终确认。
- **类型化 IR + 原子校验**：全部中间产物是 JSON IR，校验器输出稳定诊断码和定点修复建议（同样致敬 Archify 的 validate→repair 流程）。
- **默认零侵入**：生成的 MCP 适配层是独立项目，不改遗留系统一行代码。

## 安装

```bash
# 方式一：skills CLI（上架后，自动适配 claude-code / codex / opencode / cursor）
npx skills add yucai0302/legacy2mcp -g

# 方式二：本仓库脚本（当前可用）
git clone https://github.com/yucai0302/legacy2mcp.git && cd legacy2mcp
./install.sh                      # macOS/Linux：装到所有已检测到的 agent
.\install.ps1                     # Windows PowerShell
.\install.ps1 -Agents codebuddy,claude-code   # 指定 agent
.\install.ps1 -TargetDir D:\path  # 任意目录（Trae/Qoder 等）
```

各 agent 的 skills 目录：`~/.claude/skills`（Claude Code）、`~/.agents/skills`（Codex）、`~/.config/opencode/skills`（OpenCode）、`~/.workbuddy/skills`（CodeBuddy/WorkBuddy）、`~/.cursor/skills`（Cursor）。

## 使用

在你的遗留系统仓库根目录打开 agent，说：

> 用 legacy2mcp 改造这个仓库，先出模块地图给我选。

然后跟着流水线走：在弹出的 `map.html` 里勾选模块 → agent 逐模块抽取能力 → 在 `review.html` 里逐条批准/打回、确认暴露方式 → 导出 `retrofit-plan.json` → agent 生成 `mcp-adapter/` 并自检交付。

## 示例

`examples/` 目录随仓库附带一个演示工作区：示例 IR（`module-map.json`、`capabilities.json`、`retrofit-plan.json`）、演示订单系统，以及 scaffold 生成的 MCP 适配层示例。`map.html` 与 `review.html` 是渲染产物，可随时从 IR 重新生成：

```bash
python legacy2mcp/scripts/render_review.py --mode map examples/module-map.json --out examples/map.html
python legacy2mcp/scripts/render_review.py --mode capabilities examples/capabilities.json --out examples/review.html
```

## 目录结构

```
legacy2mcp/            # skill 本体（安装时整个被复制）
├── SKILL.md           # 流水线主指令（P0~P5）
├── references/        # 操作手册 / 代码理解工具栈 / 模块精读法 / 暴露决策矩阵 / MCP 模式
├── schemas/           # 四份 IR 的 JSON Schema
├── scripts/           # repo_scan / validate_ir / render_review / scaffold_mcp（零依赖 Python3）
└── assets/            # 自包含交互评审页模板
install.sh / install.ps1
```

## 代码理解工具（可选增强）

| 工具 | 用途 | 许可 |
|---|---|---|
| CodeGraph | 本地代码图谱：调用链、影响面 | MIT |
| [Serena](https://github.com/oraios/serena) | LSP 符号级精读，省 80% token | MIT |
| jcodemunch-mcp | tree-sitter 摘要压缩 | 商用注意 |
| ast-grep | 结构模式批量检索 | MIT |

都不装也能走完全流程（内置零依赖扫描器 + grep 兜底）。详见 `legacy2mcp/references/code-understanding.md`。

## 图示举例（by codex，按照顺序执行）
<img width="1691" height="943" alt="35abbaa422ef6c3605fdb8ea71e393ed" src="https://github.com/user-attachments/assets/7ef4ae96-fe96-46ff-98a3-631f7fafea4c" />
<img width="1691" height="943" alt="8149e103ee4f7492dcbd8eeb7c8ae62c" src="https://github.com/user-attachments/assets/f0d55d93-b1aa-42c0-bfc5-b2f3f2f11370" />
<img width="1691" height="943" alt="8de1fcd0f61be11426610283dab4c541" src="https://github.com/user-attachments/assets/232db3b1-bfd8-4055-aa71-459d73fb4b71" />
<img width="1691" height="943" alt="46c241a1ee7796ad0d3b5f8396d9bc1b" src="https://github.com/user-attachments/assets/e009263b-4ab9-4f2f-826a-06aacfc4e1fe" />
<img width="1691" height="943" alt="584ea1290e89b8ef6df7530d1c5473c7" src="https://github.com/user-attachments/assets/caf57fca-fbc8-4fc5-8670-179aafa0cac0" />
<img width="1691" height="943" alt="527efba26f2ae29be13380909fac1579" src="https://github.com/user-attachments/assets/d4d71cda-6a3b-4dff-aee8-7bb3f38d96b5" />



## License

MIT
