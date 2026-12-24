"""Alur pencocokan satu survei ke kamus variabel (master).

    berkas -> jenis kolom -> sisihkan PII, evaluasi entitas, set, duplikat
           -> bandingkan sisanya ke master -> beri status -> antrian review

Hasilnya berupa daftar tebakan. Tidak ada yang masuk ke kamus sebelum disetujui manusia.
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from inti import algoritma_pencocokan_variabel as cw
from inti import aturan_pencocokan
from inti import db_koneksi
from app_lib.mesin_entitas import adalah_evaluasi_entitas

AMBANG_LABEL_TERPOTONG = 240  # SPSS memotong label pada 256 karakter


class ProsesDibatalkan(Exception):
    """Pengguna menekan Batalkan sebelum hasil ditulis."""


@dataclass
class Konfigurasi:
    path_file: str
    kata_diabaikan: list = field(default_factory=list)      # nama daerah, instansi, atau merek
    kode_bukan_pii: list = field(default_factory=list)      # koreksi peninjau
    kode_bukan_entitas: list = field(default_factory=list)  # koreksi peninjau
    wording: dict = field(default_factory=dict)             # {kode: teks pertanyaan lengkap}
    callback_progress: Optional[Callable] = None
    event_batal: Any = None


def ambil_master():
    """Kamus variabel sebagai [(nama_variabel, teks pembanding, kode_asli)], satu baris per teks unik."""
    conn = db_koneksi.buka_koneksi()
    try:
        variabel = conn.execute("SELECT id_variabel, nama_variabel FROM master_variabel").fetchall()
        alias = conn.execute("SELECT id_variabel, label_asli_ternormalisasi, kode_asli, label_asli_mentah, id_survei FROM alias_variabel").fetchall()
        dikecualikan = set(conn.execute("SELECT id_survei, kode_asli FROM pengecualian_entitas").fetchall())
    finally:
        conn.close()
    per_variabel, variabel_entitas = defaultdict(dict), set()
    for id_v, label, kode, mentah, id_survei in alias:
        # Evaluasi entitas dicocokkan lewat namanya di halaman sendiri, jadi bukan pembanding pertanyaan biasa.
        if (id_survei, kode) not in dikecualikan and adalah_evaluasi_entitas(mentah):
            variabel_entitas.add(id_v)
        elif label:
            per_variabel[id_v].setdefault(label, kode)
    hasil = []
    for id_v, nama in variabel:
        if per_variabel[id_v]:
            hasil.extend((nama, label, kode) for label, kode in per_variabel[id_v].items())
        elif id_v not in variabel_entitas:
            hasil.append((nama, nama.lower().replace("_", " "), ""))
    return hasil


def ambil_semua_nama():
    """Semua nama variabel, termasuk entitas, supaya nama usulan tidak bentrok."""
    conn = db_koneksi.buka_koneksi()
    try:
        return {r[0] for r in conn.execute("SELECT nama_variabel FROM master_variabel")}
    finally:
        conn.close()


def cari_lanjutan_dari_induk(nama_induk):
    """Variabel yang letaknya tepat setelah nama_induk, di survei mana pun -> [(nama, teks)]."""
    conn = db_koneksi.buka_koneksi()
    try:
        return conn.execute(
            """SELECT DISTINCT mv2.nama_variabel, lanjut.label_asli_ternormalisasi
               FROM master_variabel mv
               JOIN alias_variabel induk ON induk.id_variabel = mv.id_variabel
               JOIN alias_variabel lanjut ON lanjut.id_survei = induk.id_survei
                    AND lanjut.urutan_dalam_survei = induk.urutan_dalam_survei + 1
               JOIN master_variabel mv2 ON mv2.id_variabel = lanjut.id_variabel
               WHERE mv.nama_variabel = ?""", (nama_induk,)).fetchall()
    finally:
        conn.close()


def hitung_pasangan(subs_baru, master_list, lapor=None):
    """Skor semua pasangan kolom baru x master yang mencapai ambang review, dari yang tertinggi."""
    ambang = aturan_pencocokan.aktif().ambang_review
    master = [(nama, label, cw.deteksi_topik_langsung(label), cw.siapkan_teks_skor(label)) for nama, label, _ in master_list]
    pasangan = []
    for i, (kode, _label, _, bersih) in enumerate(subs_baru):
        if lapor:
            lapor(i + 1, len(subs_baru), kode)
        topik, teks = cw.deteksi_topik_langsung(bersih), cw.siapkan_teks_skor(bersih)
        for nama, label_master, topik_master, teks_master in master:
            if cw.bentrok_topik(topik, topik_master):
                continue
            # Skor SequenceMatcher tidak mungkin melebihi 2*min/total, jadi pasangan yang panjangnya
            # terlalu jauh berbeda dilewati, kecuali yang satu termuat utuh di yang lain.
            total = len(teks) + len(teks_master)
            if not total:
                continue
            pendek, panjang = sorted((teks, teks_master), key=len)
            if 2 * len(pendek) / total < ambang and pendek not in panjang:
                continue
            skor = cw.skor_kemiripan(teks, teks_master)
            if skor >= ambang:
                pasangan.append((min(skor, 1.0), kode, nama, label_master))
    pasangan.sort(key=lambda x: -x[0])
    return pasangan


def cocokkan_ke_master(subs_baru, master_list, kode_seksi_berisiko=(), kode_dari_wording=(), lapor=None):
    """Pasangkan tiap kolom dengan paling banyak satu variabel, mendahulukan skor tertinggi."""
    a = aturan_pencocokan.aktif()
    pasangan = hitung_pasangan(subs_baru, master_list, lapor)

    skor_sempurna = defaultdict(list)
    for skor, kode, nama, _ in pasangan:
        if skor >= 1.0 and nama not in skor_sempurna[kode]:
            skor_sempurna[kode].append(nama)
    ganda = {k: n for k, n in skor_sempurna.items() if len({re.sub(r"_SET_\d+$", "", x) for x in n}) > 1}

    terpilih, variabel_terpakai = {}, set()
    for skor, kode, nama, label_master in pasangan:
        if kode not in terpilih and nama not in variabel_terpakai:
            terpilih[kode] = (skor, nama, label_master)
            variabel_terpakai.add(nama)

    hasil = []
    for kode, label, _, bersih in subs_baru:
        skor, nama, label_master = terpilih.get(kode, (0.0, "", ""))
        skor = round(skor, 3)
        catatan = "[WORDING_LENGKAP] " if kode in kode_dari_wording else ""
        if kode in ganda:
            catatan = (f"PERHATIAN: skor 1.0 ke lebih dari satu variabel ({', '.join(ganda[kode])}). "
                       "Wajib diperiksa manual. Bila keduanya memang pertanyaan berbeda, pisahkan lewat Kelola Variabel.")
        status = "MATCH_KE_EXISTING" if skor >= a.ambang_cocok else "REVIEW" if skor >= a.ambang_review else "KANDIDAT_BARU"
        if status == "MATCH_KE_EXISTING" and kode in kode_seksi_berisiko and not cw.deteksi_topik_langsung(bersih):
            status = "REVIEW"
            catatan = ("PERHATIAN: skor tinggi, tetapi kalimat ini tidak menyebut topiknya sendiri, sedangkan bagian "
                       "kuesioner ini membahas topik tertentu. Wajib diperiksa manual.")
        hasil.append({"kode": kode, "label": label, "bersih": bersih, "variabel_existing": nama,
                      "label_existing": label_master, "skor": skor, "status": status, "catatan": catatan})
    return hasil


def pastikan_nama_kandidat_baru_unik(hasil, nama_existing_set):
    """Beri nama usulan yang unik untuk kolom baru; nama kembar dibedakan dengan kata pembedanya."""
    idx_baru = [i for i, h in enumerate(hasil) if h["status"] == "KANDIDAT_BARU"]
    idx_review = [i for i, h in enumerate(hasil) if h["status"] == "REVIEW"]
    idx_semua = idx_baru + idx_review

    nama_dasar_ke_idx = {}
    for i in idx_semua:
        nama_dasar = cw.buat_nama_variabel_dari_label(hasil[i]["bersih"])
        nama_dasar_ke_idx.setdefault(nama_dasar, []).append(i)

    def simpan_nama(i, nama):
        if hasil[i]["status"] == "KANDIDAT_BARU":
            hasil[i]["nama_final"] = nama
        else:
            hasil[i]["nama_jika_beda"] = nama

    for nama_dasar, daftar_idx in nama_dasar_ke_idx.items():
        label_list = [hasil[i]["bersih"] for i in daftar_idx]

        if len(set(label_list)) <= 1:
            for i in daftar_idx:
                simpan_nama(i, nama_dasar)
        else:
            sub_grup = {}
            for i in daftar_idx:
                fam = cw.ekstrak_kode_family(hasil[i]["kode"])
                sub_grup.setdefault(fam, []).append(i)

            for fam, idx_sub in sub_grup.items():
                label_sub = [hasil[i]["bersih"] for i in idx_sub]
                if len(set(label_sub)) <= 1:
                    for i in idx_sub:
                        simpan_nama(i, nama_dasar)
                    continue

                kelompok_kerja = [(idx_sub, nama_dasar)]
                hasil_final_sub = {}
                for _ in range(4):
                    kelompok_berikutnya = []
                    for anggota_idx, nama_basis in kelompok_kerja:
                        label_anggota = [hasil[i]["bersih"] for i in anggota_idx]
                        pembeda_list = cw.temukan_kata_pembeda_grup(label_anggota)
                        nama_sementara = []
                        for i, pembeda in zip(anggota_idx, pembeda_list):
                            if pembeda:
                                akhiran = '_'.join(pembeda[:2]).upper()
                                nama_baru = f"{nama_basis}_{akhiran}"[:70]
                            else:
                                nama_baru = nama_basis
                            nama_sementara.append(nama_baru)
                        hitung_pakai = {}
                        for i, nb in zip(anggota_idx, nama_sementara):
                            hitung_pakai.setdefault(nb, []).append(i)
                        for nb, idx_grup in hitung_pakai.items():
                            if len(idx_grup) == 1:
                                hasil_final_sub[idx_grup[0]] = nb
                            else:
                                kelompok_berikutnya.append((idx_grup, nb))
                    kelompok_kerja = kelompok_berikutnya
                    if not kelompok_kerja:
                        break
                for anggota_idx, nama_basis in kelompok_kerja:
                    for urutan, i in enumerate(anggota_idx, start=1):
                        hasil_final_sub[i] = nama_basis if urutan == 1 else f"{nama_basis}_{urutan}"
                for i, nf in hasil_final_sub.items():
                    simpan_nama(i, nf)


    for nama_dasar, daftar_idx in nama_dasar_ke_idx.items():
        if len(daftar_idx) < 2:
            continue
        nama_ke_idx = {}
        for i in daftar_idx:
            nama = hasil[i].get("nama_final") if hasil[i]["status"] == "KANDIDAT_BARU" else hasil[i].get("nama_jika_beda")
            if nama:
                nama_ke_idx.setdefault(nama, []).append(i)
        for nama, idx_bentrok in nama_ke_idx.items():
            if len(idx_bentrok) <= 1:
                continue
            label_bentrok = [hasil[i]["bersih"] for i in idx_bentrok]
            pembeda_list = cw.temukan_kata_pembeda_grup(label_bentrok)
            nama_sementara = []
            for pembeda in pembeda_list:
                if pembeda:
                    akhiran = '_'.join(pembeda[:2]).upper()
                    nama_sementara.append(f"{nama}_{akhiran}"[:70])
                else:
                    nama_sementara.append(nama)
            hitung_final = {}
            for i, nb in zip(idx_bentrok, nama_sementara):
                hitung_final.setdefault(nb, []).append(i)
            for nb, idx_grup2 in hitung_final.items():
                for urutan, i in enumerate(idx_grup2, start=1):
                    simpan_nama(i, nb if urutan == 1 else f"{nb}_{urutan}")


    for i in idx_baru:
        nama_final = hasil[i].get("nama_final", "")
        if nama_final in nama_existing_set:
            hasil[i]["status"] = "REVIEW"
            hasil[i]["nama_final"] = ""
            hasil[i]["catatan"] = f"Nama usulan '{nama_final}' sama persis dengan variabel yang sudah ada. Periksa manual, mungkin sebenarnya cocok."
    for i in idx_review:
        nama_jika_beda = hasil[i].get("nama_jika_beda", "")
        if nama_jika_beda in nama_existing_set:
            hasil[i]["nama_jika_beda"] = ""


def _baca_baris(cfg):
    """Baca berkas -> [(kode, label, jenis, label_bersih)] dan himpunan kode yang memakai wording."""
    kode_list, label_list = cw.baca_header_universal(cfg.path_file)
    dari_wording = {k for k in kode_list if k in cfg.wording}
    label_list = [cfg.wording.get(k, l) for k, l in zip(kode_list, label_list)]
    bukan_pii = set(cfg.kode_bukan_pii)
    rows = []
    for k, l in zip(kode_list, label_list):
        jenis = cw.klasifikasi_kolom(k, l)
        rows.append((k, l, "SUBSTANTIVE" if jenis == "PII" and k in bukan_pii else jenis,
                     cw.bersihkan_label(k, l, cfg.kata_diabaikan)))
    # Item pendek dalam satu tabel (B_4_A, B_4_B) meminjam kalimat induknya (B_4) bila ada di berkas.
    bersih = {r[0]: r[3] for r in rows}
    hasil = []
    for k, l, jenis, b in rows:
        fam = cw.ekstrak_kode_family(k)
        hasil.append((k, l, jenis, f"{bersih[fam]} {b}" if fam in bersih and len(b.split()) <= 5 else b))
    return hasil, dari_wording


def _peringatan_kehilangan_induk(rows):
    """Kelompok kode yang labelnya sangat pendek dan tidak punya kalimat induk di berkas."""
    semua, kelompok = {r[0] for r in rows}, defaultdict(list)
    for r in rows:
        fam = cw.ekstrak_kode_family(r[0])
        if fam:
            kelompok[fam].append(r)
    return {
        r[0]: (f"PERINGATAN: kelompok {fam} kemungkinan kehilangan kalimat induk. "
               "Lengkapi lewat berkas wording bila teksnya ada di kuesioner.")
        for fam, anggota in kelompok.items()
        if len(anggota) > 1 and fam not in semua and sum(len(r[3].split()) for r in anggota) / len(anggota) <= 5
        for r in anggota
    }


def _cocokkan_set(set_list, master_list):
    """Kelompok kolom pilihan ganda (Q8_1..Q8_5) dibandingkan sebagai satu kesatuan."""
    baris = [(s["basis"], s["label_wakil"], "SUBSTANTIVE", s["bersih_wakil"]) for s in set_list]
    per_basis = {h["kode"]: h for h in cocokkan_ke_master(baris, master_list)}
    return [{**per_basis[s["basis"]], "kode": f'{s["basis"]}_1..{s["jumlah_slot"]}',
             "label": f'{s["label_wakil"]}  [SET, {s["jumlah_slot"]} slot]', "status": "REVIEW_SET", "catatan": ""}
            for s in set_list]


def _sambungkan_lanjutan(hasil, rows):
    """Pertanyaan "Jika ya, ..." hanya bermakna bersama pertanyaan sebelumnya."""
    a = aturan_pencocokan.aktif()
    urutan = [r[0] for r in rows]
    per_kode = {h["kode"]: h for h in hasil}
    for h in hasil:
        if h["status"] != "KANDIDAT_BARU" or not cw.adalah_lanjutan_kondisional(h["bersih"]):
            continue
        sebelumnya = [per_kode[k] for k in urutan[:urutan.index(h["kode"])] if k in per_kode]
        if not sebelumnya:
            continue
        induk = sebelumnya[-1]
        cocok = induk["status"] == "MATCH_KE_EXISTING"
        nama_induk = induk["variabel_existing"] if cocok else induk.get("nama_final")
        if not nama_induk:
            continue
        if cocok:
            skor, nama = max(((cw.skor_kemiripan_aman_topik(h["bersih"], teks or ""), n)
                              for n, teks in cari_lanjutan_dari_induk(nama_induk)), default=(0.0, None))
            if skor >= a.ambang_review:
                h.update(status="MATCH_KE_EXISTING" if skor >= a.ambang_cocok else "REVIEW",
                         variabel_existing=nama, skor=round(skor, 3))
                continue
        h.update(variabel_existing=nama_induk, nama_final=f"{nama_induk}_LANJUTAN")


def _sambungkan_lainnya(rows_ln, hasil, kode_entitas, nama_ada):
    """Kolom isian "Lainnya, sebutkan" (akhiran LN) mengikuti nama induknya."""
    nama_induk = {h["kode"]: h["variabel_existing"] if h["status"] == "MATCH_KE_EXISTING" else h.get("nama_final", "")
                  for h in hasil}
    keluar = []
    for kode, label, _, _ in rows_ln:
        induk = cw.ekstrak_kode_induk(kode)
        dasar = {"kode": kode, "label": label, "bersih": "", "variabel_existing": "", "skor": 0.0, "nama_final": ""}
        if induk in kode_entitas:
            keluar.append({**dasar, "status": "EVALUASI_ENTITAS"})
            continue
        nama = nama_induk.get(induk, "")
        anak = f"{nama}_LAINNYA" if nama else ""
        if anak and anak in nama_ada:
            keluar.append({**dasar, "status": "MATCH_KE_EXISTING", "variabel_existing": anak, "skor": 1.0,
                           "nama_final": anak, "catatan": f"Mengikuti induk {induk} yang cocok ke {nama}."})
        else:
            keluar.append({**dasar, "status": "KANDIDAT_BARU", "variabel_existing": nama, "nama_final": anak,
                           "catatan": f"Isian lainnya dari {induk}." if nama else ""})
    return keluar


def jalankan_pipeline(cfg):
    """Proses satu berkas dan kembalikan daftar tebakan untuk antrian review."""
    def lapor(i, total, kode):
        if cfg.event_batal is not None and cfg.event_batal.is_set():
            raise ProsesDibatalkan()
        if cfg.callback_progress is not None:
            cfg.callback_progress(i, total, kode)

    rows, dari_wording = _baca_baris(cfg)
    peringatan = _peringatan_kehilangan_induk(rows)
    pii = [r for r in rows if r[2] == "PII"]
    subs = [r for r in rows if r[2] == "SUBSTANTIVE"]
    rows_ln = [r for r in subs if cw.ekstrak_kode_induk(r[0])]
    subs = [r for r in subs if not cw.ekstrak_kode_induk(r[0])]

    bukan_entitas = set(cfg.kode_bukan_entitas)
    entitas = [r for r in subs if r[0] not in bukan_entitas and adalah_evaluasi_entitas(r[1])]
    kode_entitas = {r[0] for r in entitas}
    subs, set_list = cw.deteksi_multiselect_set([r for r in subs if r[0] not in kode_entitas])

    tag_section = cw.bangun_tag_section(subs)
    asli = {r[0]: r for r in subs}
    unik, duplikat = cw.deteksi_kemungkinan_pengerucutan(cw.tempelkan_tag_section(subs, tag_section))
    kode_unik = {r[0] for r in unik}
    subs = [r for r in subs if r[0] in kode_unik]

    master_list = ambil_master()
    nama_ada = ambil_semua_nama()
    berisiko = {r[0] for r in subs if cw.ekstrak_section(r[0]) in tag_section}
    hasil = cocokkan_ke_master(subs, master_list, berisiko, dari_wording, lapor)
    pastikan_nama_kandidat_baru_unik(hasil, nama_ada)
    _sambungkan_lanjutan(hasil, rows)

    semua = hasil + _sambungkan_lainnya(rows_ln, hasil, kode_entitas, nama_ada) + _cocokkan_set(set_list, master_list)
    semua += [{"kode": r[0], "label": r[1], "skor": 0.0, "status": "EVALUASI_ENTITAS"} for r in entitas]
    semua += [{"kode": r[0], "label": r[1], "skor": 0.0, "status": "PII_TERDETEKSI",
               "catatan": "Terdeteksi sebagai data pribadi. Periksa manual; bila keliru, tandai bukan PII."} for r in pii]
    for r, mirip in duplikat:
        label = asli[r[0]][1]
        catatan = ("PERHATIAN: label ini mendekati batas 256 karakter SPSS. Bagian yang membedakannya mungkin terpotong, "
                   "sehingga tampak sama padahal berbeda. Lengkapi lewat berkas wording sebelum menghapusnya."
                   if len(label or "") >= AMBANG_LABEL_TERPOTONG else "")
        semua.append({"kode": r[0], "label": f"{label}  [mirip dengan kode: {mirip}]", "skor": 0.0,
                      "status": "REVIEW_DUPLIKAT", "catatan": catatan})

    posisi = {r[0]: i for i, r in enumerate(rows)}
    posisi.update({f'{s["basis"]}_1..{s["jumlah_slot"]}': posisi[s["kode_wakil"]] for s in set_list})
    for h in semua:
        h["urutan"] = posisi[h["kode"]]
        if h["kode"] in peringatan:
            h["catatan"] = "; ".join(x for x in (h.get("catatan"), peringatan[h["kode"]]) if x)
    return sorted(semua, key=lambda h: h["urutan"])
