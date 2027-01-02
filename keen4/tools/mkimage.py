"""mkimage.py - build the Keen 4 VBXE disk and cartridge images from the
player's own Keen 4 v1.4 EGA files.

  python mkimage.py inc  <keen4 dir> <build dir>
      writes sprites.inc for the assembler
  python mkimage.py pack <keen4 dir> <build dir>
      packs build/keen.bin (program), boot.bin and cart.bin with the game data
      into build/KEEN4.ATR and build/KEEN4.CAR

The storage image S is a sequence of 256-byte pages:
  page 0     table of contents (see TOC below)
  then       program (loaded to $0900), sprites, levels, tiles; all page aligned
ATR: sectors 1-3 = boot.bin (128 bytes each), page p = sector 4 + p (256 bytes).
CAR: AtariMax 1 MB (128 x 8K banks at $A000). Banks 0 and 127 hold the start-up
stub (whichever the cartridge starts in), page p = bank 1 + p/32.

Everything but the program and the sprites is packed (lz). Tiles start anywhere
in a page; a level's first part starts at a page.

Level (one per level), these parts one after the other, each packed:
  header      13 pages:
    page 0      +0 width, height, +2 background tiles, +4 foreground tiles (words),
                +6 Keen x, y, direction (1 or 255), +9 pages in a plane, +10 map bytes (word),
                +12 number of columns that stop the scrolling, +13.. up to 6, +19 rows, +20..,
                +26 1: Keen swims, +27 number of timers for animated tiles, +28 map places,
                +29 tiles that turn into others, +30 pages at LVT, +31 pages of sprites, +32 their page in VRAM (word)
    pages 1-12  foreground properties, 512 bytes each: top, right, bottom, left, misc,
                bit 0: hides everything behind it, bit 1: animated
  animation   5 pages (see src/anim.inc): frames, timers, animated background tiles
  map places  4 pages (see src/objects.inc): x, y, low and high byte of the numbers in the
              original's third plane (where things start, where doors lead); then the
              foreground tiles that gems, doors, switches and bridges turn into others
  tile table  12 pages: where the background tiles are: storage page low, high, byte in
              the page (512 each), then the same for the foreground tiles (number 0: none)
  creatures   the level's sprite and action tables and the code of its creatures: 7 pages at TAB8, the others
              at LVT; then the pixels of its sprites, 64 pages at most in a part
  planes      three, one byte a tile: background low bytes, foreground low bytes,
              bit 8 of both (bit 0 / bit 1) and the cell's timer + 1 (bits 2-7)

TOC (page 0):
  +0  'K4VB'
  +4  program first page (word), +6 program pages (byte)
  +7  number of levels
  +8  sprites first page (word), +10 pages (word)
  +12 title screen and menu, first page (word), +14 pages of their code, packed
  +16 levels, 4 bytes each: first page (word), 0, Keen level number
  +96 the messages' code, +98 the sounds: first pages (words)
  +100 saved games: number of this build (word), +102 their first page (word, only on the disk)
  +104 demo.inc, +106 story.inc and what it needs: first pages (words)
  +160 small tables of the sounds
"""
import os
import struct
import sys
import zlib

import ck4data as ck
import creatures as cr
import sound
import story
import textpages

ANI_PAGES = 5
INF_PAGES = 4
INF_MAX, CHG_MAX = 160, 64
MAP_SAVE = 0xC000                                   # the level's map, kept in VRAM
HDR_PAGES = 13
TAB_PAGES = 12
TAB8_PAGES, TAB8 = 7, 0x8900
TOC_SAVE = 100                   # ... : a number for this build (word), page of the saved games on KEEN4.ATR (word)
TOC_STORY = 106                 # ... : page of story.inc (word)
STORY, STORY_PAGES = 0xA100, 3
TOC_DEMO = 104                   # ... : page of demo.inc (word)
DEMOS, NDEMO, DEMO_PAGES = 4746, 5, 4      # the recordings: graphics chunks
SIGN = 129 - ck.SPRITES[0]
TOC_SND = 160                    # in the table of contents: three small tables of the sounds
ENDSONG = 7                      # the ending has the music of this level
MSG_PAGES = 14                   # message.inc (12) and loader.inc (2), kept in VRAM under the map
VR_TILES = 0x034000             # background tiles, then foreground tiles, then (from the top down) sprites
VR_END = 0x080000
BLACK = 16                      # black that the blitter won't skip (0 = see-through)

# ---- Keen's actions: name, think, draw; the rest is read from the program's own table
ACTIONS = [
    ('STAND', 'stand', 'ground'), ('LOOKU1', 'looku', 'ground'), ('LOOKU2', 'looku', 'ground'),
    ('LOOKD1', 'lookd', 'ground'), ('LOOKD2', 'lookd', 'ground'), ('LOOKD3', 'lookd', 'ground'), ('LOOKD4', 'none', 'ground'),
    ('RUN1', 'run', 'run'), ('RUN2', 'run', 'run'), ('RUN3', 'run', 'run'), ('RUN4', 'run', 'run'),
    ('POGO1', 'bounce', 'pogo'), ('POGO2', 'pogo', 'pogo'), ('POGO3', 'pogo', 'pogo'),
    ('JUMP1', 'jump', 'jump'), ('JUMP2', 'jump', 'jump'), ('FALL1', 'jump', 'jump'), ('FALL2', 'jump', 'jump'),
    ('HANG1', 'none', 'none'), ('HANG2', 'hang', 'none'),
    ('PULL1', 'pull1', 'none'), ('PULL2', 'pull2', 'none'), ('PULL3', 'pull3', 'none'), ('PULL4', 'pull4', 'none'), ('PULL5', 'none', 'none'),
    # the wetsuit, its bubbles
    ('SWIM0', 'swim', 'swim'), ('SWIM1', 'swim', 'swim')] + [('BUB%d' % i, 'none', 'none') for i in range(4)] + [
    # poles
    ('POLE', 'pole', 'none'), ('POLEUP1', 'poleup', 'none'), ('POLEUP2', 'poleup', 'none'), ('POLEUP3', 'poleup', 'none'),
    ('POLEDN1', 'poledn', 'poledn'), ('POLEDN2', 'poledn', 'poledn'), ('POLEDN3', 'poledn', 'poledn'), ('POLEDN4', 'poledn', 'poledn'),
    # switches, gems, doors
    ('SWITCH1', 'switch', 'ground'), ('SWITCH2', 'none', 'ground'), ('PLACEGEM', 'placegem', 'ground'), ('SLIDE', 'slide', 'none'),
    ('DOOR0', 'door0', 'none'), ('DOOR1', 'door1', 'none'), ('DOOR2', 'door0', 'none'), ('DOOR3', 'door1', 'none'), ('DOOR4', 'door', 'none'),
    # Keen hit
    ('DIE0', 'die', 'none'), ('DIE1', 'die', 'none'), ('SDIE0', 'die', 'none'), ('SDIE1', 'die', 'none'),
    # things that are not Keen
    ('ITEM1', 'item', 'none'), ('ITEM2', 'item', 'none'), ('NOTIFY', 'none', 'none'),
    ('LIFE1', 'none', 'none'), ('LIFE2', 'none', 'none'), ('LIFE3', 'none', 'none'),
    ('OPEN1', 'open', 'none'), ('OPEN2', 'open', 'none'), ('OPEN3', 'open', 'none'),
    # shooting: on the ground, on a pole, in the air; the shot, its end
    ('SHOOT1', 'shoot', 'ground'), ('SHOOT2', 'none', 'ground'), ('SHOOTU1', 'shoot', 'ground'), ('SHOOTU2', 'none', 'ground'),
    ('PSHOOT1', 'shoot', 'none'), ('PSHOOT2', 'none', 'none'), ('PSHOOTU1', 'shoot', 'none'), ('PSHOOTU2', 'none', 'none'),
    ('PSHOOTD1', 'shoot', 'none'), ('PSHOOTD2', 'none', 'none')] + [
    ('JSHOOT%s%d' % (d, i), 'shoot' if i == 2 else 'fall', 'jump') for d in ('', 'U', 'D') for i in (1, 2, 3)] + [
    ('SHOT%d' % i, 'shot', 'shot') for i in (1, 2, 3, 4)] + [('HIT1', 'none', 'none'), ('HIT2', 'none', 'none')] + [
    # nothing to do: a look up, a shrug, the moon, a book (READ1: 300 tics, in two parts as the port's timers are bytes)
    (nm, 'stand', 'ground') for nm in ('IDLE', 'BORED1', 'BORED2', 'BORED3', 'BORED4', 'BORED5', 'BORED6', 'MOON1', 'MOON2', 'MOON3')] + [
    ('BOOK%d' % i, 'none', 'ground') for i in (1, 2, 3, 4)] + [(nm, 'read', 'ground') for nm in ('READ1', 'READ1B', 'READ2', 'READ3')] + [
    ('STOW%d' % i, 'none', 'ground') for i in (1, 2, 3)]
ADR = [0x98C, 0xC02, 0xC20, 0xC3E, 0xC5C, 0xC7A, 0xC98, 0x1094, 0x10B2, 0x10D0, 0x10EE, 0x110C, 0x112A, 0x1148,
       0x1166, 0x1184, 0x11A2, 0x11C0, 0x12EC, 0x130A, 0x1328, 0x1346, 0x1364, 0x1382, 0x13A0,
       0x19EC, 0x1A0A, 0x1A64, 0x1A82, 0x1AA0, 0x1ABE,
       0xEF0, 0xF0E, 0xF2C, 0xF4A, 0xF68, 0xF86, 0xFA4, 0xFC2, 0xDE2, 0xE00, 0xE1E, 0xE3C, 0xE5A, 0xE78, 0xE96, 0xEB4, 0xED2,
       0xCF2, 0xD10, 0xD2E, 0xD4C, 0x1EEC, 0x1F0A, 0x1F28, 0x1F46, 0x1F64, 0x1F82, 0x17EC, 0x180A, 0x1828,
       0xD6A, 0xD88, 0xDA6, 0xDC4, 0xFE0, 0xFFE, 0x101C, 0x103A, 0x1058, 0x1076] + [0x11DE + 30 * i for i in range(9)] + [
       0x1738, 0x1756, 0x1774, 0x1792, 0x17B0, 0x17CE] + [0x9AA + 30 * i for i in range(14)] + [0xB4E, 0xB4E, 0xB6C, 0xB8A, 0xBA8, 0xBC6, 0xBE4]
# in these he picks things up (CK_KeenColFunc); in BUSY only creatures and platforms matter (CK_KeenSpecialColFunc)
COLLECT = ('STAND', 'LOOKU1', 'LOOKD1', 'LOOKD4', 'RUN1', 'RUN2', 'RUN3', 'RUN4', 'POGO1', 'POGO2', 'POGO3',
           'JUMP1', 'JUMP2', 'FALL1', 'FALL2', 'SWIM0', 'SWIM1', 'SHOOT1', 'SHOOT2', 'SHOOTU1', 'SHOOTU2') + tuple(
               'JSHOOT%s%d' % (d, i) for d in ('', 'U', 'D') for i in (1, 2, 3)) + tuple(x[0] for x in ACTIONS[-21:])
BUSY = ('LOOKU2', 'LOOKD2', 'LOOKD3', 'HANG', 'PULL', 'POLE', 'PSHOOT')
NONE = 255                                          # no sprite, no next action (in the port's tables)
NKEEN = len(ACTIONS)                                # the first ones are in every level, the others with their creatures
TOUCH = {x[0]: 'keen' if x[0] in COLLECT else 'busy' for x in ACTIONS if x[0] in COLLECT or x[0].startswith(BUSY)}
for _, _acts in cr.CREATURES.values():
    ACTIONS += [x[:1] + x[2:4] for x in _acts]
    ADR += [x[1] for x in _acts]
    TOUCH.update((x[0], x[4]) for x in _acts if x[4] != 'none')
# items 0-11: four gems, 100 to 5000 points, a life, shots: first sprite, sprite once taken, points / 100
ITEM = [242, 244, 246, 248, 227, 229, 231, 233, 235, 237, 239, 251]
TAKEN = [250, 250, 250, 250, 219, 220, 221, 222, 223, 224, 225, 226]
POINTS = [0, 0, 0, 0, 1, 2, 5, 10, 20, 50, 0, 0]
ITEMSND = [19] * 4 + [8] * 6 + [17, 9]
SPLASH = 215
BOX, BOXW, BOXH = 253 - ck.SPRITES[0], 88, 32       # the score box; its digits: where in it (score, lives, shots)
DIGITS = [(8 + 8 * i, 4) for i in range(9)] + [(24 + 8 * i, 20) for i in (0, 1)] + [(64 + 8 * i, 20) for i in (0, 1)]


def actions(k):
    """[(left sprite, right sprite, type, protect, stick, timer, x speed, y speed, next)]"""
    out = []
    for a in ADR:
        w = struct.unpack_from('<8h', k.exe, ck.X_DATASEG + a)
        nx, = struct.unpack_from('<H', k.exe, ck.X_DATASEG + a + 28)
        out.append(tuple(v - ck.SPRITES[0] if v > 0 else None for v in w[:2]) + w[2:] + (ADR.index(nx) if nx in ADR else None,))
    out = [x[:5] + (0 if x[5] > 9999 else x[5],) + x[6:] for x in out]      # (7 minutes: for ever)
    for i in range(len(out) - 1):
        if ADR[i] == ADR[i + 1]:                    # longer than a byte: in two parts
            out[i], out[i + 1] = out[i][:5] + (250,) + out[i][6:8] + (i + 1,), out[i][:5] + (out[i][5] - 250,) + out[i][6:]
    assert all(x[5] < 256 for x in out)
    return out


def rndtab(k):
    """US_RndT's 256 numbers"""
    r = k.exe.find(bytes((0, 8, 109, 220, 222, 241, 149, 107, 75, 248)))
    assert r >= 0
    return k.exe[r:r + 256]


def digits(k):
    """nothing and 0-9, 8 x 8 pixels each"""
    d = k.chunk(ck.TILES8[0])
    return [k.planes(d[32 * t:32 * t + 32], 1, 8, False) for t in range(41, 52)]


def scorebox(k):
    """its picture and its digits, in this order at the start of the sprites"""
    w, h, px = k.sprite(BOX)
    assert (w, h) == (BOXW, BOXH)
    return bytes(0 if p == 255 else p or BLACK for p in px) + bytes(p or BLACK for d in digits(k) for p in d)


def demo(k, n):
    """(level, its bytes: updates, what is pressed)"""
    d = k.chunk(DEMOS + n)
    return d[0], d[4:4 + struct.unpack_from('<H', d, 2)[0]]


def demo_sign(k):
    """"DEMO" in a picture as big as the score box, at 8, 0"""
    w, h, px = k.sprite(SIGN)
    out = bytearray(BOXW * BOXH)
    for y in range(h):
        out[(y + 3) * BOXW + 8:(y + 3) * BOXW + 8 + w] = bytes(0 if p == 255 else p or BLACK for p in px[y * w:y * w + w])
    assert k.sprites[SIGN][2:4] == (0, 48)
    return bytes(out)


X_SCORES, HS_VP, HS_ENTRY = 0x33234, 0x7FE, 64           # in KEEN4E.EXE: the high scores; here: their page of VRAM
HS_BASE = 0x4000 + (DEMO_PAGES + BOXW * BOXH // 256) * 256
HS_CHARS = list(range(32, 128)) + list(range(0x81, 0x8B)) + [0x80]          # letters, the digits of the table, the cursor


def score_table(k):
    """the original's names and points (scores.inc)"""
    out = bytearray(b'K4HS')
    for i in range(8):
        e = k.exe[X_SCORES + i * HS_ENTRY:][:HS_ENTRY]
        name, (pts, council) = e[:58].split(b'\0')[0], struct.unpack('<LH', e[58:64])
        assert pts == 10000 and len(name) < 20
        out += name + bytes(20 - len(name)) + int(str(pts // 100), 16).to_bytes(3, 'little') + bytes([council])
    return bytes(out) + bytes(256 - len(out))


def score_font(k):
    """their letters, for the 130XE bank: how wide, where (low, high), dots; the picture of a council member"""
    f, n = k.chunk(3), len(HS_CHARS) + 1
    wide, at, px = [f[514 + c] for c in HS_CHARS] + [8], [], bytearray()
    for c, w in zip(HS_CHARS, wide):
        at.append(HS_BASE + 3 * n + len(px))
        o, = struct.unpack_from('<H', f, 2 + 2 * c)
        px += f[o:o + 10 * ((w + 7) // 8)]
    at.append(HS_BASE + 3 * n + len(px))
    px += bytes(v or BLACK for v in textpages.tile8(k, 0x47))
    return bytes(wide) + bytes(v & 255 for v in at) + bytes(v >> 8 for v in at) + px


def sprites(k, nums, head=b''):
    """pixels (after head) and table entries; a frame that mirrors another one is stored once"""
    data, tab, seen = bytearray(head), [], {}
    for s in nums:
        w, h, px = k.sprite(s)
        px = bytes(0 if p == 255 else p or BLACK for p in px)
        rows = [px[i * w:i * w + w] for i in range(h)]
        x0 = min(next((i for i, p in enumerate(r) if p), w) for r in rows)      # cut the empty columns
        x1 = max(w - next((i for i, p in enumerate(r[::-1]) if p), w) for r in rows)
        if s == BOX:                                                            # (its digits change)
            seen[w, px], x0, x1 = 0, 0, w
        rows = [r[x0:x1] for r in rows]
        key, mir = b''.join(rows), b''.join(r[::-1] for r in rows)
        if (x1 - x0, mir) in seen and (x1 - x0, key) not in seen:
            o, flip = seen[x1 - x0, mir], 1
        else:
            if (x1 - x0, key) not in seen:
                seen[x1 - x0, key] = len(data)
                data += key
            o, flip = seen[x1 - x0, key], 0
        t = k.sprites[s]
        tab.append(dict(off=o + (x1 - x0 - 1 if flip else 0), flip=flip, w=x1 - x0, h=h, ox=t[2] + x0 * 16, oy=t[3],
                        xl=t[4], yl=t[5], xh=t[6], yh=t[7]))
    return bytes(data), tab


def cut(d, pages=64):
    """d in parts that fit in a 130XE bank (bkpages in keen.asm)"""
    d = bytes(d) + bytes(-len(d) % 256)
    return [d[i:i + 256 * pages] for i in range(0, len(d), 256 * pages)]


# ---- the menu (US_RunCards): first tile of the marks; cards: picture on top, x, y of the items, items
MARKS, WATCH, TITLE, OPTIONS = 92, 97, 103, 93
CARDS = [(82, 112, 64, ('NEW GAME', 'LOAD GAME', 'SAVE GAME', 'CONFIGURE', 'RETURN TO DEMO', 'END GAME', 'PADDLE WAR', 'QUIT')),
         (83, 88, 60, ('BEGIN EASY GAME', 'BEGIN NORMAL GAME', 'BEGIN HARD GAME')),
         (84, 80, 63, ()), (85, 80, 63, ()),                        # load, save: see SLOTS
         (86, 80, 60, ('SOUND', 'MUSIC', 'OPTIONS')),
         (87, 88, 60, ('NO SOUND EFFECTS', 'POKEY')),
         (88, 88, 60, ('NO MUSIC', 'POKEY')),
         (OPTIONS, 88, 60, ('SCORE BOX (ON)',))]
SLOTS, SLOT_PAGES, SAVE_MAGIC = 6, 40, b'K4SV'
WORDS = dict(GAME='RETURN TO GAME', BOXOFF='SCORE BOX (OFF)', EMPTY='Empty', NONAME='Untitled',
             FOOT1='Stick moves', FOOT2='Fire selects', FOOT3='ESC for title', FOOT4='ESC to back out', FOOT5='Type name', FOOT6='Enter accepts',
             LOADING='Loading', SAVING='Saving', BACKOUT='ESC TO BACK OUT', ANYKEY='PRESS ANY KEY',
             END='REALLY END CURRENT GAME?', ENDY='PRESS Y TO END IT', QUIT='REALLY QUIT?', QUITY='PRESS Y TO QUIT',
             INGAME="YOU'RE IN A GAME", LOADY='PRESS Y TO LOAD GAME', NEWY='PRESS Y FOR NEW GAME',
             NODISK='NO SAVE DISK IN DRIVE 1', NOWRITE="CAN'T WRITE TO THE DISK", OTHER='FROM ANOTHER VERSION', LOST='You lost!', WON='You won!', KEEN='KEEN:', COMP='COMP:', PRESS='Press any key')
PADDLEWAR, PADDLE, BALL = 100 - ck.PICS[0], 124 - ck.SPRITES[0], 125 - ck.SPRITES[0]
MENU_PAGES = 24                     # menu.inc, at LVT
BG, FG, SEL = 8, 10, 2              # its colours; words are XORed onto the background


def glyph(k, c):
    """(width, high, [pixels set]) of a letter of the menu's font"""
    font = k.chunk(4)
    high, = struct.unpack_from('<H', font)
    at, w = struct.unpack_from('<H', font, 2 + 2 * c)[0], font[514 + c]
    return w, high, [bool(font[at + i * ((w + 7) // 8) + j // 8] & 128 >> j % 8) for i in range(high) for j in range(w)]


def sheet(k):
    """(320 pixels wide: everything menu.inc copies; its tables)"""
    rows, x, y = [bytearray(320) for _ in range(256)], 0, 0
    at = {}

    def add(key, w, h, px):
        nonlocal x, y
        if x + w > 320:
            x, y = 0, y + h
        for i in range(h):
            rows[y + i][x:x + w] = bytes(px[i * w:i * w + w])
        at[key] = y * 320 + x
        x += w
    chars = list(range(32, 127)) + [0x80]
    for col in (FG, SEL):
        for c in chars:
            w, h, px = glyph(k, c)
            add((col, c), w, h, [(BG ^ col) * v for v in px])
        x, y = 0, y + 7
    t8 = k.chunk(ck.TILES8[0])
    for i in range(6):
        add(('mark', i), 8, 8, [v or BLACK for v in k.planes(t8[32 * (MARKS + i):32 * (MARKS + i) + 32], 1, 8, False)])
    for i, v in enumerate((BG, FG, SEL, 15)):
        add(('solid', i), 1, 8, [v] * 8)
    x, y = 0, y + 8
    for nm, s in (('PADAT', PADDLE), ('BALLAT', BALL)):
        w, h, px = k.sprite(s)
        add(nm, w, h, [0 if v == 255 else v or BLACK for v in px])
    y += 8
    x = 0
    heads = [k.picture(c[0]) for c in CARDS] + [k.picture(PADDLEWAR)]
    for i, (w, h, px) in enumerate(heads):
        add(('head', i), w, h, [v or BLACK for v in px])
    y += 16
    d = at[SEL, 32] - at[FG, 32]
    assert all(at[SEL, c] - at[FG, c] == d for c in chars)
    strings = [s for c in CARDS for s in c[3]] + list(WORDS.values())
    width = lambda s: sum(glyph(k, ord(c))[0] for c in s)
    assert all(width(s) <= 150 for s in strings)
    out = ['; generated by mkimage.py', 'GL_SEL = %d' % d, 'MARKAT = %d' % at['mark', 0], 'SOLID = %d' % at['solid', 0], 'PADAT = %d' % at['PADAT'], 'BALLAT = %d' % at['BALLAT'], 'SHEETPG = %d' % -(-y * 320 // 256)]
    n = 0
    col = lambda name, vals: '%-7s dta ' % name + ','.join(map(str, vals))
    out.append(col('cfirst', [sum(len(c[3]) for c in CARDS[:i]) for i in range(len(CARDS))]))
    out += ['T_%s = %d' % (nm, strings.index(s, sum(len(c[3]) for c in CARDS))) for nm, s in WORDS.items()]
    out += [col('cx', [c[1] for c in CARDS]), col('cy', [c[2] for c in CARDS]), col('cn', [len(c[3]) or SLOTS for c in CARDS])]
    out += [col('hd_l', [at['head', i] % 256 for i in range(len(heads))]), col('hd_h', [at['head', i] // 256 for i in range(len(heads))]), col('hd_w', [h[0] - 1 for h in heads])]
    for nm, v in (('gl_w', [glyph(k, c)[0] for c in chars]), ('gl_l', [at[FG, c] % 256 for c in chars]), ('gl_h', [at[FG, c] // 256 for c in chars])):
        out += [col(nm, v[:48]), col('', v[48:])]
    out += ['st_%s dta ' % p + ','.join('%sst_%d' % (q, i) for i in range(len(strings))) for p, q in (('l  ', '<'), ('h  ', '>'))]
    out += ["st_%-4d dta c'%s',0" % (i, s.replace("'", "''")) if "'" not in s else 'st_%-4d dta %s,0' % (i, ','.join(str(ord(c)) for c in s)) for i, s in enumerate(strings)]
    return b''.join(map(bytes, rows[:y])), out


def menu(k, card, lit, game=False, sfx=1, mus=1, box=True, names=(None,) * SLOTS, typing=None, dialog=None, tell=None, back=None):
    """the picture of a card, 320 x 200: lit = the item that is selected (None: its mark is out), names = of the saved games;
    typing = (name so far, cursor there); dialog = two or three lines, tell = two lines, back = what the dialog is over, if not a card"""
    pic, x0, y0, items = CARDS[card]
    scr = bytearray(k.picture(WATCH)[2])
    t8 = k.chunk(ck.TILES8[0])
    width = lambda s: sum(glyph(k, ord(c))[0] for c in s)

    def put(x, y, w, h, px):
        for i in range(h):
            scr[(y + i) * 320 + x:(y + i) * 320 + x + w] = px[i * w:i * w + w]

    def bar(x, y, w, h, col):
        put(x, y, w, h, bytes([col]) * w * h)

    def text(x, y, s, col):                             # (the original XORs them)
        for c in s:
            w, h, px = glyph(k, ord(c))
            for i, v in enumerate(px):
                scr[(y + i // w) * 320 + x + i % w] ^= col * v
            x += w

    def setup(w, h):                                    # USL_DialogSetup
        mw, mh, px = k.picture(0, True)
        for i, v in enumerate(px):
            if v != 255:
                scr[(48 + i // mw) * 320 + 72 + i % mw] = v      # (74, but the EGA only knows bytes)
        x, y = 74 + (160 - w) // 2, 48 + (102 - h) // 2
        bar(x, y, w + 1, h + 1, BG)
        for a in ((x - 1, y - 1, w + 3, 1), (x - 1, y + h + 1, w + 3, 1), (x - 1, y - 1, 1, h + 3), (x + w + 1, y - 1, 1, h + 3)):
            bar(*a, FG)
        return x, y
    bar(77, 55, 155, 1, FG)
    put(80, 48, *k.picture(pic))
    a, b, c = ('FOOT5', 'FOOT6', 'FOOT4') if typing else ('FOOT1', 'FOOT2', 'FOOT4' if card else 'FOOT3')
    text(78, 135, WORDS[a], FG)
    text(230 - width(WORDS[b]), 135, WORDS[b], FG)
    text(74 + (160 - width(WORDS[c])) // 2, 143, WORDS[c], FG)
    bar(77, 133, 155, 1, FG)
    for i, s in enumerate(items):
        y, on = y0 + 8 * i, i == lit
        off = card == 0 and i in (2, 5) and not game
        if card == 0 and i == 4 and game:
            s = WORDS['GAME']
        if card == 7 and not box:
            s = WORDS['BOXOFF']
        bar(75, y, 159, 8, BG)
        t = MARKS + on + (4 if off else 2 if card in (5, 6) and i != (sfx, mus)[card - 5] else 0)
        put(x0, y, 8, 8, k.planes(t8[32 * t:32 * t + 32], 1, 8, False))
        text(x0 + 8, y + 1, s, SEL if on and not off else FG)
    if card in (2, 3):
        for i, s in enumerate(names):
            y, on = y0 + 11 * i, i == lit
            col = FG if on else SEL
            for a in ((x0, y, 149, 1), (x0, y + 9, 149, 1), (x0, y, 1, 10), (x0 + 148, y, 1, 10)):
                bar(*a, col)
            bar(x0 + 1, y + 2, 146, 7, BG)
            if on and typing:
                text(x0 + 2, y + 2, typing[0], SEL)
                if typing[1]:
                    text(x0 + 1 + width(typing[0]), y + 2, '\x80', SEL)
            else:
                text(x0 + (2 if s else 60), y + 2, s or 'Empty', SEL if on else FG)
    if back:
        scr[:] = back
    if dialog:                                          # USL_CtlDialog
        w, h = max(map(width, dialog)) + 7, 7 * (2 + len(dialog))
        x, y = setup(w, h)
        text(x + (w - width(dialog[0])) // 2, y + 8, dialog[0], SEL)
        bar(x + 3, y + 21, w - 5, 1, FG)
        for i, s in enumerate(dialog[1:]):
            text(x + (w - width(s)) // 2, y + 23 + 7 * i, s, FG)
    if tell:                                            # USL_LoadSaveMessage
        w = max(map(width, tell)) + 6
        x, y = setup(w, 16)
        for i, s in enumerate(tell):
            text(x + (w - width(s)) // 2, y + 2 + 7 * i, s, FG)
    return bytes(scr)



def paddle_war(k, keen, comp, ball, keen_x, comp_x):
    """its picture: points, where the ball is (or None) and the paddles"""
    scr = bytearray(k.picture(WATCH)[2])

    def put(x, y, w, h, px, xor=0):
        for i, v in enumerate(px):
            if v != 255:
                at = (y + i // w) * 320 + x + i % w
                scr[at] = scr[at] ^ v if xor else v
    w, h, px = k.picture(PADDLEWAR)
    put(130, 48, w, h, px)
    for y in (60, 143):
        put(77, y, 155, 1, [FG] * 155)
    for x, s in ((80, 'KEEN:%d' % keen), (182, 'COMP:%d' % comp)):
        for c in s:
            w, h, px = glyph(k, ord(c))
            put(x, 52, w, h, [FG * v for v in px], 1)
            x += w
    for x, y, s in ([(*ball, BALL)] if ball else []) + [(comp_x, 66, PADDLE), (keen_x, 135, PADDLE)]:
        if s == PADDLE:
            put(x - 3, y, 16, 3, [BG] * 48)
        put(x, y, *k.sprite(s))
    return bytes(scr)


# ---- messages (US_CenterWindow): their words are in the program; pictures: the chunks before PICS
ORACLE, TALK1, TALK2, MAD, LINDSEY, COUNT5 = (n - ck.PICS[0] for n in (110, 111, 112, 113, 114, 115))
X_NAMES, X_ENTRY, X_JANITOR, X_TRY = 0x1F040, 0x1F1F0, (0x1F580, 0x1F5E0, 0x1F630, 0x1F650), (0x2F16F, 0x2F187, 0x2F191)
X_LINDSEY, X_THANKS, X_SAYS, X_SWIM, X_SUIT = (0x3094C, 0x30999), (0x309E3, 0x309FA), 0x30A25, 0x30A3D, 0x30A4B
X_KEEN, X_COUNCIL, X_OVER, X_PAUSED = 0x30A71, (0x30C17, 0x30BB3), 0x2F0BE, 0x2F47C


def words(k, at, n=1):
    """n strings that follow each other (some of them padded with zeros) in the program"""
    out = []
    while len(out) < n:
        end = k.exe.index(0, at)
        if end > at:
            out.append(k.exe[at:end].decode('ascii'))
        at = end + 1
    return out


class Window:
    """a window of w x h tiles in the middle of the screen, with its border: x, y, w, h, px (None: see-through)"""
    def __init__(self, k, w, h):
        self.k, self.w, self.h = k, w * 8 + 16, h * 8 + 16
        self.x, self.y = (40 - w) // 2 * 8 - 8, (25 - h) // 2 * 8 - 8
        self.px = bytearray(b'\x0f' * self.w * self.h)
        self.left, self.wide, self.top = 8, w * 8, 8            # where the words go, like us_windowX, us_windowW, us_printY
        t = k.chunk(ck.TILES8M[0])
        for ty in range(h + 2):
            for tx in range(w + 2):
                n = 3 * (ty > 0) + 3 * (ty > h) + (tx > 0) + (tx > w)
                if n != 4:
                    self.put(tx * 8, ty * 8, 8, 8, k.planes(t[40 * n:40 * n + 40], 1, 8, True))

    def put(self, x, y, w, h, px):
        for i in range(h):
            self.px[(y + i) * self.w + x:(y + i) * self.w + x + w] = px[i * w:i * w + w]

    def picture(self, n, x, y=8):
        """x < 0: from the right"""
        w, h, px = self.k.picture(n)
        self.put(x if x >= 0 else self.w - 8 + x, y, w, h, px)

    def text(self, s):
        """US_CPrint, with the main font"""
        font = self.k.chunk(3)
        high, = struct.unpack_from('<H', font)
        for line in s.split('\n')[:None if s[-1] != '\n' else -1]:
            x = self.left + (self.wide - sum(font[514 + ord(c)] for c in line)) // 2
            for c in line:
                at, w = struct.unpack_from('<H', font, 2 + 2 * ord(c))[0], font[514 + ord(c)]
                for i in range(high):
                    for j in range(w):
                        if font[at + i * ((w + 7) // 8) + j // 8] & 128 >> j % 8:
                            self.px[(self.top + i) * self.w + x + j] ^= 15
                x += w
            self.top += high
        return self


def windows(k):
    """{name: Window}: what message.inc shows"""
    out, high = {}, struct.unpack_from('<H', k.chunk(3))[0]

    def talk(name, who, *text):
        v = out[name] = Window(k, 26, 8)
        v.wide -= 48
        if who == TALK1:
            v.picture(who, -48)
            v.top += 12
        else:
            v.picture(who, 8)
            v.left += 48
            v.top += 6
        for s in text:
            v.text(s)
        return v
    for i, s in enumerate(words(k, X_ENTRY, 19)):
        v = out['enter%d' % i] = Window(k, 26, 8)
        v.picture(COUNT5, 8)
        v.left, v.wide, v.top = 56, v.wide - 48, 8 + (64 - high * (s.count('\n') + 1)) // 2 - 4
        v.text(s)
    for i, s in enumerate(words(k, X_NAMES, 19)):
        if i:
            v = out['again%d' % i] = Window(k, 20, 8)
            v.top += 3
            v.text(words(k, X_TRY[0])[0])
            y = v.top + 22
            v.top += 4 * (s.count('\n') == 0)
            v.text(s)
            v.top = y + 2
            v.text(words(k, X_TRY[1])[0])
            v.top += 4
            v.choices = y, v.top - 2
            v.text(words(k, X_TRY[2])[0])
    v = out['over'] = Window(k, 16, 3)
    v.top += (24 - high) // 2
    v.text(words(k, X_OVER)[0])
    for i in (0, 1):
        talk('lindsey%d' % i, LINDSEY, words(k, X_SAYS)[0], words(k, X_LINDSEY[i])[0])
        talk('thanks%d' % i, TALK1, words(k, X_THANKS[i])[0])
    for i in range(4):
        talk('janitor%d' % i, TALK1 if i == 2 else ORACLE, words(k, X_JANITOR[i])[0])
    talk('janitor4', TALK1).picture(MAD, -40, 32)
    talk('swim', TALK1).top -= 6
    out['swim'].text(words(k, X_SWIM)[0])
    talk('suit', TALK1, words(k, X_SUIT)[0])
    for i in (0, 1):
        talk('council%d' % i, ORACLE, words(k, X_COUNCIL[i])[0])
    for i, s in enumerate(words(k, X_KEEN, 8)):
        talk('keen%d' % i, TALK1, s)
    v = out['paused'] = Window(k, 8, 3)
    v.top += (24 - high) // 2
    v.text(words(k, X_PAUSED)[0])
    return out


KINDS = ((26, 8), (20, 8), (16, 3))                 # windows, then: Keen looking up, the countdown


def message_pictures(k):
    """{name: (pixels, kind)}, in the order of their numbers"""
    out = {nm: (bytes(v.px), KINDS.index((v.w // 8 - 2, v.h // 8 - 2))) for nm, v in windows(k).items() if nm != 'paused'}
    out['talk2'] = k.picture(TALK2)[2], 3
    out['count'] = b''.join(k.picture(COUNT5 + 1 + i)[2] for i in range(5)), 4
    out['paused'] = bytes(windows(k)['paused'].px), 5
    return out


def write_windows(k, out_dir):
    pics, again = message_pictures(k), {v.choices for nm, v in windows(k).items() if nm[:5] == 'again'}
    (y1, y2), = again
    at = [((40 - w) // 2 * 8 - 8, (25 - h) // 2 * 8 - 8, w * 8 + 16, h * 8 + 16) for w, h in KINDS] + [(216, 64, 48, 64), (0, 0, 24, 120), (120, 80, 80, 40)]
    out = ['; generated by mkimage.py']
    for i, nm in enumerate(pics):
        if not nm[-1].isdigit() or nm in ('enter0', 'again1', 'lindsey0', 'thanks0', 'janitor0', 'council0', 'keen0', 'talk2'):
            out.append('W_%s = %d' % (nm.upper().rstrip('01') , i))
    out += ['AGAIN1 = %d' % y1, 'AGAIN2 = %d' % (y2 - y1), 'AGAINW = %d' % (20 * 8 + 16 - 23),
            'hp_a    dta P_TOPIC0,P_TOPIC1,P_TOPIC2,P_TOPIC3,P_TOPIC4,P_ENDING', 'w_kind dta ' + ','.join(str(x) for _, x in pics.values())]
    for nm, v in (('al', [(y * 320 + x) % 256 for x, y, w, h in at]), ('ah', [(y * 320 + x) // 256 for x, y, w, h in at]), ('w', [w for *_, w, h in at]), ('h', [h for *_, h in at]),
                  ('pg', [-(-w * h // 256) for *_, w, h in at])):
        out.append('wk_%-5s dta %s' % (nm, ','.join(map(str, v))))
    open(os.path.join(out_dir, 'windows.inc'), 'w').write('\n'.join(out) + '\n')


def titles(k):
    """the pictures of menu.inc: the title, the watch, the sheet"""
    return [cut(p) for p in (bytes(v or BLACK for v in k.picture(TITLE)[2]), bytes(v or BLACK for v in k.picture(WATCH)[2]), sheet(k)[0])]


def lz(d):
    """packed bytes, see src/unlz.inc"""
    d = bytes(d)
    out, lit, last, prev = bytearray(), bytearray(), {}, [-1] * len(d)
    i, n = 0, len(d)

    def seen(i):
        if i + 3 <= n:
            prev[i], last[d[i:i + 3]] = last.get(d[i:i + 3], -1), i

    def find(i):
        """(bytes saved, length, distance) of the best copy"""
        best, j, tries = (0, 0, 0), last.get(d[i:i + 3], -1), 48
        while j >= 0 and tries:
            far = i - j > 256
            m, most = 3, min(n - i, 66 if far else 65)
            while m < most and d[i + m] == d[j + m]:
                m += 1
            best = max(best, (m - 2 - far, m, i - j), key=lambda b: b[0])
            if m == most:
                break
            j, tries = prev[j], tries - 1
        return best

    def flush():
        for q in range(0, len(lit), 128):
            out.append(len(lit[q:q + 128]) - 1)
            out.extend(lit[q:q + 128])
        lit.clear()
    while i < n:
        gain, m, far = find(i)
        seen(i)
        if not gain or i + 1 < n and find(i + 1)[0] > gain + 1:
            lit.append(d[i])
            i += 1
            continue
        flush()
        out += bytes((126 + m, far - 1)) if far <= 256 else bytes((189 + m, far - 1 & 255, far - 1 >> 8))
        for q in range(i + 1, i + m):
            seen(q)
        i += m
    flush()
    return bytes(out)


def frames(t, nxt):
    """tile t and the tiles it turns into"""
    out = [t]
    while nxt[out[-1]] and out[-1] + nxt[out[-1]] not in out:
        out.append(out[-1] + nxt[out[-1]])
    return out


def used(k, lv):
    """(background tiles, foreground tiles) the level can show"""
    return ({x for t in set(lv.back) for x in frames(t, k.back_next)}, {x for t in set(lv.fore) for x in frames(t, k.fore_next)})


def timers(k, lv):
    """RF_MarkTileGraphics: (the animated tiles [(plane, tile)], the cells' timers + 1)"""
    out, cells = [], [0] * len(lv.back)
    for p, plane, nxt, time in ((0, lv.back, k.back_next, k.back_time), (1, lv.fore, k.fore_next, k.fore_time)):
        for i, t in enumerate(plane):
            if nxt[t] and time[t]:
                if (p, t) not in out:
                    out.append((p, t))
                cells[i] = out.index((p, t)) + 1
    return out, cells


def turns(k, lv):
    """{foreground tile: what it turns into} for gem holders, gem doors, switches and bridges"""
    out = {}

    def chain(t):
        while k.fore_next[t] and t not in out:
            out[t] = t + k.fore_next[t]
            t = out[t]
    for i, t in enumerate(lv.fore):
        m, to = k.misc[t] & 127, (lv.info[i] & 255) * lv.w + (lv.info[i] >> 8)
        if 7 <= m <= 10:
            chain(t)
            assert k.fore_next[t] == 18
            n = 1
            while lv.fore[to + n * lv.w] == lv.fore[to]:
                n += 1
            for j in range(n + 2):
                u = lv.fore[to + j * lv.w]
                chain(u)
                assert [k.fore_next[u + q] for q in range(3)] == [1, 1, 1], 'a door that does not open'
        if m in (5, 6, 15):
            chain(t)
        if m == 15:
            for p in (to, to + lv.w - 1):
                while k.fore_next[lv.fore[p]]:
                    chain(lv.fore[p])
                    p += 1
    return out


def below(lv, plane):
    """the plane and two more rows like its last one: the camera can get that far (Crystalus)"""
    return list(plane) + list(plane[-lv.w:]) * 2


def level(k, lv, pages, own, vp):
    """([the level's parts], number of background tiles, of foreground tiles); pages(kind, tile) = its place in S,
    own = (tables at TAB8, in PAGES, tables and code at LVT, pixels of its sprites, its song),
    vp = the song's VRAM page"""
    size = lv.w * (lv.h + 2)
    ub, uf = used(k, lv)
    bg = {t: i for i, t in enumerate(sorted(ub))}
    fg = {t: i for i, t in enumerate([0] + sorted(uf - {0}))}
    assert len(bg) <= 512 and len(fg) <= 512 and size <= 0x4000
    h = bytearray(HDR_PAGES * 256)
    struct.pack_into('<2B2H', h, 0, lv.w, lv.h, len(bg), len(fg))
    for i, v in enumerate(lv.info):
        if v in (1, 2):
            h[6], h[7], h[8] = i % lv.w, i // lv.w, 1 if v == 1 else 255
        if v == 42:                                 # in the wetsuit
            h[6], h[7], h[8], h[26] = i % lv.w, i // lv.w, 1, 1
        if v == 3:                                  # the map
            h[6], h[7], h[26] = i % lv.w, i // lv.w, 2
    # RF_SetScrollBlock: the two-tile border first, then the map's own (25 a row, 26 a column)
    vb = [1, lv.w - 2] + [i % lv.w for i, v in enumerate(lv.info) if v == 26]
    hb = [1, lv.h - 2] + [i // lv.w for i, v in enumerate(lv.info) if v == 25]
    assert len(vb) <= 6 and len(hb) <= 6
    plane = -(-size // 256)
    h[9] = plane
    struct.pack_into('<H', h, 10, size)
    h[12], h[19] = len(vb), len(hb)
    h[13:13 + len(vb)], h[20:20 + len(hb)] = bytes(vb), bytes(hb)
    tab = bytearray(TAB_PAGES * 256)
    for d, base, kind in ((bg, 0, 'b'), (fg, 1536, 'f')):
        for t, i in d.items():
            p = pages(kind, t) if kind == 'b' or t else 0
            tab[base + i], tab[base + 512 + i], tab[base + 1024 + i] = p >> 8 & 255, p >> 16, p & 255
    for t, i in fg.items():
        op = t and 255 not in (k.tile16m(t) or b'\xff')
        for j, v in enumerate((k.top[t], k.right[t], k.bottom[t], k.left[t], k.misc[t], bool(op) + 2 * bool(k.fore_next[t] and k.fore_time[t]))):
            h[(1 + 2 * j) * 256 + i] = v
    tm, cells = timers(k, lv)
    fr = []
    for p, t in tm:
        fr += [(p, x) for x in frames(t, (k.back_next, k.fore_next)[p]) if (p, x) not in fr]
    assert len(tm) < 64 and len(fr) <= 128
    h[27] = len(tm)
    an = bytearray(ANI_PAGES * 256)
    for i, (p, t) in enumerate(fr):
        n = (bg, fg)[p][t]
        an[i], an[128 + i], an[256 + i] = n & 255, n >> 8, (k.back_time, k.fore_time)[p][t]
        an[384 + i] = fr.index((p, t + (k.back_next, k.fore_next)[p][t]))
    for i, (p, t) in enumerate(tm):
        an[512 + i], an[576 + i] = fr.index((p, t)), p
    for t, i in bg.items():
        an[768 + i] = bool(k.back_next[t] and k.back_time[t])
    bl, fl, cells = ([bg[t] for t in below(lv, lv.back)], [fg[t] for t in below(lv, lv.fore)], below(lv, cells))
    places, tn = [(i % lv.w, i // lv.w, v) for i, v in enumerate(lv.info) if v], turns(k, lv)
    assert len(places) <= INF_MAX - 8 and len(tn) <= CHG_MAX        # (switches may add places)
    h[28], h[29] = len(places), len(tn)
    inf = bytearray(INF_PAGES * 256)
    for i, (x, y, v) in enumerate(places):
        inf[i], inf[INF_MAX + i], inf[2 * INF_MAX + i], inf[3 * INF_MAX + i] = x, y, v & 255, v >> 8
    for i, (t, u) in enumerate(tn.items()):
        for j, v in enumerate((fg[t] & 255, fg[t] >> 8, fg[u] & 255, fg[u] >> 8)):
            inf[4 * INF_MAX + j * CHG_MAX + i] = v
    pad = bytes(plane * 256 - size)
    planes = ([v & 255 for v in bl], [v & 255 for v in fl], [(x >> 8) | (y >> 8) << 1 | c << 2 for x, y, c in zip(bl, fl, cells)])
    own = [b + bytes(-len(b) % 256) for b in own]
    assert len(own[0]) == TAB8_PAGES * 256 and len(own[1]) == len(PAGES) * 256
    h[30], h[31], h[34] = len(own[2]) // 256, len(own[3]) // 256, len(own[4]) // 256
    struct.pack_into('<H2B', h, 35, vp, 0x90 | vp & 15, 0x80 | vp >> 4)
    struct.pack_into('<H', h, 32, (VR_TILES >> 8) + len(bg) + len(fg))
    return ([bytes(h), bytes(an), bytes(inf), bytes(tab), own[0]] + [own[1][i:i + 256] for i in range(0, len(own[1]), 256)] + [own[2]] + [own[3][i:i + 0x4000] for i in range(0, len(own[3]), 0x4000)] + [own[4]] +
            [bytes(v) + pad for v in planes]), len(bg), len(fg)


def assets(src):
    """everything write_incs and pack need"""
    k = ck.Keen(src)
    act = actions(k)
    nums = sorted({s for a in act[:NKEEN] for s in a[:2] if s is not None} |
                  {s + i - ck.SPRITES[0] for s in ITEM for i in (0, 1)} | {s - ck.SPRITES[0] for s in TAKEN} | {BOX})
    data, tab = sprites(k, nums, scorebox(k))
    at = (VR_END - len(data)) & ~0xFFF
    assert at + len(data) <= HS_VP * 256
    data += bytes(HS_VP * 256 - at - len(data)) + score_table(k)
    a = dict(k=k, act=act, nums=nums, spr=data, tab=tab, vr_spr=(VR_END - len(data)) & ~0xFFF)      # (so that the score box is in one bank)
    a['lv'] = {n: extras(a, k.level(n)) for n in levels(k)}
    au = sound.Audio(ck.read_keen4(src), k.exe)
    for _ in range(2):                                          # (where it is depends on how long it is)
        snd, pri, wonder = sound.block(au, a.get('snd_vp', 0) * 256)
        pg = -(-len(snd) // 256)
        a.update(snd=snd + bytes(pg * 256 - len(snd)), pri=pri, snd_vp=(a['vr_spr'] - MAP_SAVE) // 256 - MSG_PAGES - pg)
    a['wonder'] = a['snd_vp'] * 256 + wonder
    a['story'] = story.parts(k, sound.song(au, sound.level_songs(k.exe)[story.SONG_LEVEL]))
    assert story.SONG + len(a['story'][3]) <= a['snd_vp'] * 256
    a['songs'] = [sound.song(au, n) for n in sound.level_songs(k.exe)]
    return a


def extras(a, lv):
    """what a level adds to Keen's tables: dict(who = its creatures, acts, nums = its actions and sprites,
    Keen's first; spr, tab = pixels and entries of its own sprites, at = their place in VRAM)"""
    k, who = a['k'], cr.who(lv.info)
    names = [x[0] for x in ACTIONS]
    acts = list(range(NKEEN)) + [names.index(x[0]) for c in who for x in cr.CREATURES[c][1]]
    own = {s for i in acts[NKEEN:] for s in a['act'][i][:2] if s is not None}
    if 'plat' in who:
        own |= {s - ck.SPRITES[0] for s in cr.FLAMES}
    if 'mapkeen' in who:
        own |= set(range(min(cr.MWALKS) - ck.SPRITES[0], max(cr.MSWIMS) + 2 - ck.SPRITES[0]))
    if set(who) & set(cr.STARAT):
        own |= {s - ck.SPRITES[0] for s in cr.STARS}
    own = sorted(own - set(a['nums']))
    data, tab = sprites(k, own)
    nums = a['nums'] + own
    assert len(acts) < 255 and len(nums) < 225
    return dict(who=who, acts=acts, nums=nums, spr=data, tab=tab, at=VR_TILES + 256 * sum(map(len, used(k, lv))) + 256 * (0 not in used(k, lv)[1]))


S_LOW = ('xll', 'xlh', 'xhl', 'xhh', 'yll', 'ylh', 'yhl', 'yhh')         # the sprites' tables: at TAB8 (hitboxes) ...
S_TAB = ('oxl', 'oxh', 'oyl', 'oyh', 'a0', 'a1', 'a2')              # ... and at LVT, then the actions'
A_TAB = ('left', 'right', 'type', 'prot', 'stick', 'timer', 'velx', 'vely', 'next', 'think', 'draw')
PAGES = (('s_h', 0x0800), ('s_flip', 0xBF00), ('a_col', 0xA000), ('s_w', 0xBA00))          # four in pages of their own


def rules(acts):
    """the names in the three jump tables of a level with these actions: 0 is none, touch rule 1 lethal"""
    f = lambda v, *first: list(first) + sorted(set(v) - set(first))
    return (f((ACTIONS[g][1] for g in acts), 'none'), f((ACTIONS[g][2] for g in acts), 'none'),
            f((TOUCH.get(ACTIONS[g][0], 'none') for g in acts), 'none', 'lethal'))


def write_levels(a, out_dir):
    """levels.inc: for each level its tables, its jump tables and the code its creatures need"""
    out, lvs = ['; generated by mkimage.py'], a['lv']
    ns, na = max(len(v['nums']) for v in lvs.values()), max(len(v['acts']) for v in lvs.values())
    nr = [max(map(len, c)) for c in zip(*(rules(v['acts']) for v in lvs.values()))]
    dta = lambda vals, n: ['        dta ' + ','.join(str(v & 255) for v in (list(vals) + [0] * (n - len(vals)))[i:i + 64]) for i in range(0, n, 64)]
    eq = ['NS = %d' % ns, 'NA = %d' % na, 'JT_THINK = LVT+%d*NS+%d*NA' % (len(S_TAB), len(A_TAB)),
          'JT_DRAW = JT_THINK+%d' % (2 * nr[0]), 'JT_COL = JT_DRAW+%d' % (2 * nr[1]), 'LVCODE = JT_COL+%d' % (2 * nr[2])]
    eq += ['s_%s = TAB8+%d*NS' % (f, i) for i, f in enumerate(S_LOW)] + ['s_%s = LVT+%d*NS' % (f, i) for i, f in enumerate(S_TAB)]
    eq += ['a_%s = LVT+%d*NS+%d*NA' % (f, len(S_TAB), i) for i, f in enumerate(A_TAB)]
    eq += ['%s = $%04X' % p for p in PAGES] + ['CJ_LETHAL = 1']
    eq += ['K_%s = %d' % (s, i) for i, s in enumerate(cr.KINDS)] + ['W_%s = %d' % (s, i + 1) for i, s in enumerate(cr.STARAT)]
    for j, f in ((0, 'st_x'), (1, 'st_y')):
        vals = [(0, 0)] + list(cr.STARAT.values())
        eq += ['%sl     dta ' % f + ','.join(str(v[j] & 255) for v in vals), '%sh     dta ' % f + ','.join(str(v[j] >> 8 & 255) for v in vals)]
    for n, v in lvs.items():
        R = rules(v['acts'])
        ix, ai = {s: i for i, s in enumerate(v['nums'])}, {g: i for i, g in enumerate(v['acts'])}
        ix[None], T = NONE, a['tab'] + v['tab']
        ad = [a['vr_spr'] + t['off'] for t in a['tab']] + [v['at'] + t['off'] for t in v['tab']]
        A = [a['act'][g] for g in v['acts']]
        cols = dict(a0=[x & 255 for x in ad], a1=[x >> 8 & 255 for x in ad], a2=[x >> 16 for x in ad])
        cols.update((f, [t[f] for t in T]) for f in ('w', 'h', 'flip'))
        for f in ('ox', 'oy', 'xl', 'yl', 'xh', 'yh'):
            cols[f + 'l'], cols[f + 'h'] = [t[f] & 255 for t in T], [t[f] >> 8 & 255 for t in T]
        out += ['        .local LV%02d' % n, '        org TAB8']
        for f in S_LOW:
            out += dta(cols[f], ns)
        one = dict(s_w=cols['w'], s_h=cols['h'], s_flip=cols['flip'], a_col=[2 * R[2].index(TOUCH.get(ACTIONS[g][0], 'none')) for g in v['acts']])
        for f, at in PAGES:
            out += ['        org $%04X' % at] + dta(one[f], 256)
        out += ['        org LVT']
        for f in S_TAB:
            out += dta(cols[f], ns)
        vals = [[ix[x[0]] for x in A], [ix[x[1]] for x in A]] + [[x[i] for x in A] for i in range(2, 8)]
        vals += [[NONE if x[8] is None else ai[x[8]] for x in A]]
        vals += [[2 * R[0].index(ACTIONS[g][1]) for g in v['acts']], [2 * R[1].index(ACTIONS[g][2]) for g in v['acts']]]
        for c in vals:
            out += dta(c, na)
        for p, names, n1 in zip('tdc', R, nr):
            out += ['        dta ' + ','.join('a(%s)' % ('0' if q == 'lethal' and not any(TOUCH.get(ACTIONS[g][0]) == q for g in v['acts']) else p + '_' + q)
                                              for q in names + ['none'] * (n1 - len(names)))]
        out += ['HAS_%s = %d' % (c, c in v['who']) for c in cr.CREATURES]
        out += ['A_%s = %d' % (ACTIONS[g][0], i) for i, g in enumerate(v['acts']) if g >= NKEEN]
        spr = lambda r: ix.get(r[0] - ck.SPRITES[0], NONE)
        out += ['        jmp spawnc', '        dta %d,%d,%s,%s' % (spr(cr.STARS), spr(cr.FLAMES), 'A_FPLAT0' if 'fallplat' in v['who'] else NONE, 'A_PLAT' if 'plat' in v['who'] else NONE) + ',%d' % (n == cr.JANITOR)]
        if 'mapkeen' in v['who']:
            lv = a['k'].level(n)
            m = lv.info.index(33)
            out += ['        jmp mapstart', '        jmp water', '        jmp mapspawn', 'MIR_X = %d' % (m % lv.w), 'MIR_Y = %d' % (m // lv.w), 'MS_STAND = %d' % ix[cr.MSTAND - ck.SPRITES[0]],
                    'ms_walk dta ' + ','.join(str(ix[x - ck.SPRITES[0]]) for x in cr.MWALKS), 'ms_swim dta ' + ','.join(str(ix[x - ck.SPRITES[0]]) for x in cr.MSWIMS),
                    'mi_col dta ' + ','.join(str(cr.MIRAGE.get(x[0], 0)) for x in cr.CREATURES['mirage'][1])]
            assert all(lv.back[(m // lv.w + y) * lv.w + m % lv.w + x] == lv.back[(60 + y) * lv.w + c + x] for c in cr.MIRAGE.values() for y in range(4) for x in range(6))
        ks = min(i for i, x in enumerate(a['k'].level(n).info) if x in (1, 2, 3, 42))
        out += ['KS_X = %d' % (ks % a['k'].level(n).w), 'KS_Y = %d' % (ks // a['k'].level(n).w)]
        if 'dart' in v['who']:
            g = cr.GUNS
            out += ['da_%s   dta ' % s + ','.join(str(f(x) & 255) for x in g) for s, f in (
                ('xl', lambda x: x[0]), ('xh', lambda x: x[0] >> 8), ('yl', lambda x: x[1]), ('yh', lambda x: x[1] >> 8), ('u2', lambda x: x[2]), ('ch', lambda x: ix[x[2] - ck.SPRITES[0]]))]
        rows = [(num, dif, c) for c in v['who'] if c not in cr.MAPONLY for num, dif in cr.CREATURES[c][0].items()]
        out += ['NSP = %d' % len(rows)]
        st = lambda c: cr.START[c]
        for nm, f in (('sp_num', lambda r: r[0]), ('sp_dif', lambda r: r[1]), ('sp_yl', lambda r: st(r[2])[0] & 255), ('sp_yh', lambda r: st(r[2])[0] >> 8 & 255),
                      ('sp_lay', lambda r: st(r[2])[1]), ('sp_act', lambda r: 'A_' + st(r[2])[2]), ('sp_knd', lambda r: 'K_' + cr.KIND.get(r[2], 'other')),
                      ('sp_rl', lambda r: '<n_' + r[2]), ('sp_rh', lambda r: '>n_' + r[2])):
            out += ['%s  dta ' % nm + ','.join(str(f(r)) for r in rows or [(0, 0, 'slug')]) if rows else nm]
        out += ["        icl '../src/creatures.inc'"] + ["        icl '../src/scores.inc'"] * (n == 19) + [ '        .if * > OBJ', "        .error 'level %d: too much code'" % n, '        .endif', '        .endl']
    open(os.path.join(out_dir, 'levels.inc'), 'w').write('\n'.join(out) + '\n')
    open(os.path.join(out_dir, 'tables.inc'), 'w').write('\n'.join(['; generated by mkimage.py'] + eq) + '\n')


def write_incs(a, out_dir):
    names = words(a['k'], X_NAMES, 19)
    ps, at = textpages.pages(a['k'], names)
    n = -(-len(a['songs'][ENDSONG]) // 256)
    v = a['snd_vp'] - n
    h = ['ENDPG = %d' % n, 'ENDVP = $%03X' % v, 'ENDHI = $%02X' % (0x90 | v & 15), 'ENDBK = $%02X' % (0x80 | v >> 4),
         'HFPG = %d' % ((textpages.TABLES - textpages.LETTERS) // 256 + 3), 'HLET = $%02X' % (textpages.LETTERS >> 8), 'HTAB = $%04X' % textpages.TABLES, 'ENDINGS = %d' % (at['menu'] - at['ending'])]
    h += ['SIGNS = %d' % textpages.font(a['k'], ps)[1][textpages.NOTHING]]
    h += ['P_%s = %d' % (nm.upper(), i) for nm, i in at.items()]
    col = lambda name, vals: '%-8s dta ' % name + ','.join(str(v & 255) for v in vals)
    out = ['; generated by mkimage.py', 'VR_SPR = $%06X' % a['vr_spr'], 'NUM_SPR = %d' % len(a['tab']),
           'HDRPG = %d' % HDR_PAGES, 'ANIPG = %d' % ANI_PAGES, 'INFPG = %d' % INF_PAGES, 'NONE = %d' % NONE, 'TABPG = %d' % TAB_PAGES, 'TAB8PG = %d' % TAB8_PAGES]
    out += ['MSGPG = %d' % MSG_PAGES, 'MSGVP = $%03X' % ((a['vr_spr'] - MAP_SAVE) // 256 - MSG_PAGES), 'TOCMSG = %d' % (16 + 4 * len(levels(a['k']))), 'TOCSAVE = %d' % TOC_SAVE, 'MENUPG = %d' % MENU_PAGES, 'SLOTS = %d' % SLOTS, 'SLOTPG = %d' % SLOT_PAGES, 'TOCDEMO = %d' % TOC_DEMO, 'NDEMO = %d' % NDEMO, 'BOXPG = %d' % (BOXW * BOXH // 256), 'DEMOPG = %d' % (-(-(HS_BASE - 0x4000 + len(score_font(a['k']))) // 256)),
            'HFONT = $%04X' % HS_BASE, 'HGLYPHS = %d' % (len(HS_CHARS) + 1), 'HDIG = %d' % HS_CHARS.index(0x81), 'HSCUR = %d' % HS_CHARS.index(0x80), 'HTILE = %d' % len(HS_CHARS)]
    v, pg = story.SONG >> 8, [-(-len(p) // 256) for p in a['story']]
    out += ['TOCSTORY = %d' % TOC_STORY, 'STORYAT = $%04X' % STORY, 'STORYPG = %d' % STORY_PAGES, 'SWPIC = $%03X' % (story.BACK >> 8), 'SWTXT = $%03X' % (story.MASTER >> 8),
            'SWLST = $%03X' % (story.VLIST >> 8), 'SWSNG = $%03X' % v, 'SWSNGHI = $%02X' % (0x90 | v & 15), 'SWSNGBK = $%02X' % (0x80 | v >> 4), 'SWEND = %d' % (len(story.strip(a['k'])) + 400)]
    out += ['SWLINES = %d' % story.SLOTS, 'SWJOIN = $%05X' % (story.COLS + len(a['story'][0]) - 22 * 21)]
    out += ['SW%sPG = %d' % x for x in zip(('COL', 'TXT', 'TX2', 'SNG', 'PIC', 'TAB'), pg)]
    out += h
    w, v = a['wonder'], a['snd_vp']
    out += ['SNDPG = %d' % (len(a['snd']) // 256), 'SNDVP = $%03X' % v, 'SNDHI = $%02X' % (0x90 | v & 15), 'SNDBK = $%02X' % (0x80 | v >> 4)]
    out += ['WONDLO = $%02X' % (w & 255), 'WONDHI = $%02X' % (0x90 | w >> 8 & 15), 'WONDBK = $%02X' % (0x80 | w >> 12)]
    out += ['SN_%s = %d' % (s, i) for i, s in enumerate(sound.NAMES)]
    out += ['fade = TOC+%d' % TOC_SND, 's_pri = fade+%d' % len(sound.FADE), 'it_snd = s_pri+%d' % sound.NSOUND]
    out += ['S_BOX = %d' % a['nums'].index(BOX), 'BOXW = %d' % BOXW, 'BOXH = %d' % BOXH]
    at = [0x9000 + y * BOXW + x for x, y in DIGITS]
    out += [col('sb_dl', [v & 255 for v in at]), col('sb_dh', [v >> 8 for v in at])]
    for i, (nm, *_ ) in enumerate(ACTIONS[:NKEEN]):
        out.append('A_%s = %d' % (nm, i))
    ix = {s: i for i, s in enumerate(a['nums'])}
    it, tk, sp = ([ix[s - ck.SPRITES[0]] for s in v] for v in (ITEM, TAKEN, [SPLASH]))
    assert all(ix[s + 1 - ck.SPRITES[0]] == i + 1 for s, i in zip(ITEM, it))
    assert all(a['k'].sprites[s - ck.SPRITES[0]][4:] == a['k'].sprites[s + 1 - ck.SPRITES[0]][4:] for s in ITEM)
    out += [col('it_spr', it), col('it_taken', tk), col('it_pts', [int(str(p), 16) for p in POINTS]), 'SPLASH = %d' % sp[0]]
    r = rndtab(a['k'])
    out += [col('rnd_tab', r[:128]), col('', r[128:])]
    pal = 'ega_pal dta ' + ','.join('$%02X' % v for c in ck.EGA_PALETTE + [(0, 0, 0)] for v in c)
    open(os.path.join(out_dir, 'palette.inc'), 'w').write(out[0] + '\n' + pal + '\n')
    open(os.path.join(out_dir, 'sprites.inc'), 'w').write('\n'.join(out) + '\n')
    write_levels(a, out_dir)
    write_windows(a['k'], out_dir)
    ds = [demo(a['k'], i) for i in range(NDEMO)]
    inc = ['; generated by mkimage.py'] + [col(nm, v) for nm, v in (('d_len', [len(d) for _, d in ds]),)]
    inc += ['d_lo    dta ' + ','.join('<d_%d' % i for i in range(4)) + ',<LV19.hsc_rec', 'd_hi    dta ' + ','.join('>d_%d' % i for i in range(4)) + ',>LV19.hsc_rec']
    open(os.path.join(out_dir, 'demo5.inc'), 'w').write('\n'.join([inc[0]] + [col('hsc_rec' if not j else '', ds[4][1][j:j + 32]) for j in range(0, len(ds[4][1]), 32)]) + '\n')
    for i, (_, d) in enumerate(ds[:4]):
        inc += [col('d_%d' % i if not j else '', d[j:j + 32]) for j in range(0, len(d), 32)]
    open(os.path.join(out_dir, 'demolev.inc'), 'w').write(inc[0] + '\n' + col('dm_lev', [n for n, _ in ds]) + '\n')
    open(os.path.join(out_dir, 'demos.inc'), 'w').write('\n'.join(inc) + '\n')
    open(os.path.join(out_dir, 'menutab.inc'), 'w').write('\n'.join(sheet(a['k'])[1]) + '\n')


def levels(k):
    """the map, the levels he can get to from there, and the room with the high scores (20 is another room of the title)"""
    return list(range(20))


def segments(path):
    """[(address, bytes)] of an assembled file"""
    d, i, out = open(path, 'rb').read(), 0, []
    while i < len(d):
        s, e = struct.unpack_from('<HH', d, i)
        if s == 0xFFFF:
            i += 2
            continue
        i += 4
        out.append((s, d[i:i + e - s + 1]))
        i += e - s + 1
    return out


def xex_image(segs, org):
    """their bytes from org on, gaps filled with 0"""
    img = bytearray()
    for s, b in segs:
        assert s >= org + len(img)
        img += bytes(s - org - len(img)) + b
    return bytes(img)


def split(segs):
    """(the program's parts, the code of the title and of the story, of the messages, (what is behind a level's places, demo.inc), for each level its parts at TAB8, in PAGES and at LVT)"""
    at = [i for i, (s, _) in enumerate(segs) if s == TAB8] + [len(segs)]
    message, loader, stub, dem = (s for _, s in segs[at[0] - 4:at[0]])
    return segs[:at[0] - 6], (segs[at[0] - 5][1], segs[at[0] - 6][1]), message + bytes((MSG_PAGES - 2) * 256 - len(message)) + loader, (stub, dem), [(segs[i][1], b''.join(s[1] for s in segs[i + 1:i + 1 + len(PAGES)]), xex_image(segs[i + 1 + len(PAGES):j], segs[i + 1 + len(PAGES)][0]))
                                                   for i, j in zip(at, at[1:])]


def storage(a, prog, title, message, dem, own):
    """(the 256-byte pages, [(level, bytes of VRAM left)])"""
    k, pages, info = a['k'], [b''], []
    title, tale = title

    def add(b):
        p = len(pages)
        b = bytes(b) + bytes(-len(b) % 256)
        pages.extend(b[i:i + 256] for i in range(0, len(b), 256))
        return p, len(b) // 256
    nums = levels(k)
    toc = bytearray(256)
    toc[0:4] = b'K4VB'
    struct.pack_into('<HBB', toc, 4, *add(prog), len(nums))
    struct.pack_into('<HH', toc, 8, *add(a['spr']))
    data, at, title = bytearray(), [], bytearray(title)              # the menu: its pictures (their places: mdir), its code
    for pic in titles(k):
        at.append(len(pages) * 256 + len(data))
        data += b''.join(map(lz, pic))
    add(data)
    title[3:12] = bytes([v >> 8 & 255 for v in at] + [v >> 16 for v in at] + [v & 255 for v in at])
    title += bytes(-len(title) % 256)
    assert len(title) <= MENU_PAGES * 256
    struct.pack_into('<HB', toc, 12, add(lz(title))[0], len(title) // 256)
    store, data, message = {}, bytearray(), bytearray(message)
    for i, (px, _) in enumerate(message_pictures(k).values()):       # (their places: wdir in message.inc)
        message[3 + i + 128] = len(data) % 256
        store[i] = len(data)
        data += b''.join(map(lz, cut(bytes(0 if p == 255 else p or BLACK for p in px))))
    assert len(store) <= 62
    store[62] = len(data) + -len(data) % 256                        # the song of the ending, the help's pages
    data += bytes(-len(data) % 256) + a['songs'][ENDSONG]
    blk, store[63], _ = textpages.block(k, (len(pages) * 256 + len(data)), lz, words(k, X_NAMES, 19))
    data += blk
    store[63] -= len(pages) * 256
    first, _ = add(data)
    for i, at in store.items():
        message[3 + i + 128] = at % 256
        message[3 + i], message[3 + i + 64] = (first + at // 256) % 256, (first + at // 256) // 256
    assert len(message) <= MSG_PAGES * 256
    struct.pack_into('<H', toc, 16 + 4 * len(nums), add(lz(message + bytes(MSG_PAGES * 256 - len(message))))[0])
    struct.pack_into('<H', toc, TOC_DEMO, add(b''.join(map(lz, (dem[1] + bytes(DEMO_PAGES * 256 - len(dem[1])) + demo_sign(k) + score_font(k),))))[0])
    struct.pack_into('<H', toc, TOC_STORY, add(b''.join(lz(p) for part in (tale + bytes(STORY_PAGES * 256 - len(tale)), *a['story']) for p in cut(part)))[0])
    lvs = [k.level(i) for i in nums]
    struct.pack_into('<H', toc, 18 + 4 * len(nums), add(a['snd'])[0])
    store, data = {('f', 0): 0}, bytearray()
    for kind, n, get in (('b', 0, k.tile16), ('f', 1, k.tile16m)):
        for t in sorted({t for lv in lvs for t in used(k, lv)[n]} - ({0} if n else set())):
            px = get(t) or (b'\xff' if n else b'\0') * 256
            store[kind, t] = len(pages) * 256 + len(data)
            data += lz(0 if p == 255 else p or BLACK for p in px)
    add(data)
    for j, lv in enumerate(lvs):
        parts, nb, nf = level(k, lv, lambda kind, t: store[kind, t], own[j] + (a['lv'][lv.n]['spr'], a['songs'][j]), a['snd_vp'] + -len(a['songs'][j]) // 256)
        top = VR_TILES + (nb + nf) * 256
        assert top == a['lv'][lv.n]['at'] or not a['lv'][lv.n]['spr']
        top += -(-len(a['lv'][lv.n]['spr']) // 256) * 256
        room = (a['snd_vp'] + -len(a['songs'][j]) // 256) * 256 - top
        assert room >= 0, 'level %d: too much for VRAM' % lv.n
        parts[2] = parts[2][:896] + dem[0] + bytes(128 - len(dem[0]))
        first, _ = add(b''.join(lz(p) for p in parts))
        struct.pack_into('<HBB', toc, 16 + 4 * j, first, 0, lv.n)
        info.append((lv.n, room))
    add(bytes(1))                                           # (the unpacker may read one page too far)
    assert len(pages) < 0x4000
    t = bytes(sound.FADE) + bytes(a['pri']) + bytes(ITEMSND)
    assert not any(toc[TOC_SND:]) and TOC_SND + len(t) <= 256
    toc[TOC_SND:TOC_SND + len(t)] = t
    ident = zlib.crc32(b''.join(pages)) & 0xFFFF                     # a saved game only fits the program that saved it
    struct.pack_into('<HH', toc, TOC_SAVE, ident, len(pages))
    pages[0] = bytes(toc)
    return pages, info


def atr(body):
    par = len(body) // 16
    return struct.pack('<HHHBBBB', 0x296, par & 0xFFFF, 256, par >> 16, 0, 0, 0) + bytes(6) + body


def save_area():
    """for saved games: the directory, SLOTS * SLOT_PAGES pages and one that may be read too far"""
    return (SAVE_MAGIC + bytes(252) + bytes(256 * (SLOTS * SLOT_PAGES + 1)))


def pack(a, out):
    prog, title, message, dem, own = split(segments(os.path.join(out, 'keen.bin')))
    prog = xex_image(prog, 0x0900)
    boot, cart = (xex_image(segments(os.path.join(out, f)), o) for f, o in (('boot.bin', 0x0700), ('cart.bin', 0xA000)))
    assert len(own) == len(a['lv'])
    assert len(boot) <= 384 and len(cart) == 0x2000
    pages, info = storage(a, prog, title, message, dem, own)
    s = b''.join(pages)
    body = boot + bytes(384 - len(boot)) + s
    area, name = save_area(), os.path.join(out, 'KEEN4.ATR')
    if os.path.exists(name):                                # the same game again: what was saved on its disk stays
        old = open(name, 'rb').read()[16:]
        if old[:len(body)] == body and len(old) == len(body) + len(area):
            area = old[len(body):]
    open(name, 'wb').write(atr(body + area))
    name = os.path.join(out, 'KEEN4-SAVE.ATR')              # for the cartridge; never written over
    if not os.path.exists(name):
        disk = b'\0\1\0\7\x77\xe4\x38\x60' + bytes(376) + save_area()       # (starting from it: BOOT ERROR)
        open(name, 'wb').write(atr(disk + bytes(384 + 717 * 256 - len(disk))))
    room = 126 * 0x2000
    assert len(s) <= room, 'too big for the cartridge: %d bytes over' % (len(s) - room)
    rom = cart + s + b'\xff' * (room - len(s)) + cart
    open(os.path.join(out, 'KEEN4.CAR'), 'wb').write(
        b'CART' + struct.pack('>III', 42, sum(rom) & 0xFFFFFFFF, 0) + rom)
    print('program %d bytes, %d pages, %d bytes of cartridge free' % (len(prog), len(pages), room - len(s)))
    for (n, left), (_, _, code) in zip(info, own):
        print('level %2d: %6d bytes of VRAM free, %5d bytes of tables and code' % (n, left, len(code)))


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ('inc', 'pack'):
        sys.exit(__doc__)
    a = assets(sys.argv[2])
    (write_incs if sys.argv[1] == 'inc' else pack)(a, sys.argv[3])


if __name__ == '__main__':
    main()
