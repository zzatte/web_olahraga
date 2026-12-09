"""
routes/verifikasi.py — Upload dan akses file bukti prestasi atlet.

Halaman:
    /prestasi/<id>/bukti  (POST)  upload bukti prestasi milik sendiri
    /bukti/<id>           (GET)   lihat file bukti (hanya pemilik atau admin)

Konsep DDP 1:
- File handling via core/verifikasi.py (open(..., "wb"), os.path)
- try/except ValueError untuk validasi ukuran, ekstensi, dan transisi status
- Kontrol akses (403) agar file bukti di uploads/ tidak bisa diakses sembarang orang
"""

from flask import (Blueprint, abort, flash, g, redirect, request,
                   send_from_directory, url_for)

import config
from core import verifikasi
from database import query_pengguna
from routes.bantuan import ambil_db, login_required

bp = Blueprint("verifikasi", __name__)


@bp.route("/prestasi/<int:prestasi_id>/bukti", methods=["POST"])
@login_required
def upload_bukti(prestasi_id):
    kon = ambil_db()
    prestasi = query_pengguna.ambil_prestasi(kon, prestasi_id)
    if prestasi is None:
        abort(404)
    if prestasi.atlet_id != g.user.id:
        abort(403)

    berkas = request.files.get("bukti")
    if berkas is None or not berkas.filename:
        flash("Pilih file bukti terlebih dahulu.", "error")
        return redirect(url_for("profil.publik", username=g.user.username))

    file_lama = prestasi.file_bukti
    try:
        nama_baru = verifikasi.simpan_file_bukti(
            berkas.read(), berkas.filename, g.user.id)
        prestasi.file_bukti = nama_baru
        verifikasi.ubah_status(prestasi, "menunggu", g.user)
        query_pengguna.simpan_prestasi(kon, prestasi)
    except ValueError as e:
        flash(str(e), "error")
    else:
        if file_lama and file_lama != nama_baru:
            verifikasi.hapus_file_bukti(file_lama)
        flash("Bukti prestasi diunggah dan menunggu verifikasi admin.", "sukses")
    return redirect(url_for("profil.publik", username=g.user.username))


@bp.route("/bukti/<int:prestasi_id>")
@login_required
def lihat_bukti(prestasi_id):
    prestasi = query_pengguna.ambil_prestasi(ambil_db(), prestasi_id)
    if prestasi is None:
        abort(404)
    if prestasi.atlet_id != g.user.id and not g.user.is_admin():
        abort(403)
    if not prestasi.file_bukti:
        abort(404)
    return send_from_directory(config.FOLDER_UPLOAD, prestasi.file_bukti)
