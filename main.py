#!/usr/bin/env python3
"""One Image: Santa's Reindeer Caught Napping on the Job.

Wordless cartoon, pure Python stdlib (hand-rolled rasterizer + PNG
encoder). Christmas Eve: a chubby reindeer is sprawled belly-up in
the snow, head pillowed on Santa's gift sack, one harness strap on
and the other dangling unbuckled, sleep bubbles rising -- while the
loaded sleigh waits and Santa holds up a ringing alarm clock that
the reindeer completely ignores. No text anywhere in the picture.
Writes /output/entry.png (1024x1024, <= 1 MiB).
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def set_px(x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend_px(x, y, c, a):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def fill_circle(cx, cy, r, c, alpha=1.0):
    r = int(r)
    for y in range(int(cy) - r, int(cy) + r + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = int((r * r - dy * dy) ** 0.5)
        for x in range(int(cx) - dx, int(cx) + dx + 1):
            if alpha >= 1.0:
                set_px(x, y, c)
            else:
                blend_px(x, y, c, alpha)


def fill_ellipse(cx, cy, rx, ry, c, alpha=1.0, rot=0.0):
    """Ellipse, optionally rotated by rot radians."""
    cosr, sinr = math.cos(rot), math.sin(rot)
    R = int(max(rx, ry)) + 2
    for y in range(int(cy) - R, int(cy) + R + 1):
        for x in range(int(cx) - R, int(cx) + R + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cosr + dy * sinr) / rx
            v = (-dx * sinr + dy * cosr) / ry
            if u * u + v * v <= 1.0:
                if alpha >= 1.0:
                    set_px(x, y, c)
                else:
                    blend_px(x, y, c, alpha)


def fill_poly(points, c):
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for x in range(int(xs[k]), int(xs[k + 1]) + 1):
                set_px(x, y, c)


def fill_rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            set_px(x, y, c)


def thick_line(x0, y0, x1, y1, c, w, alpha=1.0):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c, alpha)


def curve(p0, p1, p2, c, w, alpha=1.0):
    """Quadratic bezier stroke."""
    for i in range(81):
        t = i / 80
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        fill_circle(x, y, w / 2, c, alpha)


def arc(cx, cy, r, a0, a1, c, w, alpha=1.0):
    steps = max(12, int(abs(a1 - a0) * r))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        fill_circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, c, alpha)


def ellipse_ring(cx, cy, rx, ry, c, w, alpha=1.0, rot=0.0):
    cosr, sinr = math.cos(rot), math.sin(rot)
    for i in range(241):
        a = 2 * math.pi * i / 240
        u, v = rx * math.cos(a), ry * math.sin(a)
        fill_circle(cx + u * cosr - v * sinr, cy + u * sinr + v * cosr,
                    w / 2, c, alpha)


# ---- palette ---------------------------------------------------------------
SKY_TOP = (16, 28, 66)
SKY_BOT = (64, 98, 152)
MOON = (252, 240, 200)
MOON_D = (232, 214, 160)
SNOW = (228, 238, 252)
SNOW_SH = (186, 205, 235)
PINE = (22, 62, 66)
PINE_D = (14, 44, 50)
FUR = (166, 106, 62)        # reindeer brown
FUR_D = (122, 72, 38)       # outline / dark fur
BELLY = (240, 214, 175)     # pale belly / muzzle
ANTLER = (110, 76, 44)
HOOF = (62, 42, 30)
NOSE = (224, 44, 48)        # Rudolph red
RED = (198, 36, 42)         # sleigh / Santa / harness
RED_D = (150, 24, 32)
GOLD = (246, 190, 70)
GOLD_D = (205, 146, 38)
GREEN = (42, 128, 74)
SACK = (46, 112, 66)
SACK_D = (32, 84, 48)
SKIN = (250, 205, 170)
WHITE = (255, 255, 255)
CREAM = (252, 246, 232)
BROWN = (96, 58, 32)        # reins / strap leather
BLACK = (36, 30, 34)
PINK = (244, 150, 140)
BUBBLE = (190, 222, 250)

random.seed(1224)

# ---- sky gradient ------------------------------------------------------------
for y in range(H):
    t = min(1.0, y / 760)
    r = int(SKY_TOP[0] + (SKY_BOT[0] - SKY_TOP[0]) * t)
    g = int(SKY_TOP[1] + (SKY_BOT[1] - SKY_TOP[1]) * t)
    b = int(SKY_TOP[2] + (SKY_BOT[2] - SKY_TOP[2]) * t)
    i = y * W * 3
    buf[i:i + W * 3] = bytes((r, g, b)) * W

# stars
for _ in range(170):
    x, y = random.randrange(W), random.randrange(640)
    fill_circle(x, y, random.choice((1.6, 2.2, 3.0)), WHITE,
                alpha=random.uniform(0.35, 0.9))

# moon, upper left, with soft halo
for r, a in ((185, 0.05), (150, 0.07), (122, 0.10)):
    fill_circle(168, 158, r, MOON, alpha=a)
fill_circle(168, 158, 96, MOON)
fill_circle(132, 128, 17, MOON_D, alpha=0.55)
fill_circle(196, 188, 13, MOON_D, alpha=0.5)
fill_circle(206, 116, 10, MOON_D, alpha=0.45)
fill_circle(150, 204, 9, MOON_D, alpha=0.4)

# distant snowy hills
fill_ellipse(180, 790, 420, 130, (150, 178, 220))
fill_ellipse(860, 800, 460, 140, (138, 168, 214))

# pine silhouettes on both edges
def pine(cx, base_y, h):
    fill_rect(cx - 9, base_y - h * 0.16, cx + 9, base_y, (70, 46, 30))
    for k in range(4):
        wdt = h * (0.42 - 0.085 * k)
        yb = base_y - h * 0.10 - k * h * 0.21
        yt = yb - h * 0.34
        fill_poly([(cx - wdt, yb), (cx + wdt, yb), (cx, yt)],
                  PINE if k % 2 == 0 else PINE_D)
        # snow dusting on each tier
        fill_poly([(cx - wdt * 0.45, yb - h * 0.13),
                   (cx + wdt * 0.45, yb - h * 0.13),
                   (cx, yt + h * 0.05)], SNOW)


pine(52, 760, 430)
pine(120, 790, 300)
pine(982, 770, 400)
pine(928, 800, 270)

# ---- snow ground ---------------------------------------------------------------
fill_rect(0, 748, W - 1, H - 1, SNOW)
fill_ellipse(512, 752, 640, 66, SNOW)
fill_ellipse(150, 980, 340, 80, SNOW_SH, alpha=0.35)
fill_ellipse(900, 1000, 360, 76, SNOW_SH, alpha=0.3)
# soft shadows under the actors
fill_ellipse(470, 888, 330, 40, SNOW_SH, alpha=0.75)
fill_ellipse(830, 880, 210, 34, SNOW_SH, alpha=0.75)

# ---- Santa (behind the sleigh, right side) -------------------------------------
sx = 884
# legs + boots (one boot lifted, tapping)
thick_line(sx - 34, 700, sx - 40, 838, RED_D, 46)
thick_line(sx + 36, 700, sx + 66, 806, RED_D, 46)
fill_ellipse(sx - 34, 852, 40, 20, BLACK)            # planted boot
fill_ellipse(sx + 84, 812, 40, 19, BLACK, rot=-0.5)  # tapping boot, toe up
arc(sx + 108, 778, 34, -0.4, 0.9, WHITE, 6, alpha=0.75)   # tap motion arcs
arc(sx + 108, 778, 54, -0.3, 0.8, WHITE, 6, alpha=0.45)
# coat
fill_poly([(sx - 78, 726), (sx + 78, 726), (sx + 58, 500), (sx - 58, 500)], RED)
fill_rect(sx - 72, 690, sx + 72, 726, CREAM)         # fur hem
fill_rect(sx - 66, 612, sx + 66, 652, BLACK)         # belt
fill_rect(sx - 24, 614, sx + 24, 650, GOLD)
fill_rect(sx - 13, 623, sx + 13, 641, BLACK)
thick_line(sx, 500, sx, 612, CREAM, 22)              # fur trim
# right arm akimbo (hand on hip, unimpressed)
thick_line(sx + 52, 528, sx + 112, 596, RED, 42)
thick_line(sx + 112, 596, sx + 58, 640, RED, 38)
fill_circle(sx + 54, 642, 21, SKIN)
# left arm stretched out toward the reindeer, holding the alarm clock up
thick_line(sx - 52, 528, sx - 128, 452, RED, 42)
thick_line(sx - 128, 452, sx - 140, 404, RED, 38)
fill_circle(sx - 140, 400, 21, CREAM)                # fur cuff
fill_circle(sx - 140, 392, 18, SKIN)
# head, beard, hat
fill_ellipse(sx, 452, 74, 88, CREAM)                 # beard mass
fill_circle(sx, 398, 56, SKIN)                       # face
fill_ellipse(sx, 448, 52, 58, CREAM)                 # beard front
fill_ellipse(sx - 58, 420, 20, 44, CREAM)             # side hair
fill_ellipse(sx + 58, 420, 20, 44, CREAM)
fill_circle(sx - 20, 392, 6, BLACK)                  # eyes, looking left
fill_circle(sx + 14, 392, 6, BLACK)
thick_line(sx - 34, 376, sx - 8, 370, CREAM, 10)     # raised brows
thick_line(sx + 2, 370, sx + 28, 376, CREAM, 10)
fill_circle(sx - 4, 410, 11, PINK)                   # nose
fill_ellipse(sx - 38, 414, 15, 10, PINK, alpha=0.55)  # cheeks
fill_ellipse(sx + 32, 414, 15, 10, PINK, alpha=0.55)
thick_line(sx - 22, 440, sx + 14, 440, (160, 90, 70), 7)  # flat, waiting mouth
fill_poly([(sx - 60, 362), (sx + 60, 362), (sx + 96, 268), (sx + 30, 300)],
          RED)                                        # hat flop
fill_ellipse(sx, 360, 64, 20, CREAM)                 # hat brim
fill_circle(sx + 100, 272, 24, CREAM)                # pompom

# ringing alarm clock in Santa's raised hand
cxk, cyk = sx - 140, 322
arc(cxk, cyk, 92, 2.6, 3.7, GOLD, 8, alpha=0.8)      # ring motion arcs
arc(cxk, cyk, 92, -0.55, 0.55, GOLD, 8, alpha=0.8)
arc(cxk, cyk, 116, 2.75, 3.55, GOLD, 7, alpha=0.45)
arc(cxk, cyk, 116, -0.4, 0.4, GOLD, 7, alpha=0.45)
thick_line(cxk - 34, cyk - 52, cxk - 52, cyk - 78, GOLD_D, 12)  # bell stems
thick_line(cxk + 34, cyk - 52, cxk + 52, cyk - 78, GOLD_D, 12)
fill_ellipse(cxk - 58, cyk - 84, 26, 17, GOLD, rot=-0.6)        # bells
fill_ellipse(cxk + 58, cyk - 84, 26, 17, GOLD, rot=0.6)
fill_circle(cxk, cyk - 74, 10, GOLD_D)                          # hammer
thick_line(cxk - 30, cyk + 58, cxk - 44, cyk + 84, GOLD_D, 11)  # feet
thick_line(cxk + 30, cyk + 58, cxk + 44, cyk + 84, GOLD_D, 11)
fill_circle(cxk, cyk, 66, RED)
fill_circle(cxk, cyk, 56, CREAM)
for k in range(12):                                   # hour dots, no numerals
    a = k * math.pi / 6
    fill_circle(cxk + 44 * math.cos(a), cyk + 44 * math.sin(a),
                5 if k % 3 == 0 else 3, BLACK)
thick_line(cxk, cyk, cxk, cyk - 36, BLACK, 8)         # hands: nearly midnight
thick_line(cxk, cyk, cxk + 30, cyk + 12, BLACK, 7)
fill_circle(cxk, cyk, 7, RED)

# ---- the waiting sleigh ---------------------------------------------------------
# gifts piled in the back
def gift(x, y, s, box, ribbon):
    fill_rect(x, y, x + s, y + s * 0.82, box)
    fill_rect(x + s * 0.42, y, x + s * 0.58, y + s * 0.82, ribbon)
    fill_rect(x, y + s * 0.33, x + s, y + s * 0.49, ribbon)
    fill_ellipse(x + s * 0.36, y - 8, 15, 9, ribbon, rot=-0.5)
    fill_ellipse(x + s * 0.64, y - 8, 15, 9, ribbon, rot=0.5)


gift(756, 548, 104, GREEN, GOLD)
gift(848, 584, 88, (64, 110, 196), CREAM)
gift(694, 592, 78, (150, 70, 170), GOLD)
# hull: big red boat shape with curled front (left)
fill_poly([(672, 656), (992, 656), (964, 764), (724, 764)], RED_D)
fill_poly([(672, 656), (992, 656), (964, 750), (730, 750)], RED)
fill_ellipse(680, 658, 34, 66, RED)                   # curled prow
fill_circle(674, 600, 30, RED)
fill_circle(674, 600, 17, GOLD)
thick_line(684, 672, 984, 672, GOLD, 12)              # gold trim
# string of coloured lights along the hull
for i, lx in enumerate(range(726, 976, 45)):
    col = [GOLD, (90, 220, 140), (110, 180, 255), (255, 130, 170)][i % 4]
    fill_circle(lx, 706 + (10 if i % 2 else 0), 11, col)
    fill_circle(lx - 3, 702 + (10 if i % 2 else 0), 3.5, WHITE)
# supports + golden runner
thick_line(748, 756, 738, 826, GOLD_D, 16)
thick_line(918, 756, 928, 826, GOLD_D, 16)
curve((664, 784), (724, 856), (836, 856), GOLD, 15)
thick_line(836, 856, 990, 856, GOLD, 15)
curve((664, 784), (642, 748), (666, 716), GOLD, 14)   # runner curl
# warm lantern hanging at the prow
for r, a in ((86, 0.05), (60, 0.08)):
    fill_circle(646, 692, r, GOLD, alpha=a)
thick_line(668, 656, 646, 664, BROWN, 7)
fill_rect(626, 664, 666, 722, GOLD_D)
fill_rect(634, 674, 658, 712, (255, 226, 150))
fill_circle(646, 694, 10, (255, 244, 200))

# slack reins: from the prow, sagging all the way down into the snow
curve((674, 640), (612, 812), (516, 842), BROWN, 9)
curve((674, 664), (644, 826), (552, 862), BROWN, 8)

# ---- Santa's gift sack, doing duty as a pillow ----------------------------------
fill_ellipse(306, 766, 200, 116, SACK_D)
fill_ellipse(306, 756, 190, 106, SACK)
fill_ellipse(246, 712, 92, 50, (66, 140, 88), alpha=0.8)   # sheen
# tied neck of the sack, flopped to the left
fill_poly([(150, 714), (96, 652), (160, 634), (200, 688)], SACK)
fill_ellipse(134, 660, 34, 24, SACK_D, rot=-0.7)
thick_line(172, 680, 228, 712, GOLD_D, 13)            # rope
fill_circle(182, 688, 13, GOLD)
# a gift box poking out beside the pillow
gift(392, 800, 74, RED, GOLD)

# ---- the reindeer, sprawled belly-up ----------------------------------------------
# legs in the air (drawn first so their bases tuck under the body)
def leg(x0, y0, x1, y1, x2, y2):
    thick_line(x0, y0, x1, y1, FUR_D, 52)
    thick_line(x1, y1, x2, y2, FUR_D, 44)
    thick_line(x0, y0, x1, y1, FUR, 42)
    thick_line(x1, y1, x2, y2, FUR, 34)
    fill_ellipse(x2, y2 - 6, 30, 22, HOOF, rot=0.3)   # hoof


leg(452, 640, 410, 512, 452, 428)     # front leg, bent
leg(548, 622, 566, 492, 616, 424)     # front leg, kicked up
leg(648, 664, 726, 560, 700, 462)     # hind leg
leg(706, 716, 806, 646, 812, 548)     # hind leg, flopped sideways

# tail poking out at the right
fill_ellipse(724, 806, 44, 30, FUR_D, rot=0.5)
fill_ellipse(730, 800, 34, 22, BELLY, rot=0.5)

# body: big chubby barrel, belly to the sky
fill_ellipse(500, 726, 248, 164, FUR_D, rot=-0.06)
fill_ellipse(500, 718, 238, 154, FUR, rot=-0.06)
fill_ellipse(512, 694, 178, 118, BELLY, rot=-0.06)    # pale belly up
fill_ellipse(512, 660, 120, 66, CREAM, alpha=0.55, rot=-0.06)  # belly sheen
# a few snowflakes settled on the belly
for (fx, fy) in [(452, 668), (560, 640), (512, 716), (612, 692)]:
    fill_circle(fx, fy, 7, WHITE, alpha=0.9)

# harness: one strap ON across the chest, with jingle bells
ellipse_ring(392, 700, 74, 138, RED, 30, rot=0.22)
ellipse_ring(392, 700, 74, 138, RED_D, 8, rot=0.22)
for (bx, by) in [(352, 596), (330, 664), (338, 736), (376, 800)]:
    fill_circle(bx, by, 17, GOLD)
    fill_circle(bx - 5, by - 5, 5, WHITE)
    thick_line(bx - 10, by + 8, bx + 10, by + 8, GOLD_D, 5)
# the OTHER strap: unbuckled, dangling off into the snow
curve((448, 812), (520, 902), (640, 896), RED, 26)
curve((448, 812), (520, 902), (640, 896), RED_D, 8)
fill_rect(628, 872, 676, 916, GOLD)                   # loose buckle
fill_rect(640, 884, 664, 904, SNOW)
fill_circle(560, 892, 15, GOLD)                       # its bell, in the snow
fill_circle(555, 887, 4.5, WHITE)
# slack reins in the foreground: sleigh prow -> sagging -> trailing in the snow
curve((716, 676), (668, 856), (566, 884), BROWN, 9)
curve((724, 700), (700, 868), (606, 902), BROWN, 8)
# warm lantern hanging off the prow, in front of everything
for r, a in ((80, 0.05), (56, 0.08)):
    fill_circle(724, 716, r, GOLD, alpha=a)
thick_line(716, 676, 724, 688, BROWN, 7)
fill_rect(704, 688, 744, 746, GOLD_D)
fill_rect(712, 698, 736, 736, (255, 226, 150))
fill_circle(724, 718, 10, (255, 244, 200))

# antlers (behind the head), sprawled into the snow / sky
def antler(x0, y0, flip):
    pts = [(x0, y0), (x0 + 26 * flip, y0 - 92), (x0 + 66 * flip, y0 - 168)]
    thick_line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], ANTLER, 24)
    thick_line(pts[1][0], pts[1][1], pts[2][0], pts[2][1], ANTLER, 19)
    thick_line(pts[1][0], pts[1][1], pts[1][0] + 58 * flip, pts[1][1] - 42,
               ANTLER, 15)
    thick_line(x0 + 12 * flip, y0 - 46, x0 - 40 * flip, y0 - 96, ANTLER, 14)
    thick_line(pts[2][0], pts[2][1], pts[2][0] + 44 * flip, pts[2][1] - 30,
               ANTLER, 13)


antler(330, 512, -1)
antler(408, 500, 1)

# ears, flopped
fill_ellipse(252, 540, 52, 26, FUR_D, rot=-0.7)
fill_ellipse(252, 540, 38, 17, PINK, rot=-0.7)
fill_ellipse(452, 548, 48, 24, FUR_D, rot=0.6)
fill_ellipse(452, 548, 34, 15, PINK, rot=0.6)

# head, pillowed on the sack, tilted in blissful sleep
fill_ellipse(352, 612, 138, 116, FUR_D, rot=-0.14)
fill_ellipse(352, 606, 128, 106, FUR, rot=-0.14)
fill_ellipse(300, 664, 84, 56, BELLY, rot=-0.14)      # muzzle
fill_circle(238, 640, 40, NOSE)                       # big red nose
fill_circle(224, 624, 13, WHITE, alpha=0.85)          # nose shine
fill_circle(252, 656, 7, (255, 170, 170), alpha=0.8)
# closed, happy eye (downward arc) + brow
arc(356, 584, 34, 0.25, math.pi - 0.25, FUR_D, 11)
arc(356, 552, 40, 3.5, 5.9, FUR_D, 9)
# contented smile, tongue lolling out
arc(306, 676, 34, 0.35, 2.2, FUR_D, 9)
fill_ellipse(330, 712, 20, 27, PINK, rot=0.25)
thick_line(330, 692, 332, 726, (214, 110, 104), 5)
fill_ellipse(428, 652, 30, 20, PINK, alpha=0.5)       # rosy cheek
# snow cap settled on the head
fill_ellipse(360, 508, 74, 26, WHITE, alpha=0.95, rot=-0.1)
fill_ellipse(330, 496, 40, 18, WHITE, alpha=0.9)

# sleep bubbles rising from the nose, each with a tiny crescent moon
for (bx, by, br) in [(196, 540, 30), (150, 452, 44), (188, 340, 60)]:
    fill_circle(bx, by, br, BUBBLE, alpha=0.30)
    ellipse_ring(bx, by, br, br, BUBBLE, 6, alpha=0.85)
    fill_circle(bx + br * 0.08, by, br * 0.42, MOON, alpha=0.95)
    fill_circle(bx + br * 0.30, by - br * 0.10, br * 0.36, BUBBLE, alpha=0.55)
    fill_circle(bx - br * 0.42, by - br * 0.48, br * 0.14, WHITE, alpha=0.9)

# falling snow over everything
for _ in range(260):
    x, y = random.randrange(W), random.randrange(H)
    fill_circle(x, y, random.choice((2.4, 3.4, 4.6, 6.0)), WHITE,
                alpha=random.uniform(0.5, 0.95))

# gentle vignette
for y in range(H):
    for x in range(0, W, 4):
        d = math.hypot(x - 512, y - 512) / 724
        if d > 0.72:
            a = 0.16 * (d - 0.72) / 0.28
            for dx in range(4):
                blend_px(x + dx, y, (10, 16, 40), a)

# ---- PNG encode (stdlib only) ------------------------------------------------------
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


raw = bytearray()
for y in range(H):
    raw.append(0)
    raw += buf[y * W * 3:(y + 1) * W * 3]

png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
png += chunk(b"IEND", b"")

out = os.environ.get("ENTRY_OUT", "/output/entry.png")
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
with open(out, "wb") as f:
    f.write(png)
print("wrote", out, len(png), "bytes,", W, "x", H)
