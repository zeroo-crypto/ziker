// ZEROo: tambahan khusus aplikasi desktop (tombol jendela, tarik berkas, dialog simpan Windows).
// Tidak melakukan apa pun di versi web.
(() => {
  if (new URLSearchParams(location.search).get("app") !== "1") return;
  document.documentElement.dataset.shell = "app";

  const $ = (s, r = document) => r.querySelector(s);
  const bridge = new Promise(resolve => {
    if (window.pywebview?.api?.save_result) resolve(window.pywebview.api);
    else addEventListener("pywebviewready", () => resolve(window.pywebview.api), { once: true });
  });

  // --- Tombol jendela ---
  document.querySelectorAll("[data-shell-win]").forEach(b => {
    b.addEventListener("click", async () => (await bridge)[`window_${b.dataset.shellWin}`]());
  });

  // --- Dialog Simpan Windows ---
  // Dengan header ini server menahan hasil dan membalas JSON berisi result_id.
  const webFetch = window.fetch.bind(window);
  window.fetch = (url, options = {}) => {
    if (typeof url !== "string" || !url.startsWith("/api/")) return webFetch(url, options);
    const headers = new Headers(options.headers);
    headers.set("X-ZEROO-App", "1");
    return webFetch(url, { ...options, headers });
  };

  const webSave = window.confirmAndDownloadBlob;
  window.confirmAndDownloadBlob = async (blob, name) => {
    if (blob.type !== "application/json") return webSave(blob, name);
    const { result_id } = JSON.parse(await blob.text());
    const saved = await (await bridge).save_result(result_id, name);
    if (saved.status === "error") throw new Error(saved.message);
    if (saved.status === "canceled") {
      showToast("Penyimpanan file dibatalkan.", "info", "Dibatalkan");
      throw new Error("Canceled by user");
    }
    showToast(saved.path, "success", "Dokumen disimpan");
    return saved.path;
  };

  // --- Tarik berkas ke mana pun di halaman alat ---
  const IMAGE = /\.(png|jpe?g|webp|bmp|gif|tiff?)$/i;
  const KINDS = [
    { accept: "application/pdf", label: "PDF", test: f => /\.pdf$/i.test(f.name) },
    { accept: "image/*", label: "gambar", test: f => IMAGE.test(f.name) },
    { accept: ".docx", label: "Word (.docx)", test: f => /\.docx$/i.test(f.name) }
  ];
  const kindsOf = input => KINDS.filter(k => input.accept.split(",").includes(k.accept));
  const activeInput = () => {
    const open = $(".window.open.active");
    return open?.dataset.app === "toolbox" ? $(".tool-pane.active .file-input", open) : null;
  };
  const hasFiles = e => [...(e.dataTransfer?.types || [])].includes("Files");
  const highlight = zone => document.querySelectorAll(".dropzone").forEach(z => z.classList.toggle("dragover", z === zone));

  function dropFiles(files) {
    const input = activeInput();
    if (!input) {
      showToast("Buka halaman alat dulu, lalu letakkan berkas di sana.", "error", "Berkas tidak diterima");
      return;
    }
    const kinds = kindsOf(input);
    const label = kinds.map(k => k.label).join(" atau ");
    const good = files.filter(f => kinds.some(k => k.test(f)));
    const bad = files.filter(f => !good.includes(f));
    if (bad.length) {
      const names = bad.length === 1 ? `“${bad[0].name}”` : `${bad.length} berkas`;
      showToast(`${names} ditolak. Alat ini hanya menerima berkas ${label}.`, "error", "Jenis berkas tidak sesuai");
    }
    if (!good.length) return;
    if (good.length > 1 && !input.multiple) {
      showToast("Alat ini memproses satu berkas. Letakkan satu berkas saja.", "error", "Terlalu banyak berkas");
      return;
    }
    const accepted = new DataTransfer();
    good.forEach(f => accepted.items.add(f));
    input.files = accepted.files;
    input.dispatchEvent(new Event("change"));
  }

  // Fase capture, supaya pendengar per area di app.js tidak ikut memproses berkas yang sama.
  const onDrag = handler => e => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    e.stopPropagation();
    handler(e);
  };
  addEventListener("dragover", onDrag(e => {
    const input = activeInput();
    e.dataTransfer.dropEffect = "copy";
    highlight(input ? input.closest(".dropzone") : null);
  }), true);
  addEventListener("dragleave", onDrag(e => { if (!e.relatedTarget) highlight(null); }), true);
  addEventListener("drop", onDrag(e => {
    highlight(null);
    dropFiles([...e.dataTransfer.files]);
  }), true);
})();
