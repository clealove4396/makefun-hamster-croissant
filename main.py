#!/usr/bin/env python3
"""Hamster vs. Croissant: The Wordless Rescue.

Draws one 1024x1024 wordless PNG with the Python standard library only:
a tiny bandana-wearing hamster, cheeks puffed and feet braced, hauling a
croissant three times its size across a flour-dusted kitchen counter by a
rope, leaving crumbs and skid marks behind it. No text anywhere.

A tiny supersampling rasterizer (rotated ellipses, polygons, thick
curves) renders at 2x and box-downsamples; the PNG is encoded with
zlib + struct. No PIL, no network, no external assets.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024 * SS
buf = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    if len(color) == 3:
        row = bytes(color) * (x1 - x0 + 1)
        buf[i:i + len(row)] = row
    else:
        a, inv = color[3], 255 - color[3]
        for x in range(x0, x1 + 1):
            j = (y * W + x) * 3
            buf[j] = (color[0] * a + buf[j] * inv) // 255
            buf[j + 1] = (color[1] * a + buf[j + 1] * inv) // 255
            buf[j + 2] = (color[2] * a + buf[j + 2] * inv) // 255


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int((y1 + 1) * SS)):
        _span(y, x0 * SS, (x1 + 1) * SS - 1, color)


def vgrad(y0, y1, top, bottom):
    """Vertical gradient band across the full width (design coords)."""
    for y in range(int(y0 * SS), int((y1 + 1) * SS)):
        t = (y / SS - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        _span(y, 0, W - 1, c)


def ellipse(cx, cy, rx, ry, color, deg=0.0):
    """Filled ellipse, optionally rotated by deg degrees."""
    th = math.radians(deg)
    ct, st = math.cos(th), math.sin(th)
    reach = math.hypot(rx, ry) + 2
    for yy in range(int((cy - reach) * SS), int((cy + reach) * SS) + 1):
        if yy < 0 or yy >= H:
            continue
        dy = yy / SS - cy
        # solve the rotated-ellipse quadratic for this row's x-interval
        # ((dx*ct+dy*st)/rx)^2 + ((-dx*st+dy*ct)/ry)^2 = 1
        A = (ct / rx) ** 2 + (st / ry) ** 2
        B = 2 * dy * (ct * st / rx ** 2 - st * ct / ry ** 2)
        C = (dy * st / rx) ** 2 + (dy * ct / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        xa = cx + (-B - root) / (2 * A)
        xb = cx + (-B + root) / (2 * A)
        _span(yy, xa * SS, xb * SS, color)


def poly(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys))) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], color)


def line(x1, y1, x2, y2, width, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color)


def curve(p0, p1, p2, width, color):
    """Quadratic bezier stroke."""
    prev = p0
    for i in range(1, 41):
        t = i / 40
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        line(prev[0], prev[1], x, y, width, color)
        prev = (x, y)


def arc(cx, cy, rx, ry, a0, a1, width, color, deg=0.0):
    th = math.radians(deg)
    prev = None
    for i in range(41):
        a = math.radians(a0 + (a1 - a0) * i / 40)
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        p = (cx + ex * math.cos(th) - ey * math.sin(th),
             cy + ex * math.sin(th) + ey * math.cos(th))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


# ---------------------------------------------------------------- palette
CREAM = (250, 238, 214)
WALL_T, WALL_B = (252, 231, 196), (246, 205, 160)
TILE, TILE2, GROUT = (168, 196, 172), (150, 182, 158), (238, 230, 205)
WOOD_T, WOOD_F, WOOD_D = (196, 138, 84), (150, 96, 54), (116, 70, 38)
CRUST_D = (146, 79, 26)
CRUST = (214, 138, 52)
CRUST_L = (238, 178, 92)
CRUST_XL = (250, 208, 138)
FUR = (232, 164, 96)
FUR_D = (196, 122, 62)
FUR_L = (252, 232, 200)
PINK = (244, 150, 150)
RED, RED_D = (208, 62, 58), (168, 42, 42)
INK = (74, 44, 28)
ROPE = (150, 108, 62)
SWEAT = (140, 205, 240)


def kitchen():
    vgrad(0, 800, WALL_T, WALL_B)
    # sage tile backsplash
    rect(0, 430, 1023, 798, TILE)
    for row in range(4):
        y = 430 + row * 92
        for col in range(9):
            x = col * 128 + (64 if row % 2 else 0) - 64
            if (row + col) % 2:
                rect(x + 3, y + 3, x + 125, y + 89, TILE2)
    for y in range(430, 800, 92):
        rect(0, y, 1023, y + 3, GROUT)
    rect(0, 426, 1023, 432, GROUT)
    # window, top left, morning sun
    rect(70, 64, 356, 392, (146, 96, 58))
    rect(88, 82, 338, 374, (190, 226, 238))
    ellipse(268, 150, 44, 44, (252, 214, 96))
    ellipse(268, 150, 58, 58, (252, 214, 96, 70))
    poly([(88, 374), (88, 300), (190, 238), (270, 300), (338, 262),
          (338, 374)], (150, 196, 140))
    poly([(88, 374), (160, 318), (250, 356), (338, 322), (338, 374)],
         (124, 176, 118))
    rect(206, 82, 220, 374, (146, 96, 58))
    rect(88, 218, 338, 232, (146, 96, 58))
    # little curtains
    poly([(70, 64), (150, 64), (118, 210), (76, 250)], RED)
    poly([(356, 64), (276, 64), (308, 210), (350, 250)], RED)
    for i in range(4):
        line(92 + i * 16, 78, 92 + i * 9, 222, 5, RED_D)
        line(334 - i * 16, 78, 334 - i * 9, 222, 5, RED_D)
    rect(52, 392, 374, 412, WOOD_D)          # sill
    # pendant lamp warming the middle of the room
    ellipse(512, 168, 150, 120, (252, 214, 120, 55))
    line(512, 0, 512, 92, 7, WOOD_D)
    poly([(462, 148), (562, 148), (532, 92), (492, 92)], (224, 160, 64))
    ellipse(512, 152, 52, 14, (252, 226, 150))
    ellipse(512, 162, 20, 16, (255, 240, 190))
    # shelf with jam jars, top right
    rect(600, 196, 972, 214, WOOD_D)
    rect(626, 214, 644, 248, WOOD_D)
    rect(920, 214, 938, 248, WOOD_D)
    for x, jam in ((650, (196, 60, 70)), (748, (240, 160, 60)),
                   (846, (150, 90, 180))):
        rect(x, 116, x + 64, 196, (238, 244, 240))
        rect(x + 6, 138, x + 58, 190, jam)
        rect(x - 3, 104, x + 67, 120, RED)
        rect(x + 12, 126, x + 22, 184, (255, 255, 255, 110))
    # potted herb on the sill
    poly([(292, 392), (306, 348), (348, 348), (360, 392)], (190, 96, 60))
    for dx, dy in ((-24, -52), (0, -66), (24, -52), (-12, -38), (14, -40)):
        ellipse(326 + dx, 348 + dy, 13, 24, (96, 160, 92), deg=dx)
    # counter: top surface, then front
    vgrad(798, 868, (214, 158, 102), WOOD_T)
    vgrad(868, 1023, WOOD_F, WOOD_D)
    rect(0, 862, 1023, 870, WOOD_D)
    for y, a in ((822, 60), (846, 50)):
        rect(0, y, 1023, y + 3, (140, 92, 50, a))
    for x in range(90, 1024, 170):
        rect(x, 884, x + 4, 1023, (110, 66, 36, 90))
    # flour dust where the heist is happening
    ellipse(620, 824, 400, 42, (255, 250, 238, 75))
    ellipse(320, 838, 210, 30, (255, 250, 238, 70))
    ellipse(760, 812, 260, 30, (255, 250, 238, 60))


def croissant():
    # tipped serving plate peeking out behind the pastry
    ellipse(852, 806, 158, 30, (226, 230, 234))
    ellipse(852, 800, 158, 30, (246, 248, 250))
    ellipse(852, 800, 110, 20, (216, 222, 228))
    ellipse(700, 824, 290, 24, (90, 52, 24, 55))       # contact shadow
    # layered segments, fat in the middle, tapering to curled tips
    segs = [
        (452, 738, 52, 78, 38), (516, 684, 74, 112, 26),
        (600, 646, 96, 142, 14), (700, 630, 112, 160, 2),
        (800, 642, 98, 144, -12), (884, 680, 76, 112, -26),
        (940, 738, 50, 76, -40),
    ]
    for cx, cy, rx, ry, deg in segs:                    # dark baked outline
        ellipse(cx, cy + 5, rx + 7, ry + 7, CRUST_D, deg=deg)
    for i, (cx, cy, rx, ry, deg) in enumerate(segs):
        base = CRUST if i % 2 else (224, 150, 62)
        ellipse(cx, cy, rx, ry, base, deg=deg)
        # glossy top-left light on each roll of dough
        ellipse(cx - rx * 0.28, cy - ry * 0.42, rx * 0.52, ry * 0.34,
                CRUST_L + (170,), deg=deg)
        ellipse(cx - rx * 0.34, cy - ry * 0.55, rx * 0.30, ry * 0.18,
                CRUST_XL + (190,), deg=deg)
        # flaky scored arcs
        arc(cx, cy, rx * 0.72, ry * 0.78, 190, 320, 7, CRUST_D + (150,),
            deg=deg)
        arc(cx, cy, rx * 0.48, ry * 0.55, 200, 310, 6, CRUST_XL + (170,),
            deg=deg)
    # deep grooves between segments
    for x, y, tilt in ((556, 664, 34), (650, 636, 16), (752, 634, -14),
                       (844, 658, -32)):
        curve((x - 40, y - 96), (x + tilt, y - 6), (x - 20, y + 96),
              7, CRUST_D + (135,))
    # a few loose flakes on top
    for x, y, d in ((648, 522, -18), (736, 500, 12), (818, 530, 26)):
        ellipse(x, y, 22, 9, CRUST_XL + (200,), deg=d)


def rope_and_crumbs():
    # drag groove + crumb trail behind the pastry
    curve((470, 828), (640, 812), (880, 826), 9, (160, 110, 66, 130))
    crumbs = [(486, 836, 13), (548, 822, 10), (612, 840, 14), (676, 820, 9),
              (742, 838, 12), (812, 824, 10), (884, 842, 13), (430, 824, 9),
              (948, 830, 11), (580, 852, 8), (706, 854, 8)]
    for x, y, r in crumbs:
        ellipse(x, y, r, r * 0.7, CRUST)
        ellipse(x - r * 0.3, y - r * 0.3, r * 0.5, r * 0.35, CRUST_XL)
    # the rope: looped round the croissant's near tip, taut to the paws
    # a tight band cinched round the tip, not a loose ring
    arc(474, 740, 30, 56, 0, 360, 15, ROPE, deg=38)
    arc(474, 740, 30, 56, 0, 360, 5, (196, 156, 96), deg=38)
    line(446, 700, 380, 666, 14, ROPE)
    line(450, 782, 382, 702, 14, ROPE)
    line(446, 700, 380, 666, 5, (196, 156, 96))
    line(450, 782, 382, 702, 5, (196, 156, 96))
    # crumbs shaken loose from the dragged tip
    for x, y, r in ((420, 800, 8), (448, 818, 6), (404, 776, 6)):
        ellipse(x, y, r, r * 0.75, CRUST)
    # strain ticks along the rope
    for x, y in ((404, 652), (410, 792)):
        line(x - 12, y, x + 12, y, 6, INK + (140,))


def hamster():
    ellipse(272, 838, 140, 22, (90, 52, 24, 55))       # shadow
    # skid marks from braced feet
    curve((150, 846), (220, 838), (300, 844), 8, (140, 96, 58, 150))
    curve((176, 862), (240, 854), (316, 860), 7, (140, 96, 58, 120))
    # flowing red scarf behind the neck
    poly([(242, 642), (150, 608), (92, 618), (70, 652), (126, 664),
          (92, 700), (150, 714), (206, 700), (246, 684)], RED)
    poly([(242, 642), (152, 626), (196, 666), (246, 670)], RED_D)
    curve((150, 636), (118, 656), (128, 690), 6, RED_D + (160,))
    # tail puff
    ellipse(196, 770, 30, 26, FUR_L)
    # body leaning back against the pull
    ellipse(292, 736, 104, 88, FUR_D, deg=-24)
    ellipse(288, 730, 100, 84, FUR, deg=-24)
    ellipse(272, 758, 62, 54, FUR_L, deg=-24)           # belly
    # braced hind feet, toes dug in
    ellipse(206, 822, 46, 20, FUR_D, deg=-14)
    ellipse(204, 818, 44, 18, FUR, deg=-14)
    ellipse(318, 830, 46, 20, FUR_D, deg=8)
    ellipse(318, 826, 44, 18, FUR, deg=8)
    for fx, fy in ((168, 812), (182, 826), (282, 836), (300, 842)):
        ellipse(fx, fy, 11, 8, PINK)
    # arms stretched forward, gripping the rope
    line(330, 700, 378, 668, 34, FUR)
    line(322, 742, 380, 698, 34, FUR)
    ellipse(380, 666, 24, 21, FUR_D)
    ellipse(382, 700, 24, 21, FUR_D)
    ellipse(380, 664, 21, 18, FUR)
    ellipse(382, 698, 21, 18, FUR)
    for px, py in ((386, 658), (390, 670), (388, 692), (392, 704)):
        ellipse(px, py, 7, 6, PINK)
    # head, cheeks stuffed and puffed with effort
    ellipse(238, 648, 76, 70, FUR_D)
    ellipse(236, 642, 74, 68, FUR)
    ellipse(196, 676, 44, 36, FUR_L)                    # cheek pouches
    ellipse(278, 678, 40, 34, FUR_L)
    ellipse(238, 690, 34, 26, FUR_L)                    # muzzle
    # ears, flattened with determination
    ellipse(182, 588, 30, 34, FUR_D, deg=-24)
    ellipse(184, 590, 19, 23, PINK, deg=-24)
    ellipse(292, 584, 30, 34, FUR_D, deg=24)
    ellipse(290, 586, 19, 23, PINK, deg=24)
    # bandana knot on top
    arc(238, 614, 66, 44, 180, 360, 26, RED)
    ellipse(302, 606, 17, 15, RED_D)
    poly([(306, 614), (338, 648), (312, 656), (298, 630)], RED)
    # squeezed-shut eyes, angled brows, gritted mouth
    line(192, 640, 218, 652, 9, INK)
    line(218, 652, 194, 664, 9, INK)
    line(262, 652, 288, 640, 9, INK)
    line(286, 664, 262, 652, 9, INK)
    line(188, 618, 220, 630, 10, FUR_D)
    line(292, 618, 260, 630, 10, FUR_D)
    ellipse(240, 682, 13, 10, PINK)                     # nose
    arc(240, 690, 26, 18, 20, 160, 7, INK)              # grimace
    rect(228, 700, 252, 714, (255, 255, 255))           # buck teeth
    line(240, 700, 240, 714, 4, INK + (160,))
    ellipse(188, 694, 10, 7, CRUST_XL, deg=-24)         # stolen crumb on cheek
    ellipse(176, 668, 16, 11, PINK + (150,))            # blush of effort
    ellipse(304, 668, 16, 11, PINK + (150,))
    # whiskers swept back by the strain
    for dy in (-8, 4, 16):
        curve((206, 684 + dy), (168, 680 + dy), (138, 688 + dy), 3,
              INK + (105,))
        curve((274, 684 + dy), (308, 678 + dy), (336, 684 + dy), 3,
              INK + (105,))
    # flying sweat drops
    for x, y, s in ((140, 566, 17), (336, 548, 14), (118, 626, 12),
                    (356, 606, 11)):
        poly([(x, y - s * 1.5), (x - s * 0.75, y + s * 0.5),
              (x + s * 0.75, y + s * 0.5)], SWEAT)
        ellipse(x, y + s * 0.45, s * 0.75, s * 0.7, SWEAT)
        ellipse(x - s * 0.25, y + s * 0.2, s * 0.22, s * 0.3,
                (255, 255, 255, 200))


def render():
    kitchen()
    croissant()
    rope_and_crumbs()
    hamster()
    # downsample 2x -> 1024x1024, encode PNG
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            i = (y * 1024 + x) * 3
            for k in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3 + k
                    s += buf[base] + buf[base + 3]
                out[i + k] = s // 4
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as f:
            f.write(png)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as f:
            f.write(png)


if __name__ == "__main__":
    render()
