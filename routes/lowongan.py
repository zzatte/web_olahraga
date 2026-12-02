"""
routes/lowongan.py — Lowongan pemain dan rekomendasi tim.

Halaman:
    /lowongan       daftar lowongan terbuka + filter
                    (jika login & punya profil, setiap lowongan diberi
                     skor kecocokan dari algoritma rekomendasi)
    /rekomendasi    "Tim yang cocok untukmu" (wajib login)

Keputusan tim: profil boleh kosong. Jika belum ada profil, halaman
rekomendasi menampilkan "Belum ada rekomendasi".

Konsep DDP 1:
- Memakai ulang fungsi dari core/ (filter_lowongan, hitung_skor,
  rekomendasi_tim) tanpa menulis ulang logikanya
- Dictionary {id_lowongan: skor} untuk ditampilkan di template
"""

from flask import Blueprint, g, render_template

from core import pencarian, rekomendasi
from database import query_tim
from routes.bantuan import ambil_db, baca_filter, login_required
from routes.tim import pilihan_filter

bp = Blueprint("lowongan", __name__)


@bp.route("/lowongan")
def daftar():
    filter_aktif = baca_filter("olahraga", "kategori", "kota", "level", "posisi")
    semua = query_tim.semua_lowongan(ambil_db(), hanya_dibuka=True)
    hasil = pencarian.filter_lowongan(
        semua, olahraga=filter_aktif["olahraga"], kategori=filter_aktif["kategori"],
        kota=filter_aktif["kota"], level=filter_aktif["level"],
        posisi=filter_aktif["posisi"])

    # Skor kecocokan untuk user yang sudah punya profil
    skor = {}
    if g.user and g.user.punya_profil():
        for low in hasil:
            nilai, _alasan = rekomendasi.hitung_skor(g.user, low)
            if nilai > 0:
                skor[low.id] = nilai

    return render_template("lowongan/daftar.html", daftar_lowongan=hasil, skor=skor,
                           filter_aktif=filter_aktif, **pilihan_filter(filter_aktif))


@bp.route("/rekomendasi")
@login_required
def rekomendasi_untukku():
    hasil = []
    if g.user.punya_profil():
        semua = query_tim.semua_lowongan(ambil_db(), hanya_dibuka=True)
        hasil = rekomendasi.rekomendasi_tim(g.user, semua, jumlah=10)

    return render_template("lowongan/rekomendasi.html", hasil=hasil,
                           punya_profil=g.user.punya_profil())
