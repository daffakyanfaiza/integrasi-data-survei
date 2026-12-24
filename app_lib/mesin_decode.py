"""Tarik jawaban: ubah kode angka tiap responden menjadi teks, lalu simpan dalam format panjang lintas survei."""
import json
import math
import re
import sys
import os

FOLDER_APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if FOLDER_APP not in sys.path:
    sys.path.insert(0, FOLDER_APP)

from inti import algoritma_pencocokan_variabel as cw
from inti import db_koneksi
from inti import db_koneksi_jawaban

POLA_KOLOM_KUESIONER = re.compile(r"nomor\s*kuesioner", re.IGNORECASE)


def _format_nilai(v):
    if v is None:
        return None
    if isinstance(v, float):
        if math.isnan(v):
            return None
        if v.is_integer():
            return str(int(v))
        return str(v)
    s = str(v).strip()
    return s if s else None


def _cocokkan_kunci_label(value_labels_kolom, nilai_mentah_str):
    if not value_labels_kolom:
        return None
    try:
        f = float(nilai_mentah_str)
        if f in value_labels_kolom:
            return value_labels_kolom[f]
        if f.is_integer() and int(f) in value_labels_kolom:
            return value_labels_kolom[int(f)]
    except (ValueError, TypeError):
        pass
    return value_labels_kolom.get(nilai_mentah_str)


def deteksi_kolom_responden(kode_list, label_list, df):
    kandidat = None
    for kode, label in zip(kode_list, label_list):
        if POLA_KOLOM_KUESIONER.search(label or ""):
            kandidat = kode
            break

    if not kandidat:
        return None, "urutan_baris", None

    kolom = df[kandidat]
    jumlah_kosong = kolom.isna().sum()
    nilai_bersih = kolom.dropna()
    jumlah_dobel = len(nilai_bersih) - nilai_bersih.nunique()

    if jumlah_kosong == 0 and jumlah_dobel == 0:
        return kandidat, "kuesioner_asli", None

    pesan = (
        f"Kolom nomor kuesioner ('{kandidat}') ditemukan tapi datanya tidak bersih "
        f"({jumlah_kosong} kosong, {jumlah_dobel} ganda), pakai nomor urut baris sebagai gantinya."
    )
    return None, "urutan_baris", pesan


def cari_pemetaan_kolom(id_survei):
    conn = db_koneksi.buka_koneksi()
    cur = conn.cursor()
    cur.execute(
        """SELECT av.kode_asli, mv.nama_variabel FROM alias_variabel av
           JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
           WHERE av.id_survei = ?""",
        (id_survei,),
    )
    hasil = dict(cur.fetchall())
    cur.execute("SELECT kode_asli, status_deteksi, keputusan FROM antrian_review WHERE id_survei = ?", (id_survei,))
    status_antrian = {kode: (status, keputusan) for kode, status, keputusan in cur.fetchall()}
    cur.execute("SELECT file_sumber_decode, file_sumber FROM sumber_survei WHERE id_survei = ?", (id_survei,))
    r = cur.fetchone()
    conn.close()


    file_sumber = (r[0] or r[1]) if r else None
    return hasil, file_sumber, status_antrian


def status_data_decode(id_survei):
    conn = db_koneksi_jawaban.buka_koneksi()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM responden WHERE id_survei=?", (id_survei,))
    jml_responden = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM jawaban_responden WHERE id_survei=?", (id_survei,))
    jml_jawaban = cur.fetchone()[0]
    conn.close()
    return {"jumlah_responden": jml_responden, "jumlah_jawaban": jml_jawaban}


def _kosongkan(cur, id_survei):
    for tabel in ("jawaban_responden", "responden", "skala_variabel", "status_decode_survei"):
        cur.execute(f"DELETE FROM {tabel} WHERE id_survei=?", (id_survei,))


def hapus_data_decode(id_survei):
    conn = db_koneksi_jawaban.buka_koneksi()
    _kosongkan(conn.cursor(), id_survei)
    conn.commit()
    conn.close()


def decode_survei(id_survei, callback_progress=None):
    pemetaan, file_sumber, status_antrian = cari_pemetaan_kolom(id_survei)
    if not file_sumber:
        return {"error": "Survei ini belum punya file sumber tersimpan, proses/upload dulu lewat aplikasi."}
    if not os.path.exists(file_sumber):
        return {"error": f"File sumber '{file_sumber}' tidak ditemukan di lokasi itu lagi."}
    if not pemetaan:
        return {"error": "Belum ada kolom yang dapat nama variabel standar di survei ini, selesaikan pencocokannya dulu di Review Pencocokan."}

    kode_list, label_list, df, label_jawaban = cw.baca_tabel(file_sumber)

    kolom_responden, sumber_id, peringatan = deteksi_kolom_responden(kode_list, label_list, df)

    conn_j = db_koneksi_jawaban.buka_koneksi()
    cur_j = conn_j.cursor()
    # Dalam transaksi yang sama: hasil lama diganti seluruhnya, supaya variabel yang sudah berganti nama tidak tertinggal.
    _kosongkan(cur_j, id_survei)

    kolom_dipetakan_tak_ketemu = [
        (kode, nama) for kode, nama in pemetaan.items() if kode not in df.columns
    ]
    pemetaan_valid = {k: v for k, v in pemetaan.items() if k in df.columns}


    kolom_belum_dipetakan = []
    for kode in kode_list:
        if kode in pemetaan:
            continue
        if kode in status_antrian:
            status_deteksi, keputusan = status_antrian[kode]
            ket = f"{status_deteksi} ({keputusan})" if keputusan != "SELESAI" else status_deteksi
        else:
            ket = "belum pernah diproses"
        kolom_belum_dipetakan.append((kode, ket))

    jumlah_responden = 0
    jumlah_jawaban = 0
    jumlah_dilewati = 0
    skala_terkumpul = {}

    for i in range(len(df)):
        if callback_progress and i % 20 == 0:
            callback_progress(i, len(df), f"responden {i + 1}")
        if kolom_responden:
            id_responden = i + 1
            nomor_asli = _format_nilai(df[kolom_responden].iloc[i])
        else:
            id_responden = i + 1
            nomor_asli = None

        cur_j.execute(
            "INSERT OR REPLACE INTO responden (id_survei, id_responden, sumber_id, nomor_kuesioner_asli) VALUES (?, ?, ?, ?)",
            (id_survei, id_responden, sumber_id, nomor_asli),
        )
        jumlah_responden += 1

        for kode_asli, nama_variabel in pemetaan_valid.items():
            if kode_asli not in df.columns:
                continue
            nilai_mentah = _format_nilai(df[kode_asli].iloc[i])
            if nilai_mentah is None:
                jumlah_dilewati += 1
                continue

            label_kolom = label_jawaban.get(kode_asli)
            nilai_decode = _cocokkan_kunci_label(label_kolom, nilai_mentah)
            if nilai_decode is None:
                nilai_decode = nilai_mentah

            cur_j.execute(
                """INSERT OR REPLACE INTO jawaban_responden
                   (id_survei, id_responden, nama_variabel, kode_kolom_asli, nilai_mentah, nilai_decode)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (id_survei, id_responden, nama_variabel, kode_asli, nilai_mentah, str(nilai_decode)),
            )
            jumlah_jawaban += 1

            if label_kolom:
                skala_terkumpul.setdefault(nama_variabel, {}).update(
                    {str(_format_nilai(k)): v for k, v in label_kolom.items()}
                )

    for nama_variabel, pilihan in skala_terkumpul.items():
        cur_j.execute(
            "INSERT OR REPLACE INTO skala_variabel (id_survei, nama_variabel, jumlah_pilihan, daftar_pilihan) VALUES (?, ?, ?, ?)",
            (id_survei, nama_variabel, len(pilihan), json.dumps(pilihan, ensure_ascii=False)),
        )

    from datetime import datetime
    cur_j.execute(
        """INSERT OR REPLACE INTO status_decode_survei
           (id_survei, terakhir_decode, jumlah_variabel_ditarik, jumlah_baris_jawaban, jumlah_dilewati)
           VALUES (?, ?, ?, ?, ?)""",
        (id_survei, datetime.now().isoformat(timespec="seconds"), len(pemetaan_valid), jumlah_jawaban, jumlah_dilewati),
    )

    conn_j.commit()
    conn_j.close()

    return {
        "jumlah_responden": jumlah_responden,
        "jumlah_kolom_file": len(kode_list),
        "jumlah_variabel": len(pemetaan_valid),
        "jumlah_jawaban": jumlah_jawaban,
        "jumlah_dilewati_kosong": jumlah_dilewati,
        "kolom_responden": kolom_responden,
        "sumber_id": sumber_id,
        "peringatan": peringatan,
        "kolom_dipetakan_tak_ketemu": kolom_dipetakan_tak_ketemu,
        "kolom_belum_dipetakan": kolom_belum_dipetakan,
    }
