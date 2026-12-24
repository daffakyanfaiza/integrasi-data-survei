import sys
import os
import io
import re

import streamlit as st
import openpyxl

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, jalankan_perintah, posisi_lintas_survei, cari_anak_lainnya, cocok_pencarian, label_survei_lengkap
from app_lib.backend_variabel import cari_top_kandidat, simpan_keputusan, undo_keputusan, ambil_riwayat_keputusan, cari_anak_dalam_antrian, cari_induk_dan_nama_terkini, rescan_antrian_belum, kembalikan_entitas_ke_review, hapus_pengecualian_entitas, saran_ekspansi_set, simpan_ekspansi_set, cocokkan_set_ke_keluarga, simpan_ekspansi_set_posisi, setujui_set_otomatis, rencana_set_dari_label, label_tanpa_suffix_set, cek_induk_untuk_anak, sinkron_skor_anak, muat_pengaturan_survei, bersihkan_label_survei, cek_risiko_auto_approve, ambil_riwayat_operasi, buang_perubahan_operasi, setujui_bulk_sekaligus, batalkan_semua_keputusan, cari_kode_standar_manual, ambil_log_alias_dihapus_belum_dipulihkan, pulihkan_log_pisah_alias
from app_lib.ui_theme import (
    inject_custom_css, header_dengan_logo, badge_status,
    selectbox_persisten as _selectbox_persisten,
    segmented_control_persisten, text_input_persisten,
    jump_ke_atas_bawah, jump_ke_atas_bawah_penutup,
    mulai_job_latar, ambil_hasil_job, konfirmasi_ketik_nama,
    set_notifikasi, dismiss_notifikasi, tampilkan_notifikasi,
)
from inti import algoritma_pencocokan_variabel as cw
from app_lib import konteks

inject_custom_css()
header_dengan_logo("Review Pencocokan")


# 'ruang' membedakan cache antar pengguna; tanpanya pengunjung demo bisa melihat data pengunjung lain.
@st.cache_data(ttl=20, show_spinner=False)
def _info_anak_tampil(ruang, id_survei, kode, label, nama_tersimpan):
    return cek_induk_untuk_anak(id_survei, kode, label, nama_tersimpan)


@st.cache_data(ttl=120, show_spinner=False)
def _rencana_set_tampil(ruang, kode_sintetis, label_representatif):
    hasil = rencana_set_dari_label(kode_sintetis, label_representatif)
    if not hasil:
        return None
    skor, rencana = hasil
    lama = bool(rencana and rencana[0][2])
    warisan = sum(1 for _, _, ada in rencana if ada)
    return {"skor": skor, "keluarga_lama": lama, "nama_dasar": rencana[0][1],
            "jumlah": len(rencana), "warisan": warisan, "baru": len(rencana) - warisan}


def _teks_rencana_set(info):
    if not info:
        return "Rencana otomatis tidak bisa dihitung (jumlah slot tidak terbaca), pakai form manual."
    if info["keluarga_lama"]:
        return (f"**Otomatis:** slot-1 tersambung ke keluarga `{info['nama_dasar']}` (skor {round(info['skor'], 2)}). "
                f"{info['warisan']} posisi diwarisi namanya, {info['baru']} posisi jadi variabel baru `_SET_N`.")
    return (f"**Otomatis:** tidak ada keluarga SET yang cocok -> keluarga BARU `{info['nama_dasar']}` "
            f"({info['jumlah']} posisi: slot-1 + `_SET_2` sampai `_SET_{info['jumlah']}`).")


def _render_bongkar_set(id_antrian, id_survei, kode_sintetis, label_representatif, key_prefix):
    tab_posisi, tab_pembeda = st.tabs(["Berdasarkan posisi (disarankan)", "Berdasarkan kata pembeda"])

    with tab_posisi:
        bersih_representatif = cw.bersihkan_label(kode_sintetis, label_tanpa_suffix_set(label_representatif)[0])
        anggota_utk_jumlah = saran_ekspansi_set(id_survei, kode_sintetis, "X")
        jumlah_slot = len(anggota_utk_jumlah)
        skor_match, rencana = cocokkan_set_ke_keluarga(bersih_representatif, jumlah_slot)

        if skor_match >= 0.5:
            st.success(f"Ditemukan keluarga SET yang mirip di database (skor {round(skor_match, 3)}), posisi yang sudah ada otomatis diwariskan namanya.")
        else:
            st.info("Tidak ditemukan keluarga SET yang mirip, ini akan jadi keluarga BARU, posisi 1 dari label, posisi 2+ pola '_SET_N'.")

        with st.form(key=f"form_posisi_{key_prefix}"):
            nama_input_posisi = []
            for (posisi, nama_saran, sudah_ada), (kode_a, label_a, _) in zip(rencana, anggota_utk_jumlah):
                tanda = " (WARISAN dari keluarga existing)" if sudah_ada else " (BARU)"
                nm = st.text_input(f"Posisi {posisi}, `{kode_a}`{tanda}", value=nama_saran, key=f"nmpos_{key_prefix}_{kode_a}")
                nama_input_posisi.append((kode_a, nm))
            if st.form_submit_button("Simpan semua berdasarkan posisi", type="primary"):
                jumlah = simpan_ekspansi_set_posisi(id_survei, id_antrian, nama_input_posisi, NAMA_PENINJAU)
                st.success(f"{jumlah} kolom berhasil disambungkan berdasarkan posisi.")
                st.rerun()

    with tab_pembeda:
        bersih_representatif2 = cw.bersihkan_label(kode_sintetis, label_tanpa_suffix_set(label_representatif)[0])
        nama_dasar = cw.buat_nama_variabel_dari_label(bersih_representatif2)
        saran_list = saran_ekspansi_set(id_survei, kode_sintetis, nama_dasar)

        st.caption(f"Nama dasar yang disarankan: `{nama_dasar}`, {len(saran_list)} kolom asli ditemukan. Hanya cocok bila label TIAP slot BEDA (misal ada nama kandidat tersemat).")
        with st.form(key=f"form_bongkar_{key_prefix}"):
            nama_input = {}
            for kode_a, label_a, saran_a in saran_list:
                nama_input[kode_a] = st.text_input(f"`{kode_a}`, {label_a}", value=saran_a, key=f"nm_{key_prefix}_{kode_a}")
            if st.form_submit_button("Simpan semua sebagai variabel terpisah", type="primary"):
                jumlah = simpan_ekspansi_set(id_survei, id_antrian, nama_input, NAMA_PENINJAU)
                st.success(f"{jumlah} variabel berhasil dibuat/disambungkan, masing-masing terpisah.")
                st.rerun()


NAMA_PENINJAU = st.sidebar.text_input("Nama Anda (untuk catatan siapa yang review)", key="nama_peninjau")

_OPSI_MODE_REVIEW = [
    ":material/rate_review: Review baris baru", ":material/playlist_add_check: Setujui sekaligus",
    ":material/manage_search: Cek Evaluasi Entitas (klasifikasi)", ":material/download: Export ke Excel",
    ":material/history: Riwayat (konfirmasi ulang / undo)", ":material/inventory_2: Kelola antrian",
]
mode = segmented_control_persisten(
    "Mode",
    _OPSI_MODE_REVIEW,
    "mode_radio_review",
    _OPSI_MODE_REVIEW[0],
    help=(
        "Mode Riwayat & Kelola antrian bukan mode kerja biasa, itu tempat untuk MEMBATALKAN keputusan yang salah "
        "atau MEMULIHKAN kolom yang terhapus. 'Cek Evaluasi Entitas' di sini juga BUKAN tempat approve/gabung "
        "entitas, itu di halaman tersendiri 'Evaluasi Entitas' (lihat menu sidebar)."
    ),
)
if mode is None:


    mode = _OPSI_MODE_REVIEW[0]
    st.session_state["_val_mode_radio_review"] = mode

daftar_semua_survei_mentah = jalankan_query("SELECT id_survei, nama_survei, tahun_survei, bulan_survei FROM sumber_survei ORDER BY id_survei")
if not daftar_semua_survei_mentah:
    st.info("Belum ada survei terdaftar. Upload file dulu lewat halaman Upload & Proses.")
    st.stop()

kol_filter_id_survei, kol_filter_tahun_survei = st.columns(2)
opsi_id_survei_filter = ["Semua"] + [str(id_) for id_, _nama, _thn, _bln in daftar_semua_survei_mentah]
filter_id_survei_aktif = _selectbox_persisten(
    "Filter ID survei", opsi_id_survei_filter, "filter_id_survei_aktif", "Semua", kol_filter_id_survei
)
opsi_tahun_survei_filter = ["Semua"] + sorted(
    {str(thn) for _id, _nama, thn, _bln in daftar_semua_survei_mentah if thn}, reverse=True
)
filter_tahun_survei_aktif = _selectbox_persisten(
    "Filter tahun survei", opsi_tahun_survei_filter, "filter_tahun_survei_aktif", "Semua", kol_filter_tahun_survei
)

daftar_semua_survei = [
    (id_, nama, thn, bln) for id_, nama, thn, bln in daftar_semua_survei_mentah
    if (filter_id_survei_aktif == "Semua" or str(id_) == filter_id_survei_aktif)
    and (filter_tahun_survei_aktif == "Semua" or str(thn) == filter_tahun_survei_aktif)
]
if not daftar_semua_survei:
    st.warning("Tidak ada survei yang cocok dengan filter ID/tahun ini. Coba ganti atau reset filternya ke 'Semua'.")
    st.stop()


peta_label_ke_survei = {
    label_survei_lengkap(nama, thn, bln, id_): (id_, nama)
    for id_, nama, thn, bln in daftar_semua_survei
}
daftar_label_survei_aktif = list(peta_label_ke_survei.keys())
# Bawaannya survei pertama yang masih punya antrian, bukan sekadar survei pertama.
_punya_antrian = {r[0] for r in jalankan_query("SELECT DISTINCT id_survei FROM antrian_review WHERE keputusan='BELUM'")}
_label_bawaan = next((lb for lb, (id_, _) in peta_label_ke_survei.items() if id_ in _punya_antrian), daftar_label_survei_aktif[0])
label_survei_aktif = _selectbox_persisten(
    "Survei aktif (berlaku untuk semua mode), bisa dicari pakai ID, nama, tahun, atau bulan",
    daftar_label_survei_aktif, "survei_aktif_global", _label_bawaan,
)
id_survei_aktif, nama_survei_aktif = peta_label_ke_survei[label_survei_aktif]


if mode not in (":material/history: Riwayat (konfirmasi ulang / undo)", ":material/inventory_2: Kelola antrian"):
    jml_bisa_diundo = jalankan_query(
        "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND keputusan='SELESAI'", (id_survei_aktif,)
    )[0][0]
    jml_bisa_dipulihkan = jalankan_query(
        "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND keputusan='DIHAPUS'", (id_survei_aktif,)
    )[0][0]
    petunjuk = []
    if jml_bisa_diundo > 0:
        petunjuk.append(f"**{jml_bisa_diundo} keputusan** bisa dibatalkan (mode Riwayat)")
    if jml_bisa_dipulihkan > 0:
        petunjuk.append(f"**{jml_bisa_dipulihkan} kolom terhapus** bisa dipulihkan (mode Kelola antrian)")
    if petunjuk:
        st.caption(":material/lightbulb: Salah klik tadi? " + ", dan ".join(petunjuk) + ", untuk survei ini.")

st.divider()

KATEGORI_SKOR = {
    "Cocok Sempurna (skor = 1.0)": (1.0, 1.0),
    "Perlu Konfirmasi (skor 0.85 - 0.99)": (0.85, 0.999),
    "Perlu Review (skor 0.5 - 0.84)": (0.5, 0.849),
}

if mode == ":material/manage_search: Cek Evaluasi Entitas (klasifikasi)":
    kol_judul_entitas, kol_info_entitas = st.columns([5, 1])
    kol_judul_entitas.markdown("### Kolom yang terdeteksi sebagai evaluasi entitas")
    with kol_info_entitas.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Ini daftar SEMUA kolom yang sengaja dikecualikan dari antrian review biasa, tidak perlu "
            "diputuskan di sini karena punya halaman sendiri. Mode ini hanya untuk "
            "verifikasi/crosscheck, bila ada yang ternyata KELIRU masuk sini, bisa dikembalikan."
        )
        st.caption(
            "Untuk benar-benar menyetujui atau menggabungkan entitas (bukan hanya cek klasifikasi), buka halaman "
            "**Evaluasi Entitas** di menu sidebar, itu yang lintas semua survei & punya tombol approve/gabungnya."
        )

    baris_entitas = jalankan_query(
        "SELECT id_antrian, kode_asli, label_asli, urutan_dalam_file FROM antrian_review WHERE id_survei=? AND status_deteksi='EVALUASI_ENTITAS' ORDER BY urutan_dalam_file",
        (id_survei_aktif,),
    )
    _kunci_job_kembali_entitas = f"kembalikan_entitas_{id_survei_aktif}"
    _hasil_job_kembali_entitas = ambil_hasil_job(_kunci_job_kembali_entitas)
    if _hasil_job_kembali_entitas and _hasil_job_kembali_entitas.get("masih_jalan"):
        st.info("Kolom sedang diklasifikasi ulang di latar belakang (lihat progress + tombol Batalkan di sidebar).", icon=":material/hourglass_top:")
    elif _hasil_job_kembali_entitas and _hasil_job_kembali_entitas.get("selesai"):
        if _hasil_job_kembali_entitas.get("dibatalkan"):
            set_notifikasi(_kunci_job_kembali_entitas, "Dibatalkan sebelum sempat mengubah apa pun. Kolom masih di Evaluasi Entitas.", tipe="warning", icon=":material/cancel:")
        elif "error" in _hasil_job_kembali_entitas:
            set_notifikasi(_kunci_job_kembali_entitas, f"Gagal mengembalikan: {_hasil_job_kembali_entitas['error']}", tipe="error")
        else:
            _n_kembali, _n_proses, _err_kembali, _ringkas_kembali = _hasil_job_kembali_entitas["nilai"]
            if _err_kembali:
                set_notifikasi(_kunci_job_kembali_entitas, _err_kembali, tipe="error")
            else:
                _rinci = ", ".join(f"{s}: {c}" for s, c in sorted(_ringkas_kembali.items() if _ringkas_kembali else []))
                set_notifikasi(
                    _kunci_job_kembali_entitas,
                    f"{_n_kembali} kolom dikembalikan ke antrian review biasa dan sudah diklasifikasi ulang ({_rinci}). "
                    "Buka mode 'Review baris baru' untuk memutuskannya.",
                )
        st.rerun()
    if tampilkan_notifikasi(_kunci_job_kembali_entitas):
        if st.button("Buka Review baris baru", icon=":material/rate_review:", key="buka_review_setelah_kembali"):
            dismiss_notifikasi(_kunci_job_kembali_entitas)
            st.session_state["_val_mode_radio_review"] = _OPSI_MODE_REVIEW[0]
            st.rerun()

    if not baris_entitas:
        st.info(f"Tidak ada kolom evaluasi entitas untuk '{nama_survei_aktif}'.")
    else:
        cari_teks = text_input_persisten("Cari (kode atau isi teks)", "cari_entitas")
        if cari_teks:
            baris_entitas = [b for b in baris_entitas if cocok_pencarian(cari_teks, b[1], b[2] or "")]

        st.caption(f"{len(baris_entitas)} kolom")
        jump_ke_atas_bawah("cek_evaluasi_entitas")
        for id_antrian_t, kode_t, label_t, urutan_t in baris_entitas:
            with st.container(border=True):
                kol_info_t, kol_aksi_t = st.columns([6, 1.5])
                kol_info_t.markdown(f"`{kode_t}`")
                kol_info_t.caption(label_t or "(label kosong)")
                with kol_aksi_t.popover("Ini KELIRU masuk sini", width="stretch"):
                    st.caption(
                        "Kembalikan ke antrian review biasa. Antrian survei ini diklasifikasi ulang pakai aturan yang sama "
                        "dengan Upload, jadi kolom SET jadi REVIEW_SET, kolom Lainnya ikut induknya, dan kolom mandiri "
                        "dapat Top-5 kandidat. Baris BELUM milik survei ini ikut diperbarui (baris yang sudah final aman)."
                    )
                    if st.button("Ya, kembalikan", key=f"kembalikan_entitas_{id_antrian_t}", type="primary"):
                        dismiss_notifikasi(_kunci_job_kembali_entitas)
                        mulai_job_latar(
                            _kunci_job_kembali_entitas, "Mengembalikan kolom entitas ke review", kembalikan_entitas_ke_review,
                            id_survei_aktif, [kode_t], peninjau=NAMA_PENINJAU,
                            estimasi_detik=max(5.0, jalankan_query("SELECT COUNT(*) FROM master_variabel")[0][0] / 60),
                            halaman="pages_app/3_review_pencocokan.py",
                            konteks_halaman={
                                "_val_survei_aktif_global": label_survei_aktif,
                                "_val_mode_radio_review": ":material/manage_search: Cek Evaluasi Entitas (klasifikasi)",
                            },
                        )
                        st.rerun()
        jump_ke_atas_bawah_penutup("cek_evaluasi_entitas")
    st.stop()

if mode == ":material/playlist_add_check: Setujui sekaligus":
    id_survei_bulk = id_survei_aktif
    _kunci_job_bulk_approve = f"bulk_approve_{id_survei_bulk}"
    _hasil_job_bulk_approve = ambil_hasil_job(_kunci_job_bulk_approve)
    if _hasil_job_bulk_approve and _hasil_job_bulk_approve.get("masih_jalan"):
        st.info(
            "Sedang menyetujui baris terpilih di latar belakang (lihat progress + tombol Batalkan di sidebar). "
            "Aman pindah ke halaman lain sambil menunggu, nanti balik lagi ke sini untuk lihat hasilnya.",
            icon=":material/hourglass_top:",
        )
        tampilkan_notifikasi(_kunci_job_bulk_approve)
        st.stop()
    if _hasil_job_bulk_approve and _hasil_job_bulk_approve.get("selesai"):
        if _hasil_job_bulk_approve.get("dibatalkan"):
            set_notifikasi(
                _kunci_job_bulk_approve,
                "Dibatalkan sebelum sempat menulis apapun, aman, baris lama tidak disentuh.",
                tipe="warning", icon=":material/cancel:",
            )
        elif "error" in _hasil_job_bulk_approve:
            set_notifikasi(_kunci_job_bulk_approve, str(_hasil_job_bulk_approve["error"]), tipe="error")
        else:
            _hasil_bulk = _hasil_job_bulk_approve["nilai"]
            _pesan_anak_bulk = f" (+ {_hasil_bulk['jumlah_anak_ikut']} anakan ikut otomatis)" if _hasil_bulk["jumlah_anak_ikut"] else ""
            _jml_set_ok_bulk = sum(1 for _, h in _hasil_bulk["ringkasan_set"] if h["status"] == "OK")
            _jml_set_lain_bulk = [(k, h) for k, h in _hasil_bulk["ringkasan_set"] if h["status"] != "OK"]
            _baris_ringkas_bulk = []
            for k, h in _hasil_bulk["ringkasan_set"]:
                if h["status"] == "OK":
                    jenis = f"tersambung ke keluarga `{h['nama_dasar']}` (skor {round(h['skor'], 2)}, {h['jumlah_warisan']} warisan + {h['jumlah_baru']} baru)" if h["keluarga_lama"] else f"keluarga BARU `{h['nama_dasar']}` ({h['jumlah_tersimpan']} posisi)"
                    _baris_ringkas_bulk.append(f"OK `{k}`: {jenis}")
                else:
                    _baris_ringkas_bulk.append(f"DILEWATI `{k}`: {h.get('alasan', '')}")
            _lewat_bulk = len(_jml_set_lain_bulk) + _hasil_bulk["n_anak_lewat"]
            _pesan_bulk = (
                f"Selesai, {_hasil_bulk['n_ok']} baris disetujui{_pesan_anak_bulk}"
                + (f", termasuk {_jml_set_ok_bulk} SET (aturan posisi)" if _hasil_bulk["ringkasan_set"] else "")
                + (f". {_lewat_bulk} baris dilewati, lihat rincian, cek manual." if _lewat_bulk else ".")
            )
            if _hasil_bulk.get("dibatalkan_di_tengah"):
                _pesan_bulk += " (DIBATALKAN DI TENGAH JALAN, sisanya belum diproses, baris yang telanjur disetujui tetap valid, tidak setengah-tulis.)"
            set_notifikasi(
                _kunci_job_bulk_approve, _pesan_bulk,
                detail=(_baris_ringkas_bulk + _hasil_bulk["ringkasan_anak"]) or None,
            )
        st.session_state.dicentang_bulk = {}
        st.session_state[f"_sinkron_anak_{id_survei_bulk}"] = False
        st.rerun()

    tampilkan_notifikasi(_kunci_job_bulk_approve)


    _kunci_sinkron = f"_sinkron_anak_{id_survei_bulk}"
    if not st.session_state.get(_kunci_sinkron):
        sinkron_skor_anak(id_survei_bulk)
        st.session_state[_kunci_sinkron] = True

    status_tersedia_bulk = jalankan_query(
        "SELECT DISTINCT status_deteksi FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI')",
        (id_survei_bulk,),
    )
    status_list_bulk = sorted(s[0] for s in status_tersedia_bulk if s[0] not in ("EVALUASI_ENTITAS",))

    kol_f1, kol_f2, kol_f3 = st.columns(3)
    opsi_skor_bulk = ["Semua"] + list(KATEGORI_SKOR.keys()) + ["< 0.5 (wajib manual)"]
    kategori_pilihan = _selectbox_persisten("Filter kategori skor", opsi_skor_bulk, "kategori_bulk", "Semua", kol_f1)

    opsi_status_bulk = ["Semua"] + status_list_bulk
    filter_status_bulk = _selectbox_persisten("Filter status", opsi_status_bulk, "status_bulk", "Semua", kol_f2)

    opsi_keputusan_bulk = ["Semua (belum + dilewati)", "Hanya yang saya lewati", "Hanya yang belum disentuh"]
    filter_keputusan_bulk = _selectbox_persisten("Filter keputusan", opsi_keputusan_bulk, "keputusan_bulk", "Semua (belum + dilewati)", kol_f3)

    if filter_keputusan_bulk == "Hanya yang saya lewati":
        kondisi_keputusan_bulk = "keputusan = 'LEWATI'"
    elif filter_keputusan_bulk == "Hanya yang belum disentuh":
        kondisi_keputusan_bulk = "keputusan = 'BELUM'"
    else:
        kondisi_keputusan_bulk = "keputusan IN ('BELUM','LEWATI')"

    kondisi_bulk = ["id_survei=?", kondisi_keputusan_bulk, "status_deteksi NOT IN ('EVALUASI_ENTITAS')"]
    params_bulk = [id_survei_bulk]
    if kategori_pilihan == "< 0.5 (wajib manual)":
        kondisi_bulk.append("(skor < 0.5 OR skor IS NULL)")
    elif kategori_pilihan != "Semua":
        skor_min, skor_maks = KATEGORI_SKOR[kategori_pilihan]
        kondisi_bulk.append("skor >= ? AND skor <= ?")
        params_bulk.extend([skor_min, skor_maks])
    if filter_status_bulk != "Semua":
        kondisi_bulk.append("status_deteksi = ?")
        params_bulk.append(filter_status_bulk)

    baris_bulk = jalankan_query(
        f"""SELECT id_antrian, kode_asli, label_asli, skor, variabel_existing_cocok, label_existing,
                   urutan_dalam_file, status_deteksi, nama_saran_otomatis, catatan
           FROM antrian_review
           WHERE {' AND '.join(kondisi_bulk)}
           ORDER BY kode_asli""",
        tuple(params_bulk),
    )

    if not baris_bulk:
        st.info(f"Tidak ada baris di kategori '{kategori_pilihan}' (dengan filter ini) untuk survei ini.")
        st.stop()

    st.caption(f"{len(baris_bulk)} baris ditemukan, centang yang mau diproses, lalu pilih aksinya di bawah")


    tanda_batch_bulk = tuple(sorted(b[0] for b in baris_bulk))
    kunci_cache_risiko = f"_cache_risiko_bulk_{id_survei_bulk}"
    cache_tersimpan = st.session_state.get(kunci_cache_risiko)
    if cache_tersimpan and cache_tersimpan.get("tanda") == tanda_batch_bulk:
        peta_risiko_bulk = cache_tersimpan["peta"]
    else:
        peta_risiko_bulk = {}
        for b in baris_bulk:
            id_antrian_r, _kode_r, label_r, skor_r, _existing_r, _le_r, _u_r, status_r, _saran_r, catatan_r = b
            peta_risiko_bulk[id_antrian_r] = cek_risiko_auto_approve(label_r, catatan_r, skor_r, status_r)
        st.session_state[kunci_cache_risiko] = {"tanda": tanda_batch_bulk, "peta": peta_risiko_bulk}

    jumlah_berisiko_bulk = sum(1 for berisiko, _ in peta_risiko_bulk.values() if berisiko)
    if jumlah_berisiko_bulk:
        st.warning(
            f"{jumlah_berisiko_bulk} dari {len(baris_bulk)} baris ini BERISIKO (label mendekati batas 256 karakter, "
            "atau match ke beberapa kode sekaligus), TIDAK ikut tercentang otomatis, tandanya ditulis di tiap baris. "
            "Tinjau manual sebelum dicentang sendiri bila memang yakin.",
            icon=":material/warning:",
        )

    if "dicentang_bulk" not in st.session_state:
        st.session_state.dicentang_bulk = {}
        st.session_state[f"_sinkron_anak_{id_survei_bulk}"] = False

    kol1, kol2 = st.columns(2)
    if kol1.button("Centang semua (kecuali yang berisiko)"):
        for b in baris_bulk:
            berisiko_b, _ = peta_risiko_bulk[b[0]]
            st.session_state.dicentang_bulk[b[0]] = st.session_state[f"bulk_cb_{b[0]}"] = not berisiko_b
    if kol2.button("Kosongkan semua centang"):
        for b in baris_bulk:
            st.session_state.dicentang_bulk[b[0]] = st.session_state[f"bulk_cb_{b[0]}"] = False

    jump_ke_atas_bawah("bulk_approve")
    for id_antrian, kode, label, skor, existing, label_existing, urutan, status_baris, saran, catatan_baris in baris_bulk:
        berisiko_baris, alasan_risiko = peta_risiko_bulk[id_antrian]
        default_centang = st.session_state.dicentang_bulk.get(id_antrian, not berisiko_baris)


        if status_baris in ("MATCH_KE_EXISTING", "REVIEW", "REVIEW_SET") and existing:
            nama_dipakai = existing
        elif saran:
            nama_dipakai = saran
        else:
            nama_dipakai = None
        with st.container(border=True):
            kol_cb, kol_isi = st.columns([1, 10])
            dicentang = kol_cb.checkbox("", value=default_centang, key=f"bulk_cb_{id_antrian}", label_visibility="collapsed")

            info_anak = {"punya_induk": False} if status_baris == "REVIEW_SET" else _info_anak_tampil(konteks.dir_data(), id_survei_bulk, kode, label, nama_dipakai)
            catatan_skor = f" &nbsp; <span style='opacity:.7'>(anak dari `{info_anak['kode_induk']}`, skor ini bukan bukti sendiri, mengikuti induk)</span>" if info_anak["punya_induk"] else ""
            kol_isi.markdown(f"`{kode}` &nbsp; {badge_status(status_baris)} &nbsp; skor **{skor}**{catatan_skor}", unsafe_allow_html=True)
            if berisiko_baris:
                kol_isi.warning(", ".join(alasan_risiko), icon=":material/warning:")

            if status_baris == "REVIEW_SET":


                kol_isi.markdown(f"_{label}_")
                kol_isi.info(_teks_rencana_set(_rencana_set_tampil(konteks.dir_data(), kode, label)))
                with kol_isi.expander("Ubah nama manual / pakai kata pembeda", expanded=False):
                    _render_bongkar_set(id_antrian, id_survei_bulk, kode, label, key_prefix=f"bulk_{id_antrian}")
            elif status_baris in ("MATCH_KE_EXISTING", "REVIEW") and existing:

                kol_isi.markdown(
                    f"""<div style="margin: 6px 0 2px 4px; padding-left: 10px; border-left: 3px solid var(--app-border);">
                        <div style="font-size: 13px; color: var(--app-text-muted);">Pertanyaan baru</div>
                        <div style="margin-bottom: 8px;">{label}</div>
                        <div style="font-size: 13px; color: var(--app-text-muted);">Akan disetujui jadi (sudah ada di database)</div>
                        <div><code>{existing}</code>, {label_existing or ''}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            elif saran:

                kol_isi.markdown(
                    f"""<div style="margin: 6px 0 2px 4px; padding-left: 10px; border-left: 3px solid var(--app-border);">
                        <div style="font-size: 13px; color: var(--app-text-muted);">Pertanyaan</div>
                        <div style="margin-bottom: 8px;">{label}</div>
                        <div style="font-size: 13px; color: var(--app-text-muted);">Akan dibuat variabel BARU dengan nama</div>
                        <div><code>{saran}</code></div>
                    </div>""",
                    unsafe_allow_html=True,
                )
            else:


                kode_mirip_match = re.search(r"\[mirip dengan kode:\s*([^\]]+)\]", label or "", re.IGNORECASE)
                if status_baris == "REVIEW_DUPLIKAT" and kode_mirip_match:
                    kode_mirip = kode_mirip_match.group(1).strip()
                    label_bersih_tampil = re.sub(r"\s*\[mirip dengan kode:[^\]]*\]", "", label or "").strip()
                    baris_mirip = jalankan_query(
                        "SELECT label_asli FROM antrian_review WHERE id_survei=? AND kode_asli=?",
                        (id_survei_bulk, kode_mirip),
                    )
                    label_mirip_txt = baris_mirip[0][0] if baris_mirip else "(kode ini tidak ditemukan di antrian survei yang sama, kemungkinan sudah diputuskan/dihapus lebih dulu)"
                    kol_isi.markdown(
                        f"""<div style="margin: 6px 0 2px 4px; padding-left: 10px; border-left: 3px solid var(--app-border);">
                            <div style="font-size: 13px; color: var(--app-text-muted);">Pertanyaan ini ({kode})</div>
                            <div style="margin-bottom: 8px;">{label_bersih_tampil}</div>
                            <div style="font-size: 13px; color: var(--app-text-muted);">Kemungkinan duplikat dari <code>{kode_mirip}</code></div>
                            <div>{label_mirip_txt}</div>
                        </div>""",
                        unsafe_allow_html=True,
                    )
                    kol_isi.caption("Cek dulu 2 teks di atas, bila memang isinya sama/duplikat, aman dihapus lewat tombol 'Hapus' di bawah. Bila ternyata beda, jangan dihapus, review manual di 'Review baris baru'.")
                    if catatan_baris:
                        kol_isi.error(catatan_baris)
                else:
                    kol_isi.markdown(f"_{label}_")
                    kol_isi.caption("Tidak ada saran nama otomatis, tidak bisa disetujui lewat sini, hanya bisa dihapus atau direview manual satu per satu di 'Review baris baru'.")

            if info_anak["punya_induk"]:
                st_induk = info_anak["status_induk"]
                if st_induk == "SELESAI":
                    if nama_dipakai and nama_dipakai != info_anak["target"]:
                        kol_isi.warning(
                            f"Induk `{info_anak['kode_induk']}` sudah diputuskan jadi `{info_anak['nama_induk']}`, "
                            f"tapi saran otomatis anak ini (`{nama_dipakai}`) BEDA. Saat Setujui, yang dipakai: `{info_anak['target']}`."
                        )
                    else:
                        kol_isi.caption(f"Anak dari `{info_anak['kode_induk']}` (induk sudah diputuskan: `{info_anak['nama_induk']}`). Nama mengikuti induk.")
                elif st_induk == "BELUM":
                    kol_isi.warning(
                        f"Induk `{info_anak['kode_induk']}` BELUM diputuskan (skor induk {info_anak['skor_induk']}). "
                        f"Anak ini hanya disetujui bila induknya ikut dicentang di batch yang sama."
                    )
                else:
                    kol_isi.error(f"Induk `{info_anak['kode_induk']}` berstatus {st_induk}. Anak ini TIDAK akan disetujui otomatis, cek manual.")

            with kol_isi.expander("Konteks tambahan (kolom sebelum/sesudah, posisi struktural)"):
                st.caption("Konteks kolom yang SEDANG DIBANDINGKAN (dari file yang diupload):")
                tetangga_baru = jalankan_query(
                    "SELECT kode_asli, label_asli FROM antrian_review WHERE id_survei=? AND urutan_dalam_file IN (?, ?)",
                    (id_survei_bulk, urutan - 1, urutan + 1),
                )
                for k, l in tetangga_baru:
                    st.caption(f"  `{k}`: {l}")

                if existing:
                    asal = posisi_lintas_survei(existing)
                    if asal:
                        st.caption("Posisi struktural variabel ini di survei lain:")
                        for nama_s, kode_s, urutan_s in asal:
                            st.caption(f"  {nama_s}: `{kode_s}` (#{urutan_s if urutan_s is not None else '?'})")

        st.session_state.dicentang_bulk[id_antrian] = dicentang

    jump_ke_atas_bawah_penutup("bulk_approve")
    terpilih = [b for b in baris_bulk if st.session_state.dicentang_bulk.get(b[0], True)]
    terpilih_bisa_approve = [b for b in terpilih if (b[4] or b[8] or b[7] == "REVIEW_SET")]
    st.divider()

    kol_aksi1, kol_aksi2 = st.columns(2)

    with kol_aksi1:
        st.warning(f"**Setujui**: {len(terpilih_bisa_approve)} dari {len(terpilih)} baris tercentang punya nama (baris tanpa saran otomatis dilewati).")


        if st.button(f"Setujui {len(terpilih_bisa_approve)} baris", type="primary", disabled=(len(terpilih_bisa_approve) == 0)):
            dismiss_notifikasi(_kunci_job_bulk_approve)
            _estimasi_bulk_approve = max(3.0, len(terpilih_bisa_approve) / 15)
            mulai_job_latar(
                _kunci_job_bulk_approve, "Menyetujui baris terpilih", setujui_bulk_sekaligus,
                id_survei_bulk, terpilih_bisa_approve, NAMA_PENINJAU,
                estimasi_detik=_estimasi_bulk_approve,
                halaman="pages_app/3_review_pencocokan.py",
                konteks_halaman={
                    "_val_survei_aktif_global": label_survei_aktif,
                    "_val_mode_radio_review": ":material/playlist_add_check: Setujui sekaligus",
                },
            )
            st.rerun()

    with kol_aksi2:
        st.warning(f"**Hapus**: {len(terpilih)} baris tercentang akan ditandai DIHAPUS (bisa dipulihkan lewat 'Kelola antrian'). Cocok untuk `REVIEW_DUPLIKAT` yang benar-benar duplikat.")
        if st.button(f"Hapus {len(terpilih)} baris", disabled=(len(terpilih) == 0)):
            for b in terpilih:
                jalankan_perintah(
                    "UPDATE antrian_review SET keputusan='DIHAPUS', diputuskan_oleh=?, tanggal_diputuskan=datetime('now') WHERE id_antrian=?",
                    (NAMA_PENINJAU, b[0]),
                )
            set_notifikasi(f"bulk_hapus_{id_survei_bulk}", f"Selesai, {len(terpilih)} baris ditandai dihapus.")
            st.session_state.dicentang_bulk = {}
            st.session_state[f"_sinkron_anak_{id_survei_bulk}"] = False
            st.rerun()
    tampilkan_notifikasi(f"bulk_hapus_{id_survei_bulk}")
    st.stop()

if mode == ":material/download: Export ke Excel":
    id_survei_export = id_survei_aktif

    kol1, kol2 = st.columns(2)
    status_semua = [s[0] for s in jalankan_query(
        "SELECT DISTINCT status_deteksi FROM antrian_review WHERE id_survei=?", (id_survei_export,)
    )]
    filter_status_export = kol1.multiselect("Filter status (kosongkan = semua)", sorted(status_semua))
    filter_keputusan_export = kol2.multiselect(
        "Filter keputusan (kosongkan = semua)", ["BELUM", "SELESAI", "LEWATI", "DIHAPUS"]
    )

    kondisi = ["id_survei = ?"]
    params = [id_survei_export]
    if filter_status_export:
        kondisi.append(f"status_deteksi IN ({','.join('?'*len(filter_status_export))})")
        params.extend(filter_status_export)
    if filter_keputusan_export:
        kondisi.append(f"keputusan IN ({','.join('?'*len(filter_keputusan_export))})")
        params.extend(filter_keputusan_export)

    baris_export = jalankan_query(
        f"""SELECT kode_asli, label_asli, status_deteksi, skor, variabel_existing_cocok,
                   label_existing, nama_saran_otomatis, catatan, keputusan, nama_final_diputuskan,
                   diputuskan_oleh, tanggal_diputuskan
            FROM antrian_review WHERE {' AND '.join(kondisi)} ORDER BY urutan_dalam_file""",
        tuple(params),
    )
    st.caption(f"{len(baris_export)} baris akan di-export")

    if st.button("Buat file Excel", type="primary", disabled=(len(baris_export) == 0)):
        wb = openpyxl.Workbook()
        ws = wb.active
        header = ["kode_asli", "label_asli", "status_deteksi", "skor", "variabel_existing_cocok",
                   "label_existing", "nama_saran_otomatis", "catatan", "keputusan",
                   "nama_final_diputuskan", "diputuskan_oleh", "tanggal_diputuskan"]
        ws.append(header)
        for row in baris_export:
            ws.append(list(row))
        for kolom in ws.columns:
            panjang_maks = max((len(str(c.value)) for c in kolom if c.value), default=10)
            ws.column_dimensions[kolom[0].column_letter].width = min(panjang_maks + 2, 60)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        st.download_button(
            "Download Excel",
            data=buf,
            file_name=f"antrian_review_{nama_survei_aktif.replace(' ', '_')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    st.stop()

if mode == ":material/inventory_2: Kelola antrian":
    st.markdown("### Status penyelesaian survei")
    status_saat_ini = jalankan_query("SELECT COALESCE(status_review, 'BERLANGSUNG') FROM sumber_survei WHERE id_survei=?", (id_survei_aktif,))[0][0]
    id_survei_status, nama_survei_status = id_survei_aktif, nama_survei_aktif

    jumlah_belum_tahap1 = jalankan_query(
        "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI') AND status_deteksi NOT IN ('EVALUASI_ENTITAS')",
        (id_survei_status,),
    )[0][0]
    jumlah_entitas_nunggu = jalankan_query(
        "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND status_deteksi='EVALUASI_ENTITAS' AND keputusan IN ('BELUM','LEWATI')",
        (id_survei_status,),
    )[0][0]
    kol_s1, kol_s2 = st.columns(2)
    kol_s1.metric("Belum diputuskan (tahap ini)", jumlah_belum_tahap1)
    kol_s2.metric("Menunggu Evaluasi Entitas", jumlah_entitas_nunggu)

    tampilkan_notifikasi(f"status_tahap1_{id_survei_status}")
    if jumlah_belum_tahap1 == 0:
        st.success(f"Semua baris yang bisa diputuskan di tahap ini SUDAH selesai untuk '{nama_survei_status}'.")
        if status_saat_ini != "SELESAI_TAHAP_1":
            if st.button(f"Tandai '{nama_survei_status}' SELESAI (tahap awal)", type="primary"):
                jalankan_perintah("UPDATE sumber_survei SET status_review='SELESAI_TAHAP_1' WHERE id_survei=?", (id_survei_status,))
                set_notifikasi(f"status_tahap1_{id_survei_status}", "Ditandai selesai. Baris evaluasi entitas tetap aman tersimpan, proses lanjutannya di halaman Evaluasi Entitas.")
                st.rerun()
        else:
            st.caption(f"Survei ini sudah ditandai **SELESAI_TAHAP_1**. Bila masih ada {jumlah_entitas_nunggu} baris menunggu, itu wajar, proses lanjutannya di halaman **Evaluasi Entitas** (terpisah, lintas semua survei sekaligus).")
            if st.button("Batalkan tanda selesai (buka lagi)"):
                jalankan_perintah("UPDATE sumber_survei SET status_review='BERLANGSUNG' WHERE id_survei=?", (id_survei_status,))
                set_notifikasi(f"status_tahap1_{id_survei_status}", "Tanda selesai dibatalkan, survei ini dibuka lagi (status BERLANGSUNG).")
                st.rerun()
    else:
        st.warning(f"Masih ada **{jumlah_belum_tahap1} baris** yang perlu diputuskan dulu sebelum bisa ditandai selesai.")

    st.divider()
    kol_judul_rescan, kol_info_rescan = st.columns([5, 1])
    kol_judul_rescan.markdown("### Re-scan antrian (proses ulang pakai aturan terbaru)")
    with kol_info_rescan.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Bila ada baris `BELUM` yang statusnya tertahan dari SEBELUM ada perbaikan aturan (misal PII yang "
            "seharusnya sudah bisa disarankan, atau field Lainnya yang belum tersambung ke induk yang benar), ini "
            "bisa proses ULANG semua baris `BELUM` di survei ini pakai aturan TERBARU, tanpa perlu hapus-upload-"
            "ulang manual. Baris yang SUDAH final (SELESAI/LEWATI/DIHAPUS) sama sekali TIDAK disentuh, aman."
        )
    _peng = muat_pengaturan_survei(id_survei_aktif)
    if _peng["tersimpan"]:
        st.caption("Pengaturan di bawah = yang dipakai waktu survei ini diproses (tersimpan otomatis). Ubah bila perlu.")
    else:
        st.warning(
            "Pengaturan waktu survei ini diproses TIDAK tersimpan (diproses sebelum fitur ini ada), jadi isian di bawah "
            "hanya TEBAKAN. **Cek dulu, terutama nama yang diabaikan**, bila salah, pencocokan bisa lebih "
            "buruk dari sebelumnya."
        )
    _ks = f"{id_survei_aktif}"
    _kata_teks = st.text_input(
        "Nama yang diabaikan saat dibandingkan (pisahkan dengan koma)",
        value=", ".join(_peng["kata_diabaikan"]), key=f"rescan_kata_{_ks}",
        help="Sama seperti isian di halaman Upload & Proses.",
    )
    _pii_teks = st.text_input(
        "Kode kolom yang KELIRU terdeteksi PII (pisah koma)",
        value=", ".join(_peng["kode_bukan_pii"]), key=f"rescan_pii_{_ks}",
    )


    _jumlah_master_rescan = jalankan_query("SELECT COUNT(*) FROM master_variabel")[0][0]
    _estimasi_rescan = max(5.0, _jumlah_master_rescan / 60)
    _kunci_job_rescan = f"rescan_antrian_{_ks}"
    _hasil_job_rescan_antrian = ambil_hasil_job(_kunci_job_rescan)
    if _hasil_job_rescan_antrian and _hasil_job_rescan_antrian.get("masih_jalan"):
        st.info("Re-scan sedang berjalan di latar belakang (lihat progress + tombol Batalkan di sidebar).", icon=":material/hourglass_top:")
    elif _hasil_job_rescan_antrian and _hasil_job_rescan_antrian.get("selesai"):
        if _hasil_job_rescan_antrian.get("dibatalkan"):
            set_notifikasi(
                _kunci_job_rescan, "Re-scan dibatalkan sebelum sempat menulis apapun, aman, baris lama tidak disentuh.",
                tipe="warning", icon=":material/cancel:",
            )
        elif "error" in _hasil_job_rescan_antrian:
            set_notifikasi(_kunci_job_rescan, str(_hasil_job_rescan_antrian["error"]), tipe="error")
        else:
            jumlah_update, jumlah_dilewati, error_rescan = _hasil_job_rescan_antrian["nilai"]
            if error_rescan:
                set_notifikasi(_kunci_job_rescan, error_rescan, tipe="error")
            else:
                set_notifikasi(_kunci_job_rescan, f"Selesai. {jumlah_update} baris diperbarui, {jumlah_dilewati} baris yang sudah final dilewati (aman, tidak disentuh, tidak ganda).")
        st.rerun()
    tampilkan_notifikasi(_kunci_job_rescan)
    _rescan_dikonfirmasi = konfirmasi_ketik_nama(nama_survei_aktif, f"rescan_antrian_{_ks}")
    if st.button(f"Re-scan baris BELUM untuk '{nama_survei_aktif}'", icon=":material/refresh:", disabled=not _rescan_dikonfirmasi):
        dismiss_notifikasi(_kunci_job_rescan)
        _kata = [x.strip() for x in _kata_teks.split(",") if x.strip()]
        _pii = [x.strip() for x in _pii_teks.split(",") if x.strip()]
        mulai_job_latar(
            _kunci_job_rescan, "Re-scan antrian berjalan", rescan_antrian_belum,
            id_survei_aktif, kata_diabaikan=_kata, kode_bukan_pii=_pii,
            estimasi_detik=_estimasi_rescan,
            halaman="pages_app/3_review_pencocokan.py",
            konteks_halaman={
                "_val_survei_aktif_global": label_survei_aktif,
                "_val_mode_radio_review": ":material/inventory_2: Kelola antrian",
            },
        )
        st.rerun()

    st.divider()
    st.markdown("### Riwayat operasi (Upload baru / Re-scan)")
    st.caption(
        "Tiap operasi yang menambah atau mengubah banyak baris sekaligus (Upload survei baru, Re-scan) "
        "tercatat di sini lengkap dengan waktunya. Bila hasilnya ternyata salah atau tidak "
        "sesuai, bisa dibuang, tapi baris yang SUDAH diputuskan (SELESAI/LEWATI/DIHAPUS) dari operasi itu "
        "tetap AMAN, tidak ikut terbuang."
    )
    _riwayat_operasi = ambil_riwayat_operasi(id_survei_aktif)
    if not _riwayat_operasi:
        st.info("Belum ada operasi besar yang tercatat untuk survei ini.")
    else:
        _label_jenis_operasi = {
            "UPLOAD_BARU": "Upload survei baru",
            "RESCAN": "Re-scan antrian",
        }
        for _op in _riwayat_operasi:
            with st.container(border=True):
                kol_op_info, kol_op_tombol = st.columns([5, 1.6])
                _judul_op = _label_jenis_operasi.get(_op["jenis_operasi"], _op["jenis_operasi"])
                kol_op_info.markdown(f"**{_judul_op}** &mdash; {_op['waktu']}")
                if _op["ringkasan"]:
                    kol_op_info.caption(_op["ringkasan"])
                if _op["dibuang"]:
                    kol_op_info.caption(f":material/check_circle: Sudah dibuang pada {_op['waktu_dibuang']}.")
                elif _op["jumlah_bisa_dibuang"] == 0:
                    kol_op_info.caption("Tidak ada baris BELUM dari operasi ini lagi (sudah diputuskan semua atau sudah dibuang baris lamanya), tidak ada yang bisa dibuang.")
                else:
                    kol_op_info.caption(f"{_op['jumlah_bisa_dibuang']} baris BELUM dari operasi ini masih bisa dibuang.")
                    _kunci_buang_op = f"buang_operasi_{_op['id_operasi']}"
                    with kol_op_tombol.popover("Buang perubahan", icon=":material/delete_sweep:", width="stretch"):
                        st.warning(
                            f"Ini akan menghapus **{_op['jumlah_bisa_dibuang']} baris** berstatus BELUM yang berasal "
                            f"dari operasi **{_judul_op}** ({_op['waktu']}). Baris yang sudah diputuskan dari operasi "
                            "ini TIDAK ikut terhapus. Tidak bisa di-undo.",
                            icon=":material/warning:",
                        )
                        _konfirmasi_buang_op = konfirmasi_ketik_nama(
                            nama_survei_aktif, _kunci_buang_op,
                            label=f"Ketik ulang nama survei ini untuk konfirmasi: \"{nama_survei_aktif}\"",
                        )
                        if st.button("Buang sekarang", type="primary", key=f"tombol_{_kunci_buang_op}", disabled=not _konfirmasi_buang_op):
                            _jumlah_dibuang = buang_perubahan_operasi(_op["id_operasi"])
                            set_notifikasi(f"riwayat_operasi_{id_survei_aktif}", f"{_jumlah_dibuang} baris dibuang dari operasi {_judul_op} ({_op['waktu']}).")
                            st.rerun()
    tampilkan_notifikasi(f"riwayat_operasi_{id_survei_aktif}")

    st.divider()
    st.warning("Hati-hati, menghapus antrian TIDAK bisa di-undo (beda dari membatalkan keputusan). Yang dihapus hanya baris yang belum diputuskan atau dilewati; baris SELESAI aman, tidak akan ikut terhapus.", icon=":material/warning:")

    jumlah_hapus = jalankan_query(
        "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI') AND status_deteksi NOT IN ('EVALUASI_ENTITAS')",
        (id_survei_aktif,),
    )[0][0]
    tampilkan_notifikasi(f"hapus_antrian_{id_survei_aktif}")
    if jumlah_hapus == 0:
        st.info(f"Tidak ada baris yang belum diputuskan untuk '{nama_survei_aktif}', tidak ada yang perlu dihapus.")

    if jumlah_hapus > 0:
        id_survei_hapus, nama_survei_hapus = id_survei_aktif, nama_survei_aktif

        st.markdown(f"Ini akan menghapus **{jumlah_hapus} baris** yang belum diputuskan atau dilewati dari **{nama_survei_hapus}** dari antrian (baris `EVALUASI_ENTITAS` aman, tidak ikut terhapus). Bila nanti mau diproses lagi, upload ulang filenya lewat halaman Upload & Proses.")

        konfirmasi_teks = st.text_input("Ketik HAPUS ANTRIAN untuk konfirmasi")
        if st.button("Hapus antrian ini", type="primary", disabled=(konfirmasi_teks != "HAPUS ANTRIAN")):
            jalankan_perintah("DELETE FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI') AND status_deteksi NOT IN ('EVALUASI_ENTITAS')", (id_survei_hapus,))
            set_notifikasi(f"hapus_antrian_{id_survei_aktif}", f"{jumlah_hapus} baris berhasil dihapus dari antrian {nama_survei_hapus}.")
            st.rerun()

    st.divider()
    st.subheader("Kolom yang sudah dihapus (bisa dipulihkan)")
    st.caption("Kolom yang ditandai 'Hapus kolom ini' saat review, bila ternyata salah hapus, bisa dipulihkan ke sini balik jadi BELUM.")

    hasil_dihapus = jalankan_query("""
        SELECT ar.id_antrian, ss.nama_survei, ar.kode_asli, ar.label_asli, ar.diputuskan_oleh, ar.tanggal_diputuskan
        FROM antrian_review ar JOIN sumber_survei ss ON ss.id_survei = ar.id_survei
        WHERE ar.keputusan = 'DIHAPUS'
        ORDER BY ar.tanggal_diputuskan DESC
    """)

    tampilkan_notifikasi("pulihkan_kolom_dihapus")
    if not hasil_dihapus:
        st.info("Belum ada kolom yang dihapus.")
    else:
        st.caption(f"{len(hasil_dihapus)} kolom pernah dihapus")
        jump_ke_atas_bawah("kolom_dihapus")
        for id_antrian_d, nama_survei_d, kode_d, label_d, oleh_d, tanggal_d in hasil_dihapus:
            with st.container(border=True):
                kol_info, kol_tombol = st.columns([5, 1.3])
                kol_info.markdown(f"**{nama_survei_d}**, `{kode_d}`")
                kol_info.caption(f"{label_d}")
                kol_info.caption(f"Dihapus oleh {oleh_d or '(tidak tercatat)'} pada {tanggal_d or '-'}")
                if kol_tombol.button("Pulihkan", key=f"pulihkan_{id_antrian_d}", width="stretch"):
                    jalankan_perintah("UPDATE antrian_review SET keputusan='BELUM' WHERE id_antrian=?", (id_antrian_d,))
                    set_notifikasi("pulihkan_kolom_dihapus", f"'{kode_d}' dipulihkan, akan muncul lagi di antrian review.")
                    st.rerun()
        jump_ke_atas_bawah_penutup("kolom_dihapus")

    st.divider()
    st.subheader("Kolom yang dihapus dari variabel standar (fitur 'Pisahkan alias')")
    st.caption(
        "Beda dari daftar di atas (itu untuk kolom yang BELUM sempat disetujui), ini untuk kolom yang "
        "SUDAH disetujui/terhubung ke 1 variabel standar, tapi dihapus permanen lewat Kelola Variabel > "
        "Pisahkan alias (biasanya karena ternyata salah tertumpuk topik beda)."
    )
    hasil_alias_dihapus = ambil_log_alias_dihapus_belum_dipulihkan()
    tampilkan_notifikasi("pulihkan_alias_dihapus")
    if not hasil_alias_dihapus:
        st.info("Belum ada kolom (yang sudah disetujui) yang dihapus lewat fitur Pisahkan alias.")
    else:
        st.caption(f"{len(hasil_alias_dihapus)} kolom")
        jump_ke_atas_bawah("kolom_dihapus_alias")
        for lg in hasil_alias_dihapus:
            with st.container(border=True):
                kol_info_ad, kol_tombol_ad = st.columns([5, 1.3])
                kol_info_ad.markdown(f"**{lg['nama_survei']}**, `{lg['kode_asli']}` (dari variabel `{lg['nama_variabel_asal']}`)")
                kol_info_ad.caption(lg["label_asli_mentah"] or "")
                kol_info_ad.caption(f"Dihapus oleh {lg['peninjau'] or '(tidak tercatat)'} pada {lg['waktu']}")
                if kol_tombol_ad.button("Pulihkan", key=f"pulihkan_alias_{lg['id_log']}", width="stretch"):
                    hasil_pulih_ad = pulihkan_log_pisah_alias(lg["id_log"])
                    if hasil_pulih_ad["berhasil"]:
                        set_notifikasi("pulihkan_alias_dihapus", hasil_pulih_ad["pesan"])
                    else:
                        set_notifikasi("pulihkan_alias_dihapus", hasil_pulih_ad["pesan"], tipe="error")
                    st.rerun()
        jump_ke_atas_bawah_penutup("kolom_dihapus_alias")
    st.stop()

if mode == ":material/history: Riwayat (konfirmasi ulang / undo)":
    id_survei_riwayat, nama_survei_riwayat = id_survei_aktif, nama_survei_aktif
    _kunci_job_undo_semua = f"undo_semua_{id_survei_riwayat}"
    _hasil_job_undo_semua = ambil_hasil_job(_kunci_job_undo_semua)
    if _hasil_job_undo_semua and _hasil_job_undo_semua.get("masih_jalan"):
        st.info(
            "Sedang membatalkan semua keputusan di latar belakang (lihat progress + tombol Batalkan di sidebar).",
            icon=":material/hourglass_top:",
        )
        tampilkan_notifikasi(_kunci_job_undo_semua)
        st.stop()
    if _hasil_job_undo_semua and _hasil_job_undo_semua.get("selesai"):
        if _hasil_job_undo_semua.get("dibatalkan"):
            set_notifikasi(
                _kunci_job_undo_semua,
                "Dibatalkan sebelum sempat membatalkan apapun, aman, semua keputusan lama tetap utuh.",
                tipe="warning", icon=":material/cancel:",
            )
        elif "error" in _hasil_job_undo_semua:
            set_notifikasi(_kunci_job_undo_semua, str(_hasil_job_undo_semua["error"]), tipe="error")
        else:
            _hasil_undo_semua = _hasil_job_undo_semua["nilai"]
            _pesan_undo_semua = (
                f"Selesai. {_hasil_undo_semua['n_selesai']} dari {_hasil_undo_semua['total']} keputusan dibatalkan, "
                f"{_hasil_undo_semua['total_alias_terhapus']} alias dihapus, "
                f"{_hasil_undo_semua['total_var_terhapus']} variabel ikut dihapus (jadi kosong)."
            )
            if _hasil_undo_semua.get("dibatalkan_di_tengah"):
                _pesan_undo_semua += " (DIBATALKAN DI TENGAH JALAN, sisanya TETAP SELESAI, belum ikut dibatalkan.)"
            set_notifikasi(_kunci_job_undo_semua, _pesan_undo_semua)
        st.rerun()

    riwayat = ambil_riwayat_keputusan(id_survei_riwayat)
    tampilkan_notifikasi(_kunci_job_undo_semua)
    tampilkan_notifikasi(f"undo_satu_{id_survei_riwayat}")
    if not riwayat:
        st.info(f"Belum ada keputusan yang tercatat untuk '{nama_survei_riwayat}'.")
        st.stop()

    st.caption(f"{len(riwayat)} keputusan tercatat, terbaru di atas")

    with st.expander(f"Batalkan SEMUA ({len(riwayat)}) keputusan untuk survei ini sekaligus", icon=":material/warning:"):
        st.warning(
            f"Ini akan membatalkan **SEMUA {len(riwayat)} keputusan** untuk survei **{nama_survei_riwayat}** "
            "sekaligus, semua alias yang dibuat dari keputusan itu dihapus, variabel yang jadi kosong ikut dihapus, "
            "dan semua baris kembali ke status BELUM (bisa direview ulang dari nol). Ini TIDAK bisa dibatalkan lagi "
            "setelah dijalankan."
        )
        konfirmasi_undo_semua = st.text_input("Ketik BATALKAN SEMUA untuk konfirmasi", key="konfirmasi_undo_semua")
        if st.button(f"Batalkan {len(riwayat)} keputusan ini", type="primary", disabled=(konfirmasi_undo_semua != "BATALKAN SEMUA")):
            dismiss_notifikasi(_kunci_job_undo_semua)
            mulai_job_latar(
                _kunci_job_undo_semua, "Membatalkan semua keputusan", batalkan_semua_keputusan,
                riwayat, estimasi_detik=max(3.0, len(riwayat) / 20),
                halaman="pages_app/3_review_pencocokan.py",
                konteks_halaman={
                    "_val_survei_aktif_global": label_survei_aktif,
                    "_val_mode_radio_review": ":material/history: Riwayat (konfirmasi ulang / undo)",
                },
            )
            st.rerun()

    jump_ke_atas_bawah("riwayat_keputusan")
    for id_antrian, id_survei_r, kode, label, nama_final, diputuskan_oleh, tanggal in riwayat:
        with st.container(border=True):
            kol_a, kol_b = st.columns([4, 1.1])
            kol_a.markdown(f"`{kode}` -> **{nama_final}**  \n_{label}_")
            kol_a.caption(f"Diputuskan oleh: {diputuskan_oleh or '(tidak tercatat)'}, {tanggal}")
            if kol_b.button("Batalkan (undo)", key=f"undo_{id_antrian}"):
                terhapus, var_terhapus = undo_keputusan(id_antrian)
                set_notifikasi(
                    f"undo_satu_{id_survei_riwayat}",
                    f"Dibatalkan `{kode}`. {terhapus} alias dihapus" + (f", {var_terhapus} variabel ikut dihapus (jadi kosong)." if var_terhapus else "."),
                )
                st.rerun()
    jump_ke_atas_bawah_penutup("riwayat_keputusan")
    st.stop()


jumlah_pending_survei = jalankan_query(
    "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI')",
    (id_survei_aktif,),
)[0][0]
if jumlah_pending_survei == 0:
    st.info(f"Tidak ada baris yang perlu direview untuk '{nama_survei_aktif}'.")
    st.stop()

st.caption(f"{jumlah_pending_survei} baris belum direview")
id_survei = id_survei_aktif

jumlah_lewati = jalankan_query(
    "SELECT COUNT(*) FROM antrian_review WHERE id_survei=? AND keputusan='LEWATI'", (id_survei,)
)[0][0]

status_tersedia = jalankan_query(
    "SELECT DISTINCT status_deteksi FROM antrian_review WHERE id_survei=? AND keputusan IN ('BELUM','LEWATI')",
    (id_survei,),
)
status_list = sorted(s[0] for s in status_tersedia if s[0] not in ("EVALUASI_ENTITAS",))

kol_filter1, kol_filter2, kol_filter3 = st.columns(3)
opsi_status_filter = ["Semua"] + status_list
filter_status = _selectbox_persisten("Filter status", opsi_status_filter, "filter_status_review", "Semua", kol_filter1)

opsi_skor_filter = ["Semua"] + list(KATEGORI_SKOR.keys()) + ["< 0.5 (wajib manual)"]
filter_kategori_skor = _selectbox_persisten("Filter kategori skor", opsi_skor_filter, "filter_skor_review", "Semua", kol_filter2)

opsi_keputusan_pending = ["Semua (belum + dilewati)", "Hanya yang saya lewati", "Hanya yang belum disentuh"]
filter_keputusan_pending = _selectbox_persisten(
    "Filter keputusan", opsi_keputusan_pending, "filter_keputusan_review", "Hanya yang belum disentuh", kol_filter3
)
if filter_keputusan_pending == "Hanya yang saya lewati":
    kol_filter3.caption(f"{jumlah_lewati} baris")

kondisi_tambahan = []
params_tambahan = []
if filter_status != "Semua":
    kondisi_tambahan.append("status_deteksi = ?")
    params_tambahan.append(filter_status)
if filter_kategori_skor == "< 0.5 (wajib manual)":
    kondisi_tambahan.append("(skor < 0.5 OR skor IS NULL)")
elif filter_kategori_skor != "Semua":
    skor_min, skor_maks = KATEGORI_SKOR[filter_kategori_skor]
    kondisi_tambahan.append("skor >= ? AND skor <= ?")
    params_tambahan.extend([skor_min, skor_maks])

if filter_keputusan_pending == "Hanya yang saya lewati":
    kondisi_keputusan = "keputusan = 'LEWATI'"
elif filter_keputusan_pending == "Hanya yang belum disentuh":
    kondisi_keputusan = "keputusan = 'BELUM'"
else:
    kondisi_keputusan = "keputusan IN ('BELUM','LEWATI')"

kondisi_status = ("AND " + " AND ".join(kondisi_tambahan)) if kondisi_tambahan else ""
params = tuple([id_survei] + params_tambahan)
baris_tersisa = jalankan_query(
    f"""SELECT id_antrian, kode_asli, label_asli, status_deteksi, skor,
               variabel_existing_cocok, label_existing, nama_saran_otomatis,
               catatan, kode_induk, urutan_dalam_file
        FROM antrian_review
        WHERE id_survei = ? AND {kondisi_keputusan} AND status_deteksi NOT IN ('EVALUASI_ENTITAS') {kondisi_status}
        ORDER BY (CASE WHEN keputusan='LEWATI' THEN 1 ELSE 0 END), tanggal_diputuskan, urutan_dalam_file LIMIT 1""",
    params,
)

if not baris_tersisa:
    st.success("Semua baris di filter ini sudah direview.")
    st.stop()

(id_antrian, kode, label, status, skor, existing, label_existing,
 saran, catatan, kode_induk, urutan) = baris_tersisa[0]

sisa = jalankan_query(
    f"""SELECT COUNT(*) FROM antrian_review
        WHERE id_survei=? AND {kondisi_keputusan} AND status_deteksi NOT IN ('EVALUASI_ENTITAS') {kondisi_status}""",
    params,
)[0][0]
st.caption(f"Sisa {sisa} baris di filter ini")


tetangga = jalankan_query(
    "SELECT kode_asli, label_asli FROM antrian_review WHERE id_survei=? AND urutan_dalam_file IN (?, ?)",
    (id_survei, urutan - 1, urutan + 1),
)
if tetangga:
    with st.expander("Lihat kolom sebelum & sesudah (konteks)", expanded=False):
        for k, l in tetangga:
            st.caption(f"`{k}`: {l}")


anak_terkunci = False
_label_bersih_utk_induk = cw.bersihkan_label(kode, label) if label else ""
kode_induk_terdeteksi, nama_induk_terkini, akhiran_terdeteksi = cari_induk_dan_nama_terkini(
    id_survei, kode, label, _label_bersih_utk_induk, kode_induk_ln=kode_induk
)
if kode_induk_terdeteksi:
    l_induk_row = jalankan_query("SELECT label_asli FROM antrian_review WHERE id_survei=? AND kode_asli=?", (id_survei, kode_induk_terdeteksi))
    l_induk = l_induk_row[0][0] if l_induk_row else None
    st.info(
        f"**Induk pertanyaan ini:** `{kode_induk_terdeteksi}`" + (f", {l_induk}" if l_induk else "")
        + f"\n\nNama induk (terkini): `{nama_induk_terkini or '(belum ditentukan)'}`"
        + (f"  →  saran anak: `{nama_induk_terkini}{akhiran_terdeteksi}`" if nama_induk_terkini else "")
    )
    _ci = cek_induk_untuk_anak(id_survei, kode, label, saran)
    if _ci["punya_induk"] and _ci["status_induk"] != "SELESAI" and _ci["metode"] == "posisi":


        st.warning(
            f"Pertanyaan ini diperlakukan sebagai **lanjutan** dari kolom sebelumnya `{_ci['kode_induk']}` "
            f"(status: {_ci['status_induk']}), dasarnya hanya urutan kolom di file, jadi ini TEBAKAN. "
            f"Bila menurut Anda ini pertanyaan yang berdiri sendiri, pilih variabel yang cocok dari Top-5/'Cari yang lain' di bawah."
        )
    elif _ci["punya_induk"] and _ci["status_induk"] != "SELESAI":
        anak_terkunci = True
        st.error(
            f"**Anak ini TERKUNCI.** Induknya `{_ci['kode_induk']}` berstatus **{_ci['status_induk']}**, jadi nama induk di atas "
            f"baru SARAN, bukan keputusan. Tombol Pilih/Simpan dinonaktifkan sampai induknya disetujui "
            f"(anak otomatis ikut begitu induknya disetujui). Anda tetap bisa Lewati atau Hapus."
        )
        if _ci["status_induk"] == "BELUM":
            _kp = jalankan_query("SELECT keputusan FROM antrian_review WHERE id_survei=? AND kode_asli=?", (id_survei, _ci["kode_induk"]))
            if _kp and _kp[0][0] == "LEWATI":
                if st.button(f"Munculkan induk `{_ci['kode_induk']}` lebih dulu", key=f"munculkan_induk_{id_antrian}"):
                    jalankan_perintah("UPDATE antrian_review SET keputusan='BELUM' WHERE id_survei=? AND kode_asli=?", (id_survei, _ci["kode_induk"]))
                    st.rerun()

st.divider()

with st.container(border=True):
    kol_kode, kol_badge = st.columns([3, 1])
    kol_kode.markdown(f"### `{kode}`")
    kol_badge.markdown(
        f'<div style="text-align:right; padding-top:14px;">{badge_status(status)}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(f"**{label}**")
    if skor is not None:
        st.caption(f"Skor pencocokan otomatis: **{skor}**")

_catatan_tampil = re.sub(r"\[(WORDING_LENGKAP|skor anak[^\]]*)\]", "", catatan or "").strip()
if "[WORDING_LENGKAP]" in (catatan or ""):
    st.caption(":material/description: Teksnya diambil dari berkas wording, bukan dari label SPSS.")
if _catatan_tampil and not kode_induk_terdeteksi:
    st.warning(_catatan_tampil)

st.divider()

if status == "PII_TERDETEKSI":
    st.error("Kolom ini terdeteksi PII (data pribadi).")
    kol1, kol2, kol3 = st.columns(3)
    if kol1.button("Kecualikan (jangan masukkan)"):
        jalankan_perintah("UPDATE antrian_review SET keputusan='DIHAPUS', diputuskan_oleh=?, tanggal_diputuskan=datetime('now') WHERE id_antrian=?", (NAMA_PENINJAU, id_antrian))
        st.rerun()
    with kol2.popover("Ini BUKAN PII"):
        nama_manual = st.text_input("Nama variabel", key=f"pii_nama_{id_antrian}")
        if st.button("Simpan sebagai variabel biasa", key=f"pii_simpan_{id_antrian}") and nama_manual:
            simpan_keputusan(id_antrian, id_survei, "BUAT_BARU", nama_manual, NAMA_PENINJAU)
            st.rerun()
    with kol3.popover("Ya PII, tapi tetap simpan"):
        st.caption(
            "Untuk data yang memang perlu tersimpan untuk kebutuhan internal (misal audit/kontak "
            "ulang responden). Tersimpan ke database yang SAMA, tapi ditandai PII, bisa "
            "dikecualikan lagi nanti saat export data ke luar."
        )
        label_bersih_pii = bersihkan_label_survei(id_survei, kode, label) if label else ""
        top_pii = cari_top_kandidat(label_bersih_pii, n=3, id_survei_kecualikan=id_survei, hanya_pii=True)
        top_pii_relevan = [t for t in top_pii if t[0] >= 0.5]
        if top_pii_relevan:
            st.caption("Kandidat variabel PII yang sudah ada, mirip dengan ini:")
            for j, (skor_p, nama_p, label_p) in enumerate(top_pii_relevan):
                kol_p1, kol_p2 = st.columns([4, 1.3])
                kol_p1.markdown(f"**{skor_p}** &nbsp; `{nama_p}`")
                kol_p1.caption(label_p)
                if kol_p2.button("Pilih", key=f"pii_pilih_{id_antrian}_{j}", width="stretch"):
                    simpan_keputusan(id_antrian, id_survei, "GUNAKAN_EXISTING", nama_p, NAMA_PENINJAU)
                    st.rerun()
            st.caption("Atau, bila tidak ada yang cocok, isi nama baru:")
        nama_manual_pii = st.text_input("Nama variabel", key=f"pii_nama_tetap_{id_antrian}")
        if st.button("Simpan & tandai PII", key=f"pii_simpan_tetap_{id_antrian}") and nama_manual_pii:
            simpan_keputusan(id_antrian, id_survei, "BUAT_BARU", nama_manual_pii, NAMA_PENINJAU)
            jalankan_perintah("UPDATE master_variabel SET mengandung_pii=1 WHERE nama_variabel=?", (nama_manual_pii,))
            st.rerun()

elif status == "REVIEW_SET":
    st.info(_teks_rencana_set(_rencana_set_tampil(konteks.dir_data(), kode, label)))
    if st.button("Setujui otomatis (aturan posisi)", type="primary", key=f"set_otomatis_{id_antrian}"):
        try:
            h = setujui_set_otomatis(id_antrian, id_survei, kode, label, NAMA_PENINJAU, skor_minimum=0.0)
            st.success(f"Selesai: {h['jumlah_tersimpan']} kolom disambungkan ({h['jumlah_warisan']} warisan, {h['jumlah_baru']} baru).")
            st.rerun()
        except Exception as e:
            st.error(f"Gagal: {e}")
    with st.expander("Ubah nama manual / pakai kata pembeda", expanded=False):
        _render_bongkar_set(id_antrian, id_survei, kode, label, key_prefix=f"single_{id_antrian}")

else:
    st.markdown("#### Top-5 kandidat paling mirip di database")
    label_bersih = bersihkan_label_survei(id_survei, kode, label) if label else ""
    top5 = cari_top_kandidat(label_bersih, n=5, id_survei_kecualikan=id_survei)

    anak_terdeteksi = cari_anak_dalam_antrian(id_survei, kode)
    if anak_terdeteksi:
        daftar_anak_txt = "; ".join(
            f"`{k}` (isi: \"{(l or '')[:60]}\") &rarr; berakhiran `{a}`"
            for _, k, a, l in anak_terdeteksi
        )
        st.info(f"Kolom ini punya {len(anak_terdeteksi)} anakan: {daftar_anak_txt}. Ikut auto-disetujui saat induk di-approve.", icon=":material/link:")

    for i, (skor_k, nama_k, label_k) in enumerate(top5):
        with st.container(border=True):
            kol_kiri, kol_tombol = st.columns([9, 1.3])
            kol_kiri.markdown(f"**{skor_k}**&nbsp;&nbsp;&nbsp;`{nama_k}`")
            kol_kiri.caption(label_k)
            if kol_tombol.button("Pilih", key=f"pilih_{id_antrian}_{i}", width="stretch", disabled=anak_terkunci):
                simpan_keputusan(id_antrian, id_survei, "GUNAKAN_EXISTING", nama_k, NAMA_PENINJAU)
                for id_antrian_anak, kode_anak, akhiran_anak, _label_anak in anak_terdeteksi:
                    simpan_keputusan(id_antrian_anak, id_survei, "AUTO_ANAK", f"{nama_k}{akhiran_anak}", NAMA_PENINJAU)
                if anak_terdeteksi:
                    st.success(f"Induk + {len(anak_terdeteksi)} anakan berhasil disetujui sekaligus.")
                st.rerun()

            with st.expander("Detail (posisi struktural / ganti nama)", expanded=False):
                posisi_kandidat = posisi_lintas_survei(nama_k)
                if posisi_kandidat:
                    teks_posisi = "  |  ".join(
                        f"{nama_s}: `{kode_s}` (#{urutan_s if urutan_s is not None else '?'})"
                        for nama_s, kode_s, urutan_s in posisi_kandidat
                    )
                    st.caption(f"Posisi struktural: {teks_posisi}")

                st.markdown(f"**Ganti nama '{nama_k}'** (bila kurang informatif)")
                jumlah_pakai = jalankan_query(
                    "SELECT COUNT(*), COUNT(DISTINCT id_survei) FROM alias_variabel av JOIN master_variabel mv ON mv.id_variabel=av.id_variabel WHERE mv.nama_variabel=?",
                    (nama_k,),
                )[0]
                st.caption(
                    f"Dipakai oleh {jumlah_pakai[0]} kolom dari {jumlah_pakai[1]} survei, "
                    f"ganti nama di sini akan mengubah SEMUANYA sekaligus."
                )
                anak_lainnya = cari_anak_lainnya(nama_k)
                if anak_lainnya:
                    st.caption(
                        f"Terdeteksi {len(anak_lainnya)} variabel 'Lainnya' anak dari variabel ini "
                        "(namanya ikut disesuaikan otomatis bila dicentang):"
                    )
                    for na, _, _ in anak_lainnya:
                        st.caption(f"  - `{na}`")
                    ikutkan_anak = st.checkbox("Ikutkan rename ke anak Lainnya", value=True, key=f"anak_{id_antrian}_{i}")
                else:
                    ikutkan_anak = False

                nama_pengganti = st.text_input("Nama baru", value=nama_k, key=f"rename_{id_antrian}_{i}")
                if st.button("Ganti nama (TANPA memilih untuk baris ini)", key=f"renamebtn_{id_antrian}_{i}"):
                    nama_baru_bersih = nama_pengganti.strip()
                    if not nama_baru_bersih or nama_baru_bersih == nama_k:
                        st.error("Isi dulu nama baru yang beda dari nama saat ini.")
                    else:
                        sudah_ada = jalankan_query(
                            "SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_baru_bersih,)
                        )
                        if sudah_ada:
                            st.error(
                                f"Nama '{nama_baru_bersih}' sudah dipakai variabel lain. "
                                "Bila maksudnya memang mau GABUNG 2 variabel ini, lakukan lewat "
                                "halaman Kelola Variabel, bukan dari sini."
                            )
                        else:
                            jalankan_perintah(
                                "UPDATE master_variabel SET nama_variabel=? WHERE nama_variabel=?",
                                (nama_baru_bersih, nama_k),
                            )
                            if ikutkan_anak:
                                for nama_anak_lama, _, _ in anak_lainnya:
                                    nama_anak_baru = nama_anak_lama.replace(nama_k, nama_baru_bersih)
                                    if not jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_anak_baru,)):
                                        jalankan_perintah(
                                            "UPDATE master_variabel SET nama_variabel=? WHERE nama_variabel=?",
                                            (nama_anak_baru, nama_anak_lama),
                                        )


                            st.success(f"Nama berhasil diganti jadi '{nama_baru_bersih}'. Baris ini BELUM dipilih, klik 'Pilih' di atas bila mau pakai variabel ini.")
                            st.rerun()

    st.divider()
    st.markdown("#### Atau, ini variabel baru")
    nama_saran_terbaik = f"{nama_induk_terkini}{akhiran_terdeteksi}" if (kode_induk_terdeteksi and nama_induk_terkini) else (saran or "")


    nama_baru = st.text_input("Nama variabel baru", value=nama_saran_terbaik, key=f"baru_{id_antrian}_{hash(nama_saran_terbaik) % 100000}")
    if st.button("Simpan sebagai variabel baru", type="primary", key=f"simpanbaru_{id_antrian}", disabled=anak_terkunci):
        if not nama_baru.strip():
            st.error("Isi nama variabel dulu.")
        else:
            nama_baru_bersih = nama_baru.strip()
            simpan_keputusan(id_antrian, id_survei, "BUAT_BARU", nama_baru_bersih, NAMA_PENINJAU)
            for id_antrian_anak, kode_anak, akhiran_anak, _label_anak in anak_terdeteksi:
                simpan_keputusan(id_antrian_anak, id_survei, "AUTO_ANAK", f"{nama_baru_bersih}{akhiran_anak}", NAMA_PENINJAU)
            if anak_terdeteksi:
                st.success(f"Induk + {len(anak_terdeteksi)} anakan berhasil disetujui sekaligus.")
            st.rerun()

    st.markdown("")
    if st.button("Tidak ada yang cocok di atas? Cari yang lain (metode berbeda)", key=f"caribeda_{id_antrian}"):
        st.session_state[f"tampil_alt_{id_antrian}"] = True

    if st.session_state.get(f"tampil_alt_{id_antrian}"):
        st.caption(
            "Metode kedua ini membandingkan KUMPULAN KATA (tidak peduli urutan kalimat), "
            "untuk menangkap kasus 2 pertanyaan isinya sama tapi klausanya disusun beda. "
            "Pengaman topik (misalnya biaya dan waktu tunggu) tetap berlaku."
        )
        top5_alt = cari_top_kandidat(label_bersih, n=5, metode="kata", kecualikan=[n for _, n, _ in top5], id_survei_kecualikan=id_survei)
        for j, (skor_alt, nama_alt, label_alt) in enumerate(top5_alt):
            with st.container(border=True):
                kol_kiri_alt, kol_tombol_alt = st.columns([9, 1.3])
                kol_kiri_alt.markdown(f"**{skor_alt}**&nbsp;&nbsp;&nbsp;`{nama_alt}`")
                kol_kiri_alt.caption(label_alt)
                if kol_tombol_alt.button("Pilih", key=f"pilih_alt_{id_antrian}_{j}", width="stretch", disabled=anak_terkunci):
                    simpan_keputusan(id_antrian, id_survei, "GUNAKAN_EXISTING", nama_alt, NAMA_PENINJAU)
                    st.session_state[f"tampil_alt_{id_antrian}"] = False
                    st.rerun()

    st.markdown("")
    with st.expander(":material/search: Cari langsung kode standar / pertanyaan di database (berjaga-jaga bila saran di atas tidak pas)", expanded=False):
        st.caption(
            "Pencarian manual lewat KODE STANDAR atau PERTANYAANNYA, tidak pakai skor kemiripan sama "
            "sekali, hanya cari teks. Mengabaikan underscore, besar/kecil huruf, dan urutan kata, misal "
            "cari \"masalah kota\" tetap menemukan `MASALAH_PALING_MENDESAK_KOTA`."
        )
        kata_cari_manual = st.text_input(
            "Cari kode standar / pertanyaan", key=f"cari_kode_manual_{id_antrian}",
            placeholder="misal: masalah mendesak", label_visibility="collapsed",
        )
        if kata_cari_manual.strip():
            hasil_cari_manual = cari_kode_standar_manual(kata_cari_manual, id_survei, n=20)
            if not hasil_cari_manual:
                st.caption("Tidak ditemukan kode standar/pertanyaan yang cocok.")
            for m, h in enumerate(hasil_cari_manual):
                with st.container(border=True):
                    kol_kiri_m, kol_tombol_m = st.columns([9, 1.3])
                    kol_kiri_m.markdown(f"`{h['nama_variabel']}`")
                    if h["label_tampil"]:
                        kol_kiri_m.caption(h["label_tampil"])
                    konfirmasi_bentrok_m = True
                    if h["sudah_dipakai_survei_ini"]:
                        daftar_kode_bentrok = ", ".join(f"`{k}`" for k in h["kode_bentrok"])
                        kol_kiri_m.warning(
                            f"Kode ini sudah punya {len(h['kode_bentrok'])} kolom dari file ini "
                            f"({daftar_kode_bentrok}). Silakan cek kembali pertanyaannya, biasanya "
                            "1 kode standar hanya dipakai 1 kolom per file.",
                            icon=":material/warning:",
                        )
                        konfirmasi_bentrok_m = kol_kiri_m.checkbox(
                            "Saya sudah cek pertanyaannya, tetap hubungkan ke kode ini",
                            key=f"konfirmasi_bentrok_{id_antrian}_{m}",
                        )
                    if kol_tombol_m.button(
                        "Pilih", key=f"pilih_manual_{id_antrian}_{m}", width="stretch",
                        disabled=anak_terkunci or not konfirmasi_bentrok_m,
                    ):
                        simpan_keputusan(id_antrian, id_survei, "GUNAKAN_EXISTING", h["nama_variabel"], NAMA_PENINJAU)
                        for id_antrian_anak, kode_anak, akhiran_anak, _label_anak in anak_terdeteksi:
                            simpan_keputusan(id_antrian_anak, id_survei, "AUTO_ANAK", f"{h['nama_variabel']}{akhiran_anak}", NAMA_PENINJAU)
                        if anak_terdeteksi:
                            st.success(f"Induk + {len(anak_terdeteksi)} anakan berhasil disetujui sekaligus.")
                        st.rerun()

    kol_lewati, kol_hapus, kol_entitas = st.columns(3)
    if kol_lewati.button("Lewati dulu (putuskan nanti)", key=f"lewati_{id_antrian}", width="stretch"):
        jalankan_perintah("UPDATE antrian_review SET keputusan='LEWATI', diputuskan_oleh=?, tanggal_diputuskan=datetime('now') WHERE id_antrian=?", (NAMA_PENINJAU, id_antrian))
        st.rerun()

    with kol_hapus.popover("Hapus kolom ini", width="stretch"):
        st.caption(
            "Untuk kolom yang BUKAN pertanyaan sungguhan untuk responden ini, misal template "
            "kuesioner lama, atau kolom kosong semua (tidak ada isian "
            "sama sekali). BEDA dari 'Lewati', kolom ini tidak akan muncul lagi di antrian. Bila keliru, pulihkan lewat mode Kelola antrian."
        )
        if st.button("Ya, hapus dari antrian", key=f"hapusbtn_{id_antrian}", type="primary"):
            jalankan_perintah("UPDATE antrian_review SET keputusan='DIHAPUS', diputuskan_oleh=?, tanggal_diputuskan=datetime('now') WHERE id_antrian=?", (NAMA_PENINJAU, id_antrian))
            st.rerun()

    with kol_entitas.popover("Ini sebenarnya evaluasi entitas", width="stretch"):
        st.caption(
            "Untuk pertanyaan evaluasi per entitas (seperti 'seberapa puas dengan layanan X') yang terlewat dari "
            "deteksi otomatis. Dipindahkan ke Evaluasi Entitas, tidak muncul lagi di antrian review, aman "
            "tersimpan, dan bisa diputuskan di halaman Evaluasi Entitas."
        )
        if st.button("Ya, pindahkan ke Evaluasi Entitas", key=f"entitasbtn_{id_antrian}", type="primary"):
            jalankan_perintah("UPDATE antrian_review SET status_deteksi='EVALUASI_ENTITAS' WHERE id_antrian=?", (id_antrian,))
            hapus_pengecualian_entitas(id_survei, kode)
            st.success("Dipindahkan ke Evaluasi Entitas, tidak akan muncul lagi di antrian review.")
            st.rerun()

