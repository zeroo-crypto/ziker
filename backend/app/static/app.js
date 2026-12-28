// ZIKer: halaman, alat PDF, agen, log audit, dan status sistem.
// Menu, bilah bawah, Spotlight, dan pintasan ada di macos.js. Tambahan aplikasi desktop ada di desktop.js.
// Gerak (enter, leave, flip, swap, dan seterusnya) ada di motion.js. Kodenya dijelaskan di docs/MOTION_SPEC.md.

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const byId = id => document.getElementById(id);
const show = (el, visible) => el.classList.toggle("hidden", !visible);
/** Memudar masuk atau keluar di tempatnya, tanpa menggeser yang lain. */
const fadeTo = (el, visible) => { if (visible !== isOpen(el)) (visible ? appear(el) : vanish(el, {}, { box: boxOf(el) })); };
const inApp = document.documentElement.dataset.shell === "app";

// --- Pilihan yang diingat ---
// Alamat aplikasi desktop berganti setiap kali dibuka, jadi localStorage saja tidak cukup:
// aplikasi menyimpannya lewat jembatan (desktop.js) dan mengirimnya kembali di alamat halaman.
const prefs = {
  start: new URLSearchParams(location.search),
  get(key) {
    try { return this.start.get(key) || localStorage.getItem(`zeroo-${key}`); } catch { return this.start.get(key); }
  },
  set(key, value) {
    try { localStorage.setItem(`zeroo-${key}`, value); } catch { /* penyimpanan tidak tersedia */ }
    window.saveSetting?.(key, value);
  }
};

/** Pilihan pengguna. Diisi macos.js, dipakai Pusat kontrol dan halaman Pengaturan, jadi keduanya selalu sama. */
const SETTINGS = {};
function makeSetting(key, values, fallback, apply) {
  const saved = prefs.get(key), watchers = [];
  const setting = SETTINGS[key] = {
    value: values.includes(saved) ? saved : fallback,
    set(value) {
      if (value === setting.value) return;
      setting.value = value;
      apply(value, false);
      prefs.set(key, value);
      setting.tell();
    },
    tell: () => watchers.forEach(watcher => watcher(setting.value, false)),
    watch(watcher) { watchers.push(watcher); watcher(setting.value, true); }
  };
  apply(setting.value, true);
  return setting;
}

// --- Latar buram selama ada jendela di atas halaman (N12) ---
const above = new Set();
/** name: siapa yang membukanya. Buramnya baru hilang setelah semuanya tertutup. */
function veil(name, on) {
  if (on) above.add(name); else above.delete(name);
  const el = byId("veil");
  el.classList.toggle("deep", above.has("dialog") || above.has("windows"));
  if (above.size > 0 !== isOpen(el)) (above.size ? appear(el, {}, { time: "base" }) : vanish(el, {}, { time: "base", ease: "out" }));
}

// --- Permintaan ke server lokal ---
// Token sesi ditulis server ke halaman ini. Tanpa token, setiap /api/* membalas 401.
const SESSION_TOKEN = $('meta[name="zeroo-token"]')?.content || "";

function apiFetch(url, options = {}) {
  const headers = new Headers(options.headers);
  headers.set("X-ZEROO-Token", SESSION_TOKEN);
  return fetch(url, { ...options, headers });
}

/** Seperti apiFetch, tetapi balasan gagal menjadi Error dengan pesan dari server. */
async function request(url, options) {
  let res;
  try {
    res = await apiFetch(url, options);
  } catch {
    throw new Error("Mesin pemroses tidak menjawab. Buka ulang aplikasi, lalu coba lagi.");
  }
  if (res.ok) return res;
  let data = {};
  try { data = await res.json(); } catch { /* balasan bukan JSON */ }
  const error = new Error(typeof data.detail === "string" ? data.detail : "Operasi gagal. Coba sekali lagi.");
  error.code = data.error;
  throw error;
}

const postJson = (url, body) =>
  request(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(res => res.json());

// --- Pembantu ---
function escapeHtml(text) {
  return String(text ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" }[c]));
}

const decimal = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 1 });

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const power = Math.min(3, Math.floor(Math.log(bytes) / Math.log(1024)));
  return `${decimal.format(bytes / 1024 ** power)} ${["B", "KB", "MB", "GB"][power]}`;
}

const stem = name => name.replace(/\.[^.]+$/, "");
const lastPart = path => path.split(/[/\\]/).pop();
const folderOf = path => path.replace(/[/\\][^/\\]*$/, "");

function fileNames(paths, limit = 5) {
  const names = paths.slice(0, limit).map(lastPart).join(", ");
  return paths.length > limit ? `${names}, dan ${paths.length - limit} lainnya` : names;
}

// --- Notifikasi ---
const TOAST = {
  success: ["Berhasil", "M5 12.5l4.5 4.5L19 7.5"],
  error: ["Terjadi kesalahan", "M7 7l10 10 M17 7L7 17"],
  warning: ["Perlu diperiksa", "M12 5v9 M12 18.5h.01"],
  info: ["Informasi", "M12 11v7 M12 6.5h.01"]
};

const MAX_TOASTS = 3; // lebih dari ini menutupi isi halaman
const SWIPE_AWAY = 80; // N7: jarak geser untuk menutup
const toasts = () => $$(".toast");

/** action: { label, run } menambahkan satu tombol, misalnya "Tampilkan di folder". */
function showToast(message, type = "info", title = null, action = null) {
  const [defaultTitle, icon] = TOAST[type];
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span class="toast-ic"><svg class="ui" viewBox="0 0 24 24" aria-hidden="true"><path d="${icon}"/></svg></span>
    <div class="toast-body">
      <div class="toast-title">${escapeHtml(title || defaultTitle)}</div>
      <div class="toast-msg">${escapeHtml(message)}</div>
      ${action ? `<button type="button" class="toast-action">${escapeHtml(action.label)}</button>` : ""}
    </div>
    <button type="button" class="toast-close" aria-label="Tutup notifikasi">&times;</button>`;
  $(".toast-close", toast).addEventListener("click", () => dismissToast(toast));
  $(".toast-action", toast)?.addEventListener("click", () => { dismissToast(toast); action.run(); });
  flip(toasts, () => byId("toast-container").prepend(toast), { from: { transform: "translateX(115%)", opacity: 1 }, time: "toast", ease: "spring" });
  toasts().filter(isOpen).slice(MAX_TOASTS).forEach(dismissToast);
  countDown(toast, action || type === "error" ? 9000 : 4500);
  letDrag(toast);
}

function dismissToast(toast) {
  if (!isOpen(toast)) return;
  const box = boxOf(toast);
  flip(toasts, () => vanish(toast, { transform: "translateX(115%)", opacity: .4 }, { box, time: "toast-out" }).then(() => toast.remove()), { time: "toast-out" });
}

/** N6: hitungan mundur berhenti selama notifikasi disorot atau difokuskan. */
function countDown(toast, left) {
  let timer = 0, since;
  const update = () => {
    if (timer) left = Math.max(1000, left - (performance.now() - since));
    clearTimeout(timer);
    since = performance.now();
    timer = toast.matches(":hover, :focus-within") ? 0 : setTimeout(dismissToast, left, toast);
  };
  ["pointerenter", "pointerleave", "focusin", "focusout"].forEach(name => toast.addEventListener(name, () => setTimeout(update)));
  update();
}

/** N7: notifikasi mengikuti kursor, dan menutup bila digeser cukup jauh ke kanan. */
function letDrag(toast) {
  let from = null;
  const distance = e => { const x = e.clientX - from; return x > 0 ? x : x / 6; };
  toast.addEventListener("pointerdown", e => {
    if (e.button !== 0 || e.target.closest("button")) return;
    from = e.clientX;
    toast.setPointerCapture(e.pointerId);
  });
  toast.addEventListener("pointermove", e => { if (from !== null) hold(toast, `translateX(${distance(e)}px)`); });
  ["pointerup", "pointercancel"].forEach(name => toast.addEventListener(name, e => {
    if (from === null) return;
    const far = distance(e) > SWIPE_AWAY;
    from = null;
    if (far) dismissToast(toast);
    else if (toast.style.transform) enter(toast);
  }));
}

// --- Dialog ---
function openDialog(modal, firstFocus) {
  const before = document.activeElement, box = $(".modal-box", modal);
  appear(modal, {}, { time: "slide" });
  veil("dialog", true);
  enter(box, { transform: "translateY(18px) scale(.88)" }, { time: "window", ease: "spring" });
  const behind = $$(".app-main,.dock,.menu,#btn-cc"); // tombol jendela tetap bisa ditekan
  const stay = e => { // fokus berputar di dalam dialog
    if (e.key !== "Tab") return;
    const stops = $$("button,input", box), at = stops.indexOf(document.activeElement);
    e.preventDefault();
    stops[(at + (e.shiftKey ? -1 : 1) + stops.length) % stops.length].focus();
  };
  behind.forEach(el => { el.inert = true; });
  document.addEventListener("keydown", stay);
  firstFocus.focus();
  return () => {
    document.removeEventListener("keydown", stay);
    leave(box, { transform: "translateY(8px) scale(.94)" });
    vanish(modal);
    veil("dialog", false);
    behind.forEach(el => { el.inert = false; });
    before?.focus?.();
  };
}
// N10: dialog tidak menutup saat area di luarnya ditekan, tetapi memberi tanda.
$$(".modal-overlay").forEach(modal => modal.addEventListener("pointerdown", e => { if (e.target === modal) pulse($(".modal-box", modal)); }));

/** Membalas true bila pengguna menyetujui. */
function confirmAction({ title, text, proceed }) {
  return new Promise(resolve => {
    byId("modal-title").textContent = title;
    byId("modal-confirm").setAttribute("aria-label", title);
    byId("modal-desc").textContent = text;
    const cancel = byId("btn-modal-cancel"), ok = byId("btn-modal-proceed");
    ok.textContent = proceed;
    const close = openDialog(byId("modal-confirm"), cancel);
    cancel.onclick = () => { close(); resolve(false); };
    ok.onclick = () => { close(); resolve(true); };
  });
}

// --- Tombol yang menunjukkan kemajuannya (F9, F10, F12) ---
const CHECK = "M5 12.5l4.5 4.5L19 7.5", CROSS = "M7 7l10 10 M17 7L7 17";
const mark = (path, className = "") => `<svg class="ui ${className}" viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`;

/** Empat wajah dalam satu tombol: siap, memproses, berhasil, gagal. Lebarnya mengikuti yang terpanjang. */
function addFaces(button, busy, done = "Selesai", fail = "Gagal") {
  button.classList.add("faced");
  button.innerHTML = `<span class="face face-ready">${button.innerHTML}</span>
    <span class="face face-work"><span class="spot"><i class="ring"></i>${mark(CHECK, "tick")}${mark(CROSS, "cross")}</span><span class="face-text"><span class="busy">${busy}</span><span class="done">${done}</span><span class="fail">${fail}</span></span></span>`;
}

function setBusy(button, busy) {
  if (busy) button.dataset.face = "busy";
  else if (button.dataset.face === "busy") delete button.dataset.face;
  button.setAttribute("aria-busy", String(busy));
}

function setDone(button, time = "hold", face = "done") {
  button.dataset.face = face;
  setTimeout(() => { if (button.dataset.face === face) delete button.dataset.face; }, ms(time));
}

// --- Isian yang keliru (F2) ---
/** Kolom bergeser dan bertepi merah. Alasannya mengembang di bawahnya sampai isiannya diubah. */
function complain(id, message) {
  const field = byId(id);
  let note = byId(`error-${id}`);
  if (!note) {
    note = document.createElement("div");
    note.id = `error-${id}`;
    note.className = "fold field-error hidden";
    note.innerHTML = '<p role="alert"></p>';
    if (field.closest(".option-row")) field.closest(".option-row").after(note);
    else field.closest(".field").append(note);
    field.addEventListener("input", () => forgive(id));
  }
  $("p", note).textContent = message;
  reveal(note, true);
  field.setAttribute("aria-invalid", "true");
  field.setAttribute("aria-describedby", note.id);
  shake(field);
  field.focus();
}

function forgive(id) {
  const note = byId(`error-${id}`);
  if (!note) return;
  byId(id).removeAttribute("aria-invalid");
  reveal(note, false);
}

const CANCELED = "Canceled by user";

function downloadBlob(blob, filename) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}

// Aplikasi desktop menggantinya dengan dialog Simpan Windows (desktop.js).
function confirmAndDownloadBlob(blob, defaultName) {
  return new Promise((resolve, reject) => {
    const input = byId("save-modal-filename");
    const cancel = byId("btn-save-modal-cancel"), ok = byId("btn-save-modal-confirm");
    input.value = defaultName;
    byId("save-modal-size").textContent = formatBytes(blob.size);
    const close = openDialog(byId("modal-save-confirm"), input);
    input.select();
    ok.onclick = () => {
      const extension = defaultName.match(/\.[^.]+$/)?.[0] || "";
      let name = input.value.trim() || defaultName;
      if (!name.toLowerCase().endsWith(extension.toLowerCase())) name += extension;
      close();
      downloadBlob(blob, name);
      showToast(name, "success", "Dokumen disimpan");
      resolve(name);
    };
    cancel.onclick = () => {
      close();
      showToast("Penyimpanan file dibatalkan.", "info", "Dibatalkan");
      reject(new Error(CANCELED));
    };
    input.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); ok.click(); } };
  });
}

// Dua proses bisa selesai bersamaan. Dialognya muncul bergantian.
let lastSave = Promise.resolve();
function saveResult(blob, name) {
  const saving = lastSave.then(() => window.confirmAndDownloadBlob(blob, name));
  lastSave = saving.catch(() => {});
  return saving;
}

// --- Halaman ---
const PAGES = Object.fromEntries($$(".nav-tab").map(b => [b.dataset.page, b.getAttribute("aria-label")]));
const TOOL_PAGES = ["pages", "convert", "content"];
const workspaceEl = $(".tool-workspace");
const toolButtons = $$(".tool-btn");
const toolButton = key => toolButtons.find(b => b.dataset.tool === key);
const sectionOf = key => byId(`tab-${TOOL_PAGES.includes(key) ? "toolbox" : key}`);
let page = null;
let tool = null; // alat yang sedang tampil
const lastTool = Object.fromEntries(TOOL_PAGES.map(p => [p, $(`.tool-btn[data-category="${p}"]`).dataset.tool]));
const scrolls = {};

/** pushed: halamannya sudah digeser oleh usapan di touchpad (W6), jadi tinggal diteruskan. */
function showPage(next, nextTool = null, pushed = false) {
  const before = page, keys = Object.keys(PAGES);
  const side = before ? Math.sign(keys.indexOf(next) - keys.indexOf(before)) : 0; // 1: ke kanan, -1: ke kiri
  if (TOOL_PAGES.includes(before)) scrolls[tool] = workspaceEl.scrollTop;
  page = next;
  if (before) swap(byId("mb-app"), PAGES[page], { rise: true }); // S12
  else byId("mb-app").textContent = PAGES[page];
  $$(".nav-tab").forEach(b => {
    b.classList.toggle("active", b.dataset.page === page);
    if (b.dataset.page === page) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  const icon = $(`.nav-tab[data-page="${page}"]`);
  glide(byId("dock-mark"), icon, { still: !before, stretch: true, time: "slide", ease: "spring" });
  if (side) bounce($(".app", icon));

  const old = $(".tab-content.active"), section = sectionOf(page);
  const arriving = section !== old, time = pushed ? "slide" : "window";
  if (arriving) {
    // Halaman baru menutupi yang lama, yang ikut mundur lebih pelan. Sesudah usapan, keduanya bergeser sama jauh.
    if (old) leave(old, { transform: `translateX(${-side * section.parentElement.clientWidth * (pushed ? 1 : .3)}px)`, opacity: pushed ? 1 : .35 }, { time, ease: "glide" });
    $$(".tab-content").forEach(el => el.classList.toggle("active", el === section));
    if (before) enter(section, { transform: `translateX(${100 * side}%)`, opacity: 1 }, { time });
    section.classList.remove("peek");
  }
  // Antarhalaman alat bingkainya sama, jadi hanya isinya yang bergeser (W5).
  if (TOOL_PAGES.includes(page)) showTool(nextTool || lastTool[page], arriving ? { arriving, trail: pushed ? 0 : side } : { side, pushed });
  if (page === "history") loadAuditLog();
  if (page === "system") {
    window.placeSettings?.();
    if (arriving) $$(".status-item").filter(shown).forEach((row, i) => enter(row, { transform: `translateX(${36 * side}px)` }, { delay: i * ms("gap-row") })); // A8
    loadSystemHealth();
  }
  prefs.set("page", page);
}

function showTool(key, { side = 0, arriving = false, trail = 0, pushed = false } = {}) {
  const before = tool, from = lastTool[page], changed = key !== before;
  const old = before && byId(`pane-${before}`), pane = byId(`pane-${key}`);
  const swift = pushed ? {} : { time: "spot", ease: "out" }; // yang lama cepat hilang, supaya tulisannya tidak bertumpuk
  const scroll = scrolls[key] || 0;
  tool = lastTool[page] = key;
  if (changed && old && !arriving && shown(old)) {
    const box = boxOf(old);
    leave(old, pushed ? { transform: look(old)?.transform } : {}, { box: { ...box, top: box.top - workspaceEl.scrollTop + scroll }, ...swift });
  }
  $$(".tool-pane").forEach(el => el.classList.toggle("active", el === pane));
  if (changed && !arriving) {
    const below = toolButtons.indexOf(toolButton(key)) > toolButtons.indexOf(toolButton(before)) ? 1 : -1;
    enter(pane);
    cascade([...pane.children], { transform: side ? `translateX(${44 * side}px)` : `translateY(${26 * below}px)` }); // P1, P21
  } else if (trail) cascade([...pane.children], { transform: `translateX(${70 * trail}px)`, opacity: 1 }, { time: "window" }); // ikut terseret di belakang halamannya
  workspaceEl.scrollTop = scroll;

  byId("tool-search-input").value = "";
  filterTools({ side, pushed, still: arriving });
  const spot = byId("tool-mark");
  if (arriving || side) {
    // S7: sorotan sudah berada di alat terakhir halaman ini. W7: lalu meluncur bila tujuannya alat lain.
    glide(spot, toolButton(from), { still: true });
    if (from !== key) glide(spot, toolButton(key), { delay: ms("base") });
    else if (side) enter(spot, { transform: `translateX(${60 * side}px)` });
  } else glide(spot, toolButton(key));
  glide(byId("seg-mark"), $("[data-angle].active"), { still: true });
  updateInspector({ still: arriving });
  if (changed) calm($(".pane-head", pane));
}

const openTool = key => showPage(toolButton(key).dataset.category, key);

// Tanpa kata kunci: alat di halaman ini. Dengan kata kunci: semua halaman, disertai nama halamannya.
function filterTools({ side = 0, pushed = false, still = false } = {}) {
  const typed = byId("tool-search-input").value.trim();
  const query = typed.toLowerCase();
  const change = () => toolButtons.forEach(b => {
    const here = b.dataset.category === page;
    b.style.order = here ? 0 : 1; // hasil dari halaman lain berada di bawah
    show(b, query ? $(".tool-name", b).textContent.toLowerCase().includes(query) || b.dataset.tool.includes(query) : here);
    show($(".tool-page", b), Boolean(query) && !here);
    b.classList.toggle("active", b.dataset.tool === tool);
  });
  if (still) {
    toolButtons.forEach(settle);
    change();
  } else if (side) { // W5
    const boxes = toolButtons.filter(b => isOpen(b) && shown(b)).map(b => [b, boxOf(b)]);
    boxes.forEach(([b, box]) => leave(b, { transform: pushed ? look(b)?.transform : `translateX(${-60 * side}px)` }, { box, ...(!pushed && { time: "spot", ease: "out" }) }));
    change();
    toolButtons.filter(isOpen).forEach((b, i) => enter(b, { transform: `translateX(${60 * side}px)` }, { delay: i * ms("gap-list") }));
  } else { // S5
    flip(() => toolButtons, change);
    glide(byId("tool-mark"), toolButton(tool));
  }
  const empty = byId("tool-search-empty"), none = !toolButtons.some(isOpen);
  if (none) $("p", empty).textContent = `Tidak ada alat bernama “${typed}”.`;
  if (none !== isOpen(empty)) (none ? appear(empty, {}, { delay: ms("quick") }) : vanish(empty)); // S6
}

// S13: satu sorotan mengikuti kursor dari alat ke alat, bukan menyala dan padam satu per satu.
{
  const list = $(".toolbox-selector"), pill = document.createElement("i");
  pill.className = "tool-hover hidden";
  list.prepend(pill);
  const away = () => vanish(pill);
  list.addEventListener("pointermove", perFrame(e => {
    const button = e.target.closest(".tool-btn");
    if (e.pointerType === "touch" || !finePointer.matches || !list.matches(":hover")) return;
    if (!button || button.matches(".active,.leaving")) { pill.button = null; return away(); }
    if (pill.button === button && isOpen(pill)) return;
    const first = !isOpen(pill);
    pill.button = button;
    glide(pill, button, { still: first, time: "base", ease: "glide" });
    if (first) enter(pill, {}, { time: "quick" });
  }), { passive: true });
  list.addEventListener("pointerleave", away);
  list.addEventListener("click", away);
}

/** S8: setiap alat berpindah dari baris ke kisi, dan sebaliknya. */
function setLayout(icons, still = false) {
  const change = () => byId("workbench-container").classList.toggle("catalog-mode", icons);
  const marker = byId("tool-mark"), pane = byId(`pane-${tool}`);
  if (still || !shown(workspaceEl)) {
    change();
    return glide(marker, toolButton(tool), { still: true });
  }
  const move = { time: "slide", ease: "inout" }, left = el => el.getBoundingClientRect().left;
  const edge = left(workspaceEl), middle = left(pane);
  flip(() => toolButtons.filter(isOpen).flatMap(b => [$(".tile", b), $(".tool-name", b)]), change, { ...move, grow: el => el.matches(".tile") });
  [workspaceEl, pane].forEach(settle);
  const x = edge - left(workspaceEl), inner = middle - left(pane) - x;
  play(workspaceEl, [{ transform: `translateX(${x}px)` }, {}], move);
  play(pane, [{ transform: `translateX(${inner}px)` }, {}], move);
  glide(marker, toolButton(tool), move);
}

/** S9: inspektor bergeser di sisi kanan. Isi tengah menyesuaikan setelah itu. */
function toggleInspector() {
  const grid = byId("workbench-container"), inspector = byId("doc-inspector");
  const middle = () => [byId(`pane-${tool}`)];
  const open = grid.classList.contains("inspector-hidden");
  if (!shown(workspaceEl)) return grid.classList.toggle("inspector-hidden", !open);
  const away = { transform: "translateX(100%)", opacity: 1 }, move = { time: "slide", ease: "inout" };
  if (open) {
    grid.classList.remove("inspector-hidden");
    const box = { left: grid.clientWidth - inspector.offsetWidth, top: 0, width: inspector.offsetWidth, height: grid.clientHeight };
    const arriving = enter(inspector, away, move);
    pin(inspector, box);
    arriving.then(done => { if (done) flip(middle, () => settle(inspector), { ease: "inout" }); });
  } else {
    const box = boxOf(inspector);
    flip(middle, () => {
      leave(inspector, away, { box, ...move });
      grid.classList.add("inspector-hidden");
    }, { ease: "inout", delay: ms("slide") });
  }
}

/** Sorotan mengikuti tempatnya saat ukuran jendela berubah, tanpa gerak (W11). */
function placeMarkers() {
  glide(byId("dock-mark"), $(".nav-tab.active"), { still: true });
  glide(byId("tool-mark"), toolButton(tool), { still: true });
  glide(byId("seg-mark"), $("[data-angle].active"), { still: true });
}

// --- Alat PDF ---
const PAGE_COUNT = count => `Dokumen memiliki ${count} halaman.`;

// name: nama hasil bila pengguna tidak mengetiknya. fields: isian yang dikirim. clear: isian yang dikosongkan
// saat berkas dihapus. need: isian yang harus terisi. differs: isian yang
// tidak cocok satu sama lain. takes: "locked" atau "damaged" untuk alat yang justru menerima berkas seperti itu. hint: petunjuk setelah jumlah halaman diketahui.
const TOOLS = {
  merge: { url: "merge", many: true, min: 2, name: () => "merged_document.pdf", busy: "Menggabungkan…", failed: "Gagal menggabungkan" },
  split: {
    url: "split", name: f => `split_${stem(f)}.zip`, fields: { ranges: "split-ranges" }, clear: ["split-ranges"],
    hint: ["split-helper", n => `${PAGE_COUNT(n)} Kosongkan untuk memecah tiap halaman, atau tulis rentang, misalnya 1-2.`],
    busy: "Memisahkan…", failed: "Gagal memisahkan"
  },
  compress: { url: "compress", name: f => `compressed_${f}`, fields: { quality: "compress-quality" }, busy: "Mengompres…", failed: "Gagal mengompres" },
  rotate: { url: "rotate", name: f => `rotated_${f}`, extra: () => ({ degrees: angle() }), busy: "Memutar…", failed: "Gagal memutar" },
  reorder: {
    url: "reorder", name: f => `reordered_${f}`, fields: { new_order: "reorder-seq" }, clear: ["reorder-seq"],
    need: ["reorder-seq", "Geser halamannya, atau tulis urutan yang baru, misalnya 3, 1, 2."],
    busy: "Menyusun ulang…", failed: "Gagal menyusun ulang"
  },
  "delete-pages": {
    url: "delete-pages", name: f => `deleted_${f}`, fields: { pages: "delete-pages-input" }, clear: ["delete-pages-input"],
    need: ["delete-pages-input", "Pilih halaman yang ingin dihapus, atau tulis nomornya, misalnya 2, 4."],
    busy: "Menghapus…", failed: "Gagal menghapus halaman"
  },
  "extract-pages": {
    url: "extract-pages", name: f => `extracted_${f}`, fields: { pages: "extract-pages-input" }, clear: ["extract-pages-input"],
    need: ["extract-pages-input", "Pilih halaman yang ingin diambil, atau tulis nomornya, misalnya 1, 3."],
    busy: "Mengambil halaman…", failed: "Gagal mengambil halaman"
  },
  watermark: {
    url: "watermark", name: f => `watermarked_${f}`,
    fields: { text: "watermark-text", opacity: "watermark-opacity", font_size: "watermark-size" },
    need: ["watermark-text", "Tulis teks stempelnya dulu."], busy: "Memberi watermark…", failed: "Gagal memberi watermark"
  },
  "page-numbers": {
    url: "page-numbers", name: f => `numbered_${f}`, fields: { format_str: "pagenum-fmt" },
    need: ["pagenum-fmt", "Tulis format nomornya dulu, atau pilih salah satu contoh."], busy: "Memberi nomor…", failed: "Gagal memberi nomor"
  },
  metadata: {
    url: "metadata", name: f => `updated_${f}`,
    fields: { title: "meta-title", author: "meta-author", subject: "meta-subject", keywords: "meta-keywords" },
    clear: ["meta-title", "meta-author", "meta-subject", "meta-keywords"], busy: "Menyimpan…", failed: "Gagal menyimpan metadata"
  },
  crop: { url: "crop", name: f => `cropped_${f}`, busy: "Memotong…", failed: "Gagal memotong" },
  sign: { url: "sign", name: f => `signed_${f}`, busy: "Membubuhkan…", failed: "Gagal membubuhkan tanda tangan" },
  form: { url: "fill-form", name: f => `filled_${f}`, busy: "Menyimpan…", failed: "Gagal menyimpan formulir" },
  pdf2word: { url: "to-word", name: f => `${stem(f)}.docx`, busy: "Mengubah ke Word…", failed: "Gagal mengubah ke Word" },
  pdf2excel: {
    url: "to-excel", name: f => `${stem(f)}.xlsx`, fields: { everything: "pdf2excel-all", numbers: "pdf2excel-numbers" },
    busy: "Mengubah ke Excel…", failed: "Gagal mengubah ke Excel"
  },
  repair: { url: "repair", takes: "damaged", name: f => `repaired_${f}`, busy: "Memperbaiki…", failed: "Gagal memperbaiki" },
  redact: { url: "redact", name: f => `redacted_${f}`, busy: "Menyensor…", failed: "Gagal menyensor" },
  protect: {
    url: "protect", name: f => `locked_${f}`, fields: { password: "protect-password" }, clear: ["protect-password", "protect-again"],
    need: ["protect-password", "Tulis kata sandinya dulu."],
    differs: () => (byId("protect-password").value === byId("protect-again").value ? null : ["protect-again", "Kata sandinya belum sama."]),
    busy: "Mengunci…", failed: "Gagal mengunci"
  },
  unlock: {
    url: "unlock", takes: "locked", name: f => `unlocked_${f}`, fields: { password: "unlock-password" }, clear: ["unlock-password"],
    need: ["unlock-password", "Tulis kata sandinya dulu."], busy: "Membuka kunci…", failed: "Gagal membuka kunci"
  },
  pdf2img: { url: "pdf-to-images", name: f => `${stem(f)}_images.zip`, fields: { dpi: "pdf2img-dpi" }, busy: "Membuat gambar…", failed: "Gagal membuat gambar" },
  img2pdf: { url: "images-to-pdf", many: true, name: () => "images_assembled.pdf", busy: "Menyusun PDF…", failed: "Gagal menyusun PDF" },
  text: { url: "extract-text", busy: "Mengambil teks…", failed: "Gagal mengambil teks" },
  ocr: { url: "ocr", name: f => `searchable_${stem(f)}.pdf`, fields: { language: "ocr-lang" }, busy: "Mengenali teks…", failed: "OCR gagal" },
  office: { url: "convert-office", name: f => `${stem(f)}.pdf`, busy: "Mengonversi…", failed: "Gagal mengonversi" }
};

const KINDS = [
  { accept: "application/pdf", label: "PDF", test: /\.pdf$/i },
  { accept: "image/*", label: "gambar", test: /\.(png|jpe?g|jfif|webp|bmp|gif|tiff?)$/i },
  { accept: ".docx", label: "Word (.docx)", test: /\.docx$/i }
];
const isImage = file => KINDS[1].test.test(file.name);

for (const [key, t] of Object.entries(TOOLS)) {
  Object.assign(t, {
    key,
    entries: [], // berkas yang dipilih: { file, meta, row }
    typedName: false, // nama hasil diketik pengguna, jadi tidak diganti
    running: false,
    input: byId(`input-${key}`),
    list: byId(t.many ? `list-${key}` : `selected-${key}`),
    button: byId(`btn-run-${key}`),
    clearButton: byId(`btn-clear-${key}`),
    nameInput: byId(`filename-${key}`)
  });
  t.box = t.list.parentElement;
  t.zone = t.input.closest(".dropzone");
  t.zone.insertAdjacentHTML("beforeend", '<svg class="ants" aria-hidden="true"><rect/></svg>'); // P5
  t.zone.insertAdjacentHTML("afterend", '<div class="fold hidden"><p class="reason" role="alert"></p></div>');
  t.reason = t.zone.nextElementSibling;
  addFaces(t.button, t.busy);
  t.kinds = KINDS.filter(k => t.input.accept.split(",").includes(k.accept));
}

const angle = () => Number($("[data-angle].active").dataset.angle);

const DOC_ICON = '<svg class="doc-ic" viewBox="0 0 24 30" aria-hidden="true"><path d="M4 .5h11l8.5 8.5v18a2.5 2.5 0 0 1-2.5 2.5H4A2.5 2.5 0 0 1 1.5 27V3A2.5 2.5 0 0 1 4 .5z" fill="#fff" stroke="#c4c8d0"/><path d="M15 .5L23.5 9H17a2 2 0 0 1-2-2z" fill="#dfe3ea"/><path d="M4.5 19h16v6h-16z" fill="#ec3b2e"/><path d="M7 13h11 M7 16h7" stroke="#b9c0cc" stroke-width="1.5"/></svg>';

/** from: titik lepas { x, y } bila berkasnya ditarik ke jendela. */
function addFiles(t, files, from = null) {
  const label = t.kinds.map(k => k.label).join(" atau ");
  const good = files.filter(f => t.kinds.some(k => k.test.test(f.name)));
  const bad = files.filter(f => !good.includes(f));
  const names = bad.length === 1 ? `“${bad[0].name}”` : `${bad.length} berkas`;
  if (bad.length) reject(t, `${names} ditolak. Alat ini hanya menerima berkas ${label}.`);
  else if (good.length > 1 && !t.many) return reject(t, "Alat ini memproses satu berkas. Letakkan satu berkas saja.");
  else reveal(t.reason, false);
  if (!good.length || (good.length > 1 && !t.many)) return;
  const added = good.map(file => ({ file, meta: null }));
  if (t.key === "metadata" || (t.panel && t.entries.length)) emptyFields(t); // isiannya milik berkas sebelumnya
  t.entries = t.many ? [...t.entries, ...added] : added;
  hideText(t);
  renderFiles(t);
  if (from) added.slice(0, 6).forEach((entry, i) => land(from, $(".doc-ic", entry.row), i * ms("gap-file")));
  added.forEach(entry => inspect(t, entry));
}

/** P7: alasannya muncul di bawah area pilih berkas. Kalau alatnya sudah ditinggalkan, lewat notifikasi. */
function reject(t, message) {
  if (t.key !== tool || !shown(t.zone)) return showToast(message, "error", "Berkas tidak bisa dipakai");
  $("p", t.reason).textContent = message;
  reveal(t.reason, true);
  shake(t.zone, 6, "shake");
}

/** P6: ikon dokumen mendarat dari titik lepas ke barisnya. */
function land({ x, y }, icon, delay) {
  if (reduced() || !shown(icon)) return;
  const { left, top, width, height } = icon.getBoundingClientRect();
  const flying = icon.cloneNode(true);
  flying.classList.add("flying");
  document.body.append(flying);
  const at = (dx, dy, scale) => ({ transform: `translate(${dx}px, ${dy}px) scale(${scale})` });
  icon.style.visibility = "hidden";
  play(flying, [at(x - width, y - height, 2), at(left, top, 1)], { time: "slide", delay, stay: true }).then(() => {
    icon.style.visibility = "";
    flying.remove();
  });
}

/** Membaca jumlah halaman dan pratinjau. PDF yang terkunci atau rusak langsung ditolak (B16). */
async function inspect(t, entry) {
  let meta = {};
  try {
    if (isImage(entry.file)) meta = await inspectImage(entry.file);
    else if (KINDS[0].test.test(entry.file.name)) {
      const form = new FormData();
      form.append("file", entry.file);
      const data = await (await request("/api/toolbox/inspect", { method: "POST", body: form })).json();
      if (data.is_encrypted && t.takes !== "locked") throw Object.assign(new Error("PDF ini terkunci sandi. Buka kuncinya dulu di halaman Konten, lalu pilih lagi."), { code: "PDF_LOCKED" });
      if (!data.is_encrypted && t.takes === "locked") throw Object.assign(new Error("PDF ini bisa dibuka tanpa kata sandi."), { code: "NOT_LOCKED" });
      meta = data.is_encrypted ? { text: "Terkunci" } : {
        pages: data.page_count,
        size: data.dimensions && [data.dimensions.width, data.dimensions.height],
        unit: "pt",
        text: data.has_text_layer ? "Ada" : "Tidak ada (hasil pindai)",
        info: data.metadata || {},
        thumb: data.thumbnail
      };
    }
  } catch (error) {
    if (error.code === "PDF_UNREADABLE" && t.takes === "damaged") meta = { text: "Tidak terbaca" };
    else if (["PDF_LOCKED", "PDF_UNREADABLE", "NOT_LOCKED"].includes(error.code) && t.entries.includes(entry)) {
      removeEntry(t, entry, false);
      reject(t, `“${entry.file.name}” tidak bisa dipakai. ${error.message}`);
      return;
    }
  }
  if (!t.entries.includes(entry)) return; // berkasnya sudah diganti selama dibaca
  entry.meta = meta;
  if (t.key === "metadata" && meta.info) {
    for (const [field, id] of Object.entries(t.fields)) swap(byId(id), meta.info[field] || "");
  }
  renderFiles(t);
}

function inspectImage(file) {
  return new Promise(resolve => {
    const image = new Image();
    image.onload = () => resolve({ size: [image.naturalWidth, image.naturalHeight], unit: "px", thumb: image.src, text: "—" });
    image.onerror = () => { URL.revokeObjectURL(image.src); resolve({}); };
    image.src = URL.createObjectURL(file);
  });
}

function removeEntry(t, entry, byUser = true) {
  const index = t.entries.indexOf(entry);
  t.entries.splice(index, 1);
  if (!t.entries.length) { emptyFields(t); hideText(t); }
  renderFiles(t);
  if (byUser) (t.entries.length ? $(".file-remove-btn", t.entries[Math.min(index, t.entries.length - 1)].row) : t.input).focus();
}

const emptyFields = t => (t.clear || []).forEach(id => { byId(id).value = ""; forgive(id); });

function hideText(t) {
  if (t.key !== "text") return;
  t.text = "";
  reveal(byId("text-box"), false);
  fadeTo(byId("btn-copy-text"), false);
}

/** F13: kotaknya mengembang, lalu teksnya memudar masuk. */
function showText(t, text) {
  t.text = byId("text-output").value = text;
  reveal(byId("text-box"), true, { time: "slide" });
  enter(byId("text-output"), {}, { time: "slide", delay: ms("quick") });
  fadeTo(byId("btn-copy-text"), true);
}

/** P12. Barisnya sendiri tetap di tempatnya di DOM, tetangganya yang pindah, supaya fokus tidak lepas. */
function moveEntry(t, entry, step) {
  const from = t.entries.indexOf(entry), other = t.entries[from + step];
  if (!other) return;
  t.entries.splice(from, 1);
  t.entries.splice(from + step, 0, entry);
  entry.row.classList.add("lifted");
  flip(() => t.entries.map(e => e.row), () => entry.row[step > 0 ? "before" : "after"](other.row), { ease: "inout" });
  setTimeout(() => entry.row.classList.remove("lifted"), ms("base"));
  const button = $(`[data-step="${step}"]`, entry.row);
  renderFiles(t);
  (button.disabled ? $("[data-step]:not(:disabled)", entry.row) : button)?.focus();
}

function makeRow(t, entry) {
  const name = escapeHtml(entry.file.name);
  const row = document.createElement("div");
  row.className = "file-row fold";
  row.innerHTML = `<div class="file-item">
      <div class="file-main">${DOC_ICON}<div><b title="${name}">${name}</b><small>${formatBytes(entry.file.size)}</small></div></div>
      <div class="file-item-actions">
        ${t.many ? `<button type="button" class="file-move-btn" data-step="-1" aria-label="Naikkan ${name}">&uarr;</button>
        <button type="button" class="file-move-btn" data-step="1" aria-label="Turunkan ${name}">&darr;</button>` : ""}
        <button type="button" class="file-remove-btn" aria-label="Hapus ${name} dari daftar">&times;</button>
      </div>
    </div>`;
  $$(".file-move-btn", row).forEach(b => b.addEventListener("click", () => moveEntry(t, entry, Number(b.dataset.step))));
  $(".file-remove-btn", row).addEventListener("click", () => removeEntry(t, entry));
  return row;
}

/** Menyamakan baris di layar dengan t.entries. Baris yang sudah ada tidak dibuat ulang. */
function renderRows(t) {
  const { entries, list, box } = t;
  const kept = new Set(entries.map(entry => entry.row));
  const gone = $$(".file-row:not(.going)", list).filter(row => !kept.has(row));
  const added = entries.filter(entry => !entry.row);
  const opening = !isOpen(box);
  if (added.length) {
    $$(".file-row.going", list).forEach(row => row.remove()); // sisa gerak keluar tidak bercampur dengan yang baru
    if (!t.many) gone.splice(0).forEach(row => row.remove());
  }
  added.forEach((entry, i) => {
    entry.row = makeRow(t, entry);
    list.append(entry.row);
    const delay = Math.min(i, 5) * ms("gap-file");
    if (opening || !t.many) enter(entry.row.firstElementChild, {}, { delay }); // P8
    else { entry.row.classList.add("hidden"); expand(entry.row, { delay }); }
  });
  gone.forEach(row => { row.classList.add("going"); row.inert = true; });
  if (!entries.length) closeList(t, gone);
  else {
    reveal(box, true);
    gone.forEach(async row => { if (await slideOut(row)) collapse(row); }); // P9
  }
  entries.forEach(({ file, meta, row }, i) => {
    $$(".file-move-btn", row).forEach(b => { b.disabled = b.dataset.step === "-1" ? i === 0 : i === entries.length - 1; });
    swap($("small", row), `${meta?.pages ? `${meta.pages} halaman · ` : ""}${formatBytes(file.size)}`);
    if (meta?.unit === "px") images.set(row, meta.thumb);
  });
  for (const row of gone) if (images.has(row)) setTimeout(URL.revokeObjectURL, 1000, images.get(row)); // setelah pratinjaunya selesai pergi
}
const images = new WeakMap(); // baris -> alamat gambar di memori

const slideOut = (row, options) => play(row.firstElementChild, [look(row.firstElementChild) || {}, { transform: "translateX(-24px)", opacity: 0 }], { ease: "in", stay: true, ...options });

/** P10 dan P11: semua baris keluar dari bawah, lalu daftarnya menutup. */
async function closeList(t, rows) {
  if (!isOpen(t.box)) return;
  const one = rows.length === 1, time = one ? "base" : "quick";
  const gap = Math.min(ms("gap-row"), (ms("sequence") - ms(time)) / Math.max(1, rows.length - 1));
  await Promise.all(rows.toReversed().map((row, i) => slideOut(row, { time, delay: i * gap })));
  if (t.entries.length || !isOpen(t.box) || !rows.every(row => row.isConnected)) return; // sudah ada tindakan yang lebih baru
  if (await collapse(t.box, { keep: true })) $$(".file-row.going", t.list).forEach(row => row.remove());
}

function renderFiles(t) {
  const { entries } = t;
  renderRows(t);
  if (t.nameInput && !t.typedName) t.nameInput.value = entries.length ? t.name(entries[0].file.name) : "";
  if (t.clearButton) fadeTo(t.clearButton, entries.length > 0);
  if (t.key === "merge") reveal(byId("merge-helper"), entries.length === 1);
  if (t.hint) {
    const helper = byId(t.hint[0]), pages = entries[0]?.meta?.pages;
    if (pages) $("p", helper).textContent = t.hint[1](pages);
    reveal(helper, Boolean(pages));
  }
  t.panel?.update();
  updateRunButton(t);
  if (t.key === tool) updateInspector();
}

function updateRunButton(t) {
  t.button.disabled = t.running || t.entries.length < (t.min || 1);
  setBusy(t.button, t.running);
}

/** Kode kesalahan server yang berasal dari isian. Alasannya tampil di bawah kolomnya (F2). */
const FIELD_CODES = ["PAGES_NOT_NUMBERS", "PAGES_MISSING", "PAGE_OUT_OF_RANGE", "PAGES_ALL_DELETED", "RANGE_INVALID", "ORDER_INCOMPLETE", "NUMBER_FORMAT", "PASSWORD_WRONG", "PASSWORD_TOO_LONG"];
/** Isi kolom yang dikirim. Spasi di tepi kata sandi adalah bagian dari kata sandinya. */
const sent = field => ("raw" in field.dataset ? field.value : field.value.trim());

async function runTool(t) {
  if (t.button.disabled) return;
  if (t.need && !sent(byId(t.need[0]))) return complain(...t.need);
  const wrong = t.differs?.();
  if (wrong) return complain(...wrong);
  const problem = t.panel?.problem();
  if (problem) return t.need ? complain(t.need[0], problem) : t.panel.complain(problem);
  const files = t.entries.map(entry => entry.file);
  const form = new FormData();
  files.forEach(file => form.append(t.many ? "files" : "file", file));
  for (const [field, id] of Object.entries(t.fields || {})) form.append(field, sent(byId(id)));
  for (const [field, value] of Object.entries(t.extra?.() || {})) form.append(field, value);
  const name = t.nameInput?.value.trim() || t.name?.(files[0].name);

  t.running = true;
  updateRunButton(t);
  markWorking();
  let done = false, failed = false;
  try {
    const res = await request(`/api/toolbox/${t.url}`, { method: "POST", body: form });
    if (t.key === "text") {
      const { text } = await res.json();
      if (t.entries[0]?.file !== files[0]) return; // berkasnya sudah diganti
      if (text) showText(t, text); else hideText(t);
      done = Boolean(text);
      if (text) showToast("Teksnya tampil di bawah tombol.", "success", "Teks berhasil diambil");
      else showToast("PDF ini tidak berisi teks. Coba OCR Lokal di halaman Konversi.", "warning", "Tidak ada teks");
      return;
    }
    await saveResult(await res.blob(), name);
    done = true;
    const saved = Number(res.headers.get("X-Bytes-Saved"));
    if (saved > 0) showToast(`Ukurannya berkurang ${formatBytes(saved)}.`, "success", "Kompresi selesai");
    const tables = Number(res.headers.get("X-Tables")), scans = Number(res.headers.get("X-Scanned-Pages"));
    if (tables) showToast(`${tables} tabel diambil. Cocokkan dulu dengan PDF-nya sebelum dipakai.`, "success", "Tabel siap");
    if (Number(res.headers.get("X-Text-Kept") || 1) < .98) showToast("Sebagian teks tidak terbawa. Bandingkan hasilnya dengan PDF aslinya.", "warning");
    if (scans) showToast(`${scans} halaman hanya berisi gambar, jadi teksnya tidak ikut. Jalankan OCR Lokal dulu bila perlu.`, "warning");
    const rescued = Number(res.headers.get("X-Pages-Recovered"));
    if (rescued && res.headers.get("X-Was-Damaged") === "0") showToast("Berkas ini tidak rusak. Salinannya ditulis ulang supaya rapi.", "info", "Tidak ada yang rusak");
    else if (rescued) showToast(`${rescued} halaman diselamatkan. Periksa isinya sebelum berkas lama dihapus.`, "success", "PDF diperbaiki");
  } catch (error) {
    failed = error.message !== CANCELED;
    const field = FIELD_CODES.includes(error.code) && (t.need?.[0] || Object.values(t.fields || {})[0]);
    if (field && t.key === tool && shown(byId(field))) complain(field, error.message);
    else if (failed) showToast(error.message, "error", t.failed);
  } finally {
    t.running = false;
    updateRunButton(t);
    if (done || failed) setDone(t.button, "hold", done ? "done" : "fail"); // F10, F11
    markWorking();
    if (page === "history") loadAuditLog(); // A4
  }
}

/** Tanda kemajuan di bilah bawah dan bilah sisi. Proses tetap berjalan saat pindah halaman. */
function markWorking() {
  const running = Object.values(TOOLS).filter(t => t.running).map(t => t.key);
  const busyPages = new Set(running.map(key => toolButton(key).dataset.category));
  if (agent.running) busyPages.add("agent");
  toolButtons.forEach(b => b.classList.toggle("working", running.includes(b.dataset.tool)));
  $$(".nav-tab").forEach(b => {
    const busy = busyPages.has(b.dataset.page);
    if (!busy && b.classList.contains("working")) bounce($(".app", b), 8, 0); // D14
    b.classList.toggle("working", busy);
    b.setAttribute("aria-label", PAGES[b.dataset.page] + (busy ? ", sedang memproses" : ""));
  });
  onbeforeunload = busyPages.size && !inApp ? e => e.preventDefault() : null;
}

function initTools() {
  for (const t of Object.values(TOOLS)) {
    t.input.addEventListener("change", () => {
      const files = [...t.input.files];
      t.input.value = ""; // supaya berkas yang sama bisa dipilih lagi
      if (files.length) addFiles(t, files);
    });
    t.button.addEventListener("click", () => runTool(t));
    t.clearButton?.addEventListener("click", () => {
      t.entries = [];
      renderFiles(t);
      t.input.focus();
    });
    t.nameInput?.addEventListener("input", () => { t.typedName = Boolean(t.nameInput.value.trim()); });
    // Setelah dikosongkan, nama otomatis kembali.
    t.nameInput?.addEventListener("change", () => { if (!t.typedName) renderFiles(t); });
  }

  toolButtons.forEach(b => b.addEventListener("click", () => openTool(b.dataset.tool)));
  const search = byId("tool-search-input");
  search.addEventListener("input", () => filterTools());
  search.addEventListener("keydown", e => {
    if (e.key === "Enter" && search.value.trim()) toolButtons.filter(isOpen).sort((a, b) => a.style.order - b.style.order)[0]?.click();
    if (e.key === "Escape") { search.value = ""; filterTools(); }
  });
  byId("btn-clear-search").addEventListener("click", () => { search.value = ""; filterTools(); search.focus(); });

  $$("[data-angle]").forEach(b => b.addEventListener("click", () => {
    $$("[data-angle]").forEach(other => {
      other.classList.toggle("active", other === b);
      other.setAttribute("aria-pressed", String(other === b));
    });
    glide(byId("seg-mark"), b); // F4
    updateInspector();
  }));
  $$(".preset-chip").forEach(chip => chip.addEventListener("click", () => {
    swap(byId("pagenum-fmt"), chip.dataset.fmt); // F5
    forgive("pagenum-fmt");
    updateInspector();
  }));
  ["watermark-text", "watermark-opacity", "watermark-size", "pagenum-fmt"].forEach(id => byId(id).addEventListener("input", () => updateInspector()));

  const copy = byId("btn-copy-text");
  addFaces(copy, "", "Tersalin", "");
  copy.addEventListener("click", () => copyText(byId("text-output").value, copy));
  addEventListener("resize", perFrame(placeMarkers));
  document.fonts.ready.then(placeMarkers);
}

/** F12: tombolnya sendiri yang memberi tahu bahwa teksnya sudah tersalin. */
async function copyText(text, button) {
  try {
    await navigator.clipboard.writeText(text);
    setDone(button, "copied");
  } catch {
    showToast("Teks tidak bisa disalin. Pilih teksnya, lalu tekan Ctrl+C.", "error");
  }
}

// --- Tarik berkas ke mana pun di halaman alat (R6) ---
function initDrop() {
  const hasFiles = e => [...(e.dataTransfer?.types || [])].includes("Files");
  const zone = () => (TOOL_PAGES.includes(page) ? TOOLS[tool].zone : null);
  const highlight = target => $$(".dropzone").forEach(z => z.classList.toggle("dragover", z === target));
  const blocked = () => $(".modal-overlay:not(.hidden)");
  addEventListener("dragover", e => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = blocked() ? "none" : "copy";
    if (!blocked()) highlight(zone());
  });
  addEventListener("dragleave", e => { if (!e.relatedTarget) highlight(null); });
  addEventListener("drop", e => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    highlight(null);
    if (blocked()) return;
    if (zone()) addFiles(TOOLS[tool], [...e.dataTransfer.files], { x: e.clientX, y: e.clientY });
    else showToast("Buka halaman alat dulu, lalu letakkan berkas di sana.", "error", "Berkas tidak diterima");
  });
}

// --- Inspektor: selalu mengikuti alat yang sedang tampil (B7) ---
const PAPER = { width: 190, height: 209, a4: [595, 842] };
const WATERMARK_BASE = 36; // ukuran huruf .wm-text di styles.css. Ukuran lain memakai skala, supaya geraknya mulus.
const sheet = { file: undefined, turn: 0 }; // lembar yang sedang tampil

function updateInspector({ still = false } = {}) {
  const { file, meta } = TOOLS[tool].entries[0] || {};
  [ // I4
    ["inspector-name", file?.name || "Belum ada file"],
    ["inspector-status-flag", file ? (meta ? "Siap diproses" : "Memeriksa…") : ""],
    ["inspector-pages", meta?.pages ? `${meta.pages} halaman` : "—"],
    ["inspector-size", file ? formatBytes(file.size) : "—"],
    ["inspector-dim", meta?.size ? `${meta.size.map(n => decimal.format(n)).join(" × ")} ${meta.unit}` : "—"],
    ["inspector-text", meta?.text || "—"],
    ["inspector-title", [meta?.info?.title, meta?.info?.author].filter(Boolean).join(", ") || "—"]
  ].forEach(([id, value], i) => {
    if (still) byId(id).textContent = value;
    else swap(byId(id), value, { delay: i * ms("gap-info") });
  });
  byId("inspector-name").title = file?.name || "";
  showSheet(file, meta, still);
}

function showSheet(file, meta, still) {
  const tilt = byId("paper-tilt"), paper = byId("cad-paper-sheet"), shadow = $(".paper-shadow", tilt), thumb = byId("inspector-thumb");
  const replaced = file !== sheet.file;
  const old = replaced && !still && shown(tilt) ? copySheet(tilt) : null;
  const [oldWidth, oldHeight] = [paper.offsetWidth, paper.offsetHeight];
  if (replaced) tilt.classList.add("still"); // lembar baru datang dengan bentuknya sendiri, bukan berubah dari yang lama
  sheet.file = file;

  const [width, height] = meta?.size || PAPER.a4;
  const scale = Math.min(PAPER.width / width, PAPER.height / height);
  tilt.style.setProperty("--pw", `${width * scale}px`);
  tilt.style.setProperty("--ph", `${height * scale}px`);
  paper.classList.toggle("loading", Boolean(file && !meta)); // I3
  show(thumb, Boolean(meta?.thumb));
  thumb.src = meta?.thumb || "data:,";

  // I5: lewat arah terdekat. Setengah putaran selalu searah jarum jam.
  const rotated = Boolean(tool === "rotate" && file);
  const step = (((rotated ? angle() : 0) - sheet.turn) % 360 + 540) % 360 - 180;
  sheet.turn = replaced ? (rotated ? angle() : 0) : sheet.turn + (step === -180 ? 180 : step);
  tilt.style.setProperty("--turn", `${sheet.turn}deg`);
  const badge = byId("cad-transform-badge");
  if (rotated) swap(badge, `${angle()}°`);
  fadeTo(badge, rotated);

  // I6
  const stamp = byId("paper-wm-live"), text = $(".wm-text", stamp);
  text.textContent = byId("watermark-text").value;
  text.style.opacity = byId("watermark-opacity").value;
  text.style.scale = (Number(byId("watermark-size").value) || WATERMARK_BASE) * scale / WATERMARK_BASE;
  fadeTo(stamp, tool === "watermark" && Boolean(file));
  // I7
  const number = byId("paper-pgnum-live");
  swap(number, byId("pagenum-fmt").value.replaceAll("{page}", 1).replaceAll("{total}", meta?.pages || 1));
  fadeTo(number, tool === "page-numbers" && Boolean(file));

  if (replaced) {
    void tilt.offsetWidth;
    tilt.classList.remove("still");
  }
  if (old && file) { // I1
    enter(tilt, { transform: "translateX(110%)" }, { time: "slide" }).then(() => old.remove());
  } else if (old) { // I2
    tilt.after(old);
    play(old, [{}, { transform: "translateY(12px)", opacity: 0 }], { ease: "in", stay: true }).then(() => old.remove());
    enter(tilt);
  } else if (!replaced && !still && paper.offsetWidth && (oldWidth !== paper.offsetWidth || oldHeight !== paper.offsetHeight)) {
    const from = { transform: `scale(${oldWidth / paper.offsetWidth}, ${oldHeight / paper.offsetHeight})` };
    [paper, shadow].forEach(el => play(el, [from, {}]));
  }
}

/** Salinan lembar yang sedang tampil, supaya yang lama masih terlihat saat yang baru datang. */
function copySheet(tilt) {
  $$(".sheet-copy").forEach(el => el.remove());
  const copy = tilt.cloneNode(true);
  copy.classList.add("sheet-copy");
  copy.setAttribute("aria-hidden", "true");
  [copy, ...$$("[id]", copy)].forEach(el => el.removeAttribute("id"));
  tilt.before(copy);
  return copy;
}

/** I8: kertas miring mengikuti kursor, bayangannya bergeser ke arah sebaliknya. */
function initTilt() {
  const stage = $(".cad-stage"), tilt = byId("paper-tilt"), most = 4;
  const lean = (x, y) => Object.entries({ "--rx": `${-y}deg`, "--ry": `${x}deg`, "--sx": `${-x}px`, "--sy": `${-y}px` }).forEach(([name, value]) => tilt.style.setProperty(name, value));
  stage.addEventListener("pointermove", perFrame(e => {
    if (reduced() || e.pointerType === "touch" || !stage.matches(":hover")) return;
    const { left, top, width, height } = stage.getBoundingClientRect();
    tilt.classList.add("following");
    lean(((e.clientX - left) / width * 2 - 1) * most, ((e.clientY - top) / height * 2 - 1) * most);
  }));
  stage.addEventListener("pointerleave", () => { tilt.classList.remove("following"); lean(0, 0); });
}

// --- Nama operasi, dipakai oleh Agen dan Log Audit ---
const OPERATIONS = {
  pdf_merge: "Gabungkan PDF", pdf_split: "Pisahkan PDF", pdf_compress: "Kompres PDF", pdf_rotate: "Putar halaman",
  pdf_reorder: "Susun ulang halaman", pdf_delete_pages: "Hapus halaman", pdf_extract_pages: "Ekstrak halaman",
  pdf_watermark: "Beri watermark", pdf_page_numbers: "Nomor halaman", pdf_metadata: "Metadata", pdf_to_images: "PDF ke gambar",
  images_to_pdf: "Gambar ke PDF", pdf_extract_text: "Ekstrak teks", ocr_document: "OCR lokal",
  pdf_to_word: "PDF ke Word", pdf_to_excel: "PDF ke Excel",
  pdf_crop: "Potong tepi", pdf_sign: "Tanda tangan", pdf_fill_form: "Isi formulir", pdf_repair: "Perbaiki PDF",
  pdf_redact: "Sensor", pdf_protect: "Kunci PDF", pdf_unlock: "Buka kunci PDF", office_convert_to_pdf: "Word ke PDF",
  fs_list_dir: "Baca isi folder", fs_inspect_file: "Periksa berkas", fs_search_files: "Cari berkas", fs_create_dir: "Buat folder",
  fs_rename_file: "Ganti nama", fs_safe_move: "Pindahkan berkas", fs_safe_copy: "Salin berkas", fs_safe_recycle: "Pindahkan ke Recycle Bin"
};
const operationName = id => OPERATIONS[id] || id;

// --- Agen ---
const agent = { plan: null, prompt: "", running: false, finished: false };
const PROGRESS_EVERY = 400;

function initAgent() {
  const promptInput = byId("agent-prompt");
  addFaces(byId("btn-generate-plan"), "Menyusun…");
  addFaces(byId("btn-execute-plan"), "Menjalankan…");
  $$(".chip").forEach(chip => chip.addEventListener("click", () => {
    swap(promptInput, chip.dataset.prompt, { time: "base" }); // G2
    forgive("agent-prompt");
    promptInput.focus();
  }));
  byId("btn-generate-plan").addEventListener("click", makePlan);
  byId("btn-execute-plan").addEventListener("click", startPlan);
  byId("btn-clear-plan").addEventListener("click", clearPlan);
}

function updateAgentButtons() {
  const run = byId("btn-execute-plan");
  run.disabled = agent.running || agent.finished || !agent.plan?.steps?.length;
  setBusy(run, agent.running);
  byId("btn-clear-plan").disabled = byId("btn-generate-plan").disabled = agent.running;
}

/** G9: langkah keluar dari bawah, lalu keadaan kosong kembali. */
function clearPlan() {
  const container = byId("plan-container"), cards = $$(".step-card", container).reverse();
  const gap = Math.min(ms("gap-row"), ms("sequence") / Math.max(1, cards.length));
  const wait = cards.length * gap;
  agent.plan = null;
  cards.forEach((card, i) => play(card, [look(card) || {}, { transform: "translateY(8px)", opacity: 0 }], { time: "quick", ease: "in", delay: i * gap, stay: true }));
  vanish(container, {}, { box: boxOf(container), delay: wait });
  appear(byId("plan-empty-placeholder"), {}, { delay: wait + ms("quick") });
  byId("agent-prompt").focus();
}

async function makePlan() {
  const button = byId("btn-generate-plan");
  const prompt = byId("agent-prompt").value.trim();
  if (button.disabled) return;
  if (!prompt) return complain("agent-prompt", "Tulis instruksinya dulu, atau pilih salah satu contoh perintah.");
  const folder = byId("agent-working-dir").value.trim();
  if (!folder && inApp) {
    complain("agent-working-dir", "Pilih dulu folder yang berisi dokumennya.");
    byId("btn-pick-folder").focus();
    return;
  }
  button.disabled = true;
  setBusy(button, true);
  try {
    const { plan } = await postJson("/api/agent/plan", { prompt, source_dir: folder || "." });
    Object.assign(agent, { plan, prompt, finished: false });
    renderPlan(plan);
    updateAgentButtons();
  } catch (error) {
    showToast(error.message, "error", "Rencana tidak bisa disusun");
  } finally {
    button.disabled = agent.running;
    setBusy(button, false);
  }
}

/** G4 */
function renderPlan(plan) {
  const files = plan.files ? (plan.files.length ? ` · ${plan.files.length} berkas: ${fileNames(plan.files)}` : " · tidak ada berkas yang cocok di folder ini") : "";
  byId("plan-summary").textContent = plan.summary + files;
  byId("plan-steps-list").innerHTML = plan.steps?.length
    ? plan.steps.map((step, i) => `
      <div class="step-card ${step.is_destructive ? "destructive" : ""}">
        <div class="step-badge"><span>${i + 1}</span>${mark(CHECK, "ok-mark")}${mark(CROSS, "no-mark")}</div>
        <div class="step-desc">${escapeHtml(step.description)}<small>${escapeHtml(operationName(step.tool_name))}</small><div class="fold step-reason hidden"><p></p></div></div>
        <div class="step-status">${step.is_destructive ? "Perlu izin" : "Siap"}</div>
        <div class="step-progress"><i></i></div>
      </div>`).join("")
    : `<p class="step-none">Belum ada langkah untuk instruksi ini. Tulis dengan kata lain, atau pilih contoh perintah.</p>`;
  const empty = byId("plan-empty-placeholder"), container = byId("plan-container");
  if (isOpen(empty)) vanish(empty, {}, { box: boxOf(empty) });
  byId("execution-result-box").classList.add("hidden");
  settle(byId("execution-result-box"));
  container.classList.remove("hidden");
  settle(container);
  enter($(".plan-header", container), {}, { time: "slide" });
  $$(".step-card,.step-none", container).forEach((card, i) => enter(card, { transform: "translateY(24px)" }, { delay: Math.min(i, 7) * ms("gap-part") }));
}

const STEP_STATUS = {
  PENDING: ["", () => "Menunggu"],
  RUNNING: ["active-running", s => (s.total > 1 ? `${s.done} dari ${s.total} berkas` : "Memproses…")],
  COMPLETED: ["completed", () => "Selesai"],
  FAILED: ["failed", () => "Gagal"],
  SKIPPED: ["", () => "Tidak dijalankan"]
};

/** G5 sampai G7. reason: alasan untuk langkah yang gagal. */
function showSteps(steps, reason = "") {
  let finished = 0; // yang selesai bersamaan tetap dicentang satu per satu
  $$(".step-card").forEach((card, i) => {
    const step = steps[i];
    if (!step) return;
    const [className, text] = STEP_STATUS[step.status];
    const changed = !className || !card.classList.contains(className);
    if (step.status === "COMPLETED" && changed) card.style.setProperty("--order", finished++);
    card.classList.remove("active-running", "completed", "failed");
    if (className) card.classList.add(className);
    card.classList.toggle("waiting", step.status === "RUNNING" && !(step.total > 1));
    card.style.setProperty("--done", step.total ? step.done / step.total : 0);
    swap($(".step-status", card), text(step));
    if (step.status === "FAILED" && changed) shake(card);
    const note = $(".step-reason", card), failed = step.status === "FAILED" && Boolean(reason);
    if (failed) $("p", note).textContent = reason;
    reveal(note, failed);
  });
}

async function startPlan() {
  const { plan } = agent;
  if (byId("btn-execute-plan").disabled) return;
  if (plan.requires_confirmation) {
    const files = plan.files ? ` Berkas yang terkena (${plan.files.length}): ${fileNames(plan.files, 10)}.` : "";
    const agreed = await confirmAction({
      title: "Lanjutkan tindakan permanen?",
      text: `Rencana “${plan.summary}” mengubah atau memindahkan berkas asli.${files}`,
      proceed: "Jalankan"
    });
    if (!agreed) return showToast("Rencana tidak dijalankan.", "info", "Dibatalkan");
  }

  agent.running = true;
  updateAgentButtons();
  markWorking();
  reveal(byId("execution-result-box"), false);
  showSteps(plan.steps.map(() => ({ status: "PENDING" })));
  const stopWatching = watchProgress(plan.plan_id);
  let done = false;
  try {
    const report = await postJson("/api/agent/execute", { plan, prompt: agent.prompt, confirmed: Boolean(plan.requires_confirmation) });
    stopWatching();
    const failedAt = report.failed_step ? plan.steps.findIndex(s => s.step_id === report.failed_step) : Infinity;
    showSteps(plan.steps.map((_, i) => ({ status: i < failedAt ? "COMPLETED" : i === failedAt ? "FAILED" : "SKIPPED" })), report.error || report.error_report?.user_message);
    agent.finished = done = report.status === "COMPLETED" || report.status === "PARTIAL";
    renderReport(report);
  } catch (error) {
    stopWatching();
    showSteps(plan.steps.map(() => ({ status: "SKIPPED" })));
    showToast(error.message, "error", "Rencana gagal dijalankan");
  } finally {
    agent.running = false;
    updateAgentButtons();
    setDone(byId("btn-execute-plan"), "hold", done ? "done" : "fail");
    markWorking();
    if (page === "history") loadAuditLog();
  }
}

/** Menanyakan kemajuan sampai rencana selesai (B15). Membalas fungsi untuk berhenti. */
function watchProgress(planId) {
  let watching = true;
  (async () => {
    while (watching) {
      try {
        const res = await apiFetch(`/api/agent/progress/${encodeURIComponent(planId)}`);
        if (!res.ok) return;
        const { steps } = await res.json();
        if (watching && steps.length) showSteps(steps);
      } catch { return; }
      await new Promise(resolve => setTimeout(resolve, PROGRESS_EVERY));
    }
  })();
  return () => { watching = false; };
}

function renderReport(report) {
  const card = byId("execution-result-card");
  const failed = !agent.finished;
  const outputs = report.final_outputs || (report.final_output ? [report.final_output] : []);
  const files = report.file_results || [];
  const error = report.error || report.error_report?.user_message || report.message;
  const title = files.length ? `${report.files_succeeded} berhasil, ${report.files_failed} gagal` : failed ? "Rencana terhenti" : "Selesai";
  const row = (name, note, ok) => `
    <div class="file-item"><div class="file-main">${DOC_ICON}<div><b>${escapeHtml(name)}</b><small>${escapeHtml(note)}</small></div></div>
      <span class="${ok ? "ok" : "err"}">${ok ? "Berhasil" : "Gagal"}</span></div>`;
  // Hasil gabungan tidak punya laporan per berkas sumber, jadi hasilnya ditulis tersendiri.
  const separate = !failed && !files.some(f => f.outputs?.includes(outputs[0])) ? outputs : [];

  card.className = `execution-result-card ${failed || report.files_failed ? "has-failure" : ""}`;
  card.innerHTML = `
    <div class="report-head">
      <strong class="${failed || report.files_failed ? "err" : "ok"}">${mark(failed || report.files_failed ? CROSS : CHECK)}${title}</strong>
      <div class="head-actions">
        ${report.extracted_text ? `<button type="button" class="btn btn-secondary" id="btn-agent-copy-text">Salin Teks</button>
          <button type="button" class="btn btn-secondary" id="btn-agent-save-txt">Simpan .TXT</button>` : ""}
        ${outputs.length === 1 ? '<button type="button" class="btn btn-secondary" id="btn-agent-download-file">Simpan salinan</button>' : ""}
        ${outputs.length ? '<button type="button" class="btn btn-secondary app-only" id="btn-agent-reveal">Tampilkan di folder</button>' : ""}
      </div>
    </div>
    ${failed && error && !$(".step-card.failed") ? `<p class="report-note">${escapeHtml(error)}</p>` : ""}
    ${outputs.length ? `<p class="report-note">Hasil di folder <code>${escapeHtml(folderOf(outputs[0]))}</code></p>` : ""}
    ${separate.slice(0, 50).map(path => row(lastPart(path), "Hasil", true)).join("")}
    ${files.map(f => row(f.name, f.success ? fileNames(f.outputs || []) || "Tidak ada berkas baru" : f.error, f.success)).join("")}
    ${report.extracted_text ? `<pre class="agent-text-preview scroller">${escapeHtml(report.extracted_text)}</pre>` : ""}`;
  reveal(byId("execution-result-box"), true, { time: "slide" }); // G8

  const text = report.extracted_text, copy = byId("btn-agent-copy-text");
  if (copy) {
    addFaces(copy, "", "Tersalin", "");
    copy.addEventListener("click", () => copyText(text, copy));
  }
  byId("btn-agent-save-txt")?.addEventListener("click", () =>
    saveResult(new Blob([text], { type: "text/plain;charset=utf-8" }), "hasil_ekstraksi.txt").catch(() => {}));
  byId("btn-agent-reveal")?.addEventListener("click", () => window.revealFile(outputs[0]));
  byId("btn-agent-download-file")?.addEventListener("click", async e => {
    e.currentTarget.disabled = true;
    try {
      const res = await request(`/api/system/download-file?path=${encodeURIComponent(outputs[0])}`);
      await saveResult(await res.blob(), lastPart(outputs[0]));
    } catch (err) {
      if (err.message !== CANCELED) showToast(err.message, "error", "Gagal menyimpan salinan");
    } finally {
      byId("btn-agent-download-file").disabled = false;
    }
  });
}

// --- Log Audit ---
const clockTime = new Intl.DateTimeFormat("id-ID", { hour: "2-digit", minute: "2-digit" });
const dayMonth = new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "short" });

function formatWhen(timestamp, now = new Date()) {
  const date = new Date(timestamp);
  const midnight = d => new Date(d.getFullYear(), d.getMonth(), d.getDate());
  const daysAgo = Math.round((midnight(now) - midnight(date)) / 86400000);
  const day = daysAgo === 0 ? "Hari ini" : daysAgo === 1 ? "Kemarin" : dayMonth.format(date) + (date.getFullYear() === now.getFullYear() ? "" : ` ${date.getFullYear()}`);
  return `${day} ${clockTime.format(date).replace(":", ".")}`;
}

const formatDuration = ms => (ms < 1000 ? `${Math.max(1, Math.round(ms))} ms` : `${decimal.format(ms / 1000)} detik`);

const AUDIT_PARTS = { table: "audit-table-stage", empty: "audit-empty", error: "audit-error", loading: "audit-loading" };
const auditRows = new Map(); // kunci catatan -> baris tabelnya
let auditRequest = 0;

function showAudit(part) {
  const before = Object.keys(AUDIT_PARTS).find(key => isOpen(byId(AUDIT_PARTS[key])));
  fadeTo(byId("btn-clear-audit"), part === "table");
  if (before === part) return;
  if (before) vanish(byId(AUDIT_PARTS[before]), {}, { box: boxOf(byId(AUDIT_PARTS[before])) });
  appear(byId(AUDIT_PARTS[part]), {}, { time: "slide", delay: part === "empty" && before === "table" ? ms("quick") : 0 });
  if (part === "empty") calm(byId("audit-empty")); // A1
  if (part === "table" && before === "empty") enter($("thead", byId("audit-table-stage")), { transform: "translateY(-10px)" }, { time: "slide" }); // A3
}

async function loadAuditLog() {
  const turn = ++auditRequest;
  if (!Object.values(AUDIT_PARTS).some(id => isOpen(byId(id)))) showAudit("loading"); // A7
  try {
    const { records } = await (await request("/api/system/history?limit=200")).json();
    if (turn === auditRequest) renderAudit(records);
  } catch (error) {
    if (turn !== auditRequest) return;
    $("p", byId("audit-error")).textContent = error.message;
    showAudit("error");
  }
}

function renderAudit(records) {
  const body = byId("audit-table-body"), known = auditRows.size > 0, loaded = !isOpen(byId("audit-loading"));
  const wanted = records.map(r => {
    const key = `${r.timestamp} ${r.event_id || r.tool_name}`;
    const row = auditRows.get(key) || document.createElement("tr");
    if (!row.cells.length) {
      row.innerHTML = `
        <td></td>
        <td><strong>${escapeHtml(operationName(r.tool_name))}</strong></td>
        <td>${Number(r.input_file_count) || 0}</td>
        <td>${Number(r.output_file_count) || 0}</td>
        <td>${formatDuration(Number(r.duration_ms) || 0)}</td>
        <td class="${r.success ? "ok" : "err"}"><i class="dot"></i>${r.success ? "Berhasil" : `Gagal${r.reason ? `: ${escapeHtml(r.reason)}` : ""}`}</td>`;
      if (loaded) row.classList.add("fresh"); // A4
    }
    row.cells[0].textContent = formatWhen(r.timestamp);
    return [key, row];
  });
  const rows = wanted.map(([, row]) => row);
  const change = () => {
    auditRows.clear();
    wanted.forEach(([key, row]) => auditRows.set(key, row));
    body.replaceChildren(...rows);
  };
  if (rows.length) showAudit("table");
  const added = rows.filter(row => !row.isConnected);
  if (known && added.length && added.length < rows.length) flip(() => rows.slice(0, 30), change, { from: { transform: "translateY(-46px)" } });
  else {
    change();
    if (loaded) added.slice(0, 8).forEach((row, i) => enter(row, { transform: "translateY(8px)" }, { time: "slide", delay: i * ms("gap-row") })); // A3
  }
  if (!rows.length) showAudit("empty");
}

/** Ikon tombolnya berputar sampai pekerjaannya selesai (S11). */
async function spinWhile(button, work) {
  if (button.hasAttribute("aria-busy")) return;
  const stop = spin($(".ui", button));
  button.setAttribute("aria-busy", "true");
  try { await work(); } finally { stop(); button.removeAttribute("aria-busy"); }
}

async function clearAuditLog() {
  const agreed = await confirmAction({
    title: "Kosongkan log audit?",
    text: "Semua catatan operasi dihapus dan tidak bisa dikembalikan. Dokumen Anda tidak berubah.",
    proceed: "Kosongkan"
  });
  if (!agreed) return;
  try {
    await request("/api/system/history", { method: "DELETE" });
    // A6: baris yang terlihat memudar dari bawah, lalu keadaan kosong muncul.
    const rows = $$("tr", byId("audit-table-body")).slice(0, 20).reverse(), gap = (ms("sequence") - ms("quick")) / Math.max(1, rows.length);
    await Promise.all(rows.map((row, i) => play(row, [{}, { opacity: 0 }], { time: "quick", ease: "in", delay: i * Math.min(gap, ms("gap-row")), stay: true })));
    await loadAuditLog();
    showToast("Log audit sudah kosong.", "success");
  } catch (error) {
    showToast(error.message, "error", "Log tidak bisa dikosongkan");
  }
}

// --- Pengaturan: keadaan mesin dan batas folder ---
async function loadSystemHealth() {
  try {
    const { version, privacy, engines, sandbox } = await (await request("/api/system/health")).json();
    const set = (id, text, tone = "") => {
      const el = byId(id), className = `val ${tone}`.trim();
      if (el.className === className && el.textContent === text) return;
      el.className = className;
      el.textContent = text;
      enter(el, { transform: "scale(.8)" }, { ease: "pop" }); // A9
    };
    set("sys-airgap", privacy.air_gap_mode ? "Aktif" : "Tidak aktif", privacy.air_gap_mode ? "ok" : "err");
    set("sys-cloud", privacy.allow_cloud_ai ? "Diizinkan" : "Diblokir", privacy.allow_cloud_ai ? "err" : "");
    set("sys-app", `Versi ${version}`);
    set("sys-pymupdf", `Siap (${engines.pymupdf_version})`, "ok");
    const word = engines.office_conversion.can_convert_office_to_pdf;
    set("sys-office", word ? "Siap (.docx)" : "Tidak tersedia", word ? "ok" : "err");
    set("sys-ocr", engines.ocr_available ? "Siap" : "Belum terpasang", engines.ocr_available ? "ok" : "err");
    show(byId("sys-ocr-note"), !engines.ocr_available);
    set("sys-workspace", sandbox.workspace_root);
    set("sys-allowed-roots", sandbox.allowed_roots.join("\n"));
    reveal(byId("system-error"), false);
  } catch (error) {
    $("p", byId("system-error")).textContent = `Keadaannya tidak bisa dibaca. ${error.message}`;
    reveal(byId("system-error"), true);
  }
}

// --- Mulai ---
initTools();
initDrop();
initTilt();
initAgent();
byId("btn-refresh-audit").addEventListener("click", e => spinWhile(e.currentTarget, loadAuditLog));
byId("btn-clear-audit").addEventListener("click", clearAuditLog);
byId("btn-refresh-health").addEventListener("click", e => spinWhile(e.currentTarget, loadSystemHealth));
$('[data-retry="audit"]').addEventListener("click", loadAuditLog);
$('[data-retry="system"]').addEventListener("click", loadSystemHealth);
$$(".nav-tab").forEach(b => b.addEventListener("click", () => showPage(b.dataset.page)));
showPage(PAGES[prefs.get("page")] ? prefs.get("page") : "pages");
