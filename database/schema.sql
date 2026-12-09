-- ============================================================
-- schema.sql — Struktur tabel database SportLink (SQLite)
-- Tanggal disimpan sebagai TEXT berformat 'YYYY-MM-DD'.
-- Jika menambah kolom baru, daftarkan juga di KOLOM_TAMBAHAN
-- (database/koneksi.py) supaya database lama ikut diperbarui.
-- ============================================================

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    email         TEXT    NOT NULL UNIQUE,
    nama          TEXT    NOT NULL,
    password_hash TEXT    NOT NULL DEFAULT '',    -- kosong untuk akun Google
    role          TEXT    NOT NULL DEFAULT 'atlet',   -- atlet / penyelenggara / admin
    google_id     TEXT,                               -- diisi jika login dengan Google
    dibuat        TEXT    NOT NULL DEFAULT (date('now'))
);

-- Satu user punya maksimal satu profil atlet
CREATE TABLE IF NOT EXISTS profil_atlet (
    user_id   INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    olahraga  TEXT NOT NULL,
    posisi    TEXT NOT NULL,
    level     TEXT NOT NULL,
    kota      TEXT NOT NULL,
    bio       TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS prestasi (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    atlet_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    judul         TEXT    NOT NULL,
    tahun         INTEGER NOT NULL,
    deskripsi     TEXT    DEFAULT '',
    file_bukti    TEXT,
    status        TEXT    NOT NULL DEFAULT 'belum_diajukan',
    catatan_admin TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS tim (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nama          TEXT    NOT NULL,
    olahraga      TEXT    NOT NULL,
    kota          TEXT    NOT NULL,
    level         TEXT    NOT NULL,
    kapten_id     INTEGER NOT NULL REFERENCES users(id),
    deskripsi     TEXT    DEFAULT '',
    maks_anggota  INTEGER NOT NULL DEFAULT 10
);

CREATE TABLE IF NOT EXISTS anggota_tim (
    tim_id     INTEGER NOT NULL REFERENCES tim(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bergabung  TEXT    NOT NULL DEFAULT (date('now')),
    PRIMARY KEY (tim_id, user_id)
);

CREATE TABLE IF NOT EXISTS jadwal_latihan (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tim_id      INTEGER NOT NULL REFERENCES tim(id) ON DELETE CASCADE,
    hari        TEXT    NOT NULL,
    jam_mulai   TEXT    NOT NULL,
    jam_selesai TEXT    NOT NULL,
    lokasi      TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS pertandingan (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    tim_id      INTEGER NOT NULL REFERENCES tim(id) ON DELETE CASCADE,
    lawan       TEXT    NOT NULL,
    tanggal     TEXT    NOT NULL,
    skor_tim    INTEGER NOT NULL,
    skor_lawan  INTEGER NOT NULL,
    kompetisi   TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS lowongan (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    tim_id     INTEGER NOT NULL REFERENCES tim(id) ON DELETE CASCADE,
    posisi     TEXT    NOT NULL,
    level_min  TEXT    NOT NULL,
    jumlah     INTEGER NOT NULL DEFAULT 1,
    deskripsi  TEXT    DEFAULT '',
    status     TEXT    NOT NULL DEFAULT 'dibuka',
    dibuat     TEXT    NOT NULL DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS turnamen (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    nama             TEXT    NOT NULL,
    olahraga         TEXT    NOT NULL,
    penyelenggara_id INTEGER NOT NULL REFERENCES users(id),
    buka_daftar      TEXT    NOT NULL,
    tutup_daftar     TEXT    NOT NULL,
    tanggal_mulai    TEXT    NOT NULL,
    tanggal_selesai  TEXT    NOT NULL,
    online           INTEGER NOT NULL DEFAULT 0,   -- 0 = offline, 1 = online
    lokasi           TEXT    DEFAULT '',
    biaya            INTEGER NOT NULL DEFAULT 0,
    total_hadiah     INTEGER NOT NULL DEFAULT 0,
    link_daftar      TEXT    DEFAULT '',
    deskripsi        TEXT    DEFAULT '',
    -- Lomba dari atlet biasa harus disetujui admin dulu sebelum tampil
    status_persetujuan TEXT  NOT NULL DEFAULT 'disetujui',  -- menunggu / disetujui / ditolak
    catatan_admin      TEXT  DEFAULT ''
);

CREATE TABLE IF NOT EXISTS review (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    penulis_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_jenis  TEXT    NOT NULL,   -- 'tim' atau 'penyelenggara'
    target_id     INTEGER NOT NULL,
    bintang       INTEGER NOT NULL CHECK (bintang BETWEEN 1 AND 5),
    komentar      TEXT    DEFAULT '',
    dibuat        TEXT    NOT NULL DEFAULT (date('now')),
    UNIQUE (penulis_id, target_jenis, target_id)   -- 1 ulasan per target
);

-- Pertemanan dua arah: A mengirim permintaan ke B (menunggu),
-- lalu B menerima (diterima). Ditolak / dihapus = barisnya dihapus.
CREATE TABLE IF NOT EXISTS pertemanan (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    pengirim_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    penerima_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status       TEXT    NOT NULL DEFAULT 'menunggu',   -- menunggu / diterima
    dibuat       TEXT    NOT NULL DEFAULT (date('now')),
    UNIQUE (pengirim_id, penerima_id),
    CHECK (pengirim_id != penerima_id)
);
