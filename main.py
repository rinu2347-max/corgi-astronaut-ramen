#!/usr/bin/env python3
"""Corgi astronaut slurping ramen in zero gravity.

One square 1024x1024 PNG drawn entirely with the Python standard
library (zlib/struct only, no Pillow, no dependencies). Flat vector
shapes are rasterised at 2x and box-downsampled for clean edges:
a chubby orange-and-white corgi in an open white-and-orange astronaut
helmet, noodles floating in a wavy zero-gravity curve from a floating
ramen cup to its mouth, chopsticks in one paw, broth droplets and
carrot slices drifting around, and a round capsule window showing
blue Earth behind it. No text anywhere.
"""
import math
import os
import struct
import sys
import zlib
from pathlib import Path

W = H = 1024
S = 2                      # supersample factor
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def blend(px, py, col, a):
    if a >= 255:
        i = (py * SW + px) * 3
        buf[i], buf[i + 1], buf[i + 2] = col
    elif a > 0:
        i = (py * SW + px) * 3
        ia = 255 - a
        buf[i] = (col[0] * a + buf[i] * ia) // 255
        buf[i + 1] = (col[1] * a + buf[i + 1] * ia) // 255
        buf[i + 2] = (col[2] * a + buf[i + 2] * ia) // 255


def in_clip(x, y, clip):
    if clip is None:
        return True
    cx, cy, r = clip
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r



def _fill_span(py, xa, xb, col, a, cl):
    """Fill horizontal span [xa,xb] on row py, honouring alpha/clip."""
    if cl is not None:
        cx, cy, r = cl
        dy = py - cy
        if abs(dy) > r:
            return
        dx = int(math.sqrt(r * r - dy * dy))
        xa, xb = max(xa, int(cx) - dx), min(xb, int(cx) + dx)
    xa, xb = max(0, xa), min(SW - 1, xb)
    if xb < xa:
        return
    if a >= 255:
        i = (py * SW + xa) * 3
        buf[i:i + (xb - xa + 1) * 3] = bytes(col) * (xb - xa + 1)
    elif a > 0:
        for px in range(xa, xb + 1):
            blend(px, py, col, a)


def ellipse(cx, cy, rx, ry, col, a=255, clip=None, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    cl = None if clip is None else (clip[0] * S, clip[1] * S, clip[2] * S)
    if rot:
        rad = max(rx, ry)
        x0, x1 = max(0, int(cx - rad - 1)), min(SW - 1, int(cx + rad + 1))
        y0, y1 = max(0, int(cy - rad - 1)), min(SH - 1, int(cy + rad + 1))
        ca, sa = math.cos(rot), math.sin(rot)
        for py in range(y0, y1 + 1):
            dy = py - cy
            for px in range(x0, x1 + 1):
                dx = px - cx
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1.0 and in_clip(px, py, cl):
                    blend(px, py, col, a)
        return
    y0, y1 = max(0, int(cy - ry)), min(SH - 1, int(cy + ry))
    for py in range(y0, y1 + 1):
        dy = (py - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        _fill_span(py, int(math.ceil(cx - dx)), int(cx + dx), col, a, cl)


def circle(cx, cy, r, col, a=255, clip=None):
    ellipse(cx, cy, r, r, col, a, clip)



def ring(cx, cy, rx, ry, thick, col, a=255, clip=None):
    """Elliptical outline of given thickness (design units)."""
    cx, cy, rx, ry, t = cx * S, cy * S, rx * S, ry * S, thick * S
    cl = None if clip is None else (clip[0] * S, clip[1] * S, clip[2] * S)
    rxo, ryo = rx + t / 2, ry + t / 2
    rxi, ryi = max(rx - t / 2, 0.0), max(ry - t / 2, 0.0)
    y0, y1 = max(0, int(cy - ryo)), min(SH - 1, int(cy + ryo))
    for py in range(y0, y1 + 1):
        dy = (py - cy) / ryo
        if abs(dy) > 1:
            continue
        dxo = rxo * math.sqrt(1 - dy * dy)
        xa, xb = int(math.ceil(cx - dxo)), int(cx + dxo)
        if ryi > 0 and abs(py - cy) < ryi:
            dyi = (py - cy) / ryi
            dxi = rxi * math.sqrt(1 - dyi * dyi)
            _fill_span(py, xa, int(math.ceil(cx - dxi)) - 1, col, a, cl)
            _fill_span(py, int(cx + dxi) + 1, xb, col, a, cl)
        else:
            _fill_span(py, xa, xb, col, a, cl)


def polygon(pts, col, a=255, clip=None):
    pts = [(x * S, y * S) for x, y in pts]
    cl = None if clip is None else (clip[0] * S, clip[1] * S, clip[2] * S)
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(SH - 1, int(max(ys)))
    n = len(pts)
    for py in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= py < y2p) or (y2p <= py < y1p):
                xs.append(x1 + (py - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _fill_span(py, int(xs[i]), int(xs[i + 1]), col, a, cl)


def capsule(x1, y1, x2, y2, thick, col, a=255, clip=None):
    x1, y1, x2, y2, t = x1 * S, y1 * S, x2 * S, y2 * S, thick * S / 2
    cl = None if clip is None else (clip[0] * S, clip[1] * S, clip[2] * S)
    x0 = max(0, int(min(x1, x2) - t - 1)); x1b = min(SW - 1, int(max(x1, x2) + t + 1))
    y0 = max(0, int(min(y1, y2) - t - 1)); y1b = min(SH - 1, int(max(y1, y2) + t + 1))
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1.0
    for py in range(y0, y1b + 1):
        for px in range(x0, x1b + 1):
            u = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
            ex, ey = x1 + u * dx - px, y1 + u * dy - py
            if ex * ex + ey * ey <= t * t and in_clip(px, py, cl):
                blend(px, py, col, a)


def polyline(pts, thick, col, a=255, clip=None):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                thick, col, a, clip)


def bezier(p0, p1, p2, p3, thick, col, a=255, clip=None, steps=30):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    polyline(pts, thick, col, a, clip)
    return pts


def arc(cx, cy, rx, ry, a0, a1, thick, col, a=255):
    pts = []
    steps = 54
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    polyline(pts, thick, col, a)



def rounded_rect(x, y, w, h, r, col, a=255):
    x, y, w, h, r = x * S, y * S, w * S, h * S, r * S
    y0, y1 = max(0, int(y)), min(SH - 1, int(y + h))
    for py in range(y0, y1 + 1):
        qy = max(y + r - py, 0, py - (y + h - r))
        if qy > r:
            continue
        dx = math.sqrt(max(r * r - qy * qy, 0)) if qy else r
        _fill_span(py, int(math.ceil(x + r - dx)), int(x + w - r + dx),
                   col, a, None)


def sparkle(cx, cy, r, col, a=255):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], col, a)


# ---------------------------------------------------------------- palette
TEAL_D = C("#05262e"); TEAL = C("#0a3d47"); TEAL_L = C("#125763")
PANEL = C("#0e4a56"); PANEL_D = C("#083039")
METAL = C("#c7d3d8"); METAL_D = C("#7e939c"); METAL_L = C("#eef4f6")
SPACE = C("#071528"); EARTH = C("#1d7fd1"); EARTH_L = C("#4db3f2")
LAND = C("#3fae6a"); LAND_L = C("#7ed491"); CLOUD = C("#ffffff")
ORANGE = C("#e8893a"); ORANGE_D = C("#c96a24"); ORANGE_L = C("#f7a856")
CREAM = C("#fff3e2"); WHITE = C("#ffffff"); PINK = C("#f6a8b8")
PINK_D = C("#e87d95"); DARK = C("#2b1c14"); NOSE = C("#33231d")
MOUTH = C("#7c2d2d"); TONGUE = C("#f28ba0")
SUIT = C("#f4f6f7"); SUIT_SH = C("#cfdde2"); SUIT_OR = C("#f2762e")
NOODLE = C("#ffd873"); NOODLE_D = C("#f2b84b"); BROTH = C("#e08a2e")
CUP = C("#fff7ea"); CUP_OR = C("#f2762e"); CUP_TEAL = C("#15919b")
WOOD = C("#8a5a33"); WOOD_D = C("#6e4525")
CARROT = C("#f5822a"); PEA = C("#57b84c"); GLASS = C("#bfeaf2")


def background():
    top, bot = TEAL_D, TEAL_L
    for py in range(SH):
        t = py / SH
        col = bytes((int(top[0] + (bot[0] - top[0]) * t),
                     int(top[1] + (bot[1] - top[1]) * t),
                     int(top[2] + (bot[2] - top[2]) * t)))
        row = col * SW
        buf[py * SW * 3:(py + 1) * SW * 3] = row
    # capsule wall panels
    rounded_rect(28, 28, 968, 968, 64, PANEL, 120)
    ring(512, 512, 470, 470, 6, TEAL_L, 160)
    for x in (70, 954):
        for y in range(150, 900, 125):
            circle(x, y, 9, METAL_D)
            circle(x - 3, y - 3, 3, METAL_L)
    # hose curving along the bottom
    bezier((90, 960), (300, 880), (700, 1010), (950, 920), 26, METAL_D)
    bezier((90, 960), (300, 880), (700, 1010), (950, 920), 12, METAL)
    # tiny stars / dust in the cabin air
    for x, y, r in ((120, 120, 5), (250, 80, 4), (90, 330, 4), (950, 90, 5),
                    (960, 470, 4), (180, 470, 3), (880, 880, 4), (60, 900, 3)):
        circle(x, y, r, CLOUD, 150)


def window():
    cx, cy, r = 782, 252, 178
    circle(cx, cy, r + 26, METAL_D)
    circle(cx, cy, r + 14, METAL)
    clip = (cx, cy, r)
    circle(cx, cy, r, SPACE)
    for x, y, sr in ((660, 150, 4), (700, 330, 3), (900, 130, 5),
                     (640, 260, 3), (930, 300, 3), (730, 110, 3)):
        circle(x, y, sr, WHITE, 220, clip)
    sparkle(672, 196, 14, WHITE, 220)
    # Earth, clipped by the window
    ex, ey, er = 838, 338, 168
    circle(ex, ey, er, EARTH, clip=clip)
    ellipse(ex - 70, ey - 60, 78, 52, LAND, clip=clip, rot=-0.5)
    ellipse(ex + 55, ey - 95, 62, 40, LAND_L, clip=clip, rot=0.4)
    ellipse(ex + 20, ey + 55, 88, 55, LAND, clip=clip, rot=0.3)
    ellipse(ex - 105, ey + 45, 45, 32, LAND_L, clip=clip, rot=-0.3)
    for dx, dy, rx, ry in ((-90, -105, 70, 20), (40, -40, 90, 24),
                           (-30, 105, 100, 26), (95, 30, 60, 18)):
        ellipse(ex + dx, ey + dy, rx, ry, CLOUD, 215, clip=clip, rot=-0.15)
    # atmosphere rim + glass shine
    ring(cx, cy, r - 4, r - 4, 8, EARTH_L, 130)
    arc(cx, cy, r - 34, r - 34, math.radians(115), math.radians(195),
        16, WHITE, 90)
    ring(cx, cy, r + 14, r + 14, 6, METAL_L)
    for ang in range(0, 360, 45):
        bx = cx + (r + 20) * math.cos(math.radians(ang))
        by = cy + (r + 20) * math.sin(math.radians(ang))
        circle(bx, by, 8, METAL_D)
        circle(bx - 2, by - 2, 3, METAL_L)


def suit_and_body():
    # chubby suit torso
    ellipse(428, 930, 345, 285, SUIT)
    ellipse(428, 905, 250, 205, SUIT)
    # chest control pack
    rounded_rect(318, 812, 220, 142, 34, C("#d9e9ee"))
    ring(428, 883, 104, 65, 7, METAL_D)
    rounded_rect(348, 840, 72, 52, 14, CUP_TEAL)
    circle(384, 866, 17, EARTH_L)
    ellipse(378, 860, 12, 8, LAND_L)
    for i, col in enumerate((C("#ff7d6b"), C("#ffd166"), C("#57e6a9"))):
        circle(462 + i * 34, 858, 13, col)
        circle(458 + i * 34, 854, 4, WHITE, 210)
    rounded_rect(448, 894, 72, 16, 8, METAL_D)
    rounded_rect(448, 920, 52, 16, 8, SUIT_OR)
    # orange suit stripes
    arc(428, 930, 320, 262, math.radians(18), math.radians(72), 30, SUIT_OR)
    arc(428, 930, 320, 262, math.radians(108), math.radians(162), 30, SUIT_OR)
    # left arm resting low, paw out
    capsule(205, 790, 155, 925, 132, SUIT_SH)
    capsule(205, 790, 155, 925, 112, SUIT)
    capsule(178, 862, 162, 905, 118, SUIT_OR)
    ellipse(150, 932, 62, 50, ORANGE)
    ellipse(150, 942, 40, 32, CREAM)
    for dx in (-30, 0, 30):
        capsule(150 + dx, 908, 150 + dx, 926, 7, ORANGE_D)


def corgi_head():
    # upright ears (behind helmet rim)
    polygon([(190, 352), (204, 140), (390, 252)], ORANGE_D)
    polygon([(668, 352), (654, 140), (468, 252)], ORANGE_D)
    polygon([(200, 342), (214, 156), (380, 254)], ORANGE)
    polygon([(658, 342), (644, 156), (478, 254)], ORANGE)
    polygon([(232, 316), (244, 190), (344, 264)], PINK)
    polygon([(626, 316), (614, 190), (514, 264)], PINK)
    polygon([(238, 312), (248, 196), (292, 252)], PINK_D, 120)
    polygon([(620, 312), (610, 196), (566, 252)], PINK_D, 120)
    # big round face
    ellipse(429, 452, 292, 268, ORANGE)
    # cheek fluff
    ellipse(168, 520, 72, 110, ORANGE, rot=0.35)
    ellipse(690, 520, 72, 110, ORANGE, rot=-0.35)
    ellipse(196, 592, 44, 64, CREAM, rot=0.3)
    ellipse(662, 592, 44, 64, CREAM, rot=-0.3)
    # white blaze up the forehead
    ellipse(429, 318, 54, 118, CREAM)
    ellipse(429, 238, 40, 52, CREAM)
    # muzzle
    ellipse(429, 588, 196, 142, CREAM)
    ellipse(429, 640, 150, 96, WHITE)
    # rosy cheeks
    ellipse(252, 566, 52, 34, PINK, 165, rot=-0.2)
    ellipse(606, 566, 52, 34, PINK, 165, rot=0.2)
    # happy raised brows
    arc(316, 352, 62, 40, math.radians(195), math.radians(330), 15, ORANGE_D)
    arc(542, 352, 62, 40, math.radians(210), math.radians(345), 15, ORANGE_D)
    # big shiny eyes, looking toward the noodles (right)
    for ex in (316, 542):
        ellipse(ex, 428, 47, 58, DARK)
        ellipse(ex + 13, 448, 30, 38, C("#4a2f1d"))
        circle(ex + 16, 408, 15, WHITE)
        circle(ex - 12, 452, 8, WHITE, 230)
        arc(ex, 424, 52, 62, math.radians(180), math.radians(330), 9, DARK)
    # nose
    ellipse(429, 540, 56, 40, NOSE)
    ellipse(410, 526, 20, 12, WHITE, 190, rot=-0.4)
    capsule(429, 576, 429, 600, 9, ORANGE_D)
    # open slurping mouth, offset toward the cup
    ellipse(478, 656, 74, 58, MOUTH, rot=-0.15)
    ellipse(482, 684, 52, 30, TONGUE, rot=-0.1)
    arc(478, 656, 76, 60, math.radians(300), math.radians(120), 10, ORANGE_D)


def helmet():
    # open glass dome: arc over the top, face fully visible
    arc(429, 452, 360, 344, math.radians(168), math.radians(372),
        20, C("#8fc7d4"))
    arc(429, 452, 360, 344, math.radians(185), math.radians(300),
        9, C("#e6f7fa"))
    # shine streak on the glass
    arc(429, 452, 326, 310, math.radians(205), math.radians(248),
        20, C("#cfeef4"))
    # side hinges + rim ends
    for hx in (72, 786):
        circle(hx, 500, 42, METAL)
        ring(hx, 500, 42, 42, 8, METAL_D)
        circle(hx, 500, 17, SUIT_OR)
        circle(hx - 5, 494, 6, WHITE, 220)
    # neck collar ring the helmet locks into
    arc(429, 712, 268, 78, math.radians(8), math.radians(172), 50, METAL)
    arc(429, 712, 268, 78, math.radians(8), math.radians(172), 50, METAL)
    arc(429, 730, 268, 78, math.radians(20), math.radians(160), 15, SUIT_OR)
    for ang in (35, 65, 90, 115, 145):
        bx = 429 + 268 * math.cos(math.radians(ang))
        by = 712 + 78 * math.sin(math.radians(ang))
        circle(bx, by, 10, METAL_D)
        circle(bx - 3, by - 3, 4, METAL_L)


def arm_chopsticks_cup():
    # right arm reaching out to the floating cup
    capsule(628, 848, 700, 688, 136, SUIT_SH)
    capsule(628, 848, 700, 688, 116, SUIT)
    capsule(684, 726, 700, 688, 120, SUIT_OR)
    # chopsticks from paw up to the noodle bundle above the cup
    capsule(668, 700, 848, 552, 14, WOOD)
    capsule(700, 716, 886, 570, 14, WOOD_D)
    capsule(668, 700, 848, 552, 5, C("#b07f4a"))
    # paw gripping chopsticks, clear of the cup
    ellipse(694, 668, 60, 52, ORANGE, rot=-0.4)
    ellipse(700, 684, 40, 32, CREAM, rot=-0.4)
    for dx, dy in ((-28, -20), (0, -34), (30, -24)):
        ellipse(694 + dx, 660 + dy, 21, 17, ORANGE_L, rot=-0.4)

    # floating ramen cup, tilted in zero gravity
    cx, cy = 852, 716
    polygon([(cx - 118, cy - 62), (cx + 118, cy - 62),
             (cx + 82, cy + 138), (cx - 82, cy + 138)], CUP)
    polygon([(cx - 118, cy - 62), (cx + 118, cy - 62),
             (cx + 106, cy + 8), (cx - 106, cy + 8)], CUP_OR)
    polygon([(cx - 96, cy + 52), (cx + 96, cy + 52),
             (cx + 88, cy + 96), (cx - 88, cy + 96)], CUP_TEAL)
    ellipse(cx, cy + 138, 82, 20, C("#e8dcc6"))
    # soup surface with swirls, egg and greens
    ellipse(cx, cy - 62, 118, 34, BROTH)
    ellipse(cx, cy - 66, 102, 27, C("#f0a83e"))
    arc(cx - 34, cy - 66, 44, 13, math.radians(10), math.radians(320),
        8, NOODLE)
    arc(cx + 44, cy - 60, 34, 10, math.radians(190), math.radians(520),
        8, NOODLE)
    ellipse(cx - 58, cy - 72, 27, 15, WHITE)          # egg white
    circle(cx - 58, cy - 74, 11, C("#ffb52e"))        # yolk
    for dx, dy in ((18, -78), (66, -66), (-6, -52)):
        circle(cx + dx, cy + dy, 9, PEA)
        circle(cx + dx - 3, cy + dy - 3, 3, C("#a5e89b"))
    ring(cx, cy - 62, 118, 34, 9, CUP_OR)
    # steam curls drifting sideways (zero-g)
    bezier((cx - 70, cy - 120), (cx - 110, cy - 170), (cx - 30, cy - 190),
           (cx - 66, cy - 238), 11, C("#cfeef4"))
    bezier((cx + 66, cy - 116), (cx + 104, cy - 160), (cx + 34, cy - 186),
           (cx + 70, cy - 228), 11, C("#a8d4de"))


def noodles():
    # bundle pinched by the chopsticks, above the cup
    for i in range(7):
        x = 838 + i * 9
        bezier((x, 560), (x - 16, 610), (x + 14, 640), (x - 4, 700),
               9, NOODLE if i % 2 else NOODLE_D)
    ellipse(866, 560, 42, 26, NOODLE)
    ellipse(866, 552, 34, 18, C("#ffe39a"))
    # the great zero-gravity curve: cup -> wavy arc -> corgi mouth
    strands = [
        ((806, 664), (676, 786), (598, 548), (494, 652), NOODLE, 15),
        ((824, 648), (700, 748), (616, 520), (504, 636), NOODLE_D, 12),
        ((790, 684), (652, 812), (578, 584), (486, 670), C("#ffe39a"), 11),
        ((838, 636), (724, 716), (640, 500), (514, 624), NOODLE, 10),
    ]
    for p0, p1, p2, p3, col, t in strands:
        bezier(p0, p1, p2, p3, t, col)
    # a loose loop that escaped, floating free
    arc(724, 452, 46, 36, math.radians(0), math.radians(330), 11, NOODLE)
    bezier((692, 476), (668, 514), (696, 542), (678, 578), 10, NOODLE_D)
    # noodle tips entering the mouth, lips over them
    capsule(520, 640, 486, 652, 13, NOODLE)
    capsule(516, 662, 488, 664, 11, NOODLE_D)
    arc(478, 656, 76, 60, math.radians(315), math.radians(95), 11, PINK_D)


def floating_bits():
    # broth droplets drifting up
    for x, y, r in ((700, 600, 13), (636, 668, 10), (742, 500, 9),
                    (580, 560, 8), (902, 470, 11), (950, 580, 8),
                    (660, 380, 7), (560, 760, 9), (756, 842, 8),
                    (618, 470, 6)):
        circle(x, y, r, BROTH)
        circle(x - r // 3, y - r // 3, max(2, r // 3), C("#ffd9a0"))
    # carrot slices with green tops
    for x, y, r in ((132, 318, 24), (936, 664, 22), (640, 108, 20)):
        circle(x, y, r, CARROT)
        ring(x, y, r - 6, r - 6, 6, C("#ffb066"))
        circle(x, y, 6, C("#ffd9a0"))
        capsule(x, y - r, x - 8, y - r - 18, 8, PEA)
        capsule(x, y - r, x + 9, y - r - 16, 8, PEA)
    # peas + spring onion rings
    for x, y in ((150, 210), (960, 790), (96, 640), (330, 92)):
        circle(x, y, 13, PEA)
        circle(x - 4, y - 4, 4, C("#a5e89b"))
    for x, y in ((596, 806), (912, 380), (120, 430)):
        ring(x, y, 15, 15, 8, C("#7ed491"))
    # sparkles of pure joy
    for x, y, r, col in ((150, 140, 26, C("#ffd166")), (566, 96, 20, WHITE),
                         (958, 150, 18, C("#ffd166")), (120, 540, 18, WHITE),
                         (706, 852, 20, C("#ffd166"))):
        sparkle(x, y, r, col, 235)


def draw():
    background()
    window()
    suit_and_body()
    corgi_head()
    helmet()
    arm_chopsticks_cup()
    noodles()
    capsule(656, 668, 846, 548, 14, WOOD)
    capsule(688, 690, 884, 566, 14, WOOD_D)
    capsule(656, 668, 846, 548, 5, C("#b07f4a"))
    for dx, dy in ((-30, -14), (-2, -28), (28, -18)):
        ellipse(694 + dx, 664 + dy, 20, 16, ORANGE_L, rot=-0.4)
    floating_bits()


def png_bytes():
    # box-downsample 2x -> 1x
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    here = Path(__file__).resolve().parent
    targets = []
    out = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out:
        targets.append(Path(out) / "entry.png")
    targets.append(Path("/output/entry.png"))
    targets.append(here / "output" / "entry.png")
    targets.append(here / "entry.png")
    ok = 0
    for t in targets:
        try:
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(data)
            if t.read_bytes() == data:
                ok += 1
        except OSError:
            continue
    print(f"entry.png {W}x{H} {len(data)} bytes, wrote {ok} copie(s)",
          file=sys.stderr)
    return 0 if ok >= 1 else 1


if __name__ == "__main__":
    raise SystemExit(main())
