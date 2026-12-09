"""
routes/lowongan.py — Lowongan pemain, lamaran, dan rekomendasi tim.

Halaman:
    /lowongan                         daftar lowongan terbuka + filter
    /rekomendasi                      "Tim yang cocok untukmu" (wajib login)
Aksi (POST, wajib login):
    /lowongan/<id>/lamar              atlet melamar (boleh dengan pesan)
    /lamaran/<id>/batal               atlet membatalkan lamarannya
    /lamaran/<id>/terima|tolak        kapten memutuskan lamaran

Konsep DDP 1:
- Memakai ulang fungsi dari core/ (filter_lowongan, hitung_skor, rekomendasi_tim)
- Dictionary {id_lowongan: skor} dan {id_lowongan: status_lamaran} ke template
"""

from flask import Blueprint, abort, flash, g, render_template, request, url_for

from core import pencarian, rekomendasi
from database import query_keanggotaan, query_tim
from routes.bantuan import ambil_db, baca_filter, kembali_ke, login_required
from routes.tim import pilihan_filter

bp = Blueprint("lowongan", __name__)


@bp.route("/lowongan")
def daftar():
    kon = ambil_db()
    filter_aktif = baca_filter("olahraga", "kategori", "kota", "level", "posisi")
    hasil = pencarian.filter_lowongan(
        query_tim.semua_lowongan(kon, hanya_dibuka=True),
        olahraga=filter_aktif["olahraga"], kategori=filter_aktif["kategori"],
        kota=filter_aktif["kota"], level=filter_aktif["level"], posisi=filter_aktif["posisi"])

    # Skor kecocokan & status lamaran untuk user yang login
    skor, status_lamaran = {}, {}
    if g.user:
        status_lamaran = query_keanggotaan.status_lamaran_saya(kon, g.user.id)
        if g.user.punya_profil():
            for low in hasil:
                nilai, _alasan = rekomendasi.hitung_skor(g.user, low)
                if nilai > 0:
                    skor[low.id] = nilai

    return render_template("lowongan/daftar.html", daftar_lowongan=hasil, skor=skor,
                           status_lamaran=status_lamaran, filter_aktif=filter_aktif,
                           **pilihan_filter(filter_aktif))


@bp.route("/rekomendasi")
@login_required
def rekomendasi_untukku():
    kon = ambil_db()
    hasil = []
    if g.user.punya_profil():
        hasil = rekomendasi.rekomendasi_tim(
            g.user, query_tim.semua_lowongan(kon, hanya_dibuka=True), jumlah=10)
    return render_template("lowongan/rekomendasi.html", hasil=hasil,
                           punya_profil=g.user.punya_profil(),
                           status_lamaran=query_keanggotaan.status_lamaran_saya(kon, g.user.id))


@bp.route("/lowongan/<int:lowongan_id>/lamar", methods=["POST"])
@login_required
def lamar(lowongan_id):
    try:
        low = query_keanggotaan.lamar(ambil_db(), lowongan_id, g.user.id,
                                      request.form.get("pesan", ""))
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(f"Lamaran terkirim ke kapten {low.tim.nama}. Tunggu keputusannya ya.", "sukses")
    return kembali_ke(url_for("lowongan.daftar"))


@bp.route("/lamaran/<int:lamaran_id>/batal", methods=["POST"])
@login_required
def batal_lamaran(lamaran_id):
    try:
        query_keanggotaan.batalkan_lamaran(ambil_db(), lamaran_id, g.user.id)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Lamaran dibatalkan.", "info")
    return kembali_ke(url_for("notifikasi.daftar"))


@bp.route("/lamaran/<int:lamaran_id>/<keputusan>", methods=["POST"])
@login_required
def putuskan_lamaran(lamaran_id, keputusan):
    if keputusan not in ("terima", "tolak"):
        abort(404)
    try:
        query_keanggotaan.putuskan_lamaran(ambil_db(), lamaran_id, g.user.id,
                                           keputusan == "terima")
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Pelamar sudah bergabung ke tim." if keputusan == "terima"
              else "Lamaran ditolak.", "sukses" if keputusan == "terima" else "info")
    return kembali_ke(url_for("notifikasi.daftar"))
