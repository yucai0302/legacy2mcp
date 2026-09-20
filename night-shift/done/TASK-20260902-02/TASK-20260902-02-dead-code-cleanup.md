---
id: TASK-20260902-02
title: 全仓库死代码清理（代码内可直接删，文件级删除仅限 examples 生成物）
status: done
archived_at: 2026-09-02
result_commit: c3dff81 (night/TASK-20260902-02)
result_report: night-shift/reports/2026-09-02/TASK-20260902-02.md
priority: 2
repo: legacy2mcp
base_branch: main
type: refactor-small
conflict_scope:
  - "legacy2mcp/**"
  - "examples/**"
  - "README.md"
  - "README.zh-CN.md"
budget:
  max_minutes: 90
  max_retries: 2
approver: liuchang
approved_at: 2026-09-02
---

## 背景

仓库经过多轮迭代，可能残留未使用的函数/变量/导入、模板中未使用的 CSS 规则与 JS 分支、无用注释块，以及可随时再生成的渲染产物（examples/map.html、examples/review.html 是 render_review.py 的生成物）。夜间做批量清理，用脚本回归兜底保证不破坏行为。

## 目标

1. **代码内死代码直接删**：全仓搜索无引用的函数/变量/导入、`review-template.html` 之外的未使用 CSS/JS、无用注释块。判定证据（搜索命令与结果摘要）记入报告
2. **删除渲染生成物**：`examples/map.html`、`examples/review.html`；在 README.md 与 README.zh-CN.md 的 examples 说明处各补一行重生成命令（`python legacy2mcp/scripts/render_review.py --mode map examples/module-map.json --out examples/map.html` 及 capabilities 等价命令）
3. **其他整文件级删除候选只写清单**：文件路径 + 判定证据列入报告「待人类确认」清单，**禁止执行删除**
4. 明确不清理对象：`night-shift/**`（协议约束层，唯一事实源）、`.trae/**`、`legacy2mcp/assets/review-template.html`（归 TASK-20260902-01 独占，避免合并冲突）、`examples/` 下的全部 JSON（demo IR，留作渲染测试输入）

## 验收标准（必须机器可校验）

- [ ] 脚本回归全绿（全部用临时目录输出）：
  - `python legacy2mcp/scripts/repo_scan.py examples/demo-order-system --out <tmp>/repo-profile.json --json` → `ok: true`
  - `python legacy2mcp/scripts/validate_ir.py module-map examples/module-map.json --json` → `ok: true`
  - `python legacy2mcp/scripts/validate_ir.py capabilities examples/capabilities.json --json` → `ok: true`
  - `python legacy2mcp/scripts/validate_ir.py plan examples/retrofit-plan.json --json` → `ok: true`
  - `python legacy2mcp/scripts/render_review.py --mode map examples/module-map.json --out <tmp>/map.html --json` → `ok: true`
  - `python legacy2mcp/scripts/render_review.py --mode capabilities examples/capabilities.json --out <tmp>/review.html --json` → `ok: true`
  - `python legacy2mcp/scripts/scaffold_mcp.py examples/retrofit-plan.json --lang python --out <tmp>/mcp-adapter` → exit 0
- [ ] `git diff --numstat`：除 README.md / README.zh-CN.md 外，所有文件新增行数 = 0（纯删减）
- [ ] `git diff --name-status` 中 D 状态文件 ⊆ { `examples/map.html`, `examples/review.html` }
- [ ] `git diff --name-status` 中不出现 `night-shift/`、`.trae/`、`legacy2mcp/assets/review-template.html` 前缀文件

## 改动边界

- 允许：`legacy2mcp/scripts/**`、`legacy2mcp/references/**`、`legacy2mcp/schemas/**`、`legacy2mcp/SKILL.md`、`examples/**`、`README.md`、`README.zh-CN.md` 内的死代码删除与 README 命令补充
- 禁止：文件级删除（白名单两文件除外）、任何行为性修改、`night-shift/**`、`.trae/**`、`legacy2mcp/assets/**`

## 上下文包

- 仓库结构：`legacy2mcp/`（skill 本体：scripts/assets/references/schemas/SKILL.md）、`examples/`（demo IR + 渲染产物）、`night-shift/`（协议，禁碰）
- 生成物证据：`examples/map.html`、`examples/review.html` 与 `legacy2mcp/assets/review-template.html` 结构一致，为 render_review.py 产物
- spec-grill 结论：文件级删除留白天确认；回归脚本 + diff 纯删减作门禁；README 需注明重生成命令

## 失败处置

- 任一回归脚本红 → 回滚本轮删除（分支内 `git checkout -- <改动文件>`）→ 重试 ≤ max_retries → 仍红即停，报告写明是哪个删除引入
- 发现必须删 scope 外/白名单外文件才有价值 → 不删，写入待确认清单继续
- 发现死代码与活代码耦合无法安全剥离 → 保留不动，写入报告

---

## DoR 评分（spec-grill 阶段填写，≥ 80 才准入夜）

| 维度 | 分值 | 得分 |
|---|---|---|
| 目标清晰无歧义 | 20 | 18（"无用"判定存在主观残余，已用"全仓无引用 + 文件删除白名单"收敛） |
| 验收标准全部机器可校验 | 25 | 25 |
| conflict_scope 明确且合理 | 15 | 13（README 新增行豁免使 diff 校验规则稍宽，已在验收标准写死） |
| 上下文包充分（代码/文档/方案齐全） | 15 | 14 |
| 失败处置指令明确 | 10 | 10 |
| 改动范围适合夜间（无对外副作用） | 15 | 12（删除操作有回归风险，靠七项脚本回归兜底） |
| **合计** | **100** | **92** |
