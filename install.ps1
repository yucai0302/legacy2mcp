# legacy2mcp 多 agent 安装器（Windows）
# 用法:
#   .\install.ps1                      # 安装到所有已检测到的 agent 目录
#   .\install.ps1 -Agents codebuddy,claude-code
#   .\install.ps1 -TargetDir D:\some\path   # 自定义目录（Trae/Qoder 等）
param(
  [string[]]$Agents = @(),
  [string]$TargetDir = ""
)
$ErrorActionPreference = "Stop"
$Src = Join-Path $PSScriptRoot "legacy2mcp"
if (-not (Test-Path (Join-Path $Src "SKILL.md"))) { Write-Error "找不到 $Src\SKILL.md"; exit 1 }

$Map = @{
  "claude-code" = "$env:USERPROFILE\.claude\skills"
  "codex"       = "$env:USERPROFILE\.agents\skills"
  "opencode"    = "$env:USERPROFILE\.config\opencode\skills"
  "cursor"      = "$env:USERPROFILE\.cursor\skills"
  "codebuddy"   = "$env:USERPROFILE\.workbuddy\skills"
  "trae"        = "$env:USERPROFILE\.trae\skills"
  "qcoder"      = "$env:USERPROFILE\.qcoder\skills"
}

function Install-To($dir) {
  $dest = Join-Path $dir "legacy2mcp"
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
  Copy-Item -Recurse $Src $dest
  Write-Host "[install] OK -> $dest"
}

if ($TargetDir -ne "") { Install-To $TargetDir; exit 0 }

if ($Agents.Count -eq 0) {
  $found = $false
  foreach ($name in $Map.Keys) {
    $parent = Split-Path $Map[$name] -Parent
    if (Test-Path $parent) { Install-To $Map[$name]; $found = $true }
  }
  if (-not $found) { foreach ($name in @("claude-code","codex","opencode")) { Install-To $Map[$name] } }
} else {
  foreach ($name in $Agents) {
    if (-not $Map.ContainsKey($name)) { Write-Error "未知 agent: $name（可选: $($Map.Keys -join ', ')，或 -TargetDir 自定义）"; exit 1 }
    Install-To $Map[$name]
  }
}
Write-Host "[install] 完成。重启你的 coding agent 后，对它说：用 legacy2mcp 改造这个仓库。"
