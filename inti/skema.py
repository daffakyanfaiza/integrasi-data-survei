"""Skema kedua database. Dijalankan otomatis saat database pertama kali dibuka."""

SKEMA_SURVEI = """
-- Satu baris = satu survei yang didaftarkan
CREATE TABLE IF NOT EXISTS sumber_survei (
    id_survei INTEGER PRIMARY KEY,
    nama_survei TEXT NOT NULL,
    kabkota TEXT, provinsi TEXT,
    tahun_survei INTEGER, bulan_survei TEXT,
    metode_survei TEXT, jumlah_sampel INTEGER, catatan_survei TEXT,
    file_sumber TEXT, file_sumber_decode TEXT, file_wording_lengkap TEXT,
    status_review TEXT DEFAULT 'BERLANGSUNG'
);
-- Kamus variabel baku (master)
CREATE TABLE IF NOT EXISTS master_variabel (
    id_variabel INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_variabel TEXT NOT NULL UNIQUE,
    label_baku TEXT,
    mengandung_pii INTEGER DEFAULT 0,
    set_posisi INTEGER, set_induk_id INTEGER,
    dibuat_pada TEXT DEFAULT (datetime('now'))
);
-- Penghubung: kolom asli di sebuah survei -> variabel baku
CREATE TABLE IF NOT EXISTS alias_variabel (
    id_alias INTEGER PRIMARY KEY AUTOINCREMENT,
    id_variabel INTEGER NOT NULL REFERENCES master_variabel(id_variabel),
    id_survei INTEGER NOT NULL REFERENCES sumber_survei(id_survei),
    kode_asli TEXT NOT NULL,
    label_asli_ternormalisasi TEXT, label_asli_mentah TEXT,
    dikonfirmasi_oleh TEXT, tanggal_dikonfirmasi TEXT DEFAULT (datetime('now')),
    id_antrian_asal INTEGER, urutan_dalam_survei INTEGER
);
CREATE INDEX IF NOT EXISTS idx_alias_survei ON alias_variabel (id_survei, kode_asli);
CREATE INDEX IF NOT EXISTS idx_alias_variabel ON alias_variabel (id_variabel);
-- Tebakan sistem yang menunggu keputusan manusia
CREATE TABLE IF NOT EXISTS antrian_review (
    id_antrian INTEGER PRIMARY KEY,
    id_survei INTEGER NOT NULL,
    kode_asli TEXT NOT NULL, label_asli TEXT,
    status_deteksi TEXT NOT NULL, skor REAL,
    variabel_existing_cocok TEXT, label_existing TEXT,
    nama_saran_otomatis TEXT, catatan TEXT, kode_induk TEXT,
    urutan_dalam_file INTEGER,
    keputusan TEXT DEFAULT 'BELUM', nama_final_diputuskan TEXT,
    diputuskan_oleh TEXT, tanggal_diputuskan TEXT,
    id_operasi_terakhir INTEGER,
    dibuat_pada TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_antrian_survei ON antrian_review (id_survei, kode_asli);
-- Pengaturan pemrosesan per survei, agar proses ulang memakai pengaturan yang sama
CREATE TABLE IF NOT EXISTS pengaturan_upload_survei (
    id_survei INTEGER PRIMARY KEY, kode_singkat TEXT, kata_diabaikan TEXT, kode_bukan_pii TEXT
);
-- Kolom yang oleh peninjau dinyatakan BUKAN evaluasi entitas
CREATE TABLE IF NOT EXISTS pengecualian_entitas (
    id_survei INTEGER NOT NULL, kode_asli TEXT NOT NULL, dicatat_oleh TEXT,
    PRIMARY KEY (id_survei, kode_asli)
);
-- Jejak operasi besar (upload, proses ulang) dan pemisahan alias
CREATE TABLE IF NOT EXISTS riwayat_operasi (
    id_operasi INTEGER PRIMARY KEY AUTOINCREMENT,
    id_survei INTEGER NOT NULL, jenis_operasi TEXT NOT NULL,
    waktu TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    ringkasan TEXT, jumlah_baris_terdampak INTEGER DEFAULT 0,
    dibuang INTEGER DEFAULT 0, waktu_dibuang TEXT
);
CREATE TABLE IF NOT EXISTS log_pisah_alias (
    id_log INTEGER PRIMARY KEY AUTOINCREMENT,
    id_survei INTEGER NOT NULL, id_alias INTEGER, kode_asli TEXT,
    label_asli_mentah TEXT, label_asli_ternormalisasi TEXT,
    dikonfirmasi_oleh TEXT, tanggal_dikonfirmasi TEXT,
    id_antrian_asal INTEGER, urutan_dalam_survei INTEGER,
    nama_variabel_asal TEXT NOT NULL, id_variabel_asal INTEGER NOT NULL,
    aksi TEXT NOT NULL, nama_variabel_tujuan TEXT, peninjau TEXT,
    waktu TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    dipulihkan INTEGER DEFAULT 0, waktu_dipulihkan TEXT
);
CREATE TABLE IF NOT EXISTS riwayat_cek_kesehatan (
    id_riwayat INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu_cek TEXT DEFAULT (datetime('now')),
    jumlah_pemeriksaan INTEGER, jumlah_aman INTEGER, jumlah_masalah_total INTEGER,
    ringkasan_json TEXT
);
"""

SKEMA_JAWABAN = """
CREATE TABLE IF NOT EXISTS responden (
    id_survei INTEGER NOT NULL, id_responden INTEGER NOT NULL,
    sumber_id TEXT NOT NULL, nomor_kuesioner_asli TEXT,
    PRIMARY KEY (id_survei, id_responden)
);
-- Format panjang: satu baris = satu jawaban
CREATE TABLE IF NOT EXISTS jawaban_responden (
    id_jawaban INTEGER PRIMARY KEY AUTOINCREMENT,
    id_survei INTEGER NOT NULL, id_responden INTEGER NOT NULL,
    nama_variabel TEXT NOT NULL, kode_kolom_asli TEXT NOT NULL,
    nilai_mentah TEXT, nilai_decode TEXT,
    UNIQUE (id_survei, id_responden, nama_variabel)
);
CREATE INDEX IF NOT EXISTS idx_jawaban_variabel ON jawaban_responden (nama_variabel);
CREATE TABLE IF NOT EXISTS skala_variabel (
    id_survei INTEGER NOT NULL, nama_variabel TEXT NOT NULL,
    jumlah_pilihan INTEGER, daftar_pilihan TEXT,
    PRIMARY KEY (id_survei, nama_variabel)
);
CREATE TABLE IF NOT EXISTS status_decode_survei (
    id_survei INTEGER PRIMARY KEY, terakhir_decode TEXT,
    jumlah_variabel_ditarik INTEGER, jumlah_baris_jawaban INTEGER, jumlah_dilewati INTEGER
);
"""
