import json

import streamlit as st

from inti import aturan_pencocokan as ap
from app_lib import konteks
from app_lib.preferensi import muat_preferensi, simpan_preferensi_key
from app_lib.ui_theme import header_dengan_logo, inject_custom_css

inject_custom_css()
header_dengan_logo("Setelan", "Aturan pencocokan dan tampilan")

st.subheader("Aturan pencocokan")
st.write("Tiap bidang survei punya istilah sendiri. Pilih aturan yang sesuai, atau buat sendiri, tanpa mengubah kode.")
aktif = ap.aktif()
bawaan = {ap.muat_bawaan(n).nama: n for n in ap.daftar_bawaan()}

with st.container(border=True):
    st.markdown(f"**Aktif: {aktif.nama}**")
    st.caption(aktif.deskripsi)
    kol = st.columns(4)
    kol[0].metric("Kelompok topik", len({k for _, _, k in aktif.topik}))
    kol[1].metric("Topik", len(aktif.topik))
    kol[2].metric("Sinonim", len(aktif.sinonim))
    kol[3].metric("Pola entitas", len(aktif.evaluasi_entitas))
    with st.expander("Lihat isinya"):
        st.json(aktif.mentah, expanded=1)
    st.download_button("Unduh sebagai titik awal", json.dumps(aktif.mentah, ensure_ascii=False, indent=2),
                       file_name="aturan.json", mime="application/json", icon=":material/download:")

pilihan = st.selectbox("Ganti ke aturan bawaan", list(bawaan), index=list(bawaan).index(aktif.nama) if aktif.nama in bawaan else 0)
if st.button("Pakai aturan ini", disabled=pilihan == aktif.nama):
    ap.simpan_aktif(ap.muat_bawaan(bawaan[pilihan]).mentah)
    st.toast(f"Aturan '{pilihan}' aktif. Jalankan Re-scan agar antrian ikut diperbarui.")
    st.rerun()

if konteks.mode_demo():
    st.caption("Mengunggah aturan sendiri hanya tersedia bila aplikasi dijalankan di komputer sendiri.")
else:
    berkas = st.file_uploader("Atau unggah aturan sendiri (.json)", type=["json"], help="Formatnya dijelaskan di aturan/README.md.")
    if berkas is not None:
        try:
            data = json.loads(berkas.getvalue().decode("utf-8-sig"))
            calon = ap.bangun(data)
            st.success(f"Berkas sah: {calon.nama}, {len(calon.topik)} topik dan {len(calon.evaluasi_entitas)} pola entitas.")
            if st.button(f"Pakai '{calon.nama}'", type="primary"):
                ap.simpan_aktif(data)
                st.rerun()
        except (ValueError, KeyError, UnicodeDecodeError, AttributeError, TypeError) as e:
            st.error(f"Berkas aturan belum sah: {e}")

st.divider()
st.subheader("Tampilan")
if "pref_tampilkan_info" not in st.session_state:
    st.session_state["pref_tampilkan_info"] = muat_preferensi().get("pref_tampilkan_info", True)
info = st.toggle("Tampilkan penjelasan tambahan di Kelola survei", value=st.session_state["pref_tampilkan_info"])
if info != st.session_state["pref_tampilkan_info"]:
    simpan_preferensi_key("pref_tampilkan_info", info)
    st.session_state["pref_tampilkan_info"] = info
st.caption("Mode terang atau gelap mengikuti browser, dan bisa diganti lewat menu titik tiga di kanan atas > Settings.")
