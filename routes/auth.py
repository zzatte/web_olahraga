"""
routes/auth.py — Daftar, masuk, dan keluar.

Keputusan tim:
- Semua yang mendaftar otomatis menjadi ATLET.
- Masuk dengan USERNAME + password, atau dengan akun GOOGLE.
- Daftar lewat Google tetap wajib memilih username (untuk profil).
- Ada pilihan "Ingat saya" (tetap login 30 hari).

Halaman:
    /daftar                 form daftar akun
    /masuk                  form masuk
    /keluar        (POST)   keluar
    /masuk/google           mengarahkan ke halaman login Google
    /masuk/google/kembali   Google mengembalikan user ke sini
    /daftar/google          pilih username untuk akun Google baru
    /lupa-password          minta link reset password lewat email
    /reset-password/<token> buat password baru

Keamanan: akun Google TIDAK ditautkan otomatis ke akun yang emailnya sama.
Penautan hanya bisa dilakukan dari halaman Akun setelah login.

Konsep DDP 1:
- Blueprint = kumpulan route satu fitur
- request.form: dictionary isi form
- try/except ValueError: menampilkan pesan error validasi ke user
"""

from flask import (Blueprint, current_app, flash, g, redirect, render_template,
                   request, session, url_for)

import config
from core import auth, google_oauth, kirim_email
from database import query_pengguna
from routes.bantuan import alamat_aman, ambil_db, keluarkan_sesi, masukkan_sesi

bp = Blueprint("auth", __name__)


def google_aktif():
    """True jika Client ID & Secret Google sudah diisi di .env."""
    return bool(current_app.config["GOOGLE_CLIENT_ID"]
                and current_app.config["GOOGLE_CLIENT_SECRET"])


def _arahkan_setelah_masuk(pengguna, tujuan=None):
    """Tujuan setelah login: halaman yang tadi ingin dibuka (tujuan),
    atau isi profil jika belum lengkap, atau beranda."""
    if alamat_aman(tujuan):
        return redirect(tujuan)
    if not pengguna.punya_profil() and pengguna.role == "atlet":
        return redirect(url_for("profil.edit"))
    return redirect(url_for("beranda"))


# ===============================================================
# Daftar dengan username
# ===============================================================

@bp.route("/daftar", methods=["GET", "POST"])
def daftar():
    if g.user:
        return redirect(url_for("beranda"))

    # isi_form dikirim balik ke template supaya user tidak mengetik ulang
    isi_form = {"nama": "", "username": "", "email": ""}

    if request.method == "POST":
        # .get(kunci, "") aman jika kolom tidak dikirim; .strip() buang spasi
        isi_form = {k: request.form.get(k, "").strip() for k in isi_form}
        try:
            user_id = query_pengguna.daftar_akun(
                ambil_db(), isi_form["username"], isi_form["email"], isi_form["nama"],
                request.form.get("password", ""), request.form.get("konfirmasi", ""))
        except ValueError as e:
            flash(str(e), "error")
        else:
            # else: hanya jalan jika TIDAK ada error di blok try
            pengguna = query_pengguna.ambil_pengguna(ambil_db(), user_id)
            masukkan_sesi(pengguna)
            flash(f"Selamat datang, {pengguna.nama}! Lengkapi profilmu dulu ya.", "sukses")
            return redirect(url_for("profil.edit"))

    return render_template("auth/daftar.html", isi_form=isi_form,
                           google_aktif=google_aktif())


# ===============================================================
# Masuk & keluar
# ===============================================================

@bp.route("/masuk", methods=["GET", "POST"])
def masuk():
    if g.user:
        return redirect(url_for("beranda"))

    username = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        ingat = request.form.get("ingat") == "1"      # checkbox dicentang?

        terdaftar = query_pengguna.ambil_pengguna_by_username(ambil_db(), username)
        if terdaftar and terdaftar.password_hash == "":
            flash("Akun ini dibuat lewat Google. Gunakan tombol Masuk dengan Google.", "error")
        else:
            pengguna = query_pengguna.login(ambil_db(), username, password)
            if pengguna is None:
                # Pesan sengaja dibuat umum: tidak memberi tahu mana yang salah
                flash("Username atau password salah.", "error")
            else:
                masukkan_sesi(pengguna, ingat)
                flash(f"Halo, {pengguna.nama}!", "sukses")
                return _arahkan_setelah_masuk(pengguna, request.args.get("next"))

    return render_template("auth/masuk.html", username=username,
                           google_aktif=google_aktif(),
                           next=request.args.get("next", ""))


@bp.route("/keluar", methods=["POST"])
def keluar():
    # POST (bukan link biasa) supaya tidak bisa dipicu dari situs lain
    keluarkan_sesi()
    flash("Kamu sudah keluar.", "info")
    return redirect(url_for("beranda"))


# ===============================================================
# Masuk dengan Google
# ===============================================================

def _alamat_kembali():
    """Alamat yang didaftarkan di Google Cloud Console (harus sama persis)."""
    return url_for("auth.google_kembali", _external=True)


@bp.route("/masuk/google")
def masuk_google():
    if not google_aktif():
        flash("Login Google belum diaktifkan.", "error")
        return redirect(url_for("auth.masuk"))

    state = google_oauth.buat_state()
    session["google_state"] = state
    session["google_ingat"] = request.args.get("ingat") == "1"
    if alamat_aman(request.args.get("next")):
        session["tujuan_setelah_masuk"] = request.args["next"]

    url = google_oauth.buat_url_login(
        current_app.config["GOOGLE_CLIENT_ID"], _alamat_kembali(), state)
    return redirect(url)


@bp.route("/masuk/google/kembali")
def google_kembali():
    if request.args.get("error"):                 # user menekan "Batal" di Google
        flash("Masuk dengan Google dibatalkan.", "info")
        return redirect(url_for("auth.masuk"))

    # Cocokkan state untuk memastikan balasan ini memang dari permintaan kita
    state_tersimpan = session.pop("google_state", None)
    if not state_tersimpan or state_tersimpan != request.args.get("state"):
        flash("Sesi login Google tidak valid. Coba lagi.", "error")
        return redirect(url_for("auth.masuk"))

    try:
        token = google_oauth.tukar_kode(
            request.args.get("code", ""), current_app.config["GOOGLE_CLIENT_ID"],
            current_app.config["GOOGLE_CLIENT_SECRET"], _alamat_kembali())
        profil_google = google_oauth.ambil_profil(token)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("auth.masuk"))

    kon = ambil_db()
    ingat = session.get("google_ingat", False)
    pemilik = query_pengguna.ambil_pengguna_by_google(kon, profil_google["google_id"])

    # A) Mode "Hubungkan Google" dari halaman Akun (user SUDAH login)
    if session.pop("google_hubungkan", False) and g.user:
        if pemilik and pemilik.id != g.user.id:
            flash("Akun Google ini sudah terhubung ke akun lain.", "error")
        else:
            query_pengguna.tautkan_google(kon, g.user.id, profil_google["google_id"])
            flash("Akun Google berhasil dihubungkan.", "sukses")
        return redirect(url_for("akun.pengaturan"))

    # B) Sudah pernah terhubung -> langsung masuk
    if pemilik:
        tujuan = session.get("tujuan_setelah_masuk")   # baca sebelum session dikosongkan
        masukkan_sesi(pemilik, ingat)
        flash(f"Halo, {pemilik.nama}!", "sukses")
        return _arahkan_setelah_masuk(pemilik, tujuan)

    # C) Email sudah dipakai akun lain -> TIDAK ditautkan otomatis.
    #    (Email saat daftar tidak diverifikasi, jadi penautan otomatis bisa
    #    dipakai orang lain untuk mengambil alih akun.)
    if query_pengguna.ambil_pengguna_by_email(kon, profil_google["email"]):
        flash("Email ini sudah terdaftar. Masuk dengan username & password, lalu "
              "hubungkan Google dari halaman Akun.", "info")
        return redirect(url_for("auth.masuk"))

    # D) Benar-benar baru -> minta pilih username dulu
    session["google_baru"] = profil_google
    return redirect(url_for("auth.daftar_google"))


@bp.route("/daftar/google", methods=["GET", "POST"])
def daftar_google():
    profil_google = session.get("google_baru")
    if not profil_google:
        return redirect(url_for("auth.masuk"))

    kon = ambil_db()
    nama = profil_google["nama"]
    # lambda: fungsi singkat tanpa nama, dikirim sebagai argumen
    username = auth.usulkan_username(
        profil_google["email"], lambda u: query_pengguna.username_sudah_dipakai(kon, u))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        nama = request.form.get("nama", "").strip()
        try:
            user_id = query_pengguna.daftar_akun_google(
                kon, username, nama, profil_google["email"], profil_google["google_id"])
        except ValueError as e:
            flash(str(e), "error")
        else:
            ingat = session.get("google_ingat", False)
            masukkan_sesi(query_pengguna.ambil_pengguna(kon, user_id), ingat)
            flash(f"Akun @{username} berhasil dibuat. Lengkapi profilmu dulu ya.", "sukses")
            return redirect(url_for("profil.edit"))

    return render_template("auth/daftar_google.html", email=profil_google["email"],
                           nama=nama, username=username)


# ===============================================================
# Lupa password
# ===============================================================

@bp.route("/lupa-password", methods=["GET", "POST"])
def lupa_password():
    if request.method == "POST":
        hasil = query_pengguna.buat_reset_password(ambil_db(), request.form.get("identitas", ""))
        if hasil:
            pengguna, token = hasil
            link = url_for("auth.reset_password", token=token, _external=True)
            try:
                kirim_email.kirim(
                    pengguna.email, f"Reset password {config.NAMA_APLIKASI}",
                    f"Halo {pengguna.nama},\n\nKlik link ini untuk membuat password baru "
                    f"(berlaku {config.MENIT_BERLAKU_RESET} menit):\n{link}\n\n"
                    "Abaikan email ini jika kamu tidak memintanya.")
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("auth.lupa_password"))
        # Pesan SAMA walaupun akun tidak ditemukan, supaya orang lain tidak
        # bisa menebak username/email mana yang terdaftar.
        flash("Jika akun ditemukan, link reset password sudah dikirim ke emailnya.", "info")
        return redirect(url_for("auth.masuk"))
    return render_template("auth/lupa_password.html", smtp_aktif=kirim_email.smtp_aktif())


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    kon = ambil_db()
    if query_pengguna.cek_token_reset(kon, token) is None:
        flash("Link reset tidak berlaku atau sudah kedaluwarsa. Minta link baru.", "error")
        return redirect(url_for("auth.lupa_password"))
    if request.method == "POST":
        try:
            query_pengguna.reset_password(kon, token, request.form.get("password", ""),
                                          request.form.get("konfirmasi", ""))
        except ValueError as e:
            flash(str(e), "error")
        else:
            flash("Password berhasil diganti. Silakan masuk.", "sukses")
            return redirect(url_for("auth.masuk"))
    return render_template("auth/reset_password.html", token=token)
