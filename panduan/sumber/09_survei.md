# Kelola survei

## Mencari dan membuka pengaturan survei
![Daftar survei](gambar/survei_daftar.png)

1. **Cari ID**.
2. Cari berdasarkan nama, wilayah, provinsi, tahun, atau bulan.
3. Saringan tahun.
4. Kartu survei: waktu, jumlah variabel yang sudah tersambung, jumlah baris antrian, dan status peninjauan.
5. **Kelola survei ini** membuka dua tab, yaitu **Wording lengkap** dan **Edit / hapus**.

Status `BERLANGSUNG` berarti belum ditandai selesai. `SELESAI_TAHAP_1` berarti sudah ditandai selesai di Review Pencocokan.

## Melengkapi wording survei yang sudah diproses
Pakai ini bila label pertanyaannya ternyata terpotong. Berkas yang diterima dijelaskan di [[Berkas wording untuk label yang terpotong]].

![Tab Wording lengkap](gambar/survei_wording.png)

1. Jumlah teks lengkap yang sudah tersimpan. Belum ada bila Anda belum pernah menyimpannya.
2. Unggah berkasnya, lalu pastikan kolom kode dan kolom teksnya benar.
3. **Simpan berkas wording ini**.
4. **Untuk kolom yang belum diputuskan**: ketik ulang nama survei, lalu tekan **Re-scan survei ini pakai file wording**. Skor dan statusnya dihitung ulang dari teks lengkap.
5. **Untuk kolom yang sudah disetujui**: tekan **Cek dulu (preview)**, lalu ikuti subbab berikutnya.

## Menambal label kolom yang sudah disetujui
Setelah **Cek dulu (preview)**, muncul daftar label lama dan penggantinya.
1. Hilangkan centang pada label yang tidak ingin diganti.
2. Ketik ulang nama survei.
3. Tekan **Tambal ... label yang tercentang**.

Yang berubah hanya teks pertanyaan yang tersimpan. Variabelnya tetap sama. Bila keliru, tekan **Batalkan ... tambalan ini (undo)** sebelum menutup keterangannya.

Bila setelah melihat teks lengkapnya ternyata kolom itu tersambung ke variabel yang salah, batalkan keputusannya di Riwayat, lalu putuskan ulang.

## Mengubah nama, waktu, atau wilayah survei
![Tab Edit / hapus](gambar/survei_edit.png)

1. **Nama survei**. Harus unik.
2. **Tahun** dan **Bulan**.
3. **Wilayah** dan **Provinsi**. Dipakai sebagai saringan di Decode Data dan petunjuk di Evaluasi Entitas.
4. **Metode wawancara** dan **Jumlah sampel**, hanya sebagai catatan.
5. **Simpan perubahan**. Tidak memengaruhi pencocokan maupun jawaban, dan bisa diubah lagi kapan saja.
6. **Zona berbahaya**, lihat subbab berikutnya.
7. Ketik nama surveinya untuk konfirmasi.
8. **Hapus survei ini secara PERMANEN**.

## Menghapus survei
Menghapus survei membuang antrian, semua keputusan, jawaban responden, dan keterangan survei itu. Variabel yang hanya dipakai survei itu ikut terhapus. Variabel yang dipakai survei lain tetap ada.

Tidak bisa dibatalkan. Sebelum menghapus, pertimbangkan pilihan yang lebih ringan:

| Masalahnya | Cukup lakukan |
|---|---|
| Nama atau tahunnya salah | **Simpan perubahan** |
| Salah berkas | [[Salah mengunggah berkas]] |
| Jawabannya ditarik dari berkas yang salah | [[Menghapus jawaban yang salah tarik]] |
| Keputusannya banyak yang salah | **Batalkan SEMUA** di mode Riwayat |
