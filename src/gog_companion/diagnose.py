"""Reading Heroic's launch logs and explaining Wine crashes in plain language.

A real Wine crash looks like this in ``launch.log``::

    wine: Unhandled page fault on write access to 00000000 at address 7BC4F2A1 (thread 0024)...
    Unhandled exception: page fault on write access to 0x00000000 in 32-bit code (0x7bc4f2a1).
    ...
    Backtrace:
    =>0 0x7bc4f2a1 memcpy+0x41() in msvcrt (0x0032fd40)
      1 0x6a1b2c3d in quartz (0x0032fd80)

Not every "Unhandled exception" is the game, though: Proton ships **Xalia**, a
.NET accessibility helper, which logs ``Unhandled exception in Xalia:`` with a
managed stack trace when it trips over a window handle. That's noise; it is
ignored here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from gog_companion.context import Context
from gog_companion.registry import Registry

#: Lines that mean the *game* (a Wine process) crashed.
_CRASH_RE = re.compile(r"^(?:wine: Unhandled |Unhandled exception: )", re.MULTILINE)
#: A module name in a winedbg backtrace frame: "... in quartz (0x0032fd80)".
_FRAME_MODULE_RE = re.compile(r"\bin ([A-Za-z0-9_.]+) \(")
_BACKTRACE_DEPTH = 20


@dataclass(frozen=True)
class Signature:
    """A crash module pattern and what it most likely means."""

    pattern: str  # regex matched against the lowercased module name
    cause: str  # may contain {prog}


#: Checked in order; the first match wins. Extend this as new patterns are confirmed.
SIGNATURES: tuple[Signature, ...] = (
    # Wine's own unversioned C runtime is in almost every crash's leaf frame
    # (whoever last called memcpy). Never diagnostic; must precede msvcr*.
    Signature(r"^msvcrt$", ""),
    Signature(
        r"winegstreamer|quartz",
        "Wine's DirectShow/media backend (FMV intro or cutscene video). Run '{prog} setup' "
        "to install 32-bit GStreamer plugins first. If it still crashes after that, the "
        "Proton build's bundled plugins may be missing a codec library current Ubuntu no "
        "longer ships (confirmed for Worms Forts: Under Siege); '{prog} patch' applies a "
        "per-game fix for titles where this is confirmed.",
    ),
    # dxvk/vkd3d before the generic d3d* pattern: their module names contain "d3d".
    Signature(
        r"dxvk",
        "DXVK (D3D-to-Vulkan translation) itself crashed. Try updating your GPU driver, or "
        "disabling DXVK for this game in Heroic's settings.",
    ),
    Signature(
        r"vkd3d",
        "VKD3D (D3D12-to-Vulkan translation) crashed. Try a different Proton build via ProtonUp-Qt.",
    ),
    Signature(
        r"d3d9|d3d11|d3d12",
        "Direct3D. Make sure this game's redistributables are installed (run '{prog} patch'), "
        "or try a different Proton/Wine-GE build via ProtonUp-Qt.",
    ),
    Signature(
        r"msvcp|^msvcr\d|ucrtbase|vcruntime",
        "A Microsoft C/C++ runtime crashed. The vcrun redistributable may be missing or "
        "corrupt; run '{prog} patch'.",
    ),
    Signature(
        r"xaudio|xactengine",
        "XAudio2/XACT audio. Run '{prog} patch' to (re)install the xact/xact_x64 winetricks verbs.",
    ),
)


def crash_module_hint(module: str, prog: str = "gog-companion") -> str:
    """Plain-language cause for a crashing module, or ``""`` if not recognized."""
    lc = module.lower()
    for sig in SIGNATURES:
        if re.search(sig.pattern, lc):
            return sig.cause.format(prog=prog)
    return ""


@dataclass
class Diagnosis:
    kind: str  # "never_launched" | "clean" | "crash_known" | "crash_unknown"
    log: Path
    module: str = ""
    cause: str = ""


def backtrace_modules(text: str) -> list[str]:
    """Module names from the frames right after the first ``Backtrace:`` line."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("Backtrace:"):
            frames = lines[i + 1 : i + 1 + _BACKTRACE_DEPTH]
            return [m.group(1) for f in frames for m in [_FRAME_MODULE_RE.search(f)] if m]
    return []


def diagnose_log(log: Path, prog: str = "gog-companion") -> Diagnosis:
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return Diagnosis("never_launched", log)
    if not _CRASH_RE.search(text):
        return Diagnosis("clean", log)
    for module in backtrace_modules(text):
        cause = crash_module_hint(module, prog)
        if cause:
            return Diagnosis("crash_known", log, module, cause)
    return Diagnosis("crash_unknown", log)


def diagnose_games(ctx: Context, reg: Registry) -> None:
    con, prog = ctx.console, ctx.prog
    if len(reg) == 0:
        con.warn(f"No games registered yet. Run '{prog} scan' first.")
        return

    for entry in reg:
        game_id, name = str(entry.get("id")), str(entry.get("name"))
        if (entry.get("engine") or "wine") != "wine" or not ctx.matches_only(game_id, name):
            continue
        con.info(f"Diagnosing: {name}")
        d = diagnose_log(ctx.settings.launch_log(game_id), prog)
        if d.kind == "never_launched":
            con.info(f"  Never launched from Heroic yet (no launch log at {d.log}).")
        elif d.kind == "clean":
            con.success("  Last launch log shows no Wine-level crash.")
            con.info(
                "  (A silent hang won't show here: if it never opens a window, look for a "
                "live-but-idle process with 'ps aux | grep -i wine'.)"
            )
        elif d.kind == "crash_known":
            con.warn(f"  Last launch crashed inside Wine ({d.module}).")
            con.info(f"  Likely cause: {d.cause}")
            con.info(f"  Full log: {d.log}")
        else:
            con.warn(
                "  Last launch crashed inside Wine, but the crashing module isn't a recognized pattern."
            )
            con.info(
                f"  Look for 'Backtrace:' in the log and check the modules listed there: {d.log}"
            )
