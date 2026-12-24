"""Konteks kerja: di mana data disimpan dan aturan pencocokan mana yang aktif.

Aplikasi ini bisa dipakai dengan dua cara:

* **Lokal** (bawaan): satu folder ``data_lokal/`` untuk satu pengguna atau tim kecil.
* **Demo publik** (``MODE_DEMO=1``): tiap pengunjung mendapat folder sementara sendiri,
  sehingga data mereka tidak saling terlihat maupun saling menimpa.

Konteks disimpan di ``ContextVar`` supaya proses latar (thread) ikut memakai folder dan aturan
milik pengunjung yang memulainya.
"""
import os
import shutil
import tempfile
import time
from contextvars import ContextVar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AKAR_DEMO = os.path.join(tempfile.gettempdir(), "integrasi_survei_demo")
UMUR_MAKS_DEMO_DETIK = 6 * 3600

_dir_data = ContextVar("dir_data", default=None)


def mode_demo():
    """True bila aplikasi dijalankan untuk umum (variabel lingkungan atau Secrets Streamlit)."""
    nilai = os.environ.get("MODE_DEMO")
    if nilai is None:
        try:
            import streamlit as st
            nilai = st.secrets.get("MODE_DEMO", "")
        except Exception:
            nilai = ""
    return str(nilai).strip().lower() in {"1", "true", "ya", "yes"}


def dir_data():
    d = _dir_data.get() or os.environ.get("DIR_DATA") or os.path.join(ROOT, "data_lokal")
    os.makedirs(d, exist_ok=True)
    return d


def atur_dir_data(path):
    _dir_data.set(path)


def sub_dir(nama):
    d = os.path.join(dir_data(), nama)
    os.makedirs(d, exist_ok=True)
    return d


def buat_dir_demo():
    """Folder baru untuk satu pengunjung, sekaligus membuang folder pengunjung lama."""
    os.makedirs(AKAR_DEMO, exist_ok=True)
    batas = time.time() - UMUR_MAKS_DEMO_DETIK
    for nama in os.listdir(AKAR_DEMO):
        p = os.path.join(AKAR_DEMO, nama)
        try:
            terakhir = max([os.path.getmtime(p)] + [os.path.getmtime(os.path.join(p, f)) for f in os.listdir(p)])
            if terakhir < batas:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            continue
    return tempfile.mkdtemp(prefix="sesi_", dir=AKAR_DEMO)


def nama_file_aman(nama):
    """Nama file unggahan tanpa komponen folder dan karakter yang tidak lazim."""
    dasar = os.path.basename((nama or "file").replace("\\", "/"))
    return "".join(c if c.isalnum() or c in "._- " else "_" for c in dasar)[-120:] or "file"
