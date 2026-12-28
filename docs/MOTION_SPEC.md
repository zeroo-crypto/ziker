# Spesifikasi animasi PDF Agent

Pasangan dari `docs/PRD_APP_DESKTOP.md`. Setiap animasi punya kode. Sebuah kode selesai jika gerak masuk, gerak keluar, dan mode gerak dikurangi sudah diperiksa di layar.

Kolom **Status** menunjukkan keadaan setelah tahap U5 (28 Desember 2026):
**Selesai** = sesuai spesifikasi dan sudah diperiksa. **Disesuaikan** = selesai, dengan perubahan yang tertulis di kolom Gerakan. **Tidak berlaku** = elemennya sudah tidak ada.

Penyesuaian terbanyak berasal dari susunan satu jendela (PRD KT2): tidak ada wallpaper, dan bilah bawah menempel di dalam jendela setinggi 72 px. Hasil pemeriksaan tiap kode ada di bagian 8.

## 1. Tiga jenis gerakan

| Jenis | Dipakai saat | Rasa |
|---|---|---|
| **Geser** | Sesuatu datang, pergi, atau berpindah tempat | Cepat di awal, berhenti lembut. Arahnya menjelaskan asal dan tujuan |
| **Ketuk** | Pengguna menekan sesuatu | Langsung mengecil dengan jelas saat ditekan, melenting saat dilepas |
| **Santai** | Kursor berada di atas elemen | Menjawab seketika dan kecil. Bergerak satu kali, lalu diam. Kembali lebih pelan daripada saat mulai |

Aturan umum:

1. Umpan balik ketuk dimulai pada `pointerdown`, bukan `click`.
2. Gerak keluar lebih cepat daripada gerak masuk, kecuali jenis Santai.
3. Setiap animasi bisa disela dan melanjutkan dari posisi **dan laju** saat itu. Tidak boleh melompat atau berhenti dulu. Laju jari saat dilepas juga diteruskan.
4. Santai tidak pernah berulang terus-menerus. Animasi berulang hanya untuk proses yang sedang berjalan.
5. Animasi tidak menunda pekerjaan. Permintaan ke server dikirim saat ditekan, bukan setelah animasi selesai.
6. Santai hanya aktif pada `@media (hover: hover) and (pointer: fine)`.

## 2. Token

Semua token ada di `motion.css`. Durasi dan kurva tidak boleh ditulis di tempat lain; `backend/tests/test_motion.py` menjaganya. `motion.js` membaca nilainya lewat `ms()` dan `curve()`.

```css
:root {
  /* Ketuk */
  --m-press: 90ms;
  --m-release: 420ms;
  /* Geser */
  --m-quick: 140ms;
  --m-base: 260ms;
  --m-slide: 480ms;
  --m-window: 600ms;
  /* Santai */
  --m-calm-in: 180ms;
  --m-calm-out: 380ms;
  --m-calm-delay: 40ms;
  --m-glyph: 600ms;       /* bagian 5 */
  --m-hand: 900ms;        /* D9, A1, A2 */
  /* Satu keperluan */
  --m-menu: 80ms;         /* M1 */
  --m-blink: 60ms;        /* M5 */
  --m-spot: 100ms;        /* N3 */
  --m-shake: 320ms;       /* P7 */
  --m-nudge: 280ms;       /* F2, G7 */
  --m-paper: 650ms;       /* I5 */
  --m-toast: 620ms;       /* N4, N11 */
  --m-toast-out: 280ms;   /* N5 */
  /* Berulang */
  --m-turn: 900ms;        /* F9 */
  --m-reload: 700ms;      /* S11 */
  --m-work: 1000ms;       /* D14, G5, P5 */
  --m-shimmer: 1400ms;    /* I3, A7 */
  /* Bertahan */
  --m-hold: 1200ms;       /* F10, A4 */
  --m-copied: 1500ms;     /* F12 */
  --m-patience: 200ms;    /* A7, I3 */
  /* Jeda antarbagian, dan lama paling panjang untuk satu urutan */
  --m-gap-list: 20ms;     /* W5, P16 */
  --m-gap-info: 25ms;     /* I4 */
  --m-gap-row: 30ms;      /* P11, A6, A8, G9 */
  --m-gap-file: 40ms;     /* P8 */
  --m-gap-part: 60ms;     /* L1, G4 */
  --m-gap-pane: 35ms;     /* P21, M7 */
  --m-sequence: 300ms;    /* P11, A6, G9 */
  /* Gerak dikurangi */
  --m-fade: 120ms;

  --e-out: cubic-bezier(.22, 1, .36, 1);
  --e-in: cubic-bezier(.5, 0, .75, 0);
  --e-inout: cubic-bezier(.65, 0, .35, 1);
  --e-calm: cubic-bezier(.33, 0, .2, 1);

  /* Pegas: redaman, lalu kekakuan. --e-glide, --e-spring, dan --e-pop dihitung dari sini */
  --k-glide: 1 10;        /* tanpa lentingan: halaman, panel, daftar */
  --k-spring: .7 8;       /* melewati sasaran 5%: sorotan, dialog, notifikasi, bilah bawah */
  --k-pop: .5 12;         /* melewati sasaran 16%: tombol yang dilepas, ikon kecil */
}
```

Kurva pegas ditulis sebagai `linear()` di `motion.css`, supaya bisa dipakai transisi CSS. Saat sebuah gerak disela, `curve(nama, laju)` di `motion.js` menghitung kurvanya lagi dengan laju awal. `test_motion.py` menjaga keduanya memakai rumus yang sama.

Batas gerak Santai: geser paling jauh 4 px, putar paling besar 6°, skala paling besar 1,12. Ikon bilah bawah dan bintang G1 boleh lebih.

## 3. Pembantu di `motion.js`

| Fungsi | Tugas |
|---|---|
| `press(el)`, `release(el)` | Memasang dan melepas kelas `is-pressed`. Dilepas pada `pointerup`, `pointercancel`, saat kursor keluar, atau saat jendela kehilangan fokus. Ketukan singkat tetap terlihat 90 ms. Mendukung Enter dan Spasi |
| `calm(el)` | Memutar animasi Santai satu kali saat kursor masuk. Putarannya selesai walau kursor sudah pergi |
| `enter(el, dari)`, `leave(el, ke)` | Datang dan pergi. Selalu mulai dari tampilan saat itu, jadi bisa disela tanpa melompat |
| `appear`, `vanish` | `enter` dan `leave` sekaligus melepas dan memasang `hidden`. Keadaan berubah seketika, hanya tampilannya yang menyusul (kelas `leaving`) |
| `cascade(elemen, dari)` | Bagian-bagian isi datang berurutan (P21, M7) |
| `expand(el)`, `collapse(el)`, `reveal(el, buka)` | Mengembang dan menutup tinggi elemen `.fold`. `collapse` menghapus elemen dari DOM setelah selesai |
| `flip(elemen, ubah)` | Mencatat posisi, menjalankan `ubah()`, lalu menggeser elemen dari posisi lama |
| `glide(sorotan, sasaran)` | Satu sorotan yang meluncur: D6, S1, F4, N3 |
| `swap(el, teks)` | Mengganti teks dengan pudar silang tanpa mengubah tempatnya |
| `nudge`, `shake`, `bounce`, `pulse`, `spin` | Gerak pendek di tempat: P7, F2, G7, D5, N10, S11 |
| `crossfade(atur, nilai)` | Pudar silang seluruh layar (L3). Ditekan lagi sebelum selesai: berbalik dari titik itu |
| `perFrame(fungsi)` | Paling banyak satu hitungan per bingkai: D1, I8, K3 |
| `setMotion(pilihan)`, `reduced()` | Memasang pilihan gerak (L6), dan menjawab apakah gerak sedang dikurangi |
| `closeCurtain()`, `setAsleep(ya)` | Dipanggil `desktop/main.py` saat jendela ditutup (L2) dan saat diperkecil (bagian 7) |

`press` dipasang lewat delegasi pada `document` untuk semua `button`, `[role=menuitem]`, `.dropzone`, dan `.popup`, supaya elemen yang dibuat belakangan ikut tercakup.

## 4. Daftar animasi

### L. Aplikasi

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| L1 | Aplikasi dibuka | Geser | Bilah judul turun 28 px, bilah bawah naik setinggi dirinya, lalu halaman naik 26 px dengan skala 0,96 ke 1. Jeda antarbagian 60 ms. Wallpaper tidak ada lagi | `slide`, `window`, `e-glide`, `e-spring` | Disesuaikan |
| L2 | Aplikasi ditutup | Geser | Seluruh isi mengecil ke 0,98 dan memudar | `quick`, `e-in` | Selesai |
| L3 | Ganti mode terang/gelap | Geser | Pudar silang seluruh layar. Tidak ada elemen yang berubah warna sendiri-sendiri | `slide` | Selesai |
| L4 | Wallpaper | Santai | Bidang warna bergeser paling jauh 8 px mengikuti kursor. Berhenti saat aplikasi tidak aktif | `calm-out` | Tidak berlaku: tidak ada wallpaper |
| L5 | Bilah menu ditarik untuk menggeser jendela | Ketuk | Kursor diatur Windows, karena bilah judul adalah daerah seret jendela. Isi tidak bergerak sendiri | — | Disesuaikan |
| L6 | Pilihan gerak | — | Ubin **Gerakan** di Pusat kontrol berganti antara Ikuti Windows, Penuh, dan Dikurangi. Jika Windows mematikan animasi dan pengguna belum memilih, satu notifikasi menawarkan **Nyalakan animasi** | — | Selesai |

### W. Halaman dan tombol jendela

Urutan halaman mengikuti bilah bawah: Halaman PDF, Konversi, Konten, Agen, Log Audit, Status Sistem.

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| W1 | Pindah ke halaman di kanan | Geser | Halaman baru masuk penuh dari kanan dan menutupi yang lama, yang mundur 30% ke kiri sambil meredup. Isi panel alat tertinggal sedikit di belakang halamannya (P21) | `window`, `e-glide` | Selesai |
| W2 | Pindah ke halaman di kiri | Geser | Kebalikan W1 | `window`, `e-glide` | Selesai |
| W3 | Pindah melompati beberapa halaman | Geser | Tetap satu gerakan W1 atau W2. Halaman di antaranya tidak ditampilkan | `window` | Selesai |
| W4 | Pindah lagi sebelum selesai | Geser | Berbelok dari posisi dan laju saat itu ke halaman terakhir yang dipilih | `window` | Selesai |
| W5 | Bilah sisi antarhalaman alat | Geser | Bingkai panel diam. Daftar alat bergeser 60 px dan memudar, masuk berurutan dengan jeda 20 ms | `slide`, `e-glide` | Selesai |
| W6 | Usap dua jari ke samping di touchpad | Geser | Halaman mengikuti jari. Lepas setelah 11% lebar untuk pindah, kurang dari itu kembali. Setelah 40% langsung pindah. Laju jari diteruskan | `slide`, `e-glide` | Selesai |
| W7 | Pindah lewat pencarian atau Spotlight | Geser | W1 atau W2, lalu sorotan alat (S1) meluncur ke tujuan | `window` | Selesai |
| W8 | Aplikasi kehilangan fokus | Geser | Tombol jendela memudar menjadi abu. Wallpaper tidak ada lagi | `base` | Disesuaikan |
| W9 | Tombol jendela | Santai | Simbol ×, −, + memudar masuk pada ketiganya sekaligus | `quick` | Selesai |
| W10 | Tombol jendela | Ketuk | Menggelap 15% saat ditekan | `press` | Selesai |
| W11 | Jendela dimaksimalkan atau diubah ukurannya | Geser | Tata letak mengikuti ukuran langsung. Tidak ada animasi buatan yang tertinggal di belakang tepi jendela | — | Selesai |

### D. Bilah bawah

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| D1 | Kursor di atas bilah bawah | Santai | Ikon membesar sampai 1,22 mengikuti jarak kursor, dan ikon di sebelahnya menyingkir. Ikon tetap di dalam bilah 72 px. Lebar bilah tidak berubah | mengikuti kursor | Disesuaikan |
| D2 | Kursor meninggalkan bilah bawah | Santai | Semua ikon kembali bersamaan | `slide`, `e-spring` | Selesai |
| D3 | Label nama | Santai | Nama selalu tampil di bawah ikon, jadi hanya warnanya yang memudar | `quick` | Disesuaikan |
| D4 | Ikon ditekan | Ketuk | Menggelap dan skala 0,84 | `press`, `release`, `e-pop` | Selesai |
| D5 | Halaman dipilih | Ketuk | Ikon memantul 8 px lalu 3 px, supaya tidak keluar dari bilah. Bersamaan dengan W1 atau W2 | 600 ms + 260 ms | Disesuaikan |
| D6 | Titik halaman aktif | Geser | Latar biru muda **meluncur** dari ikon lama ke ikon baru, memanjang di tengah jalan. Menggantikan titik | `slide`, `e-spring` | Disesuaikan |
| D7 | Halaman PDF | Santai | Dua lembar kertas mengembang seperti kipas | `calm-in/out` | Selesai |
| D8 | Agen | Santai | Bintang berputar 90°, dua titik berdenyut sekali | `calm-in/out` | Selesai |
| D9 | Log Audit | Santai | Jarum jam berputar satu putaran | 900 ms, `e-calm` | Selesai |
| D10 | Pengaturan | Santai | Roda gigi berputar 45°, melewati sasaran sedikit, lalu menetap | `calm-in/out`, `e-spring` | Selesai |
| D11 | Cari alat | Santai | Kaca pembesar miring dan bergeser membentuk busur kecil | `calm-in/out` | Selesai |
| D12 | Konversi | Santai | Dua panah berputar setengah lingkaran mengelilingi lembar | `calm-in/out` | Selesai |
| D13 | Konten | Santai | Pena menulis satu garis pendek pada lembar | `calm-in/out` | Selesai |
| D14 | Proses berjalan di halaman lain | berulang | Garis kemajuan tipis di bawah ikon. Saat selesai, ikon memantul sekali tanpa pantulan kedua | 1.000 ms | Disesuaikan |

### M. Bilah menu dan Pusat kontrol

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| M1 | Menu dibuka | Geser | Muncul langsung saat ditekan, turun 4 px | 80 ms | Selesai |
| M2 | Menu ditutup | Geser | Memudar | `quick` | Selesai |
| M3 | Berpindah antarmenu | Geser | Isi berganti langsung tanpa menutup dulu | 0 ms | Selesai |
| M4 | Item menu disorot | Santai | Sorotan langsung pindah. Tanpa jeda, agar terasa akurat | 0 ms | Selesai |
| M5 | Item menu dipilih | Ketuk | Sorotan berkedip sekali, lalu menu menutup | 60 ms × 2 | Selesai |
| M6 | Judul menu dan ikon kanan | Santai, Ketuk | Latar memudar masuk, menebal saat ditekan | `quick`, `press` | Selesai |
| M7 | Pusat kontrol dibuka | Geser | Tumbuh dari ikonnya: turun 12 px, skala 0,8 ke 1. Ubinnya menyusul berurutan | `window`, `e-spring` | Selesai |
| M8 | Pusat kontrol ditutup | Geser | Naik 8 px, skala 0,92, dan memudar | `quick`, `e-in` | Selesai |
| M9 | Ubin Pusat kontrol | Santai | Terang 4%, ikon skala 1,12 | `calm-in/out`, `e-pop` | Selesai |
| M10 | Ubin diaktifkan | Ketuk | Skala 0,94. Warna ikon terisi dari tengah. Teks Nyala/Mati berganti dengan `swap` | `release`, `e-pop` | Selesai |
| M11 | Pergantian menit pada jam | Geser | Angka lama naik, angka baru masuk dari bawah | `base` | Selesai |

### S. Bilah sisi dan tombol tampilan

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| S1 | Pilihan alat berpindah | Geser | Satu sorotan biru **meluncur** ke alat baru, bukan hilang lalu muncul | `slide`, `e-spring` | Selesai |
| S2 | Alat disorot kursor | Santai | Ikon skala 1,1, nama bergeser 2 px, glif bergerak satu kali (bagian 5). Latarnya: S13 | `release`, `e-pop` | Selesai |
| S3 | Alat ditekan | Ketuk | Skala 0,965, ikonnya 0,88 | `press`, `release` | Selesai |
| S4 | Kolom cari difokuskan | Geser | Cincin fokus mengembang. Ikon bergeser 1 px | `quick` | Selesai |
| S5 | Hasil pencarian menyaring daftar | Geser | Yang tidak cocok menutup, sisanya naik dengan `flip`. Hasil dari halaman lain masuk di bawahnya dengan nama halaman | `base` | Selesai |
| S6 | Tidak ada hasil (E10) | Geser | Teks memudar masuk setelah daftar menutup | `base` | Selesai |
| S7 | Alat terakhir dipulihkan saat kembali ke halaman | Geser | Sorotan sudah berada di alat itu saat halaman masuk. Tidak meluncur dari atas | — | Selesai |
| S8 | Tampilan daftar ke ikon | Geser | Setiap alat berpindah dari baris ke kisi dengan `flip` | `slide`, `e-inout` | Selesai |
| S9 | Inspektor dibuka/ditutup | Geser | Bergeser dari kanan. Isi tengah menyesuaikan setelahnya. Dibuka lewat menu Tampilan | `slide`, `e-inout` | Disesuaikan |
| S10 | Tombol inspektor dan muat ulang | Santai, Ketuk | Tombol Pusat kontrol: latar memudar masuk, skala 0,86 saat ditekan. Tombol muat ulang mengikuti F7. Tombol inspektor sudah menjadi pilihan menu | `quick`, `press` | Disesuaikan |
| S11 | Muat ulang ditekan | Ketuk | Ikon berputar sampai data datang, berhenti di posisi tegak | 700 ms per putaran | Selesai |
| S12 | Judul bilah alat berganti | Geser | Nama halaman di bilah judul berganti dengan `swap`: lama naik keluar, baru masuk dari bawah. Bilah alat sudah tidak ada | `quick` | Disesuaikan |
| S13 | Sorotan kursor pada daftar alat | Santai | Satu sorotan abu-abu meluncur mengikuti kursor dari alat ke alat, dan memudar saat kursor pergi. Tidak tampil di atas alat yang sedang dipakai | `base`, `e-glide` | Selesai |

### P. Panel alat dan berkas

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| P1 | Berpindah alat | Geser | Isi panel baru masuk 26 px dari bawah jika alatnya di bawah, dari atas jika di atas (P21). Panel lama hilang dalam 100 ms, supaya tulisannya tidak bertumpuk | `slide`, `e-glide` | Selesai |
| P2 | Ikon kepala panel | Santai | Glif bergerak satu kali saat alat dibuka dan saat disorot | bagian 5 | Selesai |
| P3 | Area pilih berkas | Santai | Garis tepi berubah biru, tombol + skala 1,12 | `calm-in/out`, `e-pop` | Selesai |
| P4 | Area pilih berkas | Ketuk | Skala 0,98, tombol + skala 0,84 | `press`, `release` | Selesai |
| P5 | Berkas ditarik ke atas halaman alat | Geser | Latar menjadi biru muda, garis putus-putus berjalan pelan, tombol + turun menyambut | `base` | Selesai |
| P6 | Berkas dilepas dan diterima | Geser | Ikon dokumen mendarat dari titik lepas ke baris berkas | `slide`, `e-out` | Selesai |
| P7 | Berkas ditolak | Geser | Area bergeser kiri-kanan 6 px dua kali. Alasan muncul di bawahnya | 320 ms | Selesai |
| P8 | Berkas ditambahkan | Geser | Baris mengembang tingginya dan memudar masuk. Jeda antarbaris 40 ms, paling banyak 6 | `base` | Selesai |
| P9 | **Berkas dihapus** | Geser | Baris bergeser 24 px ke kiri, memudar, lalu tingginya menutup. Baris lain naik dengan `flip` | `base`, `e-in` lalu `e-out` | Selesai |
| P10 | **Berkas terakhir dihapus** | Geser | P9, lalu daftar menutup, tombol aksi memudar ke tidak aktif, inspektor kembali kosong (I2) | `base` | Selesai |
| P11 | Kosongkan Daftar | Geser | Semua baris keluar berurutan dari bawah, jeda 30 ms, total paling lama 300 ms | `quick` | Selesai |
| P12 | Urutan berkas naik/turun | Geser | Dua baris bertukar tempat. Yang dipindah berada di atas | `base`, `e-inout` | Selesai |
| P13 | Tombol kecil di baris berkas | Santai, Ketuk | Latar memudar masuk, skala 0,82 saat ditekan | `quick`, `press` | Selesai |
| P14 | Baris berkas | Santai | Latar terang 3%, ikon dokumen miring 6° dan skala 1,08 | `calm-in/out`, `e-pop` | Selesai |
| P15 | Petunjuk dan kolom tambahan | Geser | `expand` dan `collapse` | `base` | Selesai |
| P16 | Thumbnail halaman muncul | Geser | Memudar masuk berurutan, jeda 20 ms, paling banyak 12. Bingkai dan nomornya sudah ada lebih dulu, gambarnya menyusul | `base` | Selesai |
| P17 | Halaman ditandai hapus | Ketuk | Skala 0,94, meredup ke 40%, tanda silang tergambar. Di Ekstrak: bingkai biru dan tanda centang, tanpa meredup | `release` | Selesai |
| P18 | Halaman batal ditandai | Ketuk | Kebalikan P17 | `quick` | Selesai |
| P19 | Halaman digeser untuk disusun | Geser | Terangkat skala 1,04 dengan bayangan. Halaman lain memberi tempat dengan `flip`. Dengan keyboard: Spasi mengangkat dan meletakkan, panah memindahkan, Esc membatalkan | `base` | Selesai |
| P20 | Halaman | Santai | Naik 4 px | `release`, `e-pop` | Selesai |
| P21 | Isi panel alat | Geser | Kepala, area pilih berkas, isian, dan tombol datang berurutan dengan jeda 35 ms, dari arah asal panelnya | `slide`, `window`, `e-glide` | Selesai |
| P22 | Halaman besar berganti (Potong Tepi, Tanda Tangan, Isi Formulir, Sensor) | Geser | Lembar baru masuk 50 px dari arah halamannya. Selama gambarnya dimuat, lembar lama meredup | `slide`, `e-glide` | Selesai |
| P23 | Kotak tanda | Ketuk | Mengikuti kursor tanpa jeda. Sudut dan tombol hapus memudar masuk saat disorot. Kotak dari tombol muncul dengan skala 0,8 ke 1, dan yang dihapus mengecil ke 0,9 | `quick`, `e-pop` | Selesai |
| P24 | Tanda tangan muncul di halaman | Ketuk | Skala 0,8 ke 1 setelah goresan pertama selesai. Goresannya sendiri mengikuti kursor tanpa jeda | `slide`, `e-pop` | Selesai |

### F. Formulir dan tombol

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| F1 | Kolom teks difokuskan | Geser | Cincin biru mengembang dari 0 ke 3 px | `quick` | Selesai |
| F2 | Isian tidak valid | Geser | Kolom bergeser 4 px dua kali, tepi merah, alasan mengembang di bawahnya | 280 ms | Selesai |
| F3 | Menu pilihan (`select`) | Santai, Ketuk | Latar terang, panah bergeser 1 px saat ditekan | `quick`, `press` | Selesai |
| F4 | Kontrol segmen sudut putar | Geser | Kapsul putih **meluncur** di bawah pilihan | `slide`, `e-spring` | Selesai |
| F5 | Chip format nomor | Santai, Ketuk | Warna memudar masuk, skala 0,92. Nilai kolom berganti dengan `swap` | `calm-in/out`, `press` | Selesai |
| F6 | Tombol | Santai | Naik 1 px. Tombol utama juga terang 7% dengan bayangan biru | `calm-in/out`, `e-pop` | Selesai |
| F7 | Semua tombol | Ketuk | Skala 0,94 saat ditekan, melenting saat dilepas | `press`, `release`, `e-pop` | Selesai |
| F8 | Tombol menjadi aktif | Geser | Warna memudar dari abu ke biru | `base` | Selesai |
| F9 | Memproses | berulang | Teks berganti dengan `swap`, lingkaran kemajuan tampil. Lebar tetap | 900 ms per putaran | Selesai |
| F10 | Berhasil | Geser | Lingkaran menjadi tanda centang yang tergambar, bertahan 1,2 detik, lalu kembali | `slide` | Selesai |
| F11 | Gagal | Geser | Tombol memerah dan tanda silang tergambar seperti F10. Tombolnya langsung bisa ditekan lagi, dan tampilannya kembali siap setelah 1,2 detik. Notifikasi gagal muncul (N4) | `slide`, `base` | Selesai |
| F12 | Salin Teks | Ketuk | Teks berganti "Tersalin" dengan centang selama 1,5 detik | `quick` | Selesai |
| F13 | Kotak hasil teks | Geser | `expand`, lalu teks memudar masuk | `slide` | Selesai |
| F14 | Sakelar | Ketuk | Kenopnya bergeser melenting dan mengecil saat ditekan. Warnanya memudar menjadi hijau | `release`, `e-pop` | Selesai |

### I. Inspektor

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| I1 | Pratinjau berganti | Geser | Lembar baru masuk dari kanan di atas yang lama | `slide`, `e-out` | Selesai |
| I2 | Kembali kosong | Geser | Lembar jatuh 12 px dan memudar, kertas kosong muncul | `base` | Selesai |
| I3 | Pratinjau dimuat | berulang | Kilau pelan pada garis kertas | 1.400 ms | Selesai |
| I4 | Nilai informasi | Geser | `swap` per baris, jeda 25 ms | `quick` | Selesai |
| I5 | Putar halaman | Geser | Kertas berputar lewat arah terdekat dan melenting sedikit. Angka derajat ikut berganti | 650 ms, `e-spring` | Selesai |
| I6 | Watermark | Geser | Teks, opasitas, dan ukuran berubah mulus saat diketik | `quick` | Selesai |
| I7 | Nomor halaman | Geser | Contoh nomor berganti dengan `swap` | `quick` | Selesai |
| I8 | Kertas pratinjau | Santai | Miring paling besar 4° mengikuti kursor, bayangan bergeser | `calm-in/out` | Selesai |

### G. Agen

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| G1 | Contoh perintah | Santai | Latar memudar masuk, bintang berputar 90°, teks bergeser 3 px | `slide`, `e-spring` | Selesai |
| G2 | Contoh perintah dipilih | Ketuk | Skala 0,965, kolom instruksi terisi dengan `swap` | `press`, `base` | Selesai |
| G3 | Keadaan kosong (E8) | Santai | Ikon Agen bergerak seperti D8 saat disorot | `calm-in/out` | Selesai |
| G4 | Rencana disusun | Geser | Keadaan kosong memudar, langkah masuk berurutan, jeda 60 ms, paling banyak 8 | `slide` | Selesai |
| G5 | Langkah berjalan | berulang | Nomor berdenyut, garis kemajuan terisi | 1.000 ms | Selesai |
| G6 | Langkah selesai | Geser | Nomor menjadi centang tergambar, warna hijau, lalu langkah berikutnya mulai | `base` | Selesai |
| G7 | Langkah gagal | Geser | Nomor menjadi silang, baris bergeser 4 px dua kali, alasan mengembang | 280 ms | Selesai |
| G8 | Kartu hasil | Geser | `expand` lalu memudar masuk | `slide` | Selesai |
| G9 | Hapus rencana | Geser | Langkah keluar berurutan, keadaan kosong kembali | `quick` | Selesai |
| G10 | Langkah | Santai | Latar terang 3% | `calm-in/out` | Selesai |

### A. Log Audit dan Pengaturan

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| A1 | Keadaan kosong (E9) | Geser | Ikon jam memudar masuk, jarumnya berputar sekali | `slide` | Selesai |
| A2 | Ikon keadaan kosong | Santai | Jarum berputar sekali saat disorot | 900 ms | Selesai |
| A3 | Catatan pertama masuk | Geser | Keadaan kosong memudar, kepala tabel turun, baris masuk | `slide` | Selesai |
| A4 | Catatan baru | Geser | Baris mengembang di paling atas dengan sorotan biru yang memudar 1,2 detik | `base` | Selesai |
| A5 | Baris | Santai | Latar memudar masuk | `calm-in/out` | Selesai |
| A6 | Log dikosongkan | Geser | Baris memudar dari bawah, total paling lama 300 ms, lalu A1 | `quick` | Selesai |
| A7 | Data dimuat | berulang | Baris rangka berkilau. Hanya tampil jika lebih dari 200 ms | 1.400 ms | Selesai |
| A8 | Pengaturan dibuka | Geser | Baris masuk 36 px dari arah halamannya, berurutan dengan jeda 30 ms | `slide`, `e-glide` | Selesai |
| A9 | Lencana status berubah | Ketuk | Skala 0,8 ke 1 dengan warna baru | `slide`, `e-pop` | Selesai |

### N. Spotlight, dialog, dan notifikasi

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| N1 | Spotlight dibuka | Geser | Skala 0,9 ke 1, turun 16 px | `slide`, `e-spring` | Selesai |
| N2 | Spotlight ditutup | Geser | Skala ke 0,98 dan memudar | `quick`, `e-in` | Selesai |
| N3 | Pilihan Spotlight berpindah | Geser | Sorotan meluncur. Tinggi kotak mengikuti jumlah hasil | 100 ms | Selesai |
| N4 | Notifikasi masuk | Geser | Dari kanan, melenting sedikit. Notifikasi lama turun dengan `flip` | 620 ms, `e-spring` | Selesai |
| N5 | Notifikasi keluar | Geser | Ke kanan, sisanya naik | 280 ms, `e-in` | Selesai |
| N6 | Notifikasi | Santai | Hitungan mundur berhenti, tombol tutup memudar masuk | `calm-in` | Selesai |
| N7 | Notifikasi digeser dengan kursor | Geser | Mengikuti kursor. Lepas setelah 80 px untuk menutup, kurang dari itu kembali | `base` | Selesai |
| N8 | Dialog dibuka | Geser | Latar meredup, kotak naik 18 px dengan skala 0,88 ke 1 | `window`, `e-spring` | Selesai |
| N9 | Dialog ditutup | Geser | Skala ke 0,94, turun 8 px, dan memudar bersama latar | `quick`, `e-in` | Selesai |
| N10 | Klik di luar dialog konfirmasi | Ketuk | Kotak berdenyut 1,03 sekali. Dialog tidak tertutup | `base` | Selesai |
| N11 | Ikon dialog | Geser | Panah simpan turun sekali. Tanda seru bergoyang sekali | 620 ms | Selesai |
| N12 | Latar di belakang jendela | Geser | Halaman menjadi buram dan sedikit redup selama ada pencarian, Pusat kontrol, dialog, atau dialog Windows di atasnya. Bilah judul tetap tajam, karena tombol jendelanya masih berfungsi. Nilai buramnya tetap; yang dianimasikan hanya opasitasnya | `base`, `e-glide` | Selesai |

### K. Keyboard dan gulir

| Kode | Elemen | Jenis | Gerakan | Token | Status |
|---|---|---|---|---|---|
| K1 | Cincin fokus keyboard | Geser | Muncul langsung agar mudah diikuti | 0 ms | Selesai |
| K2 | Enter atau Spasi pada tombol | Ketuk | Sama dengan F7 | `press`, `release` | Selesai |
| K3 | Bilah gulir | Santai | Muncul saat menggulir, melebar saat disorot, memudar setelah 1 detik | `calm-in/out` | Selesai |
| K4 | Tepi daftar yang bisa digulir | Geser | Garis halus muncul di atas saat isi tergulir | `quick` | Selesai |

## 5. Gerakan glif alat

Dipakai oleh S2 dan P2. Satu putaran memakai 600 ms dengan `--e-calm`, lalu diam. Kursor yang keluar lebih awal tidak memotong putaran. Glif pada bilah sisi baru mulai setelah kursor diam 40 ms, supaya daftar tidak ramai saat dilewati.

| Alat | Gerakan | Status |
|---|---|---|
| Gabungkan PDF | Dua jalur merapat ke tengah, lalu panah maju | Selesai |
| Pisahkan PDF | Dua cabang menjauh | Selesai |
| Kompres PDF | Dua panah menekan garis tengah, garis memendek sedikit | Selesai |
| Putar Halaman | Panah berputar satu putaran, melewati sasaran 8° lalu kembali | Selesai |
| Susun Ulang Halaman | Panah naik dan turun bergantian | Selesai |
| Hapus Halaman | Tanda minus menebal, lembar turun 1 px | Selesai |
| Ekstrak Halaman | Panah keluar ke kanan atas, lalu kembali | Selesai |
| Watermark | Tetes jatuh dan memantul kecil | Selesai |
| Nomor Halaman | Garis tegak dan mendatar bergeser berlawanan | Selesai |
| Metadata | Label berayun dari lubangnya | Selesai |
| PDF ke Gambar | Gunung naik, matahari terbit sesudahnya | Selesai |
| Gambar ke PDF | Gambar mengecil masuk ke lembar | Selesai |
| Ekstrak Teks | Huruf T tergambar dari atas ke bawah | Selesai |
| OCR Lokal | Garis pindai turun dari atas ke bawah bingkai | Selesai |
| Word ke PDF | Huruf W tergambar ulang | Selesai |
| PDF ke Word | Huruf W besar tergambar dari kiri ke kanan | Selesai |
| PDF ke Excel | Dua garis tabel bergeser bergantian | Selesai |
| Potong Tepi | Dua siku saling menjauh, lalu kembali | Selesai |
| Tanda Tangan | Goresan tergambar dari kiri ke kanan | Selesai |
| Isi Formulir | Garis memendek, lalu tanda centang tergambar | Selesai |
| Perbaiki PDF | Kunci pas berayun | Selesai |
| Sensor | Garis tebal tergambar dari kiri ke kanan | Selesai |
| Kunci PDF | Gembok menutup, lubang kuncinya menebal | Selesai |
| Buka Kunci | Gembok membuka miring | Selesai |

## 6. Mode gerak dikurangi

Bawaannya mengikuti "Efek animasi" di Windows. Pilihan pengguna di ubin **Gerakan** (L6) menang atas Windows, ke dua arah, dan diingat, juga di aplikasi desktop.

Sampai T6, pengaturan Windows selalu menang. Di komputer yang mematikan animasi Windows, aplikasi lalu terasa kaku tanpa penjelasan, dan pengguna tidak bisa menyalakannya.

| Jenis | Pengganti |
|---|---|
| Geser | Pudar 120 ms tanpa perpindahan |
| Ketuk | Perubahan warna saja |
| Santai | Tidak bergerak. Warna sorotan tetap ada |
| Berulang | Teks status. Lingkaran kemajuan diganti titik yang memudar |
| Pantulan Dock, pembesaran Dock, L4, W6, I8 | Dimatikan. W1 dan W2 menjadi pudar |

Keadaannya hanya ada di satu tempat: atribut `data-motion` pada `<html>`, yang dipasang sebelum halaman digambar. Semua aturan perpindahan di `motion.css` berada di dalam `html:not([data-motion="reduced"])`, dan `play()` di `motion.js` membuang perpindahan dari setiap gerak yang dijalankannya. Jeda berurutan menjadi nol.

## 7. Batas kinerja

1. Animasikan hanya `transform`, `opacity`, `clip-path`, dan `filter` pada elemen kecil. Untuk tinggi, pakai `flip` atau `grid-template-rows`. Pengecualian yang hanya menggambar ulang dan tidak mengubah tata letak: warna, cincin fokus (`box-shadow`), dan garis putus-putus P5 (`stroke-dashoffset`).
2. Jangan mengubah nilai `backdrop-filter` selama animasi. Paling banyak 4 permukaan kaca terlihat bersamaan. Halaman yang tidak tampil memakai `display: none` setelah animasinya selesai.
3. Pasang `will-change` saat animasi mulai dan lepas saat selesai.
4. Pembesaran ikon bilah bawah (D1), miring kertas (I8), dan bilah gulir (K3) dihitung sekali per bingkai lewat `requestAnimationFrame`.
5. Hentikan semua animasi berulang saat aplikasi diperkecil. WebView2 tetap menganggap halamannya tampil, jadi `desktop/main.py` yang memberi tahu halaman lewat `setAsleep()`.
6. Uji selama 10 detik pada W1, D1, dan S8. Tidak boleh ada tugas di atas 50 ms. Hasil 27 Desember 2026 di aplikasi desktop, dengan 8 berkas terbuka: tidak ada tugas panjang, jarak bingkai tengah 16,7 ms, dan 95% bingkai di bawah 17 ms pada ketiganya.

## 8. Daftar periksa tahap T4 dan T5

Diperiksa 27 Desember 2026. Arti kolomnya, dan cara memeriksanya:

| Kolom | Yang diperiksa | Cara |
|---|---|---|
| Masuk, keluar | Gerak masuk dan keluar sama-sama ada, dengan sifat, arah, dan jarak yang benar | Aksi dijalankan di Chromium, lalu setiap gerak yang benar-benar berjalan dibaca dari peramban saat mulai |
| Ulang cepat | Menekan berulang dengan cepat tidak menumpuk atau melompat | Aksi diulang 4 sampai 12 kali dengan jeda sekitar 45 ms. Sesudahnya letak, ukuran, dan opasitas semua elemen harus sama dengan sebelumnya, tanpa sisa elemen |
| Terang, gelap | Berfungsi pada kedua mode | Pemeriksaan pertama diulang pada mode gelap |
| Keyboard | Berfungsi dengan keyboard | Aksi yang sama dijalankan hanya dengan keyboard. "–" berarti geraknya hanya untuk kursor atau dimulai oleh aplikasi sendiri |
| Dikurangi | Mode gerak dikurangi mengikuti bagian 6 | Pemeriksaan yang sama dengan mode itu menyala: tidak ada yang berpindah, semua pudar paling lama 120 ms |
| Token | Durasi dan kurva berasal dari token | Nilai yang terbaca di peramban dibandingkan dengan tokennya. `test_motion.py` menolak nilai yang ditulis langsung |

L2, animasi berulang saat diperkecil, dan bagian 7 butir 6 diperiksa di aplikasi desktop yang sebenarnya. Gambar di tengah gerakan W1, W5, S8, P7, P8, P9, I1, I2, I5, N4, N8, dan D6 dilihat satu per satu.

| Kode | Masuk, keluar | Ulang cepat | Terang, gelap | Keyboard | Dikurangi | Token | Hasil |
|---|---|---|---|---|---|---|---|
| L1 | [x] | – | [x] | – | [x] | [x] | Disesuaikan |
| L2 | [x] | – | [x] | – | [x] | [x] | Selesai |
| L3 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| L4 | – | – | – | – | – | – | Tidak berlaku |
| L5 | [x] | – | [x] | – | [x] | [x] | Disesuaikan |
| L6 | – | [x] | [x] | [x] | [x] | – | Selesai |
| W1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W3 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W6 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| W7 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W8 | [x] | [x] | [x] | – | [x] | [x] | Disesuaikan |
| W9 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| W10 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| W11 | [x] | – | [x] | – | [x] | [x] | Selesai |
| D1 | [x] | [x] | [x] | – | [x] | [x] | Disesuaikan |
| D2 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D3 | [x] | [x] | [x] | – | [x] | [x] | Disesuaikan |
| D4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| D5 | [x] | [x] | [x] | [x] | [x] | [x] | Disesuaikan |
| D6 | [x] | [x] | [x] | [x] | [x] | [x] | Disesuaikan |
| D7 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D8 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D9 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D10 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D11 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D12 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D13 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| D14 | [x] | [x] | [x] | – | [x] | [x] | Disesuaikan |
| M1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M3 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M4 | [x] | – | [x] | [x] | [x] | [x] | Selesai |
| M5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M6 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| M7 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M9 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| M10 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| M11 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| S1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S2 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| S3 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S6 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S7 | [x] | – | [x] | [x] | [x] | [x] | Selesai |
| S8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S9 | [x] | [x] | [x] | [x] | [x] | [x] | Disesuaikan |
| S10 | [x] | [x] | [x] | – | [x] | [x] | Disesuaikan |
| S11 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| S12 | [x] | [x] | [x] | [x] | [x] | [x] | Disesuaikan |
| S13 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P3 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P4 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P5 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P6 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P7 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P9 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P10 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P11 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P12 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P13 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P14 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P15 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P16 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P17 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P18 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P19 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P20 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| P21 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| P22 | [x] | [x] | [x] | [x] | – | [x] | Selesai |
| P23 | [x] | [x] | [x] | [x] | – | [x] | Selesai |
| P24 | [x] | [x] | [x] | – | – | [x] | Selesai |
| F1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F3 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| F4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F6 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| F7 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F9 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F10 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F11 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F12 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F13 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| F14 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I3 | [x] | – | [x] | – | [x] | [x] | Selesai |
| I4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I6 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I7 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| I8 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| G1 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| G2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G3 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| G4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G6 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G7 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G9 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| G10 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| A1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| A2 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| A3 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| A4 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| A5 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| A6 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| A7 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| A8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| A9 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| N1 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N3 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N5 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N6 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| N7 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| N8 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N9 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N10 | [x] | [x] | [x] | – | [x] | [x] | Selesai |
| N11 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| N12 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| K1 | [x] | – | [x] | [x] | [x] | [x] | Selesai |
| K2 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| K3 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |
| K4 | [x] | [x] | [x] | [x] | [x] | [x] | Selesai |

**Tahap U1 (28 Desember 2026)** mengubah besar dan rasa banyak gerak. Yang diperiksa ulang: W1, W2, W5, P1, dan M7 dilihat bingkai demi bingkai; semua halaman, alat, dialog, dan ubin ditekan berulang dengan cepat pada mode terang, gelap, dan dikurangi, lalu dibandingkan dengan keadaan diamnya; 15 alat dan alur agen dijalankan lagi; bagian 7 butir 6 diukur lagi di aplikasi desktop. Kode lain yang hanya berganti token tidak diperiksa satu per satu lagi.

Lima belas glif di bagian 5 diperiksa dengan cara yang sama: masing-masing berputar satu kali selama 600 ms dengan `--e-calm`, dan tidak bergerak saat gerak dikurangi.

Animasi baru yang ditambahkan di luar daftar ini harus diberi kode dan dicatat di sini.
