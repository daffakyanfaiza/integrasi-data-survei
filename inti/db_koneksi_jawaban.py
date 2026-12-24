"""Koneksi ke database jawaban responden, sengaja dipisah dari kamus variabel."""
from inti.db_koneksi import buka_koneksi_jawaban as buka_koneksi

__all__ = ["buka_koneksi"]
