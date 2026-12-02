"""
config.py — Pengaturan utama aplikasi.

Semua nilai yang mungkin berubah dikumpulkan di sini supaya cukup
diubah di SATU tempat. Contoh: nama web belum final, cukup ganti
NAMA_APLIKASI dan semua bagian aplikasi ikut berubah.

Konsep DDP 1: variabel global (konstanta), dictionary, modul os.path.
"""

import os

# ---------------------------------------------------------------
# Identitas aplikasi (GANTI DI SINI kalau nama web sudah final)
# ---------------------------------------------------------------
NAMA_APLIKASI = "SportLink"
TAGLINE = "Temukan tim, rekan main, dan lomba olahraga & e-sport"

# ---------------------------------------------------------------
# Kunci rahasia Flask untuk mengamankan session (cookie login).
# os.environ.get(nama, default): ambil dari environment variable jika
# ada (dipakai saat deploy), jika tidak pakai nilai sementara.
# JANGAN pakai nilai default ini saat web sudah online.
# ---------------------------------------------------------------
SECRET_KEY = os.environ.get("SPORTLINK_SECRET_KEY", "kunci-sementara-untuk-development")

# ---------------------------------------------------------------
# Lokasi file
# os.path.dirname(__file__) = folder tempat file config.py ini berada,
# jadi path tetap benar di Windows, Mac, maupun Linux.
# ---------------------------------------------------------------
FOLDER_PROYEK = os.path.dirname(os.path.abspath(__file__))
LOKASI_DATABASE = os.path.join(FOLDER_PROYEK, "data", "sportlink.db")
FOLDER_UPLOAD = os.path.join(FOLDER_PROYEK, "uploads", "bukti_prestasi")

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
