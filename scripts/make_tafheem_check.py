"""Make a page for checking the typed Tafheem text against the scan, line by line.

Usage:  python scripts/make_tafheem_check.py
Opens nothing by itself: double-click "Tafheem Al-Fatihah check.html" afterwards.
Each printed line of the book is shown as a picture, with the typed line right under it.
"""

import base64
import html
import io
from pathlib import Path

import numpy as np
import pymupdf

from pol.tafheem import LEFT, PDF, RIGHT, load_segments, load_transcript

OUT = Path("Tafheem Al-Fatihah check.html")
FONT = Path("app/fonts/noto-nastaliq-urdu-arabic-400-normal.woff2")


def line_cuts(profile: np.ndarray, n: int) -> list[int]:
    """Split a block of text into n printed lines at the emptiest rows."""
    sm = np.convolve(profile, np.ones(5) / 5, mode="same")
    cuts, h = [0], len(sm)
    for k in range(1, n):
        pitch = (h - cuts[-1]) / (n - k + 1)
        lo, hi = int(cuts[-1] + 0.55 * pitch), int(min(h - 1, cuts[-1] + 1.45 * pitch))
        target = cuts[-1] + pitch
        cuts.append(min(range(lo, max(lo + 1, hi)), key=lambda y: (sm[y], abs(y - target))))
    return cuts + [h]


def lines_per_segment(heights: list[float], total: int) -> list[int]:
    raw = [total * h / sum(heights) for h in heights]
    counts = [max(1, round(r)) for r in raw]
    while sum(counts) != total:  # fix rounding so the counts add up
        i = int(np.argmax([r - c for r, c in zip(raw, counts, strict=True)]))
        if sum(counts) > total:
            i = int(np.argmin([r - c for r, c in zip(raw, counts, strict=True)]))
        counts[i] += 1 if sum(counts) < total else -1
    return counts


def png_b64(a: np.ndarray) -> str:
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, format="PNG", optimize=False)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> None:
    doc = pymupdf.open(str(PDF))
    segments = load_segments()
    pieces = load_transcript()
    font = base64.b64encode(FONT.read_bytes()).decode("ascii")
    out = [f"""<!DOCTYPE html><html lang="ur"><head><meta charset="utf-8">
<title>Tafheem ul Quran: Al-Fatihah, check the typed text</title>
<style>
@font-face{{font-family:N;src:url(data:font/woff2;base64,{font}) format("woff2")}}
body{{font:15px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1100px;padding:16px;color:#14211f}}
h1{{font-size:22px}} h2{{font-size:18px;margin:28px 0 6px;color:#0d4a45}}
.how{{background:#fbf1dc;border-radius:10px;padding:10px 14px}}
.row{{display:grid;grid-template-columns:44px 1fr;gap:8px;
border-top:1px solid #e3e8e6;padding:6px 0}}
.n{{font-weight:700;color:#8a5d0b;text-align:center;padding-top:6px}}
.row img{{width:100%;display:block}}
.t{{font-family:N,serif;direction:rtl;text-align:right;font-size:22px;line-height:2.1;background:#f4f7f6;
padding:0 10px;border-radius:6px}}
.para{{height:8px;opacity:.5;
background:repeating-linear-gradient(90deg,#d4a24a 0 8px,transparent 8px 14px)}}
</style></head><body>
<h1>Tafheem ul Quran, Al-Fatihah: check the typed text</h1>
<p class="how">For every line: the grey box under the picture must say exactly what the picture
says. If a word is wrong, fix it in <b>data/raw/tafheem/fatihah_text.txt</b>
(or tell Claude: piece + line
number + the right word). When a whole piece is right, write your name and the date after
<b>checked:</b> in that piece's [ ] line. Optional zer/zabar/pesh marks were left out on purpose.
A dashed line means a new paragraph.</p>"""]
    total = 0
    for p in pieces:
        segs = [s for s in segments if s.part == p.part]
        heights = [s.bottom - s.top for s in segs]
        counts = lines_per_segment(heights, len(p.printed_lines))
        status = f"checked by {html.escape(p.checked)}" if p.checked else "not checked yet"
        out.append(f"<h2>{p.part} · {p.target} · page {p.pages} · on: "
                   f"<span style='font-family:N'>{html.escape(p.on)}</span> · {status}</h2>")
        typed = iter(p.lines)
        n = 0
        for seg, count in zip(segs, counts, strict=True):
            page = doc[seg.pdf_page - 1]
            w, h = page.rect.width, page.rect.height
            clip = pymupdf.Rect(LEFT * w, seg.top * h, RIGHT * w, seg.bottom * h)
            pix = page.get_pixmap(dpi=150, clip=clip, colorspace=pymupdf.csGRAY)
            a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
            ink = (a[:, int(0.02 * pix.width):int(0.98 * pix.width)] < 140).sum(axis=1)
            rows = np.flatnonzero(ink > 3)  # trim empty space around the text
            top, bottom = max(0, rows[0] - 6), min(len(ink), rows[-1] + 7)
            a, ink = a[top:bottom], ink[top:bottom]
            cuts = line_cuts(ink, count)
            for y0, y1 in zip(cuts, cuts[1:], strict=False):
                text = next(typed)
                while text == "":
                    out.append("<div class='para'></div>")
                    text = next(typed)
                n += 1
                out.append(f"<div class='row'><div class='n'>{n}</div><div>"
                           f"<img alt='printed line {n}' src='data:image/png;base64,"
                           f"{png_b64(a[max(0, y0 - 4):y1 + 4])}'>"
                           f"<div class='t'>{html.escape(text)}</div></div></div>")
        total += n
    out.append("</body></html>")
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUT}: {len(pieces)} pieces, {total} lines. Open it in a browser.")


if __name__ == "__main__":
    main()
