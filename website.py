from flask import Flask, render_template
import config

app = Flask(__name__)

# Halaman /beranda
@app.route("/")
@app.route("/beranda")
def beranda():
    return render_template(
        "beranda.html",
        nama_aplikasi=config.NAMA_APLIKASI,
        tagline=config.TAGLINE,
    )

# Halaman /cari_tim
@app.route("/")
@app.route("/cari_tim")
def cari_tim():
    return render_template(
        "cari_tim.html",
        nama_aplikasi=config.NAMA_APLIKASI,
        tagline=config.TAGLINE,
    )

# Halaman /halaman_tim
@app.route("/")
@app.route("/halaman_tim")
def halaman_tim():
    return render_template(
        "halaman_tim.html",
        nama_aplikasi=config.NAMA_APLIKASI,
        tagline=config.TAGLINE,
    )

# Halaman /event_berita
@app.route("/")
@app.route("/event_berita")
def event_berita():
    return render_template(
        "event_berita.html",
        nama_aplikasi=config.NAMA_APLIKASI,
        tagline=config.TAGLINE,
    )

# Halaman /profil
@app.route("/")
@app.route("/profil")
def profil():
    return render_template(
        "profil.html",
        nama_aplikasi=config.NAMA_APLIKASI,
        tagline=config.TAGLINE,
    )

if __name__ == "__main__":
    app.run(debug=True)

# Cara Run:
# 1. Run file python ini ini
# 2. Di terminal, ada "Running on http://127.0.0.1:5000". Masukkan link tersebut di browser
# Untuk ke halaman spesifik, tambahkan /[nama halaman]