"""
core/models.py — Class-class utama aplikasi (OOP).

Setiap "benda" di aplikasi dimodelkan sebagai class:
    Pengguna -> Atlet (turunan)
    Prestasi, Tim, JadwalLatihan, Pertandingan, Lowongan, Turnamen, Review

Konsep DDP 1:
- Class, objek, __init__, atribut, method
- Inheritance (Atlet mewarisi Pengguna) dan super()
- @property: method yang dipanggil seperti atribut
- __repr__: cara objek ditampilkan saat di-print
- List sebagai atribut, raise ValueError untuk menjaga data tetap valid
"""

from datetime import date

from core import konstanta, validasi


# ===============================================================
# PENGGUNA & ATLET
# ===============================================================

class Pengguna:
    """Akun dasar. Semua user (atlet, penyelenggara, admin) adalah Pengguna."""

    def __init__(self, id, username, email, nama, role="atlet", password_hash=""):
        self.id = id
        self.username = username
        self.email = email
        self.nama = nama
        self.role = validasi.harus_salah_satu(role, konstanta.ROLE, "Role")
        self.password_hash = password_hash

    def is_admin(self):
        return self.role == "admin"

    def lomba_langsung_disetujui(self):
        """Semua user boleh mengirim info lomba. Lomba dari penyelenggara
        dan admin langsung tampil; lomba dari atlet biasa menunggu
        persetujuan admin dulu (mencegah lomba abal-abal)."""
        return self.role in ("penyelenggara", "admin")

    def punya_profil(self):
        """Pengguna biasa belum punya profil olahraga.
        Method ini di-OVERRIDE (ditimpa) oleh class Atlet."""
        return False

    def __repr__(self):
        return f"<Pengguna {self.username} ({self.role})>"


class Atlet(Pengguna):
    """Pengguna dengan profil olahraga.

    INHERITANCE: Atlet otomatis punya semua atribut & method Pengguna
    (username, email, is_admin(), dll) lalu menambah atribut sendiri.
    """

    def __init__(self, id, username, email, nama, olahraga, posisi, level,
                 kota, bio="", role="atlet", password_hash=""):
        # super() memanggil __init__ milik class induk (Pengguna)
        super().__init__(id, username, email, nama, role, password_hash)

        # Validasi supaya objek tidak pernah berisi data yang salah
        self.olahraga = validasi.validasi_olahraga(olahraga)
        self.posisi = validasi.validasi_posisi(olahraga, posisi)
        self.level = validasi.validasi_level(level)
        self.kota = validasi.validasi_kota(kota)
        self.bio = bio
        self.prestasi = []          # list berisi objek Prestasi

    @property
    def kategori(self):
        """'Sport' atau 'E-Sport', dihitung dari olahraganya."""
        return konstanta.kategori_olahraga(self.olahraga)

    @property
    def terverifikasi(self):
        """True jika minimal SATU prestasi sudah disetujui admin.

        any() = True jika ada minimal satu elemen yang bernilai True.
        """
        return any(p.status == "terverifikasi" for p in self.prestasi)

    def punya_profil(self):
        """Override dari Pengguna: Atlet pasti sudah punya profil.
        Contoh POLYMORPHISM: method yang sama, hasil berbeda per class."""
        return True

    def tambah_prestasi(self, prestasi):
        self.prestasi.append(prestasi)

    def ringkasan(self):
        """Teks singkat untuk kartu profil."""
        badge = " ✔ Terverifikasi" if self.terverifikasi else ""
        return (f"{self.nama} — {self.posisi}, {self.olahraga}, "
                f"{self.kota}, {self.level}{badge}")

    def __repr__(self):
        return f"<Atlet {self.username}: {self.olahraga}/{self.posisi}>"


class Prestasi:
    """Satu pencapaian atlet, bisa diajukan untuk diverifikasi admin.

    Status: "belum_diajukan" -> "menunggu" -> "terverifikasi" / "ditolak"
    """

    STATUS = ["belum_diajukan", "menunggu", "terverifikasi", "ditolak"]

    def __init__(self, id, atlet_id, judul, tahun, deskripsi="",
                 file_bukti=None, status="belum_diajukan", catatan_admin=""):
        self.id = id
        self.atlet_id = atlet_id
        self.judul = validasi.wajib_diisi(judul, "Judul prestasi")
        self.tahun = validasi.angka_bulat(tahun, "Tahun", 1980, date.today().year)
        self.deskripsi = deskripsi
        self.file_bukti = file_bukti
        self.status = validasi.harus_salah_satu(status, self.STATUS, "Status")
        self.catatan_admin = catatan_admin

    def __repr__(self):
        return f"<Prestasi {self.judul} ({self.status})>"


# ===============================================================
# TIM
# ===============================================================

class JadwalLatihan:
    """Satu slot latihan rutin, misalnya Rabu 19:00-21:00 di GOR Depok."""

    def __init__(self, hari, jam_mulai, jam_selesai, lokasi):
        self.hari = validasi.harus_salah_satu(hari, konstanta.HARI, "Hari")
        self.jam_mulai = jam_mulai      # format "HH:MM"
        self.jam_selesai = jam_selesai
        self.lokasi = lokasi
        # Perbandingan string "19:00" < "21:00" bekerja karena formatnya sama
        if jam_selesai <= jam_mulai:
            raise ValueError("Jam selesai harus setelah jam mulai.")

    def __repr__(self):
        return f"{self.hari} {self.jam_mulai}-{self.jam_selesai} @ {self.lokasi}"


class Pertandingan:
    """Riwayat satu pertandingan tim."""

    def __init__(self, lawan, tanggal, skor_tim, skor_lawan, kompetisi=""):
        self.lawan = lawan
        self.tanggal = tanggal          # objek datetime.date
        self.skor_tim = validasi.angka_bulat(skor_tim, "Skor tim", minimal=0)
        self.skor_lawan = validasi.angka_bulat(skor_lawan, "Skor lawan", minimal=0)
        self.kompetisi = kompetisi

    @property
    def hasil(self):
        """'Menang', 'Kalah', atau 'Seri' berdasarkan skor."""
        if self.skor_tim > self.skor_lawan:
            return "Menang"
        elif self.skor_tim < self.skor_lawan:
            return "Kalah"
        else:
            return "Seri"

    def __repr__(self):
        return f"vs {self.lawan} {self.skor_tim}-{self.skor_lawan} ({self.hasil})"


class Tim:
    """Tim olahraga/e-sport beserta anggota, jadwal, dan riwayatnya."""

    def __init__(self, id, nama, olahraga, kota, level, kapten_id,
                 deskripsi="", maks_anggota=10):
        self.id = id
        self.nama = validasi.wajib_diisi(nama, "Nama tim")
        self.olahraga = validasi.validasi_olahraga(olahraga)
        self.kota = validasi.validasi_kota(kota)
        self.level = validasi.validasi_level(level)
        self.kapten_id = kapten_id
        self.deskripsi = deskripsi
        self.maks_anggota = validasi.angka_bulat(maks_anggota, "Maks anggota", 1, 50)

        # Tiga list yang diisi belakangan
        self.anggota = []       # list objek Atlet
        self.jadwal = []        # list objek JadwalLatihan
        self.riwayat = []       # list objek Pertandingan

    @property
    def kategori(self):
        return konstanta.kategori_olahraga(self.olahraga)

    # ---------- Anggota ----------

    def slot_tersisa(self):
        return self.maks_anggota - len(self.anggota)

    def sudah_penuh(self):
        return self.slot_tersisa() <= 0

    def punya_anggota(self, atlet_id):
        # Cek apakah ada anggota dengan id tertentu
        return any(a.id == atlet_id for a in self.anggota)

    def tambah_anggota(self, atlet):
        """Menambah anggota dengan beberapa aturan (raise jika melanggar)."""
        if self.punya_anggota(atlet.id):
            raise ValueError(f"{atlet.nama} sudah menjadi anggota {self.nama}.")
        if self.sudah_penuh():
            raise ValueError(f"Tim {self.nama} sudah penuh.")
        if atlet.olahraga != self.olahraga:
            raise ValueError(
                f"{atlet.nama} bermain {atlet.olahraga}, "
                f"sedangkan tim ini {self.olahraga}."
            )
        self.anggota.append(atlet)

    def keluarkan_anggota(self, atlet_id):
        """Menghapus anggota berdasarkan id. Kapten tidak boleh dikeluarkan."""
        if atlet_id == self.kapten_id:
            raise ValueError("Kapten tidak bisa dikeluarkan dari tim.")
        jumlah_awal = len(self.anggota)
        # Buat list baru tanpa anggota yang dikeluarkan
        self.anggota = [a for a in self.anggota if a.id != atlet_id]
        if len(self.anggota) == jumlah_awal:
            raise ValueError("Atlet tersebut bukan anggota tim ini.")

    # ---------- Jadwal ----------

    def jadwal_terurut(self):
        """Jadwal diurutkan Senin -> Minggu, lalu berdasarkan jam.

        sorted() dengan key berupa tuple: urut berdasarkan elemen
        pertama dulu (index hari), lalu elemen kedua (jam mulai).
        """
        return sorted(
            self.jadwal,
            key=lambda j: (konstanta.HARI.index(j.hari), j.jam_mulai),
        )

    # ---------- Riwayat pertandingan ----------

    def riwayat_terbaru(self, jumlah=5):
        """Pertandingan terbaru dulu. Slicing [:jumlah] mengambil N teratas."""
        urut = sorted(self.riwayat, key=lambda p: p.tanggal, reverse=True)
        return urut[:jumlah]

    def statistik(self):
        """Menghitung menang/kalah/seri dan persentase kemenangan.

        Mengembalikan dictionary, misalnya:
        {"main": 10, "menang": 6, "kalah": 3, "seri": 1, "win_rate": 60.0}
        """
        hasil = {"main": len(self.riwayat), "menang": 0, "kalah": 0, "seri": 0}
        for p in self.riwayat:
            # p.hasil = "Menang" -> kunci "menang"
            hasil[p.hasil.lower()] += 1

        # Hindari pembagian dengan nol jika belum pernah bertanding
        if hasil["main"] == 0:
            hasil["win_rate"] = 0.0
        else:
            hasil["win_rate"] = round(hasil["menang"] / hasil["main"] * 100, 1)
        return hasil

    def __repr__(self):
        return f"<Tim {self.nama} ({self.olahraga}, {self.kota})>"


# ===============================================================
# LOWONGAN PEMAIN
# ===============================================================

class Lowongan:
    """Info "tim mencari pemain", misalnya 'Butuh 1 Kiper, min. Menengah'.

    Atribut `tim` berisi OBJEK Tim (bukan hanya id), sehingga kita bisa
    menulis lowongan.tim.kota atau lowongan.tim.nama.
    """

    def __init__(self, id, tim, posisi, level_min, jumlah=1,
                 deskripsi="", status="dibuka"):
        self.id = id
        self.tim = tim
        self.posisi = validasi.validasi_posisi(tim.olahraga, posisi)
        self.level_min = validasi.validasi_level(level_min)
        self.jumlah = validasi.angka_bulat(jumlah, "Jumlah pemain", 1, 20)
        self.deskripsi = deskripsi
        self.status = validasi.harus_salah_satu(
            status, ["dibuka", "ditutup"], "Status lowongan")

    def masih_dibuka(self):
        return self.status == "dibuka"

    def tutup(self):
        self.status = "ditutup"

    def judul(self):
        """Contoh: 'Butuh 1 Kiper — Garuda FC'"""
        return f"Butuh {self.jumlah} {self.posisi} — {self.tim.nama}"

    def __repr__(self):
        return f"<Lowongan {self.judul()} ({self.status})>"


# ===============================================================
# TURNAMEN / LOMBA
# ===============================================================

class Turnamen:
    """Info lomba. Tanggal disimpan sebagai objek datetime.date.

    Aturan tanggal & biaya dicek di core/turnamen.py (validasi_turnamen),
    supaya class ini tetap sederhana.
    """

    STATUS_PERSETUJUAN = ["menunggu", "disetujui", "ditolak"]

    def __init__(self, id, nama, olahraga, penyelenggara_id,
                 buka_daftar, tutup_daftar, tanggal_mulai, tanggal_selesai,
                 online, lokasi, biaya, total_hadiah, link_daftar="",
                 deskripsi="", status_persetujuan="disetujui", catatan_admin=""):
        self.id = id
        self.nama = validasi.wajib_diisi(nama, "Nama turnamen")
        self.olahraga = validasi.validasi_olahraga(olahraga)
        self.penyelenggara_id = penyelenggara_id
        self.buka_daftar = buka_daftar
        self.tutup_daftar = tutup_daftar
        self.tanggal_mulai = tanggal_mulai
        self.tanggal_selesai = tanggal_selesai
        self.online = bool(online)
        self.lokasi = "Online" if self.online else lokasi
        self.biaya = validasi.angka_bulat(biaya, "Biaya pendaftaran", minimal=0)
        self.total_hadiah = validasi.angka_bulat(total_hadiah, "Total hadiah", minimal=0)
        self.link_daftar = link_daftar
        self.deskripsi = deskripsi
        # menunggu -> disetujui / ditolak (oleh admin)
        self.status_persetujuan = validasi.harus_salah_satu(
            status_persetujuan, self.STATUS_PERSETUJUAN, "Status persetujuan")
        self.catatan_admin = catatan_admin

    @property
    def kategori(self):
        return konstanta.kategori_olahraga(self.olahraga)

    @property
    def gratis(self):
        return self.biaya == 0

    def __repr__(self):
        return f"<Turnamen {self.nama} ({self.tanggal_mulai})>"


# ===============================================================
# PERTEMANAN
# ===============================================================

class Pertemanan:
    """Satu hubungan antara dua pengguna.

    status "menunggu" : pengirim sudah meminta, penerima belum menjawab
    status "diterima" : keduanya sudah berteman
    """

    STATUS = ["menunggu", "diterima"]

    def __init__(self, id, pengirim_id, penerima_id, status="menunggu", dibuat=None):
        if pengirim_id == penerima_id:
            raise ValueError("Tidak bisa berteman dengan diri sendiri.")
        self.id = id
        self.pengirim_id = pengirim_id
        self.penerima_id = penerima_id
        self.status = validasi.harus_salah_satu(status, self.STATUS, "Status pertemanan")
        self.dibuat = dibuat or date.today()

    def melibatkan(self, user_id):
        """True jika user_id adalah pengirim atau penerima."""
        return user_id in (self.pengirim_id, self.penerima_id)

    def lawan_dari(self, user_id):
        """Id orang di sisi lain hubungan ini."""
        return self.penerima_id if user_id == self.pengirim_id else self.pengirim_id

    def __repr__(self):
        return f"<Pertemanan {self.pengirim_id}->{self.penerima_id} ({self.status})>"


# ===============================================================
# REVIEW / RATING
# ===============================================================

class Review:
    """Ulasan bintang 1-5 untuk tim atau penyelenggara lomba."""

    JENIS_TARGET = ["tim", "penyelenggara"]

    def __init__(self, id, penulis_id, target_jenis, target_id, bintang,
                 komentar="", dibuat=None):
        self.id = id
        self.penulis_id = penulis_id
        self.target_jenis = validasi.harus_salah_satu(
            target_jenis, self.JENIS_TARGET, "Jenis target")
        self.target_id = target_id
        self.bintang = validasi.angka_bulat(bintang, "Bintang", 1, 5)
        self.komentar = komentar
        self.dibuat = dibuat or date.today()

    def __repr__(self):
        return f"<Review {self.bintang}★ untuk {self.target_jenis} #{self.target_id}>"
