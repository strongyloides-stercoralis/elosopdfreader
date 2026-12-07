#!/usr/bin/env python3
"""Regenerate every PdfCraft app/document icon from ONE source PNG (needs Pillow only).

    python3 packaging/icons_from_png.py path/to/your-icon.png

Use this instead of packaging/icons.sh when you only have a raster source and no resvg.
Writes the same files icons.sh writes (stable channel): hicolor PNGs, scalable SVG wrapper,
pdfcraft.svg / pdfcraft-small.svg / pdfcraft-document.svg, 1024 px macOS PNG, .ico x2, .icns.
"""
import base64, io, struct, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "assets" / "app-icon"
APP_ID = "ai.storyteller.pdfcraft"

src = Image.open(sys.argv[1]).convert("RGBA")

def tile(size, body_frac=1.0, pad_frac=0.03):
    """Square transparent canvas with the artwork fitted (aspect kept) and centred."""
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    body = size * body_frac
    avail = body * (1 - 2 * pad_frac)
    scale = min(avail / src.width, avail / src.height)
    w, h = max(1, round(src.width * scale)), max(1, round(src.height * scale))
    art = src.resize((w, h), Image.LANCZOS)
    canvas.alpha_composite(art, ((size - w) // 2, (size - h) // 2))
    return canvas

def save_png(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)

def png_bytes(img):
    b = io.BytesIO(); img.save(b, "PNG", optimize=True); return b.getvalue()

# macOS: 824 px body centred on a 1024 canvas (Apple's grid)
save_png(tile(1024, body_frac=824 / 1024), DIR / "pdfcraft-1024.png")

# Linux hicolor theme + runtime icon
for s in (16, 24, 32, 48, 64, 128, 256, 512):
    save_png(tile(s), DIR / "hicolor" / f"{s}x{s}" / "apps" / f"{APP_ID}.png")

# SVG masters: self-contained wrappers around the artwork (so icons.sh / README still work)
def svg(px):
    data = base64.b64encode(png_bytes(tile(px))).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 512 512"><image width="512" height="512" '
            f'xlink:href="data:image/png;base64,{data}"/></svg>\n')
big, small = svg(1024), svg(256)
(DIR / "pdfcraft.svg").write_text(big)
(DIR / "pdfcraft-small.svg").write_text(small)
(DIR / "hicolor/scalable/apps" / f"{APP_ID}.svg").write_text(big)
doc = ('<!-- PDF document icon (custom artwork). Embedded PNG; no fonts or external images. -->\n'
       + svg(256).replace('viewBox="0 0 512 512"', 'width="64" height="64" viewBox="0 0 512 512"', 1))
(DIR / "pdfcraft-document.svg").write_text(doc)

# Windows .ico (PNG-compressed, 16-256)
def write_ico(path):
    blobs = []
    for s in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        blobs.append((s, png_bytes(tile(s))))
    head = struct.pack("<HHH", 0, 1, len(blobs))
    entries, data, off = b"", b"", 6 + 16 * len(blobs)
    for s, b in blobs:
        entries += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), off)
        data += b; off += len(b)
    path.write_bytes(head + entries + data)
write_ico(DIR / "pdfcraft.ico")
write_ico(DIR / "pdfcraft-document.ico")

# macOS .icns (PNG entries) -- no iconutil needed
types = {16: b"icp4", 32: b"icp5", 64: b"icp6", 128: b"ic07", 256: b"ic08",
         512: b"ic09", 1024: b"ic10"}
chunks = b""
for s, t in types.items():
    p = png_bytes(tile(s, body_frac=824 / 1024))
    chunks += t + struct.pack(">I", len(p) + 8) + p
(DIR / "pdfcraft.icns").write_bytes(b"icns" + struct.pack(">I", len(chunks) + 8) + chunks)
print("icons written to", DIR)
