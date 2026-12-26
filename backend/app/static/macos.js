// ZEROo: bilah judul, menu, bilah bawah, Spotlight, Pusat kontrol, dan pintasan.
// Halaman dan alat diatur oleh app.js. Pembantu $, $$, byId, show, dan prefs berasal dari sana.
(() => {
  const root = document.documentElement;
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const dialogOpen = () => $(".modal-overlay:not(.hidden)");

  // --- Pusat kontrol ---
  // Setiap tombol: ubah tampilan, tampilkan keadaannya, lalu ingat.
  function toggle(button, key, [on, off], start, apply) {
    const set = value => {
      apply(value);
      button.classList.toggle("on", value);
      button.setAttribute("aria-pressed", String(value));
      $(".cc-state", button).textContent = value ? "Nyala" : "Mati";
    };
    let value = prefs.get(key) ? prefs.get(key) === on : start;
    set(value);
    button.addEventListener("click", () => { value = !value; set(value); prefs.set(key, value ? on : off); });
  }
  let magnify = true;
  toggle(byId("btn-toggle-theme"), "theme", ["dark", "light"], false, dark => { root.dataset.theme = dark ? "dark" : "light"; });
  toggle(byId("btn-toggle-layout"), "layout", ["icons", "list"], false, icons => byId("workbench-container").classList.toggle("catalog-mode", icons));
  toggle(byId("btn-toggle-dock"), "dock_magnify", ["on", "off"], true, on => { magnify = on; });

  const cc = byId("control-center");
  const btnCc = byId("btn-cc");
  const setCc = on => { cc.classList.toggle("open", on); btnCc.setAttribute("aria-expanded", String(on)); };
  btnCc.addEventListener("click", () => setCc(!cc.classList.contains("open")));

  // --- Bilah bawah ---
  const dock = byId("dock");
  const icons = $$(".dock-item", dock);
  dock.addEventListener("pointermove", e => {
    if (!magnify || e.pointerType === "touch" || calm.matches) return;
    icons.forEach(item => {
      const box = item.getBoundingClientRect();
      const distance = (e.clientX - box.left - box.width / 2) / 70;
      item.style.setProperty("--s", (1 + .18 * Math.exp(-(distance ** 2))).toFixed(3));
    });
  });
  dock.addEventListener("pointerleave", () => icons.forEach(item => item.style.removeProperty("--s")));

  // --- Menu ---
  const menus = $$(".menu");
  const setMenu = menu => menus.forEach(m => {
    m.classList.toggle("open", m === menu);
    $(".menu-title", m).setAttribute("aria-expanded", String(m === menu));
  });
  menus.forEach((menu, i) => {
    $(".menu-title", menu).addEventListener("click", () => setMenu(menu.classList.contains("open") ? null : menu));
    menu.addEventListener("pointerenter", () => { if ($(".menu.open")) setMenu(menu); });
    menu.addEventListener("keydown", e => {
      const items = $$("[role=menuitem]", menu);
      const at = items.indexOf(document.activeElement);
      const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
      const side = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (step) {
        setMenu(menu);
        items[(at + step + items.length) % items.length].focus();
      } else if (side) {
        const next = menus[(i + side + menus.length) % menus.length];
        if ($(".menu.open")) setMenu(next);
        $(".menu-title", next).focus();
      } else return;
      e.preventDefault();
    });
  });

  const pageKeys = Object.keys(PAGES);
  const run = {
    spot: openSpot,
    theme: () => byId("btn-toggle-theme").click(),
    layout: () => byId("btn-toggle-layout").click(),
    inspector: () => byId("workbench-container").classList.toggle("inspector-hidden"),
    page: key => showPage(key),
    tool: key => openTool(key),
    next: () => showPage(pageKeys[(pageKeys.indexOf(page) + 1) % pageKeys.length]),
    open: () => {
      if (TOOL_PAGES.includes(page)) TOOLS[tool].input.click();
      else if (page === "agent" && inApp) byId("btn-pick-folder").click();
      else showToast("Buka halaman alat dulu, lalu pilih berkasnya.", "info");
    },
    run: () => {
      if (TOOL_PAGES.includes(page)) TOOLS[tool].button.click();
      else if (page === "agent") byId(agent.plan && agent.prompt === byId("agent-prompt").value.trim() && !agent.finished ? "btn-execute-plan" : "btn-generate-plan").click();
    }
  };
  $$("[data-cmd]").forEach(b => b.addEventListener("click", () => {
    setMenu(null);
    const [name, value] = b.dataset.cmd.split(":");
    run[name](value);
  }));

  // --- Spotlight ---
  const spot = byId("spotlight");
  const spotInput = byId("spot-input");
  const spotList = byId("spot-results");
  const entries = [
    ...$$(".tool-btn").map(b => ({ name: $(".tool-name", b).textContent, kind: PAGES[b.dataset.category], key: b.dataset.tool, open: () => openTool(b.dataset.tool), icon: $(".tile", b) })),
    ...$$(".nav-tab").map(b => ({ name: PAGES[b.dataset.page], kind: "Halaman", key: b.dataset.page, open: () => showPage(b.dataset.page), icon: $(".app", b) }))
  ];
  let selected = 0;
  function renderSpot() {
    const query = spotInput.value.toLowerCase().trim();
    const hits = entries.filter(x => !query || x.name.toLowerCase().includes(query) || x.key.includes(query)).slice(0, 8);
    selected = Math.max(0, Math.min(selected, hits.length - 1));
    spotList.replaceChildren(...hits.map((x, i) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = i === selected ? "sel" : "";
      button.innerHTML = `<span>${escapeHtml(x.name)}</span><small>${escapeHtml(x.kind)}</small>`;
      button.prepend(x.icon.cloneNode(true));
      button.addEventListener("click", () => { closeSpot(); x.open(); });
      return button;
    }));
    if (!hits.length) spotList.innerHTML = "<p>Tidak ada alat dengan nama itu.</p>";
  }
  function openSpot() {
    if (dialogOpen()) return;
    setCc(false);
    setMenu(null);
    spotInput.value = "";
    selected = 0;
    renderSpot();
    show(spot, true);
    spotInput.focus();
  }
  function closeSpot() { show(spot, false); }
  byId("dock-spot").addEventListener("click", openSpot);
  spotInput.addEventListener("input", () => { selected = 0; renderSpot(); });
  spotInput.addEventListener("keydown", e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      selected += e.key === "ArrowDown" ? 1 : -1;
      renderSpot();
      $(".sel", spotList)?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") $(".sel", spotList)?.click();
  });

  document.addEventListener("pointerdown", e => {
    if (!e.target.closest(".menu")) setMenu(null);
    if (!e.target.closest(".cc,#btn-cc")) setCc(false);
    if (e.target === spot) closeSpot();
  });

  // --- Pintasan (R13) ---
  function closeTopLayer() {
    if (dialogOpen()) $(".btn-secondary", dialogOpen()).click();
    else if (!spot.classList.contains("hidden")) closeSpot();
    else { setMenu(null); setCc(false); }
  }
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") return closeTopLayer();
    if (dialogOpen()) return;
    if (e.ctrlKey && !e.altKey && !e.shiftKey) {
      const shortcut = { Tab: run.next, k: openSpot, o: run.open, Enter: run.run }[e.key.length > 1 ? e.key : e.key.toLowerCase()]
        || (pageKeys[e.key - 1] && (() => showPage(pageKeys[e.key - 1])));
      if (!shortcut) return;
      e.preventDefault();
      if (shortcut !== openSpot) closeSpot();
      setMenu(null);
      shortcut();
    } else if (e.key === "/" && !e.target.closest("input,textarea,select")) {
      e.preventDefault();
      if (TOOL_PAGES.includes(page)) byId("tool-search-input").focus(); else openSpot();
    }
  });

  // --- Jam ---
  const clock = byId("mb-clock");
  const day = new Intl.DateTimeFormat("id-ID", { weekday: "short", day: "numeric", month: "short" });
  const tick = () => { const now = new Date(); clock.textContent = `${day.format(now).replace(",", "")} ${clockTime.format(now).replace(":", ".")}`; };
  tick();
  setInterval(tick, 10000);
})();
