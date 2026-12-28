// ZIKer: satu halaman besar yang bisa ditandai, untuk alat yang bekerja di atas isi halaman.
// Letak tanda disimpan sebagai bagian dari lebar dan tinggi halaman (0 sampai 1), jadi sama di layar dan di berkas.

const PICTURES_KEPT = 6; // gambar halaman besar yang disimpan di memori
const SMALLEST = 6; // kotak yang lebih kecil dari ini dianggap ketukan (px)
const NUDGE = .005, NUDGE_FAR = .05; // langkah tombol panah
const clamp = (value, low = 0, high = 1) => Math.max(low, Math.min(high, value));

/**
 * Penampil halaman: gambar, nomor halaman, dan lapisan untuk tanda.
 * onFile(ada): berkas berganti atau dihapus. onPage(nomor): halaman lain tampil. onReset: tombol di kepala panel.
 */
function makeSheet(t, { reset, onFile, onPage, onReset }) {
  const root = byId(`sheet-${t.key}`);
  root.innerHTML = `<div class="page-card">
      <div class="picker-head"><p class="helper-text" role="status"></p><button type="button" class="page-reset hidden">${reset}</button></div>
      <div class="sheet-scroll scroller"><div class="sheet-page"><img alt="" draggable="false"><div class="sheet-layer"></div></div></div>
      <div class="sheet-nav">
        <button type="button" class="file-move-btn" data-step="-1" aria-label="Halaman sebelumnya">&lsaquo;</button>
        <label>Halaman <input type="text" inputmode="numeric" class="text-input" aria-label="Nomor halaman"> dari <b>1</b></label>
        <button type="button" class="file-move-btn" data-step="1" aria-label="Halaman berikutnya">&rsaquo;</button>
      </div>
    </div>`;
  const status = $(".helper-text", root), paper = $(".sheet-page", root), image = $("img", paper), layer = $(".sheet-layer", paper);
  const field = $(".sheet-nav input", root), resetButton = $(".page-reset", root), scroll = $(".sheet-scroll", root);
  let entry = null, pictures = new Map();

  const sheet = {
    root, layer, paper, scroll, page: 1, count: 0,
    get file() { return entry?.file; },
    get size() { return paper.getBoundingClientRect(); },
    say(text, wrong = false) {
      status.classList.toggle("err", wrong);
      swap(status, text);
    },
    canReset: on => fadeTo(resetButton, on),
    go
  };

  /** Gambar satu halaman. Yang sudah pernah diminta tidak diminta lagi. */
  function picture(number) {
    if (!pictures.has(number)) {
      const form = new FormData();
      form.append("file", entry.file);
      form.append("first", number);
      form.append("large", "true");
      const asked = request("/api/toolbox/page-images", { method: "POST", body: form }).then(res => res.json()).then(data => data.pages[0]);
      asked.catch(() => pictures.delete(number)); // boleh dicoba lagi
      pictures.set(number, asked);
      if (pictures.size > PICTURES_KEPT) pictures.delete(pictures.keys().next().value);
    }
    return pictures.get(number);
  }

  async function go(number, still = false) {
    if (!sheet.count) return;
    const now = entry, side = Math.sign(number - sheet.page);
    sheet.page = clamp(number, 1, sheet.count);
    field.value = sheet.page;
    $$("[data-step]", root).forEach(b => { b.disabled = b.dataset.step === "-1" ? sheet.page === 1 : sheet.page === sheet.count; });
    paper.classList.add("waiting");
    layer.replaceChildren();
    let shown_ = null;
    try { shown_ = await picture(sheet.page); } catch { /* tanpa gambar, kertasnya tetap kosong */ }
    if (entry !== now || field.value !== String(sheet.page) || (shown_ && shown_.page !== sheet.page)) return; // sudah berpindah lagi
    image.src = shown_?.image || "data:,";
    image.classList.toggle("hidden", !shown_?.image);
    const [width, height] = shown_?.width ? [shown_.width, shown_.height] : now.meta.size || PAPER.a4;
    paper.style.aspectRatio = `${width} / ${height}`;
    Object.assign(sheet, { width, height });
    paper.classList.remove("waiting");
    onPage(sheet.page);
    if (!still && side) { // P22
      scroll.scrollTop = 0;
      enter(paper, { transform: `translateX(${50 * side}px)` });
    }
  }

  $$("[data-step]", root).forEach(b => b.addEventListener("click", () => go(sheet.page + Number(b.dataset.step))));
  field.addEventListener("change", () => {
    const number = Number(field.value);
    if (Number.isInteger(number) && number >= 1 && number <= sheet.count) go(number);
    else { field.value = sheet.page; shake(field); }
  });
  field.addEventListener("keydown", e => { if (e.key === "Enter") field.blur(); });
  resetButton.addEventListener("click", () => { onReset(); paper.focus?.(); });

  t.panel = {
    problem: () => t.check?.(),
    /** Alasannya tampil di kepala panel, karena alat ini tidak punya kolom untuk ditandai. */
    complain(message) {
      sheet.say(message, true);
      shake(root.firstElementChild, 6, "shake");
    },
    async update() {
      const next = t.entries[0] || null;
      if (next) compactZone(t, true);
      if (next === entry && (sheet.count || !next?.meta)) return;
      if (next !== entry) { sheet.count = 0; sheet.page = 1; pictures = new Map(); layer.replaceChildren(); }
      entry = next;
      if (next?.meta?.pages) {
        sheet.count = next.meta.pages;
        $(".sheet-nav b", root).textContent = sheet.count;
        paper.style.aspectRatio = (next.meta.size || PAPER.a4).join(" / ");
        await onFile(true);
        if (entry !== next) return;
        reveal(root, true);
        go(1, true);
      } else if (!next) {
        onFile(false);
        if (isOpen(root)) collapse(root, { keep: true });
        compactZone(t, false);
      }
    }
  };
  return sheet;
}

/**
 * Satu kotak di atas halaman: bisa digeser, ditarik sudutnya, dan digerakkan dengan papan tik.
 * at: [kiri, atas, kanan, bawah]. ratio: lebar dibagi tinggi yang dipertahankan, dalam satuan halaman.
 */
function makeBox(sheet, at, { name, change = () => {}, remove = null, ratio = null }) {
  const el = document.createElement("div");
  el.className = "sheet-box";
  el.tabIndex = 0;
  el.setAttribute("role", "group");
  el.setAttribute("aria-label", `${name}. Panah untuk menggeser, Shift dan panah untuk mengubah ukuran${remove ? ", Delete untuk menghapus" : ""}.`);
  el.innerHTML = ["nw", "ne", "sw", "se"].map(corner => `<i data-corner="${corner}"></i>`).join("")
    + (remove ? `<button type="button" class="sheet-box-remove" tabindex="-1" aria-label="Hapus ${name.toLowerCase()}">&times;</button>` : "");
  const box = { el, at: [...at], ratio, draw, drag };

  function draw() {
    const [left, top, right, bottom] = box.at;
    Object.assign(el.style, { left: `${left * 100}%`, top: `${top * 100}%`, width: `${(right - left) * 100}%`, height: `${(bottom - top) * 100}%` });
  }
  const set = next => { box.at = next; draw(); change(box.at); };
  function move(dx, dy, from = box.at) {
    const [left, top, right, bottom] = from;
    const x = clamp(dx, -left, 1 - right), y = clamp(dy, -top, 1 - bottom);
    set([left + x, top + y, right + x, bottom + y]);
  }
  /** Sudut yang berseberangan diam di tempatnya. */
  function stretch(fixedX, fixedY, x, y) {
    x = clamp(x); y = clamp(y);
    if (box.ratio) {
      const tall = sheet.width / sheet.height / box.ratio; // tinggi untuk satu satuan lebar
      const right = x >= fixedX, down = y >= fixedY;
      const room = Math.min(right ? 1 - fixedX : fixedX, (down ? 1 - fixedY : fixedY) / tall);
      const wide = clamp(Math.max(Math.abs(x - fixedX), Math.abs(y - fixedY) / tall), .02, room);
      x = fixedX + (right ? wide : -wide);
      y = fixedY + (down ? wide : -wide) * tall;
    }
    set([Math.min(fixedX, x), Math.min(fixedY, y), Math.max(fixedX, x), Math.max(fixedY, y)]);
  }
  /** Mengikuti kursor sampai dilepas. corner: sudut yang ditarik, atau kosong untuk menggeser. */
  function drag(e, corner = "", done = () => {}) {
    const size = sheet.size, before = [...box.at], start = { x: e.clientX, y: e.clientY };
    const fixed = [corner.includes("w") ? before[2] : before[0], corner.includes("n") ? before[3] : before[1]];
    let cancelled = false;
    el.classList.add("held");
    sheet.layer.setPointerCapture(e.pointerId);
    const follow = perFrame(now => {
      if (!el.classList.contains("held")) return;
      if (corner) stretch(...fixed, (now.clientX - size.left) / size.width, (now.clientY - size.top) / size.height);
      else move((now.clientX - start.x) / size.width, (now.clientY - start.y) / size.height, before);
    });
    const stop = now => {
      if (now.type === "keydown" && now.key !== "Escape") return;
      cancelled = now.type !== "pointerup";
      if (now.type === "keydown") { now.preventDefault(); now.stopPropagation(); }
      if (cancelled) set(before);
      else if (corner) stretch(...fixed, (now.clientX - size.left) / size.width, (now.clientY - size.top) / size.height);
      el.classList.remove("held");
      sheet.layer.removeEventListener("pointermove", follow);
      ["pointerup", "pointercancel"].forEach(name_ => sheet.layer.removeEventListener(name_, stop));
      removeEventListener("keydown", stop, true);
      done(!cancelled);
    };
    sheet.layer.addEventListener("pointermove", follow);
    ["pointerup", "pointercancel"].forEach(name_ => sheet.layer.addEventListener(name_, stop));
    addEventListener("keydown", stop, true);
  }

  el.addEventListener("pointerdown", e => {
    if (e.button !== 0 || e.target.closest("button")) return;
    e.stopPropagation();
    e.preventDefault();
    el.focus({ preventScroll: true });
    drag(e, e.target.dataset.corner);
  });
  $(".sheet-box-remove", el)?.addEventListener("click", () => remove(box));
  el.addEventListener("keydown", e => {
    const [x, y] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key] || [];
    if (x !== undefined && !e.altKey) {
      const step = e.ctrlKey ? NUDGE_FAR : NUDGE;
      if (e.shiftKey) stretch(box.at[0], box.at[1], Math.max(box.at[0] + .01, box.at[2] + x * step), Math.max(box.at[1] + .005, box.at[3] + y * step));
      else move(x * step, y * step);
    } else if (remove && (e.key === "Delete" || e.key === "Backspace")) remove(box);
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
  draw();
  sheet.layer.append(el);
  return box;
}

// --- Sensor (U3) ---
{
  const t = TOOLS.redact, words = byId("redact-text"), find = byId("btn-find-redact"), add = byId("btn-add-redact");
  const HINT = "Tarik kotak di atas bagian yang ingin dihapus, atau cari teksnya di bawah.";
  let marks = new Map(); // nomor halaman -> daftar letak

  const total = () => [...marks.values()].reduce((sum, list) => sum + list.length, 0);
  function tell() {
    const n = total(), pages = [...marks.values()].filter(list => list.length).length;
    sheet.canReset(n > 0);
    sheet.say(n ? `${n} bagian di ${pages} halaman akan dihapus permanen.` : HINT);
  }
  const onThisPage = () => { if (!marks.has(sheet.page)) marks.set(sheet.page, []); return marks.get(sheet.page); };
  function show_(at, list = onThisPage()) {
    return makeBox(sheet, at, {
      name: "Bagian yang disensor",
      change: now => at.splice(0, 4, ...now),
      remove(box) {
        list.splice(list.indexOf(at), 1);
        const next = box.el.nextElementSibling || box.el.previousElementSibling;
        leave(box.el, { transform: "scale(.9)" }).then(() => box.el.remove());
        (next || add).focus({ preventScroll: true });
        tell();
      }
    });
  }
  const sheet = makeSheet(t, {
    reset: "Hapus semua tanda",
    onReset() { marks = new Map(); $$(".sheet-box", sheet.layer).forEach(el => el.remove()); tell(); },
    onFile(there) { marks = new Map(); add.disabled = find.disabled = !there; if (there) tell(); },
    onPage() { onThisPage().forEach(at => show_(at)); }
  });

  sheet.layer.addEventListener("pointerdown", e => { // menarik kotak baru
    if (e.button !== 0 || e.target !== sheet.layer) return;
    const size = sheet.size, x = clamp((e.clientX - size.left) / size.width), y = clamp((e.clientY - size.top) / size.height);
    const list = onThisPage(), at = [x, y, x, y], box = show_(at, list);
    list.push(at);
    e.preventDefault();
    box.drag(e, "se", kept => {
      const [left, top, right, bottom] = box.at;
      if (!kept || (right - left) * size.width < SMALLEST || (bottom - top) * size.height < SMALLEST) {
        list.splice(list.indexOf(at), 1);
        box.el.remove();
      } else box.el.focus({ preventScroll: true });
      tell();
    });
  });
  add.addEventListener("click", () => { // jalan untuk papan tik
    const at = [.35, .45, .65, .5];
    onThisPage().push(at);
    const box = show_(at);
    enter(box.el, { transform: "scale(.8)" }, { ease: "pop" });
    box.el.scrollIntoView({ block: "nearest" });
    box.el.focus({ preventScroll: true });
    tell();
  });

  async function findWords() {
    const text = words.value.trim(), file = sheet.file;
    if (!file) return;
    if (!text) return complain("redact-text", "Tulis dulu teks yang ingin disensor.");
    const form = new FormData();
    form.append("file", file);
    form.append("text", text);
    find.disabled = true;
    try {
      const { pages, count } = await (await request("/api/toolbox/find-text", { method: "POST", body: form })).json();
      if (file !== sheet.file) return;
      if (!count) return complain("redact-text", "Teks itu tidak ditemukan. Kalau PDF ini hasil pindai, tandai dengan kotak.");
      let fresh = 0;
      for (const [number, boxes] of Object.entries(pages)) {
        const list = marks.get(Number(number)) || [];
        const known = new Set(list.map(String));
        const added = boxes.filter(at => !known.has(String(at)));
        marks.set(Number(number), [...list, ...added]);
        fresh += added.length;
      }
      tell();
      const first = Number(Object.keys(pages).sort((a, b) => a - b).find(n => Number(n) >= sheet.page) || Object.keys(pages)[0]);
      sheet.go(first);
      showToast(fresh ? `${fresh} tempat ditandai. Periksa dulu sebelum disensor.` : "Semua tempatnya sudah ditandai.", "info", `“${text}”`);
    } catch (error) {
      complain("redact-text", error.message);
    } finally {
      find.disabled = !sheet.file;
    }
  }
  find.addEventListener("click", findWords);
  words.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); findWords(); } });

  t.extra = () => ({ areas: JSON.stringify(Object.fromEntries([...marks].filter(([, list]) => list.length))) });
  t.check = () => (total() ? undefined : "Belum ada yang ditandai. Tarik kotak di atas bagian yang ingin dihapus.");
}

// --- Kata sandi: tombol mata menampilkan isinya ---
$$("[data-reveal]").forEach(button => button.addEventListener("click", () => {
  const on = button.getAttribute("aria-pressed") !== "true";
  button.setAttribute("aria-pressed", String(on));
  button.dataset.reveal.split(" ").forEach(id => { byId(id).type = on ? "text" : "password"; });
}));
