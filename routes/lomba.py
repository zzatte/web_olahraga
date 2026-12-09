"""
routes/lomba.py — Info lomba/turnamen.

Halaman:
    /lomba            daftar lomba + filter (olahraga, kategori, status)
    /lomba/<id>       detail lomba + tombol Daftar + rating penyelenggara
    /lomba/tambah     form tambah lomba (wajib login)
    /lomba/<id>/edit  ubah lomba (pengirim atau admin)
    /lomba/<id>/hapus hapus lomba (pengirim atau admin, POST)

Aturan persetujuan (keputusan tim):
- Lomba dari penyelenggara/admin langsung tampil.
- Lomba dari atlet menunggu persetujuan admin. Selama menunggu, detailnya
  hanya bisa dilihat pengirim dan admin.

Konsep DDP 1:
- Dictionary dari form (request.form) dikirim langsung ke fungsi database
- Ekspresi kondisional & operator `in`
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from core import konstanta, pencarian, waktu
from core import turnamen as logika_turnamen
from database import query_pengguna, query_review, query_turnamen
from routes.bantuan import ambil_db, baca_filter, login_required

bp = Blueprint("lomba", __name__)

# Pilihan filter "tampilkan": nilai di URL -> teks di dropdown
PILIHAN_TAMPILKAN = {
    "": "Semua yang belum selesai",
    "daftar": "Pendaftaran dibuka",
    "selesai": "Sudah selesai",
}

KOLOM_FORM = ["nama", "olahraga", "buka_daftar", "tutup_daftar", "tanggal_mulai",
              "tanggal_selesai", "lokasi", "biaya", "total_hadiah", "link_daftar",
              "deskripsi"]


@bp.route("/lomba")
def daftar():
    filter_aktif = baca_filter("olahraga", "kategori")
    tampilkan = request.args.get("tampilkan", "")
    if tampilkan not in PILIHAN_TAMPILKAN:
        tampilkan = ""
    filter_aktif["tampilkan"] = tampilkan

    hasil = pencarian.filter_turnamen(
        query_turnamen.semua_turnamen(ambil_db()),
        olahraga=filter_aktif["olahraga"], kategori=filter_aktif["kategori"],
        tampilkan=tampilkan)

    return render_template("lomba/daftar.html", daftar_lomba=hasil,
                           filter_aktif=filter_aktif,
                           daftar_olahraga=list(konstanta.OLAHRAGA),
                           daftar_kategori=konstanta.KATEGORI,
                           pilihan_tampilkan=PILIHAN_TAMPILKAN)


@bp.route("/lomba/<int:lomba_id>")
def detail(lomba_id):
    kon = ambil_db()
    lomba = query_turnamen.ambil_turnamen(kon, lomba_id)
    if lomba is None:
        abort(404)

    # Lomba yang belum disetujui disembunyikan dari publik
    boleh_lihat = (lomba.status_persetujuan == "disetujui"
                   or (g.user and (g.user.id == lomba.penyelenggara_id or g.user.is_admin())))
    if not boleh_lihat:
        abort(404)

    return render_template(
        "lomba/detail.html",
        lomba=lomba,
        penyelenggara=query_pengguna.ambil_pengguna(kon, lomba.penyelenggara_id),
        rating=query_review.ringkasan_untuk(kon, "penyelenggara", lomba.penyelenggara_id),
        ulasan=query_review.review_dengan_penulis(kon, "penyelenggara", lomba.penyelenggara_id),
        boleh_kelola=query_turnamen.boleh_kelola(g.user, lomba),
        # Tombol "Daftar" aktif hanya jika lomba tayang, punya link, dan pendaftaran dibuka
        tombol_daftar_aktif=(lomba.status_persetujuan == "disetujui" and bool(lomba.link_daftar)
                             and logika_turnamen.bisa_daftar(lomba)),
    )


@bp.route("/lomba/tambah", methods=["GET", "POST"])
@login_required
def tambah():
    isi_form = {kolom: "" for kolom in KOLOM_FORM}
    isi_form["buka_daftar"] = waktu.hari_ini().isoformat()
    isi_form["online"] = False
    langsung_tayang = g.user.lomba_langsung_disetujui()

    if request.method == "POST":
        isi_form = _baca_form()

        try:
            lomba_id, status = query_turnamen.tambah_turnamen(ambil_db(), isi_form, g.user.id)
        except ValueError as e:
            flash(str(e), "error")
        else:
            if status == "disetujui":
                flash("Lomba berhasil ditambahkan dan sudah tampil.", "sukses")
            else:
                flash("Lomba terkirim dan menunggu persetujuan admin. "
                      "Statusnya bisa dilihat di halaman profilmu.", "info")
            return redirect(url_for("lomba.detail", lomba_id=lomba_id))

    return render_template("lomba/form.html", isi_form=isi_form, lomba=None,
                           daftar_olahraga=list(konstanta.OLAHRAGA),
                           langsung_tayang=langsung_tayang)


def _baca_form():
    isi_form = {kolom: request.form.get(kolom, "").strip() for kolom in KOLOM_FORM}
    isi_form["online"] = request.form.get("online") == "1"
    for kolom in ("biaya", "total_hadiah"):              # kosong -> 0, "150.000" -> 150000
        isi_form[kolom] = isi_form[kolom].replace(".", "") or "0"
    return isi_form


@bp.route("/lomba/<int:lomba_id>/edit", methods=["GET", "POST"])
@login_required
def edit(lomba_id):
    kon = ambil_db()
    lomba = query_turnamen.ambil_turnamen(kon, lomba_id)
    if lomba is None:
        abort(404)
    if not query_turnamen.boleh_kelola(g.user, lomba):
        abort(403)

    # Isi awal form dari data lomba (tanggal -> teks "YYYY-MM-DD")
    isi_form = {kolom: getattr(lomba, kolom) for kolom in KOLOM_FORM}
    for kolom in ("buka_daftar", "tutup_daftar", "tanggal_mulai", "tanggal_selesai"):
        isi_form[kolom] = isi_form[kolom].isoformat()
    isi_form["online"] = lomba.online
    if lomba.online:
        isi_form["lokasi"] = ""

    if request.method == "POST":
        isi_form = _baca_form()
        try:
            status = query_turnamen.ubah_turnamen(kon, lomba_id, isi_form, g.user.id)
        except ValueError as e:
            flash(str(e), "error")
        else:
            flash("Lomba disimpan." if status == "disetujui" else
                  "Lomba disimpan dan menunggu dicek ulang oleh admin.",
                  "sukses" if status == "disetujui" else "info")
            return redirect(url_for("lomba.detail", lomba_id=lomba_id))

    pengirim = query_pengguna.ambil_pengguna(kon, lomba.penyelenggara_id)
    return render_template("lomba/form.html", isi_form=isi_form, lomba=lomba,
                           daftar_olahraga=list(konstanta.OLAHRAGA),
                           langsung_tayang=pengirim.lomba_langsung_disetujui())


@bp.route("/lomba/<int:lomba_id>/hapus", methods=["POST"])
@login_required
def hapus(lomba_id):
    try:
        lomba = query_turnamen.hapus_turnamen(ambil_db(), lomba_id, g.user.id)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("lomba.detail", lomba_id=lomba_id))
    flash(f"Lomba {lomba.nama} dihapus.", "info")
    return redirect(url_for("lomba.daftar"))
