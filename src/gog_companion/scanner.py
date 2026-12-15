"""Building the registry: what is installed, how it runs, where its prefix is.

Two passes:

1. Heroic's ``gog_store/installed.json`` (authoritative for anything installed
   through Heroic), limited to installs under the games directory.
2. A filesystem scan for ``goggame-*.info`` manifests, to catch anything
   sideloaded or not yet tracked by Heroic.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from gog_companion import fixes
from gog_companion.context import Context
from gog_companion.heroic import find_prefix_and_runner, installed_games, read_json
from gog_companion.registry import Registry, new_entry


@dataclass
class Manifest:
    name: str
    primary_exe: str  # raw, manifest-relative (may use backslashes / wrong case)


def find_manifest(game_dir: Path, game_id: str) -> Path | None:
    exact = game_dir / f"goggame-{game_id}.info"
    if exact.is_file():
        return exact
    try:
        for child in sorted(game_dir.iterdir()):
            n = child.name.lower()
            if n.startswith("goggame-") and n.endswith(".info") and child.is_file():
                return child
    except OSError:
        pass
    return None


def parse_manifest(info_file: Path, game_dir: Path) -> Manifest:
    data = read_json(info_file)
    data = data if isinstance(data, dict) else {}
    name = data.get("name") or game_dir.name
    primary = ""
    for task in data.get("playTasks") or []:
        if isinstance(task, dict) and task.get("isPrimary") is True:
            primary = task.get("path") or ""
            break
    return Manifest(name=str(name), primary_exe=str(primary))


def detect_engine(raw_exe: str) -> str:
    """GOG wraps DOSBox/ScummVM games in a Windows-only wrapper exe; classify by its name."""
    lc = raw_exe.lower()
    if "dosbox" in lc:
        return "dosbox"
    if "scummvm" in lc:
        return "scummvm"
    return "wine"


def _iter_depth(root: Path, max_depth: int):
    """Yield files up to ``max_depth`` levels below ``root`` (1 = direct children), like ``find -maxdepth``."""
    root_depth = len(root.parts)
    for dirpath, dirnames, filenames in os.walk(root):
        file_depth = len(Path(dirpath).parts) - root_depth + 1
        dirnames.sort()
        if file_depth >= max_depth:
            dirnames[:] = []  # files further down would be deeper than allowed
        for f in sorted(filenames):
            yield Path(dirpath) / f


def find_file_ci(root: Path, basename: str, max_depth: int) -> Path | None:
    """Case-insensitive file search by basename (GOG manifests and files often disagree on case)."""
    target = basename.lower()
    for p in _iter_depth(root, max_depth):
        if p.name.lower() == target:
            return p
    return None


def resolve_executable(game_dir: Path, relpath: str) -> Path | None:
    if not relpath:
        return None
    candidate = game_dir / relpath.replace("\\", "/")
    if candidate.is_file():
        return candidate
    return find_file_ci(game_dir, candidate.name, max_depth=3)


def has_wrapper_dir(game_dir: Path, engine: str) -> bool:
    """Whether a DOSBox/ScummVM wrapper folder sits directly under the game dir."""
    if engine == "wine":
        return False
    try:
        return any(c.is_dir() and c.name.lower() == engine for c in game_dir.iterdir())
    except OSError:
        return False


def process_game(ctx: Context, reg: Registry, game_id: str, game_dir: Path) -> bool:
    """Register one game. Returns False if it was skipped by ``--only``."""
    info_file = find_manifest(game_dir, game_id)
    if info_file:
        m = parse_manifest(info_file, game_dir)
        name, raw_exe = m.name, m.primary_exe
    else:
        name, raw_exe = game_dir.name, ""

    if not ctx.matches_only(game_id, name):
        return False

    launcher_override: Path | None = None
    start_sh = game_dir / "start.sh"
    if info_file is None and start_sh.is_file() and os.access(start_sh, os.X_OK):
        # Field note #12: old-style native Linux GOG installers predate the
        # manifest convention and ship their own bundled binaries + start.sh.
        engine, exe, wrapper = "native", start_sh, False
    else:
        engine = detect_engine(raw_exe)
        exe = resolve_executable(game_dir, raw_exe)
        wrapper = has_wrapper_dir(game_dir, engine)
        if engine == "wine" and fixes.is_known_broken_launcher(raw_exe):
            launcher_override = fixes.find_launcher_override(game_dir)

    prefix, runner = find_prefix_and_runner(ctx.settings, game_id, name)
    ctx.console.info(f"Found game: {name}")
    reg.upsert(
        new_entry(
            game_id=game_id,
            name=name,
            path=game_dir,
            info_file=info_file,
            executable=exe,
            wine_prefix=prefix,
            runner=runner,
            engine=engine,
            wrapper_present=wrapper,
            launcher_override=launcher_override,
        )
    )
    return True


def _is_under(path: Path, root: Path) -> bool:
    try:
        return path == root or path.is_relative_to(root)
    except ValueError:
        return False


def scan_games(ctx: Context, reg: Registry) -> int:
    """Scan the games directory into ``reg``. Returns the number of games processed, or -1."""
    con, st = ctx.console, ctx.settings
    games_dir = st.games_dir

    if not games_dir.is_dir():
        con.error(f"Games directory does not exist: {games_dir}")
        con.info(f"  Point at yours with: {ctx.prog} --games-dir <path>  (or set GOG_GAMES_DIR)")
        return -1

    con.info(f"Scanning {games_dir} for installed GOG games...")
    if st.heroic_installed_file.is_file():
        con.info(f"Using Heroic config: {st.heroic.config_dir} ({st.heroic.kind})")
    else:
        con.warn(
            f"No Heroic config found at {st.heroic.config_dir} "
            "(checked native, Flatpak and Snap paths)."
        )
        con.info("  Wine prefix/runner lookups need Heroic to have run once with a game added.")
        con.info(f"  If Heroic lives somewhere unusual: {ctx.prog} --heroic-config-dir <path>")

    seen: set[str] = set()
    found = 0

    for g in installed_games(st):
        if not _is_under(g.install_path, games_dir):
            continue
        if not g.install_path.is_dir():
            con.warn(f"Heroic lists '{g.install_path}' as installed but the folder is missing.")
            continue
        if process_game(ctx, reg, g.game_id, g.install_path):
            found += 1
        seen.add(g.game_id)

    for info_file in sorted(_iter_manifests(games_dir, max_depth=4)):
        game_dir = info_file.parent
        data = read_json(info_file)
        gid = str(data.get("gameId") or "") if isinstance(data, dict) else ""
        gid = gid or str(game_dir)
        if gid in seen:
            continue
        seen.add(gid)
        if process_game(ctx, reg, gid, game_dir):
            found += 1

    if not ctx.only:
        for gone in reg.prune_missing():
            con.info(f"Removed from registry (install folder is gone): {gone.get('name')}")

    if found == 0:
        con.warn(
            f"No GOG games found under {games_dir}"
            + (f" matching '{ctx.only}'" if ctx.only else "")
        )
    else:
        con.success(f"Scan complete. {found} game(s) processed.")
    return found


def _iter_manifests(root: Path, max_depth: int):
    for p in _iter_depth(root, max_depth):
        n = p.name.lower()
        if n.startswith("goggame-") and n.endswith(".info"):
            yield p
