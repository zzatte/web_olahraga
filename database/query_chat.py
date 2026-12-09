"""
database/query_chat.py — Menyimpan dan mengambil pesan chat.

Aturan "hanya teman yang bisa chat" dicek di core/chat.py.

Konsep DDP 1:
- Fungsi CRUD
- Memakai fungsi dari modul lain (core.chat, query_teman)
"""

from core import chat
from core.models import Pesan
from database import query_pengguna, query_teman


def _baris_ke_pesan(b):
    return Pesan(b["id"], b["pengirim_id"], b["penerima_id"], b["isi"], b["dibuat"],
                 b["dibaca"] == 1)


def kirim(kon, pengirim_id, penerima_id, isi):
    chat.cek_boleh_chat(pengirim_id, penerima_id, query_teman.relasi_user(kon, pengirim_id))
    p = Pesan(None, pengirim_id, penerima_id, isi)          # validasi isi pesan
    cur = kon.execute("INSERT INTO pesan (pengirim_id, penerima_id, isi, dibuat) VALUES (?, ?, ?, ?)",
                      (p.pengirim_id, p.penerima_id, p.isi, p.dibuat))
    kon.commit()
    p.id = cur.lastrowid
    return p


def percakapan(kon, saya_id, orang_id, setelah_id=0):
    """Pesan antara dua orang, urut dari yang terlama.
    setelah_id: hanya pesan yang lebih baru (untuk memuat pesan baru)."""
    return [_baris_ke_pesan(b) for b in kon.execute(
        "SELECT * FROM pesan WHERE id > ? AND ((pengirim_id = ? AND penerima_id = ?) OR "
        "(pengirim_id = ? AND penerima_id = ?)) ORDER BY id",
        (setelah_id, saya_id, orang_id, orang_id, saya_id))]


def tandai_dibaca(kon, saya_id, orang_id):
    kon.execute("UPDATE pesan SET dibaca = 1 WHERE penerima_id = ? AND pengirim_id = ? AND dibaca = 0",
                (saya_id, orang_id))
    kon.commit()


def daftar_percakapan(kon, saya_id):
    """[(lawan, ringkasan), ...] — ringkasan dari core.chat.ringkasan_percakapan."""
    semua = [_baris_ke_pesan(b) for b in kon.execute(
        "SELECT * FROM pesan WHERE pengirim_id = ? OR penerima_id = ?", (saya_id, saya_id))]
    hasil = []
    for data in chat.ringkasan_percakapan(saya_id, semua):
        lawan = query_pengguna.ambil_pengguna(kon, data["lawan_id"])
        if lawan:
            hasil.append((lawan, data))
    return hasil


def jumlah_belum_dibaca(kon, user_id):
    return kon.execute("SELECT COUNT(*) FROM pesan WHERE penerima_id = ? AND dibaca = 0",
                       (user_id,)).fetchone()[0]
