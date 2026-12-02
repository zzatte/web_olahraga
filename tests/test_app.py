"""
tests/test_app.py — Mengecek halaman web (Flask) seperti user sungguhan.

Memakai "test client" bawaan Flask: seolah-olah membuka halaman di
browser, tapi tanpa menjalankan server. Database memakai file
sementara, jadi data/sportlink.db yang asli tidak tersentuh.

Jalankan dari folder proyek:
    python -m tests.test_app
"""

import os
import re
import tempfile
from datetime import date

import app as aplikasi
from core import google_oauth
from database import koneksi, query_pengguna
from database.seed import PASSWORD_DEMO, isi_data
from tests.test_core import jalankan_semua

# ---------------------------------------------------------------
# Persiapan: database sementara berisi data contoh
# ---------------------------------------------------------------
FOLDER_SEMENTARA = tempfile.mkdtemp()
LOKASI_DB = os.path.join(FOLDER_SEMENTARA, "tes.db")
aplikasi.app.config.update(DATABASE=LOKASI_DB, TESTING=True, CEK_CSRF=False)

_kon = koneksi.buka_koneksi(LOKASI_DB)
koneksi.inisialisasi(_kon)
isi_data(_kon)
_kon.close()


def klien_baru():
    """Browser baru (cookie kosong) untuk setiap tes."""
    return aplikasi.app.test_client()


def teks(respons):
    return respons.get_data(as_text=True)


def masuk(klien, username, password=PASSWORD_DEMO, ingat=False):
    data = {"username": username, "password": password}
    if ingat:
        data["ingat"] = "1"
    return klien.post("/masuk", data=data)


# ---------------------------------------------------------------
# Halaman dasar
# ---------------------------------------------------------------

def test_beranda_dan_404():
    klien = klien_baru()
    respons = klien.get("/")
    assert respons.status_code == 200
    assert aplikasi.config.NAMA_APLIKASI in teks(respons)
    assert "Masuk" in teks(respons)                       # belum login
    assert "3x3 Streetball" not in teks(respons)          # lomba menunggu tidak tampil
    assert klien.get("/halaman-yang-tidak-ada").status_code == 404


def test_filter_terdaftar():
    with aplikasi.app.app_context():
        hasil = aplikasi.app.jinja_env.from_string(
            "{{ 1500000 | rupiah }}|{{ tgl | tanggal }}|{{ 4.3 | bintang }}"
        ).render(tgl=date(2026, 12, 20))
    assert hasil == "Rp1.500.000|20 Des 2026|★★★★☆"


# ---------------------------------------------------------------
# Daftar, masuk, keluar
# ---------------------------------------------------------------

def test_daftar_lalu_lengkapi_profil():
    klien = klien_baru()
    respons = klien.post("/daftar", data={
        "nama": "Atlet Baru", "username": "atlet_baru", "email": "baru@x.id",
        "password": "rahasia123", "konfirmasi": "rahasia123"})
    assert respons.status_code == 302
    assert respons.headers["Location"].endswith("/profil/edit")

    # Sudah login -> navbar menampilkan username & pengingat profil
    halaman = teks(klien.get("/"))
    assert "@atlet_baru" in halaman and "Lengkapi profil" in halaman

    # Semua pendaftar otomatis atlet
    kon = koneksi.buka_koneksi(LOKASI_DB)
    assert query_pengguna.ambil_pengguna_by_username(kon, "atlet_baru").role == "atlet"
    kon.close()

    # Isi profil
    respons = klien.post("/profil/edit", data={
        "nama": "Atlet Baru", "olahraga": "Valorant", "posisi": "Duelist",
        "level": "Mahir", "kota": "Depok", "bio": "Main tiap malam."})
    assert respons.headers["Location"].endswith("/atlet/atlet_baru")
    assert "Duelist · Valorant" in teks(klien.get("/atlet/atlet_baru"))


def test_daftar_gagal_tampilkan_pesan():
    klien = klien_baru()
    respons = klien.post("/daftar", data={
        "nama": "X", "username": "budi", "email": "lain@x.id",
        "password": "rahasia123", "konfirmasi": "rahasia123"})
    assert respons.status_code == 200
    assert "sudah terdaftar" in teks(respons)


def test_posisi_harus_sesuai_olahraga():
    klien = klien_baru()
    masuk(klien, "budi")
    respons = klien.post("/profil/edit", data={
        "nama": "Budi", "olahraga": "Futsal", "posisi": "Jungler",
        "level": "Menengah", "kota": "Depok", "bio": ""})
    assert respons.status_code == 200 and "tidak ada di Futsal" in teks(respons)


def test_masuk_salah_dan_benar():
    klien = klien_baru()
    assert "salah" in teks(masuk(klien, "budi", "passwordsalah1"))

    respons = masuk(klien, "budi")
    assert respons.status_code == 302
    assert "@budi" in teks(klien.get("/"))


def test_ingat_saya():
    """Tanpa centang: cookie sesi (hilang saat browser ditutup).
    Dengan centang: cookie punya tanggal kedaluwarsa (Expires)."""
    def cookie_login(ingat):
        respons = masuk(klien_baru(), "budi", ingat=ingat)
        return respons.headers.get("Set-Cookie", "")

    assert "Expires" not in cookie_login(False)
    assert "Expires" in cookie_login(True)


def test_keluar():
    klien = klien_baru()
    masuk(klien, "budi")
    klien.post("/keluar")
    assert "@budi" not in teks(klien.get("/"))


def test_halaman_terkunci():
    respons = klien_baru().get("/profil/edit")
    assert respons.status_code == 302
    assert "/masuk?next=/profil/edit" in respons.headers["Location"]


def test_kembali_ke_halaman_tujuan_setelah_masuk():
    klien = klien_baru()
    respons = klien.post("/masuk?next=/profil/edit",
                         data={"username": "raka", "password": PASSWORD_DEMO})
    assert respons.headers["Location"].endswith("/profil/edit")
    # Alamat luar ditolak (mencegah open redirect)
    klien = klien_baru()
    respons = klien.post("/masuk?next=//situs-jahat.com",
                         data={"username": "raka", "password": PASSWORD_DEMO})
    assert "situs-jahat" not in respons.headers["Location"]


# ---------------------------------------------------------------
# Profil publik & prestasi
# ---------------------------------------------------------------

def test_profil_publik():
    klien = klien_baru()
    halaman = teks(klien.get("/atlet/raka"))
    assert "Raka Pratama" in halaman and "Terverifikasi" in halaman
    assert "Garuda FC" in halaman
    assert "Edit profil" not in halaman                  # bukan pemilik
    assert klien.get("/atlet/tidak_ada").status_code == 404


def test_tambah_dan_hapus_prestasi():
    klien = klien_baru()
    masuk(klien, "budi")
    klien.post("/profil/prestasi", data={"judul": "Juara 3 Futsal RT", "tahun": "2025"})
    assert "Juara 3 Futsal RT" in teks(klien.get("/atlet/budi"))

    kon = koneksi.buka_koneksi(LOKASI_DB)
    sql = "SELECT id FROM prestasi WHERE judul = 'Juara 3 Futsal RT'"
    prestasi_id = kon.execute(sql).fetchone()[0]
    klien.post(f"/profil/prestasi/{prestasi_id}/hapus")
    assert kon.execute(sql).fetchone() is None
    kon.close()

    # Prestasi terverifikasi milik orang lain tidak bisa dihapus
    respons = klien.post("/profil/prestasi/1/hapus", follow_redirects=True)
    assert "tidak ditemukan" in teks(respons)


def test_lomba_kiriman_terlihat_pemiliknya():
    klien = klien_baru()
    masuk(klien, "kevin")
    assert "Menunggu persetujuan admin" in teks(klien.get("/atlet/kevin"))
    assert "Menunggu persetujuan" not in teks(klien_baru().get("/atlet/kevin"))


# ---------------------------------------------------------------
# Login Google (tanpa internet: fungsi ke Google diganti tiruan)
# ---------------------------------------------------------------

def _tiru_google(profil):
    google_oauth.tukar_kode = lambda *args: "token-palsu"
    google_oauth.ambil_profil = lambda token: profil
    aplikasi.app.config.update(GOOGLE_CLIENT_ID="id", GOOGLE_CLIENT_SECRET="rahasia")


def _proses_google(klien, ingat=False):
    respons = klien.get("/masuk/google" + ("?ingat=1" if ingat else ""))
    assert respons.headers["Location"].startswith("https://accounts.google.com/")
    state = re.search(r"state=([^&]+)", respons.headers["Location"]).group(1)
    return klien.get(f"/masuk/google/kembali?code=abc&state={state}")


def test_google_akun_baru_pilih_username():
    _tiru_google({"google_id": "g-999", "email": "siti.rahma@gmail.com", "nama": "Siti Rahma"})
    klien = klien_baru()
    respons = _proses_google(klien)
    assert respons.headers["Location"].endswith("/daftar/google")

    halaman = teks(klien.get("/daftar/google"))
    assert 'value="sitirahma"' in halaman                  # usulan username

    respons = klien.post("/daftar/google", data={"nama": "Siti Rahma", "username": "siti_r"})
    assert respons.headers["Location"].endswith("/profil/edit")
    assert "@siti_r" in teks(klien.get("/"))

    # Login Google kedua kali langsung masuk
    klien2 = klien_baru()
    assert _proses_google(klien2).headers["Location"].endswith("/profil/edit")
    assert "@siti_r" in teks(klien2.get("/"))


def test_google_tautkan_akun_lama():
    _tiru_google({"google_id": "g-budi", "email": "budi@contoh.id", "nama": "Budi"})
    klien = klien_baru()
    _proses_google(klien)
    assert "@budi" in teks(klien.get("/"))


def test_google_state_salah_ditolak():
    _tiru_google({"google_id": "g-x", "email": "x@gmail.com", "nama": "X"})
    klien = klien_baru()
    klien.get("/masuk/google")
    respons = klien.get("/masuk/google/kembali?code=abc&state=palsu")
    assert respons.headers["Location"].endswith("/masuk")


# ---------------------------------------------------------------
# Keamanan form
# ---------------------------------------------------------------

def test_csrf_menolak_form_tanpa_token():
    aplikasi.app.config["CEK_CSRF"] = True
    try:
        klien = klien_baru()
        assert masuk(klien, "budi").status_code == 400

        # Dengan token dari halaman form -> berhasil
        halaman = teks(klien.get("/masuk"))
        token = re.search(r'name="csrf_token" value="([^"]+)"', halaman).group(1)
        respons = klien.post("/masuk", data={"username": "budi", "password": PASSWORD_DEMO,
                                             "csrf_token": token})
        assert respons.status_code == 302
    finally:
        aplikasi.app.config["CEK_CSRF"] = False


if __name__ == "__main__":
    print("Menjalankan tes halaman web ...\n")
    raise SystemExit(1 if jalankan_semua(globals()) else 0)
