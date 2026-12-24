import contextvars
import inspect
import threading
import time

import streamlit as st


class DibatalkanJob(Exception):
    pass

WARNA_STATUS = {
    "MATCH_KE_EXISTING": ("#DCEFD4", "#1F4A0A", "#7BB35A"),
    "KANDIDAT_BARU": ("#D6E8FA", "#0C447C", "#5A9BD8"),
    "REVIEW": ("#FBE7C6", "#7A4A08", "#D69A3E"),
    "REVIEW_SET": ("#E3E0FB", "#332B7A", "#8B7FD6"),
    "REVIEW_DUPLIKAT": ("#FBE7C6", "#7A4A08", "#D69A3E"),
    "PII_TERDETEKSI": ("#FAD4D4", "#7A1F1F", "#D67878"),
    "EVALUASI_ENTITAS": ("#E3E0FB", "#332B7A", "#8B7FD6"),
    "SELESAI": ("#DCEFD4", "#1F4A0A", "#7BB35A"),
    "BELUM": ("#E6E4DC", "#4A4944", "#9B9A93"),
    "LEWATI": ("#E6E4DC", "#4A4944", "#9B9A93"),
}


def _ambil_nilai_persisten(kunci, default_awal):
    return st.session_state.get(f"_val_{kunci}", default_awal)


def _simpan_nilai_persisten(kunci, nilai):
    st.session_state[f"_val_{kunci}"] = nilai
    return nilai


def selectbox_persisten(label, opsi_list, kunci, default_awal, kolom=st, **kwargs):
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    if nilai not in opsi_list:
        nilai = default_awal if default_awal in opsi_list else (opsi_list[0] if opsi_list else default_awal)
    hasil = kolom.selectbox(label, opsi_list, index=opsi_list.index(nilai), key=f"_widget_{kunci}", **kwargs)
    return _simpan_nilai_persisten(kunci, hasil)


def segmented_control_persisten(label, opsi_list, kunci, default_awal, kolom=st, **kwargs):
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    if nilai not in opsi_list:
        nilai = default_awal if default_awal in opsi_list else None
    hasil = kolom.segmented_control(label, opsi_list, default=nilai, key=f"_widget_{kunci}", **kwargs)
    return _simpan_nilai_persisten(kunci, hasil)



def text_input_persisten(label, kunci, default_awal="", kolom=st, **kwargs):
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    hasil = kolom.text_input(label, value=nilai, key=f"_widget_{kunci}", **kwargs)
    return _simpan_nilai_persisten(kunci, hasil)


def checkbox_persisten(label, kunci, default_awal=False, kolom=st, **kwargs):
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    hasil = kolom.checkbox(label, value=nilai, key=f"_widget_{kunci}", **kwargs)
    return _simpan_nilai_persisten(kunci, hasil)



def multiselect_persisten(label, opsi_list, kunci, default_awal=None, kolom=st, **kwargs):
    default_awal = default_awal or []
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    nilai = [n for n in nilai if n in opsi_list]
    hasil = kolom.multiselect(label, opsi_list, default=nilai, key=f"_widget_{kunci}", **kwargs)
    return _simpan_nilai_persisten(kunci, hasil)


def tabs_persisten(label_list, kunci, default_awal=None, **kwargs):
    default_awal = default_awal if default_awal in label_list else label_list[0]
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    if nilai not in label_list:
        nilai = default_awal
    hasil = st.tabs(label_list, default=nilai, key=f"_widget_{kunci}", **kwargs)
    _simpan_nilai_persisten(kunci, st.session_state.get(f"_widget_{kunci}", nilai))
    return hasil


def select_slider_persisten(label, opsi_list, kunci, default_awal, kolom=st, **kwargs):
    nilai = _ambil_nilai_persisten(kunci, default_awal)
    if nilai not in opsi_list:
        nilai = default_awal if default_awal in opsi_list else opsi_list[0]
    hasil = kolom.select_slider(label, options=opsi_list, value=nilai, key=f"_widget_{kunci}", **kwargs)
    return _simpan_nilai_persisten(kunci, hasil)


def konfirmasi_ketik_nama(nama_target, kunci, label=None, bantuan=None, kolom=st):
    teks = kolom.text_input(
        label or f"Ketik ulang nama ini untuk konfirmasi: \"{nama_target}\"",
        key=f"_konfirmasi_nama_{kunci}",
        help=bantuan or "Pengaman agar tidak tertekan tidak sengaja, operasi ini bisa nambah/ubah banyak baris sekaligus.",
    )
    cocok = bool(teks) and teks.strip() == nama_target.strip()
    if teks and not cocok:
        kolom.caption(":material/error: Belum cocok persis, cek lagi ejaan/spasinya.")
    return cocok


def set_notifikasi(kunci, pesan, tipe="success", detail=None, icon=None):
    st.session_state[f"_notif_{kunci}"] = {"pesan": pesan, "tipe": tipe, "detail": detail, "icon": icon}


def dismiss_notifikasi(kunci):
    st.session_state.pop(f"_notif_{kunci}", None)


def tampilkan_notifikasi(kunci, kolom=st, label_tombol_hapus="Hapus keterangan ini"):
    data = st.session_state.get(f"_notif_{kunci}")
    if not data:
        return False
    fungsi_tampil = getattr(kolom, data.get("tipe") or "success")
    if data.get("icon"):
        fungsi_tampil(data["pesan"], icon=data["icon"])
    else:
        fungsi_tampil(data["pesan"])
    if data.get("detail"):
        with kolom.expander("Rincian", expanded=True):
            for d in data["detail"]:
                kolom.markdown("- " + d)
    if kolom.button(label_tombol_hapus, key=f"_tombol_hapus_notif_{kunci}", icon=":material/close:"):
        dismiss_notifikasi(kunci)
        st.rerun()
    return True


def _slot_tombol_lompat(kunci):
    peta = st.session_state.setdefault("_peta_slot_tombol_lompat", {})
    if kunci not in peta:
        peta[kunci] = len(peta)
    return peta[kunci]


def jump_ke_atas_bawah(kunci):
    urutan = _slot_tombol_lompat(kunci)
    bawah_px = 20 + urutan * 54
    st.markdown(f'<div id="atas_{kunci}"></div>', unsafe_allow_html=True)
    st.markdown(
        f'<a href="#bawah_{kunci}" class="tombol-lompat-apung" '
        f'style="bottom:{bawah_px}px; right:20px;" '
        f'title="Ke bawah">↓</a>',
        unsafe_allow_html=True,
    )


def jump_ke_atas_bawah_penutup(kunci):
    urutan = _slot_tombol_lompat(kunci)
    bawah_px = 20 + urutan * 54
    st.markdown(f'<div id="bawah_{kunci}"></div>', unsafe_allow_html=True)
    st.markdown(
        f'<a href="#atas_{kunci}" class="tombol-lompat-apung" '
        f'style="bottom:{bawah_px}px; right:70px;" '
        f'title="Ke atas">↑</a>',
        unsafe_allow_html=True,
    )


def kpi_chip(teks):
    return (
        f'<span style="background:var(--app-accent-gradient); color:#2B1706; '
        f'padding:3px 10px; border-radius:6px; font-size:12px; font-weight:700; '
        f'white-space:nowrap; margin-left:6px; display:inline-block;">{teks}</span>'
    )


def badge_status(status):
    bg, fg, batas = WARNA_STATUS.get(status, ("#E6E4DC", "#4A4944", "#9B9A93"))
    return (
        f'<span style="background:{bg}; color:{fg}; padding:3px 10px; '
        f'border-radius:6px; font-size:12.5px; font-weight:600; '
        f'letter-spacing:0.2px; white-space:nowrap; '
        f'border:1px solid {batas};">{status}</span>'
    )


_TOKEN_TERANG = """
    --app-bg: #F6F4EF;
    --app-bg-gradient: linear-gradient(180deg, #F6F4EF 0%, #EEEAE0 100%);
    --app-card-bg: #FFFFFF;
    --app-text: #1D2126;
    --app-text-muted: #666B72;
    --app-border: #CFC6AC;
    --app-card-shadow: 0 1px 3px rgba(80, 70, 40, 0.12), 0 1px 2px rgba(80, 70, 40, 0.07);
    --app-primary: #0E7C86;
    --app-primary-dark: #0A5E66;
    --app-primary-text: #FFFFFF;
    --app-primary-gradient: linear-gradient(135deg, #0E7C86 0%, #1C9E8F 55%, #35B88A 100%);
    --app-accent: #E0901E;
    --app-accent-light: #FBEAD0;
    --app-accent-gradient: linear-gradient(135deg, #E0901E 0%, #F0AC3E 100%);
    --app-secondary: #7B5FD9;
    --app-secondary-light: #EBE5FB;
    --app-hero-gradient: linear-gradient(135deg, #0E7C86 0%, #3D8FA8 45%, #7B5FD9 100%);
    --app-box-gradient: linear-gradient(145deg, #FFFFFF 0%, #F6F1E4 100%);
    --app-shadow-btn: 0 4px 14px rgba(14, 124, 134, 0.28);
    --sidebar-bg: linear-gradient(165deg, #123B44 0%, #16304A 55%, #0B2034 100%);
    --sidebar-text: #E8E4D8;
    --sidebar-text-muted: #9FC2C2;
    --sidebar-active-bg: linear-gradient(135deg, rgba(224, 144, 30, 0.32), rgba(123, 95, 217, 0.28));
"""

_TOKEN_GELAP = """
    --app-bg: #14181A;
    --app-bg-gradient: linear-gradient(180deg, #14181A 0%, #0F1315 100%);
    --app-card-bg: #1E2528;
    --app-text: #E8E6E0;
    --app-text-muted: #A3A19A;
    --app-border: #333B3E;
    --app-card-shadow: 0 1px 4px rgba(0, 0, 0, 0.45), 0 1px 2px rgba(0, 0, 0, 0.3);
    --app-primary: #4FC3CE;
    --app-primary-dark: #2FA3AE;
    --app-primary-text: #06181A;
    --app-primary-gradient: linear-gradient(135deg, #3FB8C9 0%, #4FCBAE 55%, #74D98C 100%);
    --app-accent: #F2B255;
    --app-accent-light: #3D2E15;
    --app-accent-gradient: linear-gradient(135deg, #F2B255 0%, #F6C978 100%);
    --app-secondary: #A896F0;
    --app-secondary-light: #2A2440;
    --app-hero-gradient: linear-gradient(135deg, #4FC3CE 0%, #7FA8E0 45%, #A896F0 100%);
    --app-box-gradient: linear-gradient(145deg, #222A2D 0%, #171D1F 100%);
    --app-shadow-btn: 0 4px 16px rgba(0, 0, 0, 0.55);
    --sidebar-bg: linear-gradient(165deg, #0B1E22 0%, #11202F 55%, #07141C 100%);
    --sidebar-text: #DDE3E2;
    --sidebar-text-muted: #7FA3A3;
    --sidebar-active-bg: linear-gradient(135deg, rgba(242, 178, 85, 0.25), rgba(168, 150, 240, 0.22));
"""


def inject_custom_css():
    st.session_state["_peta_slot_tombol_lompat"] = {}
    # Mengikuti tema Streamlit (menu titik tiga > Settings), yang bawaannya mengikuti browser.
    gelap = st.context.theme.type == "dark"
    blok_warna = f":root {{ {_TOKEN_GELAP if gelap else _TOKEN_TERANG} }}"

    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500..700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    :root {{
        --font-display: 'Fraunces', Georgia, serif;
        --font-body: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    {blok_warna}

    .stApp {{
        background: var(--app-bg-gradient) !important;
        font-family: var(--font-body);
    }}
    /* PENTING: warna boleh disapu rata ke semua elemen, tapi font-family TIDAK --
       ikon Material (home, upload_file, dll) adalah glyph dari font ikon sendiri,
       bila font-family-nya ikut ditimpa di sini, ikon berubah jadi teks literal
       ("home") yang numpuk sama label di sebelahnya. Font kustom hanya dipasang di
       elemen teks yang aman (p/label/input/textarea/button), bukan span/div. */
    .stApp, .stApp p, .stApp span, .stApp label, .stApp div {{
        color: var(--app-text);
    }}
    .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button {{
        font-family: var(--font-body);
    }}
    [data-testid="stIconMaterial"] {{
        font-family: 'Material Symbols Rounded' !important;
    }}

    /* ===== Sidebar ===== */
    section[data-testid="stSidebar"] {{
        background: var(--sidebar-bg) !important;
        border-right: none;
    }}
    section[data-testid="stSidebar"] * {{
        color: var(--sidebar-text) !important;
    }}
    section[data-testid="stSidebar"] .stCaption,
    section[data-testid="stSidebar"] small {{
        color: var(--sidebar-text-muted) !important;
    }}
    section[data-testid="stSidebar"] input {{
        color: #1A1A1A !important;
        background-color: #FFFFFF !important;
    }}
    /* Kotak pilihan (selectbox) di sidebar, dipaksa latar putih + teks gelap,
       karena latar sidebar sendiri gelap, dropdown bawaan bisa kebaca tipis */
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
        background-color: #FFFFFF !important;
        color: #1A1A1A !important;
    }}
    /* Item navigasi, highlight gradasi halus saat aktif/hover */
    section[data-testid="stSidebar"] li[data-testid="stSidebarNavItems"] a,
    section[data-testid="stSidebar"] div[data-testid="stSidebarNav"] a {{
        border-radius: 8px;
        margin: 2px 8px;
        transition: background 0.15s ease;
    }}
    section[data-testid="stSidebar"] div[data-testid="stSidebarNav"] a:hover {{
        background: var(--sidebar-active-bg) !important;
    }}

    /* ===== Judul & heading: serif untuk identitas, beda dari teks biasa.
       h1 pakai gradasi (warna teks dari sapuan gradien) agar lebih hidup --
       ada fallback warna solid untuk browser yang tidak dukung background-clip:text ===== */
    h1 {{
        font-family: var(--font-display) !important;
        color: var(--app-primary) !important;
        background: var(--app-hero-gradient);
        background-clip: text;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 600 !important;
        font-size: 2.1rem !important;
        border-bottom: 3px solid transparent;
        border-image: var(--app-hero-gradient);
        border-image-slice: 1;
        padding-bottom: 10px;
        margin-bottom: 4px !important;
        width: fit-content;
    }}
    h2, h3 {{
        font-family: var(--font-display) !important;
        color: var(--app-primary) !important;
        font-weight: 600 !important;
    }}
    .stApp [data-testid="stCaptionContainer"] {{
        color: var(--app-text-muted) !important;
    }}

    /* ===== Tombol, aksen gradasi di tombol utama, yang lain tenang ===== */
    .stButton > button[kind="primary"] {{
        background: var(--app-primary-gradient);
        color: var(--app-primary-text) !important;
        border: none;
        font-weight: 600;
        transition: filter 0.15s ease, box-shadow 0.15s ease;
    }}
    .stButton > button[kind="primary"]:hover {{
        filter: brightness(1.08);
        box-shadow: var(--app-shadow-btn);
    }}
    .stButton > button[kind="secondary"] {{
        border: 1.5px solid var(--app-border);
        font-weight: 500;
        background-color: var(--app-card-bg);
        color: var(--app-text) !important;
    }}
    .stButton > button[kind="secondary"]:hover {{
        border-color: var(--app-primary);
    }}

    /* ===== Kartu/container, latar gradasi lembut + garis tepi kiri
       bergradasi, agar kotaknya tidak rata warna tapi tetap tenang.
       Dikasih box-shadow juga (bukan hanya andelin beda warna latar),
       karena di mode terang warna kotak (putih/krem) sama warna latar
       halaman (krem) itu mepet banget, bila hanya andelin border/warna
       latar polos kotaknya jadi seperti "tidak terlihat" ===== */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        border-radius: 10px !important;
        border-color: var(--app-border) !important;
        border-left: 3px solid transparent !important;
        border-image: var(--app-hero-gradient) !important;
        border-image-slice: 1 !important;
        background: var(--app-box-gradient) !important;
        box-shadow: var(--app-card-shadow) !important;
    }}

    /* ===== Metric, aksen gradasi di sisi kiri + nilai pakai warna aksen ===== */
    div[data-testid="stMetric"] {{
        background: var(--app-box-gradient);
        border: 1px solid var(--app-border);
        border-left: 4px solid transparent;
        border-image: var(--app-accent-gradient);
        border-image-slice: 1;
        border-radius: 10px;
        padding: 14px 16px;
        box-shadow: var(--app-card-shadow);
    }}
    div[data-testid="stMetricLabel"] {{ color: var(--app-text-muted) !important; }}
    div[data-testid="stMetricValue"] {{
        color: var(--app-primary) !important;
        font-family: var(--font-display) !important;
        font-variant-numeric: tabular-nums;
    }}

    /* ===== Input & select, kotaknya pakai latar gradasi lembut juga.
       PENTING: kotak yang KELIHATAN itu "stTextInputRootElement" (wrapper
       di luar, yang juga nampung ikon bila ada icon=...), BUKAN elemen
       <input> itu sendiri. Sebelumnya hanya <input>-nya yang dikasih
       warna, wrapper-nya kebawa warna gelap bawaan Streamlit (yang
       ngikutin dark-mode sistem/OS, independen dari saklar terang/gelap
       aplikasi ini), makanya kotak search bar terlihat "nyandwich"
       (bingkai gelap, isi terang). Sekarang wrapper-nya yang dikasih
       warna, <input>-nya dibikin transparan agar tidak ganda ===== */
    div[data-testid="stTextInputRootElement"] {{
        border-radius: 8px !important;
        background: var(--app-box-gradient) !important;
        border-color: var(--app-border) !important;
    }}
    .stTextInput input, .stTextArea textarea {{
        border-radius: 8px !important;
        background: transparent !important;
    }}
    .stSelectbox div[data-baseweb="select"] > div, .stMultiSelect div[data-baseweb="select"] > div {{
        border-radius: 8px !important;
        background: var(--app-box-gradient) !important;
    }}
    div[data-baseweb="popover"] ul[role="listbox"] {{
        background: var(--app-box-gradient) !important;
    }}

    /* ===== Divider ===== */
    hr {{ border-color: var(--app-border) !important; }}

    /* ===== Alert boxes tetap pakai warna semantik bawaan Streamlit --
       hanya dirapikan radiusnya ===== */
    div[data-testid="stAlertContainer"] {{
        border-radius: 10px !important;
    }}

    /* ===== Progress bar ===== */
    div[data-testid="stProgress"] div[role="progressbar"] > div {{
        background: var(--app-accent-gradient) !important;
    }}

    /* ===== Label angka boleh dua baris, supaya tidak terpotong di layar sedang ===== */
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {{
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        line-height: 1.3 !important;
    }}

    /* ===== Tab aktif, dikasih pil bergradasi (sama seperti segmented
       control), bukan hanya garis bawah polos. Selector dicocokkan ke
       markup asli Streamlit (data-testid="stTab", role="tablist"),
       bukan "data-baseweb" (versi ini tidak pakai itu lagi) ===== */
    .stTabs [role="tablist"] {{
        gap: 4px !important;
    }}
    .stTabs [data-testid="stTab"] {{
        border-radius: 8px 8px 0 0 !important;
        padding: 0 14px !important;
        transition: background 0.15s ease !important;
    }}
    .stTabs [data-testid="stTab"][aria-selected="true"] {{
        background: var(--app-hero-gradient) !important;
        color: #FFFFFF !important;
    }}
    .stTabs [data-testid="stTab"][aria-selected="true"] p {{
        color: #FFFFFF !important;
    }}

    /* ===== Expander ===== */
    div[data-testid="stExpander"] {{
        border-radius: 10px !important;
        border-color: var(--app-border) !important;
        background: var(--app-box-gradient) !important;
        box-shadow: var(--app-card-shadow) !important;
    }}

    /* ===== Segmented control (pengganti radio bulet), opsi yang
       terpilih dikasih gradasi, bukan warna polos. Selector diambil dari
       markup aslinya: tiap opsi dirender pakai data-testid
       "stBaseButton-segmented_control" (biasa) atau
       "stBaseButton-segmented_controlActive" (lagi kepilih/dipencet),
       bukan "stSegmentedControl"/"aria-checked" (itu tebakan yang salah
       di percobaan sebelumnya) ===== */
    div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_controlActive"] {{
        background: var(--app-hero-gradient) !important;
        border-color: transparent !important;
        color: #FFFFFF !important;
    }}
    div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_controlActive"] p {{
        color: #FFFFFF !important;
    }}
    /* Opsi yang BELUM terpilih, sebelumnya dibiarin pakai warna bawaan
       Streamlit, yang ternyata ngikutin preferensi gelap/terang SISTEM
       (OS/browser) sendiri, BUKAN saklar terang/gelap aplikasi ini --
       makanya bila sistemnya gelap, opsi yang belum dipilih tetap
       terlihat gelap walau aplikasi disetel ke mode terang. Disamain
       ke token aplikasi di sini. */
    div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_control"] {{
        background: var(--app-card-bg) !important;
        color: var(--app-text) !important;
        border-color: var(--app-border) !important;
    }}
    div[data-testid="stButtonGroup"] [data-testid="stBaseButton-segmented_control"] p {{
        color: var(--app-text) !important;
    }}

    /* ===== Tombol pintas "Ke atas"/"Ke bawah" (jump_ke_atas_bawah) --
       MENGAMBANG (position: fixed) di pojok kanan-bawah layar, jadi
       SELALU terlihat & bisa dipencet dari posisi scroll manapun
       (termasuk saat lagi di tengah daftar), bukan hanya saat sudah balik
       ke ujung atas/bawah bagiannya. Bentuk bulat kecil agar tidak
       menutupi konten, dikasih bayangan agar tetap kebaca ngambang di
       atas konten apapun di belakangnya. ===== */
    a.tombol-lompat-apung {{
        position: fixed;
        z-index: 9999;
        width: 42px;
        height: 42px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        background: var(--app-primary-gradient);
        color: var(--app-primary-text) !important;
        font-size: 18px;
        font-weight: 700;
        line-height: 1;
        text-decoration: none !important;
        box-shadow: var(--app-shadow-btn);
        transition: filter 0.15s ease, transform 0.15s ease;
    }}
    [data-testid="stHeader"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {{ background: var(--app-bg) !important; }}
    [data-testid="stSidebar"] [data-testid="stAlert"] * {{ color: var(--app-text) !important; }}
    [data-testid="stSidebar"] [data-testid="stAlert"] {{ background: var(--app-card-bg); border-radius: 8px; }}
    [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"] *,
    [data-testid="stBaseButton-primaryFormSubmit"], [data-testid="stBaseButton-primaryFormSubmit"] * {{ color: var(--app-primary-text) !important; }}
    a.tombol-lompat-apung:hover {{
        filter: brightness(1.08);
        transform: scale(1.07);
    }}
    </style>
    """, unsafe_allow_html=True)


KEGUNAAN_HALAMAN = {
    "Upload & proses": "Tempat memasukkan survei baru. Sistem membaca kolomnya, membandingkannya dengan variabel yang sudah dikenal, "
                       "lalu menaruh tebakannya di antrian. Belum ada yang tersimpan permanen sampai Anda menyetujuinya.",
    "Review Pencocokan": "Tempat memutuskan tebakan sistem: apakah kolom ini sama dengan variabel yang sudah ada, atau pertanyaan baru.",
    "Evaluasi Entitas": "Untuk pertanyaan yang sama yang ditanyakan tentang banyak nama, misalnya kepuasan terhadap Klinik Sehati, "
                        "Aplikasi SiapWarga, dan seterusnya. Kalimatnya hampir kembar, jadi yang dicocokkan adalah namanya. "
                        "Bisa dipakai untuk layanan, merek, produk, atau instansi.",
    "Decode Data": "Mengubah kode angka jawaban responden menjadi teks, lalu menyatukannya lintas survei berdasarkan variabel yang sudah disepakati.",
    "Kelola variabel": "Melihat variabel mana ada di survei mana, dan merapikannya: ganti nama, gabungkan, atau pisahkan.",
    "Kelola Survei": "Mengubah keterangan survei, melengkapi teks pertanyaan yang terpotong, atau menghapus survei.",
    "Saran tertulis": "Mengelompokkan jawaban bebas responden, misalnya \"antrenya lama sekali\" ke Waktu dan antrean, dengan model yang belajar dari contoh dan koreksi Anda.",
    "Pemeriksaan data": "Mencari hal janggal di database, misalnya satu variabel yang diisi dua kolom dari survei yang sama.",
}


def header_dengan_logo(judul, subjudul=None):
    st.title(judul)
    if subjudul:
        st.caption(subjudul)
    if judul in KEGUNAAN_HALAMAN and st.session_state.get("pref_tampilkan_info", True):
        st.info(KEGUNAAN_HALAMAN[judul], icon=":material/lightbulb:")


def mulai_job_latar(kunci, label, fungsi, *args, halaman=None, konteks_halaman=None, estimasi_detik=8, **kwargs):
    kunci_state = f"_job_{kunci}"
    job_skrg = st.session_state.get(kunci_state)
    if job_skrg and job_skrg["thread"].is_alive():
        return

    hasil_box = {}
    progress_box = {"saat_ini": 0, "total": None, "tahap": None}
    event_batal = threading.Event()

    def _callback_progress(saat_ini, total, tahap=None):
        progress_box["saat_ini"] = saat_ini
        progress_box["total"] = total
        if tahap:
            progress_box["tahap"] = tahap

    try:
        parameter_fungsi = set(inspect.signature(fungsi).parameters)
    except (TypeError, ValueError):
        parameter_fungsi = set()
    kwargs_tambahan = {}
    if "callback_progress" in parameter_fungsi:
        kwargs_tambahan["callback_progress"] = _callback_progress
    if "event_batal" in parameter_fungsi:
        kwargs_tambahan["event_batal"] = event_batal

    def _target():
        try:
            hasil_box["nilai"] = fungsi(*args, **kwargs, **kwargs_tambahan)
        except DibatalkanJob:
            hasil_box["dibatalkan"] = True
        except Exception as e:
            hasil_box["error"] = e

    # Salin konteks agar thread memakai folder data dan aturan milik pengguna yang memulainya.
    thread = threading.Thread(target=contextvars.copy_context().run, args=(_target,), daemon=True)
    thread.start()
    st.session_state[kunci_state] = {
        "thread": thread, "hasil_box": hasil_box, "label": label,
        "mulai": time.time(), "estimasi": estimasi_detik,
        "progress_box": progress_box, "event_batal": event_batal,
        "halaman": halaman, "konteks_halaman": konteks_halaman or {},
    }



def ambil_hasil_job(kunci):
    kunci_state = f"_job_{kunci}"
    job = st.session_state.get(kunci_state)
    if not job:
        return None
    if job["thread"].is_alive():
        return {"masih_jalan": True}
    hasil_box = job["hasil_box"]
    del st.session_state[kunci_state]
    if hasil_box.get("dibatalkan"):
        return {"selesai": True, "dibatalkan": True}
    if "error" in hasil_box:
        return {"selesai": True, "error": hasil_box["error"]}
    return {"selesai": True, "nilai": hasil_box.get("nilai")}


@st.fragment(run_every="1.5s")
def status_job_global():
    job_items = [
        (k, v) for k, v in st.session_state.items()
        if k.startswith("_job_") and isinstance(v, dict) and "thread" in v
    ]
    if not job_items:
        return
    for kunci, job in job_items:
        halaman_job = job.get("halaman")
        konteks_job = job.get("konteks_halaman") or {}

        def _lompat_ke_halaman_job(halaman_tujuan=halaman_job, konteks_tujuan=konteks_job):
            for k_konteks, v_konteks in konteks_tujuan.items():
                st.session_state[k_konteks] = v_konteks
            st.switch_page(halaman_tujuan)

        if job["thread"].is_alive():
            elapsed = time.time() - job["mulai"]
            pb = job.get("progress_box") or {}
            saat_ini, total, tahap = pb.get("saat_ini", 0), pb.get("total"), pb.get("tahap")

            if halaman_job:
                kol_progress, kol_lompat, kol_batal = st.columns([5, 1.4, 1])
            else:
                kol_progress, kol_batal = st.columns([6, 1])
            with kol_progress:
                if total:
                    proporsi = min(saat_ini / total, 1.0)
                    teks = f"{job['label']}, {saat_ini}/{total} diproses"
                    if tahap:
                        teks += f" (lagi: {tahap})"
                    teks += f", sudah {elapsed:.0f} dtk. Aman pindah halaman."
                else:
                    teks = f"{job['label']}, sudah berjalan {elapsed:.0f} dtk"
                    if tahap:
                        teks += f" (tahap: {tahap})"
                    teks += ". Aman pindah halaman."
                    proporsi = 0.0
                st.progress(proporsi, text=teks)
            if halaman_job:
                with kol_lompat:


                    if st.button(
                        "Lihat", key=f"lompat_job_{kunci}", width="stretch",
                        icon=":material/open_in_new:", help="Lompat ke halaman tempat proses ini jalan",
                    ):
                        _lompat_ke_halaman_job()
            with kol_batal:
                if st.button("Batalkan", key=f"batal_job_{kunci}", help="Hentikan proses ini sebelum menulis ke database"):
                    job["event_batal"].set()
                    st.toast(f"Permintaan batal untuk '{job['label']}' dikirim, menunggu titik aman untuk berhenti...", icon=":material/cancel:")
        else:
            if not job.get("sudah_disegarkan"):
                job["sudah_disegarkan"] = True
                st.rerun()  # halaman yang sedang terbuka langsung menampilkan hasilnya
            if job["hasil_box"].get("dibatalkan"):
                teks_status, fungsi_tampil = f"{job['label']}, dibatalkan.", st.warning
            elif "error" in job["hasil_box"]:


                teks_status, fungsi_tampil = f"{job['label']}, GAGAL.", st.error
            else:
                teks_status, fungsi_tampil = f"{job['label']}, selesai.", st.success

            if halaman_job:
                kol_status, kol_lompat_selesai = st.columns([6, 1.6])
                with kol_status:
                    fungsi_tampil(f"{teks_status} Klik di sebelah untuk lihat hasilnya.")
                with kol_lompat_selesai:
                    if st.button(
                        "Buka halaman", key=f"lompat_job_selesai_{kunci}", width="stretch",
                        icon=":material/arrow_forward:", type="primary",
                    ):
                        _lompat_ke_halaman_job()
            else:
                fungsi_tampil(f"{teks_status} Balik ke halamannya untuk lihat hasilnya.")
