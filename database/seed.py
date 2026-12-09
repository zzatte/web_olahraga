"""
database/seed.py — Mengisi database dengan data contoh untuk demo.

Jalankan dari folder proyek:
    python -m database.seed

Database lama akan DIHAPUS lalu dibuat ulang.
Tanggal lomba dihitung relatif dari hari ini (timedelta), jadi setiap
kali demo, statusnya tetap bervariasi (Dibuka, Segera ditutup, dst).

Semua akun contoh memakai password: sportlink123
Akun admin: username "admin". Penyelenggara: "eo_garuda", "eo_nusantara".

Konsep DDP 1:
- List berisi tuple/dictionary sebagai data
- Perulangan for dengan unpacking tuple
- datetime.timedelta untuk menghitung tanggal
- Dictionary untuk memetakan username -> id
"""

import os
import sys
from datetime import date, timedelta

import config
from database import (koneksi, query_pengguna, query_review, query_teman, query_tim,
                      query_turnamen)

PASSWORD_DEMO = "sportlink123"


def isi_data(kon):
    hari_ini = date.today()

    def h(n):
        """Tanggal n hari dari sekarang (negatif = hari yang lalu)."""
        return hari_ini + timedelta(days=n)

    # ---------- 1. Akun ----------
    # (username, nama, role, profil atlet atau None)
    akun = [
        ("admin", "Admin SportLink", "admin", None),
        ("eo_garuda", "Garuda Event Organizer", "penyelenggara", None),
        ("eo_nusantara", "Nusantara Esports", "penyelenggara", None),
        ("budi", "Budi Santoso", "atlet", ("Futsal", "Kiper", "Menengah", "Depok")),
        ("raka", "Raka Pratama", "atlet", ("Futsal", "Pivot", "Mahir", "Depok")),
        ("dimas", "Dimas Aditya", "atlet", ("Futsal", "Anchor", "Mahir", "Jakarta Selatan")),
        ("sinta", "Sinta Maharani", "atlet", ("Voli", "Setter", "Mahir", "Bogor")),
        ("kevin", "Kevin Wijaya", "atlet", ("Basket", "PG", "Pro", "Jakarta Barat")),
        ("ayu", "Ayu Lestari", "atlet", ("Badminton", "Ganda", "Menengah", "Bekasi")),
        ("fajar", "Fajar Nugroho", "atlet", ("Mobile Legends", "Jungler", "Pro", "Tangerang")),
        ("nadia", "Nadia Putri", "atlet", ("Mobile Legends", "Roamer", "Mahir", "Surabaya")),
        ("rizky", "Rizky Hidayat", "atlet", ("Mobile Legends", "Gold Lane", "Mahir", "Bandung")),
        ("yoga", "Yoga Saputra", "atlet", ("Valorant", "Duelist", "Mahir", "Jakarta Timur")),
        ("putra", "Putra Ramadhan", "atlet", ("PUBG Mobile", "IGL", "Pro", "Medan")),
    ]

    id_user = {}      # dictionary: username -> id
    for username, nama, role, profil in akun:
        uid = query_pengguna.daftar_akun(
            kon, username, f"{username}@contoh.id", nama,
            PASSWORD_DEMO, PASSWORD_DEMO, role)
        id_user[username] = uid
        if profil:
            olahraga, posisi, level, kota = profil      # unpacking tuple
            query_pengguna.simpan_profil_atlet(
                kon, uid, olahraga, posisi, level, kota,
                bio=f"Pemain {olahraga} posisi {posisi} dari {kota}.")

    # ---------- 2. Prestasi ----------
    tahun = hari_ini.year
    query_pengguna.tambah_prestasi(kon, id_user["raka"], "Juara 1 Liga Futsal Depok", tahun - 1)
    query_pengguna.tambah_prestasi(kon, id_user["fajar"], "MVP Turnamen MLBB Jabodetabek", tahun - 1)
    query_pengguna.tambah_prestasi(kon, id_user["sinta"], "Juara 2 Porprov Jawa Barat", tahun - 2)
    # Prestasi Raka & Fajar langsung terverifikasi; Sinta menunggu admin
    kon.execute("UPDATE prestasi SET file_bukti = 'contoh.png', status = 'terverifikasi' "
                "WHERE atlet_id IN (?, ?)", (id_user["raka"], id_user["fajar"]))
    kon.execute("UPDATE prestasi SET file_bukti = 'contoh.png', status = 'menunggu' "
                "WHERE atlet_id = ?", (id_user["sinta"],))
    kon.commit()

    # ---------- 3. Tim ----------
    garuda = query_tim.buat_tim(kon, "Garuda FC", "Futsal", "Depok", "Mahir",
                                id_user["raka"], "Tim futsal kampus, latihan rutin 2x seminggu.", 12)
    query_tim.tambah_anggota(kon, garuda, id_user["dimas"])
    query_tim.tambah_jadwal(kon, garuda, "Rabu", "19:00", "21:00", "GOR Kampus Depok")
    query_tim.tambah_jadwal(kon, garuda, "Sabtu", "08:00", "10:00", "Futsal Arena Margonda")
    query_tim.tambah_pertandingan(kon, garuda, "Elang FC", h(-30), 4, 2, "Liga Kampus")
    query_tim.tambah_pertandingan(kon, garuda, "Banteng Muda", h(-20), 1, 3, "Liga Kampus")
    query_tim.tambah_pertandingan(kon, garuda, "Rajawali FC", h(-10), 2, 2, "Uji coba")
    query_tim.tambah_pertandingan(kon, garuda, "Komodo FC", h(-3), 5, 1, "Liga Kampus")

    phoenix = query_tim.buat_tim(kon, "Phoenix Esports", "Mobile Legends", "Tangerang", "Pro",
                                 id_user["fajar"], "Tim MLBB yang menargetkan MPL ID.", 7)
    query_tim.tambah_anggota(kon, phoenix, id_user["rizky"])
    query_tim.tambah_jadwal(kon, phoenix, "Senin", "20:00", "23:00", "Online (Discord)")
    query_tim.tambah_pertandingan(kon, phoenix, "Nova Squad", h(-14), 2, 1, "Scrim")

    srikandi = query_tim.buat_tim(kon, "Srikandi Volley", "Voli", "Bogor", "Menengah",
                                  id_user["sinta"], "Tim voli putri Bogor.", 12)
    query_tim.tambah_jadwal(kon, srikandi, "Kamis", "16:00", "18:00", "GOR Pajajaran")

    vortex = query_tim.buat_tim(kon, "Vortex", "Valorant", "Jakarta Timur", "Mahir",
                                id_user["yoga"], "Tim Valorant santai tapi kompetitif.", 6)

    # ---------- 4. Lowongan ----------
    query_tim.buat_lowongan(kon, garuda, "Kiper", "Menengah", 1,
                            "Butuh kiper reflek cepat untuk Liga Kampus.")
    query_tim.buat_lowongan(kon, garuda, "Flank", "Mahir", 1, "Flank yang kuat stamina.")
    query_tim.buat_lowongan(kon, phoenix, "Roamer", "Mahir", 1,
                            "Cari Roamer rank minimal Mythic, siap scrim malam.")
    query_tim.buat_lowongan(kon, srikandi, "Libero", "Pemula", 2, "Terbuka untuk pemula.")
    query_tim.buat_lowongan(kon, vortex, "Controller", "Menengah", 1, "Main tiap malam.")

    # ---------- 5. Turnamen ----------
    lomba = [
        ("Depok Futsal Cup", "Futsal", "eo_garuda", -10, 2, 7, 8, False,
         "GOR Kota Depok", 250_000, 10_000_000),
        ("Liga Futsal Mahasiswa Jabodetabek", "Futsal", "eo_garuda", -5, 20, 30, 45, False,
         "Futsal Arena Margonda, Depok", 300_000, 15_000_000),
        ("Nusantara MLBB Championship", "Mobile Legends", "eo_nusantara", -3, 10, 14, 16, True,
         "", 100_000, 25_000_000),
        ("Valorant Community Clash", "Valorant", "eo_nusantara", 5, 15, 20, 21, True,
         "", 0, 3_000_000),
        ("Bogor Volleyball Open", "Voli", "eo_garuda", -40, -20, -15, -13, False,
         "GOR Pajajaran Bogor", 200_000, 8_000_000),
    ]
    id_lomba = []
    for (nama, olahraga, eo, buka, tutup, mulai, selesai, online,
         lokasi, biaya, hadiah) in lomba:
        data = {
            "nama": nama, "olahraga": olahraga,
            "buka_daftar": h(buka), "tutup_daftar": h(tutup),
            "tanggal_mulai": h(mulai), "tanggal_selesai": h(selesai),
            "online": online, "lokasi": lokasi,
            "biaya": biaya, "total_hadiah": hadiah,
            "link_daftar": "https://forms.gle/contoh",
            "deskripsi": f"Turnamen {olahraga} terbuka untuk umum.",
        }
        # Lomba yang sudah lewat tetap boleh dimasukkan sebagai data contoh:
        # validasi dijalankan seolah-olah dibuat sebelum pendaftaran ditutup
        hari_validasi = min(hari_ini, h(tutup))
        lomba_id, _status = query_turnamen.tambah_turnamen(
            kon, data, id_user[eo], hari_validasi)
        id_lomba.append(lomba_id)

    # Lomba kiriman ATLET biasa -> status "menunggu" persetujuan admin
    query_turnamen.tambah_turnamen(kon, {
        "nama": "3x3 Streetball Jakbar", "olahraga": "Basket",
        "buka_daftar": h(0), "tutup_daftar": h(12),
        "tanggal_mulai": h(18), "tanggal_selesai": h(18),
        "online": False, "lokasi": "Lapangan Taman Cattleya",
        "biaya": 50_000, "total_hadiah": 2_000_000,
        "link_daftar": "https://forms.gle/contoh",
        "deskripsi": "Turnamen basket 3x3 antar komunitas.",
    }, id_user["kevin"])

    # ---------- 6. Review ----------
    ulasan = [
        ("budi", "tim", garuda, 5, "Timnya solid dan ramah ke pemain baru."),
        ("sinta", "tim", garuda, 4, "Jadwal latihan teratur."),
        ("kevin", "tim", garuda, 5, "Mainnya rapi."),
        ("budi", "penyelenggara", id_user["eo_garuda"], 5, "Lomba tepat waktu, hadiah cair."),
        ("dimas", "penyelenggara", id_user["eo_garuda"], 4, "Wasit adil."),
        ("raka", "penyelenggara", id_user["eo_garuda"], 4, "Venue bagus."),
        ("nadia", "penyelenggara", id_user["eo_nusantara"], 2, "Jadwal sering mundur."),
    ]
    for penulis, jenis, target, bintang, komentar in ulasan:
        query_review.tambah_review(kon, id_user[penulis], jenis, target, bintang, komentar)

    # ---------- 7. Pertemanan ----------
    # (pengirim, penerima, diterima?)
    relasi = [
        ("raka", "dimas", True),
        ("raka", "sinta", True),
        ("dimas", "budi", True),      # Dimas = teman bersama Budi & Raka
        ("fajar", "rizky", True),
        ("kevin", "raka", False),     # permintaan masuk untuk Raka
        ("nadia", "fajar", False),    # permintaan masuk untuk Fajar
    ]
    for pengirim, penerima, diterima in relasi:
        query_teman.tambah_teman(kon, id_user[pengirim], id_user[penerima])
        if diterima:
            query_teman.terima(kon, id_user[penerima], id_user[pengirim])

    return id_user


def boleh_reset_database(argv=None):
    """Mencegah seed menghapus database produksi secara tidak sengaja.

    Di server deploy (SPORTLINK_ENV=production atau PythonAnywhere),
    database yang sudah ada tidak boleh dihapus kecuali memakai --paksa.
    """
    argv = sys.argv if argv is None else argv
    di_server = (
        os.environ.get("SPORTLINK_ENV", "").lower() == "production"
        or bool(os.environ.get("PYTHONANYWHERE_DOMAIN"))
    )
    if di_server and os.path.exists(config.LOKASI_DATABASE) and "--paksa" not in argv:
        return False
    return True


def main():
    if not boleh_reset_database():
        print("⚠️  Dibatalkan: database produksi sudah ada. "
              "Jalankan dengan --paksa jika benar-benar ingin mereset.")
        raise SystemExit(1)

    if os.path.exists(config.LOKASI_DATABASE):
        os.remove(config.LOKASI_DATABASE)
    kon = koneksi.buka_koneksi()
    koneksi.inisialisasi(kon)
    id_user = isi_data(kon)
    kon.close()
    print(f"✅ Database contoh dibuat di: {config.LOKASI_DATABASE}")
    print(f"   {len(id_user)} akun dibuat. Password semua akun: {PASSWORD_DEMO}")


if __name__ == "__main__":
    main()
