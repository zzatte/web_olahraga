# SportLink

> Platform ala LinkedIn untuk olahraga & e-sport: cari tim, cari pemain, dan temukan lomba.
> **Nama aplikasi masih sementara.** Ganti di `config.py` → `NAMA_APLIKASI`.

Isi saat ini: logika backend dalam Python murni, database SQLite, dan web Flask
dengan akun (username/Google), profil atlet, cari tim, halaman tim, lowongan,
rekomendasi, info lomba, dan pertemanan. Upload bukti prestasi, halaman admin, dan form
review menyusul.

---

## 1. Cara menjalankan

Butuh **Python 3.10+** (sudah dites dengan 3.13; aman untuk 3.14). Satu-satunya library tambahan adalah Flask (`pip install -r requirements.txt`).

Buka terminal **di folder `sportlink/`**, lalu:

```bash
# 1) Jalankan semua tes (harus 27/27, 10/10, dan 31/31 lulus)
python -m tests.test_core
python -m tests.test_database
python -m tests.test_app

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
├── app.py                  ← web Flask: pengaturan, filter template, beranda, error
├── config.py               ← pengaturan (nama web, bobot rekomendasi, batas upload)
├── .env.contoh             ← contoh file rahasia (salin menjadi .env)
├── demo.py                 ← demo semua fitur di terminal (untuk presentasi)
├── core/                   ← LOGIKA PYTHON MURNI (tidak butuh web/database)
│   ├── konstanta.py        ← daftar olahraga, posisi, level, kota
│   ├── validasi.py         ← pengecekan input
│   ├── models.py           ← class OOP: Atlet, Tim, Lowongan, Turnamen, Review, ...
│   ├── auth.py             ← hash password, validasi registrasi, usulan username
│   ├── google_oauth.py     ← login dengan Google (urllib + json)
│   ├── pencarian.py        ← filter cari tim & lowongan
│   ├── rekomendasi.py      ← algoritma "Tim yang cocok untukmu"
│   ├── turnamen.py         ← status & countdown lomba, validasi tambah lomba
│   ├── rating.py           ← rata-rata bintang & label kepercayaan
│   ├── pertemanan.py       ← status teman, teman bersama (set), saran teman
│   ├── verifikasi.py       ← upload bukti & alur verifikasi admin
│   └── format.py           ← format rupiah, tanggal Indonesia, bintang
├── database/
│   ├── schema.sql          ← struktur tabel
│   ├── koneksi.py          ← buka koneksi & buat tabel
│   ├── query_pengguna.py   ← akun, profil, prestasi
│   ├── query_tim.py        ← tim, anggota, jadwal, riwayat, lowongan
│   ├── query_turnamen.py   ← tambah, ambil, & setujui lomba
│   ├── query_review.py     ← ulasan
│   ├── query_teman.py      ← kirim/terima/tolak/hapus teman
│   ├── seed.py             ← data contoh
│   └── kelola_akun.py      ← menu terminal admin (role, setujui lomba)
├── routes/                 ← halaman web (Blueprint)
│   ├── bantuan.py          ← ambil_db, user login, login_required, CSRF
│   ├── auth.py             ← daftar, masuk, keluar, Google
│   ├── profil.py           ← edit profil, profil publik, prestasi
│   ├── tim.py              ← cari tim, buat tim, halaman tim, aksi kapten
│   ├── lowongan.py         ← daftar lowongan, rekomendasi
│   ├── lomba.py            ← daftar, detail, & tambah lomba
│   └── teman.py            ← halaman teman & tombol pertemanan
├── templates/              ← HTML (Jinja). Desain final: Anggota B
│   ├── base.html, beranda.html, error.html
│   ├── _komponen.html      ← macro: kartu tim/lowongan/lomba, dropdown, rating
│   ├── auth/               ← masuk, daftar, daftar_google
│   ├── profil/             ← edit, publik
│   ├── tim/                ← cari, buat, detail
│   ├── lowongan/           ← daftar, rekomendasi
│   ├── lomba/              ← daftar, detail, tambah
│   └── teman/              ← daftar (teman, permintaan, saran)
├── static/css/style.css
├── tests/
│   ├── test_core.py        ← 27 tes logika
│   ├── test_database.py    ← 10 tes database
│   └── test_app.py         ← 31 tes halaman web
├── data/                   ← file sportlink.db (dibuat otomatis, jangan di-commit)
└── uploads/                ← file bukti prestasi (dibuat otomatis, jangan di-commit)
```

**Alur data:** `routes/` → `database/` (ambil data, ubah jadi objek) → `core/` (aturan & perhitungan).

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
| – | Pertemanan | `core/pertemanan.py`, `database/query_teman.py` | **Set & operasi set** (`&` teman bersama, `|` gabungan), set comprehension, dictionary berisi fungsi |
| – | Login & akun | `core/auth.py`, `core/google_oauth.py`, `routes/bantuan.py`, `routes/auth.py` | `hashlib`, perulangan `while`, **decorator** (`login_required`), lambda sebagai argumen, `urllib` + `json` |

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
python -m tests.test_app          # cek halaman web (31/31 lulus)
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

## 8. Akun & login

**Aturan:**
- Semua yang mendaftar otomatis menjadi **atlet**. Role **penyelenggara** dan **admin** diberikan lewat `python -m database.kelola_akun`.
- Masuk dengan **username + password**, atau **Masuk dengan Google**. Akun Google baru tetap memilih username.
- Jika email Google sama dengan akun yang sudah ada, keduanya otomatis ditautkan.
- **Ingat saya** → tetap login 30 hari (atur di `config.LAMA_INGAT_SAYA`).
- Profil boleh kosong; navbar menampilkan pengingat "Lengkapi profil".
- Lomba yang dikirim **atlet** berstatus *menunggu* dan baru tampil setelah disetujui admin. Lomba dari penyelenggara/admin langsung tampil.

| Halaman | Keterangan |
|---|---|
| `/daftar` | Form daftar (nama, username, email, password) |
| `/masuk` | Form masuk + "Ingat saya" + tombol Google |
| `/keluar` | Keluar (POST) |
| `/profil/edit` | Isi/ubah profil (wajib login) |
| `/atlet/<username>` | Profil publik: data, badge, prestasi, tim |

**Menu admin di terminal:**
```bash
python -m database.kelola_akun
```
Isinya: lihat pengguna, ubah role, buat admin, lihat & setujui/tolak lomba kiriman atlet.

**Untuk Anggota B (template):**
- Setiap `<form method="post">` **wajib** berisi `{{ csrf_input() }}`, kalau tidak hasilnya error 400.
- Variabel yang dikirim ke setiap template ditulis di komentar `{# ... #}` di bagian atas file template.
- `user_aktif` tersedia di semua template (`None` jika belum login).

### Login dengan Google (opsional)

Tanpa langkah ini, web tetap jalan dan tombol Google disembunyikan.

1. Buka **console.cloud.google.com** → buat project baru.
2. **APIs & Services → OAuth consent screen** → pilih *External* → isi nama aplikasi & email → di bagian **Test users**, tambahkan email Google setiap anggota tim.
3. **APIs & Services → Credentials → Create credentials → OAuth client ID** → *Web application*.
4. Di **Authorized redirect URIs**, tambahkan persis: `http://127.0.0.1:5000/masuk/google/kembali`
5. Salin **Client ID** dan **Client secret**.
6. Di folder proyek, salin `.env.contoh` menjadi `.env`, lalu isi:
   ```
   GOOGLE_CLIENT_ID=xxxx.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=xxxx
   ```
7. Jalankan ulang `python app.py`, lalu buka web lewat **http://127.0.0.1:5000** (bukan `localhost`, karena alamatnya harus sama persis dengan langkah 4).

> File `.env` berisi rahasia dan tidak ikut ke GitHub. Bagikan isinya ke anggota tim lewat chat pribadi, bukan di repo.

### Database lama

Kolom baru otomatis ditambahkan ke database lama saat `python app.py` dijalankan (lihat `KOLOM_TAMBAHAN` di `database/koneksi.py`). Jika ingin data contoh terbaru, jalankan lagi `python -m database.seed` (database lama dihapus).

## 9. Halaman fitur

| Halaman | Isi | Fungsi Python yang dipakai |
|---|---|---|
| `/tim` | Cari tim: filter olahraga, kategori, kota, level minimal, posisi yang dicari, kata kunci | `pencarian.filter_tim`, `cari_kata_kunci` |
| `/tim/buat` | Buat tim (wajib punya profil; olahraga mengikuti profil, pembuat jadi kapten) | `query_tim.buat_tim`, `Tim.tambah_anggota` |
| `/tim/<id>` | Anggota, jadwal latihan, statistik & riwayat pertandingan, lowongan, rating | `Tim.statistik`, `jadwal_terurut`, `riwayat_terbaru`, `rating.ringkasan_rating` |
| ↳ khusus kapten | Tambah/keluarkan anggota, tambah jadwal, catat pertandingan, pasang/tutup lowongan, **atlet yang cocok** per lowongan | `rekomendasi.rekomendasi_atlet` |
| `/lowongan` | Lowongan terbuka + filter; jika punya profil muncul badge "Cocok xx%" | `pencarian.filter_lowongan`, `rekomendasi.hitung_skor` |
| `/rekomendasi` | "Tim yang cocok untukmu" + alasannya. Tanpa profil: "Belum ada rekomendasi" | `rekomendasi.rekomendasi_tim` |
| `/lomba` | Daftar lomba: filter olahraga, kategori, status (belum selesai / dibuka / selesai) | `pencarian.filter_turnamen` |
| `/lomba/<id>` | Detail lomba, countdown, tombol **Daftar** (aktif hanya saat pendaftaran dibuka), rating penyelenggara | `turnamen.status_pendaftaran`, `bisa_daftar` |
| `/lomba/tambah` | Form tambah lomba (tanggal registrasi & pelaksanaan, biaya, hadiah, link) | `query_turnamen.tambah_turnamen`, `turnamen.validasi_turnamen` |

Aturan keamanan yang sudah diterapkan: aksi kapten ditolak (403) untuk non-kapten, link pendaftaran wajib `http(s)://`, lomba yang belum disetujui tidak bisa dibuka orang lain (404), dan riwayat pertandingan tidak boleh bertanggal di masa depan.

## 10. Pertemanan

Model **dua arah** (seperti "Connect" di LinkedIn): A mengirim permintaan → B menerima → keduanya berteman.

| Halaman / aksi | Keterangan |
|---|---|
| `/teman` | Daftar teman, permintaan masuk, permintaan terkirim, **Orang yang mungkin kamu kenal** |
| Tombol di `/atlet/<username>` | *+ Tambah teman* → *Menunggu · Batalkan* → (penerima: *Terima / Tolak*) → *✓ Teman* |
| Navbar | Link **Teman** dengan badge merah jumlah permintaan baru |

**Aturan:**
- Daftar teman dan tombol pertemanan **hanya terlihat oleh user yang sudah login**.
- Tidak bisa menambah diri sendiri atau mengirim permintaan dua kali.
- Jika A dan B saling mengirim permintaan, keduanya otomatis berteman.

**Saran teman** (`core/pertemanan.py`, bobot di `BOBOT_SARAN`):

| Kriteria | Poin |
|---|---|
| Setiap teman bersama (dihitung dengan irisan set `teman_a & teman_b`) | +10 (maks. 40) |
| Satu tim | +30 |
| Olahraga sama | +20 |
| Kota sama | +15 |

Orang yang sudah berteman atau sedang menunggu tidak disarankan. Maksimal 5 orang, urut skor tertinggi.

Data contoh: `raka` punya 2 teman dan 1 permintaan masuk (dari `kevin`); `budi` mendapat saran `raka` karena teman bersama `dimas`.

## 11. Langkah berikutnya

1. Upload bukti prestasi & halaman admin (verifikasi prestasi, setujui lomba, ubah role) — Anggota C
2. Form review/rating tim & penyelenggara — Anggota C
3. Desain Tailwind (mobile-friendly) di semua template — Anggota B
4. Deploy ke PythonAnywhere
