"""
Paket `routes` — semua halaman web, dikelompokkan per fitur (Blueprint).

    bantuan.py : koneksi database per request, user yang sedang login,
                 decorator login_required / role_required, token CSRF
    auth.py    : daftar, masuk (username / Google), keluar
    profil.py  : edit profil atlet, halaman profil publik, prestasi

Route hanya bertugas: menerima input -> memanggil database/ & core/
-> mengirim hasil ke template. Logika utamanya tetap di core/.
"""
