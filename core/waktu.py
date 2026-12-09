"""
core/waktu.py — Tanggal & jam menurut zona waktu Indonesia (WIB).

Server (misalnya PythonAnywhere) biasanya memakai jam UTC, yang 7 jam
di belakang WIB. Jika memakai date.today() langsung, status lomba baru
berganti pukul 07.00 WIB, bukan tengah malam. Semua kode memakai
fungsi di file ini supaya tanggalnya selalu WIB.

Konsep DDP 1:
- Modul datetime: timezone, timedelta, datetime.now(zona)
- Fungsi kecil yang dipakai di banyak tempat
"""

from datetime import datetime, timedelta, timezone

import config

# timezone(timedelta(hours=7)) = UTC+7 (WIB), tanpa library tambahan
ZONA = timezone(timedelta(hours=config.SELISIH_JAM_UTC))


def sekarang():
    """Tanggal + jam sekarang (WIB)."""
    return datetime.now(ZONA)


def hari_ini():
    """Tanggal hari ini (WIB)."""
    return sekarang().date()


def teks_sekarang():
    """Format untuk disimpan di database: '2026-12-03 13:45:10'."""
    return sekarang().strftime("%Y-%m-%d %H:%M:%S")
