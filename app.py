"""
app.py — Titik awal aplikasi web (Flask).

Jalankan dari folder proyek:
    python app.py
Lalu buka http://127.0.0.1:5000 di browser.

Tugas file ini:
1. Membuat objek aplikasi Flask dan mengisi pengaturannya
2. Memasang fungsi yang berjalan di setiap request (database, user, CSRF)
3. Mendaftarkan fungsi core/format.py sebagai filter Jinja,
   supaya bisa dipakai di HTML: {{ lomba.biaya | rupiah }}
4. Mendaftarkan kelompok halaman (Blueprint) dari folder routes/
5. Menyediakan halaman beranda dan halaman error

Konsep DDP 1:
- Import modul & fungsi
- Decorator (@app.route, @app.errorhandler)
- Dictionary (app.config, FILTER_TEMPLATE, context processor)
- Perulangan untuk mendaftarkan banyak filter/blueprint sekaligus
"""

import os

from flask import Flask, g, render_template

import config
from core import chat as chat_logika
from core import format, turnamen
from database import (koneksi, query_chat, query_keanggotaan, query_pengguna, query_tim,
                      query_turnamen)
from routes import (admin, akun, auth, chat, lomba, lowongan, notifikasi, profil, review,
                    teman, tim, verifikasi)
from routes.bantuan import ambil_db, cek_csrf, csrf_input, muat_pengguna, tutup_db

# ---------------------------------------------------------------
# 1. Membuat aplikasi
# __name__ memberi tahu Flask lokasi file ini, sehingga Flask bisa
# menemukan folder templates/ dan static/ di sebelahnya.
# ---------------------------------------------------------------
app = Flask(__name__)
app.config.update(
    SECRET_KEY=config.SECRET_KEY,
    DATABASE=config.LOKASI_DATABASE,
    MAX_CONTENT_LENGTH=config.MAKS_UKURAN_BUKTI,          # batas ukuran upload
    PERMANENT_SESSION_LIFETIME=config.LAMA_INGAT_SAYA,     # "Ingat saya" 30 hari
    GOOGLE_CLIENT_ID=config.GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET=config.GOOGLE_CLIENT_SECRET,
)

# ---------------------------------------------------------------
# 2. Fungsi yang berjalan otomatis di setiap request
# Urutan before_request: cek token CSRF dulu, lalu muat user.
# ---------------------------------------------------------------
app.before_request(cek_csrf)
app.before_request(muat_pengguna)
app.teardown_appcontext(tutup_db)

# ---------------------------------------------------------------
# 3. Filter & fungsi untuk template
# Dictionary: kunci = nama filter di HTML, nilai = fungsi Python.
# Contoh pemakaian di template:
#   {{ 1500000 | rupiah }}                 -> Rp1.500.000
#   {{ lomba.tanggal_mulai | tanggal }}    -> 20 Des 2026
#   {{ 4.3 | bintang }}                    -> ★★★★☆
# ---------------------------------------------------------------
FILTER_TEMPLATE = {
    "rupiah": format.rupiah,
    "rupiah_singkat": format.rupiah_singkat,
    "inisial": format.inisial,
    "tanggal": format.tanggal,
    "bintang": format.bintang,
    "status_lomba": turnamen.status_pendaftaran,
    "countdown": turnamen.teks_countdown,
    "waktu_chat": chat_logika.waktu_singkat,
}

for nama_filter, fungsi in FILTER_TEMPLATE.items():
    app.jinja_env.filters[nama_filter] = fungsi

# Fungsi biasa yang bisa dipanggil di template:
#   {{ rentang_tanggal(lomba.tanggal_mulai, lomba.tanggal_selesai) }}
#   {{ csrf_input() }}   <- WAJIB ada di setiap <form method="post">
app.jinja_env.globals["rentang_tanggal"] = format.rentang_tanggal
app.jinja_env.globals["csrf_input"] = csrf_input


@app.context_processor
def data_untuk_semua_halaman():
    """Variabel di dictionary ini otomatis tersedia di SEMUA template."""
    user = g.get("user")
    return {
        "nama_aplikasi": config.NAMA_APLIKASI,
        "tagline": config.TAGLINE,
        "user_aktif": user,                # None jika belum login
        # Angka di badge navbar: hal yang menunggu jawaban & pesan belum dibaca
        "jumlah_notifikasi": query_keanggotaan.jumlah_notifikasi(ambil_db(), user.id) if user else 0,
        "jumlah_chat": query_chat.jumlah_belum_dibaca(ambil_db(), user.id) if user else 0,
    }


# ---------------------------------------------------------------
# 4. Kelompok halaman dari folder routes/
# ---------------------------------------------------------------
BLUEPRINT = (auth.bp, akun.bp, profil.bp, verifikasi.bp, tim.bp, lowongan.bp, lomba.bp,
             review.bp, teman.bp, chat.bp, notifikasi.bp, admin.bp)
for blueprint in BLUEPRINT:
    app.register_blueprint(blueprint)


# ---------------------------------------------------------------
# 5. Halaman beranda & error
# ---------------------------------------------------------------

@app.route("/")
def beranda():
    """Halaman beranda: ringkasan jumlah data + lomba yang masih dibuka."""
    kon = ambil_db()
    semua_lomba = query_turnamen.semua_turnamen(kon)   # hanya yang disetujui

    statistik = {
        "atlet": len(query_pengguna.semua_atlet(kon)),
        "tim": len(query_tim.semua_tim(kon)),
        "lowongan": len(query_tim.semua_lowongan(kon, hanya_dibuka=True)),
        "lomba": len(semua_lomba),
    }
    lomba_aktif = turnamen.turnamen_aktif(semua_lomba, jumlah=3)

    # render_template(nama_file, variabel=...) mengirim data ke HTML
    return render_template("beranda.html", statistik=statistik,
                           lomba_aktif=lomba_aktif)


# Dictionary: kode error -> pesan untuk user
PESAN_ERROR = {
    400: "Formulir kedaluwarsa atau tidak valid. Muat ulang halaman lalu coba lagi.",
    403: "Kamu tidak punya izin untuk membuka halaman ini.",
    404: "Halaman yang kamu cari tidak ditemukan.",
    413: f"Ukuran file maksimal {config.MAKS_UKURAN_BUKTI // (1024 * 1024)} MB.",
    500: "Terjadi kesalahan di server. Coba lagi nanti.",
}


def tampilkan_error(error):
    kode = getattr(error, "code", 500) or 500
    return render_template("error.html", kode=kode,
                           pesan=PESAN_ERROR.get(kode, PESAN_ERROR[500])), kode


for kode_error in PESAN_ERROR:
    app.register_error_handler(kode_error, tampilkan_error)


def siapkan_database(lokasi):
    """Membuat file database & tabel jika belum ada, dan menambah kolom
    baru ke database lama. Di Vercel, otomatis mengisi data contoh jika kosong."""
    kon = koneksi.buka_koneksi(lokasi)
    koneksi.inisialisasi(kon)
    if os.environ.get("VERCEL"):
        jumlah_user = kon.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if jumlah_user == 0:
            from database import seed
            seed.isi_data(kon)
            kon.commit()
    kon.close()


# Pastikan tabel database sudah ada setiap kali aplikasi dimuat
siapkan_database(app.config["DATABASE"])

# ---------------------------------------------------------------
# Menjalankan server
# Blok if ini hanya jalan jika file dijalankan langsung (python app.py),
# tidak jalan jika file ini di-import (misalnya oleh tes).
# ---------------------------------------------------------------
if __name__ == "__main__":
    # debug=True: server restart otomatis saat kode diubah dan
    # menampilkan detail error. MATIKAN saat deploy.
    mode_debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(debug=mode_debug)
