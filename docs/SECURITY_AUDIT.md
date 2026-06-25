# Security Audit Notes

Public packaging policy:

- Include only reusable bridge code, installer, skill instructions, and generic templates.
- Exclude local transcripts, private project artifacts, `.serena` memories, nested test workspaces, generated screenshots, caches, and git history from the original private workspace.
- Avoid absolute user paths in tracked files.
- Avoid credentials and environment-specific configuration in tracked files.

Before publishing, run:

```bash
python3 -m py_compile scripts/tmux_claude_bridge.py
zsh -n scripts/open-tmux-dialog.zsh scripts/export-tmux-dialog.zsh
bash -n scripts/install.sh
rg -n --hidden --glob '!**/.git/**' '(/Users/|api[_-]?key|secret|token|password|authorization|bearer|sk-[A-Za-z0-9]|ghp_|gho_|pat_)' .
```

Expected result for the final `rg` command: no real secrets. Documentation may mention generic words like `token` or `secret` only as warnings.
