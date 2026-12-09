"""
routes/review.py — Memberi ulasan (bintang 1-5) untuk tim dan penyelenggara lomba.

Aksi (POST, wajib login):
    /tim/<id>/ulasan
    /penyelenggara/<id>/ulasan

Aturan anti-curang (satu ulasan per orang, kapten tidak menilai timnya
sendiri, tidak menilai diri sendiri) dicek di core/rating.py.
"""

from flask import Blueprint, flash, g, request, url_for

from database import query_review
from routes.bantuan import ambil_db, kembali_ke, login_required

bp = Blueprint("review", __name__)


def _simpan(jenis, target_id, kembali_default):
    try:
        query_review.tambah_review(ambil_db(), g.user.id, jenis, target_id,
                                   request.form.get("bintang", ""),
                                   request.form.get("komentar", ""))
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Terima kasih, ulasanmu tersimpan.", "sukses")
    return kembali_ke(kembali_default)


@bp.route("/tim/<int:tim_id>/ulasan", methods=["POST"])
@login_required
def ulasan_tim(tim_id):
    return _simpan("tim", tim_id, url_for("tim.detail", tim_id=tim_id))


@bp.route("/penyelenggara/<int:user_id>/ulasan", methods=["POST"])
@login_required
def ulasan_penyelenggara(user_id):
    return _simpan("penyelenggara", user_id, url_for("lomba.daftar"))
