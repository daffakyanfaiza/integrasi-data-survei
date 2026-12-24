# Evaluasi Entitas

## Kegunaan halaman Evaluasi Entitas
Halaman ini untuk pertanyaan yang sama tetapi ditanyakan tentang banyak nama: "Seberapa puas Anda dengan layanan **Klinik Sehati**?", lalu "... layanan **Aplikasi SiapWarga**?".

Kalimatnya hampir kembar, sehingga pencocokan teks biasa akan mencampurnya. Halaman ini memisahkan dua hal, yaitu **jenis** pertanyaannya (misalnya KEPUASAN) dan **nama entitasnya** (misalnya KLINIK SEHATI), lalu menggabungkan pasangan yang sama dari survei berbeda.

Kolom seperti ini hanya bisa disetujui di sini, dan tidak ikut tertarik di **Decode Data** sebelum disetujui.

## Pertanyaan apa saja yang masuk ke sini
Entitas bisa berupa layanan, merek, produk, instansi, atau tokoh. Dengan aturan bawaan untuk layanan publik, yang dikenali adalah:

| Jenis | Contoh pertanyaan |
|---|---|
| `KEPUASAN` | Seberapa puas Anda dengan layanan Klinik Sehati? |
| `ALASAN_TIDAK_PUAS` | Mengapa Anda tidak puas dengan layanan Klinik Sehati? |
| `PERNAH_PAKAI` | Apakah Anda pernah menggunakan Aplikasi SiapWarga? |
| `REKOMENDASI` | Apakah Anda akan merekomendasikan Klinik Sehati kepada teman? |
| `SIFAT` | Apakah Klinik Sehati tergolong mahal? |

Nama entitas harus diawali huruf besar. Itu yang membedakan nama dari kata biasa seperti "biaya layanan". Polanya bisa diubah lewat berkas aturan, lihat [[Isi berkas aturan]].

## Membaca angka di bagian atas
Halaman ini menampilkan kolom dari **semua** survei sekaligus, bukan satu survei saja.

![Lima angka ringkasan Evaluasi Entitas](gambar/entitas_atas.png)

1. **Menunggu**: jumlah kolom yang belum diputuskan.
2. **Lintas survei**: entitas yang muncul di lebih dari satu survei. Perlu keputusan Anda.
3. **Ganda**: pertanyaan yang sama muncul dua kali dalam satu survei.
4. **Satu survei**: entitas yang hanya muncul di satu survei. Bisa disetujui sekaligus.
5. **Tidak dikenali**: tampak seperti pertanyaan entitas, tetapi namanya tidak berhasil dibaca.

## Menggabungkan entitas yang sama dari beberapa survei
Lihat bagian **1. Kandidat gabung lintas survei**. Klik judul grup untuk membukanya.

![Satu grup yang muncul di dua survei](gambar/entitas_gabung.png)

1. **Centang semua** dan **Kosongkan semua centang** untuk memilih grup.
2. **Gabung SEMUA yang tercentang** menyetujui banyak grup sekaligus.
3. Judul grup: nama entitas, jenis pertanyaan, jumlah survei, nama variabel, dan apakah variabelnya sudah ada.
4. **Ikutkan di mode sekaligus** menentukan apakah grup ini ikut tombol nomor 2.
5. **Nama variabel final** bisa diubah sebelum disetujui.
6. **Gabung jadi 1 variabel** bila memang merujuk ke hal yang sama.
7. **Pisah per survei** bila hanya kebetulan bernama sama. Tiap survei mendapat variabel sendiri dengan akhiran `_S` dan nomor ID surveinya.

## Gabung atau pisah entitas
Keterangan provinsi pada judul grup adalah petunjuk, bukan keputusan:

| Keterangan | Saran |
|---|---|
| Semua di provinsi yang sama | Kemungkinan besar memang sama. Gabungkan. |
| Provinsi beda | Periksa. "Klinik Melati" di dua kota bisa jadi dua klinik berbeda. Aplikasi nasional tetap satu. |
| Provinsi belum terisi | Lengkapi di **Kelola survei** supaya petunjuknya muncul. |

## Menyetujui entitas yang hanya ada di satu survei
Lihat bagian **2. Kandidat lokal (hanya 1 survei)**.

![Kandidat lokal](gambar/entitas_lokal.png)

1. **Lihat semua ... kandidat lokal** menampilkan nama variabel dan kolom asalnya. "Sudah ada" berarti kolom akan menempel ke variabel lama.
2. **Setujui sekaligus** menyimpan semuanya. Prosesnya berjalan di latar belakang.

## Entitas ganda dalam satu survei
Bagian **0. Duplikat dalam 1 survei** hanya muncul bila ada. Biasanya kuesioner memang menanyakan hal yang sama dua kali untuk memeriksa konsistensi jawaban.

Beri nama tiap kejadian satu per satu. Yang pertama memakai nama asli, dan yang berikutnya diberi akhiran `_ULANG`. Lalu tekan **Setujui semua ... kejadian dengan nama di atas**.

## Entitas yang gagal diekstrak
Bagian **3. Gagal diekstrak** berisi kolom yang tampak seperti pertanyaan entitas, tetapi nama entitasnya tidak terbaca.
- **Bukan pertanyaan entitas**: tekan **Kembalikan ke Review**. Kolom dinilai ulang sebagai pertanyaan biasa dan tidak akan dipindahkan lagi ke sini.
- **Memang pertanyaan entitas**: tambahkan polanya di berkas aturan, lalu jalankan Re-scan. Sementara itu, tekan **Lewati**.
- **Semuanya keliru**: tekan **Kembalikan SEMUA ... baris di bagian ini ke Review**.

## Membatalkan keputusan entitas
Caranya sama dengan kolom biasa: buka **Review Pencocokan**, pilih surveinya, mode **Riwayat**, lalu **Batalkan (undo)**. Kolomnya kembali menunggu di halaman Evaluasi Entitas.
