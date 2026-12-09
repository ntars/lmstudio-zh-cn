# LM Studio 简体中文界面补丁 —— Windows PowerShell 安装脚本
#
#   右键「使用 PowerShell 运行」，或在 PowerShell 中：
#   powershell -ExecutionPolicy Bypass -File .\install.ps1
#
# 可选参数原样传给 patch.py：
#   .\install.ps1 -Args '--dry-run'
#   .\install.ps1 -Args '--restore'

param(
    [string]$Args = ''
)

$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $Here

function Write-Step($msg) { Write-Host "-> $msg" -ForegroundColor DarkGray }
function Write-Ok($msg)   { Write-Host "   $msg" -ForegroundColor Gray }
function Fail($msg) {
    Write-Host "错误: $msg" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "LM Studio 简体中文界面补丁 — 安装程序" -ForegroundColor White
Write-Host ""

# --- 1. 查找 Python ----------------------------------------------------------
Write-Step "检查 Python"
$Py = $null
foreach ($cand in @('python', 'python3', 'py')) {
    $cmd = Get-Command $cand -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    try {
        $v = & $cand -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        $parts = $v -split '\.'
        if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 8) {
            $Py = $cand
            Write-Ok "Python: $v ($cand)"
            break
        }
    } catch { continue }
}
if (-not $Py) {
    Fail "未找到 Python 3.8+。请从 https://www.python.org/downloads/ 安装，安装时勾选 'Add Python to PATH'。"
}

# --- 2. 检查 Node ------------------------------------------------------------
Write-Step "检查 Node.js（用于语法校验）"
$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
if ($nodeCmd) {
    Write-Ok "Node: $(& node --version)"
} else {
    Write-Host "   未找到 node。补丁仍可应用，但跳过语法校验。" -ForegroundColor Yellow
    Write-Host "   建议安装：https://nodejs.org/"
}

# --- 3. 检查 LM Studio 是否在运行 --------------------------------------------
Write-Step "检查 LM Studio 运行状态"
$proc = Get-Process -Name "LM Studio" -ErrorAction SilentlyContinue
if ($proc) {
    Write-Host "   LM Studio 正在运行，请先完全退出（含系统托盘图标）。" -ForegroundColor Yellow
    Write-Host ""
    $ans = Read-Host "   已退出？输入 y 继续，其它键中止"
    if ($ans -ne 'y') { Write-Host "已中止。"; exit 0 }
} else {
    Write-Ok "未在运行"
}

# --- 4. 执行补丁 -------------------------------------------------------------
Write-Host ""
$pyArgs = @("$Here\patch.py")
if ($Args) { $pyArgs += ($Args -split '\s+') }
& $Py @pyArgs
exit $LASTEXITCODE