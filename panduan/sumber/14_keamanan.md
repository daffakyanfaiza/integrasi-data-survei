# Keamanan dan penyimpanan data

## Di mana data disimpan
Bila dijalankan di komputer sendiri, semuanya ada di folder `data_lokal/` di dalam folder aplikasi. Tidak ada yang diunggah ke internet.

| Berkas atau folder | Isi |
|---|---|
| `database_survei.db` | Daftar survei, variabel, antrian, dan semua keputusan |
| `database_jawaban.db` | Jawaban responden yang sudah ditarik |
| `berkas_survei/` | Salinan berkas survei yang diunggah |
| `berkas_wording/` | Teks pertanyaan lengkap |
| `koreksi_saran.csv` | Koreksi kategori dari halaman Saran tertulis |
| `berkas_decode/` | Berkas pengganti yang diunggah di Decode Data |

Folder ini tidak ikut terunggah ke GitHub, karena sudah dikecualikan di `.gitignore`.

## Mengunci database dengan sandi
Bawaannya, database tidak dikunci. Untuk menguncinya:
1. Pasang pustakanya: `pip install -r requirements-enkripsi.txt`
2. Buat berkas `db_key.txt` di folder `data_lokal/`, berisi sandi Anda.
3. Jalankan aplikasi.

Lakukan ini **sebelum** aplikasi dipakai pertama kali, karena database yang sudah dibuat tanpa sandi tidak bisa dibuka lagi setelah berkas kuncinya ditambahkan. Bila itu terjadi, hapus lagi `db_key.txt`; datanya tidak rusak.

Simpan salinan `db_key.txt` di tempat terpisah. Bila hilang, isi database tidak bisa dibuka lagi oleh siapa pun. Jangan mengirimnya lewat pesan atau surel.

## Mencadangkan data
1. Hentikan aplikasi dengan Ctrl+C di jendela Command Prompt.
2. Salin seluruh folder `data_lokal/` ke tempat lain, dan beri tanggal pada namanya.
3. Jalankan aplikasi lagi.

Untuk memulihkan, hentikan aplikasi, lalu ganti folder `data_lokal/` dengan salinannya. Salinannya sama sensitifnya dengan data asli, jadi simpan di tempat yang aman.

Buat cadangan sebelum menghapus survei, menggabungkan variabel, membatalkan semua keputusan, atau memperbarui aplikasi.

## Tindakan yang bisa dan tidak bisa dibatalkan
| Tindakan | Bisa dibatalkan? | Caranya |
|---|---|---|
| Menyetujui kolom | Ya | Riwayat > **Batalkan (undo)** |
| Melewati kolom | Ya | Putuskan kapan saja |
| Menghapus kolom dari antrian | Ya | Kelola antrian > **Pulihkan** |
| Mengganti nama variabel | Ya, manual | Ganti lagi ke nama lama |
| Memisahkan alias | Ya | **Riwayat pisah/hapus alias** |
| Menambal label | Ya, sebelum keterangannya ditutup | **Batalkan ... tambalan ini (undo)** |
| Mengubah keterangan survei | Ya, manual | Ubah lagi |
| Menggabung dua variabel | Tidak langsung | Keluarkan kolomnya lewat **Pisahkan alias** |
| Menghapus kolom di Cek duplikat | Tidak | |
| **Batalkan SEMUA** keputusan | Tidak | Harus ditinjau ulang |
| Buang perubahan, Hapus antrian | Tidak | Unggah ulang berkasnya |
| Menghapus jawaban | Tidak langsung | Tarik ulang dari berkasnya |
| Menghapus survei | Tidak | Daftarkan dan proses dari awal |

## Data pribadi responden
- Kolom dengan label seperti "nama responden" atau "nomor telepon" ditandai otomatis dan tidak masuk database sebelum Anda memutuskannya.
- Yang diperiksa hanya labelnya, bukan isinya. Kolom berlabel "Catatan" yang ternyata berisi nama tidak akan terdeteksi.
- Variabel yang disimpan dengan tanda PII bawaannya tidak ikut di Export daftar variabel.
- **Lihat Database tidak menyembunyikan variabel PII.** Saring dulu sebelum mengunduh data untuk dibagikan.
- Berkas asli di `berkas_survei/` tetap memuat semua kolom, termasuk yang Anda kecualikan.

## Sebelum membagikan data ke luar tim
1. Jalankan **Pemeriksaan data**.
2. Di Decode Data, pilih hanya variabel yang diperlukan.
3. Pastikan tidak ada nama, nomor telepon, alamat, atau nomor kuesioner.
4. Periksa isian bebas, misalnya variabel berakhiran `_LAINNYA`. Responden kadang menuliskan data pribadi di sana.
5. Buka berkas unduhannya dan lihat beberapa baris sebelum dikirim.
