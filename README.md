# ZEROo Local Document Agent

> **Local-First, Privacy-First, AI-Agent-Driven Document Processing Suite**  
> Built with deterministic Python engines, FastAPI, and modern workstation UI.

---

## 🚀 Cara Menjalankan

Cukup buka **Command Prompt (cmd)** atau **PowerShell** dari folder mana saja di sistem Anda, lalu ketik:

```cmd
pdf agent
```

Aplikasi akan otomatis:
1. Memulai backend lokal FastAPI di `http://127.0.0.1:8765`
2. Menjaga batas keamanan lokal (*Air-Gap Active, Zero Outbound Calls*)
3. Membuka antarmuka workstation di peramban (browser) web Anda secara otomatis.

---

## 🛠️ Fitur Utama

### 1. Document Toolbox (100% Deterministik & Offline)
- **Merge PDF**: Menggabungkan beberapa file PDF secara instan.
- **Compress PDF**: Kompresi stream dan font tanpa menurunkan keterbacaan dokumen.
- **Rotate PDF**: Putar orientasi halaman (90°, 180°, 270°).
- **Watermark PDF**: Tambahkan stempel teks diagonal dengan tingkat transparansi fleksibel.
- **Extract Text**: Baca dan salin teks langsung dari dokumen.
- **Images → PDF**: Konversi koleksi gambar (PNG, JPG) menjadi dokumen PDF terpadu.

### 2. Natural Language AI Agent Orchestrator
Pengguna dapat memberikan instruksi natural language (Bahasa Indonesia / Inggris) seperti:
- *"Gabungkan semua PDF di folder ini, urutkan berdasarkan nama file, kemudian kompres hasilnya."*
- *"Cari semua PDF lebih dari 20 MB, kompres, dan simpan hasilnya ke folder Compressed."*

Agent akan:
1. Mengurai maksud perintah (*intent parser*) secara offline.
2. Menyusun rencana bertahap (*DAG Execution Plan*).
3. Melakukan pemeriksaan keamanan (aksi berisiko seperti *move* atau *delete* mewajibkan konfirmasi manusia).
4. Menjalankan tool lokal dan memverifikasi keabsahan berkas output.
5. Memberikan laporan ringkasan eksekusi.

---

## 🔒 Privasi & Keamanan (Local by Default)

- **Air-Gap Default**: Tidak ada data biner maupun teks yang dikirim ke cloud.
- **Zero-Content Audit Logging**: File log hanya mencatat metadata operasional (waktu, nama tool, durasi, status), bukan isi dokumen.
- **Sandboxed File Operations**: Perlindungan terhadap *path traversal* (`../`), Alternate Data Streams, dan pembatasan direktori kerja.
- **Safe Recycles**: Operasi hapus menggunakan integrasi Windows Recycle Bin (`send2trash`), mencegah kehilangan data permanen secara tidak disengaja.

---

## 🧪 Pengujian Otomatis

Untuk menjalankan seluruh 48 pengujian deterministik kapan saja:

```cmd
python -m pytest backend/tests/ -v
```
Atau:
```cmd
pdf agent test
```
