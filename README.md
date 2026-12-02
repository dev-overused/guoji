# guoji

[![PyPI](https://img.shields.io/pypi/v/guoji.svg)](https://pypi.org/project/guoji/)
[![Python](https://img.shields.io/pypi/pyversions/guoji.svg)](https://pypi.org/project/guoji/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-dev--overused%2Fguoji-181717?logo=github)](https://github.com/dev-overused/guoji)

A sandbox for AI agents: before work starts the agent records the project state, and
later a single command either keeps the changes or rolls everything back.

```
/guoji            # start a sandbox (snapshot the project)
/guoji restore    # leave: apply the changes or discard them
```

Works with **OpenCode**, **Claude Code**, and **Codex**.

## Install

```sh
pip install guoji
guoji init
```

`guoji init` asks which agents to set up:

```
Which agent(s) should I set up?
  1) OpenCode     .opencode/commands/guoji.md  (detected)
  2) Claude Code  .claude/commands/guoji.md
  3) Codex        .codex/skills/guoji/SKILL.md
Selection [1,2,3, a=all] (Enter - opencode):
Install for the project or globally? [p] project / [g] global (Enter - project):
```

Non-interactive:

```sh
guoji init --agent opencode          # one agent
guoji init --agent opencode,claude   # several
guoji init --all                     # all three
guoji init --all --global            # into the user's personal folders
guoji init --all --force             # overwrite existing files
```

| Agent | Project file | Global |
| --- | --- | --- |
| OpenCode | `.opencode/commands/guoji.md` | `~/.config/opencode/commands/guoji.md` |
| Claude Code | `.claude/commands/guoji.md` | `~/.claude/commands/guoji.md` |
| Codex | `.codex/skills/guoji/SKILL.md` | `~/.codex/skills/guoji/SKILL.md` |

`guoji install` is the legacy shortcut that only sets up OpenCode.

## How it works

`guoji` does not copy the project into a separate directory and does not swap the
working directory. Instead it takes a snapshot (baseline) inside the project:

```
project/
  .guoji/
    baseline/        # copy of the files at start time
    manifest.json    # hashes and sizes of the files
```

The agent keeps working in the normal project, and `restore` compares the current
files with the snapshot:

- `--apply` — keep everything as is and remove the sandbox;
- `--discard` — restore modified and deleted files from the snapshot, remove files
  created after the start, and clean up `.guoji/`.

The list of changes and a unified diff are shown before the rollback.

## Commands

| Command | What it does |
| --- | --- |
| `guoji start` | Snapshot the current project state |
| `guoji status` | Show when the snapshot was created and what changed |
| `guoji diff` | Change list + diff (`--name-only`, `--max-lines N`) |
| `guoji restore` | Show the changes and ask: apply or discard |
| `guoji restore --apply` | Keep the changes, remove the sandbox |
| `guoji restore --discard` | Restore the snapshot, remove the sandbox |
| `guoji restore --dry-run` | Show the plan, change nothing |
| `guoji init` | Set up the integration for OpenCode / Claude Code / Codex |
| `guoji install` | Install `/guoji` into OpenCode only |
| `guoji --version` | Print the version |

Global flags: `--root <dir>` (defaults to the current directory), `--no-color`.

Exit codes: `0` — success, `1` — error, `2` — a decision is required
(`restore` or `init` without the needed flags in a non-interactive session).

## What is ignored

By default the snapshot skips:

`.git`, `node_modules`, `.guoji`, `__pycache__`, `.venv`, `venv`,
caches (`.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `.tox`, `.nox`),
build output (`build`, `dist`, `*.egg-info`, `*.egg`, `.eggs`, `.coverage`,
`htmlcov`, `coverage.xml`), and OS files (`.DS_Store`, `Thumbs.db`).

Add your own rules in `guoji.json` at the project root:

```json
{
  "ignore": ["dist", "*.log", "coverage/"]
}
```

A pattern without `/` matches any path component (`node_modules`); a pattern with
`/` matches the whole relative path (`docs/generated`).

If the project already has a `.gitignore`, `guoji start` appends `.guoji/` to it
before taking the snapshot, so the sandbox never shows up in git. The entry is
added once and existing line endings are preserved. If there is no `.gitignore`,
guoji leaves it alone.

## Example

```
$ /guoji
Sandbox started.
  project:   C:\work\app
  snapshot:  C:\work\app\.guoji
  files:     128
  ignore:    .git, node_modules, .guoji, ...

$ /guoji restore
guoji restore
Changed files: 3 (+1 ~2 -0)
  A src/new.ts (1.2 KB)
  M src/api.ts (3.4 KB -> 3.9 KB)
  ...
--- a/src/api.ts
+++ b/src/api.ts
@@ -1,3 +1,3 @@
-old
+new

What should we do with the changes?
  [a] apply / [d] discard / [q] cancel:
```

## Limitations

- Rollback only covers project files that are not in the ignore list. Changes in
  `.git`, `node_modules`, databases, running processes, and files outside the project
  are not restored.
- Symbolic links and junction directories are skipped.
- Files larger than 2 MB are not rendered in the diff (they are still copied and
  rolled back).
- The snapshot lives in `.guoji/` and is not protected from deletion: `guoji start`
  adds `.guoji/` to an existing `.gitignore`, but do not remove the directory by hand
  while working.

## Publishing to PyPI

The package follows modern packaging rules: `pyproject.toml`, `py.typed`, a console
script, and the version is read from `guoji/__init__.py`.

```sh
python -m pip install build twine
python -m build
python -m twine check dist/*
python -m twine upload dist/*        # or: python -m twine upload --repository testpypi dist/*
```

GitHub Actions already has `.github/workflows/publish.yml` with trusted publishing:

1. On PyPI -> *Publishing*, add a trusted publisher for the repository
   (workflow `publish.yml`, environment `pypi`).
2. Create a GitHub Release - the workflow builds and publishes the package.

Before a release:

- bump the version in `guoji/__init__.py`;
- update `CHANGELOG.md`;
- run the tests: `python -m unittest discover -s tests -v`.

## Development

```sh
python -m unittest discover -s tests -v
python -m guoji init --agent opencode --force
```

## License

MIT - see [LICENSE](LICENSE).

## Contributors

- [sukiop](https://github.com/dev-overused)
- [opencode-agent](https://github.com/opencode-agent)
