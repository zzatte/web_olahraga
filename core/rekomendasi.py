"""
core/rekomendasi.py — Fitur "Tim yang cocok untukmu".

CARA KERJA ALGORITMA (sistem skor / scoring):
Setiap lowongan diberi skor 0-100 berdasarkan kecocokan dengan atlet.

    Syarat wajib : atlet memainkan olahraga tim itu, lowongan masih
                   dibuka, tim belum penuh, atlet belum menjadi anggota.
    Posisi cocok : +50
    Lokasi       : +30 jika kota sama (e-sport otomatis +30, main online)
    Level        : +20 jika level/rank atlet >= syarat minimal
                   +5  jika kurang 1 tingkat (masih bisa dicoba)

Atlet boleh memainkan beberapa olahraga. Untuk setiap lowongan, yang
dipakai adalah PROFIL atlet untuk olahraga tim tersebut.

Bobot poin bisa diubah di config.BOBOT_REKOMENDASI.

Konsep DDP 1:
- Fungsi yang memanggil fungsi lain
- Akumulasi nilai (skor += ...)
- Tuple sebagai nilai kembalian, unpacking
- sorted() dengan key, slicing [:n]
"""

import config
from core import konstanta

BOBOT = config.BOBOT_REKOMENDASI


def memenuhi_syarat(atlet, lowongan):
    """Syarat wajib sebelum skor dihitung. Mengembalikan True/False."""
    tim = lowongan.tim
    if not lowongan.masih_dibuka():
        return False
    if not atlet.bermain(tim.olahraga):
        return False
    if tim.sudah_penuh():
        return False
    if tim.punya_anggota(atlet.id):
        return False
    return True


def hitung_skor(atlet, lowongan):
    """Menghitung skor kecocokan 0-100. Skor 0 = tidak direkomendasikan.

    Mengembalikan tuple (skor, alasan), contoh:
        (100, ["Butuh posisi Kiper", "Satu kota (Depok)", "Level memenuhi syarat"])
    """
    if not memenuhi_syarat(atlet, lowongan):
        return 0, []

    olahraga = lowongan.tim.olahraga
    profil = atlet.profil_untuk(olahraga)       # posisi & level untuk olahraga ini
    skor = 0
    alasan = []

    # 1) Posisi
    if profil.posisi == lowongan.posisi:
        skor += BOBOT["posisi"]
        alasan.append(f"Butuh posisi {lowongan.posisi}")

    # 2) Lokasi
    if konstanta.apakah_esport(olahraga):
        skor += BOBOT["lokasi"]
        alasan.append("Main online")
    elif atlet.kota == lowongan.tim.kota:
        skor += BOBOT["lokasi"]
        alasan.append(f"Satu kota ({atlet.kota})")

    # 3) Level: bandingkan index level/rank dalam olahraga yang sama
    selisih = (konstanta.indeks_level(profil.level, olahraga)
               - konstanta.indeks_level(lowongan.level_min, olahraga))
    if selisih >= 0:
        skor += BOBOT["level"]
        alasan.append("Level memenuhi syarat")
    elif selisih == -1:
        skor += BOBOT["level_hampir"]
        alasan.append("Level hampir memenuhi")

    return skor, alasan


def rekomendasi_tim(atlet, daftar_lowongan, jumlah=5, skor_minimal=50):
    """Daftar rekomendasi terbaik untuk seorang atlet.

    Hasil: list of tuple (lowongan, skor, alasan), urut skor tertinggi.
    """
    kandidat = []
    for low in daftar_lowongan:
        skor, alasan = hitung_skor(atlet, low)     # unpacking tuple
        if skor >= skor_minimal:
            kandidat.append((low, skor, alasan))

    # Skor tertinggi dulu; jika sama, lowongan lebih baru (id lebih besar) di atas
    kandidat.sort(key=lambda item: (item[1], item[0].id), reverse=True)
    return kandidat[:jumlah]


def rekomendasi_atlet(lowongan, daftar_atlet, jumlah=5, skor_minimal=50):
    """Kebalikannya: untuk KAPTEN, atlet mana yang cocok dengan lowongannya.
    Memakai ulang hitung_skor() — contoh fungsi yang bisa dipakai ulang."""
    kandidat = []
    for atlet in daftar_atlet:
        skor, alasan = hitung_skor(atlet, lowongan)
        if skor >= skor_minimal:
            kandidat.append((atlet, skor, alasan))
    kandidat.sort(key=lambda item: item[1], reverse=True)
    return kandidat[:jumlah]
