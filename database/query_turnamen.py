"""
database/query_turnamen.py — Menambah dan mengambil info lomba.

Konsep DDP 1:
- Dictionary sebagai input form (data["nama"], data.get("online"))
- Konversi tipe data: str -> date, str -> int, int -> bool
- Menggabungkan validasi dari beberapa modul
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
    )


def tambah_turnamen(kon, data, penyelenggara_id, hari_ini=None):
    """Fitur "Tambah Lomba".

    `data` = dictionary dari form, contoh:
        {"nama": "Futsal Cup", "olahraga": "Futsal",
         "buka_daftar": "2026-12-01", "tutup_daftar": "2026-12-15",
         "tanggal_mulai": "2026-12-20", "tanggal_selesai": "2026-12-21",
         "online": False, "lokasi": "GOR Depok",
         "biaya": "150000", "total_hadiah": "5000000",
         "link_daftar": "https://...", "deskripsi": "..."}
    """
    pengguna = query_pengguna.ambil_pengguna(kon, penyelenggara_id)
    if pengguna is None or not pengguna.bisa_buat_turnamen():
        raise ValueError("Hanya akun penyelenggara yang bisa menambah lomba.")

    # 1) Konversi teks form -> tipe data yang benar
    buka = logika_turnamen.parse_tanggal(data.get("buka_daftar"), "Tanggal buka pendaftaran")
    tutup = logika_turnamen.parse_tanggal(data.get("tutup_daftar"), "Tanggal tutup pendaftaran")
    mulai = logika_turnamen.parse_tanggal(data.get("tanggal_mulai"), "Tanggal mulai")
    selesai = logika_turnamen.parse_tanggal(data.get("tanggal_selesai"), "Tanggal selesai")
    biaya = validasi.angka_bulat(data.get("biaya", 0), "Biaya pendaftaran")
    hadiah = validasi.angka_bulat(data.get("total_hadiah", 0), "Total hadiah")
    online = bool(data.get("online"))

    # 2) Cek aturan tanggal & angka
    errors = logika_turnamen.validasi_turnamen(
        buka, tutup, mulai, selesai, biaya, hadiah, online, data.get("lokasi"), hari_ini)
    if errors:
        raise ValueError(" ".join(errors))

    # 3) Buat objek (validasi nama & olahraga), lalu simpan
    t = Turnamen(None, data.get("nama"), data.get("olahraga"), penyelenggara_id,
                 buka, tutup, mulai, selesai, online, data.get("lokasi", ""),
                 biaya, hadiah, data.get("link_daftar", ""), data.get("deskripsi", ""))

    cur = kon.execute(
        """INSERT INTO turnamen (nama, olahraga, penyelenggara_id, buka_daftar,
               tutup_daftar, tanggal_mulai, tanggal_selesai, online, lokasi,
               biaya, total_hadiah, link_daftar, deskripsi)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (t.nama, t.olahraga, t.penyelenggara_id, t.buka_daftar.isoformat(),
         t.tutup_daftar.isoformat(), t.tanggal_mulai.isoformat(),
         t.tanggal_selesai.isoformat(), int(t.online), t.lokasi,
         t.biaya, t.total_hadiah, t.link_daftar, t.deskripsi),
    )
    kon.commit()
    return cur.lastrowid


def ambil_turnamen(kon, turnamen_id):
    b = kon.execute("SELECT * FROM turnamen WHERE id = ?", (turnamen_id,)).fetchone()
    return _baris_ke_turnamen(b) if b else None


def semua_turnamen(kon):
    return [_baris_ke_turnamen(b) for b in
            kon.execute("SELECT * FROM turnamen ORDER BY tanggal_mulai").fetchall()]


def turnamen_penyelenggara(kon, penyelenggara_id):
    return [_baris_ke_turnamen(b) for b in kon.execute(
        "SELECT * FROM turnamen WHERE penyelenggara_id = ? ORDER BY tanggal_mulai DESC",
        (penyelenggara_id,)).fetchall()]
