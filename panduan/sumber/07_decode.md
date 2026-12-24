# Decode Data

## Kegunaan halaman Decode Data
Berkas survei biasanya menyimpan jawaban sebagai angka, misalnya `3`. Halaman ini membaca jawaban tiap responden, menerjemahkan angkanya menjadi teks, misalnya "Puas", dan menyimpannya di bawah nama variabel yang sudah Anda setujui. Setelah itu, jawaban dari semua survei bisa dilihat dan diunduh sebagai satu tabel.

| Tab | Kegunaan |
|---|---|
| **Tarik Data** | Mengambil jawaban dari berkas satu survei |
| **Lihat Database** | Menyaring dan mengunduh jawaban semua survei |
| **Info Skala** | Memeriksa apakah pilihan jawabannya sama antar survei |

## Kapan jawaban bisa ditarik
Tidak perlu menunggu semua kolom selesai. Yang ditarik hanya kolom yang sudah disetujui, dan sisanya dilewati. Anda boleh menarik sekarang, melanjutkan review, lalu menarik lagi.

Tanda selesai di **Kelola antrian** tidak berpengaruh di sini. Kolom entitas baru ikut setelah disetujui di halaman **Evaluasi Entitas**.

## Menarik jawaban responden
![Tab Tarik Data](gambar/decode_tarik.png)

1. Buka tab **Tarik Data**.
2. Pilih **Survei**.
3. Periksa berkasnya. Aplikasi otomatis memakai berkas yang diunggah saat memproses survei.
4. **Ganti file ini** hanya bila berkasnya keliru.
5. Keterangan kapan terakhir ditarik.
6. Centang pernyataan bahwa berkasnya benar.
7. Tekan **Tarik Semua Jawaban**.
8. **Zona berbahaya** untuk menghapus jawaban survei ini.

## Membaca hasil penarikan
![Ringkasan setelah penarikan](gambar/decode_hasil.png)

1. Jumlah kolom di berkas, yang berhasil ditarik, dan yang belum.
2. Cara responden dikenali. Bila ada kolom nomor kuesioner yang lengkap dan tidak ganda, nomornya ikut disimpan. Bila tidak, dipakai nomor urut baris.
3. Daftar kolom yang belum tertarik beserta alasannya, misalnya belum ditinjau.
4. **Hapus keterangan ini** menutup ringkasan.

"Kosong dilewati" berarti responden memang tidak menjawab. Itu bukan kesalahan.

Bila muncul daftar **kolom sudah dicocokkan tapi tidak ditemukan di file ini**, berkas yang dipakai berbeda versi dengan yang diproses dulu. Ganti berkasnya, lalu tarik ulang.

## Bagaimana angka diterjemahkan menjadi teks
Untuk berkas SPSS, artinya diambil dari label jawaban di dalam berkas (*value labels*). Angka yang tidak punya label disimpan apa adanya, misalnya usia.

Berkas Excel dan CSV tidak punya label jawaban, jadi isinya disimpan seperti yang tertulis.

Nilai aslinya tetap disimpan di samping hasil terjemahan.

## Menarik ulang jawaban
Aman diulang kapan saja. Jawaban lama survei itu diganti seluruhnya dengan hasil terbaru, dan jawaban survei lain tidak tersentuh.

Tarik ulang setelah Anda:
- menyetujui kolom tambahan,
- mengganti nama, menggabung, atau memisah variabel,
- membatalkan keputusan, atau
- mengganti berkas datanya.

Selama belum ditarik ulang, tab **Lihat Database** masih menampilkan nama dan isi yang lama.

## Melihat dan menyaring data gabungan
![Tab Lihat Database](gambar/decode_lihat.png)

1. Jumlah survei, responden, variabel, dan jawaban yang tersimpan.
2. **Rincian per survei**.
3. **Filter**: tahun, provinsi, survei, variabel, jumlah poin skala, dan jenis skala. Kosongkan untuk menampilkan semua.
4. **Bentuk tampilan**, dijelaskan di subbab berikutnya.
5. **Unduh hasil ini (.csv)**.
6. **Siapkan file Excel (.xlsx)**, lalu tekan tombol unduh yang menggantikannya.

Yang diunduh mengikuti saringan yang sedang aktif. Tabel di layar dibatasi 5.000 baris, tetapi berkas unduhannya lengkap.

## Bentuk memanjang atau lebar
| Bentuk | Susunan | Cocok untuk |
|---|---|---|
| **Memanjang** | Satu baris untuk satu jawaban | Menyaring, tabel pivot, database |
| **Lebar** | Satu baris untuk satu responden, satu kolom untuk satu variabel | SPSS, R, Python, tabulasi silang |

![Bentuk lebar](gambar/decode_lebar.png)

1. Sel berisi "None" berarti survei itu tidak menanyakan variabel tersebut, atau respondennya tidak menjawab.

Excel tidak menerima lebih dari 16.384 kolom. Bila variabelnya sangat banyak, pakai bentuk Memanjang atau berkas CSV.

## Skala jawaban yang berbeda antar survei
Dua survei bisa menanyakan hal yang sama dengan pilihan jawaban berbeda, misalnya empat pilihan dan lima pilihan. Tab **Info Skala** membandingkan isi pilihannya.

![Tab Info Skala](gambar/decode_skala.png)

1. Kesimpulan. Hijau berarti semua variabel yang muncul di beberapa survei punya pilihan yang persis sama. Merah berarti ada yang berbeda, disertai daftarnya.
2. **Cari variabel tertentu**.
3. Tabel pilihan jawaban tiap variabel di tiap survei. **Jenis 1** dan **Jenis 2** menandai pilihan yang berbeda.

Bila jenisnya berbeda, jangan langsung membandingkan persentasenya. Samakan dulu, misalnya dengan mengelompokkan menjadi "puas" dan "tidak puas", dan jelaskan caranya di laporan.

Pilihan dianggap berbeda walaupun hanya beda ejaan, misalnya "Sangat puas" dan "Puas sekali". Huruf besar kecil dan tanda baca diabaikan.

## Menghapus jawaban yang salah tarik
Pakai ini bila jawaban sudah telanjur ditarik dari berkas yang salah.

![Zona berbahaya](gambar/decode_hapus.png)

1. Jumlah responden dan jawaban yang akan dihapus.
2. Ketik kalimat konfirmasi persis seperti yang tertulis.
3. **Hapus data jawaban survei ini**. Tidak bisa dibatalkan, tetapi jawabannya bisa ditarik lagi dari berkas yang benar.

Pencocokan kolom tidak ikut terhapus.
