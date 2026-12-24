import json
import os

import pandas as pd
import streamlit as st

from inti import algoritma_pencocokan_variabel as cw
from inti import aturan_pencocokan as ap
from app_lib import konteks
from app_lib.ui_theme import header_dengan_logo, inject_custom_css

inject_custom_css()
header_dengan_logo("Cara kerja & akurasi", "Masalahnya, pendekatannya, dan seberapa sering tebakannya benar")

st.subheader("Masalahnya")
st.write("Empat survei, satu pertanyaan yang sama, empat cara menulisnya:")
st.dataframe(pd.DataFrame([
    ("Kota Nirmala 2023", "Q8", "Seberapa puas Ibu/Bapak dengan ketepatan waktu angkutan umum?"),
    ("Kota Arunika 2024", "C_1", "Seberapa puas Anda dengan ketepatan waktu transportasi umum?"),
    ("Kota Nirmala 2025", "V4", "Seberapa puas Anda dengan angkutan umum yang datang tepat waktu?"),
    ("Survei uji", "U7", "Seberapa puas Anda dengan ketepatan jadwal angkutan umum?"),
], columns=["Survei", "Kode", "Pertanyaan"]), hide_index=True, width="stretch")
st.write("Dengan puluhan survei dan ratusan kolom, mencocokkannya satu per satu melelahkan dan rawan salah.")

st.subheader("Coba sendiri mesinnya")
kol1, kol2 = st.columns(2)
t1 = kol1.text_area("Pertanyaan 1", "Seberapa puas Ibu/Bapak dengan biaya angkutan umum?", height=90)
t2 = kol2.text_area("Pertanyaan 2", "Seberapa puas Anda dengan ketepatan waktu transportasi umum?", height=90)
a = ap.aktif()
b1, b2 = cw.bersihkan_label("", t1[:1000]), cw.bersihkan_label("", t2[:1000])
if b1 and b2:
    mentah, akhir = cw.skor_kemiripan(b1, b2), cw.skor_kemiripan_aman_topik(b1, b2)
    m1, m2, m3 = st.columns(3)
    m1.metric("Kemiripan huruf saja", f"{mentah:.2f}")
    m2.metric("Skor akhir", f"{akhir:.2f}", help="Setelah sinonim diseragamkan dan pengaman topik diterapkan.")
    m3.metric("Keputusan", "Cocok" if akhir >= a.ambang_cocok else "Perlu ditinjau" if akhir >= a.ambang_review else "Berbeda")
    alasan = cw.bentrok_topik(cw.deteksi_topik_langsung(b1), cw.deteksi_topik_langsung(b2))
    if alasan:
        st.info(f"Diblokir pengaman topik: pada kelompok **{alasan[0]}**, yang satu membahas {', '.join(sorted(alasan[1]))} "
                f"dan yang lain {', '.join(sorted(alasan[2]))}.", icon=":material/shield:")

st.subheader("Langkah-langkahnya")
st.markdown("""
1. **Kenali jenis kolom.** Data pribadi, bobot, dan catatan teknis dipisahkan dari pertanyaan.
2. **Bersihkan kalimat.** Kode, nama daerah, dan sapaan ("Ibu/Bapak", "Saudara") diseragamkan.
3. **Periksa topik.** Dua kalimat yang menyebut topik bertentangan langsung ditolak, semirip apa pun.
4. **Ukur kemiripan.** Tiap kolom dipasangkan dengan paling banyak satu variabel, mendahulukan skor tertinggi.
5. **Manusia memutuskan.** Yang meragukan masuk antrian dengan lima kandidat teratas, dan semua keputusan bisa dibatalkan.
""")

st.subheader("Seberapa akurat?")
with open(os.path.join(konteks.ROOT, "evaluasi", "hasil.json"), encoding="utf-8") as f:
    hasil = json.load(f)
baris = []
for nama, r in hasil.items():
    for bagian, judul in (("setel", "Penyetelan (A–D)"), ("uji", "Uji (E)")):
        h = r[bagian]
        baris.append({"Varian": nama, "Data": judul, "Presisi": f"{h['presisi']:.0%} ({h['benar']}/{h['otomatis']})",
                      "Cakupan otomatis": f"{h['cakupan']:.0%} ({h['benar']}/{h['seharusnya']})",
                      "Cakupan + review": f"{h['tertolong']:.0%}"})
st.dataframe(pd.DataFrame(baris), hide_index=True, width="stretch")
st.markdown("""
- **Presisi**: dari yang dicocokkan otomatis, berapa yang benar. Ini yang paling penting, karena salah gabung merusak data.
- **Cakupan otomatis**: dari pasangan yang seharusnya ada, berapa yang tertangkap tanpa bantuan manusia.
- **Cakupan + review**: ditambah pasangan benar yang disodorkan ke peninjau.
""")
salah = hasil["Lengkap"]["uji"]["salah"]
if salah:
    st.warning("Yang masih salah pada data uji: " + "; ".join(f"“{x[0]}” dicocokkan ke “{x[1]}”" for x in salah)
               + ". Topik kebersihan tidak ada di kelompok aspek, jadi tidak diblokir.", icon=":material/error:")
st.caption("Datanya fiktif dan kecil (15 pasangan pada data uji), ditulis oleh pembuat aplikasi ini. Anggap sebagai ilustrasi "
           "sumbangan tiap komponen, bukan jaminan akurasi pada survei Anda.")

st.subheader("Bagian yang memakai machine learning")


def _baca(nama):
    with open(os.path.join(konteks.ROOT, "evaluasi", nama), encoding="utf-8") as f:
        return json.load(f)


saran, asisten = _baca("hasil_saran.json"), _baca("hasil_asisten.json")
st.markdown("**Saran tertulis**: mengelompokkan jawaban bebas responden dengan TF-IDF dan regresi logistik.")
st.dataframe(pd.DataFrame([(n, f"{v['silang']:.0%}", f"{v['uji']:.0%}", f"{v['f1_uji']:.2f}") for n, v in sorted(saran["tabel"].items(), key=lambda x: x[1]["uji"])],
                          columns=["Cara", "Validasi silang", "Data uji", "F1 makro (uji)"]), hide_index=True, width="stretch")
st.caption(f"{saran['jumlah_latih']} kalimat latih dan {saran['jumlah_uji']} kalimat uji, semuanya karangan. Pada {saran['uji_yakin']} kalimat uji yang dinilai "
           f"cukup yakin, {saran['uji_yakin_benar']} tepat. Sisanya diserahkan ke peninjau.")
st.markdown("**Asisten bantuan**: mencari subbab panduan yang menjawab pertanyaan sehari-hari.")
st.dataframe(pd.DataFrame([(n, f"{v['uji']['pertama']} dari {v['uji']['jumlah']}", f"{v['uji']['tiga_teratas']} dari {v['uji']['jumlah']}") for n, v in asisten.items()],
                          columns=["Cara", "Benar di urutan pertama", "Benar di tiga teratas"]), hide_index=True, width="stretch")
st.caption("Pertanyaan ujinya ditulis pembuat aplikasi, jadi hasil pada pengguna lain bisa lebih rendah.")
