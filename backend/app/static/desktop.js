// ZIKer: tambahan khusus aplikasi desktop (tombol jendela, dialog Windows, pilihan yang diingat).
// Tidak melakukan apa pun di versi web.
(() => {
  if (!inApp) return;

  const bridge = new Promise(resolve => {
    if (window.pywebview?.api?.save_result) resolve(window.pywebview.api);
    else addEventListener("pywebviewready", () => resolve(window.pywebview.api), { once: true });
  });

  /** Dialog Windows juga jendela di atas halaman, jadi latarnya ikut buram. */
  const behind = async call => {
    veil("windows", true);
    try { return await call; } finally { veil("windows", false); }
  };

  // --- Pengaturan > Berkas dan Tentang ---
  const folderName = byId("save-folder-name");
  const tellFolder = ({ path }) => {
    folderName.textContent = path || "Folder yang terakhir dipakai";
    folderName.title = path || "";
    show(byId("btn-save-folder-reset"), Boolean(path));
  };
  bridge.then(async api => tellFolder(await api.save_folder()));
  byId("btn-save-folder").addEventListener("click", async () => tellFolder(await behind((await bridge).pick_save_folder())));
  byId("btn-save-folder-reset").addEventListener("click", async () => {
    tellFolder(await (await bridge).forget_save_folder());
    byId("btn-save-folder").focus();
  });
  byId("btn-open-data").addEventListener("click", async () => (await bridge).open_data_folder());

  // --- Tombol jendela ---
  $$("[data-shell-win]").forEach(b => b.addEventListener("click", async () => (await bridge)[`window_${b.dataset.shellWin}`]()));

  // --- Pilihan yang diingat ---
  window.saveSetting = async (key, value) => (await bridge).set_setting(key, value);

  // --- Tampilkan di folder (R8) ---
  window.revealFile = async key => {
    const shown = await (await bridge).reveal(key);
    if (shown.status === "error") showToast(shown.message, "error", "Berkas tidak ditemukan");
  };

  // --- Folder kerja agen ---
  // "." berarti folder program, dan itu tidak pernah dimaksud pengguna aplikasi.
  Object.assign(byId("agent-working-dir"), { value: "", placeholder: "Belum dipilih" });
  byId("btn-pick-folder").addEventListener("click", async () => {
    const chosen = await behind((await bridge).pick_folder());
    if (!chosen.path) return;
    byId("agent-working-dir").value = chosen.path;
    forgive("agent-working-dir");
  });

  // --- Dialog Simpan Windows (R7) ---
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
    const saved = await behind((await bridge).save_result(result_id, name));
    if (saved.status === "error") throw new Error(saved.message);
    if (saved.status === "canceled") {
      showToast("Penyimpanan file dibatalkan.", "info", "Dibatalkan");
      throw new Error(CANCELED);
    }
    if (SETTINGS.reveal.value === "on") window.revealFile(result_id);
    showToast(saved.path, "success", "Dokumen disimpan", { label: "Tampilkan di folder", run: () => window.revealFile(result_id) });
    return saved.path;
  };
})();
