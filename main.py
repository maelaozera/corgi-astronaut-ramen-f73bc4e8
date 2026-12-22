#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

A single-file, standard-library-only illustration.  The scene is drawn
with flat-colour scanline shapes on a 2048x2048 canvas, box-downscaled
to 1024x1024 for anti-aliasing, and encoded as PNG by hand
(zlib + struct).  Usage:  python3 main.py [output.png]
"""

import math
import random
import struct
import sys
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor while drawing
CW = SIZE * SS       # canvas width/height in device pixels
BUF = bytearray(CW * CW * 3)


def col(hexstr):
    """'#rrggbb' -> (r, g, b) tuple."""
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- palette
INK = col("#182238")        # cartoon outline navy
WALL_TOP = col("#0d1b38")
WALL_BOT = col("#274a6b")
PANEL = col("#16304f")
PANEL_LINE = col("#0a1730")
METAL = col("#8fa6bd")
METAL_DK = col("#5b7189")
METAL_LT = col("#c7d6e6")
SPACE_TOP = col("#050a24")
SPACE_BOT = col("#14295e")
EARTH = col("#2e7fd9")
EARTH_DK = col("#1c55a8")
LAND = col("#43b06a")
LAND_DK = col("#2e8a52")
SAND = col("#e8cf8f")
CLOUD = col("#f4f9ff")
ATMOS = col("#7fe3ff")
ORANGE = col("#f08c3c")
ORANGE_DK = col("#d96f26")
ORANGE_LT = col("#ffb066")
CREAM = col("#fff3e2")
PINK = col("#ff9db0")
PINK_DK = col("#f2708c")
BLUSH = col("#ffb59a")
SUIT = col("#f2f5f9")
SUIT_SH = col("#cfdce9")
SUIT_DK = col("#a9bfd4")
TEAL = col("#1fa8a0")
TEAL_DK = col("#147a78")
RED = col("#e2483d")
RED_DK = col("#b92f2f")
YELLOW = col("#ffc93c")
NOODLE = col("#ffd968")
NOODLE_DK = col("#e0a83a")
BROTH = col("#f59b3c")
BROWN = col("#8a5a33")
BROWN_DK = col("#6b4223")
WHITE = col("#ffffff")
GLASS = col("#bfeaff")
GREEN = col("#57c256")
AMBER = col("#ffb03a")


# ------------------------------------------------------- low level raster
def _clip_dev(clip):
    if clip is None:
        return None
    return (clip[0] * SS, clip[1] * SS, clip[2] * SS)


def hline(y, x1, x2, colour, alpha=255, clip=None):
    """One device-pixel scanline segment (device coordinates)."""
    if y < 0 or y >= CW:
        return
    if clip is not None:
        cx, cy, cr = clip
        dy = y - cy
        if abs(dy) >= cr:
            return
        half = int(math.sqrt(cr * cr - dy * dy))
        x1 = max(x1, cx - half)
        x2 = min(x2, cx + half)
    x1 = max(0, int(x1))
    x2 = min(CW - 1, int(x2))
    if x2 < x1:
        return
    i = (y * CW + x1) * 3
    n = x2 - x1 + 1
    if alpha >= 255:
        BUF[i:i + 3 * n] = bytes(colour) * n
    else:
        r, g, b = colour
        ia = 255 - alpha
        for k in range(i, i + 3 * n, 3):
            BUF[k] = (r * alpha + BUF[k] * ia) // 255
            BUF[k + 1] = (g * alpha + BUF[k + 1] * ia) // 255
            BUF[k + 2] = (b * alpha + BUF[k + 2] * ia) // 255


def ellipse(cx, cy, rx, ry, colour, alpha=255, clip=None):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    clip = _clip_dev(clip)
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1.0 - t * t)
        hline(y, cx - half, cx + half, colour, alpha, clip)


def ellipse_grad(cx, cy, rx, ry, top, bottom, clip=None):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    clip = _clip_dev(clip)
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1.0 - t * t)
        # banded gradient: fewer distinct colours, smaller PNG
        band = round((t + 1) / 2 * 40) / 40
        hline(y, cx - half, cx + half, mix(top, bottom, band), 255, clip)


def circle(cx, cy, r, colour, alpha=255, clip=None):
    ellipse(cx, cy, r, r, colour, alpha, clip)


def ring(cx, cy, rx, ry, thick, colour, alpha=255, clip=None):
    """Elliptical outline of the given thickness (design units)."""
    cxd, cyd = cx * SS, cy * SS
    rxd, ryd = rx * SS, ry * SS
    irx, iry = (rx - thick) * SS, (ry - thick) * SS
    clip = _clip_dev(clip)
    for y in range(int(cyd - ryd), int(cyd + ryd) + 1):
        t = (y - cyd) / ryd
        if abs(t) > 1:
            continue
        half = rxd * math.sqrt(1.0 - t * t)
        ti = (y - cyd) / iry if iry > 0 else 2
        if abs(ti) < 1:
            ihalf = irx * math.sqrt(1.0 - ti * ti)
            hline(y, cxd - half, cxd - ihalf, colour, alpha, clip)
            hline(y, cxd + ihalf, cxd + half, colour, alpha, clip)
        else:
            hline(y, cxd - half, cxd + half, colour, alpha, clip)


def rect(x, y, w, h, colour, alpha=255, clip=None):
    clip = _clip_dev(clip)
    for yy in range(int(y * SS), int((y + h) * SS)):
        hline(yy, x * SS, (x + w) * SS - 1, colour, alpha, clip)


def rounded_rect(x, y, w, h, r, colour, alpha=255, clip=None):
    rect(x + r, y, w - 2 * r, h, colour, alpha, clip)
    rect(x, y + r, w, h - 2 * r, colour, alpha, clip)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, colour, alpha, clip)


def poly(points, colour, alpha=255, clip=None):
    """Scanline polygon fill; points in design coordinates."""
    pts = [(x * SS, y * SS) for x, y in points]
    clip = _clip_dev(clip)
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            hline(y, nodes[i], nodes[i + 1], colour, alpha, clip)


def stamp_path(points, width, colour, alpha=255, clip=None):
    """Thick polyline: stamp circles along the path."""
    r = width / 2.0
    step = max(1.5, r * 0.55)
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(dist / step))
        for k in range(n + 1):
            t = k / n
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r,
                   colour, alpha, clip)


def capsule(x1, y1, x2, y2, width, colour, alpha=255, clip=None):
    stamp_path([(x1, y1), (x2, y2)], width, colour, alpha, clip)


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                    + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                    + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def curve(p0, p1, p2, p3, width, colour, alpha=255, clip=None):
    stamp_path(bez(p0, p1, p2, p3), width, colour, alpha, clip)


def arc(cx, cy, r, a1, a2, width, colour, alpha=255, clip=None):
    """Arc from angle a1 to a2 in degrees (0 = east, 90 = south)."""
    n = max(8, int(abs(a2 - a1) / 3))
    pts = []
    for i in range(n + 1):
        a = math.radians(a1 + (a2 - a1) * i / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    stamp_path(pts, width, colour, alpha, clip)


def heart(cx, cy, size, colour, alpha=255, clip=None):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16.0, cy - y * size / 16.0))
    poly(pts, colour, alpha, clip)


def sparkle(cx, cy, r, colour, alpha=255):
    w = r * 0.22
    poly([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
          (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)],
         colour, alpha)


# ------------------------------------------------------------- tiny font
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "I": "11111 00100 00100 00100 00100 00100 11111",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "9": "01110 10001 10001 01111 00001 00001 01110",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(cx, cy, s, scale, colour):
    """Draw text centred on (cx, cy); scale = size of one font pixel."""
    w = (len(s) * 6 - 1) * scale
    x0 = cx - w / 2.0
    y0 = cy - 7 * scale / 2.0
    for ci, ch in enumerate(s):
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    rect(x0 + (ci * 6 + rx) * scale, y0 + ry * scale,
                         scale, scale, colour)


def paw(cx, cy, size, colour, alpha=255):
    ellipse(cx, cy + size * 0.25, size * 0.55, size * 0.42, colour, alpha)
    for dx, dy in ((-0.62, -0.28), (-0.22, -0.52), (0.22, -0.52), (0.62, -0.28)):
        ellipse(cx + dx * size, cy + dy * size, size * 0.2, size * 0.27,
                colour, alpha)


# ------------------------------------------------------------------- scene
WIN = (728, 352, 252)     # window centre + inner radius (clip circle)


def draw_wall():
    for y in range(CW):
        band = round(y / CW * 48) / 48
        hline(y, 0, CW - 1, mix(WALL_TOP, WALL_BOT, band))
    # soft halo behind the corgi (solid tone: alpha over a gradient
    # would invent hundreds of near-identical colours)
    ellipse(400, 560, 430, 470, col("#1a3a5e"))
    # cabin panels
    for x in (64, 300, 952):
        rect(x, 0, 5, SIZE, PANEL_LINE)
    for y in (120, 900):
        rect(0, y, SIZE, 5, PANEL_LINE)
    rounded_rect(36, 690, 150, 210, 18, PANEL)
    ring(111, 795, 52, 52, 4, METAL_DK)
    paw(111, 795, 34, METAL_DK)
    # rivets
    for x in range(40, SIZE, 128):
        for y in (40, 984):
            circle(x, y, 6, METAL_DK)
            circle(x - 2, y - 2, 2, METAL_LT)
    # little "ZERO-G" sign, top left, slightly wonky screws
    rounded_rect(28, 250, 142, 62, 12, INK)
    rounded_rect(34, 256, 130, 50, 9, YELLOW)
    text(99, 282, "ZERO-G", 3.2, INK)
    for x, y in ((44, 266), (154, 266), (44, 298), (154, 298)):
        circle(x, y, 4, INK)


def draw_window_and_earth():
    cx, cy, r = WIN
    # frame
    circle(cx, cy, r + 34, INK)
    circle(cx, cy, r + 27, METAL)
    circle(cx, cy, r + 10, METAL_DK)
    ellipse_grad(cx, cy, r, r, SPACE_TOP, SPACE_BOT)
    # nebula washes inside the glass
    ellipse(620, 210, 150, 80, col("#1b1445"), clip=WIN)
    ellipse(880, 520, 130, 90, col("#0d3350"), clip=WIN)
    # stars
    rng = random.Random(20261223)
    for _ in range(110):
        a = rng.uniform(0, 2 * math.pi)
        d = r * math.sqrt(rng.uniform(0, 0.96))
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        s = rng.choice((1.6, 2.2, 2.2, 3.0, 3.8))
        circle(x, y, s, rng.choice((WHITE, col("#b9c8e8"), col("#7e93bd"))))
    sparkle(575, 300, 15, WHITE)
    sparkle(905, 175, 12, WHITE)
    sparkle(845, 565, 10, ATMOS)
    # crescent moon, top right of the window
    circle(892, 208, 27, col("#f6e7bd"), clip=WIN)
    circle(908, 199, 24, SPACE_TOP, clip=WIN)
    circle(880, 218, 5, col("#e3d09e"), clip=WIN)
    # ---- Earth, big and unmistakable, clipped by the window
    ex, ey, er = 782, 418, 172
    circle(ex, ey, er + 9, col("#2a6db0"), clip=WIN)
    ellipse_grad(ex, ey, er, er, col("#4aa3ec"), EARTH_DK, clip=WIN)
    # continents: clusters of overlapping blobs, not single ovals
    land = [(696, 322, 56, 34), (742, 306, 44, 28), (668, 356, 38, 40),
            (714, 368, 42, 30), (656, 428, 34, 48), (692, 472, 40, 34),
            (738, 452, 46, 30), (716, 502, 34, 26), (838, 352, 52, 38),
            (882, 386, 40, 34), (820, 402, 38, 30), (884, 458, 42, 32),
            (842, 496, 40, 28), (788, 532, 44, 26), (752, 556, 30, 20)]
    for x, y, rx, ry in land:
        ellipse(x, y, rx, ry, LAND, clip=(ex, ey, er))
    for x, y, rx, ry in [(706, 336, 24, 14), (848, 372, 23, 15),
                         (730, 462, 18, 12), (872, 466, 16, 11),
                         (688, 356, 15, 10), (838, 396, 14, 10)]:
        ellipse(x, y, rx, ry, SAND, clip=(ex, ey, er))
    for x, y, rx, ry in [(682, 312, 22, 14), (824, 338, 20, 13),
                         (786, 518, 22, 13), (664, 452, 18, 22)]:
        ellipse(x, y, rx, ry, LAND_DK, clip=(ex, ey, er))
    # terminator shadow, lower left (under the clouds)
    ellipse(ex - 128, ey + 96, 146, 168, col("#04122e"), alpha=72,
            clip=(ex, ey, er))
    # ice cap + puffy cloud clusters
    ellipse(ex - 6, ey - er + 15, 72, 29, CLOUD, clip=(ex, ey, er))
    for x, y, s in ((688, 386, 1.0), (756, 432, 1.15), (852, 316, 0.9),
                    (816, 492, 1.0), (700, 520, 0.85), (892, 420, 0.8),
                    (768, 348, 0.75)):
        for dx, dy, rx, ry in ((-34, 4, 34, 13), (0, -6, 42, 17),
                               (36, 3, 32, 12), (8, 9, 38, 12)):
            ellipse(x + dx * s, y + dy * s, rx * s, ry * s, CLOUD,
                    clip=(ex, ey, er))
    # atmosphere rim light on the sun side
    arc(ex, ey, er - 3, -95, 55, 7, ATMOS, clip=WIN)
    # glass reflection streak
    arc(cx, cy, r - 26, 168, 232, 13, WHITE, alpha=52, clip=WIN)
    arc(cx, cy, r - 52, 185, 222, 7, WHITE, alpha=40, clip=WIN)
    # frame bolts + highlight
    for i in range(12):
        a = math.radians(i * 30 + 15)
        x, y = cx + (r + 18) * math.cos(a), cy + (r + 18) * math.sin(a)
        circle(x, y, 8, METAL_DK)
        circle(x - 2, y - 2, 3, METAL_LT)
    arc(cx, cy, r + 27, 150, 235, 8, METAL_LT, alpha=170)


def draw_floating_back():
    # a stray narutomaki and an egg drifting behind the corgi
    narutomaki(150, 560, 30, -18)
    egg(905, 770, 34)
    for x, y, r in ((120, 430, 9), (205, 640, 7), (940, 660, 8),
                    (880, 880, 10), (120, 940, 8)):
        droplet(x, y, r)


def droplet(x, y, r):
    circle(x, y, r, AMBER)
    circle(x - r * 0.35, y - r * 0.35, r * 0.32, WHITE)


def narutomaki(x, y, r, tilt=0):
    circle(x, y, r + 4, INK)
    circle(x, y, r, WHITE)
    pts = []
    for i in range(60):
        t = i / 59.0
        a = tilt + t * math.pi * 4.2
        d = r * 0.78 * t
        pts.append((x + d * math.cos(a), y + d * math.sin(a)))
    stamp_path(pts, r * 0.34, PINK_DK)


def egg(x, y, r):
    ellipse(x, y, r + 4, r * 0.82 + 4, INK)
    ellipse(x, y, r, r * 0.82, WHITE)
    circle(x + r * 0.1, y, r * 0.48, YELLOW)
    circle(x - r * 0.08, y - r * 0.16, r * 0.15, col("#ffe08a"))


def draw_corgi_body():
    # backpack peeking out on the left
    rounded_rect(196, 590, 104, 210, 30, INK)
    rounded_rect(204, 598, 88, 194, 24, TEAL_DK)
    rounded_rect(220, 626, 56, 74, 12, TEAL)
    circle(248, 748, 17, RED)
    circle(242, 742, 5, WHITE, alpha=200)
    capsule(232, 598, 208, 512, 9, METAL_DK)          # antenna
    circle(206, 506, 13, RED)
    circle(202, 501, 4, WHITE)
    # famous corgi butt with a heart patch, sticking out left
    ellipse(252, 822, 82, 72, INK)
    ellipse(252, 822, 76, 66, ORANGE)
    heart(240, 818, 40, CREAM)
    ellipse(292, 862, 30, 20, ORANGE_DK)
    # legs: short, dangling, red boots kicked at different angles
    capsule(330, 828, 292, 918, 76, INK)
    capsule(330, 828, 292, 918, 64, SUIT)
    capsule(478, 832, 540, 902, 76, INK)
    capsule(478, 832, 540, 902, 64, SUIT)
    ellipse(282, 936, 52, 34, INK)
    ellipse(282, 934, 46, 29, RED)
    ellipse(266, 924, 20, 10, col("#ff8a7a"))
    ellipse(556, 918, 52, 34, INK)
    ellipse(556, 916, 46, 29, RED)
    ellipse(540, 906, 20, 10, col("#ff8a7a"))
    arc(282, 934, 40, 25, 155, 10, RED_DK)            # boot soles
    arc(556, 916, 40, 25, 155, 10, RED_DK)
    # torso suit
    ellipse(402, 712, 172, 182, INK)
    ellipse(402, 712, 164, 174, SUIT)
    ellipse(402, 762, 118, 116, SUIT_SH)              # belly panel
    ellipse(402, 752, 108, 106, col("#e8eff6"))
    capsule(402, 566, 402, 856, 7, SUIT_DK)           # zipper
    for y in range(592, 850, 34):
        circle(402, y, 4, METAL_DK)
    # orange belt + buckle
    arc(402, 700, 158, 28, 152, 30, ORANGE)
    rounded_rect(374, 838, 56, 34, 9, INK)
    rounded_rect(380, 844, 44, 22, 6, YELLOW)
    # chest control box, low on the belly where the arm cannot hide it
    rounded_rect(440, 672, 104, 88, 16, INK)
    rounded_rect(446, 678, 92, 76, 12, METAL_LT)
    for i, c in enumerate((RED, YELLOW, GREEN)):
        circle(470 + i * 30, 704, 11, c)
        circle(466 + i * 30, 700, 3.5, WHITE)
    rounded_rect(460, 728, 64, 14, 6, TEAL_DK)
    for i in range(4):
        rect(466 + i * 15, 731, 8, 8, ATMOS)
    # mission patch: paw + K-9, high on the chest
    circle(326, 630, 40, INK)
    circle(326, 630, 34, col("#1d3f7d"))
    paw(326, 619, 18, WHITE)
    text(326, 650, "K-9", 2.6, YELLOW)
    # left arm waving / paddling in zero-g
    capsule(256, 672, 176, 742, 84, INK)
    capsule(256, 672, 176, 742, 72, SUIT)
    capsule(202, 718, 188, 732, 76, TEAL)             # cuff stripe
    circle(162, 760, 40, INK)
    circle(162, 760, 34, ORANGE)
    for dx in (-18, 0, 18):                           # toe beans
        ellipse(162 + dx, 742, 8, 11, PINK)
    ellipse(162, 772, 15, 11, PINK)
    # right arm reaching for the chopsticks
    capsule(522, 656, 612, 592, 84, INK)
    capsule(522, 656, 612, 592, 72, SUIT)
    capsule(578, 618, 600, 600, 76, TEAL)


def draw_corgi_head():
    hx, hy = 402, 368
    # ears: tall corgi triangles, right one squished against the glass
    poly([(262, 300), (282, 128), (382, 212)], INK)
    poly([(272, 292), (290, 146), (372, 214)], ORANGE)
    poly([(292, 268), (302, 176), (350, 220)], PINK)
    poly([(452, 206), (548, 128), (552, 302)], INK)
    poly([(460, 212), (538, 146), (542, 292)], ORANGE)
    poly([(482, 220), (524, 178), (526, 268)], PINK)
    # face
    ellipse(hx, hy, 178, 158, INK)
    ellipse(hx, hy, 170, 150, ORANGE)
    ellipse(hx, hy - 96, 118, 62, ORANGE_LT)          # forehead light
    # white blaze + cheeks + muzzle
    ellipse(hx, hy + 66, 128, 92, CREAM)
    ellipse(hx - 108, hy + 44, 58, 66, CREAM)
    ellipse(hx + 108, hy + 44, 58, 66, CREAM)
    poly([(hx - 34, hy - 128), (hx + 34, hy - 128),
          (hx + 20, hy + 30), (hx - 20, hy + 30)], CREAM)
    ellipse(hx, hy + 78, 86, 62, WHITE)
    # blush + freckles
    ellipse(hx - 122, hy + 58, 30, 17, BLUSH, alpha=190)
    ellipse(hx + 122, hy + 58, 30, 17, BLUSH, alpha=190)
    for dx, dy in ((-52, 66), (-38, 78), (52, 66), (38, 78)):
        circle(hx + dx, hy + dy, 3.4, ORANGE_DK)
    # happy raised brows
    arc(hx - 68, hy - 52, 34, 205, 325, 9, ORANGE_DK)
    arc(hx + 68, hy - 52, 34, 215, 335, 9, ORANGE_DK)
    # big shiny eyes, glancing down-right at the noodles
    for dx in (-68, 68):
        ellipse(hx + dx, hy - 12, 21, 27, INK)
        circle(hx + dx + 7, hy - 24, 7.5, WHITE)
        circle(hx + dx - 6, hy + 2, 3.6, WHITE)
    # nose
    ellipse(hx, hy + 52, 31, 22, INK)
    ellipse(hx - 10, hy + 44, 11, 6, col("#5a6a8a"))
    # open slurping mouth, offset toward the noodles
    ellipse(hx + 40, hy + 108, 40, 31, INK)
    ellipse(hx + 40, hy + 106, 34, 26, col("#7a2e35"))
    ellipse(hx + 40, hy + 122, 24, 13, PINK_DK)       # tongue
    arc(hx - 34, hy + 88, 30, 30, 130, 8, INK)        # smile crease
    # helmet: tint, rim, collar, shine
    circle(hx, hy - 6, 224, GLASS, alpha=26)
    ring(hx, hy - 6, 228, 228, 13, METAL)
    arc(hx, hy - 6, 221, 140, 245, 10, WHITE, alpha=150)
    arc(hx, hy - 6, 196, 165, 228, 16, WHITE, alpha=90)
    arc(hx, hy - 6, 205, -38, 18, 9, WHITE, alpha=70)
    ellipse(hx, hy + 196, 132, 40, INK)               # neck collar
    ellipse(hx, hy + 190, 124, 34, METAL)
    ellipse(hx, hy + 184, 108, 26, METAL_LT)
    circle(hx - 88, hy + 192, 10, RED)
    circle(hx + 88, hy + 192, 10, TEAL)
    # one rogue noodle stuck to the outside of the glass, sliding down
    curve((216, 268), (188, 322), (196, 372), (228, 402), 11, NOODLE_DK)
    curve((216, 268), (188, 322), (196, 372), (228, 402), 7, NOODLE)
    droplet(234, 416, 8)


def noodle_strand(p0, p1, p2, p3, width=8):
    pts = bez(p0, p1, p2, p3, 46)
    wavy = []
    for i, (x, y) in enumerate(pts):
        wavy.append((x + 7 * math.sin(i * 0.85), y))
    stamp_path(wavy, width + 4, NOODLE_DK)
    stamp_path(wavy, width, NOODLE)


def draw_ramen():
    # strands first (behind cup rim, into the mouth)
    noodle_strand((668, 668), (600, 560), (540, 520), (452, 478), 9)
    noodle_strand((640, 660), (566, 586), (520, 548), (458, 492), 8)
    noodle_strand((700, 664), (646, 566), (596, 522), (470, 486), 7)
    noodle_strand((618, 672), (548, 622), (512, 596), (462, 506), 6)
    # chopsticks pinching the bundle, tips near the mouth
    capsule(648, 606, 492, 462, 13, BROWN_DK)
    capsule(648, 606, 492, 462, 8, BROWN)
    capsule(664, 584, 512, 448, 13, BROWN_DK)
    capsule(664, 584, 512, 448, 8, col("#a8743f"))
    # paw gripping the sticks
    circle(632, 596, 42, INK)
    circle(632, 596, 36, ORANGE)
    for dx, dy in ((-20, -16), (2, -24), (22, -14)):
        ellipse(632 + dx, 596 + dy, 9, 12, ORANGE_LT)
    ellipse(618, 612, 15, 11, PINK)
    # ---- the cup, floating and tilted by its own little shadow
    ellipse(688, 858, 108, 24, col("#04122e"), alpha=90)
    poly([(588, 664), (788, 664), (748, 852), (628, 852)], INK)
    poly([(596, 672), (780, 672), (742, 844), (634, 844)], RED)
    poly([(610, 742), (766, 742), (752, 812), (624, 812)], CREAM)
    poly([(596, 672), (780, 672), (776, 706), (600, 706)], RED_DK)
    # broth surface + noodle mound
    ellipse(688, 668, 100, 30, INK)
    ellipse(688, 666, 94, 26, BROTH)
    for i in range(5):
        arc(640 + i * 24, 664 - (i % 2) * 6, 17, 180, 360, 8, NOODLE)
    narutomaki(726, 656, 17, 0.6)
    for x, y in ((628, 660), (664, 652), (700, 674)):
        ring(x, y, 8, 6, 4, GREEN)
    # label
    ellipse(688, 778, 54, 40, WHITE)
    ring(688, 778, 54, 40, 5, RED)
    paw(688, 764, 16, RED)
    text(688, 794, "RAMEN", 2.4, RED_DK)
    # short steam curls escaping sideways in zero-g
    for x, y, s in ((688, 632, -1), (758, 638, 1)):
        curve((x, y), (x + 20 * s, y - 20), (x - 20 * s, y - 38),
              (x + 6 * s, y - 58), 8, WHITE, alpha=130)


def draw_floating_front():
    narutomaki(822, 596, 34, 1.2)
    # shrimp doing a backflip beside the cup
    arc(892, 692, 32, -40, 210, 25, PINK)
    for a in (10, 60, 110, 160):
        x = 892 + 32 * math.cos(math.radians(a))
        y = 692 + 32 * math.sin(math.radians(a))
        capsule(x, y, 892 + 19 * math.cos(math.radians(a)),
                692 + 19 * math.sin(math.radians(a)), 6, PINK_DK)
    poly([(922, 672), (952, 654), (944, 686)], PINK_DK)
    # green-onion rings + broth droplets + a heart-shaped bubble
    for x, y in ((560, 392), (596, 452), (770, 560), (500, 620), (862, 700)):
        ring(x, y, 11, 9, 5, GREEN)
    for x, y, r in ((540, 470, 10), (600, 540, 8), (730, 600, 9),
                    (470, 580, 7), (810, 660, 8), (420, 640, 7)):
        droplet(x, y, r)
    heart(138, 452, 26, PINK)
    heart(130, 444, 9, WHITE)
    sparkle(250, 560, 13, YELLOW)
    sparkle(900, 330, 12, WHITE)
    sparkle(120, 360, 11, ATMOS)


def draw_bubble():
    # thought bubble: SLURP!
    for x, y, r in ((238, 300, 15), (206, 262, 22), (176, 224, 30)):
        circle(x, y, r + 4, INK)
        circle(x, y, r, WHITE)
    blobs = [(150, 128, 62), (96, 152, 46), (206, 152, 46), (150, 168, 54)]
    for x, y, r in blobs:
        circle(x, y, r + 5, INK)
    for x, y, r in blobs:
        circle(x, y, r, WHITE)
    text(150, 146, "SLURP!", 4.6, INK)


def render():
    draw_wall()
    draw_window_and_earth()
    draw_floating_back()
    draw_corgi_body()
    draw_corgi_head()
    draw_ramen()
    draw_floating_front()
    draw_bubble()


# ------------------------------------------------------------------ output
def downscale():
    out = bytearray(SIZE * SIZE * 3)
    stride = CW * 3
    for y in range(SIZE):
        src = (2 * y) * stride
        dst = y * SIZE * 3
        for x in range(SIZE):
            i = src + 6 * x
            j = dst + 3 * x
            out[j] = (BUF[i] + BUF[i + 3] + BUF[i + stride]
                      + BUF[i + stride + 3] + 2) // 4
            out[j + 1] = (BUF[i + 1] + BUF[i + 4] + BUF[i + stride + 1]
                          + BUF[i + stride + 4] + 2) // 4
            out[j + 2] = (BUF[i + 2] + BUF[i + 5] + BUF[i + stride + 2]
                          + BUF[i + stride + 5] + 2) // 4
    return out


def write_png(path, pixels):
    # Filter type 0 on every row measured smallest for this flat-colour
    # art (the Sub/Up/Paeth filters all made the file bigger).
    raw = bytearray()
    row = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * row:(y + 1) * row]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main(argv):
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    render()
    write_png(out_path, downscale())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
