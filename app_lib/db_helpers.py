"""Pembantu query dan pencarian yang dipakai semua halaman."""
import re

from inti import db_koneksi


def jalankan_query(sql, params=()):
    conn = db_koneksi.buka_koneksi()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def jalankan_perintah(sql, params=()):
    conn = db_koneksi.buka_koneksi()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def simpan_riwayat_kesehatan(jumlah_pemeriksaan, jumlah_aman, jumlah_masalah_total, ringkasan_json):
    jalankan_perintah(
        """INSERT INTO riwayat_cek_kesehatan (jumlah_pemeriksaan, jumlah_aman, jumlah_masalah_total, ringkasan_json)
           VALUES (?, ?, ?, ?)""",
        (jumlah_pemeriksaan, jumlah_aman, jumlah_masalah_total, ringkasan_json),
    )


def ambil_riwayat_kesehatan_terakhir():
    hasil = jalankan_query(
        """SELECT waktu_cek, jumlah_pemeriksaan, jumlah_aman, jumlah_masalah_total, ringkasan_json
           FROM riwayat_cek_kesehatan ORDER BY id_riwayat DESC LIMIT 1"""
    )
    return hasil[0] if hasil else None


def normalisasi_pencarian(teks):
    return re.sub(r"\s+", " ", (teks or "").replace("_", " ").lower()).strip()


def cocok_pencarian(kata_kunci, *teks_dicari):
    kunci_bersih = normalisasi_pencarian(kata_kunci)
    if not kunci_bersih:
        return True
    kata_kata = kunci_bersih.split(" ")
    gabungan = " ".join(normalisasi_pencarian(t) for t in teks_dicari if t)
    return all(k in gabungan for k in kata_kata)


def label_survei_lengkap(nama, tahun=None, bulan=None, id_survei=None):
    bagian_periode = " ".join(p for p in (bulan or "", str(tahun) if tahun else "") if p)
    label = nama
    if bagian_periode:
        label += f" · {bagian_periode}"
    if id_survei is not None:
        label += f" (id={id_survei})"
    return label


def opsi_survei_lengkap():
    baris = jalankan_query(
        "SELECT id_survei, nama_survei, tahun_survei, bulan_survei FROM sumber_survei ORDER BY id_survei"
    )
    return [
        (label_survei_lengkap(nama, tahun, bulan, id_s), id_s, nama)
        for id_s, nama, tahun, bulan in baris
    ]


def cari_id_survei_kosong_terkecil():
    id_terpakai = {r[0] for r in jalankan_query("SELECT id_survei FROM sumber_survei")}
    kandidat = 1
    while kandidat in id_terpakai:
        kandidat += 1
    return kandidat




def posisi_lintas_survei(nama_variabel):
    """Di survei mana saja variabel ini muncul, dengan kode apa, dan di urutan ke berapa."""
    return jalankan_query(
        """SELECT ss.nama_survei, av.kode_asli, av.urutan_dalam_survei
           FROM alias_variabel av
           JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           JOIN sumber_survei ss ON ss.id_survei = av.id_survei
           WHERE mv.nama_variabel = ? ORDER BY ss.id_survei""",
        (nama_variabel,),
    )


def cari_anak_lainnya(nama_variabel):
    kode_induk = jalankan_query(
        """SELECT av.id_survei, av.kode_asli FROM alias_variabel av
           JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           WHERE mv.nama_variabel = ?""",
        (nama_variabel,),
    )
    anak_list = []
    for id_survei, kode in kode_induk:
        for kemungkinan in (f"{kode}Ln", f"{kode}LN", f"{kode}_Ln"):
            hasil = jalankan_query(
                """SELECT mv.nama_variabel, av.kode_asli FROM alias_variabel av
                   JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
                   WHERE av.id_survei = ? AND av.kode_asli = ? AND mv.nama_variabel != ?""",
                (id_survei, kemungkinan, nama_variabel),
            )
            for nama_anak, kode_anak in hasil:
                anak_list.append((nama_anak, id_survei, kode_anak))


    hasil_set = jalankan_query(
        """SELECT mv_anak.nama_variabel, av.id_survei, av.kode_asli
           FROM master_variabel mv_anak
           JOIN master_variabel mv_induk ON mv_anak.set_induk_id = mv_induk.id_variabel
           LEFT JOIN alias_variabel av ON av.id_variabel = mv_anak.id_variabel
           WHERE mv_induk.nama_variabel = ?""",
        (nama_variabel,),
    )
    for nama_anak, id_s, kode_a in hasil_set:
        if id_s is not None:
            anak_list.append((nama_anak, id_s, kode_a))
        else:
            anak_list.append((nama_anak, None, None))

    return sorted(set(anak_list), key=lambda x: x[0])
