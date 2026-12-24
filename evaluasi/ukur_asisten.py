"""Seberapa sering asisten menemukan subbab yang benar.

    python -m evaluasi.ukur_asisten            # cetak
    python -m evaluasi.ukur_asisten --simpan   # tulis juga evaluasi/hasil_asisten.json

tanya_panduan.json dipakai saat memilih cara pencarian. tanya_panduan_uji.json ditulis sebelum model dibuat dan hanya
untuk melaporkan. Keduanya ditulis pembuat aplikasi, jadi hasilnya cenderung lebih baik daripada pemakaian sesungguhnya.
"""
import json
import os
import sys

from app_lib import asisten_bantuan as ab

DIR = os.path.dirname(os.path.abspath(__file__))
SOAL = {"penyetelan": "tanya_panduan.json", "uji": "tanya_panduan_uji.json"}


def nilai(pencari, berkas):
    with open(os.path.join(DIR, berkas), encoding="utf-8") as f:
        soal = json.load(f)
    ada = {ab.judul_polos(b["bagian"]) for b in pencari.bagian}
    asing = {j for _, j in soal} - ada
    if asing:
        raise ValueError(f"Subbab tidak ada di panduan: {sorted(asing)}")
    pertama = tiga = 0
    for tanya, judul in soal:
        hasil = [ab.judul_polos(b["bagian"]) for b in pencari.cari(tanya)]
        pertama += hasil[:1] == [judul]
        tiga += judul in hasil
    return {"jumlah": len(soal), "pertama": pertama, "tiga_teratas": tiga}


def main():
    bagian = ab.muat_panduan()
    cara = {"BM25 saja": ab.Pencari(bagian), "BM25 + model dari contoh pertanyaan": ab.Pencari(bagian, ab.muat_contoh_tanya())}
    hasil = {n: {s: nilai(p, b) for s, b in SOAL.items()} for n, p in cara.items()}
    for n, h in hasil.items():
        print(f"{n:38s}", "  ".join(f"{s}: pertama {v['pertama']}/{v['jumlah']}, tiga teratas {v['tiga_teratas']}/{v['jumlah']}" for s, v in h.items()))
    if "--simpan" in sys.argv:
        with open(os.path.join(DIR, "hasil_asisten.json"), "w", encoding="utf-8") as f:
            json.dump(hasil, f, indent=1)


if __name__ == "__main__":
    main()
