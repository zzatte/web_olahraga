"""
core/pencarian.py — Fitur "Cari tim" dan "Cari lowongan".

Prinsip: setiap filter bersifat OPSIONAL. Jika nilai filter None atau
string kosong (user tidak memilih apa-apa di dropdown), filter itu
diabaikan.

Konsep DDP 1:
- Parameter default (=None)
- List comprehension dan perulangan for
- Fungsi bantu kecil yang dipakai berulang
- set untuk pencarian cepat
- sorted() dengan key=lambda
"""

from core import konstanta, turnamen


def _cocok(nilai_data, nilai_filter):
    """True jika filter kosong ATAU nilainya sama (tidak peduli huruf besar).

    Garis bawah di depan nama (_cocok) = fungsi bantu internal.
    """
    if not nilai_filter:            # None atau "" -> filter tidak dipakai
        return True
    return nilai_data.lower() == nilai_filter.lower()


def _level_cukup(level_data, level_filter):
    """True jika level data >= level filter (Mahir lolos filter Menengah)."""
    if not level_filter:
        return True
    return konstanta.indeks_level(level_data) >= konstanta.indeks_level(level_filter)


def filter_tim(daftar_tim, olahraga=None, kota=None, level=None,
               posisi=None, daftar_lowongan=None, kategori=None):
    """Menyaring tim sesuai filter.

    - level  : tim dengan level >= level yang dipilih
    - posisi : hanya tim yang SEDANG mencari posisi itu (punya lowongan
               terbuka), sehingga butuh daftar_lowongan.

    Mengembalikan list BARU; list asli tidak diubah.
    """
    tim_butuh_posisi = None
    if posisi:
        # Set berisi id tim yang punya lowongan terbuka untuk posisi tsb.
        # Set dipakai karena pengecekan `x in set` sangat cepat.
        tim_butuh_posisi = {
            low.tim.id for low in (daftar_lowongan or [])
            if low.masih_dibuka() and _cocok(low.posisi, posisi)
        }

    hasil = []
    for tim in daftar_tim:
        if not _cocok(tim.olahraga, olahraga):
            continue                 # continue = lompat ke tim berikutnya
        if not _cocok(tim.kategori, kategori):
            continue
        if not _cocok(tim.kota, kota):
            continue
        if not _level_cukup(tim.level, level):
            continue
        if tim_butuh_posisi is not None and tim.id not in tim_butuh_posisi:
            continue
        hasil.append(tim)
    return hasil


def filter_lowongan(daftar_lowongan, olahraga=None, kota=None, level=None,
                    posisi=None, kategori=None, hanya_dibuka=True):
    """Menyaring lowongan pemain.

    Filter `level` di sini artinya level ATLET yang mencari: lowongan
    ditampilkan jika syarat level_min-nya <= level atlet tersebut.
    """
    hasil = []
    for low in daftar_lowongan:
        if hanya_dibuka and not low.masih_dibuka():
            continue
        if not _cocok(low.tim.olahraga, olahraga):
            continue
        if not _cocok(low.tim.kategori, kategori):
            continue
        if not _cocok(low.tim.kota, kota):
            continue
        if not _cocok(low.posisi, posisi):
            continue
        if level and konstanta.indeks_level(low.level_min) > konstanta.indeks_level(level):
            continue
        hasil.append(low)
    return hasil


def filter_turnamen(daftar_turnamen, olahraga=None, kategori=None, tampilkan="",
                    hari_ini=None):
    """Menyaring lomba.

    tampilkan:
        ""        -> semua lomba yang belum selesai (default)
        "daftar"  -> hanya yang pendaftarannya sedang dibuka
        "selesai" -> hanya yang sudah selesai
    Hasil diurutkan: lomba yang bisa didaftar di atas, lalu tanggal terdekat.
    """
    hasil = []
    for t in daftar_turnamen:
        if not _cocok(t.olahraga, olahraga) or not _cocok(t.kategori, kategori):
            continue
        status = turnamen.status_pendaftaran(t, hari_ini)
        if tampilkan == "daftar" and not turnamen.bisa_daftar(t, hari_ini):
            continue
        if tampilkan == "selesai" and status != "Selesai":
            continue
        if tampilkan == "" and status == "Selesai":
            continue
        hasil.append(t)

    # Tuple sebagai kunci: (False sebelum True) -> yang bisa daftar duluan
    hasil.sort(key=lambda t: (not turnamen.bisa_daftar(t, hari_ini), t.tanggal_mulai))
    return hasil


def cari_kata_kunci(daftar, kata_kunci):
    """Mencari objek yang nama atau deskripsinya mengandung kata kunci.

    Berlaku untuk list Tim maupun Turnamen (keduanya punya .nama dan
    .deskripsi). getattr(obj, "nama", "") aman walau atribut tidak ada.
    """
    if not kata_kunci:
        return list(daftar)
    kata = kata_kunci.lower().strip()
    return [
        obj for obj in daftar
        if kata in getattr(obj, "nama", "").lower()
        or kata in getattr(obj, "deskripsi", "").lower()
    ]


def urutkan(daftar, kunci, menurun=False):
    """Mengurutkan list objek berdasarkan nama atribut.

    Contoh: urutkan(daftar_turnamen, "total_hadiah", menurun=True)
    """
    return sorted(daftar, key=lambda obj: getattr(obj, kunci), reverse=menurun)


def filter_atlet(daftar_atlet, olahraga=None, kategori=None, kota=None,
                 level=None, kata_kunci=""):
    """Menyaring daftar atlet berdasarkan olahraga, kategori, kota, level,
    dan kata kunci (nama, username, posisi, atau bio).

    Konsep DDP 1: parameter default, perulangan for + continue, dan pencarian teks.
    """
    kata = (kata_kunci or "").lower().strip()
    hasil = []
    for atlet in daftar_atlet:
        if not _cocok(atlet.olahraga, olahraga):
            continue
        if not _cocok(atlet.kategori, kategori):
            continue
        if not _cocok(atlet.kota, kota):
            continue
        if not _level_cukup(atlet.level, level):
            continue
        if kata:
            teks_atlet = " ".join([
                atlet.nama,
                atlet.username,
                atlet.posisi,
                atlet.bio,
            ]).lower()
            if kata not in teks_atlet:
                continue
        hasil.append(atlet)
    return hasil
