"""
database/query_tim.py — Tim, anggota, jadwal latihan, riwayat
pertandingan, dan lowongan pemain.

Pola yang dipakai: aturan bisnis dicek oleh OBJEK (core/models.py)
terlebih dahulu, baru setelah lolos data disimpan ke database.
Contoh: tambah_anggota() memanggil tim.tambah_anggota() yang akan
raise ValueError jika tim penuh atau olahraganya berbeda.

Konsep DDP 1:
- Fungsi CRUD, perulangan untuk mengisi list atribut objek
- Dictionary sebagai cache {id: objek} agar tidak query berulang
"""

from datetime import date

from core.models import JadwalLatihan, Lowongan, Pertandingan, Tim
from database import query_pengguna


# ===============================================================
# Tim
# ===============================================================

def _baris_ke_tim(kon, baris):
    """Membuat objek Tim lengkap dengan anggota, jadwal, dan riwayat."""
    tim = Tim(baris["id"], baris["nama"], baris["olahraga"], baris["kota"],
              baris["level"], baris["kapten_id"], baris["deskripsi"] or "",
              baris["maks_anggota"])

    # Anggota (objek Atlet)
    for b in kon.execute(
        "SELECT user_id FROM anggota_tim WHERE tim_id = ? ORDER BY bergabung",
        (tim.id,),
    ):
        tim.anggota.append(query_pengguna.ambil_pengguna(kon, b["user_id"]))

    # Jadwal latihan
    for b in kon.execute("SELECT * FROM jadwal_latihan WHERE tim_id = ?", (tim.id,)):
        tim.jadwal.append(JadwalLatihan(b["hari"], b["jam_mulai"],
                                        b["jam_selesai"], b["lokasi"]))

    # Riwayat pertandingan (tanggal TEXT -> objek date)
    for b in kon.execute("SELECT * FROM pertandingan WHERE tim_id = ?", (tim.id,)):
        tim.riwayat.append(Pertandingan(b["lawan"], date.fromisoformat(b["tanggal"]),
                                        b["skor_tim"], b["skor_lawan"],
                                        b["kompetisi"] or ""))
    return tim


def buat_tim(kon, nama, olahraga, kota, level, kapten_id, deskripsi="",
             maks_anggota=10):
    """Membuat tim baru. Pembuatnya otomatis menjadi kapten & anggota."""
    kapten = query_pengguna.ambil_pengguna(kon, kapten_id)
    if kapten is None or not hasattr(kapten, "olahraga"):
        raise ValueError("Lengkapi profil atlet dulu sebelum membuat tim.")

    # Buat objek dulu -> validasi nama, olahraga, kota, level, dsb.
    tim = Tim(None, nama, olahraga, kota, level, kapten_id, deskripsi, maks_anggota)
    tim.tambah_anggota(kapten)      # cek olahraga kapten sama dengan tim

    cur = kon.execute(
        "INSERT INTO tim (nama, olahraga, kota, level, kapten_id, deskripsi, maks_anggota) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tim.nama, tim.olahraga, tim.kota, tim.level, kapten_id,
         tim.deskripsi, tim.maks_anggota),
    )
    tim_id = cur.lastrowid
    kon.execute("INSERT INTO anggota_tim (tim_id, user_id) VALUES (?, ?)",
                (tim_id, kapten_id))
    kon.commit()
    return tim_id


def ambil_tim(kon, tim_id):
    baris = kon.execute("SELECT * FROM tim WHERE id = ?", (tim_id,)).fetchone()
    return _baris_ke_tim(kon, baris) if baris else None


def semua_tim(kon):
    return [_baris_ke_tim(kon, b)
            for b in kon.execute("SELECT * FROM tim ORDER BY nama").fetchall()]


def tim_milik_atlet(kon, user_id):
    """Daftar tim tempat seorang atlet bergabung."""
    baris_list = kon.execute(
        "SELECT t.* FROM tim t JOIN anggota_tim a ON a.tim_id = t.id "
        "WHERE a.user_id = ? ORDER BY t.nama", (user_id,)
    ).fetchall()
    return [_baris_ke_tim(kon, b) for b in baris_list]


# ===============================================================
# Anggota
# ===============================================================

def tambah_anggota(kon, tim_id, user_id):
    tim = ambil_tim(kon, tim_id)
    atlet = query_pengguna.ambil_pengguna(kon, user_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    if atlet is None or not hasattr(atlet, "olahraga"):
        raise ValueError("User belum punya profil atlet.")

    tim.tambah_anggota(atlet)       # aturan dicek di class Tim
    kon.execute("INSERT INTO anggota_tim (tim_id, user_id) VALUES (?, ?)",
                (tim_id, user_id))
    kon.commit()


def keluarkan_anggota(kon, tim_id, user_id):
    tim = ambil_tim(kon, tim_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    tim.keluarkan_anggota(user_id)  # kapten tidak boleh dikeluarkan
    kon.execute("DELETE FROM anggota_tim WHERE tim_id = ? AND user_id = ?",
                (tim_id, user_id))
    kon.commit()


# ===============================================================
# Jadwal latihan & riwayat pertandingan
# ===============================================================

def tambah_jadwal(kon, tim_id, hari, jam_mulai, jam_selesai, lokasi):
    if not (jam_mulai and jam_selesai and str(lokasi).strip()):
        raise ValueError("Jam mulai, jam selesai, dan lokasi wajib diisi.")
    j = JadwalLatihan(hari, jam_mulai, jam_selesai, lokasi.strip())   # validasi
    kon.execute(
        "INSERT INTO jadwal_latihan (tim_id, hari, jam_mulai, jam_selesai, lokasi) "
        "VALUES (?, ?, ?, ?, ?)",
        (tim_id, j.hari, j.jam_mulai, j.jam_selesai, j.lokasi),
    )
    kon.commit()


def tambah_pertandingan(kon, tim_id, lawan, tanggal, skor_tim, skor_lawan,
                        kompetisi=""):
    if tanggal > date.today():
        raise ValueError("Riwayat pertandingan tidak boleh bertanggal di masa depan.")
    if not str(lawan).strip():
        raise ValueError("Nama lawan wajib diisi.")
    p = Pertandingan(lawan.strip(), tanggal, skor_tim, skor_lawan, kompetisi)  # validasi
    kon.execute(
        "INSERT INTO pertandingan (tim_id, lawan, tanggal, skor_tim, skor_lawan, kompetisi) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (tim_id, p.lawan, p.tanggal.isoformat(), p.skor_tim, p.skor_lawan, p.kompetisi),
    )
    kon.commit()


# ===============================================================
# Lowongan pemain
# ===============================================================

def buat_lowongan(kon, tim_id, posisi, level_min, jumlah=1, deskripsi="",
                  pembuat_id=None):
    tim = ambil_tim(kon, tim_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    if pembuat_id is not None and pembuat_id != tim.kapten_id:
        raise ValueError("Hanya kapten yang bisa memasang lowongan.")

    low = Lowongan(None, tim, posisi, level_min, jumlah, deskripsi)  # validasi
    cur = kon.execute(
        "INSERT INTO lowongan (tim_id, posisi, level_min, jumlah, deskripsi) "
        "VALUES (?, ?, ?, ?, ?)",
        (tim_id, low.posisi, low.level_min, low.jumlah, low.deskripsi),
    )
    kon.commit()
    return cur.lastrowid


def semua_lowongan(kon, hanya_dibuka=False):
    """List objek Lowongan; setiap lowongan membawa objek Tim-nya.

    cache_tim = dictionary {tim_id: objek Tim} supaya tim yang sama
    tidak di-query berkali-kali.
    """
    sql = "SELECT * FROM lowongan"
    if hanya_dibuka:
        sql += " WHERE status = 'dibuka'"
    sql += " ORDER BY id DESC"

    cache_tim = {}
    hasil = []
    for b in kon.execute(sql).fetchall():
        tim_id = b["tim_id"]
        if tim_id not in cache_tim:
            cache_tim[tim_id] = ambil_tim(kon, tim_id)
        hasil.append(Lowongan(b["id"], cache_tim[tim_id], b["posisi"], b["level_min"],
                              b["jumlah"], b["deskripsi"] or "", b["status"]))
    return hasil


def lowongan_tim(kon, tim_id, hanya_dibuka=True):
    """Lowongan milik satu tim (untuk halaman tim)."""
    return [low for low in semua_lowongan(kon, hanya_dibuka) if low.tim.id == tim_id]


def tutup_lowongan(kon, lowongan_id, pengubah_id):
    baris = kon.execute(
        "SELECT l.id, t.kapten_id FROM lowongan l JOIN tim t ON t.id = l.tim_id "
        "WHERE l.id = ?", (lowongan_id,)
    ).fetchone()
    if baris is None:
        raise ValueError("Lowongan tidak ditemukan.")
    if baris["kapten_id"] != pengubah_id:
        raise ValueError("Hanya kapten yang bisa menutup lowongan.")
    kon.execute("UPDATE lowongan SET status = 'ditutup' WHERE id = ?", (lowongan_id,))
    kon.commit()
