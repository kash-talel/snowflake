"""Build report/report.pdf from report/report.md.

    python report/build_pdf.py

Needs only ReportLab (pip install reportlab). It understands the Markdown
subset the report uses: headings, paragraphs, bullet and numbered lists,
pipe tables, fenced code blocks, **bold**, *italic*, `code` and <links>.
"""
from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "report.md", HERE / "report.pdf"

INK = colors.HexColor("#1B2A3A")
ACCENT = colors.HexColor("#1F6F8B")    # glacier teal
MUTED = colors.HexColor("#5B6B7A")
RULE = colors.HexColor("#C9D6DF")
TINT = colors.HexColor("#EEF4F7")

FONT_CANDIDATES = {
    "Body": ["C:/Windows/Fonts/calibri.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/Library/Fonts/Arial.ttf"],
    "Body-Bold": ["C:/Windows/Fonts/calibrib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/Library/Fonts/Arial Bold.ttf"],
    "Body-Italic": ["C:/Windows/Fonts/calibrii.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
                    "/Library/Fonts/Arial Italic.ttf"],
    "Mono": ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
             "/Library/Fonts/Courier New.ttf"],
}


def register_fonts() -> dict[str, str]:
    """Use a Unicode TrueType font when one is installed, else the PDF core fonts."""
    names = {"Body": "Helvetica", "Body-Bold": "Helvetica-Bold", "Body-Italic": "Helvetica-Oblique",
             "Mono": "Courier"}
    for name, paths in FONT_CANDIDATES.items():
        for p in paths:
            if Path(p).exists():
                pdfmetrics.registerFont(TTFont(name, p))
                names[name] = name
                break
    if names["Body"] == "Body" and names["Body-Bold"] == "Body-Bold":
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily("Body", normal="Body", bold="Body-Bold",
                           italic=names["Body-Italic"], boldItalic="Body-Bold")
    return names


F = register_fonts()
UNICODE = F["Body"] == "Body"


def S(name, **kw) -> ParagraphStyle:
    base = dict(fontName=F["Body"], fontSize=10.5, leading=14.5, textColor=INK, alignment=TA_LEFT)
    base.update(kw)
    return ParagraphStyle(name, **base)


STYLES = {
    "title": S("title", fontName=F["Body-Bold"], fontSize=22, leading=27, textColor=INK, spaceAfter=4),
    "subtitle": S("subtitle", fontSize=13, leading=17, textColor=ACCENT, spaceAfter=6),
    "byline": S("byline", fontSize=10.5, textColor=MUTED, spaceAfter=14),
    "h2": S("h2", fontName=F["Body-Bold"], fontSize=15, leading=19, textColor=ACCENT, spaceBefore=14, spaceAfter=6),
    "h3": S("h3", fontName=F["Body-Bold"], fontSize=12, leading=16, textColor=INK, spaceBefore=10, spaceAfter=4),
    "body": S("body", spaceAfter=6),
    "small": S("small", fontSize=9, leading=12, textColor=MUTED, spaceAfter=4),
    "cell": S("cell", fontSize=8.8, leading=11.2),
    "cellh": S("cellh", fontName=F["Body-Bold"], fontSize=8.8, leading=11.2, textColor=colors.white),
    "code": S("code", fontName=F["Mono"], fontSize=8.3, leading=10.6, textColor=INK),
    "ref": S("ref", fontSize=9.2, leading=12.2, spaceAfter=3),
}


def inline(text: str) -> str:
    """Convert inline Markdown to ReportLab's mini-HTML."""
    if not UNICODE:
        text = text.replace("→", "->").replace("…", "...").replace("≈", "~")
    # Code spans first (as placeholders) so ** and * around them pair correctly.
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(f'<font face="{F["Mono"]}" size="9" color="#0E4A5E">{escape(m.group(1))}</font>')
        return f"\x00{len(codes) - 1}\x00"

    s = escape(re.sub(r"`([^`]+)`", stash, text))
    s = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<link href="\1" color="#1F6F8B">\1</link>', s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<link href="\2" color="#1F6F8B"><u>\1</u></link>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], s)


def build_table(lines: list[str], width: float):
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
    ncol = len(rows[0])
    lengths = [max(len(re.sub(r"[`*]", "", r[i])) for r in rows) for i in range(ncol)]
    weights = [min(max(n, 8), 60) for n in lengths]
    widths = [width * w / sum(weights) for w in weights]
    data = [[Paragraph(inline(c), STYLES["cellh" if i == 0 else "cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, TINT]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    return t


def code_block(lines: list[str], width: float):
    pre = Preformatted("\n".join(lines), STYLES["code"])
    t = Table([[pre]], colWidths=[width])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TINT), ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def parse(md: str, width: float) -> list:
    md = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)  # front matter
    lines = md.splitlines()
    story: list = []
    i = 0
    in_refs = False
    first_h1 = True
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("```"):
            j = i + 1
            while not lines[j].startswith("```"):
                j += 1
            story += [code_block(lines[i + 1:j], width), Spacer(1, 8)]
            i = j + 1
            continue
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", ln)
        if m_img:
            path = (SRC.parent / m_img.group(2)).resolve()
            iw, ih = ImageReader(str(path)).getSize()
            img = Image(str(path), width=width, height=width * ih / iw)
            img.hAlign = "CENTER"
            story += [Spacer(1, 4), img, Spacer(1, 2)]
            i += 1
            continue
        if ln.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            story += [build_table(lines[i:j], width), Spacer(1, 10)]
            i = j
            continue
        if ln.startswith("# "):
            if first_h1:
                story.append(Paragraph(inline(ln[2:]), STYLES["title"]))
                first_h1 = False
            i += 1
            continue
        if ln.startswith("## "):
            in_refs = ln[3:].strip().lower() == "references"
            story.append(Paragraph(inline(ln[3:]), STYLES["h2"]))
            i += 1
            continue
        if ln.startswith("### "):
            story.append(Paragraph(inline(ln[4:]), STYLES["h3"]))
            i += 1
            continue
        m_bul = re.match(r"^(\s*)([*-]|\d+\.)\s+", ln)
        if m_bul:
            ordered = m_bul.group(2)[0].isdigit()
            items, j = [], i
            while j < len(lines) and re.match(r"^\s*([*-]|\d+\.)\s+", lines[j]):
                text = re.sub(r"^\s*([*-]|\d+\.)\s+", "", lines[j])
                j += 1
                while j < len(lines) and lines[j].strip() and not re.match(r"^\s*([*-]|\d+\.)\s+|^[#|`]", lines[j]):
                    text += " " + lines[j].strip()
                    j += 1
                items.append(text)
                while j < len(lines) and not lines[j].strip() and j + 1 < len(lines) and \
                        re.match(r"^\s*([*-]|\d+\.)\s+", lines[j + 1]):
                    j += 1
            style = STYLES["ref"] if in_refs else STYLES["body"]
            flow = ListFlowable(
                [ListItem(Paragraph(inline(t), style), leftIndent=14) for t in items],
                bulletType="1" if ordered else "bullet", start=1 if ordered else None,
                bulletFontName=F["Body"], bulletFontSize=9.5 if ordered else 7, bulletColor=ACCENT,
                leftIndent=16)
            story += [flow, Spacer(1, 4)]
            i = j
            continue
        # paragraph: join following plain lines
        text, j = ln.strip(), i + 1
        while j < len(lines) and lines[j].strip() and not re.match(r"^(#|\||```|\s*([*-]|\d+\.)\s)", lines[j]):
            text += " " + lines[j].strip()
            j += 1
        if text.startswith("**Investigation"):
            story.append(Paragraph(inline(text.strip("*")), STYLES["subtitle"]))
        elif text.startswith("Mahdi Ghozzi"):
            story.append(Paragraph(inline(text), STYLES["byline"]))
        elif text.startswith("*") and text.endswith("*") and not text.startswith("**"):
            story.append(Paragraph(inline(text), STYLES["small"]))
        else:
            story.append(Paragraph(inline(text), STYLES["body"]))
        i = j
    # keep each heading with what follows it
    out: list = []
    k = 0
    while k < len(story):
        f = story[k]
        if isinstance(f, Image) and k + 2 < len(story):
            out.append(KeepTogether([f, story[k + 1], story[k + 2]]))
            k += 3
        elif isinstance(f, Paragraph) and f.style.name in ("h2", "h3") and k + 1 < len(story):
            out.append(KeepTogether([f, story[k + 1]]))
            k += 2
        else:
            out.append(f)
            k += 1
    return out


def footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont(F["Body"], 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "Snowflake 2024 (UNC5537): investigation and trace analysis  |  Ghozzi & Karaoud")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"{doc.page}")
    canvas.restoreState()


def build(src: Path = SRC, out: Path = OUT) -> Path:
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm,
                            title="The 2024 Snowflake Customer Data Theft (UNC5537)",
                            author="Mahdi Ghozzi & Amal Karaoud", subject="Investigation and trace analysis")
    doc.build(parse(src.read_text("utf-8"), doc.width), onFirstPage=footer, onLaterPages=footer)
    return out


if __name__ == "__main__":
    print(f"wrote {build()}")
