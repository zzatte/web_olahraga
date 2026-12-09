"""
core/format.py — Mengubah data menjadi teks yang enak dibaca.

Contoh: 1500000 -> "Rp1.500.000", date(2026,12,20) -> "Minggu, 20 Des 2026"
Fungsi ini nantinya dipakai di template HTML (sebagai Jinja filter).

Konsep DDP 1:
- Format string (f-string, format angka dengan pemisah ribuan)
- String method replace()
- List index untuk nama bulan/hari
"""

from core import konstanta

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
         "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def rupiah(angka):
    """1500000 -> 'Rp1.500.000'; 0 -> 'Gratis'"""
    if angka == 0:
        return "Gratis"
    # f"{angka:,}" memberi pemisah ribuan dengan koma: 1,500,000
    # lalu koma diganti titik sesuai format Indonesia
    return "Rp" + f"{angka:,}".replace(",", ".")


def tanggal(tgl, dengan_hari=False):
    """date(2026, 12, 20) -> '20 Des 2026' (atau 'Minggu, 20 Des 2026')"""
    teks = f"{tgl.day} {BULAN[tgl.month - 1]} {tgl.year}"
    if dengan_hari:
        # weekday(): Senin = 0 ... Minggu = 6, sama dengan urutan HARI
        teks = f"{konstanta.HARI[tgl.weekday()]}, {teks}"
    return teks


def rentang_tanggal(mulai, selesai):
    """Menampilkan rentang singkat: '20-22 Des 2026' atau '30 Des 2026 - 2 Jan 2027'"""
    if mulai == selesai:
        return tanggal(mulai)
    if mulai.year == selesai.year and mulai.month == selesai.month:
        return f"{mulai.day}-{selesai.day} {BULAN[mulai.month - 1]} {mulai.year}"
    return f"{tanggal(mulai)} - {tanggal(selesai)}"


def bintang(nilai):
    """4.3 -> '★★★★☆' (dibulatkan ke bintang terdekat)"""
    penuh = round(nilai)
    return "★" * penuh + "☆" * (5 - penuh)


def inisial(nama):
    """'Budi Santoso' -> 'BS' (maksimal 2 huruf kapital untuk avatar).

    Konsep DDP 1: string split(), perulangan for, indexing, dan upper().
    """
    kata_kata = str(nama or "").split()
    hasil = ""
    for kata in kata_kata[:2]:
        hasil += kata[0].upper()
    return hasil or "?"


def rupiah_singkat(angka):
    """25000000 -> 'Rp25 jt', 1500000 -> 'Rp1,5 jt', 750000 -> 'Rp750 rb'.

    Konsep DDP 1: percabangan if/elif, pembagian, dan round().
    """
    if angka == 0:
        return "Gratis"
    if angka >= 1_000_000:
        nilai = round(angka / 1_000_000, 1)
        teks = str(int(nilai)) if nilai == int(nilai) else str(nilai).replace(".", ",")
        return f"Rp{teks} jt"
    elif angka >= 1_000:
        nilai = round(angka / 1_000)
        return f"Rp{nilai} rb"
    return rupiah(angka)
