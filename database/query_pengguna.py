"""
database/query_pengguna.py — Akun, profil atlet, dan prestasi.

Konsep DDP 1:
- Fungsi CRUD (Create, Read, Update)
- Query dengan parameter "?" (mencegah SQL injection)
- try/except sqlite3.IntegrityError (username/email kembar)
- Mengubah baris database menjadi objek (Pengguna / Atlet / Prestasi)
"""

import sqlite3

from core import auth, validasi
from core.models import Atlet, Pengguna, Prestasi

# Query dasar: gabungkan users dengan profil_atlet (LEFT JOIN, karena
# penyelenggara/admin mungkin tidak punya profil atlet)
_SELECT_PENGGUNA = """
    SELECT u.*, p.olahraga, p.posisi, p.level, p.kota, p.bio
    FROM users u LEFT JOIN profil_atlet p ON p.user_id = u.id
"""


# ===============================================================
# Konversi baris -> objek
# ===============================================================

def _baris_ke_pengguna(kon, baris):
    """Jika user punya profil atlet -> objek Atlet, jika tidak -> Pengguna."""
    if baris is None:
        return None
    if baris["olahraga"] is None:
        return Pengguna(baris["id"], baris["username"], baris["email"],
                        baris["nama"], baris["role"], baris["password_hash"])

    atlet = Atlet(baris["id"], baris["username"], baris["email"], baris["nama"],
                  baris["olahraga"], baris["posisi"], baris["level"],
                  baris["kota"], baris["bio"] or "", baris["role"],
                  baris["password_hash"])
    # Isi list prestasi milik atlet
    for p in ambil_prestasi_atlet(kon, atlet.id):
        atlet.tambah_prestasi(p)
    return atlet


def _baris_ke_prestasi(baris):
    return Prestasi(baris["id"], baris["atlet_id"], baris["judul"], baris["tahun"],
                    baris["deskripsi"] or "", baris["file_bukti"], baris["status"],
                    baris["catatan_admin"] or "")


# ===============================================================
# Akun
# ===============================================================

def daftar_akun(kon, username, email, nama, password, konfirmasi, role="atlet"):
    """Registrasi akun baru. Mengembalikan id user baru.

    Melempar ValueError berisi semua pesan error jika data tidak valid.
    """
    errors = auth.validasi_registrasi(username, email, password, konfirmasi)
    if not nama.strip():
        errors.append("Nama wajib diisi.")
    if errors:
        raise ValueError(" ".join(errors))

    try:
        cur = kon.execute(
            "INSERT INTO users (username, email, nama, password_hash, role) "
            "VALUES (?, ?, ?, ?, ?)",
            (username, email.lower(), nama.strip(), auth.buat_hash(password), role),
        )
        kon.commit()
    except sqlite3.IntegrityError:
        # UNIQUE gagal -> username atau email sudah dipakai
        raise ValueError("Username atau email sudah terdaftar.")
    return cur.lastrowid


def login(kon, username, password):
    """Mengembalikan objek pengguna jika berhasil, None jika gagal."""
    pengguna = ambil_pengguna_by_username(kon, username)
    if pengguna and auth.cek_password(pengguna.password_hash, password):
        return pengguna
    return None


def ambil_pengguna(kon, user_id):
    baris = kon.execute(_SELECT_PENGGUNA + " WHERE u.id = ?", (user_id,)).fetchone()
    return _baris_ke_pengguna(kon, baris)


def ambil_pengguna_by_username(kon, username):
    baris = kon.execute(_SELECT_PENGGUNA + " WHERE u.username = ?", (username,)).fetchone()
    return _baris_ke_pengguna(kon, baris)


# ===============================================================
# Profil atlet
# ===============================================================

def simpan_profil_atlet(kon, user_id, olahraga, posisi, level, kota, bio=""):
    """Membuat atau memperbarui profil atlet (upsert)."""
    # Validasi dulu memakai fungsi di core/validasi.py
    validasi.validasi_olahraga(olahraga)
    validasi.validasi_posisi(olahraga, posisi)
    validasi.validasi_level(level)
    validasi.validasi_kota(kota)

    kon.execute(
        """INSERT INTO profil_atlet (user_id, olahraga, posisi, level, kota, bio)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET
               olahraga=excluded.olahraga, posisi=excluded.posisi,
               level=excluded.level, kota=excluded.kota, bio=excluded.bio""",
        (user_id, olahraga, posisi, level, kota, bio),
    )
    kon.commit()


def semua_atlet(kon):
    """List semua objek Atlet (hanya user yang punya profil atlet)."""
    baris_list = kon.execute(
        _SELECT_PENGGUNA + " WHERE p.user_id IS NOT NULL ORDER BY u.nama"
    ).fetchall()
    return [_baris_ke_pengguna(kon, b) for b in baris_list]


# ===============================================================
# Prestasi
# ===============================================================

def tambah_prestasi(kon, atlet_id, judul, tahun, deskripsi=""):
    # Buat objek dulu -> validasi otomatis dari __init__ Prestasi
    p = Prestasi(None, atlet_id, judul, tahun, deskripsi)
    cur = kon.execute(
        "INSERT INTO prestasi (atlet_id, judul, tahun, deskripsi) VALUES (?, ?, ?, ?)",
        (p.atlet_id, p.judul, p.tahun, p.deskripsi),
    )
    kon.commit()
    return cur.lastrowid


def ambil_prestasi(kon, prestasi_id):
    baris = kon.execute("SELECT * FROM prestasi WHERE id = ?", (prestasi_id,)).fetchone()
    return _baris_ke_prestasi(baris) if baris else None


def ambil_prestasi_atlet(kon, atlet_id):
    baris_list = kon.execute(
        "SELECT * FROM prestasi WHERE atlet_id = ? ORDER BY tahun DESC", (atlet_id,)
    ).fetchall()
    return [_baris_ke_prestasi(b) for b in baris_list]


def prestasi_menunggu(kon):
    """Antrean verifikasi untuk halaman admin."""
    baris_list = kon.execute(
        "SELECT * FROM prestasi WHERE status = 'menunggu' ORDER BY id"
    ).fetchall()
    return [_baris_ke_prestasi(b) for b in baris_list]


def simpan_prestasi(kon, prestasi):
    """Menyimpan perubahan objek Prestasi (file_bukti, status, catatan)."""
    kon.execute(
        "UPDATE prestasi SET file_bukti = ?, status = ?, catatan_admin = ? WHERE id = ?",
        (prestasi.file_bukti, prestasi.status, prestasi.catatan_admin, prestasi.id),
    )
    kon.commit()
