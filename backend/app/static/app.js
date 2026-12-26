// ZEROo Local Document Agent — Workstation Frontend Logic
// Edisi desktop ala macOS (v5.0). Jendela, Dock, dan menu ada di macos.js.

if (!window.__ZEROO_BOOTSTRAPPED__) {
  window.__ZEROO_BOOTSTRAPPED__ = true;

  const boot = () => {
    initThemeAndLayoutControls();
    initNavigation();
    initDragAndDrop();
    initToolbox();
    initLiveSheetSimulator();
    initAgent();
    initAuditLog();
    initSystemHealth();
    initDemoLoader();
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
}

// --- Theme, Layout, & Global Shortcuts ---
function initThemeAndLayoutControls() {
  const btnTheme = document.getElementById("btn-toggle-theme");
  const btnLayout = document.getElementById("btn-toggle-layout");
  const workbench = document.getElementById("workbench-container");
  const searchInput = document.getElementById("tool-search-input");

  btnTheme?.addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "light" ? "dark" : "light";
    html.setAttribute("data-theme", next);
    btnTheme.classList.toggle("on", next === "dark");
    btnTheme.querySelector(".cc-state").textContent = next === "dark" ? "Nyala" : "Mati";
    try { localStorage.setItem("zeroo-theme", next); } catch { /* penyimpanan tidak tersedia */ }
  });

  btnLayout?.addEventListener("click", () => {
    if (!workbench) return;
    const isCatalog = workbench.classList.toggle("catalog-mode");
    btnLayout.classList.toggle("on", isCatalog);
    btnLayout.querySelector(".cc-state").textContent = isCatalog ? "Nyala" : "Mati";
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement?.tagName !== "INPUT" && document.activeElement?.tagName !== "TEXTAREA") {
      e.preventDefault();
      searchInput?.focus();
    }
  });

  searchInput?.addEventListener("input", (e) => {
    const q = e.target.value.toLowerCase().trim();
    document.querySelectorAll(".tool-btn").forEach(btn => {
      const text = btn.textContent.toLowerCase();
      const toolKey = (btn.dataset.tool || "").toLowerCase();
      btn.style.display = (!q || text.includes(q) || toolKey.includes(q)) ? "flex" : "none";
    });
  });
}

// --- CAD Live Sheet Simulator ---
function initLiveSheetSimulator() {
  const paperSheet = document.getElementById("cad-paper-sheet");
  const wmOverlay = document.getElementById("paper-wm-live");
  const pgOverlay = document.getElementById("paper-pgnum-live");
  const transformBadge = document.getElementById("cad-transform-badge");

  document.querySelectorAll("[data-angle]").forEach(btn => {
    btn.addEventListener("click", () => {
      const deg = parseInt(btn.dataset.angle || "0", 10);
      if (paperSheet) paperSheet.style.transform = `rotate(${deg}deg)`;
      if (transformBadge) transformBadge.textContent = `${deg}°`;
    });
  });

  const wmText = document.getElementById("watermark-text");
  const wmOpacity = document.getElementById("watermark-opacity");
  function updateWmPreview() {
    if (!wmOverlay) return;
    wmOverlay.textContent = (wmText?.value || "RAHASIA").toUpperCase();
    wmOverlay.style.opacity = wmOpacity?.value || "0.3";
  }
  wmText?.addEventListener("input", updateWmPreview);
  wmOpacity?.addEventListener("change", updateWmPreview);

  const pgFmt = document.getElementById("pagenum-fmt");
  function updatePgPreview() {
    if (!pgOverlay || !pgFmt) return;
    pgOverlay.textContent = pgFmt.value.replace("{page}", "1").replace("{total}", "12");
  }
  pgFmt?.addEventListener("input", updatePgPreview);
  document.querySelectorAll(".preset-chip[data-fmt]").forEach(chip => {
    chip.addEventListener("click", () => setTimeout(updatePgPreview, 20));
  });

  document.querySelectorAll(".tool-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const tool = btn.dataset.tool;
      const footerLabel = document.getElementById("footer-active-tool");
      if (footerLabel) footerLabel.textContent = tool;

      if (paperSheet) {
        paperSheet.style.transform = tool === "rotate"
          ? `rotate(${document.querySelector("[data-angle].active")?.dataset.angle || 90}deg)`
          : "rotate(0deg)";
      }
      if (transformBadge) {
        transformBadge.textContent = tool === "rotate"
          ? `${document.querySelector("[data-angle].active")?.dataset.angle || 90}°`
          : "0°";
      }
      if (wmOverlay) {
        wmOverlay.style.opacity = tool === "watermark" ? (wmOpacity?.value || "0.3") : "0";
      }
      if (pgOverlay) {
        pgOverlay.textContent = tool === "page-numbers"
          ? (pgFmt?.value || "Halaman 1 dari 12").replace("{page}", "1").replace("{total}", "12")
          : "Pratinjau A4";
      }
    });
  });
}

// --- Valid PDF Generator for Demo Loader ---
function createSyntheticPdfFile(filename = "ZEROo_Document_Sample.pdf") {
  const b64 = "JVBERi0xLjcKJcK1wrYKJSBXcml0dGVuIGJ5IE11UERGIDEuMjguMgoKMSAwIG9iago8PC9UeXBlL0NhdGFsb2cvUGFnZXMgMiAwIFIvSW5mbzw8L1Byb2R1Y2VyKE11UERGIDEuMjguMik+Pj4+CmVuZG9iagoKMiAwIG9iago8PC9UeXBlL1BhZ2VzL0NvdW50IDEvS2lkc1s0IDAgUl0+PgplbmRvYmoKCjMgMCBvYmoKPDwvRm9udDw8L2hlbHYgNSAwIFI+Pj4+CmVuZG9iagoKNCAwIG9iago8PC9UeXBlL1BhZ2UvTWVkaWFCb3hbMCAwIDU5NSA4NDJdL1JvdGF0ZSAwL1Jlc291cmNlcyAzIDAgUi9QYXJlbnQgMiAwIFIvQ29udGVudHNbNiAwIFJdPj4KZW5kb2JqCgo1IDAgb2JqCjw8L1R5cGUvRm9udC9TdWJ0eXBlL1R5cGUxL0Jhc2VGb250L0hlbHZldGljYS9FbmNvZGluZy9XaW5BbnNpRW5jb2Rpbmc+PgplbmRvYmoKCjYgMCBvYmoKPDwvTGVuZ3RoIDEyNy9GaWx0ZXIvRmxhdGVEZWNvZGU+PgpzdHJlYW0KeNoVi70KwkEMw/c+Rd/AXq9N+YM4CC5uwm3ioPeBgw4uPr+VEALJL/ShY6PCkirswhHC7U2753x9uRi3xde9381dbWGpeEXBCEGHq5hhoYZjwDHDVHQkA3goNiDtyNb6n8tnzzVfhszASuoRNQwlvSUzD7d2plOjC/0A3PkjygplbmRzdHJlYW0KZW5kb2JqCgp4cmVmCjAgNwowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAwNDIgMDAwMDAgbiAKMDAwMDAwMDEyMCAwMDAwMCBuIAowMDAwMDAwMTcyIDAwMDAwIG4gCjAwMDAwMDAyMTMgMDAwMDAgbiAKMDAwMDAwMDMyMCAwMDAwMCBuIAowMDAwMDAwNDA5IDAwMDAwIG4gCgp0cmFpbGVyCjw8L1NpemUgNy9Sb290IDEgMCBSL0lEWzwwNkMyQUZDMjk3NjM3MTQ5M0UyOUMzQTNDM0IyQzNBND48M0MwRjc1ODcxMkIwMUU5ODgzNUMxNzE3QjM3MDhGMDk+XT4+CnN0YXJ0eHJlZgo2MDUKJSVFT0YK";
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return new File([bytes], filename, { type: "application/pdf" });
}

function initDemoLoader() {
  const btnDemo = document.getElementById("btn-load-demo");
  btnDemo?.addEventListener("click", () => {
    const activePane = document.querySelector(".tool-pane.active");
    if (!activePane) return;
    const fileInput = activePane.querySelector(".file-input");
    if (!fileInput) return;

    const dt = new DataTransfer();
    if (fileInput.multiple) {
      dt.items.add(createSyntheticPdfFile("01_Architecture_Spec.pdf"));
      dt.items.add(createSyntheticPdfFile("02_Security_Audit.pdf"));
    } else {
      dt.items.add(createSyntheticPdfFile("ZEROo_Master_Document.pdf"));
    }
    fileInput.files = dt.files;
    fileInput.dispatchEvent(new Event("change"));
    showToast("Dokumen contoh siap dipakai di alat yang sedang terbuka.", "success", "Contoh PDF dimuat");
  });
}

// --- Floating Toast Notifications ---
function showToast(message, type = "info", title = null) {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;

  const defaultTitles = {
    success: "Berhasil",
    error: "Terjadi kesalahan",
    warning: "Perlu diperiksa",
    info: "Informasi"
  };

  const icons = {
    success: "M5 12.5l4.5 4.5L19 7.5",
    error: "M7 7l10 10 M17 7L7 17",
    warning: "M12 5v9 M12 18.5h.01",
    info: "M12 11v7 M12 6.5h.01"
  };

  toast.innerHTML = `
    <span class="toast-ic"><svg class="ui" viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[type] || icons.info}"/></svg></span>
    <div class="toast-body">
      <div class="toast-title">${escapeHtml(title || defaultTitles[type] || "Notifikasi")}</div>
      <div class="toast-msg">${escapeHtml(message)}</div>
    </div>
    <button type="button" class="toast-close" title="Tutup">&times;</button>
  `;

  const dismiss = () => {
    toast.classList.add("out");
    setTimeout(() => toast.remove(), 280);
  };
  toast.querySelector(".toast-close").addEventListener("click", dismiss);
  container.appendChild(toast);
  setTimeout(dismiss, 4500);
}

// --- Universal Save & Download Confirmation Modal ---
function confirmAndDownloadBlob(blob, defaultFilename) {
  return new Promise((resolve, reject) => {
    const modal = document.getElementById("modal-save-confirm");
    const inputFilename = document.getElementById("save-modal-filename");
    const sizeEl = document.getElementById("save-modal-size");
    const btnCancel = document.getElementById("btn-save-modal-cancel");
    const btnConfirm = document.getElementById("btn-save-modal-confirm");

    if (!modal) {
      downloadBlob(blob, defaultFilename);
      resolve(defaultFilename);
      return;
    }

    inputFilename.value = defaultFilename;
    sizeEl.textContent = formatBytes(blob.size);
    modal.classList.remove("hidden");

    setTimeout(() => {
      inputFilename.focus();
      inputFilename.select();
    }, 40);

    const cleanup = () => {
      modal.classList.add("hidden");
      btnCancel.onclick = null;
      btnConfirm.onclick = null;
      inputFilename.onkeydown = null;
    };

    const handleConfirm = () => {
      let finalName = inputFilename.value.trim() || defaultFilename;
      const defaultExt = defaultFilename.includes(".") ? "." + defaultFilename.split(".").pop().toLowerCase() : "";
      if (defaultExt && !finalName.toLowerCase().endsWith(defaultExt)) {
        finalName += defaultExt;
      }
      cleanup();
      downloadBlob(blob, finalName);
      showToast(`Dokumen "${finalName}" berhasil disimpan ke perangkat!`, "success", "Dokumen disimpan");
      resolve(finalName);
    };

    const handleCancel = () => {
      cleanup();
      showToast("Penyimpanan file dibatalkan.", "info", "Dibatalkan");
      reject(new Error("Canceled by user"));
    };

    btnConfirm.onclick = handleConfirm;
    btnCancel.onclick = handleCancel;
    inputFilename.onkeydown = (e) => {
      if (e.key === "Enter") { e.preventDefault(); handleConfirm(); }
      else if (e.key === "Escape") { e.preventDefault(); handleCancel(); }
    };
  });
}

// --- Error Message Parser ---
// Token sesi ditulis server ke halaman ini. Tanpa token, setiap /api/* membalas 401.
const SESSION_TOKEN = document.querySelector('meta[name="zeroo-token"]')?.content || "";

function apiFetch(url, options = {}) {
  const headers = new Headers(options.headers);
  headers.set("X-ZEROO-Token", SESSION_TOKEN);
  return fetch(url, { ...options, headers });
}

async function extractErrorMessage(res) {
  try {
    const data = await res.json();
    return data.detail || data.message || data.error || res.statusText || "Operasi gagal.";
  } catch {
    try {
      return (await res.text()) || res.statusText || "Operasi gagal.";
    } catch {
      return "Operasi gagal memproses respons server.";
    }
  }
}

// --- Navigation ---
function initNavigation() {
  const tabs = document.querySelectorAll(".nav-tab");
  const contents = document.querySelectorAll(".tab-content");

  tabs.forEach(tab => {
    tab.addEventListener("click", () => {
      tabs.forEach(t => t.classList.remove("active"));
      contents.forEach(c => c.classList.remove("active"));

      tab.classList.add("active");
      const targetId = `tab-${tab.dataset.tab}`;
      document.getElementById(targetId)?.classList.add("active");

      if (tab.dataset.tab === "history") loadAuditLog();
      if (tab.dataset.tab === "system") loadSystemHealth();
    });
  });
}

// --- Drag & Drop ---
function initDragAndDrop() {
  document.querySelectorAll(".dropzone").forEach(zone => {
    const input = zone.querySelector(".file-input");
    if (!input) return;

    zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("dragover"); });
    zone.addEventListener("dragleave", (e) => { e.preventDefault(); zone.classList.remove("dragover"); });
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        input.files = e.dataTransfer.files;
        input.dispatchEvent(new Event("change"));
      }
    });
  });
}

// --- Single Selected File UI ---
const DOC_ICON = '<svg class="doc-ic" viewBox="0 0 24 30" aria-hidden="true"><path d="M4 .5h11l8.5 8.5v18a2.5 2.5 0 0 1-2.5 2.5H4A2.5 2.5 0 0 1 1.5 27V3A2.5 2.5 0 0 1 4 .5z" fill="#fff" stroke="#c4c8d0"/><path d="M15 .5L23.5 9H17a2 2 0 0 1-2-2z" fill="#dfe3ea"/><path d="M4.5 19h16v6h-16z" fill="#ec3b2e"/><path d="M7 13h11 M7 16h7" stroke="#b9c0cc" stroke-width="1.5"/></svg>';

function renderSelectedFileCard(paneKey, file, meta = null, onClear = null) {
  const card = document.getElementById(`selected-${paneKey}`);
  if (!card) return;

  if (!file) {
    card.classList.add("hidden");
    card.innerHTML = "";
    return;
  }

  let metaText = formatBytes(file.size);
  if (meta && meta.page_count) {
    metaText += `, ${meta.page_count} halaman`;
  }

  card.innerHTML = `
    <div class="selected-file-info">
      ${DOC_ICON}
      <div>
        <b>${escapeHtml(file.name)}</b>
        <div class="selected-file-meta">${metaText}</div>
      </div>
    </div>
    <button type="button" class="file-remove-btn" title="Hapus atau ganti file">&times;</button>
  `;
  card.classList.remove("hidden");

  card.querySelector(".file-remove-btn").addEventListener("click", () => {
    card.classList.add("hidden");
    card.innerHTML = "";
    inspectAndPreview(null);
    if (onClear) onClear();
  });
}

// --- Live Document Inspector ---
async function inspectAndPreview(file) {
  const thumbImg = document.getElementById("inspector-thumb");
  const nameEl = document.getElementById("inspector-name");
  const pagesEl = document.getElementById("inspector-pages");
  const sizeEl = document.getElementById("inspector-size");
  const dimEl = document.getElementById("inspector-dim");
  const textEl = document.getElementById("inspector-text");
  const titleEl = document.getElementById("inspector-title");
  const statusFlag = document.getElementById("inspector-status-flag");

  if (!file) {
    if (thumbImg) { thumbImg.src = "data:,"; thumbImg.style.display = "none"; }
    if (nameEl) nameEl.textContent = "document.pdf";
    if (pagesEl) pagesEl.textContent = "0 Halaman";
    if (sizeEl) sizeEl.textContent = "0 KB";
    if (dimEl) dimEl.textContent = "595 × 842 pt";
    if (textEl) textEl.textContent = "—";
    if (titleEl) titleEl.textContent = "—";
    if (statusFlag) statusFlag.textContent = "Belum ada file";
    return null;
  }

  if (statusFlag) statusFlag.textContent = "Siap diproses";
  nameEl.textContent = file.name;
  sizeEl.textContent = formatBytes(file.size);

  if (file.type && file.type.startsWith("image/")) {
    pagesEl.textContent = "1 Gambar";
    textEl.textContent = "Gambar";
    titleEl.textContent = "Siap dirangkai atau diproses OCR";
    const reader = new FileReader();
    reader.onload = (e) => {
      thumbImg.src = e.target.result;
      thumbImg.style.display = "block";
      const img = new Image();
      img.onload = () => { dimEl.textContent = `${img.naturalWidth} × ${img.naturalHeight} px`; };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
    return { page_count: 1 };
  }

  if (file.name.toLowerCase().endsWith(".docx")) {
    pagesEl.textContent = "Dokumen Word";
    dimEl.textContent = "Standar A4";
    textEl.textContent = "Dokumen Word";
    titleEl.textContent = "Siap dikonversi ke PDF";
    thumbImg.style.display = "none";
    return { page_count: 1 };
  }

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await apiFetch("/api/toolbox/inspect", { method: "POST", body: formData });
    if (!res.ok) throw new Error("Inspect API failed");
    const data = await res.json();

    nameEl.textContent = data.filename;
    pagesEl.textContent = `${data.page_count} Halaman`;
    sizeEl.textContent = formatBytes(data.size_bytes);
    dimEl.textContent = data.dimensions ? `${data.dimensions.width} × ${data.dimensions.height} pt` : "595 × 842 pt";

    if (data.is_encrypted) {
      textEl.innerHTML = `<span class="encrypted-warning-badge">Terkunci sandi</span>`;
    } else {
      textEl.textContent = data.has_text_layer ? "Ada" : "Tidak ada (hasil pindai)";
    }

    titleEl.textContent = data.metadata?.title
      ? `${data.metadata.title}${data.metadata.author ? ", " + data.metadata.author : ""}`
      : "—";

    if (data.thumbnail) {
      thumbImg.src = data.thumbnail;
      thumbImg.style.display = "block";
    } else {
      thumbImg.style.display = "none";
    }

    const metaTitle = document.getElementById("meta-title");
    const metaAuthor = document.getElementById("meta-author");
    const metaSubject = document.getElementById("meta-subject");
    const metaKeywords = document.getElementById("meta-keywords");
    if (metaTitle && data.metadata?.title) metaTitle.value = data.metadata.title;
    if (metaAuthor && data.metadata?.author) metaAuthor.value = data.metadata.author;
    if (metaSubject && data.metadata?.subject) metaSubject.value = data.metadata.subject;
    if (metaKeywords && data.metadata?.keywords) metaKeywords.value = data.metadata.keywords;

    return data;
  } catch (err) {
    return { filename: file.name, page_count: 1, size_bytes: file.size, has_text_layer: false };
  }
}

// --- Toolbox Tools Integration ---
function initToolbox() {
  const toolBtns = document.querySelectorAll(".tool-btn");
  const panes = document.querySelectorAll(".tool-pane");
  const catBtns = document.querySelectorAll(".cat-filter-btn");

  catBtns.forEach(cBtn => {
    cBtn.addEventListener("click", () => {
      catBtns.forEach(b => b.classList.remove("active"));
      cBtn.classList.add("active");
      const selectedCat = cBtn.dataset.category;

      toolBtns.forEach(btn => {
        btn.style.display = (selectedCat === "all" || btn.dataset.category === selectedCat) ? "flex" : "none";
      });
    });
  });

  toolBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      toolBtns.forEach(b => b.classList.remove("active"));
      panes.forEach(p => p.classList.remove("active"));

      btn.classList.add("active");
      document.getElementById(`pane-${btn.dataset.tool}`)?.classList.add("active");
    });
  });

  // 1. Merge
  const inputMerge = document.getElementById("input-merge");
  const listMerge = document.getElementById("list-merge");
  const btnRunMerge = document.getElementById("btn-run-merge");
  const btnClearMerge = document.getElementById("btn-clear-merge");
  const filenameMerge = document.getElementById("filename-merge");
  let mergeFiles = [];

  function updateMergeUI() {
    renderMultiFileList(
      mergeFiles,
      listMerge,
      (idx) => { mergeFiles.splice(idx, 1); updateMergeUI(); },
      (idx) => { if (idx > 0) { [mergeFiles[idx - 1], mergeFiles[idx]] = [mergeFiles[idx], mergeFiles[idx - 1]]; updateMergeUI(); } },
      (idx) => { if (idx < mergeFiles.length - 1) { [mergeFiles[idx + 1], mergeFiles[idx]] = [mergeFiles[idx], mergeFiles[idx + 1]]; updateMergeUI(); } }
    );
    btnRunMerge.disabled = mergeFiles.length < 2;
    btnClearMerge.classList.toggle("hidden", mergeFiles.length === 0);
    if (mergeFiles[0]) inspectAndPreview(mergeFiles[0]);
    else inspectAndPreview(null);
  }

  inputMerge?.addEventListener("change", (e) => {
    mergeFiles = mergeFiles.concat(Array.from(e.target.files));
    inputMerge.value = "";
    updateMergeUI();
  });
  btnClearMerge?.addEventListener("click", () => { mergeFiles = []; updateMergeUI(); });
  btnRunMerge?.addEventListener("click", async () => {
    btnRunMerge.disabled = true;
    btnRunMerge.textContent = "Menggabungkan PDF...";
    const targetName = filenameMerge?.value.trim() || "merged_document.pdf";
    const formData = new FormData();
    mergeFiles.forEach(f => formData.append("files", f));
    try {
      const res = await apiFetch("/api/toolbox/merge", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Menggabungkan");
    } finally {
      btnRunMerge.disabled = mergeFiles.length < 2;
      btnRunMerge.textContent = "Gabungkan Dokumen";
    }
  });

  // 2. Split
  const inputSplit = document.getElementById("input-split");
  const btnRunSplit = document.getElementById("btn-run-split");
  const splitHelper = document.getElementById("split-helper");
  const filenameSplit = document.getElementById("filename-split");
  let splitFile = null;

  inputSplit?.addEventListener("change", async (e) => {
    splitFile = e.target.files[0];
    btnRunSplit.disabled = !splitFile;
    if (splitFile) {
      const meta = await inspectAndPreview(splitFile);
      renderSelectedFileCard("split", splitFile, meta, () => {
        splitFile = null; inputSplit.value = ""; btnRunSplit.disabled = true; splitHelper.classList.add("hidden");
      });
      if (meta?.page_count) {
        splitHelper.textContent = `Dokumen memiliki ${meta.page_count} halaman. Kosongkan untuk memecah tiap halaman, atau masukkan range (contoh: 1-2).`;
        splitHelper.classList.remove("hidden");
      }
      if (filenameSplit && !filenameSplit.value) filenameSplit.value = `split_${splitFile.name.replace(/\.pdf$/i, "")}.zip`;
    }
  });
  btnRunSplit?.addEventListener("click", async () => {
    btnRunSplit.disabled = true;
    btnRunSplit.textContent = "Memproses Pemisahan...";
    const ranges = document.getElementById("split-ranges")?.value.trim() || "";
    const targetName = filenameSplit?.value.trim() || `split_${splitFile.name.replace(/\.pdf$/i, "")}.zip`;
    const formData = new FormData();
    formData.append("file", splitFile);
    if (ranges) formData.append("ranges", ranges);
    try {
      const res = await apiFetch("/api/toolbox/split", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Memisahkan");
    } finally {
      btnRunSplit.disabled = !splitFile;
      btnRunSplit.textContent = "Pisahkan & Unduh ZIP";
    }
  });

  // 3. Compress
  const inputCompress = document.getElementById("input-compress");
  const btnRunCompress = document.getElementById("btn-run-compress");
  const filenameCompress = document.getElementById("filename-compress");
  let compressFile = null;

  inputCompress?.addEventListener("change", async (e) => {
    compressFile = e.target.files[0];
    btnRunCompress.disabled = !compressFile;
    if (compressFile) {
      const meta = await inspectAndPreview(compressFile);
      renderSelectedFileCard("compress", compressFile, meta, () => {
        compressFile = null; inputCompress.value = ""; btnRunCompress.disabled = true;
      });
      if (filenameCompress && !filenameCompress.value) filenameCompress.value = `compressed_${compressFile.name}`;
    }
  });
  btnRunCompress?.addEventListener("click", async () => {
    btnRunCompress.disabled = true;
    btnRunCompress.textContent = "Mengompresi PDF...";
    const quality = document.getElementById("compress-quality")?.value || "medium";
    const targetName = filenameCompress?.value.trim() || `compressed_${compressFile.name}`;
    const formData = new FormData();
    formData.append("file", compressFile);
    formData.append("quality", quality);
    try {
      const res = await apiFetch("/api/toolbox/compress", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      const bytesSaved = res.headers.get("X-Bytes-Saved");
      await confirmAndDownloadBlob(blob, targetName);
      if (bytesSaved && Number(bytesSaved) > 0) {
        showToast(`Ruang dihemat: ${formatBytes(Number(bytesSaved))}`, "success", "Kompresi selesai");
      }
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Mengompres");
    } finally {
      btnRunCompress.disabled = !compressFile;
      btnRunCompress.textContent = "Kompres PDF";
    }
  });

  // 4. Rotate
  const inputRotate = document.getElementById("input-rotate");
  const btnRunRotate = document.getElementById("btn-run-rotate");
  const filenameRotate = document.getElementById("filename-rotate");
  let rotateFile = null;
  let selectedAngle = 90;

  document.querySelectorAll("[data-angle]").forEach(btn => {
    btn.addEventListener("click", (e) => {
      document.querySelectorAll("[data-angle]").forEach(b => b.classList.remove("active"));
      e.currentTarget.classList.add("active");
      selectedAngle = parseInt(e.currentTarget.dataset.angle, 10);
    });
  });

  inputRotate?.addEventListener("change", async (e) => {
    rotateFile = e.target.files[0];
    btnRunRotate.disabled = !rotateFile;
    if (rotateFile) {
      const meta = await inspectAndPreview(rotateFile);
      renderSelectedFileCard("rotate", rotateFile, meta, () => {
        rotateFile = null; inputRotate.value = ""; btnRunRotate.disabled = true;
      });
      if (filenameRotate && !filenameRotate.value) filenameRotate.value = `rotated_${rotateFile.name}`;
    }
  });
  btnRunRotate?.addEventListener("click", async () => {
    btnRunRotate.disabled = true;
    btnRunRotate.textContent = "Memutar Halaman...";
    const targetName = filenameRotate?.value.trim() || `rotated_${rotateFile.name}`;
    const formData = new FormData();
    formData.append("file", rotateFile);
    formData.append("degrees", selectedAngle);
    try {
      const res = await apiFetch("/api/toolbox/rotate", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Memutar");
    } finally {
      btnRunRotate.disabled = !rotateFile;
      btnRunRotate.textContent = "Terapkan Rotasi";
    }
  });

  // 5. Reorder
  const inputReorder = document.getElementById("input-reorder");
  const btnRunReorder = document.getElementById("btn-run-reorder");
  const reorderSeqInput = document.getElementById("reorder-seq");
  const reorderHelper = document.getElementById("reorder-helper");
  const filenameReorder = document.getElementById("filename-reorder");
  let reorderFile = null;

  inputReorder?.addEventListener("change", async (e) => {
    reorderFile = e.target.files[0];
    btnRunReorder.disabled = !reorderFile;
    if (reorderFile) {
      const meta = await inspectAndPreview(reorderFile);
      renderSelectedFileCard("reorder", reorderFile, meta, () => {
        reorderFile = null; inputReorder.value = ""; btnRunReorder.disabled = true; reorderHelper.classList.add("hidden");
      });
      if (meta?.page_count) {
        const sampleOrder = Array.from({ length: meta.page_count }, (_, i) => i + 1).reverse().join(", ");
        reorderHelper.textContent = `Dokumen memiliki ${meta.page_count} halaman. Masukkan urutan baru, misal: ${sampleOrder}`;
        reorderHelper.classList.remove("hidden");
      }
      if (filenameReorder && !filenameReorder.value) filenameReorder.value = `reordered_${reorderFile.name}`;
    }
  });
  btnRunReorder?.addEventListener("click", async () => {
    const seq = reorderSeqInput?.value.trim();
    if (!seq) {
      showToast("Masukkan urutan halaman baru (contoh: 3, 1, 2)", "warning");
      return;
    }
    btnRunReorder.disabled = true;
    btnRunReorder.textContent = "Menyusun Ulang...";
    const targetName = filenameReorder?.value.trim() || `reordered_${reorderFile.name}`;
    const formData = new FormData();
    formData.append("file", reorderFile);
    formData.append("new_order", seq);
    try {
      const res = await apiFetch("/api/toolbox/reorder", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Menyusun Ulang");
    } finally {
      btnRunReorder.disabled = !reorderFile;
      btnRunReorder.textContent = "Simpan Urutan Baru";
    }
  });

  // 6. Delete Pages
  const inputDelete = document.getElementById("input-delete-pages");
  const btnRunDelete = document.getElementById("btn-run-delete-pages");
  const deletePagesInput = document.getElementById("delete-pages-input");
  const filenameDelete = document.getElementById("filename-delete-pages");
  let deleteFile = null;

  inputDelete?.addEventListener("change", async (e) => {
    deleteFile = e.target.files[0];
    btnRunDelete.disabled = !deleteFile;
    if (deleteFile) {
      const meta = await inspectAndPreview(deleteFile);
      renderSelectedFileCard("delete-pages", deleteFile, meta, () => {
        deleteFile = null; inputDelete.value = ""; btnRunDelete.disabled = true;
      });
      if (filenameDelete && !filenameDelete.value) filenameDelete.value = `deleted_${deleteFile.name}`;
    }
  });
  btnRunDelete?.addEventListener("click", async () => {
    const pages = deletePagesInput?.value.trim();
    if (!pages) {
      showToast("Masukkan nomor halaman yang ingin dihapus (contoh: 2, 4)", "warning");
      return;
    }
    btnRunDelete.disabled = true;
    btnRunDelete.textContent = "Menghapus Halaman...";
    const targetName = filenameDelete?.value.trim() || `deleted_${deleteFile.name}`;
    const formData = new FormData();
    formData.append("file", deleteFile);
    formData.append("pages", pages);
    try {
      const res = await apiFetch("/api/toolbox/delete-pages", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Menghapus Halaman");
    } finally {
      btnRunDelete.disabled = !deleteFile;
      btnRunDelete.textContent = "Hapus Halaman Terpilih";
    }
  });

  // 7. Extract Pages
  const inputExtractPages = document.getElementById("input-extract-pages");
  const btnRunExtractPages = document.getElementById("btn-run-extract-pages");
  const extractPagesInput = document.getElementById("extract-pages-input");
  const filenameExtractPages = document.getElementById("filename-extract-pages");
  let extractPagesFile = null;

  inputExtractPages?.addEventListener("change", async (e) => {
    extractPagesFile = e.target.files[0];
    btnRunExtractPages.disabled = !extractPagesFile;
    if (extractPagesFile) {
      const meta = await inspectAndPreview(extractPagesFile);
      renderSelectedFileCard("extract-pages", extractPagesFile, meta, () => {
        extractPagesFile = null; inputExtractPages.value = ""; btnRunExtractPages.disabled = true;
      });
      if (filenameExtractPages && !filenameExtractPages.value) filenameExtractPages.value = `extracted_${extractPagesFile.name}`;
    }
  });
  btnRunExtractPages?.addEventListener("click", async () => {
    const pages = extractPagesInput?.value.trim();
    if (!pages) {
      showToast("Masukkan nomor halaman yang ingin diekstrak (contoh: 1, 3)", "warning");
      return;
    }
    btnRunExtractPages.disabled = true;
    btnRunExtractPages.textContent = "Mengekstrak Halaman...";
    const targetName = filenameExtractPages?.value.trim() || `extracted_${extractPagesFile.name}`;
    const formData = new FormData();
    formData.append("file", extractPagesFile);
    formData.append("pages", pages);
    try {
      const res = await apiFetch("/api/toolbox/extract-pages", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Ekstraksi");
    } finally {
      btnRunExtractPages.disabled = !extractPagesFile;
      btnRunExtractPages.textContent = "Ekstrak Halaman";
    }
  });

  // 8. Watermark
  const inputWatermark = document.getElementById("input-watermark");
  const btnRunWatermark = document.getElementById("btn-run-watermark");
  const filenameWatermark = document.getElementById("filename-watermark");
  let watermarkFile = null;

  inputWatermark?.addEventListener("change", async (e) => {
    watermarkFile = e.target.files[0];
    btnRunWatermark.disabled = !watermarkFile;
    if (watermarkFile) {
      const meta = await inspectAndPreview(watermarkFile);
      renderSelectedFileCard("watermark", watermarkFile, meta, () => {
        watermarkFile = null; inputWatermark.value = ""; btnRunWatermark.disabled = true;
      });
      if (filenameWatermark && !filenameWatermark.value) filenameWatermark.value = `watermarked_${watermarkFile.name}`;
    }
  });
  btnRunWatermark?.addEventListener("click", async () => {
    const text = document.getElementById("watermark-text")?.value.trim();
    if (!text) {
      showToast("Silakan tulis teks cap watermark terlebih dahulu.", "warning");
      return;
    }
    btnRunWatermark.disabled = true;
    btnRunWatermark.textContent = "Membubuhkan Watermark...";
    const opacity = document.getElementById("watermark-opacity")?.value || "0.3";
    const targetName = filenameWatermark?.value.trim() || `watermarked_${watermarkFile.name}`;
    const formData = new FormData();
    formData.append("file", watermarkFile);
    formData.append("text", text);
    formData.append("opacity", opacity);
    try {
      const res = await apiFetch("/api/toolbox/watermark", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Watermark");
    } finally {
      btnRunWatermark.disabled = !watermarkFile;
      btnRunWatermark.textContent = "Terapkan Watermark";
    }
  });

  // 9. Page Numbers
  const inputPageNums = document.getElementById("input-page-numbers");
  const btnRunPageNums = document.getElementById("btn-run-page-numbers");
  const pageNumFmtInput = document.getElementById("pagenum-fmt");
  const filenamePageNumbers = document.getElementById("filename-page-numbers");
  let pageNumsFile = null;

  document.querySelectorAll(".preset-chip[data-fmt]").forEach(chip => {
    chip.addEventListener("click", () => {
      pageNumFmtInput.value = chip.dataset.fmt;
    });
  });

  inputPageNums?.addEventListener("change", async (e) => {
    pageNumsFile = e.target.files[0];
    btnRunPageNums.disabled = !pageNumsFile;
    if (pageNumsFile) {
      const meta = await inspectAndPreview(pageNumsFile);
      renderSelectedFileCard("page-numbers", pageNumsFile, meta, () => {
        pageNumsFile = null; inputPageNums.value = ""; btnRunPageNums.disabled = true;
      });
      if (filenamePageNumbers && !filenamePageNumbers.value) filenamePageNumbers.value = `numbered_${pageNumsFile.name}`;
    }
  });
  btnRunPageNums?.addEventListener("click", async () => {
    btnRunPageNums.disabled = true;
    btnRunPageNums.textContent = "Menambahkan Nomor...";
    const fmt = pageNumFmtInput?.value.trim() || "Halaman {page} dari {total}";
    const targetName = filenamePageNumbers?.value.trim() || `numbered_${pageNumsFile.name}`;
    const formData = new FormData();
    formData.append("file", pageNumsFile);
    formData.append("format_str", fmt);
    try {
      const res = await apiFetch("/api/toolbox/page-numbers", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Penomoran");
    } finally {
      btnRunPageNums.disabled = !pageNumsFile;
      btnRunPageNums.textContent = "Sisipkan Nomor Halaman";
    }
  });

  // 10. Metadata
  const inputMeta = document.getElementById("input-metadata");
  const btnRunMeta = document.getElementById("btn-run-metadata");
  const filenameMeta = document.getElementById("filename-metadata");
  let metaFile = null;

  inputMeta?.addEventListener("change", async (e) => {
    metaFile = e.target.files[0];
    btnRunMeta.disabled = !metaFile;
    if (metaFile) {
      const meta = await inspectAndPreview(metaFile);
      renderSelectedFileCard("metadata", metaFile, meta, () => {
        metaFile = null; inputMeta.value = ""; btnRunMeta.disabled = true;
      });
      if (filenameMeta && !filenameMeta.value) filenameMeta.value = `updated_${metaFile.name}`;
    }
  });
  btnRunMeta?.addEventListener("click", async () => {
    btnRunMeta.disabled = true;
    btnRunMeta.textContent = "Menyimpan Metadata...";
    const targetName = filenameMeta?.value.trim() || `updated_${metaFile.name}`;
    const formData = new FormData();
    formData.append("file", metaFile);
    formData.append("title", document.getElementById("meta-title")?.value.trim() || "");
    formData.append("author", document.getElementById("meta-author")?.value.trim() || "");
    formData.append("subject", document.getElementById("meta-subject")?.value.trim() || "");
    formData.append("keywords", document.getElementById("meta-keywords")?.value.trim() || "");
    try {
      const res = await apiFetch("/api/toolbox/metadata", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Metadata");
    } finally {
      btnRunMeta.disabled = !metaFile;
      btnRunMeta.textContent = "Simpan Metadata";
    }
  });

  // 11. PDF to Images
  const inputPdf2Img = document.getElementById("input-pdf2img");
  const btnRunPdf2Img = document.getElementById("btn-run-pdf2img");
  const filenamePdf2Img = document.getElementById("filename-pdf2img");
  let pdf2ImgFile = null;

  inputPdf2Img?.addEventListener("change", async (e) => {
    pdf2ImgFile = e.target.files[0];
    btnRunPdf2Img.disabled = !pdf2ImgFile;
    if (pdf2ImgFile) {
      const meta = await inspectAndPreview(pdf2ImgFile);
      renderSelectedFileCard("pdf2img", pdf2ImgFile, meta, () => {
        pdf2ImgFile = null; inputPdf2Img.value = ""; btnRunPdf2Img.disabled = true;
      });
      if (filenamePdf2Img && !filenamePdf2Img.value) filenamePdf2Img.value = `${pdf2ImgFile.name.replace(/\.pdf$/i, "")}_images.zip`;
    }
  });
  btnRunPdf2Img?.addEventListener("click", async () => {
    btnRunPdf2Img.disabled = true;
    btnRunPdf2Img.textContent = "Merender Gambar...";
    const dpi = document.getElementById("pdf2img-dpi")?.value || "150";
    const targetName = filenamePdf2Img?.value.trim() || `${pdf2ImgFile.name.replace(/\.pdf$/i, "")}_images.zip`;
    const formData = new FormData();
    formData.append("file", pdf2ImgFile);
    formData.append("dpi", dpi);
    try {
      const res = await apiFetch("/api/toolbox/pdf-to-images", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Render Gambar");
    } finally {
      btnRunPdf2Img.disabled = !pdf2ImgFile;
      btnRunPdf2Img.textContent = "Render & Unduh ZIP";
    }
  });

  // 12. Images to PDF
  const inputImg2Pdf = document.getElementById("input-img2pdf");
  const listImg2Pdf = document.getElementById("list-img2pdf");
  const btnRunImg2Pdf = document.getElementById("btn-run-img2pdf");
  const btnClearImg2Pdf = document.getElementById("btn-clear-img2pdf");
  const filenameImg2Pdf = document.getElementById("filename-img2pdf");
  let imgFiles = [];

  function updateImg2PdfUI() {
    renderMultiFileList(
      imgFiles,
      listImg2Pdf,
      (idx) => { imgFiles.splice(idx, 1); updateImg2PdfUI(); },
      (idx) => { if (idx > 0) { [imgFiles[idx - 1], imgFiles[idx]] = [imgFiles[idx], imgFiles[idx - 1]]; updateImg2PdfUI(); } },
      (idx) => { if (idx < imgFiles.length - 1) { [imgFiles[idx + 1], imgFiles[idx]] = [imgFiles[idx], imgFiles[idx + 1]]; updateImg2PdfUI(); } }
    );
    btnRunImg2Pdf.disabled = imgFiles.length === 0;
    btnClearImg2Pdf.classList.toggle("hidden", imgFiles.length === 0);
    if (imgFiles[0]) inspectAndPreview(imgFiles[0]);
    else inspectAndPreview(null);
  }

  inputImg2Pdf?.addEventListener("change", (e) => {
    imgFiles = imgFiles.concat(Array.from(e.target.files));
    inputImg2Pdf.value = "";
    updateImg2PdfUI();
  });
  btnClearImg2Pdf?.addEventListener("click", () => { imgFiles = []; updateImg2PdfUI(); });
  btnRunImg2Pdf?.addEventListener("click", async () => {
    btnRunImg2Pdf.disabled = true;
    btnRunImg2Pdf.textContent = "Membangun PDF...";
    const targetName = filenameImg2Pdf?.value.trim() || "images_assembled.pdf";
    const formData = new FormData();
    imgFiles.forEach(f => formData.append("files", f));
    try {
      const res = await apiFetch("/api/toolbox/images-to-pdf", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Menyusun PDF");
    } finally {
      btnRunImg2Pdf.disabled = imgFiles.length === 0;
      btnRunImg2Pdf.textContent = "Bangun Dokumen PDF";
    }
  });

  // 13. Extract Text
  const inputText = document.getElementById("input-text");
  const btnRunText = document.getElementById("btn-run-text");
  const btnCopyText = document.getElementById("btn-copy-text");
  const textOutput = document.getElementById("text-output");
  let textFile = null;

  inputText?.addEventListener("change", async (e) => {
    textFile = e.target.files[0];
    btnRunText.disabled = !textFile;
    if (textFile) {
      const meta = await inspectAndPreview(textFile);
      renderSelectedFileCard("text", textFile, meta, () => {
        textFile = null; inputText.value = ""; btnRunText.disabled = true; btnCopyText.classList.add("hidden"); textOutput.value = "";
      });
    }
  });
  btnRunText?.addEventListener("click", async () => {
    btnRunText.disabled = true;
    btnRunText.textContent = "Mengekstrak Teks...";
    const formData = new FormData();
    formData.append("file", textFile);
    try {
      const res = await apiFetch("/api/toolbox/extract-text", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const data = await res.json();
      textOutput.value = data.text || "(Tidak ada lapisan teks terbaca pada dokumen ini)";
      btnCopyText?.classList.remove("hidden");
      showToast("Teks berhasil diekstrak!", "success", "Ekstraksi selesai");
    } catch (err) {
      showToast(`Gagal mengekstrak teks: ${err.message}`, "error", "Ekstraksi Gagal");
    } finally {
      btnRunText.disabled = !textFile;
      btnRunText.textContent = "Ekstrak Teks";
    }
  });
  btnCopyText?.addEventListener("click", () => {
    if (!textOutput.value) return;
    navigator.clipboard.writeText(textOutput.value).then(() => showToast("Teks disalin ke clipboard!", "success"));
  });

  // 14. Local OCR
  const inputOcr = document.getElementById("input-ocr");
  const btnRunOcr = document.getElementById("btn-run-ocr");
  const filenameOcr = document.getElementById("filename-ocr");
  let ocrFile = null;

  inputOcr?.addEventListener("change", async (e) => {
    ocrFile = e.target.files[0];
    btnRunOcr.disabled = !ocrFile;
    if (ocrFile) {
      const meta = await inspectAndPreview(ocrFile);
      renderSelectedFileCard("ocr", ocrFile, meta, () => {
        ocrFile = null; inputOcr.value = ""; btnRunOcr.disabled = true;
      });
      if (filenameOcr && !filenameOcr.value) filenameOcr.value = `searchable_${ocrFile.name.replace(/\.(png|jpg|jpeg)$/i, ".pdf")}`;
    }
  });
  btnRunOcr?.addEventListener("click", async () => {
    btnRunOcr.disabled = true;
    btnRunOcr.textContent = "Menjalankan OCR Luring...";
    const lang = document.getElementById("ocr-lang")?.value || "ind+eng";
    const targetName = filenameOcr?.value.trim() || `searchable_${ocrFile.name}`;
    const formData = new FormData();
    formData.append("file", ocrFile);
    formData.append("language", lang);
    try {
      const res = await apiFetch("/api/toolbox/ocr", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal OCR");
    } finally {
      btnRunOcr.disabled = !ocrFile;
      btnRunOcr.textContent = "Jalankan OCR Lokal";
    }
  });

  // 15. Office to PDF
  const inputOffice = document.getElementById("input-office");
  const btnRunOffice = document.getElementById("btn-run-office");
  const filenameOffice = document.getElementById("filename-office");
  let officeFile = null;

  inputOffice?.addEventListener("change", async (e) => {
    officeFile = e.target.files[0];
    btnRunOffice.disabled = !officeFile;
    if (officeFile) {
      await inspectAndPreview(officeFile);
      renderSelectedFileCard("office", officeFile, null, () => {
        officeFile = null; inputOffice.value = ""; btnRunOffice.disabled = true;
      });
      if (filenameOffice && !filenameOffice.value) filenameOffice.value = `${officeFile.name.replace(/\.[^/.]+$/, "")}.pdf`;
    }
  });
  btnRunOffice?.addEventListener("click", async () => {
    btnRunOffice.disabled = true;
    btnRunOffice.textContent = "Mengonversi ke PDF...";
    const targetName = filenameOffice?.value.trim() || `${officeFile.name.replace(/\.[^/.]+$/, "")}.pdf`;
    const formData = new FormData();
    formData.append("file", officeFile);
    try {
      const res = await apiFetch("/api/toolbox/convert-office", { method: "POST", body: formData });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const blob = await res.blob();
      await confirmAndDownloadBlob(blob, targetName);
    } catch (err) {
      if (err.message !== "Canceled by user") showToast(err.message, "error", "Gagal Konversi Office");
    } finally {
      btnRunOffice.disabled = !officeFile;
      btnRunOffice.textContent = "Konversi ke PDF";
    }
  });
}

// --- Agent Orchestrator Tab ---
function initAgent() {
  const promptInput = document.getElementById("agent-prompt");
  const btnPlan = document.getElementById("btn-generate-plan");
  const planContainer = document.getElementById("plan-container");
  const emptyPlaceholder = document.getElementById("plan-empty-placeholder");
  const planSummary = document.getElementById("plan-summary");
  const stepsList = document.getElementById("plan-steps-list");
  const btnExecute = document.getElementById("btn-execute-plan");
  const resultCard = document.getElementById("execution-result-card");

  let currentPlan = null;
  let currentPrompt = "";

  // Prompt chips
  document.querySelectorAll(".chip").forEach(chip => {
    chip.addEventListener("click", () => {
      promptInput.value = chip.dataset.prompt;
    });
  });

  btnPlan?.addEventListener("click", async () => {
    currentPrompt = promptInput.value.trim();
    if (!currentPrompt) {
      showToast("Silakan tuliskan instruksi terlebih dahulu.", "warning");
      return;
    }

    const workingDir = (document.getElementById("agent-working-dir")?.value || ".").trim() || ".";

    btnPlan.disabled = true;
    btnPlan.textContent = "Menganalisis Rencana...";

    try {
      const res = await apiFetch("/api/agent/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: currentPrompt, source_dir: workingDir })
      });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const data = await res.json();
      currentPlan = data.plan;

      renderPlan(currentPlan, planSummary, stepsList, btnExecute);
      emptyPlaceholder?.classList.add("hidden");
      planContainer?.classList.remove("hidden");
      resultCard?.classList.add("hidden");
      showToast("Rencana kerja berhasil disusun!", "success");
    } catch (err) {
      showToast(`Gagal menyusun rencana: ${err.message}`, "error", "Perencanaan Gagal");
    } finally {
      btnPlan.disabled = false;
      btnPlan.textContent = "Susun Rencana";
    }
  });

  btnExecute?.addEventListener("click", async () => {
    if (!currentPlan || !currentPlan.steps || currentPlan.steps.length === 0) {
      showToast("Tidak ada langkah yang dapat dieksekusi.", "warning");
      return;
    }

    if (currentPlan.requires_confirmation) {
      showConfirmationModal(currentPlan, () => executePlanRequest(true));
    } else {
      executePlanRequest(false);
    }
  });

  async function executePlanRequest(confirmed) {
    btnExecute.disabled = true;
    btnExecute.textContent = "Mengeksekusi Langkah...";

    const stepCards = document.querySelectorAll(".step-card");
    stepCards.forEach(c => {
      c.classList.remove("completed", "failed", "active-running");
      const s = c.querySelector(".step-status");
      if (s) s.textContent = "Menunggu...";
    });

    if (stepCards[0]) {
      stepCards[0].classList.add("active-running");
      const s0 = stepCards[0].querySelector(".step-status");
      if (s0) s0.textContent = "Memproses...";
    }

    try {
      const res = await apiFetch("/api/agent/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          plan: currentPlan,
          prompt: currentPrompt,
          confirmed: confirmed
        })
      });
      if (!res.ok) throw new Error(await extractErrorMessage(res));
      const report = await res.json();

      stepCards.forEach(c => c.classList.remove("active-running"));

      if (report.status === "COMPLETED" || report.status === "PARTIAL") {
        const partial = report.status === "PARTIAL";
        const outputs = report.final_outputs || (report.final_output ? [report.final_output] : []);
        stepCards.forEach(c => {
          c.classList.add("completed");
          const s = c.querySelector(".step-status");
          if (s) s.textContent = "Selesai";
        });

        resultCard.className = `execution-result-card ${partial ? "partial-card" : ""}`;
        let resultHtml = `
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong style="color:var(${partial ? "--warn" : "--ok"}); display:inline-flex; align-items:center; gap:6px;">
              ${partial ? "" : `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`}
              ${partial ? "Selesai sebagian" : "Selesai dan terverifikasi"}
            </strong>
            <span class="badge ${partial ? "badge-neutral" : "badge-success"}">${partial ? "Perlu diperiksa" : "Lolos"}</span>
          </div>
          <p style="margin-top:8px;">
            ${outputs.length > 1
              ? `${outputs.length} berkas hasil di folder: <code>${escapeHtml(report.final_output.replace(/[/\\][^/\\]*$/, ""))}</code>`
              : `Berkas hasil: <code>${escapeHtml(report.final_output || "Operasi selesai di direktori kerja")}</code>`}
          </p>
          ${renderFileReport(report)}
          <p style="margin-top:4px; font-size:12px; color:var(--text-muted);">
            Selesai dalam ${(report.duration_ms || 0).toFixed(1)} ms di perangkat ini
          </p>
        `;

        if (outputs.length === 1) {
          resultHtml += `
            <div class="agent-output-bar">
              <button type="button" id="btn-agent-download-file" class="btn btn-primary btn-sm">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                Simpan & Unduh Berkas Hasil
              </button>
            </div>
          `;
        }

        if (report.extracted_text) {
          resultHtml += `
            <div style="margin-top: 16px;">
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <label style="font-weight:500; font-size:12px; color:var(--text-muted);">Pratinjau Teks Terekstrak:</label>
                <div style="display:flex; gap:8px;">
                  <button type="button" id="btn-agent-copy-text" class="btn btn-secondary btn-sm">Salin Teks</button>
                  <button type="button" id="btn-agent-save-txt" class="btn btn-secondary btn-sm">Unduh .TXT</button>
                </div>
              </div>
              <pre class="agent-text-preview" style="background:var(--bg-panel); border:1px solid var(--line-hair); padding:10px; font-size:12px; max-height:220px; overflow-y:auto; white-space:pre-wrap;">${escapeHtml(report.extracted_text)}</pre>
            </div>
          `;
        }

        resultCard.innerHTML = resultHtml;
        resultCard.classList.remove("hidden");

        const btnAgentDownload = document.getElementById("btn-agent-download-file");
        if (btnAgentDownload && report.final_output) {
          btnAgentDownload.addEventListener("click", async () => {
            try {
              btnAgentDownload.disabled = true;
              btnAgentDownload.textContent = "Mengambil Berkas...";
              const fileRes = await apiFetch(`/api/system/download-file?path=${encodeURIComponent(report.final_output)}`);
              if (!fileRes.ok) throw new Error(await extractErrorMessage(fileRes));
              const blob = await fileRes.blob();
              const defaultName = report.final_output.split(/[/\\]/).pop() || "hasil_dokumen.pdf";
              await confirmAndDownloadBlob(blob, defaultName);
            } catch (dlErr) {
              if (dlErr.message !== "Canceled by user") {
                showToast(`Gagal mengunduh berkas: ${dlErr.message}`, "error");
              }
            } finally {
              btnAgentDownload.disabled = false;
              btnAgentDownload.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg> Simpan & Unduh Berkas Hasil`;
            }
          });
        }

        const btnCopyAgentText = document.getElementById("btn-agent-copy-text");
        if (btnCopyAgentText && report.extracted_text) {
          btnCopyAgentText.addEventListener("click", () => {
            navigator.clipboard.writeText(report.extracted_text).then(() => {
              showToast("Teks hasil agen berhasil disalin!", "success");
            });
          });
        }

        const btnSaveTxt = document.getElementById("btn-agent-save-txt");
        if (btnSaveTxt && report.extracted_text) {
          btnSaveTxt.addEventListener("click", async () => {
            const blob = new Blob([report.extracted_text], { type: "text/plain;charset=utf-8" });
            await confirmAndDownloadBlob(blob, "hasil_ekstraksi.txt");
          });
        }

        if (partial) {
          showToast(`${report.files_failed} dari ${report.files_total} berkas gagal. Periksa laporannya.`, "warning", "Selesai sebagian");
        } else {
          showToast("Alur kerja agen berhasil diselesaikan!", "success", "Alur kerja selesai");
        }
      } else {
        resultCard.className = "execution-result-card error-card";
        resultCard.innerHTML = `
          <strong style="color: var(--err); display: inline-flex; align-items: center; gap: 6px;">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            Alur Kerja Terhenti di Langkah ${report.failed_step || '?'}
          </strong>
          <p style="margin-top: 8px; font-size: 13px; color: var(--text-main);">
            ${escapeHtml(report.error_report?.user_message || report.message || "Eksekusi mengalami kesalahan.")}
          </p>
          <p style="font-size: 11.5px; color: var(--text-muted); margin-top: 6px;">
            Tindakan Disarankan: <code>${escapeHtml(report.error_report?.recommended_action || "ABORT_STEP")}</code> &bull; Kategori: ${escapeHtml(report.error_report?.category || "ERROR")}
          </p>
          ${renderFileReport(report)}
        `;
        resultCard.classList.remove("hidden");

        if (report.failed_step && stepCards[report.failed_step - 1]) {
          stepCards[report.failed_step - 1].classList.add("failed");
          const s = stepCards[report.failed_step - 1].querySelector(".step-status");
          if (s) s.textContent = "Gagal";
        }
        showToast("Eksekusi alur kerja agen terhenti karena kesalahan.", "error", "Eksekusi Gagal");
      }
    } catch (err) {
      showToast(`Gagal mengeksekusi rencana: ${err.message}`, "error", "Eksekusi Gagal");
    } finally {
      btnExecute.disabled = false;
      btnExecute.textContent = "Jalankan Rencana";
    }
  }
}

// Laporan per berkas. Untuk satu berkas yang berhasil, baris berkas hasil sudah cukup.
function renderFileReport(report) {
  const files = report.file_results || [];
  if (files.length < 2 && !report.files_failed) return "";
  const rows = files.map(f => `
    <li>${f.success ? "Berhasil" : "Gagal"}: <code>${escapeHtml(f.name)}</code>${f.success ? "" : ` &mdash; ${escapeHtml(f.error)}`}</li>`).join("");
  return `
    <p style="margin-top:8px;"><strong>${report.files_succeeded} berhasil, ${report.files_failed} gagal</strong> dari ${report.files_total} berkas</p>
    <ul style="margin-top:4px; padding-left:18px; font-size:12px; max-height:160px; overflow-y:auto;">${rows}</ul>`;
}

function fileNames(paths, limit = 5) {
  const names = paths.slice(0, limit).map(p => p.split(/[/\\]/).pop()).join(", ");
  return paths.length > limit ? `${names}, dan ${paths.length - limit} lainnya` : names;
}

function renderPlan(plan, summaryEl, stepsEl, btnExecute) {
  summaryEl.textContent = plan.summary;
  if (plan.files) {
    summaryEl.textContent += plan.files.length
      ? ` — ${plan.files.length} berkas: ${fileNames(plan.files)}`
      : " — tidak ada berkas yang cocok di folder ini";
  }
  stepsEl.innerHTML = "";

  if (!plan.steps || plan.steps.length === 0) {
    stepsEl.innerHTML = `<div style="padding:14px; color:var(--warn);">Instruksi belum memiliki langkah kerja otomatis.</div>`;
    if (btnExecute) btnExecute.disabled = true;
    return;
  }

  if (btnExecute) btnExecute.disabled = false;

  plan.steps.forEach(step => {
    const card = document.createElement("div");
    card.className = `step-card ${step.is_destructive ? "destructive" : ""}`;
    card.innerHTML = `
      <div class="step-badge">${step.step_id}</div>
      <div class="step-desc">
        ${escapeHtml(step.description)}<code>${escapeHtml(step.tool_name)}</code>
      </div>
      <div class="step-status">${step.is_destructive ? "Perlu izin" : "Siap"}</div>
    `;
    stepsEl.appendChild(card);
  });
}

function showConfirmationModal(plan, onConfirm) {
  const modal = document.getElementById("modal-confirm");
  const modalDesc = document.getElementById("modal-desc");
  const btnCancel = document.getElementById("btn-modal-cancel");
  const btnProceed = document.getElementById("btn-modal-proceed");

  if (modalDesc) {
    const affected = plan.files ? ` Berkas yang terkena (${plan.files.length}): ${fileNames(plan.files, 10)}.` : "";
    modalDesc.textContent = `Alur kerja ini memerlukan otorisasi karena berisi tindakan permanen: "${plan.summary}".${affected} Apakah Anda yakin ingin melanjutkan?`;
  }

  modal.classList.remove("hidden");
  const cleanup = () => {
    modal.classList.add("hidden");
    btnCancel.onclick = null;
    btnProceed.onclick = null;
  };
  btnCancel.onclick = () => { cleanup(); showToast("Eksekusi dibatalkan.", "info"); };
  btnProceed.onclick = () => { cleanup(); onConfirm(); };
}

function initAuditLog() {
  document.getElementById("btn-refresh-audit")?.addEventListener("click", loadAuditLog);
  loadAuditLog();
}

async function loadAuditLog() {
  const tbody = document.getElementById("audit-table-body");
  if (!tbody) return;

  try {
    const res = await apiFetch("/api/system/history?limit=50");
    if (!res.ok) throw new Error("Gagal mengambil riwayat audit.");
    const data = await res.json();
    const records = data.records || [];

    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 24px;">Belum ada aktivitas dokumen tercatat.</td></tr>`;
      return;
    }

    tbody.innerHTML = records.map(r => `
      <tr>
        <td style="color:var(--text-muted);">${new Date(r.timestamp).toLocaleTimeString()}</td>
        <td><strong>${escapeHtml(r.tool_name)}</strong></td>
        <td>${r.input_file_count}</td>
        <td>${r.output_file_count}</td>
        <td>${r.duration_ms} ms</td>
        <td><span class="badge ${r.success ? "badge-success" : "badge-neutral"}">${r.success ? "Berhasil" : "Gagal"}</span></td>
      </tr>
    `).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--err); padding: 24px;">Gagal memuat log audit: ${escapeHtml(err.message)}</td></tr>`;
  }
}

function initSystemHealth() {
  document.getElementById("btn-refresh-health")?.addEventListener("click", loadSystemHealth);
  loadSystemHealth();
}

async function loadSystemHealth() {
  try {
    const res = await apiFetch("/api/system/health");
    if (!res.ok) throw new Error("Gagal memuat status sistem.");
    const data = await res.json();

    const pyMuEl = document.getElementById("sys-pymupdf");
    if (pyMuEl) pyMuEl.textContent = `v${data.engines.pymupdf_version}`;
    const ocrEl = document.getElementById("sys-ocr");
    if (ocrEl) ocrEl.textContent = data.engines.ocr_available ? "Siap dipakai" : "Belum terpasang, memakai teks asli";
    const officeEl = document.getElementById("sys-office");
    if (officeEl) officeEl.textContent = data.engines.office_conversion.can_convert_office_to_pdf ? "Siap dipakai" : "Tidak tersedia";
    const wsEl = document.getElementById("sys-workspace");
    if (wsEl) wsEl.textContent = data.sandbox.workspace_root;
    const rootsEl = document.getElementById("sys-allowed-roots");
    if (rootsEl) rootsEl.innerHTML = data.sandbox.allowed_roots.map(r => `<div>&bull; ${escapeHtml(r)}</div>`).join("");
  } catch (err) {
    showToast(`Gagal memuat status sistem: ${err.message}`, "error");
  }
}

function renderMultiFileList(files, container, onRemove, onMoveUp = null, onMoveDown = null) {
  container.innerHTML = "";
  files.forEach((f, idx) => {
    const item = document.createElement("div");
    item.className = "file-item";
    item.innerHTML = `
      <div class="file-main">${DOC_ICON}<div><b>${escapeHtml(f.name)}</b><small>${formatBytes(f.size)}</small></div></div>
      <div class="file-item-actions">
        <button type="button" class="file-move-btn btn-up" title="Pindah Ke Atas" ${idx === 0 ? "disabled" : ""}>&uarr;</button>
        <button type="button" class="file-move-btn btn-down" title="Pindah Ke Bawah" ${idx === files.length - 1 ? "disabled" : ""}>&darr;</button>
        <button type="button" class="file-remove-btn" title="Hapus">&times;</button>
      </div>
    `;
    if (onMoveUp) item.querySelector(".btn-up").addEventListener("click", () => onMoveUp(idx));
    if (onMoveDown) item.querySelector(".btn-down").addEventListener("click", () => onMoveDown(idx));
    item.querySelector(".file-remove-btn").addEventListener("click", () => onRemove(idx));
    container.appendChild(item);
  });
}

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function downloadBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
