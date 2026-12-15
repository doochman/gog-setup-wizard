"""Verifying (and with ``--fix`` / ``patch``, repairing) each registered game."""

from __future__ import annotations

import shutil
from pathlib import Path

from gog_companion import fixes
from gog_companion.context import Context
from gog_companion.heroic import proton_tools
from gog_companion.registry import Entry, Registry, now_iso
from gog_companion.wine import (
    Winetricks,
    has_32bit_gstreamer,
    init_wine_prefix,
    missing_verbs,
)


def _path(value: object) -> Path | None:
    return Path(str(value)) if value and value != "null" else None


def _escalate(status: str, new: str) -> str:
    """Only the first problem found sets the status (matches the original precedence)."""
    return new if status == "ok" else status


def verify_non_wine(ctx: Context, entry: Entry) -> tuple[str, list[str]]:
    """DOSBox / ScummVM / native titles: no Wine prefix involved at all."""
    con = ctx.console
    engine = entry.get("engine") or "wine"
    exe = _path(entry.get("executable"))
    status = "ok"

    if exe and exe.is_file():
        if engine == "native":
            con.success("  Native Linux installer, launcher found.")
        else:
            con.success(f"  Native {engine} title, launcher found.")
    elif entry.get("wrapper_present"):
        con.warn(f"  Expected a {engine} executable inside the game folder but couldn't find one.")
        status = "missing_exe"
    elif engine == "native":
        con.warn(
            "  Expected 'start.sh' inside the game folder but couldn't find it (or it's not executable)."
        )
        status = "missing_exe"
    else:
        con.success(
            f"  Native {engine} title (Heroic runs this with its bundled {engine}, no wrapper needed)."
        )

    if engine != "native" and not (shutil.which(engine) or shutil.which(f"{engine}-staging")):
        con.warn(f"  '{engine}' does not appear to be installed. Run '{ctx.prog} setup'.")
        status = _escalate(status, "needs_deps")
    return status, []


def verify_wine(ctx: Context, entry: Entry) -> tuple[str, list[str]]:
    con, st, prog = ctx.console, ctx.settings, ctx.prog
    game_id = str(entry.get("id"))
    exe = _path(entry.get("executable"))
    prefix = _path(entry.get("wine_prefix"))
    game_dir = _path(entry.get("path"))
    info_file = _path(entry.get("info_file"))
    override = _path(entry.get("launcher_override"))
    status = "ok"
    missing: list[str] = []

    if not exe or not exe.is_file():
        con.warn(f"  Executable not found: {exe or '<none>'}")
        status = "missing_exe"

    # -- broken launcher (field notes #13, #16) -------------------------------
    if override:
        con.warn(
            f"  Primary launcher ({exe.name if exe else '?'}) is known to hang under Wine/Proton."
        )
        if ctx.auto_fix and fixes.apply_launcher_override(st, con, game_id, info_file, override):
            entry["executable"] = str(override)
            entry["launcher_override"] = ""
        else:
            if not ctx.auto_fix:
                con.info(f"  A working alternative was found: {override}")
                con.info(
                    f"  Tip: run '{prog} patch' to retarget the game's launch task automatically."
                )
            status = "broken_launcher"

    # -- cnc-ddraw (field note #14) -------------------------------------------
    if game_dir and fixes.needs_ddraw(game_id, game_dir):
        con.warn(
            "  This title needs the cnc-ddraw shim to render (black screen / no window without it)."
        )
        if not (ctx.auto_fix and fixes.apply_ddraw_fix(st, con, game_dir, prog)):
            if not ctx.auto_fix:
                con.info(f"  Tip: run '{prog} patch' to copy it in automatically.")
            status = _escalate(status, "needs_deps")

    # -- crash-triggering FMVs (field notes #17, #18) -------------------------
    pattern = fixes.fmv_glob_for(game_id)
    if game_dir and pattern and fixes.fmv_needs_disabling(game_dir, pattern):
        con.warn(
            "  This title's intro videos crash Wine's GStreamer pipeline on current Proton builds."
        )
        if ctx.auto_fix:
            fixes.apply_disable_fmv(con, game_dir, pattern)
        else:
            con.info(f"  Tip: run '{prog} patch' to move them aside automatically (reversible).")
            status = _escalate(status, "needs_deps")

    # -- Wine prefix ----------------------------------------------------------
    if not prefix:
        con.warn("  No Wine prefix on record; open the game once in Heroic, then re-run verify.")
        status = _escalate(status, "unknown_prefix")
    elif not prefix.is_dir():
        if not (ctx.auto_fix and init_wine_prefix(ctx, game_id, prefix)):
            con.warn(f"  Wine prefix path does not exist: {prefix}")
            if not ctx.auto_fix:
                con.info(
                    f"  Tip: run '{prog} patch' to auto-create it, or launch the game once in Heroic."
                )
            status = _escalate(status, "missing_prefix")

    # -- winetricks components ------------------------------------------------
    if prefix and prefix.is_dir() and Winetricks.available():
        wt = Winetricks(ctx, prefix, proton_tools(st, game_id))
        if not wt.wineserver:
            con.warn("  Could not locate a matching wineserver; skipping dependency checks.")
        else:
            try:
                status, missing = _check_verbs(ctx, wt, status)
            finally:
                wt.shutdown()
    return status, missing


def _check_verbs(ctx: Context, wt: Winetricks, status: str) -> tuple[str, list[str]]:
    con = ctx.console
    installed = wt.installed()
    if installed is None:
        con.warn(
            "  Couldn't read this prefix's installed components (winetricks timed out or failed)."
        )
        installed = set()
    missing = missing_verbs(installed)
    if not missing:
        con.success("  All recommended components present.")
        return status, []

    con.warn(f"  Missing recommended components: {' '.join(missing)}")
    status = _escalate(status, "needs_deps")
    if not ctx.auto_fix:
        return status, missing

    still_missing = []
    for verb in missing:
        con.info(f"  Installing missing component: {verb}")
        if wt.install(verb):
            con.success(f"  Installed {verb}")
        else:
            con.warn(f"  Failed to install {verb} after 3 attempts (see {ctx.settings.log_file})")
            still_missing.append(verb)
    if not still_missing:
        if status == "needs_deps":
            status = "ok"
        con.success("  All recommended components now installed.")
    return status, still_missing


def verify_games(ctx: Context, reg: Registry) -> bool:
    con, prog = ctx.console, ctx.prog
    if not reg.path.exists():
        con.warn(f"No registry found. Run '{prog} scan' first.")
        return False
    if len(reg) == 0:
        con.warn(f"Registry is empty. Run '{prog} scan' first.")
        return True

    if not Winetricks.available():
        con.warn(
            f"winetricks not found; dependency checks will be skipped. Run '{prog} setup' first."
        )
    if not has_32bit_gstreamer():
        con.warn(
            "No 32-bit GStreamer plugins found; games with a DirectShow FMV intro/cutscene "
            f"will likely crash on launch. Run '{prog} setup' to install them."
        )

    for entry in reg:
        game_id, name = str(entry.get("id")), str(entry.get("name"))
        if not ctx.matches_only(game_id, name):
            continue
        con.info(f"Verifying: {name}")
        if (entry.get("engine") or "wine") == "wine":
            status, missing = verify_wine(ctx, entry)
        else:
            status, missing = verify_non_wine(ctx, entry)
        entry["status"] = status
        entry["missing_dependencies"] = missing
        entry["last_verified"] = now_iso()
        reg.save()  # after every game: a long patch run is resumable and `list`-able mid-way
    return True
