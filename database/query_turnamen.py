"""
database/query_turnamen.py — Menambah, mengambil, dan menyetujui info lomba.

Aturan persetujuan:
- Lomba dari PENYELENGGARA atau ADMIN langsung tampil ("disetujui").
- Lomba dari ATLET biasa masuk antrean ("menunggu") dan baru tampil
  setelah disetujui admin. Tujuannya mencegah lomba abal-abal.

Konsep DDP 1:
- Dictionary sebagai input form (data["nama"], data.get("online"))
- Konversi tipe data: str -> date, str -> int, int -> bool
- Ekspresi kondisional: "disetujui" if ... else "menunggu"
"""

from datetime import date

from core import turnamen as logika_turnamen
from core import validasi
from core.models import Turnamen
from database import query_pengguna


def _baris_ke_turnamen(b):
    return Turnamen(
        b["id"], b["nama"], b["olahraga"], b["penyelenggara_id"],
        date.fromisoformat(b["buka_daftar"]), date.fromisoformat(b["tutup_daftar"]),
        date.fromisoformat(b["tanggal_mulai"]), date.fromisoformat(b["tanggal_selesai"]),
        b["online"] == 1, b["lokasi"] or "", b["biaya"], b["total_hadiah"],
        b["link_daftar"] or "", b["deskripsi"] or "",
        b["status_persetujuan"], b["catatan_admin"] or "",
    )


def tambah_turnamen(kon, data, penyelenggara_id, hari_ini=None):
    """Fitur "Tambah Lomba". Semua pengguna yang login boleh mengirim.

    `data` = dictionary dari form, contoh:
        {"nama": "Futsal Cup", "olahraga": "Futsal",
         "buka_daftar": "2026-12-01", "tutup_daftar": "2026-12-15",
         "tanggal_mulai": "2026-12-20", "tanggal_selesai": "2026-12-21",
         "online": False, "lokasi": "GOR Depok",
         "biaya": "150000", "total_hadiah": "5000000",
         "link_daftar": "https://...", "deskripsi": "..."}

    Mengembalikan tuple (id_lomba, status_persetujuan).
    """
    pengguna = query_pengguna.ambil_pengguna(kon, penyelenggara_id)
    if pengguna is None:
        raise ValueError("Login dulu untuk menambah lomba.")

    # 1) Konversi teks form -> tipe data yang benar
    buka = logika_turnamen.parse_tanggal(data.get("buka_daftar"), "Tanggal buka pendaftaran")
    tutup = logika_turnamen.parse_tanggal(data.get("tutup_daftar"), "Tanggal tutup pendaftaran")
    mulai = logika_turnamen.parse_tanggal(data.get("tanggal_mulai"), "Tanggal mulai")
    selesai = logika_turnamen.parse_tanggal(data.get("tanggal_selesai"), "Tanggal selesai")
    biaya = validasi.angka_bulat(data.get("biaya", 0), "Biaya pendaftaran")
    hadiah = validasi.angka_bulat(data.get("total_hadiah", 0), "Total hadiah")
    online = bool(data.get("online"))
    link = validasi.validasi_link(data.get("link_daftar"), "Link pendaftaran")

    # 2) Cek aturan tanggal & angka
    errors = logika_turnamen.validasi_turnamen(
        buka, tutup, mulai, selesai, biaya, hadiah, online, data.get("lokasi"), hari_ini)
    if errors:
        raise ValueError(" ".join(errors))

    # 3) Tentukan status awal berdasarkan role pengirim
    status = "disetujui" if pengguna.lomba_langsung_disetujui() else "menunggu"

    # 4) Buat objek (validasi nama & olahraga), lalu simpan
    t = Turnamen(None, data.get("nama"), data.get("olahraga"), penyelenggara_id,
                 buka, tutup, mulai, selesai, online, data.get("lokasi", ""),
                 biaya, hadiah, link, data.get("deskripsi", ""),
                 status)

    cur = kon.execute(
        """INSERT INTO turnamen (nama, olahraga, penyelenggara_id, buka_daftar,
               tutup_daftar, tanggal_mulai, tanggal_selesai, online, lokasi,
               biaya, total_hadiah, link_daftar, deskripsi, status_persetujuan)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (t.nama, t.olahraga, t.penyelenggara_id, t.buka_daftar.isoformat(),
         t.tutup_daftar.isoformat(), t.tanggal_mulai.isoformat(),
         t.tanggal_selesai.isoformat(), int(t.online), t.lokasi,
         t.biaya, t.total_hadiah, t.link_daftar, t.deskripsi, t.status_persetujuan),
    )
    kon.commit()
    return cur.lastrowid, status


def ambil_turnamen(kon, turnamen_id):
    b = kon.execute("SELECT * FROM turnamen WHERE id = ?", (turnamen_id,)).fetchone()
    return _baris_ke_turnamen(b) if b else None


def semua_turnamen(kon, hanya_disetujui=True):
    """Lomba untuk halaman publik. Default: hanya yang sudah disetujui."""
    sql = "SELECT * FROM turnamen"
    if hanya_disetujui:
        sql += " WHERE status_persetujuan = 'disetujui'"
    sql += " ORDER BY tanggal_mulai"
    return [_baris_ke_turnamen(b) for b in kon.execute(sql).fetchall()]


def turnamen_penyelenggara(kon, penyelenggara_id):
    """Semua lomba kiriman satu user (termasuk yang menunggu/ditolak),
    untuk ditampilkan di halaman milik user itu sendiri."""
    return [_baris_ke_turnamen(b) for b in kon.execute(
        "SELECT * FROM turnamen WHERE penyelenggara_id = ? ORDER BY tanggal_mulai DESC",
        (penyelenggara_id,)).fetchall()]


# ===============================================================
# Persetujuan admin
# ===============================================================

def turnamen_menunggu(kon):
    """Antrean lomba yang perlu dicek admin."""
    return [_baris_ke_turnamen(b) for b in kon.execute(
        "SELECT * FROM turnamen WHERE status_persetujuan = 'menunggu' ORDER BY id"
    ).fetchall()]


def putuskan_turnamen(kon, turnamen_id, admin, setuju, catatan=""):
    """Admin menyetujui (setuju=True) atau menolak (setuju=False) lomba."""
    if admin is None or not admin.is_admin():
        raise ValueError("Hanya admin yang bisa menyetujui lomba.")

    t = ambil_turnamen(kon, turnamen_id)
    if t is None:
        raise ValueError("Lomba tidak ditemukan.")
    if t.status_persetujuan != "menunggu":
        raise ValueError("Lomba ini sudah diputuskan sebelumnya.")
    if not setuju and not catatan.strip():
        raise ValueError("Tulis alasan penolakan.")

    status_baru = "disetujui" if setuju else "ditolak"
    kon.execute("UPDATE turnamen SET status_persetujuan = ?, catatan_admin = ? WHERE id = ?",
                (status_baru, catatan.strip(), turnamen_id))
    kon.commit()
    return status_baru
