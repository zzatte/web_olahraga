"""
routes/profil.py — Profil atlet dan prestasi.

Halaman:
    /profil                          ke halaman profil milik sendiri
    /profil/edit                     isi / ubah profil (wajib login)
    /atlet/<username>                profil publik, bisa dilihat siapa saja
    /profil/prestasi        (POST)   tambah prestasi
    /profil/prestasi/<id>/hapus (POST) hapus prestasi

Profil publik juga menampilkan tombol pertemanan dan daftar teman
(hanya untuk user yang sudah login).

Keputusan tim: profil boleh kosong. Atlet tanpa profil tetap bisa
memakai web, hanya saja rekomendasi tim belum bisa dihitung.

Konsep DDP 1:
- Membaca beberapa input form sekaligus dengan dictionary comprehension
- Pemanggilan fungsi validasi dari core/ di dalam try/except
- Mengirim struktur data (dict olahraga -> posisi) ke template
"""

from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

<<<<<<< HEAD
from core import konstanta, pertemanan, validasi
from database import query_pengguna, query_teman, query_tim, query_turnamen
from routes.bantuan import ambil_db, login_required
=======
from core import konstanta, pencarian, pertemanan, validasi
from database import query_pengguna, query_teman, query_tim, query_turnamen
from routes.bantuan import ambil_db, baca_filter, login_required
>>>>>>> 3b67df46d67ec573e54bccf787ddbd1489b299c6

bp = Blueprint("profil", __name__)

KOLOM_PROFIL = ["nama", "olahraga", "posisi", "level", "kota", "bio"]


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
        daftar_level=konstanta.LEVEL,
    )


@bp.route("/profil/edit", methods=["GET", "POST"])
@login_required
def edit():
    # Isi awal form: data profil yang sudah ada, atau kosong.
    # getattr(objek, nama, default): ambil atribut jika ada
    isi_form = {kolom: getattr(g.user, kolom, "") for kolom in KOLOM_PROFIL}

    if request.method == "POST":
        isi_form = {kolom: request.form.get(kolom, "").strip() for kolom in KOLOM_PROFIL}
        try:
            validasi.panjang_teks(isi_form["bio"], "Bio", maksimal=300)
            kon = ambil_db()
            query_pengguna.ubah_nama(kon, g.user.id, isi_form["nama"])
            query_pengguna.simpan_profil_atlet(
                kon, g.user.id, isi_form["olahraga"], isi_form["posisi"],
                isi_form["level"], isi_form["kota"], isi_form["bio"])
        except ValueError as e:
            flash(str(e), "error")
        else:
            flash("Profil berhasil disimpan.", "sukses")
            return redirect(url_for("profil.publik", username=g.user.username))

    return render_template(
        "profil/edit.html",
        isi_form=isi_form,
        profil_baru=not g.user.punya_profil(),
        # Dictionary {olahraga: [posisi...]} untuk dropdown posisi yang
        # berubah otomatis mengikuti olahraga yang dipilih
        posisi_per_olahraga={nama: info["posisi"] for nama, info in konstanta.OLAHRAGA.items()},
        daftar_level=konstanta.LEVEL,
        daftar_kota=konstanta.KOTA,
    )


@bp.route("/atlet/<username>")
def publik(username):
    kon = ambil_db()
    atlet = query_pengguna.ambil_pengguna_by_username(kon, username)
    if atlet is None:
        abort(404)

    # True jika yang membuka halaman adalah pemilik profil ini
    milik_sendiri = g.user is not None and g.user.id == atlet.id

    # Pertemanan: hanya untuk user yang sudah login (keputusan tim)
    teman = {"daftar": [], "status": None, "bersama": []}
    if g.user is not None:
        relasi = query_teman.semua_relasi(kon)
        teman["daftar"] = query_teman.daftar_teman(kon, atlet.id)
        teman["status"] = pertemanan.status_hubungan(g.user.id, atlet.id, relasi)
        id_bersama = pertemanan.teman_bersama(g.user.id, atlet.id, relasi)
        # Teman bersama ditandai supaya bisa ditampilkan berbeda
        teman["bersama"] = [p for p in teman["daftar"] if p.id in id_bersama]

    return render_template(
        "profil/publik.html",
        atlet=atlet,
        milik_sendiri=milik_sendiri,
        teman=teman,
        daftar_tim=query_tim.tim_milik_atlet(kon, atlet.id) if atlet.punya_profil() else [],
        # Lomba kiriman (termasuk yang menunggu persetujuan) hanya
        # ditampilkan ke pemiliknya sendiri
        lomba_kiriman=query_turnamen.turnamen_penyelenggara(kon, atlet.id) if milik_sendiri else [],
        tahun_sekarang=date.today().year,      # batas atas input tahun prestasi
    )


@bp.route("/profil/prestasi", methods=["POST"])
@login_required
def tambah_prestasi():
    if not g.user.punya_profil():
        flash("Lengkapi profil dulu sebelum menambah prestasi.", "info")
        return redirect(url_for("profil.edit"))
    try:
        query_pengguna.tambah_prestasi(
            ambil_db(), g.user.id,
            request.form.get("judul", ""),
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
