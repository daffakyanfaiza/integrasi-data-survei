"""Titik masuk aplikasi.  Jalankan dengan: streamlit run app.py"""
import os

import streamlit as st

from app_lib import konteks
from app_lib.ui_theme import inject_custom_css, status_job_global

st.set_page_config(page_title="Integrasi Data Survei", page_icon=":material/join_inner:", layout="wide")

# Pada demo publik, tiap pengunjung bekerja di folder sementaranya sendiri. Harus diatur sebelum
# halaman mana pun menyentuh database.
if konteks.mode_demo():
    if "_dir_demo" not in st.session_state:
        st.session_state["_dir_demo"] = konteks.buat_dir_demo()
    konteks.atur_dir_data(st.session_state["_dir_demo"])

inject_custom_css()
st.logo(os.path.join(konteks.ROOT, "docs", "logo.svg"), size="large",
        icon_image=os.path.join(konteks.ROOT, "docs", "logo_ikon.svg"))  # tanpa tulisan, tampil saat menu tertutup

halaman = {
    "": [
        st.Page("pages_app/1_beranda.py", title="Beranda", icon=":material/home:", default=True),
        st.Page("pages_app/11_tentang.py", title="Cara kerja & akurasi", icon=":material/lightbulb:"),
    ],
    "Alur kerja": [
        st.Page("pages_app/2_upload_proses.py", title="Upload & proses", icon=":material/upload_file:"),
        st.Page("pages_app/3_review_pencocokan.py", title="Review Pencocokan", icon=":material/checklist:"),
        st.Page("pages_app/8_evaluasi_entitas.py", title="Evaluasi Entitas", icon=":material/category:"),
        st.Page("pages_app/7_decode_data.py", title="Decode Data", icon=":material/table_view:"),
        st.Page("pages_app/12_saran_tertulis.py", title="Saran tertulis", icon=":material/forum:"),
    ],
    "Kelola": [
        st.Page("pages_app/4_kelola_variabel.py", title="Kelola variabel", icon=":material/database:"),
        st.Page("pages_app/9_kelola_survei.py", title="Kelola survei", icon=":material/folder_managed:"),
        st.Page("pages_app/5_cek_kesehatan.py", title="Pemeriksaan data", icon=":material/fact_check:"),
    ],
    "Lainnya": [
        st.Page("pages_app/10_asisten_bantuan.py", title="Asisten bantuan", icon=":material/support_agent:"),
        st.Page("pages_app/6_setelan.py", title="Setelan", icon=":material/settings:"),
    ],
}
# st.navigation() harus dipanggil sebelum status_job_global(), karena tombol di dalamnya memakai
# st.switch_page() yang hanya mengenali halaman yang sudah terdaftar pada run yang sama.
pg = st.navigation(halaman)

with st.sidebar:
    status_job_global()
    if konteks.mode_demo():
        st.caption(":material/science: Demo publik. Data Anda terpisah dari pengunjung lain dan akan dihapus. Jangan unggah data asli.")

pg.run()
