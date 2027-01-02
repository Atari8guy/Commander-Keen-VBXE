"""
textpages.py - the help (F1) and the story of the ending: pages of text with pictures, laid out
like the original does (ck_text.c of Omnispeak, by David Gow and others, GPL v2 or later).
The words and pictures are in the player's own files.

The Atari gets each page as a list of what to draw (block), and help.inc draws it:
  0                                 show it, the end
  1, tics                           show it, wait
  2, place, w, h, page, offset, n   a picture: its pixels are n packed pages in the storage image
  3                                 everything red
  4, page, offset                   the status window: nine times 16 packed pages, 216 pixels in a line
  32 + colour, place, glyphs, 0     words; place = y * 320 + x
The status window (CK_DrawStatusWindow, ck_play.c) is made of such lists, too.
"""
import re
import struct

import ck4data as ck

HELPMENU, POINTER, ARROWS = 6, 45, (47, 48)             # graphics chunks
TOP, LEFT, RIGHT, STATUS, BOTTOM = range(80, 85)
TOPICS = (4739, 4740, 4741, 4745, 4742)                 # the lines of the help's menu
ENDING = 4743
RED, GREY = 4, 8
GAP, BLACK, SPACE = '\1', 16, 24                       # seven empty columns; black in the port; pages for a part of a picture


class Page:
    """a screen of 320 x 200 with the red border"""
    def __init__(self, k, bottom=(8, 192, BOTTOM)):
        self.k, self.px, self.font = k, bytearray([RED]) * 64000, k.chunk(3)
        self.ops = [('red',)]                           # the same for the Atari
        self.states = []                                # what he sees before px: (pixels, tics)
        self.start, self.end, self.line = [10] * 18, [310] * 18, 0
        for x, y, c in ((0, 0, TOP), (0, 8, LEFT), (312, 8, RIGHT), bottom):
            self.picture(x, y, c)

    def picture(self, x, y, c):
        self.ops.append(('pic', x, y, c))
        w, h, px = self.k.picture(c - ck.PICS[0])
        for i in range(min(h, 200 - y)):
            self.px[(y + i) * 320 + x:(y + i) * 320 + x + w] = px[i * w:i * w + w]
        return w, h

    def width(self, s):
        return sum(self.font[514 + ord(c)] for c in s)

    def bar(self, x, y, w, h):
        self.ops.append(('bar', x, y, w, h))
        for i in range(y, y + h):
            self.px[i * 320 + x:i * 320 + x + w] = bytes([RED]) * w

    def wait(self, tics):
        self.ops.append(('wait', tics))
        self.states.append((bytes(self.px), tics))

    def text(self, x, y, s, col):
        last = self.ops[-1]
        gap = (x - last[4]) // 7 if last[0] == 'text' and (last[2], last[3]) == (y, col ^ RED) else -1
        if gap >= 0 and last[4] + gap * 7 == x:         # the line goes on
            last = self.ops.pop()
            last = last[:4] + (0, last[5] + GAP * gap + s)
        else:
            last = 'text', x, y, col ^ RED, 0, s
        self.ops.append(last[:4] + (x + self.width(s), last[5]))
        high, = struct.unpack_from('<H', self.font)
        for c in s:
            at, w = struct.unpack_from('<H', self.font, 2 + 2 * ord(c))[0], self.font[514 + ord(c)]
            for i in range(high):
                for j in range(w):
                    if self.font[at + i * ((w + 7) // 8) + j // 8] & 128 >> j % 8:
                        self.px[(y + i) * 320 + x + j] ^= col
            x += w
        return x


def layout(k, text, i, status):
    """the page whose ^P is at text[i]: (Page, where it ends)"""
    p = Page(k, (8, 176, STATUS) if status else (8, 192, BOTTOM))
    i, x, y, col = text.index('\n', i) + 1, 10, 10, 10
    full = False

    def newline():
        nonlocal x, y, i, full
        p.line += 1
        if p.line == 18:
            p.line, full = 17, True
            i = re.compile(r'\^[EP]', re.I).search(text, i).start()
        else:
            x, y = p.start[p.line], y + 10
    while not full:
        c = text[i]
        if c == '^':
            cmd = text[i + 1].upper()
            if cmd in 'PE':
                break
            if cmd == 'C':
                col = int(text[i + 2], 16) ^ RED
                i += 3
                continue
            end = text.index('\n', i) + 1
            num = [int(v) for v in re.findall(r'\d+', text[i:end])]
            i = end
            if cmd == 'L':
                p.line = (num[0] - 10) // 10
                y, x = p.line * 10 + 10, num[1]
            elif cmd == 'G':
                py, px, n = num[:3]
                w, h = p.picture(px & ~7, py, n)
                right = px + w // 2 > 160
                for q in range(max(0, int((py - 10) / 10)), min(17, (py + h - 10) // 10) + 1):
                    if right:
                        p.end[q] = px - 8
                    else:
                        p.start[q] = px + w + 8
                x = max(x, p.start[p.line])
            elif cmd == 'T':
                p.wait(num[3])
                p.picture(num[1] & ~7, num[0], num[2])
            elif cmd == 'B':
                p.bar(num[1], num[0], num[2], num[3])
            else:
                raise ck.DataError('a command in the texts that the port does not know: ^' + cmd)
        elif c <= ' ':
            i += 1
            if c == '\n':
                newline()
        else:
            word = re.compile(r'[^\0- ]+').match(text, i)[0]
            i += len(word)
            while not full and p.end[p.line] < x + p.width(word):
                newline()
            if full:
                break
            x = p.text(x, y, word, col)
            while text[i] == ' ':
                x, i = x + 7, i + 1
    return p, i


def article(k, chunk, status=True):
    """all pages of a text"""
    text, out, i = k.chunk(chunk).decode('latin1').replace('\r', ' '), [], 0
    text = text[:re.search(r'\^E', text, re.I).start() + 2]
    count = len(re.findall(r'\^P', text, re.I))
    for n in range(count):
        i = re.compile(r'\^P', re.I).search(text, i).start()
        p, i = layout(k, text, i, status)
        if status:
            p.text(218, 186, 'pg %d of %d' % (n + 1, count), GREY)
        out.append(p)
    return out


def help_menu(k):
    p = Page(k)
    p.picture(96, 8, HELPMENU)
    return p


STAY = (None, POINTER) + ARROWS                         # pictures help.inc keeps at LETTERS (None: a square, to erase the pointer)
AT = dict([(POINTER, (48, 48))] + [(c, (296, 184)) for c in ARROWS])


def stay(k):
    """their pixels; the letters follow"""
    px = [b'\xff' * 768] + [bytes(v or BLACK for v in k.picture(c - ck.PICS[0])[2]) for c in STAY[1:]]
    assert [len(p) for p in px] == [768, 768, 128, 128]
    return b''.join(px)


def pages(k, names=()):
    """(all pages, {name: number of the first}); names of the levels: with the status window"""
    out, at = [], {}

    def add(name, ps):
        at[name] = len(out)
        out.extend(ps)
    for i, c in enumerate(TOPICS):
        add('topic%d' % i, article(k, c))
    add('ending', article(k, ENDING, False))
    add('menu', [help_menu(k)])
    if names:
        ls = status_lists(k, names)
        n = len(names)
        for nm, a, b in (('status', 0, n), ('diff', n, n + 3), ('suit', n + 3, n + 5)):
            add(nm, ls[a:b])
    return out, at


# ---- the status window: where it is when it is all the way down ------------------------------------
STATUS_X, STATUS_W, STATUS_H = 40, 216, 168            # with the two pictures at its sides
CLEAR = 255
X_STATUS = 0x2F487
SIGNS = {chr(0x80 + i): t for i, t in enumerate((41, *range(42, 52), 36, 37, 38, 39, 40))}     # as letters: nothing, 0-9, the gems, a council member
NOTHING, MEMBER = chr(0x80), chr(0x8F)


class Status:
    """lines 0-167 of the screen: px (CLEAR: see-through)"""
    def __init__(self, k):
        self.k, self.px, self.font, self.ops, self.states = k, bytearray([CLEAR]) * (320 * STATUS_H), k.chunk(3), [], []

    def put(self, x, y, w, h, px):
        for i in range(h):
            for j in range(w):
                if px[i * w + j] != CLEAR:
                    self.px[(y + i) * 320 + x + j] = px[i * w + j]

    def tile(self, x, y, n):
        self.put(x, y, 8, 8, tile8(self.k, n))

    def bar(self, x, y, w, h, c):
        self.put(x, y, w, h, bytes([c]) * (w * h))

    def words(self, x, y, s, wide=0):
        """US_Print; US_CPrint if wide"""
        for line in s.split('\n'):
            at = x + (wide - sum(self.font[514 + ord(c)] for c in line)) // 2 if wide else x
            self.ops.append(('text', at, y, 0, 0, line))
            for c in line:
                o, w = struct.unpack_from('<H', self.font, 2 + 2 * ord(c))[0], self.font[514 + ord(c)]
                for i in range(10):
                    for j in range(w):
                        if self.font[o + i * ((w + 7) // 8) + j // 8] & 128 >> j % 8:
                            self.px[(y + i) * 320 + at + j] ^= 15
                at += w
            y += 10

    def number(self, x, y, digits, v):
        for i, c in enumerate(str(v).rjust(digits)):
            self.tile(x + 8 * i, y, 41 if c == ' ' else 42 + int(c))


def tile8(k, n):
    return k.planes(k.chunk(ck.TILES8[0])[32 * n:32 * n + 32], 1, 8, False)


def strings(k):
    """LOCATION SCORE EXTRA RESCUED LEVEL Easy Normal Hard KEYS AMMO KEENS DROPS Wetsuit ???"""
    out = [s.decode('ascii') for s in k.exe[X_STATUS:X_STATUS + 128].split(b'\0') if s][:14]
    assert out[0] == 'LOCATION' and out[13] == '???', out
    return out


def status_window(k):
    """what is always the same"""
    s, t = Status(k), strings(k)
    for x in range(0, 192, 8):
        col = (x > 0) + (x == 184)
        for y in range(0, 152, 8):
            s.tile(64 + x, 16 + y, 54 + col + 3 * ((y > 0) + (y == 144))) if col != 1 or y in (0, 144) else None
    s.bar(72, 24, 176, 136, 7)
    s.words(80, 28, t[0], 160)
    for x, y, w, h, c in ((79, 38, 162, 20, 15), (79, 71, 66, 10, 0), (175, 71, 66, 10, 0), (79, 95, 66, 10, 0), (175, 95, 66, 10, 15), (119, 111, 34, 10, 0),
                          (215, 111, 26, 10, 0), (127, 127, 18, 10, 0), (224, 127, 16, 10, 0), (79, 143, 66, 10, 15)):
        s.bar(x, y, w, h, c)
    for x, y, i in ((80, 61, 1), (176, 61, 2), (80, 85, 3), (176, 85, 4)):
        s.words(x, y, t[i], 64)
    for x, y, i in ((80, 112, 8), (176, 112, 9), (80, 128, 10), (176, 128, 11)):
        s.words(x, y, t[i])
    for i in range(20):
        s.tile(160 + i % 10 * 8, 140 + i // 10 * 8, 72 + i)
    for n, x in ((1, 40), (2, 136)):
        w, h, px = k.picture(n, True)
        s.put(x, 0, w, h, px)
    return s


def status_lists(k, names):
    """for each level its window with its name; the words for the difficulty, for the wetsuit"""
    px, t, out = status_window(k).px, strings(k), []
    cut = bytes(0 if v == CLEAR else v or BLACK for y in range(STATUS_H) for v in px[y * 320 + STATUS_X:y * 320 + STATUS_X + STATUS_W])
    for nm in names:
        s = Status(k)
        s.ops.append(('img', STATUS_X, 0, STATUS_W, STATUS_H, cut))
        s.words(80, 38 + (20 - 10 * (nm.count('\n') + 1)) // 2, nm, 160)
        out.append(s)
    for x, y, i in ((176, 96, 5), (176, 96, 6), (176, 96, 7), (80, 144, 13), (80, 144, 12)):
        s = Status(k)
        s.words(x, y, t[i], 64)
        out.append(s)
    return out


def status(k, name, score=0, extra=20000, rescued=0, difficulty=1, gems=(0, 0, 0, 0), shots=5, lives=3, drops=0, wetsuit=0):
    """the whole window, for the tests"""
    s, t = status_window(k), strings(k)
    s.words(80, 38 + (20 - 10 * (name.count('\n') + 1)) // 2, name, 160)
    s.words(176, 96, t[5 + difficulty], 64)
    s.words(80, 144, t[12 if wetsuit else 13], 64)
    for x, y, n, v in ((80, 72, 8, score), (176, 72, 8, extra), (216, 112, 3, shots), (128, 128, 2, lives), (224, 128, 2, drops)):
        s.number(x, y, n, v)
    for i in range(rescued):
        s.tile(80 + 8 * i, 96, 40)
    for i in range(4):
        if gems[i]:
            s.tile(120 + 8 * i, 112, 36 + i)
    return s.px


def parts(k, op):
    """a picture or a bar in parts the Atari can take: [(x, y, w, h, pixels)]"""
    if op[0] == 'bar':
        x, y, w, h = op[1:]
        px = bytes([RED]) * (w * h)
    else:
        x, y = op[1:3]
        w, h, px = k.picture(op[3] - ck.PICS[0])
    out, cols = [], -(-w // 255)
    for c in range(cols):
        a, b = w * c // cols, w * (c + 1) // cols
        rows = min(SPACE * 256 // (b - a), 255)
        for t in range(0, min(h, 200 - y), rows):
            n = min(rows, h - t, 200 - y - t)
            out.append((x + a, y + t, b - a, n, bytes(v or BLACK for i in range(t, t + n) for v in px[i * w + a:i * w + b])))
    return out


def font(k, ps):
    """what help.inc needs at LETTERS: stay, pixels of the letters, then from TABLES on their tables; {letter: number}"""
    f = k.chunk(3)
    chars = [GAP] + sorted({c for p in ps for o in p.ops if o[0] == 'text' for c in o[5] if f[514 + ord(c)]} - {GAP}) + sorted(SIGNS)     # (the pound sign is missing: no columns)
    wide, at, px = [7] + [8 if c in SIGNS else f[514 + ord(c)] for c in chars[1:]], [], bytearray(stay(k))
    for c, w in zip(chars, wide):
        at.append(LETTERS + len(px))
        if c in SIGNS:
            px += bytes(v or BLACK for v in tile8(k, SIGNS[c])) + bytes(16)
            continue
        o, = struct.unpack_from('<H', f, 2 + 2 * ord(c))
        for i in range(10):
            px += bytes(255 if c != GAP and f[o + i * ((w + 7) // 8) + j // 8] & 128 >> j % 8 else 0 for j in range(w))
    assert len(px) <= TABLES - LETTERS and len(chars) < 128 and len(ps) <= 128
    px += bytes(TABLES - LETTERS - len(px))
    for t in (wide, [a & 255 for a in at], [a >> 8 for a in at]):
        px += bytes(t) + bytes(128 - len(t))
    return px, {c: i + 1 for i, c in enumerate(chars)}


LETTERS = 0x4000 + SPACE * 256
TABLES = 0x7C00                                         # letters: w, place (from number 1 on); pages: place in the storage image


def block(k, base, lz, names):
    """(everything packed, to be stored at byte base; where its index is)"""
    ps, _ = pages(k, names)
    fnt, code = font(k, ps)
    data, store, at = bytearray(), {}, []
    for p in ps:
        for o in p.ops:
            if o[0] == 'img' and o[5] not in store:
                store[o[5]] = base + len(data)
                px = o[5] + bytes(-len(o[5]) % 4096)
                data += b''.join(lz(px[i:i + 4096]) for i in range(0, len(px), 4096))
            elif o[0] in ('pic', 'bar'):
                for x, y, w, h, px in parts(k, o):
                    if (w, px) not in store:
                        store[w, px] = base + len(data)
                        data += lz(px + bytes(-len(px) % 256))
    for p in ps:
        at.append(base + len(data))
        for o in p.ops:
            if o[0] == 'red':
                data.append(3)
            elif o[0] == 'wait':
                for n in [250] * ((o[1] - 1) // 250) + [(o[1] - 1) % 250 + 1]:
                    data += bytes([1, n])
            elif o[0] == 'img':
                data += struct.pack('<BHB', 4, store[o[5]] >> 8, store[o[5]] & 255)
            elif o[0] == 'text':
                _, x, y, col, _, s = o
                data += struct.pack('<BH', 32 + (col or BLACK), y * 320 + x) + bytes(code[c] for c in s if c in code) + b'\0'
            else:
                for x, y, w, h, px in parts(k, o):
                    a = store[w, px]
                    data += struct.pack('<BHBBHBB', 2, y * 320 + x, w, h, a >> 8, a & 255, -(-len(px) // 256))
        data.append(0)
    for f in (lambda a: a >> 8 & 255, lambda a: a >> 16, lambda a: a & 255):
        fnt += bytes(map(f, at)) + bytes(128 - len(at))
    index = base + len(data)
    data += lz(bytes(fnt) + bytes(-len(fnt) % 256))
    return bytes(data), index, -(-len(fnt) // 256)
