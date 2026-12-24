import sys
import os

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app_lib.db_helpers import jalankan_query, jalankan_perintah
from app_lib.ui_theme import (
    inject_custom_css, header_dengan_logo, jump_ke_atas_bawah, jump_ke_atas_bawah_penutup,
    mulai_job_latar, ambil_hasil_job, set_notifikasi, dismiss_notifikasi, tampilkan_notifikasi,
)
from app_lib.backend_variabel import simpan_keputusan, setujui_bulk_evaluasi_entitas_lokal, kembalikan_entitas_ke_review_banyak
from app_lib.db_helpers import label_survei_lengkap
from app_lib.mesin_entitas import kelompokkan_baris_entitas
from inti import algoritma_pencocokan_variabel as cw

inject_custom_css()
header_dengan_logo("Evaluasi Entitas")

st.caption(
    "Tinjau baris evaluasi entitas yang belum diputuskan dari seluruh survei, agar entitas yang sama "
    "dapat digabung menjadi satu variabel.",
    help="Mencakup pertanyaan seperti pernah memakai, kepuasan, alasan, dan sifat, untuk layanan, merek, produk, atau instansi.",
)

_kunci_job_kembali = "evaluasi_entitas_kembalikan_ke_review"
_hasil_job_kembali = ambil_hasil_job(_kunci_job_kembali)
if _hasil_job_kembali and _hasil_job_kembali.get("masih_jalan"):
    st.info(
        "Sedang mengembalikan kolom ke review dan mengklasifikasi ulang di latar belakang (lihat progress + tombol "
        "Batalkan di sidebar). Aman pindah ke halaman lain sambil menunggu.",
        icon=":material/hourglass_top:",
    )
elif _hasil_job_kembali and _hasil_job_kembali.get("selesai"):
    if _hasil_job_kembali.get("dibatalkan"):
        set_notifikasi(_kunci_job_kembali, "Dibatalkan. Survei yang belum sempat diproses tetap di Evaluasi Entitas.", tipe="warning", icon=":material/cancel:")
    elif "error" in _hasil_job_kembali:
        set_notifikasi(_kunci_job_kembali, f"Gagal mengembalikan: {_hasil_job_kembali['error']}", tipe="error")
    else:
        _n_kembali, _pesan_kembali, _ringkas_kembali = _hasil_job_kembali["nilai"]
        _rinci = ", ".join(f"{s}: {c}" for s, c in sorted(_ringkas_kembali.items()))
        if _pesan_kembali:
            set_notifikasi(
                _kunci_job_kembali,
                f"{_n_kembali} kolom dikembalikan ke review. Ada survei yang tidak bisa diproses.",
                tipe="warning", detail=_pesan_kembali,
            )
        else:
            set_notifikasi(
                _kunci_job_kembali,
                f"{_n_kembali} kolom dikembalikan ke antrian review biasa dan sudah diklasifikasi ulang ({_rinci}).",
            )
    st.rerun()
if tampilkan_notifikasi(_kunci_job_kembali):
    for _id_s in st.session_state.get("_kembali_entitas_survei", []):
        _r = jalankan_query("SELECT nama_survei, tahun_survei, bulan_survei FROM sumber_survei WHERE id_survei=?", (_id_s,))
        if not _r:
            continue
        if st.button(f"Buka Review Pencocokan: {_r[0][0]}", icon=":material/rate_review:", key=f"buka_review_{_id_s}"):
            st.session_state["_val_survei_aktif_global"] = label_survei_lengkap(_r[0][0], _r[0][1], _r[0][2], _id_s)
            st.session_state["_val_mode_radio_review"] = ":material/rate_review: Review baris baru"
            dismiss_notifikasi(_kunci_job_kembali)
            st.switch_page("pages_app/3_review_pencocokan.py")

def _mulai_kembalikan(peta):
    dismiss_notifikasi(_kunci_job_kembali)
    st.session_state["_kembali_entitas_survei"] = sorted(peta.keys())
    mulai_job_latar(
        _kunci_job_kembali, "Mengembalikan kolom entitas ke review", kembalikan_entitas_ke_review_banyak,
        peta, peninjau=st.session_state.get("nama_peninjau", ""),
        estimasi_detik=max(8.0, 8.0 * len(peta)),
        halaman="pages_app/8_evaluasi_entitas.py",
    )
    st.rerun()

baris_mentah_asli = jalankan_query("""
    SELECT ar.id_survei, COALESCE(ss.nama_survei, 'Survei #' || ar.id_survei), ar.id_antrian, ar.kode_asli, ar.label_asli, ar.urutan_dalam_file
    FROM antrian_review ar
    JOIN sumber_survei ss ON ss.id_survei = ar.id_survei
    WHERE ar.status_deteksi = 'EVALUASI_ENTITAS' AND ar.keputusan = 'BELUM'
""")


peta_provinsi_survei = {
    r[0]: r[1] for r in jalankan_query("SELECT id_survei, provinsi FROM sumber_survei")
}

if not baris_mentah_asli:
    st.success("Tidak ada baris Evaluasi Entitas yang menunggu review. Semua sudah diputuskan (atau memang belum ada).")
    st.stop()


id_survei_terlibat = sorted({r[0] for r in baris_mentah_asli})
peta_urutan_asli = {}
for id_survei in id_survei_terlibat:
    baris_file = jalankan_query(
        "SELECT file_sumber_decode, file_sumber FROM sumber_survei WHERE id_survei=?", (id_survei,)
    )
    file_decode, file_crosswalk = baris_file[0] if baris_file else (None, None)
    path_file = file_decode or file_crosswalk
    if not path_file or not os.path.exists(path_file):
        continue
    try:
        kode_list, _label_list = cw.baca_header_universal(path_file)
        for idx, kode in enumerate(kode_list):
            peta_urutan_asli[(id_survei, kode)] = idx
    except Exception:
        continue

baris_mentah = []
jumlah_urutan_tak_ketemu = 0
for id_survei, nama_survei_ini, id_antrian, kode_asli, label_asli, urutan_lama in baris_mentah_asli:
    urutan_asli = peta_urutan_asli.get((id_survei, kode_asli))
    if urutan_asli is None:
        urutan_asli = urutan_lama
        jumlah_urutan_tak_ketemu += 1
    baris_mentah.append((id_survei, nama_survei_ini, id_antrian, kode_asli, label_asli, urutan_asli))

if jumlah_urutan_tak_ketemu:
    st.caption(
        f"({jumlah_urutan_tak_ketemu} baris tidak ditemukan urutan aslinya, file sumber survei itu mungkin belum "
        "diupload ke Decode Data, jadi resolusi anak-induk untuk baris itu kurang akurat.)"
    )

kelompok, gagal = kelompokkan_baris_entitas(baris_mentah)
kelompok_duplikat_survei = [k for k in kelompok if k.get("duplikat_dalam_survei")]
kelompok_gabung = sorted(
    [k for k in kelompok if k["jumlah_survei"] > 1 and not k.get("duplikat_dalam_survei")],
    key=lambda x: (-x["jumlah_survei"], x["nama_calon"]),
)
kelompok_lokal = [k for k in kelompok if k["jumlah_survei"] == 1 and not k.get("duplikat_dalam_survei")]


entitas_overlap_unik = {(k["entitas"], k["jenis"], k["sifat"]) for k in kelompok_gabung}

kolA, kolB, kolC, kolD, kolE = st.columns(5)
kolA.metric("Menunggu", len(baris_mentah))
kolB.metric("Lintas survei", len(entitas_overlap_unik))
kolC.metric("Ganda", len(kelompok_duplikat_survei))
kolD.metric("Satu survei", len(kelompok_lokal))
kolE.metric("Tidak dikenali", len(gagal))

st.divider()


tampilkan_notifikasi("evaluasi_entitas_duplikat")
if kelompok_duplikat_survei:
    kol_judul_d0, kol_info_d0 = st.columns([5, 1])
    kol_judul_d0.markdown("## 0. Duplikat dalam 1 survei (perlu keputusan manual)")
    with kol_info_d0.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Entitas+jenis pertanyaan yang SAMA PERSIS muncul lebih dari 1 kali di survei yang SAMA, kemungkinan "
            "besar pertanyaan yang sengaja ditanya ulang di bagian lain kuesioner (cek konsistensi jawaban), BUKAN "
            "1 pertanyaan yang kebetulan ganda. TIDAK bisa di-approve sekaligus, putuskan nama tiap kejadian "
            "satu per satu di bawah (saran: yang pertama pakai nama asli, yang berikutnya diberi akhiran _ULANG)."
        )
    from collections import defaultdict as _defaultdict
    per_induk_dup = _defaultdict(list)
    for k in kelompok_duplikat_survei:
        per_induk_dup[(k["id_survei"], k["entitas"], k["jenis"], k["sifat"])].append(k)

    jump_ke_atas_bawah("duplikat_dalam_survei")
    for (id_s_dup, entitas_dup, jenis_dup, sifat_dup), anggota_dup in sorted(per_induk_dup.items(), key=lambda x: x[1][0]["anggota"][0][1]):
        nama_survei_dup = anggota_dup[0]["anggota"][0][1]
        label_sifat_dup = f", sifat: {sifat_dup}" if sifat_dup else ""
        with st.expander(f"**{entitas_dup}** ({jenis_dup}{label_sifat_dup}), {nama_survei_dup}, muncul {len(anggota_dup)}x", expanded=False):
            nama_final_per_k = {}
            for i, k in enumerate(anggota_dup):
                kode_ini = k["anggota"][0][3]
                kunci_widget_dup = f"dup_{id_s_dup}_{entitas_dup}_{jenis_dup}_{sifat_dup}_{i}".replace(" ", "_")
                nama_final_per_k[i] = st.text_input(
                    f"Nama untuk `{kode_ini}`", value=k["nama_calon"], key=f"nama_{kunci_widget_dup}",
                )
            if st.button(f"Setujui semua {len(anggota_dup)} kejadian dengan nama di atas", icon=":material/check_circle:", key=f"btn_{id_s_dup}_{entitas_dup}_{jenis_dup}_{sifat_dup}".replace(" ", "_")):
                for i, k in enumerate(anggota_dup):
                    id_survei_m, _nama_survei_m, id_antrian_m, _kode_m = k["anggota"][0]
                    simpan_keputusan(id_antrian_m, id_survei_m, "SELESAI", nama_final_per_k[i], "evaluasi_entitas_duplikat_survei")
                set_notifikasi("evaluasi_entitas_duplikat", f"{len(anggota_dup)} kejadian disetujui.")
                st.rerun()
    jump_ke_atas_bawah_penutup("duplikat_dalam_survei")

    st.divider()


kol_judul_d1, kol_info_d1 = st.columns([5, 1])
kol_judul_d1.markdown("## 1. Kandidat gabung lintas survei")
with kol_info_d1.popover("Kegunaan", icon=":material/info:"):
    st.caption(
        "Entitas yang sama terdeteksi muncul di LEBIH DARI 1 survei. Anda putuskan: gabung jadi "
        "1 variabel yang dipakai bareng semua survei itu, atau tetap dipisah per survei (misal ternyata namanya "
        "kebetulan sama tapi yang dimaksud berbeda)."
    )

tampilkan_notifikasi("evaluasi_entitas_gabung_borongan")
tampilkan_notifikasi("evaluasi_entitas_gabung_1")
tampilkan_notifikasi("evaluasi_entitas_pisah_1")
if not kelompok_gabung:
    st.info("Tidak ada entitas yang overlap lintas survei saat ini.")
else:


    from collections import defaultdict
    per_entitas = defaultdict(list)
    for k in kelompok_gabung:
        per_entitas[(k["entitas"], k["jenis"], k["sifat"])].append(k)

    daftar_grup_gabung = sorted(per_entitas.items(), key=lambda x: (-len(x[1]), x[0][0]))

    kol_judul_d1b, kol_info_d1b = st.columns([5, 1])
    kol_judul_d1b.markdown("#### Mode sekaligus")
    with kol_info_d1b.popover("Kegunaan", icon=":material/info:"):
        st.caption(
            "Centang grup yang namanya sudah pas (bisa diedit per grup di bawah bila perlu), lalu Gabung sekaligus, "
            "tidak usah klik 1-1. Grup yang namanya SUDAH ADA variabelnya ditandai, agar Anda tahu itu akan menempel ke "
            "yang lama (bukan membuat baru)."
        )
    kunci_centang_gabung = "_centang_gabung_borongan"
    if kunci_centang_gabung not in st.session_state:
        st.session_state[kunci_centang_gabung] = {}
    kol_cg1, kol_cg2 = st.columns(2)
    for kol, teks, nilai in ((kol_cg1, "Centang semua", True), (kol_cg2, "Kosongkan semua centang", False)):
        if kol.button(teks):
            for (entitas, jenis, sifat), _d in daftar_grup_gabung:
                st.session_state[kunci_centang_gabung][(entitas, jenis, sifat)] = nilai
                st.session_state[f"cb_{entitas}_{jenis}_{sifat}".replace(" ", "_")] = nilai

    st.caption("Bila ada yang salah gabung, bisa dibatalkan satu per satu lewat halaman **Review Pencocokan**, mode **Riwayat**.")
    if st.button("Gabung SEMUA yang tercentang", type="primary", icon=":material/check_circle:"):
        jumlah_grup, jumlah_baris = 0, 0
        for (entitas, jenis, sifat), daftar_k in daftar_grup_gabung:
            if not st.session_state[kunci_centang_gabung].get((entitas, jenis, sifat)):
                continue
            kunci_widget_cek = f"nama_gabung_{entitas}_{jenis}_{sifat}".replace(" ", "_")
            nama_dipakai = st.session_state.get(kunci_widget_cek, daftar_k[0]["nama_calon"])
            for k in daftar_k:
                for id_survei, _nama_survei, id_antrian, _kode in k["anggota"]:
                    simpan_keputusan(id_antrian, id_survei, "SELESAI", nama_dipakai, "evaluasi_entitas_gabung_borongan")
                    jumlah_baris += 1
            jumlah_grup += 1
        set_notifikasi("evaluasi_entitas_gabung_borongan", f"{jumlah_grup} grup digabung sekaligus ({jumlah_baris} baris disetujui).")
        st.rerun()

    st.divider()
    jump_ke_atas_bawah("gabung_lintas_survei")

    for (entitas, jenis, sifat), daftar_k in daftar_grup_gabung:
        nama_calon = daftar_k[0]["nama_calon"]
        label_sifat = f", sifat: {sifat}" if sifat else ""
        sudah_ada = jalankan_query("SELECT id_variabel FROM master_variabel WHERE nama_variabel=?", (nama_calon,))
        tanda_status = "variabel SUDAH ADA (akan menempel ke situ)" if sudah_ada else "variabel BARU"
        provinsi_grup = {peta_provinsi_survei.get(k["id_survei"]) for k in daftar_k}
        provinsi_grup.discard(None)
        if len(provinsi_grup) == 1:
            tanda_provinsi = f", semua di **{next(iter(provinsi_grup))}** (kemungkinan besar memang sama)"
        elif len(provinsi_grup) > 1:
            tanda_provinsi = f", provinsi BEDA ({', '.join(sorted(provinsi_grup))}), cek lagi, bisa jadi hal yang berbeda"
        else:
            tanda_provinsi = ", provinsi belum terisi"
        with st.expander(f"**{entitas}** ({jenis}{label_sifat}), muncul di {len(daftar_k)} survei → `{nama_calon}` ({tanda_status}){tanda_provinsi}", expanded=False):
            default_centang_grup = st.session_state[kunci_centang_gabung].get((entitas, jenis, sifat), True)
            dicentang = st.checkbox("Ikutkan di mode sekaligus", value=default_centang_grup, key=f"cb_{entitas}_{jenis}_{sifat}".replace(" ", "_"))
            st.session_state[kunci_centang_gabung][(entitas, jenis, sifat)] = dicentang

            for k in daftar_k:
                daftar_kode = ", ".join(f"`{a[3]}`" for a in k["anggota"])
                nama_survei_ini = k["anggota"][0][1]
                provinsi_ini = peta_provinsi_survei.get(k["id_survei"]) or "(provinsi belum terisi)"
                st.caption(f"**{nama_survei_ini}** · :material/location_on: {provinsi_ini}: {daftar_kode}")

            kunci_widget = f"gabung_{entitas}_{jenis}_{sifat}".replace(" ", "_")
            nama_final = st.text_input("Nama variabel final", value=nama_calon, key=f"nama_{kunci_widget}")
            kol_g1, kol_g2 = st.columns(2)
            if kol_g1.button(f"Gabung jadi 1 variabel ({len(daftar_k)} survei)", icon=":material/check_circle:", key=f"btn_gabung_{kunci_widget}", type="primary"):
                jumlah_disimpan = 0
                for k in daftar_k:
                    for id_survei, _nama_survei, id_antrian, _kode in k["anggota"]:
                        simpan_keputusan(id_antrian, id_survei, "SELESAI", nama_final, "evaluasi_entitas_gabung")
                        jumlah_disimpan += 1
                set_notifikasi("evaluasi_entitas_gabung_1", f"Digabung, {jumlah_disimpan} baris disetujui jadi `{nama_final}`.")
                st.rerun()
            if kol_g2.button("Pisah per survei (jangan digabung)", icon=":material/call_split:", key=f"btn_pisah_{kunci_widget}"):
                jumlah_disimpan = 0
                for k in daftar_k:
                    for id_survei, nama_survei_ini, id_antrian, kode in k["anggota"]:


                        nama_per_survei = f"{k['nama_calon']}_S{id_survei}"
                        simpan_keputusan(id_antrian, id_survei, "SELESAI", nama_per_survei, "evaluasi_entitas_pisah")
                        jumlah_disimpan += 1
                set_notifikasi("evaluasi_entitas_pisah_1", f"Dipisah, {jumlah_disimpan} baris disetujui jadi variabel terpisah per survei.")
                st.rerun()
    jump_ke_atas_bawah_penutup("gabung_lintas_survei")

st.divider()


st.markdown("## 2. Kandidat lokal (hanya 1 survei)")
st.caption("Entitas ini hanya muncul di 1 survei, aman disetujui sekaligus, tidak perlu keputusan gabung/pisah.")

_kunci_job_lokal_borongan = "evaluasi_entitas_lokal_borongan"
_hasil_job_lokal_borongan = ambil_hasil_job(_kunci_job_lokal_borongan)
if _hasil_job_lokal_borongan and _hasil_job_lokal_borongan.get("masih_jalan"):
    st.info(
        "Sedang menyetujui kandidat lokal di latar belakang (lihat progress + tombol Batalkan di sidebar). "
        "Aman pindah ke halaman lain sambil menunggu.",
        icon=":material/hourglass_top:",
    )
elif _hasil_job_lokal_borongan and _hasil_job_lokal_borongan.get("selesai"):
    if _hasil_job_lokal_borongan.get("dibatalkan"):
        set_notifikasi(
            _kunci_job_lokal_borongan,
            "Dibatalkan sebelum sempat menulis apapun, aman, baris lama tidak disentuh.",
            tipe="warning", icon=":material/cancel:",
        )
    elif "error" in _hasil_job_lokal_borongan:
        set_notifikasi(_kunci_job_lokal_borongan, str(_hasil_job_lokal_borongan["error"]), tipe="error")
    else:
        _hasil_lokal_borongan = _hasil_job_lokal_borongan["nilai"]
        _pesan_lokal_borongan = (
            f"Selesai, {_hasil_lokal_borongan['jumlah_disimpan']} baris dari "
            f"{_hasil_lokal_borongan['n_kelompok_selesai']} kandidat lokal disetujui."
        )
        if _hasil_lokal_borongan.get("dibatalkan_di_tengah"):
            _sisa_lokal = _hasil_lokal_borongan["total_kelompok"] - _hasil_lokal_borongan["n_kelompok_selesai"]
            _pesan_lokal_borongan += f" (DIBATALKAN DI TENGAH JALAN, {_sisa_lokal} kandidat sisanya belum diproses.)"
        set_notifikasi(_kunci_job_lokal_borongan, _pesan_lokal_borongan)
    st.rerun()
tampilkan_notifikasi(_kunci_job_lokal_borongan)

if not kelompok_lokal:
    st.info("Tidak ada kandidat lokal saat ini.")
else:
    nama_sudah_ada_set = {r[0] for r in jalankan_query("SELECT nama_variabel FROM master_variabel")}
    jumlah_bakal_nempel = sum(1 for k in kelompok_lokal if k["nama_calon"] in nama_sudah_ada_set)
    if jumlah_bakal_nempel:
        st.caption(f":material/info: {jumlah_bakal_nempel} dari {len(kelompok_lokal)} kandidat ini namanya SUDAH ADA variabelnya, akan menempel ke yang lama, bukan membuat baru (buka daftar di bawah untuk lihat yang mana).")
    with st.expander(f"Lihat semua {len(kelompok_lokal)} kandidat lokal sebelum approve"):
        for k in sorted(kelompok_lokal, key=lambda x: x["nama_calon"]):
            daftar_kode = ", ".join(f"`{a[3]}`" for a in k["anggota"])
            ket_turunan = ", turunan" if k["turunan"] else ""
            ket_sudah_ada = ", sudah ada" if k["nama_calon"] in nama_sudah_ada_set else ", baru"
            st.caption(f"`{k['nama_calon']}`{ket_turunan}{ket_sudah_ada} ({k['anggota'][0][1]}): {daftar_kode}")

    st.caption("Bila ternyata ada yang salah disetujui, bisa dibatalkan satu per satu lewat halaman **Review Pencocokan**, mode **Riwayat**.")


    if st.button(f"Setujui sekaligus, semua {len(kelompok_lokal)} kandidat lokal", type="primary", icon=":material/check_circle:"):
        dismiss_notifikasi(_kunci_job_lokal_borongan)
        mulai_job_latar(
            _kunci_job_lokal_borongan, "Menyetujui kandidat lokal", setujui_bulk_evaluasi_entitas_lokal,
            kelompok_lokal, estimasi_detik=max(3.0, len(kelompok_lokal) / 15),
            halaman="pages_app/8_evaluasi_entitas.py",
        )
        st.rerun()

st.divider()


kol_judul_d3, kol_info_d3 = st.columns([5, 1])
kol_judul_d3.markdown("## 3. Gagal diekstrak")
with kol_info_d3.popover("Kegunaan", icon=":material/info:"):
    st.caption(
        "Label ini terdeteksi EVALUASI_ENTITAS tapi mesin ekstraksi tidak berhasil menangkap entitas/jenis pertanyaannya, "
        "kemungkinan pola kalimat baru yang belum ditangani. Bisa dilewati (tetap aman di antrian, tidak "
        "terhapus) sambil menunggu pola-nya ditambahkan."
    )
    st.caption(
        "Bila ternyata BUKAN pertanyaan entitas (misalnya pertanyaan biasa yang kebetulan menyebut nama), "
        "tekan **Kembalikan ke Review**. Kolom diklasifikasi ulang dengan aturan review biasa: SET jadi REVIEW_SET, "
        "kolom Lainnya ikut induknya, kolom mandiri dapat Top-5 kandidat."
    )


if not gagal:
    st.success("Tidak ada baris yang gagal diekstrak saat ini.")
else:
    jump_ke_atas_bawah("gagal_diekstrak")
    _peta_kembali_semua = {}
    for _g in gagal:
        _peta_kembali_semua.setdefault(_g[0], []).append(_g[3])
    if st.button(
        f"Kembalikan SEMUA {len(gagal)} baris di bagian ini ke Review", icon=":material/undo:", key="kembalikan_semua_gagal",
    ):
        _mulai_kembalikan(_peta_kembali_semua)
    for id_survei, nama_survei_ini, id_antrian, kode, label in gagal:
        kol_x1, kol_x3, kol_x2 = st.columns([4.5, 1.6, 1])
        kol_x1.caption(f"**[{nama_survei_ini}]** `{kode}`: {label[:120]}")
        if kol_x3.button("Kembalikan ke Review", key=f"kembalikan_gagal_{id_antrian}"):
            _mulai_kembalikan({id_survei: [kode]})
        if kol_x2.button("Lewati", key=f"lewati_gagal_{id_antrian}"):
            jalankan_perintah("UPDATE antrian_review SET keputusan='LEWATI' WHERE id_antrian=?", (id_antrian,))
            st.rerun()
    jump_ke_atas_bawah_penutup("gagal_diekstrak")
