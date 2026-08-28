#!/usr/bin/env bash
# legacy2mcp 多 agent 安装器：把 skill 复制到各 coding agent 的 skills 目录。
# 用法:
#   ./install.sh              # 安装到所有已检测到的 agent 目录
#   ./install.sh claude-code codex   # 只装指定 agent
#   ./install.sh --target /custom/path   # 装到自定义目录（Trae/Qoder 等）
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/legacy2mcp"
if [ ! -f "$SRC/SKILL.md" ]; then
  echo "[install] 找不到 $SRC/SKILL.md" >&2; exit 1
fi

declare -A AGENTS=(
  [claude-code]="$HOME/.claude/skills"
  [codex]="$HOME/.agents/skills"
  [opencode]="$HOME/.config/opencode/skills"
  [cursor]="$HOME/.cursor/skills"
  [codebuddy]="$HOME/.workbuddy/skills"
  [trae]="$HOME/.trae/skills"
  [qcoder]="$HOME/.qcoder/skills"
)

install_to() {
  local dest="$1/legacy2mcp"
  mkdir -p "$1"
  rm -rf "$dest"
  cp -r "$SRC" "$dest"
  echo "[install] OK -> $dest"
}

CUSTOM=""
TARGETS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --target) CUSTOM="$2"; shift 2 ;;
    *) TARGETS+=("$1"); shift ;;
  esac
done

if [ -n "$CUSTOM" ]; then install_to "$CUSTOM"; exit 0; fi

if [ ${#TARGETS[@]} -eq 0 ]; then
  # 未指定：安装到所有“父目录存在或 agent 可识别”的目标；都不存在则默认 claude-code + codex + opencode
  FOUND=0
  for name in "${!AGENTS[@]}"; do
    parent="$(dirname "${AGENTS[$name]}")"
    if [ -d "$parent" ]; then install_to "${AGENTS[$name]}"; FOUND=1; fi
  done
  if [ "$FOUND" -eq 0 ]; then
    for name in claude-code codex opencode; do install_to "${AGENTS[$name]}"; done
  fi
else
  for name in "${TARGETS[@]}"; do
    if [ -z "${AGENTS[$name]:-}" ]; then
      echo "[install] 未知 agent: $name（可选: ${!AGENTS[*]}，或 --target 自定义目录）" >&2; exit 1
    fi
    install_to "${AGENTS[$name]}"
  done
fi

echo "[install] 完成。重启你的 coding agent 后，对它说：用 legacy2mcp 改造这个仓库。"
