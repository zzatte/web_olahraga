"""
core/validasi.py — Fungsi-fungsi pengecekan input.

Setiap fungsi melempar ValueError dengan pesan yang jelas jika input
salah. Pesan ini nantinya ditampilkan ke user di halaman web.

Konsep DDP 1:
- Fungsi dengan parameter
- Percabangan if/elif/else
- Exception: raise ValueError
- Method string: strip(), isdigit(), dll.
"""

from core import konstanta


def wajib_diisi(nilai, nama_field):
    """Memastikan teks tidak kosong. Mengembalikan teks yang sudah di-strip."""
    # strip() membuang spasi di awal & akhir: "  Budi " -> "Budi"
    if nilai is None or str(nilai).strip() == "":
        raise ValueError(f"{nama_field} wajib diisi.")
    return str(nilai).strip()


def panjang_teks(nilai, nama_field, minimal=0, maksimal=500):
    """Memastikan panjang teks berada di antara minimal dan maksimal."""
    panjang = len(nilai)
    if panjang < minimal:
        raise ValueError(f"{nama_field} minimal {minimal} karakter.")
    if panjang > maksimal:
        raise ValueError(f"{nama_field} maksimal {maksimal} karakter.")
    return nilai


def harus_salah_satu(nilai, pilihan, nama_field):
    """Memastikan nilai termasuk dalam daftar pilihan (untuk dropdown)."""
    # Operator `in` mengecek keanggotaan di list
    if nilai not in pilihan:
        raise ValueError(f"{nama_field} '{nilai}' tidak valid.")
    return nilai


def validasi_olahraga(olahraga):
    """Olahraga harus ada di konstanta.OLAHRAGA."""
    return harus_salah_satu(olahraga, list(konstanta.OLAHRAGA), "Olahraga")


def validasi_posisi(olahraga, posisi):
    """Posisi harus sesuai dengan olahraganya.

    Contoh salah: olahraga "Futsal" tapi posisi "Jungler".
    """
    posisi_valid = konstanta.daftar_posisi(olahraga)
    if posisi not in posisi_valid:
        raise ValueError(
            f"Posisi '{posisi}' tidak ada di {olahraga}. "
            f"Pilihan: {', '.join(posisi_valid)}"
        )
    return posisi


def validasi_level(level, olahraga=None):
    """Level harus sesuai olahraganya: e-sport memakai rank game.

    Contoh salah: olahraga "Mobile Legends" tapi level "Mahir".
    """
    pilihan = konstanta.daftar_level(olahraga)
    if level not in pilihan:
        nama = f"Rank {olahraga}" if konstanta.apakah_esport(olahraga) else "Level"
        raise ValueError(f"{nama} '{level}' tidak valid. Pilihan: {', '.join(pilihan)}")
    return level


def normalisasi_kota(kota):
    """Kota boleh diketik bebas, lalu dirapikan supaya filter tetap akurat.

    "  jakarta   SELATAN " -> "Jakarta Selatan"
    - split() tanpa argumen memecah di spasi dan membuang spasi berlebih
    - title() membuat huruf pertama setiap kata menjadi kapital
    """
    kota = " ".join(str(kota or "").split()).title()
    if not (2 <= len(kota) <= 40):
        raise ValueError("Kota harus 2-40 karakter.")
    # Hanya huruf, spasi, titik, dan tanda hubung (contoh: "Pangkal Pinang")
    for karakter in kota:
        if not (karakter.isalpha() or karakter in " .-"):
            raise ValueError("Kota hanya boleh berisi huruf, spasi, titik, atau tanda hubung.")
    return kota


def validasi_kota(kota):
    """Nama lama, dipertahankan supaya kode lain tetap jalan."""
    return normalisasi_kota(kota)


def validasi_link(link, nama_field="Link"):
    """Link boleh kosong; jika diisi harus diawali http:// atau https://.

    Penting untuk keamanan: link seperti "javascript:..." bisa
    menjalankan kode berbahaya saat diklik.
    """
    link = (link or "").strip()
    if link and not link.lower().startswith(("http://", "https://")):
        raise ValueError(f"{nama_field} harus diawali http:// atau https://")
    return link


def angka_bulat(nilai, nama_field, minimal=None, maksimal=None):
    """Mengubah input menjadi int dan mengecek batasnya.

    Input dari form web selalu berupa string, misalnya "150000",
    jadi perlu diubah dulu dengan int().
    """
    try:
        angka = int(nilai)
    except (TypeError, ValueError):
        # Error handling: ubah error teknis menjadi pesan yang ramah
        raise ValueError(f"{nama_field} harus berupa angka bulat.")

    if minimal is not None and angka < minimal:
        raise ValueError(f"{nama_field} tidak boleh kurang dari {minimal}.")
    if maksimal is not None and angka > maksimal:
        raise ValueError(f"{nama_field} tidak boleh lebih dari {maksimal}.")
    return angka
