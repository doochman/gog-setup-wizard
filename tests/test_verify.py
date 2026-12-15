import json

from gog_companion.scanner import scan_games
from gog_companion.verify import verify_games


def run(world, fix=False, **kw):
    ctx = world.ctx(auto_fix=fix, **kw)
    reg = world.registry()
    scan_games(ctx, reg)
    reg.save()
    verify_games(ctx, reg)
    return world.registry()


def test_ready_wine_game(world):
    world.install_proton()
    d = world.add_game("1", "Ready", prefix=True)
    pfx = world.games / "Prefixes/Ready"
    (pfx / ".verbs").write_text("corefonts\nvcrun2019\nd3dx9\nxact\nxact_x64\n")
    reg = run(world)
    assert reg.get("1")["status"] == "ok"
    assert d.exists()


def test_vcrun2015_satisfies_vcrun2019(world):
    world.install_proton()
    world.add_game("1", "Old", prefix=True)
    (world.games / "Prefixes/Old/.verbs").write_text("corefonts vcrun2015 d3dx9 xact xact_x64\n")
    assert run(world).get("1")["status"] == "ok"


def test_missing_verbs_are_reported_not_installed_without_fix(world):
    world.install_proton()
    world.add_game("1", "Bare", prefix=True)
    e = run(world).get("1")
    assert e["status"] == "needs_deps"
    assert e["missing_dependencies"] == ["corefonts", "vcrun2019", "d3dx9", "xact", "xact_x64"]
    assert not (world.games / "Prefixes/Bare/.verbs").exists()


def test_patch_installs_verbs_with_retry_and_force(world, monkeypatch):
    world.install_proton()
    world.add_game("1", "Bare", prefix=True)
    monkeypatch.setenv("FAIL_vcrun2019", "2")  # fails twice, works with --force
    e = run(world, fix=True).get("1")
    assert e["status"] == "ok"
    assert e["missing_dependencies"] == []
    calls = (world.games / "Prefixes/Bare/.calls").read_text()
    assert "-q --force vcrun2019" in calls
    assert "--force corefonts" not in calls


def test_patch_reports_verbs_that_never_install(world, monkeypatch):
    world.install_proton()
    world.add_game("1", "Bare", prefix=True)
    monkeypatch.setenv("FAIL_xact", "9")
    e = run(world, fix=True).get("1")
    assert e["status"] == "needs_deps"
    assert e["missing_dependencies"] == ["xact"]


def test_missing_prefix_then_patch_creates_flattened_prefix(world):
    world.install_proton()
    world.add_game("1", "New", prefix=False)
    (world.games / "Prefixes/x").mkdir(parents=True)  # sibling noise
    assert run(world).get("1")["status"] == "missing_prefix"

    e = run(world, fix=True).get("1")
    pfx = world.games / "Prefixes/New"
    assert (pfx / "system.reg").is_file()
    assert (pfx / "drive_c").is_dir()
    assert (pfx / "pfx").is_symlink() and (pfx / "pfx").resolve() == pfx.resolve()
    assert e["status"] == "ok"


def test_non_proton_runner_falls_back_to_heroic_advice(world):
    world.add_game("1", "Plain", prefix=False, proton=False)
    e = run(world, fix=True).get("1")
    assert e["status"] == "missing_prefix"
    assert "Launch it once in Heroic" in world.output


def test_unknown_prefix(world):
    world.add_game("1", "Never", prefix=None)
    assert run(world).get("1")["status"] == "unknown_prefix"


def test_missing_exe(world):
    world.add_game("1", "Ghost", prefix=None)
    (world.games / "Ghost/game.exe").unlink()
    assert run(world).get("1")["status"] == "missing_exe"


def test_dosbox_needs_emulator(world, monkeypatch):
    import shutil

    real_which = shutil.which
    monkeypatch.setattr(
        "gog_companion.verify.shutil.which", lambda c: real_which(c, path=str(world.bin))
    )
    world.add_game("1", "Dos", "DOSBOX\\DOSBox.exe")
    assert run(world).get("1")["status"] == "needs_deps"  # no dosbox on fake PATH
    (world.bin / "dosbox").write_text("#!/bin/sh\n")
    (world.bin / "dosbox").chmod(0o755)
    assert run(world).get("1")["status"] == "ok"


def test_broken_launcher_patch_retargets_manifest(world):
    world.install_proton()
    d = world.add_game(
        "1207659104", "Worms 2", "GOGLauncher.exe", files=("frontend.exe",), prefix=True
    )
    (world.games / "Prefixes/Worms 2/.verbs").write_text("corefonts vcrun2019 d3dx9 xact xact_x64")
    assert run(world).get("1207659104")["status"] == "broken_launcher"

    world.ctx().settings.cnc_ddraw_dir.mkdir(parents=True)
    (world.ctx().settings.cnc_ddraw_dir / "ddraw.dll").write_text("cnc")
    e = run(world, fix=True).get("1207659104")
    manifest = json.loads((d / "goggame-1207659104.info").read_text())
    assert manifest["playTasks"][0]["path"] == "frontend.exe"
    assert manifest["playTasks"][0]["arguments"] == ""
    assert (d / "goggame-1207659104.info.orig").is_file()
    cfg = json.loads((world.heroic / "GamesConfig/1207659104.json").read_text())
    assert cfg["1207659104"]["targetExe"] == str(d / "frontend.exe")
    assert (d / "ddraw.dll").read_text() == "cnc"
    assert e["status"] == "ok"

    # Self-idempotent: the next scan no longer sees a broken launcher.
    assert run(world).get("1207659104")["launcher_override"] == ""


def test_fmv_crash_fix_moves_videos_aside(world):
    world.install_proton()
    d = world.add_game(
        "1207659170", "Worms Forts", files=("data/FMV/intro.mpg", "data/FMV/end.mpg"), prefix=True
    )
    (world.games / "Prefixes/Worms Forts/.verbs").write_text(
        "corefonts vcrun2019 d3dx9 xact xact_x64"
    )
    assert run(world).get("1207659170")["status"] == "needs_deps"
    assert run(world, fix=True).get("1207659170")["status"] == "ok"
    assert not list((d / "data/FMV").glob("*.mpg"))
    assert sorted(p.name for p in (d / "data/FMV/gog-companion-disabled").iterdir()) == [
        "end.mpg",
        "intro.mpg",
    ]


def test_verify_without_registry(world):
    ctx = world.ctx()
    assert verify_games(ctx, world.registry()) is False
