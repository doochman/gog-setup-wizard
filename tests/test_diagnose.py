from gog_companion.diagnose import (
    backtrace_modules,
    crash_module_hint,
    diagnose_games,
    diagnose_log,
)
from gog_companion.scanner import scan_games

CRASH = """\
0024:fixme:ntdll:NtQuerySystemInformation info_class SYSTEM_PERFORMANCE_INFORMATION
wine: Unhandled page fault on write access to 00000000 at address 7BC4F2A1 (thread 0024), starting debugger...
Unhandled exception: page fault on write access to 0x00000000 in 32-bit code (0x7bc4f2a1).
Backtrace:
=>0 0x7bc4f2a1 memcpy+0x41() in msvcrt (0x0032fd40)
  1 0x6a1b2c3d in quartz (0x0032fd80)
  2 0x6a1b2c3d in winegstreamer (0x0032fd90)
"""

XALIA = """\
gamemodeauto: dlopen failed - libgamemode.so: cannot open shared object file
Unhandled exception in Xalia:
System.ComponentModel.Win32Exception (0x80004005): Invalid window handle.
  at Xalia.Win32.HwndListViewProvider.GetViewAsync () [0x000dd] in <295968b5>:0
"""


def test_backtrace_modules():
    assert backtrace_modules(CRASH) == ["msvcrt", "quartz", "winegstreamer"]
    assert backtrace_modules("no trace") == []


def test_msvcrt_is_never_the_answer():
    assert crash_module_hint("msvcrt") == ""
    assert "C/C++ runtime" in crash_module_hint("msvcr100")
    assert "C/C++ runtime" in crash_module_hint("msvcp140")


def test_hints_cover_known_modules():
    assert "DirectShow" in crash_module_hint("Quartz")
    assert "Direct3D" in crash_module_hint("d3d9")
    assert "DXVK" in crash_module_hint("dxvk_d3d11")  # specific beats generic d3d*
    assert "VKD3D" in crash_module_hint("vkd3d-proton")
    assert "XAudio" in crash_module_hint("xaudio2_7")
    assert crash_module_hint("kernel32") == ""


def test_known_crash(tmp_path):
    log = tmp_path / "launch.log"
    log.write_text(CRASH)
    d = diagnose_log(log, prog="gogc")
    assert d.kind == "crash_known"
    assert d.module == "quartz"  # skipped the generic msvcrt leaf frame
    assert "gogc setup" in d.cause


def test_xalia_exception_is_not_a_game_crash(tmp_path):
    # Regression: the bash version treated this as a crash, found no
    # backtrace, and exited 1 silently under `set -e`.
    log = tmp_path / "launch.log"
    log.write_text(XALIA)
    assert diagnose_log(log).kind == "clean"


def test_unknown_crash_and_never_launched(tmp_path):
    log = tmp_path / "launch.log"
    log.write_text("Unhandled exception: page fault\nBacktrace:\n=>0 0x1 in mystery (0x2)\n")
    assert diagnose_log(log).kind == "crash_unknown"
    assert diagnose_log(tmp_path / "missing.log").kind == "never_launched"


def test_diagnose_games_end_to_end(world):
    world.add_game("1", "Crashy", prefix=True)
    world.add_game("2", "Fresh", prefix=True)
    world.add_game("3", "Dos", "DOSBOX\\dosbox.exe")
    world.write_launch_log("1", CRASH)
    ctx = world.ctx()
    reg = world.registry()
    scan_games(ctx, reg)
    diagnose_games(ctx, reg)
    out = world.output
    assert "crashed inside Wine (quartz)" in out
    assert "Never launched from Heroic" in out
    assert "Diagnosing: Dos" not in out  # DOSBox titles never touch Wine
