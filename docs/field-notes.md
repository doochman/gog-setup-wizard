# Field notes

!!! quote ""
    Getting `patch` and `diagnose` to reliably work required reverse-engineering nineteen
    independent, undocumented failure modes across Wine, Proton, winetricks,
    Flatpak and Heroic itself. This is the lab notebook. If you've ever wondered
    *why* winetricks silently does nothing on your Proton prefix, why Flathub
    randomly throws `GPG verification enabled, but no summary found`, or why a
    game starts and then instantly crashes with zero useful output anywhere,
    read on.

Every note below is a real failure, hit on a real 52-game library, that took
the library from 0 verified games to 36+ fully working. Each one names the
symptom, the actual cause, and the fix that now lives in the code.

Function names in notes 1 to 18 refer to the original bash script (kept in
[`legacy/gog-setup.sh`](https://github.com/doochman/gog-setup-wizard/blob/main/legacy/gog-setup.sh));
the Python package keeps the same names wherever it can, and every fix carries
the note number in a comment beside it.

!!! info "Prefer monsters?"
    The same nineteen bugs, as RPG monsters with HP, attacks and weaknesses,
    mapped onto the Wine stack: see the [Bestiary](bestiary.md).

!!! tip "Found the next one?"
    "I found the next undocumented Wine/Proton gotcha" is the most welcome
    issue this project can get. See [Contributing](contributing.md).

## 1. Winetricks can't find `wineserver` on Debian/Ubuntu

Debian/Ubuntu's `wine` package installs `wineserver` at
`/usr/lib/x86_64-linux-gnu/wine/wineserver` — a path that isn't in
winetricks' hardcoded search list (which only checks `.../wine/bin/wineserver`,
with a `/bin/`). Every winetricks call aborted with `warning: wineserver not
found!` and quietly did nothing. Fix: resolve the real binary ourselves and
pass it through winetricks' own `WINESERVER=` override.

## 2. Proton's `explorer.exe` deadlocks `winetricks list-installed`

`STEAM_COMPAT_DATA_PATH=... proton run wineboot --init` leaves a persistent
`explorer.exe /desktop` session running (normal Proton session behavior).
`winetricks list-installed` calls `wineserver -w` — *wait for every wine
process in this prefix to exit* — and hangs forever, because that
`explorer.exe` is designed to never exit. Fix: kill it with the matching
`wineserver -k` immediately after every prefix operation, and wrap every
winetricks/Proton call in `timeout` as defense in depth.

## 3. System Wine can't run programs inside a Proton-created prefix

Even after fixing the above, `vcrun2015` failed with `Library shlwapi.dll ...
not found` — a *real* DLL loader failure, not a config issue. Proton's
bundled Wine build populates a prefix's `system32` with its own builtin DLL
set; running the *system* wine binary against that prefix causes symbol
resolution failures because the two builds' internal DLL implementations
don't match. Fix: resolve each game's exact Proton build from Heroic's
`GamesConfig/<id>.json` and point winetricks' `WINE=` override at
`<proton_dir>/files/bin/wine` — the *same* binary Heroic itself would use.

## 4. Proton's prefix layout vs. Heroic's layout

A vanilla `proton run wineboot --init` produces
`$STEAM_COMPAT_DATA_PATH/{config_info,tracked_files,version,pfx/{drive_c,system.reg,...}}`.
Heroic's real prefixes instead have `drive_c`/`system.reg` **directly** at the
top level, with `pfx` as a self-symlink (`pfx -> .`). This was reverse
engineered by diffing a sandboxed test prefix against a real
Heroic-launched one, byte for byte. `init_wine_prefix()` replicates the
flattening step so a script-created prefix is indistinguishable from one
Heroic created itself.

## 5. Flathub's summary/GPG errors

A `flathub` remote added with the wrong URL (`https://flathub.org` instead of
the real repo `https://dl.flathub.org/repo/`) or missing its GPG key makes
`remote-add --if-not-exists` silently keep the broken config forever —
`flatpak install` then fails with `GPG verification enabled, but no summary
found`, crashing the whole script under `set -e`. Fix: verify the remote
actually resolves a single-branch ref (`com.heroicgameslauncher.hgl` — using
`org.freedesktop.Platform` here gives a false negative since it has multiple
branches), and if not, `remote-delete --force` + re-add from the official
`.flatpakrepo` bootstrap.

## 6. Killing wineserver too eagerly causes its own race

The fix for #2 (kill wineserver after a prefix operation) initially ran after
*every single* winetricks call, not just prefix creation. That forced a
wineserver cold-start on almost every verb, and its startup banner
(`wineserver: using server-side synchronization.`) would occasionally get
captured by winetricks' own internal `%AppData%` detection instead of the
real value, making `corefonts` fail non-deterministically — confirmed by
diffing dozens of runs in the log: identical prefix, identical verb,
different outcome, only the timing changed. Fix: only kill wineserver once,
right after prefix creation (where the *real* problem — Proton's persistent
`explorer.exe` — actually lives), and let it stay warm for the rest of a
game's verify pass. A one-shot automatic retry on failure was added on top,
since even a reduced cold-start rate doesn't make the race impossible.

## 7. `vcrun2019` "failing" right after `vcrun2015` succeeds

Every single time `vcrun2015` installed successfully, the very next verb —
`vcrun2019` — failed. Every time. That's not a race, that's a rule:
winetricks refuses to install `vcrun2019` over an existing `vcrun2015`
(`vcrun2019 conflicts with vcrun2015, which is already installed`) because
`vcrun2019` is a strict superset redistributable. Requesting both was simply
a bug in the default verb list. Fix: drop `vcrun2015` from the wanted list,
and treat an already-installed `vcrun2015` (from a prefix patched before this
fix) as satisfying the requirement instead of trying, and failing, to install
`vcrun2019` over it.

## 8. `vc_redist.x86.exe` exits with status 102 — missing 32-bit libgnutls

`vcrun2019`'s installer would run and then abort with
`command ... vc_redist.x86.exe /q returned status 102`, with
`err:winediag:gnutls_process_attach failed to load libgnutls, no support for
encryption` a few lines above it in the log. The 64-bit `libgnutls30` was
installed system-wide, but `vc_redist.x86.exe` runs 32-bit under Wine's WoW64
layer and needs the **i386** build, which apt never pulls in on its own.
Fix: `setup` now also installs `libgnutls30t64:i386` (falling back to
`libgnutls30:i386` on older Ubuntu releases without the `t64` transition).

## 9. Microsoft silently updates `vc_redist.x86.exe`, breaking winetricks' pinned checksum

`vcrun2019` would fail with `SHA256 mismatch! ... This is often the result of
an updated package such as vcrun2019.` — a well-known, common winetricks/MSVC
redistributable issue: Microsoft's `aka.ms/vs/16/release/vc_redist.x86.exe`
"latest" link is a moving target, and this winetricks release's pinned hash
had gone stale. The file is still a legitimate download over HTTPS from
Microsoft's own CDN, so this is safe to bypass rather than treat as fatal.
Fix: after 2 normal attempts, a 3rd automatic attempt adds winetricks'
`--force` flag, which skips just that checksum check.

## 10. One prefix stayed broken even with every fix above — it was corrupted, not cursed

After all of the above, 51/52 games installed cleanly — but Worms 2 kept
failing `vcrun2019` with exit status 102 (installer-level failure, not a
checksum or missing-library issue this time). The difference: that exact
prefix had been touched dozens of times during the debugging above — by
system Wine before the `WINE=` override fix, by concurrent patch runs before
the lock existed, and by a manual `kill -9` during the very first hang
investigation. Renaming the prefix out of the way
(`mv "Prefixes/Worms 2" "Prefixes/Worms 2.bak"`) and letting `patch` recreate
it from scratch fixed it immediately — `vcrun2019` installed clean on the
first try. Lesson for future debugging: if one game keeps failing after every
other game succeeds with the same fix, suspect prefix corruption (especially
a prefix that was manually poked at) before chasing a new script bug.

## 11. "Worms 2 isn't configured" turned out to mean *every* Wine game wasn't

A report that a handful of games — Worms 2 among them — never got a Wine
prefix or dependency check, no matter how many times `patch` ran. The
registry showed `unknown_prefix` with an empty `wine_prefix`/`runner` for
every single Wine-engine title, not just the reported ones (the DOSBox/
ScummVM titles were fine, since they don't need Heroic's Wine config at all).
Cause: Heroic was installed via Flatpak — which this script's own `setup`
does by default — and a Flatpak app's config lives at
`~/.var/app/com.heroicgameslauncher.hgl/config/heroic`, sandboxed away from
the `~/.config/heroic` path the script had hardcoded. `find_heroic_config`
was silently looking in a directory that simply didn't exist, so every Wine
game fell back to "no prefix on record" — indistinguishable from a game
that's never been launched. Fix: `detect_heroic_config_dir()` checks the
native, Flatpak, and Snap paths and picks whichever one actually has
Heroic's GOG install list (see [Heroic config
auto-detection](how-it-works.md#heroic-config-auto-detection)). One config-detection bug
posing as N separate "this game won't configure" reports — worth remembering
that a symptom reported on one item can be a total failure that just hasn't
been reported on the others yet.

## 12. Some GOG Linux installs have no manifest at all

A `Constructor` install kept reporting `missing_exe` despite the executable
clearly sitting right there in `data/GAME.EXE`. Cause: it was installed via
GOG's old native Linux `.sh` installer format, which predates the
`goggame-<id>.info` manifest convention — there was no manifest to read a
primary executable from at all, so the engine detection fell through to its
`wine` default and went looking for a Windows `.exe` path that was never
recorded anywhere. These installs ship their own bundled DOSBox/ScummVM
binaries plus a `start.sh` launcher and need neither Wine nor a system
emulator package. Fix: a new `native` engine, detected by an executable
`start.sh` when no manifest is present.

## 13. Worms 2 was still unplayable after every fix above — `GOGLauncher.exe` itself is broken under Wine

Even with its Wine prefix, dependencies, and Heroic config path all correct,
launching Worms 2 just hung forever: no window, no error, 0% CPU, indefinitely.
Tracing the process tree down to Wine's own `start.exe` helper revealed the
actual argument it had been handed: `ARMAG.WMV#BANDIT.WMV#...#frontend.exe` —
a literal, unparsed config value. GOG's generic `GOGLauncher.exe` (the
manifest's primary launch task) plays a sequence of intro movies via
`ShellExecute` before handing off to the game's real menu (`frontend.exe`);
under Wine, with no registered `.wmv` handler, that `ShellExecute` call never
resolves to anything and just hangs — forever, silently, with the process
otherwise fully alive. Fix: `is_known_broken_launcher()` flags
`GOGLauncher.exe` specifically, `find_launcher_override()` looks for the
`frontend.exe` it would have handed off to, and `apply_launcher_override()`
retargets it (see finding #16 for exactly how). Verified by launching
`frontend.exe` directly and confirming a real, titled `Worms2` window appears
in the X11 tree, versus zero window and zero CPU activity for `GOGLauncher.exe`.

## 14. Even with the right executable, Worms 2 rendered nothing — needed the cnc-ddraw shim after all

With `GOGLauncher.exe` bypassed, `frontend.exe` launched and ran (real CPU
usage, Wine's `x11drv` visibly initializing) but still produced no visible
window for a long stretch — a second, independent issue layered under the
first. `frontend.exe` is a classic DirectDraw app, and Wine's own DirectDraw
implementation couldn't drive it — exactly the failure mode `setup`'s own
`download_retro_fixes` step already names Worms 2 as an example of, but the
fix (`ddraw.dll`/`ddraw.ini` from
[cnc-ddraw](https://github.com/FunkyFr3sh/cnc-ddraw)) was only ever a manual
README tip, never actually applied anywhere. Fix: a short, explicit,
GOG-id-keyed `NEEDS_CNC_DDRAW` table (seeded with Worms 2, confirmed by
testing) that `patch` uses to copy `cnc-ddraw`'s `ddraw.dll` straight into a
game's own install folder — Windows' DLL search order picks up a same-folder
DLL ahead of any system one. Deliberately a curated, confirmed-only list
rather than an inferred one: forcing this shim onto a game that already
renders fine on its own risks breaking it instead. Verified the same way as
above — a real `Worms2` window (642×437) only appeared in the X11 window tree
once both this and the launcher-override fix were in place.

## 15. The concurrency lock could get stuck forever after a completely successful run

While testing the fixes above, a *second* `patch` invocation refused to start
with "another instance is already running" — immediately after the first one
had logged success and exited cleanly. Cause: `acquire_lock()`'s `flock` is
tied to an open file descriptor (200), and every `wine`/`winetricks` call this
script makes inherits that fd across fork/exec by default. Most of those
child processes exit long before the script does, but not all — Wine's own
long-lived per-prefix services (`services.exe`, `winedevice.exe`, ...) and,
worse, `vc_redist.x86.exe`'s WiX/Burn installer (which relaunches itself as a
separate *elevated* worker process) can keep running well after winetricks
itself has returned success. flock's lock is held by the open file
description, not by any one PID, so a single leaked child — one `patch` run
of `vcrun2019` was enough — pins the lock forever, and every later
`scan`/`verify`/`patch`/`doctor` invocation fails immediately, having done
nothing, with no indication *why*. Fix: every external `wine`/`winetricks`/
`wineserver` call now closes its copy of fd 200 (`200>&-`) before exec'ing,
so only this script's own process ever holds the lock — exactly as the
"held for the process's lifetime" design already intended.

!!! success "Gone for good in the Python port"
    Python opens file descriptors non-inheritable by default (PEP 446) and
    `subprocess` closes every other descriptor on exec, so no child can ever
    hold the lock again. There's a regression test that starts a long-lived
    child while holding the lock and proves a new instance can still acquire it
    the moment the parent lets go.

## 16. The launcher-override fix (#13) didn't actually survive a real Heroic launch

The very first version of the fix worked perfectly in isolated testing —
write Heroic's `targetExe` setting, watch `frontend.exe` render a real window
— and then completely failed the moment the *user* tried launching Worms 2
from an already-running Heroic: `targetExe` came back `null` in the config
file, and the launch hung on `GOGLauncher.exe` exactly as before. Cause:
Heroic keeps its own in-memory copy of every game's settings for as long as
it's running, and rewrites the whole per-game config file *from that memory*
on ordinary activity like a launch attempt — it never loaded our
externally-written value in the first place, so the next thing it did was
overwrite it back to empty. Any fix that only touches a config file Heroic
also owns is fighting a process that can undo it at any moment.

The durable alternative: `gogdl launch` (Heroic's own GOG backend) resolves
the primary executable from `goggame-<id>.info`'s manifest fresh, every
single launch, whenever no override is active — confirmed directly with
`gogdl import <path>`, which echoes back the *current* manifest's resolved
task, independent of Heroic's process state entirely. `installed.json`'s own
`executable` field being permanently blank was the tell that nothing caches
a resolved path elsewhere. Fix: `apply_launcher_override()` now edits the
manifest's primary `FileTask` directly (backing up the original once, as
`<manifest>.orig`) as the real fix, and still writes `targetExe` too as a
harmless secondary attempt — but the manifest edit is what actually matters,
and it has the useful side effect of making the fix self-idempotent: the
next `scan` reads the already-corrected manifest and simply stops detecting
a broken launcher at all, no separate "is this already fixed?" check needed.

## 17. A game that crashes instantly on launch — missing 32-bit media codecs

With its Wine prefix, dependencies, and executable all correct, Worms Forts:
Under Siege still crashed the instant it launched — real CPU activity this
time (not a hang), then gone. Heroic's `WINEDEBUG=+fixme` alone hid the
actual cause; re-running with a full crash dump captured it: `wine:
Unhandled page fault on write access ... in msvcrt`, with a backtrace one
level up showing the real culprits — `quartz` (Wine's DirectShow pipeline)
calling into `winegstreamer` (Wine's GStreamer-based media backend) right
before the fault. The tell had been sitting in the log the whole time,
scrolled past: hundreds of lines of `GStreamer-WARNING: Failed to load
plugin ... wrong ELF class: ELFCLASS64` — every single bundled GStreamer
plugin on the system is 64-bit, and this is a 32-bit WoW64 Wine process that
can't load any of them at all. With zero working plugins, `winegstreamer`
doesn't fail gracefully on the game's intro video — it segfaults. Fix:
`setup` now also installs the `:i386` GStreamer plugin packages (`base`,
`good`, `bad`, `ugly`, `libav`) Ubuntu doesn't pull in by default, and
`verify`/`doctor` warn once, system-wide, if they're still missing — the same
fix applies to *any* game with a DirectShow FMV intro, not just this one, so
it's checked independently of any single game's dependency list. The new
`diagnose` command (see [Diagnosing crashes](diagnosing-crashes.md)) turns the specific
`grep -A20 "Backtrace:"` investigation that found this into a permanent,
reusable capability instead of a one-off debugging session.

## 18. The GStreamer fix (#17) wasn't the whole story — Proton's own bundled plugins were the real problem

Installing the 32-bit GStreamer packages fixed the `ELFCLASS64` warnings for
*those* plugins, but Worms Forts: Under Siege still crashed identically
afterward, same faulting address and everything. Re-running with
`GST_DEBUG=3` showed why: `quartz` doesn't use the system's GStreamer install
at all here — it's loading `winegstreamer`'s plugins from *Proton's own
bundled* `files/lib/i386-linux-gnu/gstreamer-1.0/`, and Proton's own launch
script sets `GST_PLUGIN_SYSTEM_PATH_1_0` with a plain assignment
(`self.env["GST_PLUGIN_SYSTEM_PATH_1_0"] = ...`), not an append — so it
unconditionally overwrites anything already in the environment, meaning
there was never a way to point it at the system's (correctly working) i386
plugins from outside Proton's own launch code at all. Digging into *why*
Proton's own bundled plugin failed anyway: `libgstlibav.so` (the actual MPEG
decoder, needed for this game's `.mpg` FMVs) requires `libvpx.so.9` and
`libgsttheora.so` requires `libtheoradec.so.1` — sonames Ubuntu 26.04 no
longer packages at all, having moved to incompatible `.so.12`/`.so.2`
versions. This specific Proton build (`Proton-CachyOS-latest`, which
self-identifies as "a testing version containing experimental patches") was
built against codec library versions that no longer exist in current Ubuntu
repos, and no `apt install` can conjure a soname the archive doesn't carry.

The pragmatic fix, and the same one many GOG games of this era expose as an
in-game "skip intro" setting that this one doesn't: move the video files
themselves out of the way, so DirectShow has nothing to open and the crash
path is never entered at all. Confirmed by testing in stages — moved the
`.mpg` files aside manually first (crash gone, real fullscreen window,
stable for 25+ seconds of active gameplay-level CPU use), restored them, then
had `patch` do the same move itself before re-confirming clean from a
genuinely fresh state. Fix: `DISABLE_FMV_GLOB`, the same confirmed-only,
GOG-id-keyed pattern as `NEEDS_CNC_DDRAW` and `KNOWN_BROKEN_LAUNCHERS`, moves
a game's crash-triggering video files into a same-directory
`gog-companion-disabled` backup folder — reversible, and easy to restore if
a future Proton/Wine-GE build ever ships codec libraries this game actually
needs.

## 19. `diagnose` itself died on a log full of someone else's exception

*Found while porting to Python.* Running `diagnose` on Worms 2 printed
"Diagnosing: Worms 2" and then exited with status 1, silently. The launch log
did contain `Unhandled exception`, but not from the game: Proton ships
**Xalia**, a .NET accessibility helper, and it logs
`Unhandled exception in Xalia:` with a managed stack trace when it trips over a
window handle. The bash version took that as a Wine crash, looked for a
`Backtrace:` section that wasn't there, and its `grep` matching nothing was a
non-zero exit under `set -e`, which killed the whole script mid-loop. Every
game after it was never diagnosed.

Fix: a crash is now Wine's own `wine: Unhandled ...` / `Unhandled exception:`
line (note the colon), never an `Unhandled exception in <something>`; and
nothing in a parse can abort the run any more. Both cases are regression
tests.
