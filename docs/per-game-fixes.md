# Per-game fixes

Some games need something no general setup can provide: a different
executable, a replacement DLL, a file moved out of the way. GOG Companion keeps
a short table of these in
[`src/gog_companion/fixes.py`](https://github.com/doochman/gog-setup-wizard/blob/main/src/gog_companion/fixes.py)
and applies them during `patch`.

!!! warning "Confirmed only, never inferred"
    A fix is added to a table only after it's been tested on the real game.
    Forcing a shim onto a game that already works can break it just as easily
    as it fixes another one, so nothing here is applied by pattern-matching or
    guessing.

!!! success "Shared upstream, too"
    Heroic runs Proton games through [umu](https://github.com/Open-Wine-Components/umu-launcher)
    by default, and umu applies community fixes from
    [umu-protonfixes](https://github.com/Open-Wine-Components/umu-protonfixes) at launch.
    The Worms 2 and Worms Forts fixes below have been submitted there
    ([umu-protonfixes#710](https://github.com/Open-Wine-Components/umu-protonfixes/pull/710),
    [umu-database#172](https://github.com/Open-Wine-Components/umu-database/pull/172)),
    tested under `umu-run` before and after. Once merged, they reach every Heroic
    user, with or without gog-companion. Both versions coexist: whichever runs
    second finds nothing left to do.

Every fix is:

- **idempotent**: once applied, there's nothing left to detect, so re-running
  `patch` does nothing new;
- **reversible**: [`gog-companion restore`](commands.md#restore) puts the game
  back exactly as it was.

## The fixes

### Broken launcher: retarget the manifest

| | |
|---|---|
| **Applies to** | Any Wine game whose primary launch task is `GOGLauncher.exe` and that has a `frontend.exe` next to it |
| **Symptom** | Launch hangs forever: no window, no error, 0% CPU |
| **Fix** | Rewrites the primary play task in `goggame-<id>.info` to `frontend.exe` (original saved as `.info.orig`), and sets Heroic's `targetExe` too |
| **Background** | Field notes [#13](field-notes.md#13-worms-2-was-still-unplayable-after-every-fix-above-goglauncherexe-itself-is-broken-under-wine) and [#16](field-notes.md#16-the-launcher-override-fix-13-didnt-actually-survive-a-real-heroic-launch) |

Unlike the other two, this one isn't tied to specific games: GOG's
`GOGLauncher.exe` shim hangs under Wine wherever it's used. The manifest is the
part that matters. Heroic's `targetExe` alone gets overwritten by a running
Heroic, but its GOG backend re-reads the manifest on every launch.

### cnc-ddraw: a DirectDraw that works

| | |
|---|---|
| **Applies to** | Worms 2 (`1207659104`) |
| **Symptom** | Runs (CPU busy) but no window, or a black screen |
| **Fix** | Copies [cnc-ddraw](https://github.com/FunkyFr3sh/cnc-ddraw)'s `ddraw.dll` (and `ddraw.ini`) into the game folder, where Windows' DLL search order prefers it over Wine's own. Never overwrites a `ddraw.dll` the game already ships. |
| **Background** | Field note [#14](field-notes.md#14-even-with-the-right-executable-worms-2-rendered-nothing-needed-the-cnc-ddraw-shim-after-all) |

### Crash-triggering FMVs: move them aside

| | |
|---|---|
| **Applies to** | Worms Forts: Under Siege (`1207659170`): `data/FMV/*.mpg` |
| **Symptom** | Crashes the instant it launches, inside `quartz` / `winegstreamer` |
| **Fix** | Moves the matching videos into a `gog-companion-disabled/` folder next to them. The game skips videos it can't find. |
| **Background** | Field notes [#17](field-notes.md#17-a-game-that-crashes-instantly-on-launch-missing-32-bit-media-codecs) and [#18](field-notes.md#18-the-gstreamer-fix-17-wasnt-the-whole-story-protons-own-bundled-plugins-were-the-real-problem) |

## Adding a game

Found a game that needs one of these? It's usually a one-line change.

1. **Confirm it by hand first.** Copy `ddraw.dll` in yourself, or move the
   videos aside yourself, and check the game really works and keeps working.
2. **Find the GOG id.** It's the `id` in `gog-companion list --json`, or the
   number in the game's `goggame-<id>.info` file name.
3. **Add a line** to the right table in `fixes.py`:

    ```python title="src/gog_companion/fixes.py"
    NEEDS_CNC_DDRAW: dict[str, GameFix] = {
        "1207659104": GameFix("Worms 2", "frontend.exe is a DirectDraw app Wine can't drive alone"),
        "1207658890": GameFix("Your Game", "what you saw, and what fixed it"),
    }

    DISABLE_FMV_GLOB: dict[str, tuple[str, GameFix]] = {
        "1207659170": ("data/FMV/*.mpg", GameFix("Worms Forts: Under Siege", "...")),
        "1207612345": ("movies/*.bik", GameFix("Your Game", "...")),
    }
    ```

4. **Run `gog-companion patch --only "<your game>"`**, then `restore` and
   `patch` once more, to check it applies and undoes cleanly.
5. **Open a pull request** with what you saw and how you confirmed it. The
   note in `GameFix` should be enough for the next person to understand why
   it's there.

A new *kind* of fix (a winetricks verb only some games need, a registry tweak,
a DLL override) is very welcome too. Follow the same shape: a confirmed-only
table, an `apply_…` that checks before it acts, and a `restore_…` that undoes
it. See [Contributing](contributing.md).
