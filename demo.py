"""
demo.py — Demo seluruh fitur backend LEWAT TERMINAL (tanpa web).

Cocok untuk presentasi: menunjukkan bahwa logika Python berjalan
sendiri, terpisah dari tampilan.

Jalankan:
    python -m database.seed    (sekali, untuk membuat data contoh)
    python demo.py
"""

import config
from core import format, pencarian, pertemanan, rekomendasi, turnamen
from database import (koneksi, query_pengguna, query_review, query_teman, query_tim,
                      query_turnamen)


def judul(teks):
    print("\n" + "=" * 60)
    print(f"  {teks}")
    print("=" * 60)


def main():
    kon = koneksi.buka_koneksi()

    print(f"\n🏆 {config.NAMA_APLIKASI} — {config.TAGLINE}")

    # 1. Login & profil atlet
    judul("1. Login & Profil Atlet")
    budi = query_pengguna.login(kon, "budi", "sportlink123")
    if budi is None:
        print("Data belum ada. Jalankan dulu: python -m database.seed")
        return
    print(f"Login berhasil: {budi.ringkasan()}")
    raka = query_pengguna.ambil_pengguna_by_username(kon, "raka")
    print(f"Profil lain   : {raka.ringkasan()}")

    # 2. Cari tim
    judul("2. Cari Tim (olahraga=Futsal, kota=Depok)")
    semua_tim = query_tim.semua_tim(kon)
    for t in pencarian.filter_tim(semua_tim, olahraga="Futsal", kota="Depok"):
        print(f"- {t.nama} | {t.level} | {len(t.anggota)}/{t.maks_anggota} anggota")

    # 3. Lowongan pemain
    judul("3. Lowongan Pemain (kategori E-Sport)")
    semua_lowongan = query_tim.semua_lowongan(kon, hanya_dibuka=True)
    for low in pencarian.filter_lowongan(semua_lowongan, kategori="E-Sport"):
        print(f"- {low.judul()} (min. {low.level_min}) — {low.deskripsi}")

    # 4. Info lomba
    judul("4. Info Lomba / Turnamen")
    for t in query_turnamen.semua_turnamen(kon):
        status = turnamen.status_pendaftaran(t)
        print(f"- {t.nama} [{status}]")
        print(f"    {format.rentang_tanggal(t.tanggal_mulai, t.tanggal_selesai)} · "
              f"{t.lokasi} · Biaya {format.rupiah(t.biaya)} · "
              f"Hadiah {format.rupiah(t.total_hadiah)}")
        print(f"    {turnamen.teks_countdown(t)}"
              f"{'  →  [Tombol DAFTAR aktif]' if turnamen.bisa_daftar(t) else ''}")

    # 5. Halaman tim
    judul("5. Halaman Tim: Garuda FC")
    garuda = [t for t in semua_tim if t.nama == "Garuda FC"][0]
    print("Anggota :", ", ".join(f"{a.nama} ({a.posisi})" for a in garuda.anggota))
    print("Jadwal  :")
    for j in garuda.jadwal_terurut():
        print(f"   - {j}")
    s = garuda.statistik()
    print(f"Statistik: {s['main']} main, {s['menang']}M {s['seri']}S {s['kalah']}K "
          f"(win rate {s['win_rate']}%)")
    print("Riwayat terbaru:")
    for p in garuda.riwayat_terbaru(3):
        print(f"   - {format.tanggal(p.tanggal)}: {p}")

    # 6. Rating
    judul("6. Rating Tim & Penyelenggara")
    r = query_review.ringkasan_untuk(kon, "tim", garuda.id)
    print(f"{'Garuda FC':<24}: {format.bintang(r['rata_rata'])} {r['rata_rata']} "
          f"({r['jumlah']} ulasan) — {r['label']}")
    for username in ("eo_garuda", "eo_nusantara"):
        eo = query_pengguna.ambil_pengguna_by_username(kon, username)
        r = query_review.ringkasan_untuk(kon, "penyelenggara", eo.id)
        print(f"{eo.nama:<24}: {format.bintang(r['rata_rata'])} {r['rata_rata']} "
              f"({r['jumlah']} ulasan) — {r['label']}")

    # 7. Verifikasi prestasi
    judul("7. Antrean Admin: Verifikasi Prestasi & Lomba")
    for p in query_pengguna.prestasi_menunggu(kon):
        pemilik = query_pengguna.ambil_pengguna(kon, p.atlet_id)
        print(f"- {p.judul} ({p.tahun}) oleh {pemilik.nama} — status: {p.status}")

    print("\nLomba kiriman atlet yang menunggu persetujuan admin:")
    for t in query_turnamen.turnamen_menunggu(kon):
        pengirim = query_pengguna.ambil_pengguna(kon, t.penyelenggara_id)
        print(f"- {t.nama} ({t.olahraga}) oleh {pengirim.nama} — status: {t.status_persetujuan}")

    # 8. Rekomendasi
    judul(f"8. Tim yang Cocok untuk {budi.nama}")
    hasil = rekomendasi.rekomendasi_tim(budi, semua_lowongan)
    if not hasil:
        print("Belum ada rekomendasi.")
    for low, skor, alasan in hasil:
        print(f"- [{skor}/100] {low.judul()}  →  {', '.join(alasan)}")

    # 9. Pertemanan
    judul("9. Pertemanan & Saran Teman")
    raka = query_pengguna.ambil_pengguna_by_username(kon, "raka")
    teman_raka = query_teman.daftar_teman(kon, raka.id)
    print(f"Teman {raka.nama}: {', '.join(p.nama for p in teman_raka)}")
    print(f"Permintaan masuk untuk {raka.nama}: "
          f"{', '.join(p.nama for p in query_teman.permintaan_masuk(kon, raka.id))}")
    relasi = query_teman.semua_relasi(kon)
    bersama = pertemanan.teman_bersama(budi.id, raka.id, relasi)    # operasi set &
    print(f"Teman bersama {budi.nama} & {raka.nama}: "
          f"{[query_pengguna.ambil_pengguna(kon, i).nama for i in bersama]}")
    print(f"\nOrang yang mungkin dikenal {budi.nama}:")
    for orang, skor, alasan in query_teman.saran_untuk(kon, budi):
        print(f"- [{skor}] {orang.nama}  →  {', '.join(alasan)}")

    kon.close()
    print()


if __name__ == "__main__":
    main()
