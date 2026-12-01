#!/usr/bin/env python3
"""Melody in Frame — round 5 entry.

Draws a dark concert-hall piano-roll presentation of the entrant's
SYMPHONY Prelude melody and writes it to /output/entry.png.

Melody (fixed data): Melody No. 485; A4 (1 beat), C5 (1 beat),
E5 (1/2 beat), A5 (1/2 beat), E4 (1 beat), D5 (1 beat), A5 (1 beat),
C4 (1/2 beat); 6.5 beats total; C major pentatonic; owner safari82.

Pure Python standard library only. No network, no files read, no
randomness, fully deterministic: the same bytes every run.
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- canvas
W, H = 1024, 1024

BG_TOP = (14, 23, 48)      # deep navy, top of the vertical gradient
BG_BOT = (7, 11, 22)       # near-black navy, bottom
GOLD = (233, 185, 73)      # main accent: warm concert gold
GOLD_DIM = (176, 138, 54)  # dimmer gold for thin rules
GOLD_PALE = (242, 212, 146)
INK = (237, 230, 214)      # warm white for headline text
MUTED = (138, 148, 168)    # slate for secondary labels
GRID = (38, 48, 70)        # beat gridlines
ROWLINE = (30, 40, 62)     # pitch row separators
ROW_HL = (16, 26, 48)      # highlight band behind rows that hold a note
BAR_TEXT = (26, 20, 5)     # near-black text inside the gold note bars

# ------------------------------------------------------------ 5x7 font
# Each glyph is 7 rows of 5 bits, '1' = ink. Uppercase, digits and the
# punctuation this image actually uses.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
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
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}
BLANK = ("00000", "00000", "00000", "00000", "00000", "00000", "00000")


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._off(x, y)
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = self._off(x0, yy)
            self.buf[i:i + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def rect_outline(self, x, y, w, h, color, thick=1):
        self.fill_rect(x, y, w, thick, color)
        self.fill_rect(x, y + h - thick, w, thick, color)
        self.fill_rect(x, y, thick, h, color)
        self.fill_rect(x + w - thick, y, thick, h, color)

    def fill_circle(self, cx, cy, r, color):
        r2 = r * r
        for dy in range(-r, r + 1):
            dx = int((r2 - dy * dy) ** 0.5)
            self.hline(cx - dx, cy + dy, 2 * dx + 1, color)

    def round_rect(self, x, y, w, h, r, color):
        self.fill_rect(x + r, y, w - 2 * r, h, color)
        self.fill_rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.fill_circle(cx, cy, r, color)

    def diamond(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            half = r - abs(dy)
            self.hline(cx - half, cy + dy, 2 * half + 1, color)

    def glow(self, cx, cy, rx, ry, color, strength):
        """Soft elliptical glow, additive, fading to zero at the edge."""
        for yy in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (yy - cy) / ry
            dy2 = dy * dy
            for xx in range(max(0, cx - rx), min(self.w, cx + rx + 1)):
                dx = (xx - cx) / rx
                d2 = dx * dx + dy2
                if d2 < 1.0:
                    f = (1.0 - d2) * strength
                    i = self._off(xx, yy)
                    self.buf[i] = min(255, self.buf[i] + int(color[0] * f))
                    self.buf[i + 1] = min(255, self.buf[i + 1] + int(color[1] * f))
                    self.buf[i + 2] = min(255, self.buf[i + 2] + int(color[2] * f))


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, color):
    """Draw string s with its top-left at (x, y)."""
    cx = x
    for ch in s:
        glyph = FONT.get(ch, BLANK)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.fill_rect(cx + col * scale, y + row * scale,
                                 scale, scale, color)
        cx += 6 * scale


def draw_text_centered(cv, y, s, scale, color):
    draw_text(cv, (W - text_width(s, scale)) // 2, y, s, scale, color)


# ------------------------------------------------------------ melody data
# (note name, pitch label, start beat, duration in beats)
NOTES = [
    ("A4", "A4", 0.0, 1.0),
    ("C5", "C5", 1.0, 1.0),
    ("E5", "E5", 2.0, 0.5),
    ("A5", "A5", 2.5, 0.5),
    ("E4", "E4", 3.0, 1.0),
    ("D5", "D5", 4.0, 1.0),
    ("A5", "A5", 5.0, 1.0),
    ("C4", "C4", 6.0, 0.5),
]
TOTAL_BEATS = 6.5
# Piano-roll rows, highest pitch at the top. All eight notes are natural
# notes, so one row per diatonic pitch covers every note exactly.
ROWS = ["A5", "G5", "F5", "E5", "D5", "C5", "B4",
        "A4", "G4", "F4", "E4", "D4", "C4"]
USED_ROWS = {name for name, _, _, _ in NOTES}


def build():
    cv = Canvas(W, H)

    # Background: vertical navy gradient.
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                  for i in range(3))
        cv.hline(0, y, W, c)

    # Soft gold glow behind the header.
    cv.glow(512, 190, 340, 160, (64, 48, 12), 1.0)

    # Double gold frame.
    cv.rect_outline(20, 20, W - 40, H - 40, GOLD, 2)
    cv.rect_outline(32, 32, W - 64, H - 64, GOLD_DIM, 1)

    # ---- header ----
    draw_text_centered(cv, 62, "SYMPHONY PRELUDE", 2, GOLD)
    draw_text_centered(cv, 100, "YOUR MELODY", 7, INK)

    # "MELODY NO. " in warm white + "485" in large gold, shared baseline.
    baseline = 232
    left = "MELODY NO. "
    right = "485"
    total = text_width(left, 4) + text_width(right, 7)
    x = (W - total) // 2
    draw_text(cv, x, baseline - 7 * 4, left, 4, INK)
    draw_text(cv, x + text_width(left, 4), baseline - 7 * 7, right, 7, GOLD)

    draw_text_centered(cv, 250, "PRELUDE PASS  \u00b7  OWNER SAFARI82",
                       2, GOLD_PALE)

    # Gold rule with a diamond, closing the header.
    cv.hline(120, 290, 784, GOLD_DIM, 2)
    cv.diamond(512, 291, 7, GOLD)

    # ---- piano roll ----
    roll_x0, roll_x1 = 150, 960
    roll_top, row_h = 330, 30
    beat_w = (roll_x1 - roll_x0) / TOTAL_BEATS

    # Ruler: "PITCH" over the label column, beat numbers over the grid.
    # (Beat 0 needs no number: the roll's left edge is beat 0, and a "0"
    # there would run into the PITCH label.)
    draw_text(cv, 138 - text_width("PITCH", 2), 304, "PITCH", 2, MUTED)
    for b in range(1, 7):
        bx = roll_x0 + round(b * beat_w)
        label = str(b)
        draw_text(cv, bx - text_width(label, 2) // 2, 304, label, 2, MUTED)
    end = "6.5"
    draw_text(cv, roll_x1 - text_width(end, 2) // 2, 304, end, 2, MUTED)

    # Row bands, separators and pitch labels.
    for i, pitch in enumerate(ROWS):
        y = roll_top + i * row_h
        if pitch in USED_ROWS:
            cv.fill_rect(roll_x0, y, roll_x1 - roll_x0, row_h, ROW_HL)
        cv.hline(roll_x0, y, roll_x1 - roll_x0, ROWLINE, 1)
        lab_color = GOLD_PALE if pitch in USED_ROWS else MUTED
        draw_text(cv, 138 - text_width(pitch, 2), y + 8, pitch, 2, lab_color)
    cv.hline(roll_x0, roll_top + len(ROWS) * row_h,
             roll_x1 - roll_x0, ROWLINE, 1)

    # Beat gridlines.
    for b in range(8):
        bx = roll_x0 + round(b * beat_w) if b < 7 else roll_x1
        cv.vline(bx, roll_top, len(ROWS) * row_h, GRID, 1)
    cv.vline(roll_x0, roll_top, len(ROWS) * row_h, GRID, 1)

    # Note bars: length = duration, label = note name.
    for name, pitch, start, dur in NOTES:
        row = ROWS.index(pitch)
        y = roll_top + row * row_h
        bx0 = roll_x0 + round(start * beat_w)
        bx1 = roll_x0 + round((start + dur) * beat_w)
        # Soft shadow, then the gold bar (24 px tall, label centred in it).
        cv.round_rect(bx0 + 2, y + 5, bx1 - bx0, 24, 7, (0, 0, 0))
        cv.round_rect(bx0, y + 3, bx1 - bx0, 24, 7, GOLD)
        draw_text(cv, bx0 + (bx1 - bx0 - text_width(name, 3)) // 2,
                  y + 4, name, 3, BAR_TEXT)

    # ---- footer ----
    cv.hline(120, 752, 784, GOLD_DIM, 2)
    draw_text_centered(cv, 772, "THE EIGHT NOTES IN ORDER  \u00b7  NOTE - BEATS",
                       2, GOLD)
    draw_text_centered(cv, 808, "A4 1  \u00b7  C5 1  \u00b7  E5 1/2  \u00b7  A5 1/2",
                       3, INK)
    draw_text_centered(cv, 852, "E4 1  \u00b7  D5 1  \u00b7  A5 1  \u00b7  C4 1/2",
                       3, INK)
    draw_text_centered(cv, 918,
                       "C MAJOR PENTATONIC  \u00b7  6.5 BEATS TOTAL  \u00b7  8 NOTES",
                       2, MUTED)
    return cv


# ------------------------------------------------------------ PNG writer
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.buf[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MELODY_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    cv = build()
    size = write_png(path, cv)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
