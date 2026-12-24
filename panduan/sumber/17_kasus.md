# Contoh kasus

## Kasus 1: survei baru dari unggahan sampai jadi data
Memakai contoh data, dengan survei **Survei Layanan Nirmala Lanjutan**.
1. Di **Beranda**, muat contoh data, lalu unduh berkas survei tersebut.
2. Buka **Upload & proses** dan pilih surveinya. Isi nama yang diabaikan: `Kota Nirmala, Nirmala`.
3. Unggah berkasnya, ketik ulang nama surveinya, lalu tekan **Proses file ini**.
4. Hasilnya 16 baris: 8 cocok, 4 kandidat baru, 2 perlu review, dan 2 entitas.
5. Tekan **Lanjut ke Review Pencocokan**, lalu pilih mode **Setujui sekaligus**.
6. Saring status **MATCH_KE_EXISTING**. Baca tiap pasangan, lepas centang yang tidak cocok, lalu setujui.
7. Pindah ke **Review baris baru** untuk sisanya. Baca kandidatnya sebelum membuat variabel baru.
8. Buka **Evaluasi Entitas** dan putuskan entitasnya.
9. Buka **Decode Data**, pilih surveinya, centang pernyataannya, lalu tekan **Tarik Semua Jawaban**.
10. Di **Lihat Database**, pilih bentuk **Lebar**, lalu unduh.

## Kasus 2: skor tinggi, tetapi pertanyaannya berbeda
Pertanyaan baru: "Seberapa puas Anda dengan kebersihan angkutan umum?". Saran sistem: variabel tentang **biaya** angkutan umum.

Kalimatnya memang hampir sama, dan kata "kebersihan" belum terdaftar sebagai aspek. Yang perlu dilakukan:
1. Jangan tekan **Pilih**.
2. Periksa kandidat lain, lalu cari "kebersihan" di pencarian langsung.
3. Bila tidak ada, simpan sebagai variabel baru: `PUAS_KEBERSIHAN_ANGKUTAN_UMUM`.
4. Supaya tidak terulang, tambahkan topik kebersihan ke kelompok aspek di berkas aturan.

## Kasus 3: skor rendah, tetapi pertanyaannya sama
Kolom `P13` di survei Sagara: "Apa masalah paling mendesak di kabupaten ini menurut Saudara?". Kandidat teratasnya `MASALAH_PALING_MENDESAK_KOTA` dengan skor 0,769, sehingga statusnya REVIEW.

Yang ditanyakan sama, hanya susunan kalimat dan sebutan wilayahnya berbeda. Tekan **Pilih**. Kolom `P13LN` ("Masalah lainnya, sebutkan") ikut disetujui sebagai `MASALAH_PALING_MENDESAK_KOTA_LAINNYA`.

## Kasus 4: dua kolom tampak sama persis
Dua kolom punya label yang sama, dan yang kedua berstatus REVIEW_DUPLIKAT.
1. Lihat panjang labelnya. Bila mendekati 256 karakter, kemungkinan ujungnya terpotong.
2. Unggah berkas wording di **Kelola survei**, lalu jalankan Re-scan.
3. Bila setelah itu teksnya berbeda, keduanya muncul sebagai pertanyaan biasa.
4. Bila teks lengkapnya tetap sama, periksa kuesionernya. Hapus salah satu hanya bila memang terekam dua kali.

## Kasus 5: klinik bernama sama di dua kota
Di Evaluasi Entitas muncul "KLINIK MELATI" dari dua survei, dengan keterangan provinsi berbeda.
1. Buka grupnya, lalu lihat survei dan wilayahnya.
2. Cari tahu apakah keduanya satu jaringan atau dua klinik yang tidak berhubungan.
3. Bila tidak berhubungan, tekan **Pisah per survei**.
4. Bila ingin nama yang lebih jelas, ganti namanya di **Kelola variabel**, misalnya menjadi `KEPUASAN_KLINIK_MELATI_ARUNIKA`.

## Kasus 6: berkas yang diunggah ternyata milik survei lain
Tandanya: jumlah kolom tidak sesuai, atau hampir semua menjadi kandidat baru padahal surveinya mirip dengan yang sudah ada.
1. Jangan menyetujui apa pun.
2. Buka **Kelola antrian**, bagian **Riwayat operasi**, lalu **Buang perubahan**.
3. Unggah berkas yang benar ke survei yang sama. Tidak perlu mendaftarkan survei baru.

## Kasus 7: membandingkan hasil dua survei
Anda ingin membandingkan kepuasan angkutan umum tahun 2023 dan 2024.
1. Di **Kelola variabel**, cari variabelnya. Pastikan kedua survei terisi di matriksnya.
2. Di **Decode Data**, tab **Info Skala**, periksa apakah pilihan jawabannya sama.
3. Di **Lihat Database**, saring kedua survei dan variabel itu, lalu unduh bentuk **Lebar**.
4. Hitung persentasenya di program lain. Bila ada bobot sampel, sertakan variabel bobotnya.
5. Perhatikan bahwa cakupan wilayah dan cara pengambilan sampel tiap survei bisa berbeda.

## Kasus 8: memakai aplikasi untuk bidang lain
Anda punya survei kepuasan merek minuman, bukan layanan publik.
1. Di **Setelan**, pilih aturan bawaan **Survei merek**, lalu unduh sebagai titik awal.
2. Sesuaikan topiknya. Contohnya kelompok aspek berisi HARGA, RASA, dan KEMASAN.
3. Sesuaikan pola entitas, misalnya "pernah membeli" untuk nama merek.
4. Unggah, lalu proses satu survei sebagai percobaan.
5. Catat tebakan yang salah, perbaiki aturannya, lalu jalankan Re-scan sampai hasilnya memuaskan.
