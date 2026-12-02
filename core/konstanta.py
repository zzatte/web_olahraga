"""
core/konstanta.py — Data tetap: cabang olahraga, posisi, level, kota, role.

Konsep DDP 1:
- Dictionary bersarang (dictionary yang nilainya dictionary/list)
- List dan urutan (index) list
- Fungsi sederhana untuk membaca data
"""

# ---------------------------------------------------------------
# Daftar olahraga & game.
# Struktur: { nama_olahraga: {"kategori": ..., "posisi": [...]} }
# Untuk menambah olahraga baru, cukup tambahkan satu entri di sini.
# ---------------------------------------------------------------
OLAHRAGA = {
    # ---- Sport ----
    "Futsal": {
        "kategori": "Sport",
        "posisi": ["Kiper", "Anchor", "Flank", "Pivot"],
    },
    "Basket": {
        "kategori": "Sport",
        "posisi": ["PG", "SG", "SF", "PF", "C"],
    },
    "Voli": {
        "kategori": "Sport",
        "posisi": ["Setter", "Spiker", "Libero"],
    },
    "Badminton": {
        "kategori": "Sport",
        "posisi": ["Tunggal", "Ganda"],
    },
    # ---- E-Sport ----
    "Mobile Legends": {
        "kategori": "E-Sport",
        "posisi": ["Gold Lane", "EXP Lane", "Mid", "Jungler", "Roamer"],
    },
    "Valorant": {
        "kategori": "E-Sport",
        "posisi": ["Duelist", "Controller", "Initiator", "Sentinel"],
    },
    "PUBG Mobile": {
        "kategori": "E-Sport",
        "posisi": ["Rusher", "Sniper", "Support", "IGL"],
    },
}

KATEGORI = ["Sport", "E-Sport"]

# ---------------------------------------------------------------
# Level. URUTAN PENTING: index 0 = paling rendah, index 3 = paling tinggi.
# Index ini dipakai untuk membandingkan level (lihat indeks_level).
# ---------------------------------------------------------------
LEVEL = ["Pemula", "Menengah", "Mahir", "Pro"]

# ---------------------------------------------------------------
# Daftar kota (dipilih dari dropdown supaya filter akurat).
# ---------------------------------------------------------------
KOTA = [
    "Jakarta Pusat", "Jakarta Utara", "Jakarta Barat",
    "Jakarta Selatan", "Jakarta Timur",
    "Bogor", "Depok", "Tangerang", "Tangerang Selatan", "Bekasi",
    "Bandung", "Semarang", "Yogyakarta", "Surabaya", "Malang",
    "Medan", "Palembang", "Makassar", "Denpasar", "Balikpapan",
]

# ---------------------------------------------------------------
# Role pengguna dan hak aksesnya.
# ---------------------------------------------------------------
ROLE = ["atlet", "penyelenggara", "admin"]

# Hari dalam seminggu, dipakai untuk mengurutkan jadwal latihan.
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


# ===============================================================
# Fungsi bantu
# ===============================================================

def daftar_olahraga(kategori=None):
    """Mengembalikan list nama olahraga, bisa difilter per kategori.

    Contoh: daftar_olahraga("E-Sport") -> ["Mobile Legends", "Valorant", ...]
    """
    # List comprehension: membuat list baru dengan syarat tertentu
    return [
        nama for nama, info in OLAHRAGA.items()
        if kategori is None or info["kategori"] == kategori
    ]


def daftar_posisi(olahraga):
    """Mengembalikan list posisi untuk satu olahraga.

    Jika olahraga tidak dikenal, kembalikan list kosong (bukan error).
    """
    # dict.get(kunci, default) -> aman jika kunci tidak ada
    info = OLAHRAGA.get(olahraga, {})
    return info.get("posisi", [])


def kategori_olahraga(olahraga):
    """Mengembalikan "Sport" atau "E-Sport" untuk sebuah olahraga."""
    return OLAHRAGA.get(olahraga, {}).get("kategori", "")


def apakah_esport(olahraga):
    """True jika olahraga termasuk e-sport (dimainkan online)."""
    return kategori_olahraga(olahraga) == "E-Sport"


def indeks_level(level):
    """Mengubah nama level menjadi angka supaya bisa dibandingkan.

    Contoh: "Pemula" -> 0, "Pro" -> 3.
    Melempar ValueError jika level tidak dikenal.
    """
    if level not in LEVEL:
        raise ValueError(f"Level '{level}' tidak dikenal. Pilihan: {LEVEL}")
    return LEVEL.index(level)
