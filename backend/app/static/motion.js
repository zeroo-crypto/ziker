// ZEROo: pembantu gerak. Kode L1, W1, dan seterusnya dijelaskan di docs/MOTION_SPEC.md.
// Dimuat sebelum app.js. Durasi dan kurva hanya ada di motion.css, dan dibaca dari sana.
//
// Tampilan boleh menyusul, keadaan tidak: kelas "hidden" dipasang saat itu juga, sedangkan "leaving"
// menahan elemennya di layar sampai gerak keluarnya selesai. Kode lain cukup melihat "hidden".

const motionRoot = document.documentElement;
const systemMotion = matchMedia("(prefers-reduced-motion: reduce)");
const finePointer = matchMedia("(hover: hover) and (pointer: fine)");

// --- Gerak dikurangi (bagian 6) ---
const tokens = new Map();
let motionChoice = "system"; // L6, dipilih di Pusat kontrol: "system" mengikuti Windows, "full", atau "reduced"

const reduced = () => motionRoot.dataset.motion === "reduced";

function setMotion(choice = motionChoice) {
  motionChoice = choice;
  motionRoot.dataset.motion = choice === "reduced" || (choice === "system" && systemMotion.matches) ? "reduced" : "full";
  tokens.clear();
}
systemMotion.addEventListener("change", () => setMotion());

function token(name) {
  if (!tokens.has(name)) tokens.set(name, getComputedStyle(motionRoot).getPropertyValue(name).trim());
  return tokens.get(name);
}
const ms = name => parseFloat(token(`--m-${name}`));

/**
 * Kurva dari motion.css. push: laju awal, dalam jarak yang tersisa per lama gerak. Pegas yang disela
 * meneruskan laju itu, jadi geraknya berbelok, bukan berhenti lalu mulai lagi.
 */
function curve(name, push = 0) {
  const spring = push && token(`--k-${name}`);
  if (!spring) return token(`--e-${name}`);
  const [damping, stiffness] = spring.split(" ").map(Number), steps = 30;
  const wave = stiffness * Math.sqrt(1 - damping ** 2), pull = damping * stiffness - push;
  const at = t => 1 - Math.exp(-damping * stiffness * t) * (wave ? Math.cos(wave * t) + pull / wave * Math.sin(wave * t) : 1 + pull * t);
  return `linear(${Array.from({ length: steps + 1 }, (_, i) => (i === steps ? 1 : at(i / steps).toFixed(3))).join()})`;
}

// --- Dasar ---
const playing = new WeakMap(); // elemen -> gerak yang sedang atau terakhir menahannya
const PIN = ["position", "left", "top", "width", "height"];
const HELD = ["transform", "opacity"]; // dipasang langsung saat elemen mengikuti jari

const shown = el => el.checkVisibility();
const isOpen = el => !el.classList.contains("hidden");
const boxOf = el => ({ left: el.offsetLeft, top: el.offsetTop, width: el.offsetWidth, height: el.offsetHeight });

/** Tampilan elemen saat ini, juga di tengah gerak. null: elemen sedang diam di tempatnya. */
function look(el) {
  if (!playing.has(el) && !el.style.transform) return null;
  const { transform, opacity } = getComputedStyle(el);
  return { transform, opacity };
}

// --- Laju: gerak yang menyela meneruskan laju gerak sebelumnya ---
const speeds = new WeakMap(); // elemen -> laju saat geraknya disela atau jarinya diangkat (px per ms)
const FRESH = 60; // laju yang lebih tua dari ini sudah tidak terlihat lagi (ms)
const STEP = 8;

/** Letak dari sebuah transform. null: memakai persen, jadi tidak bisa dihitung tanpa ukuran elemennya. */
function spotOf(transform = "none") {
  if (transform.includes("%")) return null;
  const { e, f } = new DOMMatrix(transform);
  return { x: e, y: f };
}

/** Dipanggil tepat sebelum geraknya dibatalkan, jadi waktunya boleh dimundurkan untuk mengukur. */
function noteSpeed(el) {
  const animation = playing.get(el), time = animation?.currentTime;
  if (animation?.playState !== "running" || time - animation.effect.getTiming().delay < STEP) return;
  const now = spotOf(getComputedStyle(el).transform);
  animation.currentTime = time - STEP;
  const old = spotOf(getComputedStyle(el).transform);
  speeds.set(el, { x: (now.x - old.x) / STEP, y: (now.y - old.y) / STEP, when: performance.now() });
}

/** Laju yang tersimpan, dihitung searah dengan sasaran barunya. */
function pushOf(el, first, last, duration) {
  const speed = speeds.get(el);
  speeds.delete(el);
  if (!speed || performance.now() - speed.when > FRESH || reduced()) return 0;
  const from = spotOf(first.transform), to = spotOf(last.transform);
  if (!from || !to) return 0;
  const x = to.x - from.x, y = to.y - from.y, far = x * x + y * y;
  return far < 1 ? 0 : Math.max(-12, Math.min(20, (speed.x * x + speed.y * y) / far * duration));
}

/** Melepas gerak dan semua yang dipasang gerak pada elemen. */
function settle(el) {
  noteSpeed(el);
  playing.get(el)?.cancel();
  playing.delete(el);
  if (el.classList.contains("leaving")) el.inert = false;
  el.classList.remove("leaving", "folding");
  [...PIN, ...HELD].forEach(name => { if ("moved" in el.dataset) el.style[name] = ""; });
  delete el.dataset.moved;
  held.delete(el);
}

/** Menahan elemen di tempatnya tanpa memakai ruang, supaya yang lain bisa langsung menempati tempatnya. */
function pin(el, box) {
  el.dataset.moved = "";
  el.style.position = "absolute";
  for (const side of ["left", "top", "width", "height"]) el.style[side] = `${box[side]}px`;
}

const held = new WeakMap(); // elemen -> letak dan waktu terakhir saat mengikuti jari
/** Elemen mengikuti jari atau kursor. settle, enter, dan leave melanjutkan dari sini. */
function hold(el, transform, opacity = 1) {
  if (playing.has(el)) settle(el);
  const { at, when } = held.get(el) || {}, now = { at: spotOf(transform), when: performance.now() };
  if (at && now.when > when) speeds.set(el, { x: (now.at.x - at.x) / (now.when - when), y: (now.at.y - at.y) / (now.when - when), when: now.when });
  held.set(el, now);
  el.dataset.moved = "";
  el.style.transform = transform;
  el.style.opacity = opacity;
}

/** Gerak dikurangi: perpindahan menjadi pudar di tempat. Bingkai yang bergeser dianggap tidak terlihat. */
const onlyFade = frames => [frames[0], frames.at(-1)].map(({ opacity = 1, transform = "none" }) => ({ opacity: Number(opacity) < 1 ? opacity : transform === "none" ? 1 : 0 }));

/** Membalas true bila geraknya selesai, false bila disela. */
function play(el, frames, { time = "base", ease = "out", delay = 0, stay = false } = {}) {
  if (reduced()) { frames = onlyFade(frames); delay = 0; }
  const push = pushOf(el, frames[0], frames.at(-1), ms(time));
  const animation = el.animate(frames, { duration: ms(time), easing: curve(ease, push), delay, fill: stay ? "both" : "backwards" });
  playing.get(el)?.cancel(); // geraknya digantikan, bukan ditumpuk
  playing.set(el, animation);
  el.style.willChange = "transform, opacity";
  return animation.finished.then(() => {
    el.style.willChange = "";
    if (!stay && playing.get(el) === animation) playing.delete(el);
    return true;
  }, () => {
    if (!playing.has(el)) el.style.willChange = "";
    return false;
  });
}

/** Elemen datang dari `from`, atau dari posisinya sekarang bila sedang bergerak. */
function enter(el, from = {}, { time = "slide", ease = "glide", ...options } = {}) {
  const start = look(el) || { opacity: 0, ...from };
  settle(el);
  return play(el, [start, {}], { time, ease, ...options });
}

/** P21: bagian-bagian isi datang berurutan, masing-masing sedikit di belakang yang sebelumnya. */
function cascade(parts, from, { gap = "gap-pane", delay = 0, ...options } = {}) {
  parts.filter(el => isOpen(el) && shown(el)).slice(0, 8).forEach((el, i) => enter(el, from, { delay: delay + i * ms(gap), ...options }));
}

/** Elemen pergi ke `to`, lalu benar-benar hilang. Panggil sebelum memasang "hidden". */
async function leave(el, to = {}, { box = null, ...options } = {}) {
  const visible = shown(el), start = look(el) || {};
  settle(el);
  if (!visible) return true;
  el.classList.add("leaving");
  el.inert = true;
  if (box) pin(el, box);
  const done = await play(el, [start, { opacity: 0, ...to }], { time: "quick", ease: "in", stay: true, ...options });
  if (done) settle(el);
  return done;
}

const appear = (el, from, options) => { el.classList.remove("hidden"); return enter(el, from, options); };
const vanish = (el, to, options) => { const done = leave(el, to, options); el.classList.add("hidden"); return done; };

// --- Tinggi: elemen berkelas "fold" (P8 sampai P11, P15, F13, G8) ---
function fold(el, open, { time = open ? "slide" : "base", ease = open ? "glide" : "out", delay = 0 } = {}) {
  const visible = shown(el);
  const from = visible ? el.clientHeight : 0;
  const opacity = visible ? getComputedStyle(el).opacity : 0;
  settle(el);
  el.classList.toggle("hidden", !open);
  if (!open && visible) { el.classList.add("leaving"); el.inert = true; }
  if (!shown(el)) return Promise.resolve(true); // halamannya sedang tidak tampil
  const to = open ? el.clientHeight : 0;
  el.classList.add("folding");
  return play(el, [{ gridTemplateRows: `${from}px`, opacity }, { gridTemplateRows: `${to}px`, opacity: open ? 1 : 0 }], { time, ease, delay, stay: !open })
    .then(done => { if (done) settle(el); return done; });
}

const expand = (el, options) => fold(el, true, options);

/** Menutup tinggi dan memudarkan, lalu menghapus elemen dari DOM. keep: cukup disembunyikan. */
const collapse = (el, { keep = false, ...options } = {}) =>
  fold(el, false, options).then(done => { if (done && !keep) el.remove(); return done; });

function reveal(el, open, options) {
  if (open !== isOpen(el)) (open ? expand(el, options) : collapse(el, { ...options, keep: true }));
}

/** Tinggi menyusul isi baru (N3). */
function resize(el, change, options) {
  const from = el.clientHeight;
  settle(el);
  change();
  const to = el.clientHeight;
  if (from === to || !from) return;
  el.classList.add("folding");
  play(el, [{ gridTemplateRows: `${from}px` }, { gridTemplateRows: `${to}px` }], options).then(done => { if (done) settle(el); });
}

// --- Berpindah tempat ---
/**
 * Mencatat posisi, menjalankan `change`, lalu menggeser elemen dari posisi lama.
 * items: elemen yang diikuti. Yang baru datang dari `from`, yang menjadi "hidden" pergi di tempatnya.
 * grow(el): benar bila ukurannya ikut berubah (S8).
 */
function flip(items, change, { from = { transform: "translateY(8px)" }, grow = () => false, time = "slide", ease = "glide", ...rest } = {}) {
  const options = { time, ease, ...rest };
  const before = new Map();
  for (const el of items()) if (shown(el)) before.set(el, { rect: el.getBoundingClientRect(), box: boxOf(el), opacity: getComputedStyle(el).opacity });
  change();
  const staying = items().filter(el => el.isConnected && isOpen(el));
  staying.forEach(settle);
  const after = staying.map(el => [el, el.getBoundingClientRect()]);
  for (const [el, now] of after) {
    const old = before.get(el);
    if (!old) { enter(el, from, options); continue; }
    const grown = grow(el) ? old.rect.width - now.width : 0;
    const x = old.rect.left - now.left + grown / 2, y = old.rect.top - now.top + grown / 2; // skala dihitung dari tengah
    const scale = grown ? ` scale(${old.rect.width / now.width})` : "";
    if (Math.abs(x) + Math.abs(y) < .5 && old.opacity === "1" && !scale) continue;
    play(el, [{ transform: `translate(${x}px, ${y}px)${scale}`, opacity: old.opacity }, {}], options);
  }
  for (const [el, old] of before) if (!isOpen(el) && el.isConnected && !el.classList.contains("leaving")) {
    el.classList.add("leaving"); // supaya masih tampil saat geraknya dimulai
    leave(el, {}, { box: old.box });
  }
}

/** Satu sorotan yang meluncur ke sasaran (D6, S1, F4, N3). still: langsung berada di sana. stretch: memanjang di tengah jalan. */
function glide(marker, target, { still = false, stretch = false, time = "slide", ease = "spring", ...options } = {}) {
  const hidden = !target || !isOpen(target) || !target.offsetWidth;
  const old = marker.offsetWidth && isOpen(marker) ? marker.getBoundingClientRect() : null;
  settle(marker);
  marker.classList.toggle("hidden", hidden);
  if (hidden) return;
  const box = boxOf(target);
  for (const side of ["left", "top", "width", "height"]) marker.style[side] = `${box[side]}px`;
  if (still || !old?.width) return;
  const now = marker.getBoundingClientRect();
  const x = old.left - now.left, y = old.top - now.top;
  if (Math.abs(x) + Math.abs(y) + Math.abs(old.width - now.width) < .5) return;
  const frame = (dx, dy, width, height) => ({ transform: `translate(${dx}px, ${dy}px) scale(${width / now.width}, ${height / now.height})` });
  const middle = frame(x / 2 - Math.abs(x) * .15, y / 2, now.width + Math.abs(x) * .3, now.height * .92);
  play(marker, [frame(x, y, old.width, old.height), ...(stretch ? [middle] : []), { transform: "none" }], { time, ease, ...options });
}

/** Mengganti teks dengan pudar silang tanpa mengubah tempatnya. rise: yang lama naik keluar, yang baru masuk dari bawah. */
function swap(el, text, { rise = false, time = "quick", delay = 0 } = {}) {
  const field = el.matches("input, textarea");
  const old = field ? el.value : el.textContent;
  if (old === text) return;
  const write = () => { if (field) el.value = text; else el.textContent = text; };
  if (!shown(el)) return write();
  const opacity = Number(getComputedStyle(el).opacity);
  const place = el.getBoundingClientRect();
  settle(el);
  write();
  if (old.trim()) {
    const ghost = field ? document.createElement("div") : el.cloneNode(false);
    ghost.className = `${el.className} ghost`;
    ghost.textContent = old;
    ghost.removeAttribute("id");
    ghost.setAttribute("aria-hidden", "true");
    ghost.dataset.moved = "";
    el[field ? "before" : "after"](ghost); // di belakang, supaya pencarian lewat kelas tetap menemukan yang asli
    Object.assign(ghost.style, { position: "absolute", left: 0, top: 0, width: `${Math.ceil(place.width)}px`, height: `${place.height}px`, ...(field && { lineHeight: el.matches("input") ? `${place.height}px` : "", whiteSpace: "pre-wrap", overflow: "hidden" }) });
    const at = ghost.getBoundingClientRect();
    Object.assign(ghost.style, { left: `${place.left - at.left}px`, top: `${place.top - at.top}px` });
    play(ghost, [{ opacity, transform: "none" }, { opacity: 0, transform: rise ? "translateY(-60%)" : "none" }], { time, ease: "calm", delay, stay: true }).then(() => ghost.remove());
  }
  if (field) playing.set(el, el.animate([{ color: "transparent" }, {}], { duration: ms(time), easing: curve("calm") }));
  else play(el, [{ opacity: 0, transform: rise ? "translateY(60%)" : "none" }, {}], { time, ease: "calm", delay });
}

// --- Gerak pendek di tempat. Tidak ada saat gerak dikurangi. ---
/** Dimulai dari posisi sekarang bila gerak yang sama masih berjalan. */
function nudge(el, name, property, frames, duration) {
  if (reduced() || !shown(el)) return;
  const old = el.getAnimations().find(a => a.id === name);
  const start = { [property]: old ? getComputedStyle(el)[property] : "none", easing: curve("out") };
  old?.cancel();
  el.animate([start, ...frames, { [property]: "none" }], { id: name, duration, easing: "linear" });
}

/** D5: dua pantulan, yang kedua lebih rendah. D14: satu pantulan (low = 0). */
const bounce = (el, high = 8, low = 3) => nudge(el, "bounce", "translate", [
  { translate: `0 -${high}px`, offset: .28, easing: curve("in") }, { translate: "0 0", offset: .61, easing: curve("out") },
  { translate: `0 -${low}px`, offset: .8, easing: curve("in") }
], ms("window") + ms("base"));

/** P7, F2, G7: kiri-kanan dua kali. */
const shake = (el, distance = 4, time = "nudge") => nudge(el, "shake", "translate",
  [-distance, distance, -distance, distance].map(x => ({ translate: `${x}px 0`, easing: curve("inout") })), ms(time));

/** N10 */
const pulse = el => nudge(el, "pulse", "scale", [{ scale: 1.03, easing: curve("calm") }], ms("base"));

/** S11: berputar sampai fungsi yang dibalasnya dipanggil, lalu berhenti tegak. */
function spin(icon) {
  const running = icon.getAnimations().find(a => a.id === "spin");
  running?.effect.updateTiming({ iterations: Infinity }); // ditekan lagi: putaran yang sama diteruskan
  const animation = running || icon.animate(reduced() ? [{ opacity: 1 }, { opacity: .25 }, { opacity: 1 }] : [{ rotate: "0deg" }, { rotate: "360deg" }], { id: "spin", duration: ms("reload"), iterations: Infinity });
  return () => animation.effect.updateTiming({ iterations: (animation.effect.getComputedTiming().currentIteration ?? 0) + 1 });
}

// --- Seluruh layar ---
let fading = null;

/** L3: pudar silang seluruh layar ke tampilan `set(value)`. Dipanggil lagi sebelum selesai: berbalik dari titik itu. */
function crossfade(set, value) {
  if (fading) {
    fading.wanted = value;
    fading.steer();
    return;
  }
  if (!document.startViewTransition || document.hidden) return set(value);
  const change = next => { motionRoot.classList.add("theming"); set(next); };
  const transition = document.startViewTransition(() => change(value));
  let parts = [], applied = value;
  const now = fading = {
    wanted: value,
    steer() { parts.forEach(a => { a.playbackRate = this.wanted === value ? 1 : -1; }); }
  };
  const finish = () => { if (now.wanted !== applied) change(applied = now.wanted); };
  transition.ready.then(() => {
    parts = document.getAnimations().filter(a => a.effect.pseudoElement?.startsWith("::view-transition"));
    now.steer();
    parts[0]?.finished.then(finish, () => {});
  }, () => {});
  transition.finished.finally(() => {
    finish();
    fading = null;
    requestAnimationFrame(() => motionRoot.classList.remove("theming"));
  });
}

/** Paling banyak satu kali per bingkai, dengan kejadian terakhir. */
function perFrame(run) {
  let last, waiting = 0;
  return event => {
    last = event;
    waiting ||= requestAnimationFrame(() => { waiting = 0; run(last); });
  };
}

// --- Ketuk: dimulai saat ditekan, bukan saat dilepas ---
const PRESSABLE = "button, [role=menuitem], .dropzone, .popup";
const pressed = new Map(); // elemen -> waktu ditekan

function press(el) {
  if (!el || el.disabled || pressed.has(el)) return;
  pressed.set(el, performance.now());
  el.classList.add("is-pressed");
}

/** Ketukan yang sangat singkat tetap terlihat: dilepas paling cepat setelah gerak menekannya selesai. */
function release(el) {
  if (!pressed.has(el)) return;
  const left = ms("press") - (performance.now() - pressed.get(el));
  pressed.delete(el);
  setTimeout(() => { if (!pressed.has(el)) el.classList.remove("is-pressed"); }, Math.max(0, left));
}
const releaseAll = () => [...pressed.keys()].forEach(release);

document.addEventListener("pointerdown", e => { if (e.button === 0) press(e.target.closest(PRESSABLE)); });
["pointerup", "pointercancel", "change", "dragstart"].forEach(name => document.addEventListener(name, releaseAll));
document.addEventListener("pointerout", e => pressed.forEach((_, el) => { if (el.contains(e.target) && !el.contains(e.relatedTarget)) release(el); }));
document.addEventListener("pointermove", e => { if (!e.buttons && pressed.size) releaseAll(); });
document.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") press(e.target.closest?.("button, [role=menuitem]")); }); // K2
document.addEventListener("keyup", releaseAll);

// --- Santai satu putaran: glif, ikon bilah bawah, ikon keadaan kosong ---
const CALM = ".tool-btn, .pane-head, .dock-item, .empty";

/** Memutar satu kali sampai selesai, walau kursornya sudah pergi. */
function calm(el) {
  if (reduced() || !el || el.classList.contains("is-calm")) return;
  el.classList.add("is-calm");
  const turns = el.getAnimations({ subtree: true }).filter(a => a instanceof CSSAnimation && a.effect.getTiming().iterations !== Infinity);
  Promise.allSettled(turns.map(a => a.finished)).then(() => el.classList.remove("is-calm"));
}

let resting = 0; // glif baru mulai setelah kursor diam sebentar, supaya daftar tidak ramai saat dilewati
document.addEventListener("pointerover", e => {
  const el = e.target.closest(CALM);
  if (e.pointerType === "touch" || !finePointer.matches || (el && el.contains(e.relatedTarget))) return;
  clearTimeout(resting);
  if (el) resting = setTimeout(calm, ms("calm-delay"), el);
});

// --- Gulir (K3, K4) ---
const scrollers = new WeakMap();
document.addEventListener("scroll", e => {
  const el = e.target;
  if (!el.classList?.contains("scroller")) return;
  el.classList.toggle("scrolled", el.scrollTop > 0);
  el.classList.add("scrolling");
  clearTimeout(scrollers.get(el));
  scrollers.set(el, setTimeout(() => el.classList.remove("scrolling"), 1000));
}, { capture: true, passive: true });
document.addEventListener("pointermove", perFrame(e => {
  const el = e.target.closest?.(".scroller");
  const near = el && el.scrollHeight > el.clientHeight && el.getBoundingClientRect().right - e.clientX < 14 ? el : null;
  document.querySelectorAll(".on-bar").forEach(other => { if (other !== near) other.classList.remove("on-bar"); });
  near?.classList.add("on-bar");
}), { passive: true });

// --- Keadaan jendela ---
addEventListener("blur", () => { releaseAll(); motionRoot.classList.add("inactive"); }); // W8
addEventListener("focus", () => motionRoot.classList.remove("inactive"));
/** Bagian 7: gerak berulang berhenti saat aplikasi diperkecil. WebView2 tidak memberi tahu halaman, jadi desktop/main.py memanggilnya. */
window.setAsleep = asleep => {
  motionRoot.classList.toggle("asleep", asleep); // gerak dari CSS
  document.getAnimations().filter(a => a.id === "spin").forEach(a => (asleep ? a.pause() : a.play()));
};
document.addEventListener("visibilitychange", () => window.setAsleep(document.hidden));
window.closeCurtain = () => motionRoot.classList.add("closing"); // L2, dipanggil aplikasi desktop saat ditutup
