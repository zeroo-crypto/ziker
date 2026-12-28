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
      <div class="sheet-scroll scroller"><div class="sheet-leaf"><img alt="" draggable="false"><div class="sheet-layer"></div></div></div>
      <div class="sheet-nav">
        <button type="button" class="file-move-btn" data-step="-1" aria-label="Halaman sebelumnya">&lsaquo;</button>
        <label>Halaman <input type="text" inputmode="numeric" class="text-input" aria-label="Nomor halaman"> dari <b>1</b></label>
        <button type="button" class="file-move-btn" data-step="1" aria-label="Halaman berikutnya">&rsaquo;</button>
      </div>
    </div>`;
  const status = $(".helper-text", root), paper = $(".sheet-leaf", root), image = $("img", paper), layer = $(".sheet-layer", paper);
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

// --- Potong tepi (U4) ---
{
  const t = TOOLS.crop, START = [.08, .08, .92, .92], MM = 25.4 / 72;
  let box = null, at = [...START];

  function tell() {
    const [left, top, right, bottom] = at;
    const size = [(right - left) * sheet.width, (bottom - top) * sheet.height].map(n => Math.round(n * MM));
    sheet.canReset(String(at) !== String(START));
    sheet.say(`Yang terang yang tersisa: ${size.join(" × ")} mm.`);
  }
  const sheet = makeSheet(t, {
    reset: "Kembalikan",
    onReset() { at = [...START]; box.at = [...at]; box.draw(); tell(); },
    onFile() { at = [...START]; },
    onPage() {
      box = makeBox(sheet, at, { name: "Bagian yang tersisa", change(now) { at = now; tell(); } });
      box.el.classList.add("keep");
      tell();
    }
  });
  sheet.layer.addEventListener("pointerdown", e => { // menarik ukuran baru dari luar kotak
    if (e.button !== 0 || e.target !== sheet.layer || !box) return;
    const size = sheet.size, before = [...at];
    e.preventDefault();
    box.at = [clamp((e.clientX - size.left) / size.width), clamp((e.clientY - size.top) / size.height)].flatMap((n, i, all) => (i ? [...all, ...all] : []));
    box.drag(e, "se", kept => {
      const [left, top, right, bottom] = box.at;
      if (!kept || (right - left) * size.width < 24 || (bottom - top) * size.height < 24) { box.at = at = before; box.draw(); }
      tell();
      box.el.focus({ preventScroll: true });
    });
  });
  t.extra = () => ({ box: JSON.stringify(at), pages: byId("crop-pages").value === "all" ? "all" : sheet.page });
}

// --- Tanda tangan (U4) ---
{
  const t = TOOLS.sign, pad = byId("sign-pad"), brush = pad.getContext("2d"), picker = byId("sign-image"), clean = byId("sign-clean");
  const PAD = { width: 440, height: 130, scale: 3 }, WIDE = 1000; // ukuran papan gambar, dan lebar terbesar gambar yang dikirim
  const START = [.56, .78, .9, .88];
  let strokes = [], photo = null; // salah satu: goresan, atau gambar yang dipilih
  let signature = null; // { file, url, ratio }
  let box = null, at = null, turn = 0;
  Object.assign(pad, { width: PAD.width * PAD.scale, height: PAD.height * PAD.scale });

  // Goresan: titik yang rapat dihubungkan lewat titik tengahnya. Goresan yang cepat lebih tipis, seperti pena.
  function paint() {
    brush.setTransform(PAD.scale, 0, 0, PAD.scale, 0, 0);
    brush.clearRect(0, 0, PAD.width, PAD.height);
    Object.assign(brush, { lineCap: "round", lineJoin: "round", strokeStyle: byId("sign-ink").value, fillStyle: byId("sign-ink").value });
    for (const points of strokes) {
      if (points.length < 3) {
        brush.beginPath();
        brush.arc(points[0].x, points[0].y, 1.6, 0, 7);
        brush.fill();
        continue;
      }
      let wide = 2.6;
      for (let i = 1; i < points.length - 1; i++) {
        const [a, b, c] = points.slice(i - 1, i + 2);
        const speed = Math.hypot(b.x - a.x, b.y - a.y) / Math.max(1, b.when - a.when);
        wide += (clamp(3.4 - speed * 1.5, 1.4, 3.4) - wide) * .3;
        brush.lineWidth = wide;
        brush.beginPath();
        brush.moveTo((a.x + b.x) / 2, (a.y + b.y) / 2);
        brush.quadraticCurveTo(b.x, b.y, (b.x + c.x) / 2, (b.y + c.y) / 2);
        brush.stroke();
      }
    }
  }

  /** Latar yang terang menjadi tembus pandang, supaya kertas fotonya tidak ikut. */
  function dropPaper(pixels) {
    const { data } = pixels;
    let paper = 0, clear = 0, seen = 0;
    for (let i = 0; i < data.length; i += 4 * 97, seen++) {
      if (data[i + 3] < 128) clear++;
      else paper = Math.max(paper, (data[i] + data[i + 1] + data[i + 2]) / 3);
    }
    if (clear > seen * .02 || paper < 128) return; // latarnya sudah tembus pandang, atau memang tidak ada kertasnya
    const light = paper * .82, dark = paper * .55;
    for (let i = 0; i < data.length; i += 4) {
      const now = (data[i] + data[i + 1] + data[i + 2]) / 3;
      data[i + 3] = Math.round(data[i + 3] * clamp((light - now) / (light - dark)));
    }
  }
  /** Gambar yang tepinya sudah dibuang. null: kosong. */
  function trimmed(source) {
    const { width, height } = source, { data } = source.getContext("2d").getImageData(0, 0, width, height);
    let [left, top, right, bottom] = [width, height, -1, -1];
    for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) if (data[(y * width + x) * 4 + 3] > 12) {
      left = Math.min(left, x); right = Math.max(right, x); top = Math.min(top, y); bottom = Math.max(bottom, y);
    }
    if (right < left) return null;
    const cut = document.createElement("canvas");
    Object.assign(cut, { width: right - left + 1, height: bottom - top + 1 });
    cut.getContext("2d").drawImage(source, -left, -top);
    return cut;
  }

  /** Menyiapkan gambar yang dikirim, lalu menampilkannya di halaman. */
  async function prepare() {
    const mine = ++turn;
    let source = pad;
    if (photo) {
      const scale = Math.min(1, WIDE / photo.naturalWidth);
      source = document.createElement("canvas");
      Object.assign(source, { width: Math.max(1, Math.round(photo.naturalWidth * scale)), height: Math.max(1, Math.round(photo.naturalHeight * scale)) });
      const tools = source.getContext("2d");
      tools.drawImage(photo, 0, 0, source.width, source.height);
      if (clean.checked) {
        const pixels = tools.getImageData(0, 0, source.width, source.height);
        dropPaper(pixels);
        tools.putImageData(pixels, 0, 0);
      }
    }
    const cut = (strokes.length || photo) && trimmed(source);
    const blob = cut && await new Promise(done => cut.toBlob(done, "image/png"));
    if (mine !== turn) return; // sudah digambar lagi
    if (signature) URL.revokeObjectURL(signature.url);
    signature = blob ? { file: new File([blob], "tanda-tangan.png", { type: "image/png" }), url: URL.createObjectURL(blob), ratio: cut.width / cut.height } : null;
    fadeTo(byId("btn-clear-sign-pad"), Boolean(signature || photo));
    place(true);
    if (photo && !signature) complain("sign-pad", "Tidak ada goresan di gambar itu. Pilih gambar lain.");
  }

  function tell() {
    if (!signature) sheet.say("Gambar tanda tangannya di bawah, atau pilih gambarnya.");
    else sheet.say(byId("sign-pages").value === "all" ? `Dibubuhkan di semua halaman (${sheet.count}).` : `Dibubuhkan di halaman ${sheet.page}. Geser ke tempatnya.`);
  }
  /** Letaknya tetap saat gambarnya diganti, dan tingginya mengikuti bentuk gambar yang baru. */
  function place(fresh = false) {
    if (!sheet.count) return;
    const old = box;
    if (old) { old.el.remove(); box = null; }
    if (signature && sheet.width) {
      const [left, top, right] = at || START, wide = right - left;
      const tall = wide * sheet.width / sheet.height / signature.ratio;
      const fit = Math.min(1, .9 / tall), y = clamp(top, 0, 1 - tall * fit);
      box = makeBox(sheet, [left, y, left + wide * fit, y + tall * fit], { name: "Tanda tangan", ratio: signature.ratio, change(now) { at = now; } });
      at = box.at;
      box.el.classList.add("picture");
      box.el.style.backgroundImage = `url(${signature.url})`;
      if (fresh && !old) enter(box.el, { transform: "scale(.8)" }, { ease: "pop" });
    }
    tell();
  }
  const sheet = makeSheet(t, {
    reset: "Kembalikan letaknya",
    onReset() { at = null; place(); sheet.canReset(false); },
    onFile() { at = null; box = null; },
    onPage() { box = null; place(); }
  });
  sheet.layer.addEventListener("pointerup", () => sheet.canReset(Boolean(at && box)));

  // Menggambar di papan
  let stroke = null;
  const point = e => {
    const area = pad.getBoundingClientRect();
    return { x: (e.clientX - area.left) / area.width * PAD.width, y: (e.clientY - area.top) / area.height * PAD.height, when: e.timeStamp };
  };
  pad.addEventListener("pointerdown", e => {
    if (e.button !== 0) return;
    if (photo) { photo = null; strokes = []; showPhoto(); }
    pad.setPointerCapture(e.pointerId);
    strokes.push(stroke = [point(e)]);
    forgive("sign-pad");
    paint();
  });
  pad.addEventListener("pointermove", e => {
    if (!stroke) return;
    stroke.push(...(e.getCoalescedEvents?.() || [e]).map(point));
    paint();
  });
  ["pointerup", "pointercancel"].forEach(name => pad.addEventListener(name, () => { if (stroke) { stroke = null; prepare(); } }));

  function showPhoto() {
    byId("sign-photo").src = photo ? photo.src : "data:,";
    show(byId("sign-photo"), Boolean(photo));
    reveal(byId("sign-clean-box"), Boolean(photo));
  }
  byId("btn-sign-image").addEventListener("click", () => picker.click());
  picker.addEventListener("change", () => {
    const file = picker.files[0];
    picker.value = "";
    if (!file) return;
    const image = new Image();
    image.onload = () => {
      if (photo) URL.revokeObjectURL(photo.src);
      photo = image;
      strokes = [];
      paint();
      forgive("sign-pad");
      showPhoto();
      prepare();
    };
    image.onerror = () => { URL.revokeObjectURL(image.src); complain("sign-pad", "Gambar itu tidak bisa dibaca. Pakai PNG atau JPG."); };
    image.src = URL.createObjectURL(file);
  });
  byId("btn-clear-sign-pad").addEventListener("click", () => { strokes = []; photo = null; paint(); showPhoto(); prepare(); });
  byId("sign-ink").addEventListener("change", () => { paint(); if (strokes.length) prepare(); });
  clean.addEventListener("change", prepare);
  byId("sign-pages").addEventListener("change", tell);

  t.differs = () => (signature ? null : ["sign-pad", "Gambar dulu tanda tangannya, atau pilih gambarnya."]);
  t.extra = () => ({ image: signature.file, box: JSON.stringify(at), pages: byId("sign-pages").value === "all" ? "all" : sheet.page });
}

// --- Isi formulir (U4) ---
{
  const t = TOOLS.form;
  let fields = [], answers = new Map(); // nomor kolom -> isi. Hanya yang diubah yang dikirim.
  const valueOf = field => (answers.has(field.id) ? answers.get(field.id) : field.value);

  function tell() {
    const groups = new Map(); // satu kelompok pilihan bulat dihitung satu kolom
    for (const field of fields) {
      const key = field.kind === "radio" ? `radio ${field.name}` : field.id;
      groups.set(key, groups.get(key) || Boolean(valueOf(field)));
    }
    const done = [...groups.values()].filter(Boolean).length;
    sheet.canReset(answers.size > 0);
    sheet.say(`${done} dari ${groups.size} kolom terisi.`);
  }
  function answer(field, value) {
    if (field.kind === "radio" && value) for (const other of fields) if (other.kind === "radio" && other.name === field.name && other !== field) answers.set(other.id, false);
    answers.set(field.id, value);
    tell();
  }
  function control(field) {
    const el = document.createElement(field.kind === "choice" ? "select" : field.multiline ? "textarea" : "input");
    const [left, top, right, bottom] = field.box;
    el.className = `form-field ${field.kind}`;
    el.setAttribute("aria-label", field.label);
    el.title = field.label;
    Object.assign(el.style, { left: `${left * 100}%`, top: `${top * 100}%`, width: `${(right - left) * 100}%`, height: `${(bottom - top) * 100}%` });
    el.style.setProperty("--h", (bottom - top) * 100);
    if (field.kind === "choice") {
      const choices = field.choices.some(([value]) => value === field.value) ? field.choices : [[field.value, field.value], ...field.choices];
      el.append(...choices.map(([value, text]) => new Option(text, value)));
    } else if (field.kind !== "text") {
      Object.assign(el, { type: field.kind === "check" ? "checkbox" : "radio", name: `form ${field.name}`, checked: valueOf(field) });
      el.addEventListener("change", () => answer(field, el.checked));
      return el;
    } else if (field.limit) el.maxLength = field.limit;
    el.value = valueOf(field);
    el.addEventListener("input", () => answer(field, el.value));
    return el;
  }
  const sheet = makeSheet(t, {
    reset: "Kembalikan isian",
    onReset() { answers = new Map(); draw(); tell(); },
    async onFile(there) {
      fields = [];
      answers = new Map();
      if (!there) return;
      const entry = t.entries[0], form = new FormData();
      form.append("file", entry.file);
      let problem = "PDF ini tidak punya kolom isian. Untuk menulis di atasnya, minta versi formulirnya.";
      try {
        const found = (await (await request("/api/toolbox/form-fields", { method: "POST", body: form })).json()).fields;
        if (t.entries[0] !== entry) return;
        if (found.length) { fields = found; return; }
      } catch (error) { problem = error.message; }
      if (t.entries[0] !== entry) return;
      removeEntry(t, entry, false);
      reject(t, `“${entry.file.name}” tidak bisa dipakai. ${problem}`);
    },
    onPage() { draw(); tell(); }
  });
  function draw() {
    sheet.layer.replaceChildren(...fields.filter(field => field.page === sheet.page).map(control));
  }
  t.extra = () => ({ values: JSON.stringify(Object.fromEntries(answers)), flatten: byId("form-after").value === "lock" });
  t.check = () => (answers.size || byId("form-after").value === "lock" ? undefined : "Belum ada yang diisi. Ketuk kolomnya di atas halaman.");
}

// --- Kata sandi: tombol mata menampilkan isinya ---
$$("[data-reveal]").forEach(button => button.addEventListener("click", () => {
  const on = button.getAttribute("aria-pressed") !== "true";
  button.setAttribute("aria-pressed", String(on));
  button.dataset.reveal.split(" ").forEach(id => { byId(id).type = on ? "text" : "password"; });
}));
