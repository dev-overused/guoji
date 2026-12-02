# Changelog

## 0.1.2 - 2026-12-02

- The snapshot now ignores common generated artifacts by default: `build/`,
  `dist/`, `*.egg-info`, `*.egg`, `.eggs/`, `.tox/`, `.nox/`, `.coverage`,
  `htmlcov/`, and `coverage.xml`.

## 0.1.1 - 2026-12-02

- `guoji start` appends `.guoji/` to an existing `.gitignore` before snapshotting
  (once, preserving line endings). `guoji init` does the same during setup.

## 0.1.0 - 2026-12-02

- `guoji start` - snapshot the project into `.guoji/` (baseline + manifest).
- `guoji status` / `guoji diff` - change list and unified diff.
- `guoji restore` - show the changes and choose: apply or discard.
- Ignore `.git`, `node_modules`, `.guoji`, caches and venvs; extend via `guoji.json`.
- `guoji init` - interactive setup for OpenCode, Claude Code, and Codex.
- `guoji install` - backward-compatible shortcut that installs the OpenCode command.
- PyPI packaging: `guoji` console script, `py.typed`, CI, and trusted publishing.
