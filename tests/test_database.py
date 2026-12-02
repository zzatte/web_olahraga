"""
tests/test_database.py — Pengujian lapisan database.

Memakai database sementara di memori (":memory:"), jadi file
data/sportlink.db yang asli tidak tersentuh.

Jalankan dari folder proyek:
    python -m tests.test_database
"""

from core import rekomendasi, turnamen
from database import koneksi, query_pengguna, query_review, query_tim, query_turnamen
from database.seed import PASSWORD_DEMO, isi_data
from tests.test_core import jalankan_semua


def db_contoh():
    """Database baru di memori yang sudah berisi data contoh."""
    kon = koneksi.buka_koneksi(":memory:")
    koneksi.inisialisasi(kon)
    id_user = isi_data(kon)
    return kon, id_user


def test_registrasi_dan_login():
    kon, _ = db_contoh()
    uid = query_pengguna.daftar_akun(kon, "baru_01", "baru@x.id", "Baru",
                                     "abc12345", "abc12345")
    assert query_pengguna.login(kon, "baru_01", "abc12345").id == uid
    assert query_pengguna.login(kon, "baru_01", "salah999") is None
    try:
        query_pengguna.daftar_akun(kon, "baru_01", "lain@x.id", "X", "abc12345", "abc12345")
        assert False, "seharusnya username kembar ditolak"
    except ValueError:
        pass


def test_profil_dan_badge():
    kon, id_user = db_contoh()
    raka = query_pengguna.ambil_pengguna(kon, id_user["raka"])
    assert raka.olahraga == "Futsal" and raka.terverifikasi
    budi = query_pengguna.login(kon, "budi", PASSWORD_DEMO)
    assert not budi.terverifikasi
    admin = query_pengguna.ambil_pengguna(kon, id_user["admin"])
    assert admin.is_admin() and not hasattr(admin, "olahraga")
    assert len(query_pengguna.prestasi_menunggu(kon)) == 1


def test_halaman_tim():
    kon, id_user = db_contoh()
    garuda = [t for t in query_tim.semua_tim(kon) if t.nama == "Garuda FC"][0]
    assert len(garuda.anggota) == 2
    assert len(garuda.jadwal) == 2
    assert garuda.statistik()["main"] == 4

    # Atlet basket tidak boleh masuk tim futsal
    try:
        query_tim.tambah_anggota(kon, garuda.id, id_user["kevin"])
        assert False
    except ValueError:
        pass


def test_rekomendasi_dari_database():
    kon, id_user = db_contoh()
    budi = query_pengguna.ambil_pengguna(kon, id_user["budi"])
    hasil = rekomendasi.rekomendasi_tim(budi, query_tim.semua_lowongan(kon))
    assert hasil[0][0].tim.nama == "Garuda FC" and hasil[0][1] == 100


def test_turnamen_dan_review():
    kon, id_user = db_contoh()
    semua = query_turnamen.semua_turnamen(kon)
    assert len(semua) == 5
    status = {t.nama: turnamen.status_pendaftaran(t) for t in semua}
    assert status["Depok Futsal Cup"] == "Segera ditutup"
    assert status["Bogor Volleyball Open"] == "Selesai"

    # Atlet biasa tidak boleh menambah lomba
    try:
        query_turnamen.tambah_turnamen(kon, {"nama": "X"}, id_user["budi"])
        assert False
    except ValueError:
        pass

    ringkas = query_review.ringkasan_untuk(kon, "penyelenggara", id_user["eo_garuda"])
    assert ringkas["label"] == "Terpercaya"


if __name__ == "__main__":
    print("Menjalankan tes database/ ...\n")
    raise SystemExit(1 if jalankan_semua(globals()) else 0)
