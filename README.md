# SportLink — Backend (Tahap 1)

> Platform ala LinkedIn untuk olahraga & e-sport: cari tim, cari pemain, dan temukan lomba.
> **Nama aplikasi masih sementara.** Ganti di `config.py` → `NAMA_APLIKASI`.

Tahap ini berisi **seluruh logika backend dalam Python murni** + database SQLite.
Belum ada tampilan web — itu tahap berikutnya (Flask + HTML/Tailwind).

---

## 1. Cara menjalankan

Butuh **Python 3.10+** (sudah dites dengan 3.13; aman untuk 3.14). Tidak perlu `pip install` apa pun di tahap ini.

Buka terminal **di folder `sportlink/`**, lalu:

```bash
# 1) Jalankan semua tes (harus 19/19 dan 5/5 lulus)
python -m tests.test_core
python -m tests.test_database

# 2) Buat database berisi data contoh
python -m database.seed

# 3) Lihat demo semua fitur di terminal
python demo.py
```

> Windows: jika `python` tidak dikenal, coba `py` (contoh: `py demo.py`).

Semua akun contoh memakai password **`sportlink123`**, misalnya `budi`, `raka`, `fajar`, `admin`, `eo_garuda`.

---

## 2. Struktur folder

```
sportlink/
├── config.py               ← pengaturan (nama web, bobot rekomendasi, batas upload)
├── demo.py                 ← demo semua fitur di terminal (untuk presentasi)
├── core/                   ← LOGIKA PYTHON MURNI (tidak butuh web/database)
│   ├── konstanta.py        ← daftar olahraga, posisi, level, kota
│   ├── validasi.py         ← pengecekan input
│   ├── models.py           ← class OOP: Atlet, Tim, Lowongan, Turnamen, Review, ...
│   ├── auth.py             ← hash password & validasi registrasi
│   ├── pencarian.py        ← filter cari tim & lowongan
│   ├── rekomendasi.py      ← algoritma "Tim yang cocok untukmu"
│   ├── turnamen.py         ← status & countdown lomba, validasi tambah lomba
│   ├── rating.py           ← rata-rata bintang & label kepercayaan
│   ├── verifikasi.py       ← upload bukti & alur verifikasi admin
│   └── format.py           ← format rupiah, tanggal Indonesia, bintang
├── database/
│   ├── schema.sql          ← struktur tabel
│   ├── koneksi.py          ← buka koneksi & buat tabel
│   ├── query_pengguna.py   ← akun, profil, prestasi
│   ├── query_tim.py        ← tim, anggota, jadwal, riwayat, lowongan
│   ├── query_turnamen.py   ← tambah & ambil lomba
│   ├── query_review.py     ← ulasan
│   └── seed.py             ← data contoh
├── tests/
│   ├── test_core.py        ← 19 tes logika
│   └── test_database.py    ← 5 tes database
├── data/                   ← file sportlink.db (dibuat otomatis, jangan di-commit)
└── uploads/                ← file bukti prestasi (dibuat otomatis, jangan di-commit)
```

**Alur data:** `routes (nanti)` → `database/` (ambil data, ubah jadi objek) → `core/` (aturan & perhitungan).

---

## 3. Fitur → file → konsep DDP 1

| # | Fitur | File utama | Konsep DDP 1 yang ditunjukkan |
|---|---|---|---|
| 1 | Profil atlet | `models.py` (`Pengguna`, `Atlet`) | Class, `__init__`, **inheritance**, `super()`, `@property` |
| 2 | Cari tim | `pencarian.py` | Parameter default, `for` + `continue`, **set**, list comprehension |
| 3 | Lowongan pemain | `models.py` (`Lowongan`), `query_tim.py` | Objek di dalam objek (`lowongan.tim.kota`), dictionary cache |
| 4 | Info lomba | `turnamen.py` | **Modul `datetime`**, selisih tanggal, `if/elif` bertingkat |
| 5 | Tambah lomba | `turnamen.validasi_turnamen`, `query_turnamen.py` | Konversi tipe (str→date/int), list error, `try/except` |
| 6 | Halaman tim | `models.py` (`Tim`) | List atribut, `sorted` + `lambda`, slicing, dictionary statistik |
| 7 | Verifikasi prestasi | `verifikasi.py` | **File handling** (`open(..., "wb")`), `os.path`, `try/except OSError`, dictionary aturan status |
| 8 | Rekomendasi otomatis | `rekomendasi.py` | **Algoritma skor**, tuple, unpacking, `sort(key=...)` |
| 9 | Review/rating | `rating.py`, `query_review.py` | Rata-rata, pembagian aman, dictionary penghitung |
| – | Login | `auth.py`, `query_pengguna.py` | `hashlib`, string method, perulangan karakter |

---

## 4. Algoritma rekomendasi (untuk dijelaskan ke dosen)

Setiap lowongan diberi skor **0–100**:

| Kriteria | Poin |
|---|---|
| Syarat wajib: olahraga sama, lowongan dibuka, belum jadi anggota | jika gagal → 0 |
| Posisi atlet = posisi yang dicari | +50 |
| Kota sama (e-sport otomatis, karena online) | +30 |
| Level atlet ≥ level minimal | +20 (kurang 1 tingkat: +5) |

Lowongan dengan skor ≥ 50 diurutkan dari tertinggi. Bobot bisa diubah di `config.BOBOT_REKOMENDASI`.

## 5. Status lomba

| Status | Kondisi |
|---|---|
| Belum dibuka | hari ini < tanggal buka pendaftaran |
| Dibuka | pendaftaran berjalan |
| Segera ditutup | sisa ≤ 3 hari (atur di `config.BATAS_SEGERA_DITUTUP`) |
| Ditutup | pendaftaran lewat, lomba belum mulai |
| Berlangsung | antara tanggal mulai dan selesai |
| Selesai | setelah tanggal selesai |

Tombol **Daftar** hanya aktif saat status *Dibuka* atau *Segera ditutup*.

---

## 6. Menambah olahraga baru

Cukup tambahkan satu entri di `core/konstanta.py`:

```python
"Sepak Bola": {"kategori": "Sport", "posisi": ["Kiper", "Bek", "Gelandang", "Penyerang"]},
```

## 7. Menjalankan web (Flask)

```bash
pip install -r requirements.txt   # sekali saja, untuk install Flask
python -m tests.test_app          # cek server (3/3 lulus)
python app.py                     # jalankan server
```

Buka **http://127.0.0.1:5000** di browser. Tekan `Ctrl+C` di terminal untuk mematikan server.

| File | Isi |
|---|---|
| `app.py` | Membuat aplikasi Flask, koneksi database per request (`ambil_db()`), filter Jinja, halaman beranda & error |
| `templates/base.html` | Kerangka semua halaman (navbar, pesan flash, footer). Halaman lain memakai `{% extends "base.html" %}` |
| `templates/beranda.html` | Statistik + 3 lomba yang masih dibuka |
| `templates/error.html` | Halaman 404 / 413 / 500 |
| `static/css/style.css` | CSS tambahan di luar Tailwind |

**Filter yang bisa dipakai di semua template:**

| Di HTML | Hasil |
|---|---|
| `{{ 1500000 \| rupiah }}` | Rp1.500.000 (0 → Gratis) |
| `{{ tgl \| tanggal }}` | 20 Des 2026 |
| `{{ 4.3 \| bintang }}` | ★★★★☆ |
| `{{ lomba \| status_lomba }}` | Dibuka / Segera ditutup / ... |
| `{{ lomba \| countdown }}` | Sisa 2 hari pendaftaran |
| `{{ rentang_tanggal(mulai, selesai) }}` | 20-22 Des 2026 |
| `{{ nama_aplikasi }}`, `{{ tagline }}` | dari `config.py` |

## 8. Langkah berikutnya

1. Login, register, logout, session (`routes/auth.py`)
2. Route fitur: cari tim, lowongan, rekomendasi, lomba, halaman tim
3. Template HTML + Tailwind (mobile-friendly)
4. Upload file lewat form, halaman admin verifikasi
5. Deploy ke PythonAnywhere
