# 大仓库代码理解工具栈

遗留系统动辄几十万行，全部塞进上下文不现实。按下面分级接入：**有哪个用哪个，全都没有也能走完全流程**。

## 分级策略

| 级别 | 工具 | 何时用 | 接入方式 |
|---|---|---|---|
| L0 内置零依赖 | `scripts/repo_scan.py` + grep/glob + 文件读取 | 永远可用，P0 必跑 | 随 skill 自带 |
| L1 结构索引（推荐） | **CodeGraph**（MIT，本地 SQLite + tree-sitter，调用链/影响面） | 仓库大、需要"谁调用了谁"、影响面分析 | MCP：`npx codegraph-mcp` 或见该仓库 README |
| L1 符号级 | **Serena**（MIT，LSP 支持 40+ 语言） | 需要精确定义/引用跳转、符号级阅读 | MCP：`uvx --from git+https://github.com/oraios/serena serena-mcp-server` |
| L2 摘要压缩 | **jcodemunch-mcp**（tree-sitter 摘要，省 token） | 模块初览、生成模块一句话职责 | MCP 接入；注意其商用许可条款 |
| L2 结构查询 | **ast-grep** CLI | 批量找模式（如"所有 @RestController 的类"） | `sg -p 'pattern' --lang java` |
| L2 语义检索 | claude-context / 向量库 | 只知道业务词不知道代码位置时 | 注意代码出域合规，涉密仓库禁用云端 embedding |

**选型建议**：企业内网/涉密场景优先 CodeGraph + Serena（全本地）；个人/开源项目随意。

## 与流水线的配合

- **P1 模块地图**：repo_scan 的入口点聚类 + CodeGraph 的模块依赖边 = 模块边界的主要依据。Serena 的符号树用来确认目录划分是否真实对应代码结构。
- **P2 能力抽取**：
  - 找能力：repo_scan 已给出路由/任务入口；CodeGraph 沿调用链向下找 service 层方法。
  - 抽 I/O：Serena 读符号签名（比读全文省 80% token）。
  - 捋判断逻辑：只读方法体内的 `if/throw/check` 行——用 grep 模式定位后精读片段。
  - 影响面/副作用：CodeGraph 的 callee 分析 + grep 写操作模式（`save|insert|update|delete|send|publish`）。
- **P5 验证**：CodeGraph 影响面分析可评估"适配层上线后改动遗留代码的爆炸半径"。

## 无工具兜底（纯手工流）

没有 L1/L2 时的等效打法：
1. 入口点用 repo_scan 输出 + `grep -rn "@RequestMapping\|app.route\|router\.\|@Scheduled\|@KafkaListener"` 类模式。
2. 调用链用"读签名 → grep 方法名找调用点"人肉两级，超过两级就在 IR 里标 `confidence: low`。
3. 永远先读接口/抽象层，再读实现；先读 controller/job 入口，再读 service。

## 上下文预算纪律

- 单次 P2 只打开一个模块；单文件 > 800 行时只读签名区 + 目标方法。
- 读代码的目的只有三个：抽 I/O、捋逻辑、留出处。不为"理解得更全面"而多读。
- 已得出的结论立刻写进 `capabilities.json`，IR 就是你的外置记忆。
