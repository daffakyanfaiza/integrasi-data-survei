import datetime
import os
import sys
import tempfile

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, jalankan_perintah, cari_id_survei_kosong_terkecil, opsi_survei_lengkap, label_survei_lengkap
from inti import algoritma_pencocokan_variabel as cw
from app_lib import konteks
from app_lib.backend_variabel import proses_file_baru
from app_lib.wording import pilih_wording, simpan_baku
from app_lib.ui_theme import (
    inject_custom_css, header_dengan_logo, mulai_job_latar, ambil_hasil_job,
    segmented_control_persisten, selectbox_persisten, konfirmasi_ketik_nama,
    set_notifikasi, dismiss_notifikasi, tampilkan_notifikasi,
)

inject_custom_css()
header_dengan_logo("Upload & proses", "Masukkan survei baru, lalu sistem membandingkannya dengan variabel yang sudah ada")

hasil_survei = jalankan_query("SELECT id_survei, nama_survei FROM sumber_survei ORDER BY id_survei")

_OPSI_MODE_SURVEI = ["Pilih survei yang sudah terdaftar", "Daftarkan survei baru"]
if st.session_state.pop("_kembali_ke_pilih_survei", False):
    st.session_state["_widget_mode_survei_upload"] = _OPSI_MODE_SURVEI[0]
mode_survei = segmented_control_persisten(
    "Survei", _OPSI_MODE_SURVEI, "mode_survei_upload", _OPSI_MODE_SURVEI[0],

)
if mode_survei is None:
    mode_survei = _OPSI_MODE_SURVEI[0]
    st.session_state["_val_mode_survei_upload"] = mode_survei

if mode_survei == "Daftarkan survei baru" or not hasil_survei:
    if not hasil_survei:
        st.info("Belum ada survei terdaftar sama sekali, daftarkan yang pertama di bawah ini.")
    nama_survei_baru = st.text_input(
        "Nama lengkap survei baru",
        placeholder="misal: Survei Layanan Kota Nirmala",
        help="Nama deskriptif, bebas, ini yang akan muncul di daftar survei di seluruh aplikasi.",
    )
    kol_thn, kol_bln = st.columns(2)
    tahun_survei_baru = kol_thn.number_input("Tahun survei", min_value=2000, max_value=2100, value=datetime.date.today().year, help="Untuk filter berdasarkan periode nanti.")
    bulan_survei_baru = kol_bln.selectbox("Bulan (opsional)", ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"])
    st.caption("Metadata lain (metode wawancara, jumlah sampel, catatan) bisa diisi belakangan lewat halaman Kelola Survei.")
    _nama_survei_baru_bersih = nama_survei_baru.strip()
    if _nama_survei_baru_bersih:
        _nama_survei_baru_bentrok = jalankan_query(
            "SELECT id_survei FROM sumber_survei WHERE nama_survei=?", (_nama_survei_baru_bersih,)
        )
        if _nama_survei_baru_bentrok:
            st.error(f"Nama survei '{_nama_survei_baru_bersih}' sudah dipakai, nama survei harus unik. Pilih nama lain.")
    else:
        _nama_survei_baru_bentrok = []
    if st.button("Daftarkan survei ini", disabled=not _nama_survei_baru_bersih or bool(_nama_survei_baru_bentrok)):


        id_baru = cari_id_survei_kosong_terkecil()
        jalankan_perintah(
            "INSERT INTO sumber_survei (id_survei, nama_survei, tahun_survei, bulan_survei) VALUES (?, ?, ?, ?)",
            (id_baru, _nama_survei_baru_bersih, tahun_survei_baru, bulan_survei_baru or None),
        )
        st.session_state["_val_pilihan_survei_upload"] = label_survei_lengkap(
            _nama_survei_baru_bersih, tahun_survei_baru, bulan_survei_baru, id_baru
        )


        st.session_state["_kembali_ke_pilih_survei"] = True
        set_notifikasi(
            "survei_baru_terdaftar",
            f"Survei '{_nama_survei_baru_bersih}' berhasil didaftarkan (id={id_baru}). Sudah otomatis terpilih di bawah, lanjut upload file datanya.",
        )
        st.toast(f"Survei '{_nama_survei_baru_bersih}' berhasil didaftarkan (id={id_baru}).", icon=":material/check_circle:")
        st.rerun()
    st.stop()

tampilkan_notifikasi("survei_baru_terdaftar")


opsi = {label: (id_, nama) for label, id_, nama in opsi_survei_lengkap()}
daftar_opsi_survei = list(opsi.keys())
pilihan = selectbox_persisten(
    "Survei yang mau diproses", daftar_opsi_survei, "pilihan_survei_upload", daftar_opsi_survei[0],
)
id_survei_terpilih, nama_survei_lengkap = opsi[pilihan]


_kunci_job_upload = f"upload_proses_{id_survei_terpilih}"
_hasil_job_upload = ambil_hasil_job(_kunci_job_upload)
_kunci_hasil_upload_persisten = f"_hasil_upload_selesai_{id_survei_terpilih}"

sudah_ada = jalankan_query(
    "SELECT COUNT(*) FROM antrian_review WHERE id_survei = ?", (id_survei_terpilih,)
)[0][0]
if sudah_ada > 0:
    st.info(
        f"Survei ini sudah punya {sudah_ada} baris di antrian review. "
        "Proses ulang akan MENIMPA baris yang belum diputuskan "
        "(baris yang sudah diputuskan sebelumnya aman, tidak disentuh)."
    )

st.divider()

if _hasil_job_upload and _hasil_job_upload.get("masih_jalan"):
    st.info(
        "File survei ini sedang diproses di latar belakang (progress-nya terlihat di sidebar). "
        "Aman pindah ke halaman lain sambil menunggu, nanti balik lagi ke sini untuk lihat hasilnya.",
        icon=":material/hourglass_top:",
    )
    st.stop()

if _hasil_job_upload and _hasil_job_upload.get("selesai"):
    if _hasil_job_upload.get("dibatalkan"):
        st.session_state.pop(f"_ctx_{_kunci_job_upload}", None)
        set_notifikasi(
            _kunci_job_upload,
            "Pemrosesan dibatalkan sebelum sempat menulis apapun ke antrian review, aman, "
            "tidak ada data yang tersisa. Silakan atur ulang & proses lagi bila mau.",
            tipe="warning", icon=":material/cancel:",
        )
    elif "error" in _hasil_job_upload:
        set_notifikasi(_kunci_job_upload, f"Gagal memproses file: {_hasil_job_upload['error']}", tipe="error")
    else:
        jumlah, ringkasan = _hasil_job_upload["nilai"]
        _konteks_upload = st.session_state.pop(f"_ctx_{_kunci_job_upload}", {})


        st.session_state[_kunci_hasil_upload_persisten] = {
            "jumlah": jumlah, "ringkasan": ringkasan, "konteks": _konteks_upload,
        }
    st.rerun()

tampilkan_notifikasi(_kunci_job_upload)

_hasil_upload_persisten = st.session_state.get(_kunci_hasil_upload_persisten)
if _hasil_upload_persisten:
    jumlah = _hasil_upload_persisten["jumlah"]
    ringkasan = _hasil_upload_persisten["ringkasan"]
    _konteks_upload = _hasil_upload_persisten["konteks"]
    st.success(f"Selesai! {jumlah} baris masuk ke antrian review.")
    if _konteks_upload.get("jumlah_wording"):
        st.caption(f":material/check_circle: {_konteks_upload['jumlah_wording']} teks lengkap dari berkas wording ikut dipakai.")

    kol1, kol2, kol3, kol4, kol5 = st.columns(5)
    kol1.metric("Match ke existing", ringkasan.get("MATCH_KE_EXISTING", 0))
    kol2.metric("Kandidat baru", ringkasan.get("KANDIDAT_BARU", 0))
    kol3.metric("Perlu review", ringkasan.get("REVIEW", 0) + ringkasan.get("REVIEW_SET", 0))
    kol4.metric("PII terdeteksi", ringkasan.get("PII_TERDETEKSI", 0))
    kol5.metric("Evaluasi entitas", ringkasan.get("EVALUASI_ENTITAS", 0))

    kol_lanjut, kol_salah, kol_hapus_ket = st.columns(3)
    with kol_lanjut:
        if st.button("Lanjut ke Review Pencocokan", type="primary", icon=":material/checklist:", width="stretch"):


            st.session_state["_val_survei_aktif_global"] = pilihan
            st.switch_page("pages_app/3_review_pencocokan.py")
    with kol_salah:
        with st.popover("Salah upload? Begini cara memperbaikinya", icon=":material/error:", width="stretch"):
            st.markdown(
                f"Bila file atau survei di atas ternyata salah, baris yang baru masuk masih berstatus "
                f"belum diputuskan, jadi aman dibersihkan:\n\n"
                f"1. Buka **Review Pencocokan**, pilih survei **'{nama_survei_lengkap}'**.\n"
                f"2. Pilih mode **Kelola antrian**.\n"
                f"3. Klik **'Hapus antrian ini'**. Baris yang sudah diputuskan sebelumnya tetap aman."
            )
            if st.button("Buka Kelola antrian untuk survei ini", key="btn_buka_kelola_antrian_salah_upload"):
                st.session_state["_val_survei_aktif_global"] = pilihan


                st.session_state["_val_mode_radio_review"] = ":material/inventory_2: Kelola antrian"
                st.switch_page("pages_app/3_review_pencocokan.py")
    with kol_hapus_ket:
        if st.button("Hapus keterangan ini", icon=":material/close:", width="stretch"):
            st.session_state.pop(_kunci_hasil_upload_persisten, None)
            st.rerun()
    st.stop()

kolom_a, kolom_b = st.columns(2)
with kolom_a:
    nama_singkat = st.text_input(
        "Kode singkat survei",
        value="".join(nama_survei_lengkap.split()[-1:]).upper(),
        help="Dipakai pada nama berkas dan catatan internal. Tanpa spasi.",
    )
with kolom_b:
    kata_diabaikan_teks = st.text_input(
        "Nama yang diabaikan saat dibandingkan (pisahkan dengan koma)",
        placeholder="misal: Kota Nirmala, Nirmala",
        help="Nama daerah, instansi, atau merek yang khas survei ini. Bila tidak diabaikan, 'pelayanan di Nirmala' dan "
             "'pelayanan di Arunika' akan tampak sebagai dua pertanyaan berbeda.",
    )

file_upload = st.file_uploader(
    "Berkas data survei", type=["sav", "xlsx", "csv"],
    help="SPSS (.sav), atau Excel/CSV dengan baris 1 = kode kolom, baris 2 = teks pertanyaan, baris 3 dst. = jawaban. "
         "Contohnya: contoh_format/survei_minimal.xlsx.",
)
kode_di_berkas = []
if file_upload is not None:
    try:
        with tempfile.TemporaryDirectory() as _tmp:
            _p = os.path.join(_tmp, "cek" + os.path.splitext(file_upload.name)[1].lower())
            with open(_p, "wb") as f:
                f.write(file_upload.getvalue())
            kode_di_berkas, _label = cw.baca_header_universal(_p)
        st.caption(f":material/check_circle: {len(kode_di_berkas)} kolom terbaca, {sum(bool(x) for x in _label)} di antaranya punya teks pertanyaan.")
    except Exception as e:
        st.error(f"Berkas tidak terbaca: {e}")
        file_upload = None

peta_wording = pilih_wording(f"upload_{id_survei_terpilih}", kode_di_berkas)

with st.expander("Pengaturan lanjutan (opsional)"):
    kode_bukan_pii_teks = st.text_area(
        "Kode kolom yang KELIRU terdeteksi PII (pisah koma)",
        placeholder="misal: M_3_A, M_3_B, M_3_C",
        help="Isi bila ada kolom yang salah dianggap PII, cek dulu di hasil proses sebelumnya.",
    )

_proses_dikonfirmasi = file_upload is None or konfirmasi_ketik_nama(
    nama_survei_lengkap, _kunci_job_upload,
    label=f"Ketik ulang nama survei ini untuk konfirmasi: \"{nama_survei_lengkap}\"",
    bantuan="Pengaman agar tidak tertekan tidak sengaja, proses ini bisa menimpa banyak baris antrian yang belum diputuskan.",
)
tombol_disabled = file_upload is None or not _proses_dikonfirmasi
if st.button("Proses file ini", type="primary", disabled=tombol_disabled):
    dismiss_notifikasi(_kunci_job_upload)
    nama_singkat_bersih = nama_singkat.strip().upper()
    if not nama_singkat_bersih:
        st.error("Isi dulu \"Kode singkat survei\" di atas.")
        st.stop()
    if " " in nama_singkat_bersih:
        st.error(f"\"Kode singkat survei\" tidak boleh ada spasi. Sekarang isinya: '{nama_singkat_bersih}', hilangkan spasinya dulu.")
        st.stop()
    nama_singkat = nama_singkat_bersih

    path_permanen = os.path.join(konteks.sub_dir("berkas_survei"), f"{id_survei_terpilih}_{konteks.nama_file_aman(file_upload.name)}")
    with open(path_permanen, "wb") as f:
        f.write(file_upload.getvalue())

    path_wording_permanen = None
    if peta_wording:
        path_wording_permanen = os.path.join(konteks.sub_dir("berkas_wording"), f"{id_survei_terpilih}.csv")
        simpan_baku(peta_wording, path_wording_permanen)

    kata_diabaikan = [n.strip() for n in kata_diabaikan_teks.split(",") if n.strip()]
    kode_bukan_pii = [k.strip() for k in kode_bukan_pii_teks.split(",") if k.strip()]

    jumlah_master_skrg = jalankan_query("SELECT COUNT(*) FROM master_variabel")[0][0]
    estimasi_proses = max(5.0, jumlah_master_skrg / 60)


    st.session_state[f"_ctx_{_kunci_job_upload}"] = {
        "jumlah_wording": len(peta_wording),
    }
    mulai_job_latar(
        _kunci_job_upload,
        "Memproses file & mencocokkan kolom ke master variabel",
        proses_file_baru,
        estimasi_detik=estimasi_proses,
        path_file=path_permanen,
        nama_survei=nama_singkat,
        id_survei=id_survei_terpilih,
        kata_diabaikan=kata_diabaikan,
        kode_bukan_pii=kode_bukan_pii,
        path_file_wording=path_wording_permanen,
        halaman="pages_app/2_upload_proses.py",
    )
    st.rerun()
