"""Mesin pencocokan: membersihkan label, mengenali jenis kolom, dan mengukur kemiripan.

Dua gagasan utamanya:

1. **Kemiripan teks saja tidak cukup.** "Seberapa puas Anda dengan biaya angkutan?" dan
   "... dengan ketepatan waktu angkutan?" hampir identik hurufnya, tetapi pertanyaannya berbeda.
   Karena itu ada *pengaman topik*: bila dua kalimat menyebut topik berbeda pada kelompok yang
   sama, skornya dipaksa 0.
2. **Aturannya dapat diganti.** Topik, sinonim, dan pola entitas dibaca dari berkas aturan
   (lihat ``aturan_pencocokan.py``), bukan ditulis di sini.
"""
import csv
import os
import re
from difflib import SequenceMatcher

from inti import aturan_pencocokan

POLA_KODE_BOBOT = re.compile(r'^(bobot|weight)', re.I)
KATA_TANDA_PERTANYAAN = ("apakah", "dalam", "seandainya", "bagaimana", "jika", "menurut", "siapa", "berapa", "seberapa")
PLACEHOLDER = re.compile(r'~~~[^~]*~~~')


# ---------------------------------------------------------------- membaca berkas

def baca_tabel(path):
    """Baca berkas survei apa pun -> (kode, label, DataFrame, value_labels).

    .sav  : kode dan label diambil dari metadata SPSS.
    .xlsx : baris 1 kode kolom, baris 2 teks pertanyaan, sisanya jawaban.
    .csv  : susunannya sama dengan .xlsx.
    """
    import pandas as pd
    ext = os.path.splitext(path)[1].lower()
    if ext == '.sav':
        import pyreadstat
        df, meta = pyreadstat.read_sav(path)
        kode = list(meta.column_names)
        return kode, [meta.column_names_to_labels.get(k) or "" for k in kode], df, meta.variable_value_labels
    kode, label, isi = _baca_polos(path, ext)
    return kode, label, pd.DataFrame(isi, columns=kode), {}


def _baca_polos(path, ext, hanya_header=False):
    if ext in ('.xlsx', '.xlsm'):
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            baris = []
            for i, b in enumerate(wb[wb.sheetnames[0]].iter_rows(values_only=True)):
                baris.append(b)
                if hanya_header and i == 1:
                    break
        finally:
            wb.close()
    elif ext == '.csv':
        with open(path, newline='', encoding='utf-8-sig') as f:
            baris = list(csv.reader(f))
    else:
        raise ValueError(f"Format '{ext}' belum didukung. Pakai .sav, .xlsx, atau .csv.")
    if not baris or not any(baris[0]):
        raise ValueError("Berkas kosong, atau baris pertamanya tidak berisi kode kolom.")
    lebar = max(i for i, k in enumerate(baris[0]) if k not in (None, "")) + 1
    kode = [str(k) if k not in (None, "") else f"KOLOM_{i + 1}" for i, k in enumerate(baris[0][:lebar])]

    def rapikan(b):
        b = list(b[:lebar])
        return [None if v == "" else v for v in b + [None] * (lebar - len(b))]

    label = [str(x) if x is not None else "" for x in rapikan(baris[1])] if len(baris) > 1 else [""] * lebar
    return kode, label, [rapikan(b) for b in baris[2:]]


def baca_header_universal(path):
    """Hanya kode dan label kolom, tanpa memuat jawaban."""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.sav':
        import pyreadstat
        _, meta = pyreadstat.read_sav(path, metadataonly=True)
        kode = list(meta.column_names)
        return kode, [meta.column_names_to_labels.get(k) or "" for k in kode]
    kode, label, _ = _baca_polos(path, ext, hanya_header=True)
    return kode, label


# ---------------------------------------------------------------- jenis kolom dan label

def klasifikasi_kolom(kode, label=""):
    """SUBSTANTIVE (pertanyaan), PII (data pribadi), DERIVED_WEIGHT (turunan), atau PARADATA."""
    a = aturan_pencocokan.aktif()
    if POLA_KODE_BOBOT.match(kode):
        return "SUBSTANTIVE"
    label_bersih = re.sub(r"^" + re.escape(kode) + r"[.:]?\s*", "", label or "").strip()
    if not label_bersih:
        return "PARADATA"
    kecil = re.sub(r"\s+", " ", label_bersih).lower()
    seperti_pertanyaan = "?" in kecil or kecil.split()[0] in KATA_TANDA_PERTANYAAN
    if any(re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", kecil) for k in a.kata_kunci_pii) and not seperti_pertanyaan:
        return "PII"
    if any(kode.startswith(p) for p in a.awalan_turunan):
        return "DERIVED_WEIGHT"
    if any(kode.startswith(p) for p in a.awalan_paradata):
        return "PARADATA"
    return "SUBSTANTIVE"


def bersihkan_label(kode, label, kata_diabaikan=()):
    """Buang kode di depan, placeholder, dan nama yang diabaikan; seragamkan spasi dan huruf."""
    teks = re.sub(r"^" + re.escape(kode) + r"[.:]?\s*", "", label or "")
    teks = re.sub(r"^[a-zA-Z]+[-_]\d+(?:[-_]\w+)*[.:]\s*", "", teks)
    teks = re.sub(r"^tunjukkan\s+kartu(?:\s+bantu)?(?:\s+[a-zA-Z]+[-_]?\d+)?\s*[.:]?\s*", "", teks, flags=re.I)
    teks = PLACEHOLDER.sub("", teks)
    for nama in kata_diabaikan:
        teks = re.sub(r"(?<!\w)" + re.escape(nama) + r"(?!\w)", "", teks, flags=re.I)
    teks = re.sub(r"\s+([?.,!])", r"\1", re.sub(r"\s+", " ", teks)).lower().strip()
    if not teks and POLA_KODE_BOBOT.match(kode):
        teks = _kode_jadi_teks_terbaca(kode).lower()
    return teks


def buat_nama_variabel_dari_label(label_bersih):
    buang = {'apa', 'apakah', 'bagaimana', 'seandainya', 'menurut', 'jika', 'ibu', 'bapak', 'dalam', 'anda', 'saudara', 'seberapa',
             'dengan', 'yang', 'di', 'ke', 'pada', 'ini', 'tentang', 'soal'}
    kata = [k for k in re.findall(r'[a-zA-Z]+', label_bersih) if k.lower() not in buang]
    nama = '_'.join(kata[:4]).upper() or "VAR_TANPA_NAMA"
    topik = deteksi_topik_langsung(label_bersih)
    tag = [t for kel in aturan_pencocokan.aktif().kelompok_ikut_nama for t in sorted(topik.get(kel, ())) if t not in nama]
    return '_'.join([nama] + tag)


# ---------------------------------------------------------------- topik dan skor

def deteksi_topik_langsung(label_bersih):
    hasil = {}
    for pola, tag, kelompok in aturan_pencocokan.aktif().topik:
        if pola.search(label_bersih):
            hasil.setdefault(kelompok, set()).add(tag)
    return hasil


def bentrok_topik(topik1, topik2):
    """Kelompok pertama yang bertentangan -> (kelompok, tag_hanya_di_1, tag_hanya_di_2), atau None.

    Bertentangan berarti KEDUA teks punya tag yang tidak dimiliki lawannya. Bila hanya satu sisi
    yang lebih rinci, itu belum cukup alasan untuk memblokir.
    """
    for kelompok in sorted(set(topik1) & set(topik2)):
        hanya1, hanya2 = topik1[kelompok] - topik2[kelompok], topik2[kelompok] - topik1[kelompok]
        if hanya1 and hanya2:
            return kelompok, hanya1, hanya2
    return None


def _tag_bentrok(bersih1, bersih2):
    return bentrok_topik(deteksi_topik_langsung(bersih1), deteksi_topik_langsung(bersih2))


def _cuplikan_sekitar_tag(teks, tags, lebar=70):
    for pola, tag, _ in aturan_pencocokan.aktif().topik:
        if tag in tags:
            m = pola.search(teks)
            if m:
                a, b = max(0, m.start() - lebar), min(len(teks), m.end() + lebar)
                return ("..." if a > 0 else "") + teks[a:b] + ("..." if b < len(teks) else "")
    return teks[:140]


def siapkan_teks_skor(teks):
    """Teks yang benar-benar dibandingkan: tanpa kurung penutup, sinonim diseragamkan."""
    teks = _buang_kurung_akhir_buat_skor(teks)
    for pola, ganti in aturan_pencocokan.aktif().sinonim:
        teks = pola.sub(ganti, teks)
    return re.sub(r"\s+", " ", teks).strip()


def skor_kemiripan_aman_topik(bersih1, bersih2):
    if _tag_bentrok(bersih1, bersih2):
        return 0.0
    return skor_kemiripan(siapkan_teks_skor(bersih1), siapkan_teks_skor(bersih2))


STOPWORDS_ID = {
    "yang", "dan", "di", "ke", "dari", "akan", "pada", "ini", "itu", "dengan", "untuk", "ada", "apakah", "ibu", "bapak",
    "anda", "saudara", "sama", "atau", "jika", "bila", "adalah", "juga", "saja", "para", "oleh", "secara", "seperti",
    "bagi", "dalam", "sebagai", "tersebut", "dapat", "bisa", "tidak", "sudah", "belum", "masih", "sangat", "lebih",
    "paling", "antara", "terhadap", "sendiri", "berikut", "mana", "siapa", "apa", "bagaimana", "seberapa", "kapan",
    "sekarang", "nya",
}


def _pecah_kata_bermakna(teks):
    return set(re.findall(r"[a-z0-9]+", teks.lower())) - STOPWORDS_ID


def skor_kemiripan_kata_tanpa_urutan(bersih1, bersih2):
    """Pembanding kedua: irisan kata (Jaccard), untuk kalimat yang susunannya dibolak-balik."""
    if _tag_bentrok(bersih1, bersih2):
        return 0.0
    kata1, kata2 = _pecah_kata_bermakna(siapkan_teks_skor(bersih1)), _pecah_kata_bermakna(siapkan_teks_skor(bersih2))
    return len(kata1 & kata2) / len(kata1 | kata2) if kata1 and kata2 else 0.0


def bangun_tag_section(rows_biasa):
    """Section (huruf depan kode) yang memuat topik penentu, mis. section yang membahas satu produk."""
    a = aturan_pencocokan.aktif()
    hasil = {}
    for r in sorted(rows_biasa, key=lambda r: r[0]):
        section = ekstrak_section(r[0])
        if section in hasil:
            continue
        for pola, tag, kelompok in a.topik:
            if kelompok in a.kelompok_penentu_section and pola.search(r[3]):
                hasil[section] = tag
                break
    return hasil


def tempelkan_tag_section(rows_biasa, section_ke_tag):
    def tempel(r):
        tag = section_ke_tag.get(ekstrak_section(r[0]))
        return (r[0], r[1], r[2], f"[{tag}] {r[3]}" if tag else r[3])
    return [tempel(r) for r in rows_biasa]


# ---------------------------------------------------------------- struktur kode kolom

def _kode_jadi_teks_terbaca(kode):
    teks = re.sub(r'(?<!^)(?=[A-Z])', ' ', kode)
    teks = re.sub(r'(?<=[a-zA-Z])(?=\d)', ' ', teks)
    return re.sub(r'\s+', ' ', teks).strip()


def ekstrak_kode_induk(kode):
    m = re.match(r'(?i)^(.+?)LN\d*$', kode)
    if not m:
        return None
    induk = m.group(1).rstrip('_-')
    return induk if induk else None


def ekstrak_basis_multiselect(kode):
    m = re.match(r'^(.+?)_?(\d+)$', kode)
    if not m:
        return None
    return m.group(1)


POLA_LANJUTAN_KONDISIONAL = re.compile(r'^\(?\s*jika\s+(ada|tahu|ya\b)', re.IGNORECASE)


def adalah_lanjutan_kondisional(label_bersih):
    return bool(POLA_LANJUTAN_KONDISIONAL.match(label_bersih))


POLA_KURUNG_AKHIR = re.compile(r'\s*[\(\[\{][^()\[\]{}]*[\)\]\}]\s*$')


def _buang_kurung_akhir_buat_skor(teks):
    sebelumnya = None
    while sebelumnya != teks:
        sebelumnya = teks
        teks = POLA_KURUNG_AKHIR.sub('', teks)
    return teks.strip()


def jelaskan_bentrok_topik(bersih1, bersih2):
    hasil = _tag_bentrok(bersih1, bersih2)
    if not hasil:
        return None
    kelompok, h1, h2 = hasil
    return f"kelompok '{kelompok}': teks 1 menyebut {sorted(h1)}, teks 2 menyebut {sorted(h2)}"


def kelompokkan_bentrok_topik(semua_alias):
    per_variabel = {}
    for id_v, nama_v, id_s, kode, label in semua_alias:
        per_variabel.setdefault((id_v, nama_v), []).append((id_s, kode, label))

    kelompok = {}
    for (id_v, nama_v), anggota in per_variabel.items():
        if len(anggota) < 2:
            continue
        jumlah_per_survei = {}
        for id_s, _, _ in anggota:
            jumlah_per_survei[id_s] = jumlah_per_survei.get(id_s, 0) + 1
        if any(j > 1 for j in jumlah_per_survei.values()):
            continue
        for i in range(len(anggota)):
            for j in range(i + 1, len(anggota)):
                if anggota[i][0] == anggota[j][0]:
                    continue
                l1, l2 = anggota[i][2] or "", anggota[j][2] or ""
                if skor_kemiripan_aman_topik(l1, l2) == 0.0:
                    alasan = jelaskan_bentrok_topik(l1, l2) or "skor 0 bukan karena pengaman topik, periksa manual"
                    dasar = re.sub(r"_SET_\d+$", "", nama_v)
                    kunci = (dasar, anggota[i][0], anggota[j][0], alasan)
                    tb = _tag_bentrok(l1, l2)
                    c1 = _cuplikan_sekitar_tag(l1, tb[1]) if tb else l1[:140]
                    c2 = _cuplikan_sekitar_tag(l2, tb[2]) if tb else l2[:140]
                    kelompok.setdefault(kunci, []).append((anggota[i][1], anggota[j][1], c1, c2))

    hasil = []
    for (dasar, s1, s2, alasan), daftar in kelompok.items():
        k1a, k2a, l1, l2 = daftar[0]
        if len(daftar) > 1:
            rentang = f"{k1a}..{daftar[-1][0]} vs {k2a}..{daftar[-1][1]}"
        else:
            rentang = f"{k1a} vs {k2a}"
        hasil.append(
            f"'{dasar}': {len(daftar)} pasangan ({rentang}; survei {s1} vs {s2}), {alasan}. "
            f"Potongan teks 1 (di sekitar kata pemicu): \"{l1}\" | teks 2: \"{l2}\""
        )
    return hasil


def ekstrak_section(kode):
    m = re.match(r'^([A-Za-z]+)', kode)
    return m.group(1) if m else kode


def normalisasi_ketat(bersih):
    t = re.sub(r'\s+', ' ', bersih).strip()
    t = re.sub(r'[.?!]+$', '', t)
    return t


def deteksi_kemungkinan_pengerucutan(rows_biasa):
    def kunci_urut(r):
        m = re.search(r'(\d+)', r[0])
        return (r[0][:1], int(m.group(1)) if m else 0)

    rows_urut = sorted(rows_biasa, key=kunci_urut)

    rows_sisa = []
    kandidat_duplikat = []
    label_tersimpan = []
    for r in rows_urut:
        teks_ketat = normalisasi_ketat(r[3])
        mirip_dengan = None
        for tk, kd in label_tersimpan:
            if teks_ketat == tk:
                mirip_dengan = kd
                break
        if mirip_dengan:
            kandidat_duplikat.append((r, mirip_dengan))
        else:
            rows_sisa.append(r)
            label_tersimpan.append((teks_ketat, r[0]))

    return rows_sisa, kandidat_duplikat


def _panjang_bagian_beda(label1, label2):
    """Jumlah kata yang tersisa di label terpendek setelah awalan dan akhiran yang sama dibuang."""
    a, b = label1.split(), label2.split()
    while a and b and a[0] == b[0]:
        a, b = a[1:], b[1:]
    while a and b and a[-1] == b[-1]:
        a, b = a[:-1], b[:-1]
    return min(len(a), len(b))


def deteksi_multiselect_set(rows_biasa):
    """Kelompok Q8_1, Q8_2, ... yang menampung beberapa jawaban untuk satu pertanyaan.

    Labelnya harus nyaris kembar DAN hanya berbeda sedikit kata ("Jawaban 1", "Jawaban 2"). Tanpa syarat
    kedua, butir skala dengan pengantar panjang yang sama akan keliru dianggap satu pertanyaan.
    """
    kelompok = {}
    for r in rows_biasa:
        kode, label, kategori, bersih = r
        basis = ekstrak_basis_multiselect(kode)
        if basis:
            kelompok.setdefault(basis, []).append(r)

    kode_masuk_set = set()
    daftar_set = []
    for basis, anggota in kelompok.items():
        if len(anggota) < 2:
            continue

        label_bersih_list = [a[3] for a in anggota]
        mirip_semua = all(
            SequenceMatcher(None, label_bersih_list[0], lb).ratio() > 0.85
            and _panjang_bagian_beda(label_bersih_list[0], lb) <= 2
            for lb in label_bersih_list[1:]
        )
        if mirip_semua:
            anggota_urut = sorted(anggota, key=lambda a: a[0])
            wakil = anggota_urut[0]
            daftar_set.append({
                "basis": basis,
                "kode_wakil": wakil[0],
                "label_wakil": wakil[1],
                "bersih_wakil": wakil[3],
                "jumlah_slot": len(anggota),
            })
            kode_masuk_set.update(a[0] for a in anggota)

    rows_sisa = [r for r in rows_biasa if r[0] not in kode_masuk_set]
    return rows_sisa, daftar_set


KATA_BUANG_PEMBEDA = {
    'apa', 'apakah', 'bagaimana', 'seandainya', 'menurut', 'jika', 'bila',
    'ibu', 'bapak', 'dalam', 'yang', 'akan', 'ini', 'itu', 'di', 'ke', 'dari',
    'dengan', 'pada', 'atau', 'dan', 'untuk', 'oleh', 'adalah', 'sebagai',
}


def temukan_kata_pembeda_grup(daftar_label_bersih):
    daftar_kata_urut = [
        [k for k in re.findall(r'[a-zA-Z]+', lb.lower()) if k not in KATA_BUANG_PEMBEDA]
        for lb in daftar_label_bersih
    ]
    daftar_kata_set = [set(k) for k in daftar_kata_urut]
    kata_umum = set.intersection(*daftar_kata_set) if daftar_kata_set else set()

    hasil = []
    for kata_urut in daftar_kata_urut:
        pembeda = []
        for k in kata_urut:
            if k not in kata_umum and k not in pembeda:
                pembeda.append(k)
        hasil.append(pembeda)
    return hasil


def ekstrak_kode_family(kode):
    m = re.match(r'^([A-Za-z]+_\d+)_[A-Za-z]$', kode)
    return m.group(1) if m else None


def skor_kemiripan(bersih1, bersih2):
    skor_biasa = SequenceMatcher(None, bersih1, bersih2, autojunk=False).ratio()

    pendek, panjang = (bersih1, bersih2) if len(bersih1) <= len(bersih2) else (bersih2, bersih1)
    jumlah_kata_pendek = len(pendek.split())
    if len(pendek) >= 8 and jumlah_kata_pendek >= 4 and pendek in panjang:
        skor_biasa = max(skor_biasa, 0.85)

    return skor_biasa
