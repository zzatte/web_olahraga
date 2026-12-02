"""
routes/tim.py — Cari tim, buat tim, dan halaman tim.

Halaman:
    /tim                       cari tim (filter olahraga, kota, level, posisi)
    /tim/buat                  buat tim baru (pembuat menjadi kapten)
    /tim/<id>                  halaman tim: anggota, jadwal, statistik,
                               riwayat, lowongan, rating
Aksi (POST) khusus kapten:
    /tim/<id>/anggota          tambah anggota lewat username
    /tim/<id>/anggota/<uid>/keluarkan
    /tim/<id>/jadwal           tambah jadwal latihan
    /tim/<id>/pertandingan     tambah riwayat pertandingan
    /tim/<id>/lowongan         pasang lowongan pemain
    /lowongan/<id>/tutup       tutup lowongan
Aksi anggota:
    /tim/<id>/keluar           keluar dari tim

Konsep DDP 1:
- Fungsi bantu agar kode tidak berulang (_ambil_tim_kapten, _jalankan)
- Fungsi sebagai argumen: _jalankan(fungsi, ...) memanggil fungsi apa pun
- try/except ValueError untuk aturan dari class Tim
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from core import konstanta, pencarian, rekomendasi
from core import turnamen as logika_turnamen
from database import query_pengguna, query_review, query_tim
from routes.bantuan import (alamat_aman, ambil_db, baca_filter, login_required,
                            profil_required)

bp = Blueprint("tim", __name__)


# ===============================================================
# Fungsi bantu
# ===============================================================

def _ambil_tim_atau_404(tim_id):
    tim = query_tim.ambil_tim(ambil_db(), tim_id)
    if tim is None:
        abort(404)
    return tim


def _ambil_tim_kapten(tim_id):
    """Tim hanya boleh dikelola kaptennya; selain itu -> 403 Forbidden."""
    tim = _ambil_tim_atau_404(tim_id)
    if g.user.id != tim.kapten_id:
        abort(403)
    return tim


def _jalankan(fungsi, pesan_sukses, *args):
    """Memanggil fungsi database, lalu menampilkan pesan sukses atau error.

    Dipakai oleh semua aksi kapten supaya try/except tidak ditulis berulang.
    """
    try:
        fungsi(ambil_db(), *args)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(pesan_sukses, "sukses")


# ===============================================================
# Cari tim
# ===============================================================

@bp.route("/tim")
def cari():
    kon = ambil_db()
    filter_aktif = baca_filter("q", "olahraga", "kategori", "kota", "level", "posisi")

    semua_tim = query_tim.semua_tim(kon)
    hasil = pencarian.filter_tim(
        semua_tim,
        olahraga=filter_aktif["olahraga"], kategori=filter_aktif["kategori"],
        kota=filter_aktif["kota"], level=filter_aktif["level"],
        posisi=filter_aktif["posisi"],
        daftar_lowongan=query_tim.semua_lowongan(kon, hanya_dibuka=True),
    )
    hasil = pencarian.cari_kata_kunci(hasil, filter_aktif["q"])

    return render_template("tim/cari.html", daftar_tim=hasil,
                           filter_aktif=filter_aktif, **pilihan_filter(filter_aktif))


def pilihan_filter(filter_aktif):
    """Isi dropdown filter (dipakai juga oleh halaman lowongan)."""
    return {
        "daftar_olahraga": list(konstanta.OLAHRAGA),
        "daftar_kategori": konstanta.KATEGORI,
        "daftar_kota": konstanta.KOTA,
        "daftar_level": konstanta.LEVEL,
        # Posisi hanya muncul setelah olahraga dipilih
        "daftar_posisi": konstanta.daftar_posisi(filter_aktif.get("olahraga")),
    }


# ===============================================================
# Buat tim
# ===============================================================

@bp.route("/tim/buat", methods=["GET", "POST"])
@profil_required
def buat():
    isi_form = {"nama": "", "kota": g.user.kota, "level": g.user.level,
                "deskripsi": "", "maks_anggota": "10"}

    if request.method == "POST":
        isi_form = {k: request.form.get(k, "").strip() for k in isi_form}
        try:
            tim_id = query_tim.buat_tim(
                ambil_db(), isi_form["nama"], g.user.olahraga, isi_form["kota"],
                isi_form["level"], g.user.id, isi_form["deskripsi"], isi_form["maks_anggota"])
        except ValueError as e:
            flash(str(e), "error")
        else:
            flash("Tim berhasil dibuat. Kamu adalah kaptennya!", "sukses")
            return redirect(url_for("tim.detail", tim_id=tim_id))

    return render_template("tim/buat.html", isi_form=isi_form,
                           daftar_kota=konstanta.KOTA, daftar_level=konstanta.LEVEL)


# ===============================================================
# Halaman tim
# ===============================================================

@bp.route("/tim/<int:tim_id>")
def detail(tim_id):
    kon = ambil_db()
    tim = _ambil_tim_atau_404(tim_id)
    lowongan = query_tim.lowongan_tim(kon, tim_id)
    adalah_kapten = g.user is not None and g.user.id == tim.kapten_id

    # Khusus kapten: atlet yang cocok untuk setiap lowongan.
    # Dictionary {id_lowongan: [(atlet, skor, alasan), ...]}
    kandidat = {}
    if adalah_kapten and lowongan:
        semua_atlet = query_pengguna.semua_atlet(kon)
        for low in lowongan:
            kandidat[low.id] = rekomendasi.rekomendasi_atlet(low, semua_atlet, jumlah=3)

    return render_template(
        "tim/detail.html",
        tim=tim,
        kapten=query_pengguna.ambil_pengguna(kon, tim.kapten_id),
        statistik=tim.statistik(),
        lowongan=lowongan,
        rating=query_review.ringkasan_untuk(kon, "tim", tim_id),
        adalah_kapten=adalah_kapten,
        adalah_anggota=g.user is not None and tim.punya_anggota(g.user.id),
        kandidat=kandidat,
        daftar_hari=konstanta.HARI,
        daftar_level=konstanta.LEVEL,
        daftar_posisi=konstanta.daftar_posisi(tim.olahraga),
    )


# ===============================================================
# Aksi kapten
# ===============================================================

@bp.route("/tim/<int:tim_id>/anggota", methods=["POST"])
@login_required
def tambah_anggota(tim_id):
    _ambil_tim_kapten(tim_id)
    username = request.form.get("username", "").strip().lstrip("@")
    atlet = query_pengguna.ambil_pengguna_by_username(ambil_db(), username)
    if atlet is None:
        flash(f"Username @{username} tidak ditemukan.", "error")
    else:
        _jalankan(query_tim.tambah_anggota, f"{atlet.nama} bergabung ke tim.", tim_id, atlet.id)
    return redirect(url_for("tim.detail", tim_id=tim_id))


@bp.route("/tim/<int:tim_id>/anggota/<int:user_id>/keluarkan", methods=["POST"])
@login_required
def keluarkan_anggota(tim_id, user_id):
    _ambil_tim_kapten(tim_id)
    _jalankan(query_tim.keluarkan_anggota, "Anggota dikeluarkan dari tim.", tim_id, user_id)
    return redirect(url_for("tim.detail", tim_id=tim_id))


@bp.route("/tim/<int:tim_id>/jadwal", methods=["POST"])
@login_required
def tambah_jadwal(tim_id):
    _ambil_tim_kapten(tim_id)
    f = request.form
    _jalankan(query_tim.tambah_jadwal, "Jadwal latihan ditambahkan.", tim_id,
              f.get("hari", ""), f.get("jam_mulai", ""), f.get("jam_selesai", ""),
              f.get("lokasi", ""))
    return redirect(url_for("tim.detail", tim_id=tim_id))


@bp.route("/tim/<int:tim_id>/pertandingan", methods=["POST"])
@login_required
def tambah_pertandingan(tim_id):
    _ambil_tim_kapten(tim_id)
    f = request.form
    try:
        tanggal = logika_turnamen.parse_tanggal(f.get("tanggal"), "Tanggal pertandingan")
    except ValueError as e:
        flash(str(e), "error")
    else:
        _jalankan(query_tim.tambah_pertandingan, "Hasil pertandingan dicatat.", tim_id,
                  f.get("lawan", ""), tanggal, f.get("skor_tim", ""),
                  f.get("skor_lawan", ""), f.get("kompetisi", "").strip())
    return redirect(url_for("tim.detail", tim_id=tim_id))


@bp.route("/tim/<int:tim_id>/lowongan", methods=["POST"])
@login_required
def buat_lowongan(tim_id):
    _ambil_tim_kapten(tim_id)
    f = request.form
    _jalankan(query_tim.buat_lowongan, "Lowongan dipasang.", tim_id,
              f.get("posisi", ""), f.get("level_min", ""), f.get("jumlah", "1"),
              f.get("deskripsi", "").strip(), g.user.id)
    return redirect(url_for("tim.detail", tim_id=tim_id))


@bp.route("/lowongan/<int:lowongan_id>/tutup", methods=["POST"])
@login_required
def tutup_lowongan(lowongan_id):
    # Pengecekan kapten dilakukan di dalam query_tim.tutup_lowongan
    _jalankan(query_tim.tutup_lowongan, "Lowongan ditutup.", lowongan_id, g.user.id)
    # Kembali ke halaman asal (dikirim form sebagai input tersembunyi "kembali")
    kembali = request.form.get("kembali", "")
    return redirect(kembali if alamat_aman(kembali) else url_for("lowongan.daftar"))


# ===============================================================
# Aksi anggota
# ===============================================================

@bp.route("/tim/<int:tim_id>/keluar", methods=["POST"])
@login_required
def keluar_tim(tim_id):
    _ambil_tim_atau_404(tim_id)
    _jalankan(query_tim.keluarkan_anggota, "Kamu sudah keluar dari tim.", tim_id, g.user.id)
    return redirect(url_for("tim.detail", tim_id=tim_id))
