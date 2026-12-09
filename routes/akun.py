"""
routes/akun.py — Pengaturan akun: ganti password, hubungkan Google, hapus akun.

Halaman:
    /akun                       halaman pengaturan (wajib login)
    /akun/password     (POST)   ganti / buat password
    /akun/google       (POST)   hubungkan akun Google (lewat halaman login Google)
    /akun/google/putus (POST)   putuskan akun Google
    /akun/hapus        (POST)   hapus akun beserta datanya

Konsep DDP 1:
- try/except/else untuk menampilkan pesan validasi
- Dictionary session sebagai penanda sementara ("google_hubungkan")
"""

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from database import query_pengguna
from routes.auth import google_aktif
from routes.bantuan import ambil_db, keluarkan_sesi, login_required

bp = Blueprint("akun", __name__)


@bp.route("/akun")
@login_required
def pengaturan():
    return render_template("akun/pengaturan.html", google_aktif=google_aktif())


@bp.route("/akun/password", methods=["POST"])
@login_required
def ganti_password():
    try:
        query_pengguna.ganti_password(
            ambil_db(), g.user.id, request.form.get("password_lama", ""),
            request.form.get("password_baru", ""), request.form.get("konfirmasi", ""))
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Password berhasil disimpan.", "sukses")
    return redirect(url_for("akun.pengaturan"))


@bp.route("/akun/google", methods=["POST"])
@login_required
def hubungkan_google():
    # Penanda: saat Google mengembalikan user, akun yang SEDANG LOGIN ditautkan
    session["google_hubungkan"] = True
    return redirect(url_for("auth.masuk_google"))


@bp.route("/akun/google/putus", methods=["POST"])
@login_required
def putuskan_google():
    try:
        query_pengguna.putuskan_google(ambil_db(), g.user.id)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Akun Google diputuskan.", "info")
    return redirect(url_for("akun.pengaturan"))


@bp.route("/akun/hapus", methods=["POST"])
@login_required
def hapus():
    try:
        query_pengguna.hapus_akun(ambil_db(), g.user.id, request.form.get("konfirmasi", ""))
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("akun.pengaturan"))
    keluarkan_sesi()
    flash("Akunmu sudah dihapus. Terima kasih sudah memakai aplikasi ini.", "info")
    return redirect(url_for("beranda"))
