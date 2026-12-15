"""``setup``: install everything a Debian/Ubuntu box needs to run a GOG library."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import urllib.request
import zipfile
from collections.abc import Sequence

from gog_companion import __version__
from gog_companion.context import Context

APT_PACKAGES: tuple[str, ...] = (
    "software-properties-common",
    "wget",
    "curl",
    "git",
    "p7zip-full",
    "unzip",
    "cabextract",
    "zenity",
    # 32-bit graphics + audio
    "mesa-vulkan-drivers",
    "mesa-vulkan-drivers:i386",
    "libgl1-mesa-dri:i386",
    "libgl1:i386",
    "libvulkan1",
    "libvulkan1:i386",
    "libasound2-plugins:i386",
    "libpulse0:i386",
    # 32-bit GStreamer: Wine's DirectShow backend runs as a 32-bit WoW64 process and
    # can't load 64-bit plugins; without these, FMV intros segfault (field note #17).
    "libgstreamer1.0-0:i386",
    "gstreamer1.0-plugins-base:i386",
    "gstreamer1.0-plugins-good:i386",
    "gstreamer1.0-plugins-bad:i386",
    "gstreamer1.0-plugins-ugly:i386",
    "gstreamer1.0-libav:i386",
    "gamemode",
    "mangohud",
    "flatpak",
)

#: Field note #8: vc_redist.x86.exe needs the *i386* gnutls (name varies by release).
GNUTLS_I386 = ("libgnutls30t64:i386", "libgnutls30:i386")

FLATHUB_REPO = "https://dl.flathub.org/repo/flathub.flatpakrepo"
HEROIC_FLATPAK = "com.heroicgameslauncher.hgl"
LUTRIS_FLATPAK = "net.lutris.Lutris"
PROTONUP_FLATPAK = "net.davidotek.pupgui2"
CNC_DDRAW_API = "https://api.github.com/repos/FunkyFr3sh/cnc-ddraw/releases/latest"


class SetupError(RuntimeError):
    pass


def _run(cmd: Sequence[str], *, quiet: bool = False) -> bool:
    kw = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL} if quiet else {}
    try:
        return subprocess.run(list(cmd), check=False, **kw).returncode == 0
    except FileNotFoundError:
        return False


def _must(cmd: Sequence[str], what: str) -> None:
    if not _run(cmd):
        raise SetupError(f"{what} failed: {' '.join(cmd)}")


def apt_install(*pkgs: str, quiet: bool = False) -> bool:
    return _run(["sudo", "apt-get", "install", "-y", *pkgs], quiet=quiet)


def flathub_ok() -> bool:
    # A single-branch ref: org.freedesktop.Platform has several branches and
    # gives a false negative here (field note #5).
    return _run(["flatpak", "remote-info", "flathub", HEROIC_FLATPAK], quiet=True)


def setup_flathub(ctx: Context) -> bool:
    con = ctx.console
    con.info("Configuring Flatpak and Flathub repository...")
    _run(["flatpak", "remote-add", "--if-not-exists", "flathub", FLATHUB_REPO], quiet=True)
    if not flathub_ok():
        # A pre-existing remote with the wrong URL or a missing GPG key makes
        # --if-not-exists silently keep the broken config forever (field note #5).
        con.warn("Flathub repo looks broken (wrong URL or missing GPG key); repairing...")
        _run(["sudo", "flatpak", "remote-delete", "flathub", "--force"], quiet=True)
        _run(["sudo", "flatpak", "remote-add", "flathub", FLATHUB_REPO])
    if flathub_ok():
        con.success("Flathub configured.")
        return True
    con.warn(
        "Could not verify Flathub after repair. Heroic/Lutris/ProtonUp-Qt installs will be skipped."
    )
    con.info(f"  Next step: check your internet connection, then re-run '{ctx.prog} setup'.")
    return False


def flatpak_install(ctx: Context, app: str, label: str) -> None:
    if _run(["flatpak", "install", "-y", "flathub", app]):
        ctx.console.success(f"{label} installed.")
    else:
        ctx.console.warn(f"{label} install failed; try 'flatpak install flathub {app}' manually.")


def install_launchers(ctx: Context) -> None:
    con, s = ctx.console, ctx.console.s
    if ctx.assume_yes:
        con.info("Non-interactive mode: installing Heroic Games Launcher by default.")
        choice = "1"
    else:
        con.print()
        con.print(f"{s.yellow}Install game launchers via Flatpak?{s.reset}")
        con.print("  1) Heroic Games Launcher (GOG, Epic, Amazon)")
        con.print("  2) Lutris")
        con.print("  3) Both")
        con.print("  4) Skip")
        try:
            choice = input("Enter choice [1-4]: ").strip()
        except EOFError:
            choice = "4"
    if choice in ("1", "3"):
        flatpak_install(ctx, HEROIC_FLATPAK, "Heroic Games Launcher")
    if choice in ("2", "3"):
        flatpak_install(ctx, LUTRIS_FLATPAK, "Lutris")
    if choice not in ("1", "2", "3"):
        con.info("Skipping game launchers.")


def download_cnc_ddraw(ctx: Context) -> bool:
    con, dest = ctx.console, ctx.settings.cnc_ddraw_dir
    con.info("Downloading latest cnc-ddraw (fixes black-screen DirectDraw games like Worms 2)...")
    headers = {
        "User-Agent": f"gog-companion/{__version__}",
        "Accept": "application/vnd.github+json",
    }
    try:
        req = urllib.request.Request(CNC_DDRAW_API, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as r:
            release = json.load(r)
        url = next(
            a["browser_download_url"]
            for a in release.get("assets", [])
            if a.get("name") == "cnc-ddraw.zip"
        )
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
            payload = r.read()
        dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(payload)) as zf:
            for member in zf.infolist():
                target = (dest / member.filename).resolve()
                if not target.is_relative_to(dest.resolve()):
                    continue  # never extract outside dest
                zf.extract(member, dest)
    except (OSError, ValueError, StopIteration, zipfile.BadZipFile) as exc:
        con.warn(f"Could not fetch cnc-ddraw automatically ({exc.__class__.__name__}).")
        con.info(f"  Download it from https://github.com/FunkyFr3sh/cnc-ddraw/releases into {dest}")
        return False
    con.success(f"cnc-ddraw downloaded to: {dest}")
    con.info(f"  '{ctx.prog} patch' applies it automatically to games confirmed to need it.")
    return True


def run_system_setup(ctx: Context) -> None:
    con, s = ctx.console, ctx.console.s
    if not shutil.which("apt-get"):
        raise SetupError(
            "'setup' currently supports Debian/Ubuntu (apt) only. Every other command works "
            "on any distro: install Wine, winetricks, DOSBox, ScummVM and Heroic with your "
            "package manager, then run 'doctor'."
        )
    if not ctx.assume_yes:
        con.print(
            f"{s.yellow}This will install packages system-wide with sudo to optimize your system for GOG games.{s.reset}"
        )
        try:
            input("Press [Enter] to continue or Ctrl+C to abort...")
        except EOFError:
            raise SetupError("No terminal to confirm on; re-run with --yes.") from None

    con.info("Enabling 32-bit architecture (i386)...")
    _must(["sudo", "dpkg", "--add-architecture", "i386"], "Enabling i386")
    con.success("32-bit architecture enabled.")

    con.info("Updating package lists...")
    _must(["sudo", "apt-get", "update", "-y"], "apt-get update")

    con.info("Installing core gaming libraries and 32-bit graphics/sound/media drivers...")
    if not apt_install(*APT_PACKAGES):
        raise SetupError("Installing core packages failed (see apt's output above).")
    if not any(apt_install(p, quiet=True) for p in GNUTLS_I386):
        con.warn(
            "Could not install 32-bit libgnutls; some winetricks verbs may fail with encryption errors."
        )
    con.success("Core packages and 32-bit dependencies installed.")

    flathub = setup_flathub(ctx)

    con.info("Installing Wine and winetricks...")
    if not apt_install("wine", "winetricks"):
        raise SetupError("Installing wine/winetricks failed.")
    con.success("Wine/winetricks installed.")

    con.info("Installing native runners (DOSBox Staging, ScummVM)...")
    if apt_install("dosbox-staging", "scummvm", quiet=True) or apt_install("dosbox", "scummvm"):
        con.success("DOSBox & ScummVM installed.")
    else:
        con.warn("Could not install DOSBox/ScummVM.")

    if flathub:
        con.info("Installing ProtonUp-Qt (for Wine-GE, GE-Proton, Boxtron, ...)...")
        flatpak_install(ctx, PROTONUP_FLATPAK, "ProtonUp-Qt")
        install_launchers(ctx)
    else:
        con.warn("Skipping launcher and ProtonUp-Qt installs: Flathub isn't usable right now.")

    download_cnc_ddraw(ctx)


def print_next_steps(ctx: Context) -> None:
    con, s, p = ctx.console, ctx.console.s, ctx.prog
    con.print()
    con.hr(s.green)
    con.print(f"{s.green}{s.bold}  Setup complete!{s.reset}")
    con.hr(s.green)
    con.print(f"{s.bold}Next steps:{s.reset}")
    con.print(f"  {s.cyan}1.{s.reset} Open Heroic, log in to GOG and install a few games.")
    con.print(
        f"  {s.cyan}2.{s.reset} Optional: open ProtonUp-Qt and add GE-Proton / Wine-GE builds."
    )
    con.print(
        f"  {s.cyan}3.{s.reset} Run {s.bold}{p} patch{s.reset} to create prefixes, install redistributables and apply per-game fixes."
    )
    con.print(
        f'  {s.cyan}4.{s.reset} Something crashes? {s.bold}{p} diagnose --only "<game>"{s.reset} tells you why.'
    )
    con.print()
