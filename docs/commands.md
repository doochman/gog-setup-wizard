# Command reference

```text
gog-companion [command] [options]
```

Options can go before or after the command: `gog-companion --only worms patch`
and `gog-companion patch --only worms` are the same. With no command at all,
`all` runs.

## At a glance

| Command | Changes your system? | What it does |
|---|---|---|
| [`setup`](#setup) | **Yes**, system packages via sudo | Install everything a GOG library needs |
| [`scan`](#scan) | Registry only | Rebuild the game registry from disk and Heroic's config |
| [`verify`](#verify) | Registry only (unless `--fix`) | Check each game's executable, prefix and dependencies |
| [`doctor`](#doctor) | Registry only | `scan` + `verify` + `list` |
| [`patch`](#patch) | **Yes**, prefixes and game folders | `scan` + `verify --fix` + `list` |
| [`list`](#list) | No | Show the status table and progress bar |
| [`diagnose`](#diagnose) | No | Explain why a game crashed |
| [`restore`](#restore) | **Yes**, undoes per-game fixes | Put games back exactly as they were |
| [`logs`](#logs) | No | Show the companion log |
| [`all`](#all) | **Yes** | `setup`, then `doctor` |
| `help` | No | Show usage |

---

## `setup`

Install or refresh system packages, Wine, launchers and tools. Debian/Ubuntu
only. Asks for confirmation unless you pass `--yes`, and refuses to run as root
(it calls `sudo` itself, only where needed). See
[Getting started](getting-started.md#1-set-up-the-system-once) for exactly what
gets installed.

```bash
gog-companion setup
gog-companion setup --yes      # unattended; installs Heroic as the launcher
```

## `scan`

Find every installed GOG game and (re)build the registry. It looks in two places:

1. Heroic's `gog_store/installed.json`, for installs under your games directory;
2. any `goggame-*.info` manifest up to four folders deep, to catch sideloaded
   games Heroic doesn't know about.

Games whose folder no longer exists are dropped from the registry (not when
`--only` is used). Scanning resets each game's status to `unverified`.

## `verify`

Check every registered game and record a [status](#statuses):

- **Wine games:** executable present, a known-broken launcher, needed per-game
  fixes, Wine prefix present, and the recommended winetricks components
  (`corefonts`, `vcrun2019`, `d3dx9`, `xact`, `xact_x64`) installed.
- **DOSBox / ScummVM games:** the emulator is installed and the game's launcher
  is present.
- **Native games** (old `.sh` installers): `start.sh` is present.

Also warns once, system-wide, if 32-bit GStreamer plugins are missing.

With `--fix`, also repairs whatever it finds; that's exactly what `patch` does.

## `doctor`

`scan`, then `verify`, then `list`. Read-only as far as your games and prefixes
go. The right first command if Heroic is already set up.

## `patch`

`scan`, then `verify --fix`, then `list`. For every game it:

1. **creates a missing Wine prefix**, using the exact Proton build Heroic
   configured and Heroic's own on-disk layout;
2. **installs missing winetricks components** into it, with Heroic's matching
   Wine build, retrying through known flaky failures;
3. **applies confirmed per-game fixes**: retargets launchers that hang, copies
   in cnc-ddraw, moves crash-triggering videos aside.

Safe to re-run: every step checks first and does nothing if it's already done.
Progress is saved after each game. Undo per-game fixes with [`restore`](#restore).

```bash
gog-companion patch
gog-companion patch --only "commandos 2"
```

## `list`

Print the registry as a color-coded table with a progress bar and a "What's
next" list. Doesn't re-check anything (run `doctor` for fresh results).

```bash
gog-companion list
gog-companion list --json
```

With `--json`, prints a machine-readable document instead:

```json
{
  "total": 52,
  "ready": 36,
  "by_status": { "ok": 36, "missing_prefix": 15, "needs_deps": 1 },
  "games": [
    {
      "id": "1207659104",
      "name": "Worms 2",
      "path": "/home/me/Games/Heroic/Worms 2",
      "executable": "/home/me/Games/Heroic/Worms 2/frontend.exe",
      "wine_prefix": "/home/me/Games/Heroic/Prefixes/Worms 2",
      "runner": "Proton-CachyOS-latest",
      "engine": "wine",
      "status": "ok",
      "missing_dependencies": [],
      "last_verified": "2026-12-15T10:42:00+01:00"
    }
  ]
}
```

```bash
# Every game that isn't ready yet
gog-companion list --json | jq -r '.games[] | select(.status != "ok") | .name'
```

## `diagnose`

Read the most recent launch log Heroic wrote for each Wine game and report
whether it crashed inside Wine, and the likely cause if the crashing module is
recognized. See [Diagnosing crashes](diagnosing-crashes.md).

```bash
gog-companion diagnose --only "worms forts"
```

## `restore`

Undo per-game fixes:

- puts back the original game manifest (from `goggame-<id>.info.orig`) and
  clears the Heroic `targetExe` it set;
- removes cnc-ddraw from the game folder, but **only** if the files are
  byte-identical to the downloaded copy, so a `ddraw.dll` the game shipped
  itself is never touched;
- moves videos from `gog-companion-disabled/` back to where they were.

Without `--only` it asks before restoring every game (or pass `--yes`).
`patch` will re-apply confirmed fixes, so `restore` is for trying a game
as it is, for example after installing a newer Proton build.

## `logs`

Show the last lines of `~/.config/gog-companion/gog-companion.log`. Every scan,
verify, prefix creation and winetricks run is in there, timestamped, including
winetricks' own full output.

```bash
gog-companion logs            # last 200 lines
gog-companion logs -n 40
```

## `all`

`setup`, then `scan`, `verify` and `list`. What the original script ran when
you gave it no command, and still the default.

---

## Options

| Option | Description |
|---|---|
| `-d`, `--games-dir PATH` | Games directory to scan. Default `~/Games/Heroic`. |
| `-c`, `--heroic-config-dir PATH` | Heroic's config directory. Default: [auto-detected](how-it-works.md#heroic-config-auto-detection). |
| `--only NAME-OR-ID` | Limit `scan`, `verify`, `patch`, `doctor`, `diagnose`, `list` and `restore` to matching games: a case-insensitive part of the name, or an exact GOG id. |
| `-f`, `--fix` | Make `verify` repair what it finds. |
| `-y`, `--yes` | Never prompt; take the default answer. |
| `--json` | `list` prints JSON. |
| `-n`, `--lines N` | How many lines `logs` shows. Default 200. |
| `--no-color` | Plain output. Colors are also off when output isn't a terminal. |
| `-V`, `--version` | Print the version. |
| `-h`, `--help` | Show usage. |

## Environment variables

| Variable | Same as / effect |
|---|---|
| `GOG_GAMES_DIR` | `--games-dir` (the flag wins if both are set) |
| `GOG_HEROIC_CONFIG_DIR` | `--heroic-config-dir` |
| `GOG_COMPANION_CONFIG_DIR` | Where the registry, log and lock live. Default `~/.config/gog-companion`. |
| `GOG_CNC_DDRAW_DIR` | Where cnc-ddraw is downloaded. Default `~/GOG_Fixes/cnc-ddraw`. |
| `NO_COLOR` | Any value turns colors off ([no-color.org](https://no-color.org)). |
| `FORCE_COLOR` | Any value turns colors on, even when piped. |

## Statuses

| Status | Ready? | Meaning | Usual fix |
|---|---|---|---|
| <span class="st st-ok">ok</span> | **YES** | Everything checked out. | Play. |
| <span class="st st-warn">needs_deps</span> | no | Missing winetricks components, a missing emulator, or a confirmed per-game fix not applied yet. | `patch` |
| <span class="st st-bad">missing_prefix</span> | no | Heroic recorded a prefix path, but it doesn't exist. | `patch`, or launch once in Heroic |
| <span class="st st-bad">broken_launcher</span> | no | The game starts through a launcher known to hang under Wine. | `patch` |
| <span class="st st-bad">missing_exe</span> | no | The game's executable isn't where its manifest says. | Repair the install in Heroic |
| <span class="st st-meh">unknown_prefix</span> | no | Heroic has no prefix on record for this game. | Launch it once in Heroic, then `doctor` |
| <span class="st st-meh">unverified</span> | no | Scanned but not checked yet. | `verify` or `doctor` |

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Done (even if some games aren't ready; that's a result, not an error) |
| `1` | Couldn't run: another instance holds the lock, the games directory doesn't exist, `setup` failed, or running as root |
| `2` | Unknown command or option |
| `130` | Interrupted with Ctrl+C (progress so far is saved) |
