# Upload & proses

## Format berkas yang diterima
| Jenis | Yang perlu disiapkan |
|---|---|
| SPSS (`.sav`) | Tidak ada. Kode, label, dan arti kode jawaban dibaca otomatis. |
| Excel (`.xlsx`) | Baris 1 kode kolom, baris 2 teks pertanyaan, baris 3 dan seterusnya jawaban. |
| CSV (`.csv`) | Sama seperti Excel. |

Contoh susunan Excel atau CSV:

| Q1 | Q2 |
|---|---|
| Jenis kelamin responden | Berapa usia Anda? |
| Perempuan | 34 |
| Laki-laki | 51 |

Contoh berkasnya ada di `contoh_format/survei_minimal.xlsx`. Ukuran maksimal 200 MB per berkas.

## Mendaftarkan survei baru
Tiap survei didaftarkan sekali sebelum berkasnya diunggah.

![Formulir pendaftaran survei](gambar/upload_daftar.png)

1. Pilih **Daftarkan survei baru**.
2. Isi **Nama lengkap survei baru**. Nama harus unik karena dipakai untuk mengenali survei di semua halaman.
3. Isi **Tahun survei**. **Bulan** boleh dikosongkan.
4. Tekan **Daftarkan survei ini**. Aplikasi kembali ke pilihan survei dan survei baru tadi sudah terpilih.

Metode wawancara, jumlah sampel, dan catatan bisa diisi belakangan di **Kelola survei**.

## Mengunggah dan memproses berkas
![Isian lengkap sebelum berkas diproses](gambar/upload_isian.png)

1. Pilih surveinya di **Survei yang mau diproses**.
2. **Kode singkat survei** sudah terisi otomatis. Ganti bila perlu, tanpa spasi.
3. Isi **Nama yang diabaikan saat dibandingkan**. Isian ini paling berpengaruh pada mutu tebakan; lihat [[Nama yang diabaikan saat dibandingkan]].
4. Unggah **Berkas data survei**. Setelah terbaca, muncul jumlah kolomnya. Cocokkan dengan jumlah kolom di berkas Anda.
5. Unggah **Berkas wording lengkap** bila label di berkas Anda terpotong. Selain itu, kosongkan saja.
6. Buka **Pengaturan lanjutan** hanya bila Anda sudah tahu ada kolom yang keliru dianggap data pribadi. Isi kodenya, pisahkan dengan koma.
7. Ketik ulang nama surveinya persis seperti yang tertulis. Ini pengaman supaya berkas tidak masuk ke survei yang salah.
8. Tekan **Proses file ini**.

Prosesnya berjalan di latar belakang. Anda boleh pindah halaman, dan ada tombol **Batalkan** bila ingin menghentikannya.

## Apa yang terjadi saat berkas diproses
1. Tiap kolom dibaca kode dan teks pertanyaannya.
2. Data pribadi, kolom turunan, dan catatan teknis dipisahkan dari pertanyaan.
3. Pertanyaan yang diulang untuk banyak nama disisihkan ke Evaluasi Entitas.
4. Kolom yang merupakan pilihan dari satu pertanyaan dikelompokkan menjadi SET.
5. Sisanya dibandingkan dengan semua variabel yang sudah ada, lalu diberi skor dan status.
6. Semua hasil masuk ke antrian review. Belum ada yang masuk ke database gabungan sebelum Anda menyetujuinya.

Penjelasan tiap langkah ada di bab Cara kerja mesin pencocokan.

## Nama yang diabaikan saat dibandingkan
Isi dengan nama daerah, instansi, atau merek yang khas survei itu. Pisahkan dengan koma, dan tulis semua bentuknya, misalnya `Kota Nirmala, Nirmala`.

Tanpa ini, dua pertanyaan berikut tampak berbeda padahal menanyakan hal yang sama:
- Bagaimana pelayanan publik di **Nirmala** sekarang?
- Bagaimana pelayanan publik di **Arunika** sekarang?

Lupa mengisinya? Tidak perlu mengunggah ulang. Buka **Review Pencocokan**, mode **Kelola antrian**, isi di bagian **Re-scan antrian**, lalu proses ulang.

## Berkas wording untuk label yang terpotong
SPSS memotong label pada 256 karakter, sehingga pertanyaan panjang bisa kehilangan bagian terpentingnya. Berkas wording berisi kode kolom dan teks lengkapnya, supaya sistem membandingkan kalimat yang utuh.

![Memilih kolom pada berkas wording](gambar/upload_wording.png)

1. Pilih **Kolom berisi kode**, yaitu kolom yang isinya sama dengan kode di berkas data.
2. Pilih **Kolom berisi teks pertanyaan**.
3. Periksa berapa kolom survei yang mendapat teks lengkap. Bila angkanya 0 atau jauh dari harapan, kemungkinan kolom kodenya salah pilih atau penulisan kodenya berbeda.

Berkasnya boleh `.xlsx`, `.csv`, `.tsv`, atau `.json`, dan nama kolomnya bebas. Untuk Excel dengan beberapa lembar, pilih dulu lembarnya. Contohnya ada di `contoh_format/wording_survei_B.xlsx`.

Untuk survei yang sudah diproses, wording bisa ditambahkan belakangan. Lihat [[Melengkapi wording survei yang sudah diproses]].

## Membaca hasil proses
![Ringkasan setelah berkas selesai diproses](gambar/upload_hasil.png)

1. Jumlah kolom yang masuk ke antrian review.
2. Pembagian menurut tebakan sistem:
   - **Match ke existing**: cukup yakin sama dengan variabel yang sudah ada.
   - **Kandidat baru**: tidak ada yang mirip, kemungkinan pertanyaan baru.
   - **Perlu review**: mirip, tetapi sistem ragu.
   - **PII terdeteksi**: tampaknya data pribadi.
   - **Evaluasi entitas**: ditangani di halaman Evaluasi Entitas.
3. **Lanjut ke Review Pencocokan** membuka survei ini untuk ditinjau.
4. **Salah upload? Begini cara memperbaikinya** berisi langkah membersihkan antrian.
5. **Hapus keterangan ini** menutup ringkasan dan menampilkan formulir unggah lagi.

Pada survei pertama, hampir semua kolom menjadi kandidat baru. Itu wajar karena belum ada variabel untuk dibandingkan.

## Mengunggah ulang survei yang sudah pernah diproses
Boleh. Baris yang belum diputuskan diganti dengan hasil terbaru. Baris yang sudah Anda setujui, lewati, atau hapus tidak disentuh.

Bila hanya ingin mengubah nama yang diabaikan atau memakai aturan baru, pakai **Re-scan antrian** di mode **Kelola antrian**. Berkasnya tidak perlu diunggah lagi.

## Jumlah kolom di hasil tidak sama dengan jumlah di berkas
Wajar. Penyebabnya:
- Kolom pilihan ganda (SET) digabung menjadi satu baris antrian.
- Kolom tanpa teks pertanyaan dan kolom catatan teknis, misalnya koordinat atau nama pengguna perangkat, tidak dimasukkan.
- Kolom duplikat masuk antrian, tetapi tidak dihitung di lima angka ringkasan.

## Salah mengunggah berkas
1. Tekan **Salah upload? Begini cara memperbaikinya**, lalu **Buka Kelola antrian untuk survei ini**.
2. Di bagian **Riwayat operasi**, cari unggahan yang salah, lalu pilih **Buang perubahan** dan **Buang sekarang**. Semua baris dari unggahan itu yang belum diputuskan akan terhapus.
3. Kembali ke **Upload & proses** dan unggah berkas yang benar.

Bila ada kolom dari berkas salah itu yang telanjur disetujui, batalkan lebih dulu di mode **Riwayat**, baru lakukan langkah 2.

## Berkas gagal dibaca atau tombol Proses tidak bisa ditekan
- **Berkas tidak terbaca**: pastikan akhiran berkasnya sesuai isinya. Berkas `.xls` lama perlu disimpan ulang sebagai `.xlsx`.
- **Jumlah kolom yang punya teks pertanyaan 0**: pada Excel atau CSV, baris kedua harus berisi teks pertanyaan, bukan jawaban responden pertama.
- **Tombol Proses file ini tidak aktif**: berkas belum diunggah, atau nama survei yang diketik ulang belum sama persis. Perhatikan huruf besar dan spasi.
- **Nama survei sudah dipakai**: pilih nama lain, misalnya dengan menambahkan tahun.
