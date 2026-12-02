"""
core/google_oauth.py — Login dengan Google (protokol OAuth 2.0).

Alur singkat:
  1. Web mengarahkan user ke halaman login Google  -> buat_url_login()
  2. User login & setuju, Google mengembalikan user ke web kita
     dengan membawa "kode" sekali pakai
  3. Web menukar kode itu menjadi "access token"   -> tukar_kode()
  4. Token dipakai untuk mengambil nama & email     -> ambil_profil()

Hanya memakai modul bawaan Python (urllib + json), jadi tidak perlu
install library tambahan.

Konsep DDP 1:
- Dictionary untuk parameter & hasil (JSON <-> dict)
- Modul urllib untuk request HTTP
- Error handling: try/except, lalu raise ValueError dengan pesan ramah
"""

import json
import secrets
import urllib.error
import urllib.parse
import urllib.request

URL_LOGIN = "https://accounts.google.com/o/oauth2/v2/auth"
URL_TOKEN = "https://oauth2.googleapis.com/token"
URL_PROFIL = "https://openidconnect.googleapis.com/v1/userinfo"


def buat_state():
    """Teks acak untuk mencegah serangan CSRF. Disimpan di session,
    lalu dicocokkan saat Google mengembalikan user."""
    return secrets.token_urlsafe(24)


def buat_url_login(client_id, redirect_uri, state):
    """Membuat alamat halaman login Google lengkap dengan parameternya."""
    parameter = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",   # izin: identitas, email, nama
        "state": state,
        "prompt": "select_account",        # selalu tampilkan pilihan akun
    }
    # urlencode: dict -> "client_id=...&redirect_uri=..."
    return URL_LOGIN + "?" + urllib.parse.urlencode(parameter)


def _kirim_request(request):
    """Mengirim request HTTP dan mengubah balasan JSON menjadi dictionary."""
    try:
        with urllib.request.urlopen(request, timeout=10) as respons:
            return json.loads(respons.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ValueError(f"Google menolak permintaan (kode {e.code}).")
    except (urllib.error.URLError, TimeoutError):
        raise ValueError("Tidak bisa terhubung ke Google. Periksa koneksi internet.")


def tukar_kode(kode, client_id, client_secret, redirect_uri):
    """Menukar kode dari Google menjadi access token (string)."""
    data = urllib.parse.urlencode({
        "code": kode,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8")                     # data POST harus berupa bytes
    hasil = _kirim_request(urllib.request.Request(URL_TOKEN, data=data))

    if "access_token" not in hasil:
        raise ValueError("Login Google gagal: token tidak diterima.")
    return hasil["access_token"]


def ambil_profil(access_token):
    """Mengambil data user dari Google.

    Mengembalikan dictionary yang sudah dirapikan:
        {"google_id": "1234...", "email": "budi@gmail.com", "nama": "Budi"}
    """
    request = urllib.request.Request(
        URL_PROFIL, headers={"Authorization": f"Bearer {access_token}"})
    data = _kirim_request(request)

    # .get() aman jika kunci tidak ada
    if not data.get("email") or not data.get("email_verified"):
        raise ValueError("Email akun Google ini belum terverifikasi.")

    return {
        "google_id": data["sub"],          # id unik akun Google
        "email": data["email"].lower(),
        "nama": data.get("name") or data["email"].split("@")[0],
    }
