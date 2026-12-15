"""The ``gog-companion`` command line (also installed as ``gogc``)."""

from __future__ import annotations

import argparse
import os
import sys
from collections import deque
from collections.abc import Sequence
from pathlib import Path

from gog_companion import __version__, fixes
from gog_companion.console import Console
from gog_companion.context import Context
from gog_companion.diagnose import diagnose_games
from gog_companion.lock import AlreadyRunning, InstanceLock
from gog_companion.paths import Settings
from gog_companion.registry import Registry
from gog_companion.report import list_games, list_json
from gog_companion.scanner import scan_games
from gog_companion.system import SetupError, print_next_steps, run_system_setup
from gog_companion.verify import verify_games

COMMANDS: dict[str, str] = {
    "all": "System setup, then scan and verify your games (default)",
    "setup": "Install/refresh system packages, Wine, launchers and tools only",
    "scan": "Scan the games directory and (re)build the game registry",
    "verify": "Check each game's executable, Wine prefix and dependencies",
    "list": "Show the registry: ready/status table and progress bar (--json for scripts)",
    "patch": "scan + create missing prefixes + install missing deps + apply fixes + list",
    "doctor": "scan + verify + list, without touching system packages",
    "diagnose": "Read Heroic's launch logs and explain Wine crashes in plain language",
    "restore": "Undo per-game fixes (manifest retarget, cnc-ddraw, moved FMV files)",
    "logs": "Show the last lines of the companion log",
    "help": "Show this help",
}


def usage(con: Console, prog: str, settings: Settings | None = None) -> str:
    s = con.s
    gd = settings.games_dir if settings else "~/Games/Heroic"
    hc = f"auto-detected; currently {settings.heroic.config_dir}" if settings else "auto-detected"
    lines = [
        f"{s.bold}Usage:{s.reset} {prog} [command] [options]",
        "",
        f"{s.bold}{s.cyan}Commands:{s.reset}",
        *(f"  {s.green}{name:<10}{s.reset}  {desc}" for name, desc in COMMANDS.items()),
        "",
        f"{s.bold}{s.cyan}Options:{s.reset}",
        f"  {s.yellow}-d, --games-dir PATH{s.reset}          Games directory to scan (default: {gd})",
        f"  {s.yellow}-c, --heroic-config-dir PATH{s.reset}  Heroic config dir ({hc})",
        f"  {s.yellow}--only NAME-OR-ID{s.reset}             Limit to one game (name substring or exact GOG id)",
        f"  {s.yellow}-f, --fix{s.reset}                     Apply fixes during 'verify' (what 'patch' does)",
        f"  {s.yellow}-y, --yes{s.reset}                     Non-interactive: assume yes, pick sensible defaults",
        f"  {s.yellow}--json{s.reset}                        'list' as machine-readable JSON",
        f"  {s.yellow}-n, --lines N{s.reset}                 How many lines 'logs' shows (default: 200)",
        f"  {s.yellow}--no-color{s.reset}                    Plain output (also: NO_COLOR=1)",
        f"  {s.yellow}-V, --version{s.reset}                 Print the version",
        f"  {s.yellow}-h, --help{s.reset}                    Show this help",
        "",
        f"{s.bold}{s.cyan}Examples:{s.reset}",
        f"  {prog} patch                       # make as many games launchable as possible",
        f'  {prog} diagnose --only "worms"     # why did that game crash?',
        f"  {prog} list --json | jq '.ready'   # scripting",
        "",
        f"Docs: {s.dim}https://doochman.github.io/gog-setup-wizard/{s.reset}",
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("command", nargs="?", default="all")
    p.add_argument("-d", "--games-dir")
    p.add_argument("-c", "--heroic-config-dir")
    p.add_argument("--only", default="")
    p.add_argument("-y", "--yes", action="store_true")
    p.add_argument("-f", "--fix", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("-n", "--lines", type=int, default=200)
    p.add_argument("--no-color", action="store_true")
    p.add_argument("-V", "--version", action="store_true")
    p.add_argument("-h", "--help", action="store_true")
    return p


def _prog_name() -> str:
    name = Path(sys.argv[0]).name if sys.argv and sys.argv[0] else "gog-companion"
    return "gog-companion" if name in ("__main__.py", "-c", "") else name


def main(argv: Sequence[str] | None = None) -> int:
    prog = _prog_name()
    parser = build_parser()
    try:
        args, extra = parser.parse_known_intermixed_args(argv)
    except SystemExit:
        return 2

    color = False if args.no_color else None
    plain = Console(color=color)

    if args.version:
        plain.print(f"gog-companion {__version__}")
        return 0
    if extra or (args.command not in COMMANDS):
        bad = extra[0] if extra else args.command
        plain.error(f"Unknown argument: {bad}")
        plain.print(usage(plain, prog))
        return 2

    command = "help" if args.help else args.command
    settings = Settings.from_env(games_dir=args.games_dir, heroic_config_dir=args.heroic_config_dir)
    con = Console(log_file=settings.log_file, color=color)
    ctx = Context(
        settings=settings,
        console=con,
        only=args.only,
        assume_yes=args.yes,
        auto_fix=args.fix,
        prog=prog,
    )

    if command == "help":
        con.print(usage(con, prog, settings))
        return 0

    try:
        return _dispatch(ctx, command, args)
    except AlreadyRunning as exc:
        con.error(
            f"Another {prog} instance is already running (scan/verify/patch/doctor share the registry and Wine prefixes)."
        )
        con.info(f"  The lock is released automatically when it exits. Lock file: {exc}")
        return 1
    except SetupError as exc:
        con.error(str(exc))
        return 1
    except KeyboardInterrupt:
        con.print()
        con.warn(
            "Interrupted. Everything done so far is saved; re-run to pick up where you left off."
        )
        return 130


def _check_not_root(ctx: Context) -> bool:
    if os.geteuid() == 0:
        ctx.console.error("Please do NOT run this as root/sudo directly.")
        ctx.console.info("It asks for sudo itself when it needs to install packages.")
        return False
    return True


def _dispatch(ctx: Context, command: str, args: argparse.Namespace) -> int:
    con, st, prog = ctx.console, ctx.settings, ctx.prog

    if command == "logs":
        return _show_logs(ctx, args.lines)

    if command == "list":
        reg = Registry.load(st.registry_file)
        (list_json if args.json else list_games)(ctx, reg)
        return 0

    if command == "diagnose":
        diagnose_games(ctx, Registry.load(st.registry_file))
        return 0

    if command in ("setup", "all") and not _check_not_root(ctx):
        return 1

    if command == "setup":
        con.banner()
        run_system_setup(ctx)
        print_next_steps(ctx)
        return 0

    with InstanceLock(st.lock_file):
        reg = Registry.load(st.registry_file)

        if command == "restore":
            return _restore(ctx, reg)

        if command == "all":
            con.banner()
            run_system_setup(ctx)

        if command in ("scan", "patch", "doctor", "all"):
            if scan_games(ctx, reg) < 0:
                return 1
            reg.save()

        if command == "scan":
            con.print()
            con.info(
                f"Next: run '{prog} verify' to check each game, or '{prog} patch' to scan + fix in one go."
            )
            return 0

        if command == "patch":
            ctx.auto_fix = True
        if not verify_games(ctx, reg):
            return 1
        list_games(ctx, reg)
        if command == "all":
            print_next_steps(ctx)
    return 0


def _restore(ctx: Context, reg: Registry) -> int:
    con, st = ctx.console, ctx.settings
    games = [e for e in reg if ctx.matches_only(str(e.get("id")), str(e.get("name")))]
    if not games:
        con.warn(f"No registered games match. Run '{ctx.prog} scan' first.")
        return 1
    if not ctx.only and not ctx.assume_yes:
        try:
            ok = (
                input(f"Undo per-game fixes for all {len(games)} games? [y/N] ").strip().lower()
                == "y"
            )
        except EOFError:
            ok = False
        if not ok:
            con.info('Nothing changed. Tip: use --only "<game>" to restore a single game.')
            return 0

    changed = 0
    for e in games:
        game_dir = Path(e["path"]) if e.get("path") else None
        if not game_dir or not game_dir.is_dir():
            continue
        con.info(f"Restoring: {e.get('name')}")
        info = Path(e["info_file"]) if e.get("info_file") else None
        did = (
            fixes.restore_launcher(st, con, str(e.get("id")), info)
            | fixes.restore_ddraw(st, con, game_dir)
            | bool(fixes.restore_fmv(con, game_dir))
        )
        if did:
            changed += 1
            e["status"] = "unverified"
        else:
            con.info("  Nothing to undo.")
    reg.save()
    con.print()
    if changed:
        con.success(f"Restored {changed} game(s) to their original state.")
        con.info(
            f"  Note: '{ctx.prog} patch' re-applies confirmed fixes. Restore is for trying a game "
            "as-is, e.g. after a new Proton build."
        )
    return 0


def _show_logs(ctx: Context, n: int) -> int:
    con, s, log = ctx.console, ctx.console.s, ctx.settings.log_file
    if not log.is_file():
        con.warn(f"No log file yet at {log}.")
        return 0
    con.print(f"{s.bold}{s.cyan}Last {n} lines of{s.reset} {s.dim}{log}{s.reset}")
    con.hr(s.gray)
    with log.open(encoding="utf-8", errors="replace") as fh:
        for line in deque(fh, maxlen=max(n, 0)):
            con.print(line.rstrip("\n"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
