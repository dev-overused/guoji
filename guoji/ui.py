"""Terminal styling and change reports."""

from __future__ import annotations

import os
import sys

from .changes import Changes

RESET = "\x1b[0m"


def color_enabled(stream=None, no_color: bool = False) -> bool:
    stream = stream if stream is not None else sys.stdout
    if no_color or os.environ.get("NO_COLOR"):
        return False
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError):
        return False


class Style:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    def _paint(self, text: str, code: str) -> str:
        if not self.enabled:
            return text
        return f"\x1b[{code}m{text}{RESET}"

    def bold(self, text: str) -> str:
        return self._paint(text, "1")

    def dim(self, text: str) -> str:
        return self._paint(text, "2")

    def green(self, text: str) -> str:
        return self._paint(text, "32")

    def yellow(self, text: str) -> str:
        return self._paint(text, "33")

    def red(self, text: str) -> str:
        return self._paint(text, "31")

    def cyan(self, text: str) -> str:
        return self._paint(text, "36")


def format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    value = float(size)
    for unit in ("KB", "MB", "GB"):
        value /= 1024.0
        if value < 1024.0:
            return f"{value:.1f} {unit}"
    return f"{value:.1f} TB"


def format_changes(changes: Changes, style: Style) -> str:
    if changes.is_empty():
        return style.dim("No changes.")

    lines = [
        f"Changed files: {style.bold(str(changes.total))} "
        f"({style.green('+' + str(len(changes.added)))} "
        f"{style.yellow('~' + str(len(changes.modified)))} "
        f"{style.red('-' + str(len(changes.deleted)))})"
    ]

    for relative in changes.added:
        _, after = changes.sizes.get(relative, (0, 0))
        lines.append(f"  {style.green('A')} {relative} ({format_size(after)})")
    for relative in changes.modified:
        before, after = changes.sizes.get(relative, (0, 0))
        lines.append(
            f"  {style.yellow('M')} {relative} "
            f"({format_size(before)} -> {format_size(after)})"
        )
    for relative in changes.deleted:
        before, _ = changes.sizes.get(relative, (0, 0))
        lines.append(f"  {style.red('D')} {relative} ({format_size(before)})")

    return "\n".join(lines)
