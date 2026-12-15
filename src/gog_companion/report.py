"""``list``: the colorized ready/status table, the progress bar, and ``--json``."""

from __future__ import annotations

import json

from gog_companion.context import Context
from gog_companion.registry import Entry, Registry

NAME_W, READY_W, STATUS_W, RUNNER_W, PREFIX_W = 34, 7, 16, 22, 42


def runner_label(e: Entry) -> str:
    engine = e.get("engine") or "wine"
    if engine == "wine":
        return e.get("runner") or "unknown"
    if engine == "native":
        return "native (start.sh)"
    return f"{engine} (native)"


def _clip(text: str, width: int, left: bool = False) -> str:
    if len(text) <= width:
        return text
    return "…" + text[-(width - 1) :] if left else text[: width - 1] + "…"


def list_json(ctx: Context, reg: Registry) -> None:
    games = [e for e in reg if ctx.matches_only(str(e.get("id")), str(e.get("name")))]
    counts: dict[str, int] = {}
    for e in games:
        counts[e.get("status") or "unverified"] = counts.get(e.get("status") or "unverified", 0) + 1
    out = {
        "total": len(games),
        "ready": counts.get("ok", 0),
        "by_status": counts,
        "games": games,
    }
    ctx.console.print(json.dumps(out, indent=2, ensure_ascii=False))


def list_games(ctx: Context, reg: Registry) -> None:
    con, s, prog = ctx.console, ctx.console.s, ctx.prog
    games = [e for e in reg if ctx.matches_only(str(e.get("id")), str(e.get("name")))]
    if not games:
        con.warn(f"No games registered yet. Run '{prog} scan' first.")
        return

    status_color = {
        "ok": s.green,
        "needs_deps": s.yellow,
        "missing_exe": s.red,
        "missing_prefix": s.red,
        "broken_launcher": s.red,
    }

    con.print()
    con.print(f"{s.bold}{s.cyan}Your GOG Games{s.reset}")
    con.print(
        f"{s.bold}{'NAME':<{NAME_W}} {'READY':<{READY_W}} {'STATUS':<{STATUS_W}} "
        f"{'RUNNER':<{RUNNER_W}} WINE PREFIX{s.reset}"
    )
    con.hr(s.gray)
    for e in sorted(games, key=lambda g: str(g.get("name", "")).casefold()):
        status = e.get("status") or "unverified"
        ready = status == "ok"
        prefix = (
            (e.get("wine_prefix") or "unknown") if (e.get("engine") or "wine") == "wine" else "n/a"
        )
        con.print(
            f"{_clip(str(e.get('name', '')), NAME_W):<{NAME_W}} "
            f"{s.green if ready else s.red}{'YES' if ready else 'no':<{READY_W}}{s.reset} "
            f"{status_color.get(status, s.gray)}{status:<{STATUS_W}}{s.reset} "
            f"{s.gray}{_clip(runner_label(e), RUNNER_W):<{RUNNER_W}} "
            f"{_clip(prefix, PREFIX_W, left=True)}{s.reset}"
        )

    total = len(games)
    counts: dict[str, int] = {}
    for e in games:
        st = e.get("status") or "unverified"
        counts[st] = counts.get(st, 0) + 1
    ready = counts.get("ok", 0)
    bar_w = 30
    filled = bar_w * ready // total
    pct = ready * 100 // total

    con.print()
    con.hr(s.gray)
    con.print(
        f"{s.bold}Progress:{s.reset} {s.green}{'█' * filled}{'░' * (bar_w - filled)}{s.reset} "
        f"{s.bold}{pct}%{s.reset} ({ready}/{total} ready to launch)"
    )
    con.print()

    if ready == total:
        con.print(
            f"{s.green}{s.bold}✔ All {total} games are ready to launch. Fire up Heroic and enjoy!{s.reset}"
        )
        con.print()
        return

    con.print(f"{s.bold}What's next:{s.reset}")
    advice = [
        (
            "needs_deps",
            s.yellow,
            "just need dependencies or a confirmed fix",
            f"run {s.bold}{prog} patch{s.reset}",
        ),
        (
            "missing_prefix",
            s.yellow,
            "need a Wine prefix created",
            f"run {s.bold}{prog} patch{s.reset} (or launch once in Heroic)",
        ),
        (
            "broken_launcher",
            s.red,
            "use a launcher known to hang under Wine",
            f"run {s.bold}{prog} patch{s.reset}",
        ),
        (
            "missing_exe",
            s.red,
            "are missing their executable",
            "check or repair the install in Heroic",
        ),
        (
            "unknown_prefix",
            s.gray,
            "have no Wine prefix on record",
            "launch each once in Heroic, then re-run doctor",
        ),
        ("unverified", s.gray, "haven't been verified yet", f"run {s.bold}{prog} verify{s.reset}"),
    ]
    for status, color, what, todo in advice:
        if counts.get(status):
            con.print(f"  {color}•{s.reset} {counts[status]} game(s) {what} → {todo}")
    con.print()
