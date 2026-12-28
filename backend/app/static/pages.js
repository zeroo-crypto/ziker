// ZIKer: gambar kecil setiap halaman untuk Hapus, Ekstrak, dan Susun Ulang (P16 sampai P20).
// Kolom nomor tetap menjadi sumbernya: gambar menulis ke kolom, dan kolom yang diketik mengubah gambar.
// Gambarnya diminta sedikit demi sedikit saat terlihat, jadi dokumen 1.000 halaman tetap ringan.

const PICTURES_AT_ONCE = 24; // sama dengan PAGES_AT_ONCE di mesin PDF
const THUMB = { width: 84, height: 112 };
const DRAG_FROM = 4; // jarak kursor sebelum halaman ikut terangkat
const EDGE = 40; // di dekat tepi atas dan bawah, daftar ikut bergulir

const PAGE_PANELS = {
  "delete-pages": { hint: "Ketuk yang ingin dihapus.", chosen: "akan dihapus" },
  "extract-pages": { hint: "Ketuk yang ingin diambil.", chosen: "akan diambil" },
  reorder: { hint: "Geser halamannya, atau tekan Spasi lalu tombol panah." }
};

/** Area pilih berkas mengecil selama ada berkas, supaya gambar, kolom, dan tombolnya terlihat sekaligus. */
function compactZone(t, on) {
  if (t.zone.classList.contains("compact") === on) return;
  const parts = () => [...$$(":scope > :is(.drop-icon,p,.drop-subhint)", t.zone), $(".form-card", t.zone.parentElement), $(".action-bar", t.zone.parentElement)];
  flip(parts, () => t.zone.classList.toggle("compact", on), { grow: el => el.matches(".drop-icon") });
}

function makePagePanel(t, { hint, chosen }) {
  const root = byId(`pages-${t.key}`), grid = $(".page-grid", root), reset = $(".page-reset", root);
  const field = byId(t.need[0]), status = byId(`${t.key}-helper`), sorting = !chosen;
  const slot = document.createElement("i");
  slot.className = "page-slot hidden";
  let entry = null, count = 0;
  let cells = []; // gambar halaman menurut urutan di layar
  let picked = new Set(), anchor = null;
  let waiting = new AbortController(), loading = false;
  const asked = new Set(), seen = new Set(); // potongan yang sudah diminta, halaman yang sedang terlihat

  // --- Isi kolom nomor ---
  const numberOf = cell => Number(cell.dataset.page);
  const typed = () => field.value.split(",").map(part => part.trim()).filter(Boolean).map(Number);
  const valid = () => [...new Set(typed().filter(n => Number.isInteger(n) && n >= 1 && n <= count))];
  function write(numbers) {
    field.value = numbers.join(", ");
    forgive(field.id);
  }

  function say(text, wrong = false) {
    status.classList.toggle("err", wrong);
    swap(status, text);
  }
  function tell() {
    const n = sorting ? valid().length : picked.size;
    fadeTo(reset, Boolean(field.value.trim()));
    if (sorting) say(n && n < count ? `Urutannya belum lengkap: ${count - n} dari ${count} halaman belum ditulis.` : hint);
    else if (everything(n)) say(KEEP_ONE, true);
    else say(n ? `${n} dari ${count} halaman ${chosen}.` : `${PAGE_COUNT(count)} ${hint}`);
  }
  const KEEP_ONE = "Sisakan paling sedikit satu halaman.";
  const everything = n => t.key === "delete-pages" && count > 0 && n >= count;

  // --- Gambar ---
  const watcher = new IntersectionObserver(list => {
    for (const { target, isIntersecting } of list) {
      if (!isIntersecting) { seen.delete(target); continue; }
      seen.add(target);
      if (!target.firstElementChild) fill(target);
    }
    load();
  }, { root: grid, rootMargin: "160px 0px" });

  function makeCell(number) {
    const cell = document.createElement("button");
    cell.type = "button";
    cell.className = "page-thumb";
    cell.dataset.page = number;
    cell.tabIndex = -1;
    if (!sorting) cell.setAttribute("role", "option");
    return cell;
  }
  /** Isinya baru dibuat saat halamannya hampir terlihat. */
  function fill(cell) {
    cell.innerHTML = `<span class="sheet"><span class="paper"></span>${sorting ? "" : `<span class="page-mark">${mark(t.key === "delete-pages" ? CROSS : CHECK)}</span>`}</span><span class="page-no">${cell.dataset.page}</span>`;
    shape(cell, ...(entry.meta.size || PAPER.a4));
  }
  function shape(cell, width, height) {
    const scale = Math.min(THUMB.width / width, THUMB.height / height);
    cell.style.setProperty("--w", `${Math.max(8, width * scale)}px`);
    cell.style.setProperty("--h", `${Math.max(8, height * scale)}px`);
  }

  /** Satu permintaan setiap kali, dan selalu untuk halaman yang sedang terlihat. */
  async function load() {
    if (loading) return;
    loading = true;
    const { signal } = waiting, file = entry?.file;
    try {
      while (!signal.aborted) {
        const next = [...seen].map(cell => Math.floor((numberOf(cell) - 1) / PICTURES_AT_ONCE)).find(part => !asked.has(part));
        if (next === undefined || !file) break;
        asked.add(next);
        const form = new FormData();
        form.append("file", file);
        form.append("first", next * PICTURES_AT_ONCE + 1);
        form.append("last", (next + 1) * PICTURES_AT_ONCE);
        const { pages } = await (await request("/api/toolbox/page-images", { method: "POST", body: form, signal })).json();
        if (!signal.aborted) draw(pages);
      }
    } catch { /* tanpa gambar, nomor halamannya tetap bisa dipakai */ }
    if (signal === waiting.signal) loading = false;
  }
  function draw(pages) { // P16
    const byNumber = new Map(cells.map(cell => [numberOf(cell), cell]));
    let turn = 0;
    for (const { page, width, height, image } of pages) {
      const cell = byNumber.get(page);
      if (!cell || !image) continue;
      if (!cell.firstElementChild) fill(cell);
      shape(cell, width, height);
      const picture = new Image();
      Object.assign(picture, { src: image, alt: "", draggable: false });
      $(".paper", cell).replaceChildren(picture);
      if (seen.has(cell)) enter(picture, {}, { delay: Math.min(turn++, 11) * ms("gap-list") });
    }
  }

  // --- Memilih halaman (P17, P18) ---
  function paint() {
    for (const cell of cells) {
      const on = picked.has(numberOf(cell));
      cell.setAttribute("aria-selected", String(on));
      cell.setAttribute("aria-label", `Halaman ${cell.dataset.page}`);
    }
  }
  function choose(cell, range) {
    const number = numberOf(cell), on = range && anchor ? picked.has(anchor) : !picked.has(number);
    const [from, to] = range && anchor ? [Math.min(anchor, number), Math.max(anchor, number)] : [number, number];
    const next = new Set(picked);
    for (let n = from; n <= to; n++) if (on) next.add(n); else next.delete(n);
    if (everything(next.size)) {
      shake(cell);
      return say(KEEP_ONE, true);
    }
    anchor = number;
    // Urutan yang sengaja diketik, misalnya 5, 1, dipertahankan. Yang baru menyusul di belakangnya.
    const before = valid(), rising = before.every((n, i) => !i || n > before[i - 1]);
    const numbers = [...before.filter(n => next.has(n)), ...[...next].filter(n => !before.includes(n))];
    picked = next;
    write(rising ? numbers.sort((a, b) => a - b) : numbers);
    paint();
    tell();
  }

  // --- Menyusun halaman (P19) ---
  const columns = () => getComputedStyle(grid).gridTemplateColumns.split(" ").length;
  const numbers = () => cells.map(numberOf);
  function label() {
    cells.forEach((cell, i) => cell.setAttribute("aria-label", `Halaman ${cell.dataset.page}, urutan ke-${i + 1}`));
  }
  /** Halaman yang terlihat, ditambah satu baris di atas dan di bawahnya. Yang lain tidak perlu digerakkan. */
  function nearby() {
    const height = cells[0].offsetHeight + parseFloat(getComputedStyle(grid).rowGap), across = columns();
    const first = Math.max(0, Math.floor(grid.scrollTop / height) - 1) * across;
    return cells.slice(first, first + (Math.ceil(grid.clientHeight / height) + 3) * across);
  }
  /** Melepas elemen dari DOM juga melepas fokusnya, jadi fokusnya dikembalikan. */
  let settling = false;
  function keepFocus(change) {
    const focused = grid.contains(document.activeElement) && document.activeElement;
    settling = true;
    change();
    if (focused) focused.focus({ preventScroll: true });
    settling = false;
  }
  function rearrange(next, moving = null) {
    const near = nearby().filter(cell => cell !== moving);
    keepFocus(() => flip(() => near, () => {
      cells = next;
      grid.append(...cells);
    }));
    label();
  }
  function moveTo(cell, to) {
    const from = cells.indexOf(cell);
    to = Math.max(0, Math.min(cells.length - 1, to));
    if (from === to) return;
    const near = nearby().filter(other => other !== cell);
    keepFocus(() => flip(() => near, () => {
      cells.splice(from, 1);
      cells.splice(to, 0, cell);
      grid.insertBefore(cell, cells[to + 1] || null);
    }));
    glide(slot, cell, { still: !isOpen(slot) });
    write(numbers());
    label();
  }
  // Dengan kursor
  let drag = null;
  function startDrag(e, cell) {
    const box = grid.getBoundingClientRect();
    drag = { cell, box, before: numbers(), id: e.pointerId, across: columns(), down: cells[0].offsetHeight + parseFloat(getComputedStyle(grid).rowGap) };
    drag.wide = drag.across > 1 && cells[1] ? cells[1].offsetLeft - cells[0].offsetLeft : cells[0].offsetWidth;
    // Dihitung dari tempatnya di layar, supaya tidak melompat bila halamannya masih bergerak saat ditangkap.
    const now = cell.getBoundingClientRect();
    Object.assign(drag, { x: e.clientX - now.left - (now.width - cell.offsetWidth) / 2, y: e.clientY - now.top - (now.height - cell.offsetHeight) / 2, at: e });
    grid.setPointerCapture(e.pointerId);
    lift(cell);
    follow();
  }
  let press = null;
  function lift(cell) {
    cell.classList.add("lifted");
    grid.classList.add("sorting");
    glide(slot, cell, { still: true });
  }
  function put(cell) {
    grid.classList.remove("sorting");
    slot.classList.add("hidden");
    enter(cell, { opacity: 1 }).then(done => { if (done) cell.classList.remove("lifted"); });
    tell();
  }
  function place() {
    const { cell, box, x, y, at } = drag;
    const left = at.clientX - box.left - x, top = at.clientY - box.top + grid.scrollTop - y;
    const column = Math.max(0, Math.min(drag.across - 1, Math.floor((left + cell.offsetWidth / 2 - cells[0].offsetLeft) / drag.wide)));
    const row = Math.max(0, Math.floor((top + cell.offsetHeight / 2 - cells[0].offsetTop) / drag.down));
    moveTo(cell, row * drag.across + column);
    hold(cell, `translate(${left - cell.offsetLeft}px, ${top - cell.offsetTop}px)${reduced() ? "" : " scale(1.04)"}`);
  }
  /** Setiap bingkai selama digeser: mengikuti kursor, dan menggulir bila kursornya di dekat tepi. */
  function follow() {
    if (!drag) return;
    const { box, at } = drag;
    const over = at.clientY < box.top + EDGE ? at.clientY - box.top - EDGE : at.clientY > box.bottom - EDGE ? at.clientY - box.bottom + EDGE : 0;
    if (over) grid.scrollTop += Math.max(-16, Math.min(16, over / 4));
    place();
    requestAnimationFrame(follow);
  }
  function endDrag(keep) {
    press = null;
    if (!drag) return;
    const { cell, before } = drag;
    drag = null;
    if (!keep) restore(before, cell);
    put(cell);
  }
  /** Kembali ke urutan sebelum digeser. Bila itu urutan aslinya, kolomnya dikosongkan lagi. */
  function restore(before, moving) {
    const byNumber = new Map(cells.map(cell => [numberOf(cell), cell]));
    rearrange(before.map(n => byNumber.get(n)), moving);
    write(before.every((n, i) => n === i + 1) ? [] : before);
  }

  if (sorting) {
    grid.addEventListener("pointerdown", e => {
      const cell = e.target.closest(".page-thumb");
      if (cell && e.button === 0 && !carried) press = { cell, x: e.clientX, y: e.clientY };
    });
    grid.addEventListener("pointermove", e => {
      if (drag) drag.at = e;
      else if (press && e.buttons && Math.hypot(e.clientX - press.x, e.clientY - press.y) > DRAG_FROM) { releaseAll(); startDrag(e, press.cell); }
    });
    grid.addEventListener("pointerup", () => endDrag(true));
    grid.addEventListener("pointercancel", () => endDrag(false));
    addEventListener("pointerup", () => { press = null; });
  }

  // Dengan papan tik: Spasi mengangkat, panah memindahkan, Spasi meletakkan, Esc membatalkan.
  let carried = null;
  function carry(cell) {
    carried = { cell, before: numbers() };
    cell.setAttribute("aria-pressed", "true");
    lift(cell);
    hold(cell, reduced() ? "none" : "scale(1.04)");
    say(`Halaman ${cell.dataset.page} terangkat. Pindahkan dengan panah, letakkan dengan Spasi.`);
  }
  function drop(keep) {
    if (!carried) return;
    const { cell, before } = carried;
    carried = null;
    cell.removeAttribute("aria-pressed");
    if (!keep) restore(before, cell);
    put(cell);
    cell.scrollIntoView({ block: "nearest" });
    if (keep) say(`Halaman ${cell.dataset.page} sekarang di urutan ke-${cells.indexOf(cell) + 1}.`);
  }

  // --- Papan tik ---
  function focusOn(cell) {
    cells.forEach(other => { if (other.tabIndex === 0) other.tabIndex = -1; });
    cell.tabIndex = 0;
    cell.focus({ preventScroll: true });
    cell.scrollIntoView({ block: "nearest" });
  }
  grid.addEventListener("focusin", e => {
    const cell = e.target.closest(".page-thumb");
    if (cell && cell.tabIndex !== 0) focusOn(cell);
  });
  grid.addEventListener("focusout", e => { if (!settling && carried && e.target === carried.cell) drop(true); });
  grid.addEventListener("click", e => {
    const cell = e.target.closest(".page-thumb");
    if (!cell) return;
    if (!sorting) choose(cell, e.shiftKey);
    else if (!e.detail) (carried ? drop(true) : carry(cell));
  });
  grid.addEventListener("keydown", e => {
    const cell = e.target.closest(".page-thumb"), at = cells.indexOf(cell), across = columns();
    if (!cell || e.ctrlKey || e.altKey) return;
    if (e.key === "Escape" && (drag || carried)) {
      if (drag) endDrag(false); else drop(false);
    } else {
      const to = { ArrowLeft: at - 1, ArrowRight: at + 1, ArrowUp: at - across, ArrowDown: at + across, Home: 0, End: cells.length - 1 }[e.key];
      if (to === undefined) return;
      const next = Math.max(0, Math.min(cells.length - 1, to));
      if (!carried) {
        if (to === next || e.key.length > 7) focusOn(cells[to === next ? to : at]);
      } else if (to === next) {
        moveTo(cell, next);
        hold(cell, reduced() ? "none" : "scale(1.04)");
        cell.scrollIntoView({ block: "nearest" });
        say(`Halaman ${cell.dataset.page} di urutan ke-${next + 1} dari ${count}.`);
      }
    }
    e.preventDefault();
    e.stopPropagation();
  });

  // --- Kolom nomor dan tombol di kepala panel ---
  function follows() {
    if (!count) return;
    const listed = valid();
    if (sorting) {
      const left = new Set(listed), byNumber = new Map(cells.map(cell => [numberOf(cell), cell]));
      const next = [...listed, ...Array.from({ length: count }, (_, i) => i + 1).filter(n => !left.has(n))].map(n => byNumber.get(n));
      if (next.some((cell, i) => cell !== cells[i])) rearrange(next);
    } else {
      picked = new Set(listed);
      paint();
    }
    tell();
  }
  field.addEventListener("input", follows);
  reset.addEventListener("click", () => {
    write([]);
    anchor = null;
    follows();
    (cells.find(cell => cell.tabIndex === 0) || field).focus({ preventScroll: true });
  });

  // --- Berkas dipilih, diganti, atau dihapus ---
  function forget() {
    waiting.abort();
    waiting = new AbortController();
    loading = false;
    watcher.disconnect();
    [asked, seen, picked].forEach(set => set.clear());
    Object.assign(grid, { scrollTop: 0 });
    drag = carried = press = anchor = null;
    count = 0;
  }

  t.panel = {
    /** Alasan prosesnya tidak bisa dimulai, atau undefined. */
    problem: () => (everything(valid().length) ? "Tidak bisa menghapus semua halaman. Sisakan paling sedikit satu." : undefined),
    async update() {
      const now = t.entries[0] || null;
      if (now) compactZone(t, true);
      if (now === entry && (count || !now?.meta)) return;
      if (now !== entry) forget();
      entry = now;
      if (now?.meta?.pages) {
        count = now.meta.pages;
        cells = Array.from({ length: count }, (_, i) => makeCell(i + 1));
        cells[0].tabIndex = 0;
        grid.replaceChildren(slot, ...cells);
        if (sorting) label();
        follows();
        tell();
        reveal(root, true);
        cells.forEach(cell => watcher.observe(cell));
      } else if (isOpen(root)) {
        const done = await collapse(root, { keep: true });
        if (done && !entry) { cells = []; grid.replaceChildren(slot); }
      }
      if (!t.entries.length) compactZone(t, false);
    }
  };
}

for (const [key, options] of Object.entries(PAGE_PANELS)) makePagePanel(TOOLS[key], options);
