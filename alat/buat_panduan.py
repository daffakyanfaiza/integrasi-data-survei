"""Susun panduan/Panduan.pdf dari naskah Markdown di panduan/sumber/.

    pip install reportlab pillow
    python alat/buat_panduan.py

Tiap berkas menjadi satu bab, tiap "## " menjadi subbab bernomor. Subbab ditulis sebagai penanda (bookmark) PDF, dan
penanda itulah yang dibaca asisten bantuan untuk menemukan jawaban.
"""
import datetime
import glob
import html
import os
import re

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMBER = os.path.join(ROOT, "panduan", "sumber")
KELUARAN = os.path.join(ROOT, "panduan", "Panduan.pdf")
JUDUL = "Panduan Lengkap Integrasi Data Survei"
BULAN = "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()
TEAL, TINTA, REDUP, GARIS = (colors.HexColor(x) for x in ("#0E6B74", "#1F2937", "#5B6472", "#CBD5D9"))
LEBAR = A4[0] - 44 * mm

for nama, berkas in {"Isi": "Carlito-Regular", "Isi-B": "Carlito-Bold", "Isi-I": "Carlito-Italic", "Isi-BI": "Carlito-BoldItalic",
                     "Kode": "DejaVuSansMono"}.items():
    pdfmetrics.registerFont(TTFont(nama, os.path.join(ROOT, "alat", "font", berkas + ".ttf")))
pdfmetrics.registerFontFamily("Isi", normal="Isi", bold="Isi-B", italic="Isi-I", boldItalic="Isi-BI")


def gaya(nama, **k):
    return ParagraphStyle(nama, **{"fontName": "Isi", "fontSize": 11, "leading": 15, "textColor": TINTA, "spaceAfter": 6, **k})


ISI = gaya("isi")
SEL = gaya("sel", fontSize=10, leading=13, spaceAfter=0)
DAFTAR = gaya("daftar", leftIndent=18, bulletIndent=3, spaceAfter=3)
DAFTAR2 = gaya("daftar2", leftIndent=34, bulletIndent=22, spaceAfter=3)
BAB = gaya("bab", fontName="Isi-B", fontSize=22, leading=27, textColor=TEAL, spaceAfter=12)
SUBBAB = gaya("subbab", fontName="Isi-B", fontSize=14.5, leading=19, spaceBefore=12, spaceAfter=6)
KETERANGAN = gaya("keterangan", fontName="Isi-I", fontSize=9.5, leading=12, textColor=REDUP, alignment=TA_CENTER, spaceAfter=8)


NOMOR = {}  # judul subbab -> nomornya, untuk rujukan [[Judul subbab]] di naskah


def sebaris(teks):
    teks = html.escape(teks, quote=False)
    teks = re.sub(r"\[\[(.+?)\]\]", lambda m: f'<a href="#s{NOMOR[m.group(1)]}" color="#0E6B74">subbab {NOMOR[m.group(1)]}</a>', teks)
    teks = re.sub(r"`([^`]+)`", r'<font name="Kode" size="9">\1</font>', teks)
    teks = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", teks)
    return re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"<i>\1</i>", teks)


class Buku(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(path, pagesize=A4, title=JUDUL, author="Integrasi Data Survei", lang="id")
        bingkai = Frame(22 * mm, 22 * mm, LEBAR, A4[1] - 46 * mm, 0, 0, 0, 0)
        self.addPageTemplates([PageTemplate("sampul", [bingkai]), PageTemplate("isi", [bingkai], onPage=self.tepi)])
        self.bab = ""

    def tepi(self, c, _doc):
        c.setFont("Isi", 9)
        c.setFillColor(REDUP)
        c.drawString(22 * mm, A4[1] - 14 * mm, JUDUL)
        c.drawCentredString(A4[0] / 2, 12 * mm, f"Halaman {c.getPageNumber()}")
        c.setStrokeColor(GARIS)
        c.line(22 * mm, A4[1] - 16 * mm, A4[0] - 22 * mm, A4[1] - 16 * mm)

    def afterFlowable(self, f):
        tingkat = {"bab": 0, "subbab": 1}.get(getattr(getattr(f, "style", None), "name", ""))
        if tingkat is None:
            return
        kunci = f"t{self.seq.nextf('judul')}"
        atas = self.frame._y + f.height
        if tingkat:
            self.canv.bookmarkPage("s" + f.getPlainText().split(" ")[0], fit="XYZ", left=0, top=atas + 2, zoom=0)
        self.canv.bookmarkPage(kunci, fit="XYZ", left=0, top=atas + 2, zoom=0)
        self.canv.addOutlineEntry(f.getPlainText(), kunci, tingkat, closed=tingkat == 0)
        self.notify("TOCEntry", (tingkat, f.text, self.page, kunci))


def tabel(baris):
    sel = [[Paragraph(sebaris(x.strip()), SEL) for x in b.strip().strip("|").split("|")] for b in baris if not re.match(r"^\|[-| ]+\|$", b)]
    berat = [max(max(len(x) for x in re.sub(r"[*`]", "", b.strip().strip("|").split("|")[i]).split("\n")) for b in baris) for i in range(len(sel[0]))]
    berat = [min(max(x, 18), 60) for x in berat]
    t = Table(sel, colWidths=[LEBAR * x / sum(berat) for x in berat], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, GARIS), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6F1F2")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return [KeepTogether([t, Spacer(1, 8)])]


def susun_blok(teks, nomor_gambar):
    """Ubah isi satu subbab menjadi daftar elemen halaman."""
    hasil, baris, i = [], teks.split("\n"), 0
    while i < len(baris):
        b = baris[i]
        if not b.strip():
            i += 1
        elif b.startswith("|"):
            j = i
            while j < len(baris) and baris[j].startswith("|"):
                j += 1
            hasil += tabel(baris[i:j])
            i = j
        elif m := re.match(r"!\[(.*)\]\((.+)\)", b):
            path = os.path.join(SUMBER, m.group(2))
            w, h = PILImage.open(path).size
            skala = min(LEBAR / w, 165 * mm / h)
            nomor_gambar[0] += 1
            gbr = Image(path, w * skala, h * skala)
            hasil.append(KeepTogether([Table([[gbr]], style=[("BOX", (0, 0), (-1, -1), 0.6, GARIS)] + [
                (p, (0, 0), (-1, -1), 0) for p in ("LEFTPADDING", "RIGHTPADDING", "TOPPADDING", "BOTTOMPADDING")]),
                Spacer(1, 4), Paragraph(f"Gambar {nomor_gambar[0]}. {sebaris(m.group(1))}", KETERANGAN)]))
            i += 1
        elif m := re.match(r"( *)(-|\d+\.) (.+)", b):
            hasil.append(Paragraph(sebaris(m.group(3)), DAFTAR2 if m.group(1) else DAFTAR, bulletText="•" if m.group(2) == "-" else m.group(2)))
            i += 1
            if i < len(baris) and not re.match(r" *(-|\d+\.) ", baris[i]):
                hasil.append(Spacer(1, 4))
        else:
            hasil.append(Paragraph(sebaris(b), ISI))
            i += 1
    return hasil


def main():
    hari = datetime.date.today()
    isi = [Spacer(1, 60 * mm), Paragraph(JUDUL, gaya("sampul", fontName="Isi-B", fontSize=32, leading=38, textColor=TEAL, spaceAfter=14)),
           Paragraph("Cara memakai setiap halaman, langkah demi langkah. Dokumen ini juga menjadi sumber jawaban Asisten bantuan "
                     "di dalam aplikasi.", gaya("sub", fontSize=14, leading=20, textColor=REDUP, spaceAfter=20)),
           Paragraph(f"{hari.day} {BULAN[hari.month - 1]} {hari.year}", gaya("tgl", textColor=REDUP)),
           Paragraph("Semua survei, kota, layanan, dan responden pada gambar adalah data karangan.", gaya("cat", textColor=REDUP)),
           NextPageTemplate("isi"), PageBreak(), Paragraph("Daftar Isi", gaya("daftarisi", fontName="Isi-B", fontSize=22, leading=27, textColor=TEAL))]
    toc = TableOfContents(dotsMinLevel=0)
    toc.levelStyles = [gaya("toc0", fontName="Isi-B", spaceBefore=8, spaceAfter=2), gaya("toc1", leftIndent=14, fontSize=10.5, leading=14, spaceAfter=0)]
    isi.append(toc)
    nomor_gambar, naskah = [0], []
    for no, path in enumerate(sorted(glob.glob(os.path.join(SUMBER, "*.md"))), 1):
        with open(path, encoding="utf-8") as f:
            kepala, *bagian = re.split(r"^## ", f.read(), flags=re.M)
        naskah.append((no, kepala, bagian))
        for sub, b in enumerate(bagian, 1):
            judul = b.partition("\n")[0].strip()
            assert judul not in NOMOR, f"Judul subbab ganda: {judul}"
            NOMOR[judul] = f"{no}.{sub}"
    for no, kepala, bagian in naskah:
        isi += [PageBreak(), Paragraph(f"{no}. {sebaris(kepala.strip()[2:])}", BAB)]
        for sub, b in enumerate(bagian, 1):
            judul, _, teks = b.partition("\n")
            blok = susun_blok(teks.strip(), nomor_gambar)
            isi += [CondPageBreak(45 * mm), Paragraph(f"{no}.{sub} {sebaris(judul.strip())}", SUBBAB)]
            awal = blok[0]._content if isinstance(blok[0], KeepTogether) else blok[:1]
            isi[-1] = KeepTogether([isi[-1], *awal])  # judul tidak boleh tertinggal sendirian di kaki halaman
            isi += blok[1:]
    Buku(KELUARAN).multiBuild(isi)
    print(KELUARAN, os.path.getsize(KELUARAN) // 1024, "KB,", nomor_gambar[0], "gambar")


if __name__ == "__main__":
    main()
