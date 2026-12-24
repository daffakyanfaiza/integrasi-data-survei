# Mulai cepat

## Cara membaca buku ini
Buku ini tidak harus dibaca berurutan. Cari situasi Anda di tabel berikut.

| Situasi Anda | Mulai dari |
|---|---|
| Baru pertama kali membuka aplikasi | Bab 1 ini, lalu bab Peta aplikasi |
| Tahu apa yang ingin dikerjakan, tidak tahu letaknya | [[Peta tugas: saya ingin ..., buka di mana?]] |
| Sedang membuka satu halaman dan bingung | Bab dengan nama halaman itu |
| Ada yang tidak beres | Bab Memecahkan masalah |
| Ada pesan di layar yang tidak dipahami | Bab Arti pesan di layar |
| Ingin tahu kenapa sistem menebak begitu | Bab Cara kerja mesin pencocokan |
| Ingin melihat contoh lengkap | Bab Contoh kasus |
| Lupa arti sebuah istilah | [[Istilah penting]] |

Nama tombol, isian, dan halaman ditulis **tebal**, persis seperti di layar. Angka pada gambar dijelaskan oleh daftar bernomor tepat di bawahnya.

## Apa kegunaan aplikasi ini
Lembaga survei biasanya punya banyak data lama yang sulit digabung. Kode kolomnya berbeda di tiap survei, dan pertanyaan yang sama ditulis dengan kalimat berbeda.

Contoh dari data demo: dua survei menanyakan hal yang sama, tetapi berkasnya tidak bisa langsung disatukan.

| Survei | Kode kolom | Teks pertanyaan |
|---|---|---|
| Nirmala | `Q20` | Menurut Ibu/Bapak, apa masalah paling mendesak di kota ini? |
| Sagara | `P13` | Apa masalah paling mendesak di kabupaten ini menurut Saudara? |

Aplikasi ini menebak kolom mana yang menanyakan hal yang sama, meminta Anda memutuskan yang meragukan, lalu menyatukan jawabannya di bawah satu nama, misalnya `MASALAH_PALING_MENDESAK_KOTA`.

Keputusan akhir selalu di tangan Anda. Sistem hanya memberi saran beserta skornya.

## Apa yang tidak dilakukan aplikasi
- Tidak menyetujui satu kolom pun tanpa tindakan Anda, setinggi apa pun skornya.
- Tidak menyamakan skala jawaban yang berbeda. Aplikasi hanya memberi tahu bahwa skalanya berbeda.
- Tidak menghitung statistik, pembobotan, atau grafik. Hasilnya diunduh untuk diolah di program lain.
- Tidak mengubah berkas asli Anda. Yang disimpan adalah salinannya.
- Tidak punya akun atau hak akses per orang. Isian **Nama Anda** hanya untuk pencatatan.
- Tidak mengenali semua data pribadi. Yang dikenali hanya yang labelnya memuat kata kunci tertentu.

## Urutan kerja dari awal sampai selesai
1. **Upload & proses**: daftarkan survei, unggah berkasnya, lalu proses. Sistem membandingkan tiap kolom dengan variabel yang sudah ada.
2. **Review Pencocokan**: setujui, perbaiki, atau tolak saran sistem.
3. **Evaluasi Entitas**: khusus pertanyaan yang diulang untuk banyak nama, misalnya "Seberapa puas Anda dengan layanan X?". Lewati bila survei Anda tidak punya pertanyaan seperti ini.
4. **Decode Data**: tarik jawaban responden ke database gabungan, lalu unduh hasilnya.
5. **Saran tertulis**: bila ada pertanyaan terbuka, kelompokkan jawabannya.
6. **Pemeriksaan data**: cek apakah ada yang janggal.

Tiap langkah boleh dihentikan di tengah jalan. Keputusan tersimpan begitu tombolnya ditekan, jadi pekerjaan bisa dilanjutkan kapan saja.

Siklus ini berulang untuk tiap survei baru. Makin banyak survei yang selesai, makin banyak variabel untuk dibandingkan, dan makin sedikit yang perlu diputuskan sendiri.

## Mencoba dengan contoh data
![Beranda saat aplikasi masih kosong](gambar/beranda_kosong.png)

1. Semua angka masih nol karena belum ada survei.
2. Tekan **Muat contoh data** dan tunggu sampai selesai.

Empat survei fiktif akan muncul:

| Survei | Keadaan | Cocok untuk melihat |
|---|---|---|
| Survei Layanan Kota Nirmala | Semua kolom sudah diputuskan | Hasil jadi, Riwayat, Decode Data |
| Kepuasan Warga Arunika | Baru sebagian | Setujui sekaligus, membatalkan keputusan |
| Indeks Pelayanan Sagara | Belum disentuh | Review satu per satu |
| Survei Layanan Nirmala Lanjutan | Terdaftar, belum ada berkasnya | Mencoba mengunggah sendiri |

Untuk mencoba mengunggah sendiri, tekan **Unduh berkas Survei Layanan Nirmala Lanjutan untuk dicoba diunggah** di Beranda, lalu ikuti [[Mengunggah dan memproses berkas]].

Semua kota, layanan, dan responden di contoh ini karangan.

## Menjalankan aplikasi di komputer sendiri
Diperlukan Python 3.10 atau lebih baru.

1. Buka Command Prompt atau Terminal, lalu masuk ke folder aplikasi.
2. Pasang kebutuhannya, cukup sekali: `python -m pip install -r requirements.txt`
3. Jalankan: `python -m streamlit run app.py`
4. Browser terbuka sendiri. Bila tidak, buka alamat yang tertulis di jendela itu, biasanya `http://localhost:8501`.

Jangan menutup jendela Command Prompt selama aplikasi dipakai. Untuk menghentikan aplikasi, tekan Ctrl+C di jendela itu.

Bila gagal terpasang atau gagal terbuka, lihat [[Aplikasi tidak mau terbuka]].

## Data di demo publik
Di versi yang dibuka lewat internet, tiap pengunjung mendapat ruang data sendiri. Pengunjung lain tidak melihat isinya. Ruang itu bersifat sementara: memuat ulang halaman memberi Anda ruang baru yang kosong, dan ruang yang tidak dipakai lebih dari 6 jam dihapus.

**Jangan mengunggah data asli ke demo publik.** Untuk data sungguhan, jalankan aplikasi di komputer sendiri. Data kemudian tersimpan di komputer itu dan tidak hilang saat halaman dimuat ulang.

Dua fitur dimatikan di demo publik: mengunggah aturan pencocokan sendiri, dan mengunggah model AI berupa berkas GGUF.
