"""
routes/profil.py — Profil atlet (bisa lebih dari satu olahraga) dan prestasi.

Halaman:
    /profil                               ke halaman profil milik sendiri
    /profil/edit                          data diri (nama, kota, bio) + daftar olahraga
    /profil/olahraga             (POST)   tambah / perbarui satu olahraga
    /profil/olahraga/hapus       (POST)   hapus satu olahraga
    /profil/olahraga/utama       (POST)   jadikan olahraga utama
    /atlet/<username>                     profil publik
    /profil/prestasi             (POST)   tambah prestasi
    /profil/prestasi/<id>/hapus  (POST)   hapus prestasi

Keputusan tim: profil boleh kosong. Tanpa profil, rekomendasi tim kosong.

Konsep DDP 1:
- Dictionary comprehension untuk membaca form
- Dictionary bersarang dikirim ke template (olahraga -> posisi & level)
- try/except/else
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from core import konstanta, pencarian, pertemanan, validasi, waktu
from database import query_keanggotaan, query_pengguna, query_teman, query_tim, query_turnamen
from routes.bantuan import ambil_db, baca_filter, login_required

bp = Blueprint("profil", __name__)


def data_olahraga():
    """{"Futsal": {"posisi": [...], "level": [...]}, ...} untuk dropdown
    posisi & level yang berubah mengikuti olahraga yang dipilih."""
    return {nama: {"posisi": info["posisi"], "level": info["level"]}
            for nama, info in konstanta.OLAHRAGA.items()}


@bp.route("/profil")
@login_required
def milik_saya():
    return redirect(url_for("profil.publik", username=g.user.username))


@bp.route("/atlet")
def cari():
    """Halaman Cari atlet dengan filter olahraga, kategori, kota, level, dan kata kunci."""
    f = baca_filter("q", "olahraga", "kategori", "kota", "level")
    semua = query_pengguna.semua_atlet(ambil_db())
    daftar_atlet = pencarian.filter_atlet(
        semua,
        olahraga=f["olahraga"],
        kategori=f["kategori"],
        kota=f["kota"],
        level=f["level"],
        kata_kunci=f["q"],
    )
    return render_template(
        "profil/cari.html",
        daftar_atlet=daftar_atlet,
        filter_aktif=f,
        daftar_olahraga=konstanta.daftar_olahraga(),
        daftar_kategori=konstanta.KATEGORI,
        daftar_kota=konstanta.KOTA,
        # Level ikut olahraga yang dipilih (rank e-sport berbeda per game)
        daftar_level=konstanta.daftar_level(f["olahraga"] or None),
    )


@bp.route("/profil/edit", methods=["GET", "POST"])
@login_required
def edit():
    kon = ambil_db()
    dasar = query_pengguna.ambil_profil_dasar(kon, g.user.id) or {"kota": "", "bio": ""}
    isi_form = {"nama": g.user.nama, "kota": dasar["kota"], "bio": dasar["bio"]}

    if request.method == "POST":
        isi_form = {k: request.form.get(k, "").strip() for k in isi_form}
        try:
            query_pengguna.ubah_nama(kon, g.user.id, isi_form["nama"])
            query_pengguna.simpan_profil_dasar(kon, g.user.id, isi_form["kota"], isi_form["bio"])
        except ValueError as e:
            flash(str(e), "error")
        else:
            if query_pengguna.daftar_profil_olahraga(kon, g.user.id):
                flash("Profil berhasil disimpan.", "sukses")
                return redirect(url_for("profil.publik", username=g.user.username))
            flash("Data diri tersimpan. Sekarang tambahkan minimal satu olahraga.", "info")
            return redirect(url_for("profil.edit"))

    daftar_profil = query_pengguna.daftar_profil_olahraga(kon, g.user.id)
    return render_template(
        "profil/edit.html",
        isi_form=isi_form,
        profil_baru=not g.user.punya_profil(),
        daftar_profil=daftar_profil,
        profil_json=[{"olahraga": p.olahraga, "posisi": p.posisi, "level": p.level}
                     for p in daftar_profil],
        data_olahraga=data_olahraga(),
        saran_kota=konstanta.KOTA,
    )


@bp.route("/profil/olahraga", methods=["POST"])
@login_required
def simpan_olahraga():
    f = request.form
    try:
        query_pengguna.simpan_profil_olahraga(ambil_db(), g.user.id, f.get("olahraga", ""),
                                              f.get("posisi", ""), f.get("level", ""))
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(f"{f.get('olahraga')} tersimpan di profilmu.", "sukses")
    return redirect(url_for("profil.edit"))


@bp.route("/profil/olahraga/hapus", methods=["POST"])
@login_required
def hapus_olahraga():
    olahraga = request.form.get("olahraga", "")
    try:
        query_pengguna.hapus_profil_olahraga(ambil_db(), g.user.id, olahraga)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(f"{olahraga} dihapus dari profilmu.", "info")
    return redirect(url_for("profil.edit"))


@bp.route("/profil/olahraga/utama", methods=["POST"])
@login_required
def olahraga_utama():
    try:
        query_pengguna.jadikan_utama(ambil_db(), g.user.id, request.form.get("olahraga", ""))
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("profil.edit"))


@bp.route("/atlet/<username>")
def publik(username):
    kon = ambil_db()
    atlet = query_pengguna.ambil_pengguna_by_username(kon, username)
    if atlet is None:
        abort(404)

    milik_sendiri = g.user is not None and g.user.id == atlet.id

    # Pertemanan: hanya untuk user yang sudah login (keputusan tim)
    teman = {"daftar": [], "status": None, "bersama": []}
    if g.user is not None:
        relasi = query_teman.semua_relasi(kon)
        teman["daftar"] = query_teman.daftar_teman(kon, atlet.id)
        teman["status"] = pertemanan.status_hubungan(g.user.id, atlet.id, relasi)
        id_bersama = pertemanan.teman_bersama(g.user.id, atlet.id, relasi)
        teman["bersama"] = [p for p in teman["daftar"] if p.id in id_bersama]

    return render_template(
        "profil/publik.html",
        atlet=atlet,
        milik_sendiri=milik_sendiri,
        teman=teman,
        daftar_tim=query_tim.tim_milik_atlet(kon, atlet.id),
        lomba_kiriman=query_turnamen.turnamen_penyelenggara(kon, atlet.id) if milik_sendiri else [],
        lamaran=query_keanggotaan.lamaran_saya(kon, atlet.id) if milik_sendiri else [],
        tahun_sekarang=waktu.hari_ini().year,      # batas atas input tahun prestasi
    )


@bp.route("/profil/prestasi", methods=["POST"])
@login_required
def tambah_prestasi():
    if not g.user.punya_profil():
        flash("Lengkapi profil dulu sebelum menambah prestasi.", "info")
        return redirect(url_for("profil.edit"))
    try:
        query_pengguna.tambah_prestasi(ambil_db(), g.user.id, request.form.get("judul", ""),
                                       request.form.get("tahun", ""),
                                       request.form.get("deskripsi", "").strip())
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Prestasi ditambahkan. Upload bukti untuk mendapat badge Terverifikasi.", "sukses")
    return redirect(url_for("profil.publik", username=g.user.username))


@bp.route("/profil/prestasi/<int:prestasi_id>/hapus", methods=["POST"])
@login_required
def hapus_prestasi(prestasi_id):
    try:
        p = query_pengguna.hapus_prestasi(ambil_db(), prestasi_id, g.user.id)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(f"Prestasi \"{p.judul}\" dihapus.", "info")
    return redirect(url_for("profil.publik", username=g.user.username))
