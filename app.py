"""
app.py — Titik awal aplikasi web (Flask).

Jalankan dari folder proyek:
    python app.py
Lalu buka http://127.0.0.1:5000 di browser.

Tugas file ini:
1. Membuat objek aplikasi Flask
2. Mengatur koneksi database: satu koneksi per request
3. Mendaftarkan fungsi core/format.py sebagai filter Jinja,
   supaya bisa dipakai di HTML: {{ lomba.biaya | rupiah }}
4. Menyediakan halaman beranda dan halaman error

Konsep DDP 1:
- Import modul & fungsi
- Decorator (@app.route, @app.teardown_appcontext)
- Dictionary (app.config, context processor)
- Kondisi if dan try/except
"""

import os

from flask import Flask, g, render_template

import config
from core import format, turnamen
from database import koneksi, query_pengguna, query_tim, query_turnamen

# ---------------------------------------------------------------
# 1. Membuat aplikasi
# __name__ memberi tahu Flask lokasi file ini, sehingga Flask bisa
# menemukan folder templates/ dan static/ di sebelahnya.
# ---------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAKS_UKURAN_BUKTI   # batas ukuran upload


# ---------------------------------------------------------------
# 2. Koneksi database
# `g` adalah tempat penyimpanan sementara yang hanya hidup selama
# satu request (satu kali user membuka halaman).
# ---------------------------------------------------------------

def ambil_db():
    """Mengembalikan koneksi database untuk request ini.

    Koneksi hanya dibuka sekali per request, lalu dipakai ulang.
    Semua route nanti cukup memanggil: kon = ambil_db()
    """
    if "db" not in g:
        g.db = koneksi.buka_koneksi()
    return g.db


@app.teardown_appcontext
def tutup_db(error):
    """Dipanggil otomatis oleh Flask setiap kali request selesai."""
    # g.pop(nama, None): ambil & hapus dari g; None jika tidak ada
    kon = g.pop("db", None)
    if kon is not None:
        kon.close()


def siapkan_database():
    """Membuat file database & tabel jika belum ada.

    Aman dijalankan setiap kali server start, karena schema memakai
    CREATE TABLE IF NOT EXISTS. Data contoh TIDAK dibuat di sini;
    jalankan `python -m database.seed` jika ingin data contoh.
    """
    kon = koneksi.buka_koneksi()
    koneksi.inisialisasi(kon)
    kon.close()


# ---------------------------------------------------------------
# 3. Filter Jinja dari core/format.py
# Dictionary: kunci = nama filter di HTML, nilai = fungsi Python.
# Contoh pemakaian di template:
#   {{ 1500000 | rupiah }}                 -> Rp1.500.000
#   {{ lomba.tanggal_mulai | tanggal }}    -> 20 Des 2026
#   {{ 4.3 | bintang }}                    -> ★★★★☆
# ---------------------------------------------------------------
FILTER_TEMPLATE = {
    "rupiah": format.rupiah,
    "tanggal": format.tanggal,
    "bintang": format.bintang,
    "status_lomba": turnamen.status_pendaftaran,
    "countdown": turnamen.teks_countdown,
}

# Perulangan untuk mendaftarkan semua filter sekaligus
for nama_filter, fungsi in FILTER_TEMPLATE.items():
    app.jinja_env.filters[nama_filter] = fungsi

# Fungsi yang menerima 2 argumen lebih cocok sebagai "global":
#   {{ rentang_tanggal(lomba.tanggal_mulai, lomba.tanggal_selesai) }}
app.jinja_env.globals["rentang_tanggal"] = format.rentang_tanggal


@app.context_processor
def data_untuk_semua_halaman():
    """Variabel di dictionary ini otomatis tersedia di SEMUA template.

    Jadi nama aplikasi cukup ditulis {{ nama_aplikasi }} di HTML, dan
    ikut berubah jika NAMA_APLIKASI di config.py diganti.
    """
    return {
        "nama_aplikasi": config.NAMA_APLIKASI,
        "tagline": config.TAGLINE,
    }


# ---------------------------------------------------------------
# 4. Halaman
# ---------------------------------------------------------------

@app.route("/")
def beranda():
    """Halaman beranda: ringkasan jumlah data + lomba yang masih dibuka."""
    kon = ambil_db()
    semua_lomba = query_turnamen.semua_turnamen(kon)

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


@app.errorhandler(404)
def halaman_tidak_ada(error):
    return render_template("error.html", kode=404,
                           pesan="Halaman yang kamu cari tidak ditemukan."), 404


@app.errorhandler(413)
def file_terlalu_besar(error):
    maks_mb = config.MAKS_UKURAN_BUKTI // (1024 * 1024)
    return render_template("error.html", kode=413,
                           pesan=f"Ukuran file maksimal {maks_mb} MB."), 413


@app.errorhandler(500)
def error_server(error):
    return render_template("error.html", kode=500,
                           pesan="Terjadi kesalahan di server. Coba lagi nanti."), 500


# Pastikan tabel database sudah ada setiap kali aplikasi dimuat
siapkan_database()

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
