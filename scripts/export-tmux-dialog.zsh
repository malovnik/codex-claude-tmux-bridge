#!/bin/zsh
set -euo pipefail

SOCKET="${1:-/tmp/codex-claude.sock}"
SESSION="${2:-codex_claude}"
OUT_DIR="${3:-$HOME/Documents/claude-tmux-dialogs}"
SCRIPT_DIR="${0:A:h}"

exec /usr/bin/env python3 "$SCRIPT_DIR/tmux_claude_bridge.py" \
  --socket "$SOCKET" \
  --session "$SESSION" \
  --out-dir "$OUT_DIR" \
  export
