# legacy2mcp

**[English](README.md)** | **[简体中文](README.zh-CN.md)**

**Turn hand-crafted legacy business systems into MCP / Tools that AI can call fluently.**

An Agent Skill that plugs into mainstream coding agents (Claude Code / Codex / OpenCode / CodeBuddy / Cursor / Trae / Qoder …). It reads a legacy repository, understands business functions **module by module**, produces a visual review page where every finding carries its source-code provenance, and — after human approval — generates a standalone MCP adapter project.

## Pipeline

```mermaid
flowchart LR
    P0["🔍 P0 Survey<br/>repo_scan.py"] --> P1["🗺️ P1 Module Map<br/>module-map.json"]
    P1 --> G1{"👤 Gate 1<br/>pick module scope"}
    G1 -- rejected --> P1
    G1 -- approved --> P2["📑 P2 Extract Capabilities<br/>capabilities.json<br/>APIs / IO / logic / flows<br/>+ source citations"]
    P2 --> P3["✅ P3 Visual Review<br/>review.html"]
    P3 --> G2{"👤 Gate 2<br/>approve capabilities<br/>+ exposure mode"}
    G2 -- rejected --> P2
    G2 -- approved --> P4["⚙️ P4 Generate<br/>mcp-adapter/"]
    P4 --> P5["🧪 P5 Verify<br/>selftest + delivery report"]
    P5 --> DONE(["🚀 Delivered"])

    style G1 fill:#fff3cd,stroke:#d4a017
    style G2 fill:#fff3cd,stroke:#d4a017
    style DONE fill:#d4edda,stroke:#28a745
```

Two human gates (yellow diamonds): **module scope** and **capability list + exposure mode**. Nothing gets generated before both are confirmed.

## Why

The common bottleneck in enterprise AI adoption: AI is smart, but it can't reach those systems that have been running for years. Every system needs a "retrofit" — wrapping business capabilities into MCP/Tools. This skill turns the retrofit into a **verifiable, traceable, human-in-the-loop** pipeline:

- **Never swallows the whole repo**: legacy systems run hundreds of thousands of lines — dumping them all into an LLM is unrealistic. Build a module map first, let a human pick the scope, then read module by module. Optionally plug in CodeGraph / Serena for further token savings (fully local, optional).
- **Every conclusion has a source**: each capability carries `file:lines + symbol name`. Fabricated APIs and logic are forbidden.
- **Two human gates**: module scope, and capability list + exposure method — both confirmed by a human before the pipeline moves on.
- **Visual review**: a self-contained single-file HTML (interaction inspired by [Archify](https://github.com/tt-a1i/archify)) — module tree, capability cards, input/output tables, logic checklists, business flow diagrams, exposure selection. Click "Export" to get the retrofit plan JSON.
- **AI proposes, human decides**: MCP stdio / MCP HTTP / REST+OpenAPI / in-process tools — the AI recommends per a decision matrix with rationale; the human has the final say.
- **Typed IR + atomic validation**: all intermediate artifacts are JSON IR; the validator emits stable diagnostic codes with pinpoint fix suggestions (also a nod to Archify's validate→repair flow).
- **Zero intrusion by default**: the generated MCP adapter is a standalone project — not a single line of the legacy system is modified.

## Install

```bash
# Option 1: skills CLI (once published; auto-adapts to claude-code / codex / opencode / cursor)
npx skills add yucai0302/legacy2mcp -g

# Option 2: repo scripts (available now)
git clone https://github.com/yucai0302/legacy2mcp.git && cd legacy2mcp
./install.sh                      # macOS/Linux: installs to every detected agent
.\install.ps1                     # Windows PowerShell
.\install.ps1 -Agents codebuddy,claude-code   # pick specific agents
.\install.ps1 -TargetDir D:\path  # any directory (Trae / Qoder etc.)
```

Skills directories per agent: `~/.claude/skills` (Claude Code), `~/.agents/skills` (Codex), `~/.config/opencode/skills` (OpenCode), `~/.workbuddy/skills` (CodeBuddy/WorkBuddy), `~/.cursor/skills` (Cursor).

## Usage

Open your agent at the root of your legacy repository and say:

> Use legacy2mcp to retrofit this repo — start with the module map so I can pick the scope.

Then follow the pipeline: tick modules in the `map.html` that pops up → the agent extracts capabilities module by module → approve/reject each capability and confirm exposure methods in `review.html` → export `retrofit-plan.json` → the agent generates `mcp-adapter/` and self-verifies before delivery.

## Examples

A demo workspace ships in `examples/`: sample IRs (`module-map.json`, `capabilities.json`, `retrofit-plan.json`), a demo order system, and scaffold-generated MCP adapter samples. `map.html` and `review.html` are render artifacts — regenerate them from the IRs any time with:

```bash
python legacy2mcp/scripts/render_review.py --mode map examples/module-map.json --out examples/map.html
python legacy2mcp/scripts/render_review.py --mode capabilities examples/capabilities.json --out examples/review.html
```

## Repo Layout

```
legacy2mcp/            # the skill itself (copied as a whole on install)
├── SKILL.md           # pipeline master instructions (P0~P5)
├── references/        # ops manual / code-understanding stack / module reading / exposure matrix / MCP patterns
├── schemas/           # JSON Schemas for all four IRs
├── scripts/           # repo_scan / validate_ir / render_review / scaffold_mcp (zero-dependency Python 3)
└── assets/            # self-contained interactive review page template
install.sh / install.ps1
```

## Code-Understanding Tools (optional enhancements)

| Tool | Purpose | License |
|---|---|---|
| CodeGraph | Local code graph: call chains, impact analysis | MIT |
| [Serena](https://github.com/oraios/serena) | LSP symbol-level reading, ~80% token savings | MIT |
| jcodemunch-mcp | tree-sitter summary compression | check commercial terms |
| ast-grep | Structural pattern search at scale | MIT |

The pipeline works end-to-end without any of them (built-in zero-dependency scanner + grep fallback). See `legacy2mcp/references/code-understanding.md`.

## Illustrative example (by codex; executed in sequence)
<img width="1691" height="943" alt="35abbaa422ef6c3605fdb8ea71e393ed" src="https://github.com/user-attachments/assets/d5733c1c-0e04-4e4f-b333-de223501a969" />
<img width="1691" height="943" alt="8149e103ee4f7492dcbd8eeb7c8ae62c" src="https://github.com/user-attachments/assets/a1e7e61d-af7d-4485-b9c6-15a07d0fdffd" />
<img width="1691" height="943" alt="8de1fcd0f61be11426610283dab4c541" src="https://github.com/user-attachments/assets/0e02d5f9-43a0-4449-828f-dcbcd2777ed5" />
<img width="1691" height="943" alt="46c241a1ee7796ad0d3b5f8396d9bc1b" src="https://github.com/user-attachments/assets/9174f418-7b13-4ed7-a8bd-12adffeeb289" />
<img width="1691" height="943" alt="584ea1290e89b8ef6df7530d1c5473c7" src="https://github.com/user-attachments/assets/6e4c2d9a-93ee-4b24-864c-f988b0d8fe8e" />
<img width="1691" height="943" alt="527efba26f2ae29be13380909fac1579" src="https://github.com/user-attachments/assets/8c473f06-d761-4d00-840d-b5323209738a" />


## License

MIT
