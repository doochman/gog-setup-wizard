"""The game registry: ``~/.config/gog-companion/registry.json``.

One JSON object per game. The format is identical to the original bash
script's, so an existing registry keeps working, and unknown keys are kept as
they are.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

Entry = dict[str, Any]

#: Every status a game can be in, in the order ``list`` reports them.
STATUSES = (
    "ok",
    "needs_deps",
    "missing_prefix",
    "missing_exe",
    "broken_launcher",
    "unknown_prefix",
    "unverified",
)


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def write_json_atomic(path: Path, data: Any, indent: int = 2) -> None:
    """Write JSON next to the target, then rename over it: never a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=indent, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class Registry:
    def __init__(self, path: Path):
        self.path = path
        self.entries: list[Entry] = []

    @classmethod
    def load(cls, path: Path) -> Registry:
        reg = cls(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                reg.entries = [e for e in data if isinstance(e, dict)]
        except FileNotFoundError:
            pass
        return reg

    def save(self) -> None:
        write_json_atomic(self.path, self.entries)

    def __len__(self) -> int:
        return len(self.entries)

    def __iter__(self) -> Iterator[Entry]:
        return iter(self.entries)

    def get(self, game_id: str) -> Entry | None:
        return next((e for e in self.entries if e.get("id") == game_id), None)

    def upsert(self, entry: Entry) -> None:
        """Insert, or update in place keyed by ``id`` (a fresh scan resets status)."""
        existing = self.get(entry["id"])
        if existing is None:
            self.entries.append(entry)
        else:
            existing.update(entry)

    def prune_missing(self) -> list[Entry]:
        """Drop entries whose install folder no longer exists; returns what was dropped."""
        gone = [e for e in self.entries if e.get("path") and not Path(e["path"]).is_dir()]
        self.entries = [e for e in self.entries if e not in gone]
        return gone

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for e in self.entries:
            st = e.get("status") or "unverified"
            out[st] = out.get(st, 0) + 1
        return out


def new_entry(
    *,
    game_id: str,
    name: str,
    path: Path,
    info_file: Path | None,
    executable: Path | None,
    wine_prefix: str,
    runner: str,
    engine: str,
    wrapper_present: bool,
    launcher_override: Path | None,
) -> Entry:
    return {
        "id": game_id,
        "name": name,
        "path": str(path),
        "info_file": str(info_file) if info_file else "",
        "executable": str(executable) if executable else "",
        "wine_prefix": wine_prefix,
        "runner": runner,
        "engine": engine,
        "wrapper_present": wrapper_present,
        "launcher_override": str(launcher_override) if launcher_override else "",
        "status": "unverified",
        "missing_dependencies": [],
        "last_scanned": now_iso(),
        "last_verified": None,
    }
