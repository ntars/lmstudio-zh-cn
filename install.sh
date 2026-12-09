#!/usr/bin/env bash
# LM Studio 简体中文界面补丁 —— macOS / Linux 安装脚本
#
#   chmod +x install.sh && ./install.sh
#
# 可选参数会原样传给 patch.py，例如：
#   ./install.sh --dry-run
#   ./install.sh --restore
#   ./install.sh --path "/Applications/LM Studio.app"

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

BOLD=$'\033[1m'; DIM=$'\033[2m'; RED=$'\033[31m'
GREEN=$'\033[32m'; YELLOW=$'\033[33m'; RESET=$'\033[0m'

fail() { printf '%s错误:%s %s\n' "$RED" "$RESET" "$1" >&2; exit 1; }
info() { printf '%s\n' "$1"; }
step() { printf '%s→%s %s\n' "$DIM" "$RESET" "$1"; }

printf '\n%sLM Studio 简体中文界面补丁 — 安装程序%s\n\n' "$BOLD" "$RESET"

# --- 1. 检查 Python -----------------------------------------------------------
step "检查 Python"
PY=""
for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
        if "$c" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,8) else 1)' 2>/dev/null; then
            PY="$c"; break
        fi
    fi
done
[ -n "$PY" ] || fail "未找到 Python 3.8+。请先安装：
  macOS  brew install python
  Ubuntu sudo apt install python3
  Fedora sudo dnf install python3"
info "  Python: $($PY --version 2>&1)"

# --- 2. 检查 Node（语法校验用） -----------------------------------------------
step "检查 Node.js（用于语法校验）"
if command -v node >/dev/null 2>&1; then
    info "  Node: $(node --version)"
    HAS_NODE=1
else
    printf '%s  未找到 node。补丁仍可应用，但跳过语法校验，失败风险更高。%s\n' "$YELLOW" "$RESET"
    printf '  建议安装：macOS  brew install node  /  Ubuntu  sudo apt install nodejs\n'
    HAS_NODE=0
fi

# --- 3. 检查 LM Studio 是否在运行 --------------------------------------------
step "检查 LM Studio 运行状态"
if pgrep -f "LM Studio" >/dev/null 2>&1; then
    printf '%s  LM Studio 正在运行，请先完全退出。%s\n' "$YELLOW" "$RESET"
    printf '  macOS: 关闭窗口后，还需在菜单栏图标处选择 Quit\n\n'
    if [ -t 0 ]; then                     # 有交互终端才提示
        printf '  已退出？按 Enter 继续，Ctrl-C 中止: '
        read -r _ || true
    else
        printf '  （非交互环境，跳过等待；patch.py 会再次确认）\n'
    fi
else
    info "  未在运行"
fi

# --- 4. 执行补丁 -------------------------------------------------------------
printf '\n'
exec "$PY" "$HERE/patch.py" "$@"