"""Create and read the baseline snapshot stored in ``.guoji/``."""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone
from typing import Any

from .errors import AlreadyActive, GuojiError, NotActive
from .fsutil import file_hash, force_rmtree
from .paths import Config, Layout, iter_files

SCHEMA_VERSION = 1


def start(layout: Layout, config: Config, force: bool = False) -> dict[str, Any]:
    """Snapshot the current project state into ``.guoji/baseline``."""

    if layout.sandbox.exists():
        if not force:
            raise AlreadyActive(
                f"sandbox is already running ({layout.sandbox}). "
                "Run /guoji restore first or use start --force."
            )
        force_rmtree(layout.sandbox)

    layout.baseline.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict[str, Any]] = {}

    for relative, source in iter_files(layout, config):
        target = layout.baseline / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        files[relative] = {
            "sha256": file_hash(target),
            "size": target.stat().st_size,
        }

    manifest: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "tool": "guoji",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "root": str(layout.root),
        "ignore": list(config.ignore),
        "files": files,
    }
    write_manifest(layout, manifest)
    return manifest


def write_manifest(layout: Layout, manifest: dict[str, Any]) -> None:
    path = layout.manifest
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )
    os.replace(temporary, path)


def read_manifest(layout: Layout) -> dict[str, Any]:
    path = layout.manifest
    if not path.is_file():
        raise NotActive("sandbox is not running. Start with /guoji.")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GuojiError(f"failed to read {path}: {exc}") from exc

    if not isinstance(data, dict) or data.get("schema") != SCHEMA_VERSION:
        raise GuojiError("manifest is corrupted or was created by another version of guoji.")
    if not isinstance(data.get("files"), dict):
        raise GuojiError("manifest is corrupted: no file list.")
    return data
