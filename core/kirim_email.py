"""
core/kirim_email.py — Mengirim email (dipakai fitur "Lupa password").

Jika SMTP belum diatur di .env, email TIDAK dikirim; isinya dicetak di
terminal tempat `python app.py` berjalan. Cara ini cukup untuk mencoba
di laptop. Isi email tidak pernah ditampilkan di halaman web, supaya
orang lain tidak bisa mereset password akun yang bukan miliknya.

Konsep DDP 1:
- Modul standar smtplib & email
- with-statement untuk koneksi
- try/except dengan beberapa jenis error
"""

import smtplib
from email.message import EmailMessage

import config


def smtp_aktif():
    return bool(config.SMTP_HOST and config.SMTP_USER)


def kirim(ke, subjek, isi):
    """Mengirim email teks biasa. True jika terkirim lewat SMTP,
    False jika hanya dicetak ke terminal (mode development)."""
    if not smtp_aktif():
        print("\n" + "=" * 60)
        print(f"[EMAIL - mode development] Kepada: {ke}")
        print(f"Subjek: {subjek}\n")
        print(isi)
        print("=" * 60 + "\n")
        return False

    pesan = EmailMessage()
    pesan["From"] = config.EMAIL_PENGIRIM
    pesan["To"] = ke
    pesan["Subject"] = subjek
    pesan.set_content(isi)

    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
            server.starttls()                       # enkripsi koneksi
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(pesan)
    except (smtplib.SMTPException, OSError) as e:
        raise ValueError(f"Email gagal dikirim: {e}")
    return True
