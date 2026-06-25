#!/bin/zsh
set -euo pipefail

SOCKET="${1:-/tmp/codex-claude.sock}"
SESSION="${2:-codex_claude}"
SCRIPT_DIR="${0:A:h}"
WORKDIR="${3:-${PWD}}"

exec /usr/bin/env python3 "$SCRIPT_DIR/tmux_claude_bridge.py" \
  --socket "$SOCKET" \
  --session "$SESSION" \
  --workdir "$WORKDIR" \
  open
