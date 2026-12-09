"""
database/query_teman.py — Menyimpan dan mengambil data pertemanan.

Aturan (siapa boleh apa) diputuskan oleh core/pertemanan.py.
File ini hanya menjalankan keputusan itu ke database.

Konsep DDP 1:
- Fungsi CRUD sederhana
- Dictionary berisi set: {user_id: {tim_id, ...}}
- cursor.rowcount untuk mengecek apakah ada baris yang berubah
"""

from datetime import date

from core import pertemanan
from core.models import Pertemanan
from database import query_pengguna


def _baris_ke_relasi(b):
    return Pertemanan(b["id"], b["pengirim_id"], b["penerima_id"], b["status"],
                      date.fromisoformat(b["dibuat"]))


def semua_relasi(kon):
    """Semua baris pertemanan. Dipakai untuk saran teman & teman bersama."""
    return [_baris_ke_relasi(b) for b in kon.execute("SELECT * FROM pertemanan").fetchall()]


def relasi_user(kon, user_id):
    return [_baris_ke_relasi(b) for b in kon.execute(
        "SELECT * FROM pertemanan WHERE pengirim_id = ? OR penerima_id = ?",
        (user_id, user_id)).fetchall()]


def _ke_pengguna(kon, daftar_id):
    """Mengubah kumpulan id menjadi list objek pengguna, urut nama."""
    hasil = [query_pengguna.ambil_pengguna(kon, uid) for uid in daftar_id]
    return sorted([p for p in hasil if p], key=lambda p: p.nama)


# ===============================================================
# Membaca
# ===============================================================

def daftar_teman(kon, user_id):
    ids = pertemanan.himpunan_teman(user_id, relasi_user(kon, user_id))
    return _ke_pengguna(kon, ids)


def permintaan_masuk(kon, user_id):
    """Orang yang mengirim permintaan ke user_id dan belum dijawab."""
    ids = [r.pengirim_id for r in relasi_user(kon, user_id)
           if r.status == "menunggu" and r.penerima_id == user_id]
    return _ke_pengguna(kon, ids)


def permintaan_terkirim(kon, user_id):
    ids = [r.penerima_id for r in relasi_user(kon, user_id)
           if r.status == "menunggu" and r.pengirim_id == user_id]
    return _ke_pengguna(kon, ids)


def jumlah_permintaan_masuk(kon, user_id):
    """Untuk badge angka di navbar."""
    baris = kon.execute(
        "SELECT COUNT(*) FROM pertemanan WHERE penerima_id = ? AND status = 'menunggu'",
        (user_id,)).fetchone()
    return baris[0]


def status_dengan(kon, saya_id, orang_id):
    return pertemanan.status_hubungan(saya_id, orang_id, relasi_user(kon, saya_id))


def tim_per_user(kon):
    """Dictionary {user_id: set id tim}, untuk mengecek "satu tim"."""
    hasil = {}
    for b in kon.execute("SELECT user_id, tim_id FROM anggota_tim"):
        # setdefault: jika kunci belum ada, buat set kosong dulu
        hasil.setdefault(b["user_id"], set()).add(b["tim_id"])
    return hasil


def saran_untuk(kon, saya, jumlah=5):
    return pertemanan.saran_teman(saya, query_pengguna.semua_pengguna(kon),
                                  semua_relasi(kon), tim_per_user(kon), jumlah)


# ===============================================================
# Mengubah
# ===============================================================

def tambah_teman(kon, saya_id, orang_id):
    """Tombol "Tambah teman". Mengembalikan "kirim" atau "terima"."""
    if query_pengguna.ambil_pengguna(kon, orang_id) is None:
        raise ValueError("Pengguna tidak ditemukan.")

    aksi = pertemanan.aksi_tambah_teman(saya_id, orang_id, relasi_user(kon, saya_id))
    if aksi == "terima":
        # Orang itu sudah lebih dulu meminta -> langsung terima
        terima(kon, saya_id, orang_id)
    else:
        kon.execute("INSERT INTO pertemanan (pengirim_id, penerima_id) VALUES (?, ?)",
                    (saya_id, orang_id))
        kon.commit()
    return aksi


def terima(kon, saya_id, pengirim_id):
    cur = kon.execute(
        "UPDATE pertemanan SET status = 'diterima' "
        "WHERE pengirim_id = ? AND penerima_id = ? AND status = 'menunggu'",
        (pengirim_id, saya_id))
    if cur.rowcount == 0:
        raise ValueError("Permintaan pertemanan tidak ditemukan.")
    kon.commit()


def tolak(kon, saya_id, pengirim_id):
    cur = kon.execute(
        "DELETE FROM pertemanan WHERE pengirim_id = ? AND penerima_id = ? AND status = 'menunggu'",
        (pengirim_id, saya_id))
    if cur.rowcount == 0:
        raise ValueError("Permintaan pertemanan tidak ditemukan.")
    kon.commit()


def batalkan(kon, saya_id, penerima_id):
    cur = kon.execute(
        "DELETE FROM pertemanan WHERE pengirim_id = ? AND penerima_id = ? AND status = 'menunggu'",
        (saya_id, penerima_id))
    if cur.rowcount == 0:
        raise ValueError("Tidak ada permintaan yang bisa dibatalkan.")
    kon.commit()


def hapus_teman(kon, saya_id, teman_id):
    cur = kon.execute(
        "DELETE FROM pertemanan WHERE status = 'diterima' AND "
        "((pengirim_id = ? AND penerima_id = ?) OR (pengirim_id = ? AND penerima_id = ?))",
        (saya_id, teman_id, teman_id, saya_id))
    if cur.rowcount == 0:
        raise ValueError("Kalian belum berteman.")
    kon.commit()
