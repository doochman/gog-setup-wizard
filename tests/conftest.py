"""A fake world: a home directory with a Heroic install, a games folder, and
stand-in ``winetricks`` / ``wineserver`` binaries on PATH, so every code path
can run without Wine, Proton or a GOG account."""

from __future__ import annotations

import io
import json
import os
import stat
from pathlib import Path

import pytest

from gog_companion.console import Console
from gog_companion.context import Context
from gog_companion.paths import Settings
from gog_companion.registry import Registry

FAKE_WINETRICKS = """#!/bin/sh
# Installed verbs live in $WINEPREFIX/.verbs, one per line.
db="$WINEPREFIX/.verbs"
echo "$@" >> "$WINEPREFIX/.calls"
if [ "$1" = "list-installed" ]; then
    cat "$db" 2>/dev/null
    exit 0
fi
verb=""
for a in "$@"; do verb="$a"; done
# FAIL_<verb>=N fails the first N attempts.
fails=$(printenv "FAIL_$verb" || echo 0)
count=$(grep -c "^-q.* $verb\\$" "$WINEPREFIX/.calls")
if [ "$count" -le "$fails" ]; then exit 1; fi
echo "$verb" >> "$db"
"""


def _exe(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class World:
    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch):
        self.root = root
        self.home = root / "home"
        self.bin = root / "bin"
        self.games = self.home / "Games/Heroic"
        self.games.mkdir(parents=True)
        self.heroic = self.home / ".var/app/com.heroicgameslauncher.hgl/config/heroic"
        self.state = self.home / ".var/app/com.heroicgameslauncher.hgl/.local/state/Heroic"
        self.installed: list[dict] = []
        self.out = io.StringIO()

        _exe(self.bin / "winetricks", FAKE_WINETRICKS)
        _exe(self.bin / "wineserver", "#!/bin/sh\nexit 0\n")
        for var in (
            "GOG_GAMES_DIR",
            "GOG_HEROIC_CONFIG_DIR",
            "GOG_COMPANION_CONFIG_DIR",
            "GOG_CNC_DDRAW_DIR",
        ):
            monkeypatch.delenv(var, raising=False)
        monkeypatch.setenv("HOME", str(self.home))
        monkeypatch.setenv("PATH", f"{self.bin}:/usr/bin:/bin")
        monkeypatch.setenv("NO_COLOR", "1")

    # -- building the world --------------------------------------------------
    def add_game(
        self,
        game_id: str,
        name: str,
        exe: str = "game.exe",
        *,
        folder: str | None = None,
        files: tuple[str, ...] = (),
        heroic: bool = True,
        manifest: bool = True,
        prefix: bool | None = False,
        proton: bool = True,
    ) -> Path:
        d = self.games / (folder or name)
        d.mkdir(parents=True)
        for f in (*files, exe.replace("\\", "/")):
            if f:
                (d / f).parent.mkdir(parents=True, exist_ok=True)
                (d / f).write_text("x")
        if manifest:
            (d / f"goggame-{game_id}.info").write_text(
                json.dumps(
                    {
                        "gameId": game_id,
                        "name": name,
                        "playTasks": [
                            {"isPrimary": True, "path": exe, "arguments": "-x", "type": "FileTask"}
                        ],
                    }
                )
            )
        if heroic:
            self.installed.append({"appName": game_id, "install_path": str(d)})
            self._write_installed()
        if prefix is not None:
            pfx = self.games / "Prefixes" / name
            if prefix:
                pfx.mkdir(parents=True)
                (pfx / "system.reg").write_text("")
            cfg = {
                "winePrefix": str(pfx),
                "targetExe": None,
                "wineVersion": {
                    "name": "Proton-Test",
                    "type": "proton" if proton else "wine",
                    "bin": str(self.proton_dir / "proton"),
                },
            }
            p = self.heroic / "GamesConfig" / f"{game_id}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({game_id: cfg}))
        return d

    @property
    def proton_dir(self) -> Path:
        return self.heroic / "tools/proton/Proton-Test"

    def install_proton(self) -> None:
        _exe(self.proton_dir / "files/bin/wine", "#!/bin/sh\nexit 0\n")
        _exe(self.proton_dir / "files/bin/wineserver", "#!/bin/sh\nexit 0\n")
        # `proton run wineboot --init` -> Proton-style layout under pfx/
        _exe(
            self.proton_dir / "proton",
            '#!/bin/sh\nmkdir -p "$STEAM_COMPAT_DATA_PATH/pfx/drive_c"\n'
            'touch "$STEAM_COMPAT_DATA_PATH/pfx/system.reg" "$STEAM_COMPAT_DATA_PATH/version"\n',
        )

    def _write_installed(self) -> None:
        f = self.heroic / "gog_store/installed.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"installed": self.installed}))

    def write_launch_log(self, game_id: str, text: str) -> Path:
        p = self.state / "logs/games" / f"{game_id}_gog/launch.log"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    # -- running things ------------------------------------------------------
    def ctx(self, **kw) -> Context:
        settings = Settings.from_env()
        con = Console(log_file=settings.log_file, stream=self.out, color=False)
        return Context(settings=settings, console=con, **kw)

    def registry(self) -> Registry:
        return Registry.load(Settings.from_env().registry_file)

    def entry(self, game_id: str) -> dict:
        e = self.registry().get(game_id)
        assert e is not None, f"{game_id} not in registry"
        return e

    @property
    def output(self) -> str:
        return self.out.getvalue()


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    w = World(tmp_path, monkeypatch)
    os.chdir(tmp_path)
    return w
