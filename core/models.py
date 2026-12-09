"""
core/models.py — Class-class utama aplikasi (OOP).

Setiap "benda" di aplikasi dimodelkan sebagai class:
    Pengguna -> Atlet (turunan), ProfilOlahraga, Prestasi
    Tim, JadwalLatihan, Pertandingan, Lowongan, Undangan, Lamaran
    Turnamen, Review, Pertemanan, Pesan

Konsep DDP 1:
- Class, objek, __init__, atribut, method
- Inheritance (Atlet mewarisi Pengguna) dan super()
- Polymorphism: method punya_profil() di-override oleh Atlet
- @property: method yang dipanggil seperti atribut
- Komposisi: objek berisi list objek lain (Atlet berisi ProfilOlahraga)
- raise ValueError untuk menjaga data tetap valid
"""

from core import konstanta, validasi, waktu


# ===============================================================
# PENGGUNA & ATLET
# ===============================================================

class Pengguna:
    """Akun dasar. Semua user (atlet, penyelenggara, admin) adalah Pengguna."""

    def __init__(self, id, username, email, nama, role="atlet", password_hash="",
                 google_id=None):
        self.id = id
        self.username = username
        self.email = email
        self.nama = nama
        self.role = validasi.harus_salah_satu(role, konstanta.ROLE, "Role")
        self.password_hash = password_hash
        self.google_id = google_id

    def is_admin(self):
        return self.role == "admin"

    def punya_password(self):
        """Akun yang dibuat lewat Google tidak punya password."""
        return bool(self.password_hash)

    def lomba_langsung_disetujui(self):
        """Lomba dari penyelenggara & admin langsung tampil; lomba dari
        atlet biasa menunggu persetujuan admin (mencegah lomba abal-abal)."""
        return self.role in ("penyelenggara", "admin")

    def punya_profil(self):
        """Pengguna biasa belum punya profil olahraga.
        Method ini di-OVERRIDE (ditimpa) oleh class Atlet."""
        return False

    def bermain(self, olahraga):
        """Pengguna tanpa profil tidak bermain olahraga apa pun."""
        return False

    def __repr__(self):
        return f"<Pengguna {self.username} ({self.role})>"


class ProfilOlahraga:
    """Satu olahraga yang dimainkan atlet, lengkap dengan posisi & level.

    Seorang atlet boleh punya beberapa, misalnya Futsal DAN Mobile Legends.
    `utama=True` menandai olahraga yang ditampilkan paling depan.
    """

    def __init__(self, olahraga, posisi, level, utama=False):
        self.olahraga = validasi.validasi_olahraga(olahraga)
        self.posisi = validasi.validasi_posisi(olahraga, posisi)
        self.level = validasi.validasi_level(level, olahraga)   # rank untuk e-sport
        self.utama = bool(utama)

    @property
    def kategori(self):
        return konstanta.kategori_olahraga(self.olahraga)

    def __repr__(self):
        return f"{self.olahraga}/{self.posisi}/{self.level}"


class Atlet(Pengguna):
    """Pengguna dengan profil olahraga (boleh lebih dari satu olahraga).

    INHERITANCE: Atlet otomatis punya semua atribut & method Pengguna
    (username, email, is_admin(), dll) lalu menambah atribut sendiri.
    KOMPOSISI: atribut `daftar_profil` berisi list objek ProfilOlahraga.
    """

    def __init__(self, id, username, email, nama, kota, daftar_profil, bio="",
                 role="atlet", password_hash="", google_id=None):
        # super() memanggil __init__ milik class induk (Pengguna)
        super().__init__(id, username, email, nama, role, password_hash, google_id)
        if not daftar_profil:
            raise ValueError("Atlet minimal punya satu olahraga.")
        self.kota = validasi.normalisasi_kota(kota)
        self.bio = bio
        # Profil utama di depan, sisanya urut nama olahraga
        self.daftar_profil = sorted(daftar_profil, key=lambda p: (not p.utama, p.olahraga))
        self.prestasi = []          # list berisi objek Prestasi

    # ---------- Profil olahraga ----------

    @property
    def profil_utama(self):
        return self.daftar_profil[0]

    # Properti di bawah = data olahraga UTAMA, supaya kode yang hanya
    # butuh satu olahraga (misalnya kartu nama) tetap sederhana.
    @property
    def olahraga(self):
        return self.profil_utama.olahraga

    @property
    def posisi(self):
        return self.profil_utama.posisi

    @property
    def level(self):
        return self.profil_utama.level

    @property
    def kategori(self):
        return self.profil_utama.kategori

    @property
    def semua_olahraga(self):
        """SET nama olahraga yang dimainkan, misalnya {"Futsal", "Valorant"}."""
        return {p.olahraga for p in self.daftar_profil}

    def profil_untuk(self, olahraga):
        """ProfilOlahraga untuk satu olahraga, atau None jika tidak memainkannya."""
        for p in self.daftar_profil:
            if p.olahraga == olahraga:
                return p
        return None

    def bermain(self, olahraga):
        return olahraga in self.semua_olahraga

    # ---------- Lain-lain ----------

    @property
    def terverifikasi(self):
        """True jika minimal SATU prestasi sudah disetujui admin."""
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
        lain = len(self.daftar_profil) - 1
        tambahan = f" (+{lain} olahraga lain)" if lain else ""
        return (f"{self.nama} — {self.posisi}, {self.olahraga}, "
                f"{self.kota}, {self.level}{tambahan}{badge}")

    def __repr__(self):
        return f"<Atlet {self.username}: {self.daftar_profil}>"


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
        self.tahun = validasi.angka_bulat(tahun, "Tahun", 1980, waktu.hari_ini().year)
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

    def __init__(self, hari, jam_mulai, jam_selesai, lokasi, id=None):
        self.id = id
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

    def __init__(self, lawan, tanggal, skor_tim, skor_lawan, kompetisi="", id=None):
        self.id = id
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
        validasi.panjang_teks(self.nama, "Nama tim", maksimal=50)
        self.olahraga = validasi.validasi_olahraga(olahraga)
        self.kota = validasi.normalisasi_kota(kota)
        self.level = validasi.validasi_level(level, olahraga)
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
        return any(a.id == atlet_id for a in self.anggota)

    def cek_bisa_bergabung(self, atlet):
        """Aturan sebelum seseorang bergabung (raise jika melanggar).
        Dipakai saat menerima undangan dan saat menerima lamaran."""
        if self.punya_anggota(atlet.id):
            raise ValueError(f"{atlet.nama} sudah menjadi anggota {self.nama}.")
        if self.sudah_penuh():
            raise ValueError(f"Tim {self.nama} sudah penuh.")
        if not atlet.bermain(self.olahraga):
            raise ValueError(f"{atlet.nama} belum menambahkan {self.olahraga} di profilnya.")

    def tambah_anggota(self, atlet):
        self.cek_bisa_bergabung(atlet)
        self.anggota.append(atlet)

    def keluarkan_anggota(self, atlet_id):
        """Menghapus anggota berdasarkan id. Kapten tidak boleh dikeluarkan."""
        if atlet_id == self.kapten_id:
            raise ValueError("Kapten tidak bisa keluar. Serahkan jabatan kapten dulu.")
        jumlah_awal = len(self.anggota)
        self.anggota = [a for a in self.anggota if a.id != atlet_id]
        if len(self.anggota) == jumlah_awal:
            raise ValueError("Atlet tersebut bukan anggota tim ini.")

    def ganti_kapten(self, atlet_id):
        """Menyerahkan jabatan kapten ke anggota lain."""
        if atlet_id == self.kapten_id:
            raise ValueError("Orang ini sudah menjadi kapten.")
        if not self.punya_anggota(atlet_id):
            raise ValueError("Kapten baru harus anggota tim.")
        self.kapten_id = atlet_id

    def atur_maks_anggota(self, maks):
        """Batas anggota tidak boleh lebih kecil dari jumlah anggota sekarang."""
        maks = validasi.angka_bulat(maks, "Maks anggota", 1, 50)
        if maks < len(self.anggota):
            raise ValueError(f"Tim sudah punya {len(self.anggota)} anggota.")
        self.maks_anggota = maks

    # ---------- Jadwal & riwayat ----------

    def jadwal_terurut(self):
        """Senin -> Minggu, lalu berdasarkan jam (kunci tuple)."""
        return sorted(self.jadwal,
                      key=lambda j: (konstanta.HARI.index(j.hari), j.jam_mulai))

    def riwayat_terbaru(self, jumlah=5):
        """Pertandingan terbaru dulu. Slicing [:jumlah] mengambil N teratas."""
        urut = sorted(self.riwayat, key=lambda p: p.tanggal, reverse=True)
        return urut[:jumlah]

    def statistik(self):
        """{"main": 10, "menang": 6, "kalah": 3, "seri": 1, "win_rate": 60.0}"""
        hasil = {"main": len(self.riwayat), "menang": 0, "kalah": 0, "seri": 0}
        for p in self.riwayat:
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
# LOWONGAN, UNDANGAN, LAMARAN
# ===============================================================

class Lowongan:
    """Info "tim mencari pemain", misalnya 'Butuh 1 Roamer, min. Mythic'.

    Atribut `tim` berisi OBJEK Tim, sehingga bisa menulis lowongan.tim.kota.
    """

    def __init__(self, id, tim, posisi, level_min, jumlah=1,
                 deskripsi="", status="dibuka"):
        self.id = id
        self.tim = tim
        self.posisi = validasi.validasi_posisi(tim.olahraga, posisi)
        self.level_min = validasi.validasi_level(level_min, tim.olahraga)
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


class Undangan:
    """Kapten mengundang atlet. Atlet baru menjadi anggota setelah menerima."""

    def __init__(self, id, tim_id, user_id, dibuat=None):
        self.id = id
        self.tim_id = tim_id
        self.user_id = user_id
        self.dibuat = dibuat or waktu.hari_ini()


class Lamaran:
    """Atlet melamar lowongan. Kapten menerima atau menolak.

    Status: "menunggu" -> "diterima" / "ditolak"
    """

    STATUS = ["menunggu", "diterima", "ditolak"]

    def __init__(self, id, lowongan_id, user_id, pesan="", status="menunggu", dibuat=None):
        self.id = id
        self.lowongan_id = lowongan_id
        self.user_id = user_id
        self.pesan = validasi.panjang_teks((pesan or "").strip(), "Pesan lamaran", maksimal=500)
        self.status = validasi.harus_salah_satu(status, self.STATUS, "Status lamaran")
        self.dibuat = dibuat or waktu.hari_ini()

    def __repr__(self):
        return f"<Lamaran user {self.user_id} -> lowongan {self.lowongan_id} ({self.status})>"


# ===============================================================
# TURNAMEN / LOMBA
# ===============================================================

class Turnamen:
    """Info lomba. Tanggal disimpan sebagai objek datetime.date.
    Aturan tanggal & biaya dicek di core/turnamen.py (validasi_turnamen)."""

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
# PERTEMANAN & CHAT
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
        self.dibuat = dibuat or waktu.hari_ini()

    def melibatkan(self, user_id):
        return user_id in (self.pengirim_id, self.penerima_id)

    def lawan_dari(self, user_id):
        return self.penerima_id if user_id == self.pengirim_id else self.pengirim_id

    def __repr__(self):
        return f"<Pertemanan {self.pengirim_id}->{self.penerima_id} ({self.status})>"


class Pesan:
    """Satu pesan chat antara dua teman."""

    MAKS_PANJANG = 1000

    def __init__(self, id, pengirim_id, penerima_id, isi, dibuat=None, dibaca=False):
        if pengirim_id == penerima_id:
            raise ValueError("Tidak bisa mengirim pesan ke diri sendiri.")
        self.id = id
        self.pengirim_id = pengirim_id
        self.penerima_id = penerima_id
        self.isi = validasi.wajib_diisi(isi, "Pesan")
        validasi.panjang_teks(self.isi, "Pesan", maksimal=self.MAKS_PANJANG)
        self.dibuat = dibuat or waktu.teks_sekarang()      # "YYYY-MM-DD HH:MM:SS"
        self.dibaca = bool(dibaca)

    def lawan_dari(self, user_id):
        return self.penerima_id if user_id == self.pengirim_id else self.pengirim_id

    def __repr__(self):
        return f"<Pesan {self.pengirim_id}->{self.penerima_id}: {self.isi[:20]}>"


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
        self.komentar = validasi.panjang_teks((komentar or "").strip(), "Komentar", maksimal=500)
        self.dibuat = dibuat or waktu.hari_ini()

    def __repr__(self):
        return f"<Review {self.bintang}★ untuk {self.target_jenis} #{self.target_id}>"
