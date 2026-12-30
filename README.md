<p align="center"><img src="backend/app/static/icon.svg" width="96" alt=""></p>

<h1 align="center">ZIKer</h1>

<p align="center">
  <b>24 alat PDF dalam satu aplikasi Windows.</b><br>
  Gabungkan, kompres, tanda tangani, sensor, dan ubah dokumen tanpa mengirimnya ke internet.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/versi-0.1.0-0a7aff" alt="Versi 0.1.0">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0a7aff" alt="Windows 10 dan 11">
  <img src="https://img.shields.io/badge/bekerja-tanpa%20internet-1fa94f" alt="Bekerja tanpa internet">
</p>

<p align="center"><a href="https://github.com/zeroo-crypto/ziker/releases/latest"><b>Unduh ZIKer untuk Windows</b></a></p>

<p align="center">
  <a href="#cara-kerja">Cara kerja</a> ·
  <a href="#hasilnya">Hasilnya</a> ·
  <a href="#semua-alat">Semua alat</a> ·
  <a href="#memasang-aplikasi">Memasang</a> ·
  <a href="docs/GALERI.md">Galeri</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gambar/ziker-gelap.png">
  <img src="docs/gambar/ziker-terang.png" alt="ZIKer menampilkan enam halaman sebuah laporan yang siap disusun ulang">
</picture>

- **Dokumen tetap di komputer Anda.** Tidak ada unggahan dan tidak perlu akun.
- **Hasil terlihat sebelum disimpan.** Halaman, tanda tangan, dan bagian yang disensor tampil langsung di layar.
- **Satu perintah untuk satu folder.** Agen menyusun langkahnya, lalu menunggu Anda menjalankannya.

## Cara kerja

**1. Letakkan berkasnya. 2. Atur. 3. Simpan.** Semua alat memakai urutan yang sama.

![Tiga PDF diletakkan ke jendela, urutannya diubah, lalu digabungkan](docs/video/gabungkan.webp)

### Geser halaman ke urutan baru

![Dua halaman laporan digeser ke tempat lain, lalu urutan barunya disimpan](docs/video/susun-ulang.webp)

### Gambar tanda tangan, lalu letakkan di halaman

![Tanda tangan digambar dengan kursor, muncul di surat, lalu digeser ke tempatnya](docs/video/tanda-tangan.webp)

### Beri satu perintah untuk semua dokumen di folder

Tulis perintahnya, periksa rencananya, lalu jalankan. Di contoh ini, empat PDF digabungkan dan dikompres.

![Agen menyusun rencana tiga langkah dan mencentangnya satu per satu](docs/video/agen.webp)

Video lain, termasuk mode gelap dan perpindahan halaman, ada di [galeri](docs/GALERI.md).

## Hasilnya

Gambar berikut dibuat dari berkas yang disimpan ZIKer. Semua nama dan angka di dalamnya karangan.

**Sensor** menghapus teksnya dari berkas, bukan hanya menutupinya dengan kotak hitam.

![Surat sebelum dan sesudah nama, NIK, dan nomor telepon disensor](docs/gambar/hasil-sensor.png)

**Tanda tangan** menyatu dengan halaman.

![Surat sebelum dan sesudah ditandatangani](docs/gambar/hasil-tanda-tangan.png)

**PDF ke Excel** mengubah tabel menjadi sel. Angkanya langsung bisa dihitung.

![Halaman PDF ke Excel setelah satu tabel diambil](docs/gambar/pdf-ke-excel.png)

## Semua alat

| Halaman PDF | Konversi | Konten |
|---|---|---|
| Gabungkan PDF | Kompres PDF | Watermark |
| Pisahkan PDF | PDF ke gambar | Nomor halaman |
| Putar halaman | Gambar ke PDF | Metadata |
| Susun ulang halaman | OCR lokal | Ekstrak teks |
| Hapus halaman | Word ke PDF | Tanda tangan |
| Ekstrak halaman | PDF ke Word | Isi formulir |
| Potong tepi | PDF ke Excel | Sensor permanen |
| | Perbaiki PDF | Kunci PDF |
| | | Buka kunci PDF |

Ada juga **Agen** untuk satu folder sekaligus, **Log Audit** yang mencatat operasi tanpa isi dokumen, dan **Pengaturan** untuk tampilan dan gerakan.

<details>
<summary><b>Yang perlu diketahui sebelum memakai</b></summary>

- **OCR** memerlukan Tesseract, yang dipasang terpisah.
- **Word ke PDF** lebih mirip aslinya jika LibreOffice terpasang. Tanpa itu, aplikasi memakai mesin bawaan yang lebih sederhana.
- **Potong Tepi** menyembunyikan bagian luarnya, bukan menghapusnya. Untuk menghapus isi rahasia, pakai **Sensor**.
- **Tanda Tangan** membubuhkan gambar, bukan tanda tangan elektronik bersertifikat.
- **PDF ke Word dan Excel** membaca susunan halaman lagi, jadi periksa hasilnya untuk tata letak yang rumit. Grafik menjadi gambar, dan hasil pindai perlu OCR dulu.
- **Isi Formulir** hanya untuk PDF yang punya kolom isian, dan tidak menjalankan hitungan otomatis di dalam formulir. Tulisan Arab belum tersambung dengan benar.

</details>

## Memasang aplikasi

1. Unduh `ZIKer-<versi>-setup.exe` dari [halaman rilis](https://github.com/zeroo-crypto/ziker/releases/latest), lalu jalankan. Tidak perlu hak administrator dan tidak perlu Python.
2. Buka **ZIKer** dari Start Menu. Pintasan desktop bisa dipilih saat memasang.

Perlu Windows 10 versi 1809 atau lebih baru (64-bit) dan Microsoft Edge WebView2 Runtime. WebView2 sudah ada di Windows 11 dan di sebagian besar Windows 10. Jika belum ada, aplikasi memberi tahu saat dibuka.

<details>
<summary><b>Muncul peringatan "Windows melindungi PC Anda"</b></summary>

Program ini belum punya tanda tangan digital, jadi SmartScreen atau antivirus bisa memperingatkan. Peringatan itu berarti penerbitnya belum dikenal, bukan berarti ada virus. Lanjutkan lewat **Info selengkapnya** lalu **Tetap jalankan** hanya jika Anda tahu dari mana berkas pemasangnya berasal. Kode SHA-256 untuk mencocokkan berkasnya ada di halaman rilis.

</details>

<details>
<summary><b>Mencopot, atau beralih dari ZEROo PDF Agent</b></summary>

Buka **Setelan Windows > Aplikasi > Aplikasi terinstal**, lalu copot ZIKer. Anda akan ditanya apakah pengaturan dan log audit ikut dihapus. Dokumen Anda tidak pernah dihapus.

Sebelum bernama ZIKer, aplikasi ini bernama ZEROo PDF Agent. Pemasang ZIKer mencopot versi lama itu, dan pengaturan serta log auditnya tetap dipakai.

</details>

## Privasi dan keamanan

- Server aplikasi hanya menerima sambungan dari komputer ini (`127.0.0.1`), dan setiap permintaan harus membawa token sesi.
- Log audit mencatat waktu, nama alat, durasi, dan status. Isi dokumen tidak dicatat.
- Agen meminta persetujuan sebelum memindahkan atau menghapus berkas, dan tidak pernah menimpa berkas yang sudah ada. Berkas yang dihapus masuk ke Recycle Bin.
- Pengaturan, log, dan berkas sementara aplikasi ada di `%LOCALAPPDATA%\ZIKer\`.

Menemukan celah keamanan? Baca [SECURITY.md](SECURITY.md).

## Untuk pengembang

Perlu Windows dan Python 3.12:

```powershell
python -m pip install -r requirements.txt
python -m desktop.main
```

Backend memakai FastAPI dan PyMuPDF, dan jendelanya memakai pywebview. Cara menjalankan tes, membuat pemasang, dan mengirim perubahan ada di [CONTRIBUTING.md](CONTRIBUTING.md). Dokumen rancangan ada di [docs](docs/README.md), dan riwayat versi ada di [CHANGELOG.md](CHANGELOG.md).

## Lisensi

Lisensi untuk kode ZIKer belum ditetapkan. PyMuPDF, mesin PDF yang dipakai ZIKer, berlisensi AGPL atau komersial. Pastikan syaratnya terpenuhi sebelum membagikan aplikasi ini kepada orang lain. Font Inter memakai [SIL Open Font License](backend/app/static/fonts/LICENSE-Inter.txt).
