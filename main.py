#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A single-frame cartoon drawn entirely with the Python standard library:
inside an open fridge at night, the leftovers hold a secret meeting around
a plate-table under the fridge light, while a milk-carton guard shines a
flashlight on a guilty slice of cake.  A small clock reads 3:00.

Writes exactly one PNG to $MAKEFUN_OUTPUT_DIR/entry.png
(fallback /output/entry.png).  Deterministic: no randomness, no clock.
"""

import math
import os
import struct
import zlib

W = H = 1024
canvas = bytearray(W * H * 3)


# ---------------------------------------------------------------- primitives
def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i:i + 3] = bytes(color)


def blend(x, y, color, alpha):
    """alpha in 0..255"""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        inv = 255 - alpha
        canvas[i] = (color[0] * alpha + canvas[i] * inv) // 255
        canvas[i + 1] = (color[1] * alpha + canvas[i + 1] * inv) // 255
        canvas[i + 2] = (color[2] * alpha + canvas[i + 2] * inv) // 255


def rect(x0, y0, x1, y1, color):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    row = bytes(color) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        canvas[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color, alpha=255):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        if alpha == 255:
            rect(cx - dx, y, cx + dx, y, color)
        else:
            for x in range(int(cx - dx), int(cx + dx) + 1):
                blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def ring(cx, cy, r, width, color):
    for y in range(int(cy - r - width), int(cy + r + width) + 1):
        for x in range(int(cx - r - width), int(cx + r + width) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - width / 2 <= d <= r + width / 2:
                put(x, y, color)


def polygon(points, color, alpha=255):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            if alpha == 255:
                rect(nodes[i], y, nodes[i + 1], y, color)
            else:
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    blend(x, y, color, alpha)


def line(x1, y1, x2, y2, width, color):
    steps = max(1, int(math.hypot(x2 - x1, y2 - y1)))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def outline_ellipse(cx, cy, rx, ry, width, color):
    steps = 220
    for s in range(steps + 1):
        a = 2 * math.pi * s / steps
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2, color)


# ------------------------------------------------------------------- faces
INK = (28, 26, 48)


def eyes(cx, cy, gap, r, look_x=0, look_y=0, scared=False):
    for side in (-1, 1):
        ex = cx + side * gap
        circle(ex, cy, r, (255, 255, 255))
        circle(ex + look_x, cy + look_y, r * (0.34 if scared else 0.45), INK)
        circle(ex + look_x + r * 0.18, cy + look_y - r * 0.18, r * 0.14,
               (255, 255, 255))


def mouth_o(cx, cy, r):
    ellipse(cx, cy, r, r * 1.25, INK)
    ellipse(cx, cy + r * 0.35, r * 0.55, r * 0.5, (190, 70, 80))


def smile(cx, cy, r):
    for s in range(41):
        a = math.pi * (0.15 + 0.7 * s / 40)
        circle(cx + r * math.cos(a), cy + r * 0.7 * math.sin(a), 4, INK)


def arm(x1, y1, x2, y2, color):
    line(x1, y1, x2, y2, 13, color)
    circle(x2, y2, 11, color)


# ------------------------------------------------------------------- scene
def draw():
    # night kitchen backdrop, darker toward the corners
    for y in range(H):
        for x in range(0, W, 4):
            d = math.hypot(x - 512, y - 470) / 760
            base = max(0.0, 1.0 - d)
            c = (int(8 + 26 * base), int(14 + 34 * base), int(44 + 58 * base))
            rect(x, y, x + 3, y, c)
    # faint stars / window dots in the dark
    for sx, sy in ((60, 120), (950, 90), (40, 520), (975, 470), (90, 900),
                   (940, 880), (512, 28), (200, 40), (830, 36)):
        circle(sx, sy, 4, (200, 215, 255))

    # fridge body
    rounded_rect(96, 56, 928, 972, 46, (168, 188, 208))       # steel shell
    rounded_rect(126, 86, 898, 942, 34, (74, 116, 158))        # cold interior
    # interior glow: bright near the lamp, deep blue at the edges
    for y in range(86, 943, 2):
        for x in range(126, 899, 2):
            d = math.hypot(x - 512, (y - 170) * 1.15) / 720
            g = max(0.0, 1.0 - d) ** 1.6
            c = (int(74 + 168 * g), int(116 + 126 * g), int(158 + 92 * g))
            rect(x, y, x + 1, y + 1, c)

    # door shelves hinted on the right edge
    for sy in (300, 520, 740):
        rect(856, sy, 896, sy + 12, (140, 175, 205))

    # glass shelves
    for sy in (330, 700):
        rect(150, sy, 874, sy + 10, (185, 220, 240))
        rect(150, sy + 10, 874, sy + 16, (110, 150, 185))

    # top shelf: sleepy jars and a bottle (silhouette-ish, low detail)
    for jx, jc, jh in ((215, (235, 120, 90), 95), (300, (120, 200, 130), 75),
                       (660, (240, 190, 80), 85)):
        rounded_rect(jx, 330 - jh, jx + 62, 330, 12, jc)
        rect(jx + 6, 330 - jh - 16, jx + 56, 330 - jh, (90, 90, 110))
    rounded_rect(745, 215, 795, 330, 14, (90, 170, 220))
    rect(758, 188, 782, 220, (90, 170, 220))
    rect(754, 176, 786, 190, (220, 80, 80))

    # fridge lamp + spotlight cone onto the meeting
    polygon([(470, 150), (554, 150), (800, 690), (224, 690)],
            (255, 244, 190), alpha=52)
    ellipse(512, 690, 300, 66, (255, 244, 190), alpha=60)
    circle(512, 138, 44, (255, 248, 205))
    circle(512, 138, 30, (255, 236, 150))
    rounded_rect(462, 88, 562, 112, 10, (120, 140, 165))

    # clock reading 3:00
    circle(806, 196, 66, INK)
    circle(806, 196, 58, (252, 250, 240))
    for k in range(12):
        a = 2 * math.pi * k / 12
        circle(806 + 46 * math.cos(a), 196 + 46 * math.sin(a),
               5 if k % 3 == 0 else 3, INK)
    line(806, 196, 806, 156, 9, INK)          # minute hand up
    line(806, 196, 842, 196, 11, (215, 60, 60))  # hour hand at 3
    circle(806, 196, 8, INK)

    # ------------------------------------------------ the plate-table
    ellipse(512, 676, 318, 78, (120, 140, 170))          # shadow rim
    ellipse(512, 664, 318, 78, (250, 250, 246))          # plate
    ellipse(512, 660, 258, 58, (225, 236, 244))          # inner plate
    # tiny crumbs / a pea and a noodle on the table
    circle(430, 668, 13, (90, 190, 90))
    circle(588, 678, 10, (90, 190, 90))
    for s in range(31):
        a = s / 30 * math.pi * 4
        circle(505 + 26 * math.cos(a), 656 + 10 * math.sin(a), 5,
               (250, 205, 110))

    # ------------------------------------------------ characters (back row)
    # 1) chicken drumstick, leaning in from the left
    arm(268, 540, 330, 612, (196, 116, 62))
    ellipse(252, 462, 82, 104, (222, 138, 72))
    ellipse(228, 420, 44, 58, (240, 168, 98))
    line(252, 548, 252, 622, 34, (252, 246, 232))        # bone
    circle(232, 634, 22, (252, 246, 232))
    circle(272, 634, 22, (252, 246, 232))
    eyes(252, 448, 30, 19, look_x=6)
    mouth_o(252, 500, 13)

    # 2) cheese wedge with holes
    arm(398, 560, 452, 622, (214, 158, 30))
    polygon([(330, 620), (330, 452), (500, 620)], (250, 196, 52))
    polygon([(330, 452), (500, 620), (500, 648), (330, 648)], (232, 168, 36))
    for hx, hy, hr in ((372, 560, 24), (428, 596, 17), (366, 492, 14)):
        circle(hx, hy, hr, (222, 158, 32))
    eyes(382, 538, 24, 16, look_x=5)
    smile(384, 574, 18)

    # 3) boiled egg, the chair of the meeting (centre)
    arm(468, 540, 420, 606, (240, 230, 210))
    arm(596, 540, 644, 606, (240, 230, 210))
    ellipse(532, 492, 86, 112, (253, 250, 240))
    ellipse(532, 478, 86, 112, (253, 250, 240))
    circle(532, 512, 46, (250, 186, 44))                 # yolk belly
    circle(516, 496, 15, (253, 210, 92))
    eyes(532, 424, 30, 19, look_x=7)
    mouth_o(532, 464, 11)
    # empty speech bubble with three dots above the egg
    ellipse(468, 288, 68, 40, (255, 255, 255))
    polygon([(492, 320), (516, 372), (528, 316)], (255, 255, 255))
    for dx in (-30, 0, 30):
        circle(468 + dx, 288, 9, INK)

    # 4) carrot with leafy hair
    arm(676, 520, 724, 596, (226, 110, 40))
    for lx, tilt in ((640, -38), (672, 0), (704, 38)):
        line(672, 392, lx + tilt // 2, 316, 17, (70, 180, 84))
        circle(lx + tilt // 2, 310, 17, (70, 180, 84))
    polygon([(606, 398), (738, 398), (672, 648)], (244, 126, 44))
    for yy, half in ((470, 52), (530, 38), (584, 24)):
        line(672 - half, yy, 672 + half, yy + 8, 8, (210, 96, 32))
    eyes(672, 442, 27, 17, look_x=6)
    smile(672, 478, 19)

    # 5) pickle, tall and unbothered
    arm(806, 540, 760, 612, (70, 150, 70))
    ellipse(812, 508, 52, 128, (84, 172, 84))
    ellipse(796, 478, 20, 92, (116, 198, 110))
    for px, py in ((826, 452), (800, 560), (830, 596), (806, 420)):
        circle(px, py, 8, (60, 140, 62))
    eyes(812, 452, 24, 16, look_x=-6)
    smile(812, 488, 17)

    # ------------------------------------------------ front row
    # 6) milk-carton guard with a flashlight (front left)
    polygon([(300, 742), (690, 800), (690, 884), (300, 800)],
            (255, 242, 180), alpha=130)                  # flashlight beam
    arm(262, 812, 316, 776, (70, 130, 200))
    rounded_rect(176, 716, 292, 936, 10, (250, 250, 248))
    polygon([(176, 716), (234, 652), (292, 716)], (70, 130, 200))  # gable
    rect(176, 800, 292, 936, (70, 130, 200))
    circle(234, 868, 34, (255, 255, 255))
    circle(234, 868, 22, (250, 196, 52))
    rounded_rect(186, 726, 282, 798, 12, (226, 238, 248))  # face panel
    eyes(234, 756, 26, 17, look_x=7)
    line(206, 726, 226, 736, 8, INK)                     # stern brows
    line(262, 726, 242, 736, 8, INK)
    line(218, 792, 250, 792, 8, INK)
    # flashlight in hand
    polygon([(306, 758), (344, 770), (344, 800), (306, 792)], (60, 60, 78))
    rect(338, 766, 352, 804, (250, 220, 90))

    # 7) guilty cake slice with a bite taken out (front right, in the beam)
    arm(716, 846, 664, 896, (240, 170, 190))
    polygon([(700, 768), (884, 768), (884, 932), (700, 932)], (252, 238, 214))
    rect(700, 768, 884, 806, (244, 130, 168))            # frosting top
    rect(700, 842, 884, 872, (244, 130, 168))            # frosting stripe
    for fx in range(716, 884, 34):                       # drips
        circle(fx, 806, 13, (244, 130, 168))
    circle(792, 736, 26, (216, 44, 72))                  # cherry
    line(792, 714, 812, 690, 7, (90, 60, 40))
    circle(782, 728, 8, (255, 170, 185))
    # bite taken out of the top-right corner: scallops clipped to the
    # cake's own rectangle, so only cake pixels are eaten away
    for bx, by, br in ((884, 772, 34), (850, 768, 24), (884, 814, 24)):
        for yy in range(by - br, by + br + 1):
            for xx in range(bx - br, bx + br + 1):
                if (700 <= xx <= 884 and 768 <= yy <= 932
                        and math.hypot(xx - bx, yy - by) <= br):
                    put(xx, yy, (100, 144, 182))
    eyes(776, 824, 28, 18, look_x=-8, scared=True)       # shifty eyes
    for s in range(21):                                  # wobbly guilty mouth
        xx = 748 + s * 3
        put(int(xx), int(896 + 5 * math.sin(s / 3.0)), INK)
        circle(xx, 896 + 5 * math.sin(s / 3.0), 4, INK)
    circle(724, 862, 13, (250, 170, 180))                # blush
    circle(830, 862, 13, (250, 170, 180))
    # crumbs on its chin: the evidence
    for cx_, cy_ in ((758, 916), (792, 924), (820, 912)):
        circle(cx_, cy_, 7, (214, 164, 96))
    # big "!" of being caught, inside the fridge next to the cake
    rounded_rect(632, 716, 656, 788, 11, (255, 214, 64))
    circle(644, 812, 14, (255, 214, 64))

    # soft vignette over the fridge opening
    for y in range(86, 943, 2):
        for x in range(126, 899, 2):
            d = math.hypot(x - 512, y - 520) / 640
            if d > 0.72:
                blend(x, y, (16, 28, 70), int(min(120, (d - 0.72) * 260)))
                blend(x + 1, y + 1, (16, 28, 70),
                      int(min(120, (d - 0.72) * 260)))


# --------------------------------------------------------------------- PNG
def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += canvas[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
