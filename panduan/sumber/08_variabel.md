# Kelola variabel

## Mode yang tersedia di Kelola variabel
| Mode | Kegunaan |
|---|---|
| **Lihat matriks silang** | Melihat variabel mana ada di survei mana, dan mengganti nama satu variabel |
| **Rename massal (export/import Excel)** | Mengganti nama banyak variabel |
| **Export daftar variabel** | Mengunduh daftar variabel |
| **Cek duplikat dalam 1 file** | Mencari variabel yang diisi dua kolom dari survei yang sama |
| **Hapus variabel kosong** | Membersihkan variabel yang tidak dipakai |
| **Gabung 2 variabel** | Menyatukan dua variabel yang ternyata sama |
| **Pisahkan alias (beda topik)** | Mengeluarkan kolom yang salah masuk |

Isi **Nama Anda** di bilah samping supaya pemisahan variabel tercatat atas nama Anda.

## Melihat variabel di semua survei
![Matriks silang](gambar/variabel_matriks.png)

1. Mode **Lihat matriks silang**.
2. **Cari nama variabel**.
3. **Urutkan berdasarkan** urutan dibuat, atau urutan kuesioner salah satu survei.
4. **Hanya yang posisinya jauh beda** menampilkan variabel yang letaknya di kuesioner berselisih lebih dari 15 antar survei. Ini petunjuk untuk diperiksa, bukan tanda pasti salah.
5. **Tinggi tabel** untuk menampilkan lebih banyak baris.
6. Tabelnya: satu baris untuk satu variabel, satu kolom untuk satu survei. Isinya kode asli dan nomor urut kolom, misalnya `Q3 (#5)`. Sel kosong berarti survei itu tidak punya kolomnya.

## Mengganti nama satu variabel
Gulir ke **Detail & edit 1 variabel** di bawah matriks.

![Detail satu variabel](gambar/variabel_detail.png)

1. **Pilih variabel**. Daftarnya mengikuti pencarian di atas matriks.
2. Buka **Ganti nama variabel ini**, lalu isi **Nama baru**.
3. **Simpan nama baru**. Bila ada variabel anak, misalnya yang berakhiran `_LAINNYA`, muncul pilihan untuk ikut mengganti namanya.
4. **Posisi** kolom itu di kuesioner. Hanya dipakai untuk mengurutkan tampilan.
5. **Simpan posisi**.

Mengganti nama tidak memindahkan kolom dan tidak menghapus data. Penggantian nama tidak tercatat di Riwayat, tetapi bisa dikembalikan dengan menggantinya lagi. Setelah itu, tarik ulang jawabannya di Decode Data supaya namanya ikut diperbarui.

## Mengganti nama banyak variabel lewat Excel
![Rename massal](gambar/variabel_rename.png)

1. **Buat file Excel untuk rename**.
2. **Download Excel_Rename_Variabel.xlsx**, lalu buka di Excel. Isi kolom kedua (nama baru) hanya untuk variabel yang ingin diganti. Jangan mengubah nama atau urutan kolomnya.
3. Unggah kembali berkasnya. Aplikasi menampilkan daftar perubahan.

Centang **Saya sudah cek ... rename di atas, lanjutkan**, lalu tekan **Terapkan ... rename ini ke database**. Nama baru yang sudah dipakai variabel lain ditolak dan ditampilkan terpisah.

## Aturan menamai variabel
Aplikasi tidak memaksakan gaya penamaan, tetapi nama yang konsisten memudahkan pencarian.
- Pakai huruf besar dan garis bawah: `PUAS_BIAYA_ANGKUTAN_UMUM`.
- Sebut hal yang ditanyakan, bukan kode kuesionernya.
- Jangan memasukkan nama survei atau tahun, karena variabelnya dipakai bersama.
- Biarkan akhiran buatan sistem: `_LAINNYA`, `_LANJUTAN`, dan `_SET_2`.

## Mengunduh daftar variabel tanpa data pribadi
![Export daftar variabel](gambar/variabel_ekspor.png)

1. **Kecualikan variabel yang ditandai PII** sudah tercentang. Biarkan begitu bila berkasnya akan dibagikan.
2. **Buat file Excel**, lalu tekan tombol unduh yang muncul.

Isinya nama variabel, tanda PII, jumlah kolom yang tersambung, dan survei yang memilikinya. Jawaban responden tidak termasuk.

## Variabel yang diisi dua kolom dari survei yang sama
Buka mode **Cek duplikat dalam 1 file**. Idealnya satu variabel hanya diisi satu kolom per survei. Bila lebih, kemungkinan dua pertanyaan berbeda keliru digabung.

- **Memang pertanyaan berbeda**: buka **Pisahkan ... jadi variabel baru**, isi namanya, lalu tekan **Pisahkan**. Kolom anaknya ikut pindah.
- **Kolomnya tidak seharusnya ada**: tekan **Hapus kolom ini**, lalu **Ya, hapus**.

Kedua tindakan di mode ini tidak tercatat di Riwayat dan tidak punya tombol undo. Bila ragu, pakai mode **Pisahkan alias (beda topik)**, yang bisa dibatalkan.

## Menghapus variabel yang tidak dipakai
Mode **Hapus variabel kosong** menampilkan variabel yang tidak punya kolom sama sekali. Tekan **Hapus ini** untuk satu variabel, atau ketik `HAPUS VARIABEL KOSONG` untuk menghapus semuanya. Tidak ada data responden yang ikut hilang.

## Menggabungkan dua variabel yang ternyata sama
![Gabung 2 variabel](gambar/variabel_gabung.png)

1. **Variabel PERTAMA**: namanya dipertahankan.
2. **Variabel KEDUA**: semua kolomnya dipindahkan ke yang pertama, lalu variabelnya dihapus.
3. **Peringatan**, bila ada. Pada contoh ini keduanya punya kolom dari survei yang sama. Itu tanda kuat bahwa keduanya memang berbeda, jadi sebaiknya tidak digabung.
4. **Nama variabel hasil gabungan** bisa diganti.
5. **Gabungkan**. Bila ada peringatan, tulisannya menjadi **Tetap gabungkan**.

Tidak ada tombol undo. Cara memperbaikinya ada di [[Variabel salah digabung atau salah dipisah]].

## Memisahkan kolom yang salah gabung
Buka mode **Pisahkan alias (beda topik)**, cari variabelnya, lalu tekan **Lihat alias**.

![Memisahkan satu kolom](gambar/variabel_pisah.png)

1. **Tutup, cari variabel lain**.
2. Buka **Pisahkan kolom ini** pada kolom yang salah masuk.
3. Pilih tindakannya: **Jadikan variabel baru**, **Cocokkan ke variabel lain**, atau **Hapus permanen**.
4. Isi nama variabel barunya.
5. **Pisahkan jadi variabel baru**.
6. **Riwayat pisah/hapus alias (per survei)**: tekan **Batalkan** untuk mengembalikan kolom ke tempat semula. Ini berlaku untuk ketiga tindakan, termasuk Hapus permanen.
