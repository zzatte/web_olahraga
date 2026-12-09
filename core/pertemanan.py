"""
core/pertemanan.py — Logika pertemanan dua arah dan saran teman.

Semua fungsi menerima `daftar_relasi`: list objek Pertemanan.
Tidak ada kode database di sini, jadi bisa dites langsung.

Status hubungan dari sudut pandang "saya" terhadap "orang":
    "diri_sendiri" : membuka profil sendiri
    "teman"        : sudah berteman
    "terkirim"     : saya sudah mengirim permintaan, menunggu jawaban
    "masuk"        : orang itu mengirim permintaan ke saya
    "tidak_ada"    : belum ada hubungan

CARA KERJA SARAN TEMAN ("Orang yang mungkin kamu kenal"):
    Setiap teman bersama : +10 poin (maksimal 40)
    Satu tim             : +30
    Ada olahraga sama    : +20 (irisan set olahraga keduanya)
    Kota sama            : +15
Orang yang sudah berteman / sedang menunggu tidak disarankan.

Konsep DDP 1:
- SET dan operasi set: & (irisan) untuk teman bersama, | (gabungan),
  - (selisih), serta set comprehension
- Fungsi yang mengembalikan string status / tuple
- sorted() dengan key, slicing
"""

BOBOT_SARAN = {
    "per_teman_bersama": 10,
    "maks_teman_bersama": 40,
    "satu_tim": 30,
    "olahraga": 20,
    "kota": 15,
}


def cari_relasi(id_a, id_b, daftar_relasi):
    """Mencari hubungan antara dua orang (arah mana pun). None jika tidak ada."""
    for r in daftar_relasi:
        if r.melibatkan(id_a) and r.melibatkan(id_b):
            return r
    return None


def status_hubungan(saya_id, orang_id, daftar_relasi):
    if saya_id == orang_id:
        return "diri_sendiri"
    r = cari_relasi(saya_id, orang_id, daftar_relasi)
    if r is None:
        return "tidak_ada"
    if r.status == "diterima":
        return "teman"
    # Status menunggu: lihat siapa yang mengirim
    return "terkirim" if r.pengirim_id == saya_id else "masuk"


def himpunan_teman(user_id, daftar_relasi):
    """SET id semua teman (yang sudah diterima) milik user_id.

    Set comprehension: seperti list comprehension tapi hasilnya set,
    sehingga tidak ada id ganda dan pengecekan `in` sangat cepat.
    """
    return {r.lawan_dari(user_id) for r in daftar_relasi
            if r.status == "diterima" and r.melibatkan(user_id)}


def himpunan_menunggu(user_id, daftar_relasi):
    """SET id orang yang punya permintaan tertunda dengan user_id (masuk atau keluar)."""
    return {r.lawan_dari(user_id) for r in daftar_relasi
            if r.status == "menunggu" and r.melibatkan(user_id)}


def teman_bersama(id_a, id_b, daftar_relasi):
    """Irisan (&) dua set: id yang ada di teman A DAN di teman B."""
    return himpunan_teman(id_a, daftar_relasi) & himpunan_teman(id_b, daftar_relasi)


def aksi_tambah_teman(saya_id, orang_id, daftar_relasi):
    """Menentukan apa yang terjadi saat tombol "Tambah teman" ditekan.

    - "kirim"  : buat permintaan baru
    - "terima" : orang itu sudah lebih dulu meminta -> langsung berteman
    Melempar ValueError jika tidak boleh.
    """
    status = status_hubungan(saya_id, orang_id, daftar_relasi)
    if status == "diri_sendiri":
        raise ValueError("Tidak bisa berteman dengan diri sendiri.")
    if status == "teman":
        raise ValueError("Kalian sudah berteman.")
    if status == "terkirim":
        raise ValueError("Permintaan pertemanan sudah dikirim, tunggu jawabannya.")
    if status == "masuk":
        return "terima"
    return "kirim"


def hitung_skor_saran(saya, orang, daftar_relasi, tim_per_user):
    """Skor seberapa mungkin saya mengenal orang ini.

    tim_per_user : dictionary {user_id: set id tim}
    Mengembalikan tuple (skor, list alasan).
    """
    skor = 0
    alasan = []

    jumlah_bersama = len(teman_bersama(saya.id, orang.id, daftar_relasi))
    if jumlah_bersama:
        skor += min(jumlah_bersama * BOBOT_SARAN["per_teman_bersama"],
                    BOBOT_SARAN["maks_teman_bersama"])
        alasan.append(f"{jumlah_bersama} teman bersama")

    # Irisan set tim: apakah ada tim yang sama?
    tim_saya = tim_per_user.get(saya.id, set())
    tim_orang = tim_per_user.get(orang.id, set())
    if tim_saya & tim_orang:
        skor += BOBOT_SARAN["satu_tim"]
        alasan.append("Satu tim")

    # Irisan set olahraga: olahraga yang dimainkan keduanya.
    # getattr: Pengguna tanpa profil tidak punya atribut semua_olahraga.
    olahraga_sama = getattr(saya, "semua_olahraga", set()) & getattr(orang, "semua_olahraga", set())
    if olahraga_sama:
        skor += BOBOT_SARAN["olahraga"]
        alasan.append(f"Sama-sama {', '.join(sorted(olahraga_sama))}")

    kota_saya = getattr(saya, "kota", None)
    if kota_saya and kota_saya == getattr(orang, "kota", None):
        skor += BOBOT_SARAN["kota"]
        alasan.append(f"Sama-sama di {kota_saya}")

    return skor, alasan


def saran_teman(saya, daftar_pengguna, daftar_relasi, tim_per_user, jumlah=5):
    """Daftar "Orang yang mungkin kamu kenal".

    Hasil: list tuple (orang, skor, alasan), skor tertinggi di atas.
    """
    # Gabungan (|) dua set: semua orang yang sudah punya hubungan dengan saya
    sudah_terhubung = (himpunan_teman(saya.id, daftar_relasi)
                       | himpunan_menunggu(saya.id, daftar_relasi))

    kandidat = []
    for orang in daftar_pengguna:
        if orang.id == saya.id or orang.id in sudah_terhubung:
            continue
        skor, alasan = hitung_skor_saran(saya, orang, daftar_relasi, tim_per_user)
        if skor > 0:
            kandidat.append((orang, skor, alasan))

    # Skor sama -> urutkan nama A-Z supaya hasilnya selalu sama
    kandidat.sort(key=lambda item: (-item[1], item[0].nama))
    return kandidat[:jumlah]
