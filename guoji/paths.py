"""Filesystem layout, configuration and ignore rules for the sandbox."""

from __future__ import annotations

import fnmatch
import json
import os
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Iterator, Sequence

from .errors import ConfigError

SANDBOX_DIRNAME = ".guoji"
BASELINE_DIRNAME = "baseline"
MANIFEST_FILENAME = "manifest.json"
CONFIG_FILENAME = "guoji.json"

#: Directory / file names that are never copied into the snapshot.
DEFAULT_IGNORE: tuple[str, ...] = (
    ".git",
    "node_modules",
    SANDBOX_DIRNAME,
    "__pycache__",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    "build",
    "dist",
    "*.egg-info",
    "*.egg",
    ".eggs",
    ".coverage",
    "htmlcov",
    "coverage.xml",
    ".DS_Store",
    "Thumbs.db",
)


@dataclass(frozen=True)
class Layout:
    """Where the project and its sandbox live."""

    root: Path

    @classmethod
    def discover(cls, start: str | os.PathLike[str] | None = None) -> "Layout":
        return cls(Path(start or os.getcwd()).resolve())

    @property
    def sandbox(self) -> Path:
        return self.root / SANDBOX_DIRNAME

    @property
    def baseline(self) -> Path:
        return self.sandbox / BASELINE_DIRNAME

    @property
    def manifest(self) -> Path:
        return self.sandbox / MANIFEST_FILENAME

    def absolute(self, relative: str) -> Path:
        return self.root / relative


@dataclass(frozen=True)
class Config:
    ignore: tuple[str, ...] = DEFAULT_IGNORE


def ensure_gitignore(layout: Layout) -> bool:
    """Append ``.guoji/`` to an existing ``.gitignore``.

    Returns ``True`` when the file was changed. The file is only touched when it
    already exists, and its line-ending style is preserved.
    """

    path = layout.root / ".gitignore"
    if not path.is_file():
        return False

    try:
        with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
            text = handle.read()
    except OSError:
        return False

    if any(line.strip().rstrip("/") == SANDBOX_DIRNAME for line in text.splitlines()):
        return False

    newline = "\r\n" if "\r\n" in text else "\n"
    if text and not text.endswith(("\n", "\r")):
        text += newline
    text += f"{SANDBOX_DIRNAME}/{newline}"

    try:
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    except OSError:
        return False
    return True


def load_config(layout: Layout) -> Config:
    """Read optional ``guoji.json`` and merge it with the defaults."""

    path = layout.root / CONFIG_FILENAME
    if not path.is_file():
        return Config()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"failed to read {path.name}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError(f"{path.name}: expected a JSON object")

    extra = data.get("ignore", [])
    if not isinstance(extra, list) or not all(isinstance(item, str) for item in extra):
        raise ConfigError(f'{path.name}: "ignore" must be a list of strings')

    patterns = list(DEFAULT_IGNORE)
    for pattern in extra:
        if pattern.strip() and pattern.strip() not in patterns:
            patterns.append(pattern.strip())
    return Config(ignore=tuple(patterns))


def is_ignored(relative: str, patterns: Sequence[str]) -> bool:
    """Match a project-relative POSIX path against the ignore patterns.

    A pattern without ``/`` matches any single path component (like
    ``node_modules``); a pattern with ``/`` matches the whole relative path.
    """

    path = PurePosixPath(relative)
    for pattern in patterns:
        if "/" in pattern:
            if fnmatch.fnmatchcase(path.as_posix(), pattern):
                return True
        elif any(fnmatch.fnmatchcase(part, pattern) for part in path.parts):
            return True
    return False


def _join(relative_dir: Path, name: str) -> str:
    if relative_dir.as_posix() == ".":
        return name
    return (relative_dir / name).as_posix()


def iter_files(layout: Layout, config: Config) -> Iterator[tuple[str, Path]]:
    """Yield ``(relative_posix_path, absolute_path)`` for regular project files.

    Ignored entries are skipped, and symlinked directories (including Windows
    junctions such as a linked ``node_modules``) are never followed.
    """

    root = layout.root
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        current = Path(dirpath)
        relative_dir = current.relative_to(root)

        kept: list[str] = []
        for name in dirnames:
            relative = _join(relative_dir, name)
            if is_ignored(relative, config.ignore):
                continue
            if (current / name).is_symlink():
                continue
            kept.append(name)
        dirnames[:] = kept

        for name in filenames:
            relative = _join(relative_dir, name)
            if is_ignored(relative, config.ignore):
                continue
            path = current / name
            if path.is_symlink():
                continue
            yield relative, path
