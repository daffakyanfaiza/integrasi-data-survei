"""Asisten bantuan: mencari jawaban di panduan, dan bila diinginkan merangkumnya dengan model bahasa.

Tiga cara kerja, dipilih pengguna:

* **Tanpa AI** (bawaan): menampilkan bagian panduan yang paling cocok.
* **Server model**: server apa pun yang mengikuti format chat OpenAI (Ollama, LM Studio, llama.cpp, vLLM, dll.).
* **Berkas GGUF**: model milik pengguna, dijalankan di proses ini lewat llama-cpp-python.

Modul ini tidak mengimpor modul database, jadi model hanya pernah menerima kutipan panduan dan
pertanyaan pengguna, tidak pernah data survei.
"""
import functools
import ipaddress
import json
import math
import os
import re
import socket
import urllib.error
import threading
import urllib.parse
import urllib.request
from collections import Counter

import pypdfium2 as pdfium
from PIL import Image, ImageChops
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_PANDUAN = os.path.join(ROOT, "panduan", "Panduan.pdf")
FILE_CONTOH = os.path.join(ROOT, "panduan", "contoh_tanya.txt")
SKOR_MINIMUM = 2.0      # BM25
PELUANG_MINIMUM = 0.2  # model

_STOP = set("""yang dan di ke dari untuk pada dengan atau ini itu adalah akan dapat bisa saya kita apa bagaimana gimana cara
jika kalau apabila sudah belum saat lalu maka sebuah oleh dalam sebagai juga lebih agar supaya karena para tersebut yaitu
yakni mau dong sih deh ya nih aja saja kok dulu terus sama anda aplikasi the of to a in is for on and or""".split())
_AWALAN = ("meng", "meny", "mem", "men", "peng", "peny", "pem", "pen", "ber", "ter", "per", "me", "di", "ke", "se", "pe")
_AKHIRAN = ("nya", "kan", "lah", "kah", "an", "i")
_PADANAN = {
    "upload": "unggah", "error": "gagal", "eror": "gagal", "rename": "ganti nama", "undo": "batalkan riwayat", "salah": "batalkan",
    "delete": "hapus", "merge": "gabung", "gabungin": "gabung", "satukan": "gabung", "split": "pisah", "pisahin": "pisah",
    "acc": "setujui", "approve": "setujui", "decode": "tarik jawaban", "export": "ekspor", "download": "unduh",
    "merek": "entitas", "brand": "entitas", "instansi": "entitas", "produk": "entitas", "terpotong": "wording", "kepotong": "wording",
    "pribadi": "pii", "privasi": "pii", "rule": "aturan", "topik": "aturan", "ambang": "skor", "threshold": "skor",
    "backup": "cadangkan", "password": "sandi", "enkripsi": "sandi mengunci", "refresh": "muat ulang", "rescan": "scan", "stop": "batalkan",
    "akurat": "akurasi ketepatan", "instal": "pasang menjalankan", "install": "pasang menjalankan", "cancel": "batalkan", "restore": "pulihkan",
    "kuesioner": "survei", "kuisioner": "survei", "llm": "model", "ollama": "model", "gguf": "model",
}


def akar_kata(w):
    if len(w) <= 4 or w.isdigit() or "_" in w:
        return w
    for s in _AKHIRAN:
        if w.endswith(s) and len(w) - len(s) >= 4:
            w = w[:-len(s)]
            break
    for p in _AWALAN:
        if w.startswith(p) and len(w) - len(p) >= 4:
            return w[len(p):]
    return w


def tokenisasi(teks):
    return [akar_kata(t) for t in re.findall(r"[a-z0-9_]+", (teks or "").lower()) if t not in _STOP and len(t) > 1]


def perluas_kueri(teks):
    return f"{teks} " + " ".join(_PADANAN.get(k, "") for k in re.findall(r"[a-z0-9_]+", (teks or "").lower()))


TEPI = 52  # poin; kepala dan nomor halaman di luar batas ini diabaikan
_KUNCI_PDF = threading.Lock()  # pdfium tidak aman dipakai beberapa thread sekaligus


def muat_panduan(path=FILE_PANDUAN):
    """Baca PDF panduan per subbab, mengikuti penanda (bookmark) di dalamnya.

    -> [{'halaman': judul bab, 'bagian': judul subbab, 'teks', 'hal': nomor halaman, 'potongan': [(halaman, bawah, atas)]}]
    """
    with _KUNCI_PDF:
        pdf = pdfium.PdfDocument(path)
        try:
            titik = []
            for p in pdf.get_toc():
                dest = p.get_dest()
                if dest is None or dest.get_index() is None:
                    continue
                posisi = dest.get_view()[1]
                atas = posisi[1] if len(posisi) > 1 and posisi[1] else pdf[dest.get_index()].get_height() - TEPI
                titik.append((p.level, p.get_title().strip(), dest.get_index(), atas))
            bagian, bab = [], ""
            for i, (tingkat, judul, hal, atas) in enumerate(titik):
                if tingkat == 0:
                    bab = judul
                akhir_hal, akhir_y = (titik[i + 1][2], titik[i + 1][3]) if i + 1 < len(titik) else (len(pdf) - 1, TEPI)
                potongan, teks = [], []
                for n in range(hal, akhir_hal + 1):
                    y1 = atas if n == hal else pdf[n].get_height() - TEPI
                    y0 = akhir_y if n == akhir_hal else TEPI
                    if y1 - y0 < 12:
                        continue
                    isi = pdf[n].get_textpage().get_text_bounded(0, y0, pdf[n].get_width(), y1).strip()
                    if isi:
                        potongan.append((n, y0, y1))
                        teks.append(isi)
                teks = "\n".join(teks).replace("\r", "")
                if teks[:len(judul) + 5].replace("\n", " ").startswith(judul):
                    teks = teks[len(judul):].strip()
                if teks:
                    bagian.append({"halaman": bab, "bagian": judul, "teks": teks, "hal": hal + 1, "potongan": potongan})
            return bagian
        finally:
            pdf.close()


@functools.lru_cache(maxsize=64)
def gambar_potongan(potongan, path=FILE_PANDUAN, skala=2):
    """Gambar bagian halaman PDF, supaya pembaca melihat sumber aslinya lengkap dengan gambarnya."""
    hal, bawah, atas = potongan
    with _KUNCI_PDF:
        pdf = pdfium.PdfDocument(path)
        try:
            h = pdf[hal]
            gbr = h.render(scale=skala, crop=(45, max(bawah, 0), 45, max(h.get_height() - atas, 0))).to_pil().convert("RGB")
        finally:
            pdf.close()
    kotak = ImageChops.difference(gbr, Image.new("RGB", gbr.size, "white")).getbbox()
    return gbr.crop((0, 0, gbr.width, min(kotak[3] + 16, gbr.height))) if kotak else gbr


def judul_polos(bagian):
    """Judul subbab tanpa nomornya: '3.4 Arti skor' -> 'Arti skor'."""
    return re.sub(r"^\d+\.\d+\s+", "", bagian)


def muat_contoh_tanya(path=FILE_CONTOH):
    """{judul subbab: [contoh pertanyaan, ...]}"""
    with open(path, encoding="utf-8") as f:
        baris = [b.strip().split(" | ", 1) for b in f if " | " in b]
    return {judul.strip(): [t.strip() for t in tanya.split(";") if t.strip()] for judul, tanya in baris}


class Pencari:
    """Cari subbab yang menjawab pertanyaan, dari gabungan dua cara:

    * BM25: kecocokan kata dengan isi subbab. Judul diberi bobot tiga kali.
    * Regresi logistik yang belajar dari contoh pertanyaan sehari-hari tiap subbab, sehingga "kolom saya hilang" sampai ke
      subbab yang benar walaupun kata-katanya berbeda.
    """

    def __init__(self, bagian, contoh=None, k1=1.5, b=0.75):
        self.bagian, self.k1, self.b = bagian, k1, b
        self.tf = [Counter(tokenisasi(f"{(judul_polos(p['bagian']) + ' ') * 3} {p['halaman']} {p['teks']}")) for p in bagian]
        self.panjang = [sum(c.values()) for c in self.tf]
        self.rata = sum(self.panjang) / max(1, len(self.tf))
        df = Counter(t for c in self.tf for t in c)
        self.idf = {t: math.log(1 + (len(self.tf) - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        self.model = self._latih(contoh) if contoh else None

    def _latih(self, contoh):
        x, y = [], []
        for i, p in enumerate(self.bagian):
            judul = judul_polos(p["bagian"])
            for t in [judul, *contoh.get(judul, [])]:
                x.append(perluas_kueri(t))
                y.append(i)
        ubah = TfidfVectorizer(preprocessor=_token_teks, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
        return make_pipeline(ubah, LogisticRegression(C=30, max_iter=3000)).fit(x, y)

    def _bm25(self, pertanyaan):
        kueri = set(tokenisasi(perluas_kueri(pertanyaan)))
        skor = []
        for c, panjang in zip(self.tf, self.panjang):
            norm = self.k1 * (1 - self.b + self.b * panjang / self.rata)
            skor.append(sum(self.idf[t] * c[t] * (self.k1 + 1) / (c[t] + norm) for t in kueri if t in c))
        return skor

    def cari(self, pertanyaan, k=3):
        kata = self._bm25(pertanyaan)
        belajar = self.model.predict_proba([perluas_kueri(pertanyaan)])[0] if self.model else [0.0] * len(kata)
        if max(kata) < SKOR_MINIMUM and max(belajar) < PELUANG_MINIMUM:
            return []
        a, b = max(kata) or 1, max(belajar) or 1
        gabung = [x / a + (y / b if self.model else 0) for x, y in zip(kata, belajar)]
        urut = sorted(range(len(gabung)), key=lambda i: -gabung[i])[:k]
        return [self.bagian[i] for i in urut if gabung[i] >= 0.4 * gabung[urut[0]]]


def _token_teks(teks):
    return " ".join(tokenisasi(teks))


def buat_pencari():
    return Pencari(muat_panduan(), muat_contoh_tanya())


def susun_pesan(pertanyaan, hasil):
    kutipan = "\n\n".join(f"[{h['bagian']}, halaman {h['hal']}]\n{h['teks']}" for h in hasil)
    return [
        {"role": "system", "content": (
            "Kamu membantu orang memakai aplikasi integrasi data survei. Jawab dalam bahasa Indonesia, ringkas, dan HANYA "
            "berdasarkan kutipan panduan. Sebutkan nomor halamannya. Bila jawabannya tidak ada di kutipan, katakan panduan tidak membahasnya.")},
        {"role": "user", "content": f"KUTIPAN PANDUAN:\n{kutipan}\n\nPERTANYAAN: {pertanyaan}"},
    ]


# ---------------------------------------------------------------- server model

class _TanpaPengalihan(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def periksa_alamat(alamat, publik):
    """Rapikan alamat server. Pada demo publik, tolak alamat yang mengarah ke jaringan dalam server."""
    u = urllib.parse.urlparse((alamat or "").strip().rstrip("/"))
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("Alamat harus diawali http:// atau https://")
    if publik:
        if u.scheme != "https":
            raise ValueError("Pada demo online, alamat harus https:// dan dapat dijangkau dari internet. "
                             "Model di komputer Anda sendiri hanya bisa dipakai bila aplikasi dijalankan di komputer itu.")
        try:
            ip = {x[4][0] for x in socket.getaddrinfo(u.hostname, u.port or 443)}
        except socket.gaierror as e:
            raise ValueError("Nama server tidak ditemukan.") from e
        if not all(ipaddress.ip_address(i).is_global for i in ip):
            raise ValueError("Alamat ini mengarah ke jaringan internal dan tidak diizinkan pada demo online.")
    dasar = u.geturl()
    return dasar if re.search(r"/v\d+$", dasar) else dasar + "/v1"


def _minta(url, kunci, data=None, timeout=20):
    kepala = {"Content-Type": "application/json"}
    if kunci:
        kepala["Authorization"] = f"Bearer {kunci}"
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=kepala)
    return urllib.request.build_opener(_TanpaPengalihan).open(req, timeout=timeout)


def daftar_model(alamat, kunci="", publik=False):
    with _minta(periksa_alamat(alamat, publik) + "/models", kunci, timeout=6) as r:
        return [m["id"] for m in json.loads(r.read(2_000_000)).get("data", [])]


def jawab_server(pesan, alamat, model, kunci="", publik=False):
    """Alirkan jawaban potongan demi potongan."""
    data = {"model": model, "messages": pesan, "temperature": 0.1, "max_tokens": 600, "stream": True}
    try:
        with _minta(periksa_alamat(alamat, publik) + "/chat/completions", kunci, data, timeout=120) as r:
            for baris in r:
                baris = baris.decode("utf-8", "replace").strip()
                if not baris.startswith("data:") or baris == "data: [DONE]":
                    continue
                pilihan = json.loads(baris[5:]).get("choices") or [{}]
                teks = (pilihan[0].get("delta") or {}).get("content")
                if teks:
                    yield teks
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Server menolak permintaan (kode {e.code}). Periksa nama model dan kunci API.") from e
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise RuntimeError("Server model tidak dapat dihubungi. Pastikan server menyala dan alamatnya benar.") from e


# ---------------------------------------------------------------- berkas GGUF

def gguf_tersedia():
    try:
        import llama_cpp  # noqa: F401
        return True
    except Exception:
        return False


def muat_gguf(path):
    from llama_cpp import Llama
    return Llama(model_path=path, n_ctx=4096, verbose=False)


def jawab_gguf(pesan, model):
    for bagian in model.create_chat_completion(messages=pesan, temperature=0.1, max_tokens=600, stream=True):
        teks = bagian["choices"][0]["delta"].get("content")
        if teks:
            yield teks
