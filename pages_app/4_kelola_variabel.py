import sys
import os
import io

import streamlit as st
import pandas as pd
import openpyxl

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, jalankan_perintah, cari_anak_lainnya, cocok_pencarian, label_survei_lengkap
from app_lib.ui_theme import (
    inject_custom_css, header_dengan_logo, segmented_control_persisten, selectbox_persisten,
    checkbox_persisten, text_input_persisten, select_slider_persisten,
    jump_ke_atas_bawah, jump_ke_atas_bawah_penutup, konfirmasi_ketik_nama,
    set_notifikasi, tampilkan_notifikasi,
)
from app_lib.backend_variabel import (
    pisahkan_variabel_duplikat, cek_sebelum_gabung_variabel, gabungkan_variabel,
    cari_variabel_untuk_dipisah, ambil_alias_untuk_variabel, cari_kode_standar_manual,
    pisahkan_alias_jadi_variabel_baru, hubungkan_alias_ke_variabel_lain, hapus_alias_permanen,
    ambil_log_pisah_alias, pulihkan_log_pisah_alias,
)

inject_custom_css()
header_dengan_logo("Kelola variabel", "Matriks silang, dan rename massal lewat Excel")

NAMA_PENINJAU_KV = st.sidebar.text_input("Nama Anda (untuk catatan siapa yang ubah)", key="nama_peninjau_kelola_variabel")

_OPSI_MODE_KELOLA = ["Lihat matriks silang", "Rename massal (export/import Excel)", "Export daftar variabel", "Cek duplikat dalam 1 file", "Hapus variabel kosong", "Gabung 2 variabel", "Pisahkan alias (beda topik)"]
mode_kelola = segmented_control_persisten("Mode", _OPSI_MODE_KELOLA, "mode_kelola_variabel", _OPSI_MODE_KELOLA[0])
if mode_kelola is None:
    mode_kelola = _OPSI_MODE_KELOLA[0]
    st.session_state["_val_mode_kelola_variabel"] = mode_kelola
st.divider()

if mode_kelola == "Rename massal (export/import Excel)":
    kol_judul_r1, kol_info_r1 = st.columns([5, 1])
    kol_judul_r1.markdown("### 1. Export nama variabel ke Excel")
    with kol_info_r1.popover("Kegunaan", icon=":material/info:"):
        st.caption("Berisi semua nama variabel + contoh teks pertanyaannya, untuk membantu memikirkan nama yang lebih pas. Kolom 'nama_baru' dibiarkan kosong, isi hanya yang mau diganti, biarkan kosong yang lain.")

    if st.button("Buat file Excel untuk rename", icon=":material/download:"):
        data_export = jalankan_query("""
            SELECT mv.nama_variabel, COUNT(av.id_alias) as jumlah_alias
            FROM master_variabel mv LEFT JOIN alias_variabel av ON av.id_variabel = mv.id_variabel
            GROUP BY mv.id_variabel ORDER BY mv.nama_variabel
        """)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["nama_variabel_saat_ini", "nama_baru (isi bila mau ganti, kosongkan bila tidak)", "jumlah_alias", "contoh_teks_pertanyaan"])
        for nama, jumlah in data_export:
            contoh = jalankan_query(
                "SELECT label_asli_ternormalisasi FROM alias_variabel WHERE id_variabel=(SELECT id_variabel FROM master_variabel WHERE nama_variabel=?) LIMIT 1",
                (nama,),
            )
            contoh_txt = contoh[0][0] if contoh else ""
            ws.append([nama, "", jumlah, contoh_txt])
        for kolom in ws.columns:
            panjang = max((len(str(c.value)) for c in kolom if c.value), default=10)
            ws.column_dimensions[kolom[0].column_letter].width = min(panjang + 2, 60)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        st.download_button(
            "Download Excel_Rename_Variabel.xlsx",
            data=buf,
            file_name="Excel_Rename_Variabel.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    st.divider()
    st.markdown("### 2. Upload Excel yang sudah diisi")
    file_rename = st.file_uploader("Upload file yang sudah diisi kolom nama_baru-nya", type=["xlsx"])

    if file_rename is not None:
        wb_up = openpyxl.load_workbook(file_rename)
        ws_up = wb_up.active
        header = [c.value for c in next(ws_up.iter_rows(min_row=1, max_row=1))]
        idx_lama = header.index("nama_variabel_saat_ini")
        idx_baru = 1

        rencana_aman = []
        rencana_bentrok = []
        for row in ws_up.iter_rows(min_row=2, values_only=True):
            nama_lama = row[idx_lama]
            nama_baru = row[idx_baru]
            if not nama_lama or not nama_baru:
                continue
            nama_baru = str(nama_baru).strip()
            if not nama_baru or nama_baru == nama_lama:
                continue
            sudah_ada = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_baru,))
            if sudah_ada:
                rencana_bentrok.append((nama_lama, nama_baru))
            else:
                rencana_aman.append((nama_lama, nama_baru))

        if not rencana_aman and not rencana_bentrok:
            st.info("Tidak ada perubahan terdeteksi (kolom nama_baru kosong semua, atau sama dengan nama lama).")
        else:
            if rencana_aman:
                st.success(f"{len(rencana_aman)} rename siap diterapkan (nama baru belum dipakai variabel lain):")
                for lama, baru in rencana_aman:
                    st.caption(f"`{lama}` -> `{baru}`")
            if rencana_bentrok:
                st.warning(
                    f"{len(rencana_bentrok)} DITOLAK karena nama_baru sudah dipakai variabel LAIN "
                    f"(bila maksudnya mau digabung, itu perlu ditangani terpisah, bukan sekadar rename):"
                )
                for lama, baru in rencana_bentrok:
                    st.caption(f"`{lama}` -> `{baru}` (SUDAH ADA)")

            if rencana_aman:
                konfirmasi_rename = st.checkbox(f"Saya sudah cek {len(rencana_aman)} rename di atas, lanjutkan", key="konfirmasi_terapkan_rename")
            else:
                konfirmasi_rename = False
            if rencana_aman and st.button(f"Terapkan {len(rencana_aman)} rename ini ke database", type="primary", disabled=not konfirmasi_rename):
                jumlah_anak_ikut = 0
                for lama, baru in rencana_aman:
                    anak_lainnya = cari_anak_lainnya(lama)
                    jalankan_perintah("UPDATE master_variabel SET nama_variabel=? WHERE nama_variabel=?", (baru, lama))
                    for nama_anak_lama, _, _ in anak_lainnya:
                        nama_anak_baru = nama_anak_lama.replace(lama, baru)
                        if not jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_anak_baru,)):
                            jalankan_perintah("UPDATE master_variabel SET nama_variabel=? WHERE nama_variabel=?", (nama_anak_baru, nama_anak_lama))
                            jumlah_anak_ikut += 1
                pesan_anak = f" ({jumlah_anak_ikut} variabel 'Lainnya' anak ikut disesuaikan otomatis)" if jumlah_anak_ikut else ""
                st.success(f"Selesai, {len(rencana_aman)} variabel berhasil di-rename{pesan_anak}.")
                st.rerun()
    st.stop()

if mode_kelola == "Export daftar variabel":
    st.markdown("### Export daftar variabel standar")
    st.caption("Ekspor daftar SEMUA variabel di database gabungan (nama, jumlah alias, cakupan survei), bisa pilih kecualikan variabel PII bila file-nya mau dibagikan ke luar.")

    kecualikan_pii = checkbox_persisten("Kecualikan variabel yang ditandai PII", "kecualikan_pii_export_variabel", True)

    query_export_var = "SELECT id_variabel, nama_variabel, COALESCE(mengandung_pii, 0) FROM master_variabel"
    if kecualikan_pii:
        query_export_var += " WHERE COALESCE(mengandung_pii, 0) = 0"
    query_export_var += " ORDER BY nama_variabel"
    daftar_var_export = jalankan_query(query_export_var)

    jumlah_pii_total = jalankan_query("SELECT COUNT(*) FROM master_variabel WHERE COALESCE(mengandung_pii, 0) = 1")[0][0]
    if jumlah_pii_total:
        st.caption(f"({jumlah_pii_total} variabel ditandai PII di database, {'dikecualikan' if kecualikan_pii else 'DISERTAKAN'} di export ini)")

    st.caption(f"{len(daftar_var_export)} variabel akan di-export")

    if st.button("Buat file Excel", type="primary", disabled=(len(daftar_var_export) == 0)):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["nama_variabel", "mengandung_pii", "jumlah_alias", "survei_yang_punya"])
        for id_v, nama_v, is_pii in daftar_var_export:
            alias_info = jalankan_query(
                """SELECT ss.nama_survei FROM alias_variabel av
                   JOIN sumber_survei ss ON ss.id_survei = av.id_survei
                   WHERE av.id_variabel = ?""",
                (id_v,),
            )
            daftar_survei_txt = ", ".join(sorted(set(a[0] for a in alias_info)))
            ws.append([nama_v, "Ya" if is_pii else "Tidak", len(alias_info), daftar_survei_txt])
        for kolom in ws.columns:
            panjang = max((len(str(c.value)) for c in kolom if c.value), default=10)
            ws.column_dimensions[kolom[0].column_letter].width = min(panjang + 2, 60)
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        nama_file = "Daftar_Variabel_TanpaPII.xlsx" if kecualikan_pii else "Daftar_Variabel_LengkapDenganPII.xlsx"
        st.download_button(
            f"Download {nama_file}", data=buf, file_name=nama_file,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    st.stop()

if mode_kelola == "Cek duplikat dalam 1 file":
    kol_judul_r2, kol_info_r2 = st.columns([5, 1])
    kol_judul_r2.markdown("### Kode standar yang terisi lebih dari 1 kolom dari file yang sama")
    with kol_info_r2.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Idealnya 1 variabel standar hanya terisi 1 kolom per survei (kecuali evaluasi entitas, yang memang "
            "sengaja beda). Bila ada lebih dari 1, kemungkinan besar 2 pertanyaan BEDA yang KELIRU "
            "digabung jadi 1 variabel, perlu dicek manual."
        )

    duplikat = jalankan_query("""
        SELECT av.id_variabel, mv.nama_variabel, av.id_survei, ss.nama_survei, COUNT(*) as jumlah
        FROM alias_variabel av
        JOIN master_variabel mv ON mv.id_variabel = av.id_variabel
        JOIN sumber_survei ss ON ss.id_survei = av.id_survei
        GROUP BY av.id_variabel, av.id_survei
        HAVING COUNT(*) > 1
        ORDER BY jumlah DESC, mv.nama_variabel
    """)

    if not duplikat:
        st.success("Tidak ada duplikat ditemukan, semua variabel hanya terisi 1 kolom per survei.")
    else:
        st.warning(f"Ditemukan {len(duplikat)} kombinasi variabel+survei yang duplikat.")
        jump_ke_atas_bawah("cek_duplikat_variabel")
        for id_variabel_d, nama_variabel_d, id_survei_d, nama_survei_d, jumlah_d in duplikat:
            with st.container(border=True):
                st.markdown(f"**{nama_variabel_d}**, survei **{nama_survei_d}** ({jumlah_d} kolom)")
                daftar_alias_d = jalankan_query(
                    "SELECT id_alias, kode_asli, label_asli_ternormalisasi FROM alias_variabel WHERE id_variabel=? AND id_survei=?",
                    (id_variabel_d, id_survei_d),
                )
                for id_alias_d, kode_d, label_d in daftar_alias_d:
                    kol_info_d, kol_hapus_d = st.columns([5, 1.3])
                    kol_info_d.markdown(f"`{kode_d}`, {label_d or '(label kosong)'}")


                    with kol_hapus_d.popover("Hapus kolom ini", width="stretch"):
                        st.caption(f"Hapus `{kode_d}` dari variabel ini? Ini LANGSUNG permanen (tidak tercatat di Riwayat, tidak bisa di-undo).")
                        if st.button("Ya, hapus", key=f"hapus_dup_{id_alias_d}", type="primary"):
                            jalankan_perintah("DELETE FROM alias_variabel WHERE id_alias=?", (id_alias_d,))
                            sisa = jalankan_query("SELECT COUNT(*) FROM alias_variabel WHERE id_variabel=?", (id_variabel_d,))[0][0]
                            if sisa == 0:
                                jalankan_perintah("DELETE FROM master_variabel WHERE id_variabel=?", (id_variabel_d,))
                            st.success(f"'{kode_d}' dihapus dari variabel ini.")
                            st.rerun()

                    with st.expander(f"Pisahkan `{kode_d}` jadi variabel baru"):
                        st.caption(
                            "Bila kode ini sebenarnya pertanyaan BEDA yang keliru tertumpuk ke variabel yang "
                            "sama, pisahkan jadi variabel sendiri. Kode lain yang BERBASIS SAMA (anak SET "
                            "_SET_N dan Lainnya) ikut terpisah otomatis; kode yang tidak "
                            "sebasis TETAP di variabel lama, tidak tersentuh."
                        )
                        nama_baru_pisah = st.text_input(
                            "Nama variabel baru untuk kode ini (+ anaknya bila ada)",
                            key=f"nama_pisah_{id_alias_d}",
                        )
                        if st.button("Pisahkan", key=f"btn_pisah_{id_alias_d}", type="primary"):
                            if not nama_baru_pisah.strip():
                                st.error("Isi dulu nama variabel barunya.")
                            else:
                                hasil_pisah = pisahkan_variabel_duplikat(id_survei_d, kode_d, nama_baru_pisah.strip())
                                if hasil_pisah["berhasil"]:
                                    st.success(hasil_pisah["pesan"])
                                    with st.expander("Rincian yang ikut terpisah", expanded=True):
                                        for kode_r, posisi_r, nama_r in hasil_pisah["rencana"]:
                                            st.caption(f"`{kode_r}` -> `{nama_r}`")
                                    st.rerun()
                                else:
                                    st.error(hasil_pisah["pesan"])
        jump_ke_atas_bawah_penutup("cek_duplikat_variabel")
    st.stop()

if mode_kelola == "Hapus variabel kosong":
    kol_judul_r3, kol_info_r3 = st.columns([5, 1])
    kol_judul_r3.markdown("### Variabel yang tidak punya kolom sama sekali (0 alias)")
    with kol_info_r3.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Biasanya sisa dari proses pisah/gabung SET (misal posisi SET_13/14 yang ternyata tidak terpakai "
            "karena keluarga aslinya hanya sampai posisi 12), aman dihapus, tidak berpengaruh ke data manapun."
        )

    kosong = jalankan_query("""
        SELECT mv.id_variabel, mv.nama_variabel FROM master_variabel mv
        LEFT JOIN alias_variabel av ON av.id_variabel = mv.id_variabel
        WHERE av.id_alias IS NULL
        ORDER BY mv.nama_variabel
    """)

    if not kosong:
        st.success("Tidak ada variabel kosong, semua variabel punya minimal 1 kolom yang menempel.")
    else:
        st.warning(f"Ditemukan {len(kosong)} variabel kosong.")


        konfirmasi_hapus_kosong = st.text_input(
            "Ketik HAPUS VARIABEL KOSONG untuk konfirmasi", key="konfirmasi_hapus_var_kosong",
        )
        if st.button(
            f"Hapus SEMUA {len(kosong)} variabel kosong ini sekaligus", type="primary",
            disabled=(konfirmasi_hapus_kosong != "HAPUS VARIABEL KOSONG"),
        ):
            jumlah_terhapus = 0
            for id_v, _nama_v in kosong:

                sisa = jalankan_query("SELECT COUNT(*) FROM alias_variabel WHERE id_variabel=?", (id_v,))[0][0]
                if sisa == 0:
                    jalankan_perintah("DELETE FROM master_variabel WHERE id_variabel=?", (id_v,))
                    jumlah_terhapus += 1
            st.success(f"{jumlah_terhapus} variabel kosong berhasil dihapus.")
            st.rerun()

        st.divider()
        jump_ke_atas_bawah("hapus_variabel_kosong")
        for id_v, nama_v in kosong:
            kol_info_k, kol_hapus_k = st.columns([5, 1.3])
            kol_info_k.markdown(f"`{nama_v}`")
            if kol_hapus_k.button("Hapus ini", key=f"hapus_kosong_{id_v}", width="stretch"):
                sisa = jalankan_query("SELECT COUNT(*) FROM alias_variabel WHERE id_variabel=?", (id_v,))[0][0]
                if sisa == 0:
                    jalankan_perintah("DELETE FROM master_variabel WHERE id_variabel=?", (id_v,))
                    st.success(f"'{nama_v}' dihapus.")
                else:
                    st.error(f"'{nama_v}' ternyata sudah ada {sisa} kolom menempel, dibatalkan, tidak jadi dihapus.")
                st.rerun()
        jump_ke_atas_bawah_penutup("hapus_variabel_kosong")
    st.stop()

if mode_kelola == "Gabung 2 variabel":
    kol_judul_r4, kol_info_r4 = st.columns([5, 1])
    kol_judul_r4.markdown("### Gabungkan 2 variabel yang seharusnya 1")
    with kol_info_r4.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Kebalikan dari 'Pisahkan', dipakai bila 2 variabel BEDA ternyata merujuk ke pertanyaan yang SAMA "
            "(misal kebetulan mendapat nama berbeda, atau terlanjur disetujui terpisah). Semua kolom milik "
            "variabel KEDUA dipindah ke variabel PERTAMA, variabel kedua yang jadi kosong dihapus otomatis."
        )

    semua_nama_variabel = [r[0] for r in jalankan_query("SELECT nama_variabel FROM master_variabel ORDER BY nama_variabel")]

    kol_pilih_a, kol_pilih_b = st.columns(2)
    nama_a_pilih = kol_pilih_a.selectbox("Variabel PERTAMA (nama ini yang dipertahankan)", [""] + semua_nama_variabel, key="gabung_pilih_a")
    nama_b_pilih = kol_pilih_b.selectbox("Variabel KEDUA (akan digabung ke yang pertama)", [""] + semua_nama_variabel, key="gabung_pilih_b")

    if nama_a_pilih and nama_b_pilih:
        if nama_a_pilih == nama_b_pilih:
            st.error("Pilih 2 variabel yang BEDA.")
        else:
            cek_gabung = cek_sebelum_gabung_variabel(nama_a_pilih, nama_b_pilih)
            if "error" in cek_gabung:
                st.error(cek_gabung["error"])
            else:
                kol_jml1, kol_jml2 = st.columns(2)
                kol_jml1.metric(f"Kolom di '{nama_a_pilih}'", cek_gabung["jumlah_alias_a"])
                kol_jml2.metric(f"Kolom di '{nama_b_pilih}'", cek_gabung["jumlah_alias_b"])

                for p in cek_gabung["peringatan"]:
                    st.warning(p)

                nama_final_gabung = st.text_input(
                    "Nama variabel hasil gabungan", value=nama_a_pilih, key="gabung_nama_final",
                    help="Default-nya nama variabel PERTAMA. Bisa diganti ke nama lain (misal nama yang lebih rapi) bila mau.",
                )
                label_konfirmasi = "Gabungkan" if not cek_gabung["peringatan"] else "Tetap gabungkan (meski ada peringatan di atas)"
                icon_konfirmasi = ":material/check_circle:" if not cek_gabung["peringatan"] else ":material/warning:"
                if st.button(label_konfirmasi, type="primary", icon=icon_konfirmasi, key="btn_gabung_eksekusi"):
                    hasil_gabung = gabungkan_variabel(nama_a_pilih, nama_b_pilih, nama_final_gabung.strip())
                    if hasil_gabung["berhasil"]:
                        st.success(hasil_gabung["pesan"])
                        st.rerun()
                    else:
                        st.error(hasil_gabung["pesan"])
    st.stop()

if mode_kelola == "Pisahkan alias (beda topik)":
    kol_judul_p, kol_info_p = st.columns([5, 1])
    kol_judul_p.markdown("### Pisahkan 1 kolom dari variabel yang tertumpuk beda topik")
    with kol_info_p.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Kadang 1 variabel kebetulan mencampur alias dari survei berbeda yang teksnya mirip/generik "
            "tapi sebenarnya topiknya BEDA (misal 'siapa yang akan dipilih di antara nama-nama berikut' "
            "bisa soal Puskesmas ATAU Rumah Sakit, teksnya nyaris identik). Di sini bisa dipisahkan: kolom "
            "yang salah tertumpuk dikeluarkan jadi variabel baru sendiri, dipindah ke variabel lain yang "
            "sudah ada, atau dihapus permanen bila memang salah masuk. Semua aksi di sini DICATAT & BISA "
            "DIBATALKAN (undo), per survei asalnya masing-masing."
        )

    kata_cari_pisah = st.text_input(
        "Cari variabel (nama atau isi pertanyaan)", key="cari_variabel_pisah",
        placeholder="misal: rumah sakit daerah",
        help="Pencarian universal, abaikan underscore, besar/kecil huruf, dan urutan kata.",
    )

    if kata_cari_pisah.strip():
        hasil_cari_pisah = cari_variabel_untuk_dipisah(kata_cari_pisah, n=30)
        if not hasil_cari_pisah:
            st.info("Tidak ditemukan variabel yang cocok.")
        for i, hv in enumerate(hasil_cari_pisah):
            with st.container(border=True):
                kol_kiri_p, kol_tombol_p = st.columns([6, 1.6])
                kol_kiri_p.markdown(f"`{hv['nama_variabel']}`")
                if hv["contoh_label"]:
                    kol_kiri_p.caption(hv["contoh_label"])
                ket_p = f"{hv['jumlah_alias']} kolom, dari {hv['jumlah_survei_beda']} survei berbeda"
                if hv["jumlah_survei_beda"] > 1:
                    kol_kiri_p.caption(f":material/warning: {ket_p}, patut dicek, bisa jadi topiknya tercampur")
                else:
                    kol_kiri_p.caption(ket_p)
                if kol_tombol_p.button("Lihat alias", key=f"lihat_alias_pisah_{i}", width="stretch"):
                    st.session_state["_variabel_terpilih_pisah"] = hv["nama_variabel"]
                    st.rerun()

    st.divider()
    variabel_terpilih_pisah = st.session_state.get("_variabel_terpilih_pisah")
    if not variabel_terpilih_pisah:
        st.caption("Cari & klik \"Lihat alias\" di salah satu variabel di atas untuk mulai.")
        st.stop()

    daftar_alias_pisah = ambil_alias_untuk_variabel(variabel_terpilih_pisah)
    if not daftar_alias_pisah:
        st.warning(f"Variabel '{variabel_terpilih_pisah}' tidak ditemukan lagi (mungkin sudah diubah/dihapus barusan).")
        st.session_state.pop("_variabel_terpilih_pisah", None)
        st.stop()

    kol_judul_var, kol_tutup_var = st.columns([5, 1.5])
    kol_judul_var.markdown(f"#### Alias milik `{variabel_terpilih_pisah}` ({len(daftar_alias_pisah)} kolom)")
    if kol_tutup_var.button("Tutup, cari variabel lain", icon=":material/close:", width="stretch"):
        st.session_state.pop("_variabel_terpilih_pisah", None)
        st.rerun()

    tampilkan_notifikasi("pisah_alias")
    jump_ke_atas_bawah("daftar_alias_pisah")
    for a in daftar_alias_pisah:
        label_survei_a = label_survei_lengkap(a["nama_survei"], a["tahun_survei"], a["bulan_survei"], a["id_survei"])
        with st.container(border=True):
            st.markdown(f"**{label_survei_a}**, kode `{a['kode_asli']}`")
            st.caption(a["label_asli_mentah"] or "(label kosong)")

            with st.expander("Pisahkan kolom ini", icon=":material/call_split:"):
                _opsi_aksi_pisah = [
                    ":material/add_circle: Jadikan variabel baru",
                    ":material/swap_horiz: Cocokkan ke variabel lain",
                    ":material/delete: Hapus permanen",
                ]
                aksi_pisah = st.radio(
                    "Mau diapakan?", _opsi_aksi_pisah, key=f"aksi_pisah_{a['id_alias']}",
                    horizontal=True, label_visibility="collapsed",
                )

                if aksi_pisah == _opsi_aksi_pisah[0]:
                    st.caption(
                        "Buat variabel standar baru yang isinya hanya kolom ini, tetap dicatat lognya "
                        "(per survei ini) dan bisa dibatalkan (undo) lewat 'Riwayat pisah/hapus alias' di bawah "
                        "bila salah pilih nama."
                    )
                    nama_baru_pisah = st.text_input(
                        "Nama variabel baru", key=f"nama_baru_pisah_{a['id_alias']}",
                        placeholder="misal: KEPUASAN_RUMAH_SAKIT_DAERAH",
                    )
                    if st.button(
                        "Pisahkan jadi variabel baru", key=f"btn_var_baru_pisah_{a['id_alias']}",
                        type="primary", disabled=not nama_baru_pisah.strip(),
                    ):
                        hasil_p = pisahkan_alias_jadi_variabel_baru(a["id_alias"], nama_baru_pisah, NAMA_PENINJAU_KV)
                        if hasil_p["berhasil"]:
                            set_notifikasi("pisah_alias", hasil_p["pesan"])
                        else:
                            set_notifikasi("pisah_alias", hasil_p["pesan"], tipe="error")
                        st.rerun()

                elif aksi_pisah == _opsi_aksi_pisah[1]:
                    st.caption(
                        "Pencarian universal (kode standar ATAU isi pertanyaan, abaikan underscore/besar-kecil/"
                        "urutan kata), SAMA seperti pencarian manual di Review Pencocokan. Tetap dicatat lognya "
                        "(per survei ini) dan bisa dibatalkan (undo) lewat 'Riwayat pisah/hapus alias' di bawah "
                        "bila salah pilih tujuan."
                    )
                    kata_cocok_pisah = st.text_input(
                        "Cari variabel tujuan", key=f"cari_tujuan_pisah_{a['id_alias']}",
                        placeholder="misal: rumah sakit", label_visibility="collapsed",
                    )
                    if kata_cocok_pisah.strip():
                        hasil_cocok_pisah = cari_kode_standar_manual(kata_cocok_pisah, a["id_survei"], n=20)
                        hasil_cocok_pisah = [h for h in hasil_cocok_pisah if h["nama_variabel"] != variabel_terpilih_pisah]
                        if not hasil_cocok_pisah:
                            st.caption("Tidak ditemukan variabel tujuan yang cocok.")
                        for j, h in enumerate(hasil_cocok_pisah):
                            with st.container(border=True):
                                kol_kiri_hc, kol_tombol_hc = st.columns([5, 1.3])
                                kol_kiri_hc.markdown(f"`{h['nama_variabel']}`")
                                if h["label_tampil"]:
                                    kol_kiri_hc.caption(h["label_tampil"])
                                konfirmasi_bentrok_pisah = True
                                if h["sudah_dipakai_survei_ini"]:
                                    daftar_bentrok_pisah = ", ".join(f"`{k}`" for k in h["kode_bentrok"])
                                    kol_kiri_hc.warning(
                                        f"Variabel ini sudah punya {len(h['kode_bentrok'])} kolom dari file/survei "
                                        f"yang sama ({daftar_bentrok_pisah}). Silakan cek kembali pertanyaannya, "
                                        "biasanya 1 kode standar hanya dipakai 1 kolom per file.",
                                        icon=":material/warning:",
                                    )
                                    konfirmasi_bentrok_pisah = kol_kiri_hc.checkbox(
                                        "Saya sudah cek, tetap hubungkan ke sini",
                                        key=f"konfirmasi_bentrok_pisah_{a['id_alias']}_{j}",
                                    )
                                if kol_tombol_hc.button(
                                    "Pilih", key=f"pilih_tujuan_pisah_{a['id_alias']}_{j}",
                                    width="stretch", disabled=not konfirmasi_bentrok_pisah,
                                ):
                                    hasil_h = hubungkan_alias_ke_variabel_lain(a["id_alias"], h["nama_variabel"], NAMA_PENINJAU_KV)
                                    if hasil_h["berhasil"]:
                                        set_notifikasi("pisah_alias", hasil_h["pesan"])
                                    else:
                                        set_notifikasi("pisah_alias", hasil_h["pesan"], tipe="error")
                                    st.rerun()

                else:
                    st.caption(
                        "Kolom ini dihapus PERMANEN dari variabel standar manapun (bukan hanya dilewati), "
                        "tapi tetap dicatat lognya (per survei ini) dan bisa dibatalkan (undo) bila salah."
                    )
                    konfirmasi_hapus_pisah = konfirmasi_ketik_nama(a["kode_asli"], f"hapus_alias_pisah_{a['id_alias']}")
                    if st.button(
                        "Ya, hapus permanen", key=f"btn_hapus_pisah_{a['id_alias']}",
                        type="primary", disabled=not konfirmasi_hapus_pisah,
                    ):
                        hasil_hps = hapus_alias_permanen(a["id_alias"], NAMA_PENINJAU_KV)
                        if hasil_hps["berhasil"]:
                            set_notifikasi("pisah_alias", hasil_hps["pesan"])
                        else:
                            set_notifikasi("pisah_alias", hasil_hps["pesan"], tipe="error")
                        st.rerun()
    jump_ke_atas_bawah_penutup("daftar_alias_pisah")


    survei_terkait_pisah = sorted({(a["id_survei"], label_survei_lengkap(a["nama_survei"], a["tahun_survei"], a["bulan_survei"], a["id_survei"])) for a in daftar_alias_pisah})
    if survei_terkait_pisah:
        with st.expander(":material/history: Riwayat pisah/hapus alias (per survei)"):
            for id_survei_riw, label_survei_riw in survei_terkait_pisah:
                log_riw = ambil_log_pisah_alias(id_survei_riw)
                if not log_riw:
                    continue
                st.markdown(f"**{label_survei_riw}**")
                for lg in log_riw:
                    ket_tujuan = f" -> '{lg['nama_variabel_tujuan']}'" if lg["nama_variabel_tujuan"] else " (dihapus)"
                    kol_log_kiri, kol_log_kanan = st.columns([5, 1.5])
                    status_pulih = " _(sudah dibatalkan)_" if lg["dipulihkan"] else ""
                    kol_log_kiri.caption(
                        f"`{lg['kode_asli']}` dari '{lg['nama_variabel_asal']}'{ket_tujuan}, {lg['waktu']}"
                        f"{(' oleh ' + lg['peninjau']) if lg['peninjau'] else ''}{status_pulih}"
                    )
                    if not lg["dipulihkan"]:
                        if kol_log_kanan.button("Batalkan", key=f"undo_pisah_{lg['id_log']}", width="stretch"):
                            hasil_undo = pulihkan_log_pisah_alias(lg["id_log"])
                            if hasil_undo["berhasil"]:
                                st.toast(hasil_undo["pesan"], icon=":material/undo:")
                                st.rerun()
                            else:
                                st.error(hasil_undo["pesan"])
                st.divider()
    st.stop()

semua_survei = jalankan_query("SELECT id_survei, nama_survei FROM sumber_survei ORDER BY id_survei")
if not semua_survei:
    st.info("Belum ada survei terdaftar.")
    st.stop()

kol1, kol2, kol3 = st.columns([2, 2, 2])
kata_cari = text_input_persisten("Cari nama variabel", "kata_cari_kelola_variabel", placeholder="misal: JENIS_KELAMIN", kolom=kol1)

opsi_urutan = ["Urutan dibuat (id_variabel)"] + [f"Struktur {nama}" for _, nama in semua_survei]
urutan_pilihan = selectbox_persisten("Urutkan berdasarkan", opsi_urutan, "urutan_kelola_variabel", opsi_urutan[0], kolom=kol2)

hanya_bentrok = checkbox_persisten(
    "Hanya yang posisinya jauh beda", "hanya_bentrok_kelola_variabel", False, kolom=kol3,
    help="Variabel yang rentang posisinya antar survei > 15, kandidat perlu dicek ulang.",
)

kol_tinggi, kol_ket = st.columns([2, 4])
_OPSI_TINGGI = ["Ringkas (5 baris)", "Sedang (15 baris)", "Lebar (30 baris)", "Semua"]
tinggi_pilihan = select_slider_persisten("Tinggi tabel", _OPSI_TINGGI, "tinggi_tabel_kelola_variabel", _OPSI_TINGGI[0], kolom=kol_tinggi)
TINGGI_BARIS_PX = 36
peta_tinggi = {
    "Ringkas (5 baris)": TINGGI_BARIS_PX * 6,
    "Sedang (15 baris)": TINGGI_BARIS_PX * 16,
    "Lebar (30 baris)": TINGGI_BARIS_PX * 31,
}

data_variabel = jalankan_query("SELECT id_variabel, nama_variabel FROM master_variabel ORDER BY id_variabel")
if kata_cari:
    data_variabel = [v for v in data_variabel if cocok_pencarian(kata_cari, v[1])]

if not data_variabel:
    st.info("Tidak ada variabel yang cocok.")
    st.stop()

semua_alias = jalankan_query("SELECT id_variabel, id_survei, kode_asli, urutan_dalam_survei FROM alias_variabel")
peta_per_variabel = {}
for id_v, id_s, kode, urutan in semua_alias:
    peta_per_variabel.setdefault(id_v, {})[id_s] = (kode, urutan)

baris_tabel = []
for id_variabel, nama_variabel in data_variabel:
    peta = peta_per_variabel.get(id_variabel, {})
    baris = {"Variabel standar": nama_variabel, "_id": id_variabel}
    posisi_terisi = []
    for id_survei, nama_survei in semua_survei:
        if id_survei in peta:
            kode, urutan = peta[id_survei]
            baris[nama_survei] = f"{kode}  (#{urutan})" if urutan is not None else f"{kode}  (posisi ?)"
            if urutan is not None:
                posisi_terisi.append(urutan)
        else:
            baris[nama_survei] = ""
    baris["_rentang_posisi"] = (max(posisi_terisi) - min(posisi_terisi)) if len(posisi_terisi) >= 2 else 0
    baris_tabel.append(baris)

df = pd.DataFrame(baris_tabel)

if urutan_pilihan == "Urutan dibuat (id_variabel)":
    df = df.sort_values("_id")
else:
    nama_survei_anchor = urutan_pilihan.replace("Struktur ", "")
    id_survei_anchor = next(id_ for id_, nama in semua_survei if nama == nama_survei_anchor)

    def _ambil_urutan_anchor(id_variabel):
        pasangan = peta_per_variabel.get(id_variabel, {}).get(id_survei_anchor)
        return pasangan[1] if pasangan and pasangan[1] is not None else 10**9

    df["_urutan_anchor"] = df["_id"].apply(_ambil_urutan_anchor)
    df = df.sort_values("_urutan_anchor")

if hanya_bentrok:
    df = df[df["_rentang_posisi"] > 15]

df_tampil = df[["Variabel standar"] + [nama for _, nama in semua_survei]]
st.caption(f"{len(df_tampil)} variabel ditampilkan")

kwargs_tinggi = {} if tinggi_pilihan == "Semua" else {"height": peta_tinggi[tinggi_pilihan]}
st.dataframe(df_tampil, width="stretch", hide_index=True, **kwargs_tinggi)

st.divider()
st.subheader("Detail & edit 1 variabel")
_opsi_nama_dipilih = df_tampil["Variabel standar"].tolist()
nama_dipilih = selectbox_persisten("Pilih variabel", _opsi_nama_dipilih, "nama_dipilih_kelola_variabel", _opsi_nama_dipilih[0]) if _opsi_nama_dipilih else None
if nama_dipilih:
    id_variabel_dipilih = next(v[0] for v in data_variabel if v[1] == nama_dipilih)

    with st.expander("Ganti nama variabel ini"):
        nama_baru_kv = st.text_input("Nama baru", value=nama_dipilih, key=f"rename_kv_{nama_dipilih}")
        anak_kv = cari_anak_lainnya(nama_dipilih)
        if anak_kv:
            st.caption(f"Terdeteksi {len(anak_kv)} variabel anak (Lainnya/SET) dari variabel ini, namanya ikut disesuaikan otomatis bila dicentang:")
            for na, _, _ in anak_kv:
                st.caption(f"  - `{na}`")
            ikutkan_anak_kv = st.checkbox("Ikutkan rename ke anak-anak di atas", value=True, key=f"anak_kv_{nama_dipilih}")
        else:
            ikutkan_anak_kv = False
        if st.button("Simpan nama baru", key=f"simpan_rename_kv_{nama_dipilih}"):
            nama_baru_bersih = nama_baru_kv.strip()
            if not nama_baru_bersih or nama_baru_bersih == nama_dipilih:
                st.error("Isi dulu nama baru yang beda dari nama saat ini.")
            elif jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_baru_bersih,)):
                st.error(f"Nama '{nama_baru_bersih}' sudah dipakai variabel lain.")
            else:
                jalankan_perintah("UPDATE master_variabel SET nama_variabel=? WHERE nama_variabel=?", (nama_baru_bersih, nama_dipilih))
                jumlah_anak_ikut = 0
                if ikutkan_anak_kv:
                    for nama_anak_lama, _, _ in anak_kv:
                        nama_anak_baru = nama_anak_lama.replace(nama_dipilih, nama_baru_bersih)
                        if not jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_anak_baru,)):
                            jalankan_perintah("UPDATE master_variabel SET nama_variabel=? WHERE nama_variabel=?", (nama_anak_baru, nama_anak_lama))
                            jumlah_anak_ikut += 1
                pesan_anak_kv = f" ({jumlah_anak_ikut} anak ikut disesuaikan)" if jumlah_anak_ikut else ""
                st.success(f"Nama diganti jadi '{nama_baru_bersih}'{pesan_anak_kv}.")
                st.rerun()

    daftar_alias = jalankan_query(
        """SELECT av.id_alias, ss.nama_survei, av.kode_asli, av.urutan_dalam_survei, av.label_asli_ternormalisasi
           FROM alias_variabel av JOIN sumber_survei ss ON ss.id_survei = av.id_survei
           WHERE av.id_variabel = ? ORDER BY ss.nama_survei""",
        (id_variabel_dipilih,),
    )
    st.caption(f"{len(daftar_alias)} kolom asli tergabung ke variabel ini")
    for id_alias, nama_survei, kode, urutan, label_txt in daftar_alias:
        with st.container(border=True):
            kol_info, kol_urutan, kol_tombol = st.columns([4, 1.5, 1.2])
            kol_info.markdown(f"**{nama_survei}**, `{kode}`")
            kol_info.caption(label_txt or "(label kosong)")
            urutan_baru = kol_urutan.number_input(
                "Posisi", value=int(urutan) if urutan is not None else 0,
                min_value=0, key=f"urutan_{id_alias}", label_visibility="collapsed",
            )
            if kol_tombol.button("Simpan posisi", key=f"simpan_urutan_{id_alias}", width="stretch"):
                jalankan_perintah("UPDATE alias_variabel SET urutan_dalam_survei=? WHERE id_alias=?", (urutan_baru, id_alias))
                st.success("Posisi diperbarui.")
                st.rerun()
