"""
routes/bantuan.py — Fungsi bantu yang dipakai semua route.

Konsep DDP 1:
- Decorator: fungsi yang membungkus fungsi lain (login_required)
- Decorator dengan parameter: role_required("admin") -> fungsi yang
  MENGEMBALIKAN decorator (fungsi di dalam fungsi di dalam fungsi)
- *args / **kwargs: meneruskan semua argumen apa adanya
- Dictionary `session`: data login yang disimpan di cookie
"""

import os
import secrets
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for
from markupsafe import Markup

from core import konstanta, validasi
from database import koneksi, query_pengguna


# ===============================================================
# Koneksi database (satu koneksi per request)
# ===============================================================

def ambil_db():
    """Koneksi database untuk request ini. Dibuka sekali, dipakai ulang."""
    if "db" not in g:
        lokasi = current_app.config["DATABASE"]
        perlu_siapkan = bool(os.environ.get("VERCEL")) and not os.path.exists(lokasi)
        g.db = koneksi.buka_koneksi(lokasi)
        if perlu_siapkan:
            koneksi.inisialisasi(g.db)
            from database import seed
            seed.isi_data(g.db)
            g.db.commit()
    return g.db


def tutup_db(error=None):
    """Dipasang di app.teardown_appcontext: menutup koneksi tiap request selesai."""
    kon = g.pop("db", None)
    if kon is not None:
        kon.close()


# ===============================================================
# User yang sedang login
# ===============================================================

def muat_pengguna():
    """Dipasang di app.before_request: dijalankan SEBELUM setiap halaman.

    Mengisi g.user dengan objek Pengguna/Atlet jika sudah login,
    atau None jika belum. Semua route & template bisa memakai g.user.
    """
    user_id = session.get("user_id")
    g.user = query_pengguna.ambil_pengguna(ambil_db(), user_id) if user_id else None


def masukkan_sesi(pengguna, ingat=False):
    """Menandai user sebagai sudah login.

    ingat=True  -> cookie bertahan 30 hari ("Ingat saya")
    ingat=False -> cookie hilang saat browser ditutup
    """
    session.clear()        # buang session lama (mencegah session fixation)
    session["user_id"] = pengguna.id
    session.permanent = bool(ingat)


def keluarkan_sesi():
    session.clear()


def alamat_aman(tujuan):
    """Hanya izinkan redirect ke halaman di web kita sendiri.

    "/profil" boleh; "https://situs-jahat.com" atau "//situs-jahat.com" tidak.
    """
    return bool(tujuan) and tujuan.startswith("/") and not tujuan.startswith(("//", "/\\"))


# ===============================================================
# Decorator pengunci halaman
# ===============================================================

def login_required(fungsi):
    """Pasang di atas route yang hanya boleh dibuka setelah login:

        @bp.route("/profil/edit")
        @login_required
        def edit(): ...
    """
    @wraps(fungsi)                 # menjaga nama asli fungsi untuk Flask
    def pembungkus(*args, **kwargs):
        if g.user is None:
            flash("Masuk dulu untuk membuka halaman ini.", "info")
            # ?next=... supaya setelah login kembali ke halaman ini
            tujuan = request.full_path if request.query_string else request.path
            return redirect(url_for("auth.masuk", next=tujuan))
        return fungsi(*args, **kwargs)
    return pembungkus


def profil_required(fungsi):
    """Untuk fitur yang butuh data olahraga user (buat tim, dsb.).
    Otomatis wajib login juga."""
    @wraps(fungsi)
    @login_required
    def pembungkus(*args, **kwargs):
        if not g.user.punya_profil():
            flash("Lengkapi profil olahragamu dulu untuk memakai fitur ini.", "info")
            return redirect(url_for("profil.edit"))
        return fungsi(*args, **kwargs)
    return pembungkus


def role_required(*role_diizinkan):
    """Decorator dengan parameter, contoh: @role_required("admin")

    *role_diizinkan menampung semua argumen menjadi tuple, sehingga
    bisa juga @role_required("admin", "penyelenggara").
    """
    def decorator(fungsi):
        @wraps(fungsi)
        @login_required            # otomatis wajib login juga
        def pembungkus(*args, **kwargs):
            if g.user.role not in role_diizinkan:
                abort(403)         # 403 = Forbidden (tidak punya izin)
            return fungsi(*args, **kwargs)
        return pembungkus
    return decorator


# ===============================================================
# Filter pencarian dari URL, contoh: /tim?olahraga=Futsal&kota=Depok
# ===============================================================

def baca_filter(*nama_filter):
    """Membaca filter dari alamat URL menjadi dictionary.

    Nilai yang tidak dikenal dikosongkan, supaya URL yang diketik asal
    (misalnya ?level=Dewa) tidak membuat program error.
    """
    pilihan_valid = {
        "olahraga": list(konstanta.OLAHRAGA),
        "kategori": konstanta.KATEGORI,
    }
    hasil = {}
    for nama in nama_filter:
        nilai = request.args.get(nama, "").strip()
        if nama in pilihan_valid and nilai not in pilihan_valid[nama]:
            nilai = ""
        hasil[nama] = nilai

    # Kota diketik bebas -> dirapikan; jika tidak valid, diabaikan
    if hasil.get("kota"):
        try:
            hasil["kota"] = validasi.normalisasi_kota(hasil["kota"])
        except ValueError:
            hasil["kota"] = ""

    # Posisi & level hanya berlaku jika sesuai olahraga yang dipilih
    olahraga = hasil.get("olahraga") or None
    if "posisi" in hasil and hasil["posisi"] not in konstanta.daftar_posisi(olahraga):
        hasil["posisi"] = ""
    if "level" in hasil and (olahraga is None or hasil["level"] not in konstanta.daftar_level(olahraga)):
        hasil["level"] = ""
    return hasil


def kembali_ke(default_url):
    """Redirect ke halaman asal (input tersembunyi "kembali" di form),
    atau ke default_url jika tidak ada / tidak aman."""
    tujuan = request.form.get("kembali", "")
    return redirect(tujuan if alamat_aman(tujuan) else default_url)


# ===============================================================
# Token CSRF
# Mencegah situs lain mengirim form atas nama user yang sedang login.
# Setiap <form method="post"> WAJIB berisi {{ csrf_input() }}.
# ===============================================================

def token_csrf():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]


def csrf_input():
    """Dipanggil di template: {{ csrf_input() }} -> <input type="hidden" ...>"""
    return Markup(f'<input type="hidden" name="csrf_token" value="{token_csrf()}">')


def cek_csrf():
    """Dipasang di app.before_request: tolak POST tanpa token yang benar."""
    if request.method != "POST" or not current_app.config.get("CEK_CSRF", True):
        return
    token_form = request.form.get("csrf_token", "")
    token_sesi = session.get("csrf_token", "")
    # Token harus ADA di session dan SAMA dengan yang dikirim form
    if not token_sesi or not secrets.compare_digest(token_form, token_sesi):
        abort(400)
