"""Ukur akurasi pencocokan otomatis terhadap kunci jawaban, sekaligus sumbangan tiap komponen.

    python -m evaluasi.ukur            # cetak tabel
    python -m evaluasi.ukur --simpan   # tulis juga evaluasi/hasil.json

Untuk tiap survei baru, kamus berisi survei lain yang lebih dulu ada. Sebuah tebakan otomatis
(skor >= ambang) benar bila konsepnya sama dengan konsep variabel yang dipasangkan.

* presisi : dari yang dicocokkan otomatis, berapa yang benar. Kesalahan di sini mencampur data.
* cakupan : dari yang seharusnya punya pasangan, berapa yang tertangkap otomatis.
* tertolong: cakupan bila yang masuk antrean review dengan pasangan benar ikut dihitung.
"""
import dataclasses
import json
import os
import sys
from unittest import mock

from inti import algoritma_pencocokan_variabel as cw
from inti import aturan_pencocokan
from app_lib.mesin_entitas import adalah_evaluasi_entitas
from inti.cocokkan_survei_ke_master import cocokkan_ke_master
from demo.bank_soal import SURVEI
from evaluasi.bank_uji import SURVEI_E

LEWATI = ("pii_", "e_", "kanal_", "bobot", "nomor_kuesioner")


def _baris(soal, abaikan=()):
    keluar = []
    for kode, konsep, teks, *_ in soal:
        if konsep.startswith(LEWATI) or konsep.endswith("_ln") or adalah_evaluasi_entitas(teks):
            continue
        bersih = cw.bersihkan_label(kode, teks, abaikan)
        if not cw.adalah_lanjutan_kondisional(bersih):
            keluar.append((kode, konsep, teks, bersih))
    return keluar


SET_SETEL = [_baris(s["soal"], s["abaikan"]) for s in SURVEI]
SET_UJI = _baris(SURVEI_E)


def nilai(baru, kamus, aturan):
    """Hitungan mentah untuk satu survei terhadap kamus [(konsep, teks)]."""
    with mock.patch.object(aturan_pencocokan, "aktif", return_value=aturan):
        hasil = cocokkan_ke_master([(k, t, "SUBSTANTIVE", b) for k, _, t, b in baru], [(c, t, "") for c, t in kamus])
    kunci = {k: c for k, c, _, _ in baru}
    ada = {c for c, _ in kamus}
    h = {"otomatis": 0, "benar": 0, "seharusnya": sum(c in ada for c in kunci.values()), "review_benar": 0, "salah": []}
    for r in hasil:
        tepat = kunci[r["kode"]] == r["variabel_existing"]
        if r["status"] == "MATCH_KE_EXISTING":
            h["otomatis"] += 1
            h["benar"] += tepat
            if not tepat:
                h["salah"].append((r["label"], r["label_existing"], r["skor"]))
        elif r["status"] == "REVIEW":
            h["review_benar"] += tepat
    return h


def ringkas(daftar):
    j = {k: sum(h[k] for h in daftar) for k in ("otomatis", "benar", "seharusnya", "review_benar")}
    return {**j, "presisi": j["benar"] / j["otomatis"] if j["otomatis"] else 1.0,
            "cakupan": j["benar"] / j["seharusnya"], "tertolong": (j["benar"] + j["review_benar"]) / j["seharusnya"],
            "salah": [s for h in daftar for s in h["salah"]]}


def ukur(aturan):
    kamus, setel = [], []
    for i, baris in enumerate(SET_SETEL):
        if i:
            setel.append(nilai(baris, kamus, aturan))
        kamus += [(c, b) for _, c, _, b in baris]
    return ringkas(setel), ringkas([nilai(SET_UJI, kamus, aturan)])


def varian():
    a = aturan_pencocokan.muat_bawaan("layanan_publik")
    return {
        "Kemiripan teks saja": dataclasses.replace(a, topik=(), sinonim=()),
        "+ sinonim": dataclasses.replace(a, topik=()),
        "+ pengaman topik": dataclasses.replace(a, sinonim=()),
        "Lengkap": a,
    }


def main():
    hasil = {}
    for nama, aturan in varian().items():
        setel, uji = ukur(aturan)
        hasil[nama] = {"setel": setel, "uji": uji}
        for bagian, r in (("setel", setel), ("uji", uji)):
            print(f"{nama:22s} {bagian:6s} presisi {r['benar']}/{r['otomatis']} = {r['presisi']:.0%}  "
                  f"cakupan {r['benar']}/{r['seharusnya']} = {r['cakupan']:.0%}  tertolong {r['tertolong']:.0%}")
    print("\nTebakan otomatis yang salah (aturan lengkap):")
    for bagian in ("setel", "uji"):
        for baru, lama, skor in hasil["Lengkap"][bagian]["salah"]:
            print(f"  [{bagian}] {skor:.2f}  {baru!r}  <->  {lama!r}")
    if "--simpan" in sys.argv:
        with open(os.path.join(os.path.dirname(__file__), "hasil.json"), "w", encoding="utf-8") as f:
            json.dump(hasil, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
