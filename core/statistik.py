"""
core/statistik.py — Perhitungan statistik platform untuk dashboard admin.

Modul ini berisi fungsi-fungsi Python murni (tanpa Flask maupun SQLite)
untuk menghitung ringkasan pengguna, olahraga, status lomba, pertemanan,
dan persentase yang aman dari pembagian dengan nol.

Konsep DDP 1:
- Dictionary penghitung dengan pola dict.get(kunci, 0) + 1
- Set untuk menghindari duplikasi cabang olahraga per atlet
- sorted() + lambda untuk mengurutkan dictionary dari jumlah terbanyak
- Percabangan if untuk mencegah ZeroDivisionError
"""

from core import turnamen as modul_turnamen


def hitung_per_role(daftar_pengguna):
    """Menghitung jumlah pengguna untuk setiap role.

    Contoh hasil: {"atlet": 11, "penyelenggara": 2, "admin": 1}
    Konsep DDP 1: perulangan for dan dictionary penghitung.
    """
    hitungan = {}
    for pengguna in daftar_pengguna:
        role = pengguna.role
        hitungan[role] = hitungan.get(role, 0) + 1
    return hitungan


def hitung_per_olahraga(daftar_atlet):
    """Menghitung jumlah atlet per cabang olahraga, diurutkan terbanyak.

    Satu atlet bisa memiliki lebih dari satu olahraga di atribut
    `semua_olahraga` (berupa set), sehingga setiap olahraga dihitung sekali
    per atlet.
    Konsep DDP 1: set, dictionary penghitung, dan sorted() + lambda.
    """
    hitungan = {}
    for atlet in daftar_atlet:
        daftar_olahraga = getattr(atlet, "semua_olahraga", None)
        if daftar_olahraga is None:
            daftar_olahraga = {atlet.olahraga}
        for olahraga in daftar_olahraga:
            hitungan[olahraga] = hitungan.get(olahraga, 0) + 1

    # Urutkan dari jumlah terbanyak; jika sama, urut abjad nama olahraga
    terurut = sorted(hitungan.items(), key=lambda item: (-item[1], item[0]))
    return dict(terurut)


def hitung_status_lomba(daftar_turnamen):
    """Menghitung jumlah turnamen berdasarkan status pendaftarannya.

    Contoh hasil: {"Dibuka": 2, "Selesai": 1}
    Konsep DDP 1: memanggil method objek, dictionary penghitung.
    """
    hitungan = {}
    for turnamen in daftar_turnamen:
        if hasattr(turnamen, "status_pendaftaran") and callable(turnamen.status_pendaftaran):
            status = turnamen.status_pendaftaran()
        else:
            status = modul_turnamen.status_pendaftaran(turnamen)
        hitungan[status] = hitungan.get(status, 0) + 1
    return hitungan


def hitung_pertemanan(daftar_relasi):
    """Menghitung jumlah relasi pertemanan berdasarkan statusnya.

    Menerima list hasil `query_teman.semua_relasi(kon)`.
    Contoh hasil: {"diterima": 4, "menunggu": 2}
    Konsep DDP 1: perulangan for dan dictionary penghitung.
    """
    hitungan = {}
    for relasi in daftar_relasi:
        status = relasi.status
        hitungan[status] = hitungan.get(status, 0) + 1
    return hitungan


def persentase(bagian, total):
    """Menghitung persentase (0.0 - 100.0) dengan satu angka di belakang koma.

    Aman jika `total` bernilai 0 atau negatif (mengembalikan 0.0).
    Konsep DDP 1: fungsi dengan nilai kembali dan penjagaan pembagian nol.
    """
    if total <= 0:
        return 0.0
    return round(bagian / total * 100, 1)
