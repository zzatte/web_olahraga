"""
routes/notifikasi.py — Satu halaman untuk semua hal yang menunggu jawaban.

Halaman:
    /notifikasi                         undangan tim, lamaran masuk (kapten),
                                        lamaran saya, permintaan teman
Aksi (POST):
    /undangan/<id>/terima|tolak         atlet menjawab undangan tim

Konsep DDP 1:
- Satu route mengumpulkan data dari beberapa modul database
"""

from flask import Blueprint, abort, flash, g, render_template, url_for

from database import query_keanggotaan, query_teman
from routes.bantuan import ambil_db, kembali_ke, login_required

bp = Blueprint("notifikasi", __name__)


@bp.route("/notifikasi")
@login_required
def daftar():
    kon = ambil_db()
    return render_template(
        "notifikasi.html",
        undangan=query_keanggotaan.undangan_untuk_user(kon, g.user.id),
        lamaran_masuk=query_keanggotaan.lamaran_masuk(kon, g.user.id),
        lamaran_saya=query_keanggotaan.lamaran_saya(kon, g.user.id),
        permintaan_teman=query_teman.permintaan_masuk(kon, g.user.id),
    )


@bp.route("/undangan/<int:undangan_id>/<jawaban>", methods=["POST"])
@login_required
def jawab_undangan(undangan_id, jawaban):
    if jawaban not in ("terima", "tolak"):
        abort(404)
    try:
        query_keanggotaan.jawab_undangan(ambil_db(), undangan_id, g.user.id, jawaban == "terima")
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Selamat, kamu sudah bergabung ke tim!" if jawaban == "terima"
              else "Undangan ditolak.", "sukses" if jawaban == "terima" else "info")
    return kembali_ke(url_for("notifikasi.daftar"))
