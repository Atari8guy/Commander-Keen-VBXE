"""mkimage.py - build the Keen 1 VBXE disk and cartridge images from the
player's own Keen 1 v1.31 shareware files.

  python mkimage.py inc  <keen1 dir> <build dir>
      writes font.inc and sprites.inc for the assembler
  python mkimage.py pack <keen1 dir> <build dir>
      packs build/keen.bin (program), boot.bin and cart.bin with the game data
      into build/KEEN1.ATR and build/KEEN1.CAR

The storage image S is a sequence of 256-byte pages:
  page 0     table of contents (see TOC below)
  then       program (loaded to $0900), tiles, sprites, levels; all page aligned
ATR: sectors 1-3 = boot.bin (128 bytes each), page p = sector 4 + p (256 bytes).
CAR: AtariMax 1 MB (128 x 8K banks at $A000). Banks 0 and 127 hold the start-up
stub (whichever the cartridge starts in), page p = bank 1 + p/32.

Level blob (one per level, streamed to VRAM $07C000 when the level starts):
  +$000 header: width, height, tile count, Keen x, y, animated count,
        index of tile 143, 315, 434, 276; +10 index of tiles 155, 476-478,
        489-491 (the falling block); +17 info offset (world map); +32 index
        of the world map's done and teleporter tiles; +48.. the animated indices
  +$100/+$200 tile -> VRAM middle/high byte (frame 0)
  +$300 flags: bits 0-1 north wall, 2 east, 3 south, 4 west, 5 animated
  +$400 intile (signed)
  +$500.. VRAM middle byte for animation frames 0-3 (4 x 256)
  +$900.. VRAM high byte for animation frames 0-3
  +$D00/+$E00 tile number low/high
  +$F00 spawn list: type, x, y per entry (info plane values 1-10 and 255,
        rows then columns as LoadLevel scans), 0 ends it
  +$1000 map (one index per tile), plus 4 rows past the end like the original

TOC (page 0):
  +0  'K1VB'
  +4  program first page (word), +6 program pages (byte)
  +10 logic bank first page (word), +12 pages (byte): extended bank 0 at $4000
  +13 map bank first page (word), +15 pages (byte): extended bank 1 at $4000
  +8  number of VRAM blocks
  +16 VRAM blocks, 6 bytes each: first page (word), pages (word), VRAM page (word)
  +64 levels, 4 bytes each: first page (word), pages (byte), Keen level number
  +128 number of levels
  +132 world map: first page (word), pages (byte); its blob has the info plane
       after the map (value & $7F, bit 7 = blocks), offset in header +17
  +135 title map (LEVEL90), the same way
  +138 pic set 0 (page word, pages): bitmaps streamed to VR_PICS; +141 set 1 ...
  +160 first of 9 empty save pages, then the high score page (ATR: sector 4 + page)
"""
import os
import struct
import sys

import ck1data as ck
from ck1vbxe import tile_info, wall, map_words
from keenref import anim_tables

BLOCK_TILES = (155, 476, 477, 478, 489, 490, 491)   # BlockFall (level 16)
VR_TILES = 0x010000
VR_SPRITES = 0x03A000
VR_FONT = 0x006000              # the 256 8x8 characters, 64 bytes each (windows)
NUM_KEEN_SPRITES = 119          # every Keen 1 sprite (shots, enemies ...)
LEVELS = list(range(1, 17))
WORLDMAP = 80                   # LEVEL80.CK1, the world map
TITLEMAP = 90                   # LEVEL90.CK1, title screen backgrounds
VR_PICS = 0x074000              # bitmaps of the screen being shown (32K, streamed in)
PIC_SETS = [['TITLE'], ['FINALE1'], ['FINALE2']]  # (FINALE.CK1 in two halves)
VR_RPICS2 = 0x00E900            # WINDON, WINDOFF (after the sounds)
RES_PICS2 = ['WINDON', 'WINDOFF']
ENDINGMAP = 81                  # LEVEL81.CK1, space for the ending
#         # bitmaps streamed together into VR_PICS
VR_SOUNDS = 0x00D200            # SOUNDS.CK1 for POKEY: header + 16-bit divisors
VR_RPICS = 0x00A000             # small bitmaps kept in VRAM all the time (24K free)
RES_PICS = ['IDLOGO', 'HIGHSCOR', 'NAME', 'SCORE', 'PARTS', 'GAMEOVER']
SAVE_SLOTS = 9                  # then one page of high scores
MAP_TILES = (77, 78, 79, 80, 81, 325, 99, 338, 339, 340, 341, 342, 343, 344, 345)  # done marks, teleporters
PROG_ORG = 0x0900
FLASH_SAVE_BANK = 104          # CAR: banks 104-119 = flash sectors 13 and 14 (saves)
CAR_TYPE = 42                 # Atarimax 1 MB flash cartridge


def text_lines(raw, width=38, maxlines=200):
    """KEENSCRN.C PrepareText + GetLineOffsets + DrawTextLines: the lines as
    shown (grey flag, text), and the line count the scrolling limit uses"""
    t = bytearray(raw[:raw.index(0x1A) + 1])
    i = 0
    while t[i] != 0x1A:                       # PrepareText
        c = t[i]
        if c == 0x1F:
            t[i] = 13
        elif c == 13 and t[i + 2] != 13:
            t[i] = 32
            del t[i + 1]
        elif c == 13 and t[i + 2] == 13:
            while t[i] == 13:
                i += 2
            i -= 1
        i += 1
    offs, line, linestart = [], 0, 0
    while True:                               # GetLineOffsets
        state = 0
        off = linestart
        rec = [linestart, None]
        offs.append(rec)
        while off < linestart + width:
            if t[off] == 0x1A:
                state = 2
                rec[1] = off - linestart
                break
            elif t[off] == 13:
                rec[1] = off - linestart + 1
                line += 1
                linestart = off + 2
                state = 1
                break
            off += 1
        if state == 0:
            while off > linestart:
                if t[off] == 32:
                    rec[1] = off - linestart
                    line += 1
                    linestart = off + 1
                    break
                off -= 1
            if off == linestart:
                rec[1] = width
                line += 1
                linestart += width
        if line == maxlines:
            offs.pop()
            break
        if state == 2:
            break
    out = []
    for o, n in offs:                         # DrawTextLines
        if n is None:
            continue
        if n and t[o + n - 1] == 13:
            n -= 1
        grey = t[o] == ord('~')
        if grey:
            o, n = o + 1, n - 1
        out.append((grey, bytes(t[o:o + n])))
    return out, line


def finale_pic(raw):
    """FINALE.CK1: RLEExpand (dword length; code < $80: the next byte code+3
    times; else code-$7F bytes as they are) -> 4 EGA planes $2000 apart, 40
    bytes a row -> 320 x 200 colour indices"""
    size = struct.unpack('<I', raw[:4])[0]
    out, i = bytearray(), 4
    while len(out) < size:
        c = raw[i]
        i += 1
        if c < 0x80:
            out += bytes([raw[i]]) * (c + 3)
            i += 1
        else:
            n = c - 0x7F
            out += raw[i:i + n]
            i += n
    pix = bytearray(320 * 200)
    for y in range(200):
        for xb in range(40):
            b = [out[pl * 0x2000 + y * 40 + xb] for pl in range(4)]
            for bit in range(8):
                m = 0x80 >> bit
                pix[y * 320 + xb * 8 + bit] = sum(1 << pl for pl in range(4) if b[pl] & m)
    return bytes(pix)


def sounds_blob(raw):
    """SOUNDS.CK1 (PC speaker, PIT divisors at 145.6 Hz, 0 = rest, $FFFF end)
    -> header (priority[42], offset lo[42], offset hi[42]) + per sound the
    POKEY joined-channel divisors N = 3/4 d - 7 (1.79 MHz: f = 1.79M/(2(N+7)),
    the PC's f = 1.19M/d) as 16-bit words: 0 = rest, $FFFF = end, and
    $80 nn = the previous value for nn more ticks (so every sound fits in
    512 bytes)."""
    n = 42
    pri, offs, body = [0] * n, [0] * n, bytearray()
    for i in range(1, n):
        off, p_, rate = struct.unpack('<HBB', raw[i * 16:i * 16 + 4])
        pri[i] = p_
        offs[i] = 3 * n + len(body)
        q, vals = off, []
        while True:
            d = struct.unpack('<H', raw[q:q + 2])[0]
            q += 2
            if d == 0xFFFF:
                break
            vals.append(0 if d == 0 else max(1, round(d * 0.75) - 7))
        snd = bytearray()
        k = 0
        while k < len(vals):
            v = vals[k]
            assert v < 0x8000
            run = 1
            while k + run < len(vals) and vals[k + run] == v and run < 255:
                run += 1
            snd += struct.pack('<H', v)
            if run > 1:
                snd += bytes([run - 1, 0x80])
            k += run
        snd += b'\xff\xff'
        assert len(snd) <= 512, (i, len(snd))
        body += snd
    blob = bytes(pri) + bytes(o & 255 for o in offs) + bytes(o >> 8 for o in offs) + bytes(body)
    assert VR_SOUNDS + len(blob) + 512 <= VR_RPICS2
    return blob


def assets(src):
    rd = lambda n: open(os.path.join(src, n), 'rb').read()
    head = ck.EgaHead(rd('EGAHEAD.CK1'))
    latch = ck.load_latch(head, rd('EGALATCH.CK1'))
    tiles = ck.decode_tiles(head, latch)
    info = tile_info(os.path.join(src, 'KEEN1.EXE'), head.num_tiles)
    sprites = ck.decode_sprites(head, rd('EGASPRIT.CK1'))

    sp_blob = bytearray()
    sp_rows = []
    for k in range(NUM_KEEN_SPRITES):
        sp = sprites[k]
        px = bytes((16 if p == 0 else p) if m else 0 for p, m in zip(sp['pixels'], sp['mask']))
        sp_rows.append((VR_SPRITES + len(sp_blob), sp['width'], sp['height']))
        sp_blob += px
    raw = rd('EGAHEAD.CK1')
    hit = []
    for k in range(NUM_KEEN_SPRITES):
        boxes = set(struct.unpack_from('<hhhh', raw, head.sprite_table_start + 128 * k + 32 * j + 8)
                    for j in range(4))
        assert len(boxes) == 1, 'sprite %d hitbox differs between shifts' % k
        hit.append(boxes.pop())

    anim = anim_tables(info['next'], head.num_tiles)
    levels = []
    for n in LEVELS + [WORLDMAP, TITLEMAP, ENDINGMAP]:
        data = rd('LEVEL%02d.CK1' % n)
        lv = ck.Level(data)
        words = map_words(data, lv)                 # map + 4 rows beyond
        extra = {143, 276, 315, 434}                    # tiles that SETTILE can put in
        if 10 in lv.info:                               # the chain: BlockFall's tiles
            extra |= set(BLOCK_TILES)
        if n == WORLDMAP:
            extra |= set(MAP_TILES)
        used = sorted(set(words) | extra)
        assert len(used) <= 256, 'level %d uses %d tiles' % (n, len(used))
        index = {t: k for k, t in enumerate(used)}
        mid, hi, flags, intile = bytearray(256), bytearray(256), bytearray(256), bytearray(256)
        amid, ahi = bytearray(1024), bytearray(1024)
        tnum_lo, tnum_hi = bytearray(256), bytearray(256)
        animated = []
        for k, t in enumerate(used):
            real = t if t < head.num_tiles else 0
            a = VR_TILES + real * 256
            mid[k], hi[k] = (a >> 8) & 255, a >> 16
            frames = anim[t] if t < head.num_tiles else [real] * 4
            for f in range(4):
                fa = VR_TILES + frames[f] * 256
                amid[f * 256 + k], ahi[f * 256 + k] = (fa >> 8) & 255, fa >> 16
            if len(set(frames)) > 1:
                animated.append(k)
            flags[k] = (min(wall(info, 'north', t), 3) | (4 if wall(info, 'east', t) else 0)
                        | (8 if wall(info, 'south', t) else 0) | (16 if wall(info, 'west', t) else 0)
                        | (32 if len(set(frames)) > 1 else 0))
            iv = wall(info, 'intile', t)
            iv = iv - 65536 if iv >= 32768 else iv
            assert -128 <= iv < 128, 'intile out of byte range'
            intile[k] = iv & 255
            tnum_lo[k], tnum_hi[k] = t & 255, (t >> 8) & 255
        assert len(animated) <= 208, 'too many animated tiles' 
        start = [(i % lv.width, i // lv.width) for i, v in enumerate(lv.info) if v == 255]
        kx, ky = start[0] if start else (2, 2)
        hdr = bytearray(256)
        hdr[0:10] = bytes([lv.width, lv.height, len(used) & 255, kx, ky, len(animated),
                          index[143], index[315], index[434], index[276]])
        hdr[10:17] = bytes(index.get(t, 0) for t in BLOCK_TILES)
        hdr[17:19] = struct.pack('<H', len(words))      # info map offset (world map)
        hdr[32:32 + len(MAP_TILES)] = bytes(index.get(t, 0) for t in MAP_TILES)
        hdr[48:48 + len(animated)] = bytes(animated)
        spawn = bytearray()
        for i, v in enumerate(lv.info):
            if n not in (WORLDMAP, TITLEMAP, ENDINGMAP) and (1 <= v <= 10 or v == 255):
                spawn += bytes([v, i % lv.width, i // lv.width])
        spawn += bytes(1)
        assert len(spawn) <= 256, 'level %d: spawn list too long' % n
        blob = (bytes(hdr) + bytes(mid) + bytes(hi) + bytes(flags) + bytes(intile) + bytes(amid) + bytes(ahi)
                + bytes(tnum_lo) + bytes(tnum_hi) + bytes(spawn) + bytes(256 - len(spawn))
                + bytes(index[t] for t in words))
        if n == WORLDMAP:                               # info plane: value & $7F, $80 = blocks
            blob += bytes((v & 0x7F) | (0x80 if v & 0x8000 else 0) for v in lv.info)
        assert len(blob) - 0x1000 <= 0xB000 - 0x8500, 'level %d map too big' % n
        levels.append((n, blob))
    font = b''.join(ck.decode_font(head, latch))
    pics = {b['name']: b for b in ck.decode_bitmaps(head, latch)}
    story = text_lines(rd('STORYTXT.CK1'))
    et = rd('ENDTEXT.CK1')                     # a note before the 1990 ordering details
    k = et.index(b'The final episodes')
    et = et[:k] + (b'~Note: the ordering details below are\x1f\n'
                   b'~from 1990 and are out of date.\r\n\r\n\r\n') + et[k:]
    endtext = text_lines(et)
    fin = finale_pic(rd('FINALE.CK1'))
    pics['FINALE1'] = dict(width=320, height=100, pixels=fin[:32000])
    pics['FINALE2'] = dict(width=320, height=100, pixels=fin[32000:])
    snd = sounds_blob(rd('SOUNDS.CK1'))
    return dict(head=head, latch=latch, tiles=b''.join(tiles), sprites=bytes(sp_blob), font=font, pics=pics,
                sp_rows=sp_rows, hit=hit, levels=levels, story=story, endtext=endtext, snd=snd)


def write_incs(a, out):
    font = ck.decode_font(a['head'], a['latch'])
    lines = ['; generated by mkimage.py - Keen font, ASCII 32..95, 1 bpp']
    for c in range(32, 96):
        g = font[c]
        rows = []
        for y in range(8):
            b = 0
            for x in range(8):
                if g[y * 8 + x] == 0:         # Keen's font is black on white
                    b |= 0x80 >> x
            rows.append('$%02X' % b)
        lines.append(' dta ' + ','.join(rows))
    open(os.path.join(out, 'font.inc'), 'w').write('\n'.join(lines) + '\n')

    r, hit = a['sp_rows'], a['hit']
    lines = ['; generated by mkimage.py - Keen sprites in VRAM, hitboxes (global units)',
             'NUM_SPR = %d' % len(r),
             'spr_lo   dta ' + ','.join('$%02X' % (x[0] & 255) for x in r),
             'spr_mid  dta ' + ','.join('$%02X' % ((x[0] >> 8) & 255) for x in r),
             'spr_hi   dta ' + ','.join('$%02X' % (x[0] >> 16) for x in r),
             'spr_w    dta ' + ','.join('%d' % x[1] for x in r),
             'spr_h    dta ' + ','.join('%d' % x[2] for x in r)]
    lines.append('NUM_LEVELS = %d' % (len(a['levels']) - 3))
    open(os.path.join(out, 'sprites.inc'), 'w').write('\n'.join(lines) + '\n')
    hb = ['; generated by mkimage.py - sprite hitboxes (global units), logic bank']
    mhb = ['; generated by mkimage.py - map Keen hitboxes (shapes 32-47), map bank']
    for name, j in (('xl', 0), ('yl', 1), ('xh', 2), ('yh', 3)):
        for k, (lst, pre, rng) in enumerate(((hb, 'hb', hit), (mhb, 'mhb', hit[32:48]))):
            lst.append('%s_%s_lo dta ' % (pre, name) + ','.join('$%02X' % (h[j] & 255) for h in rng))
            lst.append('%s_%s_hi dta ' % (pre, name) + ','.join('$%02X' % ((h[j] >> 8) & 255) for h in rng))
    open(os.path.join(out, 'hitbox.inc'), 'w').write('\n'.join(hb) + '\n')
    open(os.path.join(out, 'maphb.inc'), 'w').write('\n'.join(mhb) + '\n')
    st = ['; generated by mkimage.py - STORYTXT.CK1 and ENDTEXT.CK1 laid out 38 wide (GetLineOffsets)']
    for pre, key in (('STORY', 'story'), ('END', 'endtext')):
        lines, count = a[key]                    # length | $80 (grey), text
        st += ['%s_N = %d       ; lines' % (pre, len(lines)), '%s_L = %d       ; GetLineOffsets count' % (pre, count),
               '%s_data' % pre.lower()]
        for grey, t in lines:
            assert len(t) <= 38 and 0 not in t, t
            st.append(' dta $%02X' % (len(t) | (0x80 if grey else 0)) + ''.join(',$%02X' % c for c in t))
    open(os.path.join(out, 'story.inc'), 'w').write('\n'.join(st) + '\n')
    pl = ['; generated by mkimage.py - bitmaps (each set streamed to VR_PICS)', 'VR_PICS = $%06X' % VR_PICS]
    for k, names in enumerate(PIC_SETS):
        off = 0
        for nm in names:
            b = a['pics'][nm]
            pl.append('PIC_%s = $%06X ; set %d' % (nm, VR_PICS + off, k))
            pl.append('PIC_%s_W = %d' % (nm, b['width']))
            pl.append('PIC_%s_H = %d' % (nm, b['height']))
            off += b['width'] * b['height']
    off = 0
    pl.append('; resident: pic table entries (VRAM address, width, height)')
    for k, nm in enumerate(RES_PICS):
        b = a['pics'][nm]
        pl.append('PN_%s = %d' % (nm, k))
        pl.append('PIC_%s = $%06X' % (nm, VR_RPICS + off))
        off += b['width'] * b['height']
    assert VR_RPICS + off <= VR_SOUNDS
    off = 0
    for nm in RES_PICS2:
        b = a['pics'][nm]
        pl.append('PIC_%s = $%06X' % (nm, VR_RPICS2 + off))
        off += b['width'] * b['height']
    assert VR_RPICS2 + off <= 0x010000
    allp = RES_PICS + ['TITLE', 'FINALE1', 'FINALE2'] + RES_PICS2
    for k, nm in enumerate(allp[len(RES_PICS):]):
        pl.append('PN_%s = %d' % (nm, len(RES_PICS) + k))
    pl.append('pic_tab')
    for nm in allp:
        b = a['pics'][nm]
        pl.append(' dta <PIC_%s, >PIC_%s, ^PIC_%s, <%d, >%d, %d' % (nm, nm, nm, b['width'], b['width'], b['height']))
    open(os.path.join(out, 'picinfo.inc'), 'w').write('\n'.join(pl) + '\n')


def xex_image(path, org):
    """Contiguous memory image of a MADS XEX starting at org."""
    d = open(path, 'rb').read()
    i, img = 0, bytearray()
    while i < len(d):
        s, e = struct.unpack_from('<HH', d, i)
        if s == 0xFFFF:
            i += 2
            continue
        i += 4
        n = e - s + 1
        gap = s - (org + len(img))          # .ds areas leave gaps: zero them
        assert gap >= 0, '%s: segment at $%04X goes backwards' % (path, s)
        img += bytes(gap) + d[i:i + n]
        i += n
    return bytes(img)


def xex_split(path):
    """main program ($0900-$3FFF), logic bank and map bank ($4000-$7FFF) images"""
    d = open(path, 'rb').read()
    i, segs = 0, []
    while i < len(d):
        s, e = struct.unpack_from('<HH', d, i)
        if s == 0xFFFF:
            i += 2
            continue
        i += 4
        segs.append((s, d[i:i + e - s + 1]))
        i += e - s + 1

    def image(group):
        img = bytearray()
        for s, b in group:
            gap = s - (group[0][0] + len(img))
            assert gap >= 0, 'segment at $%04X goes backwards' % s
            img += bytes(gap) + b
        return bytes(img)
    main = [x for x in segs if PROG_ORG <= x[0] < 0x4000]
    banks = [[]]                                  # $4000 code: bank 0, then bank 1
    for x in segs:
        if 0x4000 <= x[0] < 0x8000:
            if banks[-1] and x[0] < banks[-1][-1][0] + len(banks[-1][-1][1]):
                banks.append([])
            banks[-1].append(x)
    assert len(banks) == 2, 'expected two $4000 banks'
    return image(main), image(banks[0]), image(banks[1])


def pad(b):
    return b + bytes(-len(b) % 256)


def pack(a, out):
    prog, bank, bank1 = xex_split(os.path.join(out, 'keen.bin'))
    assert PROG_ORG + len(prog) <= 0x4000, 'program too big: ends at $%04X' % (PROG_ORG + len(prog))
    boot = xex_image(os.path.join(out, 'boot.bin'), 0x0700)
    assert len(boot) <= 384, 'boot code is %d bytes (max 384)' % len(boot)
    stub = xex_image(os.path.join(out, 'cart.bin'), 0xA000)
    assert len(stub) == 0x2000, 'cart stub must fill an 8K bank'

    toc = bytearray(256)
    toc[0:4] = b'K1VB'
    pages = [bytes(toc)]                       # placeholder, rewritten below

    def add(blob):
        first = len(pages)
        b = pad(blob)
        pages.extend(b[i:i + 256] for i in range(0, len(b), 256))
        return first, len(b) // 256

    p, n = add(prog)
    struct.pack_into('<HB', toc, 4, p, n)
    p, n = add(bank)
    struct.pack_into('<HB', toc, 10, p, n)
    p, n = add(bank1)
    struct.pack_into('<HB', toc, 13, p, n)
    rpics = b''.join(a['pics'][nm]['pixels'] for nm in RES_PICS)
    rpics2 = b''.join(a['pics'][nm]['pixels'] for nm in RES_PICS2)
    vblocks = [(a['tiles'], VR_TILES), (a['sprites'], VR_SPRITES), (a['font'], VR_FONT), (rpics, VR_RPICS), (a['snd'], VR_SOUNDS), (rpics2, VR_RPICS2)]
    toc[8] = len(vblocks)
    for k, (blob, va) in enumerate(vblocks):
        p, n = add(blob)
        struct.pack_into('<HHH', toc, 16 + 6 * k, p, n, va >> 8)
    levels = [x for x in a['levels'] if x[0] not in (WORLDMAP, TITLEMAP, ENDINGMAP)]
    # (the disk's extended-RAM cache starts at the world map: what is loaded
    #  most often comes first - the map, the levels, then the title and pictures)
    p, n = add(dict(a['levels'])[WORLDMAP])
    assert n <= 64, 'world map blob over 16K'
    struct.pack_into('<HB', toc, 132, p, n)
    for k, (num, blob) in enumerate(levels):
        p, n = add(blob)
        assert n <= 64, 'level blob over 16K'
        struct.pack_into('<HBB', toc, 64 + 4 * k, p, n, num)
    p, n = add(dict(a['levels'])[TITLEMAP])
    struct.pack_into('<HB', toc, 135, p, n)
    for k, names in enumerate(PIC_SETS):            # +138: pic set k (page word, pages)
        blob = b''.join(a['pics'][nm]['pixels'] for nm in names)
        assert len(blob) <= 0x8000, 'pic set %d over 32K' % k
        p, n = add(blob)
        struct.pack_into('<HB', toc, 138 + 3 * k, p, n)
    p, n = add(dict(a['levels'])[ENDINGMAP])
    struct.pack_into('<HB', toc, 150, p, n)
    toc[128] = len(levels)
    p, n = add(bytes(256 * (SAVE_SLOTS + 1)))              # +160: the disk's save slots
    struct.pack_into('<H', toc, 160, p)
    pages[0] = bytes(toc)
    image = b''.join(pages)

    # ---- ATR: 3 boot sectors of 128 bytes, then 256-byte sectors
    boot = boot + bytes(384 - len(boot))
    body = boot + image
    paras = len(body) // 16
    hdr = struct.pack('<HHHBBBB', 0x0296, paras & 0xFFFF, 256, paras >> 16, 0, 0, 0) + bytes(6)
    open(os.path.join(out, 'KEEN1.ATR'), 'wb').write(hdr + body)

    # ---- CAR: AtariMax 1 MB
    banks = [stub] + [bytes(0x2000)] * 126 + [stub]
    assert len(image) <= (FLASH_SAVE_BANK - 1) * 0x2000, 'image runs into the save sectors'
    for k in range(FLASH_SAVE_BANK, FLASH_SAVE_BANK + 16):
        banks[k] = b'\xff' * 0x2000        # two erased 64K flash sectors for saves
    for k in range(0, len(image), 0x2000):
        chunk = image[k:k + 0x2000]
        banks[1 + k // 0x2000] = chunk + bytes(0x2000 - len(chunk))
    rom = b''.join(banks)
    car = b'CART' + struct.pack('>II', CAR_TYPE, sum(rom) & 0xFFFFFFFF) + bytes(4) + rom
    open(os.path.join(out, 'KEEN1.CAR'), 'wb').write(car)
    print('image %d pages (%d KB): program %d bytes, logic bank %d bytes, %d levels; KEEN1.ATR %d sectors, KEEN1.CAR 1 MB'
          % (len(pages), len(image) // 1024, len(prog), len(bank), len(a['levels']), 3 + len(pages)))


if __name__ == '__main__':
    mode, src, out = sys.argv[1:4]
    a = assets(src)
    if mode == 'inc':
        write_incs(a, out)
    else:
        pack(a, out)
