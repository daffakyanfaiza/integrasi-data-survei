"""Aturan pencocokan yang bisa diganti tanpa mengubah kode.

Setiap bidang survei punya istilah sendiri. Di survei layanan publik, "biaya" dan "waktu tunggu"
tidak boleh tertukar; di survei opini publik, "bupati" dan "gubernur". Pengetahuan semacam itu
disimpan sebagai berkas JSON di folder ``aturan/``. Format lengkapnya ada di ``aturan/README.md``.
"""
import json
import os
import re
from dataclasses import dataclass, field

from app_lib import konteks

DIR_ATURAN = os.path.join(konteks.ROOT, "aturan")
BAWAAN = "layanan_publik"
FILE_AKTIF = "aturan_aktif.json"


@dataclass(frozen=True)
class Aturan:
    nama: str
    deskripsi: str
    ambang_cocok: float
    ambang_review: float
    topik: tuple            # (regex, tag, kelompok)
    sinonim: tuple          # (regex, pengganti)
    evaluasi_entitas: tuple  # (regex, jenis)
    kata_kunci_pii: tuple
    awalan_turunan: tuple
    awalan_paradata: tuple
    kelompok_ikut_nama: tuple
    kelompok_penentu_section: tuple
    mentah: dict = field(repr=False, hash=False, compare=False)


def bangun(data):
    """Ubah isi JSON menjadi Aturan. Melempar ValueError dengan pesan jelas bila ada yang salah."""
    if not isinstance(data, dict) or not data.get("nama"):
        raise ValueError("Berkas aturan harus berupa objek JSON dan punya isian 'nama'.")

    def kompilasi(pola, lokasi):
        try:
            return re.compile(pola, re.IGNORECASE)
        except (re.error, TypeError) as e:
            raise ValueError(f"Pola regex tidak sah di {lokasi}: {pola!r} ({e})") from e

    topik = tuple(
        (kompilasi(pola, f"topik.{kelompok}.{tag}"), tag, kelompok)
        for kelompok, isi in data.get("topik", {}).items()
        for tag, pola in isi.items()
    )
    sinonim = tuple((kompilasi(p, "sinonim"), ganti) for p, ganti in data.get("sinonim", []))
    entitas = []
    for i, e in enumerate(data.get("evaluasi_entitas", [])):
        pola = kompilasi(e.get("pola"), f"evaluasi_entitas[{i}]")
        if "entitas" not in pola.groupindex:
            raise ValueError(f"evaluasi_entitas[{i}] harus punya grup bernama (?P<entitas>...).")
        entitas.append((pola, e["jenis"]))
    cocok, review = float(data.get("ambang_cocok", 0.8)), float(data.get("ambang_review", 0.5))
    if not 0 < review < cocok <= 1:
        raise ValueError("Ambang harus memenuhi 0 < ambang_review < ambang_cocok <= 1.")
    return Aturan(
        nama=data["nama"], deskripsi=data.get("deskripsi", ""), ambang_cocok=cocok, ambang_review=review,
        topik=topik, sinonim=sinonim, evaluasi_entitas=tuple(entitas),
        kata_kunci_pii=tuple(k.lower() for k in data.get("kata_kunci_pii", [])),
        awalan_turunan=tuple(data.get("awalan_turunan", [])), awalan_paradata=tuple(data.get("awalan_paradata", [])),
        kelompok_ikut_nama=tuple(data.get("kelompok_ikut_nama", [])),
        kelompok_penentu_section=tuple(data.get("kelompok_penentu_section", [])), mentah=data,
    )


_cache = {}


def _muat(path):
    kunci = (path, os.path.getmtime(path))
    if kunci not in _cache:
        with open(path, encoding="utf-8") as f:
            _cache[kunci] = bangun(json.load(f))
    return _cache[kunci]


def daftar_bawaan():
    return sorted(f[:-5] for f in os.listdir(DIR_ATURAN) if f.endswith(".json"))


def muat_bawaan(nama):
    return _muat(os.path.join(DIR_ATURAN, f"{nama}.json"))


def aktif():
    """Aturan milik pengguna saat ini: hasil pilihannya di halaman Setelan, atau bawaan."""
    path = os.path.join(konteks.dir_data(), FILE_AKTIF)
    return _muat(path) if os.path.exists(path) else muat_bawaan(BAWAAN)


def simpan_aktif(data):
    bangun(data)
    with open(os.path.join(konteks.dir_data(), FILE_AKTIF), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
