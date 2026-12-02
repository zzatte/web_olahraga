"""
core/rating.py — Review & rating tim dan penyelenggara lomba.

Tujuan fitur: membantu user menghindari tim/lomba abal-abal dengan
memberi LABEL KEPERCAYAAN berdasarkan rata-rata bintang.

Konsep DDP 1:
- Perhitungan rata-rata (sum / len) dan round()
- Dictionary sebagai penghitung (counter)
- Percabangan bertingkat untuk menentukan label
- Pengecekan pembagian dengan nol
"""

import config


def rata_rata(daftar_review):
    """Rata-rata bintang, dibulatkan 1 angka desimal. 0.0 jika kosong."""
    if len(daftar_review) == 0:
        return 0.0
    total = sum(r.bintang for r in daftar_review)
    return round(total / len(daftar_review), 1)


def distribusi_bintang(daftar_review):
    """Menghitung berapa ulasan untuk tiap bintang.

    Hasil: {5: 10, 4: 3, 3: 1, 2: 0, 1: 0}
    Dipakai untuk membuat grafik batang di halaman tim/penyelenggara.
    """
    # Dictionary comprehension: siapkan semua kunci dengan nilai 0
    hitungan = {bintang: 0 for bintang in range(5, 0, -1)}
    for r in daftar_review:
        hitungan[r.bintang] += 1
    return hitungan


def label_kepercayaan(daftar_review):
    """Memberi label berdasarkan jumlah ulasan dan rata-rata bintang."""
    jumlah = len(daftar_review)
    rata = rata_rata(daftar_review)

    if jumlah == 0:
        return "Belum ada ulasan"
    elif jumlah < config.MIN_ULASAN_UNTUK_LABEL:
        return "Ulasan masih sedikit"
    elif rata >= 4.0:
        return "Terpercaya"
    elif rata >= 2.5:
        return "Cukup baik"
    else:
        return "Hati-hati"


def ringkasan_rating(daftar_review):
    """Semua informasi rating dalam satu dictionary (siap ditampilkan)."""
    return {
        "jumlah": len(daftar_review),
        "rata_rata": rata_rata(daftar_review),
        "distribusi": distribusi_bintang(daftar_review),
        "label": label_kepercayaan(daftar_review),
    }


def boleh_review(penulis_id, target_jenis, target_id, review_lama,
                 kapten_id=None):
    """Aturan agar rating tidak dicurangi.

    - Satu user hanya boleh memberi SATU ulasan per target.
    - User tidak boleh menilai dirinya sendiri (sebagai penyelenggara)
      atau tim yang ia pimpin (sebagai kapten).

    Mengembalikan tuple (boleh: bool, pesan: str).
    """
    if target_jenis == "penyelenggara" and penulis_id == target_id:
        return False, "Kamu tidak bisa menilai dirimu sendiri."
    if target_jenis == "tim" and kapten_id == penulis_id:
        return False, "Kapten tidak bisa menilai timnya sendiri."

    for r in review_lama:
        if (r.penulis_id == penulis_id and r.target_jenis == target_jenis
                and r.target_id == target_id):
            return False, "Kamu sudah pernah memberi ulasan untuk ini."
    return True, ""
