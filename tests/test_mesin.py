"""Uji inti mesin pencocokan dan alur penyimpanan."""
import glob
import os
import re

import pytest

from inti import algoritma_pencocokan_variabel as cw
from inti import aturan_pencocokan as ap
from app_lib import backend_variabel as bv
from app_lib import klasifikasi_saran as ks
from app_lib import konteks, wording
from app_lib.mesin_decode import decode_survei
from inti import db_koneksi_jawaban
from evaluasi.ukur_asisten import nilai
from app_lib.asisten_bantuan import ROOT, buat_pencari, judul_polos, muat_contoh_tanya, muat_panduan, periksa_alamat
from app_lib.db_helpers import jalankan_query as q
from app_lib.mesin_entitas import ekstrak_info_entitas, kelompokkan_baris_entitas
from demo import muat
from demo.bank_soal import SURVEI


@pytest.fixture(autouse=True)
def ruang(tmp_path):
    konteks.atur_dir_data(str(tmp_path))


def test_sinonim_menyamakan_kalimat():
    a = "seberapa puas ibu/bapak dengan ongkos angkutan umum?"
    b = "seberapa puas saudara dengan tarif transportasi publik?"
    assert cw.skor_kemiripan_aman_topik(a, b) == 1.0


def test_pengaman_topik_menolak_kalimat_yang_nyaris_kembar():
    a, b = "seberapa puas anda dengan biaya angkutan umum?", "seberapa puas anda dengan keamanan angkutan umum?"
    assert cw.skor_kemiripan(a, b) > 0.8
    assert cw.skor_kemiripan_aman_topik(a, b) == 0.0


def test_satu_sisi_lebih_rinci_tidak_diblokir():
    assert cw.bentrok_topik({"aspek": {"BIAYA"}}, {"aspek": {"BIAYA", "WAKTU"}}) is None


def test_entitas_butuh_nama_diri():
    info = ekstrak_info_entitas("F_1. Seberapa puas Anda terhadap layanan Klinik Sehati?")
    assert (info["jenis"], info["entitas"]) == ("KEPUASAN", "KLINIK SEHATI")
    assert ekstrak_info_entitas("Seberapa puas Anda dengan biaya angkutan umum?") is None


def test_pii_tidak_salah_tangkap():
    assert cw.klasifikasi_kolom("HP", "Nomor HP responden") == "PII"
    assert cw.klasifikasi_kolom("X", "Kondisi teknik jalan") == "SUBSTANTIVE"  # memuat "nik" di dalam kata
    assert cw.klasifikasi_kolom("X", "Apakah Anda punya akun Facebook?") == "SUBSTANTIVE"


def test_butir_skala_berpengantar_panjang_bukan_set():
    awal = "berikut beberapa pernyataan tentang layanan kota dalam dua belas bulan terakhir, mohon sampaikan pendapat anda. "
    rows = [("E_1", "", "SUBSTANTIVE", awal + "pemerintah terbuka soal penggunaan anggaran"),
            ("E_2", "", "SUBSTANTIVE", awal + "pemerintah mendengarkan keluhan warga kota")]
    assert cw.deteksi_multiselect_set(rows)[1] == []
    rows = [(f"Q8_{i}", "", "SUBSTANTIVE", f"dari mana anda mendapat informasi? jawaban {i}") for i in (1, 2, 3)]
    assert cw.deteksi_multiselect_set(rows)[1][0]["jumlah_slot"] == 3


@pytest.mark.parametrize("nama,isi", [
    ("w.csv", b"Bunyi Pertanyaan;No Kolom\nBerapa usia Anda?;Q1\nApa pekerjaan Anda?;Q2\n"),
    ("w.tsv", b"VAR\tWORDING\nQ1\tBerapa usia Anda?\nQ2\tApa pekerjaan Anda?\n"),
    ("w.json", b'{"Q1": "Berapa usia Anda?", "Q2": "Apa pekerjaan Anda?"}'),
])
def test_wording_berbagai_format(nama, isi):
    baris = next(iter(wording.baca_lembar(nama, isi).values()))
    assert wording.jadi_peta(baris, *wording.tebak_kolom(baris, ["Q1", "Q2"]))["Q1"] == "Berapa usia Anda?"


def test_aturan_rusak_ditolak():
    with pytest.raises(ValueError):
        ap.bangun({"nama": "x", "topik": {"a": {"T": "("}}})
    with pytest.raises(ValueError):
        ap.bangun({"nama": "x", "evaluasi_entitas": [{"jenis": "A", "pola": "tanpa grup"}]})


def test_alur_penuh():
    muat.muat_contoh()
    assert q("SELECT COUNT(*) FROM sumber_survei")[0][0] == 4
    # biaya angkutan di ketiga survei bermuara ke variabel yang sama
    v = q("SELECT DISTINCT id_variabel FROM alias_variabel WHERE (id_survei, kode_asli) IN (VALUES (1,'Q7'),(2,'C_2'))")
    assert len(v) == 1
    # petugas rumah sakit tidak boleh menempel ke petugas puskesmas
    assert q("SELECT status_deteksi FROM antrian_review WHERE id_survei=3 AND kode_asli='P08'")[0][0] == "KANDIDAT_BARU"
    # tidak ada data pribadi yang masuk ke kamus
    assert not q("SELECT 1 FROM alias_variabel WHERE kode_asli IN ('NAMA','HP','NAMA_RESP')")
    # wording menyelamatkan label yang terpotong
    assert "anggaran" in q("SELECT label_asli FROM antrian_review WHERE id_survei=2 AND kode_asli='E_1'")[0][0]
    hasil = decode_survei(1)
    assert hasil["jumlah_responden"] == 300 and hasil["jumlah_jawaban"] > 5000


def test_undo_mengembalikan_keadaan():
    muat.daftarkan(SURVEI[0], 1)
    sebelum = q("SELECT COUNT(*) FROM antrian_review WHERE keputusan='BELUM'")
    muat.setujui(1)
    bv.batalkan_semua_keputusan(bv.ambil_riwayat_keputusan(1))
    assert q("SELECT COUNT(*) FROM antrian_review WHERE keputusan='BELUM'") == sebelum
    assert q("SELECT COUNT(*) FROM alias_variabel") == q("SELECT COUNT(*) FROM master_variabel") == [(0,)]


def test_entitas_digabung_lintas_survei():
    for i in range(3):
        muat.daftarkan(SURVEI[i], i + 1)
    baris = q("SELECT a.id_survei, nama_survei, id_antrian, kode_asli, label_asli, urutan_dalam_file FROM antrian_review a "
              "JOIN sumber_survei USING (id_survei) WHERE status_deteksi='EVALUASI_ENTITAS'")
    kelompok, gagal = kelompokkan_baris_entitas(baris)
    app = [k for k in kelompok if k["entitas"] == "APLIKASI SIAPWARGA" and k["jenis"] == "KEPUASAN"]
    assert not gagal and len(app) == 3 and app[0]["jumlah_survei"] == 3


def test_kembalikan_entitas_ke_review():
    muat.daftarkan(SURVEI[0], 1)
    assert bv.kembalikan_entitas_ke_review(1, ["Q22"])[0] == 1
    assert q("SELECT status_deteksi FROM antrian_review WHERE kode_asli='Q22'")[0][0] != "EVALUASI_ENTITAS"


def test_pengunjung_demo_terpisah(tmp_path):
    muat.daftarkan(SURVEI[0], 1)
    konteks.atur_dir_data(str(tmp_path / "lain"))
    assert q("SELECT COUNT(*) FROM sumber_survei")[0][0] == 0


def test_panduan_menemukan_jawaban(pencari):
    p = pencari
    assert "Membatalkan" in p.cari("salah approve kolom, gimana undo?")[0]["bagian"]
    assert p.cari("resep rendang padang") == []


def test_pdf_panduan_sama_dengan_naskahnya():
    """Gagal bila naskah di panduan/sumber/ diubah tetapi PDF-nya belum disusun ulang."""
    naskah = []
    for path in sorted(glob.glob(os.path.join(ROOT, "panduan", "sumber", "*.md"))):
        with open(path, encoding="utf-8") as f:
            naskah += re.split(r"^## ", f.read(), flags=re.M)[1:]
    pdf = muat_panduan()
    assert len(naskah) == len(pdf)
    rapat = lambda t: re.sub(r"[\W_]", "", t).lower()  # noqa: E731
    for n, p in zip(naskah, pdf):
        judul, _, isi = n.partition("\n")
        assert p["bagian"].endswith(judul.strip())
        teks = rapat(p["teks"])
        for baris in isi.split("\n"):
            for kalimat in re.split(r"\||\[\[.*?\]\]", re.sub(r"^\s*(-|\d+\.) |!\[|\]\(.*\)", "", baris)):
                assert rapat(kalimat) in teks, (p["bagian"], kalimat)


@pytest.fixture(scope="module")
def pencari():
    return buat_pencari()


def test_tiap_subbab_punya_contoh_pertanyaan():
    assert set(muat_contoh_tanya()) == {judul_polos(b["bagian"]) for b in muat_panduan()}


def test_pencarian_panduan_tidak_memburuk(pencari):
    """Batas bawah sedikit di bawah hasil terukur (29 dan 36 dari 40)."""
    h = nilai(pencari, "tanya_panduan_uji.json")
    assert h["pertama"] >= 26 and h["tiga_teratas"] >= 33


def test_klasifikasi_saran():
    h = ks.latih(ks.baca_contoh())
    uji = ks.baca_contoh(os.path.join(ROOT, "demo", "saran", "uji.csv"))
    tebakan = ks.tebak(h, [t for t, _ in uji])
    assert sum(a["kategori"] == k for a, (_, k) in zip(tebakan, uji)) / len(uji) >= 0.75
    assert "sampah" in ks.kata_penentu(h, "tolong sampah diangkut", "Kebersihan dan lingkungan")


def test_koreksi_saran_mengganti_yang_lama():
    ks.simpan_koreksi([("bus kotor", "Biaya")])
    ks.simpan_koreksi([("bus kotor", "Kebersihan dan lingkungan"), ("a, b", "Biaya")])
    assert dict(ks.baca_koreksi()) == {"bus kotor": "Kebersihan dan lingkungan", "a, b": "Biaya"}


def test_contoh_berlabel_yang_kurang_ditolak():
    assert "dua kategori" in ks.periksa_contoh([("a", "x")] * 9)
    assert "y" in ks.periksa_contoh([("a", "x")] * 9 + [("b", "y")] * 2)
    assert ks.periksa_contoh([("a", "x")] * 5 + [("b", "y")] * 5) is None


@pytest.mark.parametrize("alamat", ["http://localhost:11434", "https://127.0.0.1", "https://169.254.169.254", "file:///etc/passwd"])
def test_demo_menolak_alamat_internal(alamat):
    with pytest.raises(ValueError):
        periksa_alamat(alamat, publik=True)


def test_bidang_lain_memakai_mesin_yang_sama():
    ap.simpan_aktif(ap.muat_bawaan("survei_merek").mentah)
    assert ap.aktif().nama == "Survei merek"
    assert cw.skor_kemiripan_aman_topik("seberapa puas anda dengan rasa kopi ini?", "seberapa puas anda dengan harga kopi ini?") == 0
    assert cw.skor_kemiripan_aman_topik("di mana anda membeli kopi?", "di mana anda beli kopi?") == 1
    assert ekstrak_info_entitas("Apakah Anda pernah membeli Kopi Pagi?")["entitas"].lower() == "kopi pagi"


def test_contoh_punya_empat_keadaan():
    muat.muat_contoh()
    belum = dict(q("SELECT id_survei, SUM(keputusan='BELUM') FROM antrian_review GROUP BY id_survei"))
    selesai = dict(q("SELECT id_survei, SUM(keputusan='SELESAI') FROM antrian_review GROUP BY id_survei"))
    assert belum[1] == 0 and belum[2] > 0 and selesai[2] > 0 and selesai[3] == 0 and 4 not in belum


def test_tarik_ulang_tidak_meninggalkan_nama_lama():
    muat.muat_contoh()
    bv.jalankan_perintah("UPDATE master_variabel SET nama_variabel='PENDIDIKAN_X' WHERE nama_variabel='PENDIDIKAN_TERAKHIR_TAMATKAN'")
    decode_survei(1)
    c = db_koneksi_jawaban.buka_koneksi()
    nama = {r[0] for r in c.execute("SELECT DISTINCT nama_variabel FROM jawaban_responden WHERE id_survei=1")}
    assert "PENDIDIKAN_X" in nama and "PENDIDIKAN_TERAKHIR_TAMATKAN" not in nama
