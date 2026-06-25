# Codex Claude tmux Bridge

Local bridge for using Claude Code as a live collaborator from Codex through tmux.

The repository contains:

- `scripts/tmux_claude_bridge.py` - starts or opens Claude Code in tmux, sends prompts, detects ready/busy/error/permission states, exports Markdown transcripts, and writes session manifests.
- `skills/claude-tmux/SKILL.md` - Codex skill instructions for when and how to use the bridge.
- `scripts/install.sh` - installs the skill into `~/.codex/skills/claude-tmux` and links `claude-tmux-bridge` into `~/.local/bin`.
- `docs/CODEX_INSTALL_PROMPT.md` - copy-paste prompt to give another Codex agent.

## Security Model

This repo does not include API keys, tokens, local transcripts, private project files, or machine-specific config.

The bridge runs locally and controls a local tmux session. It does not send data anywhere by itself. Claude Code may use its own network/API access according to the user's installed Claude Code configuration, so users should still avoid pasting secrets into prompts.

## Requirements

- macOS or Linux shell environment.
- Python 3.10+.
- `tmux` installed and available on `PATH`.
- Claude Code CLI installed as `claude` and already authenticated.
- Codex with local skills support.

Quick requirement checks:

```bash
python3 --version
tmux -V
claude --version
```

## Install

```bash
git clone https://github.com/malovnik/codex-claude-tmux-bridge.git
cd codex-claude-tmux-bridge
./scripts/install.sh
```

If `~/.local/bin` is not on `PATH`, add it to your shell profile:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Restart Codex after installing the skill.

## Smoke Test

From any project directory:

```bash
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" names
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" manifest --task "Smoke test"
```

To open Claude Code in tmux:

```bash
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" open
```

To send a prompt:

```bash
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" send "Say READY and do not edit files."
```

Dialogue exports default to:

```text
~/Documents/claude-tmux-dialogs
```

Override with:

```bash
export CODEX_CLAUDE_TMUX_OUT_DIR="$HOME/path/to/dialog-exports"
```

If your login shell is unusual or unavailable inside tmux, override it:

```bash
export CODEX_CLAUDE_TMUX_SHELL="/bin/bash"
```

## Core Commands

```bash
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" names
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" start
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" open
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" state
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" send "..."
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" send-file docs/claude-prompts/review.md
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" manifest --task "..."
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" export
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" stop
```

## Operational Notes

- `send` pastes through a tmux buffer, presses Enter, detects the common `input_pending` case, and sends one extra Enter only when needed.
- If the bridge reports `permission`, inspect the Claude pane before approving anything.
- If the bridge reports `busy`, wait or export; do not send another prompt into the same pane.
- Use `stop` when ending a session because it exports the transcript before killing the tmux session.

## For Codex Agents

Use `docs/CODEX_INSTALL_PROMPT.md` when asking another Codex instance to install this repo on a different machine.
