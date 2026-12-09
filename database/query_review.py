"""
database/query_review.py — Menyimpan dan mengambil ulasan.

Konsep DDP 1:
- Memanggil logika aturan dari core/rating.py sebelum menyimpan
- Tuple unpacking: boleh, pesan = ...
"""

from datetime import date

from core import rating
from core.models import Review
from database import query_tim


def _baris_ke_review(b):
    return Review(b["id"], b["penulis_id"], b["target_jenis"], b["target_id"],
                  b["bintang"], b["komentar"] or "", date.fromisoformat(b["dibuat"]))


def review_untuk(kon, target_jenis, target_id):
    """Semua ulasan untuk satu tim atau satu penyelenggara."""
    return [_baris_ke_review(b) for b in kon.execute(
        "SELECT * FROM review WHERE target_jenis = ? AND target_id = ? ORDER BY id DESC",
        (target_jenis, target_id)).fetchall()]


def tambah_review(kon, penulis_id, target_jenis, target_id, bintang, komentar=""):
    """Menambah ulasan setelah lolos aturan anti-curang."""
    r = Review(None, penulis_id, target_jenis, target_id, bintang, komentar)  # validasi 1-5

    kapten_id = None
    if target_jenis == "tim":
        tim = query_tim.ambil_tim(kon, target_id)
        if tim is None:
            raise ValueError("Tim tidak ditemukan.")
        kapten_id = tim.kapten_id

    boleh, pesan = rating.boleh_review(
        penulis_id, target_jenis, target_id,
        review_untuk(kon, target_jenis, target_id), kapten_id)
    if not boleh:
        raise ValueError(pesan)

    cur = kon.execute(
        "INSERT INTO review (penulis_id, target_jenis, target_id, bintang, komentar) "
        "VALUES (?, ?, ?, ?, ?)",
        (r.penulis_id, r.target_jenis, r.target_id, r.bintang, r.komentar),
    )
    kon.commit()
    return cur.lastrowid


def ringkasan_untuk(kon, target_jenis, target_id):
    """Shortcut: langsung dapat dictionary ringkasan rating."""
    return rating.ringkasan_rating(review_untuk(kon, target_jenis, target_id))


def review_dengan_penulis(kon, target_jenis, target_id):
    """[(review, penulis), ...] untuk ditampilkan di halaman, terbaru dulu."""
    from database import query_pengguna
    return [(r, query_pengguna.ambil_pengguna(kon, r.penulis_id))
            for r in review_untuk(kon, target_jenis, target_id)]
