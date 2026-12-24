# Arti pesan di layar

## Arti warna kotak pesan
| Warna | Artinya | Yang perlu dilakukan |
|---|---|---|
| Biru | Informasi, atau proses sedang berjalan | Biasanya tidak ada |
| Hijau | Berhasil | Tidak ada |
| Kuning | Ada yang perlu diperhatikan | Baca sebelum melanjutkan |
| Merah | Gagal, atau tindakan berisiko | Perbaiki dulu, atau pastikan Anda yakin |

Titik-titik pada pesan di bab ini menggantikan angka atau nama yang berubah-ubah.

## Pesan proses di latar belakang
| Pesan | Artinya |
|---|---|
| "Aman pindah halaman" | Proses tetap berjalan walaupun Anda membuka halaman lain |
| "... dibatalkan sebelum sempat menulis apapun, aman" | Pembatalan berhasil dan tidak ada data yang berubah |
| "DIBATALKAN DI TENGAH JALAN" | Sebagian sudah tersimpan dan sah, sisanya belum dikerjakan. Jalankan lagi untuk melanjutkan |
| "..., GAGAL" | Buka halamannya untuk membaca alasannya |

## Pesan di Upload & proses
| Pesan | Artinya dan tindakannya |
|---|---|
| "Nama survei ... sudah dipakai, nama survei harus unik" | Pilih nama lain |
| "Survei ini sudah punya ... baris di antrian review" | Survei pernah diproses. Memproses lagi mengganti yang belum diputuskan saja |
| "... kolom terbaca, ... di antaranya punya teks pertanyaan" | Bila angka kedua jauh lebih kecil, periksa baris kedua berkas atau siapkan wording |
| "Berkas tidak terbaca" | Berkas rusak atau formatnya tidak sesuai akhirannya |
| "Kode singkat survei tidak boleh ada spasi" | Hilangkan spasinya |
| "Belum cocok persis, cek lagi ejaan/spasinya" | Nama yang diketik ulang belum sama |
| "Selesai! ... baris masuk ke antrian review" | Berhasil. Lanjutkan ke Review Pencocokan |

## Pesan di Review Pencocokan
| Pesan | Artinya dan tindakannya |
|---|---|
| "Tidak ada survei yang cocok dengan filter ID/tahun ini" | Kembalikan kedua saringan survei ke **Semua** |
| "Tidak ada baris yang perlu direview untuk ..." | Survei ini sudah selesai ditinjau |
| "Anak ini TERKUNCI" | Putuskan induknya lebih dulu |
| "Kolom ini punya ... anakan" | Kolom anak ikut disetujui bersama kolom ini |
| "Kolom ini terdeteksi PII (data pribadi)" | Pilih satu dari tiga tindakan yang tersedia |
| "Kode ini sudah punya ... kolom dari file ini" | Variabel itu sudah dipakai kolom lain dari survei yang sama. Baca kedua pertanyaannya sebelum mencentang konfirmasi |
| "... baris ini BERISIKO" | Tinjau satu per satu, jangan disetujui sekaligus |
| "Ditemukan keluarga SET yang mirip di database" | Kelompok serupa sudah ada, dan namanya diwariskan |
| "Masih ada ... baris yang perlu diputuskan dulu" | Survei belum bisa ditandai selesai |
| "PERINGATAN: kelompok ... kemungkinan kehilangan kalimat induk" | Labelnya hanya berisi pilihan tanpa pertanyaannya. Lengkapi lewat berkas wording |

## Pesan di Evaluasi Entitas
| Pesan | Artinya dan tindakannya |
|---|---|
| "variabel SUDAH ADA (akan menempel ke situ)" | Kolom akan bergabung ke variabel lama |
| "variabel BARU" | Variabel akan dibuat |
| "provinsi BEDA" | Pastikan entitasnya memang sama sebelum digabung |
| "... baris tidak ditemukan urutan aslinya" | Berkas surveinya tidak ditemukan, sehingga tebakan hubungan anak dan induk kurang akurat |
| "Tidak ada baris Evaluasi Entitas yang menunggu review" | Semua sudah diputuskan |

## Pesan di Decode Data
| Pesan | Artinya dan tindakannya |
|---|---|
| "File ini sepertinya file survei lain" | Tidak ada satu pun kode kolom yang cocok, jadi berkasnya ditolak. Pilih berkas yang benar |
| "File tersimpan ... tidak ditemukan lagi" | Salinan berkasnya terhapus atau dipindahkan. Unggah lagi |
| "Belum ada kolom yang dapat nama variabel standar" | Belum ada kolom yang disetujui. Tinjau dulu di Review Pencocokan |
| "Kolom nomor kuesioner ... datanya tidak bersih" | Ada nomor kosong atau ganda, sehingga dipakai nomor urut baris |
| "... kolom sudah dicocokkan tapi tidak ditemukan di file ini" | Versi berkasnya berbeda dengan yang diproses |
| "variabel punya LEBIH DARI 1 jenis skala" | Pilihan jawabannya berbeda antar survei. Jangan dibandingkan langsung |
| "yang ditampilkan hanya 5,000 baris pertama" | Hanya tampilan yang dibatasi. Berkas unduhannya lengkap |

## Pesan di Kelola variabel dan Kelola survei
| Pesan | Artinya dan tindakannya |
|---|---|
| "Nama ... sudah dipakai variabel lain" | Pilih nama lain. Bila maksudnya menyatukan, pakai **Gabung 2 variabel** |
| "DITOLAK karena nama_baru sudah dipakai" | Sama seperti di atas, untuk rename lewat Excel |
| "Tidak ada perubahan terdeteksi" | Kolom nama baru di Excel masih kosong |
| "Pilih 2 variabel yang BEDA" | Variabel pertama dan kedua sama |
| "KEDUANYA punya kolom dari survei yang SAMA" | Kemungkinan besar keduanya pertanyaan berbeda. Sebaiknya jangan digabung |
| "ternyata sudah ada ... kolom menempel, dibatalkan" | Variabelnya baru saja dipakai, jadi tidak dihapus |
| "Tidak ada yang perlu ditambal" | Semua label sudah lengkap |
