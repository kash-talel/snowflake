"""Record `python run_demo.py` as an animated terminal GIF for the README.

    python tools/record_demo.py          # writes demo_output/demo.gif

The demo is run in-process with colours forced on, its real output is
captured, and the session is replayed frame by frame: the command is typed,
the output streams in, and the animation pauses on the key moments
(findings total, timeline summary, policy matrix). Needs Pillow.
"""
from __future__ import annotations

import io
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import detection.render as render  # noqa: E402
import run_demo  # noqa: E402

OUT = ROOT / "demo_output" / "demo.gif"

COLS, ROWS = 122, 40
FONT_PX = 14
PAD_X, PAD_Y, BAR_H = 18, 12, 34

BG = "#0d1b26"
BAR = "#16293a"
FG = "#d3dde5"
PALETTE = {
    0: FG, 31: "#ff5f6d", 32: "#4fd18b", 33: "#f2c14e", 34: "#5aa9e6",
    35: "#d68af2", 36: "#55d0e0", 90: "#6f8494",
}
PROMPT = [("student@lab", "#4fd18b", True), (":", FG, False), ("~/snowflake", "#5aa9e6", True), ("$ ", FG, False)]
COMMAND = "python run_demo.py"

# (substring of a line, extra hold in ms after that line is shown)
HOLDS = [
    ("STEP 1/5", 900), ("STEP 2/5", 900), ("STEP 3/5", 900), ("STEP 4/5", 900), ("STEP 5/5", 900),
    ("Total: ", 2600),
    ("03_stage_exfil.sql", 0),
    ("Files retrieved", 3200),
    ("policy. That is the trade-off", 3800),
]
LINES_PER_FRAME = 3
FRAME_MS = 85
END_HOLD_MS = 6000

FONT_FILES = {
    False: ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/System/Library/Fonts/Menlo.ttc"],
    True: ["C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
           "/System/Library/Fonts/Menlo.ttc"],
}


def load_font(bold: bool) -> ImageFont.FreeTypeFont:
    for f in FONT_FILES[bold]:
        if Path(f).exists():
            return ImageFont.truetype(f, FONT_PX)
    return ImageFont.load_default()


FONTS = {False: load_font(False), True: load_font(True)}
CW = FONTS[False].getlength("M")
LH = round(FONT_PX * 1.32)
W = round(PAD_X * 2 + CW * COLS)
H = BAR_H + PAD_Y * 2 + LH * ROWS


def capture() -> list[str]:
    render.USE_COLOR = True
    buf = io.StringIO()
    with redirect_stdout(buf):
        run_demo.run(pause=False)
    return buf.getvalue().split("\n")


SGR = re.compile(r"\x1b\[([0-9;]*)m")


def parse(line: str) -> list[tuple[str, str, bool]]:
    """Split an ANSI-coloured line into (text, colour, bold) segments."""
    segs, color, bold, pos = [], FG, False, 0
    for m in SGR.finditer(line):
        if m.start() > pos:
            segs.append((line[pos:m.start()], color, bold))
        for code in (m.group(1) or "0").split(";"):
            n = int(code or 0)
            if n == 0:
                color, bold = FG, False
            elif n == 1:
                bold = True
            elif n in PALETTE:
                color = PALETTE[n]
        pos = m.end()
    if pos < len(line):
        segs.append((line[pos:], color, bold))
    return segs


def chrome() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, BAR_H], fill=BAR)
    for i, col in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        d.ellipse([16 + i * 22, BAR_H / 2 - 6, 28 + i * 22, BAR_H / 2 + 6], fill=col)
    title = "Snowflake 2024 (UNC5537): log forensics demo   |   python run_demo.py"
    tw = FONTS[False].getlength(title)
    d.text(((W - tw) / 2, BAR_H / 2 - FONT_PX / 2 - 1), title, font=FONTS[False], fill="#8ea3b3")
    return img


BASE = chrome()


def draw(screen: list[list[tuple[str, str, bool]]], cursor: tuple[int, int] | None = None) -> Image.Image:
    img = BASE.copy()
    d = ImageDraw.Draw(img)
    for row, segs in enumerate(screen[-ROWS:]):
        x, y = PAD_X, BAR_H + PAD_Y + row * LH
        for text, color, bold in segs:
            if text:
                d.text((x, y), text, font=FONTS[bold], fill=color)
                x += CW * len(text)
    if cursor:
        r, c = cursor
        x, y = PAD_X + c * CW, BAR_H + PAD_Y + r * LH
        d.rectangle([x, y + 1, x + CW - 1, y + LH - 2], fill=FG)
    return img


def frames() -> list[tuple[Image.Image, int]]:
    out: list[tuple[Image.Image, int]] = []
    plen = sum(len(t) for t, _, _ in PROMPT)
    # 1. idle prompt with blinking cursor, then the command is typed
    for on in (True, False, True):
        out.append((draw([PROMPT], (0, plen) if on else None), 450))
    for i in range(1, len(COMMAND) + 1):
        typed = PROMPT + [(COMMAND[:i], FG, True)]
        out.append((draw([typed], (0, plen + i)), 55 if i < len(COMMAND) else 500))
    screen = [PROMPT + [(COMMAND, FG, True)]]

    # 2. stream the real output
    lines = capture()
    while lines and not lines[-1].strip():
        lines.pop()
    pending = 0
    for line in lines:
        screen.append(parse(line))
        pending += 1
        plain = render.strip(line)
        hold = next((ms for key, ms in HOLDS if key in plain), None)
        if hold is not None and key_is_banner(plain):
            continue  # hold after the banner's closing rule instead
        if pending >= LINES_PER_FRAME or hold:
            out.append((draw(screen), FRAME_MS + (hold or 0)))
            pending = 0
        if plain.startswith("=" * 20) and len(screen) >= 2 and render.strip(
                "".join(t for t, _, _ in screen[-2])).startswith("STEP"):
            out.append((draw(screen), 900))
            pending = 0
    # 3. final prompt
    screen.append([])
    screen.append(PROMPT)
    r = min(len(screen), ROWS) - 1
    out.append((draw(screen, (r, plen)), END_HOLD_MS))
    return out


def key_is_banner(plain: str) -> bool:
    return plain.startswith("STEP ")


def save_gif(fr: list[tuple[Image.Image, int]], path: Path) -> None:
    # One explicit palette: every terminal colour plus its anti-aliasing blends
    # with the background. Colours stay exact and the file stays small.
    def rgb(h: str) -> tuple[int, int, int]:
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

    def mix(a, b, t):
        return tuple(round(x + (y - x) * t) for x, y in zip(a, b))

    entries = [rgb(BG), rgb(BAR)]
    for col in [FG, *PALETTE.values(), "#8ea3b3"]:
        for t in (0.25, 0.5, 0.75, 1.0):
            entries.append(mix(rgb(BG), rgb(col), t))
    for col in ("#ff5f57", "#febc2e", "#28c840", "#8ea3b3"):
        for t in (0.33, 0.66, 1.0):
            entries.append(mix(rgb(BAR), rgb(col), t))
    pal = Image.new("P", (1, 1))
    flat = [c for e in entries for c in e]
    pal.putpalette(flat + flat[-3:] * (256 - len(entries)))
    imgs = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f, _ in fr]
    path.parent.mkdir(exist_ok=True)
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=[ms for _, ms in fr],
                 loop=0, optimize=True, disposal=1)


def main() -> int:
    fr = frames()
    save_gif(fr, OUT)
    secs = sum(ms for _, ms in fr) / 1000
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {len(fr)} frames, {secs:.0f} s, "
          f"{W}x{H}px, {OUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
