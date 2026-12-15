---
title: Home
hide:
  - navigation
  - toc
---

<h1 class="sr-only">GOG Companion for Heroic</h1>

<div class="crt">
<div class="crt-screen">
<pre class="crt-logo" aria-hidden="true"><span class="g"> ██████╗  ██████╗  ██████╗ </span>   ██████╗ ██████╗ ███╗   ███╗██████╗  █████╗ ███╗   ██╗██╗ ██████╗ ███╗   ██╗
<span class="g">██╔════╝ ██╔═══██╗██╔════╝ </span>  ██╔════╝██╔═══██╗████╗ ████║██╔══██╗██╔══██╗████╗  ██║██║██╔═══██╗████╗  ██║
<span class="g">██║  ███╗██║   ██║██║  ███╗</span>  ██║     ██║   ██║██╔████╔██║██████╔╝███████║██╔██╗ ██║██║██║   ██║██╔██╗ ██║
<span class="g">██║   ██║██║   ██║██║   ██║</span>  ██║     ██║   ██║██║╚██╔╝██║██╔═══╝ ██╔══██║██║╚██╗██║██║██║   ██║██║╚██╗██║
<span class="g">╚██████╔╝╚██████╔╝╚██████╔╝</span>  ╚██████╗╚██████╔╝██║ ╚═╝ ██║██║     ██║  ██║██║ ╚████║██║╚██████╔╝██║ ╚████║
<span class="g"> ╚═════╝  ╚═════╝  ╚═════╝ </span>   ╚═════╝ ╚═════╝ ╚═╝     ╚═╝╚═╝     ╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝</pre>
<span class="crt-title" aria-hidden="true">GOG COMPANION</span>
<p class="crt-tagline">Your GOG library, <strong>actually running</strong> on Linux. A doctor, a patcher and a crash explainer for the Heroic Games Launcher.</p>
<div class="term" data-demo aria-label="A recorded gog-companion patch session"></div>
</div>
<span class="crt-hint" aria-hidden="true">↑↑↓↓←→←→BA</span>
</div>

<div class="hiscore">
<div><span class="n" data-count="52">52</span><span class="l">GAMES IN THE<br>TEST LIBRARY</span></div>
<div><span class="n" data-count="36" data-suffix="+">36+</span><span class="l">NOW FULLY<br>WORKING</span></div>
<div><span class="n" data-count="19">19</span><span class="l">UNDOCUMENTED<br>BUGS SLAIN</span></div>
<div><span class="n" data-count="0">0</span><span class="l">RUNTIME<br>DEPENDENCIES</span></div>
</div>

<div class="press-start">
<a class="md-button md-button--primary" href="getting-started/">▶ PRESS START</a>
<a class="md-button" href="bestiary/">👾 MEET THE MONSTERS</a>
</div>

```console
$ pipx install gog-companion
$ gog-companion patch
```

## Insert coin

Heroic is a great launcher. But when a twenty-year-old Windows game won't
start under Proton, Heroic shows you a spinner and nothing else. The answer is
always *somewhere*: a missing 32-bit codec, a winetricks verb that silently
failed, a GOG launcher shim that hangs forever under Wine. Finding it means
reading Wine logs at 1am.

GOG Companion has already read them. It was built against a real 52-game
library, taking it from **0 games verified to 36+ fully working**, and every
bug it met along the way became a fix in the code, a
[field note](field-notes.md) in these docs, and a monster in the
[bestiary](bestiary.md).

<div class="grid cards" markdown>

-   :material-stethoscope:{ .lg .middle } **KNOWS WHAT'S BROKEN**

    ---

    Reads Heroic's own config (native, Flatpak or Snap) and classifies every
    game: Wine/Proton, DOSBox, ScummVM or native Linux. One table shows
    what's ready and what to do next.

    [:octicons-arrow-right-24: How it works](how-it-works.md)

-   :material-wrench:{ .lg .middle } **FIXES IT FOR YOU**

    ---

    Builds missing Wine prefixes with the *exact* Proton build Heroic picked,
    installs the redistributables old games need, and applies confirmed
    per-game fixes. Every one of them is undoable.

    [:octicons-arrow-right-24: Per-game fixes](per-game-fixes.md)

-   :material-bug-check:{ .lg .middle } **EXPLAINS CRASHES**

    ---

    `diagnose` walks Wine's crash backtrace and gives you the likely cause in
    one sentence, instead of four thousand lines of `fixme:`.

    [:octicons-arrow-right-24: Diagnosing crashes](diagnosing-crashes.md)

-   :material-skull-crossbones:{ .lg .middle } **SHOWS ITS WORK**

    ---

    Nineteen undocumented Wine, Proton and Heroic failure modes, hunted down
    and written up. Worth reading even if you never install this.

    [:octicons-arrow-right-24: Field notes](field-notes.md)

</div>

## Choose your class

=== "🧙 Fresh install"

    New machine, nothing set up yet. You'll want everything.

    ```bash
    pipx install gog-companion
    gog-companion setup     # Wine, winetricks, DOSBox, ScummVM, 32-bit libs, Heroic (Debian/Ubuntu)
    # ...open Heroic, log in to GOG, install some games...
    gog-companion patch     # make as many of them launchable as possible
    ```

=== "🛡️ Veteran"

    Heroic is already set up and you have a library.

    ```bash
    pipx install gog-companion
    gog-companion doctor    # read-only: what's ready, what isn't, and why
    gog-companion patch     # fix everything it safely can
    ```

=== "🗡️ Boss fight"

    One particular game won't start, and it's personal now.

    ```bash
    gog-companion diagnose --only "worms forts"   # why did it crash?
    gog-companion patch --only "worms forts"      # fix just this one
    ```

## Status effects

Every game in your library is in one of these states. `list` shows them all;
`patch` fixes most of them.

| Status | Means | Cure |
|---|---|---|
| <span class="st st-ok">ok</span> | Ready to launch | Press play |
| <span class="st st-warn">needs_deps</span> | Missing components or a known per-game fix | `patch` |
| <span class="st st-bad">missing_prefix</span> | Heroic picked a prefix path, but it doesn't exist yet | `patch` |
| <span class="st st-bad">broken_launcher</span> | Starts through a launcher that hangs under Wine | `patch` |
| <span class="st st-bad">missing_exe</span> | The game's executable is gone | Repair in Heroic |
| <span class="st st-meh">unknown_prefix</span> | Heroic has no prefix on record yet | Launch once in Heroic |
| <span class="st st-meh">unverified</span> | Scanned, not checked yet | `doctor` |

<div class="press-start">
<a class="md-button md-button--primary" href="getting-started/">▶ PRESS START</a>
<a class="md-button" href="commands/">📜 COMMAND REFERENCE</a>
</div>
