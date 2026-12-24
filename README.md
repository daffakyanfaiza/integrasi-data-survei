# Integrasi Data Survei

[![Uji](https://github.com/daffakyanfaiza/integrasi-data-survei/actions/workflows/uji.yml/badge.svg)](https://github.com/daffakyanfaiza/integrasi-data-survei/actions/workflows/uji.yml)

Aplikasi untuk menyatukan banyak data survei yang menanyakan hal sama, tetapi dengan kode kolom dan kalimat yang berbeda-beda.

**[Coba aplikasinya](https://integrasi-data-survei-pehkkmi4xrfmqbrwlfpw2y.streamlit.app/)** · **[Buku panduan (PDF)](panduan/Panduan.pdf)** · [Asal-usul](#asal-usul) · [Cara kerja](#cara-kerja) · [Seberapa akurat](#seberapa-akurat) · [Memasang sendiri](#memasang-di-komputer-sendiri)

![Halaman Beranda](docs/beranda.png)

> **In English:** a Streamlit app that harmonizes survey datasets whose column codes and question wording differ. It suggests which columns ask the same thing, lets a person review the uncertain ones, merges the answers into one database, and classifies open-ended responses with machine learning. All data here is fictional.

## Masalah yang diselesaikan

Satu pertanyaan bisa ditulis berbeda di tiap survei:

| Survei | Kode kolom | Pertanyaan |
|---|---|---|
| Kota Nirmala 2023 | `Q8` | Seberapa puas Ibu/Bapak dengan ketepatan waktu angkutan umum? |
| Kota Arunika 2024 | `C_1` | Seberapa puas Anda dengan ketepatan waktu transportasi umum? |
| Kota Nirmala 2025 | `V4` | Seberapa puas Anda dengan angkutan umum yang datang tepat waktu? |

Akibatnya:

- **Analisis antar survei merepotkan.** Tiap survei ada di berkas sendiri, jadi tidak bisa langsung dibandingkan antar tahun atau antar kota.
- **Mencocokkannya melelahkan.** Satu survei bisa punya ratusan kolom, dan semuanya harus dibaca satu per satu.
- **Kemiripan teks saja menjebak.** "Biaya angkutan umum" dan "keamanan angkutan umum" hampir kembar hurufnya, padahal pertanyaannya berbeda. Salah gabung merusak data tanpa terlihat.

## Asal-usul

Proyek ini berawal dari magang saya. Data surveinya tersebar di banyak berkas, dengan kode kolom dan kalimat pertanyaan yang berbeda-beda. Setiap kali ingin menganalisis beberapa survei sekaligus, kolomnya harus dicocokkan dulu satu per satu.

Saya membuat sistem ini sendiri untuk mengumpulkan semuanya ke satu database. Saat magang, saya membandingkan waktunya dengan cara manual pada dua berkas survei:

| Berkas | Manual | Dengan sistem | Lebih singkat |
|---|---|---|---|
| Pertama | 135 menit | 24 menit | 82% |
| Kedua | 151 menit | 30 menit | 80% |
| **Rata-rata** | **143 menit** | **27 menit** | **81%** |

Ini baru dua kali uji, dengan versi awal sistemnya. Berkas kedua lebih lama pada kedua cara, karena data pembandingnya sudah lebih banyak.

Versi di repo ini disusun ulang sebagai portofolio, dengan izin tempat magang. Yang berubah dari versi awalnya:

- **Tidak ada data asli.** Semua survei, kota, layanan, responden, dan jawaban di repo ini karangan.
- **Tidak terikat satu bidang.** Istilah khusus dipindahkan ke berkas aturan, jadi mesinnya bisa dipakai untuk survei lain.
- **Ditambah** klasifikasi saran tertulis, pengukuran akurasi, dan mode demo untuk umum. Asisten dan buku panduannya disusun ulang.

## Cobalah dalam lima menit

1. Buka [aplikasinya](https://integrasi-data-survei-pehkkmi4xrfmqbrwlfpw2y.streamlit.app/), lalu tekan **Muat contoh data**. Empat survei fiktif akan muncul, dari yang sudah selesai sampai yang belum diproses.
2. Buka **Review Pencocokan** dan pilih survei *Indeks Pelayanan Sagara*. Lihat tebakan sistem, skornya, dan kandidatnya.
3. Buka **Decode Data > Lihat Database** untuk melihat jawaban dari beberapa survei dalam satu tabel.
4. Buka **Saran tertulis** untuk melihat jawaban bebas yang dikelompokkan otomatis.
5. Buka **Cara kerja & akurasi**, lalu bandingkan dua kalimat buatan Anda sendiri.

Tiap pengunjung mendapat ruang data sementara sendiri. Jangan mengunggah data asli ke demo ini.

## Cara kerja

```mermaid
flowchart LR
    A[Berkas survei<br/>SPSS, Excel, CSV] --> B[Kenali jenis kolom<br/>pisahkan data pribadi]
    B --> C[Bandingkan dengan<br/>variabel yang ada]
    C --> D{Seberapa mirip?}
    D -->|skor 0,8 ke atas| E[Saran: cocok]
    D -->|0,5 sampai 0,8| F[Saran: ragu]
    D -->|di bawah 0,5| G[Saran: variabel baru]
    E --> H[Manusia memutuskan]
    F --> H
    G --> H
    H --> I[(Database gabungan)]
    I --> J[Unduh CSV atau Excel]
    I --> K[Kelompokkan<br/>saran tertulis]
```

Skornya dihitung dalam tiga langkah:

1. **Bersihkan.** Kode, nama daerah, dan sapaan dibuang. Kata yang searti disamakan, misalnya "tarif" dan "biaya".
2. **Periksa topik.** Bila satu kalimat membahas *biaya* dan yang lain *waktu*, skornya dipaksa 0, semirip apa pun kalimatnya.
3. **Ukur kemiripan.** Tiap kolom dipasangkan dengan paling banyak satu variabel, mendahulukan skor tertinggi.

Tidak ada kolom yang digabung tanpa persetujuan. Sistem hanya memberi saran, dan keputusan bisa dibatalkan lewat mode **Riwayat**.

![Kandidat pasangan untuk satu kolom](docs/review.png)

## Fitur

| Halaman | Kegunaan |
|---|---|
| **Upload & proses** | Membaca SPSS, Excel, dan CSV. Label SPSS yang terpotong di 256 karakter bisa dilengkapi dengan berkas teks kuesioner |
| **Review Pencocokan** | Meninjau tebakan satu per satu atau sekaligus, dengan riwayat dan pembatalan |
| **Evaluasi Entitas** | Menangani pertanyaan yang diulang untuk banyak nama, misalnya kepuasan pada layanan A, B, dan C |
| **Decode Data** | Menerjemahkan kode angka menjadi teks dan menyatukannya lintas survei |
| **Saran tertulis** | Mengelompokkan jawaban bebas dengan *machine learning*, dan belajar dari koreksi pengguna |
| **Kelola variabel** | Mengganti nama, menggabung, dan memisah variabel |
| **Pemeriksaan data** | Mencari hal janggal, misalnya satu variabel yang diisi dua pertanyaan |
| **Setelan** | Mengganti [aturan pencocokan](aturan/) lewat JSON, tanpa mengubah kode. Tersedia contoh untuk layanan publik dan survei merek |
| **Asisten bantuan** | Mencari jawaban di buku panduan dan menampilkan halamannya. Bisa tanpa AI, atau dengan model sendiri lewat Ollama, LM Studio, atau berkas GGUF |

### Mengelompokkan saran tertulis

Jawaban seperti "antre di puskesmas terlalu lama" masuk ke kategori *Waktu dan antrean*. Yang meragukan ditandai untuk diperiksa, dan koreksinya dipakai melatih ulang model.

![Hasil pengelompokan saran](docs/saran.png)

### Asisten yang menjawab dari buku panduan

![Asisten menampilkan halaman panduan](docs/asisten.png)

## Buku panduan

[`panduan/Panduan.pdf`](panduan/Panduan.pdf) menjelaskan semua halaman dengan gambar bernomor. Yang sering dicari:

| Ingin tahu tentang | Bab |
|---|---|
| Mencoba aplikasi dari nol | 1. Mulai cepat |
| Letak sebuah fitur | 2. Peta aplikasi |
| Mengunggah dan menyiapkan berkas | 4. Upload & proses |
| Memutuskan kolom yang meragukan | 5. Review Pencocokan, 20. Cara kerja yang disarankan |
| Kenapa sistem menebak begitu | 14. Cara kerja mesin pencocokan |
| Masalah dan pesan di layar | 16. Memecahkan masalah, 17. Arti pesan di layar |
| Contoh lengkap dari awal sampai akhir | 18. Contoh kasus |

PDF ini disusun dari naskah di [`panduan/sumber/`](panduan/sumber/). Untuk menyusunnya ulang: `pip install reportlab pillow`, lalu `python alat/buat_panduan.py`.

## Seberapa akurat

Semua angka berasal dari data karangan saya. Anggap sebagai gambaran sumbangan tiap komponen, bukan jaminan untuk survei lain.

### Pencocokan pertanyaan

Diukur pada 15 pasangan yang ditulis setelah aturannya selesai. Aturannya tidak disetel lagi sesudahnya.

| Cara | Presisi | Cakupan otomatis | Cakupan + tinjauan manusia |
|---|---|---|---|
| Kemiripan teks saja | 80% (8/10) | 53% (8/15) | 87% |
| + sinonim | 75% (9/12) | 60% (9/15) | 87% |
| + pengaman topik | 89% (8/9) | 53% (8/15) | 93% |
| **Lengkap** | **90% (9/10)** | **60% (9/15)** | **93%** |

*Presisi*: dari yang dicocokkan otomatis, berapa yang benar. *Cakupan*: dari pasangan yang seharusnya ada, berapa yang tertangkap. Presisi diutamakan, karena salah gabung lebih sulit ditemukan daripada pasangan yang terlewat.

### Bagian machine learning

| Tugas | Pembanding sederhana | Model yang dipakai |
|---|---|---|
| Kategori saran tertulis, 90 kalimat uji | 56% (kata kunci) | **80%** (TF-IDF kata + potongan huruf, regresi logistik) |
| Subbab panduan yang tepat di urutan pertama, 40 pertanyaan uji | 40% (BM25) | **72%** (BM25 + regresi logistik) |

Sebagian contoh latih ditulis setelah saya melihat soal ujinya, jadi kedua angka ini cenderung optimistis.

Hitung ulang dengan `python -m evaluasi.ukur`, `python -m evaluasi.ukur_saran`, dan `python -m evaluasi.ukur_asisten`.

### Keterbatasan

- Topik yang tidak ada di berkas aturan tidak terlindungi. Contohnya, pertanyaan tentang *kebersihan* angkutan masih dicocokkan ke *biaya* angkutan.
- Kalimat yang maksudnya sama tetapi hampir tidak punya kata yang sama akan dianggap berbeda.
- Data pribadi dikenali dari label kolomnya, bukan dari isinya.
- Tiap saran tertulis hanya masuk ke satu kategori.
- Aplikasi dirancang untuk satu peninjau pada satu waktu.

## Memasang di komputer sendiri

Perlu Python 3.10 atau lebih baru.

```bash
git clone https://github.com/daffakyanfaiza/integrasi-data-survei.git
cd integrasi-data-survei
pip install -r requirements.txt
streamlit run app.py
```

Data tersimpan di folder `data_lokal/` di komputer Anda, dan tidak ikut ke GitHub.

| Tambahan | Caranya |
|---|---|
| Mengunci database dengan sandi | `pip install -r requirements-enkripsi.txt`, lalu buat `data_lokal/db_key.txt` berisi sandi **sebelum** aplikasi dipakai |
| Asisten dengan Ollama atau LM Studio | Nyalakan servernya, lalu isi alamatnya di Asisten bantuan |
| Asisten dengan berkas GGUF | `pip install -r requirements-llm.txt`, lalu pilih modelnya di Asisten bantuan |

### Menyiapkan berkas survei

- **SPSS (`.sav`)**: langsung dipakai. Kode, label, dan arti jawabannya dibaca otomatis.
- **Excel atau CSV**: baris 1 kode kolom, baris 2 teks pertanyaan, baris 3 dan seterusnya jawaban.

Contohnya ada di [`contoh_format/`](contoh_format/).

<details>
<summary>Memasang untuk umum di Streamlit Community Cloud</summary>

1. *Fork* repo ini, lalu buat aplikasi baru di [share.streamlit.io](https://share.streamlit.io) dengan berkas utama `app.py`.
2. Di **Advanced settings > Secrets**, isi `MODE_DEMO = "1"`.

`MODE_DEMO` wajib untuk pemakaian umum. Dengan itu tiap pengunjung mendapat database sementaranya sendiri, dan pengunggahan model serta aturan dimatikan. Tanpa itu, semua pengunjung berbagi satu database.

</details>

## Susunan repo

| Lokasi | Isi |
|---|---|
| `app.py` | Titik masuk dan daftar halaman |
| `pages_app/` | Satu berkas untuk satu halaman |
| `inti/` | Mesin pencocokan, pembaca aturan, koneksi dan skema database |
| `app_lib/` | Alur kerja, penarikan jawaban, klasifikasi saran, asisten, tampilan |
| `aturan/` | Aturan pencocokan per bidang survei |
| `demo/` | Pembuat survei fiktif, data latih, dan data uji saran |
| `evaluasi/` | Pengukuran akurasi dan hasilnya |
| `panduan/` | Buku panduan dan naskahnya |
| `alat/` | Penyusun buku panduan dan pengambil gambarnya |
| `tests/` | Pengujian otomatis, dijalankan di setiap push |

Menjalankan pengujian:

```bash
pip install -r requirements-dev.txt
pytest
```

Dibuat dengan Python, Streamlit, SQLite, pandas, dan scikit-learn.

## Penulis

**Daffa Kyanfaiza** · [GitHub](https://github.com/daffakyanfaiza)
