---
title: Bestiary
description: Nineteen undocumented Wine, Proton, Heroic and distro bugs, catalogued as the monsters they are.
hide:
  - toc
---

# Bestiary

<span class="kicker">FIELD GUIDE TO THE WINE STACK</span>

Nineteen monsters stood between a 52-game GOG library and the **PLAY** button.
Each one was hunted down, studied, and beaten: here they are, with their
habitat, their attack, their weakness, and the loot they dropped. Every card
links to the full [field note](field-notes.md), with the real logs.

**Click a floor of the stack** to see who lives there. Clear every floor for
a reward.

<div class="habitat-map" role="group" aria-label="Filter monsters by layer">
<button type="button" data-layer="game"><span>🎮 The game itself <small>· manifests, launchers, ancient .exes</small></span><span class="count"></span></button>
<button type="button" data-layer="companion"><span>🧰 gog-companion <small>· yes, we had bugs too</small></span><span class="count"></span></button>
<button type="button" data-layer="heroic"><span>🦸 Heroic + gogdl <small>· the launcher and its GOG backend</small></span><span class="count"></span></button>
<button type="button" data-layer="proton"><span>⚗️ Proton <small>· Valve's Wine, with batteries</small></span><span class="count"></span></button>
<button type="button" data-layer="winetricks"><span>🪄 winetricks <small>· redistributables, verbs, checksums</small></span><span class="count"></span></button>
<button type="button" data-layer="wine"><span>🍷 Wine + prefixes <small>· wineserver, WoW64, DirectDraw</small></span><span class="count"></span></button>
<button type="button" data-layer="distro"><span>🐧 Your distro <small>· apt, Flatpak, i386 libraries, sonames</small></span><span class="count"></span></button>
<div class="layer-caption">▲ CLOSER TO THE GAME · CLOSER TO THE KERNEL ▼</div>
</div>

<div class="monsters">
<div class="monster " data-layer="distro">
<div class="head"><span class="sprite" aria-hidden="true">🗺️</span><div><span class="no">#01 · Your distro</span><h3 id="m1">The Misplaced Wineserver</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:35"></i> 35</div>
<dl><dt>ATTACK</dt><dd><code>warning: wineserver not found!</code> &mdash; then winetricks quietly does nothing at all.</dd><dt>WEAKNESS</dt><dd>Debian ships it at <code>/usr/lib/x86_64-linux-gnu/wine/wineserver</code>; find it ourselves and pass <code>WINESERVER=</code>.</dd><dt>LOOT</dt><dd>Every winetricks call actually runs</dd></dl>
<a class="lore" href="../field-notes/#1-winetricks-cant-find-wineserver-on-debianubuntu">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="proton">
<div class="head"><span class="sprite" aria-hidden="true">🖥️</span><div><span class="no">#02 · Proton</span><h3 id="m2">The Eternal Desktop</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:55"></i> 55</div>
<dl><dt>ATTACK</dt><dd><code>winetricks list-installed</code> hangs forever: <code>wineserver -w</code> waits on Proton's <code>explorer.exe /desktop</code>, which never exits.</dd><dt>WEAKNESS</dt><dd><code>wineserver -k</code> right after prefix creation, and a timeout on every call.</dd><dt>LOOT</dt><dd>Nothing hangs. Ever.</dd></dl>
<a class="lore" href="../field-notes/#2-protons-explorerexe-deadlocks-winetricks-list-installed">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="winetricks">
<div class="head"><span class="sprite" aria-hidden="true">🪞</span><div><span class="no">#03 · winetricks</span><h3 id="m3">The DLL Doppelgänger</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:60"></i> 60</div>
<dl><dt>ATTACK</dt><dd><code>Library shlwapi.dll not found</code>: system Wine loading inside a prefix built by Proton's Wine.</dd><dt>WEAKNESS</dt><dd>Point <code>WINE=</code> at the game's own Proton build, <code>files/bin/wine</code>.</dd><dt>LOOT</dt><dd>Real DLL loads</dd></dl>
<a class="lore" href="../field-notes/#3-system-wine-cant-run-programs-inside-a-proton-created-prefix">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="proton">
<div class="head"><span class="sprite" aria-hidden="true">🪆</span><div><span class="no">#04 · Proton</span><h3 id="m4">The Nested Prefix</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:40"></i> 40</div>
<dl><dt>ATTACK</dt><dd>Proton builds <code>pfx/drive_c</code>; Heroic expects <code>drive_c</code> at the top, with <code>pfx -&gt; .</code></dd><dt>WEAKNESS</dt><dd>Diffed byte for byte against a real Heroic prefix, then flatten to match.</dd><dt>LOOT</dt><dd>Prefixes Heroic can't tell apart from its own</dd></dl>
<a class="lore" href="../field-notes/#4-protons-prefix-layout-vs-heroics-layout">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="distro">
<div class="head"><span class="sprite" aria-hidden="true">📡</span><div><span class="no">#05 · Your distro</span><h3 id="m5">The Summaryless Remote</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:45"></i> 45</div>
<dl><dt>ATTACK</dt><dd><code>GPG verification enabled, but no summary found</code>, and <code>--if-not-exists</code> keeps the broken remote forever.</dd><dt>WEAKNESS</dt><dd>Probe a single-branch ref; if it fails, delete the remote and re-add the official one.</dd><dt>LOOT</dt><dd>A Flathub that works</dd></dl>
<a class="lore" href="../field-notes/#5-flathubs-summarygpg-errors">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="winetricks">
<div class="head"><span class="sprite" aria-hidden="true">👻</span><div><span class="no">#06 · winetricks</span><h3 id="m6">The Cold-Start Banshee</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:80"></i> 80</div>
<dl><dt>ATTACK</dt><dd><code>corefonts</code> fails at random: wineserver's startup banner gets captured as <code>%AppData%</code>.</dd><dt>WEAKNESS</dt><dd>Kill wineserver once per game, not between verbs, plus one immediate retry.</dd><dt>LOOT</dt><dd>Deterministic installs</dd></dl>
<a class="lore" href="../field-notes/#6-killing-wineserver-too-eagerly-causes-its-own-race">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="winetricks">
<div class="head"><span class="sprite" aria-hidden="true">👯</span><div><span class="no">#07 · winetricks</span><h3 id="m7">The Redistributable Twins</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:25"></i> 25</div>
<dl><dt>ATTACK</dt><dd><code>vcrun2019 conflicts with vcrun2015</code>, every single time.</dd><dt>WEAKNESS</dt><dd>Ask only for <code>vcrun2019</code> (a superset), and accept an existing <code>vcrun2015</code>.</dd><dt>LOOT</dt><dd>One less verb</dd></dl>
<a class="lore" href="../field-notes/#7-vcrun2019-failing-right-after-vcrun2015-succeeds">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="distro">
<div class="head"><span class="sprite" aria-hidden="true">🦎</span><div><span class="no">#08 · Your distro</span><h3 id="m8">The 32-bit Cryptid</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:50"></i> 50</div>
<dl><dt>ATTACK</dt><dd><code>vc_redist.x86.exe</code> exits 102: <code>failed to load libgnutls</code>. The 64-bit one is right there. Useless.</dd><dt>WEAKNESS</dt><dd>Install <code>libgnutls30t64:i386</code> (or <code>libgnutls30:i386</code> on older releases).</dd><dt>LOOT</dt><dd>Encryption, in 32 bits</dd></dl>
<a class="lore" href="../field-notes/#8-vc_redistx86exe-exits-with-status-102-missing-32-bit-libgnutls">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="winetricks">
<div class="head"><span class="sprite" aria-hidden="true">🎭</span><div><span class="no">#09 · winetricks</span><h3 id="m9">The Shapeshifting Installer</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:40"></i> 40</div>
<dl><dt>ATTACK</dt><dd><code>SHA256 mismatch!</code> Microsoft updated the &ldquo;latest&rdquo; redistributable in place.</dd><dt>WEAKNESS</dt><dd>Third attempt adds <code>--force</code>: still a genuine download, over HTTPS, from Microsoft.</dd><dt>LOOT</dt><dd>vcrun2019, installed</dd></dl>
<a class="lore" href="../field-notes/#9-microsoft-silently-updates-vc_redistx86exe-breaking-winetricks-pinned-checksum">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="wine">
<div class="head"><span class="sprite" aria-hidden="true">🧟</span><div><span class="no">#10 · Wine + prefixes</span><h3 id="m10">The Cursed Prefix</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:65"></i> 65</div>
<dl><dt>ATTACK</dt><dd>One game fails <code>vcrun2019</code> with status 102 while 51 others succeed with the same fix.</dd><dt>WEAKNESS</dt><dd>Not cursed, corrupted (by debugging). Move the prefix aside and let <code>patch</code> rebuild it.</dd><dt>LOOT</dt><dd>Rule of thumb: suspect the prefix first</dd></dl>
<a class="lore" href="../field-notes/#10-one-prefix-stayed-broken-even-with-every-fix-above-it-was-corrupted-not-cursed">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="heroic">
<div class="head"><span class="sprite" aria-hidden="true">📦</span><div><span class="no">#11 · Heroic + gogdl</span><h3 id="m11">The Sandbox Mimic</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:75"></i> 75</div>
<dl><dt>ATTACK</dt><dd>&ldquo;Worms 2 isn't configured&rdquo;. Actually: <em>every</em> Wine game is <code>unknown_prefix</code>.</dd><dt>WEAKNESS</dt><dd>Flatpak hides Heroic's config under <code>~/.var/app</code>. Check native, Flatpak and Snap; pick the live one.</dd><dt>LOOT</dt><dd>All 19 Wine games found at once</dd></dl>
<a class="lore" href="../field-notes/#11-worms-2-isnt-configured-turned-out-to-mean-every-wine-game-wasnt">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="game">
<div class="head"><span class="sprite" aria-hidden="true">🗿</span><div><span class="no">#12 · The game itself</span><h3 id="m12">The Manifestless Ancient</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:30"></i> 30</div>
<dl><dt>ATTACK</dt><dd><code>missing_exe</code>, while <code>data/GAME.EXE</code> sits right there.</dd><dt>WEAKNESS</dt><dd>Old <code>.sh</code> installers have no manifest. A new <code>native</code> engine, detected by <code>start.sh</code>.</dd><dt>LOOT</dt><dd>Constructor, playable</dd></dl>
<a class="lore" href="../field-notes/#12-some-gog-linux-installs-have-no-manifest-at-all">READ THE LORE ▶</a>
</div>
<div class="monster boss" data-layer="game">
<div class="head"><span class="sprite" aria-hidden="true">🌀</span><div><span class="no">#13 · The game itself</span><h3 id="m13">The Launcher That Never Launches</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:90"></i> 90</div>
<dl><dt>ATTACK</dt><dd>Hangs forever. No window, no error, 0% CPU. <code>start.exe</code> was handed <code>ARMAG.WMV#BANDIT.WMV#…#frontend.exe</code>.</dd><dt>WEAKNESS</dt><dd><code>GOGLauncher.exe</code> plays intro movies via <code>ShellExecute</code>, which Wine can't resolve. Go straight to <code>frontend.exe</code>.</dd><dt>LOOT</dt><dd>Worms 2, part one</dd></dl>
<a class="lore" href="../field-notes/#13-worms-2-was-still-unplayable-after-every-fix-above-goglauncherexe-itself-is-broken-under-wine">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="wine">
<div class="head"><span class="sprite" aria-hidden="true">🫥</span><div><span class="no">#14 · Wine + prefixes</span><h3 id="m14">The Invisible Window</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:70"></i> 70</div>
<dl><dt>ATTACK</dt><dd><code>frontend.exe</code> runs, burns CPU, draws nothing.</dd><dt>WEAKNESS</dt><dd><a href="https://github.com/FunkyFr3sh/cnc-ddraw">cnc-ddraw</a> in the game folder: DLL search order does the rest.</dd><dt>LOOT</dt><dd>A real 642&times;437 <code>Worms2</code> window</dd></dl>
<a class="lore" href="../field-notes/#14-even-with-the-right-executable-worms-2-rendered-nothing-needed-the-cnc-ddraw-shim-after-all">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="companion">
<div class="head"><span class="sprite" aria-hidden="true">🔒</span><div><span class="no">#15 · gog-companion</span><h3 id="m15">The Lingering Lock</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:70"></i> 70</div>
<dl><dt>ATTACK</dt><dd>&ldquo;Another instance is already running&rdquo; after a clean, successful run. Forever.</dd><dt>WEAKNESS</dt><dd>A long-lived Wine child inherited the <code>flock</code> fd. Bash: <code>200&gt;&amp;-</code>. Python: PEP&nbsp;446 makes it impossible.</dd><dt>LOOT</dt><dd>A lock that lets go</dd></dl>
<a class="lore" href="../field-notes/#15-the-concurrency-lock-could-get-stuck-forever-after-a-completely-successful-run">READ THE LORE ▶</a>
</div>
<div class="monster boss" data-layer="heroic">
<div class="head"><span class="sprite" aria-hidden="true">♻️</span><div><span class="no">#16 · Heroic + gogdl</span><h3 id="m16">The Config Clobberer</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:85"></i> 85</div>
<dl><dt>ATTACK</dt><dd>The launcher fix works in testing, then a running Heroic rewrites <code>targetExe</code> back to <code>null</code>.</dd><dt>WEAKNESS</dt><dd>Heroic saves settings from memory. Edit the manifest instead: gogdl re-reads it on every launch.</dd><dt>LOOT</dt><dd>Worms 2, for real this time</dd></dl>
<a class="lore" href="../field-notes/#16-the-launcher-override-fix-13-didnt-actually-survive-a-real-heroic-launch">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="distro">
<div class="head"><span class="sprite" aria-hidden="true">🧝</span><div><span class="no">#17 · Your distro</span><h3 id="m17">The ELFCLASS64 Wraith</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:80"></i> 80</div>
<dl><dt>ATTACK</dt><dd>Instant crash. Hundreds of <code>wrong ELF class: ELFCLASS64</code> scrolling past, then a page fault in <code>quartz</code>.</dd><dt>WEAKNESS</dt><dd>A 32-bit Wine can't load 64-bit GStreamer plugins. Install the <code>:i386</code> ones.</dd><dt>LOOT</dt><dd>Every DirectShow FMV, everywhere</dd></dl>
<a class="lore" href="../field-notes/#17-a-game-that-crashes-instantly-on-launch-missing-32-bit-media-codecs">READ THE LORE ▶</a>
</div>
<div class="monster boss final" data-layer="proton">
<div class="head"><span class="sprite" aria-hidden="true">👹</span><div><span class="no">#18 · Proton</span><h3 id="m18">The Soname Phantom</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:100"></i> 100</div>
<dl><dt>ATTACK</dt><dd>Same crash, same address, even with #17 fixed. <code>libgstlibav</code> wants <code>libvpx.so.9</code>, which no longer exists.</dd><dt>WEAKNESS</dt><dd>Proton overwrites <code>GST_PLUGIN_SYSTEM_PATH_1_0</code>, so there's no way around it. Move the videos aside instead.</dd><dt>LOOT</dt><dd>Worms Forts: Under Siege, playable</dd></dl>
<a class="lore" href="../field-notes/#18-the-gstreamer-fix-17-wasnt-the-whole-story-protons-own-bundled-plugins-were-the-real-problem">READ THE LORE ▶</a>
</div>
<div class="monster " data-layer="proton">
<div class="head"><span class="sprite" aria-hidden="true">ඞ</span><div><span class="no">#19 · Proton</span><h3 id="m19">The Xalia Impostor</h3></div></div>
<div class="hp" title="How hard it was to pin down. Highly scientific.">HP <i style="--hp:35"></i> 35</div>
<dl><dt>ATTACK</dt><dd><code>Unhandled exception in Xalia:</code> looks like a crash. It isn't. Then <code>set -e</code> kills <code>diagnose</code> mid-loop.</dd><dt>WEAKNESS</dt><dd>Only Wine's own <code>wine: Unhandled …</code> / <code>Unhandled exception:</code> line counts.</dd><dt>LOOT</dt><dd>A diagnose that finishes</dd></dl>
<a class="lore" href="../field-notes/#19-diagnose-itself-died-on-a-log-full-of-someone-elses-exception">READ THE LORE ▶</a>
</div>
</div>

!!! tip "Found monster #20?"
    Write it up and send it in: see [Writing a field note](contributing.md#writing-a-field-note).
    *HP is how hard each one was to pin down. It is highly scientific.*

