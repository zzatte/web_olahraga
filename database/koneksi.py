"""
database/koneksi.py — Membuka koneksi SQLite, membuat tabel, dan
memperbarui (migrasi) database versi lama tanpa menghapus datanya.

Konsep DDP 1:
- Modul sqlite3 (bawaan Python)
- File handling: membaca file schema.sql dengan open(..., "r")
- List of tuple + perulangan untuk migrasi
- try/except sqlite3.IntegrityError
"""

import os
import sqlite3

import config
from core import konstanta

LOKASI_SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

# Kolom yang ditambahkan SETELAH versi pertama database.
# Format: (nama_tabel, nama_kolom, definisi_kolom)
KOLOM_TAMBAHAN = [
    ("users", "google_id", "TEXT"),
    ("turnamen", "status_persetujuan", "TEXT NOT NULL DEFAULT 'disetujui'"),
    ("turnamen", "catatan_admin", "TEXT DEFAULT ''"),
]

# Index: mempercepat pencarian & menjamin nilai unik.
# COLLATE NOCASE = "Budi" dan "budi" dianggap SAMA, jadi tidak bisa
# dipakai untuk membuat akun kembar (menyamar).
INDEX = [
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google ON users(google_id)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_nocase ON users(username COLLATE NOCASE)",
    "CREATE INDEX IF NOT EXISTS idx_pesan_penerima ON pesan(penerima_id, dibaca)",
]


def buka_koneksi(lokasi=None):
    """Membuka koneksi ke file database.
    lokasi=":memory:" -> database sementara di RAM (untuk testing)."""
    lokasi = lokasi or config.LOKASI_DATABASE
    if lokasi != ":memory:":
        os.makedirs(os.path.dirname(lokasi), exist_ok=True)

    kon = sqlite3.connect(lokasi)
    kon.row_factory = sqlite3.Row          # baris bisa diakses seperti dictionary
    kon.execute("PRAGMA foreign_keys = ON")
    return kon


def daftar_kolom(kon, tabel):
    """List nama kolom sebuah tabel ([] jika tabel belum ada)."""
    return [baris["name"] for baris in kon.execute(f"PRAGMA table_info({tabel})")]


def inisialisasi(kon):
    """Membuat semua tabel dan memperbarui database lama.
    Aman dijalankan berulang kali."""
    # 1) Profil versi lama (satu olahraga per atlet) disingkirkan dulu
    profil_lama = "olahraga" in daftar_kolom(kon, "profil_atlet")
    if profil_lama:
        kon.execute("ALTER TABLE profil_atlet RENAME TO profil_atlet_lama")

    # 2) Buat tabel yang belum ada
    with open(LOKASI_SCHEMA, "r", encoding="utf-8") as f:
        kon.executescript(f.read())

    # 3) Tambah kolom baru ke tabel lama
    for tabel, kolom, definisi in KOLOM_TAMBAHAN:
        if kolom not in daftar_kolom(kon, tabel):
            kon.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom} {definisi}")

    # 4) Pindahkan data profil lama ke tabel baru
    if profil_lama:
        _pindahkan_profil_lama(kon)

    # 5) Level umum lama di e-sport -> rank game
    _ubah_level_esport_lama(kon)

    # 6) Index
    for perintah in INDEX:
        try:
            kon.execute(perintah)
        except sqlite3.IntegrityError:
            # Misalnya ada username kembar "Budi" & "budi" dari versi lama
            print(f"Peringatan: index tidak bisa dibuat karena ada data kembar: {perintah}")
    kon.commit()


def _pindahkan_profil_lama(kon):
    for b in kon.execute("SELECT * FROM profil_atlet_lama").fetchall():
        kon.execute("INSERT OR IGNORE INTO profil_atlet (user_id, kota, bio) VALUES (?, ?, ?)",
                    (b["user_id"], b["kota"], b["bio"] or ""))
        kon.execute("INSERT OR IGNORE INTO profil_olahraga (user_id, olahraga, posisi, level, utama) "
                    "VALUES (?, ?, ?, ?, 1)", (b["user_id"], b["olahraga"], b["posisi"], b["level"]))
    kon.execute("DROP TABLE profil_atlet_lama")


def konversi_level_umum(level, olahraga):
    """'Pemula'..'Pro' -> rank e-sport dengan posisi yang sebanding.
    Contoh: 'Pro' di Mobile Legends -> 'Mythical Glory' (rank tertinggi)."""
    rank = konstanta.daftar_level(olahraga)
    if level not in konstanta.LEVEL or level in rank:
        return level
    posisi = konstanta.LEVEL.index(level) / (len(konstanta.LEVEL) - 1)   # 0.0 .. 1.0
    return rank[round(posisi * (len(rank) - 1))]


def _ubah_level_esport_lama(kon):
    esport = konstanta.daftar_olahraga("E-Sport")
    tanda_tanya = ", ".join("?" for _ in esport)
    for tabel, kolom in (("profil_olahraga", "level"), ("tim", "level")):
        for b in kon.execute(f"SELECT rowid AS rid, olahraga, {kolom} FROM {tabel} "
                             f"WHERE olahraga IN ({tanda_tanya})", esport).fetchall():
            baru = konversi_level_umum(b[kolom], b["olahraga"])
            if baru != b[kolom]:
                kon.execute(f"UPDATE {tabel} SET {kolom} = ? WHERE rowid = ?", (baru, b["rid"]))
    for b in kon.execute(f"SELECT l.id, l.level_min, t.olahraga FROM lowongan l "
                         f"JOIN tim t ON t.id = l.tim_id WHERE t.olahraga IN ({tanda_tanya})",
                         esport).fetchall():
        baru = konversi_level_umum(b["level_min"], b["olahraga"])
        if baru != b["level_min"]:
            kon.execute("UPDATE lowongan SET level_min = ? WHERE id = ?", (baru, b["id"]))
