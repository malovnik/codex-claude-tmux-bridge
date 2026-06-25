# Claude tmux Session Manifest

## Session

- Task:
- Workspace:
- Socket:
- Session:
- State:
- Dialogue export:

## Commands

```bash
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" names
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" export
```

## Roles

| Role | Owner | Function |
| --- | --- | --- |
| Orchestrator | Codex | Scope, gates, verification, final synthesis |
| Implementer | Claude Code | Edits, local commands, alternatives |
| Reviewer | Claude Code or Codex | Bugs, regressions, missing tests |

## Acceptance Gates

| Gate | Evidence | Status |
| --- | --- | --- |
| Scope confirmed |  | pending |
| Claude handoff sent |  | pending |
| Implementation complete |  | pending |
| Tests/checks pass |  | pending |
| Transcript exported |  | pending |

## Current Decision

- Continue / Fix / Review / Compact / Final:
- Next prompt:
