"""Reading (and, for the launcher fix, writing) Heroic's own config files."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gog_companion.paths import Settings
from gog_companion.registry import write_json_atomic


def read_json(path: Path) -> Any:
    """Parse a JSON file, or return ``None`` if it is missing or malformed."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@dataclass
class InstalledGame:
    game_id: str
    install_path: Path


def installed_games(settings: Settings) -> list[InstalledGame]:
    """Heroic's ``gog_store/installed.json``: the authoritative install list."""
    data = read_json(settings.heroic_installed_file)
    if not isinstance(data, dict):
        return []
    out = []
    for item in data.get("installed") or []:
        if not isinstance(item, dict):
            continue
        gid, path = item.get("appName"), item.get("install_path")
        if gid and path:
            out.append(InstalledGame(str(gid), Path(path)))
    return out


def game_config(settings: Settings, game_id: str) -> dict[str, Any]:
    """The per-game settings block from ``GamesConfig/<id>.json`` (``{}`` if absent)."""
    data = read_json(settings.games_config_file(game_id))
    if isinstance(data, dict) and isinstance(data.get(game_id), dict):
        return data[game_id]
    return {}


def _prefix_and_runner(cfg: dict[str, Any]) -> tuple[str, str]:
    prefix = cfg.get("winePrefix") or ""
    wv = cfg.get("wineVersion") if isinstance(cfg.get("wineVersion"), dict) else {}
    return str(prefix), str(wv.get("name") or "")


def find_prefix_and_runner(settings: Settings, game_id: str, name: str) -> tuple[str, str]:
    """Best-effort Wine prefix + runner name Heroic uses for a game.

    Prefers ``GamesConfig/<id>.json``; falls back to scanning every GamesConfig
    file for an entry whose ``gameName``/``title`` matches.
    """
    prefix, runner = _prefix_and_runner(game_config(settings, game_id))
    if prefix:
        return prefix, runner

    cfg_dir = settings.heroic_games_config_dir
    if not cfg_dir.is_dir():
        return "", runner
    for f in sorted(cfg_dir.glob("*.json")):
        data = read_json(f)
        if not isinstance(data, dict):
            continue
        for value in data.values():
            if not isinstance(value, dict):
                continue
            if name and (value.get("gameName") == name or value.get("title") == name):
                p, r = _prefix_and_runner(value)
                if p:
                    return p, r
    return "", runner


@dataclass
class ProtonBuild:
    proton: Path  # the `proton` launcher script
    wine: Path
    wineserver: Path

    @property
    def name(self) -> str:
        return self.proton.parent.name


def _is_exe(p: Path) -> bool:
    return p.is_file() and os.access(p, os.X_OK)


def proton_for(settings: Settings, game_id: str) -> ProtonBuild | None:
    """The exact Proton build Heroic configured for this game, if it is a Proton runner.

    Field note #3: running the *system* wine against a Proton-created prefix
    fails with DLL loader errors, because the two builds' builtin DLLs differ.
    Everything that touches a prefix must use this build's own binaries.
    """
    wv = game_config(settings, game_id).get("wineVersion")
    if not isinstance(wv, dict) or wv.get("type") != "proton" or not wv.get("bin"):
        return None
    proton = Path(wv["bin"])
    files = proton.parent / "files/bin"
    return ProtonBuild(proton=proton, wine=files / "wine", wineserver=files / "wineserver")


def proton_tools(settings: Settings, game_id: str) -> ProtonBuild | None:
    """Like :func:`proton_for`, but only if its wine + wineserver binaries really exist."""
    build = proton_for(settings, game_id)
    if build and _is_exe(build.wine) and _is_exe(build.wineserver):
        return build
    return None


def runner_type(settings: Settings, game_id: str) -> str:
    wv = game_config(settings, game_id).get("wineVersion")
    return str(wv.get("type") or "") if isinstance(wv, dict) else ""


def set_target_exe(settings: Settings, game_id: str, exe: Path) -> bool:
    """Write Heroic's per-game ``targetExe`` unless the user already set something else.

    Only a secondary measure (field note #16): a running Heroic rewrites this
    file from memory and clobbers it. The manifest edit is the real fix.
    """
    path = settings.games_config_file(game_id)
    data = read_json(path)
    if not isinstance(data, dict) or not isinstance(data.get(game_id), dict):
        return False
    existing = data[game_id].get("targetExe")
    if existing and existing != str(exe):
        return False
    data[game_id]["targetExe"] = str(exe)
    write_json_atomic(path, data)
    return True


def clear_target_exe(settings: Settings, game_id: str, only_if: Path) -> bool:
    """Undo :func:`set_target_exe`, but only if it still holds the value we wrote."""
    path = settings.games_config_file(game_id)
    data = read_json(path)
    if not isinstance(data, dict) or not isinstance(data.get(game_id), dict):
        return False
    if data[game_id].get("targetExe") != str(only_if):
        return False
    data[game_id]["targetExe"] = None
    write_json_atomic(path, data)
    return True
