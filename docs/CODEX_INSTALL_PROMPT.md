# Prompt For Another Codex Agent

Give this to Codex on the target computer:

```text
Install the Codex Claude tmux bridge from this public repo:
https://github.com/malovnik/codex-claude-tmux-bridge

Work autonomously, but keep the install scope tight.

Steps:
1. Clone the repo into a normal local development folder.
2. Inspect README.md, scripts/install.sh, scripts/tmux_claude_bridge.py, and skills/claude-tmux/SKILL.md before running anything.
3. Confirm there are no local secrets or machine-specific paths in the files you will install.
4. Run ./scripts/install.sh.
5. Verify:
   - python3 --version
   - tmux -V
   - claude --version
   - claude-tmux-bridge --help
   - claude-tmux-bridge --derive-from-workdir --workdir "$PWD" names
6. Restart Codex so it can load the new claude-tmux skill.
7. Do a harmless smoke test only if the user approves opening Claude Code:
   claude-tmux-bridge --derive-from-workdir --workdir "$PWD" send "Say READY and do not edit files."

Do not upload, paste, or expose private files, API keys, tokens, local transcripts, shell history, SSH keys, or personal config. If Claude Code is not installed or is not authenticated, stop with exact setup instructions instead of inventing credentials.
```
