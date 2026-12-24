import io

import altair as alt
import pandas as pd
import streamlit as st

from inti import db_koneksi_jawaban
from app_lib import klasifikasi_saran as ks
from app_lib.db_helpers import jalankan_query
from app_lib.ui_theme import header_dengan_logo, inject_custom_css, set_notifikasi, tampilkan_notifikasi
from app_lib.wording import baca_lembar

inject_custom_css()
header_dengan_logo("Saran tertulis", "Kelompokkan jawaban terbuka responden ke dalam kategori")

DARI_DATA, DARI_BERKAS = "Data yang sudah ditarik", "Unggah berkas"
BAWAAN, SENDIRI = "Contoh bawaan (layanan kota)", "Contoh saya sendiri"
MAKS_TEKS = 20_000


@st.cache_resource(max_entries=4, show_spinner="Melatih model dari contoh berlabel...")
def _latih(contoh):
    return ks.latih(contoh)


def _pilih_tabel(kunci, label, bantuan):
    """Unggah berkas tabel -> DataFrame berisi teks, atau None."""
    berkas = st.file_uploader(label, type=["xlsx", "csv", "tsv"], key=f"saran_{kunci}", help=bantuan)
    if berkas is None:
        return None
    try:
        lembar = baca_lembar(berkas.name, berkas.getvalue())
    except Exception as e:
        st.error(f"Berkas tidak terbaca: {e}")
        return None
    nama = st.selectbox("Lembar", list(lembar), key=f"saran_lembar_{kunci}") if len(lembar) > 1 else next(iter(lembar))
    judul, *isi = lembar[nama]
    return pd.DataFrame([(b + [""] * len(judul))[:len(judul)] for b in isi], columns=[j or f"Kolom {i + 1}" for i, j in enumerate(judul)])


# ---------------------------------------------------------------- 1. jawaban yang akan dikelompokkan
st.subheader("1. Pilih jawabannya")
sumber = st.radio("Sumber jawaban", [DARI_DATA, DARI_BERKAS], horizontal=True, key="saran_sumber")
data = None
if sumber == DARI_DATA:
    conn = db_koneksi_jawaban.buka_koneksi()
    calon = dict(ks.kolom_jawaban_terbuka(conn))
    if not calon:
        st.info("Belum ada jawaban terbuka yang ditarik. Setujui pertanyaan sarannya di Review Pencocokan, lalu tarik jawabannya di "
                "Decode Data. Atau pilih **Unggah berkas**.")
    else:
        variabel = st.selectbox("Pertanyaan terbuka", list(calon), format_func=lambda v: f"{v} ({calon[v]} jawaban)", key="saran_variabel",
                                help="Hanya variabel yang isinya kalimat yang ditampilkan.")
        nama_survei = dict(jalankan_query("SELECT id_survei, nama_survei FROM sumber_survei"))
        data = pd.DataFrame(conn.execute("SELECT id_survei, nilai_decode FROM jawaban_responden WHERE nama_variabel=?", (variabel,)).fetchall(),
                            columns=["survei", "teks"])
        data["survei"] = data["survei"].map(lambda i: nama_survei.get(i, f"Survei #{i}"))
    conn.close()
else:
    tabel = _pilih_tabel("jawaban", "Berkas jawaban", "Excel atau CSV, satu baris untuk satu jawaban.")
    if tabel is not None:
        data = pd.DataFrame({"survei": "Berkas unggahan", "teks": tabel[st.selectbox("Kolom berisi jawaban", list(tabel), key="saran_kolom_teks")]})

if data is not None:
    data["teks"] = data["teks"].fillna("").astype(str).str.strip()
    data = data[data["teks"] != ""]
    if len(data) > MAKS_TEKS:
        st.warning(f"Hanya {MAKS_TEKS:,} jawaban pertama yang diproses.")
        data = data.head(MAKS_TEKS)
    st.caption(f"{len(data)} jawaban, {data['teks'].nunique()} di antaranya berbeda.")

# ---------------------------------------------------------------- 2. contoh berlabel
st.subheader("2. Pilih kategorinya")
asal = st.radio("Contoh untuk melatih", [BAWAAN, SENDIRI], horizontal=True, key="saran_contoh",
                help="Model belajar dari contoh kalimat yang sudah diberi kategori.")
contoh = None
if asal == BAWAAN:
    contoh = ks.baca_contoh()
else:
    st.caption(f"Siapkan dua kolom: teks dan kategorinya. Minimal {ks.MIN_PER_KATEGORI} contoh per kategori; makin banyak dan beragam, makin tepat.")
    st.download_button("Unduh contoh bawaan sebagai pola", pd.DataFrame(ks.baca_contoh(), columns=["teks", "kategori"]).to_csv(index=False).encode("utf-8-sig"),
                       file_name="contoh_kategori.csv", mime="text/csv", icon=":material/download:")
    tabel = _pilih_tabel("latih", "Berkas contoh berlabel", "Excel atau CSV dengan kolom teks dan kolom kategori.")
    if tabel is not None and len(tabel.columns) >= 2:
        k1, k2 = st.columns(2)
        kt = k1.selectbox("Kolom teks", list(tabel), key="saran_latih_teks")
        kk = k2.selectbox("Kolom kategori", list(tabel), index=1, key="saran_latih_kategori")
        contoh = [(str(t).strip(), str(k).strip()) for t, k in zip(tabel[kt], tabel[kk]) if str(t).strip() and str(k).strip()]

latih = None
if contoh:
    pesan = ks.periksa_contoh(contoh)
    if pesan:
        st.error(pesan)
    else:
        kategori = {k for _, k in contoh}
        koreksi = {t: k for t, k in ks.baca_koreksi() if k in kategori}
        latih = _latih(tuple({**dict(contoh), **koreksi}.items()))
        st.caption(f"{len(kategori)} kategori: {', '.join(sorted(kategori))}.")
        st.caption(f"Dilatih dari {latih['jumlah']} contoh, termasuk {len(koreksi)} koreksi Anda. Saat diuji pada contoh yang disisihkan, "
                   f"tebakannya tepat {latih['ketepatan_silang']:.0%}.")
if latih is None or data is None or data.empty:
    st.stop()

# ---------------------------------------------------------------- 3. hasil
unik = list(dict.fromkeys(data["teks"]))
hasil = pd.DataFrame(ks.tebak(latih, unik), index=unik)
for t in hasil.index.intersection(list(koreksi)):
    hasil.loc[t, ["kategori", "keyakinan", "periksa"]] = [koreksi[t], 1.0, False]
data = data.join(hasil, on="teks")

st.divider()
st.subheader("3. Hasil")
tampilkan_notifikasi("saran_koreksi")
perlu = int(data["periksa"].sum())
m = st.columns(3)
m[0].metric("Jawaban", len(data))
m[1].metric("Cukup yakin", len(data) - perlu)
m[2].metric("Perlu diperiksa", perlu)

jumlah = data["kategori"].value_counts()
df_jumlah = jumlah.rename_axis("kategori").reset_index(name="n")
dasar = alt.Chart(df_jumlah).encode(
    y=alt.Y("kategori:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13, ticks=False, domain=False)),
    x=alt.X("n:Q", title=None, axis=None), tooltip=[alt.Tooltip("kategori", title="Kategori"), alt.Tooltip("n", title="Jawaban")])
grafik = dasar.mark_bar(color="#0E7C86", cornerRadiusEnd=4, height=20) + dasar.mark_text(
    align="left", dx=6, fontSize=13, color="gray").encode(text="n:Q")
st.altair_chart(grafik.properties(height=32 * len(jumlah), background="transparent").configure_view(strokeWidth=0), width="stretch")
if data["survei"].nunique() > 1:
    st.markdown("**Persentase per survei**")
    silang = pd.crosstab(data["kategori"], data["survei"], normalize="columns").mul(100).round(1).loc[jumlah.index]
    st.dataframe(silang, width="stretch", column_config={"kategori": "Kategori"} | {c: st.column_config.NumberColumn(format="%.1f%%") for c in silang})
st.caption("Tiap jawaban masuk ke satu kategori utama, termasuk yang menyinggung dua hal. Persentasenya belum memakai bobot sampel.")

st.markdown("#### Periksa dan perbaiki")
st.write("Yang paling meragukan ada di atas. Ganti kategorinya bila keliru, lalu simpan. Model dilatih ulang dengan koreksi Anda.")
hanya = st.toggle("Tampilkan yang perlu diperiksa saja", value=True, key="saran_hanya_ragu")
lihat = hasil[hasil["periksa"]] if hanya else hasil
lihat = lihat.sort_values("keyakinan").head(300)
if lihat.empty:
    st.success("Tidak ada lagi yang perlu diperiksa.")
else:
    tabel = pd.DataFrame({
        "Jawaban": lihat.index, "Kategori": lihat["kategori"].values, "Keyakinan": (lihat["keyakinan"].values * 100).round(),
        "Kemungkinan lain": lihat["kedua"].values, "Kata penentu": [", ".join(ks.kata_penentu(latih, t, k)) for t, k in zip(lihat.index, lihat["kategori"])],
        "Sudah benar": False})
    if len(lihat) == 300:
        st.caption("Ditampilkan 300 yang paling meragukan.")
    baru = st.data_editor(
        tabel, hide_index=True, width="stretch", disabled=["Jawaban", "Keyakinan", "Kemungkinan lain", "Kata penentu"],
        key=f"saran_editor_{len(koreksi)}_{hanya}",
        column_config={"Jawaban": st.column_config.TextColumn(width="large"), "Kategori": st.column_config.SelectboxColumn(options=latih["kategori"], required=True, width="medium"),
                       "Keyakinan": st.column_config.NumberColumn(format="%d%%"),
                       "Sudah benar": st.column_config.CheckboxColumn(help="Centang bila tebakannya sudah tepat, supaya ikut dipelajari.")})
    dipilih = [(a, b) for a, b, lama, ok in zip(baru["Jawaban"], baru["Kategori"], tabel["Kategori"], baru["Sudah benar"]) if ok or b != lama]
    if st.button(f"Simpan {len(dipilih)} koreksi dan latih ulang", type="primary", disabled=not dipilih, icon=":material/model_training:"):
        ks.simpan_koreksi(dipilih)
        set_notifikasi("saran_koreksi", f"{len(dipilih)} koreksi disimpan dan model sudah dilatih ulang.")
        st.rerun()

unduh = data.rename(columns={"survei": "Survei", "teks": "Jawaban", "kategori": "Kategori", "keyakinan": "Keyakinan", "periksa": "Perlu diperiksa"}).drop(columns="kedua")
buf = io.BytesIO()
unduh.to_excel(buf, index=False)
st.download_button("Unduh hasil (.xlsx)", buf.getvalue(), file_name="saran_terkelompok.xlsx", icon=":material/download:",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
