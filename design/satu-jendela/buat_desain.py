"""
Menyusun rancangan satu jendela (PRD 3.1) sebagai SVG yang diimpor FigCraft menjadi lapisan yang bisa disunting.

    python design/satu-jendela/buat_desain.py <folder keluaran>

Ikon diambil dari backend/app/static/index.html, warna dari styles.css.
"""

import re
import sys
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "backend/app/static/index.html").read_text(encoding="utf-8")
# Dua garis ini hanya terlihat selama ikonnya bergerak (motion.css), jadi tidak ikut digambar.
HTML = re.sub(r'(data-ic="ocr".*?)<path class="a2"[^>]*/>', r"\1", HTML)
HTML = re.sub(r'(data-page="content".*?)<g class="m2">.*?</g>', r"\1", HTML)
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1280, 800
BAR, DOCK, SIDE, INSP = 44, 72, 218, 252
BOTTOM, PANEL = H - DOCK, 620
FONTS = ROOT / "backend/app/static/fonts"
BLUE = "#0a7aff"

LIGHT = dict(win="#ffffff", bar="#f1f3f8", side="#e9edf6", card="#f5f5f7", insp="#fafafb", line="#e3e4e8", ctl="#ffffff",
             ctl_line="#d5d6da", seg="#e3e4e9", text="#1d1d1f", muted="#5d5d63", dim="#7c7c83", ok="#1a7f37", ok_bg="#d9f6e1",
             err="#d02b20", soft="#d9e8ff", active="#dce7fb", accent=BLUE)
DARK = dict(win="#1f1f22", bar="#2a2b31", side="#2a2c34", card="#2a2a2e", insp="#242427", line="#3a3a40", ctl="#37373c",
            ctl_line="#4d4d54", seg="#46464d", text="#f3f3f5", muted="#b3b3ba", dim="#92929a", ok="#4be07a", ok_bg="#24482f",
            err="#ff6b60", soft="#1d3a5f", active="#3a4458", accent="#2b8cff")

TOOLS = {}
for button in re.findall(r'<button[^>]*class="tool-btn.*?</button>', HTML, re.S):
    tool, category = re.search(r'data-tool="([\w-]+)" data-category="(\w+)"', button).groups()
    a, b = re.search(r"--a:(#\w+);--b:(#\w+)", button).groups()
    glyph = re.search(r"<svg[^>]*>(.*?)</svg>", button, re.S).group(1)
    name = re.search(r'tool-name">(.*?)<', button).group(1)
    TOOLS[tool] = dict(category=category, a=a, b=b, glyph=re.sub(r' class="\w+"', "", glyph), name=name)
assert len(TOOLS) == 15


def app_icon(page):
    start = HTML.index({"search": 'id="dock-spot"'}.get(page, f'class="nav-tab dock-item" data-page="{page}"'))
    body = re.search(r"<svg[^>]*>(.*?)</svg>", HTML[start:], re.S).group(1)
    return re.sub(r' class="\w+"', "", body)


PAGES = [
    ("Halaman PDF", app_icon("pages")), ("Konversi", app_icon("convert")), ("Konten", app_icon("content")),
    ("Agen", app_icon("agent")), ("Log Audit", app_icon("history")), ("Status Sistem", app_icon("system")),
]
SEARCH = app_icon("search")


FONT = {w: ImageFont.truetype(str(FONTS / f"inter-{w}.woff"), 100) for w in (500, 700)}


def width(value, size, weight):
    face = FONT[700 if weight >= 600 else 500]
    return face.getlength(value) * size / 100


class Screen:
    def __init__(self, page, theme, busy=None):
        self.c, self.page, self.busy, self.out, self.n = theme, page, busy, [], 0

    def add(self, markup):
        self.out.append(markup)

    def rect(self, x, y, w, h, fill, r=0, stroke=None, name=None, extra=""):
        line = f' stroke="{self.c[stroke]}"' if stroke else ""
        tag = f' id="{name}"' if name else ""
        self.add(f'<rect{tag} x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{self.c.get(fill, fill)}"{line}{extra}/>')

    def text(self, x, y, value, size=13, weight=400, fill="text", anchor="start", family="Inter"):
        self.add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{self.c.get(fill, fill)}" text-anchor="{anchor}">{escape(value)}</text>')

    def path(self, d, x=0, y=0, scale=1.0, stroke="muted", width=1.9):
        self.add(f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{self.c.get(stroke, stroke)}" '
                 f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></g>')

    def tile(self, tool, x, y, size):
        t, self.n = TOOLS[tool], self.n + 1
        inner = size * 0.66
        self.add(f'<g id="Ikon {t["name"]}"><defs><linearGradient id="t{self.n}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" '
                 f'stop-color="{t["a"]}"/><stop offset="1" stop-color="{t["b"]}"/></linearGradient></defs>'
                 f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * .26:.1f}" fill="url(#t{self.n})"/>'
                 f'<g transform="translate({x + (size - inner) / 2:.2f} {y + (size - inner) / 2:.2f}) scale({inner / 24:.4f})" fill="none" '
                 f'stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{t["glyph"]}</g></g>')

    def app(self, art, x, y, size):
        self.n += 1
        art = re.sub(r"g-([a-z]+)", rf"g-\1-{self.n}", art)
        self.add(f'<g transform="translate({x} {y}) scale({size / 64:.4f})">{art}</g>')

    def button(self, x, y, w, label, primary=True, off=False):
        if off:
            self.rect(x, y, w, 30, "seg", 8)
            self.text(x + w / 2, y + 19.5, label, 13, 500, "dim", "middle")
            return
        self.rect(x, y, w, 30, "accent" if primary else "ctl", 8, None if primary else "ctl_line")
        self.text(x + w / 2, y + 19.5, label, 13, 500, "#ffffff" if primary else "text", "middle")

    def field(self, x, y, w, value, popup=False):
        self.rect(x, y, w, 28, "ctl", 7, "ctl_line")
        self.text(x + 10, y + 18.5, value)
        if popup:
            self.rect(x + w - 24, y + 4, 20, 20, "accent", 5)
            self.path("M7 8l3-3 3 3M7 12l3 3 3-3", x + w - 24, y + 4, 1, "#ffffff", 1.8)

    # --- Bagian yang sama di setiap halaman ---

    def frame(self):
        c = self.c
        self.rect(0, 0, W, H, "win", name="Jendela")
        self.add('<g id="Bilah judul">')
        self.rect(0, 0, W, BAR, "bar")
        self.rect(0, BAR - 1, W, 1, "line")
        for i, color in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
            self.add(f'<circle id="{["Tutup", "Kecilkan", "Maksimalkan"][i]}" cx="{24 + i * 20}" cy="22" r="6" fill="{color}"/>')
        self.text(92, 27, self.page, 14, 700)
        x = 92 + width(self.page, 14, 700) + 24
        for label in ["File", "Tampilan", "Alat", "Halaman"]:
            self.text(x, 26.5, label, 13, 500, "muted")
            x += width(label, 13, 500) + 22
        self.path("M12 3l7 3v5c0 4.6-3 8-7 10c-4-2-7-5.400-7-10V6z M9 12l2 2 4-4", W - 242, 14, .68, "ok")
        self.text(W - 220, 26.5, "Luring", 13, 500, "ok")
        self.path("M8 5h8a3.500 3.500 0 0 1 0 7H8a3.500 3.500 0 0 1 0-7z M8 14h8a3.500 3.500 0 0 1 0 7H8a3.500 3.500 0 0 1 0-7z", W - 158, 13, .72)
        self.text(W - 22, 26.5, "Sab 26 Des 09.41", 13, 500, "muted", "end")
        self.add("</g>")

        self.add('<g id="Bar bawah">')
        self.rect(0, BOTTOM, W, DOCK, "bar")
        self.rect(0, BOTTOM, W, 1, "line")
        cell, x = 92, (W - 92 * 7 - 17) / 2
        for i, (label, art) in enumerate(PAGES + [("Cari alat", SEARCH)]):
            if i == 6:
                self.rect(x + 8, BOTTOM + 16, 1, 40, "ctl_line")
                x += 17
            active = label == self.page
            self.add(f'<g id="Ke {label}">')
            self.rect(x + 2, BOTTOM + 6, cell - 4, 60, "active" if active else "bar", 10)
            self.app(art, x + (cell - 38) / 2, BOTTOM + 9, 38)
            if label == self.busy:
                self.rect(x + 27, BOTTOM + 41, cell - 54, 5, "ctl", 2.5, "ctl_line", "Proses berjalan")
                self.rect(x + 27, BOTTOM + 41, (cell - 54) * .6, 5, "accent", 2.5)
            self.text(x + cell / 2, BOTTOM + 59.5, label, 11, 600 if active else 500, "accent" if active else "muted", "middle")
            self.add("</g>")
            x += cell
        self.add("</g>")

    def sidebar(self, category, active):
        self.add('<g id="Bilah sisi">')
        self.rect(0, BAR, SIDE, BOTTOM - BAR, "side")
        self.rect(SIDE - 1, BAR, 1, BOTTOM - BAR, "line")
        self.rect(10, BAR + 12, SIDE - 21, 28, "seg", 7)
        self.path("M10.500 4a6.500 6.500 0 1 1 0 13a6.500 6.500 0 0 1 0-13z M15.500 15.500l4.500 4.500", 18, BAR + 19, .6)
        self.text(38, BAR + 30.5, "Cari alat", 13, 400, "dim")
        y = BAR + 52
        for tool, info in TOOLS.items():
            if info["category"] != category:
                continue
            chosen = tool == active
            if chosen:
                self.rect(10, y, SIDE - 21, 33, "accent", 8)
            self.tile(tool, 18, y + 5.5, 22)
            self.text(49, y + 21, info["name"], 13, 500 if chosen else 400, "#ffffff" if chosen else "text")
            y += 35
        self.add("</g>")

    def heading(self, tool, title, desc):
        x = SIDE + (W - SIDE - INSP - PANEL) / 2
        self.tile(tool, x, BAR + 26, 52)
        self.text(x + 68, BAR + 48, title, 22, 700)
        for i, line in enumerate(wrap(desc, int((PANEL - 68) / 6.2))):
            self.text(x + 68, BAR + 69 + i * 17, line, 13, 400, "muted")
        return x

    def dropzone(self, x, y, h, title, hint="atau tarik dan letakkan di sini"):
        self.rect(x, y, PANEL, h, "card", 14, "ctl_line", "Area berkas", ' stroke-width="1.500" stroke-dasharray="6 5"')
        self.add(f'<circle cx="{x + PANEL / 2}" cy="{y + h / 2 - 25}" r="19" fill="{self.c["accent"]}"/>')
        self.path("M12 5v14 M5 12h14", x + PANEL / 2 - 10, y + h / 2 - 35, .84, "#ffffff", 2.4)
        self.text(x + PANEL / 2, y + h / 2 + 15, title, 13, 600, "text", "middle")
        self.text(x + PANEL / 2, y + h / 2 + 33, hint, 12, 400, "muted", "middle")

    def doc(self, x, y):
        self.add(f'<path d="M{x + 2} {y}h13l7 7v19a2 2 0 0 1-2 2h-18a2 2 0 0 1-2-2v-24a2 2 0 0 1 2-2z" fill="#ffffff" stroke="#c9ced8"/>'
                 f'<rect x="{x}" y="{y + 17}" width="22" height="7" fill="#ec3b2e"/>')

    def files(self, x, y, rows, movable=False):
        self.rect(x, y, PANEL, len(rows) * 48, "card", 12, "line", "Daftar berkas")
        for i, (name, meta) in enumerate(rows):
            top = y + i * 48
            if i:
                self.rect(x, top, PANEL, 1, "line")
            self.doc(x + 12, top + 10)
            self.text(x + 46, top + 21, name, 13, 500)
            self.text(x + 46, top + 37, meta, 11.5, 400, "muted")
            if movable:
                self.path("M8 14l4-4 4 4", x + PANEL - 92, top + 12, 1, "muted" if i else "ctl_line")
                self.path("M8 10l4 4 4-4", x + PANEL - 64, top + 12, 1, "muted" if i < len(rows) - 1 else "ctl_line")
            self.path("M8 8l8 8 M16 8l-8 8", x + PANEL - 34, top + 12)

    def options(self, x, y, rows):
        self.rect(x, y, PANEL, len(rows) * 45, "card", 12, "line", "Pengaturan")
        for i, (label, value, popup) in enumerate(rows):
            top = y + i * 45
            if i:
                self.rect(x + 12, top, PANEL - 24, 1, "line")
            self.text(x + 14, top + 27, label)
            self.field(x + 164, top + 8.5, PANEL - 178, value, popup)
        return y + len(rows) * 45

    def inspector(self, name, status, rows, watermark=False):
        x = W - INSP
        self.add('<g id="Inspektor">')
        self.rect(x, BAR, INSP, BOTTOM - BAR, "insp")
        self.rect(x, BAR, 1, BOTTOM - BAR, "line")
        px, py = x + 52, BAR + 34
        self.rect(px, py, 148, 209, "#ffffff", 3, "ctl_line")
        for i, w in enumerate([66, 116, 100, 116, 84, 104, 116, 92, 110]):
            self.rect(px + 16, py + 20 + i * 14 + (4 if i else 0), w, 4 if i else 7, "#dcdce1" if i else "#a9a9b2", 2)
        if watermark:
            self.add(f'<g transform="rotate(-38 {px + 74} {py + 104})">')
            self.text(px + 74, py + 113, "RAHASIA", 25, 700, "#e58d86", "middle")
            self.add("</g>")
        self.text(x + INSP / 2, BAR + 278, name, 13, 600, "text", "middle")
        self.text(x + INSP / 2, BAR + 296, status, 12, 400, "muted", "middle")
        self.text(x + 16, BAR + 334, "Informasi", 12, 600, "muted")
        for i, (label, value) in enumerate(rows):
            top = BAR + 346 + i * 32
            self.text(x + 16, top + 20, label, 12.5, 400, "muted")
            self.text(W - 16, top + 20, value, 12.5, 400, "text", "end")
            self.rect(x + 16, top + 31, INSP - 32, 1, "line")
        self.add("</g>")

    def svg(self):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{"".join(self.out)}</svg>'


INFO = [("Halaman", "12 halaman"), ("Ukuran", "2,4 MB"), ("Dimensi", "595 × 842 pt"), ("Lapisan teks", "Ada"), ("Judul", "—")]


def pdf_page(theme, busy=None):
    s = Screen("Halaman PDF", theme, busy)
    s.frame()
    s.sidebar("pages", "merge")
    x = s.heading("merge", "Gabungkan PDF", "Satukan beberapa dokumen PDF menjadi satu berkas secara berurutan.")
    lift = 0 if PANEL == 620 else 10
    s.dropzone(x, 144 + lift, 148 - lift, "Tambah file PDF lagi")
    s.files(x, 306, [("Laporan Januari.pdf", "12 halaman · 2,4 MB"), ("Laporan Februari.pdf", "9 halaman · 1,8 MB"),
                     ("Laporan Maret.pdf", "14 halaman · 3,1 MB")], movable=True)
    end = s.options(x, 466, [("Nama file hasil", "merged_document.pdf", False)])
    s.button(x + PANEL - 166, end + 18, 166, "Gabungkan Dokumen")
    s.button(x + PANEL - 166 - 156, end + 18, 146, "Kosongkan Daftar", False)
    s.inspector("Laporan Januari.pdf", "Siap diproses", INFO)
    return s


def convert_page(theme):
    s = Screen("Konversi", theme)
    s.frame()
    s.sidebar("convert", "compress")
    x = s.heading("compress", "Kompres PDF", "Perkecil ukuran dokumen tanpa menurunkan keterbacaannya.")
    s.dropzone(x, 144, 168, "Pilih file PDF untuk dikompresi")
    s.files(x, 326, [("Katalog Produk.pdf", "48 halaman · 26,7 MB")])
    end = s.options(x, 390, [("Tingkat kompresi", "Standar (seimbang antara ukuran & kualitas visual)", True),
                             ("Nama file hasil", "compressed_Katalog Produk.pdf", False)])
    s.button(x + PANEL - 124, end + 18, 124, "Kompres PDF")
    s.inspector("Katalog Produk.pdf", "Siap diproses", [("Halaman", "48 halaman"), ("Ukuran", "26,7 MB"), *INFO[2:]])
    return s


def content_page(theme):
    s = Screen("Konten", theme)
    s.frame()
    s.sidebar("content", "watermark")
    x = s.heading("watermark", "Beri Watermark", "Bubuhkan stempel teks semi-transparan di setiap halaman dokumen.")
    s.dropzone(x, 144, 168, "Pilih file PDF untuk diberi watermark")
    s.files(x, 326, [("Kontrak Kerja.pdf", "12 halaman · 2,4 MB")])
    end = s.options(x, 390, [("Teks stempel", "RAHASIA", False), ("Opasitas", "Standar (30%)", True),
                             ("Ukuran huruf", "36 pt", False), ("Nama file hasil", "watermarked_Kontrak Kerja.pdf", False)])
    s.button(x + PANEL - 168, end + 18, 168, "Terapkan Watermark")
    s.inspector("Kontrak Kerja.pdf", "Siap diproses", INFO, watermark=True)
    return s


def agent_page(theme):
    s = Screen("Agen", theme)
    s.frame()
    s.add('<g id="Perintah">')
    s.rect(0, BAR, 330, BOTTOM - BAR, "side")
    s.rect(329, BAR, 1, BOTTOM - BAR, "line")
    s.text(20, 74, "Apa yang ingin dikerjakan?", 13, 500)
    s.rect(20, 86, 290, 92, "ctl", 7, "ctl_line")
    s.text(31, 107, "Beri watermark 'RAHASIA' ke semua")
    s.text(31, 125, "dokumen di folder ini.")
    s.text(20, 206, "Folder kerja", 13, 500)
    s.field(20, 216, 206, "D:\\Dokumen\\Kontrak")
    s.button(234, 215, 76, "Pilih…", False)
    s.button(20, 258, 290, "Susun Rencana")
    s.text(20, 322, "Contoh perintah", 13, 500)
    for i, label in enumerate(["Gabung & kompres folder", "Kompres PDF di atas 20 MB", "Watermark RAHASIA", "Beri nomor halaman", "Word ke PDF"]):
        s.path("M12 4l2 6 6 2-6 2-2 6-2-6-6-2 6-2z", 20, 338 + i * 32, .75, "#7a5cf0")
        s.text(47, 351.5 + i * 32, label)
    s.add("</g>")
    x, w = 362, W - 330 - 64
    s.text(x, 86, "Rencana kerja", 20, 700)
    s.text(x, 108, "Beri watermark 'RAHASIA' ke semua dokumen di folder ini · 3 berkas", 13, 400, "muted")
    s.button(x + w - 144, 70, 144, "Jalankan Rencana", off=True)
    s.rect(x, 128, w, 124, "card", 12, "line", "Langkah")
    for i, (title, tool) in enumerate([("Mencari dokumen di D:\\Dokumen\\Kontrak", "3 berkas cocok"),
                                       ("Memberi watermark 'RAHASIA' ke setiap berkas", "Hasil disimpan di folder yang sama")]):
        top = 128 + i * 62
        if i:
            s.rect(x, top, w, 1, "line")
        s.add(f'<circle cx="{x + 28}" cy="{top + 31}" r="12" fill="#1f9d48"/>')
        s.text(x + 28, top + 35.5, str(i + 1), 12, 600, "#ffffff", "middle")
        s.text(x + 54, top + 27, title, 13, 500)
        s.text(x + 54, top + 45, tool, 12, 400, "muted")
        s.text(x + w - 16, top + 35.5, "Selesai", 12, 500, "ok", "end")
    s.rect(x, 270, w, 218, "card", 12, "line", "Laporan")
    s.path("M5 12.500l4.500 4.500L19 7.500", x + 14, 282, .8, "ok", 2.6)
    s.text(x + 40, 297, "3 berhasil, 0 gagal", 14, 600, "ok")
    s.button(x + w - 170, 280, 156, "Tampilkan di folder", False)
    for i, name in enumerate(["Kontrak A.pdf", "Kontrak B.pdf", "Kontrak C.pdf"]):
        top = 324 + i * 54
        s.rect(x, top, w, 1, "line")
        s.doc(x + 14, top + 13)
        s.text(x + 48, top + 24, name, 13, 500)
        s.text(x + 48, top + 41, f"watermarked_{name}", 12, 400, "muted")
        s.text(x + w - 16, top + 32, "Berhasil", 12, 500, "ok", "end")
    return s


def audit_page(theme):
    s = Screen("Log Audit", theme)
    s.frame()
    s.text(32, 86, "Log Audit", 20, 700)
    s.text(32, 108, "Hanya metadata operasi yang dicatat. Isi dokumen tidak pernah disimpan.", 13, 400, "muted")
    s.button(W - 32 - 128, 70, 128, "Kosongkan log", False)
    s.button(W - 32 - 128 - 116, 70, 106, "Muat ulang", False)
    columns = [32, 232, 562, 692, 822, 962]
    s.rect(32, 130, W - 64, 34, "card", 8)
    for x, label in zip(columns, ["Waktu", "Operasi", "File masuk", "File keluar", "Durasi", "Status"]):
        s.text(x + 14, 151.5, label, 12, 600, "muted")
    rows = [("Hari ini 09.41", "Gabungkan PDF", "3", "1", "214 ms", ""), ("Hari ini 09.38", "Beri watermark", "1", "1", "96 ms", ""),
            ("Hari ini 09.12", "Kompres PDF", "1", "0", "31 ms", "PDF rusak atau tidak terbaca"), ("Kemarin 16.05", "Word ke PDF", "1", "1", "480 ms", ""),
            ("Kemarin 14.20", "Pisahkan PDF", "1", "12", "162 ms", ""), ("24 Des 14.20", "Nomor halaman", "1", "1", "88 ms", ""),
            ("24 Des 10.02", "Gambar ke PDF", "6", "1", "340 ms", ""), ("23 Des 08.55", "Ekstrak teks", "1", "0", "42 ms", "")]
    for i, row in enumerate(rows):
        top = 168 + i * 46
        for j, (x, value) in enumerate(zip(columns, row[:5])):
            s.text(x + 14, top + 28, value, 13, 500 if j == 1 else 400, "text" if j == 1 else "muted")
        s.add(f'<circle cx="{columns[5] + 19}" cy="{top + 23.5}" r="4" fill="{s.c["err" if row[5] else "ok"]}"/>')
        s.text(columns[5] + 31, top + 28, f"Gagal: {row[5]}" if row[5] else "Berhasil", 13, 400, "err" if row[5] else "ok")
        s.rect(32, top + 45, W - 64, 1, "line")
    return s


def system_page(theme):
    s = Screen("Status Sistem", theme)
    s.frame()
    s.text(32, 86, "Status Sistem", 20, 700)
    s.text(32, 108, "Semua pemrosesan berlangsung di komputer ini.", 13, 400, "muted")
    s.button(W - 32 - 116, 70, 116, "Periksa ulang", False)
    half = (W - 64 - 24) / 2
    groups = [
        (32, 140, "Keamanan & jaringan", [("Mode luring", "Aktif", "ok"), ("Koneksi AI cloud", "Diblokir", "muted")]),
        (32, 290, "Batas akses folder", [("Folder kerja", "D:\\Dokumen", "muted"), ("Folder yang diizinkan", "C:\\Users\\Nama", "muted")]),
        (32 + half + 24, 140, "Mesin pemroses", [("PyMuPDF", "Siap", "ok"), ("Konverter Word", "Siap (.docx)", "ok"),
                                               ("OCR lokal (Tesseract)", "Belum terpasang", "err")]),
    ]
    for x, y, title, rows in groups:
        s.text(x, y + 10, title, 13, 600, "muted")
        s.rect(x, y + 22, half, len(rows) * 48, "card", 12, "line", title.replace("&", "dan"))
        for i, (label, value, color) in enumerate(rows):
            top = y + 22 + i * 48
            if i:
                s.rect(x + 14, top, half - 28, 1, "line")
            s.text(x + 16, top + 28.5, label)
            s.text(x + half - 16, top + 28.5, value, 13, 500, color, "end")
    s.text(32 + half + 24, 330, "OCR Lokal hanya bisa memproses PDF yang sudah berisi teks", 12.5, 400, "muted")
    s.text(32 + half + 24, 348, "sampai Tesseract dipasang. Alat lain tidak terpengaruh.", 12.5, 400, "muted")
    return s


# --- Gambar halaman untuk Hapus, Ekstrak, dan Susun Ulang (T5) ---

def paper(s, x, y, number, w=79, h=112):
    """Satu halaman kecil. Isinya bergantian supaya halamannya bisa dibedakan."""
    s.rect(x, y, w, h, "#ffffff", 2, "ctl_line")
    if number % 4 == 1:
        s.rect(x + 9, y + 14, w * .62, 7, "#a9a9b2", 2)
        s.rect(x + 9, y + 26, w * .4, 4, "#dcdce1", 2)
        s.rect(x + 9, y + 42, w - 18, 46, "#e4ecfa", 2)
    else:
        for i in range(9):
            s.rect(x + 9, y + 12 + i * 10, (w - 18) * (.55 if (i + number) % 4 == 3 else 1), 4, "#a9a9b2" if not i else "#dcdce1", 2)


def page_grid(s, x, y, status, action, order, mark=None, chosen=(), lifted=None):
    """mark: "hapus" atau "ambil" untuk halaman yang dipilih. lifted: halaman yang sedang digeser."""
    s.rect(x, y, PANEL, 288, "card", 12, "line", "Panel halaman")
    s.text(x + 14, y + 23, status, 12, 400, "muted")
    s.text(x + PANEL - 14, y + 23, action, 12, 500, "accent", "end")
    s.rect(x + 12, y + 36, PANEL - 24, 1, "line")
    s.add(f'<clipPath id="k{s.n}"><rect x="{x}" y="{y + 37}" width="{PANEL}" height="250"/></clipPath><g clip-path="url(#k{s.n})">')
    columns, step = 6, (PANEL - 24) / 6
    late = []
    for i, number in enumerate(order):
        px, py = x + 12 + (i % columns) * step + (step - 79) / 2, y + 48 + (i // columns) * 146
        if number == lifted:
            s.rect(px - 4, py - 4, 87, 120, "seg", 6)
            late.append((px + 26, py + 14, number))
            continue
        if number in chosen and mark == "hapus":
            s.add(f'<g opacity=".4" transform="translate({px + 79 * .02:.2f} {py + 112 * .02:.2f}) scale(.96)">')
            paper(s, 0, 0, number)
            s.add("</g>")
            s.add(f'<circle cx="{px + 39.5}" cy="{py + 56}" r="15" fill="#e0352b"/>')
            s.path("M7 7l10 10 M17 7L7 17", px + 27.5, py + 44, 1, "#ffffff", 2.6)
        else:
            paper(s, px, py, number)
        if number in chosen and mark == "ambil":
            s.add(f'<rect x="{px - 3}" y="{py - 3}" width="85" height="118" rx="5" fill="none" stroke="{s.c["accent"]}" stroke-width="3"/>')
            s.add(f'<circle cx="{px + 74}" cy="{py + 5}" r="10" fill="{s.c["accent"]}"/>')
            s.path("M5 12.500l4.500 4.500L19 7.500", px + 66.800, py - 2.2, .6, "#ffffff", 3.4)
        s.text(px + 39.5, py + 129, str(number), 11.5, 600 if number in chosen else 500, "text" if number in chosen else "muted", "middle")
    for px, py, number in late:
        s.rect(px - 2, py + 6, 83, 114, "#000000", 6, extra=' opacity=".22"')
        s.add(f'<g transform="translate({px} {py}) scale(1.04)">')
        paper(s, 0, 0, number)
        s.add("</g>")
        s.text(px + 41, py + 133, str(number), 11.5, 600, "text", "middle")
    s.add("</g>")


def grid_page(theme, tool, title, desc, status, action, label, value, name, button, **grid):
    s = Screen("Halaman PDF", theme)
    s.frame()
    s.sidebar("pages", tool)
    x = s.heading(tool, title, desc)
    s.rect(x, 144, PANEL, 56, "card", 14, "ctl_line", "Area berkas", ' stroke-width="1.500" stroke-dasharray="6 5"')
    s.add(f'<circle cx="{x + 32}" cy="172" r="14" fill="{s.c["accent"]}"/>')
    s.path("M12 5v14 M5 12h14", x + 24, 164, .66, "#ffffff", 2.4)
    s.text(x + 58, 176.5, "Pilih file PDF", 13, 600)
    s.text(x + 58 + width("Pilih file PDF", 13, 600) + 8, 176.5, "atau tarik dan letakkan di sini", 12, 400, "muted")
    s.files(x, 212, [("Laporan Januari.pdf", "12 halaman · 2,4 MB")])
    page_grid(s, x, 272, status, action, **grid)
    end = s.options(x, 572, [(label, value, False), ("Nama file hasil", name, False)])
    w = width(button, 13, 500) + 34
    s.button(x + PANEL - w, end + 14, w, button)
    s.inspector("Laporan Januari.pdf", "Siap diproses", INFO)
    return s


ORDER = list(range(1, 13))
GRIDS = [
    ("Hapus halaman", dict(tool="delete-pages", title="Hapus Halaman", desc="Buang halaman yang tidak dibutuhkan dari berkas PDF.",
                           status="2 dari 12 halaman akan dihapus.", action="Batalkan pilihan", label="Halaman dihapus", value="2, 5",
                           name="deleted_Laporan Januari.pdf", button="Hapus Halaman Terpilih", order=ORDER, mark="hapus", chosen=(2, 5))),
    ("Ekstrak halaman", dict(tool="extract-pages", title="Ekstrak Halaman", desc="Ambil beberapa halaman dan simpan ke file PDF baru.",
                             status="3 dari 12 halaman akan diambil.", action="Batalkan pilihan", label="Halaman diambil", value="1, 3, 4",
                             name="extracted_Laporan Januari.pdf", button="Ekstrak Halaman", order=ORDER, mark="ambil", chosen=(1, 3, 4))),
    ("Susun ulang", dict(tool="reorder", title="Susun Ulang Halaman", desc="Geser halaman ke tempat barunya, atau tulis urutan nomornya.",
                         status="Geser halamannya, atau tekan Spasi lalu tombol panah.", action="Urutan semula", label="Urutan baru",
                         value="1, 2, 4, 3, 5, 6, 7, 8, 9, 10, 11, 12", name="reordered_Laporan Januari.pdf", button="Simpan Urutan Baru",
                         order=[1, 2, 4, 3, 5, 6, 7, 8, 9, 10, 11, 12], lifted=3)),
]


BUILDERS = [pdf_page, convert_page, content_page, agent_page, audit_page, system_page]
for number, build in enumerate(BUILDERS, 1):
    for suffix, theme in (("", LIGHT), (" gelap", DARK)):
        screen = build(theme)
        (OUT / f"{number:02} {screen.page}{suffix}.svg").write_text(screen.svg(), encoding="utf-8")

for number, (name, parts) in enumerate(GRIDS, 8):
    for suffix, theme in (("", LIGHT), (" gelap", DARK)):
        (OUT / f"{number:02} {name}{suffix}.svg").write_text(grid_page(theme, **parts).svg(), encoding="utf-8")

# Ukuran jendela terkecil, dengan proses yang masih berjalan di halaman Konversi
W, H, BOTTOM, PANEL = 960, 640, 640 - DOCK, 450
(OUT / "07 Ukuran terkecil.svg").write_text(pdf_page(LIGHT, busy="Konversi").svg(), encoding="utf-8")
print(len(list(OUT.glob("*.svg"))), "layar")
