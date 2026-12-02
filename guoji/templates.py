"""Prompt templates shipped by ``guoji init``."""

from __future__ import annotations

from pathlib import Path

OPENCODE = """---
description: guoji - sandbox for AI agents: start, status, diff, restore
---
You are operating the guoji sandbox. Do not edit project files yourself - only run the CLI.

The user invoked: `/guoji $ARGUMENTS`

Mode: if there are no arguments - `start`; otherwise the first argument (`$1`).

1. Run via the shell tool: `{{GUOJI}} <mode>`
   (modes: `start`, `status`, `diff`, `restore`).
2. Exit code 0 - briefly summarize the result: what happened and how many files were affected.
3. Exit code 2 - the CLI found changes and is waiting for a decision. Show the file list and the diff,
   then ask via the question tool: "Apply the changes and leave the sandbox?"
   Options: "Apply" (keep the files), "Discard" (restore the snapshot), "Cancel".
   After the answer run `{{GUOJI}} restore --apply` or `{{GUOJI}} restore --discard`.
   Do nothing if the user cancels.
4. Any other exit code - show the error and suggest a fix.

Rules:
- never add `--yes` without the user's explicit consent;
- never delete the `.guoji` directory manually;
- if the user cancels, leave the sandbox untouched.
"""

CLAUDE = """---
description: guoji - sandbox: start, status, diff, restore
argument-hint: "[restore|status|diff|start]"
disable-model-invocation: true
---
You are operating the guoji sandbox. Do not edit project files yourself - only run the CLI.

The user invoked: `/guoji $ARGUMENTS`

Mode: if there are no arguments - `start`; otherwise the first argument
(`restore`, `status`, `diff`, or `start`).

1. Run via Bash: `{{GUOJI}} <mode>`.
2. Exit code 0 - briefly summarize the result: what happened and how many files were affected.
3. Exit code 2 - the CLI found changes and is waiting for a decision. Show the file list and the diff,
   then ask the user in chat: "Apply the changes and leave the sandbox?"
   Wait for the answer and run `{{GUOJI}} restore --apply` (apply) or
   `{{GUOJI}} restore --discard` (discard). If the user cancels, do nothing.
4. Any other exit code - show the error and suggest a fix.

Rules:
- never add `--yes` without the user's explicit consent;
- never delete the `.guoji` directory manually;
- if the user cancels, leave the sandbox untouched.
"""

CODEX = """---
name: guoji
description: Sandbox for AI agents. Starts a sandbox by snapshotting the project (guoji start), shows changes (guoji status / guoji diff), and closes it with guoji restore by either applying or discarding them. Use when the user asks to start a sandbox, review sandbox changes, or roll the project back.
---
# guoji sandbox

You are operating the guoji sandbox. Do not edit project files yourself - only run the CLI.

Infer the mode from the user's request:
- start a sandbox -> `start`;
- see what changed -> `status` or `diff`;
- leave, apply, or discard -> `restore`.

1. Run via the shell: `{{GUOJI}} <mode>`.
2. Exit code 0 - briefly summarize the result: what happened and how many files were affected.
3. Exit code 2 - the CLI found changes and is waiting for a decision. Show the file list and the diff,
   then ask the user in chat: "Apply the changes or discard them?"
   After the answer run `{{GUOJI}} restore --apply` or `{{GUOJI}} restore --discard`.
4. Any other exit code - show the error and suggest a fix.

Rules:
- never add `--yes` without the user's explicit consent;
- never delete the `.guoji` directory manually;
- if the user cancels, leave the sandbox untouched.
"""


def launcher_command() -> str:
    """Command line that works both from a checkout and from an installed wheel."""

    package_dir = Path(__file__).resolve().parent
    launcher = package_dir.parent / "bin" / "guoji.py"
    if launcher.is_file():
        return f'python "{launcher}"'
    return "guoji"


def _render(template: str) -> str:
    return template.replace("{{GUOJI}}", launcher_command())


def opencode_command() -> str:
    return _render(OPENCODE)


def claude_command() -> str:
    return _render(CLAUDE)


def codex_skill() -> str:
    return _render(CODEX)


def render_command_template() -> str:
    """Backward-compatible alias used by ``guoji install``."""

    return opencode_command()
