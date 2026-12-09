"""
core/konstanta.py — Data tetap: cabang olahraga, posisi, level/rank, kota, role.

Konsep DDP 1:
- Dictionary bersarang (dictionary yang nilainya dictionary/list)
- List dan urutan (index) list
- Fungsi sederhana untuk membaca data
"""

# ---------------------------------------------------------------
# Level umum untuk olahraga fisik. URUTAN PENTING: index 0 = terendah.
# ---------------------------------------------------------------
LEVEL = ["Pemula", "Menengah", "Mahir", "Pro"]

# ---------------------------------------------------------------
# Daftar olahraga & game.
# Struktur: { nama: {"kategori": ..., "posisi": [...], "level": [...]} }
# E-sport memakai RANK game masing-masing, urut dari terendah.
# Untuk menambah olahraga baru, cukup tambahkan satu entri di sini.
# ---------------------------------------------------------------
OLAHRAGA = {
    # ---- Sport ----
    "Futsal": {
        "kategori": "Sport",
        "posisi": ["Kiper", "Anchor", "Flank", "Pivot"],
        "level": LEVEL,
    },
    "Basket": {
        "kategori": "Sport",
        "posisi": ["PG", "SG", "SF", "PF", "C"],
        "level": LEVEL,
    },
    "Voli": {
        "kategori": "Sport",
        "posisi": ["Setter", "Spiker", "Libero"],
        "level": LEVEL,
    },
    "Badminton": {
        "kategori": "Sport",
        "posisi": ["Tunggal", "Ganda"],
        "level": LEVEL,
    },
    # ---- E-Sport ----
    "Mobile Legends": {
        "kategori": "E-Sport",
        "posisi": ["Gold Lane", "EXP Lane", "Mid", "Jungler", "Roamer"],
        "level": ["Warrior", "Elite", "Master", "Grandmaster", "Epic",
                  "Legend", "Mythic", "Mythical Glory"],
    },
    "Valorant": {
        "kategori": "E-Sport",
        "posisi": ["Duelist", "Controller", "Initiator", "Sentinel"],
        "level": ["Iron", "Bronze", "Silver", "Gold", "Platinum", "Diamond",
                  "Ascendant", "Immortal", "Radiant"],
    },
    "PUBG Mobile": {
        "kategori": "E-Sport",
        "posisi": ["Rusher", "Sniper", "Support", "IGL"],
        "level": ["Bronze", "Silver", "Gold", "Platinum", "Diamond",
                  "Crown", "Ace", "Conqueror"],
    },
}

KATEGORI = ["Sport", "E-Sport"]

# ---------------------------------------------------------------
# Saran kota (untuk isian otomatis). User BOLEH mengetik kota lain.
# ---------------------------------------------------------------
KOTA = [
    "Jakarta Pusat", "Jakarta Utara", "Jakarta Barat", "Jakarta Selatan",
    "Jakarta Timur", "Bogor", "Depok", "Tangerang", "Tangerang Selatan",
    "Bekasi", "Bandung", "Cimahi", "Cirebon", "Tasikmalaya", "Sukabumi",
    "Serang", "Cilegon", "Semarang", "Solo", "Yogyakarta", "Magelang",
    "Purwokerto", "Tegal", "Surabaya", "Malang", "Sidoarjo", "Kediri",
    "Jember", "Madiun", "Denpasar", "Mataram", "Kupang", "Medan",
    "Binjai", "Pekanbaru", "Batam", "Padang", "Jambi", "Palembang",
    "Bengkulu", "Bandar Lampung", "Pangkal Pinang", "Banda Aceh",
    "Pontianak", "Palangka Raya", "Banjarmasin", "Samarinda", "Balikpapan",
    "Tarakan", "Makassar", "Manado", "Palu", "Kendari", "Gorontalo",
    "Ambon", "Ternate", "Jayapura", "Sorong", "Merauke",
]

ROLE = ["atlet", "penyelenggara", "admin"]

# Hari dalam seminggu, dipakai untuk mengurutkan jadwal latihan.
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


# ===============================================================
# Fungsi bantu
# ===============================================================

def daftar_olahraga(kategori=None):
    """List nama olahraga, bisa difilter per kategori."""
    return [
        nama for nama, info in OLAHRAGA.items()
        if kategori is None or info["kategori"] == kategori
    ]


def daftar_posisi(olahraga):
    """List posisi untuk satu olahraga ([] jika tidak dikenal)."""
    return OLAHRAGA.get(olahraga, {}).get("posisi", [])


def daftar_level(olahraga=None):
    """List level/rank untuk satu olahraga. Tanpa olahraga -> level umum."""
    if olahraga is None:
        return LEVEL
    return OLAHRAGA.get(olahraga, {}).get("level", [])


def kategori_olahraga(olahraga):
    """'Sport' atau 'E-Sport'."""
    return OLAHRAGA.get(olahraga, {}).get("kategori", "")


def apakah_esport(olahraga):
    return kategori_olahraga(olahraga) == "E-Sport"


def indeks_level(level, olahraga=None):
    """Mengubah nama level/rank menjadi angka supaya bisa dibandingkan.

    Contoh: indeks_level("Mythic", "Mobile Legends") -> 6
    Melempar ValueError jika level tidak dikenal untuk olahraga itu.
    """
    pilihan = daftar_level(olahraga)
    if level not in pilihan:
        raise ValueError(f"Level '{level}' tidak dikenal. Pilihan: {', '.join(pilihan)}")
    return pilihan.index(level)
