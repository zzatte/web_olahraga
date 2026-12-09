"""
database/query_pengguna.py — Akun, profil atlet (multi-olahraga), prestasi,
ganti/lupa password, dan hapus akun.

Konsep DDP 1:
- Fungsi CRUD (Create, Read, Update, Delete)
- Query dengan parameter "?" (mencegah SQL injection)
- try/except sqlite3.IntegrityError (username/email kembar)
- Mengubah baris database menjadi objek (Pengguna / Atlet / Prestasi)
"""

import sqlite3
from datetime import timedelta

import config
from core import auth, konstanta, validasi, verifikasi, waktu
from core.models import Atlet, Pengguna, Prestasi, ProfilOlahraga


# ===============================================================
# Konversi baris -> objek
# ===============================================================

def _baris_ke_pengguna(kon, baris):
    """Jika user punya profil (kota + minimal 1 olahraga) -> Atlet,
    jika tidak -> Pengguna."""
    if baris is None:
        return None
    dasar = dict(id=baris["id"], username=baris["username"], email=baris["email"],
                 nama=baris["nama"], role=baris["role"],
                 password_hash=baris["password_hash"], google_id=baris["google_id"])

    profil = kon.execute("SELECT kota, bio FROM profil_atlet WHERE user_id = ?",
                         (baris["id"],)).fetchone()
    olahraga = [ProfilOlahraga(b["olahraga"], b["posisi"], b["level"], b["utama"] == 1)
                for b in kon.execute("SELECT * FROM profil_olahraga WHERE user_id = ?",
                                     (baris["id"],))]
    if profil is None or not olahraga:
        return Pengguna(**dasar)       # ** membongkar dictionary menjadi argumen

    atlet = Atlet(kota=profil["kota"], daftar_profil=olahraga, bio=profil["bio"] or "", **dasar)
    for p in ambil_prestasi_atlet(kon, atlet.id):
        atlet.tambah_prestasi(p)
    return atlet


def _baris_ke_prestasi(baris):
    return Prestasi(baris["id"], baris["atlet_id"], baris["judul"], baris["tahun"],
                    baris["deskripsi"] or "", baris["file_bukti"], baris["status"],
                    baris["catatan_admin"] or "")


# ===============================================================
# Akun
# ===============================================================

def daftar_akun(kon, username, email, nama, password, konfirmasi, role="atlet"):
    """Registrasi akun baru. Mengembalikan id user baru."""
    errors = auth.validasi_registrasi(username, email, password, konfirmasi)
    if not nama.strip():
        errors.append("Nama wajib diisi.")
    if errors:
        raise ValueError(" ".join(errors))
    try:
        cur = kon.execute(
            "INSERT INTO users (username, email, nama, password_hash, role) VALUES (?, ?, ?, ?, ?)",
            (username, email.lower(), nama.strip(), auth.buat_hash(password), role))
        kon.commit()
    except sqlite3.IntegrityError:
        # UNIQUE gagal -> username (tanpa beda huruf besar/kecil) atau email sudah dipakai
        raise ValueError("Username atau email sudah terdaftar.")
    return cur.lastrowid


def login(kon, username, password):
    """Mengembalikan objek pengguna jika berhasil, None jika gagal."""
    pengguna = ambil_pengguna_by_username(kon, username)
    if pengguna and auth.cek_password(pengguna.password_hash, password):
        return pengguna
    return None


def ambil_pengguna(kon, user_id):
    baris = kon.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _baris_ke_pengguna(kon, baris)


def ambil_pengguna_by_username(kon, username):
    # COLLATE NOCASE: "Budi" dan "budi" dianggap sama
    baris = kon.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                        (username,)).fetchone()
    return _baris_ke_pengguna(kon, baris)


def ambil_pengguna_by_email(kon, email):
    baris = kon.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
    return _baris_ke_pengguna(kon, baris)


def ambil_pengguna_by_google(kon, google_id):
    baris = kon.execute("SELECT * FROM users WHERE google_id = ?", (google_id,)).fetchone()
    return _baris_ke_pengguna(kon, baris)


def username_sudah_dipakai(kon, username):
    baris = kon.execute("SELECT 1 FROM users WHERE username = ? COLLATE NOCASE",
                        (username,)).fetchone()
    return baris is not None


def semua_pengguna(kon):
    return [_baris_ke_pengguna(kon, b)
            for b in kon.execute("SELECT * FROM users ORDER BY id").fetchall()]


def semua_atlet(kon):
    """List objek Atlet (user yang punya profil + minimal 1 olahraga)."""
    hasil = [_baris_ke_pengguna(kon, b) for b in kon.execute(
        "SELECT u.* FROM users u JOIN profil_atlet p ON p.user_id = u.id ORDER BY u.nama")]
    return [p for p in hasil if p.punya_profil()]


# ===============================================================
# Akun Google
# ===============================================================

def daftar_akun_google(kon, username, nama, email, google_id):
    """Membuat akun dari login Google. Tidak ada password, tetapi user
    tetap memilih username."""
    errors = auth.validasi_username(username)
    if not nama.strip():
        errors.append("Nama wajib diisi.")
    if errors:
        raise ValueError(" ".join(errors))
    try:
        cur = kon.execute(
            "INSERT INTO users (username, email, nama, password_hash, role, google_id) "
            "VALUES (?, ?, ?, '', 'atlet', ?)",
            (username, email.lower(), nama.strip(), google_id))
        kon.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Username atau email sudah terdaftar.")
    return cur.lastrowid


def tautkan_google(kon, user_id, google_id):
    """Menghubungkan akun yang SEDANG LOGIN ke akun Google.
    Tidak pernah dilakukan otomatis berdasarkan email (celah keamanan)."""
    try:
        kon.execute("UPDATE users SET google_id = ? WHERE id = ?", (google_id, user_id))
        kon.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Akun Google ini sudah terhubung ke akun lain.")


def putuskan_google(kon, user_id):
    pengguna = ambil_pengguna(kon, user_id)
    if not pengguna.punya_password():
        raise ValueError("Buat password dulu, supaya kamu tetap bisa masuk tanpa Google.")
    kon.execute("UPDATE users SET google_id = NULL WHERE id = ?", (user_id,))
    kon.commit()


# ===============================================================
# Ubah data akun
# ===============================================================

def ubah_nama(kon, user_id, nama):
    nama = validasi.wajib_diisi(nama, "Nama")
    validasi.panjang_teks(nama, "Nama", maksimal=60)
    kon.execute("UPDATE users SET nama = ? WHERE id = ?", (nama, user_id))
    kon.commit()


def ubah_role(kon, user_id, role_baru):
    """Dipakai admin, misalnya menjadikan atlet sebagai penyelenggara."""
    validasi.harus_salah_satu(role_baru, konstanta.ROLE, "Role")
    cur = kon.execute("UPDATE users SET role = ? WHERE id = ?", (role_baru, user_id))
    if cur.rowcount == 0:
        raise ValueError("Pengguna tidak ditemukan.")
    kon.commit()


def ganti_password(kon, user_id, password_lama, password_baru, konfirmasi):
    """Akun dengan password wajib mengisi password lama.
    Akun Google (belum punya password) boleh langsung membuat password."""
    pengguna = ambil_pengguna(kon, user_id)
    if pengguna.punya_password() and not auth.cek_password(pengguna.password_hash, password_lama):
        raise ValueError("Password lama salah.")
    errors = auth.validasi_password(password_baru)
    if password_baru != konfirmasi:
        errors.append("Konfirmasi password tidak sama.")
    if errors:
        raise ValueError(" ".join(errors))
    kon.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                (auth.buat_hash(password_baru), user_id))
    kon.commit()


# ===============================================================
# Lupa password
# ===============================================================

def buat_reset_password(kon, username_atau_email):
    """Membuat token reset. Mengembalikan (pengguna, token) atau None.
    Pemanggil TIDAK boleh memberi tahu user apakah akunnya ditemukan."""
    teks = (username_atau_email or "").strip()
    pengguna = (ambil_pengguna_by_email(kon, teks) if "@" in teks
                else ambil_pengguna_by_username(kon, teks))
    if pengguna is None:
        return None

    token, token_hash = auth.buat_token_reset()
    batas = (waktu.sekarang() + timedelta(minutes=config.MENIT_BERLAKU_RESET)
             ).strftime("%Y-%m-%d %H:%M:%S")
    # Token lama yang belum dipakai dibatalkan, hanya token terbaru yang berlaku
    kon.execute("UPDATE reset_password SET dipakai = 1 WHERE user_id = ?", (pengguna.id,))
    kon.execute("INSERT INTO reset_password (user_id, token_hash, kedaluwarsa) VALUES (?, ?, ?)",
                (pengguna.id, token_hash, batas))
    kon.commit()
    return pengguna, token


def cek_token_reset(kon, token):
    """Mengembalikan baris token jika masih berlaku, None jika tidak."""
    baris = kon.execute("SELECT * FROM reset_password WHERE token_hash = ? AND dipakai = 0",
                        (auth.hash_token(token),)).fetchone()
    if baris is None or not auth.token_masih_berlaku(baris["kedaluwarsa"], waktu.teks_sekarang()):
        return None
    return baris


def reset_password(kon, token, password_baru, konfirmasi):
    baris = cek_token_reset(kon, token)
    if baris is None:
        raise ValueError("Link reset tidak berlaku atau sudah kedaluwarsa. Minta link baru.")
    errors = auth.validasi_password(password_baru)
    if password_baru != konfirmasi:
        errors.append("Konfirmasi password tidak sama.")
    if errors:
        raise ValueError(" ".join(errors))
    kon.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                (auth.buat_hash(password_baru), baris["user_id"]))
    kon.execute("UPDATE reset_password SET dipakai = 1 WHERE id = ?", (baris["id"],))
    kon.commit()
    return baris["user_id"]


# ===============================================================
# Hapus akun
# ===============================================================

def hapus_akun(kon, user_id, konfirmasi):
    """Menghapus akun beserta datanya.

    konfirmasi = password (akun biasa) atau username (akun Google).
    Kapten tim yang masih punya anggota lain harus menyerahkan jabatan dulu.
    """
    pengguna = ambil_pengguna(kon, user_id)
    if pengguna.punya_password():
        if not auth.cek_password(pengguna.password_hash, konfirmasi):
            raise ValueError("Password salah.")
    elif konfirmasi.strip().lower() != pengguna.username.lower():
        raise ValueError("Ketik username kamu dengan benar untuk konfirmasi.")

    # Tim yang dipimpin
    for tim in kon.execute("SELECT id, nama FROM tim WHERE kapten_id = ?", (user_id,)).fetchall():
        jumlah = kon.execute("SELECT COUNT(*) FROM anggota_tim WHERE tim_id = ?",
                             (tim["id"],)).fetchone()[0]
        if jumlah > 1:
            raise ValueError(f"Kamu masih kapten {tim['nama']}. Serahkan jabatan kapten dulu.")

    # Hapus file bukti prestasi dari folder upload
    for p in ambil_prestasi_atlet(kon, user_id):
        if p.file_bukti:
            verifikasi.hapus_file_bukti(p.file_bukti)

    # Data yang tidak otomatis ikut terhapus (tidak memakai ON DELETE CASCADE)
    for tim in kon.execute("SELECT id FROM tim WHERE kapten_id = ?", (user_id,)).fetchall():
        kon.execute("DELETE FROM review WHERE target_jenis = 'tim' AND target_id = ?", (tim["id"],))
        kon.execute("DELETE FROM tim WHERE id = ?", (tim["id"],))
    kon.execute("DELETE FROM review WHERE target_jenis = 'penyelenggara' AND target_id = ?",
                (user_id,))
    kon.execute("DELETE FROM turnamen WHERE penyelenggara_id = ?", (user_id,))
    # Sisanya (profil, prestasi, anggota, pesan, teman, dll.) ikut terhapus
    kon.execute("DELETE FROM users WHERE id = ?", (user_id,))
    kon.commit()


# ===============================================================
# Profil atlet (data umum + beberapa olahraga)
# ===============================================================

def ambil_profil_dasar(kon, user_id):
    """{"kota": ..., "bio": ...} atau None. Dipakai halaman edit profil,
    termasuk untuk user yang sudah mengisi kota tapi belum menambah olahraga."""
    b = kon.execute("SELECT kota, bio FROM profil_atlet WHERE user_id = ?", (user_id,)).fetchone()
    return {"kota": b["kota"], "bio": b["bio"] or ""} if b else None


def daftar_profil_olahraga(kon, user_id):
    """List ProfilOlahraga milik user, olahraga utama di depan."""
    hasil = [ProfilOlahraga(b["olahraga"], b["posisi"], b["level"], b["utama"] == 1)
             for b in kon.execute("SELECT * FROM profil_olahraga WHERE user_id = ?", (user_id,))]
    return sorted(hasil, key=lambda p: (not p.utama, p.olahraga))


def simpan_profil_dasar(kon, user_id, kota, bio=""):
    kota = validasi.normalisasi_kota(kota)
    validasi.panjang_teks(bio or "", "Bio", maksimal=300)
    kon.execute("""INSERT INTO profil_atlet (user_id, kota, bio) VALUES (?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET kota=excluded.kota, bio=excluded.bio""",
                (user_id, kota, bio or ""))
    kon.commit()


def simpan_profil_olahraga(kon, user_id, olahraga, posisi, level):
    """Menambah olahraga baru, atau memperbarui posisi/level olahraga yang sudah ada.
    Olahraga pertama otomatis menjadi olahraga utama."""
    ProfilOlahraga(olahraga, posisi, level)            # validasi lewat class
    sudah_ada = kon.execute("SELECT COUNT(*) FROM profil_olahraga WHERE user_id = ?",
                            (user_id,)).fetchone()[0]
    kon.execute("""INSERT INTO profil_olahraga (user_id, olahraga, posisi, level, utama)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, olahraga) DO UPDATE SET
                       posisi=excluded.posisi, level=excluded.level""",
                (user_id, olahraga, posisi, level, 1 if sudah_ada == 0 else 0))
    kon.commit()


def simpan_profil_atlet(kon, user_id, olahraga, posisi, level, kota, bio=""):
    """Jalan pintas: profil dasar + satu olahraga sekaligus (dipakai seed & tes)."""
    simpan_profil_dasar(kon, user_id, kota, bio)
    simpan_profil_olahraga(kon, user_id, olahraga, posisi, level)


def hapus_profil_olahraga(kon, user_id, olahraga):
    """Olahraga tidak bisa dihapus selama masih menjadi anggota tim olahraga itu."""
    dipakai = kon.execute(
        "SELECT t.nama FROM tim t JOIN anggota_tim a ON a.tim_id = t.id "
        "WHERE a.user_id = ? AND t.olahraga = ?", (user_id, olahraga)).fetchone()
    if dipakai:
        raise ValueError(f"Kamu masih anggota {dipakai['nama']} ({olahraga}). Keluar dari tim dulu.")
    baris = kon.execute("SELECT utama FROM profil_olahraga WHERE user_id = ? AND olahraga = ?",
                        (user_id, olahraga)).fetchone()
    if baris is None:
        raise ValueError("Olahraga itu tidak ada di profilmu.")
    kon.execute("DELETE FROM profil_olahraga WHERE user_id = ? AND olahraga = ?", (user_id, olahraga))
    if baris["utama"]:
        # Pindahkan status "utama" ke olahraga lain (jika masih ada)
        kon.execute("UPDATE profil_olahraga SET utama = 1 WHERE id = "
                    "(SELECT MIN(id) FROM profil_olahraga WHERE user_id = ?)", (user_id,))
    kon.commit()


def jadikan_utama(kon, user_id, olahraga):
    cur = kon.execute("UPDATE profil_olahraga SET utama = (olahraga = ?) WHERE user_id = ?",
                      (olahraga, user_id))
    if cur.rowcount == 0:
        raise ValueError("Profil olahraga tidak ditemukan.")
    kon.commit()


# ===============================================================
# Prestasi
# ===============================================================

def tambah_prestasi(kon, atlet_id, judul, tahun, deskripsi=""):
    p = Prestasi(None, atlet_id, judul, tahun, deskripsi)      # validasi otomatis
    cur = kon.execute(
        "INSERT INTO prestasi (atlet_id, judul, tahun, deskripsi) VALUES (?, ?, ?, ?)",
        (p.atlet_id, p.judul, p.tahun, p.deskripsi))
    kon.commit()
    return cur.lastrowid


def ambil_prestasi(kon, prestasi_id):
    baris = kon.execute("SELECT * FROM prestasi WHERE id = ?", (prestasi_id,)).fetchone()
    return _baris_ke_prestasi(baris) if baris else None


def ambil_prestasi_atlet(kon, atlet_id):
    return [_baris_ke_prestasi(b) for b in kon.execute(
        "SELECT * FROM prestasi WHERE atlet_id = ? ORDER BY tahun DESC", (atlet_id,))]


def prestasi_menunggu(kon):
    """Antrean verifikasi untuk halaman admin."""
    return [_baris_ke_prestasi(b) for b in kon.execute(
        "SELECT * FROM prestasi WHERE status = 'menunggu' ORDER BY id")]


def prestasi_dengan_file(kon, nama_file):
    baris = kon.execute("SELECT * FROM prestasi WHERE file_bukti = ?", (nama_file,)).fetchone()
    return _baris_ke_prestasi(baris) if baris else None


def hapus_prestasi(kon, prestasi_id, pemilik_id):
    """Hanya pemilik yang boleh menghapus; prestasi terverifikasi tidak bisa dihapus."""
    p = ambil_prestasi(kon, prestasi_id)
    if p is None or p.atlet_id != pemilik_id:
        raise ValueError("Prestasi tidak ditemukan.")
    if p.status == "terverifikasi":
        raise ValueError("Prestasi yang sudah terverifikasi tidak bisa dihapus.")
    if p.file_bukti:
        verifikasi.hapus_file_bukti(p.file_bukti)
    kon.execute("DELETE FROM prestasi WHERE id = ?", (prestasi_id,))
    kon.commit()
    return p


def simpan_prestasi(kon, prestasi):
    """Menyimpan perubahan objek Prestasi (file_bukti, status, catatan)."""
    kon.execute(
        "UPDATE prestasi SET file_bukti = ?, status = ?, catatan_admin = ? WHERE id = ?",
        (prestasi.file_bukti, prestasi.status, prestasi.catatan_admin, prestasi.id))
    kon.commit()
