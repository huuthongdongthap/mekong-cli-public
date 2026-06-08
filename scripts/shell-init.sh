#!/usr/bin/env bash
# Mekong CLI Global Shell Init
# Kích hoạt mekong-cli (WRAPper) + claudekit toàn cục cho mọi terminal/GUI
# Usage: source ~/Downloads/mekong-cli-public/scripts/shell-init.sh
set -euo pipefail 2>/dev/null || set -eo pipefail

export MEKONG_HOME="${MEKONG_HOME:-$HOME/mekong-cli}"
export MEKONG_ENV="${MEKONG_ENV:-production}"
export OPENCLAW_MODE="${OPENCLAW_MODE:-autonomous}"
export OPENCLAW_TARGET="${OPENCLAW_TARGET:-mekong-cli}"

# 1) Mekong venv bin — đảm bảo `mekong` CLI luôn có mặt
if [ -d "$MEKONG_HOME/.venv/bin" ]; then
  case ":${PATH}:" in
    *":$MEKONG_HOME/.venv/bin:"*) ;;
    *) export PATH="$MEKONG_HOME/.venv/bin:$PATH" ;;
  esac
fi

# 2) PNPM workspace bin (monorepo apps/packages)
if [ -d "$MEKONG_HOME/node_modules/.bin" ]; then
  case ":${PATH}:" in
    *":$MEKONG_HOME/node_modules/.bin:"*) ;;
    *) export PATH="$MEKONG_HOME/node_modules/.bin:$PATH" ;;
  esac
fi

# 3) mekong-cli wrapper (Python Typer CLI) — ưu tiên poetry/venv, fallback venv
_mekong_resolved=""
if command -v mekong >/dev/null 2>&1; then
  _mekong_resolved="$(command -v mekong)"
elif [ -x "$MEKONG_HOME/.venv/bin/mekong" ]; then
  _mekong_resolved="$MEKONG_HOME/.venv/bin/mekong"
elif [ -x "$MEKONG_HOME/bin/mekong" ]; then
  _mekong_resolved="$MEKONG_HOME/bin/mekong"
fi

# 4) claudekit global setup — khởi tạo nếu chưa có cấu hình
if ! claudekit status hooks >/dev/null 2>&1; then
  (cd "$HOME/.claude" && claudekit setup --non-interactive >/dev/null 2>&1) || true
fi

# 5) Activate mekong-cli brain nếu có activate script
if [ -f "$MEKONG_HOME/.mekong/openclaw-activate.sh" ]; then
  # Chỉ chạy khi người dùng đang trong shell tương tác
  if [ -n "${ZSH_VERSION:-}" ] && [[ "${TERM_PROGRAM:-}" != "" || -n "${SSH_TTY:-}" ]]; then
    # shellcheck source=/dev/null
    source "$MEKONG_HOME/.mekong/openclaw-activate.sh" >/dev/null 2>&1 || true
  fi
fi

# 6) Hook để tự động source lại khi cd vào các workspace chính
# (để mở app đúng cwd mà vẫn có mekong + claudekit)
_mekong_cd_hook() {
  :
}
if [[ "${ZSH_VERSION:-}" != "" ]]; then
  autoload -U add-zsh-hook
  add-zsh-hook chpwd _mekong_cd_hook 2>/dev/null || true
fi

return 0 2>/dev/null || true
