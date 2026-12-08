"""QR code for the closing slide: points at the live dashboard.

    pip install segno && python tools/build_qr.py
"""
from pathlib import Path

import segno

URL = "https://kash-talel.github.io/snowflake/"
OUT = Path(__file__).resolve().parent.parent / "presentation" / "assets" / "qr_dashboard.png"

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    # error correction H survives projector glare; dark-on-white with a quiet zone scans most reliably
    segno.make(URL, error="h").save(OUT, scale=16, border=2, dark="#0B1F2E", light="#FFFFFF")
    print(f"  wrote {OUT.relative_to(OUT.parents[2]).as_posix()} -> {URL}")
