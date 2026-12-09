"""
database/query_keanggotaan.py — Undangan tim dan lamaran lowongan.

Aturan dicek di core/keanggotaan.py; file ini menyimpan hasilnya.

Konsep DDP 1:
- Fungsi CRUD
- List of tuple sebagai hasil: [(lamaran, pelamar), ...]
- Dictionary {lowongan_id: status} untuk tombol di halaman
"""

from core import keanggotaan, waktu
from core.models import Lamaran, Undangan
from database import query_pengguna, query_tim


# ===============================================================
# Undangan (kapten -> atlet)
# ===============================================================

def _baris_ke_undangan(b):
    return Undangan(b["id"], b["tim_id"], b["user_id"], b["dibuat"])


def undang(kon, tim_id, pengundang_id, username):
    tim = query_tim.ambil_tim(kon, tim_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    atlet = query_pengguna.ambil_pengguna_by_username(kon, username.strip().lstrip("@"))
    if atlet is None:
        raise ValueError(f"Username @{username.strip().lstrip('@')} tidak ditemukan.")
    pengundang = query_pengguna.ambil_pengguna(kon, pengundang_id)

    # Set id yang undangannya masih menunggu
    sudah = {b["user_id"] for b in kon.execute(
        "SELECT user_id FROM undangan_tim WHERE tim_id = ?", (tim_id,))}
    keanggotaan.cek_undangan(pengundang, tim, atlet, sudah)

    kon.execute("INSERT INTO undangan_tim (tim_id, user_id, dibuat) VALUES (?, ?, ?)",
                (tim_id, atlet.id, waktu.hari_ini().isoformat()))
    kon.commit()
    return atlet


def undangan_untuk_user(kon, user_id):
    """[(undangan, tim), ...] undangan yang belum dijawab user ini."""
    return [(_baris_ke_undangan(b), query_tim.ambil_tim(kon, b["tim_id"])) for b in kon.execute(
        "SELECT * FROM undangan_tim WHERE user_id = ? ORDER BY id DESC", (user_id,))]


def undangan_dari_tim(kon, tim_id):
    """[(undangan, pengguna), ...] untuk ditampilkan ke kapten."""
    return [(_baris_ke_undangan(b), query_pengguna.ambil_pengguna(kon, b["user_id"]))
            for b in kon.execute("SELECT * FROM undangan_tim WHERE tim_id = ? ORDER BY id",
                                 (tim_id,))]


def _ambil_undangan(kon, undangan_id):
    b = kon.execute("SELECT * FROM undangan_tim WHERE id = ?", (undangan_id,)).fetchone()
    if b is None:
        raise ValueError("Undangan tidak ditemukan.")
    return _baris_ke_undangan(b)


def jawab_undangan(kon, undangan_id, user_id, terima):
    """Atlet menerima (terima=True) atau menolak undangan."""
    u = _ambil_undangan(kon, undangan_id)
    if u.user_id != user_id:
        raise ValueError("Undangan ini bukan untukmu.")
    if terima:
        query_tim.tambah_anggota(kon, u.tim_id, user_id)   # aturan anggota dicek di sini
    kon.execute("DELETE FROM undangan_tim WHERE id = ?", (undangan_id,))
    kon.commit()
    return u


def batalkan_undangan(kon, undangan_id, kapten_id):
    u = _ambil_undangan(kon, undangan_id)
    tim = query_tim.ambil_tim(kon, u.tim_id)
    if tim.kapten_id != kapten_id:
        raise ValueError("Hanya kapten yang bisa membatalkan undangan.")
    kon.execute("DELETE FROM undangan_tim WHERE id = ?", (undangan_id,))
    kon.commit()


# ===============================================================
# Lamaran (atlet -> lowongan)
# ===============================================================

def _baris_ke_lamaran(b):
    return Lamaran(b["id"], b["lowongan_id"], b["user_id"], b["pesan"] or "", b["status"],
                   b["dibuat"])


def lamar(kon, lowongan_id, user_id, pesan=""):
    low = query_tim.ambil_lowongan(kon, lowongan_id)
    if low is None:
        raise ValueError("Lowongan tidak ditemukan.")
    atlet = query_pengguna.ambil_pengguna(kon, user_id)
    sudah = kon.execute("SELECT 1 FROM lamaran WHERE lowongan_id = ? AND user_id = ?",
                        (lowongan_id, user_id)).fetchone() is not None
    keanggotaan.cek_lamaran(atlet, low, sudah)

    lam = Lamaran(None, lowongan_id, user_id, pesan)        # validasi panjang pesan
    kon.execute("INSERT INTO lamaran (lowongan_id, user_id, pesan, dibuat) VALUES (?, ?, ?, ?)",
                (lowongan_id, user_id, lam.pesan, waktu.hari_ini().isoformat()))
    kon.commit()
    return low


def _ambil_lamaran(kon, lamaran_id):
    b = kon.execute("SELECT * FROM lamaran WHERE id = ?", (lamaran_id,)).fetchone()
    if b is None:
        raise ValueError("Lamaran tidak ditemukan.")
    return _baris_ke_lamaran(b)


def pelamar_lowongan(kon, lowongan_id):
    """[(lamaran, pelamar), ...] lamaran yang masih menunggu."""
    return [(_baris_ke_lamaran(b), query_pengguna.ambil_pengguna(kon, b["user_id"]))
            for b in kon.execute("SELECT * FROM lamaran WHERE lowongan_id = ? AND "
                                 "status = 'menunggu' ORDER BY id", (lowongan_id,))]


def lamaran_saya(kon, user_id):
    """[(lamaran, lowongan), ...] semua lamaran milik user, terbaru dulu."""
    hasil = []
    for b in kon.execute("SELECT * FROM lamaran WHERE user_id = ? ORDER BY id DESC", (user_id,)):
        low = query_tim.ambil_lowongan(kon, b["lowongan_id"])
        if low:
            hasil.append((_baris_ke_lamaran(b), low))
    return hasil


def status_lamaran_saya(kon, user_id):
    """{lowongan_id: status} untuk menampilkan tombol yang sesuai."""
    return {b["lowongan_id"]: b["status"] for b in kon.execute(
        "SELECT lowongan_id, status FROM lamaran WHERE user_id = ?", (user_id,))}


def lamaran_masuk(kon, kapten_id):
    """[(lamaran, pelamar, lowongan), ...] untuk semua tim yang dipimpin user."""
    hasil = []
    for b in kon.execute(
            "SELECT l.* FROM lamaran l JOIN lowongan w ON w.id = l.lowongan_id "
            "JOIN tim t ON t.id = w.tim_id WHERE t.kapten_id = ? AND l.status = 'menunggu' "
            "ORDER BY l.id", (kapten_id,)).fetchall():
        hasil.append((_baris_ke_lamaran(b), query_pengguna.ambil_pengguna(kon, b["user_id"]),
                      query_tim.ambil_lowongan(kon, b["lowongan_id"])))
    return hasil


def putuskan_lamaran(kon, lamaran_id, pemutus_id, terima):
    """Kapten menerima atau menolak lamaran.
    Diterima -> pelamar menjadi anggota. Jika jumlah yang dicari sudah
    terpenuhi, lowongan ditutup otomatis."""
    lam = _ambil_lamaran(kon, lamaran_id)
    low = query_tim.ambil_lowongan(kon, lam.lowongan_id)
    pemutus = query_pengguna.ambil_pengguna(kon, pemutus_id)
    keanggotaan.cek_keputusan_lamaran(pemutus, low, lam)

    if terima:
        query_tim.tambah_anggota(kon, low.tim.id, lam.user_id)
    kon.execute("UPDATE lamaran SET status = ? WHERE id = ?",
                ("diterima" if terima else "ditolak", lamaran_id))

    diterima = kon.execute("SELECT COUNT(*) FROM lamaran WHERE lowongan_id = ? AND "
                           "status = 'diterima'", (low.id,)).fetchone()[0]
    if keanggotaan.lowongan_terpenuhi(low, diterima):
        kon.execute("UPDATE lowongan SET status = 'ditutup' WHERE id = ?", (low.id,))
    kon.commit()
    return lam


def batalkan_lamaran(kon, lamaran_id, user_id):
    lam = _ambil_lamaran(kon, lamaran_id)
    if lam.user_id != user_id or lam.status != "menunggu":
        raise ValueError("Lamaran ini tidak bisa dibatalkan.")
    kon.execute("DELETE FROM lamaran WHERE id = ?", (lamaran_id,))
    kon.commit()


# ===============================================================
# Jumlah notifikasi untuk navbar
# ===============================================================

def jumlah_notifikasi(kon, user_id):
    """Total hal yang menunggu jawaban user: permintaan teman,
    undangan tim, dan lamaran masuk ke tim yang dipimpinnya."""
    teman = kon.execute("SELECT COUNT(*) FROM pertemanan WHERE penerima_id = ? AND "
                        "status = 'menunggu'", (user_id,)).fetchone()[0]
    undangan = kon.execute("SELECT COUNT(*) FROM undangan_tim WHERE user_id = ?",
                           (user_id,)).fetchone()[0]
    lamaran = kon.execute(
        "SELECT COUNT(*) FROM lamaran l JOIN lowongan w ON w.id = l.lowongan_id "
        "JOIN tim t ON t.id = w.tim_id WHERE t.kapten_id = ? AND l.status = 'menunggu'",
        (user_id,)).fetchone()[0]
    return teman + undangan + lamaran
