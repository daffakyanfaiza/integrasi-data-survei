# Istilah dan rujukan teknis

## Istilah penting
- **Kolom** atau **kode asli**: nama kolom di berkas survei, misalnya `Q7`.
- **Label**: teks pertanyaan milik kolom itu.
- **Variabel standar**, **kode standar**, atau **master**: nama baku yang dipakai bersama oleh semua survei.
- **Alias**: hubungan antara satu kolom asli dan satu variabel standar.
- **Antrian**: daftar kolom yang menunggu keputusan Anda.
- **Skor**: tingkat kemiripan dua pertanyaan, dari 0 (berbeda) sampai 1 (sama).
- **Kandidat**: variabel yang disarankan untuk satu kolom.
- **Induk dan anak**: pertanyaan utama dan kolom lanjutannya, misalnya "Lainnya, sebutkan".
- **SET**: beberapa kolom untuk satu pertanyaan yang boleh dijawab lebih dari satu.
- **Entitas**: nama yang dinilai responden, misalnya layanan, merek, atau instansi.
- **PII**: data pribadi, misalnya nama dan nomor telepon responden.
- **Wording**: teks pertanyaan lengkap seperti di kuesioner.
- **Topik**: hal yang dibahas kalimat, misalnya biaya. Dipakai untuk mencegah salah gabung.
- **Aturan**: berkas berisi topik, sinonim, dan pola untuk satu bidang survei.
- **Re-scan**: menghitung ulang tebakan untuk kolom yang belum diputuskan.
- **Decode** atau **Tarik Data**: membaca jawaban responden dan menerjemahkannya menjadi teks.
- **Model**: hasil belajar komputer dari contoh, dipakai untuk menebak kategori saran.
- **Contoh berlabel** atau **data latih**: kalimat yang sudah diberi kategori yang benar.
- **Keyakinan**: seberapa yakin model pada tebakannya, 0 sampai 100%.
- **Skala**: daftar pilihan jawaban sebuah pertanyaan.

## Status dan keputusan pada tiap baris antrian
Tiap baris punya dua keterangan. **Status** adalah tebakan sistem, dan **keputusan** adalah tindakan Anda.

| Keputusan | Artinya | Tampil di |
|---|---|---|
| `BELUM` | Menunggu | Review baris baru, Setujui sekaligus |
| `LEWATI` | Ditunda | Sama, setelah saringannya diganti |
| `SELESAI` | Sudah tersambung ke variabel | Riwayat |
| `DIHAPUS` | Dikeluarkan | Kelola antrian, bagian paling bawah |

Status tidak berubah setelah Anda memutuskan. Jadi, baris berstatus REVIEW dengan keputusan SELESAI itu wajar.

## Akhiran nama variabel
| Akhiran | Artinya |
|---|---|
| `_LAINNYA` | Isian "Lainnya, sebutkan" dari pertanyaan induknya |
| `_LANJUTAN` | Pertanyaan "Jika ya, ..." setelah induknya |
| `_SET_2`, `_SET_3` | Jawaban kedua dan ketiga dari pertanyaan berjawaban ganda. Jawaban pertama memakai nama dasarnya |
| `_ULANG` | Pertanyaan entitas yang ditanyakan dua kali dalam satu survei |
| `_S2` | Entitas yang sengaja dipisah untuk survei dengan ID 2 |

## Isi database
**database_survei.db**

| Tabel | Isi satu baris |
|---|---|
| `sumber_survei` | Satu survei |
| `master_variabel` | Satu variabel standar |
| `alias_variabel` | Satu kolom survei yang tersambung ke variabel |
| `antrian_review` | Satu kolom beserta tebakan dan keputusannya |
| `pengaturan_upload_survei` | Nama yang diabaikan dan kode bukan PII per survei |
| `pengecualian_entitas` | Kolom yang Anda nyatakan bukan entitas |
| `riwayat_operasi` | Satu unggahan atau Re-scan |
| `log_pisah_alias` | Satu pemisahan alias |
| `riwayat_cek_kesehatan` | Satu kali Pemeriksaan data |

**database_jawaban.db**

| Tabel | Isi satu baris |
|---|---|
| `responden` | Satu responden dari satu survei |
| `jawaban_responden` | Satu jawaban: nilai asli dan terjemahannya |
| `skala_variabel` | Pilihan jawaban satu variabel di satu survei |
| `status_decode_survei` | Penarikan terakhir tiap survei |

Kedua berkas adalah database SQLite, dan bisa dibuka dengan program seperti DB Browser for SQLite bila tidak dikunci. Jangan mengubah isinya langsung.

## Susunan folder aplikasi
| Lokasi | Isi |
|---|---|
| `app.py` | Titik masuk dan daftar halaman |
| `pages_app/` | Satu berkas untuk satu halaman |
| `inti/` | Mesin pencocokan, pembaca aturan, koneksi dan skema database |
| `app_lib/` | Alur kerja, penarikan jawaban, asisten, klasifikasi saran, tampilan |
| `aturan/` | Aturan pencocokan bawaan |
| `panduan/` | Buku ini dan naskahnya |
| `demo/` | Pembuat data contoh |
| `evaluasi/` | Pengukuran ketepatan |
| `tests/` | Pengujian otomatis |
| `alat/` | Penyusun buku panduan dan pengambil gambarnya |
| `contoh_format/` | Contoh berkas survei dan wording |
| `data_lokal/` | Data Anda, tidak ikut ke GitHub |
