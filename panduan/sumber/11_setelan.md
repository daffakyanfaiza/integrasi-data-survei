# Setelan

## Mengganti aturan pencocokan
Tiap bidang survei punya istilah sendiri. Aturan pencocokan berisi istilah itu, sehingga mesinnya bisa dipakai untuk bidang lain tanpa mengubah kode.

![Halaman Setelan](gambar/setelan.png)

1. Aturan yang sedang aktif, beserta jumlah topik, sinonim, dan pola entitasnya.
2. **Lihat isinya**.
3. **Unduh sebagai titik awal** untuk membuat aturan sendiri.
4. **Ganti ke aturan bawaan**. Tersedia aturan untuk kepuasan layanan publik dan opini publik.
5. **Pakai aturan ini**.
6. **Tampilkan penjelasan tambahan di Kelola survei** untuk menampilkan atau menyembunyikan keterangan panjang di halaman itu.

Setelah mengganti aturan, jalankan **Re-scan** di tiap survei yang masih punya antrian. Keputusan yang sudah dibuat tidak berubah.

## Membuat aturan sendiri
Hanya tersedia bila aplikasi dijalankan di komputer sendiri.
1. Tekan **Unduh sebagai titik awal**.
2. Buka berkas JSON-nya di editor teks, misalnya Notepad, lalu ubah isinya.
3. Unggah di **Atau unggah aturan sendiri (.json)**. Aplikasi memeriksa berkasnya lebih dulu.
4. Bila sah, tekan **Pakai**, diikuti nama aturan Anda.
5. Jalankan Re-scan, lalu periksa beberapa kolom yang tadinya salah.

Cara memulai yang paling mudah: catat pasangan pertanyaan yang salah dicocokkan, lalu tambahkan kata yang membedakannya sebagai topik.

## Isi berkas aturan
| Isian | Kegunaan |
|---|---|
| `nama`, `deskripsi` | Tampil di halaman Setelan |
| `ambang_cocok` | Batas skor untuk status MATCH_KE_EXISTING, bawaan 0,8 |
| `ambang_review` | Batas skor untuk status REVIEW, bawaan 0,5 |
| `topik` | Kata penanda topik. Dua kalimat dengan topik berbeda dalam satu kelompok tidak akan dicocokkan |
| `sinonim` | Kata yang disamakan sebelum dibandingkan |
| `evaluasi_entitas` | Pola kalimat pertanyaan entitas |
| `kata_kunci_pii` | Kata di label yang menandakan data pribadi |
| `awalan_turunan`, `awalan_paradata` | Awalan kode kolom yang bukan pertanyaan |

Polanya ditulis dalam regex Python. Penjelasan lengkap dan contohnya ada di `aturan/README.md`.

## Mode terang dan gelap
Tampilan mengikuti pengaturan browser atau komputer Anda. Untuk mengubahnya, buka menu titik tiga di kanan atas, pilih **Settings**, lalu pilih temanya.
