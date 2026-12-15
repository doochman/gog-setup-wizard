---
hide:
  - navigation
---

# GOG Companion for Heroic

**Your GOG library, actually running on Linux.** A doctor, a patcher and a
crash explainer for the [Heroic Games Launcher](https://heroicgameslauncher.com/):
it reads Heroic's own config, finds every game that won't start, fixes what it
can automatically, and tells you in plain words what's wrong with the rest.

```console
$ pipx install gog-companion
$ gog-companion patch
```

```text
Your GOG Games
NAME                               READY   STATUS           RUNNER                 WINE PREFIX
──────────────────────────────────────────────────────────────────────────────────────────
Beneath a Steel Sky                YES     ok               scummvm (native)       n/a
Betrayal at Krondor                YES     ok               dosbox (native)        n/a
Caesar 3                           YES     ok               Proton-CachyOS-latest  …/Prefixes/Caesar 3
Commandos 2 - Men of Courage       YES     ok               Proton-CachyOS-latest  …/Commandos 2 - Men of Courage
Worms 2                            YES     ok               Proton-CachyOS-latest  …/Heroic/Prefixes/Worms 2
Worms Forts - Under Siege          no      needs_deps       Proton-CachyOS-latest  …/Prefixes/Worms Forts - Under Siege

──────────────────────────────────────────────────────────────────────────────────────────
Progress: █████████████████████████░░░░░ 83% (5/6 ready to launch)

What's next:
  • 1 game(s) just need dependencies or a confirmed fix → run gog-companion patch
```

## Why this exists

Heroic is a great launcher. But when a twenty-year-old Windows game won't
start under Proton, Heroic shows you a spinner and nothing else. The answer is
always *somewhere*: a missing 32-bit codec, a winetricks verb that silently
failed, a GOG launcher shim that hangs forever under Wine. Finding it means
reading Wine logs at midnight.

GOG Companion has already read them. It was built against a real 52-game
library, from **0 games verified to 36+ fully working**, and every bug it hit
along the way became a fix in the code and a [field note](field-notes.md) in
these docs.

<div class="grid cards" markdown>

-   :material-stethoscope:{ .lg .middle } **Knows what's broken**

    ---

    Scans your library, reads Heroic's per-game config (native, Flatpak or
    Snap), and classifies every game: Wine/Proton, DOSBox, ScummVM or native
    Linux. One table shows what's ready and what to do next.

    [:octicons-arrow-right-24: How it works](how-it-works.md)

-   :material-wrench:{ .lg .middle } **Fixes it for you**

    ---

    Creates missing Wine prefixes with the *exact* Proton build Heroic picked,
    installs the redistributables games need, and applies confirmed per-game
    fixes, all undoable.

    [:octicons-arrow-right-24: Per-game fixes](per-game-fixes.md)

-   :material-bug-check:{ .lg .middle } **Explains crashes**

    ---

    `diagnose` reads Heroic's launch logs, walks Wine's crash backtrace, and
    tells you the likely cause in a sentence instead of a wall of `fixme:`.

    [:octicons-arrow-right-24: Diagnosing crashes](diagnosing-crashes.md)

-   :material-flask:{ .lg .middle } **Shows its work**

    ---

    Nineteen undocumented Wine/Proton/Heroic failure modes, reverse-engineered
    and written up. Worth reading even if you never install this.

    [:octicons-arrow-right-24: Field notes](field-notes.md)

</div>

## In 60 seconds

=== "First time on this machine"

    ```bash
    pipx install gog-companion
    gog-companion setup     # Wine, winetricks, DOSBox, ScummVM, 32-bit libs, Heroic (Debian/Ubuntu)
    # ...open Heroic, log in to GOG, install some games...
    gog-companion patch     # make as many of them launchable as possible
    ```

=== "Heroic already set up"

    ```bash
    pipx install gog-companion
    gog-companion doctor    # read-only: what's ready, what isn't, and why
    gog-companion patch     # fix everything it safely can
    ```

=== "One game won't start"

    ```bash
    gog-companion diagnose --only "worms forts"
    gog-companion patch --only "worms forts"
    ```

[Get started :material-arrow-right:](getting-started.md){ .md-button .md-button--primary }
[Command reference](commands.md){ .md-button }
