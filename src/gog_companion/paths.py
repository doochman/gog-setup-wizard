"""Where everything lives: Heroic's config (native, Flatpak or Snap), our own state.

Heroic's config normally lives at ``~/.config/heroic``, but the two other common
install methods sandbox it elsewhere: Flatpak (the default ``setup`` installs)
redirects ``$HOME`` for the app, and Snap does the same under ``~/snap``.
Guessing the wrong one means *every* Wine-engine game reports an empty
prefix/runner forever (field note #11), so it is resolved once, up front, by
checking all three and preferring whichever actually has Heroic's GOG install
list.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HeroicInstall:
    kind: str  # "native" | "flatpak" | "snap"
    config_dir: Path
    state_dir: Path  # parent of logs/games/<id>_gog/launch.log


def heroic_candidates(home: Path) -> list[HeroicInstall]:
    flatpak = home / ".var/app/com.heroicgameslauncher.hgl"
    snap = home / "snap/heroic/current"
    return [
        HeroicInstall("native", home / ".config/heroic", home / ".local/state/Heroic"),
        HeroicInstall("flatpak", flatpak / "config/heroic", flatpak / ".local/state/Heroic"),
        HeroicInstall("snap", snap / ".config/heroic", snap / ".local/state/Heroic"),
    ]


def detect_heroic(home: Path) -> HeroicInstall:
    """Pick the Heroic install whose ``gog_store/installed.json`` was touched most recently.

    Falls back to the native layout when none exists yet (Heroic never opened,
    no GOG games added) so error messages point somewhere sensible.
    """
    candidates = heroic_candidates(home)
    best: HeroicInstall | None = None
    best_mtime = -1.0
    for c in candidates:
        marker = c.config_dir / "gog_store/installed.json"
        try:
            mtime = marker.stat().st_mtime
        except OSError:
            continue
        if mtime > best_mtime:
            best, best_mtime = c, mtime
    return best or candidates[0]


def heroic_for_config_dir(home: Path, config_dir: Path) -> HeroicInstall:
    """Map an explicitly given config dir to its matching state dir.

    Mirrors whichever known layout it belongs to rather than re-deriving it by
    string surgery (native's ``.config`` has a leading dot the others don't).
    """
    config_dir = Path(config_dir).expanduser()
    for c in heroic_candidates(home):
        if c.config_dir == config_dir:
            return c
    return HeroicInstall("custom", config_dir, home / ".local/state/Heroic")


@dataclass
class Settings:
    games_dir: Path
    config_dir: Path
    heroic: HeroicInstall
    cnc_ddraw_dir: Path

    @property
    def registry_file(self) -> Path:
        return self.config_dir / "registry.json"

    @property
    def log_file(self) -> Path:
        return self.config_dir / "gog-companion.log"

    @property
    def lock_file(self) -> Path:
        return self.config_dir / "companion.lock"

    @property
    def fake_steam_client_dir(self) -> Path:
        return self.config_dir / "fake-steam-client"

    @property
    def heroic_games_config_dir(self) -> Path:
        return self.heroic.config_dir / "GamesConfig"

    @property
    def heroic_installed_file(self) -> Path:
        return self.heroic.config_dir / "gog_store/installed.json"

    def games_config_file(self, game_id: str) -> Path:
        return self.heroic_games_config_dir / f"{game_id}.json"

    def launch_log(self, game_id: str) -> Path:
        return self.heroic.state_dir / "logs/games" / f"{game_id}_gog/launch.log"

    @classmethod
    def from_env(
        cls,
        games_dir: str | os.PathLike | None = None,
        heroic_config_dir: str | os.PathLike | None = None,
        env: dict[str, str] | None = None,
    ) -> Settings:
        env = os.environ if env is None else env
        home = Path(env.get("HOME") or Path.home())

        gd = games_dir or env.get("GOG_GAMES_DIR") or home / "Games/Heroic"
        cd = env.get("GOG_COMPANION_CONFIG_DIR") or home / ".config/gog-companion"
        ddraw = env.get("GOG_CNC_DDRAW_DIR") or home / "GOG_Fixes/cnc-ddraw"

        hc = heroic_config_dir or env.get("GOG_HEROIC_CONFIG_DIR")
        heroic = heroic_for_config_dir(home, Path(hc)) if hc else detect_heroic(home)

        return cls(
            games_dir=Path(gd).expanduser(),
            config_dir=Path(cd).expanduser(),
            heroic=heroic,
            cnc_ddraw_dir=Path(ddraw).expanduser(),
        )
