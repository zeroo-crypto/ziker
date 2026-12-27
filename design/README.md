# Desain macOS untuk PDF Agent

- `PDF-Agent-macOS.figcraft`: berkas desain FigCraft dengan tiga halaman.
  - **Layar & prototipe**: 16 layar dan 6 keadaan Dock, saling terhubung. Mulai dari frame `01 Desktop`.
  - **Ikon bergerak**: 21 ikon dengan dua pose yang berganti otomatis.
  - **Komponen**: warna, tipografi, tombol, formulir, dan notifikasi untuk mode terang dan gelap.
- `PDF-Agent-satu-jendela.figcraft`: rancangan enam halaman dalam satu jendela yang disetujui pengguna pada 26 Desember 2026 dan dipakai sejak tahap T3. Bar bawah berada di dalam jendela dan hanya ada satu set tombol jendela. Berisi enam halaman terang, enam gelap, dan satu contoh ukuran terkecil 960 x 640. Layar 08 sampai 10 ditambahkan di tahap T5: gambar halaman untuk Hapus, Ekstrak, dan Susun Ulang (`satu-jendela/pratinjau-halaman.png`).
- `satu-jendela/`: `prototipe.html` bisa dibuka di peramban tanpa FigCraft; `buat_desain.py` dan `susun_figcraft.py` menyusun ulang rancangannya.
- `web-lama/`: cadangan tampilan web sebelum desain macOS.

Tampilan yang dipakai aplikasi ada di `backend/app/static/`. `macos.js` mengatur bilah bawah, menu, pencarian, pintasan, dan Pusat kontrol. `app.js` berisi halaman dan pemrosesan dokumen. `pages.js` mengatur gambar kecil setiap halaman. `desktop.js` hanya bekerja di aplikasi desktop.

## Kembali ke tampilan lama

Salin isi `web-lama/` ke `backend/app/static/`, lalu muat ulang halaman.

Font Inter disertakan dengan lisensi SIL Open Font License (`backend/app/static/fonts/LICENSE-Inter.txt`).
Semua ikon digambar khusus untuk proyek ini.
