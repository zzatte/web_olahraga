"""
routes/review.py — Mengirim ulasan & rating bintang 1-5 untuk tim atau penyelenggara.

Halaman:
    /review/<target_jenis>/<target_id>  (POST)  simpan ulasan baru

Konsep DDP 1:
- Pemanggilan logika anti-curang dari database/query_review.py -> core/rating.py
- try/except ValueError untuk validasi bintang & aturan anti-curang
"""

from flask import Blueprint, abort, flash, g, redirect, request, url_for

from database import query_review
from routes.bantuan import alamat_aman, ambil_db, login_required

bp = Blueprint("review", __name__)


@bp.route("/review/<target_jenis>/<int:target_id>", methods=["POST"])
@login_required
def kirim(target_jenis, target_id):
    if target_jenis not in ("tim", "penyelenggara"):
        abort(404)

    tujuan = alamat_aman(request.form.get("kembali"))
    if not tujuan:
        tujuan = (url_for("tim.detail", tim_id=target_id)
                  if target_jenis == "tim" else url_for("lomba.daftar"))

    try:
        bintang = int(request.form.get("bintang", 0))
        komentar = request.form.get("komentar", "").strip()
        query_review.tambah_review(
            ambil_db(), g.user.id, target_jenis, target_id, bintang, komentar)
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
    else:
        flash("Ulasan berhasil dikirim.", "sukses")
    return redirect(tujuan)
