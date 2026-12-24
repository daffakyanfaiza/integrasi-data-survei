# Beranda

## Membaca halaman Beranda
![Halaman Beranda setelah contoh data dimuat](gambar/beranda.png)

1. **Menu halaman.** Kelompok **Alur kerja** berisi langkah utama dan sebaiknya diikuti dari atas ke bawah. Kelompok **Kelola** untuk merapikan data yang sudah masuk.
2. **Ringkasan angka.** Arti tiap angka dijelaskan di subbab berikutnya.
3. **Periksa data** membuka halaman Pemeriksaan data. Hasil pemeriksaan terakhir tertulis di sebelah kirinya.
4. **Progres per survei.** Tiap survei punya satu kartu berisi jumlah kolom yang selesai dan yang belum ditinjau.
5. **Lanjutkan tinjau** langsung membuka Review Pencocokan untuk survei itu.

Bila surveinya banyak, pakai kotak **Cari ID** atau **Cari nama, tahun, atau bulan survei** di atas daftar.

Tidak ada tombol di Beranda yang mengubah atau menghapus data survei.

## Arti angka ringkasan di Beranda
- **Total variabel unik**: banyaknya nama baku di database gabungan. Angka ini tumbuh lambat bila survei Anda banyak menanyakan hal yang sama.
- **Total kolom asli tercatat**: banyaknya kolom survei yang sudah tersambung ke nama baku.
- **Menunggu direview**: kolom yang belum Anda putuskan, dari semua survei. Kolom yang dilewati tidak dihitung di sini.
- **Survei terdaftar**: banyaknya survei, termasuk yang belum punya berkas.

## Membaca kartu progres survei
Tiap kartu menampilkan nama survei, nomor ID, waktu survei, dan bilah kemajuan.

| Yang tampil | Artinya |
|---|---|
| "30/30 selesai (100%)" | Semua kolom yang masuk antrian sudah diputuskan |
| "13 belum ditinjau" | Masih ada kolom yang menunggu keputusan |
| Keterangan jumlah dilewati | Kolom yang Anda tunda dengan **Lewati dulu**; perlu diputuskan lagi |
| "Belum diproses" | Survei sudah terdaftar, berkasnya belum diunggah |

## Angka di Beranda berbeda dengan di Review
Beranda menghitung semua kolom yang belum diputuskan, termasuk yang masuk ke Evaluasi Entitas. Halaman Review Pencocokan tidak menampilkan kolom entitas itu.

Jadi bila Review tampak kosong tetapi Beranda masih menunjukkan sisa, periksa berurutan:
1. Buka **Evaluasi Entitas**. Sisa itu biasanya ada di sana.
2. Di Review Pencocokan, ganti **Filter keputusan** supaya kolom yang dilewati ikut tampil.
3. Pastikan **Filter status** dan **Filter kategori skor** kembali ke **Semua**.
