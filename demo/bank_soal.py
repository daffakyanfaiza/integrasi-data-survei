"""Empat survei fiktif tentang layanan kota.

Seluruh kota, layanan, responden, dan jawaban di sini karangan. Tiap survei menanyakan hal yang
kurang lebih sama dengan kode dan susunan kalimat berbeda, persis masalah yang ingin diselesaikan
aplikasi ini. Kolom ``konsep`` adalah kunci jawaban: dua kolom dengan konsep sama memang
pertanyaan yang sama. Kunci ini hanya dipakai untuk mengukur akurasi, tidak pernah dibaca mesin.
"""

PUAS = {1: "Sangat tidak puas", 2: "Tidak puas", 3: "Puas", 4: "Sangat puas"}
YA = {1: "Ya", 2: "Tidak"}
BANDING = {1: "Jauh lebih buruk", 2: "Lebih buruk", 3: "Sama saja", 4: "Lebih baik", 5: "Jauh lebih baik"}
SERING = {1: "Tidak pernah", 2: "Jarang", 3: "Kadang-kadang", 4: "Sering"}
SETUJU = {1: "Sangat tidak setuju", 2: "Tidak setuju", 3: "Setuju", 4: "Sangat setuju"}
KELAMIN = {1: "Laki-laki", 2: "Perempuan"}
SEKOLAH = {1: "SD atau di bawahnya", 2: "SMP", 3: "SMA", 4: "Perguruan tinggi"}
KANAL = {1: "Media sosial", 2: "Situs resmi", 3: "Televisi", 4: "Radio", 5: "Kantor kelurahan", 6: "Tetangga atau keluarga"}

PANJANG = (
    "Berikut ini akan saya bacakan beberapa pernyataan mengenai pelayanan pemerintah kota kepada warga dalam dua belas "
    "bulan terakhir. Untuk setiap pernyataan, mohon Ibu/Bapak sampaikan apakah sangat setuju, setuju, tidak setuju, atau "
    "sangat tidak setuju. Pernyataan: "
)

# (kode, konsep, teks, pilihan jawaban)
SURVEI_A = [
    ("NO_KUES", "nomor_kuesioner", "Nomor kuesioner", "nomor"),
    ("NAMA", "pii_nama", "Nama responden", "nama"),
    ("HP", "pii_hp", "Nomor HP responden", "hp"),
    ("Q1", "kelamin", "Jenis kelamin responden", KELAMIN),
    ("Q2", "usia", "Berapa usia Ibu/Bapak saat ini?", "usia"),
    ("Q3", "pendidikan", "Apa pendidikan terakhir yang Ibu/Bapak tamatkan?", SEKOLAH),
    ("Q4", "puas_umum", "Secara umum, seberapa puas Ibu/Bapak dengan pelayanan pemerintah kota?", PUAS),
    ("Q5", "banding_lalu", "Bagaimana pelayanan publik di kota ini sekarang dibandingkan tahun lalu?", BANDING),
    ("Q6", "banding_depan", "Bagaimana perkiraan Ibu/Bapak tentang pelayanan publik di kota ini tahun depan dibandingkan sekarang?", BANDING),
    ("Q7", "angkutan_biaya", "Seberapa puas Ibu/Bapak dengan biaya angkutan umum?", PUAS),
    ("Q8", "angkutan_waktu", "Seberapa puas Ibu/Bapak dengan ketepatan waktu angkutan umum?", PUAS),
    ("Q9", "angkutan_aman", "Seberapa puas Ibu/Bapak dengan keamanan di angkutan umum?", PUAS),
    ("Q10", "puskesmas_petugas", "Seberapa puas Ibu/Bapak dengan keramahan petugas puskesmas?", PUAS),
    ("Q11", "puskesmas_waktu", "Seberapa puas Ibu/Bapak dengan waktu tunggu di puskesmas?", PUAS),
    ("Q12", "sampah", "Seberapa puas Ibu/Bapak dengan pengangkutan sampah di lingkungan tempat tinggal?", PUAS),
    ("Q13", "air_mutu", "Seberapa puas Ibu/Bapak dengan mutu air bersih di rumah?", PUAS),
    ("Q14", "air_biaya", "Seberapa puas Ibu/Bapak dengan biaya air bersih setiap bulan?", PUAS),
    ("Q15", "ktp_waktu", "Seberapa puas Ibu/Bapak dengan kecepatan pengurusan KTP?", PUAS),
    ("Q16", "taman_sering", "Seberapa sering Ibu/Bapak berkunjung ke taman kota?", SERING),
    ("Q17", "lapor", "Dalam setahun terakhir, apakah Ibu/Bapak pernah menyampaikan keluhan kepada pemerintah kota?", YA),
    ("Q18", "lapor_ditanggapi", "Jika ya, apakah keluhan tersebut ditanggapi?", YA),
    ("Q19_1", "kanal_1", "Dari mana saja Ibu/Bapak mendapat informasi tentang layanan kota? Jawaban 1", KANAL),
    ("Q19_2", "kanal_2", "Dari mana saja Ibu/Bapak mendapat informasi tentang layanan kota? Jawaban 2", KANAL),
    ("Q19_3", "kanal_3", "Dari mana saja Ibu/Bapak mendapat informasi tentang layanan kota? Jawaban 3", KANAL),
    ("Q20", "masalah_utama", "Menurut Ibu/Bapak, apa masalah paling mendesak di kota ini?",
     {1: "Kemacetan", 2: "Sampah", 3: "Banjir", 4: "Lapangan kerja", 9: "Lainnya"}),
    ("Q20LN", "masalah_utama_ln", "Masalah lainnya, sebutkan", "teks"),
    ("Q21", "e_pakai_klinik", "Apakah Ibu/Bapak pernah menggunakan layanan Klinik Sehati?", YA),
    ("Q22", "e_puas_klinik", "Seberapa puas Ibu/Bapak dengan layanan Klinik Sehati?", PUAS),
    ("Q23", "e_pakai_app", "Apakah Ibu/Bapak pernah menggunakan layanan Aplikasi SiapWarga?", YA),
    ("Q24", "e_puas_app", "Seberapa puas Ibu/Bapak dengan layanan Aplikasi SiapWarga?", PUAS),
    ("Q25", "saran", "Apa saran Ibu/Bapak untuk pemerintah kota?", "saran"),
    ("BOBOT", "bobot", "Bobot sampel", "bobot"),
]

SURVEI_B = [
    ("ID_RESP", "nomor_kuesioner", "Nomor kuesioner", "nomor"),
    ("NAMA_RESP", "pii_nama", "Nama lengkap responden", "nama"),
    ("A_1", "kelamin", "A_1. Jenis kelamin", KELAMIN),
    ("A_2", "usia", "A_2. Berapa umur Anda sekarang?", "usia"),
    ("A_3", "pendidikan", "A_3. Pendidikan terakhir yang ditamatkan", SEKOLAH),
    ("B_1", "puas_umum", "B_1. Secara umum, seberapa puas Anda terhadap pelayanan pemerintah kota?", PUAS),
    ("B_2", "banding_lalu", "B_2. Dibandingkan tahun lalu, bagaimana pelayanan publik di kota ini sekarang?", BANDING),
    ("B_3", "banding_depan", "B_3. Menurut Anda, bagaimana pelayanan publik di kota ini tahun depan dibandingkan sekarang?", BANDING),
    ("C_1", "angkutan_waktu", "C_1. Seberapa puas Anda dengan ketepatan waktu transportasi umum?", PUAS),
    ("C_2", "angkutan_biaya", "C_2. Seberapa puas Anda dengan tarif transportasi umum?", PUAS),
    ("C_3", "angkutan_nyaman", "C_3. Seberapa puas Anda dengan kenyamanan transportasi umum?", PUAS),
    ("C_4", "puskesmas_petugas", "C_4. Seberapa puas Anda dengan keramahan petugas di puskesmas?", PUAS),
    ("C_5", "puskesmas_waktu", "C_5. Seberapa puas Anda dengan lama menunggu di puskesmas?", PUAS),
    ("C_6", "sampah", "C_6. Seberapa puas Anda dengan pengangkutan sampah di lingkungan Anda?", PUAS),
    ("C_7", "air_biaya", "C_7. Seberapa puas Anda dengan biaya air bersih per bulan?", PUAS),
    ("C_8", "ktp_waktu", "C_8. Seberapa puas Anda dengan kecepatan pengurusan KTP?", PUAS),
    ("D_1", "lapor", "D_1. Apakah Anda pernah menyampaikan keluhan kepada pemerintah kota dalam setahun terakhir?", YA),
    ("D_2", "lapor_ditanggapi", "D_2. Jika ya, apakah keluhan itu ditanggapi?", YA),
    ("D_3_1", "kanal_1", "D_3. Dari mana saja Anda mendapat informasi tentang layanan kota? Jawaban 1", KANAL),
    ("D_3_2", "kanal_2", "D_3. Dari mana saja Anda mendapat informasi tentang layanan kota? Jawaban 2", KANAL),
    ("E_1", "setuju_transparan", "E_1. " + PANJANG + "Pemerintah kota terbuka soal penggunaan anggaran.", SETUJU),
    ("E_2", "setuju_mendengar", "E_2. " + PANJANG + "Pemerintah kota mendengarkan keluhan warga.", SETUJU),
    ("F_1", "e_puas_klinik", "F_1. Seberapa puas Anda terhadap layanan Klinik Sehati?", PUAS),
    ("F_2", "e_puas_app", "F_2. Seberapa puas Anda terhadap layanan Aplikasi SiapWarga?", PUAS),
    ("F_3", "e_puas_bus", "F_3. Seberapa puas Anda terhadap layanan Bus Lintas Arunika?", PUAS),
    ("G_1", "saran", "Apa saran Anda bagi pemerintah kota?", "saran"),
    ("BOBOT", "bobot", "Bobot sampel", "bobot"),
]

SURVEI_C = [
    ("NOMOR", "nomor_kuesioner", "Nomor kuesioner", "nomor"),
    ("KONTAK", "pii_hp", "Nomor telepon responden", "hp"),
    ("P01", "kelamin", "Jenis kelamin", KELAMIN),
    ("P02", "usia", "Usia responden", "usia"),
    ("P03", "pendidikan", "Apa pendidikan terakhir Saudara?", SEKOLAH),
    ("P04", "puas_umum", "Seberapa puas Saudara dengan pelayanan pemerintah kabupaten secara umum?", PUAS),
    ("P05", "banding_lalu", "Bagaimana pelayanan publik di kabupaten ini dibandingkan tahun lalu?", BANDING),
    ("P06", "angkutan_biaya", "Seberapa puas Saudara dengan ongkos angkutan umum?", PUAS),
    ("P07", "angkutan_aman", "Seberapa puas Saudara dengan keamanan angkutan umum?", PUAS),
    ("P08", "rs_petugas", "Seberapa puas Saudara dengan keramahan petugas rumah sakit?", PUAS),
    ("P09", "sampah", "Bagaimana penilaian Saudara tentang pengangkutan sampah di lingkungan tempat tinggal?", PUAS),
    ("P10", "air_mutu", "Seberapa puas Saudara dengan kualitas air bersih di rumah?", PUAS),
    ("P11", "kk_waktu", "Seberapa puas Saudara dengan kecepatan pengurusan kartu keluarga?", PUAS),
    ("P12", "taman_sering", "Seberapa sering Saudara mengunjungi taman kabupaten?", SERING),
    ("P13", "masalah_utama", "Apa masalah paling mendesak di kabupaten ini menurut Saudara?",
     {1: "Jalan rusak", 2: "Sampah", 3: "Banjir", 4: "Lapangan kerja", 9: "Lainnya"}),
    ("P13LN", "masalah_utama_ln", "Masalah lainnya, sebutkan", "teks"),
    ("P14", "e_pakai_app", "Apakah Saudara pernah memakai Aplikasi SiapWarga?", YA),
    ("P15", "e_puas_app", "Seberapa puas Saudara dengan Aplikasi SiapWarga?", PUAS),
    ("P19", "saran", "Saran Saudara untuk perbaikan pelayanan kabupaten", "saran"),
]

SURVEI_D = [
    ("KUES", "nomor_kuesioner", "Nomor kuesioner", "nomor"),
    ("SEX", "kelamin", "Jenis kelamin responden", KELAMIN),
    ("UMUR", "usia", "Berapa usia Anda saat ini?", "usia"),
    ("V1", "puas_umum", "Secara keseluruhan, seberapa puas Anda dengan pelayanan pemerintah kota?", PUAS),
    ("V2", "banding_depan", "Bagaimana perkiraan Anda tentang pelayanan publik kota ini tahun depan dibandingkan sekarang?", BANDING),
    ("V3", "angkutan_nyaman", "Seberapa puas Anda dengan kenyamanan angkutan umum?", PUAS),
    ("V4", "angkutan_waktu", "Seberapa puas Anda dengan angkutan umum yang datang tepat waktu?", PUAS),
    ("V5", "puskesmas_waktu", "Seberapa puas Anda dengan waktu tunggu puskesmas?", PUAS),
    ("V6", "rs_waktu", "Seberapa puas Anda dengan waktu tunggu rumah sakit?", PUAS),
    ("V7", "sampah", "Seberapa puas Anda dengan pengangkutan sampah di sekitar rumah?", PUAS),
    ("V8", "sekolah_biaya", "Seberapa puas Anda dengan biaya sekolah negeri?", PUAS),
    ("V9", "lapor", "Pernahkah Anda menyampaikan keluhan kepada pemerintah kota setahun terakhir?", YA),
    ("V10", "setuju_transparan", "Pemerintah kota terbuka soal penggunaan anggaran", SETUJU),
    ("V11", "e_puas_klinik", "Seberapa puas Anda dengan Klinik Sehati?", PUAS),
    ("V12", "e_rekom_app", "Apakah Anda akan merekomendasikan Aplikasi SiapWarga kepada orang lain?", YA),
    ("BOBOT", "bobot", "Bobot sampel", "bobot"),
]

SURVEI = [
    {"kunci": "A", "nama": "Survei Layanan Kota Nirmala", "singkat": "NIRMALA23", "tahun": 2023, "bulan": "Mei",
     "wilayah": "Kota Nirmala", "provinsi": "Provinsi Cakrawala", "abaikan": ["Kota Nirmala", "Nirmala"],
     "file": "survei_A_nirmala_2023.sav", "n": 300, "soal": SURVEI_A},
    {"kunci": "B", "nama": "Kepuasan Warga Arunika", "singkat": "ARUNIKA24", "tahun": 2024, "bulan": "Februari",
     "wilayah": "Kota Arunika", "provinsi": "Provinsi Cakrawala", "abaikan": ["Kota Arunika", "Arunika"],
     "file": "survei_B_arunika_2024.sav", "n": 250, "soal": SURVEI_B},
    {"kunci": "C", "nama": "Indeks Pelayanan Sagara", "singkat": "SAGARA24", "tahun": 2024, "bulan": "Agustus",
     "wilayah": "Kabupaten Sagara", "provinsi": "Provinsi Samudra", "abaikan": ["Kabupaten Sagara", "Sagara"],
     "file": "survei_C_sagara_2024.xlsx", "n": 200, "soal": SURVEI_C},
    {"kunci": "D", "nama": "Survei Layanan Nirmala Lanjutan", "singkat": "NIRMALA25", "tahun": 2025, "bulan": "Maret",
     "wilayah": "Kota Nirmala", "provinsi": "Provinsi Cakrawala", "abaikan": ["Kota Nirmala", "Nirmala"],
     "file": "survei_D_nirmala_2025.sav", "n": 220, "soal": SURVEI_D},
]
