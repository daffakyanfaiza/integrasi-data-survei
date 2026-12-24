"""Semua operasi yang mengubah kamus variabel dan antrian review: proses, putuskan, batalkan, gabung, pisah."""
import os
import re
import sys


FOLDER_APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if FOLDER_APP not in sys.path:
    sys.path.insert(0, FOLDER_APP)

from inti import algoritma_pencocokan_variabel as cw
from inti import aturan_pencocokan
from inti import cocokkan_survei_ke_master as pencocokan
from inti import db_koneksi
from app_lib.db_helpers import jalankan_query, jalankan_perintah, cari_anak_lainnya, cocok_pencarian
from app_lib.ui_theme import DibatalkanJob
from app_lib.wording import muat_wording


def ambil_kode_bukan_entitas(id_survei):
    """Kode kolom survei ini yang sudah dinyatakan BUKAN evaluasi entitas oleh peninjau."""
    return [r[0] for r in jalankan_query("SELECT kode_asli FROM pengecualian_entitas WHERE id_survei=?", (id_survei,))]


def hapus_pengecualian_entitas(id_survei, kode):
    """Dipakai saat peninjau justru memindahkan kolom itu ke Evaluasi Entitas, agar re-scan tidak membalikkannya."""
    jalankan_perintah("DELETE FROM pengecualian_entitas WHERE id_survei=? AND kode_asli=?", (id_survei, kode))


def _mulai_operasi(id_survei, jenis_operasi):
    return jalankan_perintah(
        "INSERT INTO riwayat_operasi (id_survei, jenis_operasi) VALUES (?, ?)",
        (id_survei, jenis_operasi),
    )


def _selesaikan_operasi(id_operasi, ringkasan, jumlah_baris_terdampak):
    jalankan_perintah(
        "UPDATE riwayat_operasi SET ringkasan=?, jumlah_baris_terdampak=? WHERE id_operasi=?",
        (ringkasan, jumlah_baris_terdampak, id_operasi),
    )


def ambil_riwayat_operasi(id_survei):
    baris = jalankan_query(
        """SELECT id_operasi, jenis_operasi, waktu, ringkasan, jumlah_baris_terdampak, dibuang, waktu_dibuang
           FROM riwayat_operasi WHERE id_survei=? ORDER BY id_operasi DESC""",
        (id_survei,),
    )
    hasil = []
    for id_op, jenis, waktu, ringkasan, jumlah, dibuang, waktu_dibuang in baris:
        jumlah_bisa_dibuang = jalankan_query(
            "SELECT COUNT(*) FROM antrian_review WHERE id_operasi_terakhir=? AND keputusan='BELUM'",
            (id_op,),
        )[0][0]
        hasil.append({
            "id_operasi": id_op, "jenis_operasi": jenis, "waktu": waktu, "ringkasan": ringkasan,
            "jumlah_baris_terdampak": jumlah, "dibuang": bool(dibuang), "waktu_dibuang": waktu_dibuang,
            "jumlah_bisa_dibuang": jumlah_bisa_dibuang,
        })
    return hasil


def buang_perubahan_operasi(id_operasi):
    jumlah = jalankan_query(
        "SELECT COUNT(*) FROM antrian_review WHERE id_operasi_terakhir=? AND keputusan='BELUM'",
        (id_operasi,),
    )[0][0]
    jalankan_perintah(
        "DELETE FROM antrian_review WHERE id_operasi_terakhir=? AND keputusan='BELUM'",
        (id_operasi,),
    )
    jalankan_perintah(
        "UPDATE riwayat_operasi SET dibuang=1, waktu_dibuang=datetime('now','localtime') WHERE id_operasi=?",
        (id_operasi,),
    )
    return jumlah


def _pecah_koma(teks):
    return [x.strip() for x in (teks or "").split(",") if x.strip()]


def kata_diabaikan_survei(id_survei):
    return muat_pengaturan_survei(id_survei)["kata_diabaikan"]


def bersihkan_label_survei(id_survei, kode, label, kata_diabaikan=None):
    if kata_diabaikan is None:
        kata_diabaikan = kata_diabaikan_survei(id_survei)
    return cw.bersihkan_label(kode, label or "", kata_diabaikan)


def simpan_pengaturan_survei(id_survei, kode_singkat, kata_diabaikan, kode_bukan_pii):
    jalankan_perintah(
        "INSERT OR REPLACE INTO pengaturan_upload_survei VALUES (?, ?, ?, ?)",
        (id_survei, kode_singkat, ", ".join(kata_diabaikan or []), ", ".join(kode_bukan_pii or [])),
    )


def muat_pengaturan_survei(id_survei):
    r = jalankan_query(
        "SELECT kode_singkat, kata_diabaikan, kode_bukan_pii FROM pengaturan_upload_survei WHERE id_survei=?",
        (id_survei,),
    )
    if r:
        singkat, kata, pii = r[0]
        return {"tersimpan": True, "kode_singkat": singkat, "kata_diabaikan": _pecah_koma(kata), "kode_bukan_pii": _pecah_koma(pii)}
    return {"tersimpan": False, "kode_singkat": f"SURVEI{id_survei}", "kata_diabaikan": [], "kode_bukan_pii": []}


def _jalankan_pipeline(id_survei, path_file, kata_diabaikan, kode_bukan_pii, path_file_wording=None,
                       callback_progress=None, event_batal=None):
    """Jalankan mesin pencocokan dan ubah hasilnya menjadi baris antrian."""
    cfg = pencocokan.Konfigurasi(
        path_file=path_file, kata_diabaikan=kata_diabaikan or [], kode_bukan_pii=kode_bukan_pii or [],
        kode_bukan_entitas=ambil_kode_bukan_entitas(id_survei), wording=muat_wording(path_file_wording),
        callback_progress=callback_progress, event_batal=event_batal,
    )
    try:
        hasil = pencocokan.jalankan_pipeline(cfg)
    except pencocokan.ProsesDibatalkan:
        raise DibatalkanJob()
    if event_batal is not None and event_batal.is_set():
        raise DibatalkanJob()
    return [{
        "kode": h["kode"], "label": h["label"], "status": h["status"], "skor": h["skor"], "urutan": h["urutan"],
        "variabel_existing": h.get("variabel_existing") or None, "label_existing": h.get("label_existing") or None,
        "nama_saran": (h["variabel_existing"] if h["status"] == "MATCH_KE_EXISTING"
                       else h.get("nama_final") or h.get("nama_jika_beda") or ""),
        "catatan": h.get("catatan") or None,
    } for h in hasil]


def _simpan_hasil_lindungi_final(id_survei, hasil_baris, id_operasi=None):
    kode_sudah_final = {
        r[0] for r in jalankan_query(
            "SELECT kode_asli FROM antrian_review WHERE id_survei=? AND keputusan != 'BELUM'", (id_survei,)
        )
    }
    jalankan_perintah("DELETE FROM antrian_review WHERE id_survei=? AND keputusan='BELUM'", (id_survei,))
    jumlah, dilewati, ringkasan = 0, 0, {}
    for baris in hasil_baris:
        if baris["kode"] in kode_sudah_final:
            dilewati += 1
            continue
        _simpan_1_baris(id_survei, baris, urutan=baris["urutan"], id_operasi=id_operasi)
        ringkasan[baris["status"]] = ringkasan.get(baris["status"], 0) + 1
        jumlah += 1
    return jumlah, ringkasan, dilewati


def proses_file_baru(path_file, nama_survei, id_survei, kata_diabaikan, kode_bukan_pii=None, path_file_wording=None,
                     callback_progress=None, event_batal=None):
    """Proses berkas survei lalu simpan tebakannya ke antrian. Baris yang sudah final tidak ditimpa."""
    jalankan_perintah("UPDATE sumber_survei SET file_sumber = ? WHERE id_survei = ?", (path_file, id_survei))
    if path_file_wording:
        jalankan_perintah("UPDATE sumber_survei SET file_wording_lengkap = ? WHERE id_survei = ?", (path_file_wording, id_survei))
    simpan_pengaturan_survei(id_survei, nama_survei, kata_diabaikan, kode_bukan_pii)
    hasil_baris = _jalankan_pipeline(id_survei, path_file, kata_diabaikan, kode_bukan_pii, path_file_wording,
                                     callback_progress, event_batal)
    id_operasi = _mulai_operasi(id_survei, "UPLOAD_BARU")
    jumlah, ringkasan, _dilewati = _simpan_hasil_lindungi_final(id_survei, hasil_baris, id_operasi=id_operasi)
    sinkron_skor_anak(id_survei)
    _selesaikan_operasi(id_operasi, f"{jumlah} baris masuk antrian dari berkas baru", jumlah)
    return jumlah, ringkasan


def _simpan_1_baris(id_survei, baris, urutan, id_operasi=None):
    nama_saran = baris["nama_saran"]
    kode_induk = cw.ekstrak_kode_induk(baris["kode"])
    jalankan_perintah(
        """INSERT INTO antrian_review
           (id_survei, kode_asli, label_asli, status_deteksi, skor,
            variabel_existing_cocok, label_existing, nama_saran_otomatis,
            catatan, kode_induk, urutan_dalam_file, id_operasi_terakhir)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (id_survei, baris["kode"], baris["label"], baris["status"], baris["skor"],
         baris["variabel_existing"], baris["label_existing"], nama_saran,
         baris["catatan"], kode_induk, urutan, id_operasi),
    )


def rescan_antrian_belum(id_survei, kata_diabaikan=None, kode_bukan_pii=None, callback_progress=None, event_batal=None):
    """Proses ulang baris yang belum diputuskan -> (diperbarui, dilewati, pesan_error)."""
    baris_file = jalankan_query("SELECT file_sumber, file_wording_lengkap FROM sumber_survei WHERE id_survei=?", (id_survei,))
    if not baris_file or not baris_file[0][0] or not os.path.exists(baris_file[0][0]):
        return 0, 0, "Berkas sumber survei ini tidak ditemukan. Unggah ulang lewat halaman Upload & Proses."
    path_file, path_file_wording = baris_file[0]
    p = muat_pengaturan_survei(id_survei)
    kata = p["kata_diabaikan"] if kata_diabaikan is None else kata_diabaikan
    pii = p["kode_bukan_pii"] if kode_bukan_pii is None else kode_bukan_pii
    simpan_pengaturan_survei(id_survei, p["kode_singkat"], kata, pii)
    hasil_baris = _jalankan_pipeline(id_survei, path_file, kata, pii, path_file_wording, callback_progress, event_batal)
    id_operasi = _mulai_operasi(id_survei, "RESCAN")
    diupdate, _ringkasan, dilewati = _simpan_hasil_lindungi_final(id_survei, hasil_baris, id_operasi=id_operasi)
    sinkron_skor_anak(id_survei)
    _selesaikan_operasi(id_operasi, f"{diupdate} baris diperbarui, {dilewati} baris final dilewati", diupdate)
    return diupdate, dilewati, None


def kembalikan_entitas_ke_review(id_survei, daftar_kode, peninjau=None, callback_progress=None, event_batal=None):
    """Mengembalikan kolom yang KELIRU disisihkan sebagai EVALUASI_ENTITAS ke antrian review biasa.

    Berbeda dari sekadar mengganti status: kolom dinyatakan "bukan entitas" (tersimpan di tabel
    pengecualian_entitas), lalu antrian survei diproses ulang lewat pipeline yang SAMA dengan Upload/Re-scan.
    Dengan begitu kolom mengikuti aturan review biasa: kolom SET menjadi REVIEW_SET, kolom "Lainnya"
    mengikuti induknya, kolom mandiri mendapat Top-5 kandidat, dan seterusnya.

    Kolom anak (kode_induk = kolom yang dikembalikan) ikut diproses ulang. Baris yang sudah final
    (SELESAI/DIHAPUS) tidak disentuh; baris LEWATI milik kolom ini dibuka kembali menjadi BELUM.

    Hasil: (jumlah_baris_dikembalikan, jumlah_baris_diproses_ulang, pesan_error_atau_None, ringkasan_status).
    """
    daftar_kode = sorted({k for k in (daftar_kode or []) if k})
    if not daftar_kode:
        return 0, 0, "Tidak ada kolom yang dipilih.", {}

    ph = ",".join("?" * len(daftar_kode))
    baris_entitas = jalankan_query(
        f"SELECT kode_asli FROM antrian_review WHERE id_survei=? AND status_deteksi='EVALUASI_ENTITAS' "
        f"AND keputusan IN ('BELUM','LEWATI') AND (kode_asli IN ({ph}) OR kode_induk IN ({ph}))",
        (id_survei, *daftar_kode, *daftar_kode),
    )
    kode_terdampak = sorted({r[0] for r in baris_entitas})
    if not kode_terdampak:
        return 0, 0, "Kolom yang dipilih sudah tidak berstatus EVALUASI_ENTITAS yang belum diputuskan (mungkin sudah disetujui atau sudah dikembalikan).", {}

    baris_file = jalankan_query("SELECT file_sumber FROM sumber_survei WHERE id_survei=?", (id_survei,))
    path_file = baris_file[0][0] if baris_file else None
    if not path_file or not os.path.exists(path_file):
        return 0, 0, (
            "File sumber survei ini tidak ditemukan, sehingga kolom TIDAK bisa diklasifikasi ulang secara otomatis "
            "(SET dan induk tidak bisa dikenali tanpa file). Upload ulang berkas lewat halaman Upload & Proses, "
            "lalu coba lagi. Tidak ada data yang diubah."
        ), {}

    sudah_ada = set(ambil_kode_bukan_entitas(id_survei))
    baru_dicatat = [k for k in daftar_kode if k not in sudah_ada]
    jumlah_lewati_dibuka = 0
    try:
        for k in baru_dicatat:
            jalankan_perintah(
                "INSERT OR IGNORE INTO pengecualian_entitas (id_survei, kode_asli, dicatat_oleh) VALUES (?, ?, ?)",
                (id_survei, k, peninjau or ""),
            )
        ph2 = ",".join("?" * len(kode_terdampak))
        jumlah_lewati_dibuka = len(jalankan_query(
            f"SELECT 1 FROM antrian_review WHERE id_survei=? AND keputusan='LEWATI' AND status_deteksi='EVALUASI_ENTITAS' AND kode_asli IN ({ph2})",
            (id_survei, *kode_terdampak),
        ))
        jalankan_perintah(
            f"UPDATE antrian_review SET keputusan='BELUM' WHERE id_survei=? AND keputusan='LEWATI' "
            f"AND status_deteksi='EVALUASI_ENTITAS' AND kode_asli IN ({ph2})",
            (id_survei, *kode_terdampak),
        )
        jumlah_diproses, jumlah_final_dilewati, error = rescan_antrian_belum(
            id_survei, callback_progress=callback_progress, event_batal=event_batal
        )
        if error:
            raise RuntimeError(error)
    except BaseException:
        for k in baru_dicatat:
            hapus_pengecualian_entitas(id_survei, k)
        if jumlah_lewati_dibuka:
            jalankan_perintah(
                f"UPDATE antrian_review SET keputusan='LEWATI' WHERE id_survei=? AND status_deteksi='EVALUASI_ENTITAS' "
                f"AND keputusan='BELUM' AND kode_asli IN ({','.join('?' * len(kode_terdampak))})",
                (id_survei, *kode_terdampak),
            )
        raise

    ph3 = ",".join("?" * len(kode_terdampak))
    hasil = jalankan_query(
        f"SELECT status_deteksi, COUNT(*) FROM antrian_review WHERE id_survei=? AND kode_asli IN ({ph3}) GROUP BY status_deteksi",
        (id_survei, *kode_terdampak),
    )
    ringkasan = {r[0]: r[1] for r in hasil}
    masih_entitas = ringkasan.get("EVALUASI_ENTITAS", 0)
    return len(kode_terdampak) - masih_entitas, jumlah_diproses, None, ringkasan


def kembalikan_entitas_ke_review_banyak(peta_survei_kode, peninjau=None, callback_progress=None, event_batal=None):
    """peta_survei_kode: {id_survei: [kode, ...]}. Memproses survei satu per satu (tiap survei = 1 pipeline)."""
    total_kembali, pesan, ringkasan_total = 0, [], {}
    daftar = sorted(peta_survei_kode.items())
    for i, (id_survei, kodes) in enumerate(daftar):
        if event_batal is not None and event_batal.is_set():
            raise DibatalkanJob()
        if callback_progress:
            callback_progress(i, len(daftar), f"Survei {i + 1} dari {len(daftar)}")
        n, _p, err, ringkasan = kembalikan_entitas_ke_review(id_survei, kodes, peninjau=peninjau, event_batal=event_batal)
        total_kembali += n
        if err:
            pesan.append(f"Survei id={id_survei}: {err}")
        for s, c in ringkasan.items():
            ringkasan_total[s] = ringkasan_total.get(s, 0) + c
    return total_kembali, pesan, ringkasan_total


AMBANG_PANJANG_LABEL_RISIKO = 245


def perbarui_label_dari_wording(id_survei, eksekusi=False, id_alias_terpilih=None, callback_progress=None, event_batal=None):
    baris_file = jalankan_query("SELECT file_wording_lengkap, nama_survei FROM sumber_survei WHERE id_survei=?", (id_survei,))
    if not baris_file or not baris_file[0][0]:
        return {"error": "Survei ini belum punya file wording lengkap tersimpan, upload dulu lewat Kelola Survei."}
    path_wording, nama_survei = baris_file[0]
    if not os.path.exists(path_wording):
        return {"error": f"File wording '{path_wording}' tidak ditemukan lagi di lokasi itu."}

    peta_wording = muat_wording(path_wording)
    if not peta_wording:
        return {"error": "Berkas wording kosong atau tidak terbaca."}

    baris_alias = jalankan_query(
        """SELECT av.id_alias, av.kode_asli, av.label_asli_mentah, av.label_asli_ternormalisasi, mv.nama_variabel
           FROM alias_variabel av
           JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           WHERE av.id_survei=?""",
        (id_survei,),
    )

    rencana = []
    for id_alias, kode, label_lama, label_ternormalisasi_lama, nama_variabel in baris_alias:
        wording = peta_wording.get(kode)
        if wording and wording != (label_lama or ""):
            rencana.append((id_alias, kode, nama_variabel, label_lama, label_ternormalisasi_lama, wording))

    diterapkan = []
    dibatalkan_di_tengah = False
    if eksekusi:
        target = rencana
        if id_alias_terpilih is not None:
            set_terpilih = set(id_alias_terpilih)
            target = [r for r in rencana if r[0] in set_terpilih]
        for i, (id_alias, kode, _nama_variabel, label_lama, label_ternormalisasi_lama, wording) in enumerate(target):
            if event_batal is not None and event_batal.is_set():
                dibatalkan_di_tengah = True
                break
            if callback_progress is not None:
                callback_progress(i + 1, len(target), kode)
            label_bersih = cw.bersihkan_label(kode, wording)
            jalankan_perintah(
                "UPDATE alias_variabel SET label_asli_mentah=?, label_asli_ternormalisasi=? WHERE id_alias=?",
                (wording, label_bersih, id_alias),
            )
            diterapkan.append((id_alias, label_lama, label_ternormalisasi_lama))

    return {
        "nama_survei": nama_survei,
        "jumlah_ditambal": len(rencana),
        "rencana": [(ia, kode, nama_variabel, label_lama, wording) for ia, kode, nama_variabel, label_lama, _ltl, wording in rencana],
        "diterapkan": diterapkan,
        "dibatalkan_di_tengah": dibatalkan_di_tengah,
    }


def batalkan_tambalan_label(diterapkan):
    for id_alias, label_mentah_lama, label_ternormalisasi_lama in diterapkan:
        jalankan_perintah(
            "UPDATE alias_variabel SET label_asli_mentah=?, label_asli_ternormalisasi=? WHERE id_alias=?",
            (label_mentah_lama, label_ternormalisasi_lama, id_alias),
        )
    return len(diterapkan)


def cek_sebelum_gabung_variabel(nama_a, nama_b):
    id_a = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_a,))
    id_b = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_b,))
    if not id_a or not id_b:
        return {"error": f"Variabel '{nama_a if not id_a else nama_b}' tidak ditemukan."}
    id_a, id_b = id_a[0][0], id_b[0][0]
    if id_a == id_b:
        return {"error": "Itu variabel yang sama, tidak perlu digabung."}

    alias_a = jalankan_query("SELECT id_survei, kode_asli FROM alias_variabel WHERE id_variabel=?", (id_a,))
    alias_b = jalankan_query("SELECT id_survei, kode_asli FROM alias_variabel WHERE id_variabel=?", (id_b,))
    survei_a = {r[0] for r in alias_a}
    survei_b = {r[0] for r in alias_b}
    survei_bentrok = survei_a & survei_b

    peringatan = []
    if survei_bentrok:
        peringatan.append(
            f"KEDUANYA punya kolom dari survei yang SAMA (id: {sorted(survei_bentrok)}), "
            f"digabung akan membuat kondisi 'duplikat dalam 1 survei' (seperti yang biasa ditemukan di Pemeriksaan data). "
            f"Hanya lanjutkan bila ini MEMANG disengaja (misal field Lainnya yang kebetulan terpisah)."
        )

    anak_a = cari_anak_lainnya(nama_a)
    anak_b = cari_anak_lainnya(nama_b)
    if anak_a:
        peringatan.append(f"'{nama_a}' punya {len(anak_a)} anak (Lainnya/SET), anak-anak ini TIDAK ikut digabung otomatis, tetap menempel ke '{nama_a}' lama.")
    if anak_b:
        peringatan.append(f"'{nama_b}' punya {len(anak_b)} anak (Lainnya/SET), anak-anak ini TIDAK ikut digabung otomatis, tetap menempel ke '{nama_b}' lama.")

    return {
        "id_a": id_a, "id_b": id_b,
        "jumlah_alias_a": len(alias_a), "jumlah_alias_b": len(alias_b),
        "alias_a": alias_a, "alias_b": alias_b,
        "peringatan": peringatan,
    }


def gabungkan_variabel(nama_a, nama_b, nama_final=None):
    cek = cek_sebelum_gabung_variabel(nama_a, nama_b)
    if "error" in cek:
        return {"berhasil": False, "pesan": cek["error"], "jumlah_pindah": 0}

    id_a, id_b = cek["id_a"], cek["id_b"]
    nama_dipakai = (nama_final or nama_a).strip()

    if nama_dipakai != nama_a:
        bentrok = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=? AND id_variabel NOT IN (?,?)", (nama_dipakai, id_a, id_b))
        if bentrok:
            return {"berhasil": False, "pesan": f"Nama '{nama_dipakai}' sudah dipakai variabel lain.", "jumlah_pindah": 0}
        jalankan_perintah("UPDATE master_variabel SET nama_variabel=? WHERE id_variabel=?", (nama_dipakai, id_a))

    jumlah_pindah = jalankan_perintah("UPDATE alias_variabel SET id_variabel=? WHERE id_variabel=?", (id_a, id_b))

    jumlah_pindah = cek["jumlah_alias_b"]
    jalankan_perintah("DELETE FROM master_variabel WHERE id_variabel=?", (id_b,))

    return {
        "berhasil": True,
        "pesan": f"'{nama_b}' digabung ke '{nama_dipakai}', {jumlah_pindah} kolom ikut pindah.",
        "jumlah_pindah": jumlah_pindah,
    }


def pisahkan_variabel_duplikat(id_survei, kode_dipisah, nama_baru):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()

    cur.execute("SELECT id_variabel FROM alias_variabel WHERE id_survei=? AND kode_asli=?", (id_survei, kode_dipisah))
    row = cur.fetchone()
    if not row:
        conn.close()
        return {"berhasil": False, "pesan": f"Kode '{kode_dipisah}' tidak ditemukan di survei ini.", "jumlah_dipindah": 0, "rencana": []}

    m = re.match(r"^(.+?)_?(\d+)$", kode_dipisah)
    basis = m.group(1) if m else kode_dipisah

    cur.execute(
        "SELECT av.id_alias, av.kode_asli, av.id_variabel, mv.nama_variabel FROM alias_variabel av "
        "JOIN master_variabel mv ON mv.id_variabel = av.id_variabel WHERE av.id_survei=?",
        (id_survei,),
    )
    kandidat = [
        (id_alias, kode, id_v, nama_v)
        for id_alias, kode, id_v, nama_v in cur.fetchall()
        if kode == basis or kode.startswith(basis + "_") or kode.startswith(basis)
    ]

    if not kandidat:
        conn.close()
        return {"berhasil": False, "pesan": f"Tidak ada kode yang cocok untuk basis '{basis}'.", "jumlah_dipindah": 0, "rencana": []}

    POLA_LN = re.compile(r"(?i)LN\d*$")

    def _posisi_dan_akhiran(kode, nama_v_sekarang):
        mm = re.match(r"^" + re.escape(basis) + r"_?(\d+)$", kode)
        if mm:
            return int(mm.group(1)), None
        if POLA_LN.search(kode):
            return None, "LAINNYA"
        return None, "LAINNYA"

    rencana_pindah = []
    for id_alias, kode, _id_v, nama_v_sekarang in kandidat:
        posisi, akhiran_khusus = _posisi_dan_akhiran(kode, nama_v_sekarang)
        rencana_pindah.append((id_alias, kode, posisi, akhiran_khusus))

    rencana_pindah.sort(key=lambda x: (x[2] is None, x[2] or 0))

    def _nama_untuk(posisi, akhiran_khusus):
        if akhiran_khusus:
            return f"{nama_baru}_{akhiran_khusus}"
        return nama_baru if posisi == 1 else f"{nama_baru}_SET_{posisi}"

    rencana_tampil = [(kode, posisi, _nama_untuk(posisi, akhiran_khusus)) for _ia, kode, posisi, akhiran_khusus in rencana_pindah]

    for _kode, posisi, nama_posisi in rencana_tampil:
        cur.execute("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_posisi,))
        if cur.fetchone():
            conn.close()
            return {"berhasil": False, "pesan": f"Nama '{nama_posisi}' sudah dipakai variabel lain.", "jumlah_dipindah": 0, "rencana": rencana_tampil}

    id_variabel_baru_per_nama = {}
    id_induk_baru = None
    for id_alias, kode, posisi, akhiran_khusus in rencana_pindah:
        nama_posisi = _nama_untuk(posisi, akhiran_khusus)
        if nama_posisi not in id_variabel_baru_per_nama:
            if akhiran_khusus:
                cur.execute(
                    "INSERT INTO master_variabel (nama_variabel, label_baku, set_posisi, set_induk_id) VALUES (?, '', NULL, NULL)",
                    (nama_posisi,),
                )
            else:
                cur.execute(
                    "INSERT INTO master_variabel (nama_variabel, label_baku, set_posisi, set_induk_id) VALUES (?, '', ?, ?)",
                    (nama_posisi, posisi, None if posisi == 1 else id_induk_baru),
                )
            id_baru = cur.lastrowid
            id_variabel_baru_per_nama[nama_posisi] = id_baru
            if posisi == 1:
                id_induk_baru = id_baru
        cur.execute("UPDATE alias_variabel SET id_variabel=? WHERE id_alias=?", (id_variabel_baru_per_nama[nama_posisi], id_alias))

    conn.commit()
    conn.close()
    return {
        "berhasil": True,
        "pesan": f"{len(rencana_pindah)} kode berhasil dipisahkan ke variabel baru '{nama_baru}'.",
        "jumlah_dipindah": len(rencana_pindah),
        "rencana": rencana_tampil,
    }


def cari_variabel_untuk_dipisah(kata_kunci, n=30):
    if not (kata_kunci or "").strip():
        return []
    baris_v = jalankan_query("SELECT id_variabel, nama_variabel FROM master_variabel ORDER BY nama_variabel")
    baris_alias = jalankan_query("SELECT id_variabel, id_survei, label_asli_ternormalisasi FROM alias_variabel")

    label_per_v, survei_per_v, jumlah_per_v = {}, {}, {}
    for id_v, id_survei, label in baris_alias:
        jumlah_per_v[id_v] = jumlah_per_v.get(id_v, 0) + 1
        survei_per_v.setdefault(id_v, set()).add(id_survei)
        if label:
            label_per_v.setdefault(id_v, []).append(label)

    hasil = []
    for id_v, nama_v in baris_v:
        if cocok_pencarian(kata_kunci, nama_v, *label_per_v.get(id_v, [])):
            hasil.append({
                "nama_variabel": nama_v,
                "jumlah_alias": jumlah_per_v.get(id_v, 0),
                "jumlah_survei_beda": len(survei_per_v.get(id_v, set())),
                "contoh_label": label_per_v.get(id_v, [""])[0],
            })
            if len(hasil) >= n:
                break
    return hasil


def ambil_alias_untuk_variabel(nama_variabel):
    baris_vid = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_variabel,))
    if not baris_vid:
        return []
    baris = jalankan_query(
        """SELECT av.id_alias, av.id_survei, ss.nama_survei, ss.tahun_survei, ss.bulan_survei,
                  av.kode_asli, av.label_asli_mentah
           FROM alias_variabel av JOIN sumber_survei ss ON ss.id_survei = av.id_survei
           WHERE av.id_variabel=? ORDER BY av.id_survei, av.kode_asli""",
        (baris_vid[0][0],),
    )
    return [
        {
            "id_alias": id_alias, "id_survei": id_survei, "nama_survei": nama_survei,
            "tahun_survei": tahun, "bulan_survei": bulan, "kode_asli": kode,
            "label_asli_mentah": label,
        }
        for id_alias, id_survei, nama_survei, tahun, bulan, kode, label in baris
    ]


def _ambil_info_alias(id_alias):
    baris = jalankan_query(
        """SELECT av.id_variabel, av.id_survei, av.kode_asli, av.label_asli_mentah,
                  av.label_asli_ternormalisasi, av.dikonfirmasi_oleh, av.tanggal_dikonfirmasi,
                  av.id_antrian_asal, av.urutan_dalam_survei, mv.nama_variabel
           FROM alias_variabel av JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           WHERE av.id_alias=?""",
        (id_alias,),
    )
    if not baris:
        return None
    (id_variabel, id_survei, kode, label_mentah, label_ternorm, dikonf_oleh, tgl_dikonf,
     id_antrian_asal, urutan, nama_variabel) = baris[0]
    return {
        "id_alias": id_alias, "id_variabel": id_variabel, "id_survei": id_survei, "kode_asli": kode,
        "label_asli_mentah": label_mentah, "label_asli_ternormalisasi": label_ternorm,
        "dikonfirmasi_oleh": dikonf_oleh, "tanggal_dikonfirmasi": tgl_dikonf,
        "id_antrian_asal": id_antrian_asal, "urutan_dalam_survei": urutan,
        "nama_variabel": nama_variabel,
    }


def _catat_log_pisah_alias(info, aksi, nama_variabel_tujuan, peninjau):
    return jalankan_perintah(
        """INSERT INTO log_pisah_alias
           (id_survei, id_alias, kode_asli, label_asli_mentah, label_asli_ternormalisasi,
            dikonfirmasi_oleh, tanggal_dikonfirmasi, id_antrian_asal, urutan_dalam_survei,
            nama_variabel_asal, id_variabel_asal, aksi, nama_variabel_tujuan, peninjau)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (info["id_survei"], info["id_alias"], info["kode_asli"],
         info["label_asli_mentah"], info["label_asli_ternormalisasi"], info["dikonfirmasi_oleh"],
         info["tanggal_dikonfirmasi"], info["id_antrian_asal"], info["urutan_dalam_survei"],
         info["nama_variabel"], info["id_variabel"], aksi, nama_variabel_tujuan, peninjau),
    )


def pisahkan_alias_jadi_variabel_baru(id_alias, nama_baru, peninjau=None):
    nama_baru = (nama_baru or "").strip()
    if not nama_baru:
        return {"berhasil": False, "pesan": "Nama variabel baru tidak boleh kosong."}
    info = _ambil_info_alias(id_alias)
    if not info:
        return {"berhasil": False, "pesan": f"Alias id={id_alias} tidak ditemukan (mungkin sudah diubah orang lain barusan, coba muat ulang halamannya)."}
    if nama_baru == info["nama_variabel"]:
        return {"berhasil": False, "pesan": "Nama baru sama seperti nama variabel asalnya, tidak ada yang dipisah."}
    if jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_baru,)):
        return {
            "berhasil": False,
            "pesan": f"Nama '{nama_baru}' sudah dipakai variabel lain, pilih nama lain, atau pakai mode 'Cocokkan ke variabel lain' bila maksudnya memang variabel itu.",
        }

    jalankan_perintah("INSERT INTO master_variabel (nama_variabel, label_baku) VALUES (?, ?)", (nama_baru, info["label_asli_ternormalisasi"] or ""))
    id_variabel_baru = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_baru,))[0][0]
    jalankan_perintah("UPDATE alias_variabel SET id_variabel=? WHERE id_alias=?", (id_variabel_baru, id_alias))
    _catat_log_pisah_alias(info, "VARIABEL_BARU", nama_baru, peninjau)
    return {"berhasil": True, "pesan": f"Kolom `{info['kode_asli']}` dipisah dari '{info['nama_variabel']}', jadi variabel baru '{nama_baru}'."}


def hubungkan_alias_ke_variabel_lain(id_alias, nama_variabel_tujuan, peninjau=None):
    info = _ambil_info_alias(id_alias)
    if not info:
        return {"berhasil": False, "pesan": f"Alias id={id_alias} tidak ditemukan (mungkin sudah diubah orang lain barusan, coba muat ulang halamannya)."}
    tujuan = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_variabel_tujuan,))
    if not tujuan:
        return {"berhasil": False, "pesan": f"Variabel tujuan '{nama_variabel_tujuan}' tidak ditemukan."}
    id_variabel_tujuan = tujuan[0][0]
    if id_variabel_tujuan == info["id_variabel"]:
        return {"berhasil": False, "pesan": "Itu variabel yang sama seperti sekarang, tidak ada yang dipindah."}

    jalankan_perintah("UPDATE alias_variabel SET id_variabel=? WHERE id_alias=?", (id_variabel_tujuan, id_alias))
    _catat_log_pisah_alias(info, "DIHUBUNGKAN", nama_variabel_tujuan, peninjau)
    return {"berhasil": True, "pesan": f"Kolom `{info['kode_asli']}` dipindah dari '{info['nama_variabel']}' ke '{nama_variabel_tujuan}'."}


def hapus_alias_permanen(id_alias, peninjau=None):
    info = _ambil_info_alias(id_alias)
    if not info:
        return {"berhasil": False, "pesan": f"Alias id={id_alias} tidak ditemukan (mungkin sudah diubah orang lain barusan, coba muat ulang halamannya)."}
    id_log = _catat_log_pisah_alias(info, "DIHAPUS", None, peninjau)
    jalankan_perintah("DELETE FROM alias_variabel WHERE id_alias=?", (id_alias,))
    return {"berhasil": True, "pesan": f"Kolom `{info['kode_asli']}` (variabel '{info['nama_variabel']}') dihapus permanen.", "id_log": id_log}


def ambil_log_pisah_alias(id_survei):
    baris = jalankan_query(
        """SELECT id_log, kode_asli, label_asli_mentah, nama_variabel_asal, aksi,
                  nama_variabel_tujuan, peninjau, waktu, dipulihkan, waktu_dipulihkan
           FROM log_pisah_alias WHERE id_survei=? ORDER BY id_log DESC""",
        (id_survei,),
    )
    return [
        {
            "id_log": id_log, "kode_asli": kode, "label_asli_mentah": label,
            "nama_variabel_asal": nama_asal, "aksi": aksi, "nama_variabel_tujuan": nama_tujuan,
            "peninjau": peninjau, "waktu": waktu, "dipulihkan": bool(dipulihkan),
            "waktu_dipulihkan": waktu_dipulihkan,
        }
        for id_log, kode, label, nama_asal, aksi, nama_tujuan, peninjau, waktu, dipulihkan, waktu_dipulihkan in baris
    ]


def ambil_log_alias_dihapus_belum_dipulihkan():
    baris = jalankan_query(
        """SELECT lpa.id_log, ss.nama_survei, lpa.kode_asli, lpa.label_asli_mentah,
                  lpa.nama_variabel_asal, lpa.peninjau, lpa.waktu
           FROM log_pisah_alias lpa JOIN sumber_survei ss ON ss.id_survei = lpa.id_survei
           WHERE lpa.aksi = 'DIHAPUS' AND lpa.dipulihkan = 0
           ORDER BY lpa.waktu DESC"""
    )
    return [
        {
            "id_log": id_log, "nama_survei": nama_survei, "kode_asli": kode,
            "label_asli_mentah": label, "nama_variabel_asal": nama_asal,
            "peninjau": peninjau, "waktu": waktu,
        }
        for id_log, nama_survei, kode, label, nama_asal, peninjau, waktu in baris
    ]


def pulihkan_log_pisah_alias(id_log):
    baris = jalankan_query(
        """SELECT id_survei, id_alias, kode_asli, label_asli_mentah, label_asli_ternormalisasi,
                  dikonfirmasi_oleh, tanggal_dikonfirmasi, id_antrian_asal, urutan_dalam_survei,
                  nama_variabel_asal, id_variabel_asal, aksi, dipulihkan
           FROM log_pisah_alias WHERE id_log=?""",
        (id_log,),
    )
    if not baris:
        return {"berhasil": False, "pesan": f"Log id={id_log} tidak ditemukan."}
    (id_survei, id_alias_lama, kode, label_mentah, label_ternorm, dikonf_oleh, tgl_dikonf,
     id_antrian_asal, urutan, nama_variabel_asal, id_variabel_asal, aksi, sudah_dipulihkan) = baris[0]
    if sudah_dipulihkan:
        return {"berhasil": False, "pesan": "Operasi ini sudah pernah dipulihkan sebelumnya."}

    if aksi == "DIHAPUS":
        jalankan_perintah(
            """INSERT INTO alias_variabel
               (id_variabel, id_survei, kode_asli, label_asli_ternormalisasi, label_asli_mentah,
                dikonfirmasi_oleh, tanggal_dikonfirmasi, id_antrian_asal, urutan_dalam_survei)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (id_variabel_asal, id_survei, kode, label_ternorm, label_mentah, dikonf_oleh, tgl_dikonf, id_antrian_asal, urutan),
        )
    else:
        row_cek = jalankan_query("SELECT id_variabel FROM alias_variabel WHERE id_alias=?", (id_alias_lama,))
        if not row_cek:
            return {"berhasil": False, "pesan": "Kolom ini sudah berubah lagi sejak dipindah (alias-nya tidak ditemukan), tidak bisa dipulihkan otomatis."}
        id_variabel_sekarang = row_cek[0][0]
        jalankan_perintah("UPDATE alias_variabel SET id_variabel=? WHERE id_alias=?", (id_variabel_asal, id_alias_lama))
        if aksi == "VARIABEL_BARU":
            sisa = jalankan_query("SELECT COUNT(*) FROM alias_variabel WHERE id_variabel=?", (id_variabel_sekarang,))[0][0]
            if sisa == 0:
                jalankan_perintah("DELETE FROM master_variabel WHERE id_variabel=?", (id_variabel_sekarang,))

    jalankan_perintah(
        "UPDATE log_pisah_alias SET dipulihkan=1, waktu_dipulihkan=datetime('now','localtime') WHERE id_log=?",
        (id_log,),
    )
    return {"berhasil": True, "pesan": f"Kolom `{kode}` dipulihkan ke variabel '{nama_variabel_asal}'."}


def cek_risiko_auto_approve(label_asli, catatan, skor=None, status_deteksi=None):
    alasan = []

    dari_wording = bool(catatan and "[WORDING_LENGKAP]" in catatan)

    panjang = len(label_asli or "")
    if not dari_wording and panjang >= AMBANG_PANJANG_LABEL_RISIKO:
        alasan.append(f"label {panjang} karakter, mendekati batas 256 SPSS, kemungkinan terpotong")

    if catatan and "lebih dari satu variabel" in catatan:
        alasan.append(catatan.strip())

    return bool(alasan), alasan


def cari_top_kandidat(label_bersih, n=5, metode="urutan", kecualikan=None, id_survei_kecualikan=None, hanya_pii=False):
    kecualikan = set(kecualikan or [])

    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    if hanya_pii:
        cur.execute("SELECT id_variabel, nama_variabel FROM master_variabel WHERE COALESCE(mengandung_pii, 0) = 1")
    else:
        cur.execute("SELECT id_variabel, nama_variabel FROM master_variabel")
    daftar_variabel = cur.fetchall()

    id_variabel_sudah_dipakai_survei = set()
    if id_survei_kecualikan is not None:
        cur.execute("SELECT DISTINCT id_variabel FROM alias_variabel WHERE id_survei = ?", (id_survei_kecualikan,))
        id_variabel_sudah_dipakai_survei = {r[0] for r in cur.fetchall()}

    cur.execute("SELECT id_variabel, label_asli_ternormalisasi FROM alias_variabel")
    alias_per_variabel = {}
    for id_v, label_alias in cur.fetchall():
        alias_per_variabel.setdefault(id_v, []).append(label_alias or "")

    if metode == "kata":
        hasil = []
        for id_variabel, nama_variabel in daftar_variabel:
            if nama_variabel in kecualikan or id_variabel in id_variabel_sudah_dipakai_survei:
                continue
            baris_alias = alias_per_variabel.get(id_variabel)
            if not baris_alias:
                hasil.append((0.0, nama_variabel, nama_variabel.lower()))
                continue
            skor_terbaik, label_terbaik = -1.0, ""
            for label_alias in baris_alias:
                skor = cw.skor_kemiripan_kata_tanpa_urutan(label_bersih, label_alias)
                if skor > skor_terbaik:
                    skor_terbaik, label_terbaik = skor, label_alias
            hasil.append((round(min(skor_terbaik, 1.0), 3), nama_variabel, label_terbaik))
        hasil.sort(key=lambda x: -x[0])
        return hasil[:n]

    topik_bersih = cw.deteksi_topik_langsung(label_bersih)
    teks_bersih_skor = cw.siapkan_teks_skor(label_bersih)

    hasil = []
    for id_variabel, nama_variabel in daftar_variabel:
        if nama_variabel in kecualikan or id_variabel in id_variabel_sudah_dipakai_survei:
            continue
        baris_alias = alias_per_variabel.get(id_variabel)
        if not baris_alias:
            hasil.append((0.0, nama_variabel, nama_variabel.lower()))
            continue
        skor_terbaik, label_terbaik = -1.0, ""
        for label_alias in baris_alias:
            topik_alias = cw.deteksi_topik_langsung(label_alias)
            if cw.bentrok_topik(topik_bersih, topik_alias):
                skor = 0.0
            else:
                teks_alias_skor = cw.siapkan_teks_skor(label_alias)
                skor = cw.skor_kemiripan(teks_bersih_skor, teks_alias_skor)
            if skor > skor_terbaik:
                skor_terbaik, label_terbaik = skor, label_alias
        hasil.append((round(min(skor_terbaik, 1.0), 3), nama_variabel, label_terbaik))

    hasil.sort(key=lambda x: -x[0])
    return hasil[:n]


def cari_kode_standar_manual(kata_kunci, id_survei, n=20):
    if not (kata_kunci or "").strip():
        return []

    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    cur.execute("SELECT id_variabel, nama_variabel FROM master_variabel ORDER BY nama_variabel")
    daftar_variabel = cur.fetchall()

    cur.execute("SELECT id_variabel, label_asli_ternormalisasi FROM alias_variabel")
    alias_per_variabel = {}
    for id_v, label in cur.fetchall():
        if label:
            alias_per_variabel.setdefault(id_v, []).append(label)

    cur.execute("SELECT id_variabel, kode_asli FROM alias_variabel WHERE id_survei=?", (id_survei,))
    kode_dipakai_survei_ini = {}
    for id_v, kode_asli in cur.fetchall():
        kode_dipakai_survei_ini.setdefault(id_v, []).append(kode_asli or "?")

    hasil = []
    for id_v, nama_v in daftar_variabel:
        label_list = alias_per_variabel.get(id_v, [])
        if cocok_pencarian(kata_kunci, nama_v, *label_list):
            kode_bentrok = kode_dipakai_survei_ini.get(id_v, [])
            hasil.append({
                "nama_variabel": nama_v,
                "label_tampil": label_list[0] if label_list else "",
                "sudah_dipakai_survei_ini": bool(kode_bentrok),
                "kode_bentrok": kode_bentrok,
            })
            if len(hasil) >= n:
                break
    return hasil


def _cari_urutan_kode(id_survei, kode):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    cur.execute(
        "SELECT urutan_dalam_file FROM antrian_review WHERE id_survei=? AND kode_asli=?",
        (id_survei, kode),
    )
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute("SELECT file_sumber FROM sumber_survei WHERE id_survei = ?", (id_survei,))
    row2 = cur.fetchone()
    if not row2 or not row2[0]:
        return None
    try:
        kode_list, _ = cw.baca_header_universal(row2[0])
        return kode_list.index(kode) if kode in kode_list else None
    except Exception:
        return None


def ambil_anggota_set(id_survei, kode_sintetis):
    m = re.match(r'^(.+)_(\d+)\.\.(\d+)$', kode_sintetis)
    if not m:
        return [(kode_sintetis, None)]
    basis = m.group(1)

    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    cur.execute("SELECT file_sumber FROM sumber_survei WHERE id_survei = ?", (id_survei,))
    row = cur.fetchone()
    if not row or not row[0]:
        raise ValueError("File sumber survei ini tidak ditemukan, coba proses ulang lewat halaman Upload.")
    file_sumber = row[0]

    kode_list, label_list = cw.baca_header_universal(file_sumber)
    anggota = [(k, l) for k, l in zip(kode_list, label_list) if cw.ekstrak_basis_multiselect(k) == basis]
    return anggota


_CACHE_URUTAN_FILE = {}


def _urutan_kode_file(id_survei):
    row = jalankan_query("SELECT file_sumber FROM sumber_survei WHERE id_survei=?", (id_survei,))
    if not row or not row[0][0] or not os.path.exists(row[0][0]):
        return []
    path = row[0][0]
    kunci = (path, os.path.getmtime(path))
    if kunci not in _CACHE_URUTAN_FILE:
        try:
            kode_list, _ = cw.baca_header_universal(path)
            _CACHE_URUTAN_FILE[kunci] = [str(k) for k in kode_list]
        except Exception:
            _CACHE_URUTAN_FILE[kunci] = []
    return _CACHE_URUTAN_FILE[kunci]


_STATUS_BUKAN_INDUK = ("EVALUASI_ENTITAS", "PII_TERDETEKSI", "REVIEW_SET", "REVIEW_DUPLIKAT")


def _deteksi_induk(id_survei, kode, label_mentah, label_bersih, kode_induk_ln=None):
    """(kode_induk, akhiran_nama, cara_mengetahuinya) untuk kolom yang bergantung pada kolom lain."""
    if kode_induk_ln:
        return kode_induk_ln, "_LAINNYA", "kode"
    if cw.adalah_lanjutan_kondisional(label_bersih or ""):
        return _kode_sebelumnya_di_file(id_survei, kode, terdekat_bernama=True), "_LANJUTAN", "posisi"
    return None, None, None


def _kode_sebelumnya_di_file(id_survei, kode, terdekat_bernama=False):
    urut = _urutan_kode_file(id_survei)
    if kode not in urut:
        return None
    i = urut.index(kode)
    for j in range(i - 1, -1, -1):
        k = urut[j]
        if not terdekat_bernama:
            return k
        ada_alias = jalankan_query("SELECT 1 FROM alias_variabel WHERE id_survei=? AND kode_asli=?", (id_survei, k))
        if ada_alias:
            return k
        baris = jalankan_query("SELECT status_deteksi FROM antrian_review WHERE id_survei=? AND kode_asli=?", (id_survei, k))
        if baris and baris[0][0] not in _STATUS_BUKAN_INDUK:
            return k
    return None


def _cari_anchor_set(id_survei, basis):
    r = jalankan_query(
        """SELECT mv.nama_variabel FROM alias_variabel av
           JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           WHERE av.id_survei=? AND av.kode_asli=?""",
        (id_survei, f"{basis}_1"),
    )
    return r[0][0] if r else None


def cari_induk_dan_nama_terkini(id_survei, kode, label_mentah, label_bersih, kode_induk_ln=None):
    kode_induk, akhiran, _metode = _deteksi_induk(id_survei, kode, label_mentah, label_bersih, kode_induk_ln)
    if not kode_induk:
        return None, None, None

    nama_induk_terkini = None
    induk_row = jalankan_query(
        "SELECT nama_saran_otomatis, nama_final_diputuskan, keputusan FROM antrian_review WHERE id_survei=? AND kode_asli=?",
        (id_survei, kode_induk),
    )
    if induk_row:
        saran_induk, nama_final_induk, keputusan_induk = induk_row[0]
        nama_induk_terkini = nama_final_induk if keputusan_induk == "SELESAI" and nama_final_induk else saran_induk

        if nama_induk_terkini and nama_induk_terkini.startswith("[SET dibongkar"):
            nama_induk_terkini = _cari_anchor_set(id_survei, kode_induk) or nama_induk_terkini
    else:
        alias_induk = jalankan_query(
            """SELECT mv.nama_variabel FROM alias_variabel av
               JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
               WHERE av.id_survei=? AND av.kode_asli=?""",
            (id_survei, kode_induk),
        )
        if alias_induk:
            nama_induk_terkini = alias_induk[0][0]
        else:
            nama_induk_terkini = _cari_anchor_set(id_survei, kode_induk)

    return kode_induk, nama_induk_terkini, akhiran


def cek_induk_untuk_anak(id_survei, kode, label_mentah, nama_tersimpan=None):
    label_bersih = cw.bersihkan_label(kode, label_mentah or "")
    kode_induk_ln = cw.ekstrak_kode_induk(kode)
    kode_induk, akhiran, metode = _deteksi_induk(id_survei, kode, label_mentah, label_bersih, kode_induk_ln)
    if not kode_induk:
        return {"punya_induk": False}

    if metode == "posisi" and not (nama_tersimpan and re.search(r"_(LAINNYA|LANJUTAN)$", nama_tersimpan)):
        return {"punya_induk": False}

    if nama_tersimpan:
        m = re.search(r"_(LAINNYA|LANJUTAN)$", nama_tersimpan)
        if m:
            akhiran = "_" + m.group(1)

    alias = jalankan_query(
        """SELECT mv.nama_variabel FROM alias_variabel av
           JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           WHERE av.id_survei=? AND av.kode_asli=?""",
        (id_survei, kode_induk),
    )
    antrian = jalankan_query(
        "SELECT keputusan, skor, nama_final_diputuskan FROM antrian_review WHERE id_survei=? AND kode_asli=?",
        (id_survei, kode_induk),
    )
    skor_induk = antrian[0][1] if antrian else None
    if alias:
        status, nama_induk = "SELESAI", alias[0][0]
    elif antrian and antrian[0][0] == "SELESAI" and (antrian[0][2] or "").startswith("[SET dibongkar"):
        anchor = _cari_anchor_set(id_survei, kode_induk)
        status, nama_induk = ("SELESAI", anchor) if anchor else ("TIDAK_ADA", None)
    elif antrian and antrian[0][0] == "DIHAPUS":
        status, nama_induk = "DIHAPUS", None
    elif antrian:
        status, nama_induk = "BELUM", None
    else:
        anchor = _cari_anchor_set(id_survei, kode_induk)
        status, nama_induk = ("SELESAI", anchor) if anchor else ("TIDAK_ADA", None)

    return {
        "punya_induk": True, "kode_induk": kode_induk, "akhiran": akhiran, "metode": metode,
        "status_induk": status, "nama_induk": nama_induk, "skor_induk": skor_induk,
        "target": f"{nama_induk}{akhiran}" if nama_induk else None,
    }


def sinkron_skor_anak(id_survei=None):
    kondisi = ("keputusan IN ('BELUM','LEWATI') AND status_deteksi NOT IN "
               "('REVIEW_SET','EVALUASI_ENTITAS','PII_TERDETEKSI')")
    params = ()
    if id_survei is not None:
        kondisi += " AND id_survei=?"
        params = (id_survei,)
    baris = jalankan_query(
        f"""SELECT id_antrian, id_survei, kode_asli, label_asli, skor,
                   COALESCE(nama_saran_otomatis, variabel_existing_cocok), catatan
            FROM antrian_review WHERE {kondisi} ORDER BY id_survei, urutan_dalam_file""",
        params,
    )
    diubah = 0
    for id_a, id_s, kode, label, skor_lama, nama_tersimpan, catatan in baris:
        info = cek_induk_untuk_anak(id_s, kode, label, nama_tersimpan)
        if not info["punya_induk"]:
            m = re.search(r"\[skor anak diikutkan induk[^\]]*?:\s*(\S+)\s*->\s*[^\]\s]+\]", catatan or "")
            if m:
                try:
                    skor_asli = None if m.group(1) == "None" else float(m.group(1))
                except ValueError:
                    skor_asli = None
                catatan_bersih = re.sub(r"\s*\[skor anak diikutkan induk[^\]]*\]", "", catatan or "").strip()
                jalankan_perintah("UPDATE antrian_review SET skor=?, catatan=? WHERE id_antrian=?", (skor_asli, catatan_bersih or None, id_a))
                diubah += 1
            continue
        if info["status_induk"] == "SELESAI":
            skor_baru = 1.0
        elif info["status_induk"] == "BELUM":
            skor_baru = float(info["skor_induk"]) if info["skor_induk"] is not None else 0.0
        else:
            skor_baru = 0.0
        if skor_lama is not None and abs(float(skor_lama) - skor_baru) < 1e-9:
            continue
        catatan_bersih = re.sub(r"\s*\[skor anak diikutkan induk[^\]]*\]", "", catatan or "").strip()
        catatan_baru = (catatan_bersih + f" [skor anak diikutkan induk {info['kode_induk']} ({info['status_induk']}): {skor_lama} -> {skor_baru}]").strip()
        jalankan_perintah("UPDATE antrian_review SET skor=?, catatan=? WHERE id_antrian=?", (skor_baru, catatan_baru, id_a))
        diubah += 1
    return diubah


def cari_anak_dalam_antrian(id_survei, kode_induk):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    cur.execute(
        "SELECT id_antrian, kode_asli, label_asli, status_deteksi FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI')",
        (id_survei,),
    )
    semua_baris = cur.fetchall()

    hasil = []
    for id_antrian_lain, kode_lain, label_lain, status_lain in semua_baris:
        if kode_lain == kode_induk:
            continue

        if kode_lain in (f"{kode_induk}Ln", f"{kode_induk}LN", f"{kode_induk}_Ln"):
            hasil.append((id_antrian_lain, kode_lain, "_LAINNYA", label_lain))
            continue

    return hasil


def simpan_keputusan(id_antrian, id_survei, keputusan, nama_final, diputuskan_oleh):
    _kata_survei = kata_diabaikan_survei(id_survei)
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()

    cur.execute("SELECT kode_asli, label_asli FROM antrian_review WHERE id_antrian = ?", (id_antrian,))
    kode_asli, label_asli = cur.fetchone()

    cur.execute("SELECT id_variabel FROM master_variabel WHERE nama_variabel = ?", (nama_final,))
    row = cur.fetchone()
    if row:
        id_variabel = row[0]
    else:
        cur.execute("INSERT INTO master_variabel (nama_variabel, label_baku) VALUES (?, ?)", (nama_final, label_asli))
        id_variabel = cur.lastrowid

    anggota = ambil_anggota_set(id_survei, kode_asli)
    jumlah_alias_baru = 0
    for kode, label in anggota:
        cur.execute("SELECT id_alias FROM alias_variabel WHERE id_survei = ? AND kode_asli = ?", (id_survei, kode))
        if cur.fetchone():
            continue
        label_final = label if label is not None else label_asli
        label_ternormalisasi = bersihkan_label_survei(id_survei, kode, label_final or "", kata_diabaikan=_kata_survei)
        urutan = _cari_urutan_kode(id_survei, kode)
        cur.execute(
            """INSERT INTO alias_variabel
               (id_variabel, id_survei, kode_asli, label_asli_ternormalisasi, label_asli_mentah, dikonfirmasi_oleh, id_antrian_asal, urutan_dalam_survei)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (id_variabel, id_survei, kode, label_ternormalisasi, label_final, diputuskan_oleh, id_antrian, urutan),
        )
        jumlah_alias_baru += 1

    cur.execute(
        """UPDATE antrian_review SET keputusan = ?, nama_final_diputuskan = ?,
           diputuskan_oleh = ?, tanggal_diputuskan = datetime('now') WHERE id_antrian = ?""",
        ("SELESAI", nama_final, diputuskan_oleh, id_antrian),
    )
    conn.commit()
    return jumlah_alias_baru


def _ekstrak_kata_pembeda(label_ini, semua_label):
    kata_ini = re.findall(r"[A-Za-z][A-Za-z'.]*", label_ini or "")

    kata_semua_lain = [set(re.findall(r"[A-Za-z][A-Za-z'.]*", l or "")) for l in semua_label if l != label_ini]
    if not kata_semua_lain:
        return label_ini or ""
    kata_umum = set.intersection(*kata_semua_lain) if kata_semua_lain else set()
    pembeda = [k for k in kata_ini if k not in kata_umum]
    return " ".join(pembeda) if pembeda else (label_ini or "")


def label_tanpa_suffix_set(label):
    m = re.search(r"\s*\[SET,\s*(\d+)\s*slot\]\s*$", label or "")
    if not m:
        return (label or ""), None
    return (label or "")[:m.start()], int(m.group(1))


def _nama_keluarga_baru(label_bersih, cur):
    teks = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", label_bersih or "")
    kata = [k for k in re.findall(r"[A-Za-z0-9]+", teks) if not k.isdigit() and k.lower() not in ("ibu", "bapak", "anda", "saudara", "dari", "mana", "saja", "jawaban")]
    nama = "_".join(kata[:6]).upper() or cw.buat_nama_variabel_dari_label(label_bersih)
    kandidat, n = nama, 1
    while True:
        cur.execute("SELECT 1 FROM master_variabel WHERE nama_variabel = ?", (kandidat,))
        if not cur.fetchone():
            return kandidat
        n += 1
        kandidat = f"{nama}_{n}"


def cocokkan_set_ke_keluarga(label_representatif_bersih, jumlah_slot):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    cur.execute("SELECT id_variabel, nama_variabel, label_baku FROM master_variabel WHERE set_posisi = 1")
    daftar_anchor = cur.fetchall()

    skor_terbaik, anchor_terbaik = 0.0, None
    for id_v, nama_v, label_v in daftar_anchor:
        cur.execute(
            "SELECT DISTINCT label_asli_ternormalisasi FROM alias_variabel WHERE id_variabel=? AND label_asli_ternormalisasi IS NOT NULL",
            (id_v,),
        )
        pembanding = [r[0] for r in cur.fetchall()] or [label_v or ""]
        skor = max(cw.skor_kemiripan_aman_topik(label_representatif_bersih, l) for l in pembanding)
        if skor > skor_terbaik:
            skor_terbaik, anchor_terbaik = skor, (id_v, nama_v)

    rencana = []
    if skor_terbaik >= aturan_pencocokan.aktif().ambang_review and anchor_terbaik:
        anchor_id, anchor_nama = anchor_terbaik
        rencana.append((1, anchor_nama, True))
        for posisi in range(2, jumlah_slot + 1):
            cur.execute("SELECT nama_variabel FROM master_variabel WHERE set_induk_id=? AND set_posisi=?", (anchor_id, posisi))
            r = cur.fetchone()
            rencana.append((posisi, r[0], True) if r else (posisi, f"{anchor_nama}_SET_{posisi}", False))
    else:
        nama_dasar = _nama_keluarga_baru(label_representatif_bersih, cur)
        rencana.append((1, nama_dasar, False))
        for posisi in range(2, jumlah_slot + 1):
            rencana.append((posisi, f"{nama_dasar}_SET_{posisi}", False))

    conn.close()
    return skor_terbaik, rencana


def rencana_set_dari_label(kode_sintetis, label_representatif):
    tanpa, slot = label_tanpa_suffix_set(label_representatif)
    if not slot:
        return None
    bersih = cw.bersihkan_label(kode_sintetis, tanpa)
    return cocokkan_set_ke_keluarga(bersih, slot)


def setujui_set_otomatis(id_antrian, id_survei, kode_sintetis, label_representatif, diputuskan_oleh, skor_minimum=0.0):
    tanpa, _ = label_tanpa_suffix_set(label_representatif)
    bersih = cw.bersihkan_label(kode_sintetis, tanpa)
    anggota = ambil_anggota_set(id_survei, kode_sintetis)
    skor, rencana = cocokkan_set_ke_keluarga(bersih, len(anggota))
    keluarga_lama = bool(rencana and rencana[0][2])
    nama_dasar = rencana[0][1] if rencana else ""

    if keluarga_lama and skor < skor_minimum:
        return {"status": "DILEWATI", "skor": skor, "keluarga_lama": True, "nama_dasar": nama_dasar,
                "alasan": f"cocok ke keluarga '{nama_dasar}' tapi skor hanya {round(skor, 2)} (ragu, cek manual)"}

    pemetaan = [(kode_a, nama) for (_, nama, _), (kode_a, _) in zip(rencana, anggota)]
    jumlah = simpan_ekspansi_set_posisi(id_survei, id_antrian, pemetaan, diputuskan_oleh)
    warisan = sum(1 for _, _, ada in rencana if ada)
    return {"status": "OK", "skor": skor, "keluarga_lama": keluarga_lama, "nama_dasar": nama_dasar,
            "jumlah_warisan": warisan, "jumlah_baru": len(rencana) - warisan, "jumlah_tersimpan": jumlah}


def simpan_ekspansi_set_posisi(id_survei, id_antrian_asal, rencana_final, diputuskan_oleh):
    _kata_survei = kata_diabaikan_survei(id_survei)
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()

    cur.execute("SELECT kode_asli FROM antrian_review WHERE id_antrian = ?", (id_antrian_asal,))
    row = cur.fetchone()
    kode_sintetis = row[0] if row else None
    anggota = ambil_anggota_set(id_survei, kode_sintetis) if kode_sintetis else []
    peta_label = dict(anggota)

    id_posisi1 = None
    jumlah_tersimpan = 0
    for i, (kode, nama_variabel) in enumerate(rencana_final, start=1):
        if not nama_variabel or not nama_variabel.strip():
            continue
        nama_variabel = nama_variabel.strip()
        label_asli = peta_label.get(kode, "")

        cur.execute("SELECT id_variabel, set_posisi, set_induk_id FROM master_variabel WHERE nama_variabel = ?", (nama_variabel,))
        r = cur.fetchone()
        if r:
            id_variabel = r[0]
            if r[1] is None:
                cur.execute(
                    "UPDATE master_variabel SET set_posisi=?, set_induk_id=? WHERE id_variabel=?",
                    (i, (None if i == 1 else id_posisi1), id_variabel),
                )
        else:
            cur.execute(
                "INSERT INTO master_variabel (nama_variabel, label_baku, set_posisi, set_induk_id) VALUES (?, ?, ?, ?)",
                (nama_variabel, label_asli, i, (None if i == 1 else id_posisi1)),
            )
            id_variabel = cur.lastrowid

        if i == 1:
            id_posisi1 = id_variabel

        cur.execute("SELECT id_alias FROM alias_variabel WHERE id_survei=? AND kode_asli=?", (id_survei, kode))
        if cur.fetchone():
            continue
        label_ternormalisasi = bersihkan_label_survei(id_survei, kode, label_asli or "", kata_diabaikan=_kata_survei)
        urutan = _cari_urutan_kode(id_survei, kode)
        cur.execute(
            """INSERT INTO alias_variabel
               (id_variabel, id_survei, kode_asli, label_asli_ternormalisasi, label_asli_mentah, dikonfirmasi_oleh, id_antrian_asal, urutan_dalam_survei)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (id_variabel, id_survei, kode, label_ternormalisasi, label_asli, diputuskan_oleh, id_antrian_asal, urutan),
        )
        jumlah_tersimpan += 1

    cur.execute(
        """UPDATE antrian_review SET keputusan = ?, nama_final_diputuskan = ?,
           diputuskan_oleh = ?, tanggal_diputuskan = datetime('now') WHERE id_antrian = ?""",
        ("SELESAI", f"[SET dibongkar berdasarkan posisi, {jumlah_tersimpan} kolom]", diputuskan_oleh, id_antrian_asal),
    )
    conn.commit()
    conn.close()
    return jumlah_tersimpan


def saran_ekspansi_set(id_survei, kode_sintetis, nama_dasar):
    anggota = ambil_anggota_set(id_survei, kode_sintetis)
    semua_label = [l for _, l in anggota]
    hasil = []
    for kode, label in anggota:
        pembeda = _ekstrak_kata_pembeda(label, semua_label)
        nama_pembeda = re.sub(r"[^A-Za-z0-9]+", "_", pembeda).strip("_").upper()
        nama_saran = f"{nama_dasar}_{nama_pembeda}" if nama_pembeda else f"{nama_dasar}_{kode}"
        hasil.append((kode, label, nama_saran[:200]))
    return hasil


def simpan_ekspansi_set(id_survei, id_antrian_asal, pemetaan_nama, diputuskan_oleh):
    _kata_survei = kata_diabaikan_survei(id_survei)
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()

    cur.execute("SELECT kode_asli FROM antrian_review WHERE id_antrian = ?", (id_antrian_asal,))
    row = cur.fetchone()
    kode_sintetis = row[0] if row else None

    anggota = ambil_anggota_set(id_survei, kode_sintetis) if kode_sintetis else []
    peta_label = dict(anggota)

    jumlah_tersimpan = 0
    for kode, nama_variabel in pemetaan_nama.items():
        if not nama_variabel or not nama_variabel.strip():
            continue
        nama_variabel = nama_variabel.strip()
        label_asli = peta_label.get(kode, "")

        cur.execute("SELECT id_variabel FROM master_variabel WHERE nama_variabel = ?", (nama_variabel,))
        r = cur.fetchone()
        if r:
            id_variabel = r[0]
        else:
            cur.execute("INSERT INTO master_variabel (nama_variabel, label_baku) VALUES (?, ?)", (nama_variabel, label_asli))
            id_variabel = cur.lastrowid

        cur.execute("SELECT id_alias FROM alias_variabel WHERE id_survei = ? AND kode_asli = ?", (id_survei, kode))
        if cur.fetchone():
            continue
        label_ternormalisasi = bersihkan_label_survei(id_survei, kode, label_asli or "", kata_diabaikan=_kata_survei)
        urutan = _cari_urutan_kode(id_survei, kode)
        cur.execute(
            """INSERT INTO alias_variabel
               (id_variabel, id_survei, kode_asli, label_asli_ternormalisasi, label_asli_mentah, dikonfirmasi_oleh, id_antrian_asal, urutan_dalam_survei)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (id_variabel, id_survei, kode, label_ternormalisasi, label_asli, diputuskan_oleh, id_antrian_asal, urutan),
        )
        jumlah_tersimpan += 1

    cur.execute(
        """UPDATE antrian_review SET keputusan = ?, nama_final_diputuskan = ?,
           diputuskan_oleh = ?, tanggal_diputuskan = datetime('now') WHERE id_antrian = ?""",
        ("SELESAI", f"[SET dibongkar jadi {jumlah_tersimpan} variabel terpisah]", diputuskan_oleh, id_antrian_asal),
    )
    conn.commit()
    conn.close()
    return jumlah_tersimpan


def undo_keputusan(id_antrian):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()

    cur.execute("SELECT DISTINCT id_variabel FROM alias_variabel WHERE id_antrian_asal = ?", (id_antrian,))
    daftar_id_variabel = [r[0] for r in cur.fetchall()]

    cur.execute("DELETE FROM alias_variabel WHERE id_antrian_asal = ?", (id_antrian,))
    jumlah_terhapus = cur.rowcount

    jumlah_variabel_ikut_terhapus = 0
    for id_variabel in daftar_id_variabel:
        cur.execute("SELECT COUNT(*) FROM alias_variabel WHERE id_variabel = ?", (id_variabel,))
        if cur.fetchone()[0] == 0:
            cur.execute("DELETE FROM master_variabel WHERE id_variabel = ?", (id_variabel,))
            jumlah_variabel_ikut_terhapus += 1

    cur.execute(
        """UPDATE antrian_review SET keputusan='BELUM', nama_final_diputuskan=NULL,
           diputuskan_oleh=NULL, tanggal_diputuskan=NULL WHERE id_antrian=?""",
        (id_antrian,),
    )
    conn.commit()
    return jumlah_terhapus, jumlah_variabel_ikut_terhapus


def ambil_riwayat_keputusan(id_survei=None):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    if id_survei:
        cur.execute(
            """SELECT id_antrian, id_survei, kode_asli, label_asli, nama_final_diputuskan,
                      diputuskan_oleh, tanggal_diputuskan
               FROM antrian_review WHERE keputusan='SELESAI' AND id_survei=?
               ORDER BY tanggal_diputuskan DESC""",
            (id_survei,),
        )
    else:
        cur.execute(
            """SELECT id_antrian, id_survei, kode_asli, label_asli, nama_final_diputuskan,
                      diputuskan_oleh, tanggal_diputuskan
               FROM antrian_review WHERE keputusan='SELESAI'
               ORDER BY tanggal_diputuskan DESC"""
        )
    return cur.fetchall()


def setujui_bulk_sekaligus(id_survei, baris_terpilih, nama_peninjau, callback_progress=None, event_batal=None):
    jumlah_anak_ikut = 0
    ringkasan_set = []
    ringkasan_anak = []
    antrean_anak = []
    n_ok = 0
    dibatalkan_di_tengah = False
    total = len(baris_terpilih)
    for i, b in enumerate(baris_terpilih):
        if event_batal is not None and event_batal.is_set():
            dibatalkan_di_tengah = True
            break
        id_antrian, kode, label, skor, existing, label_existing, urutan, status_baris, saran, _catatan_b = b
        if status_baris != "REVIEW_SET":
            _nama_tersimpan = existing if (status_baris in ("MATCH_KE_EXISTING", "REVIEW") and existing) else saran
            _info = cek_induk_untuk_anak(id_survei, kode, label, _nama_tersimpan)
            if _info["punya_induk"]:
                antrean_anak.append((b, _nama_tersimpan))
                if callback_progress is not None:
                    callback_progress(i + 1, total, kode)
                continue
        if status_baris == "REVIEW_SET":
            try:
                hasil_set = setujui_set_otomatis(id_antrian, id_survei, kode, label, nama_peninjau, skor_minimum=0.85)
            except Exception as e:
                hasil_set = {"status": "GAGAL", "alasan": str(e)}
            ringkasan_set.append((kode, hasil_set))
            if hasil_set["status"] == "OK":
                n_ok += 1
            if callback_progress is not None:
                callback_progress(i + 1, total, kode)
            continue
        if status_baris in ("MATCH_KE_EXISTING", "REVIEW", "REVIEW_SET") and existing:
            nama_final_dipakai = existing
        else:
            nama_final_dipakai = saran
        simpan_keputusan(id_antrian, id_survei, "BULK_APPROVE", nama_final_dipakai, nama_peninjau)
        n_ok += 1
        for id_antrian_anak, kode_anak, akhiran_anak, _label_anak in cari_anak_dalam_antrian(id_survei, kode):
            simpan_keputusan(id_antrian_anak, id_survei, "AUTO_ANAK", f"{nama_final_dipakai}{akhiran_anak}", nama_peninjau)
            jumlah_anak_ikut += 1
        if callback_progress is not None:
            callback_progress(i + 1, total, kode)

    n_anak_lewat = 0
    if not dibatalkan_di_tengah:
        sudah_anak = set()
        for _putaran in range(3):
            ada_kemajuan = False
            for (b, nama_tersimpan) in antrean_anak:
                id_antrian, kode, label = b[0], b[1], b[2]
                if id_antrian in sudah_anak:
                    continue
                sisa = jalankan_query("SELECT keputusan FROM antrian_review WHERE id_antrian=?", (id_antrian,))
                if sisa and sisa[0][0] not in ("BELUM", "LEWATI"):
                    sudah_anak.add(id_antrian)
                    ada_kemajuan = True
                    continue
                info = cek_induk_untuk_anak(id_survei, kode, label, nama_tersimpan)
                if info["status_induk"] == "SELESAI":
                    if nama_tersimpan and nama_tersimpan != info["target"]:
                        ringkasan_anak.append(f"DISESUAIKAN `{kode}`: saran `{nama_tersimpan}` diganti `{info['target']}` (mengikuti induk `{info['kode_induk']}`)")
                    simpan_keputusan(id_antrian, id_survei, "BULK_APPROVE_ANAK", info["target"], nama_peninjau)
                    for id_cucu, kode_cucu, akhiran_cucu, _l in cari_anak_dalam_antrian(id_survei, kode):
                        simpan_keputusan(id_cucu, id_survei, "AUTO_ANAK", f"{info['target']}{akhiran_cucu}", nama_peninjau)
                        jumlah_anak_ikut += 1
                    sudah_anak.add(id_antrian)
                    n_ok += 1
                    ada_kemajuan = True
            if not ada_kemajuan:
                break
        for (b, nama_tersimpan) in antrean_anak:
            if b[0] in sudah_anak:
                continue
            info = cek_induk_untuk_anak(id_survei, b[1], b[2], nama_tersimpan)
            n_anak_lewat += 1
            if info["status_induk"] == "BELUM":
                alasan_anak = f"induk `{info['kode_induk']}` belum diputuskan (dan tidak ikut dicentang)"
            else:
                alasan_anak = f"induk `{info['kode_induk']}` berstatus {info['status_induk']}"
            ringkasan_anak.append(f"DILEWATI `{b[1]}`: {alasan_anak}")
    else:
        n_anak_lewat = len(antrean_anak)

    return {
        "n_ok": n_ok,
        "jumlah_anak_ikut": jumlah_anak_ikut,
        "ringkasan_set": ringkasan_set,
        "ringkasan_anak": ringkasan_anak,
        "n_anak_lewat": n_anak_lewat,
        "dibatalkan_di_tengah": dibatalkan_di_tengah,
    }


def batalkan_semua_keputusan(riwayat, callback_progress=None, event_batal=None):
    total_alias_terhapus, total_var_terhapus, n_selesai = 0, 0, 0
    dibatalkan_di_tengah = False
    for i, r in enumerate(riwayat):
        if event_batal is not None and event_batal.is_set():
            dibatalkan_di_tengah = True
            break
        terhapus, var_terhapus = undo_keputusan(r[0])
        total_alias_terhapus += terhapus
        total_var_terhapus += var_terhapus
        n_selesai += 1
        if callback_progress is not None:
            callback_progress(i + 1, len(riwayat), r[2] if len(r) > 2 else None)
    return {
        "n_selesai": n_selesai,
        "total": len(riwayat),
        "total_alias_terhapus": total_alias_terhapus,
        "total_var_terhapus": total_var_terhapus,
        "dibatalkan_di_tengah": dibatalkan_di_tengah,
    }


def setujui_bulk_evaluasi_entitas_lokal(kelompok_lokal, callback_progress=None, event_batal=None):
    jumlah_disimpan = 0
    n_kelompok_selesai = 0
    dibatalkan_di_tengah = False
    total = len(kelompok_lokal)
    for i, k in enumerate(kelompok_lokal):
        if event_batal is not None and event_batal.is_set():
            dibatalkan_di_tengah = True
            break
        for id_survei, _nama_survei, id_antrian, _kode in k["anggota"]:
            simpan_keputusan(id_antrian, id_survei, "SELESAI", k["nama_calon"], "evaluasi_entitas_lokal_borongan")
            jumlah_disimpan += 1
        n_kelompok_selesai += 1
        if callback_progress is not None:
            callback_progress(i + 1, total, k["nama_calon"])
    return {
        "jumlah_disimpan": jumlah_disimpan,
        "n_kelompok_selesai": n_kelompok_selesai,
        "total_kelompok": total,
        "dibatalkan_di_tengah": dibatalkan_di_tengah,
    }
