"""
ZIKer — What the user reads for each error code (B12)

`reason` is short and never names a file, so it is safe in the audit log page (ADR-004).
`text` says what is wrong and what to do about it.
"""

from collections import defaultdict
from typing import Dict, NamedTuple, Optional

from fastapi import HTTPException


class Message(NamedTuple):
    reason: str
    text: str


MESSAGES: Dict[str, Message] = {
    # Documents
    "PDF_LOCKED": Message(
        "PDF terkunci sandi", "“{file}” terkunci sandi. Buka kuncinya dulu, lalu pilih lagi."),
    "PDF_UNREADABLE": Message(
        "PDF rusak atau tidak terbaca", "“{file}” rusak, kosong, atau bukan PDF. Pilih berkas lain."),
    "IMAGE_UNREADABLE": Message(
        "Gambar rusak atau tidak terbaca", "Gambar “{file}” tidak bisa dibaca. Simpan ulang gambarnya atau pilih gambar lain."),
    "WORD_UNREADABLE": Message(
        "Dokumen Word tidak terbaca", "“{file}” rusak atau bukan dokumen Word. Buka di Word, simpan ulang sebagai .docx, lalu coba lagi."),
    "REPAIR_FAILED": Message(
        "Tidak ada yang bisa diselamatkan", "Tidak ada halaman yang bisa diselamatkan dari “{file}”. Cari salinan lain, misalnya dari pengirimnya."),
    "FILE_TYPE": Message(
        "Jenis berkas tidak sesuai", "Jenis berkas “{file}” tidak diterima di sini. Pilih berkas {accepted}."),
    "FILE_MISSING": Message(
        "Berkas tidak ditemukan", "“{file}” tidak ditemukan. Periksa nama dan foldernya, lalu coba lagi."),
    "FILE_IN_USE": Message(
        "Berkas sedang dipakai program lain", "“{file}” sedang dibuka di program lain. Tutup program itu, lalu coba lagi."),
    "FILES_TOO_FEW": Message(
        "Berkas kurang dari dua", "Penggabungan butuh paling sedikit dua PDF. Tambahkan satu berkas lagi."),

    # What the user typed
    "PAGES_NOT_NUMBERS": Message(
        "Nomor halaman tidak dikenali", "Nomor halaman “{value}” tidak dikenali. Tulis angka dipisah koma, misalnya 2, 4."),
    "PAGES_MISSING": Message(
        "Nomor halaman belum diisi", "Nomor halaman belum diisi. Tulis angka dipisah koma, misalnya 2, 4."),
    "PAGE_OUT_OF_RANGE": Message(
        "Nomor halaman di luar dokumen", "Halaman {page} tidak ada. Dokumen ini punya {total} halaman."),
    "PAGES_ALL_DELETED": Message(
        "Semua halaman dipilih untuk dihapus", "Tidak bisa menghapus semua halaman. Sisakan paling sedikit satu dari {total} halaman."),
    "RANGE_INVALID": Message(
        "Rentang halaman tidak sesuai", "Rentang {start}-{end} tidak sesuai. Dokumen ini punya {total} halaman, dan angka awal tidak boleh lebih besar dari angka akhir."),
    "ORDER_INCOMPLETE": Message(
        "Urutan halaman tidak lengkap", "Urutan belum lengkap. Tulis setiap nomor dari 1 sampai {total} tepat satu kali."),
    "ANGLE_INVALID": Message(
        "Sudut putar tidak sesuai", "Sudut putar {degrees} tidak didukung. Pilih 90, 180, atau 270 derajat."),
    "NUMBER_FORMAT": Message(
        "Format nomor tidak dikenali", "Format nomor “{value}” tidak dikenali. Pakai {{page}} untuk nomor halaman dan {{total}} untuk jumlah halaman."),
    "PASSWORD_MISSING": Message(
        "Kata sandi belum diisi", "Kata sandinya belum diisi."),
    "PASSWORD_TOO_LONG": Message(
        "Kata sandi terlalu panjang", "Kata sandinya terlalu panjang. Pakai paling banyak {limit} karakter."),
    "PASSWORD_WRONG": Message(
        "Kata sandi salah", "Kata sandinya salah. Periksa huruf besar dan kecilnya, lalu coba lagi."),
    "NOT_LOCKED": Message(
        "PDF tidak terkunci", "“{file}” bisa dibuka tanpa kata sandi, jadi tidak perlu dibuka kuncinya."),
    "AREAS_MISSING": Message(
        "Belum ada bagian yang ditandai", "Belum ada bagian yang ditandai. Tarik kotak di atas bagian yang dimaksud."),
    "AREAS_INVALID": Message(
        "Tanda di halaman tidak dikenali", "Tanda di halaman tidak bisa dibaca. Hapus tandanya, lalu buat lagi."),
    "SIGNATURE_MISSING": Message(
        "Tanda tangan belum ada", "Gambar dulu tanda tangannya, atau pilih gambarnya."),
    "FIELDS_INVALID": Message(
        "Isian tidak dikenali", "Isiannya tidak cocok dengan formulir ini. Pilih lagi berkasnya, lalu isi ulang."),
    "NO_TEXT": Message(
        "Tidak ada teks di PDF", "“{file}” hanya berisi gambar, misalnya hasil pindai. Jalankan OCR Lokal dulu, lalu ubah hasilnya."),
    "NO_TABLES": Message(
        "Tidak ada tabel di PDF", "Tidak ada tabel di “{file}”. Pilih “Semua isi halaman”, atau pakai PDF ke Word."),
    "TEXT_MISSING": Message(
        "Teks yang dicari belum diisi", "Tulis dulu teks yang ingin dicari."),
    "IMAGE_FORMAT": Message(
        "Format gambar tidak didukung", "Format gambar harus PNG atau JPG."),

    # Programs on this computer
    "OCR_MISSING": Message(
        "OCR belum terpasang", "Tesseract belum terpasang, jadi hasil pindai belum bisa dibaca. Pasang Tesseract OCR, lalu buka ulang aplikasi."),
    "OCR_FAILED": Message(
        "OCR gagal", "Teks tidak bisa dikenali dari “{file}”. Pastikan data bahasa Tesseract terpasang dan gambarnya jelas."),
    "OCR_TIMEOUT": Message(
        "OCR terlalu lama", "OCR dihentikan karena lebih dari 3 menit. Pisahkan dokumennya menjadi bagian yang lebih kecil, lalu coba lagi."),
    "LIBREOFFICE_NEEDED": Message(
        "Perlu LibreOffice", "Berkas {extension} hanya bisa diubah jika LibreOffice terpasang. Simpan sebagai .docx, atau pasang LibreOffice."),
    "CONVERT_FAILED": Message(
        "Konversi gagal", "“{file}” tidak bisa diubah ke PDF. Buka di Word, simpan ulang sebagai .docx, lalu coba lagi."),

    # Folders and files on disk
    "FOLDER_MISSING": Message(
        "Folder tidak ditemukan", "Folder “{folder}” tidak ditemukan. Pilih folder kerja lain."),
    "PATH_BLOCKED": Message(
        "Lokasi tidak diizinkan", "Lokasi itu tidak ada atau berada di luar folder yang diizinkan. Pilih folder lain. Daftarnya ada di Pengaturan > Privasi."),
    "DISK_ERROR": Message(
        "Disk tidak bisa dibaca atau ditulis", "Berkas tidak bisa dibaca atau ditulis. Periksa ruang disk dan izin foldernya, lalu coba lagi."),
    "NAME_TAKEN": Message(
        "Nama sudah dipakai", "“{file}” sudah ada di folder tujuan. Ganti nama atau pindahkan dulu berkas yang lama."),
    "RESULT_INVALID": Message(
        "Hasil tidak lolos pemeriksaan", "Hasilnya tidak lolos pemeriksaan, jadi tidak disimpan. Dokumen asli tidak berubah. Coba lagi."),

    # Agent
    "NO_MATCH": Message(
        "Tidak ada berkas yang cocok", "Tidak ada berkas yang cocok di folder ini. Periksa folder kerjanya, lalu susun rencana lagi."),
    "EARLIER_STEP_FAILED": Message(
        "Langkah sebelumnya gagal", "Langkah ini tidak dijalankan karena langkah sebelumnya gagal untuk: {files}."),
    "RENAME_MANY": Message(
        "Satu nama untuk banyak berkas", "Satu nama baru tidak bisa dipakai untuk beberapa berkas. Sebutkan berkas yang ingin diganti namanya."),
    "CONFIRMATION_REQUIRED": Message(
        "Menunggu izin", "Tindakan ini mengubah, memindahkan, atau menghapus berkas, jadi perlu izin Anda dulu."),
    "NETWORK_BLOCKED": Message(
        "Koneksi keluar diblokir", "Koneksi ke luar perangkat diblokir oleh mode luring."),

    "TOOL_FAILED": Message(
        "Operasi gagal", "Operasi tidak bisa diselesaikan. Periksa berkasnya, lalu coba lagi."),
    "UNEXPECTED": Message(
        "Kesalahan tidak terduga", "Terjadi kesalahan yang tidak terduga. Coba lagi, atau pakai berkas lain."),
}


def code_of(error: Exception) -> str:
    code = getattr(error, "code", None)
    if code in MESSAGES:
        return code
    return "DISK_ERROR" if isinstance(error, OSError) else "UNEXPECTED"


def text_of(error: Exception, names: Optional[Dict[str, str]] = None) -> str:
    """The message for an error. `names` maps server-made file names to the user's names."""
    names = names or {}
    details = {key: names.get(value, value) for key, value in getattr(error, "details", {}).items()}
    return MESSAGES[code_of(error)].text.format_map(defaultdict(lambda: "berkas ini", details))


def reason_of(code: Optional[str]) -> str:
    return MESSAGES.get(code or "", MESSAGES["TOOL_FAILED"]).reason


class ApiError(HTTPException):
    """The answer to a failed request: `detail` for the user, `code` for the page."""

    def __init__(self, error: Exception, names: Optional[Dict[str, str]] = None):
        self.code = code_of(error)
        super().__init__(status_code=500 if self.code == "UNEXPECTED" else 400, detail=text_of(error, names))
