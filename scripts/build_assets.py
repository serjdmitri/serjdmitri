#!/usr/bin/env python3
"""Generates the pixel-art SVG assets used by README.md.

Everything is drawn as <path> rectangles from a bitmap font (GNU Unifont), so the
SVGs render the same on GitHub without any web fonts. Run from anywhere:

    python3 scripts/build_assets.py

Requires Pillow and the Unifont OpenType file (fonts-unifont on Debian/Ubuntu).
"""
import base64
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets")
FONT_PATH = os.environ.get("UNIFONT", "/usr/share/fonts/opentype/unifont/unifont.otf")

# Palette
WALL, WALL_STRIPE = "#1a2038", "#171d33"
INK, INK_DIM = "#e8edff", "#8fa0c8"
GREEN, GREEN_DIM, GREEN_BRIGHT = "#5eea8a", "#3fbf6a", "#d6ffe2"
BLUE, BLUE_LIGHT, BLUE_DEEP = "#3f9bf0", "#7fd4ff", "#1d6fd1"
CARD, CARD_EDGE, DOTS = "#10162b", "#1e2745", "#232c4a"

_font = ImageFont.truetype(FONT_PATH, 16)
_glyphs = {}


def glyph_runs(ch):
    """Horizontal runs (y, x, length) of lit pixels for one 8x16 Unifont glyph."""
    if ch not in _glyphs:
        im = Image.new("1", (16, 16), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((0, 0), ch, font=_font, fill=1)
        runs = []
        for y in range(16):
            x = 0
            while x < 16:
                if im.getpixel((x, y)):
                    x0 = x
                    while x < 16 and im.getpixel((x, y)):
                        x += 1
                    runs.append((y, x0, x - x0))
                else:
                    x += 1
        _glyphs[ch] = runs
    return _glyphs[ch]


def n(v):
    return f"{v:g}"


class Layer:
    """Collects rectangles per colour and emits one merged <path> per colour."""

    def __init__(self):
        self.rects = {}

    def rect(self, x, y, w, h, c):
        self.rects.setdefault(c, []).append((x, y, w, h))

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            for gy, gx, ln in glyph_runs(ch):
                self.rect(cx + gx * scale, y + gy * scale, ln * scale, scale, c)
            cx += 8 * scale
        return cx

    def disc(self, cx, cy, r, u, c, inner=None, keep=None):
        k = int(r / u) + 2
        for gy in range(-k, k):
            for gx in range(-k, k):
                d = math.hypot(gx + 0.5, gy + 0.5)
                if d <= r / u and (inner is None or d > inner / u):
                    if keep and not keep(math.atan2(gy + 0.5, gx + 0.5)):
                        continue
                    self.rect(cx + gx * u, cy + gy * u, u, u, c)

    def svg(self, extra=""):
        out = []
        for c, rs in self.rects.items():
            rs = sorted(rs, key=lambda r: (r[1], r[3], r[0]))
            merged = []
            for r in rs:
                if merged:
                    p = merged[-1]
                    if p[1] == r[1] and p[3] == r[3] and abs(p[0] + p[2] - r[0]) < 1e-6:
                        merged[-1] = (p[0], p[1], p[2] + r[2], p[3])
                        continue
                merged.append(r)
            d = "".join(f"M{n(x)} {n(y)}h{n(w)}v{n(h)}h-{n(w)}z" for x, y, w, h in merged)
            out.append(f'<path fill="{c}" d="{d}"{extra}/>')
        return "".join(out)


def notched(L, x, y, w, h, c, cut=8):
    """Rectangle with pixel-notched corners."""
    L.rect(x + cut, y, w - 2 * cut, h, c)
    L.rect(x, y + cut, w, h - 2 * cut, c)


def write(name, body, w, h, title, desc, css="", defs=""):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-labelledby="t d" shape-rendering="crispEdges">'
        f'<title id="t">{title}</title><desc id="d">{desc}</desc>'
        f"<defs>{defs}<style>{css}</style></defs>{body}</svg>"
    )
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        f.write(svg)
    print(f"{name}: {len(svg) / 1024:.1f} KB")


REDUCE = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
BLINK = ".blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"

# --------------------------------------------------------------------------- header


def build_header():
    W, H = 960, 480
    bg = Layer()
    bg.rect(0, 0, W, H, WALL)
    for x in range(0, W, 64):
        bg.rect(x, 0, 8, 380, WALL_STRIPE)

    # floor
    bg.rect(0, 380, W, 100, "#5a3a26")
    bg.rect(0, 380, W, 8, "#7b5233")
    for y in (412, 444):
        bg.rect(0, y, W, 4, "#46301f")
    for i, y in enumerate((388, 416, 448)):
        for x in range(((i * 56) % 120), W, 120):
            bg.rect(x, y, 4, 24 if y != 448 else 32, "#46301f")

    # window
    bg.rect(52, 264, 216, 16, "#6b4630")
    bg.rect(52, 264, 216, 4, "#8a5a38")
    bg.rect(64, 48, 192, 216, "#2b3560")
    for px in (72, 164):
        for py in (56, 160):
            bg.rect(px, py, 84, 96, "#3aa0f0")
            bg.rect(px + 8, py + 8, 20, 8, "#6cc0ff")
            bg.rect(px + 8, py + 16, 8, 8, "#6cc0ff")
    bg.disc(212, 96, 18, 4, "#ffd84d")
    cloud = Layer()
    for r in [(196, 100, 44, 12), (204, 92, 28, 8), (212, 84, 12, 8), (220, 100, 28, 12)]:
        cloud.rect(*r, "#f4f7fb")
    cloud.rect(196, 108, 44, 4, "#d3dcea")

    # plant
    plant = Layer()
    plant.rect(124, 292, 8, 44, "#2a8f48")
    for r, c in [
        ((124, 280, 8, 12), "#5cd47a"), ((104, 296, 24, 8), "#2fbf5a"), ((132, 296, 24, 8), "#2fbf5a"),
        ((96, 312, 32, 8), "#5cd47a"), ((132, 312, 32, 8), "#5cd47a"), ((104, 304, 8, 8), "#2a8f48"),
        ((148, 304, 8, 8), "#2a8f48"),
    ]:
        plant.rect(*r, c)
    plant.rect(100, 332, 56, 12, "#c9744a")
    plant.rect(108, 344, 40, 36, "#b5603b")
    plant.rect(108, 368, 40, 12, "#97502f")

    # floor lamp
    lamp = Layer()
    lamp.rect(274, 196, 8, 176, "#2f3a66")
    lamp.rect(252, 372, 52, 8, "#2a3358")
    lamp.rect(252, 152, 60, 16, "#ffd54a")
    lamp.rect(252, 152, 60, 4, "#fff0a0")
    for r in [(260, 168, 44, 8), (268, 176, 28, 8), (276, 184, 12, 8)]:
        lamp.rect(*r, "#2a3358")

    # desk, chair, mug
    desk = Layer()
    desk.rect(448, 340, 64, 12, "#232b4a")
    desk.rect(474, 352, 12, 20, "#232b4a")
    desk.rect(440, 372, 80, 8, "#232b4a")
    desk.rect(316, 324, 16, 56, "#6b4630")
    desk.rect(628, 324, 16, 56, "#6b4630")
    desk.rect(300, 300, 360, 16, "#8a5a34")
    desk.rect(300, 300, 360, 4, "#a87244")
    desk.rect(300, 316, 360, 8, "#5e3b21")
    desk.rect(612, 276, 24, 24, "#e9eef7")
    desk.rect(612, 292, 24, 8, "#c5cedd")
    for r in [(636, 282, 8, 4), (640, 286, 4, 8), (636, 294, 8, 4)]:
        desk.rect(*r, "#e9eef7")
    desk.rect(432, 292, 96, 8, "#232a46")
    desk.rect(472, 280, 16, 12, "#232a46")

    # sign
    sign = Layer()
    sign.rect(300, 0, 4, 26, "#8a7a58")
    sign.rect(656, 0, 4, 26, "#8a7a58")
    sign.rect(268, 26, 424, 56, "#0f1428")
    sign.rect(272, 30, 416, 48, "#f1e6c8")
    sign.rect(272, 74, 416, 4, "#d8c9a2")
    sign.text(300, 28, "SERGEY DMITRIEV", 3, "#1a1f38")

    # clock-style badge
    badge = Layer()
    badge.disc(880, 72, 32, 4, "#f1e6c8")
    badge.text(868, 52, ">", 3, "#1a1f38")

    # shelves
    shelf = Layer()
    shelf.rect(728, 200, 208, 12, "#6b4630")
    shelf.rect(728, 200, 208, 4, "#8a5a38")
    shelf.rect(728, 292, 208, 12, "#6b4630")
    shelf.rect(728, 292, 208, 4, "#8a5a38")
    x = 752
    for w, h, c, band in [
        (24, 64, "#f2c744", "#c79a1e"), (20, 52, "#e04a3b", "#a8321f"), (16, 60, "#3f7fd6", "#2a5fa8"),
        (12, 48, "#e8672a", "#b84a14"), (20, 56, "#3b6fb0", "#274f84"), (16, 44, "#4fbf7a", "#2f8f55"),
    ]:
        shelf.rect(x, 200 - h, w, h, c)
        shelf.rect(x, 200 - h + 8, w, 4, band)
        shelf.rect(x, 200 - 12, w, 4, band)
        x += w + 4
    dev = Layer()
    dev.rect(764, 248, 64, 44, "#2b3252")
    dev.rect(770, 254, 52, 32, "#06182e")
    dev.rect(764, 288, 64, 4, "#20284a")
    devring = Layer()
    devring.disc(796, 270, 12, 4, BLUE, inner=6)
    devring.disc(796, 270, 4, 4, "#bfeaff")

    # cat + z
    cat = Layer()
    cat.rect(772, 356, 88, 24, "#e8a33d")
    cat.rect(772, 372, 88, 8, "#c77f1f")
    for sx in (796, 820, 844):
        cat.rect(sx, 356, 4, 12, "#c77f1f")
    cat.rect(748, 352, 32, 28, "#e8a33d")
    cat.rect(748, 344, 8, 8, "#e8a33d")
    cat.rect(768, 344, 8, 8, "#e8a33d")
    cat.rect(748, 372, 32, 8, "#c77f1f")
    cat.rect(754, 362, 12, 4, "#3a2412")
    cat.rect(860, 368, 40, 8, "#e8a33d")
    cat.rect(892, 360, 8, 12, "#e8a33d")
    cat.rect(892, 360, 8, 4, "#c77f1f")
    zz = Layer()
    zz.text(776, 312, "z", 2, "#7f8fc0")
    zz.text(800, 288, "Z", 2, "#7f8fc0")

    # ---- monitor
    SX, SY, SW, SH = 372, 116, 216, 148
    mon = Layer()
    mon.rect(356, 100, 248, 184, "#0e1326")
    mon.rect(360, 104, 240, 176, "#2b3252")
    mon.rect(360, 104, 240, 4, "#3c4570")
    mon.rect(368, 112, 224, 160, "#0b0f1f")
    mon.rect(476, 274, 8, 4, GREEN)

    term_bg = Layer()
    term_bg.rect(SX, SY, SW, SH, "#0a1020")
    lines = [
        "jarvis: Sync from the working copy", "jarvis: Initial public release",
        "CarComms: Merge pull request #1 from", "CarComms: README: label equal-prio",
        "$ git log --oneline", "jarvis: Live camera help desk fe",
    ]
    scroll = Layer()
    for i in range(18):
        s = lines[i % len(lines)][:25]
        c = GREEN_BRIGHT if s.startswith("$") else GREEN
        scroll.text(SX + 8, SY + 4 + 16 * i, s, 1, c)
    prompt = Layer()
    prompt.text(SX + 8, SY + SH - 20, "$", 1, GREEN_BRIGHT)
    cursor = Layer()
    cursor.rect(SX + 24, SY + SH - 16, 8, 10, GREEN)

    # ---- JARVIS screen
    cx, cy = SX + SW // 2, 196
    jv = Layer()
    jv.rect(SX, SY, SW, SH, "#04122a")
    for gx in range(SX + 12, SX + SW, 24):
        jv.rect(gx, SY, 1, SH, "#0a2548")
    for gy in range(SY + 12, SY + SH, 24):
        jv.rect(SX, gy, SW, 1, "#0a2548")
    jv.text(SX + 12, SY + 2, "J.A.R.V.I.S.", 2, BLUE_LIGHT)
    jv.rect(SX + 8, SY + 38, SW - 16, 2, "#12447e")
    jv.disc(cx, cy, 40, 4, BLUE_DEEP, inner=36)
    jv.disc(cx, cy, 20, 4, "#2a8fe8", inner=16)
    for i, (lab, wd) in enumerate([("SYS", 24), ("NET", 16), ("MEM", 20)]):
        y = 166 + i * 26
        jv.text(SX + 8, y - 4, lab, 1, BLUE_LIGHT)
        jv.rect(SX + 8, y + 14, 36, 4, "#12447e")
        jv.rect(SX + 8, y + 14, wd, 4, BLUE)
    for i, (lab, wd) in enumerate([("A.I", 28), ("CAM", 32), ("VOX", 12)]):
        y = 166 + i * 26
        jv.text(SX + SW - 8 - 24, y - 4, lab, 1, BLUE_LIGHT)
        jv.rect(SX + SW - 8 - 36, y + 14, 36, 4, "#12447e")
        jv.rect(SX + SW - 8 - 36, y + 14, wd, 4, BLUE)
    jv.text(SX + 36, SY + SH - 20, "ALL SYSTEMS ONLINE", 1, BLUE_LIGHT)
    jv.rect(SX + 8, SY + SH - 14, 4, 4, "#5eea8a")
    ring = Layer()
    ring.disc(cx, cy, 28, 4, BLUE, inner=24, keep=lambda a: int((a + math.pi) / (math.pi / 4)) % 2 == 0)
    core = Layer()
    core.disc(cx, cy, 12, 4, "#bfeaff")
    core.disc(cx, cy, 8, 4, "#ffffff")

    css = (
        ".scroll{animation:scroll 6s steps(6) infinite}@keyframes scroll{to{transform:translateY(-96px)}}"
        ".jv{opacity:0;animation:jv 18s linear infinite}"
        "@keyframes jv{0%,66.6%{opacity:0}67.8%,82.2%{opacity:1}83.4%,100%{opacity:0}}"
        ".flash{opacity:0;animation:flash 18s linear infinite}"
        "@keyframes flash{0%,66.6%{opacity:0}66.9%{opacity:.5}67.6%{opacity:0}82.6%{opacity:0}83%{opacity:.4}83.7%,100%{opacity:0}}"
        ".spin{transform-origin:CXpx CYpx;animation:spin 4s steps(8) infinite}"
        "@keyframes spin{to{transform:rotate(360deg)}}"
        ".pulse{animation:pulse 2s steps(2) infinite}@keyframes pulse{50%{opacity:.45}}"
        ".pulse2{animation:pulse2 2s steps(2) infinite}@keyframes pulse2{50%{opacity:.75}}"
        ".cloud{animation:drift 8s steps(4) infinite alternate}@keyframes drift{to{transform:translateX(-8px)}}"
        ".zz{animation:zz 3s steps(6) infinite}"
        "@keyframes zz{0%{opacity:0;transform:translateY(0)}25%{opacity:1}100%{opacity:0;transform:translateY(-16px)}}"
    ).replace("CX", str(cx)).replace("CY", str(cy)) + BLINK + REDUCE
    defs = (
        f'<clipPath id="scr"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}"/></clipPath>'
        f'<clipPath id="scroll-area"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH - 24}"/></clipPath>'
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000"/></pattern>'
        '<radialGradient id="gb"><stop stop-color="#2f9bff" stop-opacity=".45"/><stop offset="1" stop-color="#2f9bff" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gg"><stop stop-color="#5eea8a" stop-opacity=".14"/><stop offset="1" stop-color="#5eea8a" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gl"><stop stop-color="#ffd54a" stop-opacity=".10"/><stop offset="1" stop-color="#ffd54a" stop-opacity="0"/></radialGradient>'
    )
    body = (
        bg.svg()
        + f'<ellipse cx="282" cy="260" rx="150" ry="150" fill="url(#gl)"/>'
        + f'<ellipse cx="480" cy="190" rx="260" ry="190" fill="url(#gg)"/>'
        + f'<ellipse class="jv" cx="480" cy="190" rx="300" ry="220" fill="url(#gb)"/>'
        + f'<g class="cloud">{cloud.svg()}</g>'
        + plant.svg() + lamp.svg() + desk.svg() + sign.svg() + badge.svg() + shelf.svg()
        + dev.svg() + f'<g class="pulse">{devring.svg()}</g>' + cat.svg()
        + f'<g class="zz">{zz.svg()}</g>'
        + mon.svg()
        + f'<g clip-path="url(#scr)">{term_bg.svg()}'
        + f'<g clip-path="url(#scroll-area)"><g class="scroll">{scroll.svg()}</g></g>'
        + prompt.svg() + f'<g class="blink">{cursor.svg()}</g>'
        + f'<g class="jv">{jv.svg()}<g class="spin">{ring.svg()}</g><g class="pulse2">{core.svg()}</g></g>'
        + f'<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="url(#scan)" opacity=".16"/>'
        + f'<rect class="flash" x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="#cfeaff"/></g>'
    )
    write(
        "header.svg", body, W, H,
        "Sergey Dmitriev | pixel-art desk",
        "A pixel-art desk scene. The monitor scrolls recent commits from jarvis and CarComms, "
        "then every 18 seconds switches to a blue J.A.R.V.I.S. interface for about three seconds.",
        css, defs,
    )


# --------------------------------------------------------------------------- section headers


def build_section(slug, label):
    W, H = 960, 56
    L, G = Layer(), Layer()
    L.text(0, 4, ">", 3, GREEN_DIM)
    G.text(0, 4, ">", 3, GREEN_DIM)
    end = L.text(36, 4, label, 3, GREEN)
    G.text(36, 4, label, 3, GREEN)
    cur = Layer()
    cur.rect(end + 6, 12, 18, 30, GREEN)
    dots = Layer()
    for x in range(end + 48, W - 4, 12):
        dots.rect(x, 26, 4, 4, DOTS)
    defs = '<filter id="glow" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur stdDeviation="4"/></filter>'
    body = f'<g filter="url(#glow)" opacity=".45">{G.svg()}</g>{L.svg()}<g class="blink">{cur.svg()}</g>{dots.svg()}'
    write(f"section-{slug}.svg", body, W, H, label.title(), f"Section heading: {label.title()}", BLINK + REDUCE, defs)


# --------------------------------------------------------------------------- portrait


def build_portrait():
    with open(os.path.join(HERE, "portrait.jpg"), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    W = H = 240
    sh, fr, ink, glow = Layer(), Layer(), Layer(), Layer()
    notched(sh, 8, 8, 232, 232, "#05070f")
    notched(fr, 0, 0, 232, 232, "#f4f6ff")
    notched(ink, 6, 6, 220, 220, "#0f1428")
    for x, y in ((0, 0), (224, 0), (0, 224), (224, 224)):
        glow.rect(x, y, 8, 8, "none")
    body = (
        f'<g opacity=".7">{sh.svg()}</g>{fr.svg()}{ink.svg()}'
        f'<image x="10" y="10" width="212" height="212" preserveAspectRatio="xMidYMid slice" shape-rendering="auto" '
        f'href="data:image/jpeg;base64,{b64}"/>'
    )
    write("portrait.svg", body, W, H, "Sergey Dmitriev", "Portrait of Sergey Dmitriev in a pixel-notched frame")


# --------------------------------------------------------------------------- project cards


def sprite(L, x, y, seed, fg, bg_tile, tile=96, cell=8, cols=11, rows=11):
    L.rect(x, y, tile, tile, bg_tile)
    rng = random.Random(seed)
    half = (cols + 1) // 2
    grid = [[0] * cols for _ in range(rows)]
    for r in range(1, rows - 1):
        for c in range(half):
            v = int(rng.random() < (0.66 if c >= half - 3 else 0.42))
            grid[r][c] = grid[r][cols - 1 - c] = v
    for r in range(2, rows - 2):
        grid[r][half - 1] = 1
    for c in (1, 2):
        grid[4][c] = grid[4][cols - 1 - c] = 0  # eyes
    ox, oy = x + (tile - cols * cell) // 2, y + (tile - rows * cell) // 2
    for r in range(rows):
        for c in range(cols):
            if grid[r][c]:
                L.rect(ox + c * cell, oy + r * cell, cell, cell, fg)


def card_frame(W, H):
    L = Layer()
    notched(L, 0, 0, W, H, CARD_EDGE)
    notched(L, 4, 4, W - 8, H - 8, CARD)
    return L


def build_card(slug, title, lines, lang, lang_color, seed, red, url_label):
    W, H = 480, 152
    L = card_frame(W, H)
    fg, tile = ("#ff5a36", "#4a1a14") if red else ("#3b82d6", "#14305a")
    sprite(L, 20, 28, seed, fg, tile)
    L.text(132, 22, title, 2, INK)
    for i, s in enumerate(lines):
        L.text(132, 54 + i * 18, s, 1, INK_DIM)
    L.rect(132, 120, 8, 8, lang_color)
    L.text(148, 116, lang, 1, INK_DIM)
    L.text(W - 20 - 8 * len(url_label), 116, url_label, 1, GREEN)
    write(f"card-{slug}.svg", L.svg(), W, H, title, " ".join(lines))


def build_jarvis_card():
    W, H = 960, 152
    L = card_frame(W, H)
    L.rect(20, 28, 96, 96, "#14305a")
    L.text(132, 18, "JARVIS", 3, INK)
    L.text(132, 72, "My own AI-powered personal assistant.", 1, INK_DIM)
    L.text(132, 96, "serjdmitri/Relay", 1, GREEN)
    L.text(132, 116, "AI", 1, BLUE_LIGHT)
    L.text(W - 20 - 56, 116, "OPEN >", 1, GREEN)
    ring = Layer()
    ring.disc(68, 76, 36, 4, BLUE, inner=32, keep=lambda a: int((a + math.pi) / (math.pi / 4)) % 2 == 0)
    outer = Layer()
    outer.disc(68, 76, 44, 4, BLUE_DEEP, inner=40)
    outer.disc(68, 76, 22, 4, "#2a8fe8", inner=18)
    core = Layer()
    core.disc(68, 76, 12, 4, "#bfeaff")
    core.disc(68, 76, 8, 4, "#ffffff")
    wave = Layer()
    heights = [16, 28, 44, 24, 52, 36, 20, 48, 32, 56, 24, 40, 60, 28, 44, 20, 36, 52, 24, 32, 16, 44, 28, 20]
    bars = ""
    for i, h in enumerate(heights):
        wave_l = Layer()
        wave_l.rect(520 + i * 15, 104 - h, 9, h, BLUE if i % 3 else BLUE_LIGHT)
        delay = (i * 0.37) % 2.4
        bars += f'<g class="bar" style="animation-delay:-{delay:.2f}s">{wave_l.svg()}</g>'
    css = (
        ".spin{transform-origin:68px 76px;animation:spin 4s steps(8) infinite}@keyframes spin{to{transform:rotate(360deg)}}"
        ".pulse{animation:pulse 2s steps(2) infinite}@keyframes pulse{50%{opacity:.45}}"
        ".pulse2{animation:pulse2 2s steps(2) infinite}@keyframes pulse2{50%{opacity:.75}}"
        ".bar{transform-box:fill-box;transform-origin:center bottom;animation:bar 2.4s steps(4) infinite}"
        "@keyframes bar{0%,100%{transform:scaleY(1)}25%{transform:scaleY(.55)}50%{transform:scaleY(.8)}75%{transform:scaleY(.4)}}"
        + REDUCE
    )
    body = (
        L.svg() + outer.svg() + f'<g class="spin">{ring.svg()}</g><g class="pulse2">{core.svg()}</g>' + bars
    )
    write("card-jarvis.svg", body, W, H, "JARVIS", "My own AI-powered personal assistant, Relay.", css)


# --------------------------------------------------------------------------- tech stack


STACK = [
    ("LANGUAGES", [("C++", "#659ad2"), ("Python", "#ffd43b"), ("Java", "#e76f00"),
                   ("JavaScript", "#f7df1e"), ("HTML", "#e44d26"), ("CSS", "#2965f1")]),
    ("TOOLS & PLATFORMS", [("Git", "#f05032"), ("GitHub", "#e8edff"), ("VS Code", "#3b9cf0"),
                           ("Linux", "#fcc624"), ("macOS", "#aab4d4")]),
]


def build_stack():
    W, y = 960, 0
    L = Layer()
    for label, items in STACK:
        L.text(0, y, label, 1, GREEN_DIM)
        y += 28
        x = 0
        for name, col in items:
            w = 16 + 12 + 10 + 16 * len(name) + 16
            if x + w > W:
                x, y = 0, y + 52
            notched(L, x, y, w, 40, CARD_EDGE, 4)
            notched(L, x + 2, y + 2, w - 4, 36, CARD, 4)
            L.rect(x + 16, y + 14, 12, 12, col)
            L.text(x + 38, y + 4, name, 2, INK)
            x += w + 12
        y += 68
    write("stack.svg", L.svg(), W, y - 12, "Tech stack",
          "Languages: C++, Python, Java, JavaScript, HTML, CSS. Tools: Git, GitHub, VS Code, Linux, macOS.")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build_header()
    for slug, label in [
        ("about", "ABOUT ME"), ("stack", "TECH STACK"), ("projects", "PROJECTS"),
        ("activity", "ACTIVITY"), ("connect", "CONNECT"),
    ]:
        build_section(slug, label)
    build_portrait()
    build_stack()
    build_jarvis_card()
    build_card(
        "eyes-for-agents", "eyes-for-agents",
        ["Miami AI Hackathon 2026", "Submission: Eyes for Agents - so", "AI agents can see and understand..."],
        "Python", "#3776ab", 11, False, "OPEN >",
    )
    build_card(
        "tuckr", "Tuckr",
        ["Everything you reach for, tucked", "into your Mac's notch: music,", "calendar, AI coding agents..."],
        "Swift", "#f05138", 23, True, "OPEN >",
    )
    build_card(
        "mazemind", "MazeMind",
        ["Interactive maze where you train a", "Q-learning mouse or solve the maze", "yourself. Single HTML file, no..."],
        "HTML", "#e44d26", 37, True, "OPEN >",
    )
    build_card(
        "carcomms", "CarComms",
        ["Two Raspberry Pi 4 robots that", "navigate autonomously and", "communicate wirelessly in real..."],
        "Python", "#3776ab", 5, False, "OPEN >",
    )
