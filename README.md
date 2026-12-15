# GOG Companion for Heroic

[![PyPI](https://img.shields.io/pypi/v/gog-companion?color=673ab7)](https://pypi.org/project/gog-companion/)
[![Python](https://img.shields.io/pypi/pyversions/gog-companion)](https://pypi.org/project/gog-companion/)
[![CI](https://github.com/doochman/gog-setup-wizard/actions/workflows/ci.yml/badge.svg)](https://github.com/doochman/gog-setup-wizard/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-online-ffc107)](https://doochman.github.io/gog-setup-wizard/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/doochman/gog-setup-wizard/blob/main/LICENSE)

**Your GOG library, actually running on Linux.** A doctor, a patcher and a
crash explainer for the [Heroic Games Launcher](https://heroicgameslauncher.com/).
It reads Heroic's own config, finds every game that won't start, fixes what it
can automatically, and tells you in plain words what's wrong with the rest.

```bash
pipx install gog-companion
gog-companion patch
```

```text
Your GOG Games
NAME                               READY   STATUS           RUNNER                 WINE PREFIX
──────────────────────────────────────────────────────────────────────────────────────────
Beneath a Steel Sky                YES     ok               scummvm (native)       n/a
Betrayal at Krondor                YES     ok               dosbox (native)        n/a
Commandos 2 - Men of Courage       YES     ok               Proton-CachyOS-latest  …/Commandos 2 - Men of Courage
Worms 2                            YES     ok               Proton-CachyOS-latest  …/Heroic/Prefixes/Worms 2
Worms Forts - Under Siege          no      needs_deps       Proton-CachyOS-latest  …/Prefixes/Worms Forts - Under Siege
──────────────────────────────────────────────────────────────────────────────────────────
Progress: ████████████████████████░░░░░░ 80% (4/5 ready to launch)

What's next:
  • 1 game(s) just need dependencies or a confirmed fix → run gog-companion patch
```

Not "install some packages and hope." It matches the *exact* Proton build
Heroic configured for each game, rebuilds Heroic's prefix layout byte for byte,
gets games past a GOG launcher that hangs forever under Wine, and works around
**nineteen** real Wine, winetricks, Flatpak and Heroic bugs that took actual
reverse-engineering to find. Built and tested against a real 52-game library:
**0 games verified → 36+ fully working.**

## What it does

- **🩺 Knows what's broken.** Scans your library, reads Heroic's per-game
  config (native, Flatpak or Snap, auto-detected), and sorts every game into
  Wine/Proton, DOSBox, ScummVM or native Linux. One table shows what's ready
  and what to do next.
- **🔧 Fixes it for you.** Creates missing Wine prefixes with Heroic's own
  Proton build, installs the redistributables old games need (`corefonts`,
  `vcrun2019`, `d3dx9`, `xact`), and applies confirmed per-game fixes. Every
  fix can be undone with one command.
- **🐞 Explains crashes.** `diagnose` reads Heroic's launch logs, walks
  Wine's crash backtrace, and gives you the likely cause in a sentence instead
  of a wall of `fixme:`.
- **⚙️ Sets up the system.** On Debian/Ubuntu, `setup` installs Wine,
  winetricks, DOSBox, ScummVM, 32-bit graphics/audio/media libraries,
  Heroic and ProtonUp-Qt, and repairs a broken Flathub on the way.

## Quick start

```bash
pipx install gog-companion           # or: uv tool install gog-companion

gog-companion setup                  # once: system packages (Debian/Ubuntu, asks first)
gog-companion doctor                 # what's ready, what isn't, and why (read-only)
gog-companion patch                  # fix everything it safely can
gog-companion diagnose --only worms  # a game crashed? ask it why
```

`gogc` is installed as a short alias. Every command except `setup` works on
any Linux distro.

## Commands

| Command | What it does |
|---|---|
| `setup` | Install Wine, winetricks, emulators, 32-bit libs, Heroic and tools (apt) |
| `scan` | Rebuild the game registry from disk and Heroic's config |
| `verify` | Check each game's executable, Wine prefix and dependencies (`--fix` to repair) |
| `doctor` | `scan` + `verify` + `list`, without touching anything |
| `patch` | `scan` + `verify --fix` + `list`: create prefixes, install deps, apply fixes |
| `list` | The status table and progress bar (`--json` for scripts) |
| `diagnose` | Explain the last crash in Heroic's launch log |
| `restore` | Undo per-game fixes |
| `logs` | Show the companion log |
| `all` | `setup`, then `doctor` (the default) |

Common options: `--only <name-or-id>` to work on one game, `-y` for no prompts,
`-d <dir>` for a different games folder. Full details are in the
[command reference](https://doochman.github.io/gog-setup-wizard/commands/).

## Documentation

**📖 [doochman.github.io/gog-setup-wizard](https://doochman.github.io/gog-setup-wizard/)**

- [Getting started](https://doochman.github.io/gog-setup-wizard/getting-started/): install, first run, upgrading
- [Diagnosing crashes](https://doochman.github.io/gog-setup-wizard/diagnosing-crashes/): what `diagnose` recognizes, and how to dig further
- [How it works](https://doochman.github.io/gog-setup-wizard/how-it-works/): the registry, engines, Heroic detection, prefix creation
- [Per-game fixes](https://doochman.github.io/gog-setup-wizard/per-game-fixes/): what gets patched, and how to add a game
- [**Bestiary**](https://doochman.github.io/gog-setup-wizard/bestiary/): the same nineteen bugs as RPG monsters, with HP, attacks, weaknesses and loot, mapped onto the Wine stack
- [**Field notes**](https://doochman.github.io/gog-setup-wizard/field-notes/): the nineteen undocumented failure modes behind the fixes. Why winetricks silently does nothing on a Proton prefix, why Flathub throws `GPG verification enabled, but no summary found`, why a game crashes on its first frame. Worth reading even if you never install this.

## Coming from `gog-setup.sh`?

Same commands, same options, same `~/.config/gog-companion` registry: run
`gog-companion` wherever you used to run `./gog-setup.sh`. The original script
is kept in [`legacy/`](https://github.com/doochman/gog-setup-wizard/tree/main/legacy).

## Contributing

Found a game that needs a fix, a crash signature `diagnose` doesn't know yet,
or the next undocumented Wine/Proton gotcha? See
[Contributing](https://doochman.github.io/gog-setup-wizard/contributing/).

## License

MIT. Not affiliated with GOG or the Heroic Games Launcher project.
