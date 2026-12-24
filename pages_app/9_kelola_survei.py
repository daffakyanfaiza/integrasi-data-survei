import datetime
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, jalankan_perintah, cocok_pencarian
from app_lib.ui_theme import (
    inject_custom_css, header_dengan_logo, mulai_job_latar, ambil_hasil_job, badge_status, kpi_chip,
    text_input_persisten, selectbox_persisten, tabs_persisten, jump_ke_atas_bawah, jump_ke_atas_bawah_penutup,
    konfirmasi_ketik_nama, set_notifikasi, dismiss_notifikasi, tampilkan_notifikasi,
)
from app_lib.backend_variabel import rescan_antrian_belum, perbarui_label_dari_wording, batalkan_tambalan_label
from app_lib.mesin_decode import hapus_data_decode
from app_lib import konteks
from app_lib.wording import muat_wording, pilih_wording, simpan_baku
from inti import algoritma_pencocokan_variabel as cw

inject_custom_css()
header_dengan_logo("Kelola Survei", "Lengkapi teks pertanyaan, ubah metadata, dan hapus survei")
tampilkan_notifikasi("survei_dihapus")

TAMPILKAN_INFO = st.session_state.get("pref_tampilkan_info", True)

METODE_OPSI = ["", "Tatap muka", "Telepon", "Online", "Campuran"]
BULAN_OPSI = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
              "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

daftar_survei = jalankan_query("""
    SELECT id_survei, nama_survei, kabkota, provinsi, tahun_survei, bulan_survei,
           metode_survei, jumlah_sampel, catatan_survei, COALESCE(status_review, 'BERLANGSUNG')
    FROM sumber_survei ORDER BY id_survei
""")

if not daftar_survei:
    st.info("Belum ada survei terdaftar. Daftarkan lewat halaman Upload & Proses.")
    st.stop()


_jumlah_master_skrg = jalankan_query("SELECT COUNT(*) FROM master_variabel")[0][0]
ESTIMASI_RESCAN = max(5.0, _jumlah_master_skrg / 60)


kol_cari_id, kol_cari, kol_tahun = st.columns([1, 2, 1])
cari_id = text_input_persisten(
    "Cari ID", "cari_id_kelola_survei", kolom=kol_cari_id,
    placeholder="Cari ID...", type="search", icon=":material/tag:", label_visibility="collapsed",
)
cari_teks = text_input_persisten(
    "Cari survei", "cari_teks_kelola_survei", kolom=kol_cari,
    placeholder="Ketik nama/kabkota/provinsi/tahun/bulan...", type="search",
    icon=":material/search:", label_visibility="collapsed",
)
tahun_tersedia = sorted({r[4] for r in daftar_survei if r[4]}, reverse=True)
if tahun_tersedia:
    _opsi_tahun_kelola = ["Semua"] + [str(t) for t in tahun_tersedia]
    filter_tahun = selectbox_persisten(
        "Filter tahun", _opsi_tahun_kelola, "filter_tahun_kelola_survei", _opsi_tahun_kelola[0],
        kolom=kol_tahun, label_visibility="collapsed",
    )
    if filter_tahun != "Semua":
        daftar_survei = [r for r in daftar_survei if r[4] == int(filter_tahun)]

if cari_id.strip():
    daftar_survei = [r for r in daftar_survei if cocok_pencarian(cari_id, str(r[0] or ""))]

if cari_teks.strip():
    daftar_survei = [
        r for r in daftar_survei
        if cocok_pencarian(cari_teks, r[1] or "", r[2] or "", r[3] or "", str(r[4] or ""), r[5] or "")
    ]

st.caption(f"{len(daftar_survei)} survei ditemukan")

jump_ke_atas_bawah("daftar_kelola_survei")
for (id_s, nama_s, kabkota_s, provinsi_s, tahun_s, bulan_s,
     metode_s, sampel_s, catatan_s, status_s) in daftar_survei:

    jumlah_alias = jalankan_query("SELECT COUNT(*) FROM alias_variabel WHERE id_survei=?", (id_s,))[0][0]
    jumlah_antrian = jalankan_query("SELECT COUNT(*) FROM antrian_review WHERE id_survei=?", (id_s,))[0][0]

    ket_lokasi = f"{kabkota_s}, {provinsi_s}" if kabkota_s else "(lokasi belum diisi)"
    ket_waktu = f"{bulan_s + ' ' if bulan_s else ''}{tahun_s if tahun_s else '(tahun belum diisi)'}"


    kunci_kartu_terbuka = f"_kartu_terbuka_{id_s}"
    st.session_state.setdefault(kunci_kartu_terbuka, False)


    with st.container(border=True):
        kol_judul, kol_kanan = st.columns([3, 2])
        kol_judul.markdown(f"**{nama_s}**")
        kol_judul.caption(f"id_survei = {id_s} · {ket_lokasi}")
        chip_chip = (
            kpi_chip(ket_waktu)
            + kpi_chip(f"{jumlah_alias} variabel")
            + kpi_chip(f"{jumlah_antrian} antrian")
            + "&nbsp;&nbsp;" + badge_status(status_s)
        )
        kol_kanan.markdown(
            f'<div style="text-align:right; margin-top:4px;">{chip_chip}</div>',
            unsafe_allow_html=True,
        )

        with st.expander("Kelola survei ini", icon=":material/settings:", expanded=st.session_state[kunci_kartu_terbuka]):


            _opsi_tab_kelola_survei = [
                ":material/description: Wording lengkap",
                ":material/tune: Edit / hapus",
            ]
            tab_wording, tab_edit = tabs_persisten(
                _opsi_tab_kelola_survei, f"tab_kelola_survei_{id_s}", _opsi_tab_kelola_survei[0],
            )


            with tab_wording:
                if TAMPILKAN_INFO:
                    with st.popover("Kegunaan fitur ini", icon=":material/info:"):
                        st.caption(
                            "SPSS memotong label pada 256 karakter, dan sebagian ekspor data hanya berisi kode kolom. "
                            "Unggah berkas berisi kode kolom dan teks pertanyaan lengkapnya (nama kolom bebas), lalu "
                            "teks itu dipakai menggantikan label yang terpotong."
                        )

                file_wording_skrg = jalankan_query("SELECT file_wording_lengkap FROM sumber_survei WHERE id_survei=?", (id_s,))
                path_wording_skrg = file_wording_skrg[0][0] if file_wording_skrg else None
                if path_wording_skrg and os.path.exists(path_wording_skrg):
                    st.success(f"{len(muat_wording(path_wording_skrg))} teks lengkap tersimpan untuk survei ini.")
                else:
                    st.caption("Belum ada file wording untuk survei ini.")

                _file_sumber = jalankan_query("SELECT file_sumber FROM sumber_survei WHERE id_survei=?", (id_s,))[0][0]
                _kode_sumber = cw.baca_header_universal(_file_sumber)[0] if _file_sumber and os.path.exists(_file_sumber) else []
                peta_wording = pilih_wording(f"kelola_{id_s}", _kode_sumber)
                if peta_wording and st.button("Simpan berkas wording ini", icon=":material/save:", key=f"simpan_wording_{id_s}"):
                    path_simpan_wording = os.path.join(konteks.sub_dir("berkas_wording"), f"{id_s}.csv")
                    simpan_baku(peta_wording, path_simpan_wording)
                    jalankan_perintah("UPDATE sumber_survei SET file_wording_lengkap=? WHERE id_survei=?", (path_simpan_wording, id_s))
                    st.session_state[kunci_kartu_terbuka] = True
                    st.rerun()

                if path_wording_skrg and os.path.exists(path_wording_skrg):
                    st.markdown("**Untuk baris yang masih menunggu diputuskan (status BELUM):**")
                    _kunci_rescan = f"rescan_wording_{id_s}"
                    _hasil_job_rescan = ambil_hasil_job(_kunci_rescan)
                    if _hasil_job_rescan and _hasil_job_rescan.get("masih_jalan"):
                        st.info("Re-scan sedang berjalan di latar belakang (lihat progress + tombol Batalkan di sidebar).", icon=":material/hourglass_top:")
                    elif _hasil_job_rescan and _hasil_job_rescan.get("selesai"):
                        if _hasil_job_rescan.get("dibatalkan"):
                            set_notifikasi(_kunci_rescan, "Re-scan dibatalkan sebelum sempat menulis apapun, aman, baris lama tidak disentuh.", tipe="warning", icon=":material/cancel:")
                        elif "error" in _hasil_job_rescan:
                            set_notifikasi(_kunci_rescan, str(_hasil_job_rescan["error"]), tipe="error")
                        else:
                            jml_update, jml_lewat, err = _hasil_job_rescan["nilai"]
                            if err:
                                set_notifikasi(_kunci_rescan, err, tipe="error")
                            else:
                                set_notifikasi(
                                    _kunci_rescan,
                                    f"Re-scan selesai, {jml_update} baris diperbarui, {jml_lewat} dilewati. Bila salah pengaturan, baris yang baru diperbarui masih berstatus belum diputuskan, jadi aman dibersihkan lewat Review Pencocokan > Kelola antrian > Hapus antrian ini (baris yang sudah diputuskan sebelumnya tetap aman, tidak ikut terhapus).",
                                )
                        st.session_state[kunci_kartu_terbuka] = True
                        st.rerun()
                    tampilkan_notifikasi(_kunci_rescan)
                    _rescan_wording_dikonfirmasi = konfirmasi_ketik_nama(nama_s, _kunci_rescan)
                    if st.button("Re-scan survei ini pakai file wording", icon=":material/refresh:", key=f"rescan_wording_btn_{id_s}", disabled=not _rescan_wording_dikonfirmasi):
                        dismiss_notifikasi(_kunci_rescan)
                        st.session_state[kunci_kartu_terbuka] = True
                        mulai_job_latar(
                            _kunci_rescan, "Re-scan berjalan", rescan_antrian_belum, id_s, estimasi_detik=ESTIMASI_RESCAN,
                            halaman="pages_app/9_kelola_survei.py",
                        )
                        st.rerun()

                    st.markdown("---")
                    st.markdown("**Untuk kolom yang SUDAH di-approve (status SELESAI):**")
                    if TAMPILKAN_INFO:
                        st.caption(
                            "Nama variabel yang sudah diputuskan TETAP SAMA (tidak dipindah atau digabung ke mana pun), "
                            "hanya teks pertanyaan yang tersimpan di database ditambal jadi lengkap, ganti yang terpotong."
                        )
                    kunci_hasil_tambal = f"_hasil_tambal_label_{id_s}"
                    _kunci_job_tambal_preview = f"tambal_preview_{id_s}"
                    _hasil_job_tambal_preview = ambil_hasil_job(_kunci_job_tambal_preview)
                    if _hasil_job_tambal_preview and _hasil_job_tambal_preview.get("masih_jalan"):
                        st.info("Sedang menghitung rencana tambal label...", icon=":material/hourglass_top:")
                    elif _hasil_job_tambal_preview and _hasil_job_tambal_preview.get("selesai"):
                        if _hasil_job_tambal_preview.get("dibatalkan"):
                            st.warning("Dibatalkan.", icon=":material/cancel:")
                        elif "error" in _hasil_job_tambal_preview:
                            st.session_state[kunci_hasil_tambal] = {"error": str(_hasil_job_tambal_preview["error"])}
                        else:
                            st.session_state[kunci_hasil_tambal] = _hasil_job_tambal_preview["nilai"]

                    _kunci_job_tambal_eksekusi = f"tambal_eksekusi_{id_s}"
                    _hasil_job_tambal_eksekusi = ambil_hasil_job(_kunci_job_tambal_eksekusi)
                    kunci_hasil_eksekusi_tambal = f"_hasil_eksekusi_tambal_{id_s}"


                    if _hasil_job_tambal_eksekusi and _hasil_job_tambal_eksekusi.get("masih_jalan"):
                        st.info("Sedang menyimpan label ke database...", icon=":material/hourglass_top:")
                    elif _hasil_job_tambal_eksekusi and _hasil_job_tambal_eksekusi.get("selesai"):
                        if "error" in _hasil_job_tambal_eksekusi:
                            set_notifikasi(f"tambal_error_{id_s}", str(_hasil_job_tambal_eksekusi["error"]), tipe="error")
                        else:
                            _nilai_tambal = _hasil_job_tambal_eksekusi["nilai"]
                            _rencana_lama_tambal = st.session_state.get(kunci_hasil_tambal, {}).get("rencana", [])
                            st.session_state.pop(f"_ctx_{_kunci_job_tambal_eksekusi}", None)
                            st.session_state.pop(kunci_hasil_tambal, None)
                            for _id_alias_lama, _k_lama, _n_lama, _l_lama, _b_lama in _rencana_lama_tambal:
                                st.session_state.pop(f"centang_tambal_{id_s}_{_id_alias_lama}", None)
                            st.session_state[kunci_hasil_eksekusi_tambal] = {
                                "diterapkan": _nilai_tambal.get("diterapkan", []),
                                "dibatalkan_di_tengah": _nilai_tambal.get("dibatalkan_di_tengah", False),
                            }

                    tampilkan_notifikasi(f"tambal_error_{id_s}")
                    _hasil_eksekusi_tambal = st.session_state.get(kunci_hasil_eksekusi_tambal)
                    if _hasil_eksekusi_tambal:
                        _diterapkan_tambal = _hasil_eksekusi_tambal["diterapkan"]
                        if _hasil_eksekusi_tambal["dibatalkan_di_tengah"]:
                            st.warning(
                                f"Dibatalkan di tengah jalan, {len(_diterapkan_tambal)} label SEMPAT "
                                f"ditambal sebelum berhenti (sisanya tidak disentuh). Baris yang sempat "
                                f"ditambal tetap valid, tidak setengah-tulis.",
                                icon=":material/cancel:",
                            )
                        else:
                            st.success(f"{len(_diterapkan_tambal)} label berhasil ditambal")

                        kol_tambal_undo, kol_tambal_hapus = st.columns(2)
                        if _diterapkan_tambal:
                            if kol_tambal_undo.button(f"Batalkan {len(_diterapkan_tambal)} tambalan ini (undo)", icon=":material/undo:", key=f"undo_tambal_btn_{id_s}"):
                                jumlah_dibatalkan = batalkan_tambalan_label(_diterapkan_tambal)
                                st.session_state.pop(kunci_hasil_eksekusi_tambal, None)
                                st.toast(f"{jumlah_dibatalkan} label dikembalikan ke versi sebelum ditambal.", icon=":material/undo:")
                                st.rerun()
                        if kol_tambal_hapus.button("Hapus keterangan ini", icon=":material/close:", key=f"hapus_ket_tambal_{id_s}"):
                            st.session_state.pop(kunci_hasil_eksekusi_tambal, None)
                            st.rerun()

                    if st.button("Cek dulu (preview)", key=f"cek_tambal_{id_s}"):
                        st.session_state[kunci_kartu_terbuka] = True
                        mulai_job_latar(
                            _kunci_job_tambal_preview, "Menghitung rencana tambal label", perbarui_label_dari_wording,
                            id_s, eksekusi=False, estimasi_detik=2,
                            halaman="pages_app/9_kelola_survei.py",
                        )
                        st.rerun()

                    hasil_tambal = st.session_state.get(kunci_hasil_tambal)
                    if hasil_tambal:
                        if "error" in hasil_tambal:
                            st.error(hasil_tambal["error"])
                        elif hasil_tambal["jumlah_ditambal"] == 0:
                            st.success("Tidak ada yang perlu ditambal, semua label yang cocok sudah lengkap.")
                        else:
                            st.info(
                                f"{hasil_tambal['jumlah_ditambal']} kolom akan ditambal labelnya, "
                                f"centang yang Anda SETUJUI untuk ditambal, yang tidak dicentang akan dilewati."
                            )

                            def _kunci_centang(id_alias):
                                return f"centang_tambal_{id_s}_{id_alias}"

                            kol_a, kol_b = st.columns(2)
                            if kol_a.button("Centang semua", icon=":material/check_box:", key=f"centang_semua_tambal_{id_s}"):
                                for id_alias, _k, _n, _l, _b in hasil_tambal["rencana"]:
                                    st.session_state[_kunci_centang(id_alias)] = True
                            if kol_b.button("Kosongkan semua", icon=":material/check_box_outline_blank:", key=f"kosongkan_semua_tambal_{id_s}"):
                                for id_alias, _k, _n, _l, _b in hasil_tambal["rencana"]:
                                    st.session_state[_kunci_centang(id_alias)] = False


                            st.markdown("**Detail & pilih yang mau ditambal:**")
                            jump_ke_atas_bawah(f"tambal_label_{id_s}")
                            with st.container(border=True):
                                for id_alias, kode, nama_variabel, lama, baru in hasil_tambal["rencana"]:
                                    panjang_lama = len(lama or "")
                                    panjang_baru = len(baru)
                                    st.checkbox(
                                        f"**{kode}**, kode standar: `{nama_variabel}` "
                                        f"({panjang_lama} &rarr; {panjang_baru} karakter)",
                                        value=st.session_state.get(_kunci_centang(id_alias), True),
                                        key=_kunci_centang(id_alias),
                                    )


                                    st.text_area(
                                        "Lama",
                                        value=(lama or ""),
                                        height=80,
                                        disabled=True,
                                        key=f"lama_{id_s}_{id_alias}",
                                        label_visibility="collapsed",
                                    )
                                    st.text_area(
                                        "Baru",
                                        value=baru,
                                        height=80,
                                        disabled=True,
                                        key=f"baru_{id_s}_{id_alias}",
                                        label_visibility="collapsed",
                                    )
                                    st.divider()
                            jump_ke_atas_bawah_penutup(f"tambal_label_{id_s}")

                            id_alias_tercentang = [
                                id_alias for id_alias, _k, _n, _l, _b in hasil_tambal["rencana"]
                                if st.session_state.get(_kunci_centang(id_alias), True)
                            ]
                            _tambal_dikonfirmasi = (len(id_alias_tercentang) == 0) or konfirmasi_ketik_nama(
                                nama_s, f"tambal_eksekusi_{id_s}",
                                label=f"Ketik ulang nama survei ini untuk konfirmasi penambalan: \"{nama_s}\"",
                            )
                            if st.button(
                                f"Tambal {len(id_alias_tercentang)} label yang tercentang",
                                icon=":material/check_circle:",
                                key=f"eksekusi_tambal_{id_s}",
                                type="primary",
                                disabled=(len(id_alias_tercentang) == 0 or not _tambal_dikonfirmasi),
                            ):
                                st.session_state[kunci_kartu_terbuka] = True
                                st.session_state[f"_ctx_{_kunci_job_tambal_eksekusi}"] = {"jumlah": len(id_alias_tercentang)}
                                mulai_job_latar(
                                    _kunci_job_tambal_eksekusi, "Menyimpan label ke database", perbarui_label_dari_wording,
                                    id_s, eksekusi=True, id_alias_terpilih=id_alias_tercentang, estimasi_detik=2,
                                    halaman="pages_app/9_kelola_survei.py",
                                )
                                st.rerun()


            with tab_edit:


                with st.form(key=f"form_edit_{id_s}"):
                    nama_baru = st.text_input("Nama survei", value=nama_s, key=f"nama_{id_s}")
                    kol1, kol2 = st.columns(2)
                    tahun_baru = kol1.number_input("Tahun", min_value=2000, max_value=2100, value=tahun_s or datetime.date.today().year, key=f"tahun_{id_s}")
                    bulan_baru = kol2.selectbox("Bulan", BULAN_OPSI, index=BULAN_OPSI.index(bulan_s) if bulan_s in BULAN_OPSI else 0, key=f"bulan_{id_s}")

                    kol_w1, kol_w2 = st.columns(2)
                    kabkota_baru = kol_w1.text_input("Wilayah (kota/kabupaten)", value=kabkota_s or "", key=f"kabkota_{id_s}")
                    provinsi_baru = kol_w2.text_input("Provinsi", value=provinsi_s or "", key=f"provinsi_{id_s}")

                    kol3, kol4 = st.columns(2)
                    metode_baru = kol3.selectbox("Metode wawancara", METODE_OPSI, index=METODE_OPSI.index(metode_s) if metode_s in METODE_OPSI else 0, key=f"metode_{id_s}")
                    sampel_baru = kol4.number_input("Jumlah sampel", min_value=0, value=sampel_s or 0, key=f"sampel_{id_s}")
                    catatan_baru = st.text_area("Catatan (bebas)", value=catatan_s or "", key=f"catatan_{id_s}")

                    if st.form_submit_button("Simpan perubahan", type="primary"):
                        _nama_baru_bersih = nama_baru.strip()
                        _nama_bentrok = jalankan_query(
                            "SELECT id_survei FROM sumber_survei WHERE nama_survei=? AND id_survei!=?",
                            (_nama_baru_bersih, id_s),
                        ) if _nama_baru_bersih else []
                        if not _nama_baru_bersih:
                            st.error("Nama survei tidak boleh kosong.")
                        elif _nama_bentrok:
                            st.error(f"Nama survei '{_nama_baru_bersih}' sudah dipakai survei lain, nama harus unik. Pilih nama lain.")
                        else:


                            jalankan_perintah(
                                """UPDATE sumber_survei SET nama_survei=?, tahun_survei=?, bulan_survei=?,
                                   kabkota=?, provinsi=?, metode_survei=?, jumlah_sampel=?, catatan_survei=?
                                   WHERE id_survei=?""",
                                (nama_baru.strip(), tahun_baru, bulan_baru or None,
                                 kabkota_baru.strip() or None, provinsi_baru.strip() or None,
                                 metode_baru or None, sampel_baru or None, catatan_baru or None, id_s),
                            )
                            st.session_state[kunci_kartu_terbuka] = True
                            set_notifikasi(f"edit_metadata_{id_s}", "Metadata berhasil diperbarui (termasuk lokasi).")
                            st.rerun()
                tampilkan_notifikasi(f"edit_metadata_{id_s}")

                st.divider()
                st.error(
                    f"**Zona berbahaya**, menghapus survei ini akan MENGHAPUS PERMANEN "
                    f"{jumlah_alias} variabel tersimpan dan {jumlah_antrian} baris antrian yang terkait. "
                    f"TIDAK BISA DIBATALKAN.",
                    icon=":material/warning:",
                )
                konfirmasi_hapus = st.text_input(f"Ketik nama survei ('{nama_s}') persis untuk konfirmasi hapus", key=f"konfirmasi_hapus_{id_s}")
                if st.button("Hapus survei ini secara PERMANEN", key=f"hapus_survei_{id_s}", disabled=(konfirmasi_hapus != nama_s)):


                    id_variabel_terdampak = {
                        r[0] for r in jalankan_query("SELECT DISTINCT id_variabel FROM alias_variabel WHERE id_survei=?", (id_s,))
                    }
                    jalankan_perintah("DELETE FROM alias_variabel WHERE id_survei=?", (id_s,))
                    jumlah_variabel_kosong = 0
                    for id_v in id_variabel_terdampak:
                        sisa = jalankan_query("SELECT COUNT(*) FROM alias_variabel WHERE id_variabel=?", (id_v,))[0][0]
                        if sisa == 0:
                            jalankan_perintah("DELETE FROM master_variabel WHERE id_variabel=?", (id_v,))
                            jumlah_variabel_kosong += 1
                    jalankan_perintah("DELETE FROM antrian_review WHERE id_survei=?", (id_s,))


                    jalankan_perintah("DELETE FROM pengecualian_entitas WHERE id_survei=?", (id_s,))
                    jalankan_perintah("DELETE FROM pengaturan_upload_survei WHERE id_survei=?", (id_s,))
                    _decode_gagal_dibersihin = None
                    try:
                        hapus_data_decode(id_s)
                    except Exception as _e_decode:


                        _decode_gagal_dibersihin = str(_e_decode)
                    jalankan_perintah("DELETE FROM sumber_survei WHERE id_survei=?", (id_s,))
                    if _decode_gagal_dibersihin:
                        set_notifikasi(
                            "survei_dihapus",
                            f"Survei '{nama_s}' dihapus dari database utama, {jumlah_variabel_kosong} variabel "
                            f"kosong ikut dibuang. TAPI gagal membersihkan data decode terkait di database_jawaban.db "
                            f"({_decode_gagal_dibersihin}), kemungkinan ada data responden/jawaban yang masih "
                            f"tersisa di sana untuk id_survei ini, cek manual bila perlu.",
                            tipe="warning",
                        )
                    else:
                        set_notifikasi(
                            "survei_dihapus",
                            f"Survei '{nama_s}' berhasil dihapus (termasuk data decode & pengaturan terkait, bila ada). "
                            f"{jumlah_variabel_kosong} variabel yang jadi kosong total (tidak dipakai survei lain) ikut dibuang.",
                        )
                    st.rerun()

jump_ke_atas_bawah_penutup("daftar_kelola_survei")
