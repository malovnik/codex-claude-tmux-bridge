---
name: claude-tmux
description: "Use when the user asks Codex to collaborate with Claude Code through tmux for implementation, planning, review, validation, cross-checking, or long-running engineering work."
---

# Claude tmux

Use Claude Code as a live local collaborator through tmux. Codex remains the orchestrator: frame the task, set acceptance criteria, monitor Claude's tool use, verify final artifacts, and summarize the outcome.

## Core Contract

- Treat Claude Code as a real tool-using collaborator unless the user explicitly asks for a read-only or demo exchange.
- Codex owns the objective, scope, acceptance gates, final verification, and user-facing synthesis.
- Claude Code can implement, inspect files, run local commands, review diffs, and challenge assumptions.
- Cross-check both ways: ask Claude to critique Codex's plan or diff, and have Codex verify Claude's output independently.
- If Claude context approaches about 45%, ask Claude to run `/compact` before continuing substantial work.
- Export meaningful sessions to Markdown so the collaboration can be audited later.
- If Claude is unavailable or stuck behind permission/rate-limit/auth issues, record that limitation and do not claim Claude reviewed the work.

## Required Local Bridge

Prefer the installed bridge command:

```bash
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" names
```

Useful commands:

```bash
# Deterministic socket/session for the current workdir
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" names

# Start or open live Claude Code in tmux
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" open

# Send a managed prompt, wait for ready/error/permission, and auto-export Markdown
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" send "..."

# Send a long prompt from a file
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" send-file docs/claude-prompts/review.md

# Generate or update a session manifest in the workspace
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" manifest --task "..."

# Export without sending
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" export

# Export before closing the session
claude-tmux-bridge --derive-from-workdir --workdir "$PWD" stop
```

## Collaboration Workflow

1. Start with Codex-owned framing: objective, constraints, files/repo boundaries, acceptance criteria, and verification signals.
2. Start or open a Claude tmux session for the workspace.
3. For substantial work, create or update a session manifest and task checklist.
4. Give Claude a role-specific brief: implementer, reviewer, researcher, or validation lead.
5. Let Claude use its normal local tools while Codex monitors tmux state, context pressure, permissions, and output quality.
6. Verify final artifacts independently with local commands/tests and, when risk justifies it, ask Claude for an adversarial review.
7. Export the dialogue after meaningful turns and before closing the tmux session.

## Division Of Labor

- Codex: planning, architecture map, task slicing, acceptance criteria, final decision, verification, user-facing report.
- Claude Code: implementation, code edits, local command execution, review, alternative approaches.
- Both: critique assumptions, compare outputs against real files/tests, and reject mock/stub shortcuts unless explicitly requested.

## Collaboration Cockpit

For multi-step work, keep these files in the workspace when useful:

- `docs/claude-session-manifest.md` - current mission, roles, commands, gates, artifacts, state, risks.
- `docs/claude-tmux-checklist.md` - live checklist with evidence-backed statuses.
- `docs/claude-prompts/*.md` - long prompts sent to Claude through `send-file`.
- Exported Markdown transcript from `claude-tmux-bridge export` or `stop`.

## Frontend Evidence Gate

For landing pages, apps, UI, generated visuals, or visual QA:

- Capture desktop and mobile screenshots before final.
- Inspect section-level rhythm, not just page-level overflow.
- Give Claude screenshot paths or contact sheets when asking for final visual review.
- Do not accept mental mobile checks as final evidence.
- Record final screenshot paths in the manifest/checklist.

## Degraded Mode

If Claude cannot respond after retries or is blocked by auth/rate-limit/permission issues:

- Export the failed or retrying transcript when possible.
- Mark Claude review as degraded or unavailable in the manifest/checklist.
- Continue with Codex-owned verification only when the task can safely proceed.
- Tell the user Claude was unavailable; never claim two-agent review.

## Prompt Patterns

Implementation handoff:

```text
We are collaborating through Claude Code in tmux. You are a full local implementer with normal tool access.
Task: ...
Scope and constraints: ...
Acceptance criteria: ...
Before final: report changed files, verification commands, risks, and anything still open.
If context approaches 45%, say so and wait for /compact.
```

Cross-review:

```text
Review Codex's plan/diff as an independent reviewer. Look for bugs, broken contracts, missing tests, security risks, and regressions.
Do not rewrite for taste. Return findings by severity, then questions, then a short verdict.
```

Swarm-style review:

```text
Use a swarm-style review: assign 3-10 independent review angles, make them cross-check each other, and consolidate findings.
Return production-ready output: findings, fixes, verification, and residual risks.
```

## Operational Notes

- If state is `input_pending`, the bridge may send one extra Enter; do not spam Enter.
- If state is `permission`, stop and inspect the prompt before approving anything.
- If state is `busy`, wait or capture; do not send a second prompt into the same pane.
- Keep normalized Markdown and raw transcript exports for evidence.
