#!/usr/bin/env python3
"""Pixel-art sprite workshop for 「오이·뮤즈 네온 벙커」.

Draws every sprite with integer-pixel primitives, emits js/sprites-data.js,
and renders tools/preview.png (4x) for eyeballing.
"""
import math, json, os

# ---------------------------------------------------------------- palette
PAL = {
    '.': None,
    '0': '#07060f',
    '1': '#12102a',
    '2': '#1d1840',
    '3': '#2a2456',
    '4': '#3d3475',
    '5': '#5a45a8',
    '6': '#8f63ff',
    '7': '#c9a7ff',
    '8': '#35f0e0',
    '9': '#12b6c9',
    'a': '#0a6b7a',
    'b': '#ff48c8',
    'c': '#ff9ee6',
    'd': '#ffcf4a',
    'e': '#ff8a3d',
    'f': '#ff3b5c',
    'g': '#7a1226',
    'h': '#8ce85a',
    'i': '#4f9e2e',
    'j': '#2a6b18',
    'k': '#173a0e',
    'l': '#e8fff0',
    'm': '#a9b6d8',
    'n': '#61708f',
    'o': '#38405c',
    'p': '#f4c9a0',
    'q': '#c98d63',
    'r': '#6b4a2a',
    's': '#3d2a18',
    't': '#ffffff',
    'u': '#1e4f63',
    'v': '#3f8fa8',
    'w': '#9fe3f0',
    'x': '#00ff9c',
    'y': '#b8ff5c',
}


class C:
    """Tiny integer pixel canvas."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [['.'] * w for _ in range(h)]

    def set(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h and c != '.':
            self.px[y][x] = c

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[y][x]
        return '.'

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.set(x, y, c)

    def hline(self, x0, x1, y, c):
        for x in range(int(x0), int(x1) + 1):
            self.set(x, y, c)

    def vline(self, x, y0, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / float(ry) if ry else 0
            v = 1 - dy * dy
            if v <= 0:
                continue
            half = rx * math.sqrt(v)
            for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
                self.set(x, y, c)

    def arc_shade(self, cx, cy, rx, ry, c, x0, x1, y0, y1):
        """Recolour existing pixels inside a box (shading a region)."""
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                if self.get(x, y) != '.':
                    self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, thick=1):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            if thick == 1:
                self.set(x0, y0, c)
            elif thick == 2:
                self.rect(x0, y0, x0 + 1, y0 + 1, c) if (dx > dy) else self.rect(x0, y0, x0 + 1, y0 + 1, c)
            else:
                self.rect(x0 - 1, y0 - 1, x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def outline(self, c, diagonal=True):
        add = []
        offs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonal:
            offs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        for y in range(self.h):
            for x in range(self.w):
                if self.px[y][x] != '.':
                    continue
                for dx, dy in offs:
                    if self.get(x + dx, y + dy) not in ('.', c):
                        add.append((x, y))
                        break
        for x, y in add:
            self.set(x, y, c)

    def rows(self):
        return [''.join(r) for r in self.px]


# ---------------------------------------------------------------- helpers
def body_taper(cv, cx, y0, y1, hw_of, fill, light, dark, outline_c=None):
    for y in range(y0, y1 + 1):
        hw = hw_of((y - y0) / float(y1 - y0) if y1 > y0 else 0)
        cv.hline(round(cx - hw), round(cx + hw), y, fill)
    # light on upper-left, dark on lower-right edge
    for y in range(y0, y1 + 1):
        hw = hw_of((y - y0) / float(y1 - y0) if y1 > y0 else 0)
        cv.set(round(cx - hw), y, light)
        cv.set(round(cx - hw) + 1, y, light) if hw > 2 else None
        cv.set(round(cx + hw), y, dark)
    if outline_c:
        cv.outline(outline_c)


# ================================================================ OI
def make_oi():
    """Oi: a pickle-bodied melee tank. Head is the top of the pickle."""
    W, H = 28, 36
    cv = C(W, H)
    cx, top, bot, R = 14, 4, 30, 7.2

    def hw(y):
        if y < top + 7:
            k = (top + 7 - y) / 7.0
            return R * math.sqrt(max(0.0, 1 - k * k))
        if y > bot - 3:
            k = (y - (bot - 3)) / 3.4
            return R * math.sqrt(max(0.0, 1 - k * k))
        return R

    for y in range(top, bot + 1):
        h = hw(y)
        cv.hline(round(cx - h), round(cx + h), y, 'i')

    # volume: lit left flank, dark right flank, deep inner shade at the right belly
    for y in range(top, bot + 1):
        h = hw(y)
        l, r = round(cx - h), round(cx + h)
        for x in range(l, r + 1):
            rel = (x - cx) / max(1.0, h)
            if rel > 0.62:
                cv.set(x, y, 'j')
            elif rel > 0.3:
                cv.set(x, y, 'j' if y > 18 else 'i')
        cv.set(l, y, 'h')
        cv.set(l + 1, y, 'h')
        if y > 6:
            cv.set(l, y, 'i')
            cv.set(l + 1, y, 'h')

    # cucumber warts
    for (bx, by) in [(20, 21), (21, 26), (8, 25), (22, 17), (6, 27), (18, 29)]:
        if cv.get(bx, by) != '.':
            cv.rect(bx, by, bx + 1, by + 1, 'j')
            cv.set(bx, by, 'k')

    # --- headband across the crown, knot on the right, tails streaming left
    cv.rect(6, 8, 21, 9, 'b')
    cv.hline(6, 21, 8, 'c')
    cv.hline(6, 21, 9, 'g')
    cv.rect(22, 7, 24, 10, 'b')
    cv.hline(22, 24, 7, 'c')
    cv.rect(3, 9, 6, 10, 'b')
    cv.rect(1, 11, 4, 12, 'b')
    cv.rect(0, 13, 2, 14, 'b')
    cv.set(1, 12, 'c')
    cv.hline(0, 1, 15, 'g')

    # --- eyes
    for ex in (9, 16):
        cv.rect(ex, 12, ex + 3, 16, 'l')
        cv.rect(ex, 16, ex + 3, 16, 'm')
        cv.rect(ex + 1, 13, ex + 2, 15, '0')
        cv.set(ex + 1, 13, 't')
    cv.rect(8, 11, 12, 11, 'k')
    cv.rect(15, 11, 19, 11, 'k')

    # --- grin + cheek dots
    cv.hline(12, 15, 20, 'k')
    cv.set(11, 19, 'k')
    cv.set(16, 19, 'k')
    cv.set(10, 18, 'q')
    cv.set(17, 18, 'q')

    # --- front arm (right, toward the enemy) with a gloved fist
    cv.rect(20, 17, 23, 18, 'i')
    cv.rect(20, 17, 23, 17, 'h')
    cv.rect(23, 18, 25, 20, 'i')
    cv.rect(24, 19, 26, 21, 'h')
    cv.set(26, 20, 'l')
    # --- back arm (left) with a round riot shield
    cv.rect(3, 17, 6, 19, 'i')
    cv.rect(3, 17, 6, 17, 'h')
    cv.ellipse(4, 24, 4.2, 4.6, 'o')
    cv.ellipse(4, 23.4, 2.8, 3.0, 'n')
    cv.ellipse(4, 24, 1.3, 1.3, '8')
    cv.set(2, 21, 'm')
    cv.set(6, 27, 'm')

    # --- feet
    cv.rect(8, 30, 12, 33, 'j')
    cv.rect(8, 30, 12, 30, 'i')
    cv.rect(15, 30, 19, 33, 'j')
    cv.rect(15, 30, 19, 30, 'i')
    cv.hline(8, 12, 34, 'k')
    cv.hline(15, 19, 34, 'k')

    cv.outline('k')
    return cv


def make_muse():
    """Muse: floating ranged caster — deep hood, cyan visor, magenta cloak."""
    W, H = 24, 38
    cv = C(W, H)
    cx = 11

    # --- hood: a peaked dome
    for y in range(2, 15):
        k = (y - 2) / 13.0
        h = 2 + 7.0 * math.sin(k * math.pi * 0.62)
        cv.hline(round(cx - h), round(cx + h), y, '5')

    # hood lit edge / dark side
    for y in range(2, 15):
        k = (y - 2) / 13.0
        h = 2 + 7.0 * math.sin(k * math.pi * 0.62)
        l, r = round(cx - h), round(cx + h)
        cv.set(l, y, '6')
        cv.set(l + 1, y, '7' if y > 4 else '6')
        cv.set(r, y, '3')
        cv.set(r - 1, y, '4')
    # hood peak highlight
    cv.set(cx - 1, 2, '7')
    cv.set(cx, 2, '6')

    # --- face opening in the hood
    cv.ellipse(cx, 10, 4.2, 4.6, '1')
    cv.ellipse(cx, 10.6, 3.4, 3.6, 'p')
    # visor eyes
    cv.rect(cx - 3, 9, cx - 1, 10, 'a')
    cv.rect(cx + 1, 9, cx + 3, 10, 'a')
    cv.set(cx - 3, 9, '8')
    cv.set(cx - 2, 9, 't')
    cv.set(cx + 2, 9, '8')
    cv.set(cx + 3, 9, '8')
    # mouth
    cv.set(cx, 12, 'q')
    cv.set(cx + 1, 12, 'q')
    # hood shadow over the brow
    cv.hline(cx - 4, cx + 4, 7, '2')

    # --- hair strands falling out of the hood
    cv.line(cx - 6, 6, cx - 8, 14, 'b')
    cv.line(cx - 7, 8, cx - 9, 16, 'b')
    cv.line(cx + 7, 6, cx + 9, 13, 'b')
    cv.set(cx - 9, 17, 'c')
    cv.set(cx + 9, 14, 'c')

    # --- shoulders + cloak
    for y in range(14, 34):
        k = (y - 14) / 20.0
        h = 4.6 + 4.6 * (k ** 1.35)
        cv.hline(round(cx - h), round(cx + h), y, '5')
    for y in range(14, 34):
        k = (y - 14) / 20.0
        h = 4.6 + 4.6 * (k ** 1.35)
        l, r = round(cx - h), round(cx + h)
        cv.set(l, y, '6')
        cv.set(l + 1, y, '7' if y % 3 else '6')
        cv.set(r, y, '3')
        cv.set(r - 1, y, '4')
        cv.set(cx + 1, y, '4')
    # hem
    cv.hline(cx - 9, cx + 9, 33, '4')
    for x in range(cx - 9, cx + 10):
        if (x - cx) % 4 == 0:
            cv.set(x, 34, '4')
        if (x - cx) % 4 == 1:
            cv.set(x, 34, '3')
    cv.hline(cx - 8, cx + 8, 31, '6')

    # --- collar V and belt
    cv.hline(cx - 4, cx + 4, 15, '4')
    cv.rect(cx - 1, 15, cx + 1, 19, '4')
    cv.hline(cx - 5, cx + 5, 22, 'b')
    cv.set(cx, 22, 'd')
    cv.set(cx - 5, 22, 'c')

    # --- forward arm (right) reaching out for a cast
    cv.line(cx + 5, 18, cx + 8, 20, '5')
    cv.rect(cx + 8, 20, cx + 9, 21, '6')
    cv.set(cx + 9, 21, '7')
    # rear arm tucked in
    cv.set(cx - 5, 19, '4')
    cv.set(cx - 6, 20, '5')

    # --- floating wisps
    cv.set(cx - 3, 35, '4')
    cv.set(cx + 2, 35, '4')
    cv.set(cx - 2, 36, '3')
    cv.set(cx + 3, 36, '3')

    cv.outline('2')
    return cv


# ================================================================ BUG (버그짱구)
def make_bug():
    """버그짱구: a squat bug that comes in swarms."""
    W, H = 18, 20
    cv = C(W, H)
    # carapace
    cv.ellipse(9, 11, 7, 6, 'f')
    cv.ellipse(9, 9, 5.6, 4, 'e')
    # head lump toward the bunker (left)
    cv.ellipse(5, 8, 4, 4, 'f')
    cv.ellipse(4.5, 7, 2.9, 2.6, 'e')
    # big eye
    cv.rect(2, 5, 5, 8, 'd')
    cv.rect(3, 6, 4, 7, '0')
    cv.set(3, 6, 't')
    # mandibles
    cv.rect(0, 10, 3, 11, 'g')
    cv.set(0, 11, 'l')
    cv.set(3, 11, 'l')
    # shell segments
    cv.hline(8, 14, 12, 'g')
    cv.hline(7, 15, 14, 'g')
    # back spikes
    for (sx, sy) in [(12, 4), (15, 6), (9, 3)]:
        cv.rect(sx, sy, sx + 1, sy + 2, 'e')
    # legs
    for lx in (4, 9, 14):
        cv.line(lx, 16, lx - 1, 19, 'g', 2)
    cv.set(2, 19, 'm')
    cv.set(12, 19, 'm')
    cv.outline('1')
    return cv


# ================================================================ SPAM BOT (스팸봇)
def make_spam():
    """스팸봇: a fast little mail-bot with a magenta visor."""
    W, H = 16, 20
    cv = C(W, H)
    # head
    cv.rect(3, 3, 13, 9, 'n')
    cv.rect(3, 3, 13, 4, 'm')
    cv.rect(4, 6, 12, 7, '0')
    cv.rect(5, 6, 11, 6, 'b')
    cv.set(6, 6, 'c')
    cv.set(9, 6, '8')
    # antenna
    cv.vline(8, 0, 3, 'o')
    cv.set(8, 0, 'f')
    # side vents
    cv.set(2, 5, 'o')
    cv.set(14, 5, 'o')
    # body with an envelope mark
    cv.rect(3, 10, 13, 15, 'o')
    cv.rect(4, 10, 12, 11, 'n')
    cv.rect(5, 12, 11, 14, '1')
    cv.line(5, 12, 8, 14, '8')
    cv.line(11, 12, 8, 14, '8')
    # arms
    cv.rect(1, 11, 2, 14, 'o')
    cv.rect(14, 11, 15, 14, 'o')
    cv.set(1, 15, 'm')
    cv.set(14, 15, 'm')
    # thruster legs
    cv.rect(4, 16, 6, 18, 'o')
    cv.rect(10, 16, 12, 18, 'o')
    cv.rect(4, 19, 6, 19, '9')
    cv.rect(10, 19, 12, 19, '9')
    cv.set(5, 18, '8')
    cv.set(11, 18, '8')
    cv.outline('1')
    return cv


# ================================================================ PHISHING SHARK (피싱상어)
def make_shark():
    """피싱상어: a shark with a glowing lure, bites the bunker twice as hard."""
    W, H = 34, 24
    cv = C(W, H)
    # per-column body: nose at the left, tail root at the right
    top = [11, 10, 9, 8, 7, 7, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 10, 11, 11, 12, 12, 12, 13, 13, 13, 13, 13, 13]
    bot = [14, 15, 16, 17, 17, 18, 18, 18, 18, 18, 18, 18, 18, 18, 17, 17, 17, 16, 16, 16, 15, 15, 15, 14, 14, 14, 14, 14]
    for x in range(len(top)):
        cv.vline(x, top[x], bot[x], 'v')
        cv.set(x, top[x], 'u')
        cv.set(x, bot[x], 'w')
        if bot[x] - top[x] > 3:
            cv.set(x, bot[x] - 1, 'w')
    # dorsal fin
    for x in range(12, 18):
        cv.vline(x, 14 - (7 - abs(x - 15) * 2), 8, 'v')
        cv.set(x, 14 - (7 - abs(x - 15) * 2), 'u')
    # tail fin
    for i in range(7):
        cv.set(27 + i, 13 - i, 'u')
        cv.set(27 + i, 13 + i, 'u')
        cv.set(28 + i, 13 - i + 1, 'v')
    cv.vline(27, 10, 16, 'v')
    # pectoral fin
    for i in range(4):
        cv.hline(11 + i, 14, 18 + i, 'u')
    # mouth: open jaw with teeth
    cv.rect(0, 14, 7, 15, '0')
    cv.rect(0, 16, 6, 16, 'g')
    for x in (1, 3, 5):
        cv.set(x, 15, 'l')
    cv.set(0, 14, '0')
    # eye
    cv.rect(5, 10, 7, 11, 't')
    cv.set(6, 10, '8')
    cv.set(7, 11, '8')
    # gills
    cv.vline(9, 12, 16, 'u')
    cv.vline(11, 12, 16, 'u')
    # lure on a line
    cv.line(8, 7, 8, 2, 'm')
    cv.line(8, 2, 11, 2, 'm')
    cv.rect(11, 1, 13, 3, 'd')
    cv.set(12, 1, 't')
    cv.set(13, 3, 'e')
    cv.outline('1')
    return cv


# ================================================================ LAG MONSTER (렉괴물)
def make_lag():
    """렉괴물: a lag-glitch mass — slow, tough, torn by signal artifacts."""
    W, H = 30, 28
    cv = C(W, H)
    cx = 15
    cv.ellipse(cx, 15, 12, 11, '3')
    cv.ellipse(cx, 13, 10, 8.4, '4')
    cv.ellipse(cx - 1, 11, 7, 5.4, '5')
    # glitch slices: shift a few bands sideways by 2 px
    for (y0, y1, dx) in [(9, 11, 2), (18, 19, -3), (22, 23, 3), (25, 26, -2)]:
        band = [[cv.get(x, y) for x in range(W)] for y in range(y0, y1 + 1)]
        for y in range(y0, y1 + 1):
            for x in range(W):
                cv.px[y][x] = '.'
        for j, y in enumerate(range(y0, y1 + 1)):
            for x in range(W):
                if band[j][x] != '.':
                    cv.set(x + dx, y, band[j][x])
    # signal bands on the rim only
    for (y0, y1) in [(12, 12), (20, 20), (24, 24)]:
        for x in range(W):
            if cv.get(x, y0) == '3' or cv.get(x, y0) == '4':
                cv.set(x, y0, 'x')
            if cv.get(x, y1) == '3' or cv.get(x, y1) == '4':
                cv.set(x, y1, 'x')
    # eyes: two big, half-lidded, magenta
    cv.ellipse(11, 13, 3.2, 2.6, '1')
    cv.ellipse(20, 12, 2.8, 2.4, '1')
    cv.rect(10, 12, 12, 13, 'b')
    cv.rect(19, 11, 21, 12, 'b')
    cv.set(11, 12, 'c')
    cv.set(20, 11, 'c')
    # torn mouth
    cv.ellipse(cx, 20, 6, 3, '1')
    for x in range(10, 21, 2):
        cv.set(x, 19, 'l')
        cv.set(x + 1, 21, 'l')
    # dripping bits
    cv.rect(6, 26, 7, 27, '3')
    cv.rect(21, 27, 22, 27, '3')
    cv.outline('1')
    return cv


# ================================================================ BOSS (먹통대왕)
def make_king():
    """먹통대왕: the blackout king — crown, one huge eye, static body."""
    W, H = 46, 48
    cv = C(W, H)
    cx = 23
    # cape
    for y in range(14, 46):
        t = (y - 14) / 32.0
        h = 13 + 6 * t
        cv.hline(round(cx - h), round(cx + h), y, 'g')
    for y in range(16, 44):
        t = (y - 14) / 32.0
        cv.set(round(cx - (13 + 6 * t)), y, 'f')
        cv.set(round(cx + (13 + 6 * t)), y, 'f')
    # torso
    cv.ellipse(cx, 28, 12, 13, '3')
    cv.ellipse(cx, 26, 10, 10, '4')
    # static patches
    for (px_, py) in [(14, 24), (26, 22), (18, 33), (28, 30), (12, 31)]:
        cv.rect(px_, py, px_ + 4, py + 1, 'x')
        cv.rect(px_ + 1, py + 2, px_ + 3, py + 2, '1')
    # chest maw (static core)
    cv.ellipse(cx, 31, 6, 4, '1')
    cv.rect(cx - 4, 30, cx + 4, 33, '1')
    for x in range(cx - 4, cx + 5, 2):
        cv.set(x, 30, 'l')
        cv.set(x + 1, 33, 'l')
    cv.set(cx, 32, 'b')
    # shoulders
    cv.ellipse(9, 20, 6, 5, '3')
    cv.ellipse(37, 20, 6, 5, '3')
    cv.ellipse(9, 19, 4, 3.2, '4')
    cv.ellipse(37, 19, 4, 3.2, '4')
    # head
    cv.ellipse(cx, 12, 9, 8, '3')
    cv.ellipse(cx, 11, 7, 6, '4')
    cv.ellipse(cx, 11, 5, 4.4, '1')
    # one huge eye
    cv.ellipse(cx, 11, 4.4, 4.0, 'f')
    cv.ellipse(cx, 11, 3.0, 2.6, 'd')
    cv.ellipse(cx, 11, 1.5, 1.4, '0')
    cv.set(cx - 1, 9, 't')
    # crown
    cv.rect(cx - 8, 4, cx + 8, 6, 'd')
    cv.hline(cx - 8, cx + 8, 4, 'e')
    for px_ in (cx - 8, cx - 3, cx + 3, cx + 8):
        cv.rect(px_, 0, px_ + 1, 3, 'd')
        cv.set(px_, 0, 't')
    cv.set(cx, 2, 'f')
    cv.set(cx - 6, 5, 'f')
    cv.set(cx + 6, 5, '8')
    # arms
    cv.rect(1, 22, 6, 34, '3')
    cv.rect(39, 22, 44, 34, '3')
    cv.rect(0, 34, 6, 38, '4')
    cv.rect(39, 34, 45, 38, '4')
    cv.rect(2, 30, 5, 30, 'x')
    cv.rect(40, 30, 43, 30, 'x')
    # legs
    cv.rect(13, 40, 20, 46, '3')
    cv.rect(26, 40, 33, 46, '3')
    cv.hline(13, 20, 46, '1')
    cv.hline(26, 33, 46, '1')
    cv.outline('0')
    return cv


# ================================================================ BUNKER
def make_bunker():
    W, H = 56, 70
    cv = C(W, H)
    cv.rect(2, 58, 50, 67, 'o')
    cv.rect(2, 58, 50, 59, 'n')
    cv.rect(2, 67, 50, 68, '1')
    cv.rect(6, 22, 44, 58, 'n')
    cv.rect(6, 22, 44, 23, 'm')
    cv.rect(6, 56, 44, 58, 'o')
    for x in (6, 44):
        cv.vline(x, 22, 58, 'o')
    cv.vline(30, 24, 56, 'o')
    cv.hline(6, 44, 40, 'o')
    # roof / turret base
    cv.rect(10, 12, 40, 22, 'o')
    cv.rect(10, 12, 40, 13, 'm')
    for x in range(12, 40, 4):
        cv.rect(x, 15, x + 1, 20, 'n')
    # turret
    cv.ellipse(22, 10, 7, 6, 'n')
    cv.ellipse(22, 9, 5, 4, 'm')
    cv.rect(26, 8, 42, 11, 'o')
    cv.rect(26, 8, 42, 8, 'm')
    cv.rect(41, 7, 43, 11, 'n')
    cv.rect(22, 9, 25, 10, '9')
    # antenna
    cv.vline(37, 2, 11, 'o')
    cv.rect(36, 0, 38, 1, 'b')
    cv.set(37, 0, 'c')
    # neon windows
    for (wx, wy) in [(10, 27), (20, 27), (34, 27)]:
        cv.rect(wx, wy, wx + 5, wy + 4, 'a')
        cv.rect(wx + 1, wy + 1, wx + 4, wy + 3, '8')
        cv.hline(wx, wx + 5, wy + 5, '9')
    # door arch
    cv.rect(12, 44, 28, 58, '2')
    cv.ellipse(20, 46, 8, 8, '2')
    cv.rect(14, 46, 26, 58, 'g')
    cv.ellipse(20, 47, 6, 6, 'g')
    cv.rect(16, 48, 24, 58, 'b')
    cv.ellipse(20, 49, 4, 4, 'b')
    cv.hline(16, 24, 49, 'c')
    # side pipes
    cv.rect(45, 24, 48, 56, 'o')
    for y in range(26, 56, 6):
        cv.rect(44, y, 49, y + 1, 'n')
    # ladder
    for y in range(30, 58, 3):
        cv.hline(32, 36, y, 'n')
    cv.vline(32, 30, 57, 'o')
    cv.vline(36, 30, 57, 'o')
    # hazard stripes
    for x in range(4, 50, 6):
        cv.rect(x, 60, x + 2, 65, 'd')
        cv.rect(x + 3, 60, x + 5, 65, '1')
    cv.outline('0')
    return cv


SPRITES = {
    'oi': make_oi(),
    'muse': make_muse(),
    'bunker': make_bunker(),
    'bug': make_bug(),
    'spam': make_spam(),
    'shark': make_shark(),
    'lag': make_lag(),
    'king': make_king(),
}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    data = {}
    for name, cv in SPRITES.items():
        rows = cv.rows()
        bad = [(i, len(r)) for i, r in enumerate(rows) if len(r) != cv.w]
        assert not bad, (name, bad)
        data[name] = {'w': cv.w, 'h': cv.h, 'rows': rows}
    out = os.path.join(root, 'js', 'sprites-data.js')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('// generated by tools/build_sprites.py - do not edit by hand\n')
        f.write('window.SPRITE_PAL = ' + json.dumps(PAL, ensure_ascii=False) + ';\n')
        f.write('window.SPRITE_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    print('wrote', out, sum(len(d['rows']) for d in data.values()), 'rows')

    # preview
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print('no PIL, preview skipped')
        return
    Z = 5
    pad = 16
    cols = 4
    cell_w = max(d['w'] for d in data.values()) * Z + pad
    cell_h = max(d['h'] for d in data.values()) * Z + pad + 22
    rows_n = (len(data) + cols - 1) // cols
    img = Image.new('RGB', (cell_w * cols, cell_h * rows_n), (10, 8, 24))
    dr = ImageDraw.Draw(img)
    for i, (name, d) in enumerate(data.items()):
        cx = (i % cols) * cell_w + pad // 2
        cy = (i // cols) * cell_h + pad // 2
        for y, row in enumerate(d['rows']):
            for x, ch in enumerate(row):
                col = PAL.get(ch)
                if not col:
                    continue
                dr.rectangle([cx + x * Z, cy + y * Z, cx + x * Z + Z - 1, cy + y * Z + Z - 1], fill=col)
        dr.text((cx, cy + d['h'] * Z + 4), name, fill=(200, 210, 255))
    prev = os.path.join(here, 'preview.png')
    img.save(prev)
    print('wrote', prev, img.size)


main()
