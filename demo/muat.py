"""Isi database dengan contoh, lewat fungsi yang sama dengan yang dipakai halaman aplikasi."""
import csv
import os
import shutil

from app_lib import backend_variabel as bv
from app_lib import konteks
from app_lib.db_helpers import jalankan_perintah, jalankan_query
from app_lib.mesin_decode import decode_survei
from app_lib.mesin_entitas import kelompokkan_baris_entitas
from app_lib.wording import muat_wording, simpan_baku
from demo.bank_soal import SURVEI
from demo.buat_data import DIR, DIR_FORMAT, buat

PENINJAU = "contoh"
KOLOM_BARIS = ("id_antrian, kode_asli, label_asli, skor, variabel_existing_cocok, label_existing, "
               "urutan_dalam_file, status_deteksi, nama_saran_otomatis, catatan")


def daftarkan(s, id_survei, wording=None):
    asal = os.path.join(DIR, s["file"])
    if not os.path.exists(asal):
        buat()
    tujuan = os.path.join(konteks.sub_dir("berkas_survei"), f"{id_survei}_{s['file']}")
    shutil.copyfile(asal, tujuan)
    jalankan_perintah(
        "INSERT INTO sumber_survei (id_survei, nama_survei, kabkota, provinsi, tahun_survei, bulan_survei, metode_survei, "
        "jumlah_sampel, catatan_survei) VALUES (?,?,?,?,?,?,?,?,?)",
        (id_survei, s["nama"], s["wilayah"], s["provinsi"], s["tahun"], s["bulan"], "Tatap muka", s["n"], "Data fiktif untuk demo"))
    path_wording = None
    if wording:
        path_wording = os.path.join(konteks.sub_dir("berkas_wording"), f"{id_survei}.csv")
        simpan_baku(wording, path_wording)
    bv.proses_file_baru(tujuan, s["singkat"], id_survei, s["abaikan"], path_file_wording=path_wording)


def wording_b():
    with open(os.path.join(DIR_FORMAT, "wording_survei_B.csv"), newline="", encoding="utf-8") as f:
        baris = list(csv.reader(f))[1:]
    return dict(baris)


def setujui(id_survei, syarat="1=1"):
    baris = jalankan_query(
        f"SELECT {KOLOM_BARIS} FROM antrian_review WHERE id_survei=? AND keputusan='BELUM' "
        f"AND status_deteksi NOT IN ('EVALUASI_ENTITAS','PII_TERDETEKSI','REVIEW_DUPLIKAT') AND ({syarat}) "
        "ORDER BY urutan_dalam_file", (id_survei,))
    return bv.setujui_bulk_sekaligus(id_survei, baris, PENINJAU)


def daftarkan_saja(s, id_survei):
    """Survei yang sudah dicatat, tetapi berkasnya belum diproses."""
    jalankan_perintah(
        "INSERT INTO sumber_survei (id_survei, nama_survei, kabkota, provinsi, tahun_survei, bulan_survei, metode_survei, "
        "jumlah_sampel, catatan_survei) VALUES (?,?,?,?,?,?,?,?,?)",
        (id_survei, s["nama"], s["wilayah"], s["provinsi"], s["tahun"], s["bulan"], "Tatap muka", s["n"], "Data fiktif untuk demo"))


def tuntaskan(id_survei):
    """Putuskan seluruh antrian satu survei: pertanyaan biasa, evaluasi entitas, lalu buang data pribadi."""
    setujui(id_survei)
    baris = jalankan_query(
        "SELECT a.id_survei, s.nama_survei, a.id_antrian, a.kode_asli, a.label_asli, a.urutan_dalam_file "
        "FROM antrian_review a JOIN sumber_survei s USING (id_survei) "
        "WHERE a.id_survei=? AND a.status_deteksi='EVALUASI_ENTITAS' AND a.keputusan='BELUM'", (id_survei,))
    for k in kelompokkan_baris_entitas(baris)[0]:
        for _id, _nama, id_antrian, _kode in k["anggota"]:
            bv.simpan_keputusan(id_antrian, id_survei, "SELESAI", k["nama_calon"], PENINJAU)
    jalankan_perintah(
        "UPDATE antrian_review SET keputusan='DIHAPUS', diputuskan_oleh=?, tanggal_diputuskan=datetime('now') "
        "WHERE id_survei=? AND status_deteksi='PII_TERDETEKSI' AND keputusan='BELUM'", (PENINJAU, id_survei))
    jalankan_perintah("UPDATE sumber_survei SET status_review='SELESAI_TAHAP_1' WHERE id_survei=?", (id_survei,))


def tarik_jawaban(id_survei):
    jalankan_perintah("UPDATE sumber_survei SET file_sumber_decode=file_sumber WHERE id_survei=?", (id_survei,))
    hasil = decode_survei(id_survei)
    if "error" in hasil:
        raise RuntimeError(hasil["error"])


def muat_contoh(callback_progress=None):
    """Empat survei dalam empat keadaan, supaya tiap halaman punya isi:

    A selesai ditinjau dan jawabannya sudah ditarik, B ditinjau sebagian dan jawabannya sudah ditarik,
    C baru diproses dan menunggu ditinjau, D baru didaftarkan dan belum punya berkas.
    """
    if jalankan_query("SELECT COUNT(*) FROM sumber_survei")[0][0]:
        raise ValueError("Sudah ada survei terdaftar. Contoh hanya bisa dimuat ke database kosong.")
    a, b, c, d = SURVEI
    tahap = [
        ("Survei A: ditinjau sampai selesai", lambda: (daftarkan(a, 1), tuntaskan(1), tarik_jawaban(1))),
        ("Survei B: ditinjau sebagian", lambda: (
            daftarkan(b, 2, wording_b()), setujui(2, "status_deteksi='MATCH_KE_EXISTING'"), tarik_jawaban(2))),
        ("Survei C: menunggu ditinjau", lambda: daftarkan(c, 3)),
        ("Survei D: belum diproses", lambda: daftarkan_saja(d, 4)),
    ]
    for i, (nama, kerjakan) in enumerate(tahap):
        if callback_progress:
            callback_progress(i, len(tahap), nama)
        kerjakan()
    return len(tahap)


__all__ = ["muat_contoh", "daftarkan", "setujui", "tuntaskan", "muat_wording"]
