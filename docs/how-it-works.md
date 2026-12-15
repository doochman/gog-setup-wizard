# How it works

GOG Companion doesn't guess how your games run: it reads the same files Heroic
reads, and when it creates something, it creates it exactly the way Heroic
would.

```mermaid
flowchart LR
    A[installed.json] -->|authoritative install list| D[(Game registry)]
    B["goggame-&lt;id&gt;.info"] -->|name + primary exe| D
    C["GamesConfig/&lt;id&gt;.json"] -->|Wine prefix + Proton build| D
    D --> E{engine?}
    E -->|wine| F[check exe / prefix / winetricks verbs / known-broken launcher]
    E -->|dosbox or scummvm| G[check emulator installed + game data present]
    E -->|native| N[check start.sh present + executable]
    F -->|patch| H[create prefix with Heroic's exact Proton build]
    H --> I[flatten compatdata layout to match Heroic]
    F -->|patch| J[install missing verbs via matching Wine build]
    F -->|patch| K[retarget manifest past a broken launcher + apply confirmed fixes]
    L[Heroic launch.log] -->|diagnose| M{crash signature recognized?}
    M -->|yes| P[plain-language cause + fix]
    M -->|no| Q[point at the raw backtrace]
```

## The registry

`scan` writes `~/.config/gog-companion/registry.json`, one entry per game,
combining three sources:

| Source | What it provides |
|---|---|
| Heroic's `gog_store/installed.json` | The authoritative install list: GOG id (`appName`) and install path |
| The game's `goggame-<id>.info` manifest | Name and primary executable. Looked up case-insensitively, because manifests and real file names often disagree on case. |
| Heroic's `GamesConfig/<id>.json` | The Wine prefix and the exact Proton/Wine build Heroic is configured to use |

```json title="One registry entry"
{
  "id": "1207662213",
  "name": "Commandos 2 - Men of Courage",
  "path": "/home/me/Games/Heroic/Commandos 2",
  "info_file": "/home/me/Games/Heroic/Commandos 2/goggame-1207662213.info",
  "executable": "/home/me/Games/Heroic/Commandos 2/comm2.exe",
  "wine_prefix": "/home/me/Games/Heroic/Prefixes/Commandos 2 - Men of Courage",
  "runner": "Proton-CachyOS-latest",
  "engine": "wine",
  "wrapper_present": false,
  "launcher_override": "",
  "status": "ok",
  "missing_dependencies": [],
  "last_scanned": "2026-12-15T10:40:12+01:00",
  "last_verified": "2026-12-15T10:42:00+01:00"
}
```

The file is written atomically (to a temporary file, then renamed into place),
so a crash or Ctrl+C never leaves a half-written registry. Keys it doesn't know
about are kept, so you can annotate entries yourself.

## Engines

Every game is classified by **engine**, detected from its manifest's primary
launch task:

`wine`
:   A Windows game running under Wine/Proton. Verified by checking the
    executable, the Wine prefix, and a set of common redistributables.

`dosbox` / `scummvm`
:   Classic titles that GOG wraps in a Windows build of DOSBox or ScummVM, and
    that Heroic runs with a native emulator instead, never touching Wine. Only
    the emulator and the game data are checked: verifying a Wine prefix for
    these would produce nothing but false negatives.

`native`
:   Old-style GOG `.sh` Linux installers that predate the
    `goggame-<id>.info` manifest convention. They ship their own bundled
    binaries plus a `start.sh` launcher. Detected by an executable `start.sh`
    when there is no manifest; verified by checking `start.sh`
    ([field note #12](field-notes.md#12-some-gog-linux-installs-have-no-manifest-at-all)).

## Heroic config auto-detection

Heroic can be installed three ways, and each one keeps its config somewhere
different:

| Install | Config directory | Launch logs |
|---|---|---|
| Native / AppImage | `~/.config/heroic` | `~/.local/state/Heroic` |
| Flatpak (what `setup` installs) | `~/.var/app/com.heroicgameslauncher.hgl/config/heroic` | `~/.var/app/com.heroicgameslauncher.hgl/.local/state/Heroic` |
| Snap | `~/snap/heroic/current/.config/heroic` | `~/snap/heroic/current/.local/state/Heroic` |

Reading the wrong one isn't a per-game glitch: **every** Wine game would report
`unknown_prefix` forever
([field note #11](field-notes.md#11-worms-2-isnt-configured-turned-out-to-mean-every-wine-game-wasnt)).
So all three are checked on every run, and whichever has Heroic's GOG install
list wins, preferring the most recently modified if there's more than one (for
example after switching from native to Flatpak).

Heroic somewhere else entirely? Use `--heroic-config-dir` or
`GOG_HEROIC_CONFIG_DIR`. `scan` always prints which config it used.

## Creating a prefix the way Heroic would

When a game has a prefix path on record but no prefix, `patch` creates one:

1. Reads the Proton build from `GamesConfig/<id>.json` (`wineVersion.bin`).
   Only Proton runners are supported; plain-Wine games get "launch it once in
   Heroic" advice.
2. Runs `proton run wineboot --init` with `STEAM_COMPAT_DATA_PATH` pointing at
   the prefix path Heroic recorded.
3. Kills the `explorer.exe /desktop` session Proton leaves behind, which would
   otherwise make winetricks wait forever
   ([#2](field-notes.md#2-protons-explorerexe-deadlocks-winetricks-list-installed)).
4. Flattens Proton's `pfx/` layout into Heroic's (`drive_c` at the top level,
   `pfx -> .`), so the result is indistinguishable from a prefix Heroic made
   itself ([#4](field-notes.md#4-protons-prefix-layout-vs-heroics-layout)).

## Installing redistributables safely

Winetricks always runs with `WINEPREFIX`, plus `WINE` and `WINESERVER` pointing
at **the game's own Proton build**, never the system Wine, which fails with DLL
loader errors inside a Proton prefix
([#3](field-notes.md#3-system-wine-cant-run-programs-inside-a-proton-created-prefix)).
Each component gets up to three attempts: a plain retry for the wineserver
cold-start race ([#6](field-notes.md#6-killing-wineserver-too-eagerly-causes-its-own-race)),
then `--force` for redistributables Microsoft updated in place
([#9](field-notes.md#9-microsoft-silently-updates-vc_redistx86exe-breaking-winetricks-pinned-checksum)).

Every external command runs in its own process group with a timeout; on timeout
the whole group is killed, so a hung installer can't leave orphaned
`wineserver`s behind.

## Running one at a time

`scan`, `verify`, `patch`, `doctor`, `all` and `restore` hold a lock
(`~/.config/gog-companion/companion.lock`) while they run, so two instances can
never fight over the same registry or prefix. The lock is released
automatically when the process exits, however it exits, and child processes
can't inherit it
([#15](field-notes.md#15-the-concurrency-lock-could-get-stuck-forever-after-a-completely-successful-run)).
`list`, `diagnose` and `logs` only read, so they work while a `patch` runs.

## Files it touches

| Path | What |
|---|---|
| `~/.config/gog-companion/registry.json` | The registry |
| `~/.config/gog-companion/gog-companion.log` | Everything it did, timestamped |
| `~/.config/gog-companion/companion.lock` | The single-instance lock |
| `~/.config/gog-companion/fake-steam-client/` | An empty "Steam client" dir Proton insists on |
| `~/GOG_Fixes/cnc-ddraw/` | Downloaded cnc-ddraw |
| Heroic's Wine prefixes | Created / components installed (`patch` only) |
| Game folders | Per-game fixes only, each one reversible (`patch` only) |
| `GamesConfig/<id>.json` | `targetExe` for retargeted launchers (`patch` only) |
