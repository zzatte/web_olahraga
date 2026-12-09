"""
routes/admin.py — Dashboard admin, verifikasi prestasi, persetujuan lomba,
dan pengelolaan role pengguna.

Semua halaman di sini dilindungi decorator @role_required("admin") sehingga
pengguna biasa otomatis ditolak dengan HTTP 403.

Konsep DDP 1:
- Decorator berparameter @role_required("admin")
- Pemisahan logika: statistik & aturan status di core/, route hanya memanggil
- try/except ValueError untuk menangkap pelanggaran aturan (mis. tolak tanpa alasan)
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from core import konstanta, statistik, verifikasi
from database import query_pengguna, query_teman, query_turnamen
from routes.bantuan import ambil_db, role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@role_required("admin")
def dashboard():
    kon = ambil_db()
    semua_pengguna = query_pengguna.semua_pengguna(kon)
    semua_atlet = query_pengguna.semua_atlet(kon)
    semua_lomba = query_turnamen.semua_turnamen(kon)
    semua_relasi = query_teman.semua_relasi(kon)

    jumlah_terverifikasi = sum(1 for a in semua_atlet if a.terverifikasi)

    ringkasan = {
        "total_pengguna": len(semua_pengguna),
        "total_atlet": len(semua_atlet),
        "persen_terverifikasi": statistik.persentase(jumlah_terverifikasi, len(semua_atlet)),
        "per_role": statistik.hitung_per_role(semua_pengguna),
        "per_olahraga": statistik.hitung_per_olahraga(semua_atlet),
        "status_lomba": statistik.hitung_status_lomba(semua_lomba),
        "pertemanan": statistik.hitung_pertemanan(semua_relasi),
    }

    return render_template(
        "admin/dashboard.html",
        ringkasan=ringkasan,
        antrean_prestasi=query_pengguna.prestasi_menunggu(kon),
        antrean_lomba=query_turnamen.turnamen_menunggu(kon),
        daftar_pengguna=semua_pengguna,
        daftar_role=konstanta.ROLE,
    )


@bp.route("/prestasi/<int:prestasi_id>", methods=["POST"])
@role_required("admin")
def putuskan_prestasi(prestasi_id):
    kon = ambil_db()
    prestasi = query_pengguna.ambil_prestasi(kon, prestasi_id)
    if prestasi is None:
        abort(404)

    status_baru = request.form.get("aksi", "").strip()
    catatan = request.form.get("catatan", "").strip()
    try:
        verifikasi.ubah_status(prestasi, status_baru, g.user, catatan)
        query_pengguna.simpan_prestasi(kon, prestasi)
    except ValueError as e:
        flash(str(e), "error")
    else:
        label = "disetujui" if status_baru == "terverifikasi" else "ditolak"
        flash(f"Prestasi '{prestasi.judul}' telah {label}.", "sukses")
    return redirect(url_for("admin.dashboard"))


@bp.route("/lomba/<int:turnamen_id>", methods=["POST"])
@role_required("admin")
def putuskan_lomba(turnamen_id):
    kon = ambil_db()
    setuju = request.form.get("aksi") == "setujui"
    catatan = request.form.get("catatan", "").strip()
    try:
        query_turnamen.putuskan_turnamen(kon, turnamen_id, g.user, setuju, catatan)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Keputusan lomba berhasil disimpan.", "sukses")
    return redirect(url_for("admin.dashboard"))


@bp.route("/pengguna/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def ubah_role(user_id):
    if user_id == g.user.id:
        flash("Tidak bisa mengubah role akun sendiri.", "error")
        return redirect(url_for("admin.dashboard"))

    role_baru = request.form.get("role", "").strip()
    try:
        query_pengguna.ubah_role(ambil_db(), user_id, role_baru)
    except ValueError as e:
        flash(str(e), "error")
    else:
        flash("Role pengguna berhasil diperbarui.", "sukses")
    return redirect(url_for("admin.dashboard"))
