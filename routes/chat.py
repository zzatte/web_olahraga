"""
routes/chat.py — Chat antar teman (hanya teman yang bisa chat).

Halaman:
    /chat                         daftar percakapan
    /chat/<username>              isi percakapan + form kirim pesan
    /chat/<username>/baru         pesan baru dalam format JSON (dipanggil
                                  JavaScript setiap beberapa detik)

Konsep DDP 1:
- Dictionary -> JSON (jsonify) untuk dikirim ke JavaScript
- List comprehension untuk mengubah objek menjadi dictionary
"""

from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, url_for

from core import chat, pertemanan
from database import query_chat, query_pengguna, query_teman
from routes.bantuan import ambil_db, login_required

bp = Blueprint("chat", __name__)


def _lawan_atau_404(username):
    orang = query_pengguna.ambil_pengguna_by_username(ambil_db(), username)
    if orang is None or orang.id == g.user.id:
        abort(404)
    return orang


def _ke_dict(p):
    """Objek Pesan -> dictionary sederhana untuk JSON."""
    return {"id": p.id, "isi": p.isi, "milik_saya": p.pengirim_id == g.user.id,
            "waktu": chat.waktu_singkat(p.dibuat)}


@bp.route("/chat")
@login_required
def daftar():
    kon = ambil_db()
    percakapan = query_chat.daftar_percakapan(kon, g.user.id)
    sudah_ada = {lawan.id for lawan, _data in percakapan}       # set id
    # Teman yang belum pernah diajak chat, supaya bisa mulai percakapan baru
    teman_lain = [t for t in query_teman.daftar_teman(kon, g.user.id) if t.id not in sudah_ada]
    return render_template("chat/daftar.html", percakapan=percakapan, teman_lain=teman_lain)


@bp.route("/chat/<username>", methods=["GET", "POST"])
@login_required
def percakapan(username):
    kon = ambil_db()
    orang = _lawan_atau_404(username)
    masih_teman = pertemanan.status_hubungan(
        g.user.id, orang.id, query_teman.relasi_user(kon, g.user.id)) == "teman"

    if request.method == "POST":
        try:
            query_chat.kirim(kon, g.user.id, orang.id, request.form.get("isi", ""))
        except ValueError as e:
            flash(str(e), "error")
        return redirect(url_for("chat.percakapan", username=orang.username))

    if not masih_teman and not query_chat.percakapan(kon, g.user.id, orang.id):
        flash("Chat hanya bisa dengan teman. Kirim permintaan pertemanan dulu.", "info")
        return redirect(url_for("profil.publik", username=orang.username))

    query_chat.tandai_dibaca(kon, g.user.id, orang.id)
    return render_template("chat/percakapan.html", orang=orang, masih_teman=masih_teman,
                           daftar_pesan=[_ke_dict(p) for p in
                                         query_chat.percakapan(kon, g.user.id, orang.id)])


@bp.route("/chat/<username>/baru")
@login_required
def pesan_baru(username):
    kon = ambil_db()
    orang = _lawan_atau_404(username)
    setelah = request.args.get("setelah", 0, type=int)
    baru = query_chat.percakapan(kon, g.user.id, orang.id, setelah_id=setelah)
    query_chat.tandai_dibaca(kon, g.user.id, orang.id)
    return jsonify([_ke_dict(p) for p in baru])
