import json

import pytest

from gog_companion.scanner import detect_engine, resolve_executable, scan_games


def scan(world, **kw):
    ctx = world.ctx(**kw)
    reg = world.registry()
    n = scan_games(ctx, reg)
    reg.save()
    return n


@pytest.mark.parametrize(
    ("raw", "engine"),
    [
        ("DOSBOX\\dosbox.exe", "dosbox"),
        ("ScummVM\\scummvm.exe", "scummvm"),
        ("game.exe", "wine"),
        ("", "wine"),
    ],
)
def test_detect_engine(raw, engine):
    assert detect_engine(raw) == engine


def test_resolve_executable_is_case_insensitive(tmp_path):
    (tmp_path / "Bin").mkdir()
    (tmp_path / "Bin/GAME.EXE").write_text("x")
    assert resolve_executable(tmp_path, "bin\\game.exe") == tmp_path / "Bin/GAME.EXE"
    assert resolve_executable(tmp_path, "") is None
    assert resolve_executable(tmp_path, "nope.exe") is None


def test_scan_registers_wine_game_with_heroic_prefix(world):
    world.add_game("1", "Wine Game", prefix=True)
    assert scan(world) == 1
    e = world.entry("1")
    assert e["engine"] == "wine"
    assert e["executable"].endswith("Wine Game/game.exe")
    assert e["wine_prefix"].endswith("Prefixes/Wine Game")
    assert e["runner"] == "Proton-Test"
    assert e["status"] == "unverified"


def test_scan_classifies_dosbox_and_scummvm(world):
    world.add_game("2", "Dos Game", "DOSBOX\\DOSBox.exe")
    world.add_game("3", "Scumm Game", "ScummVM\\scummvm.exe", heroic=False)
    scan(world)
    assert world.entry("2")["engine"] == "dosbox"
    assert world.entry("2")["wrapper_present"] is True
    assert world.entry("3")["engine"] == "scummvm"  # found by the manifest pass


def test_scan_old_native_installer_without_manifest(world):
    d = world.add_game("4", "Constructor", exe="", manifest=False, files=("data/GAME.EXE",))
    (d / "start.sh").write_text("#!/bin/sh\n")
    (d / "start.sh").chmod(0o755)
    scan(world)
    e = world.entry("4")
    assert e["engine"] == "native"
    assert e["executable"].endswith("start.sh")


def test_scan_flags_goglauncher_and_finds_frontend(world):
    world.add_game("5", "Worms 2", "GOGLauncher.exe", files=("FRONTEND.EXE",))
    scan(world)
    assert world.entry("5")["launcher_override"].endswith("FRONTEND.EXE")


def test_scan_ignores_heroic_installs_outside_games_dir(world, tmp_path):
    world.installed.append({"appName": "99", "install_path": str(tmp_path / "elsewhere")})
    world._write_installed()
    world.add_game("1", "Inside")
    scan(world)
    assert [e["id"] for e in world.registry()] == ["1"]


def test_scan_warns_about_missing_heroic_folder(world):
    world.installed.append({"appName": "77", "install_path": str(world.games / "Gone")})
    world._write_installed()
    scan(world)
    assert "folder is missing" in world.output


def test_only_filter(world):
    world.add_game("1", "Alpha")
    world.add_game("2", "Beta")
    scan(world, only="alp")
    assert [e["id"] for e in world.registry()] == ["1"]
    scan(world, only="2")
    assert sorted(e["id"] for e in world.registry()) == ["1", "2"]


def test_rescan_prunes_uninstalled_games_and_keeps_extra_keys(world):
    import shutil

    world.add_game("1", "Keep")
    gone = world.add_game("2", "Gone")
    scan(world)
    reg = world.registry()
    reg.get("1")["note"] = "mine"
    reg.save()

    shutil.rmtree(gone)
    world.installed = [g for g in world.installed if g["appName"] != "2"]
    world._write_installed()
    scan(world)
    assert [e["id"] for e in world.registry()] == ["1"]
    assert world.entry("1")["note"] == "mine"
    assert "install folder is gone" in world.output


def test_missing_games_dir(world):
    import shutil

    shutil.rmtree(world.games)
    assert scan(world) == -1


def test_registry_is_bash_compatible(world):
    world.add_game("1", "Game", prefix=True)
    scan(world)
    raw = json.loads(world.ctx().settings.registry_file.read_text())
    assert set(raw[0]) == {
        "id",
        "name",
        "path",
        "info_file",
        "executable",
        "wine_prefix",
        "runner",
        "engine",
        "wrapper_present",
        "launcher_override",
        "status",
        "missing_dependencies",
        "last_scanned",
        "last_verified",
    }
