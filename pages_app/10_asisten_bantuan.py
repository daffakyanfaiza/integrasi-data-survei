import os

import streamlit as st

from app_lib import asisten_bantuan as ab
from app_lib import konteks
from app_lib.ui_theme import header_dengan_logo, inject_custom_css

inject_custom_css()
header_dengan_logo("Asisten bantuan", "Tanya cara memakai aplikasi ini. Jawabannya diambil dari buku panduan, bukan dari data survei Anda.")

PUBLIK = konteks.mode_demo()
TANPA_AI, SERVER, BERKAS = "Tanpa AI", "Server model", "Berkas GGUF"


@st.cache_resource(max_entries=1, show_spinner="Menyiapkan pencarian...")
def _pencari(_tanda):
    return ab.buat_pencari()


@st.cache_resource(max_entries=1, show_spinner="Memuat model ke memori...")
def _model_gguf(path, _tanda):
    return ab.muat_gguf(path)


pencari = _pencari((os.path.getmtime(ab.FILE_PANDUAN), os.path.getmtime(ab.FILE_CONTOH)))

with open(ab.FILE_PANDUAN, "rb") as f:
    st.download_button("Unduh buku panduan (PDF)", f.read(), file_name="Panduan.pdf", mime="application/pdf", icon=":material/menu_book:")

with st.expander("Model AI (opsional)", icon=":material/smart_toy:"):
    cara = st.radio(
        "Cara menjawab", [TANPA_AI, SERVER, BERKAS], horizontal=True, key="asisten_cara",
        captions=["Tampilkan bagian panduan yang cocok", "Ollama, LM Studio, atau API lain", "Unggah model Anda sendiri"],
    )
    siap = cara == TANPA_AI
    if cara == SERVER:
        kol1, kol2 = st.columns(2)
        alamat = kol1.text_input("Alamat server", value="" if PUBLIK else "http://localhost:11434", key="asisten_alamat",
                                 help="Server apa pun yang mengikuti format chat OpenAI. Ollama: http://localhost:11434. LM Studio: http://localhost:1234.")
        kunci = kol2.text_input("Kunci API (bila perlu)", type="password", key="asisten_kunci",
                                help="Hanya disimpan selama halaman ini terbuka, tidak ditulis ke berkas.")
        if PUBLIK:
            st.caption("Demo ini berjalan di server, jadi tidak bisa menjangkau localhost di komputer Anda. Pakai alamat https, "
                       "atau jalankan aplikasinya di komputer sendiri untuk memakai Ollama.")
        if st.button("Cek koneksi", disabled=not alamat):
            try:
                st.session_state["asisten_daftar_model"] = ab.daftar_model(alamat, kunci, PUBLIK)
                st.success(f"Terhubung, {len(st.session_state['asisten_daftar_model'])} model tersedia.")
            except ValueError as e:
                st.error(str(e))
            except Exception:
                st.error("Server tidak dapat dihubungi. Pastikan server menyala dan alamatnya benar.")
        tersedia = st.session_state.get("asisten_daftar_model") or []
        model = st.selectbox("Model", tersedia, key="asisten_model_pilih") if tersedia else st.text_input(
            "Nama model", placeholder="misal: qwen2.5:3b-instruct", key="asisten_model_teks")
        siap = bool(alamat and model)
    elif cara == BERKAS:
        if PUBLIK:
            st.info("Unggah model dimatikan di demo online karena memori servernya kecil dan dipakai bersama. "
                    "Fitur ini aktif bila aplikasi dijalankan di komputer sendiri.")
        elif not ab.gguf_tersedia():
            st.info("Pasang dulu pustakanya, lalu jalankan ulang aplikasi:")
            st.code("pip install -r requirements-llm.txt", language="bash")
        else:
            st.caption("Hanya pakai model dari sumber yang Anda percaya. Model kecil (1–3 GB) sudah cukup untuk tugas ini.")
            unggah = st.file_uploader("Unggah berkas .gguf", type=["gguf"], key="asisten_gguf")
            path_gguf = st.text_input("Atau lokasi berkas di komputer ini", key="asisten_gguf_path",
                                      help="Lebih cepat daripada mengunggah untuk model besar.").strip().strip('"')
            if unggah is not None:
                path_gguf = os.path.join(konteks.sub_dir("model"), konteks.nama_file_aman(unggah.name))
                if not os.path.exists(path_gguf) or os.path.getsize(path_gguf) != unggah.size:
                    with open(path_gguf, "wb") as f:
                        while blok := unggah.read(8 << 20):
                            f.write(blok)
            siap = bool(path_gguf) and os.path.isfile(path_gguf) and path_gguf.lower().endswith(".gguf")
            if path_gguf and not siap:
                st.error("Berkas .gguf tidak ditemukan di lokasi itu.")
    if cara != TANPA_AI:
        st.caption(":material/shield: Yang dikirim ke model hanya pertanyaan Anda dan kutipan panduan.")

riwayat = st.session_state.setdefault("asisten_riwayat", [])


def _tampilkan_sumber(sumber, terbuka=False):
    for i, s in enumerate(sumber):
        with st.expander(f"{s['bagian']} (halaman {s['hal']})", expanded=terbuka and i == 0):
            for p in s["potongan"]:
                st.image(ab.gambar_potongan(p), width="stretch")


for r in riwayat:
    with st.chat_message(r["peran"]):
        st.markdown(r["teks"])
        _tampilkan_sumber(r.get("sumber", []))

if not riwayat:
    st.caption("Contoh pertanyaan:")
    contoh = ["Bagaimana kalau saya salah menyetujui kolom?", "Kenapa dua pertanyaan mirip tidak dicocokkan?",
              "Label pertanyaan saya terpotong, bagaimana?"]
    for teks in contoh:
        if st.button(teks):
            st.session_state["_asisten_pertanyaan_masuk"] = teks
            st.rerun()

pertanyaan = st.chat_input("Tulis pertanyaan Anda") or st.session_state.pop("_asisten_pertanyaan_masuk", None)
if pertanyaan:
    with st.chat_message("user"):
        st.markdown(pertanyaan)
    hasil = pencari.cari(pertanyaan)
    with st.chat_message("assistant"):
        if not hasil:
            jawaban = "Panduan tidak membahas hal itu. Coba sebutkan nama halaman atau tombolnya."
            st.markdown(jawaban)
        elif cara == TANPA_AI or not siap:
            jawaban = "Bagian panduan yang paling cocok:"
            st.markdown(jawaban)
        else:
            pesan = ab.susun_pesan(pertanyaan, hasil)
            try:
                aliran = ab.jawab_server(pesan, alamat, model, kunci, PUBLIK) if cara == SERVER else ab.jawab_gguf(
                    pesan, _model_gguf(path_gguf, os.path.getmtime(path_gguf)))
                jawaban = st.write_stream(aliran) or "Model tidak memberi jawaban. Lihat bagian panduan di bawah."
                st.caption("Dirangkum model AI dan bisa keliru. Cocokkan dengan sumbernya di bawah.")
            except Exception as e:
                jawaban = f"Model gagal menjawab: {e} Bagian panduan yang cocok tetap tersedia di bawah."
                st.warning(jawaban)
        _tampilkan_sumber(hasil, terbuka=True)
    riwayat += [{"peran": "user", "teks": pertanyaan}, {"peran": "assistant", "teks": jawaban, "sumber": hasil}]

if riwayat and st.button("Mulai percakapan baru", icon=":material/refresh:"):
    st.session_state["asisten_riwayat"] = []
    st.rerun()
