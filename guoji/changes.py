"""Compare the current project tree with the baseline snapshot."""

from __future__ import annotations

from dataclasses import dataclass, field

from .fsutil import file_hash
from .paths import Config, Layout, iter_files


@dataclass
class Changes:
    """Files that differ from the snapshot."""

    added: list[str] = field(default_factory=list)
    modified: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    #: relative path -> (size before, size after); 0 means "did not exist".
    sizes: dict[str, tuple[int, int]] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return len(self.added) + len(self.modified) + len(self.deleted)

    def is_empty(self) -> bool:
        return self.total == 0


def scan(layout: Layout, config: Config, manifest: dict) -> Changes:
    known: dict[str, dict] = manifest["files"]
    changes = Changes()
    seen: set[str] = set()

    for relative, path in iter_files(layout, config):
        seen.add(relative)
        entry = known.get(relative)
        try:
            size = path.stat().st_size
        except OSError:
            continue

        if entry is None:
            changes.added.append(relative)
            changes.sizes[relative] = (0, size)
            continue

        if size != entry.get("size") or file_hash(path) != entry.get("sha256"):
            changes.modified.append(relative)
            changes.sizes[relative] = (int(entry.get("size", 0)), size)

    changes.added.sort()
    changes.modified.sort()
    changes.deleted = sorted(relative for relative in known if relative not in seen)
    for relative in changes.deleted:
        changes.sizes[relative] = (int(known[relative].get("size", 0)), 0)
    return changes
