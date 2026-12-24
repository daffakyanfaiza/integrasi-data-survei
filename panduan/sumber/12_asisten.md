# Asisten bantuan

## Bertanya ke asisten
Ketik pertanyaan di kotak paling bawah, atau tekan salah satu contoh. Asisten mencari jawabannya di buku ini, lalu menampilkan subbab yang paling cocok beserta nomor halamannya. Bila subbab pertama kurang tepat, buka dua subbab di bawahnya.

Pencariannya menggabungkan dua cara: mencocokkan kata dengan isi buku, dan model yang belajar dari contoh pertanyaan sehari-hari. Pada 40 pertanyaan uji, subbab yang benar ada di urutan pertama untuk 29 pertanyaan dan di tiga teratas untuk 36 pertanyaan.

Supaya hasilnya lebih tepat:
- Sebutkan nama halaman, tombol, atau status yang tertulis di layar.
- Tanyakan satu hal dalam satu pertanyaan.
- Pakai kalimat pendek. Bahasa sehari-hari tidak masalah.

Contoh: "tombol proses file ini tidak bisa ditekan" lebih mudah dijawab daripada "kok error terus".

Asisten tidak membaca data survei Anda, jadi tidak bisa menjawab "berapa persen responden yang puas". Untuk itu, unduh datanya di Decode Data.

## Asisten dengan atau tanpa model AI
| Cara menjawab | Hasilnya | Yang diperlukan |
|---|---|---|
| **Tanpa AI** (bawaan) | Potongan halaman buku ini | Tidak ada |
| **Server model** | Jawaban yang dirangkum, disertai sumbernya | Ollama, LM Studio, atau API lain |
| **Berkas GGUF** | Sama, tanpa server terpisah | Berkas model di komputer sendiri |

Rangkuman model AI bisa keliru. Selalu cocokkan dengan sumber yang ditampilkan di bawahnya.

## Menyambungkan asisten ke Ollama atau LM Studio
Jalankan dulu Ollama atau LM Studio di komputer Anda, dan pastikan sudah ada model yang terunduh. Contoh untuk Ollama: `ollama pull qwen2.5:3b-instruct`.

![Pengaturan Server model](gambar/asisten_model.png)

1. **Unduh buku panduan (PDF)**: buku ini.
2. Buka **Model AI (opsional)**, lalu pilih **Server model**.
3. **Alamat server**. Ollama biasanya `http://localhost:11434`, dan LM Studio `http://localhost:1234`.
4. **Kunci API**, hanya bila layanannya meminta. Kunci tidak ditulis ke berkas.
5. **Cek koneksi**. Bila berhasil, daftar modelnya muncul.
6. Pilih atau ketik **Nama model**.

Aplikasi di demo publik berjalan di server lain, sehingga tidak bisa menjangkau Ollama di komputer Anda. Pakai alamat `https`, atau jalankan aplikasinya di komputer sendiri.

## Memakai berkas model GGUF
Hanya tersedia bila aplikasi dijalankan di komputer sendiri.
1. Pasang pustakanya: `pip install -r requirements-llm.txt`, lalu jalankan ulang aplikasi.
2. Pilih **Berkas GGUF**.
3. Unggah berkasnya, atau tulis lokasinya di komputer. Untuk model besar, menulis lokasinya lebih cepat.

Model berukuran 1 sampai 3 GB sudah cukup. Pakai hanya model dari sumber yang Anda percaya.

## Apa yang dikirim ke model AI
Hanya pertanyaan Anda dan kutipan buku ini. Data survei, nama variabel, dan jawaban responden tidak pernah dikirim.

Bila memakai API milik pihak lain, jangan menuliskan data pribadi di kotak pertanyaan, karena teks itu sampai ke server mereka.

## Memperbarui buku panduan
Asisten membaca `panduan/Panduan.pdf` secara langsung. Naskahnya ada di folder `panduan/sumber/`, satu berkas untuk satu bab.
1. Ubah naskahnya.
2. Pasang alatnya, cukup sekali: `pip install reportlab pillow`
3. Susun ulang: `python alat/buat_panduan.py`

Bila menambah atau mengganti judul subbab, tambahkan juga beberapa contoh pertanyaannya di `panduan/contoh_tanya.txt`. Model asisten belajar dari berkas itu.

Asisten memakai versi baru saat halamannya dibuka lagi. PDF dari sumber lain juga bisa dipakai, asalkan punya penanda (bookmark) untuk tiap bab dan subbab.
