"""Build a human-readable patch for the changed files."""

from __future__ import annotations

import difflib
from pathlib import Path

from .changes import Changes
from .paths import Layout

#: Files bigger than this are not rendered as a text diff.
MAX_READ_BYTES = 2 * 1024 * 1024


def _read(path: Path) -> bytes | None:
    """Read a file, or return None when it is too large to diff."""

    try:
        if path.stat().st_size > MAX_READ_BYTES:
            return None
    except OSError:
        return b""
    try:
        return path.read_bytes()
    except OSError:
        return b""


def _is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def _file_lines(layout: Layout, relative: str, kind: str) -> list[str]:
    before = b"" if kind == "A" else _read(layout.baseline / relative)
    after = b"" if kind == "D" else _read(layout.absolute(relative))

    if before is None or after is None:
        limit = MAX_READ_BYTES // (1024 * 1024)
        return [f"--- a/{relative}", f"+++ b/{relative}", f"(file is larger than {limit} MB - diff not shown)"]

    if _is_binary(before) or _is_binary(after):
        return [f"--- a/{relative}", f"+++ b/{relative}", "(binary file - diff not shown)"]

    if before == after:
        return []

    before_text = before.decode("utf-8", "replace").splitlines()
    after_text = after.decode("utf-8", "replace").splitlines()
    return list(
        difflib.unified_diff(
            before_text,
            after_text,
            fromfile=f"a/{relative}",
            tofile=f"b/{relative}",
            lineterm="",
        )
    )


def build_patch(layout: Layout, changes: Changes, max_lines: int = 400) -> str:
    """Return a unified patch, truncated to ``max_lines`` lines."""

    if max_lines <= 0:
        return ""

    order = (
        [("M", relative) for relative in changes.modified]
        + [("D", relative) for relative in changes.deleted]
        + [("A", relative) for relative in changes.added]
    )

    output: list[str] = []
    room = max_lines
    truncated = False

    for kind, relative in order:
        if room <= 0:
            truncated = True
            break
        lines = _file_lines(layout, relative, kind)
        if len(lines) > room:
            output.extend(lines[:room])
            room = 0
            truncated = True
            break
        output.extend(lines)
        room -= len(lines)
        if room > 0:
            output.append("")
            room -= 1

    text = "\n".join(output).rstrip("\n")
    if truncated:
        note = f"... diff truncated ({max_lines}-line limit, raise --max-lines)"
        text = f"{text}\n{note}" if text else note
    return text
