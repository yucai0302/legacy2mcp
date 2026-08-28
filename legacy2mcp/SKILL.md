---
name: legacy2mcp
description: 把人类工程师手搓的存量业务系统改造为 AI 可调用的 MCP/Tools。面向大型遗留代码仓库，按"勘察 → 模块地图 → 可视化选择 → 逐模块能力抽取（接口/输入输出/判断逻辑/业务流）→ 人工 Review → 生成 MCP Server → 验证交付"的分阶段流水线工作，全程类型化 JSON IR + 原子化校验 + 可修复诊断。当用户要求"给老系统做 AI 改造 / 把业务系统封装成 MCP 或 tools / 让 AI 能调用过去的系统 / legacy system to MCP"时使用。
---

# legacy2mcp — 遗留业务系统 → AI 可调用能力 改造流水线

你不是在"随便写几个工具"，而是在执行一条**可验证、可回溯、人在回路**的改造流水线。
所有中间产物都是类型化 JSON IR，存放在目标仓库的 `.legacy2mcp/` 目录下，可 diff、可 review、可重跑。

## 核心原则（不可违反）

1. **分模块，不吞全仓**。大仓库绝不允许"全部读一遍"。先建模块地图，让人选定范围，再逐模块深入。上下文预算优先靠工具（见 `references/code-understanding.md`）。
2. **一切结论必须有源代码出处**。每个能力（capability）必须携带 `source: {file, lines, symbol}`。禁止编造接口、参数或判断逻辑。找不到就标记 `confidence: low` 并在 Review 页中高亮。
3. **人在回路（Human-in-the-loop）**。两个阶段必须人工确认：①模块选择；②能力清单 + 对外暴露方式。未确认前不得生成代码。
4. **校验先于交付**。任何 IR 交给人类或进入下一阶段前，必须跑 `scripts/validate_ir.py`；失败时按诊断码做**定点修复**，最多两轮，禁止整体重写。
5. **AI 提议，人类拍板**。对外暴露方式（MCP stdio / MCP HTTP / REST+OpenAPI / 进程内 tools）由你按 `references/exposure-decision.md` 的决策矩阵给出建议与理由，最终由人在 Review 页确认。

## 流水线总览

```
P0 勘察 Onboard      repo_scan.py            → .legacy2mcp/repo-profile.json
P1 模块地图 Map       agent 分析 + 人工选模块   → .legacy2mcp/module-map.json  (+ map.html)
P2 能力抽取 Extract   逐模块精读               → .legacy2mcp/capabilities.json (+ flows)
P3 人工 Review       render_review.py        → review.html → 人导出 retrofit-plan.json
P4 生成 Generate      scaffold_mcp.py         → mcp-adapter/ 项目（MCP Server + 适配层）
P5 验证 Verify        validate + selftest     → 交付报告（含验证回执）
```

每个阶段的详细操作手册见 `references/workflow.md`，遇到具体问题先查它。

---

## P0 勘察（Onboard）

```bash
python scripts/repo_scan.py <repo_root> --out .legacy2mcp/repo-profile.json
```

脚本零依赖，输出：语言分布、框架/构建系统、入口点候选（HTTP 路由、定时任务、CLI、消息消费）、规模评估、建议策略。
- 文件数 > 2000 或代码行 > 30 万：**强制模块优先策略**，P2 每次只处理 1 个模块。
- 若环境已装代码理解 MCP（CodeGraph / Serena / jcodemunch 等），按 `references/code-understanding.md` 接入，能显著节省 token；没装就用脚本 + grep，一样可以走完流程。

## P1 模块地图（Module Map）

基于 repo-profile + 目录结构 + 入口点，产出 `module-map.json`（schema 见 `schemas/module-map.schema.json`）：
- 每个模块：`id / name / path / 职责一句话 / 入口点列表 / 依赖模块 / 规模 / 业务域猜测`
- 然后渲染可视化地图让人勾选范围：

```bash
python scripts/render_review.py --mode map .legacy2mcp/module-map.json --out .legacy2mcp/map.html --open
```

把 map.html 交给用户：**"请勾选本次要改造的模块"**。用户也可直接改 JSON 里的 `selected: true/false`。
未拿到选择结果前，停止，不要进入 P2。

## P2 能力抽取（Capability Extraction）

对每个 `selected: true` 的模块，按 `references/module-analysis.md` 的方法论精读，产出/追加 `capabilities.json`（schema 见 `schemas/capabilities.schema.json`）。每个能力必须包含：

| 字段 | 说明 |
|---|---|
| `name` / `description` | 给非技术人员也能看懂的业务语言描述 |
| `source` | 文件、行范围、符号名 —— 可回溯的铁证 |
| `inputs[]` / `outputs[]` | 参数名、类型、必填、约束、业务含义 |
| `logic[]` | 判断逻辑清单：校验规则、分支条件、权限检查、异常处理（逐条引用代码行） |
| `sideEffects[]` | 写库 / 发消息 / 调外部接口 / 文件操作 —— 决定风险等级 |
| `flow` | （有业务流程时）步骤序列 IR，Review 页会渲染成流程图 |
| `suggestedExposure` / `exposureRationale` | 你建议的对外方式 + 理由（决策矩阵） |
| `integration` | 建议的调用路径：in-process / http / cli / db-readonly |
| `risk` / `confidence` | 风险等级 / 你对结论的置信度 |

每完成一个模块就跑一次校验：

```bash
python scripts/validate_ir.py capabilities .legacy2mcp/capabilities.json --json
```

** token 纪律**：一个模块读不完的，先入口后枝叶，先签名后实现；判断逻辑只读关键分支，不抄全文。

## P3 人工 Review

```bash
python scripts/render_review.py --mode capabilities .legacy2mcp/capabilities.json --out .legacy2mcp/review.html --open
```

Review 页是自包含 HTML（可发给别人看）：左侧模块树、中间能力卡片（输入输出表、判断逻辑、业务流图、源码出处）、每项可选暴露方式、批准/打回。用户在页面上点 **"导出改造计划"** 得到 `retrofit-plan.json`，放回 `.legacy2mcp/`。

- 被打回（rejected）的能力：问清原因，定点修订 IR，重新渲染，**最多两轮**。
- `confidence: low` 的条目必须在对话里主动逐条向人类求证，不许蒙混。

## P4 生成（Generate）

拿到 `retrofit-plan.json` 后：

```bash
python scripts/scaffold_mcp.py .legacy2mcp/retrofit-plan.json --lang python --out mcp-adapter/
```

生成一个**独立的适配层项目**（默认不改遗留系统本体）：MCP Server（FastMCP / TS SDK / Java 模式见 `references/mcp-patterns.md`）+ 每个已批准能力一个 tool + 适配层 stub（按 `integration` 类型生成 in-process import / HTTP client / CLI 调用 / 只读 SQL 骨架）+ 每个 tool 的 docstring 里完整保留业务描述、参数约束、判断逻辑摘要、源码出处。

## P5 验证（Verify）

1. `python scripts/validate_ir.py plan .legacy2mcp/retrofit-plan.json --json` —— 计划必须先合法。
2. 生成的 server 自带 `--selftest`：列出全部 tools、对每个 tool 做参数 schema 自检。必须跑通。
3. 建议用户用 MCP Inspector（`npx @modelcontextprotocol/inspector`）或目标 coding agent 实际挂载调用一次。
4. 交付报告：批准能力数 / 暴露方式分布 / 验证回执 / 遗留 TODO（stub 里需要人填的真实连接信息）清单。

---

## 失败与修复纪律

- 所有脚本支持 `--json`，输出稳定诊断码（如 `L2M-E103 missing source.file`）。读 `diagnostics[]`，只改它点名的字段。
- 两轮定点修复仍失败：停下来向用户报告卡点，不要扩大改动面。
- 任何阶段用户说"先到这里"：把 `.legacy2mcp/` 现状总结成 Markdown 交接说明即可，IR 本身就是进度。

## 参考文件索引

- `references/workflow.md` — 六阶段操作手册（命令、产物、通过标准）
- `references/code-understanding.md` — 大仓库代码理解工具栈（CodeGraph / Serena / jcodemunch / ast-grep 分级接入）
- `references/module-analysis.md` — 单模块精读方法论（找能力、抽 I/O、捋判断逻辑、画业务流）
- `references/exposure-decision.md` — 对外暴露方式决策矩阵
- `references/mcp-patterns.md` — Python / TypeScript / Java MCP Server 封装模式与安全清单
- `schemas/` — 全部 IR 的 JSON Schema
