"""One image: a cat working the night shift at a convenience store.

Judged on character charm first, then comedic timing (a tired
professional who has done this job for years), visual clarity, and one
concrete comic detail. So the scene is a single glance: a big orange
tabby behind the counter at 3 a.m., half-lidded eyes, wearing the store
vest and name tag, one paw flat on the scanner over a tin of fish --
the only customer purchase it truly understands. Shelves of snacks and
a clock reading three set the store; nothing else competes.

Rendered with the standard library only (the grader has no PIL): shapes
are scan-filled on a 2048x2048 canvas, box-downsampled to 1024x1024 for
anti-aliasing, and encoded as a PNG with zlib + struct.
"""

import math
import os
import struct
import zlib

S = 2            # supersample factor
W = 1024 * S
H = 1024 * S
px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, c)


def rrect(x, y, w, h, r, c):
    for yy in range(int(y * S), int((y + h) * S)):
        v = yy / S
        dy = max(y + r - v, v - (y + h - r), 0)
        inset = r - math.sqrt(max(r * r - dy * dy, 0)) if dy else 0
        span(yy, (x + inset) * S, (x + w - inset) * S - 1, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) <= 1:
            dx = rx * math.sqrt(1 - t * t)
            span(yy, (cx - dx) * S, (cx + dx) * S - 1, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        v = yy / S
        nodes = []
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 <= v < y2) or (y2 <= v < y1):
                nodes.append(x1 + (v - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            span(yy, a * S, b * S - 1, c)


def line(x1, y1, x2, y2, w, c):
    steps = max(int(math.hypot(x2 - x1, y2 - y1) * S), 1)
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


# palette
NAVY = (24, 34, 64)
WALL = (38, 58, 92)
WALL2 = (30, 46, 76)
CREAM = (250, 240, 214)
ORANGE = (238, 150, 62)
ORANGE_D = (206, 112, 40)
ORANGE_L = (250, 190, 110)
PINK = (244, 150, 150)
TEAL = (18, 128, 128)
TEAL_D = (12, 96, 104)
RED = (226, 62, 62)
DARK = (34, 30, 38)
GREY = (150, 158, 170)
GREY_D = (96, 104, 118)


def background():
    for yy in range(H):
        t = yy / H
        c = tuple(int(WALL[i] + (WALL2[i] - WALL[i]) * t) for i in range(3))
        span(yy, 0, W - 1, c)
    # fluorescent light bar + glow
    ellipse(512, 66, 430, 66, (86, 108, 140))
    rrect(172, 38, 680, 34, 17, (240, 248, 255))
    rrect(172, 62, 680, 8, 4, (190, 214, 240))
    # window with moon, top left
    rrect(48, 108, 196, 218, 14, NAVY)
    rrect(48, 108, 196, 218, 14, NAVY)
    for (sx, sy) in [(84, 150), (150, 128), (206, 176), (96, 250), (196, 282)]:
        ellipse(sx, sy, 4, 4, CREAM)
    ellipse(176, 168, 34, 34, (250, 226, 150))
    ellipse(192, 156, 30, 30, NAVY)
    rect(48, 108, 196, 10, GREY_D)
    rect(48, 316, 196, 10, GREY_D)
    rect(48, 108, 10, 218, GREY_D)
    rect(234, 108, 10, 218, GREY_D)
    rect(141, 108, 8, 218, GREY_D)
    # clock reading 3:00, top right
    ellipse(880, 196, 82, 82, GREY_D)
    ellipse(880, 196, 72, 72, CREAM)
    for k in range(12):
        a = math.radians(k * 30)
        ellipse(880 + 58 * math.sin(a), 196 - 58 * math.cos(a), 5, 5, DARK)
    line(880, 196, 880, 148, 10, DARK)          # minute hand up
    line(880, 196, 926, 196, 12, DARK)          # hour hand at three
    ellipse(880, 196, 9, 9, RED)


def shelves():
    # one long snack shelf band behind the cat, kept simple and bright
    snacks = [(226, 84, 84), (244, 178, 66), (84, 178, 120), (84, 140, 226),
              (176, 110, 220), (240, 120, 170), (250, 214, 90), (96, 200, 210)]
    for row, top in enumerate((392, 512)):
        rect(36, top + 92, 952, 14, GREY_D)
        rect(36, top + 106, 952, 8, (70, 78, 94))
        for i in range(11):
            x = 52 + i * 86
            if 330 < x < 620 and row == 0:
                continue  # keep the cat's head clear of clutter
            c = snacks[(i + row * 3) % len(snacks)]
            rrect(x, top, 64, 92, 8, c)
            rrect(x + 8, top + 12, 48, 30, 6, CREAM)
            ellipse(x + 32, top + 66, 15, 15, CREAM)
    # fridge glow at far right edge
    rrect(930, 620, 78, 240, 10, (170, 220, 240))
    for i, c in enumerate(snacks[:4]):
        rrect(944, 640 + i * 54, 50, 38, 6, c)


def cat():
    # tail curling up on the viewer's left, clear of the till, striped
    arc(300, 720, 86, 168, 85, 262, 50, ORANGE)
    for a in (120, 160, 200, 240):
        t = math.radians(a)
        ellipse(300 + 86 * math.cos(t), 720 + 168 * math.sin(t), 27, 15, ORANGE_D)
    # body in the store vest
    ellipse(512, 760, 215, 235, ORANGE)
    poly([(330, 640), (694, 640), (730, 1024), (294, 1024)], TEAL)
    poly([(452, 632), (572, 632), (512, 800)], CREAM)      # shirt V
    poly([(452, 632), (512, 800), (470, 1024), (330, 1024), (330, 640)], TEAL_D)
    poly([(572, 632), (512, 800), (554, 1024), (694, 1024), (694, 640)], TEAL_D)
    # name tag: white card, red stripe, two text lines (no lettering needed)
    rrect(574, 648, 104, 62, 8, CREAM)
    rect(574, 648, 104, 16, RED)
    rect(588, 676, 76, 9, DARK)
    rect(600, 692, 52, 8, GREY)
    # ears
    poly([(352, 330), (372, 168), (486, 262)], ORANGE)
    poly([(672, 330), (652, 168), (538, 262)], ORANGE)
    poly([(378, 300), (390, 212), (452, 266)], PINK)
    poly([(646, 300), (634, 212), (572, 266)], PINK)
    # head
    ellipse(512, 420, 208, 182, ORANGE)
    ellipse(512, 500, 128, 92, ORANGE_L)                    # muzzle patch
    # forehead stripes
    for dx in (-64, 0, 64):
        line(512 + dx, 258, 512 + dx * 0.8, 316, 17, ORANGE_D)
    for sx in (-1, 1):                                     # cheek stripes
        line(512 + sx * 196, 420, 512 + sx * 148, 438, 15, ORANGE_D)
        line(512 + sx * 190, 472, 512 + sx * 146, 480, 15, ORANGE_D)
    # half-lidded tired eyes: dark almond under a heavy lid line
    for sx in (-1, 1):
        cx = 512 + sx * 82
        ellipse(cx, 428, 34, 26, DARK)
        ellipse(cx + 10, 418, 9, 9, CREAM)
        poly([(cx - 42, 392), (cx + 42, 392), (cx + 42, 424), (cx - 42, 424)], ORANGE)
        arc(cx, 424, 42, 26, 180, 360, 11, DARK)            # lid crease
        line(cx - 44, 400, cx + 44, 400, 8, ORANGE_D)       # brow weight
    # nose and flat unimpressed mouth
    poly([(490, 492), (534, 492), (512, 516)], (216, 96, 110))
    line(512, 516, 512, 534, 7, DARK)
    arc(488, 528, 26, 16, 20, 160, 7, DARK)
    arc(536, 528, 26, 16, 20, 160, 7, DARK)
    # whiskers
    for sx in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
            line(512 + sx * 70, 500 + dy, 512 + sx * 238, 500 + dy + tilt, 6, CREAM)


def counter_and_till():
    # counter top in perspective, then the front panel
    poly([(0, 1024), (0, 838), (1024, 838), (1024, 1024)], (58, 66, 88))
    poly([(0, 838), (90, 772), (934, 772), (1024, 838)], (214, 196, 168))
    rect(0, 838, 1024, 12, (180, 160, 130))
    for x in (120, 360, 600, 840):                          # panel seams
        rect(x, 880, 8, 120, (44, 50, 70))
    # scanner plate, left of centre, red glow under the paw
    poly([(196, 830), (258, 776), (452, 776), (500, 830)], GREY_D)
    poly([(224, 822), (272, 788), (432, 788), (466, 822)], (70, 30, 40))
    for i in range(5):
        line(258 + i * 44, 820, 292 + i * 40, 792, 7, RED)
    # till on the right with a glowing screen
    rrect(716, 668, 216, 150, 14, GREY_D)
    rrect(736, 688, 176, 92, 8, (150, 230, 200))
    for i, w in enumerate((120, 88, 140)):
        rect(754, 706 + i * 26, w, 13, TEAL_D)
    rrect(700, 812, 248, 26, 8, GREY)
    for i in range(6):
        rrect(716 + i * 38, 818, 28, 14, 4, DARK)
    # receipt curling out of the till
    poly([(806, 668), (852, 668), (846, 592), (812, 600)], CREAM)
    for i in range(3):
        line(818, 618 + i * 16, 842, 614 + i * 16, 5, GREY)
    # the night-shift coffee, far left of the counter, still steaming
    poly([(96, 760), (152, 760), (144, 828), (104, 828)], CREAM)
    rect(96, 760, 56, 12, RED)
    arc(158, 794, 20, 24, -80, 80, 9, CREAM)
    arc(116, 724, 12, 22, 200, 340, 6, (190, 214, 240))
    arc(138, 718, 12, 24, 200, 340, 6, (190, 214, 240))


def paws_and_fish():
    # left arm reaching to the scanner, paw flat on the fish tin
    line(368, 700, 330, 800, 74, ORANGE)
    # fish tin on the scanner: teal label band so it reads as a tin
    ellipse(348, 806, 80, 24, GREY_D)
    rect(268, 766, 160, 40, TEAL)
    rect(268, 766, 160, 10, (224, 232, 244))
    ellipse(348, 766, 80, 24, (224, 232, 244))
    ellipse(348, 766, 56, 16, (120, 180, 220))
    poly([(316, 766), (356, 750), (356, 782)], TEAL_D)      # little fish
    ellipse(368, 761, 5, 5, DARK)
    # paw pressing the tin, toes splayed, tin still visible either side
    ellipse(348, 736, 58, 38, ORANGE)
    for dx in (-44, -15, 15, 44):
        ellipse(348 + dx, 772, 17, 20, ORANGE)
        line(348 + dx, 782, 348 + dx, 794, 5, ORANGE_D)
    # right paw resting on the counter, claws politely away
    line(656, 712, 700, 806, 74, ORANGE)
    ellipse(706, 820, 62, 34, ORANGE)
    for dx in (-36, 0, 36):
        line(706 + dx, 838, 706 + dx, 850, 5, ORANGE_D)


def render():
    background()
    shelves()
    cat()
    counter_and_till()
    paws_and_fish()
    # box downsample 2048 -> 1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                out[o + 3 * x + ch] = (
                    px[i0 + ch] + px[i0 + 3 + ch]
                    + px[i1 + ch] + px[i1 + 3 + ch]
                ) // 4
    return bytes(out)


def png(rgb):
    raw = b"".join(
        b"\x00" + rgb[y * 3072:(y + 1) * 3072] for y in range(1024)
    )

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(png(render()))


if __name__ == "__main__":
    main()
