# Spesifikasi animasi PDF Agent

Pasangan dari `docs/PRD_APP_DESKTOP.md`. Setiap animasi punya kode. Sebuah kode selesai jika gerak masuk, gerak keluar, dan mode gerak dikurangi sudah diperiksa di layar.

Kolom **Status** menunjukkan keadaan kode saat audit 26 Desember 2026:
**Ada** = sudah sesuai. **Ubah** = ada, tetapi perlu disempurnakan. **Baru** = belum ada.

> Sejak T3 aplikasi tidak punya wallpaper (PRD KT2). Bagian wallpaper pada L1, L4, dan W8 tidak berlaku dan disesuaikan di T4.

## 1. Tiga jenis gerakan

| Jenis | Dipakai saat | Rasa |
|---|---|---|
| **Geser** | Sesuatu datang, pergi, atau berpindah tempat | Cepat di awal, berhenti lembut. Arahnya menjelaskan asal dan tujuan |
| **Ketuk** | Pengguna menekan sesuatu | Langsung mengecil saat ditekan, melenting sedikit saat dilepas |
| **Santai** | Kursor berada di atas elemen | Pelan dan kecil. Bergerak satu kali, lalu diam. Kembali lebih pelan daripada saat mulai |

Aturan umum:

1. Umpan balik ketuk dimulai pada `pointerdown`, bukan `click`.
2. Gerak keluar lebih cepat daripada gerak masuk, kecuali jenis Santai.
3. Setiap animasi bisa disela dan melanjutkan dari posisi saat itu. Tidak boleh melompat.
4. Santai tidak pernah berulang terus-menerus. Animasi berulang hanya untuk proses yang sedang berjalan.
5. Animasi tidak menunda pekerjaan. Permintaan ke server dikirim saat ditekan, bukan setelah animasi selesai.
6. Santai hanya aktif pada `@media (hover: hover) and (pointer: fine)`.

## 2. Token

Taruh di `motion.css`. Jangan menulis durasi atau kurva langsung di komponen.

```css
:root {
  /* Ketuk */
  --m-press: 90ms;
  --m-release: 240ms;
  /* Geser */
  --m-quick: 140ms;
  --m-base: 240ms;
  --m-slide: 320ms;
  --m-window: 380ms;
  /* Santai */
  --m-calm-in: 420ms;
  --m-calm-out: 560ms;
  --m-calm-delay: 40ms;

  --e-out: cubic-bezier(.22, 1, .36, 1);
  --e-in: cubic-bezier(.5, 0, .75, 0);
  --e-inout: cubic-bezier(.65, 0, .35, 1);
  --e-calm: cubic-bezier(.33, 0, .2, 1);
  --e-spring: cubic-bezier(.34, 1.3, .64, 1);
}
```

Batas gerak Santai: geser paling jauh 3 px, putar paling besar 6°, skala paling besar 1,04. Ikon Dock boleh lebih karena ukurannya besar.

## 3. Pembantu di `motion.js`

| Fungsi | Tugas |
|---|---|
| `press(el)` | Memasang kelas `is-pressed` pada `pointerdown`, melepasnya pada `pointerup`, `pointercancel`, atau `pointerleave`. Mendukung Enter dan Spasi |
| `calm(el)` | Memutar animasi Santai satu kali saat kursor masuk. Menunggu putaran selesai sebelum kembali |
| `collapse(el)` | Menutup tinggi dan memudarkan, lalu menghapus elemen dari DOM. Mengembalikan Promise |
| `expand(el)` | Kebalikan `collapse` |
| `flip(container, ubah)` | Mencatat posisi, menjalankan `ubah()`, lalu menggeser elemen dari posisi lama |
| `swap(el, isiBaru)` | Mengganti teks atau ikon dengan pudar silang tanpa mengubah lebar |
| `reduced()` | Bernilai benar jika sistem atau pengaturan aplikasi meminta gerak dikurangi |

Pasang `press` lewat delegasi pada `document` untuk semua `button`, `[role=menuitem]`, `.dropzone`, dan `.popup`, supaya elemen yang dibuat belakangan ikut tercakup.

## 4. Daftar animasi

### L. Aplikasi dan desktop

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| L1 | Aplikasi dibuka | Geser | Wallpaper memudar masuk, bilah menu turun 28 px, Dock naik 90 px, lalu panel masuk dengan skala 0,96 ke 1. Jeda antarbagian 60 ms | `slide`, `e-out` | Baru |
| L2 | Aplikasi ditutup | Geser | Seluruh isi mengecil ke 0,98 dan memudar | `quick`, `e-in` | Baru |
| L3 | Ganti mode terang/gelap | Geser | Pudar silang seluruh layar. Tidak ada elemen yang berubah warna sendiri-sendiri | `slide` | Ubah: sekarang langsung |
| L4 | Wallpaper | Santai | Bidang warna bergeser paling jauh 8 px mengikuti kursor. Berhenti saat aplikasi tidak aktif | `calm-out` | Baru |
| L5 | Bilah menu ditarik untuk menggeser jendela | Ketuk | Kursor berubah. Isi tidak bergerak sendiri dan blur tidak dihitung ulang | — | Baru |

### W. Halaman dan tombol jendela

Urutan halaman mengikuti Dock: Halaman PDF, Konversi, Konten, Agen, Log Audit, Status Sistem.

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| W1 | Pindah ke halaman di kanan | Geser | Halaman lama bergeser 12% ke kiri dan memudar. Halaman baru masuk dari kanan sejauh 24% | `window`, `e-out` | Baru |
| W2 | Pindah ke halaman di kiri | Geser | Kebalikan W1 | `window`, `e-out` | Baru |
| W3 | Pindah melompati beberapa halaman | Geser | Tetap satu gerakan W1 atau W2. Halaman di antaranya tidak ditampilkan | `window` | Baru |
| W4 | Pindah lagi sebelum selesai | Geser | Berbelok dari posisi saat itu ke halaman terakhir yang dipilih | `window` | Baru |
| W5 | Bilah sisi antarhalaman alat | Geser | Bingkai panel diam. Daftar alat bergeser dan memudar, masuk berurutan dengan jeda 20 ms | `slide`, `e-out` | Baru |
| W6 | Usap dua jari ke samping di touchpad | Geser | Halaman mengikuti jari. Lepas setelah 30% lebar untuk pindah, kurang dari itu kembali | `base`, `e-out` | Baru |
| W7 | Pindah lewat pencarian atau Spotlight | Geser | W1 atau W2, lalu sorotan alat (S1) meluncur ke tujuan | `window` | Baru |
| W8 | Aplikasi kehilangan fokus | Geser | Tombol jendela memudar menjadi abu, wallpaper meredup 6% | `base` | Ubah: sekarang langsung |
| W9 | Tombol jendela | Santai | Simbol ×, −, + memudar masuk pada ketiganya sekaligus | `quick` | Ada |
| W10 | Tombol jendela | Ketuk | Menggelap 15% saat ditekan | `press` | Baru |
| W11 | Jendela dimaksimalkan atau diubah ukurannya | Geser | Tata letak mengikuti ukuran langsung. Tidak ada animasi buatan yang tertinggal di belakang tepi jendela | — | Baru |

### D. Dock

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| D1 | Kursor di atas Dock | Santai | Ikon membesar sampai 1,55 mengikuti jarak kursor. Dock melebar mulus | mengikuti kursor | Ubah: memakai `width/height`, ganti ke `transform` |
| D2 | Kursor meninggalkan Dock | Santai | Semua ikon kembali bersamaan | `calm-out`, `e-calm` | Ubah: 160 ms, terlalu cepat |
| D3 | Label nama | Santai | Naik 4 px dan memudar masuk. Berpindah antarikon tanpa jeda | `quick` | Ubah: sekarang langsung muncul |
| D4 | Ikon ditekan | Ketuk | Menggelap dan skala 0,94 | `press`, `release` | Ubah: hanya menggelap |
| D5 | Halaman dipilih | Ketuk | Ikon memantul 14 px lalu 5 px, bersamaan dengan W1 atau W2 | 380 ms + 240 ms | Ubah: dua pantulan sama tinggi |
| D6 | Titik halaman aktif | Geser | Titik **meluncur** dari ikon lama ke ikon baru, memanjang di tengah jalan | `slide`, `e-spring` | Ubah: hanya memudar |
| D7 | Halaman PDF | Santai | Dua lembar kertas mengembang seperti kipas | `calm-in/out` | Ubah: memakai ikon Kotak Alat |
| D8 | Agen | Santai | Bintang berputar 90°, dua titik berdenyut sekali | `calm-in/out` | Ubah: titik diam |
| D9 | Log Audit | Santai | Jarum jam berputar satu putaran | 900 ms, `e-calm` | Ada |
| D10 | Status Sistem | Santai | Jarum naik, melewati sasaran sedikit, lalu menetap | `calm-in/out`, `e-spring` | Ubah: tanpa lewatan |
| D11 | Cari alat | Santai | Kaca pembesar miring dan bergeser membentuk busur kecil | `calm-in/out` | Ubah: hanya miring |
| D12 | Konversi | Santai | Dua panah berputar setengah lingkaran mengelilingi lembar | `calm-in/out` | Baru |
| D13 | Konten | Santai | Pena menulis satu garis pendek pada lembar | `calm-in/out` | Baru |
| D14 | Proses berjalan di halaman lain | berulang | Garis kemajuan tipis di bawah ikon. Saat selesai, ikon memantul sekali | 1.000 ms | Baru |

### M. Bilah menu dan Pusat kontrol

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| M1 | Menu dibuka | Geser | Muncul langsung saat ditekan, turun 4 px | 80 ms | Ubah: tanpa geser |
| M2 | Menu ditutup | Geser | Memudar | `quick` | Ada |
| M3 | Berpindah antarmenu | Geser | Isi berganti langsung tanpa menutup dulu | 0 ms | Ada |
| M4 | Item menu disorot | Santai | Sorotan langsung pindah. Tanpa jeda, agar terasa akurat | 0 ms | Ada |
| M5 | Item menu dipilih | Ketuk | Sorotan berkedip sekali, lalu menu menutup | 60 ms × 2 | Baru |
| M6 | Judul menu dan ikon kanan | Santai, Ketuk | Latar memudar masuk, menebal saat ditekan | `quick`, `press` | Ubah: sekarang langsung |
| M7 | Pusat kontrol dibuka | Geser | Turun 10 px, skala 0,96 ke 1 dari ikonnya | `slide`, `e-spring` | Ada |
| M8 | Pusat kontrol ditutup | Geser | Naik 6 px dan memudar | `quick`, `e-in` | Ubah |
| M9 | Ubin Pusat kontrol | Santai | Terang 4%, ikon skala 1,04 | `calm-in/out` | Baru |
| M10 | Ubin diaktifkan | Ketuk | Skala 0,97. Warna ikon terisi dari tengah. Teks Nyala/Mati berganti dengan `swap` | `release`, `e-spring` | Ubah |
| M11 | Pergantian menit pada jam | Geser | Angka lama naik, angka baru masuk dari bawah | `base` | Baru |

### S. Bilah sisi dan bilah alat

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| S1 | Pilihan alat berpindah | Geser | Satu sorotan biru **meluncur** ke alat baru, bukan hilang lalu muncul | `base`, `e-out` | Baru |
| S2 | Alat disorot kursor | Santai | Latar memudar masuk. Glif bergerak satu kali (bagian 5) | `calm-in/out` | Ubah: latar langsung muncul |
| S3 | Alat ditekan | Ketuk | Skala 0,985 | `press`, `release` | Baru |
| S4 | Kolom cari difokuskan | Geser | Cincin fokus mengembang. Ikon bergeser 1 px | `quick` | Baru |
| S5 | Hasil pencarian menyaring daftar | Geser | Yang tidak cocok menutup, sisanya naik dengan `flip`. Hasil dari halaman lain masuk di bawahnya dengan nama halaman | `base` | Baru |
| S6 | Tidak ada hasil (E10) | Geser | Teks memudar masuk setelah daftar menutup | `base` | Baru |
| S7 | Alat terakhir dipulihkan saat kembali ke halaman | Geser | Sorotan sudah berada di alat itu saat halaman masuk. Tidak meluncur dari atas | — | Baru |
| S8 | Tampilan daftar ke ikon | Geser | Setiap alat berpindah dari baris ke kisi dengan `flip` | `slide`, `e-inout` | Ubah: hanya lebar panel |
| S9 | Inspektor dibuka/ditutup | Geser | Bergeser dari kanan. Isi tengah menyesuaikan setelahnya | `slide`, `e-inout` | Ubah: menganimasikan `margin` |
| S10 | Tombol inspektor dan muat ulang | Santai, Ketuk | Latar memudar masuk, skala 0,94 saat ditekan | `quick`, `press` | Ubah |
| S11 | Muat ulang ditekan | Ketuk | Ikon berputar sampai data datang, berhenti di posisi tegak | 700 ms per putaran | Ubah: selalu satu putaran |
| S12 | Judul bilah alat berganti | Geser | `swap`: lama naik keluar, baru masuk dari bawah | `quick` | Baru |

### P. Panel alat dan berkas

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| P1 | Berpindah alat | Geser | Panel baru masuk 16 px dari bawah jika alatnya di bawah, dari atas jika di atas. Panel lama memudar | `base`, `e-out` | Baru |
| P2 | Ikon kepala panel | Santai | Glif bergerak satu kali saat alat dibuka dan saat disorot | bagian 5 | Ada |
| P3 | Area pilih berkas | Santai | Garis tepi berubah biru, tombol + skala 1,04 | `calm-in/out` | Ubah: skala 1,12 terlalu besar |
| P4 | Area pilih berkas | Ketuk | Skala 0,99, tombol + skala 0,92 | `press`, `release` | Baru |
| P5 | Berkas ditarik ke atas halaman alat | Geser | Latar menjadi biru muda, garis putus-putus berjalan pelan, tombol + turun menyambut | `base` | Ubah: garis diam |
| P6 | Berkas dilepas dan diterima | Geser | Ikon dokumen mendarat dari titik lepas ke baris berkas | `slide`, `e-out` | Baru |
| P7 | Berkas ditolak | Geser | Area bergeser kiri-kanan 6 px dua kali. Alasan muncul di bawahnya | 320 ms | Baru |
| P8 | Berkas ditambahkan | Geser | Baris mengembang tingginya dan memudar masuk. Jeda antarbaris 40 ms, paling banyak 6 | `base` | Ubah: tinggi melompat |
| P9 | **Berkas dihapus** | Geser | Baris bergeser 24 px ke kiri, memudar, lalu tingginya menutup. Baris lain naik dengan `flip` | `base`, `e-in` lalu `e-out` | Baru: sekarang langsung hilang |
| P10 | **Berkas terakhir dihapus** | Geser | P9, lalu daftar menutup, tombol aksi memudar ke tidak aktif, inspektor kembali kosong (I2) | `base` | Baru |
| P11 | Kosongkan Daftar | Geser | Semua baris keluar berurutan dari bawah, jeda 30 ms, total paling lama 300 ms | `quick` | Baru |
| P12 | Urutan berkas naik/turun | Geser | Dua baris bertukar tempat. Yang dipindah berada di atas | `base`, `e-inout` | Baru |
| P13 | Tombol kecil di baris berkas | Santai, Ketuk | Latar memudar masuk, skala 0,9 saat ditekan | `quick`, `press` | Ubah |
| P14 | Baris berkas | Santai | Latar terang 3%, ikon dokumen miring 2° | `calm-in/out` | Baru |
| P15 | Petunjuk dan kolom tambahan | Geser | `expand` dan `collapse` | `base` | Baru |
| P16 | Thumbnail halaman muncul | Geser | Memudar masuk berurutan, jeda 20 ms, paling banyak 12 | `base` | Baru |
| P17 | Halaman ditandai hapus | Ketuk | Skala 0,96, meredup ke 40%, tanda silang tergambar | `release` | Baru |
| P18 | Halaman batal ditandai | Ketuk | Kebalikan P17 | `quick` | Baru |
| P19 | Halaman digeser untuk disusun | Geser | Terangkat skala 1,04 dengan bayangan. Halaman lain memberi tempat dengan `flip` | `base` | Baru |
| P20 | Halaman | Santai | Naik 2 px | `calm-in/out` | Baru |

### F. Formulir dan tombol

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| F1 | Kolom teks difokuskan | Geser | Cincin biru mengembang dari 0 ke 3 px | `quick` | Ubah: sekarang langsung |
| F2 | Isian tidak valid | Geser | Kolom bergeser 4 px dua kali, tepi merah, alasan mengembang di bawahnya | 280 ms | Baru |
| F3 | Menu pilihan (`select`) | Santai, Ketuk | Latar terang, panah bergeser 1 px saat ditekan | `quick`, `press` | Baru |
| F4 | Kontrol segmen sudut putar | Geser | Kapsul putih **meluncur** di bawah pilihan | `base`, `e-out` | Ubah: hanya berganti warna |
| F5 | Chip format nomor | Santai, Ketuk | Warna memudar masuk, skala 0,96. Nilai kolom berganti dengan `swap` | `calm-in/out`, `press` | Ubah |
| F6 | Tombol utama | Santai | Terang 7% | `calm-in/out` | Ubah: 120 ms |
| F7 | Semua tombol | Ketuk | Skala 0,97 saat ditekan, melenting saat dilepas | `press`, `release` | Ubah: tanpa lentingan |
| F8 | Tombol menjadi aktif | Geser | Warna memudar dari abu ke biru | `base` | Baru |
| F9 | Memproses | berulang | Teks berganti dengan `swap`, lingkaran kemajuan tampil. Lebar tetap | 900 ms per putaran | Baru: hanya teks berganti |
| F10 | Berhasil | Geser | Lingkaran menjadi tanda centang yang tergambar, bertahan 1,2 detik, lalu kembali | `slide` | Baru |
| F11 | Gagal | Geser | Tombol kembali siap, notifikasi gagal muncul (N4) | `base` | Baru |
| F12 | Salin Teks | Ketuk | Teks berganti "Tersalin" dengan centang selama 1,5 detik | `quick` | Baru |
| F13 | Kotak hasil teks | Geser | `expand`, lalu teks memudar masuk | `slide` | Baru |

### I. Inspektor

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| I1 | Pratinjau berganti | Geser | Lembar baru masuk dari kanan di atas yang lama | `slide`, `e-out` | Baru |
| I2 | Kembali kosong | Geser | Lembar jatuh 12 px dan memudar, kertas kosong muncul | `base` | Baru |
| I3 | Pratinjau dimuat | berulang | Kilau pelan pada garis kertas | 1.400 ms | Baru |
| I4 | Nilai informasi | Geser | `swap` per baris, jeda 25 ms | `quick` | Baru |
| I5 | Putar halaman | Geser | Kertas berputar lewat arah terdekat dan melenting sedikit. Angka derajat ikut berganti | 550 ms, `e-spring` | Ubah: 270° memutar jauh |
| I6 | Watermark | Geser | Teks, opasitas, dan ukuran berubah mulus saat diketik | `quick` | Ubah: ukuran belum ikut |
| I7 | Nomor halaman | Geser | Contoh nomor berganti dengan `swap` | `quick` | Baru |
| I8 | Kertas pratinjau | Santai | Miring paling besar 4° mengikuti kursor, bayangan bergeser | `calm-in/out` | Baru |

### G. Agen

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| G1 | Contoh perintah | Santai | Latar memudar masuk, bintang berputar 45° | `calm-in/out` | Ubah: latar langsung, bintang diam |
| G2 | Contoh perintah dipilih | Ketuk | Skala 0,985, kolom instruksi terisi dengan `swap` | `press`, `base` | Baru |
| G3 | Keadaan kosong (E8) | Santai | Ikon Agen bergerak seperti D8 saat disorot | `calm-in/out` | Baru |
| G4 | Rencana disusun | Geser | Keadaan kosong memudar, langkah masuk berurutan, jeda 60 ms, paling banyak 8 | `slide` | Ubah: hanya 4 langkah pertama berjeda |
| G5 | Langkah berjalan | berulang | Nomor berdenyut, garis kemajuan terisi | 1.000 ms | Ubah: hanya langkah pertama |
| G6 | Langkah selesai | Geser | Nomor menjadi centang tergambar, warna hijau, lalu langkah berikutnya mulai | `base` | Ubah: berubah serentak |
| G7 | Langkah gagal | Geser | Nomor menjadi silang, baris bergeser 4 px dua kali, alasan mengembang | 280 ms | Ubah: hanya warna |
| G8 | Kartu hasil | Geser | `expand` lalu memudar masuk | `slide` | Ubah |
| G9 | Hapus rencana | Geser | Langkah keluar berurutan, keadaan kosong kembali | `quick` | Baru |
| G10 | Langkah | Santai | Latar terang 3% | `calm-in/out` | Baru |

### A. Log Audit dan Status Sistem

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| A1 | Keadaan kosong (E9) | Geser | Ikon jam memudar masuk, jarumnya berputar sekali | `slide` | Baru |
| A2 | Ikon keadaan kosong | Santai | Jarum berputar sekali saat disorot | 900 ms | Baru |
| A3 | Catatan pertama masuk | Geser | Keadaan kosong memudar, kepala tabel turun, baris masuk | `slide` | Baru |
| A4 | Catatan baru | Geser | Baris mengembang di paling atas dengan sorotan biru yang memudar 1,2 detik | `base` | Baru |
| A5 | Baris | Santai | Latar memudar masuk | `calm-in/out` | Baru |
| A6 | Log dikosongkan | Geser | Baris memudar dari bawah, total paling lama 300 ms, lalu A1 | `quick` | Baru |
| A7 | Data dimuat | berulang | Baris rangka berkilau. Hanya tampil jika lebih dari 200 ms | 1.400 ms | Baru |
| A8 | Status Sistem dibuka | Geser | Baris masuk berurutan, jeda 30 ms | `base` | Baru |
| A9 | Lencana status berubah | Ketuk | Skala 0,9 ke 1 dengan warna baru | `base`, `e-spring` | Baru |

### N. Spotlight, dialog, dan notifikasi

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| N1 | Spotlight dibuka | Geser | Skala 0,96 ke 1, turun 8 px | `base`, `e-spring` | Ubah: hanya skala |
| N2 | Spotlight ditutup | Geser | Skala ke 0,98 dan memudar | `quick`, `e-in` | Baru: sekarang langsung hilang |
| N3 | Pilihan Spotlight berpindah | Geser | Sorotan meluncur. Tinggi kotak mengikuti jumlah hasil | 100 ms | Baru |
| N4 | Notifikasi masuk | Geser | Dari kanan, melenting sedikit. Notifikasi lama turun dengan `flip` | 500 ms, `e-spring` | Ubah: yang lama melompat |
| N5 | Notifikasi keluar | Geser | Ke kanan, sisanya naik | 280 ms, `e-in` | Ubah: sisanya melompat |
| N6 | Notifikasi | Santai | Hitungan mundur berhenti, tombol tutup memudar masuk | `calm-in` | Baru |
| N7 | Notifikasi digeser dengan kursor | Geser | Mengikuti kursor. Lepas setelah 80 px untuk menutup, kurang dari itu kembali | `base` | Baru |
| N8 | Dialog dibuka | Geser | Latar meredup, kotak skala 0,92 ke 1 | `slide`, `e-spring` | Ubah: latar langsung gelap |
| N9 | Dialog ditutup | Geser | Skala ke 0,97 dan memudar bersama latar | `quick`, `e-in` | Baru: sekarang langsung hilang |
| N10 | Klik di luar dialog konfirmasi | Ketuk | Kotak berdenyut 1,02 sekali. Dialog tidak tertutup | `base` | Baru |
| N11 | Ikon dialog | Geser | Panah simpan turun sekali. Tanda seru bergoyang sekali | 500 ms | Baru |

### K. Keyboard dan gulir

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| K1 | Cincin fokus keyboard | Geser | Muncul langsung agar mudah diikuti | 0 ms | Ada |
| K2 | Enter atau Spasi pada tombol | Ketuk | Sama dengan F7 | `press`, `release` | Baru |
| K3 | Bilah gulir | Santai | Muncul saat menggulir, melebar saat disorot, memudar setelah 1 detik | `calm-in/out` | Baru |
| K4 | Tepi daftar yang bisa digulir | Geser | Garis halus muncul di atas saat isi tergulir | `quick` | Baru |

## 5. Gerakan glif 15 alat

Dipakai oleh S2 dan P2. Satu putaran memakai 600 ms dengan `--e-calm`, lalu diam. Kursor yang keluar lebih awal tidak memotong putaran. Glif pada bilah sisi baru mulai setelah kursor diam 40 ms, supaya daftar tidak ramai saat dilewati.

| Alat | Gerakan | Status |
|---|---|---|
| Gabungkan PDF | Dua jalur merapat ke tengah, lalu panah maju | Ada |
| Pisahkan PDF | Dua cabang menjauh | Ada |
| Kompres PDF | Dua panah menekan garis tengah, garis memendek sedikit | Ubah: garis diam |
| Putar Halaman | Panah berputar satu putaran, melewati sasaran 8° lalu kembali | Ubah: tanpa lewatan |
| Susun Ulang Halaman | Panah naik dan turun bergantian | Ada |
| Hapus Halaman | Tanda minus menebal, lembar turun 1 px | Ubah: hanya minus |
| Ekstrak Halaman | Panah keluar ke kanan atas, lalu kembali | Ada |
| Watermark | Tetes jatuh dan memantul kecil | Ada |
| Nomor Halaman | Garis tegak dan mendatar bergeser berlawanan | Ada |
| Metadata | Label berayun dari lubangnya | Ubah: berayun dari tengah |
| PDF ke Gambar | Gunung naik, matahari terbit sesudahnya | Ada |
| Gambar ke PDF | Gambar mengecil masuk ke lembar | Ubah: hanya membesar |
| Ekstrak Teks | Huruf T tergambar dari atas ke bawah | Ubah: hanya bergeser |
| OCR Lokal | Garis pindai turun dari atas ke bawah bingkai | Ubah: baris teks yang bergerak |
| Word ke PDF | Huruf W tergambar ulang | Ubah: hanya membesar |

## 6. Mode gerak dikurangi

Aktif jika Windows mematikan "Efek animasi" atau pengguna memilihnya di Pusat kontrol (tambahkan ubin **Kurangi gerakan**).

| Jenis | Pengganti |
|---|---|
| Geser | Pudar 120 ms tanpa perpindahan |
| Ketuk | Perubahan warna saja |
| Santai | Tidak bergerak. Warna sorotan tetap ada |
| Berulang | Teks status. Lingkaran kemajuan diganti titik yang memudar |
| Pantulan Dock, pembesaran Dock, L4, W6, I8 | Dimatikan. W1 dan W2 menjadi pudar |

Aturan sekarang memotong semua durasi menjadi 0,01 ms. Ganti dengan tabel ini, karena perubahan yang terlalu mendadak menyulitkan pengguna memahami apa yang berubah.

## 7. Batas kinerja

1. Animasikan hanya `transform`, `opacity`, `clip-path`, dan `filter` pada elemen kecil. Untuk tinggi, pakai `flip` atau `grid-template-rows`.
2. Jangan mengubah nilai `backdrop-filter` selama animasi. Paling banyak 4 permukaan kaca terlihat bersamaan. Halaman yang tidak tampil memakai `display: none` setelah animasinya selesai.
3. Pasang `will-change` saat animasi mulai dan lepas saat selesai. Sekarang terpasang permanen di `.window`, yang nanti menjadi halaman.
4. Pembesaran Dock dan L4 dihitung sekali per bingkai lewat `requestAnimationFrame`.
5. Hentikan semua animasi berulang saat aplikasi diperkecil.
6. Uji dengan panel Performance selama 10 detik pada W1, D1, dan S8. Tidak boleh ada tugas di atas 50 ms.

## 8. Daftar periksa tahap T4

Untuk setiap kode, periksa:

- [ ] Gerak masuk dan keluar sama-sama ada.
- [ ] Menekan berulang dengan cepat tidak menumpuk atau melompat.
- [ ] Berfungsi pada mode terang dan gelap.
- [ ] Berfungsi dengan keyboard.
- [ ] Mode gerak dikurangi mengikuti bagian 6.
- [ ] Durasi dan kurva berasal dari token.

Animasi baru yang ditambahkan di luar daftar ini harus diberi kode dan dicatat di sini.
