"""
core/chat.py — Aturan & olahan data chat antar teman.

Aturan utama: HANYA TEMAN yang bisa saling mengirim pesan.

Konsep DDP 1:
- Dictionary untuk mengelompokkan data: {id_lawan: {...}}
- Perulangan untuk menghitung pesan belum dibaca
- sorted() dengan key + reverse
- Slicing string untuk memotong tanggal/jam
"""

from core import pertemanan, waktu

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
         "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def cek_boleh_chat(saya_id, orang_id, daftar_relasi):
    """Melempar ValueError jika kedua orang belum berteman."""
    if pertemanan.status_hubungan(saya_id, orang_id, daftar_relasi) != "teman":
        raise ValueError("Chat hanya bisa dengan teman. Kirim permintaan pertemanan dulu.")


def ringkasan_percakapan(saya_id, daftar_pesan):
    """Mengelompokkan semua pesan saya menjadi daftar percakapan.

    Hasil: list dictionary, percakapan terbaru di atas:
        [{"lawan_id": 5, "terakhir": <Pesan>, "belum_dibaca": 2}, ...]
    """
    per_lawan = {}          # dictionary: id lawan -> data percakapan
    for p in daftar_pesan:
        lawan = p.lawan_dari(saya_id)
        if lawan not in per_lawan:
            per_lawan[lawan] = {"lawan_id": lawan, "terakhir": p, "belum_dibaca": 0}
        data = per_lawan[lawan]
        # Teks waktu "YYYY-MM-DD HH:MM:SS" bisa dibandingkan langsung sebagai string
        if (p.dibuat, p.id or 0) > (data["terakhir"].dibuat, data["terakhir"].id or 0):
            data["terakhir"] = p
        if p.penerima_id == saya_id and not p.dibaca:
            data["belum_dibaca"] += 1

    return sorted(per_lawan.values(),
                  key=lambda d: (d["terakhir"].dibuat, d["terakhir"].id or 0),
                  reverse=True)


def waktu_singkat(teks_waktu, hari_ini=None):
    """'2026-12-03 13:45:10' -> '13:45' jika hari ini, '3 Des' jika bukan."""
    hari_ini = hari_ini or waktu.hari_ini()
    tanggal, jam = teks_waktu[:10], teks_waktu[11:16]      # slicing string
    if tanggal == hari_ini.isoformat():
        return jam
    return f"{int(tanggal[8:10])} {BULAN[int(tanggal[5:7]) - 1]}"
