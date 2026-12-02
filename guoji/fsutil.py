"""Small filesystem helpers that behave the same on Windows and POSIX."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
from pathlib import Path

CHUNK_SIZE = 1 << 20


def file_hash(path: Path) -> str:
    """Return the SHA-256 hex digest of a file."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(block)
    return digest.hexdigest()


def _make_writable(path: Path) -> None:
    try:
        mode = path.stat().st_mode
        os.chmod(path, mode | stat.S_IWRITE)
    except OSError:
        pass


def copy_file(source: Path, target: Path) -> None:
    """Copy ``source`` over ``target``, creating parents and clearing read-only."""

    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        _make_writable(target)
    shutil.copy2(source, target)


def remove_file(path: Path) -> bool:
    """Delete a file if it exists. Returns True when something was removed."""

    if not path.exists() and not path.is_symlink():
        return False
    _make_writable(path)
    path.unlink()
    return True


def prune_empty_dirs(directory: Path, stop: Path) -> None:
    """Remove ``directory`` and its empty parents, but never ``stop`` itself."""

    stop = stop.resolve()
    current = directory
    while current != stop:
        try:
            relative = current.resolve().relative_to(stop)
        except (OSError, ValueError):
            return
        if not relative.parts:
            return
        try:
            current.rmdir()
        except OSError:
            return
        current = current.parent


def force_rmtree(path: Path) -> None:
    """Remove a directory tree even when it contains read-only files."""

    if not path.exists():
        return
    for dirpath, dirnames, filenames in os.walk(path):
        for name in dirnames:
            _make_writable(Path(dirpath) / name)
        for name in filenames:
            _make_writable(Path(dirpath) / name)
    shutil.rmtree(path)
