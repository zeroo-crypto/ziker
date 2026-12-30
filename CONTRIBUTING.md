# Berkontribusi ke ZIKer

Laporan masalah, usul, dan perbaikan diterima lewat [Issues](https://github.com/zeroo-crypto/ziker/issues) dan pull request.

Jangan melampirkan dokumen pribadi. Buat PDF contoh dengan isi karangan jika masalahnya perlu ditunjukkan.

## Menyiapkan

Perlu Windows dan Python 3.12:

```powershell
python -m pip install -r requirements.txt
```

| Perintah | Guna |
|---|---|
| `python -m desktop.main` | Membuka aplikasi desktop dari kode sumber |
| `python run.py` | Membuka versi web di `http://localhost:8765` |
| `python run.py restart` | Memulai ulang server versi web |
| `python run.py test` | Menjalankan semua tes |

Jika folder proyek ada di `PATH`, perintah pendek `pdf agent`, `pdf restart`, dan `pdf agent test` juga bisa dipakai.

## Susunan folder

| Folder | Isi |
|---|---|
| `backend/app` | Mesin PDF, agen, API, dan tampilan (`static`) |
| `backend/tests` | Semua tes |
| `desktop` | Jendela Windows dan penghubungnya ke halaman |
| `packaging` | Pembuat program dan pemasang |
| `design` | Berkas desain |
| `docs` | Dokumen, gambar, dan video |

## Sebelum mengirim perubahan

1. Jalankan `python run.py test` dan pastikan semuanya lolos.
2. Baca [keputusan arsitektur](docs/DECISIONS.md). Aplikasi harus tetap bekerja tanpa internet, dan log tidak boleh memuat isi dokumen.
3. Tulis durasi dan kurva animasi hanya di `motion.css`, sesuai [spesifikasi animasi](docs/MOTION_SPEC.md).
4. Periksa `git status`. Jangan mengunggah dokumen pribadi, kunci, token, atau log.

## Membuat pemasang

Perlu [Inno Setup 6](https://jrsoftware.org/isinfo.php). Skrip ini memasang PyInstaller dan pustaka lain, dengan versi di `packaging/versions.txt`, di `build\venv` saja, jadi memerlukan internet saat pertama kali dijalankan:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Hasilnya ada di folder `dist`. Nomor versi diambil dari `VERSION` di `backend/app/core/config.py`.
