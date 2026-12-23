#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Pure-stdlib program (no Pillow, no external libs) that draws one square
1024x1024 PNG to /output/entry.png (or ./output/entry.png when run locally).

The joke: an orange tabby sits calmly on the kitchen table with huge,
wide, utterly innocent eyes -- while the open window's curtain billows in
a gust of wind, the wind lines sweeping across the frame toward a mug
that lies tipped on its side, coffee spilled in a puddle beside it.
The cat did not do it. The wind did. The cat would like that on record.
"""

import math
import os
import struct
import sys
import zlib

OUT = "/output/entry.png"
SIZE = 1024
SS = 2  # supersampling factor for smooth edges
W = SIZE * SS
H = SIZE * SS


# ---------------------------------------------------------------- palette
CREAM_TOP = (251, 243, 220)
CREAM_BOT = (243, 226, 180)
WOOD_TOP = (198, 138, 78)
WOOD_BOT = (158, 104, 52)
WOOD_LINE = (140, 92, 44)
SKY_TOP = (168, 214, 240)
SKY_BOT = (232, 246, 253)
FRAME = (255, 255, 255)
CURTAIN = (169, 198, 232)
CURTAIN_DARK = (132, 168, 214)
CURTAIN_LIGHT = (205, 224, 245)
WIND = (150, 180, 205)
CAT = (232, 150, 74)
CAT_DARK = (198, 110, 44)
CAT_LIGHT = (250, 214, 164)
CAT_CREAM = (253, 236, 205)
PINK = (244, 170, 178)
NOSE = (226, 110, 120)
EYE_WHITE = (255, 255, 255)
PUPIL = (38, 28, 20)
MUG = (255, 255, 255)
MUG_BLUE = (74, 130, 196)
COFFEE = (74, 44, 20)
COFFEE_LIGHT = (110, 66, 30)
SPOON = (196, 200, 205)
SHADOW = (0, 0, 0)
INK = (52, 44, 36)
BUBBLE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def px(self, x, y, color, alpha=1.0):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if alpha >= 1.0:
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]
        else:
            self.buf[i] = int(self.buf[i] * (1 - alpha) + color[0] * alpha)
            self.buf[i + 1] = int(self.buf[i + 1] * (1 - alpha) + color[1] * alpha)
            self.buf[i + 2] = int(self.buf[i + 2] * (1 - alpha) + color[2] * alpha)

    def hline(self, x0, x1, y, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            row = bytes(color) * n
            self.buf[i:i + n * 3] = row
        else:
            for x in range(x0, x1 + 1):
                self.px(x, y, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0), int(y1) + 1):
            self.hline(x0, x1, y, color, alpha)

    def vgrad(self, y0, y1, top, bot):
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / max(1, (y1 - y0))
            self.hline(0, self.w - 1, y, lerp(top, bot, t))

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
        for dy in range(-ry, ry + 1):
            t = dy / ry
            if abs(t) > 1:
                continue
            hw = rx * math.sqrt(max(0.0, 1 - t * t))
            self.hline(cx - hw, cx + hw, cy + dy, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        # scanline fill
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    t = (y - yy0) / (yy1 - yy0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(xs[k], xs[k + 1], y, color, alpha)

    def round_rect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + dx * t, y0 + dy * t, r, color, alpha)

    def line(self, x0, y0, x1, y1, color, alpha=1.0, width=1):
        self.thick_line(x0, y0, x1, y1, width, color, alpha)

    def bezier(self, p0, p1, p2, width, color, alpha=1.0, steps=60):
        prev = None
        for i in range(steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = cx + r * math.cos(a)
            y = cy + r * math.sin(a)
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)


# ------------------------------------------------------------- tiny font
# 5x7 glyphs for the letters we need: A E I M N S T W ' . and space.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(cv, text, x, y, scale, color):
    cx = x
    for ch in text:
        g = FONT.get(ch, FONT[" "])
        for row in range(7):
            for col in range(5):
                if g[row][col] == "1":
                    cv.rect(cx + col * scale, y + row * scale,
                            cx + (col + 1) * scale - 1,
                            y + (row + 1) * scale - 1, color)
        cx += 6 * scale


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ------------------------------------------------------------------ scene
def draw_scene(cv):
    S = SS  # all coordinates below are in 1024-space, scaled by S
    def X(v):
        return v * S

    # --- wall + table ---
    cv.vgrad(0, X(640), CREAM_TOP, CREAM_BOT)
    # soft warm glow top-right
    cv.ellipse(X(880), X(120), X(330), X(260), (255, 248, 225), alpha=0.35)
    # table
    for y in range(X(640), H):
        t = (y - X(640)) / (H - X(640))
        cv.hline(0, W - 1, y, lerp(WOOD_TOP, WOOD_BOT, t))
    cv.hline(0, W - 1, X(640), (226, 170, 105))
    cv.hline(0, W - 1, X(641), (120, 78, 36))
    # plank lines on the table
    for yy in (730, 830, 930):
        cv.hline(0, W - 1, X(yy), WOOD_LINE, alpha=0.35)
        cv.hline(0, W - 1, X(yy) + 2, (214, 158, 96), alpha=0.5)
    # baseboard shadow where wall meets table
    cv.rect(0, X(628), W - 1, X(640), (0, 0, 0), alpha=0.08)

    # --- window (top-left) ---
    wx0, wy0, wx1, wy1 = X(70), X(70), X(360), X(400)
    cv.round_rect(wx0, wy0, wx1, wy1, X(14), FRAME)
    # sky inside
    for y in range(wy0 + X(14), wy1 - X(14)):
        t = (y - wy0) / (wy1 - wy0)
        cv.hline(wx0 + X(14), wx1 - X(14), y, lerp(SKY_TOP, SKY_BOT, t))
    # sun
    cv.circle(X(300), X(140), X(34), (255, 214, 90))
    cv.circle(X(300), X(140), X(26), (255, 226, 130))
    # clouds
    for cx, cy, r in ((150, 180, 26), (180, 170, 32), (210, 182, 24),
                      (120, 300, 22), (150, 292, 28)):
        cv.circle(X(cx), X(cy), X(r), (255, 255, 255), alpha=0.9)
    # window cross bars
    cv.rect(wx0 + X(14), X(225), wx1 - X(14), X(241), FRAME)
    cv.rect(X(207), wy0 + X(14), X(223), wy1 - X(14), FRAME)
    # sill
    cv.round_rect(X(56), X(398), X(374), X(420), X(8), FRAME)
    cv.rect(X(56), X(416), X(374), X(420), (210, 210, 210))

    # --- curtain billowing from the window (the culprit: a gust) ---
    # rod above the window
    cv.rect(X(56), X(56), X(430), X(70), (120, 90, 70))
    for rx in (90, 150, 210, 270, 330, 390):
        cv.circle(X(rx), X(74), X(9), (120, 90, 70))
    # main billow: a sail-shaped panel, top edge on the rod, right edge
    # blown out by the wind, bottom tip flapping down-left
    cv.polygon([
        (X(312), X(76)), (X(408), X(76)), (X(478), X(128)),
        (X(540), X(200)), (X(558), X(268)), (X(535), X(340)),
        (X(480), X(395)), (X(400), X(425)), (X(345), X(410)),
        (X(325), X(330)), (X(312), X(190)),
    ], CURTAIN)
    # vertical fold shading fanning from the rod to the flapping tip
    cv.bezier((X(340), X(80)), (X(360), X(220)), (X(350), X(400)),
              X(14), CURTAIN_DARK, alpha=0.5)
    cv.bezier((X(380), X(80)), (X(430), X(230)), (X(410), X(415)),
              X(14), CURTAIN_DARK, alpha=0.5)
    cv.bezier((X(430), X(90)), (X(500), X(240)), (X(470), X(395)),
              X(12), CURTAIN_DARK, alpha=0.45)
    cv.bezier((X(360), X(80)), (X(390), X(220)), (X(375), X(405)),
              X(10), CURTAIN_LIGHT, alpha=0.7)
    # hem wave along the bottom edge
    cv.bezier((X(345), X(408)), (X(410), X(432)), (X(480), X(392)),
              X(9), CURTAIN_DARK, alpha=0.6)

    # --- wind swoosh lines racing from curtain tip toward the mug ---
    # strong S-curves so they read as gusts, not sticks; small curls
    # where each gust hits the spill
    cv.bezier((X(470), X(395)), (X(350), X(540)), (X(400), X(660)),
              X(8), WIND, alpha=0.7)
    cv.bezier((X(500), X(360)), (X(380), X(480)), (X(430), X(620)),
              X(6), WIND, alpha=0.55)
    cv.bezier((X(440), X(420)), (X(330), X(560)), (X(370), X(690)),
              X(6), WIND, alpha=0.5)
    # spiral curls where each gust hits the spill: outer + inner arc
    # per swirl so they read as spinning gusts, not stray rings;
    # a third small swirl lands the gust right on the spill
    cv.arc(X(400), X(660), X(22), 0.6, 5.2, X(7), WIND, alpha=0.85)
    cv.arc(X(400), X(660), X(11), 0.9, 5.0, X(6), WIND, alpha=0.7)
    cv.arc(X(432), X(618), X(17), 0.8, 5.4, X(6), WIND, alpha=0.8)
    cv.arc(X(432), X(618), X(8), 1.1, 5.0, X(5), WIND, alpha=0.65)
    cv.arc(X(360), X(700), X(13), 0.4, 4.6, X(5), WIND, alpha=0.6)

    # --- shadows on the table ---
    cv.ellipse(X(655), X(880), X(190), X(34), SHADOW, alpha=0.18)
    cv.ellipse(X(390), X(845), X(150), X(26), SHADOW, alpha=0.16)

    # --- coffee puddle (spilled, spreading from the tipped mug) ---
    cv.ellipse(X(265), X(850), X(120), X(34), COFFEE)
    cv.ellipse(X(265), X(843), X(104), X(26), COFFEE_LIGHT)
    cv.ellipse(X(340), X(835), X(52), X(16), COFFEE)
    cv.ellipse(X(190), X(857), X(34), X(11), COFFEE)
    # shine on puddle
    cv.ellipse(X(230), X(841), X(34), X(7), (255, 255, 255), alpha=0.25)

    # --- the tipped mug, lying on its side (capsule body, handle up) ---
    mx0, mx1, my0, my1 = X(320), X(470), X(762), X(838)
    myc = (my0 + my1) // 2
    # handle sticking up from the right end
    cv.arc(X(458), X(770), X(36), -2.4, 0.5, X(15), MUG)
    cv.arc(X(458), X(770), X(36), -2.4, 0.5, X(7), (238, 238, 240))
    # body: capsule
    cv.rect(mx0, my0, mx1, my1, MUG)
    cv.ellipse(mx0, myc, X(12), (my1 - my0) // 2, MUG)
    cv.ellipse(mx1, myc, X(12), (my1 - my0) // 2, MUG)
    # blue band around the middle
    cv.rect(X(400), my0, X(440), my1, MUG_BLUE)
    # mouth (open end, left) with coffee rim
    cv.ellipse(mx0, myc, X(11), X(34), (210, 214, 218))
    cv.ellipse(mx0, myc, X(7), X(27), COFFEE)
    # coffee trail from mouth to puddle
    cv.polygon([(mx0 - X(6), myc - X(8)), (mx0 - X(6), myc + X(10)),
                (X(340), X(840)), (X(335), X(824))], COFFEE)
    # droplets flung mid-air
    for dx, dy, r in ((310, 730, 9), (280, 705, 7), (335, 690, 6),
                      (255, 750, 6), (295, 670, 5)):
        cv.circle(X(dx), X(dy), X(r), COFFEE)
        cv.circle(X(dx) - X(2), X(dy) - X(2), X(max(2, r // 3)),
                  (255, 255, 255), alpha=0.35)
    # spoon lying below the puddle
    cv.thick_line(X(230), X(898), X(300), X(918), X(7), SPOON)
    cv.ellipse(X(224), X(896), X(18), X(12), SPOON)
    cv.ellipse(X(224), X(896), X(12), X(8), (220, 224, 228))

    # --- the cat: orange tabby, sitting calmly, totally innocent ---
    # tail curled around the base (striped bands, not dots)
    cv.arc(X(660), X(845), X(120), 0.15, 2.9, X(30), CAT)
    cv.arc(X(660), X(845), X(120), 0.15, 2.9, X(18), CAT_LIGHT)
    for a in (0.6, 1.2, 1.8, 2.4):
        x0 = X(660) + X(106) * math.cos(a)
        y0 = X(845) + X(106) * math.sin(a)
        x1 = X(660) + X(134) * math.cos(a)
        y1 = X(845) + X(134) * math.sin(a)
        cv.thick_line(x0, y0, x1, y1, X(12), CAT_DARK, alpha=0.8)
    # tail tip
    cv.circle(X(660) + X(120) * math.cos(2.9), X(845) + X(120) * math.sin(2.9),
              X(18), CAT_LIGHT)

    # body (sitting loaf)
    cv.ellipse(X(655), X(730), X(150), X(160), CAT)
    # chest / belly cream
    cv.ellipse(X(655), X(760), X(100), X(120), CAT_CREAM)
    # haunches
    cv.ellipse(X(545), X(820), X(62), X(70), CAT)
    cv.ellipse(X(765), X(820), X(62), X(70), CAT)
    # body stripes
    for sx, sy, ang in ((540, 660, 0.5), (545, 720, 0.4), (770, 660, -0.5),
                        (765, 720, -0.4), (600, 620, 0.2), (710, 620, -0.2)):
        cv.thick_line(X(sx), X(sy), X(sx) + X(26) * math.cos(ang),
                      X(sy) + X(26) * math.sin(ang), X(10), CAT_DARK, alpha=0.75)
    # front legs
    cv.round_rect(X(592), X(700), X(640), X(868), X(20), CAT)
    cv.round_rect(X(670), X(700), X(718), X(868), X(20), CAT)
    cv.round_rect(X(592), X(700), X(640), X(868), X(20), CAT_LIGHT, alpha=0.25)
    # paws
    cv.ellipse(X(616), X(862), X(30), X(18), CAT_LIGHT)
    cv.ellipse(X(694), X(862), X(30), X(18), CAT_LIGHT)
    # toe lines
    cv.line(X(606), X(852), X(606), X(872), CAT_DARK, alpha=0.5, width=X(3))
    cv.line(X(626), X(852), X(626), X(872), CAT_DARK, alpha=0.5, width=X(3))
    cv.line(X(684), X(852), X(684), X(872), CAT_DARK, alpha=0.5, width=X(3))
    cv.line(X(704), X(852), X(704), X(872), CAT_DARK, alpha=0.5, width=X(3))

    # ears
    cv.polygon([(X(548), X(400)), (X(578), X(300)), (X(622), X(372))], CAT)
    cv.polygon([(X(688), X(372)), (X(732), X(300)), (X(762), X(400))], CAT)
    cv.polygon([(X(566), X(384)), (X(582), X(330)), (X(606), X(368))], PINK)
    cv.polygon([(X(704), X(368)), (X(728), X(330)), (X(744), X(384))], PINK)
    # head
    cv.circle(X(655), X(470), X(132), CAT)
    # forehead stripes
    for fx in (615, 655, 695):
        cv.thick_line(X(fx), X(356), X(fx), X(392), X(10), CAT_DARK, alpha=0.7)
    # cream muzzle
    cv.ellipse(X(615), X(545), X(52), X(42), CAT_CREAM)
    cv.ellipse(X(695), X(545), X(52), X(42), CAT_CREAM)
    cv.ellipse(X(655), X(560), X(58), X(40), CAT_CREAM)

    # --- the innocent eyes: huge, round, wide, looking up at you ---
    for ex in (598, 712):
        cv.ellipse(X(ex), X(450), X(40), X(46), EYE_WHITE)
        cv.ellipse(X(ex), X(450), X(40), X(46), (0, 0, 0), alpha=0.06)
    # pupils, slightly up-left (the classic "who, me?" glance)
    for ex in (598, 712):
        cv.circle(X(ex) - X(6), X(444), X(19), PUPIL)
        cv.circle(X(ex) - X(12), X(436), X(7), (255, 255, 255))
        cv.circle(X(ex) + X(2), X(452), X(3), (255, 255, 255), alpha=0.8)
    # eye outlines (upper lash line)
    cv.arc(X(598), X(450), X(42), 3.35, 6.05, X(5), CAT_DARK, alpha=0.85)
    cv.arc(X(712), X(450), X(42), 3.35, 6.05, X(5), CAT_DARK, alpha=0.85)
    # raised innocent eyebrows
    cv.arc(X(598), X(438), X(44), 3.6, 5.8, X(6), CAT_DARK, alpha=0.55)
    cv.arc(X(712), X(438), X(44), 3.6, 5.8, X(6), CAT_DARK, alpha=0.55)

    # nose + mouth
    cv.polygon([(X(640), X(520)), (X(670), X(520)), (X(655), X(540))], NOSE)
    cv.arc(X(655), X(540), X(16), 0.15, 1.45, X(5), CAT_DARK, alpha=0.8)
    cv.arc(X(655), X(540), X(16), 1.7, 3.0, X(5), CAT_DARK, alpha=0.8)
    cv.line(X(655), X(540), X(655), X(556), CAT_DARK, alpha=0.8, width=X(5))
    # blush
    cv.ellipse(X(545), X(520), X(26), X(16), PINK, alpha=0.45)
    cv.ellipse(X(765), X(520), X(26), X(16), PINK, alpha=0.45)
    # whiskers
    for wy, dx in ((505, -1), (525, -1), (545, -1), (505, 1), (525, 1), (545, 1)):
        x0 = X(655) + dx * X(70)
        x1 = X(655) + dx * X(150)
        y1 = X(wy) + (X(14) if wy > 525 else -X(10)) * (1 if dx > 0 else 1)
        cv.line(x0, X(wy), x1, y1, (255, 255, 255), alpha=0.85, width=X(3))

    # --- speech bubble: the denial, on the record ---
    bx0, by0, bx1, by1 = X(742), X(84), X(978), X(196)
    # tail first, then the bubble body over its base
    cv.polygon([(X(790), by1 - X(4)), (X(830), by1 - X(4)),
                (X(760), X(300))], BUBBLE)
    cv.round_rect(bx0 - X(4), by0 - X(4), bx1 + X(4), by1 + X(4),
                  X(30), (90, 80, 70))
    cv.round_rect(bx0, by0, bx1, by1, X(26), BUBBLE)
    # text
    msg = "IT WASN'T ME."
    sc = 4 * S
    tw = text_width(msg, sc)
    tx = (bx0 + bx1 - tw) // 2
    ty = (by0 + by1 - 7 * sc) // 2
    draw_text(cv, msg, tx, ty, sc, INK)


# ------------------------------------------------------------------- png
def downsample(cv):
    out = bytearray(SIZE * SIZE * 3)
    src = cv.buf
    for y in range(SIZE):
        for x in range(SIZE):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += src[i]
                    g += src[i + 1]
                    b += src[i + 2]
            o = (y * SIZE + x) * 3
            n = SS * SS
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return out


def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(rgb, path):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    # The grader reads the output as a different user; this VM's umask
    # (007) leaves new files mode 0660, so make the PNG world-readable.
    os.chmod(path, 0o644)
    return len(png)


def main():
    out = OUT if os.path.isdir("/output") else os.path.join("output", "entry.png")
    cv = Canvas(W, H)
    draw_scene(cv)
    rgb = downsample(cv)
    n = write_png(rgb, out)
    print("wrote %s (%d bytes, %dx%d)" % (out, n, SIZE, SIZE))
    assert n <= 1048576, "PNG over 1 MiB!"
    return 0


if __name__ == "__main__":
    sys.exit(main())
