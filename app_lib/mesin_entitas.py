"""Evaluasi entitas: pertanyaan yang sama ditanyakan untuk banyak nama.

Contoh: "Seberapa puas Anda dengan layanan Puskesmas Melati?" lalu "... layanan Bus Kota?".
Teksnya hampir kembar, jadi pencocokan teks biasa akan mencampurnya. Di sini kalimat dipecah
menjadi JENIS pertanyaan (KEPUASAN) dan ENTITAS (PUSKESMAS MELATI), lalu digabung lintas survei
berdasarkan keduanya.

Polanya berasal dari bagian ``evaluasi_entitas`` pada berkas aturan. Entitas bisa berupa layanan,
merek, produk, atau instansi, tergantung bidang surveinya.
"""
import bisect
import re
from collections import defaultdict

from inti import aturan_pencocokan

POLA_LN_SUFFIX = re.compile(r"(?i)^(.+?)LN\d*$")


def ekstrak_info_entitas(label):
    """{'entitas', 'jenis', 'sifat'} dari pola pertama yang cocok, atau None."""
    teks = re.sub(r"\s+", " ", label or "").strip()
    teks = re.sub(r"^[A-Za-z]+[-_]?\d+(?:[-_]\w+)*[.:]\s*", "", teks)
    for pola, jenis in aturan_pencocokan.aktif().evaluasi_entitas:
        m = pola.search(teks)
        if not m:
            continue
        grup = m.groupdict()
        entitas = re.sub(r"\s+", " ", grup["entitas"]).strip(" ?.,").upper()
        if 2 <= len(entitas) <= 60:
            return {"entitas": entitas, "jenis": jenis, "sifat": (grup.get("sifat") or "").strip(" ?.,").upper() or None}
    return None


def adalah_evaluasi_entitas(label):
    return ekstrak_info_entitas(label) is not None


def _jadi_nama(teks):
    return re.sub(r"[^A-Z0-9]+", "_", (teks or "").upper()).strip("_")


def nama_variabel_entitas(jenis, entitas, sifat=None):
    return "_".join(x for x in (jenis, _jadi_nama(sifat), _jadi_nama(entitas)) if x)


def kelompokkan_baris_entitas(baris_antrian):
    """[(id_survei, nama_survei, id_antrian, kode, label, urutan)] -> (kelompok, gagal)."""
    per_kelompok, anak, gagal = defaultdict(list), [], []
    urutan_kode = {(b[0], b[3]): b[5] for b in baris_antrian}
    for b in baris_antrian:
        id_survei, nama_survei, id_antrian, kode, label, _urutan = b
        info = ekstrak_info_entitas(label)
        if info:
            per_kelompok[(id_survei, info["entitas"], info["jenis"], info["sifat"])].append(b[:4])
        elif POLA_LN_SUFFIX.match(kode or ""):
            anak.append(b)
        else:
            gagal.append((id_survei, nama_survei, id_antrian, kode, label))

    kelompok, induk_di = [], defaultdict(list)
    for (id_survei, entitas, jenis, sifat), anggota in per_kelompok.items():
        dasar = nama_variabel_entitas(jenis, entitas, sifat)
        for i, satu in enumerate(anggota):
            k = {"nama_calon": dasar if i == 0 else f"{dasar}_ULANG" + (f"_{i + 1}" if i > 1 else ""),
                 "entitas": entitas, "jenis": jenis, "sifat": sifat, "id_survei": id_survei, "anggota": [satu],
                 "turunan": None, "duplikat_dalam_survei": len(anggota) > 1}
            kelompok.append(k)
            if urutan_kode.get((id_survei, satu[3])) is not None:
                induk_di[id_survei].append((urutan_kode[(id_survei, satu[3])], len(kelompok) - 1))
    for daftar in induk_di.values():
        daftar.sort()

    # Isian "Lainnya, sebutkan" menempel ke evaluasi terdekat sebelumnya.
    for id_survei, nama_survei, id_antrian, kode, label, urutan in anak:
        posisi = bisect.bisect_left(induk_di[id_survei], (urutan or 0, -1)) - 1
        if posisi < 0:
            gagal.append((id_survei, nama_survei, id_antrian, kode, label))
            continue
        induk = kelompok[induk_di[id_survei][posisi][1]]
        kelompok.append({**induk, "nama_calon": f"{induk['nama_calon']}_LAINNYA", "turunan": "LAINNYA",
                         "anggota": [(id_survei, nama_survei, id_antrian, kode)], "duplikat_dalam_survei": False})

    muncul_di = defaultdict(set)
    for k in kelompok:
        muncul_di[(k["entitas"], k["jenis"], k["sifat"], k["turunan"])].add(k["id_survei"])
    for k in kelompok:
        k["jumlah_survei"] = len(muncul_di[(k["entitas"], k["jenis"], k["sifat"], k["turunan"])])
    return kelompok, gagal
