#!/usr/bin/env python3
"""The Serious Foam Inspector.

A huge, focused Shiba Inu barista pours a thick stream of steamed milk
into an oversized ceramic cup, landing a bold cream heart in the latte
art -- while one foam bubble balances, unnoticed, on the tip of its nose.
Bright warm morning cafe, bold flat shapes, dark outlines.

Pure Python standard library: shapes are rasterised on a 2x supersampled
canvas, box-downsampled for anti-aliased edges, and written with a
hand-rolled PNG encoder (zlib + struct). No Pillow, no image assets.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

CREAM = (255, 243, 222); PEACH = (255, 214, 170); WALL = (255, 228, 196)
WALL_D = (248, 205, 158); WOOD = (166, 106, 62); WOOD_D = (128, 76, 42)
INK = (74, 44, 28); FUR = (232, 154, 74); FUR_D = (205, 122, 52)
FUR_L = (250, 226, 188); PINK = (244, 150, 140); TEAL = (28, 138, 140)
TEAL_D = (18, 104, 110); RED = (214, 64, 52); STEEL = (196, 206, 214)
STEEL_D = (140, 154, 166); COFFEE = (146, 84, 44); COFFEE_D = (110, 60, 30)
FOAM = (255, 250, 238); GOLD = (246, 190, 84); LEAF = (96, 160, 92)
SKY = (176, 224, 240); WHITE = (255, 255, 255)


def _row(y, x0, x1, col, alpha):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    r, g, b = col
    base = (y * SW + x0) * 3
    if alpha >= 255:
        seg = bytes((r, g, b)) * (x1 - x0 + 1)
        buf[base:base + len(seg)] = seg
    else:
        a = alpha / 255.0; ia = 1.0 - a
        for i in range(base, base + (x1 - x0 + 1) * 3, 3):
            buf[i] = int(r * a + buf[i] * ia)
            buf[i + 1] = int(g * a + buf[i + 1] * ia)
            buf[i + 2] = int(b * a + buf[i + 2] * ia)


def rect(x, y, w, h, col, alpha=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _row(yy, int(x * SS), int((x + w) * SS) - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _row(yy, int(cx - dx), int(cx + dx), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def polygon(points, col, alpha=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _row(yy, int(nodes[i]), int(nodes[i + 1]), col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)


def polyline(points, width, col, alpha=255):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, col, alpha)


def bezier(p0, p1, p2, p3, width, col, alpha=255, steps=48):
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps; u = 1 - t
        x = u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]
        y = u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]
        line(prev[0], prev[1], x, y, width, col, alpha)
        prev = (x, y)


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=255, steps=64):
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, col, alpha)
        prev = p


def heart(cx, cy, s, col, alpha=255):
    pts = []
    for i in range(73):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    polygon(pts, col, alpha)


def paw(cx, cy, s, col, alpha=255):
    ellipse(cx, cy + 8*s, 15*s, 12*s, col, alpha)
    for dx, dy in ((-17, -6), (-6, -13), (6, -13), (17, -6)):
        ellipse(cx + dx*s, cy + dy*s, 6*s, 8*s, col, alpha)


def sparkle(cx, cy, r, col, alpha=255):
    polygon([(cx, cy-r), (cx+r*0.22, cy-r*0.22), (cx+r, cy),
             (cx+r*0.22, cy+r*0.22), (cx, cy+r), (cx-r*0.22, cy+r*0.22),
             (cx-r, cy), (cx-r*0.22, cy-r*0.22)], col, alpha)


def heart_flat(cx, cy, sx, sy, col, alpha=255):
    pts = []
    for i in range(73):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = 13*math.cos(t) - 5*math.cos(2*t) - 2*math.cos(3*t) - math.cos(4*t)
        pts.append((cx + x * sx / 16, cy - y * sy / 16))
    polygon(pts, col, alpha)


# ------------------------------------------------------------------- scene
def draw_background():
    rect(0, 0, W, H, WALL)
    for i in range(24):  # soft warm vertical gradient
        rect(0, i * 32, W, 32, PEACH, alpha=int(90 * (1 - i / 24)))
    # big peach arch framing the barista
    ellipse(420, 430, 360, 400, (255, 196, 148))
    ellipse(420, 430, 330, 372, (255, 222, 182))
    # arched window, top right, morning sun
    rrect(788, 56, 196, 300, 90, INK)
    rrect(798, 66, 176, 280, 82, SKY)
    circle(918, 150, 42, GOLD)
    ellipse(852, 196, 52, 22, WHITE, 220)
    ellipse(892, 182, 40, 18, WHITE, 220)
    line(886, 66, 886, 346, 10, INK)
    line(798, 212, 974, 212, 10, INK)
    # shelf with cups, top left
    rect(44, 238, 250, 16, WOOD_D)
    for i, c in enumerate((TEAL, RED, GOLD)):
        x = 66 + i * 78
        rrect(x, 188, 54, 50, 10, c)
        arc(x + 58, 212, 16, 15, -80, 80, 8, c)
        ellipse(x + 27, 190, 27, 7, COFFEE)
    # hanging lamps
    for x in (150, 700):
        line(x, 0, x, 74, 6, INK)
        polygon([(x - 52, 128), (x + 52, 128), (x + 26, 72), (x - 26, 72)], TEAL_D)
        circle(x, 134, 17, GOLD)
        circle(x, 134, 34, GOLD, 60)
    # menu board
    rrect(52, 330, 150, 196, 14, INK)
    rrect(62, 340, 130, 176, 10, (64, 84, 78))
    heart(127, 392, 26, FOAM)
    for i, wdt in enumerate((86, 64, 92, 52)):
        rrect(84, 438 + i * 20, wdt, 8, 4, FOAM, 200)
    # plant, right edge
    polygon([(946, 560), (1010, 560), (998, 640), (958, 640)], RED)
    for dx, dy, r in ((-26, -46, 34), (6, -74, 40), (36, -40, 32), (0, -30, 36)):
        ellipse(978 + dx, 560 + dy, r, r * 0.72, LEAF)
    sparkle(742, 150, 20, GOLD)
    sparkle(96, 110, 16, GOLD)
    sparkle(958, 700, 18, GOLD)


def draw_tail_and_body():
    # curled shiba tail, left side -- the breed signature
    circle(192, 700, 86, INK)
    circle(192, 700, 78, FUR)
    ellipse(216, 664, 44, 36, FUR_L)
    arc(216, 672, 32, 28, 190, 500, 13, FUR_D)
    # torso
    polygon([(238, 1024), (262, 600), (340, 520), (540, 520),
             (622, 600), (648, 1024)], INK)
    polygon([(252, 1024), (276, 606), (348, 534), (534, 534),
             (608, 606), (634, 1024)], FUR)
    ellipse(443, 800, 150, 230, FUR_L)          # cream chest
    # apron
    polygon([(318, 1024), (336, 640), (386, 566), (500, 566),
             (552, 640), (570, 1024)], INK)
    polygon([(330, 1024), (347, 646), (392, 578), (494, 578),
             (541, 646), (558, 1024)], TEAL)
    line(392, 578, 366, 500, 20, TEAL_D)        # straps
    line(494, 578, 520, 500, 20, TEAL_D)
    rect(330, 742, 228, 20, TEAL_D)             # waist band
    rrect(352, 812, 92, 72, 14, TEAL_D)         # pocket
    circle(398, 806, 26, (222, 172, 104))       # biscuit peeking out
    for dx, dy in ((-10, -6), (8, 2), (-2, 12)):
        circle(398 + dx, 806 + dy, 4, COFFEE_D)
    # paw name tag
    rrect(352, 648, 62, 44, 10, FOAM)
    paw(383, 670, 0.85, RED)
    # red neckerchief
    polygon([(352, 520), (534, 520), (443, 648)], INK)
    polygon([(364, 524), (522, 524), (443, 632)], RED)
    circle(443, 540, 20, (178, 44, 36))


def draw_head():
    # ears, tall and unmistakable
    for sgn in (-1, 1):
        bx = 443 + sgn * 150
        polygon([(bx - 86, 300), (bx + sgn * 26, 66), (bx + 92, 268)], INK)
        polygon([(bx - 72, 292), (bx + sgn * 24, 88), (bx + 78, 262)], FUR)
        polygon([(bx - 34, 272), (bx + sgn * 18, 140), (bx + 44, 250)], PINK)
    # head
    ellipse(443, 356, 238, 212, INK)
    ellipse(443, 356, 230, 204, FUR)
    # cream cheeks + muzzle (shiba urajiro)
    ellipse(443, 452, 176, 128, FUR_L)
    ellipse(330, 420, 84, 96, FUR_L)
    ellipse(556, 420, 84, 96, FUR_L)
    ellipse(443, 300, 120, 92, FUR)             # restore orange forehead
    # small teal bandana knot between the ears
    arc(443, 196, 150, 66, 205, 335, 30, TEAL)
    circle(443, 150, 17, TEAL_D)
    # concentrated brows, angled down toward the cup (right)
    line(300, 322, 382, 344, 17, INK)
    line(586, 322, 504, 344, 17, INK)
    # eyes locked down-right on the pour
    for ex in (348, 538):
        ellipse(ex + 9, 398, 32, 38, INK)
        ellipse(ex + 20, 412, 11, 14, WHITE)
        circle(ex + 24, 392, 6, WHITE)
    # round barista glasses
    for ex in (348, 538):
        arc(ex, 386, 58, 58, 0, 360, 9, INK)
    line(406, 378, 480, 378, 9, INK)
    line(290, 372, 238, 352, 9, INK)
    line(596, 372, 648, 352, 9, INK)
    # blush
    ellipse(292, 470, 42, 24, PINK, 170)
    ellipse(594, 470, 42, 24, PINK, 170)
    # nose + mouth + tongue tip of concentration
    ellipse(468, 496, 86, 58, (255, 240, 214))
    ellipse(470, 478, 40, 29, INK)
    ellipse(456, 468, 13, 8, (150, 120, 110))
    line(470, 507, 470, 528, 8, INK)
    arc(438, 516, 32, 22, 15, 150, 8, INK)
    arc(502, 516, 32, 22, 30, 165, 8, INK)
    ellipse(516, 548, 24, 17, PINK)             # tongue tip
    line(516, 534, 516, 560, 5, (214, 110, 110))
    # the single joke: a foam bubble balanced on the nose
    circle(508, 462, 19, WHITE, 235)
    arc(508, 462, 19, 19, 0, 360, 5, (170, 205, 220))
    circle(501, 455, 6, WHITE)
    circle(530, 440, 9, WHITE, 200)
    # one bead of effort by the ear
    polygon([(664, 268), (642, 312), (686, 312)], (120, 196, 232))
    circle(664, 312, 22, (120, 196, 232))
    circle(656, 306, 7, WHITE)


def draw_counter():
    rect(0, 884, W, 140, WOOD)
    rect(0, 884, W, 18, WOOD_D)
    for y in (932, 976):
        rect(0, y, W, 6, WOOD_D, 120)
    # scattered coffee beans
    for x, y, a in ((120, 950, 30), (190, 982, -20), (920, 962, 15),
                    (852, 996, -35), (300, 968, 10)):
        ellipse(x, y, 20, 14, COFFEE_D)
        arc(x, y, 15, 9, a, a + 180, 5, COFFEE)


def draw_cup():
    cx, rim = 692, 736
    # saucer
    ellipse(cx, 918, 262, 42, INK)
    ellipse(cx, 912, 254, 38, TEAL_D)
    ellipse(cx, 908, 210, 28, TEAL)
    # handle
    arc(cx + 218, 822, 74, 66, -78, 78, 40, INK)
    arc(cx + 218, 822, 74, 66, -78, 78, 28, CREAM)
    # oversized ceramic body
    polygon([(cx - 228, rim), (cx + 228, rim), (cx + 188, 896),
             (cx + 120, 922), (cx - 120, 922), (cx - 188, 896)], INK)
    polygon([(cx - 218, rim), (cx + 218, rim), (cx + 180, 890),
             (cx + 114, 914), (cx - 114, 914), (cx - 180, 890)], CREAM)
    polygon([(cx - 206, 812), (cx + 206, 812), (cx + 196, 856),
             (cx - 196, 856)], TEAL)            # cafe band
    paw(cx, 834, 1.15, FOAM)
    # rim + coffee surface
    ellipse(cx, rim, 228, 64, INK)
    ellipse(cx, rim, 218, 57, CREAM)
    ellipse(cx, rim, 202, 50, COFFEE)
    ellipse(cx, rim, 202, 50, COFFEE_D, 90)
    # the latte art: one bold cream heart, nested heart, side dots
    heart_flat(cx, rim + 4, 108, 46, FOAM)
    heart_flat(cx, rim + 4, 58, 25, COFFEE)
    heart_flat(cx, rim + 4, 30, 13, FOAM)
    for dx in (-152, 152):
        circle(cx + dx, rim + 2, 13, FOAM)
        circle(cx + dx, rim + 2, 6, COFFEE)
    # foam ripple where the stream lands
    arc(cx, rim + 2, 30, 10, 0, 360, 6, FOAM, 220)
    sparkle(cx - 168, rim - 66, 20, GOLD)
    sparkle(cx + 186, rim - 44, 16, GOLD)


def draw_pour():
    # right arm reaching out, paw gripping the pitcher
    line(596, 660, 706, 566, 96, INK)
    line(596, 660, 706, 566, 82, FUR)
    # left arm, paw planted formally on the counter
    line(330, 700, 282, 852, 92, INK)
    line(330, 700, 282, 852, 78, FUR)
    ellipse(274, 870, 58, 34, INK)
    ellipse(274, 866, 52, 29, FUR_L)
    for dx in (-30, 0, 30):
        line(274 + dx, 846, 274 + dx, 864, 6, FUR_D)
    # steel milk pitcher, tilted, spout low-left over the cup
    arc(788, 548, 52, 58, -70, 110, 30, INK)    # handle
    arc(788, 548, 52, 58, -70, 110, 19, STEEL_D)
    polygon([(596, 588), (648, 512), (790, 478), (812, 606),
             (760, 668), (656, 656)], INK)
    polygon([(608, 584), (656, 522), (782, 490), (800, 600),
             (754, 654), (662, 644)], STEEL)
    polygon([(656, 522), (782, 490), (790, 540), (664, 574)], STEEL_D, 130)
    ellipse(720, 506, 66, 20, FOAM)             # milk surface
    polygon([(596, 588), (648, 512), (668, 560), (626, 612)], STEEL_D)  # spout
    ellipse(724, 640, 52, 36, INK)              # gripping paw
    ellipse(724, 636, 46, 31, FUR)
    ellipse(724, 644, 30, 19, FUR_L)
    for dx in (-26, 0, 26):
        line(724 + dx, 618, 724 + dx, 636, 6, FUR_D)
    # the pour: one thick, unmistakable stream into the heart
    bezier((612, 606), (636, 664), (664, 700), (692, 734), 25, (196, 220, 232))
    bezier((612, 606), (636, 664), (664, 700), (692, 734), 16, FOAM)
    circle(692, 736, 13, FOAM)
    # steam curls either side of the stream
    bezier((512, 706), (484, 664), (524, 640), (498, 600), 14, WHITE, 180)
    bezier((856, 696), (896, 636), (832, 592), (868, 524), 15, WHITE, 190)


# ------------------------------------------------------------------ output
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for c in range(3):
                s = 0
                for dy in range(SS):
                    row = ((y * SS + dy) * SW + x * SS) * 3 + c
                    for dx in range(SS):
                        s += buf[row + dx * 3]
                out[i + c] = s // (SS * SS)
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw_background()
    draw_tail_and_body()
    draw_head()
    draw_counter()
    draw_cup()
    draw_pour()
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    folder = os.path.dirname(out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    write_png(out, downsample())
    print("wrote", out)


if __name__ == "__main__":
    main()
