"""
database/kelola_akun.py — Menu terminal untuk pekerjaan admin.

Karena semua orang yang mendaftar otomatis menjadi ATLET, role admin
dan penyelenggara diberikan lewat menu ini. Lomba kiriman atlet juga
bisa disetujui di sini selama halaman admin di web belum dibuat.

Jalankan dari folder proyek:
    python -m database.kelola_akun

Konsep DDP 1:
- Perulangan while True + break untuk menu
- input() untuk membaca ketikan user
- Dictionary berisi fungsi: {"1": fungsi_a, "2": fungsi_b}
- try/except ValueError agar program tidak berhenti saat input salah
"""

from getpass import getpass

from core import format, konstanta
from database import koneksi, query_pengguna, query_turnamen


def tampilkan_pengguna(kon):
    print(f"\n{'ID':<4}{'Username':<16}{'Nama':<26}{'Role':<14}")
    print("-" * 60)
    for p in query_pengguna.semua_pengguna(kon):
        print(f"{p.id:<4}{p.username:<16}{p.nama[:24]:<26}{p.role:<14}")


def cari_pengguna(kon):
    """Meminta username sampai ditemukan, atau kosong untuk batal."""
    while True:
        username = input("Username (kosongkan untuk batal): ").strip()
        if username == "":
            return None
        pengguna = query_pengguna.ambil_pengguna_by_username(kon, username)
        if pengguna:
            return pengguna
        print("  Username tidak ditemukan, coba lagi.")


def ubah_role(kon):
    pengguna = cari_pengguna(kon)
    if pengguna is None:
        return
    print(f"Role {pengguna.username} sekarang: {pengguna.role}")
    print(f"Pilihan role: {', '.join(konstanta.ROLE)}")
    role_baru = input("Role baru: ").strip().lower()
    query_pengguna.ubah_role(kon, pengguna.id, role_baru)
    print(f"✅ {pengguna.username} sekarang menjadi {role_baru}.")


def buat_admin(kon):
    print("Membuat akun admin baru.")
    username = input("Username : ").strip()
    email = input("Email    : ").strip()
    nama = input("Nama     : ").strip()
    # getpass: ketikan password tidak terlihat di layar
    password = getpass("Password : ")
    konfirmasi = getpass("Ulangi   : ")
    query_pengguna.daftar_akun(kon, username, email, nama, password, konfirmasi, "admin")
    print(f"✅ Admin {username} berhasil dibuat.")


def lomba_menunggu(kon):
    daftar = query_turnamen.turnamen_menunggu(kon)
    if not daftar:
        print("Tidak ada lomba yang menunggu persetujuan.")
        return daftar
    for t in daftar:
        pengirim = query_pengguna.ambil_pengguna(kon, t.penyelenggara_id)
        print(f"\n[ID {t.id}] {t.nama} ({t.olahraga})")
        print(f"   Dikirim oleh : {pengirim.nama} (@{pengirim.username})")
        print(f"   Tanggal      : {format.rentang_tanggal(t.tanggal_mulai, t.tanggal_selesai)}")
        print(f"   Lokasi       : {t.lokasi}")
        print(f"   Biaya/Hadiah : {format.rupiah(t.biaya)} / {format.rupiah(t.total_hadiah)}")
    return daftar


def putuskan_lomba(kon):
    if not lomba_menunggu(kon):
        return
    print("\nMasuk sebagai admin untuk memutuskan.")
    admin = cari_pengguna(kon)
    if admin is None:
        return
    lomba_id = int(input("ID lomba: "))
    jawaban = input("Setujui? (y/n): ").strip().lower()
    catatan = "" if jawaban == "y" else input("Alasan penolakan: ")
    status = query_turnamen.putuskan_turnamen(kon, lomba_id, admin, jawaban == "y", catatan)
    print(f"✅ Lomba ID {lomba_id} {status}.")


# Dictionary menu: kunci = pilihan, nilai = (keterangan, fungsi)
MENU = {
    "1": ("Lihat semua pengguna", tampilkan_pengguna),
    "2": ("Ubah role pengguna (atlet/penyelenggara/admin)", ubah_role),
    "3": ("Buat akun admin baru", buat_admin),
    "4": ("Lihat lomba yang menunggu persetujuan", lomba_menunggu),
    "5": ("Setujui / tolak lomba", putuskan_lomba),
}


def main():
    kon = koneksi.buka_koneksi()
    koneksi.inisialisasi(kon)

    while True:
        print("\n=== Kelola Akun & Lomba ===")
        for kunci, (keterangan, _fungsi) in MENU.items():
            print(f"{kunci}. {keterangan}")
        print("0. Keluar")

        pilihan = input("Pilih: ").strip()
        if pilihan == "0":
            break
        if pilihan not in MENU:
            print("Pilihan tidak tersedia.")
            continue

        _keterangan, fungsi = MENU[pilihan]
        try:
            fungsi(kon)
        except ValueError as e:
            # Pesan error dari validasi ditampilkan, program tetap jalan
            print(f"❌ {e}")

    kon.close()


if __name__ == "__main__":
    main()
