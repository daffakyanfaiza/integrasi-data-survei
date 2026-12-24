"""Bandingkan beberapa cara mengelompokkan saran tertulis.

    python -m evaluasi.ukur_saran            # cetak
    python -m evaluasi.ukur_saran --simpan   # tulis juga evaluasi/hasil_saran.json

Model dipilih dari ketepatan silang pada data latih. Data uji (demo/saran/uji.csv) ditulis terpisah dengan bahasa yang
lebih santai, dan hanya dipakai untuk melaporkan hasil.
"""
import json
import os
import sys

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

from app_lib import klasifikasi_saran as ks

UJI = os.path.join(os.path.dirname(ks.BERKAS_LATIH), "uji.csv")
KATA_KUNCI = {
    "Waktu dan antrean": "lama antre cepat lambat tunggu telat jadwal", "Biaya": "biaya tarif mahal harga bayar iuran pungutan ongkos",
    "Sikap petugas": "petugas pegawai ramah sopan", "Fasilitas dan infrastruktur": "jalan lampu halte bangun tambah rusak",
    "Kebersihan dan lingkungan": "sampah kotor bau banjir sungai bersih", "Keamanan dan ketertiban": "aman pencuri maling patroli liar",
    "Informasi dan layanan digital": "aplikasi informasi online situs sosialisasi", "Ekonomi dan bantuan sosial": "kerja bantuan bansos modal usaha",
}


def tebak_kata_kunci(teks):
    t = teks.lower()
    skor = {k: sum(w in t for w in v.split()) for k, v in KATA_KUNCI.items()}
    terbaik = max(skor, key=skor.get)
    return terbaik if skor[terbaik] else "Tidak ada saran"


def main():
    latih, uji = ks.baca_contoh(), ks.baca_contoh(UJI)
    x, y = [t for t, _ in latih], [k for _, k in latih]
    xu, yu = [t for t, _ in uji], [k for _, k in uji]
    lipat = StratifiedKFold(5, shuffle=True, random_state=0)
    kata = dict(preprocessor=ks.normalkan, token_pattern=r"\S+")
    calon = {
        "Kategori terbanyak": DummyClassifier(),
        "Naive Bayes (kata)": make_pipeline(TfidfVectorizer(**kata), MultinomialNB(alpha=0.1)),
        "Regresi logistik (kata)": make_pipeline(TfidfVectorizer(**kata), ks.LogisticRegression(C=10, class_weight="balanced", max_iter=2000)),
        "Regresi logistik (kata + potongan huruf)": ks.buat_model(),
    }
    tabel = {}
    for nama, m in calon.items():
        silang = cross_val_score(m, x, y, cv=lipat).mean()
        t = m.fit(x, y).predict(xu)
        tabel[nama] = {"silang": round(float(silang), 3), "uji": round(accuracy_score(yu, t), 3), "f1_uji": round(f1_score(yu, t, average="macro"), 3)}
    aturan = [tebak_kata_kunci(t) for t in xu]
    tabel["Daftar kata kunci"] = {"silang": round(accuracy_score(y, [tebak_kata_kunci(t) for t in x]), 3), "uji": round(accuracy_score(yu, aturan), 3),
                                  "f1_uji": round(f1_score(yu, aturan, average="macro"), 3)}
    h = ks.latih(latih)
    t = ks.tebak(h, xu)
    benar = np.array([a["kategori"] == b for a, b in zip(t, yu)])
    yakin = np.array([not a["periksa"] for a in t])
    hasil = {"jumlah_latih": len(x), "jumlah_uji": len(xu), "tabel": tabel, "batas": round(h["batas"], 3),
             "uji_yakin": int(yakin.sum()), "uji_yakin_benar": int((benar & yakin).sum()), "uji_ragu_benar": int((benar & ~yakin).sum()),
             "salah": [(a, b, c["kategori"], round(c["keyakinan"], 2)) for a, b, c in zip(xu, yu, t) if b != c["kategori"]]}
    for nama, v in tabel.items():
        print(f"{nama:45s} silang {v['silang']:.0%}  uji {v['uji']:.0%}  F1 {v['f1_uji']:.2f}")
    print({k: v for k, v in hasil.items() if k not in ("tabel", "salah")})
    for s in hasil["salah"]:
        print("  salah:", s)
    if "--simpan" in sys.argv:
        with open(os.path.join(os.path.dirname(__file__), "hasil_saran.json"), "w", encoding="utf-8") as f:
            json.dump(hasil, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
