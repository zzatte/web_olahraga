"""
tests/test_core.py — Pengujian logika di folder core/.

Jalankan dari folder proyek:
    python -m tests.test_core

Setiap fungsi yang namanya diawali "test_" akan dijalankan otomatis.
Di dalamnya kita memakai `assert`: jika kondisinya False, tes gagal.

Konsep DDP 1:
- assert untuk mengecek hasil fungsi
- try/except untuk mengecek bahwa error MEMANG muncul
- Fungsi sebagai objek (dikumpulkan lalu dipanggil dalam perulangan)
"""

import os
import tempfile
from datetime import date

from core import (auth, format, google_oauth, pencarian, rating, rekomendasi,
                  turnamen, verifikasi)
from core.models import (Atlet, JadwalLatihan, Lowongan, Pengguna, Pertandingan,
                         Prestasi, ProfilOlahraga, Review, Tim, Turnamen)

HARI_INI = date(2026, 12, 10)    # tanggal tetap supaya hasil tes selalu sama


# ---------------------------------------------------------------
# Fungsi bantu pembuat data
# ---------------------------------------------------------------

def atlet(id, olahraga="Futsal", posisi="Kiper", level="Menengah", kota="Depok"):
    """Atlet dengan SATU olahraga (cukup untuk sebagian besar tes)."""
    return Atlet(id, f"user{id}", f"u{id}@x.id", f"User {id}", kota,
                 [ProfilOlahraga(olahraga, posisi, level, utama=True)])


def tim(id, olahraga="Futsal", kota="Depok", level="Menengah", kapten_id=99):
    return Tim(id, f"Tim {id}", olahraga, kota, level, kapten_id)


def harus_error(fungsi, *args):
    """True jika fungsi(*args) melempar ValueError."""
    try:
        fungsi(*args)
    except ValueError:
        return True
    return False


# ---------------------------------------------------------------
# models.py
# ---------------------------------------------------------------

def test_atlet_posisi_harus_sesuai_olahraga():
    assert harus_error(atlet, 1, "Futsal", "Jungler")
    assert atlet(1).kategori == "Sport"
    assert atlet(2, "Valorant", "Duelist", "Gold").kategori == "E-Sport"
    assert harus_error(atlet, 3, "Valorant", "Duelist", "Mahir")   # e-sport wajib rank game


def test_badge_terverifikasi():
    a = atlet(1)
    assert not a.terverifikasi
    a.tambah_prestasi(Prestasi(1, 1, "Juara 1", 2025, status="terverifikasi"))
    assert a.terverifikasi


def test_tim_tambah_anggota():
    t = tim(1)
    t.maks_anggota = 2
    t.tambah_anggota(atlet(1))
    assert harus_error(t.tambah_anggota, atlet(1))                 # duplikat
    assert harus_error(t.tambah_anggota, atlet(2, "Basket", "PG")) # beda olahraga
    t.tambah_anggota(atlet(2, posisi="Pivot"))
    assert t.sudah_penuh()
    assert harus_error(t.tambah_anggota, atlet(3))                 # penuh


def test_kapten_tidak_bisa_dikeluarkan():
    t = tim(1, kapten_id=1)
    t.tambah_anggota(atlet(1))
    assert harus_error(t.keluarkan_anggota, 1)


def test_statistik_dan_jadwal_tim():
    t = tim(1)
    t.riwayat = [Pertandingan("A", date(2026, 1, 1), 3, 1),
                 Pertandingan("B", date(2026, 2, 1), 0, 2),
                 Pertandingan("C", date(2026, 3, 1), 1, 1),
                 Pertandingan("D", date(2026, 4, 1), 2, 0)]
    s = t.statistik()
    assert (s["menang"], s["kalah"], s["seri"], s["win_rate"]) == (2, 1, 1, 50.0)
    assert t.riwayat_terbaru(1)[0].lawan == "D"

    t.jadwal = [JadwalLatihan("Sabtu", "08:00", "10:00", "X"),
                JadwalLatihan("Rabu", "19:00", "21:00", "Y")]
    assert t.jadwal_terurut()[0].hari == "Rabu"
    assert harus_error(JadwalLatihan, "Rabu", "21:00", "19:00", "Z")


# ---------------------------------------------------------------
# auth.py
# ---------------------------------------------------------------

def test_hash_password():
    h = auth.buat_hash("rahasia123")
    assert "rahasia123" not in h
    assert auth.cek_password(h, "rahasia123")
    assert not auth.cek_password(h, "salah123")
    assert auth.buat_hash("rahasia123") != h       # salt berbeda


def test_validasi_registrasi():
    assert auth.validasi_registrasi("budi_01", "budi@x.id", "abc12345", "abc12345") == []
    assert len(auth.validasi_password("pendek")) == 2      # < 8 dan tanpa angka
    assert auth.validasi_username("budi!") != []
    assert auth.validasi_email("budi.x.id") != []


# ---------------------------------------------------------------
# pencarian.py
# ---------------------------------------------------------------

def test_filter_tim():
    t1 = tim(1, kota="Depok", level="Mahir")
    t2 = tim(2, kota="Bogor", level="Pemula")
    t3 = tim(3, "Valorant", "Bandung", "Immortal")
    semua = [t1, t2, t3]

    assert pencarian.filter_tim(semua, olahraga="futsal") == [t1, t2]   # huruf kecil tetap cocok
    assert pencarian.filter_tim(semua, kota="Depok") == [t1]
    assert pencarian.filter_tim(semua, olahraga="Futsal", level="Mahir") == [t1]   # Mahir ke atas
    assert pencarian.filter_tim(semua, olahraga="Valorant", level="Diamond") == [t3]  # rank e-sport
    assert pencarian.filter_tim(semua, kategori="E-Sport") == [t3]

    lowongan = [Lowongan(1, t2, "Kiper", "Pemula")]
    assert pencarian.filter_tim(semua, posisi="Kiper", daftar_lowongan=lowongan) == [t2]
    assert len(pencarian.filter_tim(semua)) == 3                         # tanpa filter


def test_filter_lowongan():
    t1 = tim(1)
    l1 = Lowongan(1, t1, "Kiper", "Pemula")
    l2 = Lowongan(2, t1, "Pivot", "Pro")
    l3 = Lowongan(3, t1, "Flank", "Pemula", status="ditutup")
    semua = [l1, l2, l3]
    assert pencarian.filter_lowongan(semua) == [l1, l2]                  # yang ditutup hilang
    assert pencarian.filter_lowongan(semua, level="Menengah") == [l1]    # Pro terlalu tinggi
    assert pencarian.filter_lowongan(semua, posisi="Pivot") == [l2]


# ---------------------------------------------------------------
# rekomendasi.py
# ---------------------------------------------------------------

def test_skor_rekomendasi():
    budi = atlet(1, posisi="Kiper", level="Menengah", kota="Depok")
    t_depok = tim(1, kota="Depok")
    t_bogor = tim(2, kota="Bogor")

    skor, alasan = rekomendasi.hitung_skor(budi, Lowongan(1, t_depok, "Kiper", "Menengah"))
    assert skor == 100 and len(alasan) == 3

    skor, _ = rekomendasi.hitung_skor(budi, Lowongan(2, t_bogor, "Kiper", "Mahir"))
    assert skor == 55          # posisi 50 + level hampir 5

    skor, _ = rekomendasi.hitung_skor(budi, Lowongan(3, t_depok, "Pivot", "Pemula"))
    assert skor == 50          # kota 30 + level 20

    t_depok.tambah_anggota(budi)
    skor, _ = rekomendasi.hitung_skor(budi, Lowongan(4, t_depok, "Kiper", "Pemula"))
    assert skor == 0           # sudah anggota


def test_esport_lokasi_tidak_berpengaruh():
    fajar = atlet(1, "Mobile Legends", "Roamer", "Mythic", "Medan")
    t = tim(1, "Mobile Legends", "Jakarta Pusat", "Mythical Glory")
    skor, alasan = rekomendasi.hitung_skor(fajar, Lowongan(1, t, "Roamer", "Legend"))
    assert skor == 100 and "Main online" in alasan


def test_urutan_rekomendasi():
    budi = atlet(1)
    t = tim(1)
    l_bagus = Lowongan(1, t, "Kiper", "Pemula")             # 100
    l_sedang = Lowongan(2, tim(2, kota="Bogor"), "Kiper", "Pemula")   # 70
    l_buruk = Lowongan(3, tim(3, kota="Bogor"), "Pivot", "Pro")      # 0 -> dibuang
    hasil = rekomendasi.rekomendasi_tim(budi, [l_buruk, l_sedang, l_bagus])
    assert [item[0].id for item in hasil] == [1, 2]


# ---------------------------------------------------------------
# turnamen.py
# ---------------------------------------------------------------

def lomba(buka, tutup, mulai, selesai):
    return Turnamen(1, "Cup", "Futsal", 1, date(2026, 12, buka), date(2026, 12, tutup),
                    date(2026, 12, mulai), date(2026, 12, selesai), False, "GOR", 0, 0)


def test_status_pendaftaran():
    assert turnamen.status_pendaftaran(lomba(11, 20, 25, 26), HARI_INI) == "Belum dibuka"
    assert turnamen.status_pendaftaran(lomba(1, 20, 25, 26), HARI_INI) == "Dibuka"
    assert turnamen.status_pendaftaran(lomba(1, 12, 25, 26), HARI_INI) == "Segera ditutup"
    assert turnamen.status_pendaftaran(lomba(1, 5, 25, 26), HARI_INI) == "Ditutup"
    assert turnamen.status_pendaftaran(lomba(1, 5, 9, 11), HARI_INI) == "Berlangsung"
    assert turnamen.status_pendaftaran(lomba(1, 3, 5, 6), HARI_INI) == "Selesai"
    assert turnamen.teks_countdown(lomba(1, 12, 25, 26), HARI_INI) == "Sisa 2 hari pendaftaran"


def test_validasi_tambah_lomba():
    d = date
    ok = turnamen.validasi_turnamen(d(2026, 12, 1), d(2026, 12, 15), d(2026, 12, 20),
                                    d(2026, 12, 21), 100_000, 5_000_000, False, "GOR", HARI_INI)
    assert ok == []
    salah = turnamen.validasi_turnamen(d(2026, 12, 15), d(2026, 12, 1), d(2026, 11, 30),
                                       d(2026, 11, 29), -1, 0, False, "", HARI_INI)
    assert len(salah) >= 5
    assert harus_error(turnamen.parse_tanggal, "20-12-2026")
    assert turnamen.parse_tanggal("2026-12-20") == d(2026, 12, 20)


# ---------------------------------------------------------------
# rating.py
# ---------------------------------------------------------------

def test_rating():
    def rv(penulis, bintang):
        return Review(None, penulis, "tim", 1, bintang)

    assert rating.label_kepercayaan([]) == "Belum ada ulasan"
    assert rating.label_kepercayaan([rv(1, 5)]) == "Ulasan masih sedikit"
    bagus = [rv(1, 5), rv(2, 4), rv(3, 5)]
    assert rating.rata_rata(bagus) == 4.7
    assert rating.label_kepercayaan(bagus) == "Terpercaya"
    assert rating.label_kepercayaan([rv(1, 1), rv(2, 2), rv(3, 1)]) == "Hati-hati"
    assert rating.distribusi_bintang(bagus)[5] == 2
    assert harus_error(Review, None, 1, "tim", 1, 6)          # bintang > 5


def test_aturan_review():
    lama = [Review(1, 7, "tim", 1, 5)]
    assert rating.boleh_review(7, "tim", 1, lama)[0] is False     # sudah pernah
    assert rating.boleh_review(8, "tim", 1, lama, kapten_id=8)[0] is False
    assert rating.boleh_review(3, "penyelenggara", 3, [])[0] is False
    assert rating.boleh_review(8, "tim", 1, lama, kapten_id=2)[0] is True


# ---------------------------------------------------------------
# verifikasi.py
# ---------------------------------------------------------------

def test_cek_file_bukti():
    assert verifikasi.cek_file_bukti("sertifikat.PNG", 1000) == []
    assert verifikasi.cek_file_bukti("virus.exe", 1000) != []
    assert verifikasi.cek_file_bukti("besar.pdf", 10 * 1024 * 1024) != []


def test_simpan_dan_alur_verifikasi():
    with tempfile.TemporaryDirectory() as folder:
        nama = verifikasi.simpan_file_bukti(b"isi gambar", "bukti.png", 1, folder)
        assert os.path.exists(os.path.join(folder, nama))
        assert verifikasi.hapus_file_bukti(nama, folder)

    pemilik = atlet(1)
    orang_lain = atlet(2)
    admin = Pengguna(9, "admin", "a@x.id", "Admin", "admin")
    p = Prestasi(1, 1, "Juara 1", 2025)

    assert harus_error(verifikasi.ubah_status, p, "menunggu", pemilik)   # belum ada file
    p.file_bukti = "bukti.png"
    assert harus_error(verifikasi.ubah_status, p, "menunggu", orang_lain)
    verifikasi.ubah_status(p, "menunggu", pemilik)
    assert harus_error(verifikasi.ubah_status, p, "terverifikasi", pemilik)  # bukan admin
    assert harus_error(verifikasi.ubah_status, p, "ditolak", admin)          # tanpa alasan
    verifikasi.ubah_status(p, "terverifikasi", admin)
    assert p.status == "terverifikasi"


# ---------------------------------------------------------------
# format.py
# ---------------------------------------------------------------

def test_format():
    assert format.rupiah(1_500_000) == "Rp1.500.000"
    assert format.rupiah(0) == "Gratis"
    assert format.rupiah_singkat(25_000_000) == "Rp25 jt"
    assert format.rupiah_singkat(1_500_000) == "Rp1,5 jt"
    assert format.rupiah_singkat(750_000) == "Rp750 rb"
    assert format.rupiah_singkat(0) == "Gratis"
    assert format.inisial("Budi Santoso") == "BS"
    assert format.inisial("Raka") == "R"
    assert format.inisial("  ") == "?"
    assert format.tanggal(date(2026, 12, 20), dengan_hari=True) == "Minggu, 20 Des 2026"
    assert format.rentang_tanggal(date(2026, 12, 20), date(2026, 12, 22)) == "20-22 Des 2026"
    assert format.bintang(4.3) == "★★★★☆"


# ---------------------------------------------------------------
# Role, profil, username Google
# ---------------------------------------------------------------

def test_role_dan_profil():
    biasa = Pengguna(1, "a", "a@x.id", "A", "atlet")
    eo = Pengguna(2, "b", "b@x.id", "B", "penyelenggara")
    assert not biasa.lomba_langsung_disetujui()
    assert eo.lomba_langsung_disetujui()
    assert not biasa.punya_profil()          # Pengguna biasa
    assert atlet(3).punya_profil()           # Atlet (override)


def test_usulkan_username():
    terpakai = {"budisantoso", "budisantoso2"}
    usul = auth.usulkan_username("Budi.Santoso@gmail.com", lambda u: u in terpakai)
    assert usul == "budisantoso3"
    assert auth.usulkan_username("ab@gmail.com", lambda u: False) == "abatlet"
    assert auth.validasi_username(auth.usulkan_username("x" * 40 + "@a.id", lambda u: False)) == []


def test_url_login_google():
    url = google_oauth.buat_url_login("ID123", "http://127.0.0.1:5000/masuk/google/kembali", "abc")
    assert url.startswith("https://accounts.google.com/")
    assert "client_id=ID123" in url and "state=abc" in url
    assert "redirect_uri=http%3A%2F%2F127.0.0.1%3A5000%2Fmasuk%2Fgoogle%2Fkembali" in url


def test_filter_turnamen():
    dibuka = lomba(1, 20, 25, 26)
    belum = lomba(11, 20, 25, 26)
    selesai = lomba(1, 3, 5, 6)
    semua = [belum, selesai, dibuka]
    assert pencarian.filter_turnamen(semua, hari_ini=HARI_INI) == [dibuka, belum]
    assert pencarian.filter_turnamen(semua, tampilkan="daftar", hari_ini=HARI_INI) == [dibuka]
    assert pencarian.filter_turnamen(semua, tampilkan="selesai", hari_ini=HARI_INI) == [selesai]
    assert pencarian.filter_turnamen(semua, kategori="E-Sport", hari_ini=HARI_INI) == []


def test_validasi_link():
    from core import validasi
    assert validasi.validasi_link("") == ""
    assert validasi.validasi_link(" https://forms.gle/x ") == "https://forms.gle/x"
    assert harus_error(validasi.validasi_link, "javascript:alert(1)")
    assert harus_error(validasi.validasi_link, "forms.gle/x")


# ---------------------------------------------------------------
# pertemanan.py
# ---------------------------------------------------------------

def test_status_dan_aksi_pertemanan():
    from core import pertemanan
    from core.models import Pertemanan
    relasi = [Pertemanan(1, 1, 2, "diterima"), Pertemanan(2, 3, 1, "menunggu")]
    assert pertemanan.status_hubungan(1, 1, relasi) == "diri_sendiri"
    assert pertemanan.status_hubungan(1, 2, relasi) == "teman"
    assert pertemanan.status_hubungan(2, 1, relasi) == "teman"        # dua arah
    assert pertemanan.status_hubungan(1, 3, relasi) == "masuk"
    assert pertemanan.status_hubungan(3, 1, relasi) == "terkirim"
    assert pertemanan.status_hubungan(1, 4, relasi) == "tidak_ada"

    assert pertemanan.aksi_tambah_teman(1, 4, relasi) == "kirim"
    assert pertemanan.aksi_tambah_teman(1, 3, relasi) == "terima"     # saling minta
    assert harus_error(pertemanan.aksi_tambah_teman, 1, 2, relasi)   # sudah teman
    assert harus_error(pertemanan.aksi_tambah_teman, 3, 1, relasi)   # sudah dikirim
    assert harus_error(Pertemanan, None, 5, 5)                       # diri sendiri


def test_teman_bersama_pakai_set():
    from core import pertemanan
    from core.models import Pertemanan
    relasi = [Pertemanan(None, 1, 3, "diterima"), Pertemanan(None, 2, 3, "diterima"),
              Pertemanan(None, 1, 4, "diterima"), Pertemanan(None, 2, 4, "diterima"),
              Pertemanan(None, 1, 5, "menunggu"), Pertemanan(None, 2, 5, "diterima")]
    assert pertemanan.himpunan_teman(1, relasi) == {3, 4}            # 5 belum diterima
    assert pertemanan.teman_bersama(1, 2, relasi) == {3, 4}


def test_saran_teman():
    from core import pertemanan
    from core.models import Pertemanan
    saya = atlet(1, kota="Depok")
    kenal = atlet(2, posisi="Pivot", kota="Depok")        # teman bersama + futsal + kota
    satu_tim = atlet(3, posisi="Flank", kota="Bogor")     # satu tim + futsal
    jauh = atlet(4, "Valorant", "Duelist", "Gold", kota="Medan")  # tidak ada kesamaan
    sudah = atlet(5, posisi="Anchor")                     # sudah berteman
    perantara = atlet(6, "Basket", "PG", kota="Bekasi")
    relasi = [Pertemanan(None, 1, 6, "diterima"), Pertemanan(None, 2, 6, "diterima"),
              Pertemanan(None, 1, 5, "diterima")]
    tim_per_user = {1: {10}, 3: {10}}

    hasil = pertemanan.saran_teman(saya, [saya, kenal, satu_tim, jauh, sudah, perantara],
                                   relasi, tim_per_user)
    skor = {orang.id: s for orang, s, _a in hasil}
    assert skor[3] == 30 + 20                             # satu tim + olahraga
    assert skor[2] == 10 + 20 + 15                        # 1 teman bersama + olahraga + kota
    # Urut skor tertinggi; 4 (tidak ada kesamaan), 5 (sudah teman), dan
    # 6 (beda olahraga & kota, tanpa teman bersama) tidak disarankan
    assert [orang.id for orang, _s, _a in hasil] == [3, 2]


def test_filter_atlet():
    a1 = atlet(1, "Futsal", "Kiper", "Menengah", "Depok")
    a2 = atlet(2, "Futsal", "Pivot", "Mahir", "Bandung")
    a3 = atlet(3, "Valorant", "Duelist", "Gold", "Depok")
    # a4 main dua olahraga: Valorant (utama) dan Futsal
    a4 = Atlet(4, "user4", "u4@x.id", "Atlet 4", "Depok",
               [ProfilOlahraga("Valorant", "Sentinel", "Diamond", utama=True),
                ProfilOlahraga("Futsal", "Flank", "Pro")])
    semua = [a1, a2, a3, a4]

    assert pencarian.filter_atlet(semua, olahraga="Futsal") == [a1, a2, a4]   # a4 ikut lewat profil keduanya
    assert pencarian.filter_atlet(semua, kota="Depok", level="Menengah") == [a1, a4]
    assert pencarian.filter_atlet(semua, olahraga="Valorant", level="Platinum") == [a4]
    assert pencarian.filter_atlet(semua, kategori="E-Sport") == [a3, a4]
    assert pencarian.filter_atlet(semua, kata_kunci="pivot") == [a2]
    assert pencarian.filter_atlet(semua, kata_kunci="flank") == [a4]          # posisi profil kedua ikut dicari


# ---------------------------------------------------------------
# Multi-olahraga, rank e-sport, kota bebas, waktu
# ---------------------------------------------------------------

def test_atlet_multi_olahraga():
    a = Atlet(1, "budi", "b@x.id", "Budi", "  jakarta   SELATAN ",
              [ProfilOlahraga("Mobile Legends", "Roamer", "Mythic"),
               ProfilOlahraga("Futsal", "Kiper", "Menengah", utama=True)])
    assert a.kota == "Jakarta Selatan"                       # kota dirapikan
    assert a.olahraga == "Futsal"                            # olahraga utama di depan
    assert a.semua_olahraga == {"Futsal", "Mobile Legends"}
    assert a.profil_untuk("Mobile Legends").level == "Mythic"
    assert a.bermain("Futsal") and not a.bermain("Voli")
    assert harus_error(Atlet, 2, "x", "x@x.id", "X", "Depok", [])     # minimal 1 olahraga


def test_rekomendasi_memakai_profil_olahraga_yang_sesuai():
    from core.models import Atlet as A
    budi = A(1, "budi", "b@x.id", "Budi", "Depok",
             [ProfilOlahraga("Futsal", "Kiper", "Menengah", True),
              ProfilOlahraga("Mobile Legends", "Roamer", "Epic")])
    t_ml = tim(5, "Mobile Legends", "Tangerang", "Mythic")
    skor, alasan = rekomendasi.hitung_skor(budi, Lowongan(1, t_ml, "Roamer", "Mythic"))
    assert skor == 80 and "Main online" in alasan           # posisi + online, rank kurang 2 tingkat
    penuh = tim(6)
    penuh.maks_anggota = 1
    penuh.anggota = [atlet(9)]
    assert rekomendasi.hitung_skor(budi, Lowongan(2, penuh, "Kiper", "Pemula"))[0] == 0   # tim penuh


def test_kota_dan_rank():
    from core import konstanta, validasi
    from database.koneksi import konversi_level_umum
    assert validasi.normalisasi_kota("pangkal pinang") == "Pangkal Pinang"
    assert harus_error(validasi.normalisasi_kota, "Depok123")
    assert konstanta.indeks_level("Mythic", "Mobile Legends") > konstanta.indeks_level("Epic", "Mobile Legends")
    assert harus_error(konstanta.indeks_level, "Mythic", "Futsal")
    assert konversi_level_umum("Pro", "Valorant") == "Radiant"
    assert konversi_level_umum("Pemula", "Mobile Legends") == "Warrior"
    assert konversi_level_umum("Mahir", "Futsal") == "Mahir"


def test_waktu_wib():
    from core import waktu
    assert waktu.sekarang().utcoffset().total_seconds() == 7 * 3600
    assert len(waktu.teks_sekarang()) == 19


# ---------------------------------------------------------------
# keanggotaan.py, chat.py, token reset
# ---------------------------------------------------------------

def test_aturan_undangan_dan_lamaran():
    from core import keanggotaan
    kapten, budi = atlet(1, posisi="Pivot"), atlet(2)
    t = tim(1, kapten_id=1)
    t.anggota = [kapten]
    keanggotaan.cek_undangan(kapten, t, budi, set())                       # boleh
    assert harus_error(keanggotaan.cek_undangan, budi, t, atlet(3), set())  # bukan kapten
    assert harus_error(keanggotaan.cek_undangan, kapten, t, budi, {2})      # sudah diundang
    assert harus_error(keanggotaan.cek_undangan, kapten, t,
                       atlet(4, "Voli", "Setter"), set())                  # beda olahraga

    low = Lowongan(1, t, "Kiper", "Pemula")
    keanggotaan.cek_lamaran(budi, low, False)
    assert harus_error(keanggotaan.cek_lamaran, budi, low, True)            # sudah melamar
    assert harus_error(keanggotaan.cek_lamaran, kapten, low, False)         # kapten sendiri
    low.tutup()
    assert harus_error(keanggotaan.cek_lamaran, budi, low, False)           # ditutup
    assert keanggotaan.lowongan_terpenuhi(Lowongan(2, t, "Kiper", "Pemula", 2), 2)


def test_chat_ringkasan():
    from core import chat
    from core.models import Pertemanan, Pesan
    relasi = [Pertemanan(1, 1, 2, "diterima"), Pertemanan(2, 1, 3, "menunggu")]
    chat.cek_boleh_chat(1, 2, relasi)
    assert harus_error(chat.cek_boleh_chat, 1, 3, relasi)                   # belum diterima
    pesan = [Pesan(1, 2, 1, "halo", "2026-12-01 10:00:00"),
             Pesan(2, 1, 2, "hai juga", "2026-12-01 10:01:00", dibaca=True),
             Pesan(3, 3, 1, "p", "2026-12-02 08:00:00"),
             Pesan(4, 3, 1, "p2", "2026-12-02 08:05:00")]
    ringkas = chat.ringkasan_percakapan(1, pesan)
    assert [d["lawan_id"] for d in ringkas] == [3, 2]                     # terbaru dulu
    assert ringkas[0]["belum_dibaca"] == 2 and ringkas[1]["belum_dibaca"] == 1
    assert chat.waktu_singkat("2026-12-10 13:45:00", HARI_INI) == "13:45"
    assert chat.waktu_singkat("2026-12-03 13:45:00", HARI_INI) == "3 Des"
    assert harus_error(Pesan, None, 1, 2, "   ")                            # pesan kosong


def test_token_reset():
    token, h = auth.buat_token_reset()
    assert auth.hash_token(token) == h and token not in h
    assert auth.token_masih_berlaku("2026-12-10 10:00:00", "2026-12-10 09:59:59")
    assert not auth.token_masih_berlaku("2026-12-10 10:00:00", "2026-12-10 10:00:01")


# ---------------------------------------------------------------
# Penjalan tes
# ---------------------------------------------------------------

def jalankan_semua(nama_modul_globals):
    """Mencari semua fungsi berawalan 'test_' lalu menjalankannya."""
    daftar_tes = [(nama, f) for nama, f in nama_modul_globals.items()
                  if nama.startswith("test_") and callable(f)]
    gagal = 0
    for nama, fungsi in daftar_tes:
        try:
            fungsi()
            print(f"  ✅ {nama}")
        except Exception as e:             # tangkap semua error supaya tes lain tetap jalan
            gagal += 1
            print(f"  ❌ {nama}: {type(e).__name__} {e}")
    print(f"\n{len(daftar_tes) - gagal}/{len(daftar_tes)} tes lulus.")
    return gagal


if __name__ == "__main__":
    print("Menjalankan tes core/ ...\n")
    raise SystemExit(1 if jalankan_semua(globals()) else 0)
