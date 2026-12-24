import sys
import os
import json

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, simpan_riwayat_kesehatan, ambil_riwayat_kesehatan_terakhir
from app_lib.ui_theme import inject_custom_css, header_dengan_logo, checkbox_persisten, jump_ke_atas_bawah, jump_ke_atas_bawah_penutup
from inti import algoritma_pencocokan_variabel as cw

inject_custom_css()
header_dengan_logo("Pemeriksaan data", "Jalankan semua pemeriksaan otomatis sekaligus")


riwayat_terakhir = ambil_riwayat_kesehatan_terakhir()
if riwayat_terakhir:
    waktu_cek, jml_periksa, jml_aman_riw, jml_masalah_riw, ringkasan_json = riwayat_terakhir
    if jml_masalah_riw == 0:
        st.success(f"Terakhir dicek: **{waktu_cek}**, semua {jml_periksa} pemeriksaan AMAN.", icon=":material/check_circle:")
    else:
        st.warning(
            f"Terakhir dicek: **{waktu_cek}**, ditemukan masalah di **{jml_masalah_riw} dari {jml_periksa}** pemeriksaan. "
            f"Jalankan ulang untuk melihat rincian dan memastikan sudah diperbaiki.",
            icon=":material/warning:",
        )
        try:
            ringkasan_list = json.loads(ringkasan_json) if ringkasan_json else []
            if ringkasan_list:
                st.caption("Yang bermasalah saat terakhir dicek: " + "; ".join(ringkasan_list))
        except (ValueError, TypeError):
            pass
    st.divider()

if st.button("Jalankan semua pemeriksaan", type="primary", icon=":material/health_and_safety:"):

    hasil_semua = []


    r = jalankan_query("SELECT nama_variabel, COUNT(*) c FROM master_variabel GROUP BY nama_variabel HAVING c>1")
    hasil_semua.append(("Nama variabel ganda di master_variabel", len(r) == 0, [f"'{n}' dipakai {c}x" for n, c in r]))


    r = jalankan_query("SELECT id_survei, kode_asli, COUNT(*) c FROM alias_variabel GROUP BY id_survei, kode_asli HAVING c>1")
    hasil_semua.append(("Alias ganda (kode_asli + survei sama)", len(r) == 0, [f"survei {s}, kode '{k}': {c}x" for s, k, c in r]))


    r_dup_file = jalankan_query("""
        SELECT av.id_variabel, mv.nama_variabel, av.id_survei, ss.nama_survei, COUNT(*) as jumlah
        FROM alias_variabel av
        JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
        JOIN sumber_survei ss ON ss.id_survei = av.id_survei
        GROUP BY av.id_variabel, av.id_survei
        HAVING COUNT(*) > 1
        ORDER BY jumlah DESC
    """)
    detail_dup_file = []
    for id_v, nama_v, id_s, nama_s, jml in r_dup_file:
        petunjuk = " (jumlah BANYAK, kemungkinan besar SET yang salah gabung, cek 'Bongkar SET')" if jml >= 5 else " (kemungkinan 2 pertanyaan beda yang keliru digabung)"
        detail_dup_file.append(f"'{nama_v}', {nama_s}: {jml} kolom{petunjuk}")
    hasil_semua.append(("Variabel yang terisi >1 kolom dari survei yang sama (cek duplikat dalam 1 file)", len(detail_dup_file) == 0, detail_dup_file))


    semua_alias = jalankan_query("""
        SELECT mv.id_variabel, mv.nama_variabel, av.id_survei, av.kode_asli, av.label_asli_ternormalisasi
        FROM alias_variabel av JOIN master_variabel mv ON av.id_variabel = mv.id_variabel
        ORDER BY mv.id_variabel
    """)
    detail_topik = cw.kelompokkan_bentrok_topik(semua_alias)
    hasil_semua.append(("Variabel dengan alias yang topiknya bentrok", len(detail_topik) == 0, detail_topik))


    kode_ln = jalankan_query("SELECT id_variabel, kode_asli FROM alias_variabel WHERE kode_asli LIKE '%Ln%' OR kode_asli LIKE '%LN%'")
    detail_ln = []
    for id_v, kode in kode_ln:
        nama = jalankan_query("SELECT nama_variabel FROM master_variabel WHERE id_variabel=?", (id_v,))
        nama_v = (nama[0][0] if nama and nama[0][0] else "")
        if not nama_v:
            detail_ln.append(f"'{kode or '(kode kosong)'}' -> variabel_id {id_v} tidak ditemukan namanya (kemungkinan data rusak/yatim)")
        elif not nama_v.endswith("LAINNYA") and "LAINNYA" not in nama_v:
            detail_ln.append(f"'{kode or '(kode kosong)'}' -> nama variabel '{nama_v}' (tidak ada akhiran _LAINNYA)")
    hasil_semua.append(("Field \"Lainnya\" bernama benar", len(detail_ln) == 0, detail_ln))


    r_nol = jalankan_query("""
        SELECT mv.nama_variabel
        FROM master_variabel mv LEFT JOIN alias_variabel av ON av.id_variabel = mv.id_variabel
        GROUP BY mv.id_variabel HAVING COUNT(av.id_alias) = 0
    """)
    hasil_semua.append(("Variabel dengan 0 alias (variabel kosong, tidak ada kolom yang menempel)", len(r_nol) == 0, [n for n, in r_nol]))


    r_satu = jalankan_query("""
        SELECT mv.nama_variabel
        FROM master_variabel mv LEFT JOIN alias_variabel av ON av.id_variabel = mv.id_variabel
        GROUP BY mv.id_variabel HAVING COUNT(av.id_alias) = 1
    """)


    r = jalankan_query("SELECT kode_asli FROM alias_variabel WHERE label_asli_ternormalisasi IS NULL OR label_asli_ternormalisasi = ''")
    hasil_semua.append(("Label alias kosong/rusak", len(r) == 0, [k for k, in r]))

    st.divider()
    jumlah_aman = sum(1 for _, aman, _ in hasil_semua if aman)
    jumlah_masalah = len(hasil_semua) - jumlah_aman
    daftar_cek_bermasalah = [nama_cek for nama_cek, aman, _ in hasil_semua if not aman]
    simpan_riwayat_kesehatan(len(hasil_semua), jumlah_aman, jumlah_masalah, json.dumps(daftar_cek_bermasalah))
    st.subheader(f"Hasil: {jumlah_aman} dari {len(hasil_semua)} pemeriksaan aman")

    jump_ke_atas_bawah("hasil_cek_kesehatan")
    for nama_cek, aman, detail in hasil_semua:
        with st.container(border=True):
            if aman:
                st.success(f"**{nama_cek}**, AMAN", icon=":material/check_circle:")
            else:
                st.error(f"**{nama_cek}**, DITEMUKAN {len(detail)} MASALAH", icon=":material/error:")
                with st.expander("Lihat detail"):
                    for d in detail[:50]:
                        st.caption(f"- {d}")
                    if len(detail) > 50:
                        st.caption(f"... dan {len(detail) - 50} lainnya")

    jump_ke_atas_bawah_penutup("hasil_cek_kesehatan")


    with st.container(border=True):
        st.info(f"**Variabel dengan tepat 1 alias**, {len(r_satu)} variabel (wajar, biasanya hanya baru ada di 1 survei)", icon=":material/info:")
        if r_satu and checkbox_persisten("Tunjukkan daftar variabel 1-alias ini", "tampil_satu_alias", False):
            for n, in r_satu:
                st.caption(f"- {n}")

else:
    st.info("Klik tombol di atas untuk menjalankan semua pemeriksaan (nama ganda, alias ganda, topik bentrok, field Lainnya, dll).")
