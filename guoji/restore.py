"""Roll the project back to the baseline snapshot."""

from __future__ import annotations

from dataclasses import dataclass

from .changes import Changes
from .fsutil import copy_file, force_rmtree, prune_empty_dirs, remove_file
from .paths import Layout


@dataclass
class DiscardReport:
    restored: int = 0
    removed: int = 0


def discard(layout: Layout, changes: Changes) -> DiscardReport:
    """Delete files created after the snapshot and restore changed ones."""

    report = DiscardReport()

    for relative in changes.added:
        target = layout.absolute(relative)
        if remove_file(target):
            report.removed += 1
            prune_empty_dirs(target.parent, layout.root)

    for relative in sorted(set(changes.modified) | set(changes.deleted)):
        copy_file(layout.baseline / relative, layout.absolute(relative))
        report.restored += 1

    force_rmtree(layout.sandbox)
    return report
