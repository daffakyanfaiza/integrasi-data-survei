# Saran tertulis

## Kegunaan halaman Saran tertulis
Kuesioner sering ditutup dengan pertanyaan terbuka, misalnya "Apa saran Anda untuk pemerintah kota?". Jawabannya berupa kalimat bebas, sehingga tidak bisa langsung dihitung.

Halaman ini membaca tiap jawaban dan memasukkannya ke satu kategori. Contohnya "antre di puskesmas terlalu lama" masuk ke **Waktu dan antrean**. Setelah itu, jumlah dan persentasenya bisa dibandingkan antar survei.

Tebakannya dibuat oleh model *machine learning* yang belajar dari contoh kalimat berlabel. Yang meragukan ditandai supaya Anda periksa.

## Mengelompokkan saran responden
![Memilih jawaban dan kategori](gambar/saran_pilih.png)

1. **Sumber jawaban**. **Data yang sudah ditarik** memakai hasil Decode Data. **Unggah berkas** untuk Excel atau CSV dari luar aplikasi.
2. **Pertanyaan terbuka**. Hanya variabel yang isinya kalimat yang ditampilkan.
3. **Contoh untuk melatih**. Contoh bawaan berisi sembilan kategori untuk layanan kota.
4. Jumlah contoh dan ketepatan modelnya.

Hasilnya langsung muncul di bawahnya. Tidak ada data survei yang berubah.

Bila **Pertanyaan terbuka** kosong, pertanyaan sarannya belum disetujui di Review Pencocokan, atau jawabannya belum ditarik di Decode Data.

## Membaca hasil pengelompokan saran
![Hasil pengelompokan](gambar/saran_hasil.png)

1. Jumlah jawaban, jumlah yang cukup yakin, dan jumlah yang perlu diperiksa.
2. Jumlah jawaban tiap kategori.
3. **Persentase per survei**, bila jawabannya berasal dari lebih dari satu survei.

Tiap jawaban hanya masuk ke satu kategori. "Bus kotor dan sering telat" menyinggung dua hal, tetapi dihitung sekali di kategori yang paling kuat.

Persentasenya belum memakai bobot sampel. Untuk laporan resmi, unduh hasilnya lalu hitung dengan bobotnya.

## Memperbaiki kategori yang keliru
![Tabel pemeriksaan](gambar/saran_periksa.png)

1. **Tampilkan yang perlu diperiksa saja**. Matikan untuk melihat semuanya.
2. Tabel jawaban, dimulai dari yang paling meragukan. Klik sel **Kategori** untuk menggantinya. Bila tebakannya sudah tepat, centang **Sudah benar**.
3. **Simpan ... koreksi dan latih ulang**.
4. **Unduh hasil (.xlsx)**.

Kolom **Kata penentu** menunjukkan kata yang membuat model memilih kategori itu, dan **Kemungkinan lain** menunjukkan pilihan keduanya.

Koreksi Anda dipakai untuk melatih ulang model, sehingga kalimat serupa ikut membaik. Koreksi disimpan di `data_lokal/koreksi_saran.csv`.

## Memakai kategori sendiri
Kategori bawaan dibuat untuk layanan kota. Untuk bidang lain, siapkan contoh sendiri.
1. Pilih **Contoh saya sendiri**, lalu **Unduh contoh bawaan sebagai pola**.
2. Isi dua kolom: teks dan kategorinya. Ambil kalimatnya dari jawaban responden yang sebenarnya.
3. Beri minimal 5 contoh per kategori. Dengan 30 sampai 50 contoh yang beragam, hasilnya biasanya jauh lebih baik.
4. Unggah berkasnya, lalu pilih kolom teks dan kolom kategorinya.

Pakai kategori yang jelas batasnya. Bila dua orang sering berbeda pendapat tentang satu kategori, model juga akan bingung.

## Seberapa tepat pengelompokan saran
Diukur pada 90 kalimat yang tidak dipakai melatih, dengan bahasa yang sengaja dibuat santai.

| Cara | Tepat |
|---|---|
| Mencari kata kunci saja | 56% |
| Model yang dipakai | 80% |
| Model yang dipakai, hanya yang cukup yakin | 87% (48 dari 55) |

Kalimatnya karangan dan ditulis oleh pembuat aplikasi ini, jadi pada data asli hasilnya bisa lebih rendah. Sebelum memakai angkanya, periksa sendiri sekitar 50 jawaban secara acak.

Yang sering keliru: kalimat sangat pendek, kalimat tentang dua hal, sindiran, dan kata yang belum pernah ada di contoh. Cara menghitung ulang: `python -m evaluasi.ukur_saran`.
