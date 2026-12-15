"""Confirmed per-game fixes, and how to apply (and undo) each one.

Every table here is deliberately short, explicit and **confirmed-only**: a fix
is added after it has been tested on the real game, never inferred. Forcing a
shim onto a game that already works can just as easily break it.

Each fix is self-idempotent: once applied there is nothing left to detect, so
``patch`` can be re-run as often as you like.
"""

from __future__ import annotations

import contextlib
import filecmp
import glob as _glob
import shutil
from dataclasses import dataclass
from pathlib import Path

from gog_companion.console import Console
from gog_companion.heroic import clear_target_exe, read_json, set_target_exe
from gog_companion.paths import Settings
from gog_companion.registry import write_json_atomic

# --------------------------------------------------------------------------
#  The tables. Add a game here once a fix is confirmed on it.
# --------------------------------------------------------------------------

#: Launcher executables (lowercase basename) known to hang forever under Wine.
#: GOGLauncher.exe plays intro movies via ShellExecute before handing off to
#: the real menu; with no registered .wmv handler that call never resolves
#: (field note #13).
KNOWN_BROKEN_LAUNCHERS: frozenset[str] = frozenset({"goglauncher.exe"})

#: The executable a broken launcher would have handed off to, in preference order.
LAUNCHER_HANDOFF_TARGETS: tuple[str, ...] = ("frontend.exe",)


@dataclass(frozen=True)
class GameFix:
    name: str
    note: str


#: GOG ids that render a black screen / no window without cnc-ddraw (field note #14).
NEEDS_CNC_DDRAW: dict[str, GameFix] = {
    "1207659104": GameFix("Worms 2", "frontend.exe is a DirectDraw app Wine can't drive alone"),
}

#: GOG ids whose intro/cutscene videos crash Wine's DirectShow/GStreamer pipeline
#: outright, mapped to a glob (relative to the install dir) of the offending files
#: (field notes #17 and #18).
DISABLE_FMV_GLOB: dict[str, tuple[str, GameFix]] = {
    "1207659170": (
        "data/FMV/*.mpg",
        GameFix(
            "Worms Forts: Under Siege",
            "Proton's bundled GStreamer needs libvpx.so.9 / libtheoradec.so.1, "
            "which current Ubuntu no longer ships",
        ),
    ),
}

#: Name of the folder FMV files are moved into (next to where they were).
FMV_BACKUP_DIRNAME = "gog-companion-disabled"


# --------------------------------------------------------------------------
#  Broken launchers (manifest retarget)
# --------------------------------------------------------------------------


def is_known_broken_launcher(raw_exe: str) -> bool:
    base = raw_exe.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return base in KNOWN_BROKEN_LAUNCHERS


def find_launcher_override(game_dir: Path) -> Path | None:
    try:
        children = {c.name.lower(): c for c in game_dir.iterdir() if c.is_file()}
    except OSError:
        return None
    for target in LAUNCHER_HANDOFF_TARGETS:
        if target in children:
            return children[target]
    return None


def apply_launcher_override(
    settings: Settings, con: Console, game_id: str, info_file: Path | None, override: Path
) -> bool:
    """Point the manifest's primary play task at ``override``.

    Field note #16: Heroic's ``targetExe`` alone does not survive (a running
    Heroic rewrites its config from memory), but gogdl re-reads the manifest
    on every launch. The original manifest is kept once as ``<manifest>.orig``.
    """
    if not info_file or not info_file.is_file():
        con.warn("  No manifest found for this game; can't retarget its launch task.")
        return False
    data = read_json(info_file)
    if not isinstance(data, dict):
        con.warn(f"  Couldn't parse {info_file.name}; leaving it alone.")
        return False

    backup = info_file.with_name(info_file.name + ".orig")
    if not backup.exists():
        shutil.copy2(info_file, backup)

    for task in data.get("playTasks") or []:
        if isinstance(task, dict) and task.get("isPrimary") is True:
            task["path"] = override.name
            task["arguments"] = ""
    write_json_atomic(info_file, data, indent=2)
    con.success(
        f"  Retargeted the game manifest's launch task to {override.name} "
        f"(original saved as {backup.name})."
    )
    set_target_exe(settings, game_id, override)
    return True


def restore_launcher(
    settings: Settings, con: Console, game_id: str, info_file: Path | None
) -> bool:
    if not info_file:
        return False
    backup = info_file.with_name(info_file.name + ".orig")
    if not backup.is_file():
        return False
    current = read_json(info_file)
    if isinstance(current, dict):
        for task in current.get("playTasks") or []:
            if isinstance(task, dict) and task.get("isPrimary") is True and task.get("path"):
                clear_target_exe(settings, game_id, info_file.parent / task["path"])
    backup.replace(info_file)
    con.success(f"  Restored the original manifest ({info_file.name}).")
    return True


# --------------------------------------------------------------------------
#  cnc-ddraw
# --------------------------------------------------------------------------


def needs_ddraw(game_id: str, game_dir: Path) -> bool:
    return game_id in NEEDS_CNC_DDRAW and not (game_dir / "ddraw.dll").exists()


def apply_ddraw_fix(settings: Settings, con: Console, game_dir: Path, prog: str) -> bool:
    """Copy cnc-ddraw into the game folder (Windows' DLL search order prefers it there).

    Never overwrites a ddraw.dll the game already ships.
    """
    if (game_dir / "ddraw.dll").exists():
        return True
    src = settings.cnc_ddraw_dir / "ddraw.dll"
    if not src.is_file():
        con.warn(
            f"  This game needs the cnc-ddraw shim but it isn't downloaded yet; run '{prog} setup' first."
        )
        return False
    shutil.copy2(src, game_dir / "ddraw.dll")
    ini = settings.cnc_ddraw_dir / "ddraw.ini"
    if ini.is_file() and not (game_dir / "ddraw.ini").exists():
        shutil.copy2(ini, game_dir / "ddraw.ini")
    con.success(
        "  Copied cnc-ddraw's ddraw.dll into the game folder (fixes black-screen DirectDraw titles)."
    )
    return True


def restore_ddraw(settings: Settings, con: Console, game_dir: Path) -> bool:
    """Remove cnc-ddraw from a game folder, but only files identical to our own copy."""
    removed = False
    for fname in ("ddraw.dll", "ddraw.ini"):
        ours, theirs = settings.cnc_ddraw_dir / fname, game_dir / fname
        if ours.is_file() and theirs.is_file() and filecmp.cmp(ours, theirs, shallow=False):
            theirs.unlink()
            removed = True
    if removed:
        con.success("  Removed the cnc-ddraw shim from the game folder.")
    return removed


# --------------------------------------------------------------------------
#  Crash-triggering FMVs
# --------------------------------------------------------------------------


def _fmv_matches(game_dir: Path, pattern: str) -> list[Path]:
    hits = _glob.glob(str(game_dir / pattern))
    return sorted(Path(h) for h in hits if Path(h).is_file())


def fmv_glob_for(game_id: str) -> str | None:
    hit = DISABLE_FMV_GLOB.get(game_id)
    return hit[0] if hit else None


def fmv_needs_disabling(game_dir: Path, pattern: str) -> bool:
    return bool(_fmv_matches(game_dir, pattern))


def apply_disable_fmv(con: Console, game_dir: Path, pattern: str) -> int:
    moved = 0
    for f in _fmv_matches(game_dir, pattern):
        backup = f.parent / FMV_BACKUP_DIRNAME
        backup.mkdir(exist_ok=True)
        f.replace(backup / f.name)
        moved += 1
    if moved:
        con.success(
            f"  Moved {moved} crash-triggering video file(s) aside into '{FMV_BACKUP_DIRNAME}' "
            "(reversible: 'restore' puts them back)."
        )
    return moved


def restore_fmv(con: Console, game_dir: Path) -> int:
    """Move every file out of any ``gog-companion-disabled`` folder back where it was."""
    restored = 0
    for backup in sorted(game_dir.rglob(FMV_BACKUP_DIRNAME)):
        if not backup.is_dir():
            continue
        for f in sorted(backup.iterdir()):
            dest = backup.parent / f.name
            if dest.exists():
                con.warn(
                    f"  Not restoring {f.name}: a file with that name is already back in place."
                )
                continue
            f.replace(dest)
            restored += 1
        with contextlib.suppress(OSError):
            backup.rmdir()
    if restored:
        con.success(f"  Moved {restored} video file(s) back into place.")
    return restored
