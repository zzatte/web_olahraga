"""
core/auth.py — Logika akun: hash password dan validasi data registrasi.

Password TIDAK PERNAH disimpan dalam bentuk asli. Yang disimpan adalah
hasil "hash": teks acak yang tidak bisa dikembalikan ke password asli.
Saat login, password yang diketik di-hash ulang lalu dibandingkan.

Kita memakai modul bawaan Python (hashlib, secrets, hmac), jadi tidak
perlu library tambahan dan setiap langkahnya bisa dijelaskan.

Konsep DDP 1:
- Fungsi, modul standar
- String: split(), join, method isdigit()/isalpha()
- Perulangan untuk mengecek setiap karakter
- List untuk mengumpulkan pesan error
"""

import hashlib
import hmac
import secrets

ITERASI_HASH = 200_000   # makin besar makin sulit ditebak (tapi makin lambat)


# ===============================================================
# Hash password
# ===============================================================

def buat_hash(password):
    """Mengubah password menjadi teks hash yang aman disimpan.

    Format hasil: "pbkdf2$<iterasi>$<salt>$<hash>"
    - salt  = teks acak unik per user, supaya dua user dengan password
              sama tetap punya hash berbeda.
    """
    salt = secrets.token_hex(16)                       # 32 karakter acak
    hasil = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),                      # string -> bytes
        salt.encode("utf-8"),
        ITERASI_HASH,
    )
    return f"pbkdf2${ITERASI_HASH}${salt}${hasil.hex()}"


def cek_password(hash_tersimpan, password_input):
    """True jika password_input cocok dengan hash di database."""
    try:
        # split("$") memecah string menjadi list berdasarkan tanda $
        metode, iterasi, salt, hash_asli = hash_tersimpan.split("$")
    except (ValueError, AttributeError):
        return False   # format hash rusak -> anggap tidak cocok

    if metode != "pbkdf2":
        return False

    hash_baru = hashlib.pbkdf2_hmac(
        "sha256",
        password_input.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterasi),
    ).hex()
    # compare_digest: membandingkan dengan aman (anti timing attack)
    return hmac.compare_digest(hash_baru, hash_asli)


# ===============================================================
# Validasi data registrasi
# Setiap fungsi mengembalikan LIST pesan error.
# List kosong [] artinya valid.
# ===============================================================

def validasi_password(password):
    errors = []
    if len(password) < 8:
        errors.append("Password minimal 8 karakter.")

    # any() + generator: cek apakah ada minimal satu karakter angka
    if not any(c.isdigit() for c in password):
        errors.append("Password harus mengandung minimal 1 angka.")
    if not any(c.isalpha() for c in password):
        errors.append("Password harus mengandung minimal 1 huruf.")
    return errors


def validasi_username(username):
    errors = []
    if not (3 <= len(username) <= 20):
        errors.append("Username harus 3-20 karakter.")

    # Perulangan: periksa setiap karakter satu per satu
    for karakter in username:
        if not (karakter.isalnum() or karakter == "_"):
            errors.append("Username hanya boleh huruf, angka, dan underscore (_).")
            break   # cukup satu pesan, hentikan perulangan
    return errors


def validasi_email(email):
    """Pengecekan email sederhana: ada satu '@' dan ada titik setelahnya."""
    errors = []
    if email.count("@") != 1:
        errors.append("Format email tidak valid.")
    else:
        nama, domain = email.split("@")
        if nama == "" or "." not in domain or domain.endswith("."):
            errors.append("Format email tidak valid.")
    return errors


# ===============================================================
# Token "Lupa password"
# Token asli dikirim ke email user; yang disimpan di database hanya
# HASH-nya. Jika database bocor, token tidak bisa dipakai orang lain.
# ===============================================================

def hash_token(token):
    """SHA-256 dari token (cukup untuk token acak yang panjang)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def buat_token_reset():
    """Mengembalikan tuple (token_asli, hash_token)."""
    token = secrets.token_urlsafe(32)          # 43 karakter acak, aman untuk URL
    return token, hash_token(token)


def token_masih_berlaku(kedaluwarsa, sekarang):
    """Token berlaku jika waktu sekarang belum melewati batasnya.
    Keduanya string "YYYY-MM-DD HH:MM:SS", jadi bisa dibandingkan langsung."""
    return sekarang <= kedaluwarsa


def usulkan_username(email, sudah_dipakai):
    """Membuat saran username dari email, dipakai saat daftar lewat Google.

    Contoh: "Budi.Santoso99@gmail.com" -> "budisantoso99"
            jika sudah dipakai          -> "budisantoso992", "budisantoso993", ...

    sudah_dipakai : FUNGSI yang menerima username dan mengembalikan
                    True/False. Fungsi dikirim sebagai argumen supaya
                    kode ini tidak perlu tahu soal database.
    """
    depan = email.split("@")[0].lower()
    # Ambil hanya huruf, angka, dan underscore
    dasar = "".join(c for c in depan if c.isalnum() or c == "_")
    dasar = dasar[:16]                       # sisakan ruang untuk angka
    if len(dasar) < 3:
        dasar = (dasar + "atlet")[:16]

    usulan = dasar
    nomor = 2
    # Perulangan while: coba terus sampai menemukan yang belum dipakai
    while sudah_dipakai(usulan):
        usulan = f"{dasar}{nomor}"
        nomor += 1
    return usulan


def validasi_registrasi(username, email, password, konfirmasi):
    """Menggabungkan semua validasi registrasi sekaligus."""
    errors = []
    # += pada list = menggabungkan list
    errors += validasi_username(username)
    errors += validasi_email(email)
    errors += validasi_password(password)
    if password != konfirmasi:
        errors.append("Konfirmasi password tidak sama.")
    return errors
