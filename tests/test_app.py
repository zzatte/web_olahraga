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
# Cari tim, halaman tim, lowongan, rekomendasi
# ---------------------------------------------------------------

def _id_tim(nama):
    kon = koneksi.buka_koneksi(LOKASI_DB)
    tim_id = kon.execute("SELECT id FROM tim WHERE nama = ?", (nama,)).fetchone()[0]
    kon.close()
    return tim_id


def test_cari_tim_dengan_filter():
    klien = klien_baru()
    halaman = teks(klien.get("/tim?olahraga=Futsal&kota=Depok"))
    assert "Garuda FC" in halaman and "Phoenix Esports" not in halaman
    halaman = teks(klien.get("/tim?kategori=E-Sport"))
    assert "Phoenix Esports" in halaman and "Garuda FC" not in halaman
    # Hanya tim yang sedang mencari Kiper
    halaman = teks(klien.get("/tim?olahraga=Futsal&posisi=Kiper"))
    assert "Garuda FC" in halaman
    # Nilai filter asal-asalan tidak membuat error
    assert klien.get("/tim?level=Dewa&posisi=Jungler").status_code == 200


def test_halaman_tim_publik():
    klien = klien_baru()
    halaman = teks(klien.get(f"/tim/{_id_tim('Garuda FC')}"))
    for isi in ("Raka Pratama", "Rabu", "win rate", "Butuh 1 Kiper", "Terpercaya"):
        assert isi in halaman, isi
    assert "Pasang lowongan" not in halaman              # bukan kapten
    assert klien.get("/tim/9999").status_code == 404


def test_buat_tim_butuh_profil():
    klien = klien_baru()
    klien.post("/daftar", data={"nama": "Tanpa Profil", "username": "tanpa_profil",
                                "email": "tp@x.id", "password": "rahasia123",
                                "konfirmasi": "rahasia123"})
    respons = klien.get("/tim/buat")
    assert respons.headers["Location"].endswith("/profil/edit")


def test_kapten_kelola_tim():
    klien = klien_baru()
    masuk(klien, "yoga")                          # kapten Vortex (Valorant)
    respons = klien.post("/tim/buat", data={"nama": "Vortex Akademi", "kota": "Depok",
                                            "level": "Pemula", "deskripsi": "", "maks_anggota": "5"})
    tim_id = int(respons.headers["Location"].rsplit("/", 1)[1])
    halaman = teks(klien.get(f"/tim/{tim_id}"))
    assert "Vortex Akademi" in halaman and "Pasang lowongan" in halaman

    # Anggota: atlet beda olahraga ditolak, jadwal & pertandingan tercatat
    respons = klien.post(f"/tim/{tim_id}/anggota", data={"username": "budi"}, follow_redirects=True)
    assert "bermain Futsal" in teks(respons)
    klien.post(f"/tim/{tim_id}/jadwal", data={"hari": "Jumat", "jam_mulai": "20:00",
                                             "jam_selesai": "22:00", "lokasi": "Discord"})
    klien.post(f"/tim/{tim_id}/pertandingan", data={"lawan": "Tim Uji", "tanggal": "2026-01-05",
                                                   "skor_tim": "13", "skor_lawan": "7"})
    respons = klien.post(f"/tim/{tim_id}/pertandingan", data={"lawan": "Masa Depan", "tanggal": "2099-01-01",
                                                             "skor_tim": "1", "skor_lawan": "0"},
                         follow_redirects=True)
    assert "masa depan" in teks(respons)
    klien.post(f"/tim/{tim_id}/lowongan", data={"posisi": "Sentinel", "level_min": "Pemula",
                                               "jumlah": "1", "deskripsi": "Pemula boleh"})
    halaman = teks(klien.get(f"/tim/{tim_id}"))
    for isi in ("Jumat", "Tim Uji", "Menang", "Butuh 1 Sentinel"):
        assert isi in halaman, isi


def test_bukan_kapten_ditolak():
    klien = klien_baru()
    masuk(klien, "budi")
    tim_id = _id_tim("Garuda FC")
    assert klien.post(f"/tim/{tim_id}/jadwal", data={"hari": "Senin"}).status_code == 403
    assert klien.post(f"/tim/{tim_id}/anggota", data={"username": "budi"}).status_code == 403


def test_lowongan_dan_rekomendasi():
    klien = klien_baru()
    halaman = teks(klien.get("/lowongan?kategori=E-Sport"))
    assert "Roamer" in halaman and "Kiper" not in halaman
    assert "Cocok" not in halaman                         # belum login

    masuk(klien, "budi")                                  # Kiper Futsal Depok
    assert "Cocok 100%" in teks(klien.get("/lowongan?olahraga=Futsal"))
    halaman = teks(klien.get("/rekomendasi"))
    assert "Butuh 1 Kiper" in halaman and "Satu kota (Depok)" in halaman


def test_rekomendasi_tanpa_profil():
    klien = klien_baru()
    masuk(klien, "admin")                                 # admin tidak punya profil atlet
    assert "Belum ada rekomendasi" in teks(klien.get("/rekomendasi"))
    assert klien_baru().get("/rekomendasi").status_code == 302   # wajib login


# ---------------------------------------------------------------
# Lomba
# ---------------------------------------------------------------

def test_daftar_dan_detail_lomba():
    klien = klien_baru()
    halaman = teks(klien.get("/lomba"))
    assert "Depok Futsal Cup" in halaman
    assert "Bogor Volleyball Open" not in halaman          # sudah selesai
    assert "Bogor Volleyball Open" in teks(klien.get("/lomba?tampilkan=selesai"))
    assert "Valorant" in teks(klien.get("/lomba?kategori=E-Sport"))

    kon = koneksi.buka_koneksi(LOKASI_DB)
    id_cup = kon.execute("SELECT id FROM turnamen WHERE nama = 'Depok Futsal Cup'").fetchone()[0]
    id_selesai = kon.execute("SELECT id FROM turnamen WHERE nama = 'Bogor Volleyball Open'").fetchone()[0]
    kon.close()
    assert "Daftar sekarang" in teks(klien.get(f"/lomba/{id_cup}"))
    assert "Pendaftaran tidak tersedia" in teks(klien.get(f"/lomba/{id_selesai}"))


def test_tambah_lomba_oleh_atlet_dan_penyelenggara():
    data = {"nama": "Cup Uji", "olahraga": "Futsal", "buka_daftar": date.today().isoformat(),
            "tutup_daftar": "2099-01-10", "tanggal_mulai": "2099-01-20",
            "tanggal_selesai": "2099-01-21", "lokasi": "GOR Uji", "biaya": "150.000",
            "total_hadiah": "", "link_daftar": "https://forms.gle/uji", "deskripsi": ""}

    atlet = klien_baru()
    masuk(atlet, "budi")
    respons = atlet.post("/lomba/tambah", data=data, follow_redirects=True)
    assert "menunggu persetujuan admin" in teks(respons)
    assert "Cup Uji" not in teks(klien_baru().get("/lomba"))      # belum tampil

    eo = klien_baru()
    masuk(eo, "eo_garuda")
    respons = eo.post("/lomba/tambah", data=dict(data, nama="Cup Resmi"), follow_redirects=True)
    assert "sudah tampil" in teks(respons) and "Rp150.000" in teks(respons)
    assert "Cup Resmi" in teks(klien_baru().get("/lomba"))


def test_tambah_lomba_ditolak_jika_salah():
    klien = klien_baru()
    masuk(klien, "eo_garuda")
    respons = klien.post("/lomba/tambah", data={
        "nama": "Salah", "olahraga": "Futsal", "buka_daftar": "2099-01-10",
        "tutup_daftar": "2099-01-01", "tanggal_mulai": "2099-01-20", "tanggal_selesai": "2099-01-21",
        "lokasi": "X", "biaya": "0", "total_hadiah": "0", "link_daftar": "javascript:alert(1)"})
    assert respons.status_code == 200
    assert "http" in teks(respons)                          # pesan link tidak valid


# ---------------------------------------------------------------
# Pertemanan
# ---------------------------------------------------------------

def test_daftar_teman_hanya_untuk_yang_login():
    tamu = klien_baru()
    halaman = teks(tamu.get("/atlet/raka"))
    assert "untuk melihat teman" in halaman and "Dimas Aditya" not in halaman
    assert tamu.get("/teman").status_code == 302

    klien = klien_baru()
    masuk(klien, "budi")
    halaman = teks(klien.get("/atlet/raka"))
    assert "Dimas Aditya" in halaman and "1 teman bersama" in halaman
    assert "+ Tambah teman" in halaman


def test_alur_tambah_dan_terima_teman():
    pengirim = klien_baru()
    masuk(pengirim, "ayu")
    respons = pengirim.post("/teman/putra/tambah", data={"kembali": "/atlet/putra"})
    assert respons.headers["Location"].endswith("/atlet/putra")
    assert "Menunggu" in teks(pengirim.get("/atlet/putra"))

    penerima = klien_baru()
    masuk(penerima, "putra")
    assert 'rounded-full px-1.5">1<' in teks(penerima.get("/"))     # badge navbar
    assert "Ayu Lestari" in teks(penerima.get("/teman"))
    penerima.post("/teman/ayu/terima")
    assert "✓ Teman" in teks(penerima.get("/atlet/ayu"))
    assert "✓ Teman" in teks(pengirim.get("/atlet/putra"))           # dua arah

    penerima.post("/teman/ayu/hapus")
    assert "+ Tambah teman" in teks(pengirim.get("/atlet/putra"))


def test_aksi_teman_tidak_valid():
    klien = klien_baru()
    masuk(klien, "budi")
    respons = klien.post("/teman/budi/tambah", follow_redirects=True)
    assert "diri sendiri" in teks(respons)
    assert klien.post("/teman/tidak_ada/tambah").status_code == 404
    assert klien.post("/teman/raka/curang").status_code == 404
    # Kembali ke alamat luar ditolak
    respons = klien.post("/teman/ayu/tambah", data={"kembali": "https://situs-jahat.com"})
    assert "situs-jahat" not in respons.headers["Location"]


def test_halaman_teman_dan_saran():
    klien = klien_baru()
    masuk(klien, "budi")
    halaman = teks(klien.get("/teman"))
    assert "Orang yang mungkin kamu kenal" in halaman
    assert "Raka Pratama" in halaman and "teman bersama" in halaman


<<<<<<< HEAD
=======
def test_cari_atlet():
    klien = klien_baru()
    halaman = teks(klien.get("/atlet?olahraga=Futsal&kota=Depok"))
    assert "Cari atlet" in halaman
    assert "Raka Pratama" in halaman
    assert "Nadia" not in halaman


def test_admin_dashboard_hanya_untuk_admin():
    klien = klien_baru()
    masuk(klien, "budi")
    assert klien.get("/admin/").status_code == 403

    adm = klien_baru()
    masuk(adm, "admin")
    halaman = teks(adm.get("/admin/"))
    assert "Dashboard Admin" in halaman
    assert "Pengguna per Role" in halaman
    assert "Atlet terverifikasi" in halaman


def test_upload_bukti_dan_verifikasi_admin():
    import io
    klien = klien_baru()
    masuk(klien, "putra")
    klien.post("/profil/prestasi", data={"judul": "Juara 1 Kota", "tahun": "2025"})
    halaman_profil = teks(klien.get("/atlet/putra"))
    pid = re.search(r"/prestasi/(\d+)/bukti", halaman_profil).group(1)

    # Upload bukti PNG valid
    respons = klien.post(
        f"/prestasi/{pid}/bukti",
        data={"bukti": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 64), "sertifikat.png")},
        content_type="multipart/form-data",
    )
    assert respons.status_code == 302
    assert klien.get(f"/bukti/{pid}").status_code == 200

    # Orang lain tidak boleh melihat bukti
    orang_lain = klien_baru()
    masuk(orang_lain, "budi")
    assert orang_lain.get(f"/bukti/{pid}").status_code == 403

    # Admin melihat bukti & menyetujui
    adm = klien_baru()
    masuk(adm, "admin")
    assert adm.get(f"/bukti/{pid}").status_code == 200
    adm.post(f"/admin/prestasi/{pid}", data={"aksi": "terverifikasi"})
    assert "Terverifikasi" in teks(klien.get("/atlet/putra"))


def test_kirim_review_tim_dan_tolak_kapten():
    klien = klien_baru()
    masuk(klien, "putra")
    respons = klien.post("/review/tim/1", data={
        "bintang": "5", "komentar": "Tim solid!", "kembali": "/tim/1",
    })
    assert respons.status_code == 302
    assert "Ulasan berhasil dikirim" in teks(klien.get("/tim/1"))

    # Kapten (raka = kapten tim 1) ditolak menilai timnya sendiri
    kapten = klien_baru()
    masuk(kapten, "raka")
    kapten.post("/review/tim/1", data={"bintang": "5", "kembali": "/tim/1"})
    assert "Kapten tidak bisa menilai timnya sendiri" in teks(kapten.get("/tim/1"))


>>>>>>> 3b67df46d67ec573e54bccf787ddbd1489b299c6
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
