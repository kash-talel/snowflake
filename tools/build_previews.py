"""Build the README preview images for the report and the slides.

    python tools/build_previews.py

docs/img/report_pages.png  three pages of report/report.pdf (needs pdftoppm, from Poppler)
docs/img/slides.png        all slides of the deck (tools/render_slides.py, approximate render)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from render_slides import render  # noqa: E402

IMG = ROOT / "docs" / "img"
BACKDROP = "#E7EEF2"
REPORT_PAGES = (1, 3, 5)  # summary, attacker SQL + ATT&CK, lab results


def shadowed(img: Image.Image, pad: int = 18) -> Image.Image:
    """Place an image on the backdrop with a soft drop shadow."""
    w, h = img.size
    canvas = Image.new("RGB", (w + 2 * pad, h + 2 * pad), BACKDROP)
    shadow = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(shadow).rectangle([pad + 3, pad + 5, pad + w + 3, pad + h + 5], fill=90)
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    canvas.paste(Image.new("RGB", canvas.size, "#9AAAB6"), (0, 0), shadow)
    canvas.paste(img, (pad, pad))
    return canvas


def grid(images: list[Image.Image], cols: int, width: int) -> Image.Image:
    cell_w = width // cols
    thumbs = []
    for im in images:
        t = im.copy()
        t.thumbnail((cell_w - 36, 10_000), Image.LANCZOS)
        thumbs.append(shadowed(t))
    cw, ch = thumbs[0].size
    rows = -(-len(thumbs) // cols)
    out = Image.new("RGB", (cw * cols, ch * rows), BACKDROP)
    for i, t in enumerate(thumbs):
        out.paste(t, ((i % cols) * cw, (i // cols) * ch))
    return out


def report_preview(tmp: Path) -> Path | None:
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        print("  skipped report preview: pdftoppm (Poppler) not found")
        return None
    pages = []
    for n in REPORT_PAGES:
        prefix = tmp / f"p{n}"
        subprocess.run([pdftoppm, "-png", "-r", "80", "-f", str(n), "-l", str(n), "-singlefile",
                        str(ROOT / "report" / "report.pdf"), str(prefix)], check=True)
        pages.append(Image.open(f"{prefix}.png").convert("RGB"))
    out = IMG / "report_pages.png"
    grid(pages, cols=3, width=1500).save(out, optimize=True)
    return out


def slides_preview(tmp: Path) -> Path:
    render(str(ROOT / "presentation" / "snowflake_unc5537.pptx"), str(tmp / "slides"))
    slides = [Image.open(p).convert("RGB") for p in sorted((tmp / "slides").glob("slide-*.png"))]
    out = IMG / "slides.png"
    g = grid(slides, cols=3, width=1500)
    g.save(out, optimize=True)
    return out


def main() -> int:
    IMG.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        for path in (report_preview(Path(t)), slides_preview(Path(t))):
            if path:
                print(f"  wrote {path.relative_to(ROOT).as_posix()} ({path.stat().st_size / 1e3:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
