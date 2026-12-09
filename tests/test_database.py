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

    # Lomba kiriman atlet (dari seed) belum tampil di daftar publik
    assert "3x3 Streetball Jakbar" not in status
    menunggu = query_turnamen.turnamen_menunggu(kon)
    assert [t.nama for t in menunggu] == ["3x3 Streetball Jakbar"]

    # Atlet biasa tidak bisa menyetujui; admin bisa
    budi = query_pengguna.ambil_pengguna(kon, id_user["budi"])
    admin = query_pengguna.ambil_pengguna(kon, id_user["admin"])
    try:
        query_turnamen.putuskan_turnamen(kon, menunggu[0].id, budi, True)
        assert False
    except ValueError:
        pass
    query_turnamen.putuskan_turnamen(kon, menunggu[0].id, admin, True)
    assert len(query_turnamen.semua_turnamen(kon)) == 6

    ringkas = query_review.ringkasan_untuk(kon, "penyelenggara", id_user["eo_garuda"])
    assert ringkas["label"] == "Terpercaya"


def test_lomba_dari_atlet_menunggu():
    kon, id_user = db_contoh()
    data = {"nama": "Fun Match", "olahraga": "Futsal", "buka_daftar": "2026-01-01",
            "tutup_daftar": "2099-01-10", "tanggal_mulai": "2099-01-20",
            "tanggal_selesai": "2099-01-20", "lokasi": "GOR", "biaya": "0",
            "total_hadiah": "0"}
    _id, status = query_turnamen.tambah_turnamen(kon, data, id_user["budi"])
    assert status == "menunggu"
    _id, status = query_turnamen.tambah_turnamen(kon, data, id_user["eo_garuda"])
    assert status == "disetujui"


def test_akun_google_dan_role():
    kon, id_user = db_contoh()
    uid = query_pengguna.daftar_akun_google(kon, "gamer_01", "Gamer", "Gamer@Gmail.com", "g-123")
    pengguna = query_pengguna.ambil_pengguna_by_google(kon, "g-123")
    assert pengguna.id == uid and pengguna.role == "atlet"
    assert query_pengguna.login(kon, "gamer_01", "") is None      # tidak punya password
    assert query_pengguna.ambil_pengguna_by_email(kon, "gamer@gmail.com").id == uid

    query_pengguna.ubah_role(kon, id_user["budi"], "penyelenggara")
    assert query_pengguna.ambil_pengguna(kon, id_user["budi"]).lomba_langsung_disetujui()


def test_migrasi_database_lama():
    """Database versi lama (tanpa kolom baru) otomatis diperbarui."""
    kon = koneksi.buka_koneksi(":memory:")
    kon.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, email TEXT,"
                " nama TEXT, password_hash TEXT, role TEXT, dibuat TEXT)")
    kon.execute("INSERT INTO users VALUES (1, 'lama', 'l@x.id', 'Lama', 'x', 'atlet', '2026-01-01')")
    koneksi.inisialisasi(kon)
    assert "google_id" in koneksi.daftar_kolom(kon, "users")
    assert "status_persetujuan" in koneksi.daftar_kolom(kon, "turnamen")
    assert kon.execute("SELECT username FROM users").fetchone()[0] == "lama"   # data tetap


def test_alur_pertemanan():
    from database import query_teman
    kon, id_user = db_contoh()
    budi, ayu, kevin = id_user["budi"], id_user["ayu"], id_user["kevin"]

    assert query_teman.tambah_teman(kon, budi, ayu) == "kirim"
    assert query_teman.status_dengan(kon, budi, ayu) == "terkirim"
    assert query_teman.jumlah_permintaan_masuk(kon, ayu) == 1
    query_teman.terima(kon, ayu, budi)
    assert [p.username for p in query_teman.daftar_teman(kon, budi)] == ["ayu", "dimas"]

    # Saling meminta -> otomatis berteman
    query_teman.tambah_teman(kon, kevin, budi)
    assert query_teman.tambah_teman(kon, budi, kevin) == "terima"
    assert query_teman.status_dengan(kon, kevin, budi) == "teman"

    query_teman.hapus_teman(kon, budi, kevin)
    assert query_teman.status_dengan(kon, budi, kevin) == "tidak_ada"
    try:
        query_teman.terima(kon, budi, kevin)       # tidak ada permintaan
        assert False
    except ValueError:
        pass


def test_data_contoh_pertemanan():
    from database import query_teman
    kon, id_user = db_contoh()
    raka = id_user["raka"]
    assert [p.username for p in query_teman.permintaan_masuk(kon, raka)] == ["kevin"]
    budi = query_pengguna.ambil_pengguna(kon, id_user["budi"])
    saran = query_teman.saran_untuk(kon, budi)
    assert saran[0][0].username == "raka" and "1 teman bersama" in saran[0][2]


def test_migrasi_profil_lama_satu_olahraga():
    """Database versi sebelumnya (profil_atlet berisi olahraga) dipindahkan
    ke tabel baru, dan level umum e-sport diubah menjadi rank."""
    kon = koneksi.buka_koneksi(":memory:")
    kon.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, email TEXT, nama TEXT,
                            password_hash TEXT, role TEXT, dibuat TEXT);
        CREATE TABLE profil_atlet (user_id INTEGER PRIMARY KEY, olahraga TEXT, posisi TEXT,
                                   level TEXT, kota TEXT, bio TEXT);
        INSERT INTO users VALUES (1, 'lama', 'l@x.id', 'Lama', 'x', 'atlet', '2026-01-01');
        INSERT INTO profil_atlet VALUES (1, 'Mobile Legends', 'Roamer', 'Pro', 'Depok', '');
    """)
    koneksi.inisialisasi(kon)
    atlet = query_pengguna.ambil_pengguna(kon, 1)
    assert atlet.punya_profil() and atlet.kota == "Depok"
    assert atlet.profil_untuk("Mobile Legends").level == "Mythical Glory"


def test_username_tidak_membedakan_huruf_besar():
    kon, id_user = db_contoh()
    try:
        query_pengguna.daftar_akun(kon, "BUDI", "lain@x.id", "Palsu", "abc12345", "abc12345")
        assert False, "username kembar beda huruf seharusnya ditolak"
    except ValueError:
        pass
    assert query_pengguna.login(kon, "BuDi", PASSWORD_DEMO).id == id_user["budi"]


def test_undangan_dan_lamaran():
    from database import query_keanggotaan, query_tim
    kon, id_user = db_contoh()
    garuda = query_tim.ambil_tim(kon, 1)
    # Budi diundang Raka (seed) -> belum anggota sampai menerima
    assert not garuda.punya_anggota(id_user["budi"])
    (undangan, tim), = query_keanggotaan.undangan_untuk_user(kon, id_user["budi"])
    query_keanggotaan.jawab_undangan(kon, undangan.id, id_user["budi"], terima=True)
    assert query_tim.ambil_tim(kon, garuda.id).punya_anggota(id_user["budi"])

    # Nadia melamar Phoenix (seed); Fajar menerima -> anggota & lowongan tertutup
    (lamaran, pelamar, low), = query_keanggotaan.lamaran_masuk(kon, id_user["fajar"])
    assert pelamar.username == "nadia"
    try:
        query_keanggotaan.putuskan_lamaran(kon, lamaran.id, id_user["rizky"], True)   # bukan kapten
        assert False
    except ValueError:
        pass
    query_keanggotaan.putuskan_lamaran(kon, lamaran.id, id_user["fajar"], True)
    assert query_tim.ambil_tim(kon, low.tim.id).punya_anggota(id_user["nadia"])
    assert not query_tim.ambil_lowongan(kon, low.id).masih_dibuka()


def test_hapus_akun():
    from database import query_chat
    kon, id_user = db_contoh()
    # Kapten yang timnya masih punya anggota tidak bisa langsung menghapus akun
    try:
        query_pengguna.hapus_akun(kon, id_user["raka"], PASSWORD_DEMO)
        assert False
    except ValueError as e:
        assert "kapten" in str(e)
    # Kevin: lomba kirimannya ikut terhapus
    query_pengguna.hapus_akun(kon, id_user["kevin"], PASSWORD_DEMO)
    assert query_pengguna.ambil_pengguna(kon, id_user["kevin"]) is None
    assert all(t.penyelenggara_id != id_user["kevin"]
               for t in query_turnamen.semua_turnamen(kon, hanya_disetujui=False))
    # Dimas: chat-nya ikut terhapus
    query_pengguna.hapus_akun(kon, id_user["dimas"], PASSWORD_DEMO)
    assert query_chat.percakapan(kon, id_user["raka"], id_user["dimas"]) == []


if __name__ == "__main__":
    print("Menjalankan tes database/ ...\n")
    raise SystemExit(1 if jalankan_semua(globals()) else 0)
