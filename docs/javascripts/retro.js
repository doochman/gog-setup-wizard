/* GOG Companion docs: terminal replay, hi-score counters, bestiary map,
   achievements and a certain famous cheat code. No dependencies. */
(() => {
  "use strict";

  const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sleep = (ms) => new Promise((r) => setTimeout(r, REDUCED ? 0 : ms));
  const store = {
    get(key, dflt) {
      try { return JSON.parse(localStorage.getItem(key)) ?? dflt; } catch { return dflt; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* private mode */ }
    },
  };

  /* ------------------------------------------------------------------ *
   *  Achievements
   * ------------------------------------------------------------------ */
  const ACHIEVEMENTS = {
    rtfm: ["🎓", "RTFM", "Visited 5 different pages of the manual."],
    copypasta: ["📋", "Copy pasta", "Copied a command. Now go run it."],
    replay: ["⏪", "Speedrunner", "Watched the terminal demo twice."],
    labrat: ["🧪", "Lab rat", "Read all 19 field notes, right to the end."],
    hunter: ["🗡️", "Monster hunter", "Scouted every floor of the Wine stack."],
    gameover: ["💀", "Game over, man", "Found the 404 page. Insert coin to continue."],
    konami: ["🎮", "30 extra lives", "↑↑↓↓←→←→BA. Turbo CRT mode toggled."],
  };
  const KEY = "gogc-achievements";
  const unlocked = () => store.get(KEY, []);

  function chiptune() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => {
        const o = ctx.createOscillator();
        const g = ctx.createGain();
        o.type = "square";
        o.frequency.value = f;
        g.gain.setValueAtTime(0.05, ctx.currentTime + i * 0.09);
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + i * 0.09 + 0.12);
        o.connect(g).connect(ctx.destination);
        o.start(ctx.currentTime + i * 0.09);
        o.stop(ctx.currentTime + i * 0.09 + 0.13);
      });
    } catch { /* no audio, no problem */ }
  }

  function toast(id) {
    const [icon, title, desc] = ACHIEVEMENTS[id];
    const el = document.createElement("div");
    el.className = "ach-toast";
    el.setAttribute("role", "status");
    el.innerHTML =
      `<div class="ach-icon">${icon}</div><div><div class="ach-kicker">ACHIEVEMENT UNLOCKED</div>` +
      `<div class="ach-title"></div><div class="ach-desc"></div></div>`;
    el.querySelector(".ach-title").textContent = title;
    el.querySelector(".ach-desc").textContent = desc;
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 4700);
  }

  function unlock(id, { sound = false } = {}) {
    const got = unlocked();
    if (got.includes(id)) return;
    got.push(id);
    store.set(KEY, got);
    toast(id);
    if (sound) chiptune();
    renderBadge();
  }

  function renderBadge() {
    let badge = document.querySelector(".ach-badge");
    let panel = document.querySelector(".ach-panel");
    if (!badge) {
      badge = document.createElement("button");
      badge.className = "ach-badge";
      badge.type = "button";
      badge.title = "Achievements";
      panel = document.createElement("div");
      panel.className = "ach-panel";
      panel.hidden = true;
      badge.addEventListener("click", () => { panel.hidden = !panel.hidden; });
      document.body.append(badge, panel);
    }
    const got = unlocked();
    const total = Object.keys(ACHIEVEMENTS).length;
    badge.textContent = `🏆 ${got.length}/${total}`;
    panel.innerHTML = "<h4>ACHIEVEMENTS</h4><ul></ul>";
    const ul = panel.querySelector("ul");
    for (const [id, [icon, title, desc]] of Object.entries(ACHIEVEMENTS)) {
      const have = got.includes(id);
      const li = document.createElement("li");
      li.className = have ? "" : "locked";
      li.innerHTML = `<span>${have ? icon : "🔒"}</span><span><b></b><span></span></span>`;
      li.querySelector("b").textContent = title;
      li.querySelector("b + span").textContent = have || id !== "konami" ? desc : "Some codes are older than Wine.";
      ul.appendChild(li);
    }
  }

  /* ------------------------------------------------------------------ *
   *  Konami code -> turbo CRT mode
   * ------------------------------------------------------------------ */
  const KONAMI = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight",
    "ArrowLeft", "ArrowRight", "b", "a"];
  let progress = 0;
  document.addEventListener("keydown", (e) => {
    const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    progress = k === KONAMI[progress] ? progress + 1 : (k === KONAMI[0] ? 1 : 0);
    if (progress === KONAMI.length) {
      progress = 0;
      const on = document.body.classList.toggle("turbo");
      store.set("gogc-turbo", on);
      if (unlocked().includes("konami")) chiptune();
      unlock("konami", { sound: true });
    }
  });

  document.addEventListener("click", (e) => {
    if (e.target.closest(".md-clipboard, .md-code__button")) unlock("copypasta");
  });

  /* ------------------------------------------------------------------ *
   *  The replaying terminal on the home page
   * ------------------------------------------------------------------ */
  const DEMO = [
    ["p", "gog-companion patch"],
    ["i", "Scanning ~/Games/Heroic for installed GOG games..."],
    ["i", "Using Heroic config: ~/.var/app/com.heroicgameslauncher.hgl/config/heroic (flatpak)"],
    ["d", "  ...52 games found"],
    ["s", "Scan complete. 52 game(s) processed."],
    ["i", "Verifying: Worms 2"],
    ["w", "  Primary launcher (GOGLauncher.exe) is known to hang under Wine/Proton."],
    ["s", "  Retargeted the game manifest's launch task to frontend.exe (original saved as goggame-1207659104.info.orig)."],
    ["w", "  This title needs the cnc-ddraw shim to render (black screen / no window without it)."],
    ["s", "  Copied cnc-ddraw's ddraw.dll into the game folder."],
    ["i", "Verifying: Commandos 2 - Men of Courage"],
    ["i", "  Creating Wine prefix with Proton-CachyOS-latest (this can take a moment)..."],
    ["s", "  Wine prefix created: ~/Games/Heroic/Prefixes/Commandos 2 - Men of Courage"],
    ["w", "  Missing recommended components: corefonts vcrun2019 d3dx9 xact xact_x64"],
    ["i", "  Installing missing component: vcrun2019"],
    ["w", "  vcrun2019 failed on attempt 1, retrying..."],
    ["s", "  Installed vcrun2019"],
    ["s", "  All recommended components now installed."],
    ["i", "Verifying: Worms Forts - Under Siege"],
    ["w", "  This title's intro videos crash Wine's GStreamer pipeline on current Proton builds."],
    ["s", "  Moved 19 crash-triggering video file(s) aside into 'gog-companion-disabled'."],
    ["bar", ""],
  ];
  const SYMBOL = { i: "→", s: "✔", w: "⚠" };

  function line(term, cls) {
    const el = document.createElement("div");
    el.className = `term-line ${cls}`;
    term.appendChild(el);
    while (term.children.length > 15) term.firstChild.remove();
    return el;
  }

  async function playDemo(term, runId) {
    const alive = () => term.isConnected && term.dataset.run === runId;
    term.innerHTML = "";
    for (const [kind, text] of DEMO) {
      if (!alive()) return;
      if (kind === "p") {
        const el = line(term, "p");
        el.innerHTML = "<b>$</b> ";
        const span = document.createElement("span");
        const cur = document.createElement("span");
        cur.className = "cursor";
        el.append(span, cur);
        await sleep(500);
        for (const ch of text) {
          if (!alive()) return;
          span.textContent += ch;
          await sleep(45 + Math.random() * 60);
        }
        await sleep(350);
        cur.remove();
      } else if (kind === "bar") {
        const el = line(term, "bar");
        const W = term.clientWidth < 520 ? 12 : 30;
        for (let n = 0; n <= W; n++) {
          if (!alive()) return;
          const pct = Math.round((n / W) * 69);
          el.textContent = `Progress: ${"█".repeat(n)}${"░".repeat(W - n)} ${pct}%`;
          await sleep(28);
        }
        el.textContent += " (36/52 ready to launch)";
        const done = line(term, "p");
        done.innerHTML = '<b>$</b> <span class="cursor"></span>';
      } else {
        const el = line(term, kind);
        if (SYMBOL[kind]) {
          const b = document.createElement("b");
          b.textContent = SYMBOL[kind];
          el.append(b, " ");
        }
        el.append(text);
        await sleep(kind === "d" ? 500 : 230 + Math.random() * 220);
      }
    }
  }

  function setupTerminal() {
    const term = document.querySelector(".term[data-demo]");
    if (!term || term.dataset.ready) return;
    term.dataset.ready = "1";
    let plays = 0;
    const start = () => {
      plays += 1;
      if (plays === 2) unlock("replay");
      term.dataset.run = String(Math.random());
      playDemo(term, term.dataset.run);
    };
    const btn = document.createElement("button");
    btn.className = "term-replay";
    btn.type = "button";
    btn.textContent = "▶ REPLAY";
    btn.addEventListener("click", start);
    term.parentElement.appendChild(btn);
    start();
  }

  /* ------------------------------------------------------------------ *
   *  Hi-score counters
   * ------------------------------------------------------------------ */
  function setupCounters() {
    document.querySelectorAll(".hiscore [data-count]").forEach((el) => {
      if (el.dataset.ready) return;
      el.dataset.ready = "1";
      const target = Number(el.dataset.count);
      const suffix = el.dataset.suffix || "";
      if (REDUCED) { el.textContent = `${target}${suffix}`; return; }
      const io = new IntersectionObserver(([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        const t0 = performance.now();
        const tick = (now) => {
          const k = Math.min(1, (now - t0) / 1200);
          el.textContent = `${Math.round(target * (1 - Math.pow(1 - k, 3)))}${suffix}`;
          if (k < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
      io.observe(el);
    });
  }

  /* ------------------------------------------------------------------ *
   *  Bestiary: click a layer of the Wine stack to see who lives there
   * ------------------------------------------------------------------ */
  function setupBestiary() {
    const map = document.querySelector(".habitat-map");
    if (!map || map.dataset.ready) return;
    map.dataset.ready = "1";
    const monsters = [...document.querySelectorAll(".monster[data-layer]")];
    const seen = new Set();
    const layers = new Set(monsters.map((m) => m.dataset.layer));
    map.querySelectorAll("button[data-layer]").forEach((btn) => {
      const layer = btn.dataset.layer;
      const n = monsters.filter((m) => m.dataset.layer === layer).length;
      btn.querySelector(".count").textContent = `${n} ${n === 1 ? "MONSTER" : "MONSTERS"}`;
      btn.addEventListener("click", () => {
        const active = !btn.classList.contains("active");
        map.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
        btn.classList.toggle("active", active);
        monsters.forEach((m) => m.classList.toggle("dim", active && m.dataset.layer !== layer));
        if (active) {
          seen.add(layer);
          if ([...layers].every((l) => seen.has(l))) unlock("hunter");
        }
      });
    });
  }

  /* ------------------------------------------------------------------ *
   *  Read-to-the-end, page counting, game over
   * ------------------------------------------------------------------ */
  function setupReadToEnd() {
    if (!/\/field-notes\/?$/.test(location.pathname)) return;
    const article = document.querySelector(".md-content article");
    if (!article || article.querySelector(".read-sentinel")) return;
    const s = document.createElement("div");
    s.className = "read-sentinel";
    article.appendChild(s);
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) { io.disconnect(); unlock("labrat"); }
    });
    io.observe(s);
  }

  function countPage() {
    const pages = new Set(store.get("gogc-pages", []));
    pages.add(location.pathname.replace(/index\.html$/, ""));
    store.set("gogc-pages", [...pages]);
    if (pages.size >= 5) unlock("rtfm");
  }

  function setupGameOver() {
    const el = document.querySelector(".gameover .count");
    if (!el || el.dataset.ready) return;
    el.dataset.ready = "1";
    unlock("gameover");
    let n = 9;
    const home = document.querySelector(".gameover a.md-button")?.href || "/";
    const timer = setInterval(() => {
      if (!el.isConnected) return clearInterval(timer);
      n -= 1;
      el.textContent = String(n);
      if (n <= 0) { clearInterval(timer); location.href = home; }
    }, 1000);
  }

  /* ------------------------------------------------------------------ *
   *  Boot (Material's instant navigation re-runs this on every page)
   * ------------------------------------------------------------------ */
  function onPage() {
    if (store.get("gogc-turbo", false)) document.body.classList.add("turbo");
    renderBadge();
    setupTerminal();
    setupCounters();
    setupBestiary();
    setupReadToEnd();
    setupGameOver();
    countPage();
  }

  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(onPage);
  } else {
    document.addEventListener("DOMContentLoaded", onPage);
  }
})();
