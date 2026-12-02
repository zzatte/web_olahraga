"""
tests/test_app.py — Mengecek bahwa server Flask berjalan.

Memakai "test client" bawaan Flask: seolah-olah membuka halaman di
browser, tapi tanpa menjalankan server sungguhan.

Jalankan dari folder proyek:
    python -m tests.test_app
"""

from datetime import date

import app as aplikasi
from tests.test_core import jalankan_semua

klien = aplikasi.app.test_client()


def test_beranda_terbuka():
    respons = klien.get("/")
    assert respons.status_code == 200
    assert aplikasi.config.NAMA_APLIKASI in respons.get_data(as_text=True)


def test_halaman_tidak_ada():
    assert klien.get("/halaman-yang-tidak-ada").status_code == 404


def test_filter_terdaftar():
    filters = aplikasi.app.jinja_env.filters
    for nama in ("rupiah", "tanggal", "bintang", "status_lomba", "countdown"):
        assert nama in filters, f"filter {nama} belum terdaftar"

    # Render potongan template untuk memastikan filter benar-benar jalan
    with aplikasi.app.app_context():
        teks = aplikasi.app.jinja_env.from_string(
            "{{ 1500000 | rupiah }}|{{ tgl | tanggal }}|{{ 4.3 | bintang }}"
        ).render(tgl=date(2026, 12, 20))
    assert teks == "Rp1.500.000|20 Des 2026|★★★★☆"


if __name__ == "__main__":
    print("Menjalankan tes Flask ...\n")
    raise SystemExit(1 if jalankan_semua(globals()) else 0)
