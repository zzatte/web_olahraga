"""
config.py — Pengaturan utama aplikasi.

Semua nilai yang mungkin berubah dikumpulkan di sini supaya cukup
diubah di SATU tempat. Contoh: nama web belum final, cukup ganti
NAMA_APLIKASI dan semua bagian aplikasi ikut berubah.

Konsep DDP 1: variabel global (konstanta), dictionary, modul os.path,
file handling (membaca file .env baris per baris).
"""

import os
from datetime import timedelta

# ---------------------------------------------------------------
# Identitas aplikasi (GANTI DI SINI kalau nama web sudah final)
# ---------------------------------------------------------------
NAMA_APLIKASI = "SportLink"
TAGLINE = "Temukan tim, rekan main, dan lomba olahraga & e-sport"

# ---------------------------------------------------------------
# Lokasi file
# os.path.dirname(__file__) = folder tempat file config.py ini berada,
# jadi path tetap benar di Windows, Mac, maupun Linux.
# ---------------------------------------------------------------
FOLDER_PROYEK = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------
# Membaca file .env (berisi rahasia, TIDAK di-upload ke GitHub).
# Format setiap baris:  NAMA=nilai   (baris diawali # = komentar)
# ---------------------------------------------------------------
def muat_env(lokasi):
    """Membaca file .env lalu memasukkan isinya ke environment variable."""
    try:
        with open(lokasi, "r", encoding="utf-8") as f:
            for baris in f:
                baris = baris.strip()
                if baris == "" or baris.startswith("#") or "=" not in baris:
                    continue
                # split("=", 1): pecah di tanda = PERTAMA saja
                kunci, nilai = baris.split("=", 1)
                # setdefault: tidak menimpa variabel yang sudah diatur di sistem
                os.environ.setdefault(kunci.strip(), nilai.strip().strip('"'))
    except FileNotFoundError:
        pass   # file .env tidak wajib ada


muat_env(os.path.join(FOLDER_PROYEK, ".env"))

# ---------------------------------------------------------------
# Kunci rahasia Flask untuk mengamankan session (cookie login).
# os.environ.get(nama, default): ambil dari .env / environment variable
# jika ada, jika tidak pakai nilai sementara.
# JANGAN pakai nilai default ini saat web sudah online.
# ---------------------------------------------------------------
SECRET_KEY = os.environ.get("SPORTLINK_SECRET_KEY", "kunci-sementara-untuk-development")

# Lama login jika user mencentang "Ingat saya"
LAMA_INGAT_SAYA = timedelta(days=30)

# ---------------------------------------------------------------
# Login dengan Google (opsional).
# Jika dua nilai ini kosong, tombol "Masuk dengan Google" disembunyikan
# dan web tetap jalan dengan login username biasa.
# Cara mendapatkannya: lihat README bagian "Login dengan Google".
# ---------------------------------------------------------------
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

# Di Vercel (serverless), folder proyek bersifat read-only; hanya /tmp yang bisa ditulis.
if os.environ.get("VERCEL"):
    LOKASI_DATABASE = "/tmp/sportlink.db"
    FOLDER_UPLOAD = "/tmp/uploads/bukti_prestasi"
else:
    LOKASI_DATABASE = os.path.join(FOLDER_PROYEK, "data", "sportlink.db")
    FOLDER_UPLOAD = os.path.join(FOLDER_PROYEK, "uploads", "bukti_prestasi")

# ---------------------------------------------------------------
# Zona waktu: WIB = UTC+7 (WITA = 8, WIT = 9)
# ---------------------------------------------------------------
SELISIH_JAM_UTC = 7

# ---------------------------------------------------------------
# Email untuk "Lupa password" (opsional, isi di .env).
# Jika SMTP_HOST kosong, link reset password DICETAK DI TERMINAL
# (cukup untuk mencoba di laptop), tidak pernah ditampilkan di web.
# ---------------------------------------------------------------
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
EMAIL_PENGIRIM = os.environ.get("EMAIL_PENGIRIM", SMTP_USER)
MENIT_BERLAKU_RESET = 60          # link reset password berlaku 60 menit

# ---------------------------------------------------------------
# Aturan upload bukti prestasi
# ---------------------------------------------------------------
EKSTENSI_BUKTI = {".jpg", ".jpeg", ".png", ".pdf"}   # set: tidak ada duplikat
MAKS_UKURAN_BUKTI = 5 * 1024 * 1024                  # 5 MB dalam byte

# ---------------------------------------------------------------
# Aturan turnamen
# Status "Segera ditutup" muncul jika sisa hari pendaftaran <= nilai ini.
# ---------------------------------------------------------------
BATAS_SEGERA_DITUTUP = 3

# ---------------------------------------------------------------
# Bobot algoritma rekomendasi (total maksimal = 100)
# Dictionary: kunci = kriteria, nilai = poin.
# ---------------------------------------------------------------
BOBOT_REKOMENDASI = {
    "posisi": 50,        # posisi atlet sama dengan posisi yang dicari
    "lokasi": 30,        # kota sama (atau e-sport, karena main online)
    "level": 20,         # level atlet memenuhi syarat minimal
    "level_hampir": 5,   # level atlet kurang 1 tingkat dari syarat
}

# ---------------------------------------------------------------
# Aturan label kepercayaan dari rating
# ---------------------------------------------------------------
MIN_ULASAN_UNTUK_LABEL = 3   # label "Terpercaya"/"Hati-hati" butuh >= 3 ulasan
