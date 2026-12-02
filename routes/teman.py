"""
routes/teman.py — Pertemanan dua arah (mirip "Connect" di LinkedIn).

Halaman:
    /teman                          daftar teman, permintaan masuk & terkirim,
                                    saran "Orang yang mungkin kamu kenal"
Aksi (POST, wajib login):
    /teman/<username>/tambah        kirim permintaan (atau langsung terima
                                    jika orang itu sudah lebih dulu meminta)
    /teman/<username>/terima
    /teman/<username>/tolak
    /teman/<username>/batal         batalkan permintaan yang sudah dikirim
    /teman/<username>/hapus         hapus dari daftar teman

Keputusan tim: daftar teman hanya bisa dilihat oleh user yang sudah login.

Konsep DDP 1:
- Dictionary berisi fungsi: AKSI = {"terima": (fungsi, pesan), ...}
  sehingga 4 aksi cukup ditangani SATU route
- Tuple unpacking: fungsi, pesan = AKSI[aksi]
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from database import query_pengguna, query_teman
from routes.bantuan import alamat_aman, ambil_db, login_required

bp = Blueprint("teman", __name__)

# Aksi sederhana: nama di URL -> (fungsi database, pesan sukses)
# {nama} di pesan nanti diganti nama orangnya dengan .format()
AKSI = {
    "terima": (query_teman.terima, "Kamu sekarang berteman dengan {nama}."),
    "tolak": (query_teman.tolak, "Permintaan dari {nama} ditolak."),
    "batal": (query_teman.batalkan, "Permintaan ke {nama} dibatalkan."),
    "hapus": (query_teman.hapus_teman, "{nama} dihapus dari daftar teman."),
}


def _kembali():
    """Kembali ke halaman asal (input tersembunyi "kembali"), atau /teman."""
    tujuan = request.form.get("kembali", "")
    return redirect(tujuan if alamat_aman(tujuan) else url_for("teman.daftar"))


def _cari_orang(username):
    orang = query_pengguna.ambil_pengguna_by_username(ambil_db(), username)
    if orang is None:
        abort(404)
    return orang


@bp.route("/teman")
@login_required
def daftar():
    kon = ambil_db()
    return render_template(
        "teman/daftar.html",
        daftar_teman=query_teman.daftar_teman(kon, g.user.id),
        permintaan_masuk=query_teman.permintaan_masuk(kon, g.user.id),
        permintaan_terkirim=query_teman.permintaan_terkirim(kon, g.user.id),
        saran=query_teman.saran_untuk(kon, g.user),
    )


@bp.route("/teman/<username>/tambah", methods=["POST"])
@login_required
def tambah(username):
    orang = _cari_orang(username)
    try:
        aksi = query_teman.tambah_teman(ambil_db(), g.user.id, orang.id)
    except ValueError as e:
        flash(str(e), "error")
    else:
        if aksi == "terima":
            flash(f"{orang.nama} sudah lebih dulu mengirim permintaan. Kalian sekarang berteman!", "sukses")
        else:
            flash(f"Permintaan pertemanan dikirim ke {orang.nama}.", "sukses")
    return _kembali()


@bp.route("/teman/<username>/<aksi>", methods=["POST"])
@login_required
def ubah(username, aksi):
    if aksi not in AKSI:
        abort(404)
    orang = _cari_orang(username)
    fungsi, pesan = AKSI[aksi]           # tuple unpacking
    try:
        fungsi(ambil_db(), g.user.id, orang.id)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash(pesan.format(nama=orang.nama), "sukses" if aksi == "terima" else "info")
    return _kembali()
