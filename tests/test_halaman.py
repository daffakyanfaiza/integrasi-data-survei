"""Buka tiap halaman dengan database kosong dan terisi, pastikan tidak ada galat."""
import glob
import os

import pytest
from streamlit.testing.v1 import AppTest

from app_lib import konteks
from demo import muat

AKAR = konteks.ROOT
HALAMAN = sorted(os.path.relpath(p, AKAR).replace(os.sep, "/") for p in glob.glob(os.path.join(AKAR, "pages_app", "*.py")))


@pytest.fixture(params=["kosong", "terisi"])
def isi(request, tmp_path, monkeypatch):
    monkeypatch.setenv("DIR_DATA", str(tmp_path))
    monkeypatch.delenv("MODE_DEMO", raising=False)
    konteks.atur_dir_data(str(tmp_path))
    if request.param == "terisi":
        muat.muat_contoh()
    return request.param


@pytest.mark.parametrize("halaman", HALAMAN)
def test_halaman_terbuka(isi, halaman):
    at = AppTest.from_file(os.path.join(AKAR, "app.py"), default_timeout=60).run()
    at = at.switch_page(halaman).run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("isi", ["terisi"], indirect=True)
def test_semua_mode_review(isi):
    at = AppTest.from_file(os.path.join(AKAR, "app.py"), default_timeout=60).run()
    for mode in [":material/playlist_add_check: Setujui sekaligus", ":material/manage_search: Cek Evaluasi Entitas (klasifikasi)",
                 ":material/download: Export ke Excel", ":material/history: Riwayat (konfirmasi ulang / undo)",
                 ":material/inventory_2: Kelola antrian"]:
        at.session_state["_val_mode_radio_review"] = mode
        at = at.switch_page("pages_app/3_review_pencocokan.py").run()
        assert not at.exception, (mode, [e.value for e in at.exception])


@pytest.mark.parametrize("isi", ["terisi"], indirect=True)
def test_kosongkan_centang_benar_benar_kosong(isi):
    at = AppTest.from_file(os.path.join(AKAR, "app.py"), default_timeout=60).run()
    at.session_state["_val_mode_radio_review"] = ":material/playlist_add_check: Setujui sekaligus"
    at = at.switch_page("pages_app/3_review_pencocokan.py").run()
    assert any(c.value for c in at.checkbox)
    next(b for b in at.button if b.label == "Kosongkan semua centang").click().run()
    assert at.checkbox and not any(c.value for c in at.checkbox)
