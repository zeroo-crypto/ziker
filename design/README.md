# Desain macOS untuk PDF Agent

- `PDF-Agent-macOS.figcraft`: berkas desain FigCraft dengan tiga halaman.
  - **Layar & prototipe**: 16 layar dan 6 keadaan Dock, saling terhubung. Mulai dari frame `01 Desktop`.
  - **Ikon bergerak**: 21 ikon dengan dua pose yang berganti otomatis.
  - **Komponen**: warna, tipografi, tombol, formulir, dan notifikasi untuk mode terang dan gelap.
- `web-lama/`: cadangan tampilan web sebelum desain macOS.

Tampilan yang dipakai aplikasi ada di `backend/app/static/`. `macos.js` mengatur jendela, Dock, menu, Spotlight, dan Pusat kontrol. `app.js` berisi logika pemrosesan dokumen.

## Kembali ke tampilan lama

Salin isi `web-lama/` ke `backend/app/static/`, lalu muat ulang halaman.

Font Inter disertakan dengan lisensi SIL Open Font License (`backend/app/static/fonts/LICENSE-Inter.txt`).
Semua ikon digambar khusus untuk proyek ini.
