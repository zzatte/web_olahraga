"""
database/koneksi.py — Membuka koneksi SQLite dan membuat tabel.

Konsep DDP 1:
- Modul sqlite3 (bawaan Python)
- File handling: membaca file schema.sql dengan open(..., "r")
- List of tuple + perulangan untuk "migrasi" (menambah kolom baru
  ke database lama tanpa menghapus datanya)
"""

import os
import sqlite3

import config

LOKASI_SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

# Kolom yang ditambahkan SETELAH versi pertama database.
# Format: (nama_tabel, nama_kolom, definisi_kolom)
# Database lama yang belum punya kolom ini akan otomatis ditambahkan.
KOLOM_TAMBAHAN = [
    ("users", "google_id", "TEXT"),
    ("turnamen", "status_persetujuan", "TEXT NOT NULL DEFAULT 'disetujui'"),
    ("turnamen", "catatan_admin", "TEXT DEFAULT ''"),
]

# Index: mempercepat pencarian & menjamin nilai unik
INDEX = [
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google ON users(google_id)",
]


def buka_koneksi(lokasi=None):
    """Membuka koneksi ke file database.

    lokasi=":memory:" -> database sementara di RAM (untuk testing).
    """
    lokasi = lokasi or config.LOKASI_DATABASE
    if lokasi != ":memory:":
        os.makedirs(os.path.dirname(lokasi), exist_ok=True)

    kon = sqlite3.connect(lokasi)
    # Row factory: hasil query bisa diakses seperti dictionary,
    # contoh baris["nama"] alih-alih baris[2]
    kon.row_factory = sqlite3.Row
    # Aktifkan aturan relasi antar tabel (REFERENCES ...)
    kon.execute("PRAGMA foreign_keys = ON")
    return kon


def daftar_kolom(kon, tabel):
    """Mengembalikan list nama kolom sebuah tabel."""
    return [baris["name"] for baris in kon.execute(f"PRAGMA table_info({tabel})")]


def inisialisasi(kon):
    """Membuat semua tabel, menambah kolom baru, dan membuat index.

    Aman dijalankan berulang kali:
    - CREATE TABLE IF NOT EXISTS tidak membuat tabel dua kali
    - kolom hanya ditambah jika belum ada
    """
    with open(LOKASI_SCHEMA, "r", encoding="utf-8") as f:
        kon.executescript(f.read())

    for tabel, kolom, definisi in KOLOM_TAMBAHAN:
        if kolom not in daftar_kolom(kon, tabel):
            kon.execute(f"ALTER TABLE {tabel} ADD COLUMN {kolom} {definisi}")

    for perintah in INDEX:
        kon.execute(perintah)
    kon.commit()
