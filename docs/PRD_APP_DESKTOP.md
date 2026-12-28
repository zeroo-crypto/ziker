# PRD: PDF Agent versi aplikasi desktop

| | |
|---|---|
| Produk | ZEROo PDF Agent, aplikasi desktop Windows |
| Pelaksana | Claude Code, di folder proyek `pdf agent` |
| Pasangan dokumen | `docs/MOTION_SPEC.md` (semua animasi, wajib dibaca bersama) |
| Rujukan visual | `design/PDF-Agent-macOS.figcraft` dan tampilan web saat ini, untuk warna, ikon, dan komponen. Untuk susunan jendela, dokumen ini yang berlaku |
| Kondisi kode | Diaudit 26 Desember 2026, commit `0d83a80` |

## 1. Ringkasan

PDF Agent sekarang berjalan sebagai web di `http://localhost:8765`. Versi aplikasi membungkusnya menjadi program Windows yang dibuka dengan klik dua kali, tanpa terminal dan tanpa browser. Gaya macOS yang sudah ada dipertahankan, tetapi semuanya berada dalam **satu jendela**. Alat dibagi ke beberapa halaman, bukan ke jendela yang mengambang.

Pekerjaan ini punya empat bagian:

1. **Aplikasi**: satu jendela dengan enam halaman, dialog buka/simpan bawaan Windows, pemasang.
2. **Animasi**: gerakan geser, ketuk, dan santai yang konsisten di setiap elemen, dirinci dalam 128 kode.
3. **Bersih sejak awal**: tidak ada data contoh. Bagian yang belum pernah dipakai tampil kosong.
4. **Perbaikan bug**: 16 masalah yang ditemukan saat audit, termasuk dua yang merusak hasil dan satu celah keamanan.

### Bukan bagian dari pekerjaan ini

- Alat PDF baru di luar 15 yang sudah ada.
- Versi macOS, Linux, Android, atau iOS.
- Pembaruan otomatis, akun, sinkronisasi, telemetri, atau AI cloud.
- Menulis ulang antarmuka ke React atau framework lain.

### Kode dalam dokumen ini

`KT` keputusan teknis, `R` kebutuhan aplikasi, `E` keadaan kosong, `B` bug, `T` tahap kerja. Kode berawalan lain merujuk ke MOTION_SPEC.

## 2. Aturan yang tidak boleh dilanggar

1. Ikuti `CLAUDE.md`: baca riwayat proyek `pdf agent` di vault Obsidian sebelum mulai. **PRD ini ditulis tanpa akses ke vault itu.** Jika isinya bertentangan dengan PRD, berhenti dan tanyakan.
2. Patuhi `docs/DECISIONS.md`: konfirmasi untuk tindakan merusak (ADR-003), log tanpa isi dokumen (ADR-004), mesin PDF terpisah dari agen (ADR-005).
3. Tetap 100% luring. Tidak ada font, skrip, atau permintaan ke luar perangkat.
4. Semua `id` elemen yang dipakai `app.js` dipertahankan, kecuali yang disebut dihapus di sini.
5. Perintah `pdf agent`, `pdf restart`, dan `pdf agent test` tetap berfungsi. Versi web tetap bisa dijalankan.
6. Jangan mengunggah `.env`, kunci, token, log, atau berkas sementara. Periksa `git status` sebelum setiap commit.
7. Jangan memakai logo Apple, ikon bawaan macOS, atau font SF Pro. Ikon proyek ini buatan sendiri dan fontnya Inter.
8. Jangan menandai pekerjaan selesai tanpa menjalankan pemeriksaan di bagian 10.

## 3. Keputusan teknis

| Kode | Keputusan | Alasan |
|---|---|---|
| KT1 | **pywebview** sebagai jendela, **PyInstaller** mode *onedir* sebagai pembungkus, **Inno Setup** sebagai pemasang | Backend sudah Python. Tidak perlu menambah Rust atau proses pendamping. Menutup OPEN DECISION 01 (Opsi A). |
| KT2 | **Satu jendela dengan enam halaman.** Tidak ada jendela di dalam jendela, tidak ada wallpaper, dan tidak ada panel mengambang. Isi memenuhi jendela. Bilah bawah berada **di dalam** jendela, menempel di tepi bawahnya, dan berpindah halaman | Keputusan pengguna, 26 Desember 2026, diperjelas saat rancangan T3 disetujui: satu jendela, satu set tombol, dan sekali kecilkan semuanya hilang. |
| KT3 | Jendela **tanpa bingkai Windows**. Bilah menu menjadi bilah judul: tombol merah, kuning, hijau di ujung kirinya mengendalikan jendela aplikasi, dan area kosongnya untuk menggeser | Hanya ada satu set tombol jendela, jadi tidak membingungkan. |
| KT4 | FastAPI tetap dipakai di `127.0.0.1` dengan **port acak** dan **token sesi** | API dan tes tidak perlu ditulis ulang, sekaligus menutup celah B1. |
| KT5 | Data aplikasi di `%LOCALAPPDATA%\ZEROo\PDFAgent\` | Folder pemasangan sering tidak bisa ditulis, dan log tidak lagi tercampur dengan kode. |

Tauri dengan backend Python sebagai *sidecar* adalah alternatif KT1. Beralih hanya jika uji T1 gagal, dan tanyakan dulu.

Tambahkan KT1 sampai KT5 ke `docs/DECISIONS.md` sebagai ADR baru setelah T1 lolos.

### 3.1 Susunan halaman

| Urutan | Halaman | Isi |
|---|---|---|
| 1 | **Halaman PDF** | Gabungkan, Pisahkan, Putar, Susun Ulang, Hapus Halaman, Ekstrak Halaman, Potong Tepi |
| 2 | **Konversi** | Kompres, PDF ke Gambar, Gambar ke PDF, OCR Lokal, Word ke PDF, PDF ke Word, PDF ke Excel, Perbaiki PDF |
| 3 | **Konten** | Watermark, Nomor Halaman, Metadata, Ekstrak Teks, Tanda Tangan, Isi Formulir, Sensor, Kunci PDF, Buka Kunci |
| 4 | **Agen** | Perintah, rencana, dan hasil |
| 5 | **Log Audit** | Riwayat operasi |
| 6 | **Pengaturan** | Tampilan, berkas, privasi, mesin, dan tentang. Sampai 28 Desember 2026 halaman ini bernama Status Sistem |

```
┌──────────────────────────────────────────────────────┐
│ ● ● ●  Halaman PDF  File Tampilan Alat Halaman   jam │  bilah menu = bilah judul
├───────────┬──────────────────────────┬───────────────┤
│ alat di   │                          │               │
│ halaman   │      alat yang dipilih   │   inspektor   │  isi, berganti
│ ini       │                          │               │  per halaman
├───────────┴──────────────────────────┴───────────────┤
│         [1] [2] [3] [4] [5] [6] | [cari]             │  bilah bawah (Dock)
└──────────────────────────────────────────────────────┘
```

Aturan:

1. Kelima belas alat tampil tepat satu kali. Pembagiannya sama dengan `data-category` yang sudah ada di `index.html`.
2. Halaman 1 sampai 3 memakai tata letak yang sama: bilah sisi, panel alat, inspektor. Bilah sisi hanya memuat alat di halaman itu.
3. Filter **Semua / Halaman / Konversi / Konten** di bilah alat dihapus, karena sudah digantikan oleh halaman.
4. Setiap halaman mengingat alat terakhir, berkas, isian, hasil, dan posisi gulir selama aplikasi terbuka.
5. Aplikasi terbuka di halaman terakhir yang dipakai. Pertama kali: Halaman PDF.
6. Pencarian di bilah sisi mencari di semua halaman. Hasil dari halaman lain diberi nama halamannya, dan memilihnya langsung berpindah.
7. Proses tetap berjalan saat pengguna pindah halaman. Ikon halaman di Dock menampilkan tanda kemajuan.
8. Panel tidak bisa digeser, dikecilkan, atau ditutup sendiri. Hapus logika jendela dalam dari `macos.js`: `place`, `genie`, `openWin`, `closeWin`, `minWin`, `zoomWin`, dan penggeseran `[data-drag]`.
9. `#tab-agent`, `#tab-history`, dan `#tab-system` tetap memakai `id` yang sama sebagai halaman. `#tab-toolbox` menampung tiga halaman alat.
10. Versi web memakai susunan halaman yang sama. Tombol merah, kuning, hijau disembunyikan karena browser sudah punya tombolnya sendiri.

### 3.2 Struktur berkas baru

```
desktop/
  main.py            titik masuk aplikasi
  bridge.py          fungsi yang boleh dipanggil dari JavaScript
  server.py          menjalankan uvicorn di thread, port acak, token
  paths.py           lokasi data aplikasi
packaging/
  pdf-agent.spec     konfigurasi PyInstaller
  installer.iss      konfigurasi Inno Setup
  Indonesian.isl     terjemahan pemasang
  build.ps1          membuat aplikasi dan pemasangnya di folder dist
  icon.ico           ikon lembar PDF dari Dock saat ini
backend/app/static/
  motion.css         token dan keyframe (lihat MOTION_SPEC)
  motion.js          pembantu animasi (lihat MOTION_SPEC)
```

### 3.3 Jembatan ke Windows

`bridge.py` hanya menyediakan fungsi berikut. Jangan menambah fungsi yang menjalankan perintah bebas.

| Fungsi | Perilaku |
|---|---|
| `save_result(result_id, name)` | Membuka dialog Simpan. Menyalin hasil secara atomik. Mengembalikan `{status: "saved"/"canceled"/"error", path, message}`. |
| `reveal(key)` | Menampilkan berkas di File Explorer. Hanya untuk berkas yang disimpan (`result_id`) atau dibuat agen (lokasinya) pada sesi ini. |
| `pick_folder()` | Dialog pilih folder untuk agen. Folder yang dipilih ditambahkan ke daftar izin sesi. |
| `window_minimize()`, `window_toggle_max()`, `window_close()` | Dipanggil oleh tombol kuning, hijau, dan merah. |
| `set_setting(key, value)` | Hanya `theme`, `motion`, `dock_magnify`, `layout`, dan `page`. Halaman menerima nilainya lewat alamat saat dibuka, jadi `get_setting` tidak diperlukan. Ukuran jendela disimpan oleh `main.py`. |

Pada mode aplikasi, permintaan membawa header `X-ZEROO-App: 1`. Alat yang menghasilkan berkas membalas JSON `{result_id, filename, size_bytes, metrics}` dan menahan hasilnya di folder sementara. Tanpa header itu, respons tetap berupa berkas seperti sekarang, sehingga versi web dan tes lama tidak rusak. Hasil dihapus setelah disimpan, dibatalkan, atau aplikasi ditutup.

## 4. Kebutuhan aplikasi

| Kode | Kebutuhan | Selesai jika |
|---|---|---|
| R1 | Klik dua kali membuka aplikasi tanpa jendela terminal | Tidak ada konsol yang berkedip pada build rilis |
| R2 | Layar pembuka memakai warna bilah menu sesuai tema, lalu isi muncul (MOTION L1) | Tidak ada layar putih |
| R3 | Hanya satu aplikasi berjalan | Membuka lagi memunculkan jendela yang sudah ada |
| R4 | Jendela bisa digeser, diubah ukurannya, diperkecil, dan dimaksimalkan | Klik dua kali bilah menu memaksimalkan. Ukuran terakhir diingat. Ukuran minimum 960 × 640 |
| R5 | Tombol merah, kuning, hijau di kiri bilah menu menutup, mengecilkan, dan memaksimalkan jendela aplikasi | Mengecilkan memakai bilah tugas Windows. Punya nama yang terbaca pembaca layar |
| R6 | Tarik berkas dari File Explorer ke area mana pun di halaman alat | Berkas masuk ke alat yang aktif. Jenis yang salah ditolak dengan alasan. Di halaman 4 sampai 6, berkas ditolak dengan petunjuk membuka halaman alat |
| R7 | Dialog Simpan bawaan Windows | Bisa memilih folder. Nama awal sesuai kolom nama file |
| R8 | Notifikasi sukses punya tombol **Tampilkan di folder** | Explorer terbuka dengan berkas terpilih |
| R9 | Menutup saat ada proses berjalan meminta konfirmasi | "Proses masih berjalan. Tutup dan batalkan?" |
| R10 | Menutup aplikasi menghentikan server dan membersihkan folder sementara | Tidak ada proses `python` atau port tersisa |
| R11 | Sesi sementara yang tertinggal dibersihkan saat aplikasi dibuka | Folder `session_*` lebih tua dari 24 jam terhapus. Folder proyek saat ini masih menyimpan 41 MB sisa sesi |
| R12 | WebView2 tidak tersedia | Pesan jelas dalam Bahasa Indonesia, bukan aplikasi yang langsung tertutup |
| R13 | Pintasan: `Ctrl+1` sampai `Ctrl+6` pindah halaman, `Ctrl+Tab` halaman berikutnya, `Ctrl+K` cari alat, `Ctrl+O` pilih berkas, `Ctrl+Enter` jalankan, `Esc` tutup lapisan teratas | Berfungsi di setiap halaman, dan tercantum di menu |
| R14 | Pemasang membuat pintasan Start Menu, dengan pintasan desktop sebagai pilihan | Mencopot pemasangan menghapus program, lalu bertanya sebelum menghapus data |

## 5. Bersih sejak awal

### 5.1 Hapus fitur Contoh PDF

Fitur ini hanya untuk demo dan tidak boleh ada di aplikasi maupun web. Hapus semuanya:

- `app.js`: `createSyntheticPdfFile`, `initDemoLoader`, dan pemanggilannya di `boot`.
- `index.html`: tombol `#btn-load-demo` di Dock, pemisah `.dock-sep` di sebelahnya, dan item menu `data-cmd="demo"`.
- `macos.js`: pendengar `#btn-load-demo` dan perintah `demo`.
- `styles.css`: aturan `#btn-load-demo` dan `.dock-sep`.
- Item menu File yang kosong diganti **Pilih berkas…** (`Ctrl+O`).

Selesai jika pencarian `demo`, `Synthetic`, `Contoh PDF`, `Architecture_Spec`, dan `Master_Document` di `backend/app/static` tidak menemukan apa pun.

### 5.2 Log audit kosong sampai benar-benar dipakai

**Penyebab sekarang.** `zeroo_audit.jsonl` berisi 523 catatan. Tes memakai `audit_logger` yang sama dengan aplikasi, sehingga setiap `pdf agent test` menambah catatan palsu.

**Perbaikan.**

1. Tambah `backend/tests/conftest.py` dengan *fixture* otomatis yang mengalihkan log dan folder sementara ke `tmp_path`.
2. Aplikasi memakai log baru di `%LOCALAPPDATA%\ZEROo\PDFAgent\audit.jsonl`. Log lama **tidak** diimpor dan **tidak** dihapus tanpa izin pengguna.
3. Berkas log dibuat saat operasi pertama, bukan saat aplikasi dibuka.
4. Tambah tombol **Kosongkan log** di halaman Log Audit, dengan dialog konfirmasi. Tombol tidak tampil saat log kosong.

Selesai jika menjalankan seluruh tes tidak mengubah ukuran log aplikasi, dan pemasangan baru menampilkan keadaan kosong E9.

### 5.3 Keadaan kosong, terisi, dan dihapus

Setiap baris wajib dibuat. Teks dipakai persis seperti tertulis.

| Kode | Bagian | Saat kosong | Setelah isi dihapus |
|---|---|---|---|
| E1 | Area pilih berkas | "Pilih file PDF" dan "atau tarik dan letakkan di sini" | Kembali ke keadaan ini. Fokus kembali ke area pilih berkas |
| E2 | Daftar berkas Gabungkan | Tidak tampil | Baris menutup, sisanya bergeser naik. Setelah baris terakhir, seluruh daftar menutup |
| E3 | Gabungkan dengan 1 berkas | "Tambahkan satu file lagi untuk menggabungkan." | Petunjuk hilang saat ada 2 berkas |
| E4 | Kolom nama file hasil | Hanya placeholder | Nama otomatis dihapus. Nama yang diketik pengguna dipertahankan |
| E5 | Kolom khusus alat (rentang, urutan, metadata) | Placeholder | Dikosongkan. Metadata berkas lama tidak boleh tertinggal |
| E6 | Inspektor | Gambar kertas kosong, "Belum ada file", semua nilai "—" | Kembali ke keadaan kosong, bukan "0 KB" atau "0 Halaman" |
| E7 | Hasil Ekstrak Teks | Kotak hasil tidak tampil | Kotak menutup, tombol Salin Teks hilang |
| E8 | Agen | "Belum ada rencana" dan "Pilih contoh perintah atau tulis instruksi, lalu klik Susun Rencana." | Tombol **Hapus rencana** mengembalikan keadaan ini |
| E9 | Log Audit | Ikon jam, "Belum ada aktivitas", "Operasi yang Anda jalankan akan tercatat di sini." Kepala tabel disembunyikan | Sama, setelah Kosongkan log |
| E10 | Pencarian alat di bilah sisi | — | Tanpa hasil di halaman mana pun: "Tidak ada alat bernama “{kata}”." dan tombol **Hapus pencarian** |
| E11 | Spotlight tanpa hasil | "Tidak ada alat dengan nama itu." | — |
| E12 | Status Sistem saat memuat | Baris rangka, bukan "Mendeteksi…" yang bisa tertinggal | Gagal: "Status tidak bisa dimuat." dan tombol **Coba lagi** |
| E13 | Halaman alat pertama kali dibuka | Alat pertama di halaman itu terpilih, tanpa berkas | — |

## 6. Perbaikan bug

Semua sudah dipastikan dari kode atau diuji langsung di browser dengan server tiruan. Setiap perbaikan disertai tes yang gagal sebelum diperbaiki.

### Prioritas 0: hasil salah atau tidak aman

| Kode | Masalah | Lokasi | Perbaikan |
|---|---|---|---|
| B1 | **Nama berkas unggahan dipakai mentah sebagai lokasi simpan.** Nama seperti `..\..\x.bat` keluar dari folder sementara. API tidak memakai token, jadi situs lain yang dibuka di browser berpotensi mengirim unggahan ke `localhost:8765` | 16 rute di `routes_toolbox.py` yang memakai `mgr.temp_dir / file.filename` | Simpan dengan nama acak buatan server dan ekstensi dari daftar izin. Nama asli hanya untuk tampilan. Wajibkan token sesi pada semua `/api/*`. Tolak `Host` dan `Origin` yang tidak dikenal |
| B2 | **Menggabungkan dua berkas bernama sama menghasilkan isi yang salah.** Berkas kedua menimpa yang pertama, lalu tergabung dua kali | `merge_files`, `images_to_pdf_endpoint` | Teratasi oleh nama acak pada B1. Tes dengan dua `laporan.pdf` yang isinya berbeda |
| B3 | **Agen hanya memproses berkas pertama** untuk perintah "semua dokumen di folder ini", lalu melaporkan selesai. Berlaku untuk watermark, nomor halaman, kompres tanpa gabung, putar, OCR, dan lainnya | `orchestrator.py`, `planner.py` | Jalankan langkah tunggal untuk setiap berkas yang cocok. Laporan menyebut jumlah berhasil dan gagal per berkas |
| B17 | **Agen menimpa berkas yang sudah ada di folder**, misalnya `merged.pdf`, atau `Laporan.pdf` saat mengubah `Laporan.docx`. Jika berkas itu juga masukannya, laporan berbunyi "Dokumen asli tidak berubah" padahal sudah terganti. Ditemukan saat T4 | `orchestrator.py`, mesin PDF, OCR, dan Office | Hasil memakai nama yang masih bebas (`merged_2.pdf`) dan diperiksa sebelum disimpan. Lihat ADR-011 |
| B18 | **Pada halaman yang diputar, umum pada hasil pindai, nomor halaman jatuh di tengah halaman dan watermark miring ke samping.** Watermark juga tidak pernah tepat di tengah, padahal pratinjaunya di tengah. Ditemukan saat T5 | `pymupdf_engine.py`, pratinjau di `app.js` | Watermark dan nomor mengikuti halaman seperti yang terlihat pembaca. Pratinjau memakai warna, letak, dan ukuran hasilnya |
| B19 | **Jendela konsol hitam muncul saat aplikasi memanggil Tesseract atau LibreOffice**, karena aplikasi rilis tidak punya konsol sendiri. Ditemukan saat T6 | `ocr_engine.py`, `office_converter.py` | Kedua program dijalankan tanpa jendela |
| B20 | **WebView2 menghubungi server Microsoft dan Cloudflare setiap kali aplikasi dibuka**, walau halamannya tidak meminta apa pun. Ini melanggar aturan 100% luring. Isi sambungannya tidak diperiksa. Ditemukan saat T6 | `desktop/main.py` | WebView2 dijalankan tanpa bisa menemukan alamat selain `127.0.0.1` |

### Prioritas 1: informasi salah

| Kode | Masalah | Lokasi | Perbaikan |
|---|---|---|---|
| B4 | Ukuran huruf watermark tidak pernah dikirim | `app.js`, alat 8 | Kirim `font_size` dari `#watermark-size` dan tampilkan di pratinjau |
| B5 | Nama hasil terbawa dari berkas sebelumnya. `b.pdf` tersimpan sebagai `compressed_a.pdf` | 12 alat di `app.js` | Tandai nama otomatis. Perbarui saat berkas berganti, kecuali sudah diubah pengguna |
| B6 | Inspektor menampilkan "0 B" untuk PDF, karena ukuran dibaca setelah berkas sementara dihapus | `inspect_pdf_endpoint` | Baca ukuran sebelum `cleanup()` |
| B7 | Inspektor menampilkan berkas dari alat lain setelah berpindah alat | `app.js` | Simpan status berkas per alat (lihat 3.1 nomor 4) |
| B8 | Kegagalan tidak pernah masuk log audit | Semua `log_operation` | Catat keberhasilan dan kegagalan di satu tempat, dengan `error_code` tanpa isi dokumen |
| B9 | Delapan operasi PDF tidak tercatat sama sekali: susun ulang, hapus, ekstrak halaman, watermark, nomor halaman, metadata, PDF ke gambar, gambar ke PDF. Ekstrak teks juga tidak | `pymupdf_engine.py` | Sama dengan B8 |
| B10 | Kolom waktu log hanya menampilkan jam, tanpa tanggal | `app.js` | "Hari ini 09.41", "Kemarin 14.20", lalu "24 Des 14.20" |

### Prioritas 2: kenyamanan

| Kode | Masalah | Perbaikan |
|---|---|---|
| B11 | Pencarian dan filter kategori saling menimpa. Filter Konversi menampilkan alat kategori lain saat mencari | Filter dihapus (3.1 nomor 3). Pencarian mengikuti 3.1 nomor 6 |
| B12 | Pesan kesalahan backend berbahasa Inggris, misalnya "Cannot merge: … is unreadable" | Petakan `error_code` ke pesan Bahasa Indonesia yang menyebut penyebab dan tindakan |
| B13 | Deskripsi langkah agen berbahasa Inggris, dan watermark bawaannya "CONFIDENTIAL" | Bahasa Indonesia. Bawaan "RAHASIA" |
| B14 | Rute `async` menjalankan pekerjaan berat langsung, sehingga aplikasi tidak menjawab selama proses | Ubah ke `def` atau jalankan di *threadpool* |
| B15 | Kemajuan agen tidak nyata. Semua langkah berubah serentak di akhir | Kirim kemajuan per langkah lewat *streaming* atau *polling* |
| B16 | PDF bersandi hanya diberi label, lalu gagal saat diproses | Tolak saat dipilih: "PDF ini terkunci sandi. Buka kuncinya dulu, lalu pilih lagi." |

## 7. Penyempurnaan tiap bagian

| Bagian | Yang harus ada selain perbaikan di atas |
|---|---|
| Bilah menu | Tombol jendela, nama halaman aktif, menu dengan pintasan, jam. Menu Jendela diganti **Halaman** |
| Dock | 7 ikon: enam halaman dan Cari alat. Latar dan nama berwarna menandai halaman aktif. Ikon Kotak Alat diganti tiga ikon baru bergaya sama: Halaman PDF (dua lembar), Konversi (dua panah melingkari lembar), Konten (lembar dengan pena) |
| Halaman alat | Status berkas, kolom, dan hasil tersimpan per alat selama aplikasi terbuka |
| Tombol jalankan | Lima keadaan: tidak aktif, siap, memproses, berhasil, gagal. Lebarnya tetap |
| Hapus Halaman | Thumbnail halaman yang bisa dipilih, selaras dengan kolom nomor. Halaman terpilih meredup dan bertanda silang. Tidak boleh menghapus semua halaman |
| Ekstrak dan Susun Ulang | Thumbnail yang sama. Susun Ulang mendukung geser untuk memindahkan |
| Putar dan Watermark | Pratinjau langsung di inspektor memakai halaman asli |
| Agen | Tombol pilih folder, kemajuan per langkah, Hapus rencana, laporan per berkas |
| Log Audit | Tanggal, status gagal beserta alasannya, Kosongkan log, keadaan kosong |
| Status Sistem | Keterangan yang jujur. Jika OCR belum terpasang, jelaskan alat mana yang terpengaruh |
| Dialog | Fokus terkunci di dalam dialog, lalu kembali ke tombol asal saat ditutup |
| Notifikasi | Paling banyak 3 terlihat. Berhenti menghitung mundur saat disorot kursor |

## 8. Kebutuhan kualitas

| Hal | Target |
|---|---|
| Aplikasi siap dipakai | Kurang dari 3 detik pada pembukaan kedua, di komputer pengguna |
| Kelancaran animasi | Tidak ada tugas utama di atas 50 ms selama animasi. Rincian di MOTION_SPEC bagian 7 |
| Aksesibilitas | Semua fungsi bisa dipakai dengan keyboard. Kontras teks minimal 4,5:1. Mode gerak dikurangi dihormati. **Pengecualian yang disetujui pengguna (27 Desember 2026):** teks putih di atas biru, nama halaman aktif di bilah bawah, dan tanda `/` di kotak cari memakai warna rancangan, dengan kontras 3,0 sampai 4,2:1 |
| Keamanan | Tanpa token, setiap `/api/*` membalas 401. Tidak ada koneksi selain `127.0.0.1` |
| Ketahanan | PDF rusak, kosong, bersandi, dan 1.000 halaman tidak membuat aplikasi tertutup |

## 9. Tahap kerja

Kerjakan berurutan. Satu tahap satu branch dan satu commit rapi. Berhenti di akhir setiap tahap dan laporkan hasil pemeriksaan sebelum lanjut.

| Tahap | Isi | Lolos jika |
|---|---|---|
| **T0 Persiapan** | Baca aturan dan vault. Hubungkan folder ke repo GitHub `zeroo-crypto/pdf-agent` tanpa menimpa berkas lokal. Jalankan tes. Tambah `conftest.py` (5.2) | Seluruh tes lama lulus dan log aplikasi tidak bertambah |
| **T1 Uji jendela** | `desktop/` paling sederhana: jendela tanpa bingkai, geser, ubah ukuran, maksimalkan, tarik berkas, dialog simpan | R3, R4, R6, R7 terbukti di Windows. Jika ubah ukuran tanpa bingkai bermasalah, laporkan dan usulkan bingkai standar |
| **T2 Bug P0** | B1, B2, B3, token sesi | Tes baru lulus |
| **T3 Halaman dan bersih** | Susunan enam halaman (3.1), bagian 5, B4 sampai B16 | Kelima belas alat ditemukan tepat satu kali. Semua E1 sampai E13 diperiksa di layar |
| **T4 Animasi** | `motion.css`, `motion.js`, seluruh MOTION_SPEC | Setiap kode animasi dicentang di daftar periksa |
| **T5 Penyempurnaan** | Bagian 7, termasuk thumbnail halaman | Diperiksa pada mode terang dan gelap |
| **T6 Rilis** | PyInstaller, pemasang, README | Berjalan di Windows yang tidak memiliki Python |

## 10. Pemeriksaan sebelum menyatakan selesai

```powershell
python -m pytest backend/tests/ -v
node --check backend/app/static/app.js
node --check backend/app/static/macos.js
node --check backend/app/static/motion.js
node --check backend/app/static/pages.js
git status --short
```

Periksa langsung di aplikasi, bukan hanya lewat tes:

1. Jalankan ke-15 alat dengan PDF asli, lalu buka hasilnya.
2. Gabungkan dua berkas bernama sama dari folder berbeda. Isinya harus berbeda.
3. Pilih `a.pdf`, hapus, pilih `b.pdf`. Nama hasil harus mengikuti `b`.
4. Beri watermark pada folder berisi 3 PDF lewat agen. Ketiganya harus berubah.
5. Hapus data aplikasi, lalu buka. Log Audit harus kosong.
6. Mulai proses di satu halaman, pindah ke halaman lain, lalu kembali. Berkas, isian, dan kemajuan harus tetap ada.
7. Ulangi alur utama pada mode gelap, ukuran 960 × 640, dan skala Windows 150%.
8. Ulangi dengan keyboard saja, lalu dengan "Efek animasi" Windows dimatikan.

## 11. Risiko

| Risiko | Tindakan |
|---|---|
| Jendela tanpa bingkai sulit diubah ukurannya atau tidak mendukung Snap | Dibuktikan di T1 sebelum pekerjaan lain bergantung padanya |
| Program tanpa tanda tangan digital memicu SmartScreen atau antivirus | Pakai *onedir*, bukan *onefile*. Jelaskan di README. Tanda tangan digital adalah keputusan pengguna |
| Blur kaca berat di GPU terintegrasi | Ikuti batas di MOTION_SPEC bagian 7 |
| Ukuran pemasang besar karena OpenCV dan PyMuPDF | Laporkan ukuran di T6 sebelum mengganti dependensi |
| Tesseract dan Word/LibreOffice tidak ikut terbungkus | Status Sistem menjelaskan. Konversi Word memakai mesin bawaan sebagai cadangan |
| PyMuPDF berlisensi AGPL atau komersial | Pengguna memastikan lisensinya sebelum menjadikan repo publik atau membagikan aplikasi |

## 12. Perintah untuk Claude Code

Buka Claude Code di folder proyek, lalu tempel:

```
Baca CLAUDE.md, docs/PRD_APP_DESKTOP.md, docs/MOTION_SPEC.md, dan docs/DECISIONS.md.
Kerjakan tahap T0 saja.
Sebelum mengubah kode, sebutkan hal yang bertentangan antara PRD, kode, dan catatan Obsidian.
Setelah selesai, jalankan pemeriksaan bagian 10 yang relevan, laporkan hasil aslinya, lalu berhenti.
```

Untuk tahap berikutnya:

```
Lanjutkan ke tahap T1 dari docs/PRD_APP_DESKTOP.md. Aturan yang sama berlaku.
Berhenti dan tanyakan jika kriteria lolos tidak bisa dipenuhi. Jangan menurunkan kriterianya.
```

Khusus T4, tambahkan:

```
Kerjakan MOTION_SPEC per kelompok (L, W, D, dan seterusnya).
Setelah setiap kelompok, tampilkan tabel kode, status, dan cara Anda memeriksanya.
```

## Tahap lanjutan: ZIKer (disetujui 28 Desember 2026)

Setelah T6, pengguna meminta gerak yang lebih hidup, nama baru, fitur yang belum ada dibanding iLovePDF, dan aplikasi dokumen seperti Word. Aturan kerja di bagian 2 tetap berlaku.

| Tahap | Isi | Selesai jika |
|---|---|---|
| **U1 Animasi** | Pilihan gerak Ikuti Windows, Penuh, dan Dikurangi. Pegas yang meneruskan laju, perpindahan dan respons klik yang lebih terasa (`docs/MOTION_SPEC.md`) | Gerak penuh berjalan walau animasi Windows mati, dan pengguna menyetujui rasanya |
| **U2 Nama** | Nama aplikasi menjadi **ZIKer** di aplikasi, ikon, dan pemasang | Pengaturan lama tetap terbaca, dan `pdf agent` tetap berjalan |
| **U3 Keamanan** | Kunci dan buka kunci dengan kata sandi, sensor permanen | Teks yang disensor benar-benar hilang dari berkas |
| **U4 Edit** | Potong tepi, tanda tangan gambar, isi formulir, perbaiki PDF | Hasil sama dengan pratinjau |
| **U5 Konversi** | PDF ke Word dan Excel | Diuji dengan dokumen nyata pengguna |
| **U6 Dokumen** | Editor dokumen dari WordCraft (ArtCraft) | Berkas `.docx` buatannya terbuka benar di Word, tanpa sambungan ke luar perangkat |
| **U7 Tabel dan presentasi** | GridCraft, lalu DeckCraft | Hitungannya sama dengan Excel |

Catatan untuk U6 dan U7, dibaca dari repositori `storytold/wordcraft`, `gridcraft`, dan `deckcraft` pada 28 Desember 2026: lisensinya MIT atau Apache-2.0, bisa berjalan di peramban lewat WebAssembly, dan statusnya masih alpha. Nama, tulisan, dan logo ArtCraft adalah merek dagang dan wajib dihapus dari versi yang diubah. Pemberitahuan lisensinya wajib disertakan. Tahap U6 dimulai dengan percobaan: membangun versi web WordCraft dan membukanya di dalam aplikasi. Berkas asli tidak pernah ditimpa.
