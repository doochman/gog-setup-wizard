# Troubleshooting & FAQ

## Every Wine game says `unknown_prefix`

GOG Companion can't see the config Heroic is actually using. Check the line
`scan` prints:

```text
→ Using Heroic config: /home/me/.var/app/com.heroicgameslauncher.hgl/config/heroic (flatpak)
```

If that isn't where your Heroic lives, point at it:

```bash
gog-companion doctor --heroic-config-dir /path/to/heroic
```

If it *is* right, launch one of the games in Heroic once: Heroic only writes a
prefix path for a game after its first launch or a visit to its settings page.

## `patch` says "Don't know how to auto-create this prefix (runner: wine)"

Prefix creation needs a **Proton** runner, which is what Heroic uses for GOG
games by default. For a game set to plain Wine, launch it once from Heroic and
Heroic creates the prefix itself; then `patch` installs components into it.

## A winetricks component keeps failing

1. Look at what winetricks actually said: `gog-companion logs -n 200`.
2. `failed to load libgnutls` → run `gog-companion setup` (installs 32-bit
   gnutls, [#8](field-notes.md#8-vc_redistx86exe-exits-with-status-102-missing-32-bit-libgnutls)).
3. If **one** game fails where every other game succeeds, suspect a corrupted
   prefix ([#10](field-notes.md#10-one-prefix-stayed-broken-even-with-every-fix-above-it-was-corrupted-not-cursed)):
   move it aside and let `patch` build a fresh one.

    ```bash
    mv ~/Games/Heroic/Prefixes/"Game Name" ~/Games/Heroic/Prefixes/"Game Name.bak"
    gog-companion patch --only "game name"
    ```

## "Another gog-companion instance is already running"

Another `scan`, `verify`, `patch`, `doctor` or `restore` really is running,
perhaps a background `patch`. Check with `pgrep -af gog-companion`. The lock is
released the moment that process exits, even if it crashes, so there's never a
stale lock file to delete.

## A game is `ok` but still won't start

`ok` means everything GOG Companion checks is in place. Next steps:

1. `gog-companion diagnose --only "<game>"` after a failed launch.
2. Try a different Proton build: GE-Proton from ProtonUp-Qt, set per game in
   Heroic.
3. Look the game up on [ProtonDB](https://www.protondb.com/) and the
   [PCGamingWiki](https://www.pcgamingwiki.com/).
4. If you find the fix, [tell us](contributing.md), so it can become a per-game fix.

## Is it safe to run `patch` while Heroic is open?

Yes, but **don't run it while a game is playing**. Installing components shuts
down that prefix's `wineserver` when it's done, which would close a game
running in the same prefix.

## Does it work on Steam Deck / Arch / Fedora?

Everything except `setup` works on any Linux distro: it only needs Python,
Heroic and (for `patch`) winetricks. `setup` uses `apt`, so it's Debian/Ubuntu
only; on other distros install the same packages yourself (see
[Getting started](getting-started.md#1-set-up-the-system-once)).

## Does it change my games?

Only `patch`, and only through the documented, reversible
[per-game fixes](per-game-fixes.md). Prefixes it creates live where Heroic
expects them. `doctor`, `list`, `diagnose` and `logs` never modify your games.

## Where's the old `gog-setup.sh`?

In [`legacy/`](https://github.com/doochman/gog-setup-wizard/tree/main/legacy),
for reference. The Python package does everything it did (same commands, same
options, same registry), and is the version being maintained.
