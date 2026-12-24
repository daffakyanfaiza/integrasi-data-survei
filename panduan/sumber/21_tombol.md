# Rujukan tombol dan isian

## Tombol dan isian di Beranda
| Tombol atau isian | Fungsinya | Mengubah data? |
|---|---|---|
| **Periksa data** | Membuka halaman Pemeriksaan data | Tidak |
| **Muat contoh data** | Memasukkan empat survei fiktif. Hanya muncul saat aplikasi kosong | Ya |
| **Unduh berkas Survei Layanan Nirmala Lanjutan** | Mengunduh berkas latihan | Tidak |
| **Cari ID**, **Cari nama, tahun, atau bulan survei** | Menyaring kartu survei | Tidak |
| **Lanjutkan tinjau** | Membuka Review Pencocokan untuk survei itu | Tidak |

## Tombol dan isian di Upload & proses
| Tombol atau isian | Fungsinya | Catatan |
|---|---|---|
| **Nama lengkap survei baru** | Nama yang tampil di semua halaman | Wajib, harus unik |
| **Tahun survei**, **Bulan (opsional)** | Waktu survei, dipakai untuk menyaring | Bisa diubah di Kelola survei |
| **Daftarkan survei ini** | Membuat survei baru yang masih kosong | Bisa dihapus di Kelola survei |
| **Survei yang mau diproses** | Tujuan berkas yang diunggah | Periksa ulang sebelum memproses |
| **Kode singkat survei** | Dipakai untuk catatan internal | Tanpa spasi |
| **Nama yang diabaikan saat dibandingkan** | Kata yang dibuang sebelum menghitung kemiripan | Pisahkan dengan koma |
| **Berkas data survei** | Berkas `.sav`, `.xlsx`, atau `.csv` | Wajib |
| **Berkas wording lengkap (opsional)** | Teks pertanyaan utuh | Bisa ditambahkan belakangan |
| **Kode kolom yang KELIRU terdeteksi PII** | Kolom yang harus diperlakukan sebagai pertanyaan biasa | Di Pengaturan lanjutan |
| **Proses file ini** | Menjalankan pencocokan dan mengisi antrian | Bisa dibuang lewat Riwayat operasi |

## Tombol di Review baris baru
| Tombol atau isian | Fungsinya | Bisa dibatalkan? |
|---|---|---|
| **Pilih** | Menyambungkan kolom ke variabel itu | Ya, lewat Riwayat |
| **Simpan sebagai variabel baru** | Membuat variabel baru dan menyambungkan kolomnya | Ya, lewat Riwayat |
| **Ganti nama (TANPA memilih untuk baris ini)** | Mengganti nama variabel kandidat | Ganti lagi ke nama lama |
| **Tidak ada yang cocok di atas? Cari yang lain** | Menampilkan kandidat dari metode kedua | Tidak mengubah data |
| **Cari langsung kode standar** | Mencari variabel dengan kata kunci | Tidak mengubah data |
| **Lewati dulu (putuskan nanti)** | Menunda kolom | Putuskan kapan saja |
| **Hapus kolom ini** | Mengeluarkan kolom dari antrian | Ya, **Pulihkan** di Kelola antrian |
| **Ini sebenarnya evaluasi entitas** | Memindahkan kolom ke Evaluasi Entitas | Ya, **Kembalikan ke Review** |
| **Munculkan induk ... lebih dulu** | Menampilkan induk dari kolom anak | Tidak mengubah data |
| **Setujui otomatis (aturan posisi)** | Menyetujui satu kelompok SET | Ya, lewat Riwayat |
| **Kecualikan (jangan masukkan)** | Mengeluarkan kolom data pribadi | Ya, **Pulihkan** di Kelola antrian |
| **Simpan sebagai variabel biasa** | Untuk kolom yang keliru ditandai PII | Ya, lewat Riwayat |
| **Simpan & tandai PII** | Menyimpan kolom data pribadi dengan tanda | Ya, lewat Riwayat |

## Tombol di mode Review lainnya
| Mode | Tombol | Fungsinya | Bisa dibatalkan? |
|---|---|---|---|
| Setujui sekaligus | **Setujui ... baris** | Menyimpan semua yang tercentang | Ya, satu per satu di Riwayat |
| Setujui sekaligus | **Hapus ... baris** | Mengeluarkan semua yang tercentang | Ya, **Pulihkan** |
| Riwayat | **Batalkan (undo)** | Membatalkan satu keputusan | Putuskan ulang |
| Riwayat | **Batalkan SEMUA** | Membatalkan semua keputusan survei | Tidak |
| Kelola antrian | **Tandai ... SELESAI** | Memberi tanda selesai | Ya, buka lagi |
| Kelola antrian | **Re-scan baris BELUM** | Menghitung ulang yang belum diputuskan | Jalankan lagi |
| Kelola antrian | **Buang perubahan** | Menghapus baris dari satu operasi | Tidak |
| Kelola antrian | **Hapus antrian ini** | Menghapus semua yang belum diputuskan | Tidak |
| Kelola antrian | **Pulihkan** | Mengembalikan kolom yang dihapus | Hapus lagi |

## Tombol di Evaluasi Entitas dan Decode Data
| Tombol | Fungsinya | Bisa dibatalkan? |
|---|---|---|
| **Gabung SEMUA yang tercentang** | Menyetujui semua grup yang tercentang | Ya, lewat Riwayat |
| **Gabung jadi 1 variabel** | Menyatukan entitas dari beberapa survei | Ya, lewat Riwayat |
| **Pisah per survei (jangan digabung)** | Membuat variabel terpisah untuk tiap survei | Ya, lewat Riwayat |
| **Setujui sekaligus, semua ... kandidat lokal** | Menyetujui entitas yang ada di satu survei | Ya, lewat Riwayat |
| **Kembalikan ke Review** | Memindahkan kolom ke review biasa | Pindahkan lagi dari Review |
| **Ganti file ini** | Mengganti berkas sumber jawaban | Unggah lagi berkas lama |
| **Tarik Semua Jawaban** | Mengganti jawaban survei itu dengan hasil terbaru | Tarik ulang |
| **Unduh hasil ini (.csv)** | Mengunduh data sesuai saringan | Tidak mengubah data |
| **Siapkan file Excel (.xlsx)** | Membuat berkas Excel untuk diunduh | Tidak mengubah data |
| **Hapus data jawaban survei ini** | Menghapus jawaban satu survei | Tidak, tetapi bisa ditarik ulang |

## Tombol di Saran tertulis
| Tombol atau isian | Fungsinya | Bisa dibatalkan? |
|---|---|---|
| **Sumber jawaban** | Memilih data yang sudah ditarik atau berkas unggahan | Tidak mengubah data |
| **Contoh untuk melatih** | Memilih kategori bawaan atau buatan sendiri | Tidak mengubah data |
| **Unduh contoh bawaan sebagai pola** | Mengunduh contoh berlabel untuk ditiru | Tidak mengubah data |
| **Simpan ... koreksi dan latih ulang** | Menyimpan kategori yang diperbaiki dan melatih ulang model | Koreksi lagi teks yang sama |
| **Unduh hasil (.xlsx)** | Mengunduh tiap jawaban beserta kategorinya | Tidak mengubah data |

## Tombol di Kelola variabel
| Tombol | Fungsinya | Bisa dibatalkan? |
|---|---|---|
| **Simpan nama baru** | Mengganti nama satu variabel | Ganti lagi ke nama lama |
| **Simpan posisi** | Mengubah nomor urut kolom | Ubah lagi |
| **Terapkan ... rename ini ke database** | Mengganti banyak nama | Ganti lagi ke nama lama |
| **Buat file Excel** | Mengunduh daftar variabel | Tidak mengubah data |
| **Pisahkan** (mode Cek duplikat) | Menjadikan kolom variabel sendiri | Tidak, gabungkan lagi secara manual |
| **Ya, hapus** (mode Cek duplikat) | Melepas kolom dari variabel | Tidak |
| **Hapus SEMUA ... variabel kosong** | Menghapus variabel yang tidak dipakai | Tidak, tetapi tidak ada data yang hilang |
| **Gabungkan** | Menyatukan dua variabel | Tidak, pisahkan lagi secara manual |
| **Pisahkan jadi variabel baru** | Mengeluarkan kolom menjadi variabel baru | Ya, **Batalkan** di riwayat pisah |
| **Ya, hapus permanen** (mode Pisahkan alias) | Melepas kolom dari variabel | Ya, **Batalkan** di riwayat pisah |

## Tombol di Kelola survei, Setelan, dan Asisten
| Tombol | Fungsinya | Bisa dibatalkan? |
|---|---|---|
| **Simpan berkas wording ini** | Menyimpan teks pertanyaan lengkap | Unggah berkas lain |
| **Re-scan survei ini pakai file wording** | Menghitung ulang yang belum diputuskan | Jalankan lagi |
| **Cek dulu (preview)** | Menampilkan label yang akan ditambal | Tidak mengubah data |
| **Tambal ... label yang tercentang** | Mengganti label yang terpotong | Ya, sebelum keterangannya ditutup |
| **Simpan perubahan** | Mengubah keterangan survei | Ubah lagi |
| **Hapus survei ini secara PERMANEN** | Menghapus survei dan semua isinya | Tidak |
| **Pakai aturan ini** | Mengganti aturan pencocokan | Pilih lagi aturan lama |
| **Cek koneksi** | Menguji server model AI | Tidak mengubah data |
| **Mulai percakapan baru** | Mengosongkan percakapan asisten | Tidak |
