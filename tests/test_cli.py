import json
import subprocess
import sys

import pytest

from gog_companion import __version__
from gog_companion.cli import main
from gog_companion.lock import AlreadyRunning, InstanceLock


def test_version(capsys):
    assert main(["--version"]) == 0
    assert __version__ in capsys.readouterr().out


def test_help_lists_every_command(world, capsys):
    assert main(["help"]) == 0
    out = capsys.readouterr().out
    for cmd in ("setup", "patch", "doctor", "diagnose", "restore", "logs"):
        assert cmd in out


def test_unknown_command_and_flag(world, capsys):
    assert main(["frobnicate"]) == 2
    assert main(["list", "--bogus"]) == 2
    assert "Unknown argument" in capsys.readouterr().out


def test_options_can_come_before_or_after_the_command(world, capsys):
    world.add_game("1", "Alpha")
    world.add_game("2", "Beta")
    assert main(["--only", "beta", "scan"]) == 0
    capsys.readouterr()
    assert main(["list", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [g["name"] for g in data["games"]] == ["Beta"]
    assert data["by_status"] == {"unverified": 1}


def test_doctor_and_list_table(world, capsys):
    world.add_game("1", "Never Launched", prefix=None)
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "Your GOG Games" in out
    assert "unknown_prefix" in out
    assert "0/1 ready" in out


def test_logs(world, capsys):
    assert main(["logs"]) == 0
    assert "No log file yet" in capsys.readouterr().out
    world.add_game("1", "Game")
    main(["scan"])
    capsys.readouterr()
    assert main(["logs", "-n", "1"]) == 0
    out = capsys.readouterr().out
    assert "[INFO]" in out or "[SUCCESS]" in out


def test_second_instance_is_refused(world, capsys):
    world.add_game("1", "Game")
    lock = InstanceLock(world.ctx().settings.lock_file)
    with lock:
        assert main(["scan"]) == 1
    assert "already running" in capsys.readouterr().out
    assert main(["scan"]) == 0  # released


def test_lock_is_not_inherited_by_children(tmp_path):
    """Field note #15: a long-lived child must not keep the lock alive."""
    lock = InstanceLock(tmp_path / "x.lock")
    lock.acquire()
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        lock.release()
        InstanceLock(tmp_path / "x.lock").acquire()  # would raise if the child held it
    finally:
        child.kill()
        child.wait()


def test_lock_contention_raises(tmp_path):
    with InstanceLock(tmp_path / "x.lock"), pytest.raises(AlreadyRunning):
        InstanceLock(tmp_path / "x.lock").acquire()


def test_restore_round_trip(world, capsys):
    world.install_proton()
    d = world.add_game(
        "1207659104", "Worms 2", "GOGLauncher.exe", files=("frontend.exe",), prefix=True
    )
    (world.games / "Prefixes/Worms 2/.verbs").write_text("corefonts vcrun2019 d3dx9 xact xact_x64")
    ddraw = world.ctx().settings.cnc_ddraw_dir
    ddraw.mkdir(parents=True)
    (ddraw / "ddraw.dll").write_text("cnc")
    original = (d / "goggame-1207659104.info").read_text()

    assert main(["patch"]) == 0
    assert (d / "ddraw.dll").exists()

    assert main(["restore", "--only", "worms"]) == 0
    assert (d / "goggame-1207659104.info").read_text() == original
    assert not (d / "goggame-1207659104.info.orig").exists()
    assert not (d / "ddraw.dll").exists()
    cfg = json.loads((world.heroic / "GamesConfig/1207659104.json").read_text())
    assert cfg["1207659104"]["targetExe"] is None
    assert "Restored 1 game(s)" in capsys.readouterr().out


def test_restore_leaves_a_games_own_ddraw_alone(world):
    d = world.add_game("1207659104", "Worms 2", files=("ddraw.dll",))
    ddraw = world.ctx().settings.cnc_ddraw_dir
    ddraw.mkdir(parents=True)
    (ddraw / "ddraw.dll").write_text("cnc")  # differs from the game's own "x"
    main(["scan"])
    main(["restore", "--only", "worms"])
    assert (d / "ddraw.dll").read_text() == "x"


def test_restore_all_needs_confirmation(world, monkeypatch, capsys):
    world.add_game("1", "Game")
    main(["scan"])
    monkeypatch.setattr("builtins.input", lambda _: "n")
    assert main(["restore"]) == 0
    assert "Nothing changed" in capsys.readouterr().out


def test_refuses_root_for_setup(world, monkeypatch, capsys):
    monkeypatch.setattr("os.geteuid", lambda: 0)
    assert main(["setup", "-y"]) == 1
    assert "do NOT run this as root" in capsys.readouterr().out
