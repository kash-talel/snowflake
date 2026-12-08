"""Approximate PPTX renderer, used for slide previews and visual QA when
neither LibreOffice nor PowerPoint is installed.

Draws the shapes, text (wrapped with real font metrics) and tables that
presentation/build_deck.js produces, and reports text that overflows its box.
It is not a general PowerPoint renderer. Fonts are looked up in C:/Windows/Fonts.

usage: python tools/render_slides.py deck.pptx outdir
"""
import sys, re
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu
from PIL import Image, ImageDraw, ImageFont
from lxml import etree

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
DPI = 110
FONTS = {
    ("Cambria", False): "C:/Windows/Fonts/cambria.ttc", ("Cambria", True): "C:/Windows/Fonts/cambriab.ttf",
    ("Calibri", False): "C:/Windows/Fonts/calibri.ttf", ("Calibri", True): "C:/Windows/Fonts/calibrib.ttf",
    ("Courier New", False): "C:/Windows/Fonts/cour.ttf", ("Courier New", True): "C:/Windows/Fonts/courbd.ttf",
}
_cache = {}


def font(face, bold, size_pt):
    face = face if (face, bold) in FONTS else "Calibri"
    key = (face, bold, size_pt)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FONTS[(face, bold)], max(1, round(size_pt * DPI / 72)))
    return _cache[key]


def px(emu):
    return emu / 914400 * DPI


def theme_colors(prs):
    part = prs.slide_master.part.part_related_by(
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme")
    root = etree.fromstring(part.blob)
    out = {}
    for el in root.find(".//a:clrScheme", NS):
        tag = etree.QName(el).localname
        c = el.find("a:srgbClr", NS)
        if c is None:
            c = el.find("a:sysClr", NS)
            out[tag] = c.get("lastClr", "000000")
        else:
            out[tag] = c.get("val")
    alias = {"tx1": "dk1", "tx2": "dk2", "bg1": "lt1", "bg2": "lt2"}
    for k, v in alias.items():
        out[k] = out[v]
    return out


def color_of(el, theme, default=None):
    if el is None:
        return default
    s = el.find("a:solidFill/a:srgbClr", NS)
    if s is not None:
        return "#" + s.get("val")
    s = el.find("a:solidFill/a:schemeClr", NS)
    if s is not None:
        return "#" + theme.get(s.get("val"), "FF00FF")
    return default


PH_STYLE = {  # (layout, ph type) -> (size, bold, color key, face)
    ("TITLE_DARK", "title"): (44, True, "lt1", "Cambria"), ("TITLE_DARK", "body"): (20, False, "accent6", "Calibri"),
    ("CONTENT", "title"): (34, True, "dk1", "Cambria"), ("CLOSING_DARK", "title"): (34, True, "lt1", "Cambria"),
}
BG = {"TITLE_DARK": "dk1", "CLOSING_DARK": "dk1", "CONTENT": "lt1"}


def layout_ph(slide, ph_type):
    for sh in slide.slide_layout.placeholders:
        t = str(sh.placeholder_format.type).split(".")[-1].split(" ")[0].lower()
        if ph_type in t:
            return sh
    return None


def wrap_lines(runs_par, maxw):
    """runs_par: list of (text, fnt, color). returns list of lines, each list of (text,fnt,color,width)."""
    lines, cur, curw = [], [], 0
    for text, fnt, col in runs_par:
        tokens = re.split(r"(\s+)", text)
        for tok in tokens:
            if tok == "":
                continue
            w = fnt.getlength(tok)
            if curw + w > maxw + 0.5 and cur and not tok.isspace():
                lines.append(cur); cur, curw = [], 0
                if w > maxw:
                    lines.append([(tok, fnt, col, w)]); continue
            if not cur and tok.isspace() and lines:  # keep indentation, drop it on wrapped lines
                continue
            cur.append((tok, fnt, col, w)); curw += w
    lines.append(cur)
    return lines


def draw_text(draw, sh_el, box, theme, defaults, name, warnings):
    x, y, w, h = box
    txBody = sh_el.find(".//p:txBody", NS)
    if txBody is None:
        txBody = sh_el.find(".//a:txBody", NS)
    if txBody is None:
        return
    bp = txBody.find("a:bodyPr", NS)
    ins = [px(int(bp.get(k, d))) for k, d in (("lIns", 91440), ("tIns", 45720), ("rIns", 91440), ("bIns", 45720))]
    anchor = bp.get("anchor", "t")
    maxw = w - ins[0] - ins[2]
    blocks = []
    for p in txBody.findall("a:p", NS):
        ppr = p.find("a:pPr", NS)
        algn = ppr.get("algn", defaults.get("algn", "l")) if ppr is not None else defaults.get("algn", "l")
        runs = []
        for r in p:
            tag = etree.QName(r).localname
            if tag == "br":
                runs.append(("\n", None, None)); continue
            if tag not in ("r", "fld"):
                continue
            rpr = r.find("a:rPr", NS)
            t = r.findtext("a:t", default="", namespaces=NS)
            size = int(rpr.get("sz")) / 100 if rpr is not None and rpr.get("sz") else defaults["size"]
            bold = (rpr.get("b") == "1") if rpr is not None and rpr.get("b") is not None else defaults["bold"]
            lat = rpr.find("a:latin", NS) if rpr is not None else None
            face = lat.get("typeface") if lat is not None else defaults["face"]
            face = {"+mj-lt": "Cambria", "+mn-lt": "Calibri"}.get(face, face)
            col = color_of(rpr, theme, defaults["color"])
            runs.append((t, font(face, bold, size), col))
        # split on explicit breaks
        segs, cur = [], []
        for rr in runs:
            if rr[0] == "\n":
                segs.append(cur); cur = []
            else:
                cur.append(rr)
        segs.append(cur)
        for seg in segs:
            size_px = max([r[1].size for r in seg], default=round(defaults["size"] * DPI / 72))
            lines = wrap_lines(seg, maxw) if seg else [[]]
            for ln in lines:
                blocks.append((ln, size_px * 1.2, algn))
    total = sum(b[1] for b in blocks)
    avail = h - ins[1] - ins[3]
    if total > avail + 2:
        warnings.append(f"OVERFLOW {name}: text {total:.0f}px > box {avail:.0f}px")
    for ln, lh, _ in blocks:
        lw = sum(t[3] for t in ln)
        if lw > maxw + 2:
            warnings.append(f"WIDE {name}: line {lw:.0f}px > {maxw:.0f}px")
    ty = y + ins[1] + {"t": 0, "ctr": (avail - total) / 2, "b": avail - total}.get(anchor, 0)
    for ln, lh, algn in blocks:
        lw = sum(t[3] for t in ln)
        tx = x + ins[0] + {"l": 0, "ctr": (maxw - lw) / 2, "r": maxw - lw}.get(algn, 0)
        for tok, fnt, col, tw in ln:
            draw.text((tx, ty + lh * 0.08), tok, font=fnt, fill=col or "#000000")
            tx += tw
        ty += lh


def render(path, outdir):
    prs = Presentation(path)
    theme = theme_colors(prs)
    W, H = px(prs.slide_width), px(prs.slide_height)
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    all_warn = []
    for i, slide in enumerate(prs.slides, 1):
        lname = slide.slide_layout.name
        img = Image.new("RGB", (round(W), round(H)), "#" + theme[BG.get(lname, "lt1")])
        d = ImageDraw.Draw(img)
        warns = []
        # layout static objects (footer text) and slide number
        for sh in slide.slide_layout.shapes:
            if not sh.is_placeholder and sh.has_text_frame and sh.text_frame.text.strip():
                box = (px(sh.left), px(sh.top), px(sh.width), px(sh.height))
                draw_text(d, sh._element, box, theme, dict(size=10, bold=False, face="Calibri",
                          color="#" + theme["accent5"]), "footer", warns)
        for sh in slide.shapes:
            el = sh._element
            name = sh.name
            if sh.is_placeholder:
                t = str(sh.placeholder_format.type).split(".")[-1].split(" ")[0].lower()
                t = "title" if "title" in t else "body"
                lp = layout_ph(slide, t)
                src = sh if sh.width else lp
                box = (px(src.left), px(src.top), px(src.width), px(src.height))
                size, bold, ck, face = PH_STYLE.get((lname, t), (18, False, "dk1", "Calibri"))
                # use layout bodyPr anchor/insets
                draw_text(d, lp._element if lp is not None and sh._element.find(".//a:bodyPr", NS).get("anchor") is None
                          and False else el, box, theme,
                          dict(size=size, bold=bold, face=face, color="#" + theme[ck], algn="l"), name, warns)
                continue
            box = (px(sh.left), px(sh.top), px(sh.width), px(sh.height))
            x, y, w, h = box
            if sh.shape_type is not None and "PICTURE" in str(sh.shape_type):
                import io
                pic = Image.open(io.BytesIO(sh.image.blob)).convert("RGBA").resize((round(w), round(h)), Image.LANCZOS)
                img.paste(pic, (round(x), round(y)), pic)
                continue
            spPr = el.find("p:spPr", NS)
            geom =spPr.find("a:prstGeom", NS).get("prst") if spPr is not None and spPr.find("a:prstGeom", NS) is not None else None
            if sh.shape_type is not None and "TABLE" in str(sh.shape_type):
                tbl = sh.table
                cy = y
                for r_i, row in enumerate(tbl.rows):
                    rh = px(row.height); cx = x
                    for c_i, cell in enumerate(row.cells):
                        cw = px(tbl.columns[c_i].width)
                        tcPr = cell._tc.find("a:tcPr", NS)
                        fill = color_of(tcPr, theme, None)
                        if fill:
                            d.rectangle([cx, cy, cx + cw, cy + rh], fill=fill)
                        d.rectangle([cx, cy, cx + cw, cy + rh], outline="#D5E1E8")
                        tb = cell._tc.find("a:txBody", NS)
                        # emulate cell margins via bodyPr-less: use tcPr marL etc.
                        mar = [px(int(tcPr.get(k, d0))) if tcPr is not None else px(d0) for k, d0 in
                               (("marL", 91440), ("marT", 45720), ("marR", 91440), ("marB", 45720))]
                        fake = etree.fromstring(etree.tostring(cell._tc))
                        tb2 = fake.find("a:txBody", NS)
                        bp = tb2.find("a:bodyPr", NS)
                        if bp is None:
                            bp = etree.SubElement(tb2, f"{{{NS['a']}}}bodyPr"); tb2.insert(0, bp)
                        bp.set("lIns", str(int(mar[0] / DPI * 914400))); bp.set("rIns", str(int(mar[2] / DPI * 914400)))
                        bp.set("tIns", str(int(mar[1] / DPI * 914400))); bp.set("bIns", str(int(mar[3] / DPI * 914400)))
                        anc = tcPr.get("anchor", "t") if tcPr is not None else "t"
                        bp.set("anchor", anc)
                        wrapper = etree.Element(f"{{{NS['p']}}}sp")
                        txb = etree.SubElement(wrapper, f"{{{NS['p']}}}txBody")
                        for ch in tb2:
                            txb.append(ch)
                        draw_text(d, wrapper, (cx, cy, cw, rh), theme,
                                  dict(size=14, bold=False, face="Calibri", color="#" + theme["dk2"]),
                                  f"{name} r{r_i}c{c_i}", warns)
                        cx += cw
                    cy += rh
                continue
            fill = color_of(spPr, theme, None) if spPr is not None else None
            ln = spPr.find("a:ln", NS) if spPr is not None else None
            lcol = color_of(ln, theme, None)
            lw = max(1, round(int(ln.get("w", 12700)) / 12700 * DPI / 72)) if ln is not None else 1
            if geom == "line" or (geom is None and sh.shape_type is not None and "LINE" in str(sh.shape_type)):
                flip_v = spPr.find("a:xfrm", NS).get("flipV") == "1"
                pts = [(x, y + h), (x + w, y)] if flip_v else [(x, y), (x + w, y + h)]
                d.line(pts, fill=lcol or "#888888", width=lw)
                if ln is not None and ln.find("a:tailEnd", NS) is not None:
                    ex, ey = pts[1]
                    if h == 0:
                        d.polygon([(ex, ey), (ex - 9, ey - 5), (ex - 9, ey + 5)], fill=lcol)
                    else:
                        d.polygon([(ex, ey), (ex - 5, ey - 9), (ex + 5, ey - 9)], fill=lcol)
            elif geom == "roundRect" and fill:
                gd = spPr.find("a:prstGeom/a:avLst/a:gd", NS)
                adj = int(gd.get("fmla").split()[-1]) if gd is not None else 16667
                d.rounded_rectangle([x, y, x + w, y + h], radius=min(w, h) * min(adj, 50000) / 100000,
                                    fill=fill)
            elif geom == "ellipse" and fill:
                d.ellipse([x, y, x + w, y + h], fill=fill, outline=lcol if ln is not None and lcol else None,
                          width=lw)
            elif geom == "rect" and fill:
                d.rectangle([x, y, x + w, y + h], fill=fill)
            if sh.has_text_frame and sh.text_frame.text.strip():
                draw_text(d, el, box, theme, dict(size=18, bold=False, face="Calibri", color="#000000"), name, warns)
            # off-slide check
            if x < -1 or y < -1 or x + w > W + 1 or y + h > H + 1:
                warns.append(f"OFFSLIDE {name}")
        img.save(outdir / f"slide-{i:02d}.png")
        for wmsg in (m for m in warns if "Slide Number" not in m):
            all_warn.append(f"slide {i}: {wmsg}")
    print("\n".join(all_warn) or "no overflow warnings")


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
