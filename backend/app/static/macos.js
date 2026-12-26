// ZEROo: cangkang desktop ala macOS (jendela, Dock, menu, Spotlight, Pusat kontrol).
// Logika pemrosesan dokumen tetap berada di app.js.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const root = document.documentElement;
  const desktop = $("#desktop");
  const dock = $("#dock");
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const NAMES = Object.fromEntries($$(".nav-tab").map(b => [b.dataset.tab, b.getAttribute("aria-label")]));
  const win = id => document.getElementById(`tab-${id}`);
  const item = id => $(`.nav-tab[data-tab="${id}"]`);
  const minimized = new Set();
  let z = 10;

  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* abaikan */ } }
  };

  // --- Jendela ---
  function place(w, i) {
    const x = (desktop.clientWidth - w.offsetWidth) / 2 + i * 34;
    const y = Math.max(14, (desktop.clientHeight - 84 - w.offsetHeight) / 2) + i * 20;
    w.style.left = `${Math.max(0, Math.min(x, desktop.clientWidth - w.offsetWidth))}px`;
    w.style.top = `${Math.max(0, y)}px`;
  }

  function focusWin(id) {
    $$(".window").forEach(w => w.classList.toggle("active", w.dataset.app === id));
    $$(".nav-tab").forEach(b => b.classList.toggle("active", b.dataset.tab === id));
    if (id) win(id).style.zIndex = ++z;
    $("#mb-app").textContent = id ? NAMES[id] : "ZEROo";
  }

  function focusTop() {
    const next = $$(".window.open").sort((a, b) => b.style.zIndex - a.style.zIndex)[0];
    focusWin(next ? next.dataset.app : null);
  }

  // Efek menyedot ke Dock: bagian bawah jendela menyempit dahulu, lalu seluruhnya masuk ke ikon.
  function genie(w, id, reverse) {
    if (calm.matches || !w.animate) return Promise.resolve();
    const a = w.getBoundingClientRect();
    const b = item(id).getBoundingClientRect();
    const f = ((b.left + b.width / 2 - a.left) / a.width) * 100;
    const poly = (l, r, ml, mr, tl, tr) => `polygon(${tl}% 0,${tr}% 0,${mr}% 55%,${r}% 100%,${l}% 100%,${ml}% 55%)`;
    const dy = b.top - a.top;
    const frames = [
      { clipPath: poly(0, 100, 0, 100, 0, 100), transform: "none", opacity: 1, offset: 0 },
      { clipPath: poly(f - 4, f + 4, f * .45, 100 - (100 - f) * .45, 0, 100), transform: `translateY(${(b.top - a.bottom) * .5}px)`, opacity: 1, offset: .45 },
      { clipPath: poly(f - 2, f + 2, f - 3, f + 3, f - 5, f + 5), transform: `translateY(${dy}px) scaleY(.06)`, opacity: .5, offset: 1 }
    ];
    w.style.transformOrigin = "50% 0";
    return w.animate(frames, { duration: 460, easing: "cubic-bezier(.45,.05,.4,1)", direction: reverse ? "reverse" : "normal" }).finished.catch(() => {});
  }

  function openWin(id, { bounce = true } = {}) {
    const w = win(id);
    const wasOpen = w.classList.contains("open");
    w.classList.add("open");
    item(id).classList.add("running");
    if (!w.style.left) place(w, $$(".window.open").length - 1);
    focusWin(id);
    if (wasOpen) return;
    if (minimized.delete(id)) { genie(w, id, true); return; }
    if (bounce) bounceIcon(item(id));
    if (!calm.matches) {
      w.animate([{ opacity: 0, transform: "scale(.9)" }, { opacity: 1, transform: "none" }], { duration: 300, easing: "cubic-bezier(.22,1.18,.36,1)" });
    }
  }

  async function closeWin(id) {
    const w = win(id);
    if (!calm.matches) await w.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "scale(.95)" }], { duration: 150, easing: "ease-in" }).finished.catch(() => {});
    w.classList.remove("open", "zoomed");
    item(id).classList.remove("running");
    focusTop();
  }

  async function minWin(id) {
    const w = win(id);
    minimized.add(id);
    await genie(w, id, false);
    if (!minimized.has(id)) return;
    w.classList.remove("open");
    focusTop();
  }

  function zoomWin(id) {
    const w = win(id);
    const a = w.getBoundingClientRect();
    w.classList.toggle("zoomed");
    const b = w.getBoundingClientRect();
    if (calm.matches) return;
    w.style.transformOrigin = "0 0";
    w.animate([{ transform: `translate(${a.left - b.left}px,${a.top - b.top}px) scale(${a.width / b.width},${a.height / b.height})` }, { transform: "none" }], { duration: 320, easing: "cubic-bezier(.25,.8,.3,1)" });
  }

  const actions = { close: closeWin, min: minWin, zoom: zoomWin };
  const activeId = () => $(".window.open.active")?.dataset.app;

  $$(".window").forEach(w => {
    const id = w.dataset.app;
    w.addEventListener("pointerdown", () => { if (!w.classList.contains("active")) focusWin(id); }, true);
    $$("[data-win]", w).forEach(b => b.addEventListener("click", () => actions[b.dataset.win](id)));
    $$("[data-drag]", w).forEach(bar => {
      bar.addEventListener("dblclick", e => { if (!e.target.closest("button")) zoomWin(id); });
      bar.addEventListener("pointerdown", e => {
        if (e.button || e.target.closest("button") || w.classList.contains("zoomed") || innerWidth <= 760) return;
        const ox = e.clientX - w.offsetLeft, oy = e.clientY - w.offsetTop;
        bar.setPointerCapture(e.pointerId);
        const move = m => {
          w.style.left = `${Math.min(desktop.clientWidth - 80, Math.max(80 - w.offsetWidth, m.clientX - ox))}px`;
          w.style.top = `${Math.min(desktop.clientHeight - 110, Math.max(0, m.clientY - oy))}px`;
        };
        const up = () => { bar.removeEventListener("pointermove", move); bar.removeEventListener("pointerup", up); bar.removeEventListener("pointercancel", up); };
        bar.addEventListener("pointermove", move);
        bar.addEventListener("pointerup", up);
        bar.addEventListener("pointercancel", up);
      });
    });
  });

  addEventListener("resize", () => $$(".window.open").forEach(w => {
    w.style.left = `${Math.max(0, Math.min(w.offsetLeft, desktop.clientWidth - w.offsetWidth))}px`;
    w.style.top = `${Math.max(0, Math.min(w.offsetTop, Math.max(0, desktop.clientHeight - 84 - w.offsetHeight)))}px`;
  }));

  // --- Dock ---
  function bounceIcon(b) {
    b.classList.remove("bounce");
    void b.offsetWidth;
    b.classList.add("bounce");
    b.addEventListener("animationend", () => b.classList.remove("bounce"), { once: true });
  }

  $$(".nav-tab").forEach(b => b.addEventListener("click", () => openWin(b.dataset.tab)));

  let magnify = store.get("zeroo-dock") !== "off";
  let centers = null;
  dock.addEventListener("pointermove", e => {
    if (!magnify || e.pointerType === "touch" || calm.matches) return;
    if (!centers) {
      centers = $$(".dock-item", dock).map(el => { const r = el.getBoundingClientRect(); return [el, r.left + r.width / 2]; });
      setTimeout(() => centers && dock.classList.add("tracking"), 170);
    }
    centers.forEach(([el, c]) => el.style.setProperty("--s", (1 + .55 * Math.exp(-(((e.clientX - c) / 62) ** 2))).toFixed(3)));
  });
  dock.addEventListener("pointerleave", () => {
    dock.classList.remove("tracking");
    $$(".dock-item", dock).forEach(el => el.style.removeProperty("--s"));
    centers = null;
  });

  const btnDock = $("#btn-toggle-dock");
  function showDockState() {
    btnDock.classList.toggle("on", magnify);
    $(".cc-state", btnDock).textContent = magnify ? "Nyala" : "Mati";
  }
  btnDock.addEventListener("click", () => { magnify = !magnify; store.set("zeroo-dock", magnify ? "on" : "off"); showDockState(); });
  showDockState();

  // Contoh PDF selalu dimuat ke Kotak Alat, jadi jendelanya dibuka lebih dulu.
  $("#btn-load-demo").addEventListener("click", e => { bounceIcon(e.currentTarget); openWin("toolbox", { bounce: false }); }, true);

  // --- Alat ---
  function playIcon(pane) {
    const head = $(".pane-head", pane);
    head.classList.remove("play");
    void head.offsetWidth;
    head.classList.add("play");
  }
  $$(".tool-btn").forEach(b => b.addEventListener("click", () => {
    $("#tb-tool").textContent = $(".tool-name", b).textContent;
    playIcon(document.getElementById(`pane-${b.dataset.tool}`));
    $(".tool-workspace").scrollTop = 0;
  }));
  const pickTool = key => { openWin("toolbox"); $(`.tool-btn[data-tool="${key}"]`).click(); };

  const bench = $("#workbench-container");
  const toggleInspector = () => bench.classList.toggle("inspector-hidden");
  $("#btn-inspector").addEventListener("click", toggleInspector);

  ["#btn-refresh-audit", "#btn-refresh-health"].forEach(s => $(s).addEventListener("click", e => {
    const b = e.currentTarget;
    b.classList.remove("spin");
    void b.offsetWidth;
    b.classList.add("spin");
  }));

  // --- Menu bar ---
  const menus = $$(".menu");
  const setMenu = m => menus.forEach(x => {
    x.classList.toggle("open", x === m);
    $(".menu-title", x).setAttribute("aria-expanded", String(x === m));
  });
  menus.forEach(m => {
    const title = $(".menu-title", m);
    title.addEventListener("click", () => setMenu(m.classList.contains("open") ? null : m));
    m.addEventListener("pointerenter", () => { if ($(".menu.open")) setMenu(m); });
  });
  const run = {
    demo: () => $("#btn-load-demo").click(),
    spot: () => openSpot(),
    theme: () => $("#btn-toggle-theme").click(),
    layout: () => $("#btn-toggle-layout").click(),
    inspector: toggleInspector,
    close: () => activeId() && closeWin(activeId()),
    min: () => activeId() && minWin(activeId()),
    zoom: () => activeId() && zoomWin(activeId())
  };
  function command(cmd) {
    const [kind, arg] = cmd.split(":");
    if (kind === "tool") pickTool(arg);
    else if (kind === "app") item(arg).click();
    else run[kind]();
  }
  $$("[data-cmd]").forEach(b => b.addEventListener("click", () => { setMenu(null); command(b.dataset.cmd); }));

  // --- Pusat kontrol ---
  const cc = $("#control-center");
  const btnCc = $("#btn-cc");
  const setCc = on => { cc.classList.toggle("open", on); btnCc.setAttribute("aria-expanded", String(on)); };
  btnCc.addEventListener("click", () => setCc(!cc.classList.contains("open")));
  document.addEventListener("pointerdown", e => {
    if (!e.target.closest(".menu")) setMenu(null);
    if (!e.target.closest(".cc,#btn-cc")) setCc(false);
    if (e.target.id === "spotlight") closeSpot();
  });

  const savedTheme = store.get("zeroo-theme");
  if (savedTheme === "dark") $("#btn-toggle-theme").click();

  // --- Spotlight ---
  const spot = $("#spotlight");
  const spotInput = $("#spot-input");
  const spotList = $("#spot-results");
  const entries = [
    ...$$(".tool-btn").map(b => ({ name: $(".tool-name", b).textContent, kind: "Alat", key: b.dataset.tool, cmd: `tool:${b.dataset.tool}`, icon: $(".tile", b) })),
    ...$$(".nav-tab").map(b => ({ name: NAMES[b.dataset.tab], kind: "Jendela", key: b.dataset.tab, cmd: `app:${b.dataset.tab}`, icon: $(".app", b) }))
  ];
  let sel = 0;
  function renderSpot() {
    const q = spotInput.value.toLowerCase().trim();
    const hits = entries.filter(x => !q || x.name.toLowerCase().includes(q) || x.key.includes(q)).slice(0, 8);
    sel = Math.max(0, Math.min(sel, hits.length - 1));
    spotList.replaceChildren(...hits.map((x, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = i === sel ? "sel" : "";
      const n = document.createElement("span");
      n.textContent = x.name;
      const k = document.createElement("small");
      k.textContent = x.kind;
      b.append(x.icon.cloneNode(true), n, k);
      b.addEventListener("click", () => { closeSpot(); command(x.cmd); });
      return b;
    }));
    if (!hits.length) {
      const p = document.createElement("p");
      p.textContent = "Tidak ada alat dengan nama itu.";
      spotList.append(p);
    }
  }
  function openSpot() { setCc(false); setMenu(null); spot.classList.remove("hidden"); spotInput.value = ""; sel = 0; renderSpot(); spotInput.focus(); }
  function closeSpot() { spot.classList.add("hidden"); }
  $("#btn-spotlight").addEventListener("click", openSpot);
  $("#dock-spot").addEventListener("click", openSpot);
  spotInput.addEventListener("input", () => { sel = 0; renderSpot(); });
  spotInput.addEventListener("keydown", e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      sel += e.key === "ArrowDown" ? 1 : -1;
      renderSpot();
      $(".sel", spotList)?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") $(".sel", spotList)?.click();
  });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openSpot(); }
    if (e.key === "Escape") {
      closeSpot(); setMenu(null); setCc(false);
      const confirm = $("#modal-confirm");
      if (!confirm.classList.contains("hidden")) $("#btn-modal-cancel").click();
    }
  });

  // --- Jam ---
  const clock = $("#mb-clock");
  const fmtDay = new Intl.DateTimeFormat("id-ID", { weekday: "short", day: "numeric", month: "short" });
  const fmtTime = new Intl.DateTimeFormat("id-ID", { hour: "2-digit", minute: "2-digit" });
  const tick = () => { const d = new Date(); clock.textContent = `${fmtDay.format(d).replace(",", "")} ${fmtTime.format(d)}`; };
  tick();
  setInterval(tick, 10000);

  openWin("toolbox", { bounce: false });
})();
