# Cara kerja mesin pencocokan

## Langkah 1: mengenali jenis kolom
Sebelum dibandingkan, tiap kolom dikelompokkan dari kode dan teks pertanyaannya.

| Jenis | Contoh | Perlakuan |
|---|---|---|
| Pertanyaan | "Seberapa puas Anda dengan ...?" | Dibandingkan dengan variabel yang ada |
| Data pribadi | "Nama responden", "Nomor telepon" | Ditandai PII, menunggu keputusan Anda |
| Kolom turunan | Kode berawalan `rec_` atau `top_` | Tidak dimasukkan ke antrian |
| Catatan teknis | Koordinat, nama pengguna perangkat, kolom tanpa teks | Tidak dimasukkan ke antrian |

Kalimat tanya tidak dianggap data pribadi walaupun memuat katanya, misalnya "Apakah alamat kantor kelurahan mudah ditemukan?".

## Langkah 2: membersihkan kalimat
- Kode di depan teks dibuang: "C_2. Seberapa puas ..." menjadi "Seberapa puas ...".
- Nama yang Anda minta diabaikan dibuang.
- Kata yang artinya sama disamakan, misalnya "Ibu/Bapak" dan "Saudara", atau "tarif" dan "biaya".

## Langkah 3: memeriksa topik
Tiap kalimat diperiksa topiknya menurut berkas aturan. Topik dibagi dalam beberapa kelompok, misalnya:

| Kelompok | Topik di dalamnya |
|---|---|
| Layanan | transportasi, kebersihan, air bersih, puskesmas, rumah sakit |
| Aspek | biaya, waktu, petugas, keamanan, kenyamanan |
| Periode | setahun lalu, setahun ke depan |
| Cakupan | nasional, provinsi, kota atau kabupaten, desa atau kelurahan |

Bila dua kalimat menyebut topik berbeda **dalam kelompok yang sama**, skornya langsung 0. Topik yang tidak dikenal tidak memengaruhi skor, jadi pengaman ini hanya sebaik daftar topiknya.

## Langkah 4: menghitung kemiripan
Dua kalimat dibandingkan huruf demi huruf: seberapa banyak bagian yang sama dengan urutan yang sama. Hasilnya 0 sampai 1.

Tiap kolom dipasangkan dengan paling banyak satu variabel, dan satu variabel hanya diberikan ke satu kolom per survei. Pasangan dengan skor tertinggi didahulukan.

Tombol **Cari yang lain (metode berbeda)** memakai cara kedua, yaitu membandingkan kata-katanya tanpa melihat urutan. Cara ini membantu bila kalimatnya disusun terbalik.

## Langkah 5: menentukan status
| Skor | Status | Artinya |
|---|---|---|
| 0,8 ke atas | MATCH_KE_EXISTING | Cukup yakin |
| 0,5 sampai di bawah 0,8 | REVIEW | Ragu |
| Di bawah 0,5 | KANDIDAT_BARU | Tidak ada yang mirip |

Semua status tetap menunggu keputusan Anda. Perbedaannya hanya pada saran yang ditampilkan.

## Kasus yang ditangani khusus
- **"Lainnya, sebutkan"** (kode berakhiran `LN`) mengikuti nama induknya, ditambah akhiran `_LAINNYA`.
- **"Jika ya, ..."** hanya bermakna bersama pertanyaan sebelumnya, sehingga dibandingkan dengan lanjutan dari induknya.
- **Pilihan ganda banyak jawaban** dibandingkan sebagai satu kelompok SET, bukan kolom per kolom.
- **Teks yang sama persis dalam satu survei** ditandai duplikat.
- **Pertanyaan entitas** disisihkan ke halaman Evaluasi Entitas.

## Mencoba dua kalimat sendiri
Buka halaman **Cara kerja & akurasi**, bagian **Coba sendiri mesinnya**.

![Membandingkan dua pertanyaan](gambar/cara_kerja.png)

1. Tulis pertanyaan pertama.
2. Tulis pertanyaan kedua.
3. Kemiripan hurufnya, skor akhirnya, dan keputusannya.
4. Alasan bila pasangan itu diblokir pengaman topik.

Halaman ini berguna untuk memeriksa aturan baru, atau mencari tahu kenapa dua pertanyaan tidak dicocokkan.

## Seberapa akurat tebakannya
Diukur dengan data fiktif: 37 pasangan untuk menyetel aturan, dan 15 pasangan yang ditulis setelah aturannya selesai.

| Pada 15 pasangan uji | Hasil |
|---|---|
| Presisi: yang dicocokkan otomatis dan benar | 9 dari 10 (90%) |
| Cakupan: pasangan yang tertangkap otomatis | 9 dari 15 (60%) |
| Cakupan bila ditambah yang disodorkan ke peninjau | 93% |

Presisi lebih diutamakan, karena salah gabung merusak data tanpa terlihat, sedangkan pasangan yang terlewat masih ditinjau manusia.

Datanya kecil dan dibuat oleh pembuat aplikasi ini. Anggap angkanya sebagai gambaran, bukan jaminan untuk survei Anda. Cara menghitung ulang: `python -m evaluasi.ukur`.

## Kesalahan yang masih bisa terjadi
- Topik yang tidak ada di berkas aturan tidak diblokir. Contoh dari pengujian: pertanyaan tentang kebersihan angkutan umum dicocokkan ke pertanyaan tentang biayanya.
- Kalimat yang maksudnya sama tetapi hampir tidak punya kata yang sama akan dianggap berbeda.
- Label yang terpotong membuat skor tidak bisa diandalkan.
- Kalimat pendek seperti "Alasan" mirip dengan banyak hal.

Karena itu, tinjauan manusia tetap diperlukan.
