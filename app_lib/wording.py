"""Berkas wording: teks pertanyaan lengkap untuk label yang terpotong atau terlalu singkat.

SPSS membatasi label 256 karakter, dan banyak ekspor data hanya memuat kode kolom. Berkas wording
cukup berisi dua kolom, kode dan teks, dengan nama kolom apa pun, dalam format .xlsx, .csv, .tsv,
atau .json. Apa pun bentuk aslinya, isinya disimpan sebagai CSV baku ``kode,teks``.
"""
import csv
import io
import json
import os

NAMA_KOLOM_KODE = ("kode", "var", "variabel", "variable", "kolom", "column", "code", "name", "id")
NAMA_KOLOM_TEKS = ("wording", "teks", "pertanyaan", "question", "label", "text", "deskripsi", "description")


def baca_lembar(nama_file, isi):
    """{nama_lembar: [baris, ...]} dengan baris pertama sebagai judul kolom."""
    ext = os.path.splitext(nama_file)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(isi), read_only=True, data_only=True)
        lembar = {ws.title: [["" if v is None else str(v) for v in b] for b in ws.iter_rows(values_only=True)] for ws in wb}
        wb.close()
    elif ext in (".csv", ".tsv", ".txt"):
        teks = isi.decode("utf-8-sig", errors="replace")
        try:
            pemisah = "\t" if ext == ".tsv" else csv.Sniffer().sniff(teks[:4000], ",;\t|").delimiter
        except csv.Error:
            pemisah = ","
        lembar = {"data": list(csv.reader(io.StringIO(teks), delimiter=pemisah))}
    elif ext == ".json":
        data = json.loads(isi.decode("utf-8-sig"))
        if isinstance(data, dict):
            lembar = {"data": [["kode", "teks"]] + [[str(k), str(v)] for k, v in data.items()]}
        elif isinstance(data, list) and data and all(isinstance(d, dict) for d in data):
            judul = list(data[0])
            lembar = {"data": [judul] + [[str(d.get(j, "") or "") for j in judul] for d in data]}
        else:
            raise ValueError("JSON harus berupa {kode: teks} atau daftar objek.")
    else:
        raise ValueError(f"Format '{ext}' belum didukung. Pakai .xlsx, .csv, .tsv, atau .json.")
    lembar = {n: [b for b in baris if any(v.strip() for v in b)] for n, baris in lembar.items()}
    lembar = {n: baris for n, baris in lembar.items() if len(baris) > 1 and len(baris[0]) > 1}
    if not lembar:
        raise ValueError("Tidak ada tabel dengan minimal dua kolom dan satu baris isi.")
    return lembar


def tebak_kolom(baris, kode_survei=()):
    """(indeks kolom kode, indeks kolom teks): dari kecocokan isi lebih dulu, baru dari judulnya."""
    judul = [j.strip().lower() for j in baris[0]]
    isi = baris[1:301]
    kolom = range(len(judul))

    def ambil(b, i):
        return b[i].strip() if i < len(b) else ""

    known = set(kode_survei)
    cocok = [sum(ambil(b, i) in known for b in isi) for i in kolom]
    if known and max(cocok) > 0:
        i_kode = cocok.index(max(cocok))
    else:
        i_kode = next((judul.index(n) for n in NAMA_KOLOM_KODE if n in judul), 0)
    lain = [i for i in kolom if i != i_kode]
    i_teks = next((judul.index(n) for n in NAMA_KOLOM_TEKS if n in judul and judul.index(n) != i_kode), None)
    if i_teks is None:
        i_teks = max(lain, key=lambda i: sum(len(ambil(b, i)) for b in isi))
    return i_kode, i_teks


def jadi_peta(baris, i_kode, i_teks):
    return {b[i_kode].strip(): b[i_teks].strip() for b in baris[1:]
            if len(b) > max(i_kode, i_teks) and b[i_kode].strip() and b[i_teks].strip()}


def simpan_baku(peta, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kode", "teks"])
        w.writerows(peta.items())


def muat_wording(path):
    if not path or not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {b["kode"]: b["teks"] for b in csv.DictReader(f)}


def pilih_wording(kunci, kode_survei=()):
    """Pengunggah wording: pengguna memilih sendiri kolom kode dan kolom teksnya. Kembalikan {kode: teks}."""
    import streamlit as st
    berkas = st.file_uploader(
        "Berkas wording lengkap (opsional)", type=["xlsx", "csv", "tsv", "json"], key=f"wording_{kunci}",
        help="Untuk label yang terpotong 256 karakter di SPSS atau terlalu singkat. Isinya dua kolom: kode kolom dan "
             "teks pertanyaan. Nama kolomnya bebas. Contohnya ada di folder contoh_format/.",
    )
    if berkas is None:
        return {}
    try:
        lembar = baca_lembar(berkas.name, berkas.getvalue())
    except Exception as e:
        st.error(f"Berkas wording tidak terbaca: {e}")
        return {}
    nama = st.selectbox("Lembar", list(lembar), key=f"wording_lembar_{kunci}") if len(lembar) > 1 else next(iter(lembar))
    baris = lembar[nama]
    i_kode, i_teks = tebak_kolom(baris, kode_survei)
    opsi = list(range(len(baris[0])))

    def judul(i):
        return baris[0][i].strip() or f"Kolom {i + 1}"

    kol1, kol2 = st.columns(2)
    unik = f"{kunci}_{berkas.file_id}_{nama}"
    i_kode = kol1.selectbox("Kolom berisi kode", opsi, index=i_kode, format_func=judul, key=f"wording_kode_{unik}")
    i_teks = kol2.selectbox("Kolom berisi teks pertanyaan", opsi, index=i_teks, format_func=judul, key=f"wording_teks_{unik}")
    if i_kode == i_teks:
        st.error("Kolom kode dan kolom teks harus berbeda.")
        return {}
    peta = jadi_peta(baris, i_kode, i_teks)
    if kode_survei:
        cocok = [k for k in kode_survei if k in peta]
        (st.success if cocok else st.warning)(f"{len(cocok)} dari {len(kode_survei)} kolom survei punya teks lengkap di berkas ini.")
    else:
        st.caption(f"{len(peta)} teks pertanyaan terbaca.")
    return peta
