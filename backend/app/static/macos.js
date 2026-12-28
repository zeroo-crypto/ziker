// ZIKer: bilah judul, menu, bilah bawah, Spotlight, Pusat kontrol, dan pintasan.
// Halaman dan alat diatur oleh app.js. Pembantu $, $$, byId, show, dan prefs berasal dari sana.
(() => {
  const root = document.documentElement;
  const bar = $(".menubar");
  const dialogOpen = () => $(".modal-overlay:not(.hidden)");

  // --- Pusat kontrol ---
  let magnify = true;
  const setTheme = dark => { root.dataset.theme = dark ? "dark" : "light"; };
  const systemDark = matchMedia("(prefers-color-scheme: dark)");
  const isDark = () => root.dataset.theme === "dark";
  const paint = (choice, first) => {
    const dark = choice === "dark" || (choice === "system" && systemDark.matches);
    if (first) setTheme(dark); else if (dark !== isDark()) crossfade(setTheme, dark); // L3
  };
  makeSetting("theme", ["system", "light", "dark"], "light", paint);
  makeSetting("layout", ["list", "icons"], "list", (value, first) => setLayout(value === "icons", first));
  makeSetting("dock_magnify", ["on", "off"], "on", value => { magnify = value === "on"; });
  makeSetting("reveal", ["on", "off"], "off", () => {});
  // L6: gerak mengikuti "Efek animasi" di Windows, kecuali pengguna memilih sendiri.
  const askedMotion = prefs.get("motion");
  makeSetting("motion", ["system", "full", "reduced"], "system", choice => setMotion(choice));
  systemDark.addEventListener("change", () => { paint(SETTINGS.theme.value); SETTINGS.theme.tell(); });
  systemMotion.addEventListener("change", () => SETTINGS.motion.tell());

  /** Ubin: state(nilai) membalas [menyala, teksnya], next(nilai) membalas nilai sesudah diketuk. */
  function tile(id, key, state, next) {
    const button = byId(id), setting = SETTINGS[key];
    button.addEventListener("click", () => setting.set(next(setting.value)));
    setting.watch(value => {
      const [on, text] = state(value);
      button.classList.toggle("on", on);
      button.setAttribute("aria-pressed", String(on));
      swap($(".cc-state", button), text); // M10
    });
  }
  const onOff = on => [on, on ? "Nyala" : "Mati"];
  const darkNow = value => value === "dark" || (value === "system" && systemDark.matches);
  tile("btn-toggle-theme", "theme", value => [darkNow(value), value === "system" ? "Ikuti Windows" : onOff(value === "dark")[1]], value => (darkNow(value) ? "light" : "dark"));
  tile("btn-toggle-layout", "layout", value => onOff(value === "icons"), value => (value === "icons" ? "list" : "icons"));
  tile("btn-toggle-dock", "dock_magnify", value => onOff(value === "on"), value => (value === "on" ? "off" : "on"));
  const MOTIONS = { system: "Ikuti Windows", full: "Penuh", reduced: "Dikurangi" };
  tile("btn-toggle-motion", "motion", value => [!reduced(), value === "system" && reduced() ? "Windows: mati" : MOTIONS[value]], value => {
    const order = Object.keys(MOTIONS);
    return order[(order.indexOf(value) + 1) % order.length];
  });
  // Sekali saja: tanpa ini, aplikasi terasa kaku dan tidak ada yang menjelaskan sebabnya.
  if (!askedMotion && reduced()) addEventListener("load", () => setTimeout(() => {
    if (motionChoice !== "system") return;
    prefs.set("motion", "system");
    showToast("Efek animasi di Windows mati, jadi aplikasi ikut mengurangi gerak. Pilihan ini ada juga di Pengaturan.", "info", "Animasi dikurangi",
      { label: "Nyalakan animasi", run: () => SETTINGS.motion.set("full") });
  }, 900));

  const cc = byId("control-center");
  const btnCc = byId("btn-cc");
  const setCc = on => {
    if (on === isOpen(cc)) return;
    btnCc.setAttribute("aria-expanded", String(on));
    veil("control", on);
    if (on) { // M7
      appear(cc, { transform: "translateY(-12px) scale(.8)" }, { time: "window", ease: "spring" });
      cascade($$(".cc-tile", cc), { transform: "translateY(-14px)" }, { ease: "spring" });
    }
    else vanish(cc, { transform: "translateY(-8px) scale(.92)" }); // M8
  };
  btnCc.addEventListener("click", () => setCc(!isOpen(cc)));

  // --- Bilah bawah (D1, D2) ---
  const dock = byId("dock");
  const icons = $$(".dock-item", dock);
  dock.addEventListener("pointermove", perFrame(e => {
    if (!magnify || e.pointerType === "touch" || reduced() || !dock.matches(":hover")) return;
    dock.classList.add("following");
    icons.map(item => item.getBoundingClientRect()).forEach((box, i) => {
      const distance = (e.clientX - box.left - box.width / 2) / 70;
      icons[i].style.setProperty("--s", (1 + .22 * Math.exp(-(distance ** 2))).toFixed(3));
      icons[i].style.setProperty("--x", `${(-10 * distance * Math.exp(-(distance ** 2) / 2)).toFixed(1)}px`); // yang lain menyingkir
    });
  }));
  dock.addEventListener("pointerleave", () => {
    dock.classList.remove("following");
    icons.forEach(item => { item.style.removeProperty("--s"); item.style.removeProperty("--x"); });
  });

  // --- Menu ---
  const menus = $$(".menu");
  const setMenu = menu => {
    const open = $(".menu.open");
    if (menu === open || (!menu && $(".menu-pop .chosen"))) return; // pilihannya sedang berkedip, menutup sendiri sesudahnya
    bar.classList.toggle("switching", Boolean(open && menu)); // M3
    menus.forEach(m => {
      m.classList.toggle("open", m === menu);
      $(".menu-title", m).setAttribute("aria-expanded", String(m === menu));
    });
  };
  menus.forEach((menu, i) => {
    const title = $(".menu-title", menu);
    const flick = () => setMenu(menu.classList.contains("open") ? null : menu);
    title.addEventListener("pointerdown", e => { if (e.button === 0) flick(); }); // M1: saat ditekan, bukan saat dilepas
    title.addEventListener("click", e => { if (!e.detail) flick(); }); // Enter dan Spasi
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
    inspector: toggleInspector,
    settings: name => openSettings(name),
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
    // M5: pekerjaannya langsung berjalan, menunya berkedip sekali lalu menutup.
    b.classList.add("chosen");
    setTimeout(() => { b.classList.remove("chosen"); setMenu(null); }, reduced() ? 0 : ms("blink") * 2);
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
  const spotBox = $(".spot-box", spot);
  const spotMark = document.createElement("i");
  spotMark.className = "spot-mark hidden";
  let selected = 0;
  const choices = () => $$("button", spotList);
  function select(index, still = false) { // N3
    selected = Math.max(0, Math.min(index, choices().length - 1));
    choices().forEach((b, i) => b.classList.toggle("sel", i === selected));
    glide(spotMark, choices()[selected], { time: "spot", still });
  }
  function renderSpot() {
    const query = spotInput.value.toLowerCase().trim();
    const hits = entries.filter(x => !query || x.name.toLowerCase().includes(query) || x.key.includes(query)).slice(0, 8);
    spotList.replaceChildren(spotMark, ...hits.map(x => {
      const button = document.createElement("button");
      button.type = "button";
      button.innerHTML = `<span>${escapeHtml(x.name)}</span><small>${escapeHtml(x.kind)}</small>`;
      button.prepend(x.icon.cloneNode(true));
      button.addEventListener("click", () => { closeSpot(); x.open(); });
      return button;
    }));
    if (!hits.length) spotList.insertAdjacentHTML("beforeend", "<p>Tidak ada alat dengan nama itu.</p>");
  }
  function openSpot() {
    if (dialogOpen()) return;
    setCc(false);
    setMenu(null);
    if (!isOpen(spot)) {
      spotInput.value = "";
      renderSpot();
      spot.classList.remove("hidden");
      veil("search", true);
      settle(spot);
      enter(spotBox, { transform: "translateY(-16px) scale(.9)" }, { ease: "spring" }); // N1
      select(0, true);
    }
    spotInput.focus();
  }
  function closeSpot() { // N2. Latarnya ikut menunggu sampai kotaknya selesai pergi.
    if (!isOpen(spot)) return;
    vanish(spot, { opacity: 1 });
    veil("search", false);
    leave(spotBox, { transform: "scale(.98)" });
  }
  byId("dock-spot").addEventListener("click", openSpot);
  spotInput.addEventListener("input", () => {
    resize(byId("spot-fold"), renderSpot, { time: "spot" });
    select(0);
  });
  spotInput.addEventListener("keydown", e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      select(selected + (e.key === "ArrowDown" ? 1 : -1));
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
    else if (isOpen(spot)) closeSpot();
    else {
      const opener = $(".menu.open .menu-title") || (isOpen(cc) && btnCc);
      setMenu(null);
      setCc(false);
      if (opener) opener.focus();
    }
  }
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") return closeTopLayer();
    if (dialogOpen()) return;
    if (e.ctrlKey && !e.altKey && !e.shiftKey) {
      const shortcut = { Tab: run.next, k: openSpot, o: run.open, Enter: run.run, ",": () => openSettings("look") }[e.key.length > 1 ? e.key : e.key.toLowerCase()]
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

  // --- Usap dua jari ke samping di touchpad (W6) ---
  const main = byId("desktop");
  const SWIPE_FAR = .11; // bagian lebar halaman yang harus dilewati untuk pindah. Satu usapan biasa sudah cukup
  const SWIPE_SURE = .4; // sejauh ini langsung pindah, tanpa menunggu sisa lajunya habis
  const SWIPE_REST = 90; // touchpad tidak memberi tahu saat jari diangkat, jadi dianggap lepas setelah diam sebentar (ms)
  const SWIPE_AFTER = 180; // selama ini setelah pindah, sisa lajunya diabaikan (ms)
  let swipe = null, swallow = 0, lastPush = 0, peak = 0, turned = 0;

  function startSwipe(side) {
    const next = pageKeys[pageKeys.indexOf(page) + side];
    const same = TOOL_PAGES.includes(page) && TOOL_PAGES.includes(next);
    const section = sectionOf(page);
    // Antarhalaman alat bingkainya diam, hanya isinya yang mengikuti jari (W5).
    const moving = same ? [...toolButtons.filter(isOpen), byId("tool-mark"), byId(`pane-${tool}`)] : [section];
    const peek = next && !same ? sectionOf(next) : null;
    peek?.classList.add("peek");
    return { side, next, moving, peek, width: main.clientWidth, x: 0 };
  }
  function drawSwipe() {
    if (reduced()) return; // halamannya tetap berganti, tanpa ikut bergeser
    const { side, next, moving, peek, width, x } = swipe;
    const at = next ? x : x / 5; // di ujung, halaman hanya sedikit tertarik
    moving.forEach(el => hold(el, `translateX(${-at * side}px)`));
    if (peek) hold(peek, `translateX(${(width - at) * side}px)`);
  }
  function endSwipe() {
    const { side, next, moving, peek, width, x } = swipe;
    swipe = null;
    swallow = performance.now();
    if (next && x > width * SWIPE_FAR) {
      turned = performance.now();
      return showPage(next, null, !reduced());
    }
    if (reduced()) return peek?.classList.remove("peek");
    moving.forEach(el => enter(el));
    if (peek) leave(peek, { transform: `translateX(${width * side}px)`, opacity: 1 }, { time: "slide", ease: "glide" }).then(() => peek.classList.remove("peek"));
  }
  let rest = 0;
  /** Isi yang masih bisa digulir ke arah itu didahulukan. */
  function scrollsSideways(el, delta) {
    for (; el && el !== main; el = el.parentElement) {
      const room = el.scrollWidth - el.clientWidth;
      if (room > 1 && /auto|scroll/.test(getComputedStyle(el).overflowX) && (delta < 0 ? el.scrollLeft > 0 : el.scrollLeft < room - 1)) return true;
    }
    return false;
  }
  /** Pindah satu halaman tanpa ditarik dulu, melanjutkan gerak yang sedang berjalan. */
  function step(side) {
    swallow = turned = performance.now();
    const next = pageKeys[pageKeys.indexOf(page) + side];
    if (next) showPage(next);
  }
  main.addEventListener("wheel", e => {
    const sideways = Math.abs(e.deltaX) > Math.abs(e.deltaY);
    if (e.ctrlKey || e.shiftKey || (!swipe && !sideways)) return;
    if (!swipe && scrollsSideways(e.target, e.deltaX)) return;
    e.preventDefault(); // selalu, supaya peramban tidak menganggapnya "kembali ke halaman sebelumnya"
    const now = e.timeStamp, push = e.deltaX * (e.deltaMode ? 16 : 1);
    // Sisa laju usapan sebelumnya terus mengecil. Yang membesar lagi sesudah mengecil adalah usapan baru.
    const surge = Math.abs(lastPush) < peak * .35 && Math.abs(push) > Math.abs(lastPush) * 1.6 + 2;
    const again = push * lastPush < 0 || surge;
    peak = again ? Math.abs(push) : Math.max(peak, Math.abs(push));
    if (now - swallow < SWIPE_AFTER) {
      lastPush = push;
      if (!again) { swallow = now; return; }
      if (now - turned < ms("window")) return step(Math.sign(push)); // halamannya masih bergerak
      swallow = 0;
    }
    // Usapan kedua menyusul sebelum laju yang pertama habis.
    if (swipe?.next && swipe.x > swipe.width * SWIPE_FAR && push * swipe.side > 0 && surge) {
      const { side } = swipe;
      clearTimeout(rest);
      endSwipe();
      lastPush = push;
      return step(side);
    }
    lastPush = push;
    if (!swipe) {
      swipe = startSwipe(Math.sign(push));
      peak = Math.abs(push);
    }
    swipe.x = Math.max(0, Math.min(swipe.width, swipe.x + push * swipe.side));
    clearTimeout(rest);
    if (swipe.next && swipe.x > swipe.width * SWIPE_SURE) return endSwipe();
    drawSwipe();
    rest = setTimeout(endSwipe, SWIPE_REST);
  }, { passive: false });

  // --- Jam ---
  const clock = byId("mb-clock");
  const day = new Intl.DateTimeFormat("id-ID", { weekday: "short", day: "numeric", month: "short" });
  clock.innerHTML = "<span></span> <span></span>";
  const [clockDay, clockMinute] = clock.children;
  const tick = first => {
    const now = new Date(), minute = clockTime.format(now).replace(":", ".");
    clockDay.textContent = day.format(now).replace(",", "");
    if (first) clockMinute.textContent = minute;
    else swap(clockMinute, minute, { rise: true, time: "base" }); // M11
  };
  tick(true);
  setInterval(tick, 10000);
})();
