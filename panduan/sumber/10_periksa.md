# Pemeriksaan data

## Menjalankan pemeriksaan data
Pemeriksaan ini hanya membaca. Tidak ada data yang diubah, jadi boleh dijalankan kapan saja. Waktu yang baik adalah setelah menyelesaikan satu survei dan sebelum membagikan hasilnya.

![Hasil pemeriksaan](gambar/periksa.png)

1. **Jalankan semua pemeriksaan**.
2. Jumlah pemeriksaan yang aman.
3. Hasil tiap pemeriksaan. Bila ada masalah, warnanya merah dan rinciannya ada di **Lihat detail**.
4. **Variabel dengan tepat 1 alias** hanya informasi. Artinya variabel itu baru ada di satu survei.

Hasil terakhir juga ditampilkan di Beranda.

## Arti tiap pemeriksaan dan cara memperbaikinya
| Pemeriksaan | Artinya | Cara memperbaiki |
|---|---|---|
| Nama variabel ganda | Dua variabel punya nama yang sama | Ganti nama salah satunya, atau gabungkan |
| Alias ganda | Satu kolom survei tersambung dua kali | Batalkan salah satu keputusan di Riwayat |
| Variabel terisi lebih dari satu kolom dari survei yang sama | Dua pertanyaan mungkin keliru digabung, atau SET belum dipisah | Kelola variabel, mode **Cek duplikat dalam 1 file** |
| Variabel dengan alias yang topiknya bentrok | Kolomnya menyebut topik berbeda, misalnya biaya dan waktu | Baca kedua teksnya. Bila memang berbeda, pakai **Pisahkan alias** |
| Field "Lainnya" bernama benar | Kolom isian "Lainnya" memakai nama yang tidak berakhiran `_LAINNYA` | Ganti nama variabelnya |
| Variabel dengan 0 alias | Variabel tidak dipakai kolom mana pun | Kelola variabel, mode **Hapus variabel kosong** |
| Label alias kosong/rusak | Teks pertanyaannya tidak tersimpan | Lengkapi lewat berkas wording, lalu tambal labelnya |

Tidak semua temuan harus diperbaiki. Misalnya, satu pertanyaan yang memang ditanyakan dua kali dalam satu kuesioner akan tampil sebagai dua kolom untuk satu variabel.
