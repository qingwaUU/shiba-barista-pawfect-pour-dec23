#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint.

A flat, vector-style cafe illustration rendered with nothing but the
Python standard library.  Shapes are drawn on a 2x supersampled canvas
and box-downsampled to 1024x1024, which gives smooth anti-aliased
edges without Pillow or any other imaging dependency.  The PNG file is
encoded by hand (zlib + struct).
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- palette
CREAM_WALL_TOP = (253, 240, 214)
CREAM_WALL_BOT = (246, 219, 178)
WALL_TRIM = (222, 178, 128)
TEAL_DARK = (23, 94, 99)
TEAL = (31, 138, 140)
TEAL_LIGHT = (86, 178, 174)
ORANGE = (232, 126, 46)
ORANGE_DARK = (198, 96, 32)
ORANGE_LIGHT = (246, 164, 84)
CREAM_FUR = (255, 244, 222)
PINK = (248, 168, 168)
TONGUE = (242, 116, 140)
INK = (52, 36, 30)
WHITE = (255, 253, 248)
WOOD_TOP = (176, 112, 62)
WOOD_FRONT = (146, 86, 46)
WOOD_DARK = (116, 64, 34)
STEEL = (196, 205, 212)
STEEL_DARK = (138, 152, 163)
STEEL_LIGHT = (232, 238, 242)
COFFEE = (146, 84, 40)
COFFEE_DARK = (112, 60, 28)
CREMA = (196, 132, 74)
CUP_RED = (205, 72, 58)
CUP_RED_DARK = (168, 52, 42)
GOLD = (222, 158, 66)
GOLD_DARK = (184, 112, 40)
SKY = (178, 220, 226)
LEAF = (96, 156, 96)
SHADOW = (90, 52, 30)

pixels = bytearray(W * H * 3)


def _blend_row(y, x0, x1, col, alpha):
    """Blend a horizontal span [x0, x1) on row y with col at alpha."""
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


def arc(cx, cy, rx, ry, a0, a1, width, col, alpha=255, steps=48):
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, col, alpha)


def paw_print(cx, cy, scale, col, alpha=255):
    """A paw: one oval pad with four toe dots above it."""
    ellipse(cx, cy + 16 * scale, 30 * scale, 23 * scale, col, alpha)
    for dx, dy, r in ((-40, -12, 12), (-15, -26, 13),
                      (13, -27, 13), (39, -13, 12)):
        ellipse(cx + dx * scale, cy + dy * scale,
                r * scale, (r + 4) * scale, col, alpha)


# ------------------------------------------------------------------- scene
def draw_background():
    # Warm cream wall, gentle vertical gradient.
    for yy in range(H):
        t = yy / H
        col = tuple(int(CREAM_WALL_TOP[i] + (CREAM_WALL_BOT[i]
                                             - CREAM_WALL_TOP[i]) * t)
                    for i in range(3))
        _blend_row(yy, 0, W, col, 255)
    # Wainscot line behind the counter.
    fill_rect(0, 646, SIZE, 10, WALL_TRIM)
    fill_rect(0, 656, SIZE, 60, (240, 205, 160))

    # Menu board, top left.
    rrect(52, 96, 252, 238, 14, WOOD_DARK)
    rrect(66, 110, 224, 210, 10, TEAL_DARK)
    ellipse(178, 146, 34, 12, CREAM_FUR)                 # chalk cup icon
    polygon([(146, 146), (210, 146), (200, 176), (156, 176)], CREAM_FUR)
    arc(214, 160, 14, 12, -80, 80, 6, CREAM_FUR)
    for i, wdt in enumerate((150, 118, 164, 96)):
        rrect(92, 202 + i * 30, wdt, 11, 5, CREAM_FUR, 210)
        circle(262, 207 + i * 30, 6, GOLD)

    # Shelf with cups under the menu board.
    fill_rect(56, 452, 240, 14, WOOD_TOP)
    fill_rect(56, 452, 240, 5, WOOD_DARK)
    for cx, col in ((104, CUP_RED), (168, TEAL), (232, GOLD)):
        polygon([(cx - 26, 408), (cx + 26, 408),
                 (cx + 20, 452), (cx - 20, 452)], col)
        ellipse(cx, 408, 26, 8, WHITE)
        arc(cx + 30, 428, 12, 13, -75, 75, 7, col)

    # Arched window, top right, with a plant on the sill.
    rrect(756, 92, 216, 330, 90, WOOD_DARK)
    rrect(770, 106, 188, 302, 80, SKY)
    circle(906, 176, 34, (255, 226, 140))                # sun
    ellipse(824, 196, 52, 20, WHITE, 220)                # clouds
    ellipse(862, 182, 40, 17, WHITE, 220)
    ellipse(864, 398, 118, 30, LEAF)                     # hedge
    ellipse(806, 386, 58, 24, (122, 178, 112))
    fill_rect(858, 106, 12, 302, WOOD_DARK)
    fill_rect(770, 252, 188, 12, WOOD_DARK)
    fill_rect(742, 420, 244, 16, WOOD_TOP)               # sill
    polygon([(796, 420), (838, 420), (830, 458), (804, 458)], CUP_RED)
    for dx, dy in ((-16, -34), (0, -48), (17, -32), (-6, -24), (10, -22)):
        ellipse(817 + dx, 420 + dy, 13, 20, LEAF)

    # Two pendant lamps with a soft glow.
    for cx, shade in ((392, CUP_RED), (668, GOLD_DARK)):
        circle(cx, 150, 118, (255, 214, 140), 46)
        fill_rect(cx - 3, 0, 6, 84, INK)
        polygon([(cx - 58, 148), (cx + 58, 148),
                 (cx + 24, 84), (cx - 24, 84)], shade)
        ellipse(cx, 148, 58, 13, shade)
        circle(cx, 156, 17, (255, 232, 160))


def draw_shiba():
    # Torso behind the counter.
    ellipse(432, 668, 196, 178, ORANGE)
    ellipse(432, 700, 150, 140, ORANGE_LIGHT)

    # Triangular ears (drawn before the head so they tuck behind it).
    polygon([(292, 268), (306, 112), (414, 206)], ORANGE_DARK)
    polygon([(572, 268), (558, 112), (450, 206)], ORANGE_DARK)
    polygon([(318, 240), (326, 152), (388, 208)], PINK)
    polygon([(546, 240), (538, 152), (476, 208)], PINK)

    # Head: orange crown, cream cheeks and muzzle.
    ellipse(432, 356, 192, 172, ORANGE)
    ellipse(340, 428, 96, 92, CREAM_FUR)
    ellipse(524, 428, 96, 92, CREAM_FUR)
    ellipse(432, 452, 112, 84, CREAM_FUR)
    ellipse(432, 262, 120, 66, ORANGE_LIGHT)             # forehead sheen

    # Barista cap: teal band plus a little visor brim.
    arc(432, 306, 176, 126, 198, 342, 36, TEAL)
    ellipse(432, 222, 92, 30, TEAL)
    ellipse(432, 256, 128, 17, TEAL_DARK)
    paw_print(432, 220, 0.4, CREAM_FUR)

    # Determined brows, angled down toward the middle.
    line(318, 330, 388, 352, 15, ORANGE_DARK)
    line(546, 330, 476, 352, 15, ORANGE_DARK)
    # Eyes looking down at the cup.
    for cx in (356, 508):
        ellipse(cx, 386, 27, 32, WHITE)
        ellipse(cx + 6, 398, 17, 21, INK)
        circle(cx + 12, 390, 6, WHITE)
    # Cream brow dots, a Shiba trademark.
    ellipse(352, 322, 20, 12, CREAM_FUR)
    ellipse(512, 322, 20, 12, CREAM_FUR)

    # Nose and concentrated mouth with a tiny tongue tip.
    ellipse(432, 448, 34, 24, INK)
    ellipse(420, 440, 11, 7, (120, 100, 96))
    line(432, 470, 432, 492, 8, INK)
    arc(406, 486, 27, 20, 15, 150, 8, INK)
    arc(458, 486, 27, 20, 30, 165, 8, INK)
    ellipse(486, 508, 17, 24, TONGUE)                    # tongue of focus
    line(486, 492, 486, 522, 5, (214, 84, 112))
    # Blush and one heroic sweat drop.
    ellipse(302, 462, 30, 16, PINK, 150)
    ellipse(562, 462, 30, 16, PINK, 150)
    polygon([(618, 252), (596, 300), (640, 300)], (120, 196, 232))
    circle(618, 300, 22, (120, 196, 232))
    circle(610, 292, 7, WHITE, 200)

    # Teal apron with straps, pocket and a name-tag paw.
    line(364, 606, 398, 538, 20, TEAL_DARK)              # shoulder straps
    line(500, 606, 466, 538, 20, TEAL_DARK)
    polygon([(342, 592), (522, 592), (556, 760), (308, 760)], TEAL)
    polygon([(342, 592), (522, 592), (528, 632), (336, 632)], TEAL_LIGHT)
    rrect(390, 648, 84, 54, 10, TEAL_DARK)
    rrect(390, 648, 84, 15, 7, TEAL_LIGHT)
    paw_print(496, 618, 0.32, CREAM_FUR)


def draw_counter():
    # Counter top (slight perspective) and wooden front.
    polygon([(0, 716), (SIZE, 716), (SIZE, 772), (0, 772)], WOOD_TOP)
    fill_rect(0, 716, SIZE, 10, (206, 144, 88))
    fill_rect(0, 772, SIZE, SIZE - 772, WOOD_FRONT)
    for x in range(64, SIZE, 128):                       # panel grooves
        fill_rect(x, 792, 8, SIZE - 820, WOOD_DARK, 160)
    fill_rect(0, 772, SIZE, 8, WOOD_DARK, 180)


def draw_croissant():
    # A croissant escaping toward the counter edge, motion lines and all.
    ellipse(208, 896, 138, 30, SHADOW, 70)
    ellipse(208, 880, 136, 34, WHITE)                    # plate
    ellipse(208, 874, 104, 25, (238, 226, 208))
    for cx, cy, rx, ry in ((118, 862, 30, 22), (158, 844, 42, 34),
                           (208, 834, 48, 40), (256, 844, 42, 34),
                           (292, 862, 28, 21)):
        ellipse(cx, cy, rx, ry, GOLD)
        arc(cx, cy + 4, rx - 11, ry - 8, 195, 335, 7, GOLD_DARK)
    ellipse(204, 816, 32, 15, (240, 188, 104))           # glossy top
    for y, x0, x1 in ((822, 316, 386), (852, 330, 416), (882, 316, 378)):
        line(x0, y, x1, y, 9, TEAL_DARK, 170)            # motion lines


def draw_pitcher_and_cup():
    # Left paw resting on the counter, steadying the saucer.
    line(352, 664, 322, 728, 52, ORANGE)                 # forearm
    ellipse(318, 742, 62, 34, ORANGE)
    ellipse(318, 752, 58, 26, CREAM_FUR)
    for dx in (-30, 0, 30):
        line(318 + dx, 736, 318 + dx, 758, 6, ORANGE_DARK)

    # Right arm reaching out with the pitcher.
    line(548, 612, 742, 498, 62, ORANGE)
    line(548, 612, 742, 498, 62, ORANGE_LIGHT, 90)

    # Saucer and its soft shadow.
    ellipse(672, 928, 238, 40, SHADOW, 80)
    ellipse(672, 912, 232, 44, WHITE)
    ellipse(672, 904, 176, 32, (238, 226, 208))

    # Big ceramic cup in the foreground.
    arc(878, 812, 62, 66, -78, 78, 34, CUP_RED_DARK)     # handle
    arc(878, 812, 62, 66, -78, 78, 20, CUP_RED)
    polygon([(492, 742), (852, 742), (812, 896), (532, 896)], CUP_RED)
    ellipse(672, 896, 140, 26, CUP_RED_DARK)
    polygon([(492, 742), (560, 742), (566, 896), (532, 896)],
             (224, 104, 88))                             # glossy stripe
    paw_print(672, 830, 0.85, CREAM_FUR, 235)            # logo on the cup

    # Coffee surface, seen from a slight top angle.
    ellipse(672, 742, 182, 54, WHITE)
    ellipse(672, 742, 168, 47, COFFEE)
    ellipse(672, 742, 150, 40, CREMA)
    ellipse(672, 744, 132, 34, COFFEE)
    # The paw-print latte art: cream pad and four toes on the caramel.
    ellipse(672, 766, 40, 16, CREAM_FUR)
    for dx, dy in ((-54, 750), (-20, 740), (18, 740), (53, 750)):
        ellipse(672 + dx, dy, 14, 10, CREAM_FUR)
    circle(672, 714, 5, CREAM_FUR, 200)                  # stray foam dot

    # Steel milk pitcher, tilted, spout aimed at the cup.
    polygon([(648, 470), (700, 428), (792, 462), (762, 566),
             (676, 552)], STEEL)
    polygon([(648, 470), (700, 428), (724, 438), (682, 556),
             (676, 552)], STEEL_LIGHT)                   # highlight face
    polygon([(648, 470), (618, 512), (668, 528)], STEEL_DARK)   # spout
    ellipse(744, 446, 52, 18, STEEL_DARK)                # rim
    ellipse(744, 444, 42, 13, WHITE)                     # milk inside
    arc(786, 506, 34, 44, -70, 80, 16, STEEL_DARK)       # handle
    # Paw gripping the handle.
    ellipse(770, 500, 44, 40, ORANGE)
    ellipse(778, 512, 34, 28, CREAM_FUR)
    for dx in (-18, 4, 26):
        line(770 + dx, 482, 770 + dx, 506, 6, ORANGE_DARK)

    # The thin white stream, landing right on the paw print.
    polygon([(634, 518), (650, 514), (678, 722), (664, 724)], WHITE)
    line(642, 520, 671, 720, 7, WHITE)
    ellipse(672, 724, 18, 6, WHITE, 220)                 # splash ripple
    for dx, dy in ((-30, -8), (32, -6), (-16, -18), (20, -20)):
        circle(672 + dx, 724 + dy, 4, WHITE, 220)

    # Steam curls drifting up from the cup.
    bezier((538, 692), (512, 644), (566, 618), (540, 564),
           10, WHITE, 150)
    bezier((806, 692), (832, 646), (780, 620), (806, 568),
           10, WHITE, 140)


# -------------------------------------------------------------------- output
def downsample():
    """Box-downsample the 2x canvas to SIZE x SIZE RGB bytes."""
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
        raw.append(0)                                    # filter: none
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
    draw_croissant()
    draw_pitcher_and_cup()
    write_png(out_path, downsample())
    print("wrote", out_path)


if __name__ == "__main__":
    main()
