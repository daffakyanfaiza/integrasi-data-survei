"""Preferensi tampilan, disimpan di folder data pengguna."""
import json
import os

from app_lib import konteks


def _path():
    return os.path.join(konteks.dir_data(), "preferensi.json")


def muat_preferensi():
    try:
        with open(_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def simpan_preferensi_key(kunci, nilai):
    data = {**muat_preferensi(), kunci: nilai}
    with open(_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
