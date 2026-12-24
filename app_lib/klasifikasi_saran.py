"""Kelompokkan jawaban terbuka (saran, keluhan, alasan) ke dalam kategori.

TF-IDF kata dan potongan huruf + regresi logistik. Potongan huruf membuat model tahan salah ketik dan
ejaan santai ("antriannya", "telat bgt"). Model linear dipilih karena bobotnya bisa dibaca: tiap tebakan
bisa dijelaskan lewat kata yang menentukannya.
"""
import csv
import os
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, make_pipeline

from app_lib import konteks
from app_lib.asisten_bantuan import akar_kata

BERKAS_LATIH = os.path.join(konteks.ROOT, "demo", "saran", "latih.csv")
MIN_PER_KATEGORI = 5

_SANTAI = {
    "ga": "tidak", "gak": "tidak", "ngga": "tidak", "nggak": "tidak", "enggak": "tidak", "tdk": "tidak", "tak": "tidak", "blm": "belum",
    "udah": "sudah", "udh": "sudah", "sdh": "sudah", "bgt": "banget", "sampe": "sampai", "yg": "yang", "utk": "untuk",
    "dgn": "dengan", "jgn": "jangan", "krn": "karena", "tlg": "tolong", "aja": "saja", "kalo": "kalau", "makasih": "terima kasih",
    "tau": "tahu", "bis": "bus", "bisnya": "busnya", "supir": "sopir", "antri": "antre", "antrian": "antrean",
}

# Basa-basi yang bisa menempel di saran tentang apa pun
_BASA_BASI = set("tolong mohon harap sebaiknya kalau bisa supaya agar dong ya sih deh lah kok saja".split())


def normalkan(teks):
    kata = [_SANTAI.get(k, k) for k in re.findall(r"[a-z0-9]+", str(teks).lower())]
    kata = [k for k in kata if k not in _BASA_BASI] or kata
    return " ".join(akar_kata(w) for k in kata for w in k.split()) or "kosong"


def buat_model(c=10.0):
    fitur = FeatureUnion([
        ("kata", TfidfVectorizer(preprocessor=normalkan, token_pattern=r"\S+", ngram_range=(1, 2), sublinear_tf=True)),
        ("huruf", TfidfVectorizer(preprocessor=normalkan, analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
    ])
    return make_pipeline(fitur, LogisticRegression(C=c, class_weight="balanced", max_iter=2000))


def baca_contoh(path=BERKAS_LATIH):
    with open(path, newline="", encoding="utf-8") as f:
        return [(b["teks"], b["kategori"]) for b in csv.DictReader(f)]


def path_koreksi():
    return os.path.join(konteks.dir_data(), "koreksi_saran.csv")


def baca_koreksi():
    return baca_contoh(path_koreksi()) if os.path.exists(path_koreksi()) else []


def simpan_koreksi(pasangan):
    """Koreksi terbaru untuk teks yang sama menggantikan yang lama."""
    gabung = {**dict(baca_koreksi()), **dict(pasangan)}
    with open(path_koreksi(), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["teks", "kategori"])
        w.writerows(gabung.items())
    return len(gabung)


def periksa_contoh(contoh):
    """Kembalikan pesan bila contoh berlabel belum cukup untuk melatih, atau None."""
    jumlah = {}
    for _, k in contoh:
        jumlah[k] = jumlah.get(k, 0) + 1
    if len(jumlah) < 2:
        return "Perlu minimal dua kategori."
    kurang = [k for k, n in jumlah.items() if n < MIN_PER_KATEGORI]
    if kurang:
        return f"Tiap kategori perlu minimal {MIN_PER_KATEGORI} contoh. Yang masih kurang: {', '.join(sorted(kurang))}."
    return None


def _batas(benar, yakin, sasaran):
    """Batas keyakinan terendah yang membuat tebakan di atasnya tepat minimal sebesar sasaran."""
    urut = np.argsort(-yakin)
    tepat = np.cumsum(benar[urut]) / np.arange(1, len(urut) + 1)
    lolos = np.flatnonzero(tepat >= sasaran)
    return float(yakin[urut[lolos[-1]]]) if len(lolos) else 1.0


def latih(contoh, sasaran=0.9):
    """-> dict berisi model, batas keyakinan, dan ketepatan silang (tiap contoh dinilai model yang tidak pernah melihatnya)."""
    x, y = [t for t, _ in contoh], np.array([k for _, k in contoh])
    lipat = StratifiedKFold(5, shuffle=True, random_state=0)
    peluang = cross_val_predict(buat_model(), x, y, cv=lipat, method="predict_proba")
    kelas = np.unique(y)
    benar = kelas[peluang.argmax(1)] == y
    return {"model": buat_model().fit(x, y), "batas": _batas(benar, peluang.max(1), sasaran),
            "ketepatan_silang": float(benar.mean()), "jumlah": len(y), "kategori": list(kelas)}


def tebak(hasil_latih, teks):
    """-> daftar dict: kategori, keyakinan, kategori kedua, dan apakah perlu diperiksa manusia."""
    model = hasil_latih["model"]
    peluang, kelas = model.predict_proba(list(teks)), model.classes_
    urut = np.argsort(-peluang, axis=1)
    return [{"kategori": str(kelas[u[0]]), "keyakinan": float(p[u[0]]), "kedua": str(kelas[u[1]]),
             "periksa": bool(p[u[0]] < hasil_latih["batas"])} for p, u in zip(peluang, urut)]


def kata_penentu(hasil_latih, teks, kategori, n=3):
    """Kata di dalam teks (ditulis seperti aslinya) yang paling mendorong model ke kategori itu."""
    fitur, lr = hasil_latih["model"][0], hasil_latih["model"][1]
    kosakata = fitur.transformer_list[0][1].vocabulary_
    i = list(lr.classes_).index(kategori)
    bobot = lr.coef_[i] if len(lr.classes_) > 2 else lr.coef_[0] * (1 if i else -1)
    nilai = {}
    for asli in re.findall(r"[a-z0-9]+", str(teks).lower()):
        for dasar in normalkan(asli).split():
            if dasar in kosakata and bobot[kosakata[dasar]] > 0:
                nilai[asli] = max(nilai.get(asli, 0), bobot[kosakata[dasar]])
    return sorted(nilai, key=nilai.get, reverse=True)[:n]


def kolom_jawaban_terbuka(conn):
    """Variabel di database jawaban yang isinya kalimat, bukan pilihan: [(nama_variabel, jumlah_isian)]."""
    return conn.execute(
        """SELECT nama_variabel, COUNT(*) FROM jawaban_responden j
           WHERE NOT EXISTS (SELECT 1 FROM skala_variabel s WHERE s.nama_variabel = j.nama_variabel)
           GROUP BY nama_variabel HAVING AVG(nilai_decode LIKE '% %') >= 0.4 ORDER BY COUNT(*) DESC""").fetchall()
