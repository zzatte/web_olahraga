"""
core/turnamen.py — Logika tanggal & aturan lomba.

Fitur yang ditangani:
- Info lomba: sisa hari pendaftaran, status (Dibuka/Ditutup/...)
- Menambahkan lomba: validasi tanggal registrasi, tanggal pelaksanaan,
  biaya pendaftaran, dan total hadiah

Semua fungsi menerima parameter `hari_ini` (default: tanggal hari ini
dalam WIB, lihat core/waktu.py).
Tujuannya supaya bisa dites dengan tanggal tertentu.

Konsep DDP 1:
- Modul datetime: date, operasi pengurangan tanggal -> timedelta
- try/except untuk input tanggal yang salah format
- Percabangan if/elif bertingkat
- List untuk mengumpulkan pesan error
"""

from datetime import date, datetime

import config
from core import waktu


def parse_tanggal(teks, nama_field="Tanggal"):
    """Mengubah teks "2026-12-20" (format dari <input type="date">)
    menjadi objek date. Melempar ValueError dengan pesan ramah."""
    if isinstance(teks, date):          # sudah berupa date -> langsung pakai
        return teks
    try:
        return datetime.strptime(str(teks).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{nama_field} tidak valid. Gunakan format YYYY-MM-DD.")


def sisa_hari(tanggal_target, hari_ini=None):
    """Jumlah hari dari hari ini ke tanggal_target.

    Pengurangan dua objek date menghasilkan timedelta; .days mengambil
    jumlah harinya. Bisa negatif jika tanggal sudah lewat.
    """
    hari_ini = hari_ini or waktu.hari_ini()
    return (tanggal_target - hari_ini).days


def status_pendaftaran(turnamen, hari_ini=None):
    """Menentukan status lomba. Kemungkinan hasil:
    "Belum dibuka", "Dibuka", "Segera ditutup", "Ditutup",
    "Berlangsung", "Selesai"
    """
    hari_ini = hari_ini or waktu.hari_ini()

    # Urutan pengecekan penting: dari yang paling akhir dulu
    if hari_ini > turnamen.tanggal_selesai:
        return "Selesai"
    elif turnamen.tanggal_mulai <= hari_ini:
        return "Berlangsung"
    elif hari_ini > turnamen.tutup_daftar:
        return "Ditutup"
    elif hari_ini < turnamen.buka_daftar:
        return "Belum dibuka"
    elif sisa_hari(turnamen.tutup_daftar, hari_ini) <= config.BATAS_SEGERA_DITUTUP:
        return "Segera ditutup"
    else:
        return "Dibuka"


def bisa_daftar(turnamen, hari_ini=None):
    """True jika tombol "Daftar" boleh aktif."""
    return status_pendaftaran(turnamen, hari_ini) in ("Dibuka", "Segera ditutup")


def teks_countdown(turnamen, hari_ini=None):
    """Teks untuk ditampilkan di kartu lomba."""
    status = status_pendaftaran(turnamen, hari_ini)
    if status == "Belum dibuka":
        n = sisa_hari(turnamen.buka_daftar, hari_ini)
        return f"Pendaftaran dibuka {n} hari lagi"
    if status in ("Dibuka", "Segera ditutup"):
        n = sisa_hari(turnamen.tutup_daftar, hari_ini)
        return "Pendaftaran ditutup hari ini!" if n == 0 else f"Sisa {n} hari pendaftaran"
    if status == "Ditutup":
        n = sisa_hari(turnamen.tanggal_mulai, hari_ini)
        return f"Pertandingan dimulai {n} hari lagi"
    return status


def turnamen_aktif(daftar_turnamen, hari_ini=None, jumlah=None):
    """Lomba yang masih bisa didaftar, urut dari tutup pendaftaran terdekat."""
    hasil = [t for t in daftar_turnamen if bisa_daftar(t, hari_ini)]
    hasil.sort(key=lambda t: t.tutup_daftar)
    return hasil[:jumlah] if jumlah else hasil


def validasi_turnamen(buka_daftar, tutup_daftar, tanggal_mulai,
                      tanggal_selesai, biaya, total_hadiah, online,
                      lokasi, hari_ini=None):
    """Mengecek data form "Tambah Lomba".

    Aturan urutan tanggal:
        buka_daftar <= tutup_daftar <= tanggal_mulai <= tanggal_selesai

    Mengembalikan list error. List kosong = valid.
    (Semua tanggal sudah berupa objek date; pakai parse_tanggal dulu.)
    """
    hari_ini = hari_ini or waktu.hari_ini()
    errors = []

    if tutup_daftar < buka_daftar:
        errors.append("Tanggal tutup pendaftaran tidak boleh sebelum tanggal buka.")
    if tanggal_mulai < tutup_daftar:
        errors.append("Lomba harus dimulai setelah pendaftaran ditutup.")
    if tanggal_selesai < tanggal_mulai:
        errors.append("Tanggal selesai tidak boleh sebelum tanggal mulai.")
    if tutup_daftar < hari_ini:
        errors.append("Tanggal tutup pendaftaran sudah lewat.")

    if biaya < 0:
        errors.append("Biaya pendaftaran tidak boleh negatif.")
    if total_hadiah < 0:
        errors.append("Total hadiah tidak boleh negatif.")

    if not online and not str(lokasi or "").strip():
        errors.append("Lokasi wajib diisi untuk lomba offline.")
    return errors
