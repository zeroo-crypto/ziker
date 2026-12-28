// ZIKer: halaman Pengaturan. Pilihannya sendiri ada di SETTINGS (macos.js), jadi sama dengan Pusat kontrol.
{
  const names = $$("[data-set]"), mark = byId("set-mark");
  let open = null;

  /** Kategori di kiri, isinya di kanan. Sorotannya meluncur seperti di daftar alat (S1). */
  function openSettings(name, still = false) {
    const button = names.find(b => b.dataset.set === name && shown(b)) || names[0];
    const below = names.indexOf(button) > names.findIndex(b => b.dataset.set === open) ? 1 : -1;
    const changed = button.dataset.set !== open;
    open = button.dataset.set;
    names.forEach(b => {
      b.classList.toggle("active", b === button);
      b.setAttribute("aria-current", String(b === button));
    });
    $$(".set-pane").forEach(pane => show(pane, pane.id === `set-${open}`));
    glide(mark, button, { still });
    $(".set-body").scrollTop = 0;
    placeChoices();
    if (changed && !still) cascade([...byId(`set-${open}`).children], { transform: `translateY(${22 * below}px)` });
  }
  names.forEach(b => b.addEventListener("click", () => openSettings(b.dataset.set)));
  $(".set-nav").addEventListener("keydown", e => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (!step) return;
    const visible = names.filter(shown);
    visible[(visible.indexOf(document.activeElement) + step + visible.length) % visible.length].focus();
    e.preventDefault();
  });

  // --- Pilihan berjajar dan sakelar ---
  const choices = $$("[data-choice]").map(box => {
    const setting = SETTINGS[box.dataset.choice], pill = document.createElement("i");
    pill.className = "seg-mark hidden";
    box.prepend(pill);
    const buttons = $$("button", box), place = still => glide(pill, $(".active", box), { still });
    buttons.forEach(b => b.addEventListener("click", () => setting.set(b.value)));
    setting.watch((value, first) => {
      buttons.forEach(b => {
        b.classList.toggle("active", b.value === value);
        b.setAttribute("aria-pressed", String(b.value === value));
      });
      place(first);
    });
    return place;
  });
  function placeChoices() {
    if (page === "system") choices.forEach(place => place(true));
  }
  $$("[data-switch]").forEach(button => {
    const setting = SETTINGS[button.dataset.switch];
    button.addEventListener("click", () => setting.set(setting.value === "on" ? "off" : "on"));
    setting.watch(value => button.setAttribute("aria-checked", String(value === "on")));
  });
  addEventListener("resize", perFrame(() => {
    placeChoices();
    if (page === "system") glide(mark, names.find(b => b.dataset.set === open), { still: true });
  }));

  // --- Tentang ---
  const copy = byId("btn-copy-about");
  addFaces(copy, "", "Tersalin", "");
  copy.addEventListener("click", async () => {
    const value = id => byId(id).textContent.trim() || "belum terbaca";
    // Tanpa nama pengguna dan lokasi folder, supaya aman dikirim ke orang lain.
    copyText([
      value("sys-app"), `Bentuk: ${inApp ? "aplikasi Windows" : "versi web"}`, `Windows: ${await windowsName()}`,
      `Peramban: ${(navigator.userAgent.match(/(?:Edg|Chrome|Firefox)\/[\d.]+/g) || ["tidak dikenal"]).pop()}`,
      `PyMuPDF: ${value("sys-pymupdf")}`, `Konverter Word: ${value("sys-office")}`, `OCR: ${value("sys-ocr")}`,
      `Layar: ${innerWidth} × ${innerHeight}, skala ${Math.round(devicePixelRatio * 100)}%`
    ].join("\n"), copy);
  });
  async function windowsName() {
    try {
      const { platformVersion } = await navigator.userAgentData.getHighEntropyValues(["platformVersion"]);
      return parseInt(platformVersion, 10) >= 13 ? "11" : "10";
    } catch { return "tidak diketahui"; }
  }
  byId("btn-clear-log").addEventListener("click", clearAuditLog);
  byId("btn-open-log").addEventListener("click", () => showPage("history"));

  window.openSettings = name => {
    const there = page === "system";
    if (!there) showPage("system");
    openSettings(name, !there);
  };
  window.placeSettings = () => openSettings(open || "look", true);
  if (page === "system") placeSettings();
}
