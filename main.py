"""THE DAILY GLOBE - Sunday, 6 December 2026.

One image that sums up 6 December's world news: 13 pictured hero stories,
a pinned world map, a UTC timeline, a stat bar, 20 more stories and a
date check. Layout Varian B, 1024x1024. stdlib only, deterministic:
two runs write byte-identical PNGs. No network, no file reads, no
randomness, no clock.
"""

import binascii
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (242, 239, 231)
INK = (26, 26, 26)
NAVY = (20, 33, 61)
RED = (199, 50, 46)
BLUE = (29, 78, 137)
GREEN = (46, 125, 50)
AMBER = (183, 121, 31)
HAIRLINE = (200, 194, 176)
SKY = (214, 228, 236)
SEA = (178, 203, 222)
LAND = (120, 100, 60)
WHITE = (255, 255, 255)
GOLD = (212, 175, 55)
DARK = (60, 60, 60)

BADGE_FILL = {
    "OFFICIAL": GREEN,
    "CONFIRMED": BLUE,
    "REPORTED": AMBER,
    "CLAIM": RED,
}


def _png_chunk(ctype, data):
    return (
        struct.pack(">I", len(data))
        + ctype
        + data
        + struct.pack(">I", binascii.crc32(ctype + data) & 0xFFFFFFFF)
    )


def png_bytes(rgb, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgb[y * w * 3:(y + 1) * w * 3]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0 = max(x, 0)
        y0 = max(y, 0)
        x1 = min(x + w, self.w)
        y1 = min(y + h, self.h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rect_outline(self, x, y, w, h, color, t=1):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def disc(self, cx, cy, r, color):
        if r < 0:
            return
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def ring(self, cx, cy, r0, r1, color):
        for yy in range(cy - r1, cy + r1 + 1):
            for xx in range(cx - r1, cx + r1 + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if r0 * r0 <= d2 <= r1 * r1:
                    self.set(xx, yy, color)

    def ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for yy in range(cy - ry, cy + ry + 1):
            dy = (yy - cy) / ry
            dx = int(rx * (1 - dy * dy) ** 0.5)
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def ellipse_top(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for yy in range(cy - ry, cy + 1):
            dy = (yy - cy) / ry
            dx = int(rx * (1 - dy * dy) ** 0.5)
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        r = t // 2
        while True:
            if r > 0:
                self.disc(x, y, r, color)
            else:
                self.set(x, y, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def poly(self, pts, color):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(int(xs[j]), yy, max(1, int(xs[j + 1]) - int(xs[j])), 1, color)

    def wedge(self, cx, cy, r0, r1, a0, a1, color):
        import math
        for yy in range(cy - r1, cy + r1 + 1):
            for xx in range(cx - r1, cx + r1 + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if not (r0 * r0 <= d2 <= r1 * r1):
                    continue
                ang = math.degrees(math.atan2(-(yy - cy), xx - cx)) % 360
                if (ang - a0) % 360 <= (a1 - a0) % 360:
                    self.set(xx, yy, color)

    def save(self, path):
        with open(path, "wb") as f:
            f.write(png_bytes(self.px, self.w, self.h))


# ---------------------------------------------------------------- font 5x7
# Each glyph: 7 rows, "X" = on. Most glyphs 5 columns; I/J/T 3 columns.

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("111", "010", "010", "010", "010", "010", "111"),
    "J": ("110", "010", "010", "010", "010", "010", "010"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("111", "010", "010", "010", "010", "010", "010"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("000", "000", "000", "000", "000", "000", "000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u20ac": ("00110", "01001", "10000", "11110", "10000", "01001", "00110"),
    "\u00a3": ("00110", "01000", "01000", "11110", "01000", "01000", "11110"),
}


def glyph_w(ch):
    rows = FONT.get(ch.upper(), FONT["?"])
    return len(rows[0])


def text_w(s, scale, sx=None):
    sx = scale if sx is None else sx
    total = 0
    for ch in s:
        total += glyph_w(ch) * sx + sx
    return total - sx if total else 0


def draw_text(c, x, y, s, scale, color, bold=False, align="left", sx=None):
    sx = scale if sx is None else sx
    s = s.upper()
    w = text_w(s, scale, sx)
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    cx = x
    for ch in s:
        rows = FONT.get(ch, FONT["?"])
        gw = len(rows[0])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    c.rect(cx + rx * sx, y + ry * scale, sx, scale, color)
                    if bold:
                        c.rect(cx + rx * sx + 1, y + ry * scale, sx, scale, color)
        cx += gw * sx + sx
    return w


def wrap_text(s, max_w, scale, sx=None):
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale, sx) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_badge(c, x, y, label, scale=1):
    fill = BADGE_FILL[label]
    w = text_w(label, scale) + 8
    h = 7 * scale + 6
    c.rect(x, y, w, h, fill)
    draw_text(c, x + 4, y + 3, label, scale, WHITE, bold=True)
    return w


def draw_pin_num(c, x, y, num):
    c.disc(x, y, 10, RED)
    c.ring(x, y, 8, 10, WHITE)
    draw_text(c, x, y - 4, str(num), 1, WHITE, bold=True, align="center")


# ---------------------------------------------------------------- scenes

FLAG_SPECS = {
    "spain": [((200, 16, 46), 1), ((255, 205, 0), 2), ((200, 16, 46), 1)],
    "france": [((0, 85, 164), 1), (WHITE, 1), ((239, 65, 53), 1)],
    "italy": [((0, 146, 70), 1), (WHITE, 1), ((206, 43, 55), 1)],
    "germany": [((0, 0, 0), 1), ((221, 0, 0), 1), ((255, 206, 0), 1)],
    "ukraine": [((0, 91, 187), 1), ((255, 213, 0), 1)],
    "usa": [((178, 34, 52), 1)],
    "uk": [((0, 36, 125), 1)],
    "japan": [(WHITE, 1)],
    "china": [((222, 41, 16), 1)],
    "russia": [(WHITE, 1), ((0, 57, 166), 1), ((213, 0, 50), 1)],
    "india": [((255, 153, 51), 1), (WHITE, 1), ((19, 136, 8), 1)],
    "palestine": [((0, 0, 0), 1), (WHITE, 1), ((0, 122, 61), 1)],
    "israel": [(WHITE, 1)],
    "eu": [((0, 51, 153), 1)],
}


def draw_flag(c, x, y, w, h, name):
    spec = FLAG_SPECS[name]
    total = sum(p for _, p in spec)
    yy = y
    for color, part in spec:
        hh = h * part // total
        c.rect(x, yy, w, hh, color)
        yy += hh
    if name == "usa":
        c.rect(x, y, w * 2 // 5, h * 7 // 13, NAVY)
        for r in range(5):
            for col in range(4):
                c.disc(x + 4 + col * (w * 2 // 5 - 6) // 3,
                       y + 3 + r * (h * 7 // 13 - 6) // 4, 1, WHITE)
        for i in range(1, 7):
            c.rect(x, y + i * h // 7 - 1, w, 1, WHITE)
    elif name == "japan":
        c.disc(x + w // 2, y + h // 2, min(w, h) // 5, RED)
    elif name == "china":
        c.disc(x + w // 5, y + h // 4, 3, GOLD)
    elif name == "uk":
        c.rect(x, y + h // 2 - 1, w, 2, WHITE)
        c.rect(x + w // 2 - 1, y, 2, h, WHITE)
        c.rect(x, y + h // 2 - 1, w, 1, RED)
        c.rect(x + w // 2 - 1, y, 1, h, RED)
    elif name == "india":
        c.disc(x + w // 2, y + h // 2, 3, NAVY)
    elif name == "israel":
        c.rect(x, y + 2, w, 2, BLUE)
        c.rect(x, y + h - 4, w, 2, BLUE)
        c.disc(x + w // 2, y + h // 2, 4, BLUE)
    elif name == "eu":
        for k in range(8):
            import math
            ang = math.radians(k * 45)
            px = x + w // 2 + int(math.cos(ang) * w // 4)
            py = y + h // 2 + int(math.sin(ang) * h // 4)
            c.disc(px, py, 1, GOLD)
    elif name == "palestine":
        c.poly([(x, y), (x + w // 3, y + h // 2), (x, y + h)], INK)


def draw_flagpole(c, x, y, w, h, name):
    c.rect(x, y, 2, h, INK)
    draw_flag(c, x + 2, y, w - 2, h * 2 // 3, name)


def draw_parliament(c, x, y, w, h):
    ped_h = max(10, h // 4)
    c.poly([(x, y + ped_h), (x + w // 2, y), (x + w, y + ped_h)], NAVY)
    c.ellipse_top(x + w // 2, y + ped_h, w // 6, h // 6, NAVY)
    c.rect(x, y + ped_h, w, 2, INK)
    col_w = max(3, w // 14)
    for i in range(5):
        cx = x + w // 6 + i * (w * 2 // 3) // 4
        c.rect(cx, y + ped_h + 3, col_w, h - ped_h - 8, INK)
    c.rect(x + w // 2 - 4, y + h - 8, 8, 8, NAVY)
    c.rect(x + 2, y + h - 3, w - 4, 3, INK)
    c.rect(x + w - 8, y - 2, 2, h // 3, INK)
    draw_flag(c, x + w - 6, y - 2, 12, 8, "india")


def draw_donut(c, x, y, w, h, fracs, colors):
    r = min(w, h) // 2 - 1
    cx, cy = x + w // 2, y + h // 2
    a = 180.0
    for frac, color in zip(fracs, colors):
        span = 360.0 * frac
        c.wedge(cx, cy, r // 2, r, a - span, a, color)
        a -= span
    c.disc(cx, cy, r // 2, PAPER)
    return cx, cy


def draw_bars(c, x, y, w, h, vals, labels, colors):
    mx = max(vals)
    bw = w // (len(vals) * 2 + 1)
    for i, (v, lab, col) in enumerate(zip(vals, labels, colors)):
        bh = max(4, int((h - 22) * v / mx))
        bx = x + bw * (2 * i + 1)
        c.rect(bx, y + h - 16 - bh, bw, bh, col)
        draw_text(c, bx + bw // 2, y + h - 16 - bh - 8, str(v), 1, INK,
                  bold=True, align="center")
        draw_text(c, bx + bw // 2, y + h - 12, lab, 1, INK, align="center")
    c.rect(x, y + h - 15, w, 1, INK)


def draw_trend(c, x, y, w, h, pts):
    mx = max(pts)
    mn = min(pts)
    span = max(1, mx - mn)
    n = len(pts)
    px = [x + i * (w - 6) // (n - 1) + 3 for i in range(n)]
    py = [y + h - 6 - int((p - mn) * (h - 12) / span) for p in pts]
    for i in range(n - 1):
        c.line(px[i], py[i], px[i + 1], py[i + 1], BLUE, 2)
    for xx, yy in zip(px, py):
        c.disc(xx, yy, 2, RED)
    c.line(px[-2], py[-2], px[-1] + 5, py[-1] - 4, RED, 2)


def draw_skyline(c, x, y, w, h):
    base = y + h
    n = 5
    bw = w // n
    for i in range(n):
        bh = h * (3 + ((i * 37) % 5)) // 8
        bx = x + i * bw + 1
        c.rect(bx, base - bh, bw - 2, bh, NAVY if i % 2 == 0 else DARK)
        for wy in range(base - bh + 4, base - 4, 7):
            for wx in range(bx + 3, bx + bw - 5, 6):
                if (wx + wy) % 3 == 0:
                    c.rect(wx, wy, 2, 2, GOLD)


def draw_ship(c, x, y, w, h):
    sea_y = y + h * 3 // 4
    c.rect(x, sea_y, w, y + h - sea_y, BLUE)
    c.poly([(x + 2, sea_y - 14), (x + w - 2, sea_y - 14),
            (x + w - 8, sea_y), (x + 8, sea_y)], INK)
    cols = [RED, GOLD, GREEN, BLUE]
    for i in range(4):
        c.rect(x + 6 + i * (w - 12) // 4, sea_y - 26, (w - 12) // 4 - 2, 12,
               cols[i])
    c.rect(x + w - 16, sea_y - 34, 6, 20, DARK)
    for i in range(3):
        c.disc(x + w - 13 + i * 2, sea_y - 38 - i, 2, PAPER)
    for i in range(3):
        c.rect(x + 4 + i * 8, sea_y + 4, 14, 2, WHITE)


def draw_plane(c, x, y, w, h):
    c.rect(x, y + h - 8, w, 8, BLUE)
    cy = y + h // 2
    c.ellipse(x + w // 2, cy, w // 2 - 4, h // 5, PAPER)
    c.ellipse(x + w - 8, cy, 6, h // 6, RED)
    c.poly([(x + w // 2 - 6, cy - 2), (x + w // 2 + 14, cy - h // 3),
            (x + w // 2 + 20, cy - 2)], NAVY)
    c.poly([(x + w // 4, cy + 3), (x + w // 4 + 8, cy + h // 3),
            (x + w // 4 + 16, cy + 3)], NAVY)
    c.rect(x + 4, cy - h // 4, 4, h // 2, NAVY)
    for i in range(3):
        c.disc(x + 8 + i * 5, cy - 2 - i, 2, WHITE)


def draw_rocket(c, x, y, w, h):
    cx = x + w // 2
    c.poly([(cx, y + 2), (cx + 8, y + 16), (cx - 8, y + 16)], RED)
    c.rect(cx - 8, y + 16, 16, h // 2, WHITE)
    c.rect(cx - 8, y + 16 + h // 4, 16, 2, BLUE)
    c.poly([(cx - 8, y + 16 + h // 2), (cx - 16, y + 16 + h // 2 + 8),
            (cx - 8, y + 16 + h // 2 + 4)], RED)
    c.poly([(cx + 8, y + 16 + h // 2), (cx + 16, y + 16 + h // 2 + 8),
            (cx + 8, y + 16 + h // 2 + 4)], RED)
    c.poly([(cx - 5, y + 16 + h // 2), (cx + 5, y + 16 + h // 2),
            (cx, y + h - 2)], GOLD)
    c.poly([(cx - 3, y + 16 + h // 2), (cx + 3, y + 16 + h // 2),
            (cx, y + h - 6)], RED)
    for sx, sy in ((x + 4, y + 6), (x + w - 8, y + 12), (x + w // 4, y + 2)):
        c.disc(sx, sy, 1, GOLD)


def draw_capsule(c, x, y, w, h):
    cx = x + w // 2
    c.ellipse_top(cx, y + h // 3, w // 3, h // 4, RED)
    c.line(cx - w // 3, y + h // 3, cx - 6, y + h // 2 + 4, INK, 1)
    c.line(cx + w // 3, y + h // 3, cx + 6, y + h // 2 + 4, INK, 1)
    c.line(cx, y + h // 3, cx, y + h // 2 + 4, INK, 1)
    c.ellipse(cx, y + h * 3 // 4, 10, 8, NAVY)
    c.rect(cx - 10, y + h * 3 // 4 - 2, 20, 3, GOLD)


def draw_ballot(c, x, y, w, h):
    c.rect(x + w // 4, y + h // 2, w // 2, h // 2 - 2, NAVY)
    c.rect(x + w // 4 + 4, y + h // 2 + 4, w // 2 - 8, 3, INK)
    c.poly([(x + w // 4 + 2, y + 4), (x + w // 2 - 2, y + h // 3),
            (x + w // 2 + 6, y + h // 3 + 8)], WHITE)
    c.line(x + w // 2 - 6, y + h // 4 + 2, x + w // 2 - 1, y + h // 3 + 2,
           GREEN, 3)
    c.line(x + w // 2 - 1, y + h // 3 + 2, x + w // 2 + 10, y + h // 8,
           GREEN, 3)


def draw_fire(c, x, y, w, h):
    c.rect(x + 4, y + h // 3, w - 8, h * 2 // 3, DARK)
    for wy in range(y + h // 3 + 4, y + h - 4, 8):
        for wx in range(x + 8, x + w - 8, 10):
            c.rect(wx, wy, 4, 4, GOLD)
    c.poly([(x + w // 2 - 10, y + h // 3), (x + w // 2, y + 2),
            (x + w // 2 + 10, y + h // 3)], RED)
    c.poly([(x + w // 2 - 6, y + h // 3), (x + w // 2, y + h // 6),
            (x + w // 2 + 6, y + h // 3)], GOLD)
    for i in range(3):
        c.disc(x + w // 2 - 8 + i * 8, y + 4 + i, 3, DARK)


def draw_stadium(c, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2
    c.ellipse(cx, cy, w // 2 - 2, h // 2 - 2, GREEN)
    c.ring(cx, cy, min(w, h) // 2 - 8, min(w, h) // 2 - 6, WHITE)
    c.line(cx, cy - h // 2 + 4, cx, cy + h // 2 - 4, WHITE, 1)
    c.disc(cx, cy, 3, WHITE)
    c.disc(cx - w // 4, cy + 2, 4, INK)
    c.rect(cx + w // 4 - 6, cy - h // 2 + 2, 12, 8, GOLD)


def draw_boat(c, x, y, w, h):
    sea_y = y + h * 2 // 3
    c.rect(x, sea_y, w, y + h - sea_y, BLUE)
    c.poly([(x + 6, sea_y - 6), (x + w - 6, sea_y - 6),
            (x + w - 14, sea_y + 6), (x + 14, sea_y + 6)], INK)
    for i in range(3):
        fx = x + w // 4 + i * w // 4
        c.disc(fx, sea_y - 12, 3, GOLD)
        c.rect(fx - 1, sea_y - 9, 2, 4, RED)
    for i in range(3):
        c.rect(x + 4 + i * 10, sea_y + 9, 16, 2, WHITE)


def draw_storm(c, x, y, w, h):
    c.ellipse(x + w // 3, y + h // 4, w // 4, h // 6, DARK)
    c.ellipse(x + w * 2 // 3, y + h // 5, w // 4, h // 6, DARK)
    lx = x + w // 2
    c.poly([(lx, y + h // 3), (lx - 6, y + h * 2 // 3), (lx - 1, y + h * 2 // 3),
            (lx - 4, y + h - 2), (lx + 6, y + h // 2 + 4), (lx + 1, y + h // 2 + 4),
            (lx + 6, y + h // 3)], GOLD)
    c.rect(x + w // 6, y + h * 3 // 4, w // 4, h // 4, INK)
    c.poly([(x + w // 6 - 2, y + h * 3 // 4), (x + w // 6 + w // 8, y + h * 2 // 3),
            (x + w // 6 + w // 4 + 2, y + h * 3 // 4)], RED)


def draw_mine(c, x, y, w, h):
    cx = x + w // 2
    c.ellipse_top(cx, y + h // 3, w // 3, h // 4, GOLD)
    c.rect(cx - w // 3, y + h // 3 - 2, w * 2 // 3, 4, GOLD)
    c.rect(cx - w // 4, y + h // 2, w // 2, h // 2 - 2, INK)
    c.ellipse(cx, y + h // 2 + 4, w // 4, h // 5, (0, 0, 0))
    c.rect(cx - 2, y + 2, 4, 4, RED)


def draw_chip(c, x, y, w, h):
    cx, cy = x + w // 2, y + h // 2
    s = min(w, h) - 8
    c.rect(cx - s // 2, cy - s // 2, s, s, NAVY)
    c.rect(cx - s // 4, cy - s // 4, s // 2, s // 2, GOLD)
    for i in range(4):
        off = -s // 4 + i * s // 6
        c.rect(cx + off, cy - s // 2 - 4, 2, 4, INK)
        c.rect(cx + off, cy + s // 2, 2, 4, INK)
        c.rect(cx - s // 2 - 4, cy + off, 4, 2, INK)
        c.rect(cx + s // 2, cy + off, 4, 2, INK)


def draw_monument(c, x, y, w, h):
    cx = x + w // 2
    c.rect(cx - 3, y + 2, 6, h * 2 // 3, INK)
    c.poly([(cx - 10, y + h * 2 // 3), (cx + 10, y + h * 2 // 3),
            (cx, y + h // 3)], DARK)
    c.rect(cx - 12, y + h * 2 // 3, 24, h // 3 - 2, DARK)
    c.rect(x + w - 12, y + 2, 2, h // 2, INK)
    draw_flag(c, x + w - 10, y + 2, 10, 6, "ukraine")
    c.rect(cx - w // 3, y + h - 6, 4, 6, GOLD)
    c.rect(cx + w // 3 - 4, y + h - 6, 4, 6, GOLD)


def draw_house(c, x, y, w, h):
    c.rect(x + w // 5, y + h // 2, w * 3 // 5, h // 2 - 2, INK)
    c.poly([(x + w // 5 - 4, y + h // 2), (x + w // 2, y + h // 5),
            (x + w * 4 // 5 + 4, y + h // 2)], RED)
    c.rect(x + w // 2 - 4, y + h * 3 // 4, 8, h // 4 - 2, NAVY)
    c.rect(x + w // 5 + 4, y + h // 2 + 5, 7, 7, SKY)
    c.rect(x + w * 4 // 5 - 11, y + h // 2 + 5, 7, 7, SKY)


def draw_chess(c, x, y, w, h, score=""):
    cell = max(2, h // 8)
    s = cell * 8
    sw = text_w(score, 2) if score else 0
    gx = x + (w - (s + 10 + sw)) // 2
    gy = y + (h - s) // 2
    for r in range(8):
        for col in range(8):
            c.rect(gx + col * cell, gy + r * cell, cell, cell,
                   PAPER if (r + col) % 2 == 0 else INK)
    c.rect_outline(gx, gy, s, s, INK, 1)
    wx, wy = gx + 4 * cell + cell // 2, gy + 7 * cell + cell // 2
    c.disc(wx, wy, cell // 2, WHITE)
    c.ring(wx, wy, cell // 2 - 1, cell // 2, INK)
    bx, by = gx + 3 * cell + cell // 2, gy + cell // 2
    c.disc(bx, by, cell // 2, INK)
    c.ring(bx, by, cell // 2 - 1, cell // 2, WHITE)
    if score:
        draw_text(c, gx + s + 10, gy + s // 2 - 7, score, 2, INK, bold=True)


def draw_scene(c, name, x, y, w, h, **kw):
    c.rect(x, y, w, h, SKY)
    pad = 3
    ix, iy, iw, ih = x + pad, y + pad, w - 2 * pad, h - 2 * pad
    if name == "parliament":
        draw_parliament(c, ix, iy, iw, ih)
    elif name == "flags":
        flags = kw.get("flags", ("usa",))
        fw = iw // len(flags)
        for i, fl in enumerate(flags):
            draw_flagpole(c, ix + i * fw + 2, iy + 2, fw - 4, ih - 4, fl)
    elif name == "donut":
        draw_donut(c, ix, iy, iw, ih, kw["fracs"], kw["colors"])
    elif name == "bars":
        draw_bars(c, ix, iy, iw, ih, kw["vals"], kw["labels"], kw["colors"])
    elif name == "trend":
        draw_trend(c, ix, iy, iw, ih, kw["pts"])
    elif name == "skyline":
        draw_skyline(c, ix, iy, iw, ih)
    elif name == "ship":
        draw_ship(c, ix, iy, iw, ih)
    elif name == "plane":
        draw_plane(c, ix, iy, iw, ih)
    elif name == "rocket":
        draw_rocket(c, ix, iy, iw, ih)
    elif name == "capsule":
        draw_capsule(c, ix, iy, iw, ih)
    elif name == "ballot":
        draw_ballot(c, ix, iy, iw, ih)
    elif name == "fire":
        draw_fire(c, ix, iy, iw, ih)
    elif name == "stadium":
        draw_stadium(c, ix, iy, iw, ih)
    elif name == "boat":
        draw_boat(c, ix, iy, iw, ih)
    elif name == "storm":
        draw_storm(c, ix, iy, iw, ih)
    elif name == "mine":
        draw_mine(c, ix, iy, iw, ih)
    elif name == "chip":
        draw_chip(c, ix, iy, iw, ih)
    elif name == "monument":
        draw_monument(c, ix, iy, iw, ih)
    elif name == "house":
        draw_house(c, ix, iy, iw, ih)
    elif name == "chess":
        draw_chess(c, ix, iy, iw, ih, kw.get("score", ""))


# ---------------------------------------------------------------- world map

CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 62),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-105, 20), (-117, 33), (-125, 40), (-125, 49), (-140, 60),
     (-155, 58), (-165, 60)],
    [(-55, 60), (-45, 60), (-32, 68), (-22, 70), (-25, 76), (-40, 80),
     (-58, 76), (-60, 70)],
    [(-80, 10), (-75, 5), (-60, 0), (-50, -5), (-35, -8), (-40, -20),
     (-48, -28), (-58, -35), (-65, -45), (-70, -52), (-73, -40),
     (-72, -20), (-77, -12), (-80, -5)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31),
     (35, 28), (43, 12), (48, 11), (51, 2), (40, -10), (35, -25),
     (28, -33), (18, -35), (12, -18), (8, 4), (-8, 5), (-13, 10)],
    [(-10, 36), (-2, 44), (0, 46), (10, 45), (20, 40), (25, 40),
     (30, 36), (36, 36), (40, 30), (48, 28), (55, 25), (60, 25),
     (66, 25), (72, 20), (80, 8), (77, 8), (80, 13), (85, 20),
     (90, 22), (95, 16), (100, 8), (105, 2), (103, 8), (108, 12),
     (110, 20), (115, 23), (120, 30), (122, 38), (127, 40), (130, 42),
     (135, 44), (140, 45), (142, 50), (140, 55), (135, 60), (130, 65),
     (125, 70), (120, 73), (110, 74), (100, 76), (90, 75), (80, 73),
     (70, 72), (60, 70), (50, 68), (45, 66), (40, 65), (35, 64),
     (30, 60), (25, 55), (20, 55), (15, 55), (10, 57), (5, 58),
     (0, 55), (-5, 50), (-10, 45)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32),
     (132, -32), (135, -35), (137, -38), (140, -38), (142, -39),
     (145, -38), (147, -39), (150, -37), (153, -32), (153, -27),
     (150, -22), (146, -19), (142, -11), (140, -17), (136, -15),
     (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)],
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (140, 39),
     (141, 41), (142, 43), (144, 44), (142, 42), (140, 38), (138, 35),
     (135, 33), (132, 31)],
    [(95, 5), (98, 3), (100, 0), (104, -3), (106, -6), (110, -7),
     (114, -8), (118, -9), (120, -10), (122, -9), (125, -8), (128, -4),
     (130, -3), (132, -1), (135, -2), (138, -4), (140, -8), (138, -8),
     (136, -6), (132, -4), (128, -3), (124, -1), (120, 0), (116, 1),
     (112, 3), (108, 5), (104, 4), (100, 5)],
    [(131, -1), (136, -2), (138, -3), (141, -3), (143, -4), (146, -6),
     (148, -8), (150, -9), (147, -9), (144, -8), (141, -8), (138, -7),
     (135, -5), (132, -3)],
    [(167, -45), (170, -42), (173, -40), (175, -38), (177, -38),
     (176, -40), (174, -42), (171, -44), (168, -46)],
]


def _in_poly(lon, lat, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        if (y0 > lat) != (y1 > lat):
            xin = x0 + (lat - y0) * (x1 - x0) / (y1 - y0)
            if lon < xin:
                inside = not inside
    return inside


def draw_world_map(c, x, y, w, h, step=6):
    c.rect(x, y, w, h, SEA)

    def project(lon, lat):
        px = x + int((lon + 180) / 360 * w)
        py = y + int((80 - lat) / 140 * h)
        return px, py

    lon = -180
    while lon <= 180:
        lat = -60
        while lat <= 80:
            if any(_in_poly(lon, lat, poly) for poly in CONTINENTS):
                px, py = project(lon, lat)
                c.disc(px, py, 1, LAND)
            lat += 3
        lon += 3
    return project


PIN_OFFSETS = [(0, 0), (26, 0), (-26, 0), (0, -18), (26, -18),
               (-26, -18), (0, 18), (26, 18), (-26, 18)]


def draw_pins(c, project, heroes):
    placed = []
    for num, hero in enumerate(heroes, 1):
        px, py = project(hero[7], hero[8])
        chosen = None
        for ox, oy in PIN_OFFSETS:
            nx, ny = px + ox, py + oy
            if all((nx - qx) ** 2 + (ny - qy) ** 2 >= 22 ** 2
                   for qx, qy in placed):
                chosen = (nx, ny)
                break
        if chosen is None:
            chosen = (px, py)
        placed.append(chosen)
        nx, ny = chosen
        if (nx, ny) != (px, py):
            c.line(px, py, nx, ny, INK, 1)
        c.disc(nx, ny, 9, RED)
        c.ring(nx, ny, 7, 9, WHITE)
        draw_text(c, nx, ny - 4, str(num), 1, WHITE, bold=True, align="center")
    return placed


# ---------------------------------------------------------------- layout

PANEL_XS = (24, 274, 524, 774)
PANEL_W = 238


def draw_top_bar(c):
    c.rect(0, 0, W, 24, NAVY)
    total = len(HEROES) + len(ALSO_ON)
    text = ("THE WORLD IN ONE DAY \u00b7 %d STORIES \u00b7 12 REGIONS "
            "\u00b7 13 SCENES \u00b7 SUNDAY 6 DECEMBER 2026" % total)
    draw_text(c, W // 2, 5, text, 2, WHITE, bold=True, align="center")


def draw_masthead(c):
    draw_text(c, W // 2, 25, "THE DAILY GLOBE", 7, INK, bold=True,
              align="center")
    draw_text(c, W // 2, 75, "SUNDAY, 6 DECEMBER 2026", 4, RED, bold=True,
              align="center")


def draw_timeline(c):
    y = 108
    x = 24
    draw_text(c, x, y, "THE DAY IN UTC", 1, RED, bold=True)
    x += text_w("THE DAY IN UTC", 1) + 12
    for hhmm, event in TIMELINE:
        item = "%s %s" % (hhmm, event)
        draw_text(c, x, y, item, 1, INK, bold=True)
        x += text_w(item, 1) + 12


def draw_hero(c, x, y, w, h, hero, num, scene_h, hl_sy, hl_sx, hl_lines,
              dek_scale, dek_lines):
    kicker, badge, headline, dek, source, scene, scene_kw, _lon, _lat = hero
    c.rect(x, y, w, h, WHITE)
    c.rect_outline(x, y, w, h, HAIRLINE, 1)
    draw_scene(c, scene, x + 2, y + 2, w - 4, scene_h, **scene_kw)
    draw_pin_num(c, x + 12, y + 12, num)
    bw = text_w(badge, 1) + 8
    draw_badge(c, x + w - 4 - bw, y + 5, badge, 1)
    ty = y + 2 + scene_h + 5
    draw_text(c, x + 8, ty, kicker, 2, RED, bold=True)
    ty += 16
    hl = wrap_text(headline, w - 16, hl_sy, hl_sx)
    assert len(hl) <= hl_lines, "headline overflow: %s" % headline
    for line in hl:
        draw_text(c, x + 8, ty, line, hl_sy, INK, bold=True, sx=hl_sx)
        ty += 7 * hl_sy + 2
    dek_full = "%s (%s)" % (dek, source)
    dl = wrap_text(dek_full, w - 16, dek_scale)
    assert len(dl) <= dek_lines, "dek overflow: %s" % dek
    for line in dl:
        draw_text(c, x + 8, ty, line, dek_scale, INK)
        ty += 7 * dek_scale + 2


def draw_map_panel(c, x, y, w, h, heroes):
    c.rect(x, y, w, h, WHITE)
    c.rect_outline(x, y, w, h, HAIRLINE, 1)
    draw_text(c, x + 6, y + 5, "WHERE IT HAPPENED", 2, INK, bold=True)
    draw_text(c, x + w - 6, y + 7, "PINS = PICTURE NUMBERS", 1, INK,
              align="right")
    project = draw_world_map(c, x + 4, y + 22, w - 8, 138)
    draw_pins(c, project, heroes)
    lx = x + 8
    ly = y + 22 + 138 + 6
    for col in range(2):
        cx = lx + col * (w // 2)
        for row in range(7):
            idx = col * 7 + row
            if idx >= len(MAP_LABELS):
                break
            draw_text(c, cx, ly + row * 9, "%d %s" % (idx + 1,
                      MAP_LABELS[idx]), 1, INK)


def draw_stat_bar(c):
    y = 742
    c.rect(24, y, 976, 50, WHITE)
    c.rect_outline(24, y, 976, 50, HAIRLINE, 1)
    cw = 976 // len(STATS)
    for i, (num, label) in enumerate(STATS):
        cx = 24 + i * cw + cw // 2
        if i:
            c.rect(24 + i * cw, y + 6, 1, 38, HAIRLINE)
        draw_text(c, cx, y + 4, str(num), 5, RED, bold=True, align="center")
        draw_text(c, cx, y + 41, label, 1, INK, align="center")


def draw_also_on(c):
    y0 = 792
    draw_text(c, 24, y0 + 4,
              "ALSO ON SUNDAY 6 DECEMBER 2026 \u2014 %d MORE STORIES, "
              "EACH WITH ITS SOURCE" % len(ALSO_ON), 2, INK, bold=True)
    c.rect(24, y0 + 20, 976, 1, HAIRLINE)
    lines = ["%d. %s: %s (%s)" % (14 + i, place, head, src)
             for i, (place, head, src) in enumerate(ALSO_ON)]
    if len(lines) <= 20:
        for i, line in enumerate(lines):
            assert text_w(line, 2) <= 484, "also-on too wide: %s" % line
            col = i // 10
            row = i % 10
            draw_text(c, 24 + col * 488, y0 + 26 + row * 15, line, 2, INK)
    else:
        # Refresh 7 Dec: 25 items do not fit 2 columns at scale 2, so
        # fall back to 3 columns at scale 1 (winner pattern ni29-r1).
        rows = (len(lines) + 2) // 3
        for i, line in enumerate(lines):
            assert text_w(line, 1) <= 320, "also-on too wide: %s" % line
            col = i // rows
            row = i % rows
            draw_text(c, 24 + col * 325, y0 + 26 + row * 17, line, 1, INK)


def draw_date_check(c):
    y = 968
    c.rect_outline(24, y, 976, 28, RED, 2)
    label = "DATE CHECK"
    draw_text(c, 32, y + 7, label, 2, RED, bold=True)
    draw_text(c, 32 + text_w(label, 2) + 12, y + 7, DATE_CHECK_ITEMS, 2, INK)


def draw_footer(c):
    draw_text(c, W // 2, 999,
              "OFFICIAL AN AUTHORITY'S WORD \u00b7 CONFIRMED 2+ OUTLETS "
              "\u00b7 REPORTED WITNESSES OR ONE OUTLET \u00b7 CLAIM ONE SIDE, "
              "UNVERIFIED", 1, INK, align="center")
    draw_text(c, W // 2, 1010,
              "SOURCES: REUTERS \u00b7 AP \u00b7 BBC \u00b7 AL JAZEERA "
              "\u00b7 ABC \u00b7 FIDE \u00b7 HORIZON \u00b7 TIMES ARE UTC "
              "\u00b7 ALL SCENES ARE DRAWN",
              1, INK, align="center")


def build():
    assert len(HEROES) == 13 and len(ALSO_ON) == 25
    assert len(TIMELINE) == 5 and len(STATS) == 6
    joined = " ".join(h[2] + " " + h[3] for h in HEROES)
    joined += " " + " ".join("%s %s" % (p, h) for p, h, _s in ALSO_ON)
    for num, _label in STATS:
        assert str(num) in joined, "stat %s not sourced" % num
    c = Canvas(W, H, PAPER)
    draw_top_bar(c)
    draw_masthead(c)
    draw_timeline(c)
    draw_hero(c, 24, 128, 596, 220, HEROES[0], 1, 120, 5, 4, 2, 1, 2)
    draw_map_panel(c, 628, 128, 372, 220, HEROES)
    for i in range(4):
        draw_hero(c, PANEL_XS[i], 348, PANEL_W, 142, HEROES[1 + i], 2 + i,
                  44, 4, 3, 2, 1, 2)
    for i in range(4):
        draw_hero(c, PANEL_XS[i], 490, PANEL_W, 142, HEROES[5 + i], 6 + i,
                  44, 4, 3, 2, 1, 2)
    for i in range(4):
        draw_hero(c, PANEL_XS[i], 632, PANEL_W, 110, HEROES[9 + i], 10 + i,
                  38, 4, 2, 1, 1, 2)
    draw_stat_bar(c)
    draw_also_on(c)
    draw_date_check(c)
    draw_footer(c)
    return c


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    build().save(os.path.join(outdir, "entry.png"))


# ---------------------------------------------------------------- data
# Refresh data 7 Dec 2026: 13 heroes + 25 ALSO ON = 38 stories, all
# happened or first reported on Sunday 6 December 2026 (strict filter:
# 5 Dec items -- F-16, Fort Hood execution, Reko Diq attack, tunnel
# fire, US jobs, henna -- moved to DATE CHECK). Chess pin FIXED:
# Gukesh-Sindarov Game 10 played in GENEVA (6.14, 46.20), not Singapore.

HEROES = [
    ("GAMBIA - ELECTION", "CONFIRMED", "BARROW WINS THIRD TERM",
     "39% BEATS DARBOE'S 34% IN TIGHT RACE; SIX RIVALS TRAIL.",
     "REUTERS", "ballot", {}, -16.58, 13.45),
    ("GAZA - STRIKE", "CONFIRMED", "HAMAS CHIEF KILLED",
     "NAFIZ SOBAIH, 52, DIES IN OVERNIGHT RAID WITH 3 COMMANDERS.",
     "AP", "monument", {}, 34.47, 31.50),
    ("GENEVA - CHESS", "CONFIRMED", "GUKESH MISSES WIN",
     "GAME 10 DRAW IN 43 MOVES; SINDAROV LEADS 6-4 WITH 4 TO PLAY.",
     "FIDE", "chess", {"score": "6 - 4"}, 6.14, 46.20),
    ("ABU DHABI - F1", "CONFIRMED", "VERSTAPPEN WINS FINALE",
     "LATE PASS BEATS PIASTRI; ANTONELLI 3RD, CROWNED CHAMPION.",
     "REUTERS", "bars",
     {"vals": (25, 18, 15), "labels": ("VER", "PIA", "ANT"),
      "colors": (BLUE, RED, GREEN)},
     54.37, 24.47),
    ("UKRAINE - WAR", "CONFIRMED", "12 DEAD AS DAM HIT",
     "RUSSIAN STRIKES TARGET KANIV DAM; POWER GRID BATTERED.",
     "AL JAZEERA", "skyline", {}, 31.20, 49.75),
    ("SOMALIA - FIGHTING", "REPORTED", "FIGHT ERUPTS IN BAIDOA",
     "RIVALS GIVE CLASHING ACCOUNTS OF WHO HOLDS THE CITY.",
     "REUTERS", "fire", {}, 43.55, 3.11),
    ("FRANCE - POLL", "REPORTED", "LE PEN LEADS 31-33%",
     "LISNARD CLIMBS TO 16-18%; RUNOFF VOTE SET FOR 18 APRIL.",
     "REUTERS", "parliament", {}, 2.35, 48.86),
    ("BEAVER CREEK - SKI", "CONFIRMED", "ODERMATT SETS RECORD",
     "56TH WORLD CUP WIN ENDS RIVAL'S 5-RACE STREAK BY 0.64S.",
     "REUTERS", "stadium", {}, -106.52, 39.60),
    ("USA - SENATE", "CONFIRMED", "SCHUMER TO QUIT 2028",
     "DEMOCRAT LEADER WON'T SEEK RE-ELECTION; END OF AN ERA.",
     "BBC", "flags", {"flags": ("usa",)}, -77.04, 38.91),
    ("AUSTRALIA - TECH", "CONFIRMED", "1.5M ACCOUNTS CUT",
     "META PURGES UNDER-16S IN YEAR ONE OF WORLD-FIRST BAN.",
     "ABC", "chip", {}, 151.21, -33.87),
    ("ECUADOR - FLOODS", "REPORTED", "1 DEAD, 3 MISSING",
     "EL NINO RAINS SWAMP COAST; LANDSLIDES BLOCK ROADS.",
     "AL JAZEERA", "storm", {}, -79.90, -2.20),
    ("SENEGAL - TRAGEDY", "REPORTED", "BOAT TOLL 200",
     "PRESIDENT FAYE VISITS BARGNY FAMILIES AFTER SEA TRAGEDY.",
     "HORIZON", "boat", {}, -17.23, 14.69),
    ("NIGERIA - ATTACKS", "REPORTED", "DOZENS KILLED",
     "PLATEAU RAIDS BLAMED ON HERDERS; TOLL UNCONFIRMED.",
     "BBC", "house", {}, 8.89, 9.93),
]

ALSO_ON = [
    ("US", "LUTNICK QUIZZED ON NVIDIA", "REUTERS"),
    ("US", "NSA WEIGHS AI CODE CURBS", "REUTERS"),
    ("FRANCE", "RUSSIAN VISAS HALVED", "HORIZON"),
    ("YEMEN", "HOUTHIS THREATEN RIYADH", "HORIZON"),
    ("LEBANON", "HEZBOLLAH DEFENDS ITSELF", "HORIZON"),
    ("ISRAEL", "EISENKOT FACES DEADLINE", "HORIZON"),
    ("VENEZUELA", "MACHADO CONVOY STONED", "HORIZON"),
    ("DRC", "FIGHTING NEARS UVIRA", "HORIZON"),
    ("IRAN", "WOMEN CAN RIDE, WITH HIJAB", "BBC"),
    ("DRC", "EBOLA WORSENS, WHO WARNS", "BBC"),
    ("AUSTRALIA", "SURFER DIES IN SHARK ATTACK", "BBC"),
    ("FRANCE", "LE PEN JOINS MELONI", "BBC"),
    ("US", "MANGIONE SEEKS 25 YEARS", "BBC"),
    ("US", "TORNADOES HIT SOUTH", "BBC"),
    ("CHANNEL", "3 MIGRANTS DEAD", "HORIZON"),
    ("NVIDIA", "TAIWAN PROBE DELAYS FILING", "HORIZON"),
    ("UK", "MI6 WARNS OF AI CYBER RISK", "ABC"),
    ("MH370", "SEARCH RESUMES", "STRAITS TIMES"),
    ("SRI LANKA", "120 HELD IN SCAM RAIDS", "STRAITS TIMES"),
    ("AZORES", "FLOODS INJURE 5", "AL JAZEERA"),
    ("JAVA", "MARKET COLLAPSE KILLS 3", "THE HINDU"),
    ("AUSTRALIA", "45C HEAT, FIRE BURNS", "ABC"),
    ("MADAGASCAR", "WARRANT FOR EX-LEADER", "JEUNE AFRIQUE"),
    ("NZ", "LABOUR WINS 2ND RECOUNT", "STRAITS TIMES"),
    ("PHILIPPINES", "CHINA WATER CANNONS", "THE HINDU"),
]

TIMELINE = [
    ("12:53", "GAMBIA: BARROW WINS"),
    ("13:00", "ABU DHABI GP STARTS"),
    ("14:00", "CHESS GAME 10 BEGINS"),
    ("17:18", "NIGERIA ATTACKS"),
    ("19:49", "GUKESH MISSES WIN"),
]

STATS = [
    ("39%", "BARROW VOTE SHARE"),
    ("6-4", "CHESS: SINDAROV LEADS"),
    ("12", "DEAD IN UKRAINE STRIKES"),
    ("56", "ODERMATT CUP WINS"),
    ("1.5M", "ACCOUNTS CUT IN AUS BAN"),
    ("200", "DEAD IN SENEGAL TRAGEDY"),
]

DATE_CHECK_ITEMS = ("DEC 4: JOBS -6K - DEC 5: F-16 - FORT HOOD - "
                     "REKO DIQ - TUNNEL FIRE")

MAP_LABELS = ["BANJUL", "GAZA CITY", "GENEVA", "ABU DHABI", "KANIV",
              "BAIDOA", "PARIS", "BEAVER CREEK", "WASHINGTON", "SYDNEY",
              "GUAYAQUIL", "BARGNY", "JOS"]


if __name__ == "__main__":
    main()
