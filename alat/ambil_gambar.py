"""Ambil ulang gambar panduan dari aplikasi yang sedang berjalan dengan data contoh.

    pip install playwright && playwright install chromium
    MODE_DEMO=1 streamlit run app.py --server.headless true --server.port 8599
    python alat/ambil_gambar.py
    python alat/buat_panduan.py

Tiap angka pada gambar ditempel otomatis di elemennya, sama dengan angka di teks panduan.
"""
import os
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TUJUAN = os.path.join(ROOT, "panduan", "sumber", "gambar")
ALAMAT = os.environ.get("ALAMAT", "http://localhost:8599")
WORDING = os.path.join(ROOT, "contoh_format", "wording_survei_B.xlsx")
BERKAS = os.path.join(ROOT, "demo", "data")

TEMPEL = """(kotak) => { document.querySelectorAll('.nomor-panduan').forEach(e => e.remove());
kotak.forEach(([n, x, y]) => { const d = document.createElement('div'); d.className = 'nomor-panduan'; d.textContent = n;
d.style.cssText = `position:fixed;left:${x}px;top:${y}px;width:26px;height:26px;border-radius:50%;background:#C2410C;color:#fff;
font:700 15px/26px sans-serif;text-align:center;z-index:999999;box-shadow:0 0 0 2px #fff`; document.body.appendChild(d); }); }"""


class Kamera:
    def __init__(self, g):
        self.g = g

    def tunggu(self, ms=1800):
        self.g.wait_for_timeout(ms)
        if self.g.locator('[data-testid="stException"]').count():
            sys.exit("Ada galat di halaman: " + self.g.locator('[data-testid="stException"]').first.inner_text()[:400])

    def buka(self, nama):
        self.g.get_by_test_id("stSidebarNav").get_by_text(nama, exact=True).click()
        self.tunggu(2500)

    def pilih(self, label, opsi):
        self.g.get_by_role("combobox", name=label).first.click()
        self.g.wait_for_timeout(400)
        if not self.g.get_by_role("option", name=opsi).count():  # daftar panjang: saring dengan mengetik
            self.g.keyboard.type(opsi)
        self.g.get_by_role("option", name=opsi).first.click()
        self.tunggu()

    def tombol(self, nama, **k):
        return self.g.get_by_role("button", name=nama, **k).first

    def teks(self, isi):
        return self.g.get_by_test_id("stMain").get_by_text(isi).first

    def ketik(self, label, isi):
        self.g.get_by_role("textbox", name=label).first.fill(isi)
        self.g.keyboard.press("Enter")
        self.tunggu()

    def foto(self, nama, tanda, atas=26, bawah=26, sidebar=False, sampai=None, mulai=1):
        """tanda: daftar locator, dinomori urut. Gambar dipotong dari tanda teratas sampai terbawah."""
        tinggi = self.g.viewport_size["height"]
        kotak = [t.bounding_box() for t in tanda]
        if None in kotak:
            sys.exit(f"{nama}: tanda ke-{kotak.index(None) + 1} tidak terlihat")
        if any(b["y"] < 0 or b["y"] + b["height"] > tinggi for b in kotak):
            tanda[-1].scroll_into_view_if_needed()
            self.g.wait_for_timeout(600)
            kotak = [t.bounding_box() for t in tanda]
        nomor = [[i, max(b["x"] - 30, 2), b["y"] + min(b["height"], 40) / 2 - 13] for i, b in enumerate(kotak, mulai)]
        self.g.evaluate(TEMPEL, nomor)
        semua = kotak + ([sampai.bounding_box()] if sampai else [])
        y0 = max(min(b["y"] for b in semua) - atas, 0)
        y1 = max(b["y"] + b["height"] for b in semua) + bawah
        u = self.g.viewport_size
        x0 = 0 if sidebar else 300
        lebar = u["width"] - x0
        self.g.screenshot(path=os.path.join(TUJUAN, nama), clip={"x": x0, "y": y0, "width": lebar, "height": min(y1, u["height"]) - y0})
        self.g.evaluate(TEMPEL, [])
        path = os.path.join(TUJUAN, nama)
        Image.open(path).convert("RGB").quantize(200, dither=0).save(path)  # berkas jauh lebih kecil
        print(nama)


def main():
    os.makedirs(TUJUAN, exist_ok=True)
    with sync_playwright() as p:
        jalur = os.environ.get("CHROME")
        b = p.chromium.launch(executable_path=jalur) if jalur else p.chromium.launch()
        g = b.new_context(viewport={"width": 1260, "height": 2600}, color_scheme="light", device_scale_factor=2).new_page()
        g.set_default_timeout(10000)
        k = Kamera(g)
        g.goto(ALAMAT)
        k.tunggu(5000)
        k.foto("beranda_kosong.png", [g.get_by_test_id("stMetric").first, k.tombol("Muat contoh data")], atas=150, bawah=60)
        k.tombol("Muat contoh data").click()
        g.wait_for_selector("text=Lanjutkan tinjau", timeout=60000)
        k.tunggu(6000)

        # ---- Beranda
        k.foto("beranda.png", [g.get_by_test_id("stSidebarNav"), g.get_by_test_id("stMetric").first, k.tombol("Periksa data"),
                               k.teks("Survei Layanan Kota Nirmala"), k.tombol("Lanjutkan tinjau")], sidebar=True,
               sampai=g.get_by_text("Survei Layanan Nirmala Lanjutan").last, atas=90, bawah=60)

        if "--lain" in sys.argv:  # hanya halaman selain Beranda, Upload, dan Review
            halaman_lain(k, g)
            b.close()
            return

        # ---- Upload & proses
        k.buka("Upload & proses")
        k.teks("Daftarkan survei baru").click()
        k.tunggu()
        k.foto("upload_daftar.png", [k.teks("Daftarkan survei baru"), g.get_by_role("textbox", name="Nama lengkap survei baru"),
                                     g.get_by_role("spinbutton"), k.tombol("Daftarkan survei ini")])
        k.teks("Pilih survei yang sudah terdaftar").click()
        k.tunggu()
        k.pilih("Survei yang mau diproses", "Survei Layanan Nirmala Lanjutan")
        g.locator("input[type=file]").first.set_input_files(os.path.join(BERKAS, "survei_D_nirmala_2025.sav"))
        k.tunggu(2500)
        k.ketik("Nama yang diabaikan", "Kota Nirmala, Nirmala")
        k.ketik("Ketik ulang nama survei ini", "Survei Layanan Nirmala Lanjutan")
        k.foto("upload_isian.png", [g.get_by_role("combobox", name="Survei yang mau diproses"), g.get_by_role("textbox", name="Kode singkat"),
                                    g.get_by_role("textbox", name="Nama yang diabaikan"), g.get_by_test_id("stFileUploaderDropzone").first
                                    if g.get_by_test_id("stFileUploaderDropzone").count() > 1 else g.get_by_test_id("stFileUploader").first,
                                    g.get_by_test_id("stFileUploader").nth(1), k.teks("Pengaturan lanjutan"),
                                    g.get_by_role("textbox", name="Ketik ulang nama survei ini"), k.tombol("Proses file ini")])
        k.tombol("Proses file ini").click()
        g.wait_for_selector("text=baris masuk ke antrian review", timeout=60000)
        k.tunggu(2500)
        k.foto("upload_hasil.png", [k.teks("baris masuk ke antrian review"), g.get_by_test_id("stMetric").first,
                                    k.tombol("Lanjut ke Review Pencocokan"), k.tombol("Salah upload"), k.tombol("Hapus keterangan ini")])
        k.pilih("Survei yang mau diproses", "Kepuasan Warga Arunika")
        g.locator("input[type=file]").first.set_input_files(os.path.join(BERKAS, "survei_B_arunika_2024.sav"))
        k.tunggu(2500)
        g.locator("input[type=file]").nth(1).set_input_files(WORDING)
        k.tunggu(2500)
        k.foto("upload_wording.png", [g.get_by_role("combobox", name="Kolom berisi kode"),
                                      g.get_by_role("combobox", name="Kolom berisi teks"), k.teks("kolom survei punya teks lengkap")])

        # ---- Review: satu per satu
        k.buka("Review Pencocokan")
        k.pilih("Survei aktif", "Indeks Pelayanan Sagara")
        k.foto("review_atas.png", [k.teks("Review baris baru"), g.get_by_role("combobox", name="Filter ID survei"),
                                   g.get_by_role("combobox", name="Survei aktif"), g.get_by_role("combobox", name="Filter status"),
                                   k.teks("di filter ini")])
        k.pilih("Filter status", "PII_TERDETEKSI")
        k.foto("review_pii.png", [k.tombol("Kecualikan (jangan"),
                                  k.tombol("Ini BUKAN PII"), k.tombol("Ya PII, tapi tetap simpan")], atas=230)
        k.pilih("Filter status", "REVIEW")
        for _ in range(8):
            if g.get_by_test_id("stMain").get_by_role("heading", name="P13", exact=True).count():
                break
            k.tombol("Lewati dulu").click()
            k.tunggu()
        k.foto("review_kandidat.png", [g.get_by_test_id("stMain").get_by_role("heading", name="P13", exact=True), k.teks("Skor pencocokan otomatis"),
                                       k.teks("Kolom ini punya"), k.tombol("Pilih"), k.teks("Detail (posisi")], bawah=150)
        k.teks("Detail (posisi").click()
        k.tunggu()
        k.foto("review_ganti_nama.png", [k.teks("Detail (posisi"), k.teks("Ganti nama (TANPA")], atas=80, bawah=120)
        k.teks("Detail (posisi").click()
        k.teks("Lihat kolom sebelum").click()
        k.tunggu()
        k.foto("review_konteks.png", [k.teks("Lihat kolom sebelum")], sampai=g.get_by_test_id("stMain").get_by_role("heading", name="P13", exact=True), bawah=70)
        k.teks("Lihat kolom sebelum").click()
        k.tunggu()
        k.foto("review_bawah.png", [g.get_by_role("textbox", name="Nama variabel baru"), k.tombol("Simpan sebagai variabel baru"),
                                    k.tombol("Tidak ada yang cocok"), k.teks("Cari langsung kode"), k.tombol("Lewati dulu"),
                                    k.tombol("Hapus kolom ini"), k.tombol("Ini sebenarnya evaluasi")])
        k.teks("Cari langsung kode").click()
        k.tunggu()
        k.ketik("Cari kode standar", "masalah kota")
        k.foto("review_cari.png", [k.teks("Cari langsung kode"), g.get_by_role("textbox", name="Cari kode standar"),
                                   g.get_by_test_id("stMain").get_by_role("button", name="Pilih").last], bawah=40)
        k.pilih("Filter status", "KANDIDAT_BARU")
        for _ in range(12):
            if g.get_by_text("TERKUNCI").count():
                break
            k.tombol("Lewati dulu").click()
            k.tunggu()
        k.foto("review_anak.png", [k.teks("Induk pertanyaan ini"), k.teks("TERKUNCI")], bawah=60)
        k.pilih("Survei aktif", "Kepuasan Warga Arunika")
        k.pilih("Filter status", "REVIEW_SET")
        k.foto("review_set.png", [k.teks("slot-1 tersambung"), k.tombol("Setujui otomatis"), k.teks("Ubah nama manual")], atas=210)

        # ---- Review: mode lain
        k.teks("Setujui sekaligus").click()
        k.tunggu(2500)
        k.foto("review_sekaligus.png", [g.get_by_role("combobox", name="Filter kategori skor"), k.tombol("Centang semua"), k.tombol("Kosongkan semua"),
                                        g.get_by_test_id("stMain").get_by_role("checkbox").first], bawah=330)
        k.foto("review_sekaligus_aksi.png", [k.tombol("Setujui "), g.get_by_role("button", name="Hapus ").last], atas=110)
        k.teks("Cek Evaluasi Entitas").click()
        k.tunggu(2500)
        k.foto("review_entitas.png", [k.tombol("Ini KELIRU masuk sini")], atas=260, bawah=150)
        k.teks("Export ke Excel").click()
        k.tunggu(2500)
        k.tombol("Buat file Excel").click()
        k.tunggu(2500)
        k.foto("review_ekspor.png", [g.get_by_text("Filter status").last, g.get_by_text("Filter keputusan").last, k.tombol("Buat file Excel"),
                                     k.tombol("Download Excel")], bawah=30)
        k.teks("Riwayat (konfirmasi").click()
        k.tunggu(2500)
        k.foto("review_riwayat.png", [k.teks("Batalkan SEMUA"), k.tombol("Batalkan (undo)")], bawah=230)
        k.teks("Kelola antrian").click()
        k.tunggu(2500)
        k.foto("review_kelola.png", [k.teks("Status penyelesaian survei"), k.teks("Re-scan antrian (proses")],
               sampai=k.tombol("Re-scan baris BELUM"))
        k.foto("review_kelola_bawah.png", [k.teks("Riwayat operasi"), k.teks("Hati-hati, menghapus antrian"), k.teks("Kolom yang sudah dihapus")],
               bawah=60, mulai=3)
        halaman_lain(k, g)
        b.close()


def halaman_lain(k, g):
    utama = g.get_by_test_id("stMain")

    # ---- Evaluasi Entitas
    k.buka("Evaluasi Entitas")
    k.foto("entitas_atas.png", [g.get_by_test_id("stMetric").nth(i) for i in range(5)], atas=60)
    grup = utama.get_by_test_id("stExpander").first
    grup.locator("summary").click()
    k.tunggu()
    k.foto("entitas_gabung.png", [k.tombol("Centang semua"), k.tombol("Gabung SEMUA"), grup, k.teks("Ikutkan di mode"),
                                  g.get_by_role("textbox", name="Nama variabel final"), k.tombol("Gabung jadi 1"), k.tombol("Pisah per survei")], atas=120)
    k.teks("Lihat semua").click()
    k.tunggu()
    k.foto("entitas_lokal.png", [k.teks("Lihat semua"), k.tombol("Setujui sekaligus, semua")], atas=170)

    # ---- Decode Data
    k.buka("Decode Data")
    k.pilih("Survei", "Kepuasan Warga Arunika")
    k.teks("Saya sudah memeriksa").click()
    k.tunggu()
    k.foto("decode_tarik.png", [g.get_by_role("tab", name="Tarik Data"), g.get_by_role("combobox", name="Survei").first, k.teks("File siap dipakai"),
                                k.teks("Ganti file ini"), k.teks("Terakhir ditarik"), k.teks("Saya sudah memeriksa"), k.tombol("Tarik Semua Jawaban"),
                                k.teks("Zona berbahaya")])
    k.tombol("Tarik Semua Jawaban").click()
    g.wait_for_selector("text=Berhasil ditarik", timeout=60000)
    k.tunggu(2500)
    k.foto("decode_hasil.png", [g.get_by_test_id("stMetric").first, k.teks("Identitas responden"),
                                k.teks("kolom di file ini belum tertarik"), k.tombol("Hapus keterangan ini")], atas=30)
    k.teks("Zona berbahaya").click()
    k.tunggu()
    k.foto("decode_hapus.png", [k.teks("akan DIHAPUS PERMANEN"), g.get_by_role("textbox", name="untuk konfirmasi").first,
                                k.tombol("Hapus data jawaban")], atas=120)
    g.get_by_role("tab", name="Lihat Database").click()
    k.tunggu(3000)
    k.teks("Filter (opsional").click()
    k.tunggu()
    k.foto("decode_lihat.png", [k.teks("Survei sudah di-decode"), k.teks("Rincian per survei"), k.teks("Filter (opsional"), k.teks("Bentuk tampilan"),
                                k.tombol("Unduh hasil ini"), k.tombol("Siapkan file Excel")])
    k.teks("Lebar (1 baris").click()
    k.tunggu(3000)
    k.foto("decode_lebar.png", [utama.get_by_test_id("stDataFrame").locator("visible=true").last], atas=60)
    g.get_by_role("tab", name="Info Skala").click()
    k.tunggu(2500)
    k.foto("decode_skala.png", [k.teks("jenis skalanya"), g.get_by_role("combobox", name="Cari variabel tertentu"),
                                utama.get_by_test_id("stDataFrame").locator("visible=true").last], atas=60)

    # ---- Saran tertulis
    k.buka("Saran tertulis")
    g.wait_for_selector("text=Perlu diperiksa", timeout=60000)
    k.tunggu(3000)
    k.foto("saran_pilih.png", [k.teks("Sumber jawaban"), g.get_by_role("combobox", name="Pertanyaan terbuka"), k.teks("Contoh untuk melatih"),
                               k.teks("Dilatih dari")], atas=60)
    k.foto("saran_hasil.png", [g.get_by_test_id("stMetric").first, g.get_by_test_id("stVegaLiteChart"), k.teks("Persentase per survei")],
           sampai=k.teks("Tiap jawaban masuk"), atas=60)
    k.foto("saran_periksa.png", [k.teks("Tampilkan yang perlu"), utama.get_by_test_id("stDataFrame").last, k.tombol("koreksi dan latih ulang"),
                                 k.tombol("Unduh hasil (.xlsx)")], atas=110)

    # ---- Kelola variabel
    k.buka("Kelola variabel")
    k.foto("variabel_matriks.png", [k.teks("Lihat matriks silang"), g.get_by_role("textbox", name="Cari nama variabel"),
                                    g.get_by_role("combobox", name="Urutkan berdasarkan"), k.teks("Hanya yang posisinya"), k.teks("Tinggi tabel"),
                                    utama.get_by_test_id("stDataFrame").locator("visible=true").first])
    k.teks("Ganti nama variabel ini").click()
    k.tunggu()
    k.foto("variabel_detail.png", [g.get_by_role("combobox", name="Pilih variabel"), g.get_by_role("textbox", name="Nama baru"), k.tombol("Simpan nama baru"),
                                   g.get_by_role("spinbutton").first, k.tombol("Simpan posisi")], atas=70)
    k.teks("Rename massal (export").click()
    k.tunggu()
    k.tombol("Buat file Excel untuk rename").click()
    k.tunggu()
    k.foto("variabel_rename.png", [k.tombol("Buat file Excel untuk rename"), k.tombol("Download Excel_Rename"), g.get_by_test_id("stFileUploader").first], atas=90)
    k.teks("Export daftar variabel").click()
    k.tunggu()
    k.foto("variabel_ekspor.png", [k.teks("Kecualikan variabel yang"), k.tombol("Buat file Excel")], atas=100)
    k.teks("Gabung 2 variabel").click()
    k.tunggu()
    k.pilih("Variabel PERTAMA", "PUAS_BIAYA_ANGKUTAN_UMUM")
    k.pilih("Variabel KEDUA", "PUAS_BIAYA_AIR_BERSIH")
    k.foto("variabel_gabung.png", [g.get_by_role("combobox", name="Variabel PERTAMA"), g.get_by_role("combobox", name="Variabel KEDUA"),
                                   k.teks("KEDUANYA punya"), g.get_by_role("textbox", name="Nama variabel hasil"),
                                   k.tombol("abungkan")], atas=60)
    k.teks("Pisahkan alias (beda").click()
    k.tunggu()
    k.ketik("Cari variabel (nama", "angkutan umum")
    k.tombol("Lihat alias").click()
    k.tunggu()
    k.teks("Pisahkan kolom ini").click()
    k.tunggu()
    k.foto("variabel_pisah.png", [k.tombol("Tutup, cari variabel lain"), k.teks("Pisahkan kolom ini"), k.teks("Jadikan variabel baru"),
                                  g.get_by_role("textbox", name="Nama variabel baru").first, k.tombol("Pisahkan jadi variabel baru"),
                                  k.teks("Riwayat pisah/hapus alias (per")])

    # ---- Kelola survei
    k.buka("Kelola survei")
    k.foto("survei_daftar.png", [g.get_by_placeholder("Cari ID"), g.get_by_placeholder("Ketik nama"),
                                 g.get_by_role("combobox", name="Filter tahun"), k.teks("Survei Layanan Kota Nirmala"), k.teks("Kelola survei ini")],
           sampai=k.teks("Kepuasan Warga Arunika"), bawah=40)
    kartu = utama.get_by_test_id("stExpander").nth(1)
    kartu.locator("summary").click()
    k.tunggu()
    kartu.locator("input[type=file]").first.set_input_files(WORDING)
    k.tunggu(3000)
    k.tombol("Simpan berkas wording ini").click()
    k.tunggu(3000)
    kartu = utama.get_by_test_id("stExpander").nth(1)
    k.tombol("Cek dulu").click()
    k.tunggu(5000)
    k.foto("survei_wording.png", [k.teks("teks lengkap tersimpan"), kartu.get_by_test_id("stFileUploader"), k.tombol("Simpan berkas wording"), k.tombol("Re-scan survei ini pakai"),
                                  k.tombol("Cek dulu")], atas=90, bawah=30)
    if g.get_by_text("label yang tercentang").count():
        k.foto("survei_tambal.png", [k.tombol("Centang semua"), k.teks("karakter)"), g.get_by_role("textbox", name="konfirmasi penambalan"),
                                     k.tombol("label yang tercentang")], atas=90)
    kartu.get_by_role("tab", name="Edit / hapus").click()
    k.tunggu()
    k.foto("survei_edit.png", [kartu.get_by_role("textbox", name="Nama survei").first, kartu.get_by_role("spinbutton", name="Tahun"),
                               kartu.get_by_role("textbox", name="Wilayah"), kartu.get_by_role("combobox", name="Metode"),
                               kartu.get_by_role("button", name="Simpan perubahan"), kartu.get_by_text("Zona berbahaya"),
                               kartu.get_by_role("textbox", name="konfirmasi hapus"), kartu.get_by_role("button", name="Hapus survei ini secara")])

    # ---- Pemeriksaan data, Setelan, Asisten, Cara kerja
    k.buka("Pemeriksaan data")
    k.tombol("Jalankan semua").click()
    k.tunggu(3000)
    k.foto("periksa.png", [k.tombol("Jalankan semua"), k.teks("pemeriksaan aman"), k.teks("Nama variabel ganda"), k.teks("Variabel dengan tepat 1")], bawah=70)
    k.buka("Setelan")
    k.foto("setelan.png", [k.teks("Aktif:"), k.teks("Lihat isinya"), k.tombol("Unduh sebagai titik awal"), g.get_by_role("combobox", name="Ganti ke aturan"),
                           k.tombol("Pakai aturan ini"), k.teks("Tampilkan penjelasan tambahan")], atas=60, bawah=50)
    k.buka("Cara kerja & akurasi")
    k.foto("cara_kerja.png", [g.get_by_role("textbox", name="Pertanyaan 1"), g.get_by_role("textbox", name="Pertanyaan 2"),
                              g.get_by_test_id("stMetric").first, k.teks("Diblokir pengaman")], atas=60)
    k.buka("Asisten bantuan")
    k.tunggu(3000)
    g.get_by_test_id("stExpander").first.locator("summary").click()
    k.tunggu()
    g.get_by_text("Server model", exact=True).first.click()
    k.tunggu()
    k.foto("asisten_model.png", [k.tombol("Unduh buku panduan"), g.get_by_text("Cara menjawab").first, g.get_by_role("textbox", name="Alamat server"),
                                 g.get_by_role("textbox", name="Kunci API"), k.tombol("Cek koneksi"), g.get_by_role("textbox", name="Nama model")])


if __name__ == "__main__":
    main()
