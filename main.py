#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint - the night-shift regular.

A midnight cafe in flat vector style, drawn with nothing but the
Python standard library.  Shapes are rendered on a 2x supersampled
canvas and box-downsampled to 1024x1024 for smooth anti-aliased
edges; the PNG is encoded by hand (zlib + struct).

Scene: under a huge full moon, a focused Shiba barista pours a
cream crescent moon and stars into a deep-blue cup, while the
wide-eyed owl who ordered it - the night-shift regular who needs
caffeine to stay up all night - waits on the windowsill with its
own tiny empty cup.
"""

import math
import os
import random
import struct
import sys
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- palette
NIGHT_TOP = (16, 20, 58)
NIGHT_BOT = (42, 48, 104)
NIGHT_DEEP = (12, 14, 44)
MOON = (250, 238, 196)
MOON_SHADE = (232, 214, 164)
STAR = (255, 246, 214)
AMBER = (255, 190, 96)
ORANGE = (233, 128, 48)
ORANGE_DARK = (196, 94, 30)
ORANGE_LIGHT = (248, 170, 92)
CREAM_FUR = (255, 244, 222)
PINK = (248, 168, 168)
INK = (46, 32, 34)
WHITE = (255, 253, 248)
TEAL_DARK = (18, 82, 88)
TEAL = (26, 122, 126)
TEAL_LIGHT = (72, 168, 164)
SHIRT = (250, 240, 218)
WOOD_TOP = (122, 78, 48)
WOOD_FRONT = (92, 56, 36)
WOOD_DARK = (66, 40, 28)
STEEL = (198, 208, 218)
STEEL_DARK = (132, 148, 164)
STEEL_LIGHT = (236, 242, 248)
COFFEE = (128, 70, 32)
COFFEE_DARK = (94, 48, 22)
CREMA = (188, 124, 66)
CUP_BLUE = (38, 74, 158)
CUP_BLUE_DARK = (26, 52, 118)
CUP_BLUE_LIGHT = (84, 126, 204)
OWL_BROWN = (128, 92, 66)
OWL_DARK = (96, 66, 46)
OWL_BELLY = (240, 220, 184)
SHADOW = (10, 10, 34)

pixels = bytearray(W * H * 3)


def _blend_row(y, x0, x1, col, alpha):
    if x1 <= x0 or y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W, x1)
    if x1 <= x0:
        return
    base = (y * W + x0) * 3
    if alpha >= 255:
        pixels[base:base + (x1 - x0) * 3] = bytes(col) * (x1 - x0)
        return
    inv = 255 - alpha
    r, g, b = col
    i = base
    for _ in range(x0, x1):
        pixels[i] = (r * alpha + pixels[i] * inv) // 255
        pixels[i + 1] = (g * alpha + pixels[i + 1] * inv) // 255
        pixels[i + 2] = (b * alpha + pixels[i + 2] * inv) // 255
        i += 3


def fill_rect(x, y, w, h, col, alpha=255):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS), int((y + h) * SS)
    for yy in range(max(0, y0), min(H, y1)):
        _blend_row(yy, x0, x1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for yy in range(y0, y1 + 1):
        dy = (yy + 0.5 - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        _blend_row(yy, int(cx - dx), int(cx + dx), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def polygon(points, col, alpha=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        yc = yy + 0.5
        nodes = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                nodes.append(x_a + (yc - y_a) / (y_b - y_a) * (x_b - x_a))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _blend_row(yy, int(nodes[i]), int(nodes[i + 1]), col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    fill_rect(x + r, y, w - 2 * r, h, col, alpha)
    fill_rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=255):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
    circle(x1, y1, width / 2.0, col, alpha)
    circle(x2, y2, width / 2.0, col, alpha)


def polyline(points, width, col, alpha=255):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        line(x1, y1, x2, y2, width, col, alpha)


def bezier(p0, p1, p2, p3, width, col, alpha=255, steps=42):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    polyline(pts, width, col, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=255, steps=56):
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, col, alpha)


def sparkle(cx, cy, r, col, alpha=255):
    """A four-point star: two slim diamonds crossed."""
    polygon([(cx, cy - r), (cx + r * 0.22, cy), (cx, cy + r),
             (cx - r * 0.22, cy)], col, alpha)
    polygon([(cx - r, cy), (cx, cy - r * 0.22), (cx + r, cy),
             (cx, cy + r * 0.22)], col, alpha)


def paw_print(cx, cy, scale, col, alpha=255):
    ellipse(cx, cy + 16 * scale, 30 * scale, 23 * scale, col, alpha)
    for dx, dy, r in ((-40, -12, 12), (-15, -26, 13),
                      (13, -27, 13), (39, -13, 12)):
        ellipse(cx + dx * scale, cy + dy * scale,
                r * scale, (r + 4) * scale, col, alpha)


# ------------------------------------------------------------------- scene
def draw_background():
    for yy in range(H):
        t = yy / H
        col = tuple(int(NIGHT_TOP[i] + (NIGHT_BOT[i] - NIGHT_TOP[i]) * t)
                    for i in range(3))
        _blend_row(yy, 0, W, col, 255)
    rng = random.Random(20261224)
    for _ in range(150):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, 620)
        r = rng.uniform(1.2, 3.2)
        circle(x, y, r, STAR, rng.randint(90, 230))
    for x, y, r in ((120, 120, 16), (520, 84, 12), (250, 300, 10),
                    (70, 470, 12), (560, 300, 9)):
        sparkle(x, y, r, STAR, 210)

    # Arched moon window, right side.
    rrect(596, 48, 392, 492, 150, WOOD_DARK)
    rrect(612, 64, 360, 460, 138, (30, 38, 96))
    circle(812, 216, 128, MOON_SHADE, 70)          # halo
    circle(812, 216, 108, MOON)
    for cx, cy, r in ((772, 178, 20), (846, 252, 26), (800, 282, 13),
                      (868, 168, 12)):
        circle(cx, cy, r, MOON_SHADE, 150)
    # Rooftop silhouette with lit windows along the window base.
    polygon([(612, 524), (612, 452), (700, 452), (724, 420),
             (800, 420), (824, 452), (972, 452), (972, 524)], NIGHT_DEEP)
    for x, y in ((648, 474), (690, 492), (756, 448), (796, 470),
                 (866, 478), (920, 490), (880, 500)):
        fill_rect(x, y, 15, 19, AMBER, 235)
    fill_rect(784, 64, 14, 460, WOOD_DARK)          # mullions
    fill_rect(612, 330, 360, 13, WOOD_DARK)
    fill_rect(580, 524, 424, 20, WOOD_TOP)          # sill
    fill_rect(580, 524, 424, 6, WOOD_DARK)

    # Hanging amber lamp, top left, with a warm pool of light.
    circle(150, 168, 150, AMBER, 20)
    circle(150, 168, 96, AMBER, 26)
    fill_rect(147, 0, 6, 96, INK)
    polygon([(88, 176), (212, 176), (176, 96), (124, 96)], TEAL_DARK)
    ellipse(150, 176, 62, 14, TEAL)
    circle(150, 186, 20, (255, 226, 150))

    # Round hanging sign with a crescent, left of the window.
    line(508, 0, 508, 74, 5, INK)
    circle(508, 138, 66, WOOD_DARK)
    circle(508, 138, 56, TEAL_DARK)
    circle(492, 138, 34, MOON)
    circle(512, 128, 30, TEAL_DARK)
    sparkle(540, 112, 13, STAR)
    sparkle(532, 168, 9, STAR, 220)


def draw_shiba():
    # Curled tail peeking out on the left.
    arc(150, 700, 92, 92, 40, 330, 58, ORANGE)
    arc(150, 700, 92, 92, 40, 200, 58, ORANGE_LIGHT, 120)
    arc(150, 700, 92, 92, 250, 330, 58, CREAM_FUR, 200)
    circle(196, 632, 34, CREAM_FUR)

    # Torso: cream shirt, teal apron over it.
    ellipse(352, 720, 212, 208, SHIRT)
    ellipse(352, 748, 168, 176, ORANGE, 90)
    line(282, 640, 322, 548, 22, TEAL_DARK)         # apron straps
    line(428, 640, 392, 548, 22, TEAL_DARK)
    polygon([(252, 624), (458, 624), (492, 856), (218, 856)], TEAL)
    polygon([(252, 624), (458, 624), (466, 676), (244, 676)], TEAL_LIGHT)
    polygon([(420, 624), (458, 624), (492, 856), (452, 856)],
             TEAL_DARK, 130)                        # apron side shade
    rrect(306, 724, 96, 64, 12, TEAL_DARK)          # pocket
    rrect(306, 724, 96, 17, 8, TEAL_LIGHT)
    paw_print(424, 660, 0.34, CREAM_FUR)
    # Red neckerchief knot at the throat.
    polygon([(318, 540), (396, 540), (357, 612)], (206, 72, 58))
    circle(357, 546, 17, (176, 52, 42))

    # Ears, tucked behind the head.
    polygon([(196, 300), (216, 118), (338, 222)], ORANGE_DARK)
    polygon([(498, 300), (478, 118), (360, 222)], ORANGE_DARK)
    polygon([(226, 272), (238, 164), (310, 228)], PINK)
    polygon([(468, 272), (456, 164), (386, 228)], PINK)

    # Head: orange crown, cream cheeks and muzzle.
    ellipse(348, 382, 204, 186, ORANGE)
    ellipse(348, 382, 204, 186, ORANGE_LIGHT, 40)
    ellipse(252, 462, 100, 96, CREAM_FUR)
    ellipse(446, 462, 100, 96, CREAM_FUR)
    ellipse(360, 486, 118, 88, CREAM_FUR)
    ellipse(348, 282, 128, 70, ORANGE_LIGHT)        # forehead sheen
    ellipse(516, 420, 46, 130, ORANGE_DARK, 70)     # moon-side shade

    # Barista cap band with a crescent badge.
    arc(348, 332, 186, 138, 196, 344, 38, TEAL_DARK)
    ellipse(348, 244, 98, 32, TEAL_DARK)
    ellipse(348, 280, 136, 18, TEAL)
    circle(340, 240, 17, MOON)
    circle(350, 234, 15, TEAL_DARK)

    # Cream brow dots, then brows angled in concentration.
    ellipse(272, 356, 22, 13, CREAM_FUR)
    ellipse(438, 356, 22, 13, CREAM_FUR)
    line(240, 374, 310, 390, 14, ORANGE_DARK)
    line(470, 374, 400, 390, 14, ORANGE_DARK)
    # Eyes locked down-right on the cup.
    for cx in (278, 434):
        ellipse(cx, 422, 29, 34, WHITE)
        ellipse(cx + 11, 436, 18, 22, INK)
        circle(cx + 17, 427, 6, WHITE)
    # Nose, small serious mouth, blush.
    ellipse(366, 484, 36, 25, INK)
    ellipse(353, 476, 12, 7, (130, 108, 104))
    line(366, 507, 366, 528, 8, INK)
    arc(342, 522, 26, 19, 15, 150, 8, INK)
    arc(390, 522, 26, 19, 30, 165, 8, INK)
    ellipse(222, 500, 32, 17, PINK, 140)
    ellipse(492, 500, 32, 17, PINK, 140)


def draw_counter():
    polygon([(0, 836), (SIZE, 836), (SIZE, 884), (0, 884)], WOOD_TOP)
    fill_rect(0, 836, SIZE, 9, (160, 108, 66))
    fill_rect(0, 884, SIZE, SIZE - 884, WOOD_FRONT)
    for x in range(72, SIZE, 144):
        fill_rect(x, 902, 9, SIZE - 930, WOOD_DARK, 170)
    fill_rect(0, 884, SIZE, 8, WOOD_DARK, 190)


def draw_owl():
    """The night-shift regular, perched on the sill with a tiny cup."""
    ellipse(902, 532, 66, 14, SHADOW, 90)
    polygon([(862, 392), (880, 348), (896, 392)], OWL_DARK)   # ear tufts
    polygon([(914, 392), (930, 348), (946, 392)], OWL_DARK)
    ellipse(904, 462, 58, 74, OWL_BROWN)
    ellipse(904, 492, 40, 48, OWL_BELLY)
    for dy in (468, 492, 516):
        arc(904, dy, 26, 14, 20, 160, 6, OWL_DARK, 150)
    ellipse(880, 428, 27, 30, OWL_BELLY)            # face discs
    ellipse(928, 428, 27, 30, OWL_BELLY)
    for cx in (880, 928):                            # huge hopeful eyes
        circle(cx, 430, 17, WHITE)
        circle(cx - 5, 436, 10, INK)
        circle(cx - 8, 431, 4, WHITE)
    polygon([(896, 448), (912, 448), (904, 462)], AMBER)      # beak
    ellipse(850, 478, 20, 44, OWL_DARK)              # wings
    ellipse(958, 478, 20, 44, OWL_DARK)
    # Tiny empty cup held out, waiting.
    polygon([(786, 488), (834, 488), (826, 526), (794, 526)], CUP_BLUE)
    ellipse(810, 488, 24, 7, WHITE)
    ellipse(810, 488, 18, 5, COFFEE_DARK)
    arc(838, 507, 12, 13, -75, 75, 6, CUP_BLUE)
    line(858, 498, 832, 508, 16, OWL_DARK)
    for dx in (-22, 22):                             # feet on the sill
        line(904 + dx, 528, 904 + dx, 540, 8, AMBER)


def draw_pour():
    # Left paw steadying on the counter.
    line(262, 700, 226, 806, 54, ORANGE)
    ellipse(222, 826, 64, 34, ORANGE)
    ellipse(222, 836, 60, 26, CREAM_FUR)
    for dx in (-32, 0, 32):
        line(222 + dx, 818, 222 + dx, 842, 6, ORANGE_DARK)

    # Right arm reaching out: one tapered shape, cream rolled sleeve
    # at the shoulder, orange forearm running to the pitcher paw.
    polygon([(436, 612), (560, 540), (700, 506), (716, 566),
             (576, 618), (470, 688)], ORANGE)
    polygon([(436, 612), (516, 562), (556, 622), (470, 688)], SHIRT)
    ellipse(492, 628, 52, 44, SHIRT)
    polygon([(500, 574), (516, 562), (556, 622), (540, 634)], TEAL)

    # Saucer and shadow under the big cup.
    ellipse(712, 918, 246, 40, SHADOW, 110)
    ellipse(712, 902, 238, 44, WHITE)
    ellipse(712, 894, 182, 32, (226, 220, 232))

    # Deep-blue ceramic cup in the foreground.
    arc(878, 772, 58, 64, -78, 78, 34, CUP_BLUE_DARK)
    arc(878, 772, 58, 64, -78, 78, 20, CUP_BLUE)
    polygon([(540, 676), (884, 676), (838, 878), (586, 878)], CUP_BLUE)
    ellipse(712, 878, 126, 24, CUP_BLUE_DARK)
    polygon([(540, 676), (612, 676), (618, 878), (586, 878)],
             CUP_BLUE_LIGHT, 160)                   # glossy stripe
    polygon([(806, 676), (884, 676), (838, 878), (790, 878)],
             CUP_BLUE_DARK, 120)                    # side shade
    # Gold crescent emblem on the cup body.
    circle(694, 792, 44, MOON)
    circle(720, 778, 40, CUP_BLUE)
    sparkle(758, 758, 17, STAR)
    sparkle(742, 826, 11, STAR, 220)

    # Coffee surface from a slight top angle.
    ellipse(712, 676, 174, 52, WHITE)
    ellipse(712, 676, 160, 46, COFFEE_DARK)
    ellipse(712, 676, 146, 41, CREMA)
    ellipse(712, 678, 130, 35, COFFEE)
    # The latte art: a cream crescent moon with stars.
    ellipse(668, 680, 64, 24, CREAM_FUR)
    ellipse(694, 672, 56, 21, COFFEE)
    sparkle(756, 668, 15, CREAM_FUR)
    sparkle(790, 686, 11, CREAM_FUR)
    sparkle(726, 694, 9, CREAM_FUR, 230)
    circle(636, 664, 5, CREAM_FUR, 200)

    # Steel pitcher, tilted, spout aimed at the crescent's tip.
    polygon([(616, 512), (676, 462), (776, 500), (742, 610),
             (652, 594)], STEEL)
    polygon([(616, 512), (676, 462), (702, 474), (660, 598),
             (652, 594)], STEEL_LIGHT)
    polygon([(616, 512), (582, 556), (636, 572)], STEEL_DARK)  # spout
    ellipse(726, 484, 54, 19, STEEL_DARK)
    ellipse(726, 482, 44, 14, WHITE)
    arc(770, 546, 34, 46, -70, 80, 16, STEEL_DARK)
    ellipse(752, 540, 46, 42, ORANGE)                # gripping paw
    ellipse(760, 553, 35, 29, CREAM_FUR)
    for dx in (-19, 4, 27):
        line(752 + dx, 520, 752 + dx, 546, 6, ORANGE_DARK)

    # Thin white stream landing on the crescent.
    polygon([(606, 562), (622, 558), (656, 656), (642, 658)], WHITE)
    line(614, 562, 649, 654, 7, WHITE)
    ellipse(650, 660, 19, 6, WHITE, 220)
    for dx, dy in ((-30, -8), (30, -6), (-14, -18), (20, -19)):
        circle(650 + dx, 660 + dy, 4, WHITE, 220)

    # Steam curls, one drifting toward the owl.
    bezier((586, 628), (562, 582), (612, 556), (590, 508),
           7, WHITE, 95)
    bezier((836, 628), (864, 586), (824, 558), (850, 516),
           7, WHITE, 85)
    sparkle(588, 478, 12, STAR, 200)
    sparkle(866, 480, 10, STAR, 180)


# -------------------------------------------------------------------- output
def downsample():
    out = bytearray(SIZE * SIZE * 3)
    src = pixels
    row = W * 3
    o = 0
    for y in range(SIZE):
        base = (2 * y) * row
        for x in range(SIZE):
            i = base + 6 * x
            j = i + row
            out[o] = (src[i] + src[i + 3] + src[j] + src[j + 3]) >> 2
            out[o + 1] = (src[i + 1] + src[i + 4]
                          + src[j + 1] + src[j + 4]) >> 2
            out[o + 2] = (src[i + 2] + src[i + 5]
                          + src[j + 2] + src[j + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE,
                                        8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw_background()
    draw_shiba()
    draw_counter()
    draw_owl()
    draw_pour()
    write_png(out_path, downsample())
    print("wrote", out_path)


if __name__ == "__main__":
    main()
