# Review Pencocokan

## Mengenal enam mode di halaman ini
| Mode | Kapan dipakai |
|---|---|
| **Review baris baru** | Memutuskan kolom satu per satu |
| **Setujui sekaligus** | Memutuskan banyak kolom yang sudah jelas |
| **Cek Evaluasi Entitas (klasifikasi)** | Memeriksa kolom yang disisihkan ke Evaluasi Entitas |
| **Export ke Excel** | Mengunduh daftar keputusan |
| **Riwayat (konfirmasi ulang / undo)** | Membatalkan keputusan yang salah |
| **Kelola antrian** | Menandai selesai, memproses ulang, menghapus antrian, memulihkan kolom |

Cara tercepat: mulai dari **Setujui sekaligus** untuk skor tinggi, lalu selesaikan sisanya di **Review baris baru**.

Isi **Nama Anda** di bilah samping sebelum mulai. Nama itu dicatat di tiap keputusan, sehingga berguna bila peninjaunya lebih dari satu.

## Memilih survei dan menyaring baris
![Bagian atas halaman Review Pencocokan](gambar/review_atas.png)

1. Pilih **mode**.
2. **Filter ID survei** dan **Filter tahun survei** memendekkan daftar survei. Pakai bila surveinya banyak.
3. **Survei aktif** adalah survei yang sedang dikerjakan. Pilihan ini berlaku untuk semua mode.
4. Tiga saringan baris: **status**, **kategori skor**, dan **keputusan**.
5. Jumlah baris yang tersisa di saringan itu.

Baris terasa hilang? Biasanya karena **Filter keputusan** masih **Hanya yang belum disentuh**. Kolom yang tadi dilewati baru muncul setelah saringan itu diganti.

## Arti tiap status
- **MATCH_KE_EXISTING**: skor 0,8 ke atas. Sistem cukup yakin kolom ini sama dengan variabel yang sudah ada.
- **REVIEW**: skor 0,5 sampai di bawah 0,8. Mirip, tetapi perlu mata Anda.
- **KANDIDAT_BARU**: tidak ada yang cukup mirip. Kemungkinan variabel baru.
- **REVIEW_SET**: beberapa kolom untuk satu pertanyaan berjawaban ganda.
- **REVIEW_DUPLIKAT**: teksnya sama persis dengan kolom lain di survei yang sama.
- **PII_TERDETEKSI**: tampaknya berisi data pribadi.

## Arti skor dan batas 0,8 serta 0,5
Skor mengukur kemiripan dua kalimat setelah nama yang diabaikan dibuang dan sinonim disamakan. Nilai 1 berarti sama, 0 berarti berbeda.

Skor tinggi bukan jaminan. Dua pertanyaan bisa ditulis hampir sama tetapi berbeda maksud, misalnya "tahun lalu" dan "tahun depan". Karena itu tetap baca teksnya, terutama pada skor 0,8 sampai 0,95. Sebaliknya, skor 0,6 bisa saja benar bila kalimatnya hanya disusun berbeda.

Hasil pengukuran ketepatannya ada di halaman **Cara kerja & akurasi**.

## Meninjau kolom satu per satu
![Kartu kolom dan daftar kandidat](gambar/review_kandidat.png)

1. **Kolom yang sedang ditinjau**: kode, teks pertanyaan, dan statusnya.
2. **Skor pencocokan otomatis** dengan kandidat terbaik.
3. **Keterangan anak**, bila ada. Kolom anak ikut disetujui bersama induknya.
4. **Pilih** bila kandidat itu menanyakan hal yang sama. Kolom langsung tersambung dan layar pindah ke kolom berikutnya.
5. **Detail** berisi letak kandidat di survei asalnya, dan tempat mengganti nama variabelnya.

Untuk melihat pertanyaan di sekitarnya, buka **Lihat kolom sebelum & sesudah (konteks)** di atas kartu:

![Kolom sebelum dan sesudah](gambar/review_konteks.png)

1. Daftar kolom di sekitar kolom yang sedang ditinjau, sesuai urutan di berkas. Berguna untuk label pendek seperti "Alasan" atau "Sebutkan".

Cara memutuskan:
- **Hal yang ditanyakan sama**: tekan **Pilih**, walaupun kalimatnya berbeda.
- **Cakupan, waktu, atau objeknya berbeda**: jangan pilih. Contohnya, kepuasan pada puskesmas dan kepuasan pada rumah sakit adalah dua variabel.
- **Ragu**: lihat konteksnya, atau tekan **Lewati dulu** dan tanyakan ke rekan.

## Bila tidak ada kandidat yang cocok
![Pilihan di bawah daftar kandidat](gambar/review_bawah.png)

1. **Nama variabel baru**: sudah terisi saran nama. Ubah supaya singkat dan jelas, misalnya `MASALAH_PALING_MENDESAK_KOTA`.
2. **Simpan sebagai variabel baru**: membuat nama baku baru dan menyambungkan kolom ini ke sana.
3. **Tidak ada yang cocok di atas? Cari yang lain**: menampilkan kandidat dari metode perbandingan berbeda, yang lebih tahan terhadap susunan kata yang terbalik.
4. **Cari langsung kode standar / pertanyaan di database**: mencari dengan kata kunci Anda sendiri.
5. **Lewati dulu**: menunda keputusan.
6. **Hapus kolom ini**: untuk kolom yang bukan pertanyaan sungguhan, misalnya sisa template atau kolom kosong. Masih bisa dipulihkan.
7. **Ini sebenarnya evaluasi entitas**: memindahkan kolom ke halaman Evaluasi Entitas.

Variabel yang sudah dipakai kolom lain di survei yang sama tidak ditampilkan sebagai kandidat. Bila yang Anda cari tidak muncul, pakai nomor 4.

Sebelum membuat variabel baru, cari dulu dengan nomor 3 atau 4. Dua variabel yang isinya sama akan memecah data dan harus digabung belakangan di **Kelola variabel**.

## Mencari variabel dengan kata kunci sendiri
Buka **Cari langsung kode standar / pertanyaan di database**, lalu ketik satu atau dua kata.

![Hasil pencarian manual](gambar/review_cari.png)

1. Panel pencarian, di bawah tombol metode lain.
2. Kotak kata kunci. Huruf besar kecil, garis bawah, dan urutan kata tidak berpengaruh. Tiap kata yang diketik harus ada di hasil, jadi kurangi katanya bila tidak ditemukan.
3. **Pilih** menyambungkan kolom ke variabel itu.

Bila variabel itu sudah dipakai kolom lain dari survei yang sama, muncul peringatan dan **Pilih** baru aktif setelah **Saya sudah cek pertanyaannya, tetap hubungkan ke kode ini** dicentang. Biasanya satu variabel hanya diisi satu kolom per survei, jadi baca ulang kedua pertanyaannya dulu.

## Mengganti nama variabel dari halaman Review
Bila kandidatnya benar tetapi namanya kurang tepat, buka **Detail (posisi struktural / ganti nama)** pada kandidat itu.

![Ganti nama lewat Detail](gambar/review_ganti_nama.png)

1. Panel **Detail** juga menampilkan letak kandidat di survei asalnya.
2. **Ganti nama (TANPA memilih untuk baris ini)** hanya mengubah nama variabel. Kolom yang sedang ditinjau tetap belum diputuskan, jadi tekan **Pilih** sesudahnya.

Nama baru berlaku untuk semua survei yang memakai variabel itu.

## Kolom anak yang terkunci
Kolom berakhiran `LN` ("Lainnya, sebutkan") dan pertanyaan lanjutan seperti "Jika ya, ..." mengikuti pertanyaan induknya.

![Kolom anak yang menunggu induknya](gambar/review_anak.png)

1. **Induk pertanyaan ini** menunjukkan kode induk dan nama yang akan dipakai anak.
2. **Terkunci** berarti induknya belum disetujui, sehingga tombol Pilih dan Simpan belum aktif.

Cara membukanya: tekan **Munculkan induk ... lebih dulu**, lalu putuskan induknya. Anak biasanya ikut disetujui otomatis. Sementara itu, anak tetap boleh dilewati atau dihapus.

Induk pertanyaan lanjutan ditebak dari letaknya di berkas, jadi periksa kembali apakah tebakannya benar.

## Pertanyaan berjawaban ganda (SET)
Pertanyaan seperti "Dari mana saja Anda mendapat informasi?" biasanya menghasilkan beberapa kolom, satu untuk tiap jawaban. Sistem menampilkannya sebagai satu baris.

![Persetujuan satu kelompok SET](gambar/review_set.png)

1. Penjelasan ke keluarga mana kelompok ini tersambung, berapa posisi yang mewarisi nama lama, dan berapa yang baru.
2. **Setujui otomatis (aturan posisi)**: jawaban ke-1 disambungkan ke posisi 1, jawaban ke-2 ke posisi 2, dan seterusnya. Ini pilihan yang tepat untuk hampir semua kasus.
3. **Ubah nama manual / pakai kata pembeda**: pakai bila tiap kolom mewakili pilihan tertentu, misalnya kolom "Televisi" dan kolom "Internet", bukan jawaban pertama dan kedua.

## Kolom yang terdeteksi data pribadi (PII)
Sistem mengenalinya dari kata di label, misalnya "nama responden" atau "nomor telepon". Isi jawabannya tidak diperiksa, jadi data pribadi dengan label yang tidak biasa bisa lolos.

![Tiga pilihan untuk kolom data pribadi](gambar/review_pii.png)

1. **Kecualikan (jangan masukkan)**: pilihan yang disarankan. Kolom tidak masuk database gabungan.
2. **Ini BUKAN PII**: bila sistem keliru. Beri nama variabel, lalu simpan seperti kolom biasa.
3. **Ya PII, tapi tetap simpan**: bila kolomnya memang diperlukan dan Anda berwenang menyimpannya. Variabelnya diberi tanda PII.

Menemukan data pribadi yang tidak terdeteksi? Pakai **Hapus kolom ini**.

## Kolom duplikat dalam satu survei
**REVIEW_DUPLIKAT** muncul bila dua kolom dalam satu berkas punya teks yang sama persis. Penyebab yang umum:
- **Pertanyaan yang sama terekam dua kali**: simpan satu, lalu **Hapus kolom ini** untuk yang lain.
- **Label terlalu umum**, misalnya dua kolom berlabel "Alasan": keduanya berbeda. Lihat kolom sebelum dan sesudahnya, lalu beri nama yang membedakan.
- **Label terpotong**, sehingga ujung yang berbeda hilang: tambahkan berkas wording, lalu jalankan Re-scan.

## Menyetujui banyak kolom sekaligus
![Daftar di mode Setujui sekaligus](gambar/review_sekaligus.png)

1. Saring dulu, misalnya kategori skor **Cocok Sempurna** atau status **MATCH_KE_EXISTING**.
2. **Centang semua (kecuali yang berisiko)**.
3. **Kosongkan semua centang**, untuk memilih sendiri dari awal.
4. Kotak centang per baris. Bandingkan **Pertanyaan baru** dengan nama tujuannya, dan lepas centang yang tidak cocok.

**Perhatian:** baris sudah tercentang sejak awal, termasuk yang berstatus REVIEW. Saring atau periksa dulu sebelum menekan tombol setujui.

![Tombol di bawah daftar](gambar/review_sekaligus_aksi.png)

1. **Setujui ... baris** menyimpan semua yang tercentang. Baris tanpa saran nama dilewati, dan kolom anak hanya ikut bila induknya sudah disetujui atau ikut dicentang.
2. **Hapus ... baris** mengeluarkan semua yang tercentang dari antrian. Bisa dipulihkan di **Kelola antrian**.

## Arti tanda BERISIKO
Baris ditandai berisiko, dan tidak tercentang otomatis, bila:
- labelnya mendekati 256 karakter sehingga mungkin terpotong, atau
- ada lebih dari satu variabel yang sama-sama cocok.

Tinjau baris seperti ini satu per satu. Untuk label yang terpotong, tambahkan berkas wording supaya tandanya hilang.

## Membatalkan keputusan yang salah
![Mode Riwayat](gambar/review_riwayat.png)

1. **Batalkan SEMUA** membatalkan seluruh keputusan survei ini. Anda diminta mengetik `BATALKAN SEMUA`, dan tindakan ini tidak bisa dikembalikan.
2. **Batalkan (undo)** membatalkan satu keputusan saja.

Setelah dibatalkan, kolomnya kembali ke antrian. Variabel yang tidak lagi dipakai kolom mana pun ikut dibuang.

## Mengembalikan kolom yang terhapus atau terlewat
- **Dihapus**: buka mode **Kelola antrian**, gulir ke **Kolom yang sudah dihapus**, lalu tekan **Pulihkan**.
- **Dilewati**: di mode **Review baris baru**, ganti **Filter keputusan** supaya kolom yang dilewati ikut tampil.
- **Keliru masuk Evaluasi Entitas**: buka mode **Cek Evaluasi Entitas**, tekan **Ini KELIRU masuk sini**, lalu **Ya, kembalikan**.

## Kenapa dua pertanyaan yang mirip tidak dicocokkan
Karena pengaman topik. Bila satu pertanyaan menyebut "biaya" dan yang lain "waktu tunggu", skornya dipaksa 0 walaupun sisa kalimatnya sama. Tanpa pengaman ini, "Seberapa puas Anda dengan biaya layanan?" dan "Seberapa puas Anda dengan waktu tunggu layanan?" akan dianggap satu pertanyaan.

Daftar topiknya ada di berkas aturan dan bisa diganti di **Setelan**. Bila dua pertanyaan memang harus disatukan, cari variabelnya lewat **Cari langsung kode standar / pertanyaan di database**, lalu pilih sendiri.

## Memeriksa kolom yang disisihkan ke Evaluasi Entitas
Mode **Cek Evaluasi Entitas (klasifikasi)** menampilkan kolom survei ini yang dianggap pertanyaan entitas. Mode ini untuk memeriksa, bukan untuk menyetujui.

![Mode Cek Evaluasi Entitas](gambar/review_entitas.png)

1. **Ini KELIRU masuk sini**, lalu **Ya, kembalikan**, mengembalikan kolom ke review biasa dan menilainya ulang.

Untuk menyetujui kolom entitas, buka halaman **Evaluasi Entitas**.

## Mengelola antrian dan menandai survei selesai
![Kelola antrian, bagian atas](gambar/review_kelola.png)

1. **Status penyelesaian survei**: jumlah kolom yang tersisa. Bila sudah nol, tombol **Tandai ... SELESAI (tahap awal)** muncul. Kolom yang dilewati masih dihitung sebagai sisa, sedangkan kolom entitas tidak menghalangi.
2. **Re-scan antrian**: memproses ulang kolom yang belum diputuskan.

![Kelola antrian, bagian bawah](gambar/review_kelola_bawah.png)

3. **Riwayat operasi**: daftar unggahan dan Re-scan. **Buang perubahan** menghapus baris dari operasi itu yang belum diputuskan, dan tidak bisa dibatalkan.
4. **Hapus antrian**: menghapus semua kolom survei ini yang belum diputuskan atau dilewati. Keputusan yang sudah ada tetap aman. Tidak bisa dibatalkan.
5. **Kolom yang sudah dihapus**: tempat memulihkan kolom.

Tanda selesai hanya penanda. Survei yang sudah ditandai masih bisa diubah, dan **Batalkan tanda selesai (buka lagi)** menghapus tandanya.

## Proses ulang antrian (Re-scan)
Lakukan setelah:
- menyetujui survei lain, sehingga ada lebih banyak variabel untuk dibandingkan,
- menambahkan berkas wording,
- mengganti aturan di **Setelan**, atau
- memperbaiki nama yang diabaikan.

Caranya: buka **Kelola antrian**, periksa isian di bagian **Re-scan antrian**, ketik ulang nama survei, lalu tekan **Re-scan baris BELUM**. Hanya kolom yang belum diputuskan yang berubah.

## Mengunduh daftar keputusan ke Excel
Buka mode **Export ke Excel**.

![Mode Export ke Excel](gambar/review_ekspor.png)

1. **Filter status**. Kosongkan untuk menyertakan semua.
2. **Filter keputusan**. Kosongkan untuk menyertakan semua.
3. **Buat file Excel**.
4. **Download Excel** muncul setelah berkasnya jadi.

Isinya daftar kolom beserta keputusannya, cocok untuk diperiksa orang lain. Untuk jawaban responden, pakai halaman **Decode Data**.
