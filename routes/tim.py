"""
routes/tim.py — Cari tim, buat/ubah/hapus tim, dan halaman tim.

Halaman:
    /tim                                   cari tim (filter)
    /tim/buat                              buat tim (pembuat jadi kapten)
    /tim/<id>                              halaman tim
    /tim/<id>/edit                         ubah data tim (kapten)
Aksi kapten (POST):
    /tim/<id>/hapus, /tim/<id>/kapten (serahkan jabatan)
    /tim/<id>/undang, /undangan/<id>/batal
    /tim/<id>/anggota/<uid>/keluarkan
    /tim/<id>/jadwal, /tim/<id>/jadwal/<jid>/edit, /tim/<id>/jadwal/<jid>/hapus
    /tim/<id>/pertandingan, .../<pid>/edit, .../<pid>/hapus
    /tim/<id>/lowongan, /lowongan/<id>/edit, /lowongan/<id>/<tutup|buka|hapus>
Aksi anggota (POST):
    /tim/<id>/keluar

Anggota baru hanya masuk lewat UNDANGAN yang diterima atau LAMARAN yang
diterima kapten, tidak pernah dimasukkan langsung.

Konsep DDP 1:
- Fungsi bantu agar kode tidak berulang (_jalankan, _pastikan_kapten)
- Fungsi sebagai argumen: _jalankan(fungsi, ...) memanggil fungsi apa pun
- Dictionary berisi fungsi (AKSI_LOWONGAN)
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from core import konstanta, pencarian, rekomendasi
from core import turnamen as logika_turnamen
from database import query_keanggotaan, query_pengguna, query_review, query_tim
from routes.bantuan import (ambil_db, baca_filter, kembali_ke, login_required,
                            profil_required)
from routes.profil import data_olahraga

bp = Blueprint("tim", __name__)


# ===============================================================
# Fungsi bantu
# ===============================================================

def _ambil_tim_atau_404(tim_id):
    tim = query_tim.ambil_tim(ambil_db(), tim_id)
    if tim is None:
        abort(404)
    return tim


def _pastikan_kapten(tim_id):
    """Tim hanya boleh dikelola kaptennya; selain itu -> 403 Forbidden."""
    tim = _ambil_tim_atau_404(tim_id)
    if g.user.id != tim.kapten_id:
        abort(403)
    return tim


def _jalankan(fungsi, pesan_sukses, *args):
    """Memanggil fungsi database, lalu menampilkan pesan sukses atau error.
    Mengembalikan True jika berhasil."""
    try:
        fungsi(ambil_db(), *args)
    except ValueError as e:
        flash(str(e), "error")
        return False
    flash(pesan_sukses, "sukses")
    return True


def _ke_halaman_tim(tim_id):
    return redirect(url_for("tim.detail", tim_id=tim_id))


def pilihan_filter(filter_aktif):
    """Isi dropdown filter (dipakai juga oleh halaman lowongan)."""
    olahraga = filter_aktif.get("olahraga") or None
    return {
        "daftar_olahraga": list(konstanta.OLAHRAGA),
        "daftar_kategori": konstanta.KATEGORI,
        "saran_kota": konstanta.KOTA,
        # Posisi & level/rank baru muncul setelah olahraga dipilih
        "daftar_posisi": konstanta.daftar_posisi(olahraga),
        "daftar_level": konstanta.daftar_level(olahraga) if olahraga else [],
    }


# ===============================================================
# Cari tim
# ===============================================================

@bp.route("/tim")
def cari():
    kon = ambil_db()
    filter_aktif = baca_filter("q", "olahraga", "kategori", "kota", "level", "posisi")
    hasil = pencarian.filter_tim(
        query_tim.semua_tim(kon),
        olahraga=filter_aktif["olahraga"], kategori=filter_aktif["kategori"],
        kota=filter_aktif["kota"], level=filter_aktif["level"], posisi=filter_aktif["posisi"],
        daftar_lowongan=query_tim.semua_lowongan(kon, hanya_dibuka=True))
    hasil = pencarian.cari_kata_kunci(hasil, filter_aktif["q"])
    return render_template("tim/cari.html", daftar_tim=hasil, filter_aktif=filter_aktif,
                           **pilihan_filter(filter_aktif))


# ===============================================================
# Buat & ubah tim
# ===============================================================

@bp.route("/tim/buat", methods=["GET", "POST"])
@profil_required
def buat():
    isi_form = {"nama": "", "olahraga": g.user.olahraga, "kota": g.user.kota,
                "level": g.user.level, "deskripsi": "", "maks_anggota": "10"}
    if request.method == "POST":
        isi_form = {k: request.form.get(k, "").strip() for k in isi_form}
        try:
            tim_id = query_tim.buat_tim(
                ambil_db(), isi_form["nama"], isi_form["olahraga"], isi_form["kota"],
                isi_form["level"], g.user.id, isi_form["deskripsi"], isi_form["maks_anggota"])
        except ValueError as e:
            flash(str(e), "error")
        else:
            flash("Tim berhasil dibuat. Kamu adalah kaptennya!", "sukses")
            return _ke_halaman_tim(tim_id)

    return render_template("tim/form.html", isi_form=isi_form, tim=None,
                           # hanya olahraga yang dimainkan pembuat
                           daftar_olahraga=sorted(g.user.semua_olahraga),
                           data_olahraga=data_olahraga(), saran_kota=konstanta.KOTA)


@bp.route("/tim/<int:tim_id>/edit", methods=["GET", "POST"])
@login_required
def edit(tim_id):
    tim = _pastikan_kapten(tim_id)
    isi_form = {"nama": tim.nama, "olahraga": tim.olahraga, "kota": tim.kota,
                "level": tim.level, "deskripsi": tim.deskripsi,
                "maks_anggota": str(tim.maks_anggota)}
    if request.method == "POST":
        isi_form.update({k: request.form.get(k, "").strip()
                         for k in ("nama", "kota", "level", "deskripsi", "maks_anggota")})
        if _jalankan(query_tim.ubah_tim, "Data tim disimpan.", tim_id, g.user.id,
                     isi_form["nama"], isi_form["kota"], isi_form["level"],
                     isi_form["deskripsi"], isi_form["maks_anggota"]):
            return _ke_halaman_tim(tim_id)

    return render_template("tim/form.html", isi_form=isi_form, tim=tim,
                           daftar_olahraga=[tim.olahraga],     # olahraga tim tidak bisa diganti
                           data_olahraga=data_olahraga(), saran_kota=konstanta.KOTA)


@bp.route("/tim/<int:tim_id>/hapus", methods=["POST"])
@login_required
def hapus(tim_id):
    tim = _pastikan_kapten(tim_id)
    if request.form.get("konfirmasi", "").strip() != tim.nama:
        flash("Ketik nama tim persis untuk menghapus.", "error")
        return _ke_halaman_tim(tim_id)
    _jalankan(query_tim.hapus_tim, f"Tim {tim.nama} dihapus.", tim_id, g.user.id)
    return redirect(url_for("tim.cari"))


@bp.route("/tim/<int:tim_id>/kapten", methods=["POST"])
@login_required
def serahkan_kapten(tim_id):
    _pastikan_kapten(tim_id)
    _jalankan(query_tim.ganti_kapten, "Jabatan kapten sudah diserahkan.", tim_id, g.user.id,
              request.form.get("user_id", type=int))
    return _ke_halaman_tim(tim_id)


# ===============================================================
# Halaman tim
# ===============================================================

@bp.route("/tim/<int:tim_id>")
def detail(tim_id):
    kon = ambil_db()
    tim = _ambil_tim_atau_404(tim_id)
    lowongan = query_tim.lowongan_tim(kon, tim_id, hanya_dibuka=False)
    adalah_kapten = g.user is not None and g.user.id == tim.kapten_id

    # Khusus kapten: pelamar & atlet yang cocok per lowongan, undangan terkirim
    pelamar, kandidat, undangan = {}, {}, []
    if adalah_kapten:
        semua_atlet = query_pengguna.semua_atlet(kon)
        for low in lowongan:
            pelamar[low.id] = query_keanggotaan.pelamar_lowongan(kon, low.id)
            if low.masih_dibuka():
                kandidat[low.id] = rekomendasi.rekomendasi_atlet(low, semua_atlet, jumlah=3)
        undangan = query_keanggotaan.undangan_dari_tim(kon, tim_id)

    return render_template(
        "tim/detail.html",
        tim=tim,
        kapten=query_pengguna.ambil_pengguna(kon, tim.kapten_id),
        statistik=tim.statistik(),
        lowongan=lowongan,
        rating=query_review.ringkasan_untuk(kon, "tim", tim_id),
        ulasan=query_review.review_dengan_penulis(kon, "tim", tim_id),
        adalah_kapten=adalah_kapten,
        adalah_anggota=g.user is not None and tim.punya_anggota(g.user.id),
        status_lamaran=(query_keanggotaan.status_lamaran_saya(kon, g.user.id) if g.user else {}),
        pelamar=pelamar, kandidat=kandidat, undangan=undangan,
        daftar_hari=konstanta.HARI,
        daftar_level=konstanta.daftar_level(tim.olahraga),
        daftar_posisi=konstanta.daftar_posisi(tim.olahraga),
    )


# ===============================================================
# Anggota & undangan
# ===============================================================

@bp.route("/tim/<int:tim_id>/undang", methods=["POST"])
@login_required
def undang(tim_id):
    _pastikan_kapten(tim_id)
    try:
        atlet = query_keanggotaan.undang(ambil_db(), tim_id, g.user.id,
                                         request.form.get("username", ""))
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(f"Undangan dikirim ke {atlet.nama}. Ia menjadi anggota setelah menerima.", "sukses")
    return _ke_halaman_tim(tim_id)


@bp.route("/undangan/<int:undangan_id>/batal", methods=["POST"])
@login_required
def batal_undangan(undangan_id):
    _jalankan(query_keanggotaan.batalkan_undangan, "Undangan dibatalkan.", undangan_id, g.user.id)
    return kembali_ke(url_for("notifikasi.daftar"))


@bp.route("/tim/<int:tim_id>/anggota/<int:user_id>/keluarkan", methods=["POST"])
@login_required
def keluarkan_anggota(tim_id, user_id):
    _pastikan_kapten(tim_id)
    _jalankan(query_tim.keluarkan_anggota, "Anggota dikeluarkan dari tim.", tim_id, user_id)
    return _ke_halaman_tim(tim_id)


@bp.route("/tim/<int:tim_id>/keluar", methods=["POST"])
@login_required
def keluar_tim(tim_id):
    _ambil_tim_atau_404(tim_id)
    _jalankan(query_tim.keluarkan_anggota, "Kamu sudah keluar dari tim.", tim_id, g.user.id)
    return _ke_halaman_tim(tim_id)


# ===============================================================
# Jadwal latihan
# ===============================================================

def _data_jadwal():
    f = request.form
    return f.get("hari", ""), f.get("jam_mulai", ""), f.get("jam_selesai", ""), f.get("lokasi", "")


@bp.route("/tim/<int:tim_id>/jadwal", methods=["POST"])
@login_required
def tambah_jadwal(tim_id):
    _pastikan_kapten(tim_id)
    _jalankan(query_tim.tambah_jadwal, "Jadwal latihan ditambahkan.", tim_id, *_data_jadwal())
    return _ke_halaman_tim(tim_id)


@bp.route("/tim/<int:tim_id>/jadwal/<int:jadwal_id>/edit", methods=["GET", "POST"])
@login_required
def edit_jadwal(tim_id, jadwal_id):
    tim = _pastikan_kapten(tim_id)
    try:
        jadwal = query_tim.ambil_jadwal(ambil_db(), jadwal_id, tim_id)
    except ValueError:
        abort(404)
    if request.method == "POST":
        if _jalankan(query_tim.ubah_jadwal, "Jadwal disimpan.", jadwal_id, tim_id, *_data_jadwal()):
            return _ke_halaman_tim(tim_id)
    return render_template("tim/edit_jadwal.html", tim=tim, jadwal=jadwal,
                           daftar_hari=konstanta.HARI)


@bp.route("/tim/<int:tim_id>/jadwal/<int:jadwal_id>/hapus", methods=["POST"])
@login_required
def hapus_jadwal(tim_id, jadwal_id):
    _pastikan_kapten(tim_id)
    _jalankan(query_tim.hapus_jadwal, "Jadwal dihapus.", jadwal_id, tim_id)
    return _ke_halaman_tim(tim_id)


# ===============================================================
# Riwayat pertandingan
# ===============================================================

def _data_pertandingan():
    """Membaca form pertandingan. Tanggal teks -> objek date (bisa raise)."""
    f = request.form
    tanggal = logika_turnamen.parse_tanggal(f.get("tanggal"), "Tanggal pertandingan")
    return (f.get("lawan", ""), tanggal, f.get("skor_tim", ""), f.get("skor_lawan", ""),
            f.get("kompetisi", "").strip())


@bp.route("/tim/<int:tim_id>/pertandingan", methods=["POST"])
@login_required
def tambah_pertandingan(tim_id):
    _pastikan_kapten(tim_id)
    try:
        data = _data_pertandingan()
    except ValueError as e:
        flash(str(e), "error")
    else:
        _jalankan(query_tim.tambah_pertandingan, "Hasil pertandingan dicatat.", tim_id, *data)
    return _ke_halaman_tim(tim_id)


@bp.route("/tim/<int:tim_id>/pertandingan/<int:pertandingan_id>/edit", methods=["GET", "POST"])
@login_required
def edit_pertandingan(tim_id, pertandingan_id):
    tim = _pastikan_kapten(tim_id)
    try:
        pertandingan = query_tim.ambil_pertandingan(ambil_db(), pertandingan_id, tim_id)
    except ValueError:
        abort(404)
    if request.method == "POST":
        try:
            data = _data_pertandingan()
        except ValueError as e:
            flash(str(e), "error")
        else:
            if _jalankan(query_tim.ubah_pertandingan, "Pertandingan disimpan.",
                         pertandingan_id, tim_id, *data):
                return _ke_halaman_tim(tim_id)
    return render_template("tim/edit_pertandingan.html", tim=tim, pertandingan=pertandingan)


@bp.route("/tim/<int:tim_id>/pertandingan/<int:pertandingan_id>/hapus", methods=["POST"])
@login_required
def hapus_pertandingan(tim_id, pertandingan_id):
    _pastikan_kapten(tim_id)
    _jalankan(query_tim.hapus_pertandingan, "Pertandingan dihapus.", pertandingan_id, tim_id)
    return _ke_halaman_tim(tim_id)


# ===============================================================
# Lowongan
# ===============================================================

@bp.route("/tim/<int:tim_id>/lowongan", methods=["POST"])
@login_required
def buat_lowongan(tim_id):
    _pastikan_kapten(tim_id)
    f = request.form
    _jalankan(query_tim.buat_lowongan, "Lowongan dipasang.", tim_id, f.get("posisi", ""),
              f.get("level_min", ""), f.get("jumlah", "1"), f.get("deskripsi", "").strip(),
              g.user.id)
    return _ke_halaman_tim(tim_id)


@bp.route("/lowongan/<int:lowongan_id>/edit", methods=["GET", "POST"])
@login_required
def edit_lowongan(lowongan_id):
    low = query_tim.ambil_lowongan(ambil_db(), lowongan_id)
    if low is None:
        abort(404)
    if low.tim.kapten_id != g.user.id:
        abort(403)
    if request.method == "POST":
        f = request.form
        if _jalankan(query_tim.ubah_lowongan, "Lowongan disimpan.", lowongan_id, g.user.id,
                     f.get("posisi", ""), f.get("level_min", ""), f.get("jumlah", "1"),
                     f.get("deskripsi", "").strip()):
            return _ke_halaman_tim(low.tim.id)
    return render_template("lowongan/edit.html", low=low,
                           daftar_posisi=konstanta.daftar_posisi(low.tim.olahraga),
                           daftar_level=konstanta.daftar_level(low.tim.olahraga))


# Aksi sederhana pada lowongan: nama di URL -> (fungsi database, pesan)
AKSI_LOWONGAN = {
    "tutup": (query_tim.tutup_lowongan, "Lowongan ditutup."),
    "buka": (query_tim.buka_lagi_lowongan, "Lowongan dibuka lagi."),
    "hapus": (query_tim.hapus_lowongan, "Lowongan dihapus."),
}


@bp.route("/lowongan/<int:lowongan_id>/<aksi>", methods=["POST"])
@login_required
def aksi_lowongan(lowongan_id, aksi):
    if aksi not in AKSI_LOWONGAN:
        abort(404)
    fungsi, pesan = AKSI_LOWONGAN[aksi]
    _jalankan(fungsi, pesan, lowongan_id, g.user.id)
    return kembali_ke(url_for("lowongan.daftar"))
