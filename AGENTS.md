# guoji - project notes

Sandbox for AI agents: snapshot the project and roll changes back.

## Idea

- `/guoji` - start a sandbox: snapshot the current project state into `.guoji/`.
- `/guoji restore` - remove the sandbox and ask: apply the changes or discard them.
- Snapshot/rollback ignore list: `.git`, `node_modules`, `.guoji`, caches,
  venvs, and build output (`build`, `dist`, `*.egg-info`, coverage);
  extendable via `guoji.json`.
- Stack: Python 3.9+, standard library only. Published on PyPI as `guoji`.

## Agreed decisions

1. Mechanism - copy the files into `.guoji/baseline` (without `.git` and
   `node_modules`), no separate working directory and no junctions.
2. Interface - slash command `/guoji [restore|status|diff|start]`, powered by the
   Python CLI (`guoji <command>` or `python -m guoji`).
3. `restore` - shows the file list and diff, asks "apply or discard", then removes
   `.guoji/`.
4. The sandbox lives inside the project: `.guoji/` (add it to `.gitignore`).
5. `guoji init` - interactive agent picker: OpenCode, Claude Code, Codex.
   `--agent ID` / `--all` / `--global` / `--force` for non-interactive use.
6. `guoji start` appends `.guoji/` to an existing `.gitignore` before snapshotting,
   once and with the file's line endings preserved.

## Where the integration is installed

| Agent | Project | Global |
| --- | --- | --- |
| OpenCode | `.opencode/commands/guoji.md` | `~/.config/opencode/commands/guoji.md` |
| Claude Code | `.claude/commands/guoji.md` | `~/.claude/commands/guoji.md` |
| Codex | `.codex/skills/guoji/SKILL.md` | `~/.codex/skills/guoji/SKILL.md` |

## Layout

- `guoji/cli.py` - start / status / diff / restore / init / install
- `guoji/agents.py` - agent definitions and install paths
- `guoji/templates.py` - integration prompts for OpenCode, Claude Code, Codex
- `guoji/paths.py` - layout, config, ignore rules
- `guoji/snapshot.py` - baseline and manifest
- `guoji/changes.py` - compare the project with the snapshot
- `guoji/diffing.py` - unified diff with a line limit
- `guoji/restore.py` - apply / discard
- `guoji/ui.py` - colors and reports
- `guoji/py.typed` - typing marker
- `bin/guoji.py` - run without installing
- `tests/test_guoji.py` - unittest suite
- `.github/workflows/` - CI and PyPI publishing (trusted publishing)
- `pyproject.toml`, `LICENSE`, `CHANGELOG.md` - packaging

## Rules for agents

- For `/guoji`, do not edit files yourself - only run the CLI.
- Never delete `.guoji` manually and never add `--yes` without explicit consent.
- Exit code `2` from `restore`/`init` means "a decision is required", not an error.
- Tests: `python -m unittest discover -s tests -v`.
- The version lives in `guoji/__init__.py`; bump it and update `CHANGELOG.md` on release.
