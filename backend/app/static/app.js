// ZEROo Local Document Agent: halaman, alat PDF, agen, log audit, dan status sistem.
// Menu, bilah bawah, Spotlight, dan pintasan ada di macos.js. Tambahan aplikasi desktop ada di desktop.js.

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const byId = id => document.getElementById(id);
const show = (el, visible) => el.classList.toggle("hidden", !visible);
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
  const dismiss = () => {
    toast.classList.add("out");
    setTimeout(() => toast.remove(), 280);
  };
  $(".toast-close", toast).addEventListener("click", dismiss);
  $(".toast-action", toast)?.addEventListener("click", () => { dismiss(); action.run(); });
  const container = byId("toast-container");
  container.append(toast);
  while (container.children.length > MAX_TOASTS) container.firstElementChild.remove();
  setTimeout(dismiss, action || type === "error" ? 9000 : 4500);
}

// --- Dialog ---
function openDialog(modal, firstFocus) {
  const before = document.activeElement;
  show(modal, true);
  $$(".app-main,.dock").forEach(el => { el.inert = true; });
  firstFocus.focus();
  return () => {
    show(modal, false);
    $$(".app-main,.dock").forEach(el => { el.inert = false; });
    before?.focus?.();
  };
}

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
let page = null;
let tool = null; // alat yang sedang tampil
const lastTool = Object.fromEntries(TOOL_PAGES.map(p => [p, $(`.tool-btn[data-category="${p}"]`).dataset.tool]));
const scrolls = {};

function showPage(next, nextTool = null) {
  if (page && TOOL_PAGES.includes(page)) scrolls[tool] = workspaceEl.scrollTop;
  page = next;
  byId("mb-app").textContent = PAGES[page];
  $$(".nav-tab").forEach(b => {
    b.classList.toggle("active", b.dataset.page === page);
    if (b.dataset.page === page) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  const section = TOOL_PAGES.includes(page) ? "toolbox" : page;
  $$(".tab-content").forEach(el => el.classList.toggle("active", el.id === `tab-${section}`));
  if (section === "toolbox") showTool(nextTool || lastTool[page]);
  if (page === "history") loadAuditLog();
  if (page === "system") loadSystemHealth();
  prefs.set("page", page);
}

function showTool(key) {
  const changed = key !== tool;
  tool = lastTool[page] = key;
  $$(".tool-pane").forEach(p => p.classList.toggle("active", p.id === `pane-${key}`));
  byId("tool-search-input").value = "";
  filterTools();
  workspaceEl.scrollTop = scrolls[key] || 0;
  updateInspector();
  if (changed) playIcon(byId(`pane-${key}`));
}

const openTool = key => showPage($(`.tool-btn[data-tool="${key}"]`).dataset.category, key);

function playIcon(pane) {
  const head = $(".pane-head", pane);
  head.classList.remove("play");
  void head.offsetWidth;
  head.classList.add("play");
}

// Tanpa kata kunci: alat di halaman ini. Dengan kata kunci: semua halaman, disertai nama halamannya.
function filterTools() {
  const typed = byId("tool-search-input").value.trim();
  const query = typed.toLowerCase();
  let found = 0;
  $$(".tool-btn").forEach(b => {
    const here = b.dataset.category === page;
    const match = query ? $(".tool-name", b).textContent.toLowerCase().includes(query) || b.dataset.tool.includes(query) : here;
    show(b, match);
    show($(".tool-page", b), Boolean(query) && !here);
    b.classList.toggle("active", b.dataset.tool === tool);
    found += match;
  });
  show(byId("tool-search-empty"), !found);
  $("p", byId("tool-search-empty")).textContent = `Tidak ada alat bernama “${typed}”.`;
}

// --- Alat PDF ---
const PAGE_COUNT = count => `Dokumen memiliki ${count} halaman.`;

// name: nama hasil bila pengguna tidak mengetiknya. fields: isian yang dikirim. clear: isian yang dikosongkan
// saat berkas dihapus. need: isian yang harus terisi. hint: petunjuk setelah jumlah halaman diketahui.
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
    need: ["reorder-seq", "Tulis urutan halaman yang baru, misalnya 3, 1, 2."],
    hint: ["reorder-helper", n => `${PAGE_COUNT(n)} Tulis semua nomornya dalam urutan baru${n > 1 && n < 9 ? `, misalnya ${Array.from({ length: n }, (_, i) => n - i).join(", ")}` : ""}.`],
    busy: "Menyusun ulang…", failed: "Gagal menyusun ulang"
  },
  "delete-pages": {
    url: "delete-pages", name: f => `deleted_${f}`, fields: { pages: "delete-pages-input" }, clear: ["delete-pages-input"],
    need: ["delete-pages-input", "Tulis nomor halaman yang ingin dihapus, misalnya 2, 4."],
    hint: ["delete-pages-helper", PAGE_COUNT], busy: "Menghapus…", failed: "Gagal menghapus halaman"
  },
  "extract-pages": {
    url: "extract-pages", name: f => `extracted_${f}`, fields: { pages: "extract-pages-input" }, clear: ["extract-pages-input"],
    need: ["extract-pages-input", "Tulis nomor halaman yang ingin diambil, misalnya 1, 3."],
    hint: ["extract-pages-helper", PAGE_COUNT], busy: "Mengambil halaman…", failed: "Gagal mengambil halaman"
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
    entries: [], // berkas yang dipilih: { file, meta }
    typedName: false, // nama hasil diketik pengguna, jadi tidak diganti
    running: false,
    input: byId(`input-${key}`),
    list: byId(t.many ? `list-${key}` : `selected-${key}`),
    button: byId(`btn-run-${key}`),
    clearButton: byId(`btn-clear-${key}`),
    nameInput: byId(`filename-${key}`)
  });
  t.label = t.button.textContent;
  t.kinds = KINDS.filter(k => t.input.accept.split(",").includes(k.accept));
}

const angle = () => Number($("[data-angle].active").dataset.angle);

const DOC_ICON = '<svg class="doc-ic" viewBox="0 0 24 30" aria-hidden="true"><path d="M4 .5h11l8.5 8.5v18a2.5 2.5 0 0 1-2.5 2.5H4A2.5 2.5 0 0 1 1.5 27V3A2.5 2.5 0 0 1 4 .5z" fill="#fff" stroke="#c4c8d0"/><path d="M15 .5L23.5 9H17a2 2 0 0 1-2-2z" fill="#dfe3ea"/><path d="M4.5 19h16v6h-16z" fill="#ec3b2e"/><path d="M7 13h11 M7 16h7" stroke="#b9c0cc" stroke-width="1.5"/></svg>';

function addFiles(t, files) {
  const label = t.kinds.map(k => k.label).join(" atau ");
  const good = files.filter(f => t.kinds.some(k => k.test.test(f.name)));
  const bad = files.filter(f => !good.includes(f));
  if (bad.length) {
    const names = bad.length === 1 ? `“${bad[0].name}”` : `${bad.length} berkas`;
    showToast(`${names} ditolak. Alat ini hanya menerima berkas ${label}.`, "error", "Jenis berkas tidak sesuai");
  }
  if (!good.length) return;
  if (good.length > 1 && !t.many) {
    showToast("Alat ini memproses satu berkas. Letakkan satu berkas saja.", "error", "Terlalu banyak berkas");
    return;
  }
  const added = good.map(file => ({ file, meta: null }));
  t.entries = t.many ? [...t.entries, ...added] : added;
  if (t.key === "metadata") emptyFields(t);
  hideText(t);
  renderFiles(t);
  added.forEach(entry => inspect(t, entry));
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
      if (data.is_encrypted) throw Object.assign(new Error("PDF ini terkunci sandi. Buka kuncinya dulu, lalu pilih lagi."), { code: "PDF_LOCKED" });
      meta = {
        pages: data.page_count,
        size: data.dimensions && [data.dimensions.width, data.dimensions.height],
        unit: "pt",
        text: data.has_text_layer ? "Ada" : "Tidak ada (hasil pindai)",
        info: data.metadata || {},
        thumb: data.thumbnail
      };
    }
  } catch (error) {
    if (["PDF_LOCKED", "PDF_UNREADABLE"].includes(error.code) && t.entries.includes(entry)) {
      removeEntry(t, entry, false);
      showToast(error.message, "error", `“${entry.file.name}” tidak bisa dipakai`);
      return;
    }
  }
  if (!t.entries.includes(entry)) return; // berkasnya sudah diganti selama dibaca
  entry.meta = meta;
  if (t.key === "metadata" && meta.info) {
    for (const [field, id] of Object.entries(t.fields)) byId(id).value = meta.info[field] || "";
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
  if (entry.meta?.unit === "px") URL.revokeObjectURL(entry.meta.thumb);
  if (!t.entries.length) { emptyFields(t); hideText(t); }
  renderFiles(t);
  if (byUser) ($$(".file-remove-btn", t.list)[Math.min(index, t.entries.length - 1)] || t.input).focus();
}

const emptyFields = t => (t.clear || []).forEach(id => { byId(id).value = ""; });

function hideText(t) {
  if (t.key !== "text") return;
  byId("text-output").value = "";
  show(byId("text-output"), false);
  show(byId("btn-copy-text"), false);
}

function moveEntry(t, index, step) {
  const [entry] = t.entries.splice(index, 1);
  t.entries.splice(index + step, 0, entry);
  renderFiles(t);
  const row = t.list.children[index + step];
  ($(`[data-step="${step}"]:not(:disabled)`, row) || $("[data-step]:not(:disabled)", row)).focus();
}

function renderFiles(t) {
  const { entries, list } = t;
  list.replaceChildren(...entries.map((entry, index) => {
    const { file, meta } = entry;
    const name = escapeHtml(file.name);
    const row = document.createElement("div");
    row.className = "file-item";
    row.innerHTML = `
      <div class="file-main">${DOC_ICON}<div><b title="${name}">${name}</b><small>${meta?.pages ? `${meta.pages} halaman · ` : ""}${formatBytes(file.size)}</small></div></div>
      <div class="file-item-actions">
        ${t.many ? `<button type="button" class="file-move-btn" data-step="-1" aria-label="Naikkan ${name}" ${index ? "" : "disabled"}>&uarr;</button>
        <button type="button" class="file-move-btn" data-step="1" aria-label="Turunkan ${name}" ${index < entries.length - 1 ? "" : "disabled"}>&darr;</button>` : ""}
        <button type="button" class="file-remove-btn" aria-label="Hapus ${name} dari daftar">&times;</button>
      </div>`;
    $$(".file-move-btn", row).forEach(b => b.addEventListener("click", () => moveEntry(t, index, Number(b.dataset.step))));
    $(".file-remove-btn", row).addEventListener("click", () => removeEntry(t, entry));
    return row;
  }));
  show(list, entries.length > 0);

  if (t.nameInput && !t.typedName) t.nameInput.value = entries.length ? t.name(entries[0].file.name) : "";
  if (t.clearButton) show(t.clearButton, entries.length > 0);
  if (t.key === "merge") show(byId("merge-helper"), entries.length === 1);
  if (t.hint) {
    const pages = entries[0]?.meta?.pages;
    byId(t.hint[0]).textContent = pages ? t.hint[1](pages) : "";
    show(byId(t.hint[0]), Boolean(pages));
  }
  updateRunButton(t);
  if (t.key === tool) updateInspector();
}

function updateRunButton(t) {
  t.button.disabled = t.running || t.entries.length < (t.min || 1);
  t.button.textContent = t.running ? t.busy : t.label;
}

async function runTool(t) {
  if (t.button.disabled) return;
  if (t.need && !byId(t.need[0]).value.trim()) {
    showToast(t.need[1], "warning");
    byId(t.need[0]).focus();
    return;
  }
  const files = t.entries.map(entry => entry.file);
  const form = new FormData();
  files.forEach(file => form.append(t.many ? "files" : "file", file));
  for (const [field, id] of Object.entries(t.fields || {})) form.append(field, byId(id).value.trim());
  for (const [field, value] of Object.entries(t.extra?.() || {})) form.append(field, value);
  const name = t.nameInput?.value.trim() || t.name?.(files[0].name);

  t.running = true;
  updateRunButton(t);
  markWorking();
  try {
    const res = await request(`/api/toolbox/${t.url}`, { method: "POST", body: form });
    if (t.key === "text") {
      const { text } = await res.json();
      if (t.entries[0]?.file !== files[0]) return; // berkasnya sudah diganti
      byId("text-output").value = text;
      show(byId("text-output"), Boolean(text));
      show(byId("btn-copy-text"), Boolean(text));
      if (text) showToast("Teksnya tampil di bawah tombol.", "success", "Teks berhasil diambil");
      else showToast("PDF ini tidak berisi teks. Coba OCR Lokal di halaman Konversi.", "warning", "Tidak ada teks");
      return;
    }
    await saveResult(await res.blob(), name);
    const saved = Number(res.headers.get("X-Bytes-Saved"));
    if (saved > 0) showToast(`Ukurannya berkurang ${formatBytes(saved)}.`, "success", "Kompresi selesai");
  } catch (error) {
    if (error.message !== CANCELED) showToast(error.message, "error", t.failed);
  } finally {
    t.running = false;
    updateRunButton(t);
    markWorking();
  }
}

/** Tanda kemajuan di bilah bawah dan bilah sisi. Proses tetap berjalan saat pindah halaman. */
function markWorking() {
  const running = Object.values(TOOLS).filter(t => t.running).map(t => t.key);
  const busyPages = new Set(running.map(key => $(`.tool-btn[data-tool="${key}"]`).dataset.category));
  if (agent.running) busyPages.add("agent");
  $$(".tool-btn").forEach(b => b.classList.toggle("working", running.includes(b.dataset.tool)));
  $$(".nav-tab").forEach(b => {
    const busy = busyPages.has(b.dataset.page);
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

  $$(".tool-btn").forEach(b => b.addEventListener("click", () => openTool(b.dataset.tool)));
  const search = byId("tool-search-input");
  search.addEventListener("input", filterTools);
  search.addEventListener("keydown", e => {
    if (e.key === "Enter" && search.value.trim()) $(".tool-btn:not(.hidden)")?.click();
    if (e.key === "Escape") { search.value = ""; filterTools(); }
  });
  byId("btn-clear-search").addEventListener("click", () => { search.value = ""; filterTools(); search.focus(); });

  $$("[data-angle]").forEach(b => b.addEventListener("click", () => {
    $$("[data-angle]").forEach(other => {
      other.classList.toggle("active", other === b);
      other.setAttribute("aria-pressed", String(other === b));
    });
    updateInspector();
  }));
  $$(".preset-chip").forEach(chip => chip.addEventListener("click", () => {
    byId("pagenum-fmt").value = chip.dataset.fmt;
    updateInspector();
  }));
  ["watermark-text", "watermark-opacity", "watermark-size", "pagenum-fmt"].forEach(id => byId(id).addEventListener("input", updateInspector));

  byId("btn-copy-text").addEventListener("click", () => copyText(byId("text-output").value));
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    showToast("Teks sudah disalin.", "success");
  } catch {
    showToast("Teks tidak bisa disalin. Pilih teksnya, lalu tekan Ctrl+C.", "error");
  }
}

// --- Tarik berkas ke mana pun di halaman alat (R6) ---
function initDrop() {
  const hasFiles = e => [...(e.dataTransfer?.types || [])].includes("Files");
  const zone = () => (TOOL_PAGES.includes(page) ? TOOLS[tool].input.closest(".dropzone") : null);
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
    if (zone()) addFiles(TOOLS[tool], [...e.dataTransfer.files]);
    else showToast("Buka halaman alat dulu, lalu letakkan berkas di sana.", "error", "Berkas tidak diterima");
  });
}

// --- Inspektor: selalu mengikuti alat yang sedang tampil (B7) ---
const PAPER = { width: 190, height: 209, a4: [595, 842] };

function updateInspector() {
  const { file, meta } = TOOLS[tool].entries[0] || {};
  const set = (id, value) => { byId(id).textContent = value || "—"; };
  set("inspector-name", file?.name || "Belum ada file");
  byId("inspector-name").title = file?.name || "";
  byId("inspector-status-flag").textContent = file ? (meta ? "Siap diproses" : "Memeriksa…") : "";
  set("inspector-pages", meta?.pages && `${meta.pages} halaman`);
  set("inspector-size", file && formatBytes(file.size));
  set("inspector-dim", meta?.size && `${meta.size.map(n => decimal.format(n)).join(" × ")} ${meta.unit}`);
  set("inspector-text", meta?.text);
  set("inspector-title", meta?.info && [meta.info.title, meta.info.author].filter(Boolean).join(", "));

  const paper = byId("cad-paper-sheet"), thumb = byId("inspector-thumb");
  const [width, height] = meta?.size || PAPER.a4;
  const scale = Math.min(PAPER.width / width, PAPER.height / height);
  paper.style.width = `${width * scale}px`;
  paper.style.height = `${height * scale}px`;
  show(thumb, Boolean(meta?.thumb));
  thumb.src = meta?.thumb || "data:,";

  const rotated = tool === "rotate" && file;
  paper.style.transform = rotated ? `rotate(${angle()}deg)` : "";
  show(byId("cad-transform-badge"), Boolean(rotated));
  byId("cad-transform-badge").textContent = `${angle()}°`;

  const stamp = byId("paper-wm-live");
  show(stamp, tool === "watermark" && Boolean(file));
  stamp.textContent = byId("watermark-text").value;
  stamp.style.opacity = byId("watermark-opacity").value;
  stamp.style.fontSize = `${(Number(byId("watermark-size").value) || 36) * scale}px`;
  const number = byId("paper-pgnum-live");
  show(number, tool === "page-numbers" && Boolean(file));
  number.textContent = byId("pagenum-fmt").value.replaceAll("{page}", 1).replaceAll("{total}", meta?.pages || 1);
}

// --- Nama operasi, dipakai oleh Agen dan Log Audit ---
const OPERATIONS = {
  pdf_merge: "Gabungkan PDF", pdf_split: "Pisahkan PDF", pdf_compress: "Kompres PDF", pdf_rotate: "Putar halaman",
  pdf_reorder: "Susun ulang halaman", pdf_delete_pages: "Hapus halaman", pdf_extract_pages: "Ekstrak halaman",
  pdf_watermark: "Beri watermark", pdf_page_numbers: "Nomor halaman", pdf_metadata: "Metadata", pdf_to_images: "PDF ke gambar",
  images_to_pdf: "Gambar ke PDF", pdf_extract_text: "Ekstrak teks", ocr_document: "OCR lokal", office_convert_to_pdf: "Word ke PDF",
  fs_list_dir: "Baca isi folder", fs_inspect_file: "Periksa berkas", fs_search_files: "Cari berkas", fs_create_dir: "Buat folder",
  fs_rename_file: "Ganti nama", fs_safe_move: "Pindahkan berkas", fs_safe_copy: "Salin berkas", fs_safe_recycle: "Pindahkan ke Recycle Bin"
};
const operationName = id => OPERATIONS[id] || id;

// --- Agen ---
const agent = { plan: null, prompt: "", running: false, finished: false };
const PROGRESS_EVERY = 400;

function initAgent() {
  const promptInput = byId("agent-prompt");
  $$(".chip").forEach(chip => chip.addEventListener("click", () => {
    promptInput.value = chip.dataset.prompt;
    promptInput.focus();
  }));
  byId("btn-generate-plan").addEventListener("click", makePlan);
  byId("btn-execute-plan").addEventListener("click", startPlan);
  byId("btn-clear-plan").addEventListener("click", () => {
    agent.plan = null;
    show(byId("plan-container"), false);
    show(byId("plan-empty-placeholder"), true);
    promptInput.focus();
  });
}

function updateAgentButtons() {
  const run = byId("btn-execute-plan");
  run.disabled = agent.running || agent.finished || !agent.plan?.steps?.length;
  run.textContent = agent.running ? "Menjalankan…" : "Jalankan Rencana";
  byId("btn-clear-plan").disabled = byId("btn-generate-plan").disabled = agent.running;
}

async function makePlan() {
  const button = byId("btn-generate-plan");
  const prompt = byId("agent-prompt").value.trim();
  if (button.disabled) return;
  if (!prompt) {
    showToast("Tulis instruksinya dulu, atau pilih salah satu contoh perintah.", "warning");
    byId("agent-prompt").focus();
    return;
  }
  const folder = byId("agent-working-dir").value.trim();
  if (!folder && inApp) {
    showToast("Pilih dulu folder yang berisi dokumennya.", "warning");
    byId("btn-pick-folder").focus();
    return;
  }
  button.disabled = true;
  button.textContent = "Menyusun…";
  try {
    const { plan } = await postJson("/api/agent/plan", { prompt, source_dir: folder || "." });
    Object.assign(agent, { plan, prompt, finished: false });
    renderPlan(plan);
    show(byId("execution-result-card"), false);
    show(byId("plan-empty-placeholder"), false);
    show(byId("plan-container"), true);
    updateAgentButtons();
  } catch (error) {
    showToast(error.message, "error", "Rencana tidak bisa disusun");
  } finally {
    button.disabled = agent.running;
    button.textContent = "Susun Rencana";
  }
}

function renderPlan(plan) {
  const files = plan.files ? (plan.files.length ? ` · ${plan.files.length} berkas: ${fileNames(plan.files)}` : " · tidak ada berkas yang cocok di folder ini") : "";
  byId("plan-summary").textContent = plan.summary + files;
  byId("plan-steps-list").innerHTML = plan.steps?.length
    ? plan.steps.map((step, i) => `
      <div class="step-card ${step.is_destructive ? "destructive" : ""}">
        <div class="step-badge">${i + 1}</div>
        <div class="step-desc">${escapeHtml(step.description)}<small>${escapeHtml(operationName(step.tool_name))}</small></div>
        <div class="step-status">${step.is_destructive ? "Perlu izin" : "Siap"}</div>
      </div>`).join("")
    : `<p class="step-none">Belum ada langkah untuk instruksi ini. Tulis dengan kata lain, atau pilih contoh perintah.</p>`;
}

const STEP_STATUS = {
  PENDING: ["", () => "Menunggu"],
  RUNNING: ["active-running", s => (s.total > 1 ? `${s.done} dari ${s.total} berkas` : "Memproses…")],
  COMPLETED: ["completed", () => "Selesai"],
  FAILED: ["failed", () => "Gagal"],
  SKIPPED: ["", () => "Tidak dijalankan"]
};

function showSteps(steps) {
  $$(".step-card").forEach((card, i) => {
    const step = steps[i];
    if (!step) return;
    const [className, text] = STEP_STATUS[step.status];
    card.classList.remove("active-running", "completed", "failed");
    if (className) card.classList.add(className);
    $(".step-status", card).textContent = text(step);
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
  show(byId("execution-result-card"), false);
  showSteps(plan.steps.map(() => ({ status: "PENDING" })));
  const stopWatching = watchProgress(plan.plan_id);
  try {
    const report = await postJson("/api/agent/execute", { plan, prompt: agent.prompt, confirmed: Boolean(plan.requires_confirmation) });
    stopWatching();
    const failedAt = report.failed_step ? plan.steps.findIndex(s => s.step_id === report.failed_step) : Infinity;
    showSteps(plan.steps.map((_, i) => ({ status: i < failedAt ? "COMPLETED" : i === failedAt ? "FAILED" : "SKIPPED" })));
    agent.finished = report.status === "COMPLETED" || report.status === "PARTIAL";
    renderReport(report);
  } catch (error) {
    stopWatching();
    showSteps(plan.steps.map(() => ({ status: "SKIPPED" })));
    showToast(error.message, "error", "Rencana gagal dijalankan");
  } finally {
    agent.running = false;
    updateAgentButtons();
    markWorking();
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

const CHECK_ICON = '<svg class="ui" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const CROSS_ICON = '<svg class="ui" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10 M17 7L7 17"/></svg>';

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
      <strong class="${failed || report.files_failed ? "err" : "ok"}">${failed || report.files_failed ? CROSS_ICON : CHECK_ICON}${title}</strong>
      <div class="head-actions">
        ${report.extracted_text ? `<button type="button" class="btn btn-secondary" id="btn-agent-copy-text">Salin Teks</button>
          <button type="button" class="btn btn-secondary" id="btn-agent-save-txt">Simpan .TXT</button>` : ""}
        ${outputs.length === 1 ? '<button type="button" class="btn btn-secondary" id="btn-agent-download-file">Simpan salinan</button>' : ""}
        ${outputs.length ? '<button type="button" class="btn btn-secondary app-only" id="btn-agent-reveal">Tampilkan di folder</button>' : ""}
      </div>
    </div>
    ${failed && error ? `<p class="report-note">${escapeHtml(error)}</p>` : ""}
    ${outputs.length ? `<p class="report-note">Hasil di folder <code>${escapeHtml(folderOf(outputs[0]))}</code></p>` : ""}
    ${separate.slice(0, 50).map(path => row(lastPart(path), "Hasil", true)).join("")}
    ${files.map(f => row(f.name, f.success ? fileNames(f.outputs || []) || "Tidak ada berkas baru" : f.error, f.success)).join("")}
    ${report.extracted_text ? `<pre class="agent-text-preview">${escapeHtml(report.extracted_text)}</pre>` : ""}`;
  show(card, true);

  const text = report.extracted_text;
  byId("btn-agent-copy-text")?.addEventListener("click", () => copyText(text));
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

function showAudit(part) {
  show(byId("audit-table-stage"), part === "table");
  show(byId("btn-clear-audit"), part === "table");
  show(byId("audit-empty"), part === "empty");
  show(byId("audit-error"), part === "error");
}

async function loadAuditLog() {
  try {
    const { records } = await (await request("/api/system/history?limit=200")).json();
    byId("audit-table-body").innerHTML = records.map(r => `
      <tr>
        <td>${formatWhen(r.timestamp)}</td>
        <td><strong>${escapeHtml(operationName(r.tool_name))}</strong></td>
        <td>${Number(r.input_file_count) || 0}</td>
        <td>${Number(r.output_file_count) || 0}</td>
        <td>${formatDuration(Number(r.duration_ms) || 0)}</td>
        <td class="${r.success ? "ok" : "err"}"><i class="dot"></i>${r.success ? "Berhasil" : `Gagal${r.reason ? `: ${escapeHtml(r.reason)}` : ""}`}</td>
      </tr>`).join("");
    showAudit(records.length ? "table" : "empty");
  } catch (error) {
    $("p", byId("audit-error")).textContent = error.message;
    showAudit("error");
  }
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
    await loadAuditLog();
    showToast("Log audit sudah kosong.", "success");
  } catch (error) {
    showToast(error.message, "error", "Log tidak bisa dikosongkan");
  }
}

// --- Status Sistem ---
async function loadSystemHealth() {
  try {
    const { privacy, engines, sandbox } = await (await request("/api/system/health")).json();
    const set = (id, text, tone = "") => {
      const el = byId(id);
      el.className = `val ${tone}`;
      el.textContent = text;
    };
    set("sys-airgap", privacy.air_gap_mode ? "Aktif" : "Tidak aktif", privacy.air_gap_mode ? "ok" : "err");
    set("sys-cloud", privacy.allow_cloud_ai ? "Diizinkan" : "Diblokir", privacy.allow_cloud_ai ? "err" : "");
    set("sys-pymupdf", `Siap (${engines.pymupdf_version})`, "ok");
    const word = engines.office_conversion.can_convert_office_to_pdf;
    set("sys-office", word ? "Siap (.docx)" : "Tidak tersedia", word ? "ok" : "err");
    set("sys-ocr", engines.ocr_available ? "Siap" : "Belum terpasang", engines.ocr_available ? "ok" : "err");
    show(byId("sys-ocr-note"), !engines.ocr_available);
    set("sys-workspace", sandbox.workspace_root);
    set("sys-allowed-roots", sandbox.allowed_roots.join("\n"));
    show(byId("system-error"), false);
    show(byId("system-grid"), true);
  } catch (error) {
    $("p", byId("system-error")).textContent = error.message;
    show(byId("system-grid"), false);
    show(byId("system-error"), true);
  }
}

// --- Mulai ---
initTools();
initDrop();
initAgent();
byId("btn-refresh-audit").addEventListener("click", loadAuditLog);
byId("btn-clear-audit").addEventListener("click", clearAuditLog);
byId("btn-refresh-health").addEventListener("click", loadSystemHealth);
$('[data-retry="audit"]').addEventListener("click", loadAuditLog);
$('[data-retry="system"]').addEventListener("click", loadSystemHealth);
$$(".nav-tab").forEach(b => b.addEventListener("click", () => showPage(b.dataset.page)));
showPage(PAGES[prefs.get("page")] ? prefs.get("page") : "pages");
