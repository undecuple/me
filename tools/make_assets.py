#!/usr/bin/env python3
"""Rebuild the repository's image assets from fixed inputs (standard library only, no network, no randomness).

    python3 tools/make_assets.py [OUTDIR]     writes banner.svg, divider.svg and social-preview.png (default: assets/)

A rerun gives the same bytes. The SVGs are written as text; the PNG is drawn by point sampling (no anti-aliasing) and
saved with zlib level 9 and no timestamp or other optional chunk.
"""
import os
import struct
import sys
import zlib

# The PNG bytes depend on the zlib implementation. The runtime below produced the committed file; another one is refused
# rather than silently writing different bytes. Add a version here only after a rerun gives the same bytes.
ZLIB_TESTED = ("1.3.2",)

BG, FRAME, FG, SH = "#101113", "#554a62", "#9f9e99", "#554a62"
ACCENT, MID, GLOW = "#997e95", "#997e95", "#e1ffe5"
CELL, ADV, X0, Y0 = 11, 66, 44, 46
WORD = ["#...#|#...#|#...#|#...#|.###.", "####.|#...#|#...#|#...#|#...#", "####.|#...#|#...#|#...#|####.",
        "#####|#....|####.|#....|#####", ".####|#....|#....|#....|.####", "#...#|#...#|#...#|#...#|.###.",
        "####.|#...#|####.|#....|#....", "#....|#....|#....|#....|#####", "#####|#....|####.|#....|#####"]  # "undecuple"


def cells():
    out = []
    for i, g in enumerate(WORD):
        for r, row in enumerate(g.split("|")):
            for c, ch in enumerate(row):
                if ch == "#":
                    out.append((X0 + i * ADV + c * CELL, Y0 + r * CELL))
    return out


def path(cs, dx=0, dy=0):
    return "".join(f"M{x + dx} {y + dy}h11v11h-11z" for x, y in cs)


DITHER = ('<pattern id="%s" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="#554a62"/>'
          '<rect x="2" y="2" width="2" height="2" fill="#554a62"/></pattern>')


def banner_svg():
    cs = cells()
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 671 158" width="1342" height="316" role="img" aria-labelledby="t">',
        '<title id="t">undecuple</title>',
        f'<rect width="671" height="158" fill="{BG}"/>',
        '<defs>' + DITHER % "dither" + '</defs>',
        f'<rect x="3" y="3" width="665" height="152" fill="none" stroke="{FRAME}" stroke-width="2"/>',
        f'<rect x="8" y="8" width="655" height="142" fill="none" stroke="{FRAME}" stroke-width="2"/>',
        f'<path d="{path(cs, 11, 11)}" fill="url(#dither)" shape-rendering="crispEdges"/>',
        f'<path d="{path(cs)}" fill="{FG}" shape-rendering="crispEdges"/>',
        '</svg>', ''])


def divider_svg():
    rows = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 16" width="1320" height="32" role="img" aria-label="divider">',
        f'<rect width="660" height="16" fill="{BG}"/>',
        '<defs>' + DITHER % "d" + '</defs>']
    for x in (6, 378):
        rows += [f'<rect x="{x}" y="4" width="276" height="2" fill="{FRAME}"/>',
                 f'<rect x="{x}" y="10" width="276" height="2" fill="{FRAME}"/>',
                 f'<rect x="{x}" y="6" width="276" height="4" fill="url(#d)"/>']
    for x, col, op in ((302, ACCENT, "0.25"), (310, ACCENT, "0.5"), (318, ACCENT, "0.75"), (326, GLOW, "1"),
                       (334, ACCENT, "0.75"), (342, ACCENT, "0.5"), (350, ACCENT, "0.25")):
        rows.append(f'<rect x="{x}" y="4" width="8" height="8" fill="{col}" fill-opacity="{op}"/>')
    rows += ['</svg>', '']
    return "\n".join(rows)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def preview_png(w=1280, h=640, s=1.6):
    """The banner on a w x h canvas, scale s, point-sampled."""
    px = bytearray(bytes(rgb(BG)) * (w * h))
    ox, oy = (w - 671 * s) / 2, (h - 158 * s) / 2

    def fill(x, y, rw, rh, col, pat=False):
        x1, x2 = round(ox + x * s), round(ox + (x + rw) * s)
        y1, y2 = round(oy + y * s), round(oy + (y + rh) * s)
        c = bytes(rgb(col))
        for Y in range(max(y1, 0), min(y2, h)):
            for X in range(max(x1, 0), min(x2, w)):
                if pat:
                    u, v = int((X + 0.5 - ox) / s), int((Y + 0.5 - oy) / s)
                    if (u % 4 // 2) != (v % 4 // 2):
                        continue
                px[(Y * w + X) * 3:(Y * w + X) * 3 + 3] = c

    for x, y, rw, rh in ((2, 2, 667, 2), (2, 153, 667, 2), (2, 2, 2, 153), (667, 2, 2, 153),
                         (7, 7, 657, 2), (7, 148, 657, 2), (7, 7, 2, 143), (662, 7, 2, 143)):
        fill(x, y, rw, rh, FRAME)
    cs = cells()
    for x, y in cs:
        fill(x + 11, y + 11, 11, 11, SH, pat=True)
    for x, y in cs:
        fill(x, y, 11, 11, FG)
    raw = b"".join(b"\x00" + bytes(px[Y * w * 3:(Y + 1) * w * 3]) for Y in range(h))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    if zlib.ZLIB_RUNTIME_VERSION not in ZLIB_TESTED:
        sys.exit(f"zlib {zlib.ZLIB_RUNTIME_VERSION} is not in the tested list {ZLIB_TESTED}: the PNG may differ")
    out = sys.argv[1] if len(sys.argv) > 1 else "assets"
    os.makedirs(out, exist_ok=True)
    for name, data in (("banner.svg", banner_svg().encode()), ("divider.svg", divider_svg().encode()),
                       ("social-preview.png", preview_png())):
        with open(os.path.join(out, name), "wb") as f:
            f.write(data)
        print(name, len(data))


if __name__ == "__main__":
    main()
