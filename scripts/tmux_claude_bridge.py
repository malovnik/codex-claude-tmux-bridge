#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path


DEFAULT_OUT_DIR = Path(
    os.environ.get(
        "CODEX_CLAUDE_TMUX_OUT_DIR",
        str(Path.home() / "Documents" / "claude-tmux-dialogs"),
    )
)
DEFAULT_WORKDIR = Path(os.environ.get("CODEX_CLAUDE_TMUX_WORKDIR", os.getcwd()))
DEFAULT_SOCKET = os.environ.get("CODEX_CLAUDE_TMUX_SOCKET", "/tmp/codex-claude.sock")
DEFAULT_SESSION = os.environ.get("CODEX_CLAUDE_TMUX_SESSION", "codex_claude")
DEFAULT_CLAUDE_NAME = os.environ.get("CODEX_CLAUDE_TMUX_CLAUDE_NAME", "codex-claude-tmux")
DEFAULT_SHELL = os.environ.get("CODEX_CLAUDE_TMUX_SHELL") or os.environ.get("SHELL") or "sh"
HISTORY_LIMIT = "100000"


ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
BOX_RE = re.compile(r"^[╭╰╮╯│─\s]+$")
STATUS_PREFIXES = (
    "⏵",
    "✻ ",
    "✢ ",
    "✶ ",
    "✽ ",
    "✺ ",
    "✹ ",
    "✷ ",
    "✸ ",
    "✳ ",
    "  ⏵",
)


class BridgeError(RuntimeError):
    pass


def run(args: list[str], *, capture: bool = True, check: bool = True) -> str:
    completed = subprocess.run(
        args,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and completed.returncode != 0:
        stderr = completed.stderr.strip()
        command = " ".join(args)
        raise BridgeError(f"Command failed ({completed.returncode}): {command}\n{stderr}")
    return completed.stdout if capture and completed.stdout is not None else ""


def tmux(socket: str, args: list[str], *, capture: bool = True, check: bool = True) -> str:
    return run(["tmux", "-S", socket, *args], capture=capture, check=check)


def session_exists(socket: str, session: str) -> bool:
    return subprocess.run(
        ["tmux", "-S", socket, "has-session", "-t", session],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    ).returncode == 0


def derive_names(workdir: Path, label: str) -> tuple[str, str]:
    digest = hashlib.sha256(str(workdir.resolve()).encode("utf-8")).hexdigest()[:12]
    safe_label = re.sub(r"[^A-Za-z0-9_.-]+", "_", label).strip("_") or "claude"
    return f"/tmp/{safe_label}-{digest}.sock", f"{safe_label}_{digest}"


def configure_tmux(socket: str) -> None:
    tmux(socket, ["set-option", "-g", "mouse", "on"], capture=False)
    tmux(socket, ["set-option", "-g", "history-limit", HISTORY_LIMIT], capture=False)


def first_pane(socket: str, session: str) -> str:
    panes = tmux(socket, ["list-panes", "-t", session, "-F", "#{pane_id}"]).splitlines()
    if not panes:
        raise BridgeError(f"No panes in session: {session}")
    return panes[0]


def pane_info(socket: str, session: str) -> dict[str, str]:
    fmt = "#{pane_id}\t#{pane_current_command}\t#{pane_current_path}"
    line = tmux(socket, ["list-panes", "-t", session, "-F", fmt]).splitlines()[0]
    pane_id, command, path = (line.split("\t", 2) + ["", ""])[:3]
    return {"pane": pane_id, "command": command, "path": path}


def capture_pane(socket: str, session: str, *, lines: int | None = None) -> str:
    args = ["capture-pane", "-t", session, "-p", "-J"]
    if lines is None:
        args.extend(["-S", "-"])
    else:
        args.extend(["-S", f"-{lines}"])
    return tmux(socket, args)


def clean_screen(text: str) -> str:
    text = ANSI_RE.sub("", text)
    return text.replace("\u00a0", " ")


def detect_state(screen: str) -> str:
    cleaned = clean_screen(screen)
    lower = cleaned.lower()
    tail = [line.rstrip() for line in cleaned.splitlines()[-40:]]

    if "no server running" in lower or "can't find session" in lower:
        return "missing"
    if any(word in lower for word in ("permission", "allow", "deny", "разреш")) and "❯" not in "\n".join(tail[-8:]):
        return "permission"
    if any(word in lower for word in ("error:", "authentication", "needs auth", "rate limit")):
        return "error"
    current_tail = "\n".join(tail[-12:]).lower()
    if "retrying in" in current_tail or "leavening" in current_tail:
        return "busy"

    prompt_indexes = [index for index, line in enumerate(tail) if "❯" in line]
    if prompt_indexes:
        last_prompt_index = prompt_indexes[-1]
        last_prompt = tail[last_prompt_index]
        after_prompt = last_prompt.split("❯", 1)[1].strip()
        after_visible_prompt = "\n".join(tail[last_prompt_index:])
        if "retrying in" in after_visible_prompt.lower():
            return "busy"
        if any(line.lstrip().startswith(("✻", "✢", "✶", "✽", "✺", "✹", "✷", "✸", "✳")) for line in tail[last_prompt_index:]):
            return "busy"
        if not after_prompt:
            return "ready"
        has_response_after_prompt = any(marker in after_visible_prompt for marker in ("⏺", "✻", "✢", "✶", "✽", "✺", "✹", "✷", "✸", "✳"))
        if not has_response_after_prompt:
            return "input_pending"

    if any(line.lstrip().startswith(("✻", "✢", "✶", "✽", "✺", "✹", "✷", "✸", "✳")) for line in tail):
        return "busy"

    return "busy"


def wait_for_state(socket: str, session: str, states: set[str], timeout: float) -> str:
    deadline = time.time() + timeout
    last_state = "unknown"
    while time.time() < deadline:
        last_state = detect_state(capture_pane(socket, session, lines=80))
        if last_state in states:
            return last_state
        time.sleep(0.5)
    return last_state


def start_session(socket: str, session: str, workdir: Path, claude_name: str, shell: str) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    if not session_exists(socket, session):
        tmux(socket, ["new-session", "-d", "-s", session, "-c", str(workdir), shell], capture=False)
    configure_tmux(socket)

    info = pane_info(socket, session)
    if info["command"] in {"zsh", "bash", "fish", "sh"}:
        pane = info["pane"]
        start_command = f"claude --name {shell_quote(claude_name)}"
        tmux(socket, ["set-buffer", "-b", "claude_bridge_start", start_command], capture=False)
        tmux(socket, ["paste-buffer", "-b", "claude_bridge_start", "-t", pane], capture=False)
        tmux(socket, ["send-keys", "-t", pane, "Enter"], capture=False)
        wait_for_state(socket, session, {"ready", "permission", "error"}, 20)


def send_prompt(socket: str, session: str, prompt: str, timeout: float, auto_export_dir: Path | None) -> str:
    pane = first_pane(socket, session)
    buffer_name = f"claude_bridge_prompt_{int(time.time())}"
    tmux(socket, ["set-buffer", "-b", buffer_name, prompt], capture=False)
    tmux(socket, ["paste-buffer", "-b", buffer_name, "-t", pane], capture=False)
    tmux(socket, ["send-keys", "-t", pane, "Enter"], capture=False)
    time.sleep(0.8)

    state = detect_state(capture_pane(socket, session, lines=80))
    if state == "input_pending":
        tmux(socket, ["send-keys", "-t", pane, "Enter"], capture=False)

    state = wait_for_state(socket, session, {"ready", "permission", "error"}, timeout)
    if auto_export_dir is not None:
        exported = export_markdown(socket, session, auto_export_dir)
        return f"{state}\n{exported}"
    return state


def send_prompt_file(
    socket: str,
    session: str,
    prompt_file: Path,
    timeout: float,
    auto_export_dir: Path | None,
    prepend: str | None,
) -> str:
    if not prompt_file.exists():
        raise BridgeError(f"Prompt file does not exist: {prompt_file}")
    prompt = prompt_file.read_text(encoding="utf-8")
    if prepend:
        prompt = f"{prepend.rstrip()}\n\n{prompt}"
    return send_prompt(socket, session, prompt, timeout, auto_export_dir)


def write_manifest(socket: str, session: str, workdir: Path, out_dir: Path, task: str, output: Path) -> Path:
    manifest_path = output if output.is_absolute() else workdir / output
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now().astimezone()
    state = "missing"
    pane = ""
    command = ""
    path = str(workdir)
    if session_exists(socket, session):
        state = detect_state(capture_pane(socket, session, lines=80))
        info = pane_info(socket, session)
        pane = info["pane"]
        command = info["command"]
        path = info["path"]

    export_command = f"{Path(__file__).resolve()} --socket {shell_quote(socket)} --session {shell_quote(session)} --workdir {shell_quote(str(workdir))} export"
    attach_command = f"tmux -S {shell_quote(socket)} attach -t {shell_quote(session)}"
    content = f"""# Claude tmux Session Manifest

## Session

- Task: {task}
- Workspace: `{workdir}`
- Socket: `{socket}`
- Session: `{session}`
- Pane: `{pane}`
- Current command: `{command}`
- Current path: `{path}`
- State: `{state}`
- Started/updated: `{now.strftime('%Y-%m-%d %H:%M:%S %Z')}`
- Dialogue export directory: `{out_dir}`

## Commands

```bash
{attach_command}
```

```bash
{export_command}
```

## Roles

| Role | Owner | Function |
| --- | --- | --- |
| Orchestrator | Codex | Objective, scope, acceptance gates, verification |
| Evidence keeper | Codex | Logs, screenshots, exports, final synthesis |
| Implementer | Claude Code | Implementation, local commands, first-pass review |
| Independent reviewer | Claude Code | Bugs, regressions, weak assumptions |

## Acceptance Gates

| Gate | Evidence | Status |
| --- | --- | --- |
| Task checklist exists | `docs/claude-tmux-checklist.md` or task-local equivalent | pending |
| Claude review uses real artifact paths | tmux export path | pending |
| Bridge commands verified | `--help`, `state`, `manifest` | pending |
| Task-specific checks pass | command output or artifact paths | pending |

## Tool And MCP Log

| Tool/MCP | Attempt | Result | Follow-up |
| --- | --- | --- | --- |
| Claude tmux bridge | manifest generation | `{state}` | continue |

## Current Decision

- Continue / Fix / Review / Compact / Final: Continue
- Next prompt: ask Claude to review PRD, checklist, bridge behavior, and skill persistence.
"""
    manifest_path.write_text(content, encoding="utf-8")
    return manifest_path


def normalized_blocks(raw: str) -> list[tuple[str, str]]:
    lines = [line.rstrip() for line in clean_screen(raw).splitlines()]
    blocks: list[tuple[str, list[str]]] = []
    role: str | None = None
    current: list[str] = []
    skipping_system_reminder = False

    def flush() -> None:
        nonlocal role, current
        if role and current:
            text = "\n".join(trim_noise(current)).strip()
            if text:
                blocks.append((role, text.splitlines()))
        role = None
        current = []

    for line in lines:
        stripped = line.strip()
        if skipping_system_reminder:
            if "</system-reminder>" in stripped:
                skipping_system_reminder = False
            continue
        if stripped.startswith("⎿") and "Stop says:" in stripped:
            flush()
            skipping_system_reminder = True
            continue
        if not stripped:
            if role:
                current.append("")
            continue
        if is_noise_line(stripped):
            continue
        if "❯" in line:
            flush()
            role = "User"
            current.append(line.split("❯", 1)[1].strip())
            continue
        if stripped.startswith("⏺"):
            flush()
            role = "Claude"
            current.append(stripped.removeprefix("⏺").strip())
            continue
        if role:
            current.append(line)

    flush()
    compacted = remove_prefix_duplicates([(block_role, "\n".join(block_lines).strip()) for block_role, block_lines in blocks])
    deduped: list[tuple[str, str]] = []
    seen: set[str] = set()
    for block_role, text in compacted:
        key = hashlib.sha256(f"{block_role}\n{text}".encode("utf-8")).hexdigest()
        if key not in seen:
            seen.add(key)
            deduped.append((block_role, text))
    return deduped


def remove_prefix_duplicates(blocks: list[tuple[str, str]]) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    for index, (role, text) in enumerate(blocks):
        normalized = normalize_for_compare(text)
        is_prefix_duplicate = False
        for later_role, later_text in blocks[index + 1 : index + 3]:
            later_normalized = normalize_for_compare(later_text)
            if role == later_role and later_normalized.startswith(normalized) and len(later_normalized) > len(normalized) + 20:
                is_prefix_duplicate = True
                break
        if not is_prefix_duplicate:
            result.append((role, text))
    return result


def normalize_for_compare(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def is_noise_line(line: str) -> bool:
    if any(char in line for char in "╭╰╮╯│"):
        return True
    if BOX_RE.match(line):
        return True
    if line.startswith(STATUS_PREFIXES):
        return True
    if line.startswith("~/") or "| ctx:" in line or "auto mode on" in line:
        return True
    if "Claude Code v" in line or "Welcome back" in line:
        return True
    if "Tips for getting" in line or "What's new" in line:
        return True
    if re.match(r"^[^\s@]+@[^\s@]+.*\bclaude --name\b", line):
        return True
    return False


def trim_noise(lines: list[str]) -> list[str]:
    trimmed = lines[:]
    while trimmed and not trimmed[0].strip():
        trimmed.pop(0)
    while trimmed and not trimmed[-1].strip():
        trimmed.pop()
    return trimmed


def export_markdown(socket: str, session: str, out_dir: Path) -> Path:
    if not session_exists(socket, session):
        raise BridgeError(f"tmux session is not running: {session}\nsocket: {socket}")
    out_dir.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now().astimezone()
    safe_session = re.sub(r"[^A-Za-z0-9_.-]+", "_", session).strip("_") or "tmux"
    out_file = out_dir / f"{now.strftime('%Y-%m-%d_%H-%M-%S')}-{safe_session}.md"
    info = pane_info(socket, session)
    created = tmux(socket, ["display-message", "-p", "-t", session, "#{t:session_created}"]).strip()
    raw = capture_pane(socket, session)
    blocks = normalized_blocks(raw)

    with out_file.open("w", encoding="utf-8") as handle:
        handle.write(f"# tmux dialog: {session}\n\n")
        handle.write(f"- Exported: `{now.strftime('%Y-%m-%d %H:%M:%S %Z')}`\n")
        handle.write(f"- Socket: `{socket}`\n")
        handle.write(f"- Session: `{session}`\n")
        handle.write(f"- Pane: `{info['pane']}`\n")
        handle.write(f"- Current command: `{info['command']}`\n")
        handle.write(f"- Current path: `{info['path']}`\n")
        handle.write(f"- Session created: `{created}`\n")
        handle.write(f"- Detected state: `{detect_state(capture_pane(socket, session, lines=80))}`\n\n")
        handle.write("## View Live\n\n")
        handle.write("```bash\n")
        handle.write(f"tmux -S {shell_quote(socket)} attach -t {shell_quote(session)}\n")
        handle.write("```\n\n")
        handle.write("Scroll with mouse wheel/trackpad, or `Ctrl-b [` then `PgUp`/`PgDn`; press `q` to exit copy mode.\n\n")
        handle.write("## Normalized Dialogue\n\n")
        if blocks:
            for block_role, text in blocks:
                handle.write(f"### {block_role}\n\n")
                handle.write(text.strip())
                handle.write("\n\n")
        else:
            handle.write("_No normalized dialogue blocks detected._\n\n")
        handle.write("## Raw Transcript\n\n")
        handle.write("```text\n")
        handle.write(raw.rstrip())
        handle.write("\n```\n")
    return out_file


def shell_quote(value: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9_./:-]+", value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage a Claude Code tmux bridge.")
    parser.add_argument("--socket", default=DEFAULT_SOCKET)
    parser.add_argument("--session", default=DEFAULT_SESSION)
    parser.add_argument("--workdir", default=str(DEFAULT_WORKDIR))
    parser.add_argument("--claude-name", default=DEFAULT_CLAUDE_NAME)
    parser.add_argument("--shell", default=DEFAULT_SHELL)
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--derive-from-workdir", action="store_true")

    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("names")
    sub.add_parser("start")
    sub.add_parser("open")
    sub.add_parser("state")
    sub.add_parser("export")
    sub.add_parser("stop")

    manifest = sub.add_parser("manifest")
    manifest.add_argument("--task", default="Claude tmux collaboration")
    manifest.add_argument("--output", default="docs/claude-session-manifest.md")

    send = sub.add_parser("send")
    send.add_argument("prompt")
    send.add_argument("--timeout", type=float, default=60.0)
    send.add_argument("--no-auto-export", action="store_true")

    send_file = sub.add_parser("send-file")
    send_file.add_argument("prompt_file")
    send_file.add_argument("--prepend")
    send_file.add_argument("--timeout", type=float, default=60.0)
    send_file.add_argument("--no-auto-export", action="store_true")
    return parser


def resolve_config(args: argparse.Namespace) -> tuple[str, str, Path, Path]:
    workdir = Path(args.workdir).expanduser().resolve()
    socket = args.socket
    session = args.session
    if args.derive_from_workdir:
        socket, session = derive_names(workdir, "codex_claude")
    return socket, session, workdir, Path(args.out_dir).expanduser()


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    socket, session, workdir, out_dir = resolve_config(args)

    try:
        if args.command == "names":
            print(f"socket={socket}")
            print(f"session={session}")
            print(f"attach=tmux -S {shell_quote(socket)} attach -t {shell_quote(session)}")
            return 0
        if args.command == "start":
            start_session(socket, session, workdir, args.claude_name, args.shell)
            print(f"socket={socket}")
            print(f"session={session}")
            print(f"attach=tmux -S {shell_quote(socket)} attach -t {shell_quote(session)}")
            print(f"export={Path(__file__).resolve()} --socket {shell_quote(socket)} --session {shell_quote(session)} export")
            return 0
        if args.command == "open":
            start_session(socket, session, workdir, args.claude_name, args.shell)
            configure_tmux(socket)
            tmux(socket, ["display-message", "-t", session, "Scroll: mouse wheel/trackpad, or Ctrl-b [ then PgUp/PgDn/q"], check=False)
            os.execvp("tmux", ["tmux", "-S", socket, "attach", "-t", session])
        if args.command == "state":
            if not session_exists(socket, session):
                print("missing")
                return 1
            print(detect_state(capture_pane(socket, session, lines=80)))
            return 0
        if args.command == "export":
            print(export_markdown(socket, session, out_dir))
            return 0
        if args.command == "manifest":
            print(write_manifest(socket, session, workdir, out_dir, args.task, Path(args.output)))
            return 0
        if args.command == "stop":
            exported = export_markdown(socket, session, out_dir)
            tmux(socket, ["kill-session", "-t", session], capture=False)
            print(exported)
            return 0
        if args.command == "send":
            if not session_exists(socket, session):
                start_session(socket, session, workdir, args.claude_name, args.shell)
            auto_export_dir = None if args.no_auto_export else out_dir
            print(send_prompt(socket, session, args.prompt, args.timeout, auto_export_dir))
            return 0
        if args.command == "send-file":
            if not session_exists(socket, session):
                start_session(socket, session, workdir, args.claude_name, args.shell)
            auto_export_dir = None if args.no_auto_export else out_dir
            print(send_prompt_file(socket, session, Path(args.prompt_file).expanduser(), args.timeout, auto_export_dir, args.prepend))
            return 0
    except BridgeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
