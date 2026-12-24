import sys
import os

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, ambil_riwayat_kesehatan_terakhir, cocok_pencarian, label_survei_lengkap, opsi_survei_lengkap
from app_lib.ui_theme import ambil_hasil_job, header_dengan_logo, inject_custom_css, mulai_job_latar
from demo.muat import muat_contoh

FILE_COBA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "demo", "data", "survei_D_nirmala_2025.sav")

inject_custom_css()
header_dengan_logo("Beranda", "Ringkasan progres pengisian data survei")

_job = ambil_hasil_job("muat_contoh")
if _job and _job.get("masih_jalan"):
    st.info("Contoh data sedang diproses, biasanya beberapa detik.", icon=":material/hourglass_top:")
    st.stop()
if _job and "error" in _job:
    st.error(f"Contoh data gagal dimuat: {_job['error']}")
elif _job and "nilai" in _job:
    st.session_state["_val_survei_aktif_global"] = opsi_survei_lengkap()[1][0]
    st.toast("Contoh data siap. Lanjutkan ke Review Pencocokan untuk mencobanya.", icon=":material/check_circle:")

total_variabel = jalankan_query("SELECT COUNT(*) FROM master_variabel")[0][0]
total_alias = jalankan_query("SELECT COUNT(*) FROM alias_variabel")[0][0]
total_belum = jalankan_query("SELECT COUNT(*) FROM antrian_review WHERE keputusan='BELUM'")
total_belum = total_belum[0][0] if total_belum else 0
total_survei = jalankan_query("SELECT COUNT(*) FROM sumber_survei")[0][0]

kol1, kol2, kol3, kol4 = st.columns(4)
kol1.metric("Total variabel unik", f"{total_variabel:,}".replace(",", "."))
kol2.metric("Total kolom asli tercatat", f"{total_alias:,}".replace(",", "."))
kol3.metric("Menunggu direview", f"{total_belum:,}".replace(",", "."))
kol4.metric("Survei terdaftar", total_survei)

if total_belum > 0:
    st.info(f"Ada **{total_belum} baris** yang belum ditinjau. Buka halaman **Review Pencocokan** untuk melanjutkan.", icon=":material/notification_important:")


riwayat_kesehatan = ambil_riwayat_kesehatan_terakhir()
kol_riw1, kol_riw2 = st.columns([5, 1.4])
if riwayat_kesehatan is None:
    kol_riw1.caption("Pemeriksaan Data belum pernah dijalankan.")
else:
    waktu_cek, jml_periksa, jml_aman_riw, jml_masalah_riw, _ringkasan_json = riwayat_kesehatan
    if jml_masalah_riw == 0:
        kol_riw1.caption(f":material/check_circle: Pemeriksaan Data terakhir ({waktu_cek}): semua {jml_periksa} pemeriksaan AMAN.")
    else:
        kol_riw1.caption(f":material/warning: Pemeriksaan Data terakhir ({waktu_cek}): **{jml_masalah_riw} dari {jml_periksa}** pemeriksaan ditemukan masalah.")
if kol_riw2.button("Periksa data", icon=":material/fact_check:", width="stretch"):
    st.switch_page("pages_app/5_cek_kesehatan.py")

if total_survei == 0:
    with st.container(border=True):
        st.markdown("#### Baru pertama kali di sini?")
        st.write("Muat empat survei fiktif tentang layanan kota, dari yang sudah selesai sampai yang belum diproses, supaya tiap halaman ada isinya.")
        if st.button("Muat contoh data", type="primary", icon=":material/science:"):
            mulai_job_latar("muat_contoh", "Memuat contoh data", muat_contoh)
            st.rerun()
elif os.path.exists(FILE_COBA):
    with open(FILE_COBA, "rb") as f:
        st.download_button("Unduh berkas Survei Layanan Nirmala Lanjutan untuk dicoba diunggah", f.read(), file_name=os.path.basename(FILE_COBA),
                           icon=":material/download:")

st.divider()
st.subheader("Progres per survei")
st.caption("Klik \"Lanjutkan tinjau\" untuk langsung menuju bagian yang belum diputuskan.")

hasil = jalankan_query("""
    SELECT ss.id_survei, ss.nama_survei,
           COUNT(av.id_alias) as jumlah_selesai,
           (SELECT COUNT(*) FROM antrian_review ar WHERE ar.id_survei = ss.id_survei AND ar.keputusan='BELUM') as jumlah_pending,
           (SELECT COUNT(*) FROM antrian_review ar WHERE ar.id_survei = ss.id_survei AND ar.keputusan='LEWATI') as jumlah_dilewati,
           ss.tahun_survei, ss.bulan_survei
    FROM sumber_survei ss
    LEFT JOIN alias_variabel av ON av.id_survei = ss.id_survei
    GROUP BY ss.id_survei
    ORDER BY ss.id_survei
""")

if not hasil:
    st.info("Belum ada survei terdaftar.")
else:
    kol_cari_id, kol_cari_nama = st.columns([1, 3])
    cari_id_beranda = kol_cari_id.text_input(
        "Cari ID", placeholder="Cari ID...", type="search",
        icon=":material/tag:", label_visibility="collapsed", key="cari_id_beranda",
    )
    cari_nama_beranda = kol_cari_nama.text_input(
        "Cari nama/tahun/bulan", placeholder="Cari nama, tahun, atau bulan survei...", type="search",
        icon=":material/search:", label_visibility="collapsed", key="cari_nama_beranda",
    )
    if cari_id_beranda.strip():
        hasil = [r for r in hasil if cocok_pencarian(cari_id_beranda, str(r[0]))]
    if cari_nama_beranda.strip():
        hasil = [
            r for r in hasil
            if cocok_pencarian(cari_nama_beranda, r[1] or "", str(r[5] or ""), r[6] or "")
        ]
    if cari_id_beranda.strip() or cari_nama_beranda.strip():
        st.caption(f"{len(hasil)} survei ditemukan")
    if not hasil:
        st.info("Tidak ada survei yang cocok dengan pencarian itu.")
    else:
        for id_survei, nama, jumlah_selesai, jumlah_pending, jumlah_dilewati, tahun_s, bulan_s in hasil:
            with st.container(border=True):
                kol_a, kol_b, kol_c, kol_d = st.columns([4, 2, 2, 2])
                kol_a.markdown(f"**{nama}**")
                _ket_periode = " ".join(p for p in (bulan_s, str(tahun_s) if tahun_s else "") if p)
                kol_a.caption(f"id_survei = {id_survei}" + (f" · {_ket_periode}" if _ket_periode else ""))


                if jumlah_pending > 0:
                    kol_b.warning(f"{jumlah_pending} belum ditinjau")
                if jumlah_dilewati > 0:
                    kol_b.caption(f"+ {jumlah_dilewati} dilewati (perlu diputuskan lagi)")
                if jumlah_pending == 0 and jumlah_dilewati == 0:
                    if jumlah_selesai > 0:
                        kol_b.success(f"{jumlah_selesai} kolom selesai")
                    else:
                        kol_b.caption("Belum diproses")

                total = jumlah_selesai + jumlah_pending + jumlah_dilewati
                if total > 0:
                    proporsi = jumlah_selesai / total
                    kol_c.progress(proporsi, text=f"{jumlah_selesai}/{total} selesai ({int(proporsi*100)}%)")

                if jumlah_pending > 0 or jumlah_dilewati > 0:
                    if kol_d.button("Lanjutkan tinjau", key=f"lanjut_review_{id_survei}", width="stretch"):


                        st.session_state["_val_survei_aktif_global"] = label_survei_lengkap(
                            nama, tahun_s, bulan_s, id_survei
                        )
                        st.switch_page("pages_app/3_review_pencocokan.py")

st.divider()
st.subheader("Langkah selanjutnya")
kol_nav1, kol_nav2 = st.columns(2)
with kol_nav1:
    with st.container(border=True):
        st.markdown("**Upload file baru**")
        st.caption("Proses kuesioner dari survei yang belum dimulai")
        if st.button("Buka Upload & Proses", icon=":material/upload_file:"):
            st.switch_page("pages_app/2_upload_proses.py")
with kol_nav2:
    with st.container(border=True):
        st.markdown("**Lanjutkan tinjau**")
        st.caption("Putuskan baris yang masih menunggu konfirmasi")
        if st.button("Buka Review Pencocokan", icon=":material/checklist:"):
            st.switch_page("pages_app/3_review_pencocokan.py")
