import sys
import os

import streamlit as st
import pandas as pd
import json
import re
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, jalankan_perintah, opsi_survei_lengkap
from app_lib.ui_theme import (
    inject_custom_css, header_dengan_logo, tabs_persisten, selectbox_persisten,
    multiselect_persisten, segmented_control_persisten,
    mulai_job_latar, ambil_hasil_job, set_notifikasi, dismiss_notifikasi, tampilkan_notifikasi,
)
from app_lib.mesin_decode import decode_survei, status_data_decode, hapus_data_decode
from inti import algoritma_pencocokan_variabel as cw
from inti import db_koneksi_jawaban
from app_lib import konteks

inject_custom_css()
header_dengan_logo("Decode Data")

def _normalisasi_teks_pilihan(teks):
    t = (teks or "").lower().strip()
    t = re.sub(r"[.,;:!?()\-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _kelompokkan_jenis_skala(baris_skala):
    per_variabel = defaultdict(list)
    for id_s, nv, dp in baris_skala:
        per_variabel[nv].append((id_s, dp))
    hasil = {}
    for nv, anggota in per_variabel.items():
        pola_ke_jenis = {}
        for id_s, dp in anggota:
            try:
                parsed = json.loads(dp) if dp else {}
            except (json.JSONDecodeError, TypeError):
                parsed = {}
            kunci = frozenset((k, _normalisasi_teks_pilihan(v)) for k, v in parsed.items())
            if kunci not in pola_ke_jenis:
                pola_ke_jenis[kunci] = f"Jenis {len(pola_ke_jenis) + 1}"
            hasil[(id_s, nv)] = pola_ke_jenis[kunci]
    return hasil


_OPSI_TAB_DECODE = ["Tarik Data", "Lihat Database", "Info Skala"]
tab_tarik, tab_lihat, tab_skala = tabs_persisten(_OPSI_TAB_DECODE, "tab_decode_data", _OPSI_TAB_DECODE[0])

with tab_tarik:
    st.caption(
        "Tarik isi jawaban responden dari file sumber untuk setiap kolom yang sudah punya nama variabel. "
        "Kolom yang belum ditinjau tidak ikut tertarik.",
        help="Selesaikan dulu pencocokan kolomnya di halaman Review Pencocokan.",
    )

    daftar_survei_lengkap = opsi_survei_lengkap()
    if not daftar_survei_lengkap:
        st.info("Belum ada survei terdaftar.")
        st.stop()


    peta_survei = {label: id_s for label, id_s, _nama in daftar_survei_lengkap}
    _opsi_survei_tarik = list(peta_survei.keys())
    pilihan = selectbox_persisten("Survei", _opsi_survei_tarik, "survei_tarik_decode", _opsi_survei_tarik[0])
    id_survei = peta_survei[pilihan]


    baris_file = jalankan_query(
        "SELECT file_sumber_decode, file_sumber FROM sumber_survei WHERE id_survei=?", (id_survei,)
    )
    file_decode_skrg, file_crosswalk = baris_file[0] if baris_file else (None, None)
    file_dipakai = file_decode_skrg or file_crosswalk
    file_valid = file_dipakai and os.path.exists(file_dipakai)

    st.markdown("### File sumber")
    if file_valid:


        label_asal = "diunggah khusus untuk ini" if file_decode_skrg else "dipakai otomatis dari file pencocokan"
        st.success(f"File siap dipakai ({label_asal}): `{os.path.basename(file_dipakai)}`")
        with st.expander("Ganti file ini"):
            st.caption("Hanya diisi bila file di atas keliru. Bila sudah benar, langsung lanjut ke \"Tarik Semua Jawaban\" di bawah.")
            file_upload = st.file_uploader("Upload file pengganti", type=["sav", "xlsx", "csv"], key=f"upload_decode_{id_survei}")
    else:
        if file_dipakai:
            st.warning(f"File tersimpan ('{os.path.basename(file_dipakai)}') tidak ditemukan lagi di lokasi itu. Unggah ulang di bawah.")
        else:
            st.warning("Survei ini belum punya file sumber. Unggah berkas datanya di bawah.")
        file_upload = st.file_uploader("Upload file untuk survei ini", type=["sav", "xlsx", "csv"], key=f"upload_decode_{id_survei}")


    _kunci_proses = f"_upload_diproses_{id_survei}"
    sudah_diproses = file_upload is not None and st.session_state.get(_kunci_proses) == file_upload.file_id
    if file_upload is not None and not sudah_diproses:
        path_simpan = os.path.join(konteks.sub_dir("berkas_decode"), f"{id_survei}{os.path.splitext(file_upload.name)[1].lower()}")
        with open(path_simpan, "wb") as f:
            f.write(file_upload.getbuffer())


        st.session_state[_kunci_proses] = file_upload.file_id


        try:
            kode_di_file = set(cw.baca_header_universal(path_simpan)[0])
            kode_diharapkan = {r[0] for r in jalankan_query(
                "SELECT DISTINCT kode_asli FROM alias_variabel WHERE id_survei=?", (id_survei,)
            )}
            cocok = kode_di_file & kode_diharapkan
            if kode_diharapkan and not cocok:
                st.error(
                    f"File ini sepertinya file survei lain. Tidak satu pun dari {len(kode_diharapkan)} kode kolom "
                    f"yang sudah dicocokkan untuk survei ini ditemukan di file yang diunggah, sehingga tidak disimpan."
                )
                os.remove(path_simpan)
            else:
                jalankan_perintah("UPDATE sumber_survei SET file_sumber_decode=? WHERE id_survei=?", (path_simpan, id_survei))
                pesan_cocok = f" ({len(cocok)}/{len(kode_diharapkan)} kode kolom yang sudah dicocokkan ditemukan di file ini)" if kode_diharapkan else ""
                st.success(f"File tersimpan untuk survei ini{pesan_cocok}.")
                st.rerun()
        except Exception as e:
            st.error(f"Gagal baca file yang diupload: {e}")
            if os.path.exists(path_simpan):
                os.remove(path_simpan)

    st.divider()

    try:
        conn_j = db_koneksi_jawaban.buka_koneksi()
        cur_j = conn_j.cursor()
        cur_j.execute(
            "SELECT terakhir_decode, jumlah_variabel_ditarik, jumlah_baris_jawaban, jumlah_dilewati FROM status_decode_survei WHERE id_survei=?",
            (id_survei,),
        )
        status = cur_j.fetchone()
        conn_j.close()
    except Exception as e:
        st.error(f"Database jawaban tidak dapat dibuka: {e}")
        st.stop()

    if status:
        terakhir, jml_var, jml_jawaban, jml_lewat = status
        st.success(f"Terakhir ditarik: **{terakhir}**, {jml_var} variabel, {jml_jawaban} jawaban tersimpan ({jml_lewat} kosong dilewati).")
        st.caption("Bila ada kolom yang baru saja diberi nama variabel sejak saat itu, tarik ulang agar ikut diperbarui.")
    else:
        st.info("Survei ini belum pernah ditarik jawabannya.")

    if file_valid:
        konfirmasi_tarik = st.checkbox(
            f"Saya sudah memeriksa, file `{os.path.basename(file_dipakai)}` ini benar untuk survei **{pilihan}**",
            key=f"konfirmasi_tarik_{id_survei}",
        )
    else:
        konfirmasi_tarik = False


    _kunci_job_decode = f"decode_tarik_{id_survei}"
    _hasil_job_decode = ambil_hasil_job(_kunci_job_decode)
    _kunci_hasil_decode_persisten = f"_hasil_decode_selesai_{id_survei}"
    if _hasil_job_decode and _hasil_job_decode.get("masih_jalan"):
        st.info("Sedang jalan di latar belakang (lihat progress + tombol Batalkan di sidebar).", icon=":material/hourglass_top:")
    elif _hasil_job_decode and _hasil_job_decode.get("selesai"):
        if _hasil_job_decode.get("dibatalkan"):
            set_notifikasi(_kunci_job_decode, "Penarikan dibatalkan sebelum sempat menulis apapun, aman, data lama tidak disentuh.", tipe="warning", icon=":material/cancel:")
        elif "error" in _hasil_job_decode:
            set_notifikasi(_kunci_job_decode, str(_hasil_job_decode["error"]), tipe="error")
        else:
            hasil = _hasil_job_decode["nilai"]
            if "error" in hasil:
                set_notifikasi(_kunci_job_decode, hasil["error"], tipe="error")
            else:


                st.session_state[_kunci_hasil_decode_persisten] = hasil
        st.rerun()
    tampilkan_notifikasi(_kunci_job_decode)

    _hasil_decode_persisten = st.session_state.get(_kunci_hasil_decode_persisten)
    if _hasil_decode_persisten:
        hasil = _hasil_decode_persisten
        if hasil["peringatan"]:
            st.warning(hasil["peringatan"])

        kol1, kol2, kol3 = st.columns(3)
        kol1.metric("Kolom di file", hasil["jumlah_kolom_file"])
        kol2.metric("Berhasil ditarik", hasil["jumlah_variabel"])
        jumlah_gagal = len(hasil["kolom_belum_dipetakan"]) + len(hasil["kolom_dipetakan_tak_ketemu"])
        kol3.metric("Belum/tidak tertarik", jumlah_gagal)

        st.success(f"{hasil['jumlah_responden']} responden x {hasil['jumlah_variabel']} variabel = {hasil['jumlah_jawaban']} jawaban tersimpan ({hasil['jumlah_dilewati_kosong']} kosong dilewati).")
        ket_id = "kolom nomor kuesioner asli" if hasil["sumber_id"] == "kuesioner_asli" else "nomor urut baris (fallback)"
        st.caption(f"Identitas responden dipakai: {ket_id}" + (f" (kolom `{hasil['kolom_responden']}`)" if hasil["kolom_responden"] else "") + ".")

        if hasil["kolom_dipetakan_tak_ketemu"]:
            with st.expander(f"{len(hasil['kolom_dipetakan_tak_ketemu'])} kolom sudah dicocokkan tapi tidak ditemukan di file ini", icon=":material/warning:", expanded=True):
                st.caption(
                    "Kolom ini sudah punya nama variabel, tapi kodenya tidak ada di berkas yang dipakai.",
                    help="Kemungkinan file ini berbeda versi atau struktur dari file yang dipakai untuk pencocokan, atau salah file yang diunggah.",
                )
                for kode, nama in hasil["kolom_dipetakan_tak_ketemu"]:
                    st.caption(f"`{kode}` seharusnya menjadi `{nama}`")

        if hasil["kolom_belum_dipetakan"]:
            with st.expander(f"{len(hasil['kolom_belum_dipetakan'])} kolom di file ini belum tertarik"):
                st.caption(
                    "Wajar bila pencocokan variabel survei ini belum selesai.",
                    help="Kolom ini akan otomatis ikut tertarik saat \"Tarik Semua Jawaban\" dijalankan ulang setelah pencocokannya dilanjutkan.",
                )
                for kode, ket in hasil["kolom_belum_dipetakan"]:
                    st.caption(f"`{kode}`: {ket}")

        if st.button("Hapus keterangan ini", icon=":material/close:", key=f"hapus_ket_decode_{id_survei}"):
            st.session_state.pop(_kunci_hasil_decode_persisten, None)
            st.rerun()

    if st.button("Tarik Semua Jawaban", type="primary", disabled=not (file_valid and konfirmasi_tarik)):
        dismiss_notifikasi(_kunci_job_decode)
        st.session_state.pop(_kunci_hasil_decode_persisten, None)
        mulai_job_latar(
            _kunci_job_decode, "Menarik jawaban berjalan", decode_survei, id_survei, estimasi_detik=12,
            halaman="pages_app/7_decode_data.py",
            konteks_halaman={"_val_survei_tarik_decode": pilihan, "_val_tab_decode_data": "Tarik Data"},
        )
        st.rerun()

    st.divider()
    with st.expander("Zona berbahaya: hapus data jawaban survei ini"):
        st.caption(
            "Untuk kondisi seperti sempat menarik jawaban dengan file yang salah. Bersihkan data "
            "yang salah dulu sebelum mengunggah file yang benar dan menarik ulang.",
            help="Hanya menghapus data jawaban (database_jawaban.db), pencocokan di database_survei.db tidak ikut terhapus.",
        )
        status_skrg = status_data_decode(id_survei)
        tampilkan_notifikasi(f"hapus_decode_{id_survei}")
        if status_skrg["jumlah_responden"] == 0 and status_skrg["jumlah_jawaban"] == 0:
            st.caption("Survei ini belum punya data jawaban tersimpan, tidak ada yang perlu dihapus.")
        else:
            st.warning(
                f"{status_skrg['jumlah_responden']} responden, {status_skrg['jumlah_jawaban']} baris jawaban "
                f"akan DIHAPUS PERMANEN dari database_jawaban.db."
            )
            konfirmasi_hapus = st.text_input(f"Ketik \"hapus {pilihan}\" untuk konfirmasi", key=f"konfirmasi_hapus_decode_{id_survei}")
            if st.button(
                "Hapus data jawaban survei ini",
                key=f"tombol_hapus_decode_{id_survei}",
                disabled=(konfirmasi_hapus != f"hapus {pilihan}"),
            ):
                hapus_data_decode(id_survei)
                set_notifikasi(f"hapus_decode_{id_survei}", "Data jawaban survei ini sudah bersih. Unggah file yang benar di atas (bila perlu diganti), lalu tarik ulang.")
                st.rerun()


with tab_lihat:
    st.caption("Jelajahi SELURUH isi database_jawaban.db, lintas semua survei yang sudah di-decode. Bawaannya menampilkan SEMUA data; pakai filter di bawah untuk mempersempit.")


    try:
        conn_v = db_koneksi_jawaban.buka_koneksi()
    except Exception as e:
        st.error(f"Database jawaban tidak dapat dibuka: {e}")
        st.stop()
    cur_v = conn_v.cursor()

    cur_v.execute("SELECT COUNT(*) FROM jawaban_responden")
    total_baris_jawaban = cur_v.fetchone()[0]
    if total_baris_jawaban == 0:
        st.info("Belum ada data sama sekali. Tarik jawaban minimal 1 survei dulu di tab 'Tarik Data'.")
        conn_v.close()
        st.stop()


    metadata_survei = jalankan_query("SELECT id_survei, nama_survei, tahun_survei, kabkota, provinsi FROM sumber_survei")
    peta_nama_survei = {r[0]: r[1] for r in metadata_survei}
    peta_tahun_survei = {r[0]: r[2] for r in metadata_survei}
    peta_kabkota_survei = {r[0]: r[3] for r in metadata_survei}
    peta_provinsi_survei = {r[0]: r[4] for r in metadata_survei}


    cur_v.execute("SELECT id_survei, nama_variabel, jumlah_pilihan, daftar_pilihan FROM skala_variabel")
    baris_skala_lihat = cur_v.fetchall()
    peta_jumlah_skala = {(r[0], r[1]): r[2] for r in baris_skala_lihat}
    peta_jenis_skala = _kelompokkan_jenis_skala([(r[0], r[1], r[3]) for r in baris_skala_lihat])

    cur_v.execute("SELECT COUNT(DISTINCT id_survei) FROM status_decode_survei")
    total_survei_decode = cur_v.fetchone()[0]
    cur_v.execute("SELECT COUNT(*) FROM (SELECT DISTINCT id_survei, id_responden FROM responden)")
    total_responden = cur_v.fetchone()[0]
    cur_v.execute("SELECT COUNT(DISTINCT nama_variabel) FROM jawaban_responden")
    total_variabel_unik = cur_v.fetchone()[0]

    kA, kB, kC, kD = st.columns(4)
    kA.metric("Survei sudah di-decode", total_survei_decode)
    kB.metric("Total responden", total_responden)
    kC.metric("Variabel unik", total_variabel_unik)
    kD.metric("Total baris jawaban", total_baris_jawaban)

    with st.expander(f"Rincian per survei ({total_responden} responden dari {total_survei_decode} survei, klik untuk lihat sebarannya)"):
        cur_v.execute("""
            SELECT id_survei, COUNT(DISTINCT id_responden) AS jml_responden, COUNT(DISTINCT nama_variabel) AS jml_variabel
            FROM jawaban_responden GROUP BY id_survei ORDER BY id_survei
        """)
        rincian = cur_v.fetchall()
        df_rincian = pd.DataFrame(rincian, columns=["id_survei", "jumlah_responden", "jumlah_variabel"])
        df_rincian.insert(1, "nama_survei", df_rincian["id_survei"].map(lambda i: peta_nama_survei.get(i, f"Survei #{i}")))
        st.dataframe(df_rincian, width="stretch", hide_index=True,
                     column_config={"id_survei": "id", "nama_survei": "Survei", "jumlah_responden": "Jumlah responden", "jumlah_variabel": "Jumlah variabel"})
        st.caption(f"Total dari tabel ini: {df_rincian['jumlah_responden'].sum()} responden (harus sama dengan {total_responden} di atas).")

    st.divider()


    cur_v.execute("SELECT id_survei, id_responden, nama_variabel, nilai_decode FROM jawaban_responden")
    baris_v = cur_v.fetchall()
    conn_v.close()

    df_v = pd.DataFrame(baris_v, columns=["id_survei", "id_responden", "nama_variabel", "nilai_decode"])
    df_v["nama_survei"] = df_v["id_survei"].map(lambda i: peta_nama_survei.get(i, f"Survei #{i}"))
    df_v["tahun"] = df_v["id_survei"].map(peta_tahun_survei)
    df_v["wilayah"] = df_v["id_survei"].map(peta_kabkota_survei)
    df_v["provinsi"] = df_v["id_survei"].map(peta_provinsi_survei)
    df_v["jumlah_skala"] = df_v.apply(lambda r: peta_jumlah_skala.get((r["id_survei"], r["nama_variabel"])), axis=1)
    df_v["jenis_skala"] = df_v.apply(lambda r: peta_jenis_skala.get((r["id_survei"], r["nama_variabel"])), axis=1)


    with st.expander("Filter (opsional, kosongkan untuk menampilkan semua)", expanded=False):
        kolf1, kolf2 = st.columns(2)
        tahun_ada = sorted(df_v["tahun"].dropna().unique().tolist(), reverse=True)
        pilih_tahun = multiselect_persisten("Tahun", tahun_ada, "filter_tahun_decode", kolom=kolf1)
        provinsi_ada = sorted(df_v["provinsi"].dropna().unique().tolist())
        pilih_provinsi = multiselect_persisten("Provinsi", provinsi_ada, "filter_provinsi_decode", kolom=kolf2)

        survei_ada = sorted(df_v["nama_survei"].unique().tolist())
        pilih_survei = multiselect_persisten("Survei", survei_ada, "filter_survei_decode")

        variabel_ada = sorted(df_v["nama_variabel"].unique().tolist())
        pilih_variabel = multiselect_persisten("Variabel", variabel_ada, "filter_variabel_decode")

        skala_ada = sorted(df_v["jumlah_skala"].dropna().unique().tolist())
        pilih_skala = multiselect_persisten("Jumlah poin skala (Likert dkk)", skala_ada, "filter_skala_decode") if skala_ada else []
        jenis_ada = sorted(df_v["jenis_skala"].dropna().unique().tolist())
        pilih_jenis = multiselect_persisten("Jenis skala (isi pilihan)", jenis_ada, "filter_jenis_decode") if jenis_ada else []

        _OPSI_BENTUK = ["Memanjang (1 baris = 1 jawaban)", "Lebar (1 baris = 1 responden)"]
        bentuk = segmented_control_persisten("Bentuk tampilan", _OPSI_BENTUK, "bentuk_tampilan_decode", _OPSI_BENTUK[0])
        if bentuk is None:
            bentuk = _OPSI_BENTUK[0]
            st.session_state["_val_bentuk_tampilan_decode"] = bentuk

    df_filter = df_v
    if pilih_tahun:
        df_filter = df_filter[df_filter["tahun"].isin(pilih_tahun)]
    if pilih_provinsi:
        df_filter = df_filter[df_filter["provinsi"].isin(pilih_provinsi)]
    if pilih_survei:
        df_filter = df_filter[df_filter["nama_survei"].isin(pilih_survei)]
    if pilih_variabel:
        df_filter = df_filter[df_filter["nama_variabel"].isin(pilih_variabel)]
    if pilih_skala:
        df_filter = df_filter[df_filter["jumlah_skala"].isin(pilih_skala)]
    if pilih_jenis:
        df_filter = df_filter[df_filter["jenis_skala"].isin(pilih_jenis)]

    if df_filter.empty:
        st.warning("Tidak ada data yang cocok dengan filter ini.")
        st.stop()


    jml_responden_unik = len(df_filter[["id_survei", "id_responden"]].drop_duplicates())
    st.caption(f"{len(df_filter):,} baris jawaban ({jml_responden_unik} responden x {df_filter['nama_variabel'].nunique()} variabel, dari {df_filter['id_survei'].nunique()} survei).")

    if bentuk.startswith("Lebar"):


        df_tampil = df_filter.pivot_table(
            index=["nama_survei", "id_survei", "id_responden"], columns="nama_variabel",
            values="nilai_decode", aggfunc="first",
        ).reset_index()
        df_tampil.insert(1, "tahun", df_tampil["id_survei"].map(peta_tahun_survei))
        df_tampil.insert(2, "wilayah", df_tampil["id_survei"].map(peta_kabkota_survei))
        df_tampil.insert(3, "provinsi", df_tampil["id_survei"].map(peta_provinsi_survei))
    else:
        df_tampil = df_filter[["nama_survei", "tahun", "wilayah", "provinsi", "id_responden", "nama_variabel", "jumlah_skala", "jenis_skala", "nilai_decode"]].sort_values(["nama_survei", "id_responden", "nama_variabel"])

    BATAS_BARIS = 5000
    if len(df_tampil) > BATAS_BARIS:
        st.warning(f"Hasilnya {len(df_tampil):,} baris, yang ditampilkan hanya {BATAS_BARIS:,} baris pertama (untuk jaga performa). File unduhan tetap LENGKAP, tidak terpotong.")
        st.dataframe(df_tampil.head(BATAS_BARIS), width="stretch", hide_index=True)
    else:
        st.dataframe(df_tampil, width="stretch", hide_index=True)

    kol_csv, kol_xlsx = st.columns(2)
    kol_csv.download_button(
        "Unduh hasil ini (.csv)",
        data=df_tampil.to_csv(index=False).encode("utf-8"),
        file_name="jawaban_survei.csv",
        mime="text/csv",
        width="stretch",
    )

    # Excel dibuat saat diminta (bisa memakan waktu bila datanya besar), lalu tombol unduhnya muncul
    _tanda_xlsx = (bentuk, tuple(df_tampil.shape), tuple(map(str, df_tampil.columns[:4])),
                   str(df_tampil.head(20).values.tolist()), str(df_tampil.tail(20).values.tolist()))
    _MAKS_BARIS_XLSX = 1_000_000          # batas Excel 1.048.576 baris per lembar; sisanya dilanjutkan di lembar berikutnya
    if df_tampil.shape[1] > 16_000:
        kol_xlsx.warning("Terlalu banyak kolom untuk Excel (batas 16.384). Pakai tampilan Memanjang atau berkas .csv.", icon=":material/warning:")
    else:
        if st.session_state.get("_xlsx_decode_tanda") != _tanda_xlsx:
            st.session_state.pop("_xlsx_decode_data", None)
        if "_xlsx_decode_data" not in st.session_state:
            if kol_xlsx.button("Siapkan file Excel (.xlsx)", icon=":material/table_view:", width="stretch",
                               help="Membuat berkas Excel dari hasil yang sedang ditampilkan (lengkap, tidak dibatasi 5.000 baris). Data besar bisa memerlukan beberapa saat."):
                with st.spinner("Membuat file Excel..."):
                    import io, re as _re
                    _bersih = df_tampil.copy()
                    for _k in _bersih.columns:
                        if not pd.api.types.is_numeric_dtype(_bersih[_k]) and not pd.api.types.is_datetime64_any_dtype(_bersih[_k]):
                            _bersih[_k] = _bersih[_k].map(lambda v: _re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v) if isinstance(v, str) else v)
                    _buf = io.BytesIO()
                    with pd.ExcelWriter(_buf, engine="openpyxl") as _w:
                        for _n, _awal in enumerate(range(0, max(len(_bersih), 1), _MAKS_BARIS_XLSX), start=1):
                            _nama = "Jawaban" if len(_bersih) <= _MAKS_BARIS_XLSX else f"Jawaban {_n}"
                            _bersih.iloc[_awal:_awal + _MAKS_BARIS_XLSX].to_excel(_w, sheet_name=_nama, index=False)
                    st.session_state["_xlsx_decode_data"] = _buf.getvalue()
                    st.session_state["_xlsx_decode_tanda"] = _tanda_xlsx
                st.rerun()
        else:
            kol_xlsx.download_button(
                "Unduh hasil ini (.xlsx)",
                data=st.session_state["_xlsx_decode_data"],
                file_name="jawaban_survei.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                icon=":material/download:",
                width="stretch",
            )


with tab_skala:
    with st.popover("Kegunaan tab ini", icon=":material/info:"):
        st.caption(
            "Isi pilihan jawaban (Likert dkk) per variabel, per survei, dikelompokkan otomatis jadi 'Jenis' "
            "berdasarkan ISI pilihannya (bukan hanya jumlahnya). Survei dengan isi pilihan PERSIS SAMA masuk jenis "
            "yang sama; yang isinya beda (walau jumlah poinnya kebetulan sama) masuk jenis berbeda."
        )

    try:
        conn_s = db_koneksi_jawaban.buka_koneksi()
    except Exception as e:
        st.error(f"Tidak bisa buka database_jawaban.db: {e}")
        st.stop()
    cur_s = conn_s.cursor()
    cur_s.execute("SELECT id_survei, nama_variabel, jumlah_pilihan, daftar_pilihan FROM skala_variabel")
    baris_skala = cur_s.fetchall()
    conn_s.close()

    if not baris_skala:
        st.caption("Belum ada info skala tersimpan (variabel yang sudah di-decode semuanya berupa angka/isian bebas, tanpa value label).")
        st.stop()

    peta_nama_survei_skala = dict(jalankan_query("SELECT id_survei, nama_survei FROM sumber_survei"))
    df_skala = pd.DataFrame(baris_skala, columns=["id_survei", "nama_variabel", "jumlah_pilihan", "daftar_pilihan"])
    df_skala["nama_survei"] = df_skala["id_survei"].map(lambda i: peta_nama_survei_skala.get(i, f"Survei #{i}"))

    peta_jenis = _kelompokkan_jenis_skala(list(zip(df_skala["id_survei"], df_skala["nama_variabel"], df_skala["daftar_pilihan"])))
    df_skala["jenis"] = df_skala.apply(lambda r: peta_jenis.get((r["id_survei"], r["nama_variabel"])), axis=1)

    jml_jenis_per_var = df_skala.groupby("nama_variabel")["jenis"].nunique()
    variabel_beda = jml_jenis_per_var[jml_jenis_per_var > 1].index.tolist()

    if variabel_beda:
        st.error(f"{len(variabel_beda)} variabel punya LEBIH DARI 1 jenis skala, hati-hati bila mau dibandingkan langsung lintas survei:", icon=":material/warning:")
        for nv in variabel_beda:
            with st.expander(f"`{nv}`, {jml_jenis_per_var[nv]} jenis", expanded=True):
                sub = df_skala[df_skala["nama_variabel"] == nv][["jenis", "nama_survei", "jumlah_pilihan", "daftar_pilihan"]].sort_values("jenis")
                st.dataframe(sub, width="stretch", hide_index=True,
                             column_config={"jenis": "Jenis", "nama_survei": "Survei", "jumlah_pilihan": "Jumlah poin", "daftar_pilihan": "Pilihan (mentah -> label)"})
    else:
        st.success("Semua variabel yang punya lebih dari 1 survei, jenis skalanya KONSISTEN (isi pilihan persis sama).")

    st.divider()
    _opsi_var_skala = ["(semua)"] + sorted(df_skala["nama_variabel"].unique())
    variabel_pilih_skala = selectbox_persisten("Cari variabel tertentu (opsional)", _opsi_var_skala, "variabel_pilih_skala_decode", _opsi_var_skala[0])
    tampil_skala = df_skala if variabel_pilih_skala == "(semua)" else df_skala[df_skala["nama_variabel"] == variabel_pilih_skala]
    st.dataframe(
        tampil_skala[["nama_variabel", "jenis", "nama_survei", "jumlah_pilihan", "daftar_pilihan"]].sort_values(["nama_variabel", "jenis"]),
        width="stretch", hide_index=True,
        column_config={"nama_variabel": "Variabel", "jenis": "Jenis", "nama_survei": "Survei", "jumlah_pilihan": "Jumlah poin", "daftar_pilihan": "Pilihan (mentah -> label)"},
    )
