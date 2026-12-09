"""
database/query_tim.py — Tim, anggota, jadwal latihan, riwayat pertandingan,
dan lowongan pemain (tambah, ubah, hapus).

Pola yang dipakai: aturan dicek oleh OBJEK (core/models.py) dulu, baru
setelah lolos data disimpan ke database. Semua perubahan milik tim hanya
boleh dilakukan KAPTEN (dicek oleh _pastikan_kapten).

Konsep DDP 1:
- Fungsi CRUD, fungsi bantu yang dipakai berulang
- Dictionary sebagai cache {id: objek} agar tidak query berulang
"""

from datetime import date

from core import waktu
from core.models import JadwalLatihan, Lowongan, Pertandingan, Tim
from database import query_pengguna


# ===============================================================
# Fungsi bantu
# ===============================================================

def _baris_ke_tim(kon, baris):
    """Membuat objek Tim lengkap dengan anggota, jadwal, dan riwayat."""
    tim = Tim(baris["id"], baris["nama"], baris["olahraga"], baris["kota"],
              baris["level"], baris["kapten_id"], baris["deskripsi"] or "",
              baris["maks_anggota"])
    for b in kon.execute("SELECT user_id FROM anggota_tim WHERE tim_id = ? ORDER BY bergabung",
                         (tim.id,)):
        tim.anggota.append(query_pengguna.ambil_pengguna(kon, b["user_id"]))
    for b in kon.execute("SELECT * FROM jadwal_latihan WHERE tim_id = ?", (tim.id,)):
        tim.jadwal.append(JadwalLatihan(b["hari"], b["jam_mulai"], b["jam_selesai"],
                                        b["lokasi"], b["id"]))
    for b in kon.execute("SELECT * FROM pertandingan WHERE tim_id = ?", (tim.id,)):
        tim.riwayat.append(Pertandingan(b["lawan"], date.fromisoformat(b["tanggal"]),
                                        b["skor_tim"], b["skor_lawan"],
                                        b["kompetisi"] or "", b["id"]))
    return tim


def _pastikan_kapten(kon, tim_id, user_id):
    """Mengembalikan objek Tim jika user_id adalah kaptennya; jika bukan, raise."""
    tim = ambil_tim(kon, tim_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    if tim.kapten_id != user_id:
        raise ValueError("Hanya kapten yang bisa mengubah tim ini.")
    return tim


# ===============================================================
# Tim
# ===============================================================

def buat_tim(kon, nama, olahraga, kota, level, kapten_id, deskripsi="", maks_anggota=10):
    """Membuat tim baru. Pembuatnya otomatis menjadi kapten & anggota."""
    kapten = query_pengguna.ambil_pengguna(kon, kapten_id)
    if kapten is None or not kapten.punya_profil():
        raise ValueError("Lengkapi profil atlet dulu sebelum membuat tim.")
    tim = Tim(None, nama, olahraga, kota, level, kapten_id, deskripsi, maks_anggota)
    tim.tambah_anggota(kapten)      # cek kapten memainkan olahraga ini

    cur = kon.execute(
        "INSERT INTO tim (nama, olahraga, kota, level, kapten_id, deskripsi, maks_anggota) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tim.nama, tim.olahraga, tim.kota, tim.level, kapten_id, tim.deskripsi, tim.maks_anggota))
    kon.execute("INSERT INTO anggota_tim (tim_id, user_id) VALUES (?, ?)", (cur.lastrowid, kapten_id))
    kon.commit()
    return cur.lastrowid


def ambil_tim(kon, tim_id):
    baris = kon.execute("SELECT * FROM tim WHERE id = ?", (tim_id,)).fetchone()
    return _baris_ke_tim(kon, baris) if baris else None


def semua_tim(kon):
    return [_baris_ke_tim(kon, b) for b in kon.execute("SELECT * FROM tim ORDER BY nama")]


def tim_milik_atlet(kon, user_id):
    """Daftar tim tempat seorang atlet bergabung."""
    return [_baris_ke_tim(kon, b) for b in kon.execute(
        "SELECT t.* FROM tim t JOIN anggota_tim a ON a.tim_id = t.id "
        "WHERE a.user_id = ? ORDER BY t.nama", (user_id,))]


def ubah_tim(kon, tim_id, pengubah_id, nama, kota, level, deskripsi, maks_anggota):
    tim = _pastikan_kapten(kon, tim_id, pengubah_id)
    # Buat objek baru untuk validasi (olahraga tim tidak bisa diganti)
    baru = Tim(tim.id, nama, tim.olahraga, kota, level, tim.kapten_id, deskripsi, 50)
    baru.anggota = tim.anggota
    baru.atur_maks_anggota(maks_anggota)     # tidak boleh < jumlah anggota
    kon.execute("UPDATE tim SET nama = ?, kota = ?, level = ?, deskripsi = ?, maks_anggota = ? "
                "WHERE id = ?", (baru.nama, baru.kota, baru.level, baru.deskripsi,
                                 baru.maks_anggota, tim_id))
    kon.commit()


def hapus_tim(kon, tim_id, pengubah_id):
    """Menghapus tim beserta anggota, jadwal, riwayat, lowongan, undangan, dan ulasannya."""
    tim = _pastikan_kapten(kon, tim_id, pengubah_id)
    kon.execute("DELETE FROM review WHERE target_jenis = 'tim' AND target_id = ?", (tim_id,))
    kon.execute("DELETE FROM tim WHERE id = ?", (tim_id,))
    kon.commit()
    return tim


def ganti_kapten(kon, tim_id, pengubah_id, kapten_baru_id):
    tim = _pastikan_kapten(kon, tim_id, pengubah_id)
    tim.ganti_kapten(kapten_baru_id)       # aturan dicek di class Tim
    kon.execute("UPDATE tim SET kapten_id = ? WHERE id = ?", (kapten_baru_id, tim_id))
    kon.commit()


# ===============================================================
# Anggota
# ===============================================================

def tambah_anggota(kon, tim_id, user_id):
    """Dipanggil setelah undangan atau lamaran DITERIMA (bukan langsung oleh kapten)."""
    tim = ambil_tim(kon, tim_id)
    atlet = query_pengguna.ambil_pengguna(kon, user_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    if atlet is None or not atlet.punya_profil():
        raise ValueError("User belum punya profil atlet.")
    tim.tambah_anggota(atlet)       # aturan dicek di class Tim
    kon.execute("INSERT INTO anggota_tim (tim_id, user_id) VALUES (?, ?)", (tim_id, user_id))
    kon.commit()


def keluarkan_anggota(kon, tim_id, user_id):
    tim = ambil_tim(kon, tim_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    tim.keluarkan_anggota(user_id)  # kapten tidak boleh dikeluarkan
    kon.execute("DELETE FROM anggota_tim WHERE tim_id = ? AND user_id = ?", (tim_id, user_id))
    kon.commit()


# ===============================================================
# Jadwal latihan
# ===============================================================

def tambah_jadwal(kon, tim_id, hari, jam_mulai, jam_selesai, lokasi):
    if not (jam_mulai and jam_selesai and str(lokasi).strip()):
        raise ValueError("Jam mulai, jam selesai, dan lokasi wajib diisi.")
    j = JadwalLatihan(hari, jam_mulai, jam_selesai, lokasi.strip())
    kon.execute("INSERT INTO jadwal_latihan (tim_id, hari, jam_mulai, jam_selesai, lokasi) "
                "VALUES (?, ?, ?, ?, ?)", (tim_id, j.hari, j.jam_mulai, j.jam_selesai, j.lokasi))
    kon.commit()


def ambil_jadwal(kon, jadwal_id, tim_id):
    b = kon.execute("SELECT * FROM jadwal_latihan WHERE id = ? AND tim_id = ?",
                    (jadwal_id, tim_id)).fetchone()
    if b is None:
        raise ValueError("Jadwal tidak ditemukan.")
    return JadwalLatihan(b["hari"], b["jam_mulai"], b["jam_selesai"], b["lokasi"], b["id"])


def ubah_jadwal(kon, jadwal_id, tim_id, hari, jam_mulai, jam_selesai, lokasi):
    ambil_jadwal(kon, jadwal_id, tim_id)                 # pastikan milik tim ini
    if not (jam_mulai and jam_selesai and str(lokasi).strip()):
        raise ValueError("Jam mulai, jam selesai, dan lokasi wajib diisi.")
    j = JadwalLatihan(hari, jam_mulai, jam_selesai, lokasi.strip())
    kon.execute("UPDATE jadwal_latihan SET hari = ?, jam_mulai = ?, jam_selesai = ?, lokasi = ? "
                "WHERE id = ?", (j.hari, j.jam_mulai, j.jam_selesai, j.lokasi, jadwal_id))
    kon.commit()


def hapus_jadwal(kon, jadwal_id, tim_id):
    ambil_jadwal(kon, jadwal_id, tim_id)
    kon.execute("DELETE FROM jadwal_latihan WHERE id = ?", (jadwal_id,))
    kon.commit()


# ===============================================================
# Riwayat pertandingan
# ===============================================================

def _cek_pertandingan(lawan, tanggal, skor_tim, skor_lawan, kompetisi):
    if tanggal > waktu.hari_ini():
        raise ValueError("Riwayat pertandingan tidak boleh bertanggal di masa depan.")
    if not str(lawan).strip():
        raise ValueError("Nama lawan wajib diisi.")
    return Pertandingan(lawan.strip(), tanggal, skor_tim, skor_lawan, kompetisi)


def tambah_pertandingan(kon, tim_id, lawan, tanggal, skor_tim, skor_lawan, kompetisi=""):
    p = _cek_pertandingan(lawan, tanggal, skor_tim, skor_lawan, kompetisi)
    kon.execute("INSERT INTO pertandingan (tim_id, lawan, tanggal, skor_tim, skor_lawan, kompetisi) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (tim_id, p.lawan, p.tanggal.isoformat(), p.skor_tim, p.skor_lawan, p.kompetisi))
    kon.commit()


def ambil_pertandingan(kon, pertandingan_id, tim_id):
    b = kon.execute("SELECT * FROM pertandingan WHERE id = ? AND tim_id = ?",
                    (pertandingan_id, tim_id)).fetchone()
    if b is None:
        raise ValueError("Pertandingan tidak ditemukan.")
    return Pertandingan(b["lawan"], date.fromisoformat(b["tanggal"]), b["skor_tim"],
                        b["skor_lawan"], b["kompetisi"] or "", b["id"])


def ubah_pertandingan(kon, pertandingan_id, tim_id, lawan, tanggal, skor_tim, skor_lawan,
                      kompetisi=""):
    ambil_pertandingan(kon, pertandingan_id, tim_id)
    p = _cek_pertandingan(lawan, tanggal, skor_tim, skor_lawan, kompetisi)
    kon.execute("UPDATE pertandingan SET lawan = ?, tanggal = ?, skor_tim = ?, skor_lawan = ?, "
                "kompetisi = ? WHERE id = ?",
                (p.lawan, p.tanggal.isoformat(), p.skor_tim, p.skor_lawan, p.kompetisi,
                 pertandingan_id))
    kon.commit()


def hapus_pertandingan(kon, pertandingan_id, tim_id):
    ambil_pertandingan(kon, pertandingan_id, tim_id)
    kon.execute("DELETE FROM pertandingan WHERE id = ?", (pertandingan_id,))
    kon.commit()


# ===============================================================
# Lowongan pemain
# ===============================================================

def _baris_ke_lowongan(b, tim):
    return Lowongan(b["id"], tim, b["posisi"], b["level_min"], b["jumlah"],
                    b["deskripsi"] or "", b["status"])


def buat_lowongan(kon, tim_id, posisi, level_min, jumlah=1, deskripsi="", pembuat_id=None):
    tim = ambil_tim(kon, tim_id)
    if tim is None:
        raise ValueError("Tim tidak ditemukan.")
    if pembuat_id is not None and pembuat_id != tim.kapten_id:
        raise ValueError("Hanya kapten yang bisa memasang lowongan.")
    low = Lowongan(None, tim, posisi, level_min, jumlah, deskripsi)     # validasi
    cur = kon.execute("INSERT INTO lowongan (tim_id, posisi, level_min, jumlah, deskripsi) "
                      "VALUES (?, ?, ?, ?, ?)",
                      (tim_id, low.posisi, low.level_min, low.jumlah, low.deskripsi))
    kon.commit()
    return cur.lastrowid


def ambil_lowongan(kon, lowongan_id):
    b = kon.execute("SELECT * FROM lowongan WHERE id = ?", (lowongan_id,)).fetchone()
    return _baris_ke_lowongan(b, ambil_tim(kon, b["tim_id"])) if b else None


def semua_lowongan(kon, hanya_dibuka=False):
    """List objek Lowongan; cache_tim = {tim_id: objek Tim} supaya tim
    yang sama tidak di-query berkali-kali."""
    sql = "SELECT * FROM lowongan"
    if hanya_dibuka:
        sql += " WHERE status = 'dibuka'"
    sql += " ORDER BY id DESC"
    cache_tim = {}
    hasil = []
    for b in kon.execute(sql).fetchall():
        if b["tim_id"] not in cache_tim:
            cache_tim[b["tim_id"]] = ambil_tim(kon, b["tim_id"])
        hasil.append(_baris_ke_lowongan(b, cache_tim[b["tim_id"]]))
    return hasil


def lowongan_tim(kon, tim_id, hanya_dibuka=True):
    tim = ambil_tim(kon, tim_id)
    sql = "SELECT * FROM lowongan WHERE tim_id = ?"
    if hanya_dibuka:
        sql += " AND status = 'dibuka'"
    return [_baris_ke_lowongan(b, tim) for b in kon.execute(sql + " ORDER BY id DESC", (tim_id,))]


def _lowongan_milik_kapten(kon, lowongan_id, user_id):
    low = ambil_lowongan(kon, lowongan_id)
    if low is None:
        raise ValueError("Lowongan tidak ditemukan.")
    if low.tim.kapten_id != user_id:
        raise ValueError("Hanya kapten yang bisa mengubah lowongan ini.")
    return low


def ubah_lowongan(kon, lowongan_id, pengubah_id, posisi, level_min, jumlah, deskripsi):
    low = _lowongan_milik_kapten(kon, lowongan_id, pengubah_id)
    baru = Lowongan(low.id, low.tim, posisi, level_min, jumlah, deskripsi, low.status)
    kon.execute("UPDATE lowongan SET posisi = ?, level_min = ?, jumlah = ?, deskripsi = ? "
                "WHERE id = ?", (baru.posisi, baru.level_min, baru.jumlah, baru.deskripsi,
                                 lowongan_id))
    kon.commit()


def tutup_lowongan(kon, lowongan_id, pengubah_id):
    _lowongan_milik_kapten(kon, lowongan_id, pengubah_id)
    kon.execute("UPDATE lowongan SET status = 'ditutup' WHERE id = ?", (lowongan_id,))
    kon.commit()


def buka_lagi_lowongan(kon, lowongan_id, pengubah_id):
    _lowongan_milik_kapten(kon, lowongan_id, pengubah_id)
    kon.execute("UPDATE lowongan SET status = 'dibuka' WHERE id = ?", (lowongan_id,))
    kon.commit()


def hapus_lowongan(kon, lowongan_id, pengubah_id):
    _lowongan_milik_kapten(kon, lowongan_id, pengubah_id)
    kon.execute("DELETE FROM lowongan WHERE id = ?", (lowongan_id,))   # lamaran ikut terhapus
    kon.commit()
