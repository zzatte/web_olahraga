"""
core/keanggotaan.py — Aturan masuk tim: UNDANGAN dan LAMARAN.

Tidak ada lagi "kapten langsung memasukkan orang". Ada dua jalan:

    Undangan : kapten mengundang -> atlet menerima -> jadi anggota
    Lamaran  : atlet melamar lowongan -> kapten menerima -> jadi anggota

Dua-duanya butuh persetujuan pihak lain, jadi tidak ada yang masuk tim
tanpa mau. File ini hanya berisi aturan (Python murni, tanpa database).

Konsep DDP 1:
- Fungsi yang melempar ValueError jika aturan dilanggar
- Set untuk mengecek "sudah pernah" dengan cepat
- Memanggil method objek lain (tim.cek_bisa_bergabung)
"""


def cek_undangan(pengundang, tim, atlet, id_sudah_diundang):
    """Aturan sebelum kapten mengirim undangan.

    id_sudah_diundang : SET id user yang undangannya masih menunggu.
    """
    if pengundang.id != tim.kapten_id:
        raise ValueError("Hanya kapten yang bisa mengundang anggota.")
    if atlet.id == pengundang.id:
        raise ValueError("Kamu sudah ada di tim ini.")
    if atlet.id in id_sudah_diundang:
        raise ValueError(f"{atlet.nama} sudah diundang, tunggu jawabannya.")
    # Aturan anggota (belum anggota, tim belum penuh, main olahraga ini)
    tim.cek_bisa_bergabung(atlet)


def cek_lamaran(atlet, lowongan, sudah_melamar):
    """Aturan sebelum atlet mengirim lamaran.

    sudah_melamar : True jika atlet pernah melamar lowongan ini.
    """
    tim = lowongan.tim
    if not lowongan.masih_dibuka():
        raise ValueError("Lowongan ini sudah ditutup.")
    if atlet.id == tim.kapten_id:
        raise ValueError("Kamu kapten tim ini.")
    if sudah_melamar:
        raise ValueError("Kamu sudah melamar lowongan ini.")
    if not atlet.punya_profil() or not atlet.bermain(tim.olahraga):
        raise ValueError(f"Tambahkan {tim.olahraga} di profilmu dulu sebelum melamar.")
    tim.cek_bisa_bergabung(atlet)


def cek_keputusan_lamaran(pemutus, lowongan, lamaran):
    """Aturan sebelum kapten menerima/menolak lamaran."""
    if pemutus.id != lowongan.tim.kapten_id:
        raise ValueError("Hanya kapten yang bisa memutuskan lamaran.")
    if lamaran.status != "menunggu":
        raise ValueError("Lamaran ini sudah diputuskan.")


def lowongan_terpenuhi(lowongan, jumlah_diterima):
    """True jika pelamar yang diterima sudah mencapai jumlah yang dicari.
    Dipakai untuk menutup lowongan secara otomatis."""
    return jumlah_diterima >= lowongan.jumlah
