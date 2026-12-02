"""
database/koneksi.py — Membuka koneksi SQLite dan membuat tabel.

Konsep DDP 1:
- Modul sqlite3 (bawaan Python)
- File handling: membaca file schema.sql dengan open(..., "r")
- with-statement
"""

import os
import sqlite3

import config

LOKASI_SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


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


def inisialisasi(kon):
    """Membuat semua tabel dari schema.sql (aman dijalankan berulang
    karena memakai CREATE TABLE IF NOT EXISTS)."""
    with open(LOKASI_SCHEMA, "r", encoding="utf-8") as f:
        kon.executescript(f.read())
    kon.commit()
