"""
core/verifikasi.py — Upload bukti prestasi & proses verifikasi admin.

Alur:
    1. Atlet upload sertifikat/screenshot -> file dicek -> disimpan
       -> status prestasi menjadi "menunggu"
    2. Admin melihat daftar "menunggu" -> menyetujui atau menolak
    3. Jika disetujui, atlet mendapat badge "Terverifikasi"

Konsep DDP 1:
- File handling: open(..., "wb"), menulis bytes ke file, os.makedirs
- Error handling: try/except OSError
- os.path untuk memproses nama file & ekstensi
- Dictionary untuk aturan perpindahan status
"""

import os
import uuid

import config

# Aturan perpindahan status. Kunci = status sekarang,
# nilai = list status yang boleh dituju dari status itu.
TRANSISI_STATUS = {
    "belum_diajukan": ["menunggu"],
    "menunggu": ["terverifikasi", "ditolak"],
    "ditolak": ["menunggu"],          # boleh upload ulang setelah ditolak
    "terverifikasi": [],              # status akhir
}


def ambil_ekstensi(nama_file):
    """'Sertifikat Juara.PNG' -> '.png'"""
    # os.path.splitext memisahkan nama dan ekstensi: ("Sertifikat Juara", ".PNG")
    return os.path.splitext(nama_file)[1].lower()


def cek_file_bukti(nama_file, ukuran_byte):
    """Mengecek file sebelum disimpan. Mengembalikan list error."""
    errors = []
    if not nama_file:
        errors.append("Pilih file bukti terlebih dahulu.")
        return errors

    ekstensi = ambil_ekstensi(nama_file)
    if ekstensi not in config.EKSTENSI_BUKTI:
        daftar = ", ".join(sorted(config.EKSTENSI_BUKTI))
        errors.append(f"Format file harus salah satu dari: {daftar}.")

    if ukuran_byte <= 0:
        errors.append("File kosong.")
    elif ukuran_byte > config.MAKS_UKURAN_BUKTI:
        maks_mb = config.MAKS_UKURAN_BUKTI // (1024 * 1024)
        errors.append(f"Ukuran file maksimal {maks_mb} MB.")
    return errors


def buat_nama_file_aman(nama_asli, atlet_id):
    """Membuat nama file unik supaya tidak menimpa file lain dan tidak
    berisi karakter berbahaya. Contoh: 'atlet7_3f2a9c...e1.png'"""
    return f"atlet{atlet_id}_{uuid.uuid4().hex}{ambil_ekstensi(nama_asli)}"


def simpan_file_bukti(isi_file, nama_asli, atlet_id, folder=None):
    """Menyimpan file ke folder upload. Mengembalikan nama file baru.

    isi_file : bytes (isi file yang di-upload)
    Melempar ValueError jika file tidak valid atau gagal disimpan.
    """
    errors = cek_file_bukti(nama_asli, len(isi_file))
    if errors:
        raise ValueError(" ".join(errors))

    folder = folder or config.FOLDER_UPLOAD
    nama_baru = buat_nama_file_aman(nama_asli, atlet_id)
    lokasi = os.path.join(folder, nama_baru)

    try:
        os.makedirs(folder, exist_ok=True)      # buat folder jika belum ada
        # "wb" = write binary, karena gambar/PDF bukan teks biasa.
        # `with` otomatis menutup file walaupun terjadi error.
        with open(lokasi, "wb") as f:
            f.write(isi_file)
    except OSError as e:
        raise ValueError(f"Gagal menyimpan file: {e}")
    return nama_baru


def hapus_file_bukti(nama_file, folder=None):
    """Menghapus file lama (misalnya saat upload ulang). Aman jika file
    sudah tidak ada."""
    lokasi = os.path.join(folder or config.FOLDER_UPLOAD, nama_file)
    try:
        os.remove(lokasi)
        return True
    except FileNotFoundError:
        return False


def ubah_status(prestasi, status_baru, pengubah, catatan=""):
    """Mengubah status prestasi sesuai aturan TRANSISI_STATUS.

    - Hanya admin yang boleh menyetujui/menolak.
    - Atlet pemilik prestasi boleh mengajukan (-> "menunggu").
    """
    boleh_dituju = TRANSISI_STATUS.get(prestasi.status, [])
    if status_baru not in boleh_dituju:
        raise ValueError(
            f"Status tidak bisa diubah dari '{prestasi.status}' ke '{status_baru}'.")

    if status_baru in ("terverifikasi", "ditolak") and not pengubah.is_admin():
        raise ValueError("Hanya admin yang bisa memverifikasi prestasi.")
    if status_baru == "menunggu" and pengubah.id != prestasi.atlet_id:
        raise ValueError("Hanya pemilik prestasi yang bisa mengajukan verifikasi.")
    if status_baru == "menunggu" and not prestasi.file_bukti:
        raise ValueError("Upload file bukti dulu sebelum mengajukan verifikasi.")
    if status_baru == "ditolak" and not catatan.strip():
        raise ValueError("Tulis alasan penolakan untuk atlet.")

    prestasi.status = status_baru
    prestasi.catatan_admin = catatan
    return prestasi
