"""The story that scrolls by between the demos (CK_DrawStarWars, ck_inter.c; Omnispeak, GPL v2 or later): what
src/story.inc needs.

The text is a strip 336 dots wide. Each of the 200 lines of the screen shows one of its lines, squeezed to between 40
and 320 dots: always the same dots, only the line of the strip changes. So the blitter gets one long list that stays as
it is, except for two bytes an entry: which line, and which of the four strips that share the bytes of VRAM.
"""
import struct

LINES, STRIP, WIDE, HIGH = 200, 336, 320, 200
VLIST, MASTER, BACK, COLS = 0x44000, 0x50000, 0x34000, 0x14000      # in VRAM
SLOTS, SONG_LEVEL = 108, 12                         # lines of the strip in each bit, 512 bytes each
SONG = MASTER + SLOTS * 512
X_STORY, FONT, PICTURE = 0x1EE40, 5, 108
PER = 195                                           # entries filled in one line (21 * 195: the largest step)
OFF = 0.3                                           # how much further off than in the original a dot may be


def rows():
    """[(dots, distance / 2048, line of the strip before the scrolling)] from the top"""
    out, wide, at = [], WIDE << 11, 0
    for _ in range(LINES):
        w = (wide // 2 >> 11) * 2
        d = (STRIP << 11) // w
        out.append((w, d, at >> 11))
        at += d
        wide -= 0xB33
    return out[::-1]


def strip(k):
    """the text: 336 dots for each line; the first one is empty"""
    f, out = k.chunk(FONT), [[0] * STRIP]
    high, = struct.unpack_from('<H', f)
    for s in k.exe[X_STORY:k.exe.index(0, X_STORY)].decode('ascii').split('\n')[:-1]:
        cs = [ord(c) - 33 if 'A' <= c <= 'Z' else ord(c) - 39 if 'a' <= c <= 'z' else 0x54 + max('.,-" !\''.find(c), 0) for c in s]
        x = (STRIP - sum(f[514 + c] for c in cs)) // 2
        for y in range(high):
            row = [0] * x
            for c in cs:
                w, at = f[514 + c], struct.unpack_from('<H', f, 2 + 2 * c)[0]
                row += [int(bool(f[at + y * ((w + 7) // 8) + j // 8] & 128 >> j % 8)) for j in range(w)]
            out.append(row + [0] * (STRIP - len(row)))
    return out


def backdrop(k):
    """its picture, in the story's colours"""
    pal = [0, 1, 2, 3, 4, 8, 6, 7] + [15] * 8
    w, h, px = k.picture(PICTURE - 6)
    assert (w, h) == (WIDE, HIGH)
    return bytes(pal[v] for v in px)


def pieces(w, d, lo, hi):
    """[(x, source, dots, step, from one to the next, how many)]: the line in as few copies as possible"""
    good = lambda x, v: -1 - OFF < v - x * d / 2048 <= OFF
    xs = [x for x in range(w) if lo <= x * d >> 11 < hi]
    x, end, out = xs[0], xs[-1] + 1, []
    while x < end:
        best = (0,)
        for at in (v + (x * d >> 11) for v in (-1, 0, 1)):
            for step in (d >> 11, (d >> 11) + 1):
                for m in range(1, end - x + 1):
                    if not good(x + m - 1, at + step * (m - 1)):
                        break
                    for p in (round(m * d / 2048) + v for v in (-1, 0, 1)):
                        n = m
                        while x + n < end and n // m < 256 and good(x + n, at + n // m * p + n % m * step):
                            n += 1
                        best = max(best, (n // m * m, at, m, step, p))
        n, at, m, step, p = best
        out.append((x, at, m, step, p, n // m))
        x += n
    return out


def entry(src, sy, sx, dst, dy, dx, w, h, et, xor, mode):
    b = lambda v, n: (v % (1 << 8 * n)).to_bytes(n, 'little')
    return b(src, 3) + b(sy % 8192, 2) + b(sx, 1) + b(dst, 3) + b(dy % 8192, 2) + b(dx, 1) + b(w - 1, 2) + b(h - 1, 1) + bytes((et, xor, 0, 0, 0, mode))


def build(k):
    """(the list in columns, with a list that puts them together; the text, 1 bit a dot, in two halves; tables)"""
    text = strip(k)
    full = [i for i, r in enumerate(text) if any(r)]
    assert len(full) <= 4 * SLOTS and len(text) < 768
    line, mask = bytearray(768), bytearray(768)
    for q, i in enumerate(full):
        line[i], mask[i] = 2 * (q % SLOTS), 16 << q // SLOTS
    full += [0] * (4 * SLOTS - len(full))                               # (empty)
    bits = [bytes(sum(v << 7 - i for i, v in enumerate(text[r][x:x + 8])) for r in full) for x in range(0, STRIP, 8)]
    lo = min(r.index(1) for r in text if any(r))
    hi = max(STRIP - r[::-1].index(1) for r in text if any(r))
    lst, far, count = [], 0, []
    for y, (w, d, first) in enumerate(rows()):
        ps = pieces(w, d, lo, hi)
        count.append(len(ps))
        for x, src, m, step, p, n in ps:
            dst = 0x4000 + y * WIDE + (WIDE - w) // 2 + x
            far = far or (3 + len(lst) if dst >> 16 else 0)
            lst.append(entry(MASTER + src, p, step, dst & 0xFFFF, m, 1, m, n, 0, 0, 9))         # (+1, +15: story.inc)
    lst[-1] = lst[-1][:-1] + b'\x01'
    n = -(-(len(lst) + 3) // PER)
    fill = lambda i, v: entry(0, 0, 0, VLIST + 21 * i + 8, 21 * PER, 21, PER, -(-(len(lst) + 3 - i) // PER), 0, v, 8)
    lst = [fill(2, 1), fill(far, 2),                                    # the screen, for all the others: see story.inc
           entry(BACK, WIDE, 1, 0x4000, WIDE, 1, WIDE, HIGH, 255, 0, 8)] + lst
    lst += [lst[-1]] * (PER * n - len(lst))
    assert VLIST + 21 * PER * (n + 1) <= MASTER
    join = [entry(COLS + PER * n * j, PER, 1, VLIST + j, 21 * PER, 21, PER, n, 255, 0, 8) for j in range(21)]
    join += [entry(0, 0, 0, MASTER, 512, 1, 512, SLOTS, 0, 0, 0)]
    firsts = [f for _, _, f in rows()]
    page = lambda v: bytes(v) + bytes(256 - len(v))
    return (b''.join(bytes(e[j] for e in lst) for j in range(21)) + b''.join(join), b''.join(bits[:21]), b''.join(bits[21:]),
            bytes(line + mask) + page([f & 255 for f in firsts]) + page([f >> 8 for f in firsts]) + page(count))


def parts(k, song):
    """what story.inc loads, in its order"""
    lst, one, two, tables = build(k)
    return [lst, one, two, song, backdrop(k), tables]


def picture(k, scroll, text, slack=0):
    """(the backdrop, for each dot of the screen if there is text: 0, 1, or 2 if its neighbours in the strip differ)"""
    out = bytearray(WIDE * HIGH)
    for y, (w, d, first) in enumerate(rows()):
        m = scroll - first
        if 0 <= m < len(text):
            t = text[m]
            for x in range(w):
                v = x * d >> 11
                near = {t[i] for i in range(max(v - slack, 0), min(v + slack, STRIP - 1) + 1)}
                out[y * WIDE + (WIDE - w) // 2 + x] = near.pop() if len(near) == 1 else 2
    return backdrop(k), bytes(out)
