# ruff: noqa: E501  (SVG drawing strings read better on one line)
"""Draw the Purpose of Life logo and every icon and splash screen made from it.

The mark is a mihrab niche with a lamp hanging in it, from the Light Verse (An-Nur 24:35):
"the example of His light is like a niche within which is a lamp ... as if it were a pearly
star, lit from the oil of a blessed olive tree". The lamp is two squares, as on the Mushaf's
hizb marks, and two olive leaves rise from the sill under it.

    python scripts/make_logo.py

Writes app/icon.svg (the browser tab), mobile/assets/* (the sources `npm run icons` reads)
and every Android launcher icon and splash screen under mobile/android/app/src/main/res.
Needs Playwright with Chromium (pip install playwright; playwright install chromium).
"""
from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "mobile" / "android" / "app" / "src" / "main" / "res"
ASSETS = ROOT / "mobile" / "assets"
FONT = ROOT / "app" / "fonts" / "figtree-latin-500-normal.woff2"

GOLD, LAMP = "#dcc797", "#f6ecd2"          # the app's night gold and dawn light
TOP, MID, LOW = "#3a4133", "#232820", "#13160f"   # olive night, top to bottom
DENSITIES = {"ldpi": 36, "mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def mark(gold=GOLD, lamp=LAMP, glow=True, leaves=True, sw=3.2, idp="m") -> str:
    """The mark inside a 100 x 100 box, as SVG elements."""
    s = []
    if glow:  # the lamp's light, kept inside the niche
        s.append(
            f'<defs><radialGradient id="{idp}g" cx="50" cy="55" r="30" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{lamp}" stop-opacity=".55"/>'
            f'<stop offset=".45" stop-color="{lamp}" stop-opacity=".16"/>'
            f'<stop offset="1" stop-color="{lamp}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="{idp}c"><path d="M25 84V47C25 33 35 23 50 13.5 65 23 75 33 75 47V84Z"/></clipPath></defs>'
            f'<rect width="100" height="100" fill="url(#{idp}g)" clip-path="url(#{idp}c)"/>')
    s.append(f'<path d="M25 84V47C25 33 35 23 50 13.5 65 23 75 33 75 47V84" fill="none" stroke="{gold}" '
             f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')
    s.append(f'<path d="M50 22V40" stroke="{gold}" stroke-width="{sw * 0.45:.2f}" stroke-linecap="round"/>')
    s.append(f'<rect x="41.5" y="44.5" width="17" height="17" fill="{lamp}"/>'
             f'<rect x="41.5" y="44.5" width="17" height="17" fill="{lamp}" transform="rotate(45 50 53)"/>')
    s.append(f'<path d="M17 84H83" stroke="{gold}" stroke-width="{sw}" stroke-linecap="round"/>')
    if leaves:
        s.append(f'<path d="M50 82C46.5 76.5 41 73.2 35 73 38 78.5 43.5 81.5 50 82Z" fill="{gold}"/>'
                 f'<path d="M50 82C53.5 76.5 59 73.2 65 73 62 78.5 56.5 81.5 50 82Z" fill="{gold}"/>')
    return "".join(s)


def background(w: int, h: int, idp="b") -> str:
    """Olive night with the dawn glow, as SVG elements filling w x h."""
    r = max(w, h) * 0.55
    return (f'<defs><linearGradient id="{idp}l" x1="0" y1="0" x2=".35" y2="1">'
            f'<stop offset="0" stop-color="{TOP}"/><stop offset=".55" stop-color="{MID}"/><stop offset="1" stop-color="{LOW}"/></linearGradient>'
            f'<radialGradient id="{idp}r" cx="{w / 2}" cy="{h * 0.42}" r="{r}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="#f3e6c4" stop-opacity=".22"/><stop offset="1" stop-color="#f3e6c4" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#{idp}l)"/><rect width="{w}" height="{h}" fill="url(#{idp}r)"/>')


def placed(size: float, x: float, y: float, **kw) -> str:
    """The mark scaled to `size` with its top-left corner at x, y."""
    return f'<g transform="translate({x} {y}) scale({size / 100})">{mark(**kw)}</g>'


def svg(w, h, body, sized=True) -> str:
    size = f' width="{w}" height="{h}"' if sized else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"{size}>{body}</svg>'


def icon_svg(n=1024, shape=None, sized=True) -> str:
    """The whole icon: background and mark. shape: None (square), 'round' or 'rounded'."""
    clip = ""
    if shape == "round":
        clip = f'<clipPath id="k"><circle cx="{n / 2}" cy="{n / 2}" r="{n / 2}"/></clipPath>'
    elif shape == "rounded":
        clip = f'<clipPath id="k"><rect width="{n}" height="{n}" rx="{n * 0.22}"/></clipPath>'
    m = n * 0.74
    body = background(n, n) + placed(m, (n - m) / 2, (n - m) / 2 + n * 0.01)
    if clip:
        body = f'<defs>{clip}</defs><g clip-path="url(#k)">{body}</g>'
    return svg(n, n, body, sized)


def splash_html(w, h) -> str:
    font = base64.b64encode(FONT.read_bytes()).decode()
    m = min(w, h) * 0.34
    fs = max(12, min(w, h) * 0.05)
    gap = m * 0.12
    top = (h - m - gap - fs * 1.2) / 2
    word = (f'<div style="position:absolute;left:0;right:0;top:{top + m + gap}px;text-align:center;'
            f'font:500 {fs}px Figtree;letter-spacing:.01em;color:#f2ede2">Purpose of Life</div>')
    return (f'<html><head><style>@font-face{{font-family:Figtree;src:url(data:font/woff2;base64,{font})}}'
            f'body{{margin:0}}</style></head><body><div style="position:relative;width:{w}px;height:{h}px">'
            f'{svg(w, h, background(w, h) + placed(m, (w - m) / 2, top))}{word}</div></body></html>')


def small(im: Image.Image) -> Image.Image:
    """256 colours with dithering: the gradient stays smooth and the file is a quarter of the size."""
    return im.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.FLOYDSTEINBERG)


def main() -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        def shot(html: str, w: int, h: int, alpha=False) -> Image.Image:
            page.set_viewport_size({"width": w, "height": h})
            page.set_content(f'<html><body style="margin:0;background:transparent">{html}</body></html>'
                             if not html.startswith("<html") else html)
            page.evaluate("document.fonts.ready.then(() => 1)")
            png = page.screenshot(omit_background=alpha, clip={"x": 0, "y": 0, "width": w, "height": h})
            return Image.open(io.BytesIO(png)).convert("RGBA" if alpha else "RGB")

        # Sources (also what `npm run icons` reads)
        ASSETS.mkdir(parents=True, exist_ok=True)
        (ASSETS / "logo.svg").write_text(svg(100, 100, mark()), encoding="utf-8")
        shot(icon_svg(1024), 1024, 1024).save(ASSETS / "icon-only.png")
        shot(svg(1024, 1024, background(1024, 1024)), 1024, 1024).save(ASSETS / "icon-background.png")
        fg = 1024 * 0.74
        shot(svg(1024, 1024, placed(fg, (1024 - fg) / 2, (1024 - fg) / 2 + 10)), 1024, 1024, alpha=True).save(ASSETS / "icon-foreground.png")
        big = small(shot(splash_html(2732, 2732), 2732, 2732))
        big.save(ASSETS / "splash.png", optimize=True)
        big.save(ASSETS / "splash-dark.png", optimize=True)

        # Android launcher icons. The adaptive icon insets each layer by 16.7%, so a layer's
        # picture is the part the launcher shows; the mark stays inside its safe circle.
        hi = {name: shot(icon_svg(768, shape), 768, 768, alpha=True)
              for name, shape in (("ic_launcher", "rounded"), ("ic_launcher_round", "round"))}
        hi["ic_launcher_background"] = shot(svg(768, 768, background(768, 768)), 768, 768)
        f = 768 * 0.74
        hi["ic_launcher_foreground"] = shot(svg(768, 768, placed(f, (768 - f) / 2, (768 - f) / 2 + 8)), 768, 768, alpha=True)
        for dpi, n in DENSITIES.items():
            for name, im in hi.items():
                im.resize((n, n), Image.LANCZOS).save(RES / f"mipmap-{dpi}" / f"{name}.png")

        # Splash screens, each drawn at its own size so nothing is stretched
        for folder in sorted(RES.glob("drawable*")):
            target = folder / "splash.png"
            if target.exists():
                w, h = Image.open(target).size
                small(shot(splash_html(w, h), w, h)).save(target, optimize=True)

        # The browser tab
        (ROOT / "app" / "icon.svg").write_text(icon_svg(64, "rounded", sized=False), encoding="utf-8")
        browser.close()
    print("Logo, launcher icons and splash screens written.")


if __name__ == "__main__":
    main()
