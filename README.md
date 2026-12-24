# Integrasi Data Survei

Menyatukan banyak survei yang menanyakan hal sama dengan cara berbeda.

**[Coba aplikasinya](https://integrasi-data-survei-pehkkmi4xrfmqbrwlfpw2y.streamlit.app/)** (tekan **Muat contoh data** di Beranda) · [Buku panduan (PDF)](panduan/Panduan.pdf)

![Beranda](docs/beranda.png)

## Masalahnya

Lembaga survei biasanya menyimpan puluhan data lama yang sulit digabung. Kode kolomnya berbeda, dan pertanyaan yang sama ditulis dengan kalimat berbeda:

| Survei | Kode | Pertanyaan |
|---|---|---|
| Kota Nirmala 2023 | `Q8` | Seberapa puas Ibu/Bapak dengan ketepatan waktu angkutan umum? |
| Kota Arunika 2024 | `C_1` | Seberapa puas Anda dengan ketepatan waktu transportasi umum? |
| Kota Nirmala 2025 | `V4` | Seberapa puas Anda dengan angkutan umum yang datang tepat waktu? |

Mencocokkannya satu per satu untuk ratusan kolom melelahkan dan rawan salah. Kemiripan teks saja juga tidak cukup: "biaya angkutan" dan "keamanan angkutan" hampir kembar hurufnya, padahal pertanyaannya berbeda.

## Yang dilakukan aplikasi ini

1. **Menebak** kolom mana yang menanyakan hal sama, dari kemiripan teks, sinonim, dan pengaman topik.
2. **Meminta manusia memutuskan** yang meragukan, dengan lima kandidat teratas dan riwayat yang bisa dibatalkan.
3. **Menyatukan jawaban** responden ke satu database format panjang.

Fitur lain:

- **Evaluasi Entitas** untuk pertanyaan yang diulang bagi banyak nama (layanan, merek, produk, tokoh).
- **Aturan yang bisa diganti** lewat JSON, tanpa mengubah kode. Tersedia contoh untuk [layanan publik dan opini publik](aturan/).
- **Berkas wording** untuk label yang terpotong 256 karakter di SPSS, dalam format apa pun ([contoh](contoh_format/)).
- **Deteksi data pribadi**, supaya nama dan nomor telepon tidak ikut tergabung.
- **Klasifikasi saran tertulis** dengan *machine learning*: jawaban bebas responden dikelompokkan otomatis, yang meragukan diperiksa manusia, dan koreksinya dipakai melatih ulang.
- **[Buku panduan PDF](panduan/Panduan.pdf)** bergambar, disusun dari naskah di `panduan/sumber/` dengan `alat/buat_panduan.py`.
- **Asisten bantuan** yang mencari jawaban langsung di PDF itu dan menampilkan halamannya, dengan BM25 dan model yang belajar dari contoh pertanyaan. Bisa tanpa AI, atau memakai model Anda sendiri.

![Review](docs/review.png)

![Halaman Saran tertulis](docs/saran.png)

## Seberapa akurat?

| Varian | Presisi (uji) | Cakupan otomatis (uji) | Cakupan + review (uji) |
|---|---|---|---|
| Kemiripan teks saja | 80% (8/10) | 53% (8/15) | 87% |
| + sinonim | 75% (9/12) | 60% (9/15) | 87% |
| + pengaman topik | 89% (8/9) | 53% (8/15) | 93% |
| Lengkap | 90% (9/10) | 60% (9/15) | 93% |

*Presisi*: dari yang dicocokkan otomatis, berapa yang benar. *Cakupan*: dari pasangan yang seharusnya ada, berapa yang tertangkap.

**Batasannya.** Datanya fiktif, kecil (15 pasangan pada data uji), dan ditulis oleh pembuat aplikasi ini. Data uji ditulis setelah aturannya selesai, dan aturannya tidak disetel lagi sesudahnya. Anggap angka ini sebagai gambaran sumbangan tiap komponen, bukan jaminan untuk survei lain. Hasil lengkap: `python -m evaluasi.ukur`.

### Bagian machine learning

| Tugas | Pembanding sederhana | Model yang dipakai |
|---|---|---|
| Kategori saran tertulis (90 kalimat uji) | 56% (kata kunci) | 80% (TF-IDF kata + potongan huruf, regresi logistik) |
| Subbab yang tepat di urutan pertama (40 pertanyaan uji) | 40% (BM25) | 72% (BM25 + regresi logistik) |

Semua kalimat latih dan ujinya karangan saya. Sebagian contoh latih ditulis setelah saya melihat kesalahan versi pertama pada data uji, jadi angka ini cenderung optimistis. Hitung ulang dengan `python -m evaluasi.ukur_saran` dan `python -m evaluasi.ukur_asisten`.

## Mencoba di komputer sendiri

```bash
pip install -r requirements.txt
streamlit run app.py
```

Lalu tekan **Muat contoh data** di Beranda. Perlu Python 3.10 atau lebih baru.

| Opsional | Caranya |
|---|---|
| Enkripsi database | `pip install -r requirements-enkripsi.txt`, lalu buat `data_lokal/db_key.txt` berisi sandi sebelum memakai aplikasi |
| Asisten dengan Ollama atau LM Studio | Nyalakan servernya, lalu isi alamatnya di Asisten bantuan |
| Asisten dengan berkas GGUF | `pip install -r requirements-llm.txt`, lalu unggah modelnya di Asisten bantuan |

## Memasang di Streamlit Community Cloud

1. Dorong repo ini ke GitHub.
2. Buat aplikasi baru di share.streamlit.io, pilih repo ini dan berkas `app.py`.
3. Di **Advanced settings > Secrets**, isi `MODE_DEMO = "1"`.

`MODE_DEMO` wajib untuk pemakaian umum. Dengan itu tiap pengunjung mendapat database sementaranya sendiri, dan unggahan model serta aturan dimatikan. Tanpa itu, semua pengunjung berbagi satu database.

## Susunan kode

| Lokasi | Isi |
|---|---|
| `algoritma_pencocokan_variabel.py` | Membersihkan label, mengenali jenis kolom, mengukur kemiripan |
| `cocokkan_survei_ke_master.py` | Alur satu survei dari berkas sampai antrian review |
| `aturan_pencocokan.py`, `aturan/` | Aturan per bidang survei |
| `app_lib/` | Penyimpanan, evaluasi entitas, penarikan jawaban, asisten, tampilan |
| `pages_app/` | Halaman Streamlit |
| `demo/`, `evaluasi/`, `tests/` | Data fiktif, pengukuran akurasi, pengujian |

```bash
pip install -r requirements-dev.txt
pytest
```

## Asal-usul

Dikembangkan dari sistem yang saya buat saat magang, dengan izin. Untuk versi ini, data, contoh, dan panduannya dibuat baru, dan aturannya disusun ulang. Semua kota, layanan, dan responden di repo ini karangan.
