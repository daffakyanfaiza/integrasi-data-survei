"""Koneksi ke database kamus variabel (``database_survei.db``).

Bawaannya SQLite biasa. Bila ada berkas ``db_key.txt`` di folder data dan pustaka
``sqlcipher3`` terpasang, database dibuat dan dibuka dalam keadaan terenkripsi (SQLCipher).
"""
import os
import sqlite3

from app_lib import konteks
from inti.skema import SKEMA_JAWABAN, SKEMA_SURVEI

_sudah_disiapkan = set()


def _kunci():
    path = os.path.join(konteks.dir_data(), "db_key.txt")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        kunci = f.read().strip()
    if not kunci:
        raise ValueError("db_key.txt ada tetapi kosong. Isi dengan sandi database, atau hapus berkasnya.")
    return kunci


def buka(nama_file, skema):
    path = os.path.join(konteks.dir_data(), nama_file)
    kunci = _kunci()
    if kunci:
        try:
            from sqlcipher3 import dbapi2 as modul
        except ImportError as e:
            raise RuntimeError(
                "db_key.txt ditemukan, tetapi pustaka enkripsi belum terpasang. "
                "Jalankan: pip install -r requirements-enkripsi.txt"
            ) from e
    else:
        modul = sqlite3
    baru = not os.path.exists(path)
    conn = modul.connect(path, check_same_thread=False, timeout=30)
    if kunci:
        conn.execute("PRAGMA key = '" + kunci.replace("'", "''") + "'")
    try:
        conn.execute("SELECT count(*) FROM sqlite_master")
    except Exception as e:
        conn.close()
        raise ValueError(f"{nama_file} tidak dapat dibuka: sandi salah, atau database ini dibuat dengan mode lain.") from e
    conn.execute("PRAGMA synchronous = NORMAL")
    if baru or path not in _sudah_disiapkan:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(skema)
        conn.commit()
        _sudah_disiapkan.add(path)
    return conn


def buka_koneksi():
    return buka("database_survei.db", SKEMA_SURVEI)


def buka_koneksi_jawaban():
    return buka("database_jawaban.db", SKEMA_JAWABAN)
