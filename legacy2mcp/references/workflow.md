# 六阶段操作手册

每个阶段：目标 → 命令 → 产物 → 通过标准（gate）。不达到通过标准不得进入下一阶段。

## P0 勘察 Onboard

- **目标**：知道这是什么系统、多大、从哪入口。
- **命令**：`python scripts/repo_scan.py <repo_root> --out .legacy2mcp/repo-profile.json`
- **产物**：`repo-profile.json`（语言、框架、入口点、规模、建议策略）
- **通过标准**：能回答三句话——"这是什么技术栈的系统"、"对外入口主要是 HTTP/任务/CLI/消息 中的哪些"、"规模是否需要强制模块优先"。
- 规模阈值：文件 > 2000 或 LOC > 30 万 → 强制模块优先；任何规模都禁止一次性读全仓。

## P1 模块地图 Map

- **目标**：把仓库切成人类能指认的业务模块，让人选定改造范围。
- **做法**：
  1. 读 repo-profile 的入口点聚类 + 顶层目录 + 构建文件（pom/gradle/package.json/go.mod 的 module 划分）。
  2. 每个模块写一句**业务语言**职责（给非技术领导也能看懂），标注规模与依赖。
  3. `python scripts/validate_ir.py module-map .legacy2mcp/module-map.json --json`
  4. `python scripts/render_review.py --mode map .legacy2mcp/module-map.json --out .legacy2mcp/map.html --open`
- **产物**：`module-map.json` + `map.html`
- **通过标准（人工 gate #1）**：用户在 map.html 勾选模块并导出（或直接改 JSON 的 `selected`）。**没拿到选择结果就停下等待。**
- 引导话术：建议用户首期选 1~3 个最核心、读多写少的模块试点，不要全选。

## P2 能力抽取 Extract

- **目标**：每个选中模块产出能力清单 IR。
- **做法**：严格按 `module-analysis.md`。每模块完成后立即校验：
  `python scripts/validate_ir.py capabilities .legacy2mcp/capabilities.json --json`
- **产物**：`capabilities.json`（多模块时一个文件，按 `module` 字段分组）
- **通过标准**：校验 0 error；每条能力有 `source`；`suggestedExposure` 有理由；`confidence: low` 条目 ≤ 20%，且已在对话中逐条向用户求证过。
- **节奏**：一次一个模块，做完向用户简报一次（发现了几个能力、几个低置信点），再开下一个。

## P3 人工 Review

- **目标**：人类确认"哪些能力对外、以什么方式对外"。
- **命令**：`python scripts/render_review.py --mode capabilities .legacy2mcp/capabilities.json --out .legacy2mcp/review.html --open`
- **产物**：用户在页面点"导出改造计划"得到 `retrofit-plan.json`，保存到 `.legacy2mcp/`。
- **通过标准（人工 gate #2）**：`python scripts/validate_ir.py plan .legacy2mcp/retrofit-plan.json --json` 通过；`approved` 能力 ≥ 1。
- 打回处理：问清每条 rejected 的原因 → 定点改 IR → 重渲染。最多两轮，之后升级给用户决策。

## P4 生成 Generate

- **目标**：产出独立 MCP 适配层项目。
- **命令**：`python scripts/scaffold_mcp.py .legacy2mcp/retrofit-plan.json --lang python --out mcp-adapter/`
  - `--lang python|typescript` 直接生成；Java 走 `mcp-patterns.md` 手工模式。
- **原则**：
  - 默认**不改遗留系统一行代码**，适配层独立部署。
  - 每个 tool 的 docstring = 业务描述 + 参数约束 + 判断逻辑摘要 + 源码出处（`file:lines`）。
  - 适配 stub 按 `integration` 生成对应骨架，连接信息（URL/库表/类路径）留 `TODO(<capability-id>)`，禁止编造。
- **产物**：`mcp-adapter/` 完整项目。

## P5 验证 Verify

- **目标**：证明生成的 MCP Server 真的能被 agent 挂载调用。
- **步骤**：
  1. `python scripts/validate_ir.py plan .legacy2mcp/retrofit-plan.json --json`
  2. 跑生成的 selftest：`cd mcp-adapter && python server.py --selftest`（TS: `npm run selftest`）——校验每个 tool 的 schema 可序列化、server 可启动。
  3. 引导用户真实挂载一次：MCP Inspector（`npx @modelcontextprotocol/inspector python server.py`）或他的 coding agent。
  4. 写交付报告（Markdown）：能力数、暴露方式、验证回执、TODO 清单、建议的下一步（填连接信息 → 联调 → 加鉴权）。
- **通过标准**：selftest 全绿；至少一个 tool 在真实 MCP 客户端里 `list_tools` 可见。

## 断点续作

`.legacy2mcp/` 就是全部状态。任何时刻中断后重新进入：先 `ls .legacy2mcp/`，读到哪个 JSON 就从对应阶段继续，不要从头再来。
