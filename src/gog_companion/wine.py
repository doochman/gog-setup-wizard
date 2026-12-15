"""Talking to Wine, Proton and winetricks without hanging, leaking or lying.

Every external call:

* runs with a timeout, in its own session, and on timeout the *whole process
  group* is killed (wine forks a tree of helpers; killing only the direct
  child is how hung ``wineserver``\\s pile up);
* appends its full output to the companion log, framed by a header line, so
  ``gog-companion logs`` shows exactly what winetricks said;
* never inherits the instance lock (see :mod:`gog_companion.lock`).
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from gog_companion.context import Context
from gog_companion.heroic import ProtonBuild, proton_for, runner_type

#: Winetricks components most GOG/classic Windows games need.
#: vcrun2019 is a superset of vcrun2015 and winetricks refuses to install both
#: (field note #7), so only the newer one is requested.
WANTED_VERBS: tuple[str, ...] = ("corefonts", "vcrun2019", "d3dx9", "xact", "xact_x64")

#: Older verbs that already satisfy a wanted one.
SATISFIED_BY: dict[str, tuple[str, ...]] = {"vcrun2019": ("vcrun2015",)}

#: Field note #1: Debian/Ubuntu install wineserver outside winetricks' search path.
WINESERVER_CANDIDATES: tuple[str, ...] = (
    "/usr/lib/x86_64-linux-gnu/wine/wineserver",
    "/usr/lib/x86_64-linux-gnu/wine/bin/wineserver",
    "/usr/lib/i386-linux-gnu/wine/wineserver",
    "/usr/lib/wine/wineserver",
)


def resolve_system_wineserver() -> str:
    found = shutil.which("wineserver")
    if found:
        return found
    for c in WINESERVER_CANDIDATES:
        if os.access(c, os.X_OK):
            return c
    return ""


def run_logged(
    cmd: Sequence[str],
    log_file: Path,
    *,
    timeout: float,
    env: dict[str, str] | None = None,
    header: str | None = None,
    capture: bool = False,
) -> tuple[int, str]:
    """Run ``cmd``; append output to ``log_file`` (or capture it). Returns (code, captured).

    Exit code 124 means timed out (matching coreutils ``timeout``), 127 not found.
    """
    full_env = {**os.environ, **(env or {})}
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as log:
        if header:
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log.write(f"----- {header} ({stamp}) -----\n")
            log.flush()
        try:
            proc = subprocess.Popen(
                list(cmd),
                stdout=subprocess.PIPE if capture else log,
                stderr=subprocess.DEVNULL if capture else log,
                stdin=subprocess.DEVNULL,
                env=full_env,
                start_new_session=True,
                text=True,
            )
        except FileNotFoundError:
            log.write(f"command not found: {cmd[0]}\n")
            return 127, ""
        try:
            out, _ = proc.communicate(timeout=timeout)
            return proc.returncode, out or ""
        except subprocess.TimeoutExpired:
            _kill_group(proc)
            log.write(f"timed out after {timeout:.0f}s: {' '.join(cmd)}\n")
            return 124, ""


def _kill_group(proc: subprocess.Popen) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(timeout=5)
            return
        except subprocess.TimeoutExpired:
            continue


def kill_wineserver(wineserver: str, prefix: Path, log_file: Path) -> None:
    if wineserver:
        run_logged([wineserver, "-k"], log_file, timeout=15, env={"WINEPREFIX": str(prefix)})


# --------------------------------------------------------------------------
#  Prefix creation
# --------------------------------------------------------------------------


def flatten_compatdata(prefix: Path) -> None:
    """Field note #4: match Heroic's layout (drive_c at the top level, ``pfx -> .``)."""
    pfx = prefix / "pfx"
    if pfx.is_dir() and not pfx.is_symlink():
        shutil.copytree(pfx, prefix, symlinks=True, dirs_exist_ok=True)
        shutil.rmtree(pfx)
        pfx.symlink_to(".")


def init_wine_prefix(ctx: Context, game_id: str, prefix: Path) -> bool:
    """Create a prefix at the path Heroic recorded, with the exact Proton build it configured."""
    con, st = ctx.console, ctx.settings
    build = proton_for(st, game_id)
    if build is None or not os.access(build.proton, os.X_OK):
        kind = runner_type(st, game_id) or "unknown"
        con.warn(
            f"  Don't know how to auto-create this prefix (runner: {kind}). Launch it once in Heroic instead."
        )
        return False

    prefix.mkdir(parents=True, exist_ok=True)
    st.fake_steam_client_dir.mkdir(parents=True, exist_ok=True)
    con.info(f"  Creating Wine prefix with {build.name} (this can take a moment)...")

    code, _ = run_logged(
        [str(build.proton), "run", "wineboot", "--init"],
        st.log_file,
        timeout=180,
        env={
            "STEAM_COMPAT_DATA_PATH": str(prefix),
            "STEAM_COMPAT_CLIENT_INSTALL_PATH": str(st.fake_steam_client_dir),
        },
        header=f"init_wine_prefix: {prefix}",
    )
    if code != 0:
        con.warn(f"  Prefix creation failed or timed out; see {st.log_file}.")

    # Field note #2: Proton leaves "explorer.exe /desktop" running, which makes
    # `winetricks list-installed` (wineserver -w) wait forever. Kill it now.
    if os.access(build.wineserver, os.X_OK):
        kill_wineserver(str(build.wineserver), prefix, st.log_file)

    flatten_compatdata(prefix)

    if (prefix / "system.reg").is_file():
        con.success(f"  Wine prefix created: {prefix}")
        return True
    con.warn(f"  Prefix creation did not produce a valid system.reg; see {st.log_file}.")
    return False


# --------------------------------------------------------------------------
#  Winetricks
# --------------------------------------------------------------------------


class Winetricks:
    """Winetricks bound to one prefix and the right wine/wineserver binaries."""

    def __init__(self, ctx: Context, prefix: Path, build: ProtonBuild | None):
        self.ctx = ctx
        self.prefix = prefix
        self.wine = str(build.wine) if build else ""
        self.wineserver = str(build.wineserver) if build else resolve_system_wineserver()

    @staticmethod
    def available() -> bool:
        return shutil.which("winetricks") is not None

    def _env(self) -> dict[str, str]:
        env = {"WINEPREFIX": str(self.prefix), "WINESERVER": self.wineserver}
        if self.wine:
            env["WINE"] = self.wine
        return env

    def installed(self) -> set[str] | None:
        """Installed verbs, or ``None`` if winetricks couldn't tell us (timeout/error)."""
        code, out = run_logged(
            ["winetricks", "list-installed"],
            self.ctx.settings.log_file,
            timeout=60,
            env=self._env(),
            capture=True,
        )
        if code != 0:
            return None
        return {w for line in out.splitlines() for w in line.split()}

    def install(self, verb: str) -> bool:
        """Install one verb, with the retry ladder from field notes #6 and #9.

        Attempt 2 retries immediately (wineserver is warm now, so the cold-start
        banner race is gone). Attempt 3 adds ``--force`` to skip a stale pinned
        checksum when Microsoft updated a redistributable in place.
        """
        con, st = self.ctx.console, self.ctx.settings
        for attempt in (1, 2, 3):
            force = attempt == 3
            cmd = ["winetricks", "-q", *(["--force"] if force else []), verb]
            code, _ = run_logged(
                cmd,
                st.log_file,
                timeout=300,
                env=self._env(),
                header=(
                    f"winetricks {verb} -> {self.prefix} (wine={self.wine or 'system'}, "
                    f"attempt {attempt}{', forced' if force else ''})"
                ),
            )
            if code == 0:
                return True
            if attempt < 3:
                con.warn(f"  {verb} failed on attempt {attempt}, retrying...")
        return False

    def shutdown(self) -> None:
        # Field note #6: once per game, not between verbs (cold starts race).
        kill_wineserver(self.wineserver, self.prefix, self.ctx.settings.log_file)


def missing_verbs(installed: set[str], wanted: Sequence[str] = WANTED_VERBS) -> list[str]:
    out = []
    for verb in wanted:
        if verb in installed:
            continue
        if any(alt in installed for alt in SATISFIED_BY.get(verb, ())):
            continue
        out.append(verb)
    return out


def has_32bit_gstreamer(plugin_dir: Path = Path("/usr/lib/i386-linux-gnu/gstreamer-1.0")) -> bool:
    """Field note #17: without these, any DirectShow FMV crashes a 32-bit game on the spot."""
    try:
        return any(p.suffix == ".so" for p in plugin_dir.iterdir())
    except OSError:
        return False
