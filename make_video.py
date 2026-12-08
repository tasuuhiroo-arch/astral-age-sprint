#!/usr/bin/env python3
"""ASTRAL AGE - Episode One: The Star Sigil.

Procedural generator for a 45-second vertical pilot in the style of an
80s New Age space-magic fantasy cartoon. Every pixel and every note is
synthesised here from seeded random data and hand-drawn vector shapes:
no footage, no clip art, no samples, no borrowed characters.

Visuals : numpy + Pillow, frame by frame, piped to ffmpeg (H.264).
Audio   : a fully synthesised pad + arpeggio score (numpy -> WAV -> AAC).

Run:  python3 make_video.py [output.mp4]
"""

import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- setup

W, H = 720, 1280                 # vertical 9:16
FPS = 24
DURATION = 45.0                   # seconds, inside the 30-90 s gate
NFRAMES = int(FPS * DURATION)
SEED = 1986                       # the year it pretends to be from
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_PLAIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

DEEP = (7, 3, 24)                 # deep space indigo
INK = (10, 5, 28)                 # traveller silhouette
MAGENTA = (255, 62, 196)
CYAN = (64, 224, 255)
GOLD = (255, 205, 92)
VIOLET = (146, 92, 255)


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def ease(t):
    """Smoothstep."""
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def pulse(t, speed=1.0):
    return 0.5 + 0.5 * math.sin(t * speed * math.tau)


# ------------------------------------------------------------- starfield

def make_stars(rng, count):
    return {
        "x": rng.uniform(0, W, count),
        "y": rng.uniform(0, H, count),
        "r": rng.uniform(0.6, 2.4, count) ** 2,
        "ph": rng.uniform(0, math.tau, count),
        "warm": rng.uniform(0, 1, count),
    }


def draw_stars(img, stars, t, drift=0.0):
    """Twinkling stars, drawn as soft dots on an overlay."""
    ov = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(ov)
    tw = 0.55 + 0.45 * np.sin(t * 2.2 + stars["ph"])
    xs = (stars["x"] + drift * 14.0) % W
    for x, y, r, a, warm in zip(xs, stars["y"], stars["r"], tw,
                                stars["warm"]):
        c = (int(255 * a), int((200 + 55 * warm) * a), int(255 * a))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        if r > 3.2:  # sparkle cross on the bright ones
            d.line([x - r * 2.4, y, x + r * 2.4, y], fill=c, width=1)
            d.line([x, y - r * 2.4, x, y + r * 2.4], fill=c, width=1)
    return _screen(img, ov)


def _screen(base, top):
    """Screen blend: classic cheap glow composite."""
    a = np.asarray(base).astype(np.float32) / 255.0
    b = np.asarray(top).astype(np.float32) / 255.0
    out = 1.0 - (1.0 - a) * (1.0 - b)
    return Image.fromarray((out * 255).astype(np.uint8))


def nebula(rng, blobs, palette, size=(360, 640)):
    """Soft coloured gas clouds: blurred random ellipses, upscaled."""
    small = Image.new("RGB", size, (0, 0, 0))
    d = ImageDraw.Draw(small)
    for _ in range(blobs):
        cx, cy = rng.uniform(0, size[0]), rng.uniform(0, size[1])
        r = rng.uniform(28, 130)
        col = palette[rng.integers(0, len(palette))]
        d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], fill=col)
    small = small.filter(ImageFilter.GaussianBlur(26))
    big = small.resize((W, H), Image.BICUBIC)
    return big.filter(ImageFilter.GaussianBlur(8))


def space_bg(rng, palette, stars, t, drift=0.0, bright=1.0):
    """Deep-space backdrop: dark indigo wash + nebula + stars."""
    base = Image.new("RGB", (W, H), DEEP)
    neb = nebula(rng, 15, palette)
    neb = neb.point(lambda v: int(v * 0.55 * bright))
    base = _screen(base, neb)
    return draw_stars(base, stars, t, drift)


def ridge(draw, base_y, col, jag=26, seed=4):
    """A rocky horizon silhouette along the bottom."""
    r = np.random.default_rng(seed)
    pts = [(-20, H)]
    x = -20
    while x < W + 20:
        pts.append((x, base_y + r.uniform(-jag, jag)))
        x += r.uniform(28, 74)
    pts.append((W + 20, base_y))
    pts.append((W + 20, H))
    draw.polygon(pts, fill=col)


# ------------------------------------------------------------ traveller

def traveller(img, cx, base_y, s, t, staff_glow=1.0, rim=MAGENTA):
    """The hooded traveller: pure polygons and ellipses, back to camera.

    cx, base_y: where the feet stand. s: height in pixels.
    A magenta rim-light copy is offset behind the black silhouette.
    """
    for off, col in ((int(0.016 * s), rim), (0, INK)):
        d = ImageDraw.Draw(img)
        x = cx + off
        top = base_y - s
        # cloak: narrow shoulders flaring to a wide hem
        d.polygon([
            (x - 0.10 * s, top + 0.30 * s), (x + 0.10 * s, top + 0.30 * s),
            (x + 0.30 * s, base_y), (x - 0.30 * s, base_y),
        ], fill=col)
        # shoulders
        d.ellipse([x - 0.155 * s, top + 0.22 * s, x + 0.155 * s,
                   top + 0.44 * s], fill=col)
        # hood
        d.ellipse([x - 0.115 * s, top, x + 0.115 * s, top + 0.30 * s],
                  fill=col)
        if off == 0:
            # face lost in shadow, two faint star-eyes
            d.ellipse([x - 0.075 * s, top + 0.075 * s, x + 0.075 * s,
                       top + 0.24 * s], fill=(2, 1, 10))
            ey = top + 0.145 * s
            for ex in (x - 0.034 * s, x + 0.034 * s):
                d.ellipse([ex - 3, ey - 3, ex + 3, ey + 3],
                          fill=(150, 240, 255))
        # raised arm toward the staff
        d.line([x + 0.10 * s, top + 0.36 * s, x + 0.34 * s,
                top + 0.30 * s], fill=col, width=max(3, int(0.045 * s)))
    # staff, planted at the right hand, crowned with a glowing orb
    d = ImageDraw.Draw(img)
    sx = cx + 0.36 * s
    d.line([sx, base_y, sx, base_y - 1.06 * s], fill=(46, 30, 84),
           width=max(3, int(0.02 * s)))
    oy = base_y - 1.10 * s
    glow_r = (0.055 + 0.012 * math.sin(t * 3.0)) * s * staff_glow
    halo = Image.new("RGB", (W, H), (0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([sx - glow_r * 2.6, oy - glow_r * 2.6, sx + glow_r * 2.6,
                oy + glow_r * 2.6], fill=(28, 60, 66))
    hd.ellipse([sx - glow_r, oy - glow_r, sx + glow_r, oy + glow_r],
               fill=(120, 235, 255))
    img.paste(_screen(img, halo), (0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([sx - glow_r * 0.42, oy - glow_r * 0.42, sx + glow_r * 0.42,
               oy + glow_r * 0.42], fill=(235, 255, 255))
    return img


# -------------------------------------------------------- planet & grid

def ringed_planet(img, cx, cy, r, t):
    """A chrome-banded ringed planet, 80s airbrush style."""
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - r * 1.25, cy - r * 1.25, cx + r * 1.25,
                cy + r * 1.25], fill=(26, 14, 44))
    img = _screen(img, glow)
    d = ImageDraw.Draw(img)
    # body with horizontal chrome bands, clipped to the disc
    disc = Image.new("RGB", (W, H), (0, 0, 0))
    dd = ImageDraw.Draw(disc)
    bands = [(58, 30, 110), (104, 62, 178), (196, 120, 235),
             (110, 220, 255), (240, 244, 255), (150, 96, 220),
             (70, 38, 128), (44, 22, 84)]
    nb = len(bands)
    for i, col in enumerate(bands):
        y0 = cy - r + 2 * r * i / nb
        y1 = cy - r + 2 * r * (i + 1) / nb
        dd.rectangle([cx - r, y0, cx + r, y1], fill=col)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    img.paste(disc, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # terminator shadow on the lower right
    shade = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shade)
    sd.ellipse([cx - r * 0.25, cy - r * 0.55, cx + r * 1.25,
                cy + r * 1.05], fill=110)
    shade = shade.filter(ImageFilter.GaussianBlur(30))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    img.paste(black, (0, 0), Image.composite(shade, Image.new("L", (W, H), 0), mask))
    d = ImageDraw.Draw(img)
    # rings: nested ellipses tilted flat, front arc brighter
    for k, col in enumerate([(255, 120, 220), (120, 230, 255),
                             (255, 210, 120)]):
        rr = r * (1.45 + 0.22 * k)
        wdt = max(2, int(r * 0.045))
        d.ellipse([cx - rr, cy - rr * 0.26, cx + rr, cy + rr * 0.26],
                  outline=col, width=wdt)
    return img


def synth_grid(img, horizon, t, scroll=0.0):
    """The synthwave floor: perspective lines rolling toward the viewer."""
    d = ImageDraw.Draw(img)
    vx, vy = W / 2, horizon
    for i in range(-11, 12):
        x_bottom = vx + i * 150
        d.line([vx + i * 9, vy, x_bottom, H], fill=(120, 40, 160), width=2)
    rows = 15
    for j in range(rows):
        p = (j + (scroll % 1.0)) / rows
        y = vy + (H - vy) * (p ** 2.4)
        a = int(70 + 170 * p)
        d.line([0, y, W, y], fill=(a, 44, int(a * 0.85)), width=2)
    return img


# ---------------------------------------------------------------- sigil

def sigil(img, cx, cy, r, rot, alpha=1.0, col=CYAN):
    """A rotating star-magic seal: rings, pentagram, rune beads."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)

    def C(v):
        return tuple(int(c * alpha) for c in v)

    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=C(col), width=5)
    d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82,
               cy + r * 0.82], outline=C(VIOLET), width=3)
    # pentagram
    pts = []
    for k in range(5):
        a = rot + k * math.tau / 5 - math.pi / 2
        pts.append((cx + r * 0.78 * math.cos(a), cy + r * 0.78 * math.sin(a)))
    order = [0, 2, 4, 1, 3, 0]
    d.line([pts[i] for i in order], fill=C(GOLD), width=4)
    # rune beads on the outer ring
    for k in range(12):
        a = -rot * 0.7 + k * math.tau / 12
        x, y = cx + r * 0.91 * math.cos(a), cy + r * 0.91 * math.sin(a)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=C(col), width=3)
        d.line([x - 3, y, x + 3, y], fill=C(col), width=2)
    # radial ticks
    for k in range(24):
        a = rot * 0.4 + k * math.tau / 24
        x0, y0 = cx + r * 1.02 * math.cos(a), cy + r * 1.02 * math.sin(a)
        x1, y1 = cx + r * 1.10 * math.cos(a), cy + r * 1.10 * math.sin(a)
        d.line([x0, y0, x1, y1], fill=C(col), width=2)
    return _screen(img, layer)


def particle_spiral(img, cx, cy, t, count=260, rmax=330):
    """Star-magic particles spiralling out of the sigil."""
    rng = np.random.default_rng(77)
    seed_a = rng.uniform(0, math.tau, count)
    seed_r = rng.uniform(0.05, 1.0, count)
    seed_s = rng.uniform(1.5, 4.5, count)
    ov = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(ov)
    for a0, rr, sp in zip(seed_a, seed_r, seed_s):
        a = a0 + t * sp * 0.55
        rad = rr * rmax * (0.35 + 0.65 * ((t * 0.14 + rr) % 1.0))
        x = cx + rad * math.cos(a)
        y = cy + rad * math.sin(a) * 0.92
        s = 1.5 + 2.6 * rr
        col = [(64, 224, 255), (255, 62, 196), (255, 205, 92)][
            int(a0 * 7) % 3]
        d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    return _screen(img, ov)


# ------------------------------------------------------------- title art

def chrome_text(img, text, cy, size, tracking=0.06):
    """Gradient chrome lettering with a magenta drop shade."""
    font = ImageFont.truetype(FONT_BOLD, size)
    tmp = Image.new("L", (W, 300), 0)
    td = ImageDraw.Draw(tmp)
    td.text((W / 2, 150), text, font=font, anchor="mm", fill=255)
    bbox = tmp.getbbox()
    if bbox is None:
        return img
    mask = tmp.crop(bbox)
    mw, mh = mask.size
    grad = np.zeros((mh, mw, 3), dtype=np.uint8)
    stops = [(0.0, (240, 248, 255)), (0.38, (140, 220, 255)),
             (0.52, (30, 40, 120)), (0.62, (255, 120, 225)),
             (0.8, (255, 190, 90)), (1.0, (255, 246, 210))]
    for y in range(mh):
        p = y / max(1, mh - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= p <= p1:
                f = (p - p0) / (p1 - p0)
                grad[y, :, :] = [int(c0[k] + (c1[k] - c0[k]) * f)
                                 for k in range(3)]
                break
    chrome = Image.fromarray(grad)
    x0 = (W - mw) // 2
    y0 = int(cy - mh / 2)
    shade = Image.new("RGB", (W, H), (0, 0, 0))
    shade.paste((120, 10, 80), [x0 + 6, y0 + 8, x0 + mw + 6, y0 + mh + 8],
                mask)
    img = _screen(img, shade)
    img.paste(chrome, (x0, y0), mask)
    return img


def plain_text(img, text, cy, size, col, spacing=8):
    font = ImageFont.truetype(FONT_PLAIN, size)
    d = ImageDraw.Draw(img)
    d.text((W / 2, cy), text, font=font, anchor="mm", fill=col)
    return img


# ---------------------------------------------------------------- scenes

PALETTE_A = [(64, 20, 110), (110, 30, 130), (30, 60, 140), (90, 20, 90)]
PALETTE_B = [(30, 80, 130), (120, 40, 140), (50, 30, 120), (160, 60, 120)]


def comet(img, x, y, length, col=(170, 240, 255)):
    ov = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.line([x, y, x - length, y + length * 0.36], fill=col, width=3)
    d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(240, 255, 255))
    return _screen(img, ov)


def scene_open(t, p, stars):
    rng = np.random.default_rng(SEED + 1)
    img = space_bg(rng, PALETTE_A, stars, t, drift=t * 0.004)
    d = ImageDraw.Draw(img)
    ridge(d, 1065, (16, 8, 36), seed=11)
    ridge(d, 1160, (9, 4, 22), jag=18, seed=23)
    img = traveller(img, 300, 1150, 470, t, staff_glow=0.9 + 0.3 * p)
    if 0.25 < p < 0.7:
        q = (p - 0.25) / 0.45
        img = comet(img, 120 + 480 * q, 180 + 130 * q, 120)
    return img


def scene_planet(t, p, stars):
    rng = np.random.default_rng(SEED + 2)
    img = space_bg(rng, PALETTE_B, stars, t, drift=t * 0.003)
    cy = 880 - 330 * ease(p)
    img = ringed_planet(img, 385, cy, 235, t)
    img = synth_grid(img, 905, t, scroll=t * 0.35)
    img = traveller(img, 165, 1175, 300, t, staff_glow=1.0)
    return img


def scene_conjure(t, p, stars):
    rng = np.random.default_rng(SEED + 3)
    img = space_bg(rng, PALETTE_A, stars, t, bright=0.8)
    d = ImageDraw.Draw(img)
    ridge(d, 1120, (11, 5, 26), seed=31)
    img = traveller(img, 300, 1140, 540, t, staff_glow=1.2)
    sx, oy = 300 + 0.36 * 540, 1140 - 1.10 * 540
    if p > 0.18:
        q = ease((p - 0.18) / 0.5)
        img = sigil(img, sx, oy - 60, 46 + 150 * q, t * 0.45,
                    alpha=q, col=CYAN)
    return img


def scene_burst(t, p, stars):
    rng = np.random.default_rng(SEED + 4)
    img = space_bg(rng, PALETTE_B, stars, t, bright=1.25)
    img = sigil(img, W / 2, 560, 300, t * 0.8, alpha=1.0, col=CYAN)
    img = sigil(img, W / 2, 560, 190, -t * 1.1, alpha=0.8, col=MAGENTA)
    img = particle_spiral(img, W / 2, 560, t)
    d = ImageDraw.Draw(img)
    ridge(d, 1180, (8, 4, 20), jag=16, seed=41)
    img = traveller(img, 330, 1170, 330, t, staff_glow=1.5)
    return img


def scene_gate(t, p, stars):
    rng = np.random.default_rng(SEED + 5)
    img = space_bg(rng, PALETTE_A, stars, t, bright=0.9)
    img = synth_grid(img, 880, t, scroll=t * 0.3)
    # the gate of light: nested glowing doorframes at centre
    ov = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(ov)
    gx, gy, gw, gh = W / 2, 830, 250, 560
    for k, col in enumerate([(30, 50, 90), (50, 90, 130), (90, 160, 190),
                             (170, 240, 255)]):
        inset = k * 16
        d.rectangle([gx - gw / 2 + inset, gy - gh + inset, gx + gw / 2 - inset,
                     gy - inset], outline=col, width=7)
    d.rectangle([gx - 52, gy - gh + 60, gx + 52, gy - 60],
                fill=(40, 70, 96))
    img = _screen(img, ov)
    cx = 185 + 185 * ease(p)
    img = traveller(img, cx, 1150, 400, t, staff_glow=1.1)
    return img


def scene_vista(t, p, stars):
    rng = np.random.default_rng(SEED + 6)
    img = space_bg(rng, PALETTE_B, stars, t, bright=1.15)
    d = ImageDraw.Draw(img)
    # twin moons
    for (mx, my, mr, col) in [(150, 250, 74, (214, 200, 255)),
                              (560, 170, 46, (170, 230, 255))]:
        d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=col)
        for (ox, oy, orr) in [(-0.3, -0.2, 0.16), (0.25, 0.3, 0.12),
                              (0.05, -0.45, 0.09)]:
            d.ellipse([mx + (ox - orr) * mr, my + (oy - orr) * mr,
                       mx + (ox + orr) * mr, my + (oy + orr) * mr],
                      fill=tuple(int(c * 0.82) for c in col))
    # floating rock island
    rock = [(200, 905), (520, 905), (462, 968), (360, 1012), (258, 968)]
    d.polygon(rock, fill=(13, 7, 30))
    d.line([215, 905, 505, 905], fill=(90, 60, 160), width=4)
    img = traveller(img, 360, 900, 330, t, staff_glow=1.2, rim=CYAN)
    if 0.3 < p < 0.55:
        q = (p - 0.3) / 0.25
        img = comet(img, 640 - 420 * q, 330 + 90 * q, 90)
    return img


def scene_title(t, p, stars):
    rng = np.random.default_rng(SEED + 7)
    img = space_bg(rng, PALETTE_A, stars, t, bright=0.75)
    img = sigil(img, W / 2, 520, 330, t * 0.25, alpha=0.5, col=VIOLET)
    if p > 0.02:
        img = chrome_text(img, "ASTRAL AGE", 520, 96)
    if p > 0.20:
        img = plain_text(img, "E P I S O D E   O N E", 668, 34,
                         (200, 230, 255))
    if p > 0.35:
        img = plain_text(img, "THE STAR SIGIL", 726, 30, GOLD)
    return img


def scene_return(t, p, stars):
    rng = np.random.default_rng(SEED + 1)
    img = space_bg(rng, PALETTE_A, stars, t, drift=t * 0.004)
    d = ImageDraw.Draw(img)
    ridge(d, 1065, (16, 8, 36), seed=11)
    ridge(d, 1160, (9, 4, 22), jag=18, seed=23)
    img = traveller(img, 300, 1150, 470, t, staff_glow=1.6)
    sx, oy = 300 + 0.36 * 470, 1150 - 1.10 * 470
    img = sigil(img, sx, oy - 40, 120, t * 0.5, alpha=0.85, col=CYAN)
    return img


SCENES = [
    (0.0, 6.0, scene_open),
    (6.0, 12.0, scene_planet),
    (12.0, 18.0, scene_conjure),
    (18.0, 24.0, scene_burst),
    (24.0, 30.0, scene_gate),
    (30.0, 36.0, scene_vista),
    (36.0, 42.0, scene_title),
    (42.0, 45.0, scene_return),
]
FADE = 0.6  # seconds of crossfade at each join


def render_frame(t, stars):
    for i, (a, b, fn) in enumerate(SCENES):
        if a <= t < b or (i == len(SCENES) - 1 and t >= a):
            img = fn(t, clamp((t - a) / (b - a)), stars)
            if t > b - FADE and i + 1 < len(SCENES):
                na, nb, nfn = SCENES[i + 1]
                nxt = nfn(t, clamp((t - na) / (nb - na)), stars)
                img = Image.blend(img, nxt, ease((t - (b - FADE)) / FADE))
            if t < a + FADE and i > 0:
                pass  # handled by the previous scene's fade-out
            return img
    return SCENES[-1][2](t, 1.0, stars)


# ---------------------------------------------------------------- audio

NOTE = {"A": 0, "B": 2, "C": 3, "D": 5, "E": 7, "F": 8, "G": 10}


def freq(name, octave):
    semis = NOTE[name] + (octave - 4) * 12 - 9  # relative to A4 = 440
    return 440.0 * 2 ** (semis / 12)


def synth_score(path):
    """A dreamy pad + arpeggio score, synthesised note by note."""
    sr = 44100
    n = int(sr * DURATION)
    tt = np.arange(n) / sr
    mix = np.zeros(n, dtype=np.float64)
    # chord loop: Am(add9) Fmaj9 Cmaj9 G6, five and a bit seconds each
    chords = [
        [("A", 2), ("E", 3), ("B", 3), ("C", 4)],
        [("F", 2), ("C", 3), ("A", 3), ("G", 3)],
        [("C", 3), ("G", 3), ("E", 3), ("D", 4)],
        [("G", 2), ("D", 3), ("B", 3), ("E", 4)],
    ]
    seg = DURATION / 8.0
    for s in range(8):
        chord = chords[s % 4]
        start = int(s * seg * sr)
        stop = int(min(n, (s + 1) * seg * sr + sr * 0.4))
        local = tt[start:stop] - s * seg
        env = np.minimum(1.0, local / 1.4) * np.exp(-local / (seg * 1.15))
        for name, octv in chord:
            f = freq(name, octv)
            wave_s = (np.sin(math.tau * f * local)
                      + 0.5 * np.sin(math.tau * f * 2.001 * local)
                      + 0.22 * np.sin(math.tau * f * 0.5 * local))
            mix[start:stop] += 0.055 * env * wave_s
    # arpeggio: A-minor pentatonic, eighth notes at 112 bpm
    scale = [("A", 4), ("C", 5), ("D", 5), ("E", 5), ("G", 5), ("A", 5),
             ("G", 5), ("E", 5)]
    step = 60.0 / 112.0 / 2
    k = 0
    tcur = 0.6
    while tcur < DURATION - 0.5:
        name, octv = scale[k % len(scale)]
        f = freq(name, octv)
        start = int(tcur * sr)
        ln = int(sr * 0.34)
        local = np.arange(ln) / sr
        env = np.exp(-local * 9.0)
        tone = np.sin(math.tau * f * local) + 0.3 * np.sin(
            math.tau * f * 2 * local)
        gain = 0.075
        if 18.0 <= tcur <= 24.0:      # the burst sparkles an octave up
            tone += 0.8 * np.sin(math.tau * f * 2 * local) * env
            gain = 0.1
        mix[start:start + ln] += gain * env * tone
        tcur += step
        k += 1
    # a breath of wind at the burst
    rng = np.random.default_rng(9)
    noise = rng.uniform(-1, 1, n)
    noise = np.convolve(noise, np.ones(900) / 900, mode="same")
    swell = np.exp(-((tt - 19.5) ** 2) / (2 * 1.1 ** 2))
    mix += 0.12 * noise * swell
    # master fades and gentle stereo width
    mix *= np.minimum(1.0, tt / 1.0)
    mix *= np.minimum(1.0, (DURATION - tt) / 2.5)
    mix /= max(1e-9, np.max(np.abs(mix)))
    mix *= 0.82
    right = np.concatenate([np.zeros(140), mix])[:n]
    stereo = np.stack([mix, right * 0.92], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ----------------------------------------------------------------- main

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "video.mp4"
    here = os.path.dirname(os.path.abspath(__file__))
    wav = os.path.join(here, "_score.wav")
    synth_score(wav)
    stars = make_stars(np.random.default_rng(SEED), 240)
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-",
        "-i", wav,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest", out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        frame = render_frame(i / FPS, stars)
        proc.stdin.write(frame.tobytes())
        if i % 240 == 0:
            print(f"frame {i}/{NFRAMES}", file=sys.stderr)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print(out)


if __name__ == "__main__":
    main()
