# Diagnosing crashes

"It starts and then instantly crashes" is the least useful bug report there is,
and the most common one for any Wine game, because Heroic doesn't show *why*
in its UI. The reason is all there in Heroic's launch log, in Wine's own crash
backtrace, just not in a form anyone should have to read at 1am.

```console
$ gog-companion diagnose --only "worms forts"
→ Diagnosing: Worms Forts - Under Siege
⚠   Last launch crashed inside Wine (quartz).
→   Likely cause: Wine's DirectShow/media backend (FMV intro or cutscene video).
    Run 'gog-companion setup' to install 32-bit GStreamer plugins first. If it
    still crashes after that, the Proton build's bundled plugins may be missing
    a codec library current Ubuntu no longer ships (confirmed for Worms Forts:
    Under Siege); 'gog-companion patch' applies a per-game fix for titles where
    this is confirmed.
→   Full log: ~/.var/app/com.heroicgameslauncher.hgl/.local/state/Heroic/logs/games/1207659170_gog/launch.log
```

## What it reads

For each Wine game it opens the **most recent** launch log Heroic wrote
(`<state dir>/logs/games/<id>_gog/launch.log`) and looks for a real Wine
crash, which looks like this:

```text
wine: Unhandled page fault on write access to 00000000 at address 7BC4F2A1 (thread 0024), starting debugger...
Unhandled exception: page fault on write access to 0x00000000 in 32-bit code (0x7bc4f2a1).
...
Backtrace:
=>0 0x7bc4f2a1 memcpy+0x41() in msvcrt (0x0032fd40)
  1 0x6a1b2c3d in quartz (0x0032fd80)
  2 0x6a1b2c3d in winegstreamer (0x0032fd90)
```

Then it walks the backtrace frame by frame and stops at the first module it
recognizes. `msvcrt` (Wine's built-in C runtime) is skipped on purpose: it's in
nearly every crash's top frame, because it's whatever last called `memcpy`,
and it never tells you anything. The real culprit is one or two frames below.

## Recognized crash signatures

| Crashing module | Likely cause | What to do |
|---|---|---|
| `winegstreamer`, `quartz` | An FMV intro or cutscene: Wine's DirectShow/GStreamer media path | `setup` (32-bit GStreamer). Still crashing: a per-game FMV fix, see [#18](field-notes.md#18-the-gstreamer-fix-17-wasnt-the-whole-story-protons-own-bundled-plugins-were-the-real-problem) |
| `dxvk*` | DXVK (D3D to Vulkan) itself crashed | Update the GPU driver, or turn off DXVK for this game in Heroic |
| `vkd3d*` | VKD3D (D3D12 to Vulkan) crashed | Try another Proton build via ProtonUp-Qt |
| `d3d9`, `d3d11`, `d3d12` | Direct3D | `patch` for redistributables, or try another Proton/Wine-GE build |
| `msvcp*`, `msvcr<N>`, `ucrtbase`, `vcruntime*` | A Microsoft C/C++ runtime | `patch` (re)installs `vcrun2019` |
| `xaudio*`, `xactengine*` | XAudio2/XACT audio | `patch` (re)installs `xact` / `xact_x64` |

## What the other results mean

**"Never launched from Heroic yet"**
:   There's no launch log. Launch it from Heroic once, then run `diagnose` again.

**"Last launch log shows no Wine-level crash"**
:   The game didn't crash inside Wine. If it shows no window at all, it may be
    *hanging* instead. Check `ps aux | grep -i wine` for a live process using
    no CPU. That's how the
    [GOGLauncher.exe hang](field-notes.md#13-worms-2-was-still-unplayable-after-every-fix-above-goglauncherexe-itself-is-broken-under-wine)
    was found, and `verify` already catches that one.

**"Crashed, but the crashing module isn't a recognized pattern"**
:   A real crash, just not one with a known cause yet. Open the log it points
    at and read the module names under `Backtrace:`. If you work out the
    cause, please [add the signature](contributing.md#adding-a-crash-signature).

!!! info "Not every 'Unhandled exception' is your game"
    Proton ships **Xalia**, a .NET accessibility helper, which sometimes logs
    `Unhandled exception in Xalia:` with a managed stack trace. That's noise
    from a helper, not your game, and `diagnose` ignores it
    ([field note #19](field-notes.md#19-diagnose-itself-died-on-a-log-full-of-someone-elses-exception)).

## Going deeper by hand

Heroic launches with `WINEDEBUG=+fixme` by default, which hides most of what
you need. To capture more, add environment variables in Heroic's per-game
settings (*Advanced → Environment variables*):

| Variable | What it shows |
|---|---|
| `WINEDEBUG=+seh,+loaddll` | Exceptions, and every DLL as it loads (great for "missing DLL") |
| `GST_DEBUG=3` | GStreamer warnings: which plugins failed to load and why |
| `PROTON_LOG=1` | A full Proton log in `~/steam-<appid>.log` |
| `DXVK_HUD=full` | An on-screen DXVK overlay, to check whether DXVK is even active |

Then search the new log:

```bash
LOG=~/.var/app/com.heroicgameslauncher.hgl/.local/state/Heroic/logs/games/<id>_gog/launch.log
grep -n -A20 '^Backtrace:' "$LOG"
grep -n 'wrong ELF class\|not found\|err:' "$LOG" | head -50
```
