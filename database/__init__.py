"""
Paket `database` — menyimpan dan mengambil data dari SQLite.

Setiap fungsi menerima `kon` (koneksi database) sebagai parameter
pertama. Dengan begitu, saat testing kita bisa memakai database
sementara di memori (":memory:") tanpa mengganggu data asli.

Hasil query diubah menjadi OBJEK dari core/models.py, sehingga
logika di core/ bisa langsung dipakai.
"""
