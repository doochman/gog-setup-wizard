# Getting started

## Requirements

- **Linux.** Every command except `setup` works on any distro.
- **Python 3.10+.** Already on every current distro.
- **Heroic Games Launcher**, with your GOG account added and at least one game
  installed. Native, AppImage, Flatpak and Snap installs are all detected
  automatically.
- For `setup` only: **Debian, Ubuntu or a derivative** (anything with `apt`),
  and a regular user account with `sudo` rights.

## Install

=== "pipx (recommended)"

    ```bash
    sudo apt install pipx    # if you don't have it yet
    pipx ensurepath
    pipx install gog-companion
    ```

    pipx gives the tool its own private environment and puts `gog-companion`
    on your `PATH`. On current Ubuntu and Debian, plain `pip install` into the
    system Python is blocked ([PEP 668](https://peps.python.org/pep-0668/)),
    and pipx is the intended way around that.

=== "uv"

    ```bash
    uv tool install gog-companion
    ```

=== "pip (in a virtualenv)"

    ```bash
    python3 -m venv ~/.venvs/gog && ~/.venvs/gog/bin/pip install gog-companion
    ~/.venvs/gog/bin/gog-companion --version
    ```

=== "From source"

    ```bash
    git clone https://github.com/doochman/gog-setup-wizard
    cd gog-setup-wizard
    pipx install .
    ```

Check it worked:

```console
$ gog-companion --version
gog-companion 1.0.0
```

!!! tip "Short name"
    The package also installs `gogc` as an alias: `gogc doctor` is the same
    as `gog-companion doctor`.

No runtime dependencies. The original bash script needed `jq`; this doesn't.

## Your first run

### 1. Set up the system (once)

```bash
gog-companion setup
```

This asks before it touches anything, then uses `sudo` to:

- enable 32-bit (i386) packages and install 32-bit graphics, audio **and media**
  libraries, including the 32-bit GStreamer plugins Wine needs for FMV intros
  ([why](field-notes.md#17-a-game-that-crashes-instantly-on-launch-missing-32-bit-media-codecs));
- install Wine, winetricks, DOSBox Staging (or DOSBox) and ScummVM;
- set up Flathub, repairing it if it's misconfigured
  ([why](field-notes.md#5-flathubs-summarygpg-errors)), and install Heroic
  and/or Lutris and ProtonUp-Qt;
- download [cnc-ddraw](https://github.com/FunkyFr3sh/cnc-ddraw) for classic
  DirectDraw games.

Add `--yes` to skip every prompt (it then installs Heroic as the launcher).

!!! note "Not on Debian/Ubuntu?"
    Install Wine, winetricks, DOSBox, ScummVM and Heroic with your own package
    manager (on Arch: `pacman -S wine winetricks dosbox scummvm lib32-gst-plugins-base lib32-gst-plugins-good`),
    then go straight to step 3. Everything else works the same.

### 2. Install games in Heroic

Open Heroic, log in to GOG, install a few games, and **launch each Windows game
once** if you can. That lets Heroic record which Proton build and prefix it
wants to use. (If you skip this, `patch` can still create prefixes for any game
Heroic has already assigned a Proton runner to.)

### 3. Check and fix

```bash
gog-companion doctor   # read-only health check
gog-companion patch    # apply every safe fix, then show the table again
```

`patch` can take a while the first time: winetricks downloads and installs real
redistributables into every prefix (`corefonts` alone can take two minutes). It
saves progress after every game, so you can stop it any time and re-run it
later, or leave it running in the background:

```bash
nohup gog-companion patch --yes >/dev/null 2>&1 &
gog-companion logs -n 50    # check progress whenever you like
```

### 4. Play

Games marked **YES** are ready: launch them from Heroic as usual. For anything
still marked `no`, the "What's next" list under the table says what to do. If a
game launches and then crashes:

```bash
gog-companion diagnose --only "<part of the game's name>"
```

## Upgrading

```bash
pipx upgrade gog-companion
```

Your registry, logs and settings live in `~/.config/gog-companion/` and carry
over between versions. Coming from the original `gog-setup.sh`? Same folder,
same format, nothing to migrate.

## Uninstalling

```bash
gog-companion restore --yes     # optional: undo per-game fixes first
pipx uninstall gog-companion
rm -rf ~/.config/gog-companion ~/GOG_Fixes
```

Wine prefixes belong to Heroic and stay where they are.
