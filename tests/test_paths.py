import os
from pathlib import Path

from gog_companion.paths import Settings, detect_heroic, heroic_candidates


def _mark(cfg: Path, mtime: float) -> None:
    f = cfg / "gog_store/installed.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("{}")
    os.utime(f, (mtime, mtime))


def test_falls_back_to_native_when_nothing_installed(tmp_path):
    assert detect_heroic(tmp_path).kind == "native"


def test_finds_flatpak(tmp_path):
    flatpak = heroic_candidates(tmp_path)[1]
    _mark(flatpak.config_dir, 1000)
    got = detect_heroic(tmp_path)
    assert got.kind == "flatpak"
    assert got.state_dir == tmp_path / ".var/app/com.heroicgameslauncher.hgl/.local/state/Heroic"


def test_prefers_most_recently_used_install(tmp_path):
    native, flatpak, snap = heroic_candidates(tmp_path)
    _mark(native.config_dir, 1000)
    _mark(snap.config_dir, 3000)
    _mark(flatpak.config_dir, 2000)
    assert detect_heroic(tmp_path).kind == "snap"


def test_explicit_config_dir_maps_to_matching_state_dir(tmp_path):
    flatpak = heroic_candidates(tmp_path)[1]
    s = Settings.from_env(heroic_config_dir=flatpak.config_dir, env={"HOME": str(tmp_path)})
    assert s.heroic.state_dir == flatpak.state_dir


def test_env_overrides(tmp_path):
    env = {
        "HOME": str(tmp_path),
        "GOG_GAMES_DIR": str(tmp_path / "g"),
        "GOG_COMPANION_CONFIG_DIR": str(tmp_path / "c"),
        "GOG_HEROIC_CONFIG_DIR": str(tmp_path / "h"),
    }
    s = Settings.from_env(env=env)
    assert s.games_dir == tmp_path / "g"
    assert s.registry_file == tmp_path / "c/registry.json"
    assert s.heroic.kind == "custom"
    assert s.launch_log("42") == tmp_path / ".local/state/Heroic/logs/games/42_gog/launch.log"


def test_cli_flag_beats_env(tmp_path):
    env = {"HOME": str(tmp_path), "GOG_GAMES_DIR": str(tmp_path / "env")}
    assert Settings.from_env(games_dir=tmp_path / "flag", env=env).games_dir == tmp_path / "flag"
