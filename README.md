<p align="center"><img src="backend/app/static/icon.svg" width="96" alt=""></p>

<h1 align="center">ZIKer</h1>

<p align="center">Aplikasi Windows untuk mengolah PDF. Semua dokumen diproses di komputer Anda dan tidak ada yang dikirim ke internet.</p>

<p align="center"><a href="https://github.com/zeroo-crypto/ziker/releases/latest"><b>Unduh ZIKer untuk Windows</b></a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gambar/ziker-gelap.png">
  <img src="docs/gambar/ziker-terang.png" alt="ZIKer sedang menyusun ulang halaman sebuah PDF">
</picture>

- **24 alat PDF** dalam satu aplikasi: gabungkan, pisahkan, kompres, konversi, tanda tangan, sensor, dan lainnya.
- **Bekerja tanpa internet.** Tidak perlu akun.
- **Agen** yang menjalankan perintah tertulis pada semua dokumen di sebuah folder.
- Tampilan terang dan gelap.

## Memasang aplikasi

1. Unduh `ZIKer-<versi>-setup.exe` dari [halaman rilis](https://github.com/zeroo-crypto/ziker/releases/latest), lalu jalankan. Tidak perlu hak administrator dan tidak perlu Python.
2. Buka **ZIKer** dari Start Menu. Pintasan desktop bisa dipilih saat memasang.

Perlu Windows 10 versi 1809 atau lebih baru (64-bit) dan Microsoft Edge WebView2 Runtime. WebView2 sudah ada di Windows 11 dan di sebagian besar Windows 10. Jika belum ada, aplikasi memberi tahu saat dibuka.

Sebelum bernama ZIKer, aplikasi ini bernama ZEROo PDF Agent. Pemasang ZIKer mencopot versi lama itu, dan pengaturan serta log auditnya tetap dipakai.

### Peringatan "Windows melindungi PC Anda"

Program ini belum punya tanda tangan digital, jadi SmartScreen atau antivirus bisa memperingatkan. Peringatan itu berarti penerbitnya belum dikenal, bukan berarti ada virus. Lanjutkan lewat **Info selengkapnya** lalu **Tetap jalankan** hanya jika Anda tahu dari mana berkas pemasangnya berasal.

### Mencopot

Buka **Setelan Windows > Aplikasi > Aplikasi terinstal**, lalu copot ZIKer. Anda akan ditanya apakah pengaturan dan log audit ikut dihapus. Dokumen Anda tidak pernah dihapus.

## Yang bisa dilakukan

| Halaman | Isi |
|---|---|
| Halaman PDF | Gabungkan, pisahkan, putar, susun ulang, hapus, ekstrak, dan potong tepi halaman |
| Konversi | Kompres, PDF ke gambar, gambar ke PDF, OCR, Word ke PDF, PDF ke Word dan Excel, perbaiki PDF yang rusak |
| Konten | Watermark, nomor halaman, ekstrak teks, metadata, tanda tangan, isi formulir, sensor permanen, kunci dan buka kunci dengan kata sandi |
| Agen | Menjalankan perintah tertulis pada semua dokumen di sebuah folder |
| Log Audit | Catatan operasi yang pernah dijalankan |
| Pengaturan | Tampilan, berkas, privasi, mesin yang tersedia, dan informasi aplikasi (`Ctrl+,`) |

Dua program tambahan bersifat pilihan dan tidak ikut terpasang:

- **Tesseract** diperlukan agar OCR bisa membaca hasil pindai dan gambar.
- **LibreOffice** membuat hasil Word ke PDF lebih mirip aslinya. Tanpa LibreOffice, aplikasi memakai mesin bawaan yang lebih sederhana.

Yang perlu diketahui:

- **Potong Tepi** menyembunyikan bagian luarnya, bukan menghapusnya. Untuk menghapus isi rahasia, pakai **Sensor**.
- **Tanda Tangan** membubuhkan gambar, bukan tanda tangan elektronik bersertifikat.
- **PDF ke Word dan Excel** membaca susunan halaman lagi, jadi periksa hasilnya untuk tata letak yang rumit. Grafik menjadi gambar, dan hasil pindai perlu OCR dulu.
- **Isi Formulir** hanya untuk PDF yang punya kolom isian, dan tidak menjalankan hitungan otomatis di dalam formulir. Tulisan Arab belum tersambung dengan benar.

## Privasi dan keamanan

- Server aplikasi hanya menerima sambungan dari komputer ini (`127.0.0.1`), dan setiap permintaan harus membawa token sesi.
- Log audit mencatat waktu, nama alat, durasi, dan status. Isi dokumen tidak dicatat.
- Agen meminta persetujuan sebelum memindahkan atau menghapus berkas, dan tidak pernah menimpa berkas yang sudah ada. Berkas yang dihapus masuk ke Recycle Bin.
- Pengaturan, log, dan berkas sementara aplikasi ada di `%LOCALAPPDATA%\ZIKer\`.

## Untuk pengembang

Perlu Python 3.12:

```powershell
python -m pip install -r requirements.txt
```

| Perintah | Guna |
|---|---|
| `python -m desktop.main` | Membuka aplikasi desktop dari kode sumber |
| `pdf agent` | Membuka versi web di `http://localhost:8765` |
| `pdf restart` | Memulai ulang server versi web |
| `pdf agent test` | Menjalankan semua tes |

### Membuat pemasang

Perlu [Inno Setup 6](https://jrsoftware.org/isinfo.php). Skrip ini memasang PyInstaller dan pustaka lain, dengan versi di `packaging/versions.txt`, di `build\venv` saja, jadi memerlukan internet saat pertama kali dijalankan:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Hasilnya ada di folder `dist`. Nomor versi diambil dari `VERSION` di `backend/app/core/config.py`.

### Dokumen

- [Rencana produk](docs/PRD_APP_DESKTOP.md)
- [Keputusan arsitektur](docs/DECISIONS.md)
- [Spesifikasi gerak](docs/MOTION_SPEC.md)
- [Rancangan layar](design/README.md)

## Lisensi pustaka

PyMuPDF berlisensi AGPL atau komersial. Pastikan syaratnya terpenuhi sebelum membagikan aplikasi ini kepada orang lain. Font Inter memakai SIL Open Font License.
