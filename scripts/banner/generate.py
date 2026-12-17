"""Generate the Dusted Codes GitHub profile banner (light and dark SVGs).

Text is converted to outlines so the SVGs render identically everywhere
(GitHub serves README images without access to web fonts).

Usage (from the repository root):

    python3 -m venv .venv
    .venv/bin/pip install -r scripts/banner/requirements.txt
    .venv/bin/python scripts/banner/generate.py [--fonts DIR] [--out PREFIX]

The fonts are the blog's own (Nunito Sans, Inconsolata), read from a checkout
of the dustedcodes/blog repository; by default a sibling of this repository.
Output is written to PREFIX-light.svg and PREFIX-dark.svg (default
profile/banner), which profile/README.md shows through a <picture> element.
"""
import argparse
import math
import random
import re
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO = Path(__file__).resolve().parents[2]

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--fonts", type=Path, default=REPO.parent / "blog" / "cdn" / "fonts",
                    help="directory with the blog's font files (default: ../blog/cdn/fonts)")
parser.add_argument("--out", default=str(REPO / "profile" / "banner"),
                    help="output path prefix (default: profile/banner)")
args = parser.parse_args()

# Font files as served by the blog's CDN (see blog/cmd/blog/css/input.tw.css).
NUNITO_SANS = "JOcT47xOQSVmWC2xcCBhlA.woff2"  # variable, upright
INCONSOLATA = "FU0bx3ip3fpZT7LM_ASHPA.woff"

W, H = 1280, 360

# Blog palette (cmd/blog/css/input.tw.css)
PAPER = "#f7f6f4"
ACCENT = "#cc7a3d"
INK1 = "#e3e0db"
INK2 = "#c5c3be"
INK3 = "#a8a6a2"
INK4 = "#8c8a87"
INK7 = "#3f3e3c"
INK8 = "#272726"

LOGO = (
    "M514.1 64.4c-1 1.7-4.2 7.6-7.1 13.1-2.9 5.5-7 13.1-9 17-2.1 3.8-8.1 15.5-13.5 26-5.4 10.4-12.8 24.8-16.5 32-3.7 7.1-11.6 22.4-17.5 34-5.9 11.5-13.1 25.5-16 31-2.9 5.5-9.4 18.1-14.5 28-5.1 9.9-10.1 19.5-11.2 21.2-1.1 1.8-1.6 3.3-1.3 3.3.4 0 .2.7-.5 1.5s-3.5 5.9-6.2 11.2c-2.8 5.4-8.8 17.2-13.5 26.3-12.7 24.5-22.1 42.6-31.3 60.5-17 33.1-20.4 39.2-26.4 48-6.3 9.2-16.9 20.8-24.2 26.3-5.6 4.3-17.9 9.9-23.4 10.7-24.5 3.8-52.2-8.8-65.9-29.9-25.2-38.6-7.1-86.8 37.5-100.2 7.4-2.3 25.6-2.5 32.9-.5 6.5 1.8 18.3 7.6 21.5 10.5 1.4 1.3 3.6 3.1 5 3.9l2.5 1.6 8.9-17.2c14.1-27.5 29.2-57 37.6-73.2 19.3-37.3 28.6-55.5 31.6-61.5l3.2-6.4-5.6-3.3c-24.8-14.1-50.5-24.3-72.7-28.8-4.4-.9-8.8-1.8-9.7-2-.9-.2-5.2-.7-9.5-1-4.3-.4-8.7-.9-9.8-1.1-3.1-.6-26.4-.6-31.5 0-2.5.3-7.4.8-11 1.1-3.6.3-7.2.7-8 1-1.6.5-5.6 1.2-11 2.1-11.1 1.7-36.3 9.5-52 15.9-17.4 7.2-42.9 21.8-53.9 31-27.2 22.5-38.9 36-56.8 65-3.8 6-12.9 24.3-17.1 34-6.7 15.5-12.5 36-15.8 55.5-1.8 10.8-2.6 48.1-1.2 58 12 85.9 58.2 152 133.3 190.2 27.8 14.2 55 22.2 86.5 25.5 13.7 1.4 56.9.7 59.8-1.1.4-.2 3-.7 5.7-1 8.4-1.2 28.1-6.5 38.8-10.5 31.5-11.8 56-27.5 79.2-50.6 12.7-12.7 16.9-17.2 22.5-24.5 1.9-2.5 4-5 4.6-5.7 2.6-2.7 17.5-25.5 23.1-35.3 3.3-5.8 11.3-20.9 17.8-33.5 6.5-12.7 14.7-28.6 18.4-35.5 3.6-6.9 6.6-12.7 6.6-13 .1-.3.9-2.1 1.9-4 9.6-18.2 13.7-26.2 22.6-43.5 13.5-26.4 26.6-51.8 35.5-69 4-7.7 13.7-26.6 21.5-42 7.9-15.4 17.1-33.4 20.5-40 16-30.9 38.7-75.7 38.3-75.9-.1-.2-9.3-4.9-20.3-10.6-11-5.7-23.6-12.2-28-14.5-16.5-8.7-64-33.2-93.2-48.1L516 61.2l-1.9 3.2z"
)


def load(path, **axes):
    f = TTFont(args.fonts / path)
    if "fvar" in f:
        f = instantiateVariableFont(f, axes)
    return f


def text_path(font, text, size, tracking=0.0):
    """Return (svg path d, advance width) for text at the origin, baseline y=0."""
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    s = size / upm
    pen = SVGPathPen(gs)
    x = 0.0
    for i, ch in enumerate(text):
        name = cmap[ord(ch)]
        g = gs[name]
        g.draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += g.width * s
        if i < len(text) - 1:
            x += tracking * size
    return pen.getCommands(), x


def fmt(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


display = load(NUNITO_SANS, wght=900, opsz=12)
display_semi = load(NUNITO_SANS, wght=700, opsz=12)
mono = load(INCONSOLATA)

parts = []
add = parts.append

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
    'role="img" aria-labelledby="t d">')
add('<title id="t">Dusted Codes</title>')
add('<desc id="d">Dusted Codes Limited: software engineering, cloud architecture and independent products. '
    'A line drawing of the London skyline sits beneath the Dusted Codes wordmark.</desc>')
add("<defs>")
add(f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
    f'<circle cx="11" cy="11" r="1.1" fill="{INK1}"/></pattern>')
add('<radialGradient id="fade" cx="50%" cy="42%" r="62%">'
    '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
    '<stop offset="0.55" stop-color="#fff" stop-opacity="0.35"/>'
    '<stop offset="1" stop-color="#fff" stop-opacity="1"/></radialGradient>')
add(f'<mask id="dotmask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>')
add(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>')
add("</defs>")

add('<g clip-path="url(#card)">')
add(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
add(f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#dotmask)"/>')

# --- Light London rain (a nod to the blog's banner) ---
rnd = random.Random(7)
rain = []
for _ in range(110):
    x = rnd.uniform(-40, W)
    y = rnd.uniform(-10, H - 40)
    ln = rnd.uniform(14, 30)
    if 210 < x < 1070 and 40 < y < 225:
        continue
    rain.append(f"M{fmt(x)} {fmt(y)}l{fmt(ln * 0.18)} {fmt(ln)}")
add(f'<path d="{"".join(rain)}" stroke="{INK1}" stroke-width="1.2" stroke-linecap="round" fill="none"/>')

# --- London skyline line drawing ---
GROUND = 318
sk = []  # strokes (ink-3)
fine = []  # fine detail (ink-2)

# Houses of Parliament (left)
x0, x1 = 40, 168
roof = GROUND - 34
sk.append(f"M{x0} {GROUND}V{roof}H{x1}V{GROUND}")
for x in range(x0 + 10, x1, 16):
    sk.append(f"M{x} {roof}v-10l3 -8l3 8v10")
for x in range(x0 + 6, x1 - 4, 8):
    fine.append(f"M{x} {roof + 8}v14")
# Victoria Tower
sk.append(f"M52 {roof}V214H80V{roof}M52 214l2 -12h24l2 12M58 202v-8m16 8v-8")
for y in range(224, roof, 12):
    fine.append(f"M58 {y}v6m8 -6v6m8 -6v6")
# Big Ben / Elizabeth Tower
bx = 192
sk.append(f"M{bx - 13} {GROUND}V176H{bx + 13}V{GROUND}")
sk.append(f"M{bx - 16} 176V146H{bx + 16}V176")
sk.append(f"M{bx - 13} 146V126H{bx + 13}V146")
sk.append(f"M{bx - 13} 126L{bx} 84L{bx + 13} 126M{bx} 84V70")
sk.append(f"M{bx - 9} 126V112M{bx + 9} 126V112")
add_circle = f'<circle cx="{bx}" cy="161" r="10" fill="none" stroke="{INK3}" stroke-width="1.6"/>'
fine.append(f"M{bx} 161V154M{bx} 161L{bx + 5} 163")
for y in range(186, GROUND - 6, 14):
    fine.append(f"M{bx - 7} {y}v8m7 -8v8m7 -8v8")
# Portcullis House-ish block & low buildings
sk.append(f"M205 {GROUND}V276H262V{GROUND}M262 {GROUND}V290H300V{GROUND}")
for x in range(212, 260, 10):
    fine.append(f"M{x} 284v12")
# St Paul's dome
dx = 330
sk.append(f"M300 {GROUND}V282H360V{GROUND}")
sk.append(f"M{dx - 22} 282V270H{dx + 22}V282")
sk.append(f"M{dx - 20} 270A20 22 0 0 1 {dx + 20} 270")
sk.append(f"M{dx} 248V236m-4 4h8")
fine.append(f"M{dx - 14} 270v-6m7 6v-10m7 10v-12m7 12v-10m7 10v-6")

# Westminster Bridge (centre, low so the wordmark breathes)
bx0, bx1 = 360, 920
deck = GROUND - 20
sk.append(f"M{bx0} {deck}H{bx1}")
fine.append(f"M{bx0} {deck - 6}H{bx1}")
for x in range(bx0 + 6, bx1 - 4, 8):
    fine.append(f"M{x} {deck - 6}v6")
span = (bx1 - bx0) / 7
for i in range(7):
    a = bx0 + i * span + 6
    b = a + span - 12
    sk.append(f"M{fmt(a)} {GROUND}Q{fmt((a + b) / 2)} {deck - 2} {fmt(b)} {GROUND}")
# Lamps on the bridge
for i in range(1, 7):
    x = bx0 + i * span
    fine.append(f"M{fmt(x)} {deck - 6}v-14m-3 0h6")

# City cluster & the Shard (right)
sk.append(f"M920 {GROUND}V262H952V{GROUND}")  # block
sk.append(f"M952 {GROUND}V228H978V{GROUND}")  # tower
sk.append(f"M978 {GROUND}V250Q990 236 1004 238V{GROUND}")  # walkie-talkie-ish
for y in range(236, GROUND, 10):
    fine.append(f"M958 {y}h14")
sx = 1056
sk.append(f"M1024 {GROUND}L{sx - 6} 112L{sx + 4} 98L{sx + 6} 116L1088 {GROUND}")
fine.append(f"M{sx - 2} 128L1040 {GROUND}M{sx + 2} 122L1070 {GROUND}")
for y in range(146, GROUND, 18):
    t = (y - 112) / (GROUND - 112)
    l = (sx - 6) + (1024 - (sx - 6)) * t
    r = (sx + 6) + (1088 - (sx + 6)) * t
    fine.append(f"M{fmt(l + 3)} {y}H{fmt(r - 3)}")
sk.append(f"M1088 {GROUND}V284H1110V{GROUND}")

# London Eye
ex, ey, er = 1178, 222, 70
eye = [f'<circle cx="{ex}" cy="{ey}" r="{er}" fill="none" stroke="{INK3}" stroke-width="1.6"/>',
       f'<circle cx="{ex}" cy="{ey}" r="{er - 6}" fill="none" stroke="{INK2}" stroke-width="1"/>',
       f'<circle cx="{ex}" cy="{ey}" r="5" fill="none" stroke="{INK3}" stroke-width="1.6"/>']
for i in range(24):
    a = 2 * math.pi * i / 24
    fine.append(f"M{fmt(ex + 5 * math.cos(a))} {fmt(ey + 5 * math.sin(a))}"
                f"L{fmt(ex + (er - 6) * math.cos(a))} {fmt(ey + (er - 6) * math.sin(a))}")
    cx, cy = ex + (er + 4) * math.cos(a), ey + (er + 4) * math.sin(a)
    eye.append(f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="3.2" ry="2.4" fill="{PAPER}" '
               f'stroke="{INK3}" stroke-width="1.2"/>')
sk.append(f"M{ex} {ey}L{ex - 34} {GROUND}M{ex} {ey}L{ex + 34} {GROUND}")
sk.append(f"M1236 {GROUND}V270H1262V{GROUND}")

# Ground and river
sk.append(f"M0 {GROUND}H{W}")
river = []
rnd = random.Random(3)
for row, y in enumerate(range(GROUND + 10, H, 10)):
    x = rnd.uniform(-60, 0)
    while x < W:
        ln = rnd.uniform(18, 70)
        river.append(f"M{fmt(x)} {y}h{fmt(ln)}")
        x += ln + rnd.uniform(20, 90)

add(f'<path d="{"".join(river)}" stroke="{INK1}" stroke-width="1.4" stroke-linecap="round" fill="none"/>')
add(f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">')
add(f'<path d="{"".join(fine)}" stroke="{INK2}" stroke-width="1"/>')
add(f'<path d="{"".join(sk)}" stroke="{INK3}" stroke-width="1.6"/>')
add(add_circle)
add("".join(eye))
add("</g>")

# --- Wordmark: DUSTED [logo] CODES ---
SIZE = 78
d_dusted, w_dusted = text_path(display, "DUSTED", SIZE, 0.01)
d_codes, w_codes = text_path(display, "CODES", SIZE, 0.01)
LOGO_W = 112  # rendered size of the 700x700 logo box
logo_s = LOGO_W / 700
gap = 4
total = w_dusted + gap + LOGO_W + gap + w_codes
left = (W - total) / 2
BASE = 134
add(f'<path transform="translate({fmt(left)} {BASE})" d="{d_dusted}" fill="{INK7}"/>')
lx = left + w_dusted + gap
# Logo vertically centred on the cap height (Nunito Sans caps ~ 0.705 em)
cap = 0.705 * SIZE
ly = BASE - cap / 2 - LOGO_W * 358 / 700 - 3
add(f'<path transform="translate({fmt(lx)} {fmt(ly)}) scale({logo_s:.5f})" d="{LOGO}" fill="{INK8}"/>')
add(f'<path transform="translate({fmt(lx + LOGO_W + gap)} {BASE})" d="{d_codes}" fill="{INK7}"/>')

# --- Tagline ---
TAG = 17
items = ["SOFTWARE ENGINEERING", "CLOUD ARCHITECTURE", "INDEPENDENT PRODUCTS"]
paths = [text_path(display_semi, s, TAG, 0.1) for s in items]
sep = 34
tw = sum(w for _, w in paths) + sep * (len(items) - 1)
x = (W - tw) / 2
TY = 184
for i, (d, w) in enumerate(paths):
    add(f'<path transform="translate({fmt(x)} {TY})" d="{d}" fill="{INK4}"/>')
    x += w
    if i < len(items) - 1:
        add(f'<circle cx="{fmt(x + sep / 2)}" cy="{TY - TAG * 0.36:.1f}" r="3" fill="{ACCENT}"/>')
        x += sep

# Accent rule
add(f'<rect x="{W / 2 - 28}" y="{TY + 22}" width="56" height="3" rx="1.5" fill="{ACCENT}"/>')

# --- Small mono signature ---
d_url, w_url = text_path(mono, "> dusted.codes", 16)
add(f'<path transform="translate(28 36)" d="{d_url}" fill="{INK3}"/>')
d_uk, w_uk = text_path(mono, "est. UK", 16)
add(f'<path transform="translate({fmt(W - 28 - w_uk)} 36)" d="{d_uk}" fill="{INK3}"/>')

add("</g>")
add("</svg>")

light = "\n".join(parts) + "\n"

# Dark variant: the blog's ink scale flipped, accent unchanged.
DARK = {
    PAPER: "#161615",  # card background
    INK1: "#262625",   # dots, rain, river
    INK2: "#454442",   # fine skyline detail
    INK3: "#6b6a67",   # skyline strokes, mono text
    INK4: "#a8a6a2",   # tagline
    INK7: "#ebe9e6",   # wordmark
    INK8: "#f7f6f4",   # logo
}
dark = re.sub("|".join(map(re.escape, DARK)), lambda m: DARK[m.group(0)], light)

base = args.out.removesuffix(".svg")
Path(base).parent.mkdir(parents=True, exist_ok=True)
for name, content in ((base + "-light.svg", light), (base + "-dark.svg", dark)):
    with open(name, "w") as fh:
        fh.write(content)
    print("wrote", name)
