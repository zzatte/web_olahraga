# SportLink

> Platform ala LinkedIn untuk olahraga & e-sport: cari tim, cari pemain, temukan lomba, dan terhubung dengan sesama atlet.
> **Nama aplikasi masih sementara.** Ganti di `config.py` → `NAMA_APLIKASI`.

Tugas Akhir DDP 1. Backend Python murni (`core/`), database SQLite (`database/`), dan web Flask (`routes/` + `templates/`).

---

## 1. Cara menjalankan

Butuh **Python 3.10+** (dites dengan 3.13; aman untuk 3.14). Buka terminal **di folder proyek**, lalu jalankan satu per satu:

```bash
pip install -r requirements.txt   # sekali saja (Flask)
python -m tests.test_core         # 34/34 lulus
python -m tests.test_database     # 14/14 lulus
python -m tests.test_app          # 42/42 lulus
python -m database.seed           # buat database berisi data contoh
python app.py                     # jalankan web → buka http://127.0.0.1:5000
```

Demo logika tanpa web: `python demo.py`. Menu admin di terminal: `python -m database.kelola_akun`.

> Windows: jika `python` tidak dikenal, pakai `py`.

**Akun contoh** (password semua: `sportlink123`):

| Username | Coba ini |
|---|---|
| `budi` | Main Futsal **dan** Mobile Legends. Ada undangan dari Garuda FC di **Notifikasi**, chat belum dibaca dari Dimas, rekomendasi dari 2 olahraga |
| `raka` | Kapten Garuda FC: undang anggota, kelola jadwal/riwayat/lowongan, serahkan kapten. Ada permintaan teman dari Kevin |
| `fajar` | Kapten Phoenix Esports. Ada **lamaran** dari Nadia untuk posisi Roamer |
| `kevin` | Mengirim lomba yang menunggu persetujuan admin |
| `sinta` | Prestasi menunggu verifikasi admin |
| `admin` | Halaman **Admin**: verifikasi prestasi, setujui lomba, ubah role |
| `eo_garuda` | Penyelenggara: lomba langsung tayang, bisa ubah/hapus lombanya |

---

## 2. Struktur folder

```
├── app.py                  ← web Flask: pengaturan, filter template, beranda, error
├── config.py               ← pengaturan (nama web, zona waktu, bobot rekomendasi, SMTP)
├── .env.contoh             ← contoh file rahasia (salin menjadi .env)
├── demo.py                 ← demo logika di terminal (untuk presentasi)
├── core/                   ← LOGIKA PYTHON MURNI (tanpa web & database)
│   ├── konstanta.py        ← olahraga, posisi, level & RANK e-sport, saran kota
│   ├── validasi.py         ← pengecekan input, normalisasi kota
│   ├── models.py           ← class OOP: Pengguna, Atlet, ProfilOlahraga, Tim, Lowongan,
│   │                          Undangan, Lamaran, Turnamen, Review, Pertemanan, Pesan
│   ├── waktu.py            ← tanggal & jam WIB
│   ├── auth.py             ← hash password, validasi, usulan username, token reset
│   ├── google_oauth.py     ← login Google (urllib + json)
│   ├── kirim_email.py      ← kirim email lupa password (smtplib)
│   ├── pencarian.py        ← filter tim, lowongan, lomba
│   ├── rekomendasi.py      ← algoritma "Tim yang cocok untukmu"
│   ├── keanggotaan.py      ← aturan undangan tim & lamaran lowongan
│   ├── turnamen.py         ← status & countdown lomba, validasi lomba
│   ├── rating.py           ← rata-rata bintang & label kepercayaan
│   ├── verifikasi.py       ← upload bukti & alur verifikasi
│   ├── pertemanan.py       ← status teman, teman bersama (set), saran teman
│   ├── chat.py             ← aturan chat & ringkasan percakapan
│   └── format.py           ← rupiah, tanggal Indonesia, bintang
├── database/
│   ├── schema.sql          ← struktur tabel
│   ├── koneksi.py          ← koneksi, buat tabel, MIGRASI database lama
│   ├── query_pengguna.py   ← akun, profil multi-olahraga, prestasi, password, hapus akun
│   ├── query_tim.py        ← tim, anggota, jadwal, riwayat, lowongan (tambah/ubah/hapus)
│   ├── query_keanggotaan.py← undangan & lamaran
│   ├── query_turnamen.py   ← lomba (tambah/ubah/hapus/setujui)
│   ├── query_review.py     ← ulasan
│   ├── query_teman.py      ← pertemanan
│   ├── query_chat.py       ← pesan chat
│   ├── seed.py             ← data contoh
│   └── kelola_akun.py      ← menu terminal admin
├── routes/                 ← halaman web (Blueprint)
│   ├── bantuan.py          ← ambil_db, user login, decorator, CSRF, filter URL
│   ├── auth.py             ← daftar, masuk, Google, lupa password
│   ├── akun.py             ← ganti password, hubungkan Google, hapus akun
│   ├── profil.py           ← profil & olahraga, prestasi
│   ├── verifikasi.py       ← upload & lihat bukti prestasi
│   ├── tim.py              ← cari/buat/ubah/hapus tim, undangan, jadwal, riwayat, lowongan
│   ├── lowongan.py         ← daftar lowongan, lamaran, rekomendasi
│   ├── lomba.py            ← daftar/detail/tambah/ubah/hapus lomba
│   ├── review.py           ← ulasan tim & penyelenggara
│   ├── teman.py            ← pertemanan
│   ├── chat.py             ← chat antar teman
│   ├── notifikasi.py       ← undangan, lamaran, permintaan teman
│   └── admin.py            ← halaman admin
├── templates/              ← HTML (Jinja). Desain final: Anggota B
│   ├── base.html, beranda.html, error.html, notifikasi.html
│   ├── _komponen.html      ← macro: kartu, tombol teman/lamar, ulasan, grafik bintang
│   ├── auth/ akun/ profil/ tim/ lowongan/ lomba/ teman/ chat/ admin/
├── static/css/style.css
└── tests/                  ← test_core.py, test_database.py, test_app.py
```

**Alur data:** `routes/` → `database/` (ambil data, ubah jadi objek) → `core/` (aturan & perhitungan).

---

## 3. Fitur → file → konsep DDP 1

| Fitur | File utama | Konsep DDP 1 |
|---|---|---|
| Profil atlet (beberapa olahraga) | `models.py` (`Atlet`, `ProfilOlahraga`) | Class, **inheritance**, **polymorphism**, **komposisi**, `@property`, set |
| Cari tim & lowongan | `pencarian.py` | Parameter default, `for` + `continue`, set, `sorted` + `lambda` |
| Rank e-sport per game | `konstanta.py` | Dictionary bersarang, `list.index()` |
| Undangan & lamaran tim | `keanggotaan.py`, `models.Tim` | `raise ValueError`, set, method objek |
| Rekomendasi | `rekomendasi.py` | Algoritma skor, tuple, unpacking, slicing |
| Info & tambah/ubah lomba | `turnamen.py`, `query_turnamen.py` | Modul `datetime`, `if/elif` bertingkat |
| Halaman tim | `models.Tim` | List atribut, `sorted`, dictionary statistik |
| Verifikasi prestasi | `verifikasi.py` | **File handling**, `os.path`, `try/except` |
| Review/rating | `rating.py` | Rata-rata, dictionary penghitung |
| Pertemanan & saran | `pertemanan.py` | **Operasi set** `&` dan `|` |
| Chat | `chat.py`, `routes/chat.py` | Dictionary pengelompokan, slicing string, JSON |
| Login & akun | `auth.py`, `routes/bantuan.py` | `hashlib`, `secrets`, **decorator**, `while` |
| Lupa password | `auth.py`, `kirim_email.py` | Hash token, `smtplib`, `datetime` |
| Zona waktu WIB | `waktu.py` | `timezone`, `timedelta` |
| Migrasi database lama | `koneksi.py` | List of tuple, `try/except sqlite3.IntegrityError` |

---

## 4. Algoritma rekomendasi

| Kriteria | Poin |
|---|---|
| Syarat wajib: atlet memainkan olahraga tim, lowongan dibuka, tim belum penuh, belum anggota | jika gagal → 0 |
| Posisi atlet (di olahraga itu) = posisi yang dicari | +50 |
| Kota sama (e-sport otomatis, karena online) | +30 |
| Level/rank atlet ≥ syarat minimal | +20 (kurang 1 tingkat: +5) |

Atlet yang memainkan beberapa olahraga mendapat rekomendasi dari semua olahraganya. Skor ≥ 50 ditampilkan. Bobot: `config.BOBOT_REKOMENDASI`.

## 5. Status lomba

| Status | Kondisi (tanggal WIB) |
|---|---|
| Belum dibuka | hari ini < buka pendaftaran |
| Dibuka | pendaftaran berjalan |
| Segera ditutup | sisa ≤ 3 hari (`config.BATAS_SEGERA_DITUTUP`) |
| Ditutup | pendaftaran lewat, lomba belum mulai |
| Berlangsung | antara tanggal mulai dan selesai |
| Selesai | setelah tanggal selesai |

---

## 6. Aturan penting

**Akun**
- Semua pendaftar menjadi **atlet**. Role penyelenggara/admin diberikan admin (halaman Admin atau `kelola_akun`).
- Username tidak membedakan huruf besar/kecil: `Budi` dan `budi` dianggap sama.
- **Login Google tidak pernah ditautkan otomatis** ke akun yang emailnya sama (mencegah pengambilalihan akun). Penautan hanya dari halaman **Akun** setelah login.
- **Lupa password**: link berlaku 60 menit dan hanya sekali pakai. Tanpa SMTP di `.env`, link dicetak di terminal (mode development), tidak pernah ditampilkan di web.
- **Hapus akun** butuh password (atau username untuk akun Google). Kapten tim yang masih punya anggota harus menyerahkan kapten dulu.

**Tim**
- Anggota baru masuk lewat **undangan yang diterima** atau **lamaran yang diterima kapten**. Kapten tidak bisa memasukkan orang secara langsung.
- Lowongan otomatis ditutup jika jumlah pelamar yang diterima sudah terpenuhi.
- Kapten bisa mengubah/menghapus tim, jadwal, riwayat, dan lowongan, serta menyerahkan jabatan kapten.

**Lomba**
- Lomba dari atlet menunggu persetujuan admin. Jika diubah oleh pengirimnya, lomba dicek ulang.
- Pengirim lomba dan admin bisa mengubah/menghapus lomba.

**Chat** hanya bisa antar teman. Pesan baru muncul otomatis setiap 5 detik.

**Untuk Anggota B (template):** setiap `<form method="post">` wajib berisi `{{ csrf_input() }}`; form upload wajib `enctype="multipart/form-data"`. Variabel setiap template tertulis di komentar `{# ... #}` paling atas.

---

## 7. Konfigurasi opsional (`.env`)

Salin `.env.contoh` menjadi `.env`, lalu isi:

- `SPORTLINK_SECRET_KEY`: teks acak panjang (wajib saat deploy)
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`: login Google
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_PENGIRIM`: email lupa password

**Login Google:**
1. **console.cloud.google.com** → buat project → **OAuth consent screen** (External, tambahkan email anggota tim di *Test users*).
2. **Credentials → Create credentials → OAuth client ID** → *Web application*.
3. **Authorized redirect URIs**: `http://127.0.0.1:5000/masuk/google/kembali` (dan alamat PythonAnywhere saat deploy).
4. Isi Client ID & secret di `.env`, jalankan ulang `python app.py`, buka lewat `127.0.0.1` (bukan `localhost`).

> `.env` berisi rahasia dan tidak ikut ke GitHub. Bagikan lewat chat pribadi.

## 8. Database lama

Saat `python app.py` dijalankan, database lama diperbarui otomatis (`database/koneksi.py`): kolom & tabel baru ditambahkan, profil satu-olahraga dipindahkan ke tabel baru, dan level umum e-sport diubah menjadi rank. Untuk data contoh terbaru, jalankan `python -m database.seed` (database lama dihapus).

## 9. Menambah olahraga baru

Tambahkan satu entri di `core/konstanta.py`:

```python
"Sepak Bola": {"kategori": "Sport", "posisi": ["Kiper", "Bek", "Gelandang", "Penyerang"], "level": LEVEL},
```

## 10. Langkah berikutnya

1. Statistik dashboard admin (`core/statistik.py`) — Anggota C
2. Desain Tailwind (mobile-friendly) di semua template — Anggota B
3. Deploy ke PythonAnywhere — Anggota C
