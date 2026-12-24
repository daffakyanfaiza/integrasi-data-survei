# Memecahkan masalah

## Langkah pertama bila ada yang tidak beres
1. Baca pesan di layar sampai selesai. Biasanya letak kesalahannya disebutkan.
2. Cari gejalanya di bab ini, atau artinya di bab Arti pesan di layar.
3. Jangan mencoba tombol hapus sebagai percobaan.
4. Bila tampilannya aneh, pindah ke halaman lain lalu kembali.
5. Jalankan **Pemeriksaan data** untuk memastikan datanya baik-baik saja.

## Tombol tidak bisa ditekan
Tombol abu-abu berarti ada syarat yang belum terpenuhi.

| Tombol | Aktif bila |
|---|---|
| **Daftarkan survei ini** | Nama terisi dan belum dipakai survei lain |
| **Proses file ini** | Berkas sudah dipilih dan nama survei diketik ulang persis |
| **Pilih** atau **Simpan sebagai variabel baru** pada kolom anak | Induknya sudah diputuskan |
| **Pilih** pada hasil pencarian | Centang konfirmasi, bila variabelnya sudah dipakai kolom lain dari survei itu |
| **Re-scan baris BELUM** | Nama survei diketik ulang persis |
| **Hapus antrian ini** | `HAPUS ANTRIAN` diketik persis |
| **Batalkan ... keputusan ini** | `BATALKAN SEMUA` diketik persis |
| **Terapkan ... rename** | Kotak pernyataan sudah dicentang |
| **Tarik Semua Jawaban** | Berkasnya ada dan kotak pernyataan sudah dicentang |
| **Hapus data jawaban survei ini** | Kalimat konfirmasi diketik persis |
| **Pakai aturan ini** | Aturan yang dipilih berbeda dari yang sedang aktif |

Untuk isian ketik ulang, paling aman salin teksnya dari layar lalu tempel.

## Tombol tidak muncul
| Tombol | Kenapa tidak muncul |
|---|---|
| **Muat contoh data** | Sudah ada survei terdaftar |
| **Lanjutkan tinjau** | Tidak ada kolom yang menunggu di survei itu |
| **Setujui otomatis (aturan posisi)** | Barisnya bukan SET |
| **Tandai ... SELESAI** | Masih ada kolom yang belum diputuskan atau dilewati |
| **Download Excel** | **Buat file Excel** belum ditekan |
| **Unduh hasil ini (.xlsx)** | **Siapkan file Excel** belum ditekan |

## Kolom tidak muncul di Review Pencocokan
Periksa berurutan:
1. **Survei aktif** sudah benar?
2. **Filter status** dan **Filter kategori skor** sudah **Semua**?
3. **Filter keputusan** masih **Hanya yang belum disentuh**? Ganti bila kolomnya pernah dilewati.
4. Kolomnya pertanyaan entitas? Buka halaman **Evaluasi Entitas**.
5. Sudah disetujui? Lihat mode **Riwayat**.
6. Sudah dihapus? Lihat bagian bawah mode **Kelola antrian**.
7. Tidak punya teks pertanyaan? Kolom seperti itu dianggap catatan teknis dan tidak masuk antrian. Tambahkan teksnya lewat berkas wording, lalu jalankan Re-scan.

## Label pertanyaan terpotong
Gejalanya: kalimat berhenti di tengah, muncul tanda BERISIKO, atau beberapa kolom tampak sama persis. Penyebabnya batas 256 karakter di SPSS.

| Keadaan survei | Yang dilakukan |
|---|---|
| Belum diproses | Unggah berkas wording bersamaan dengan berkas datanya |
| Sudah diproses, belum disetujui | Kelola survei > Wording lengkap > **Re-scan survei ini pakai file wording** |
| Sudah disetujui | Kelola survei > Wording lengkap > **Cek dulu (preview)**, lalu tambal |
| Sudah ditarik jawabannya | Sama seperti di atas. Tarik ulang hanya bila keputusannya berubah |

## Kolom telanjur disetujui ke variabel yang salah
1. Review Pencocokan, mode **Riwayat**, tekan **Batalkan (undo)** pada kolom itu.
2. Kembali ke **Review baris baru**, lalu pilih variabel yang benar.
3. Bila jawabannya sudah pernah ditarik, tarik ulang di Decode Data.

Tidak ada batas waktu untuk membatalkan.

## Variabel salah digabung atau salah dipisah
**Salah digabung** (seharusnya dua variabel):
1. Kelola variabel, mode **Pisahkan alias (beda topik)**.
2. Cari variabelnya, lalu tekan **Lihat alias**.
3. Pada tiap kolom yang salah masuk, buka **Pisahkan kolom ini**, pilih **Jadikan variabel baru**, lalu isi nama lamanya. Untuk kolom kedua dan seterusnya, pilih **Cocokkan ke variabel lain**.

**Salah dipisah** (seharusnya satu variabel): pakai mode **Gabung 2 variabel**.

Setelah itu, tarik ulang jawaban survei yang terkait.

## Jawaban yang ditarik lebih sedikit dari perkiraan
1. Lihat ringkasan penarikan, bagian kolom yang belum tertarik. Alasannya tertulis per kolom.
2. Selesaikan kolom yang masih menunggu di Review Pencocokan.
3. Selesaikan kolom entitas di Evaluasi Entitas.
4. Pastikan berkasnya versi yang sama dengan yang diproses.
5. Jawaban kosong memang tidak disimpan.
6. Periksa **Filter** di Lihat Database.

Setelah diperbaiki, tekan **Tarik Semua Jawaban** lagi.

## Kolom biasa dianggap SET, atau sebaliknya
- **Bukan SET, tetapi terdeteksi SET**: jangan tekan **Setujui otomatis**. Buka **Ubah nama manual / pakai kata pembeda**, lalu beri nama tiap kolom sesuai isinya.
- **SET, tetapi muncul terpisah**: setujui satu per satu dengan nama dasar yang sama dan akhiran `_SET_2`, `_SET_3`, dan seterusnya.
- **Telanjur disetujui**: batalkan di **Riwayat**. Semua kolom kelompok itu kembali bersamaan.

## Proses tidak kunjung selesai
1. Lihat bilah kemajuan di bilah samping. Bila angkanya masih bertambah, tunggu saja.
2. Bila berhenti lama, tekan **Batalkan**, lalu coba sekali lagi.
3. Bila berhenti di titik yang sama, buka berkasnya di program lain dan periksa kolom di sekitar titik itu.
4. Bila halaman telanjur dimuat ulang, jangan langsung menekan tombol proses lagi. Tunggu sebentar, lalu periksa jumlah antrian di Beranda.

## Asisten tidak menemukan jawaban
- Ganti kata-katanya dengan nama tombol atau halaman yang tertulis di layar.
- Buka juga subbab kedua dan ketiga yang ditampilkan.
- Lihat [[Satu hal, banyak sebutan]] untuk istilah yang dipakai buku ini.
- **Server tidak dapat dihubungi**: pastikan Ollama atau LM Studio menyala, dan alamatnya benar.
- **Model gagal menjawab**: bagian panduan yang cocok tetap ditampilkan di bawahnya. Coba model yang lebih kecil bila memorinya tidak cukup.

## Aplikasi tidak mau terbuka
| Gejala | Penyebab | Cara mengatasi |
|---|---|---|
| `ModuleNotFoundError` | Ada pustaka yang belum terpasang | Jalankan `python -m pip install -r requirements.txt` |
| `streamlit` tidak dikenali | Perintahnya tidak ada di PATH | Jalankan `python -m streamlit run app.py` |
| Pemasangan berhenti atau *timed out* | Koneksi internet terputus | Ulangi dengan `python -m pip install --only-binary=:all: --timeout 60 --retries 10 -r requirements.txt` |
| Database tidak dapat dibuka | `db_key.txt` hilang, isinya berubah, atau baru ditambahkan belakangan | Kembalikan `data_lokal/db_key.txt` seperti semula |
| Halaman putih terus | Aplikasi masih memuat, atau berhenti karena galat | Tunggu beberapa detik, muat ulang, lalu lihat pesan di jendela Command Prompt |
| Alamat sudah dipakai | Aplikasi yang sama masih berjalan di jendela lain | Tutup jendela lama, atau tambahkan `--server.port 8502` |

## Data hilang setelah halaman dimuat ulang
Bila Anda memakai demo publik, itu memang perilakunya. Tiap kali dimuat ulang, Anda mendapat ruang baru yang kosong. Lihat [[Data di demo publik]].

Bila aplikasinya berjalan di komputer sendiri, data tidak hilang. Pastikan Anda menjalankannya dari folder yang sama, karena tiap folder aplikasi punya `data_lokal/` sendiri.
