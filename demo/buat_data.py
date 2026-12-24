"""Buat berkas survei fiktif di demo/data/ dan contoh wording di contoh_format/.

    python -m demo.buat_data
"""
import csv
import os
import random

import openpyxl
import pandas as pd
import pyreadstat

from demo.bank_soal import SURVEI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "demo", "data")
DIR_FORMAT = os.path.join(ROOT, "contoh_format")
with open(os.path.join(ROOT, "demo", "saran", "kolam.txt"), encoding="utf-8") as f:
    KOLAM_SARAN = [b.strip() for b in f if b.strip()]
LAINNYA = ["Parkir liar", "Lampu jalan mati", "Trotoar rusak", "Kabel menjuntai"]


def _saran(r):
    """Satu jawaban terbuka: isi yang sama ditulis dengan gaya berbeda, sebagian santai, sebagian kosong."""
    if r.random() < 0.25:
        return ""
    t = r.choice(KOLAM_SARAN)
    if len(t.split()) > 2:
        t = r.choice(["", "", "", "tolong ", "mohon ", "kalau bisa ", "sebaiknya "]) + t + r.choice(["", "", "", " ya", ", terima kasih", " secepatnya"])
    if r.random() < 0.3:
        t = t.replace("tidak", "ga").replace("sudah", "udah").replace("sekali", "bgt").replace("jangan", "jgn")
    return t if r.random() < 0.3 else t[0].upper() + t[1:]


def _nilai(jenis, i, r):
    if isinstance(jenis, dict):
        kode = list(jenis)
        bobot = [1, 2, 4, 2, 1, 1][:len(kode)]
        return None if r.random() < 0.03 else r.choices(kode, bobot)[0]
    return {
        "nomor": lambda: 1000 + i, "nama": lambda: f"Responden {i + 1:03d}", "hp": lambda: f"0800-0000-{i + 1:04d}",
        "usia": lambda: r.randint(17, 75), "bobot": lambda: round(r.uniform(0.6, 1.5), 3),
        "saran": lambda: _saran(r),
        "teks": lambda: r.choice(LAINNYA) if r.random() < 0.1 else "",
    }[jenis]()


def buat():
    os.makedirs(DIR, exist_ok=True)
    os.makedirs(DIR_FORMAT, exist_ok=True)
    for s in SURVEI:
        r = random.Random(s["singkat"])
        data = {kode: [_nilai(jenis, i, r) for i in range(s["n"])] for kode, _, _, jenis in s["soal"]}
        label = [teks for _, _, teks, _ in s["soal"]]
        path = os.path.join(DIR, s["file"])
        if path.endswith(".sav"):
            # SPSS memang memotong label pada 256 karakter; itu sebabnya ada berkas wording.
            pyreadstat.write_sav(pd.DataFrame(data), path, column_labels=[t[:256] for t in label],
                                 variable_value_labels={k: j for k, _, _, j in s["soal"] if isinstance(j, dict)})
        else:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(list(data))
            ws.append(label)
            pilihan = {k: j for k, _, _, j in s["soal"] if isinstance(j, dict)}
            for i in range(s["n"]):
                ws.append([pilihan.get(k, {}).get(v[i], v[i]) for k, v in data.items()])
            wb.save(path)
    soal_b = next(s for s in SURVEI if s["kunci"] == "B")["soal"]
    with open(os.path.join(DIR_FORMAT, "wording_survei_B.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Kode Kolom", "Bunyi Pertanyaan"])
        w.writerows((k, t) for k, _, t, _ in soal_b)
    wb = openpyxl.Workbook()
    wb.active.title = "Wording"
    wb.active.append(["VAR", "WORDING"])
    for k, _, t, _ in soal_b:
        wb.active.append([k, t])
    wb.save(os.path.join(DIR_FORMAT, "wording_survei_B.xlsx"))
    wb = openpyxl.Workbook()
    for baris in (["Q1", "Q2", "Q3"], ["Jenis kelamin", "Berapa usia Anda?", "Seberapa puas Anda dengan biaya angkutan umum?"],
                  ["Perempuan", 34, "Puas"], ["Laki-laki", 51, "Tidak puas"]):
        wb.active.append(baris)
    wb.save(os.path.join(DIR_FORMAT, "survei_minimal.xlsx"))


if __name__ == "__main__":
    buat()
    print(f"Selesai: {len(SURVEI)} survei fiktif di {DIR}")
