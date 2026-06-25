#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
INSTALL_BIN_DIR="${INSTALL_BIN_DIR:-$HOME/.local/bin}"
SKILL_DIR="$CODEX_HOME/skills/claude-tmux"
DIALOG_DIR="${CODEX_CLAUDE_TMUX_OUT_DIR:-$HOME/Documents/claude-tmux-dialogs}"

mkdir -p "$SKILL_DIR" "$INSTALL_BIN_DIR" "$DIALOG_DIR"
cp "$REPO_DIR/skills/claude-tmux/SKILL.md" "$SKILL_DIR/SKILL.md"
if [ -d "$REPO_DIR/skills/claude-tmux/references" ]; then
  mkdir -p "$SKILL_DIR/references"
  cp "$REPO_DIR"/skills/claude-tmux/references/* "$SKILL_DIR/references/"
fi
chmod +x "$REPO_DIR/scripts/tmux_claude_bridge.py" "$REPO_DIR/scripts/"*.zsh
ln -sf "$REPO_DIR/scripts/tmux_claude_bridge.py" "$INSTALL_BIN_DIR/claude-tmux-bridge"

echo "Installed Codex skill: $SKILL_DIR/SKILL.md"
echo "Installed bridge command: $INSTALL_BIN_DIR/claude-tmux-bridge"
echo "Dialogue exports default to: $DIALOG_DIR"
echo
echo "Make sure this directory is on PATH:"
echo "  $INSTALL_BIN_DIR"
echo
echo "Smoke checks:"
echo "  claude-tmux-bridge --help"
echo "  claude-tmux-bridge --derive-from-workdir --workdir \"\$PWD\" names"
