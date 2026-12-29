"""mkimage.py - build the Keen 3 VBXE disk and cartridge images from the
player's own Keen 3 v1.31 files.

  python mkimage.py inc  <keen3 dir> <build dir>
      writes font.inc and sprites.inc for the assembler
  python mkimage.py pack <keen3 dir> <build dir>
      packs build/keen.bin (program), boot.bin and cart.bin with the game data
      into build/KEEN3.ATR and build/KEEN3.CAR

The storage image S is a sequence of 256-byte pages:
  page 0     table of contents (see TOC below)
  then       program (loaded to $0900), tiles, sprites, levels; all page aligned
ATR: sectors 1-3 = boot.bin (128 bytes each), page p = sector 4 + p (256 bytes).
CAR: AtariMax 1 MB (128 x 8K banks at $A000). Banks 0 and 127 hold the start-up
stub (whichever the cartridge starts in), page p = bank 1 + p/32.

Level blob (one per level, streamed to VRAM $07B000 when the level starts):
  +$000 header: width, height, tile count, Keen x, y, animated count; +11 rows in
        the row window (0: the whole map fits in main memory); +17 info offset
        (world map); +32 index of the world map's done and teleporter tiles;
        +48.. the animated indices; +$F0 the teleporters' destinations
  +$100/+$200 tile -> VRAM middle/high byte (frame 0)
  +$300 flags: bits 0-1 north wall, 2 east, 3 south, 4 west, 5 animated
  +$400 intile (signed)
  +$500.. VRAM middle byte for animation frames 0-3 (4 x 256)
  +$900.. VRAM high byte for animation frames 0-3
  +$D00/+$E00 tile number low/high
  +$F00 spawn list: type, x, y per entry (info plane values 1-18 and 255,
        rows then columns as LoadLevel scans), 0 ends it
  +$1000 map (one index per tile), plus 4 rows past the end like the original

TOC (page 0):
  +0  'K3VB'
  +4  program first page (word), +6 program pages (byte)
  +10 logic bank first page (word), +12 pages (byte): extended bank 0 at $4000
  +13 map bank first page (word), +15 pages (byte): extended bank 1 at $4000
  +8  number of VRAM blocks
  +16 VRAM blocks, 6 bytes each: first page (word), pages (word), VRAM page (word)
  +64 levels, 4 bytes each: first page (word), pages (byte), Keen level number
  +128 number of levels
  +132 world map: first page (word), pages (byte); its blob has the info plane
       after the map (map_code), offset in header +17
  +135 title map (LEVEL90), the same way
  +138 pic set 0 (page word, pages): bitmaps streamed to VR_PICS; +141 set 1 ...
  +160 first of 9 empty save pages, then the high score page (ATR: sector 4 + page)
"""
import os
import struct
import sys

import ck3data as ck

VR_TILES = 0x010000
VR_SPRITES = 0x037000
VR_MTILES = 0x048200            # see-through foreground tiles (intile -2): AND and OR pages
VR_BUFA = 0x049600              # the scroll area starts here (keen.asm)
VR_FONT = 0x006000              # the 256 8x8 characters, 64 bytes each (windows)
NUM_KEEN_SPRITES = 148          # every Keen 3 sprite
NUM_SND = 46                    # sound table entries: none, then 1-45
LEVELS = ck.LEVELS
WORLDMAP, ENDINGMAP, TITLEMAP = ck.WORLDMAP, ck.ENDINGMAP, ck.TITLEMAP
VR_PICS = 0x073000              # bitmaps of the screen being shown (32K, streamed in)
PIC_SETS = [['TITLE'], ['FINALE1'], ['FINALE2']]  # (FINALE.CK3 in two halves)
VR_SOUNDS = 0x00D200            # the sounds for POKEY: header + 16-bit divisors
VR_RPICS = 0x00A000             # small bitmaps kept in VRAM all the time
RES_PICS = ['IDLOGO', 'HIGHSCOR', 'NAME', 'SCORE', 'GAMEOVER']
VR_TEXT = 0x00F000              # after the sounds: the story and the ending's text
SAVE_SLOTS = 9                  # then one page of high scores
MAP_TILES = (56, 52, 53, 54, 55, 130, 131, 132, 133, 134)   # done marks, teleporter: header bytes 32-41
BOSS_TILES = (169, 597, 618, 619, 620, 621, 622, 623, 471, 430)   # level 16: header bytes 32-41 (machine.inc)
FIN_TILES = (58, 72, 60, 61)                      # ending map: header bytes 32-35 (fin.inc F_TILE)
MAP_RAM = 0xAE00 - 0x8500      # main memory for the map; a bigger one (level 15) goes in a row window
WRAP_ROWS, WRAP_WIDTH = 80, 128
PROG_ORG = 0x0900
FLASH_SAVE_BANK = 104          # CAR: banks 104-119 = flash sectors 13 and 14 (saves)
CAR_TYPE = 42                 # Atarimax 1 MB flash cartridge
WALLS = ['next', 'intile', 'north', 'east', 'south', 'west']


def wall(info, kind, v):
    """northwall[v] etc. as the original reads them: the six tables sit back to
    back in a 16-bit data segment, so an out-of-range tile value wraps into a
    neighbouring table. Anything outside the six tables counts as 0."""
    n = len(info['next'])
    i = (WALLS.index(kind) * n + v) & 0x7FFF
    if i >= 0x4000:
        i -= 0x8000
    return info[WALLS[i // n]][i % n] if 0 <= i < 6 * n else 0


def map_words(data, lv, extra_rows=4):
    """Plane 0 as the original sees it: the map, then whatever follows it in
    memory (padding, then the info plane) for extra_rows rows."""
    w = ck.rlew_decompress(data)
    return w[16:16 + lv.width * (lv.height + extra_rows)]


SPAWN_MAX = 0xE0


TAKEN = set(range(6, 11)) | {15, 16, 18, 19, 20, 21, 27, 28}


def added_tiles(lv, info, n):
    """tiles SETTILE can put into level n: what a taken item (the first tile of
    its row of 13) and an opened door (the tile on its left) leave, the boss"""
    out = set()
    if n in (WORLDMAP, TITLEMAP, ENDINGMAP):
        return set({WORLDMAP: MAP_TILES, ENDINGMAP: FIN_TILES}.get(n, ()))
    for i, t in enumerate(lv.tiles):
        v = info['intile'][t]
        if v in TAKEN:
            out.add(t // 13 * 13)
        elif 2 <= v <= 5:
            out.add(lv.tiles[i - 1])
    if n == 16:
        out |= set(BOSS_TILES)
    return out


def map_code(v):
    """a hidden value of the world map in one byte: 1-16 level, 20 the ship,
    $40-$4F teleporter, $60 Messie's path, $61 seaweed, $62 shore, $7F Keen's
    start; bit 7: blocks Keen"""
    b, v = v & 0x8000 and 0x80, v & 0x7FFF
    if v & 0xF00 == 0xF00:
        c = 0x40 | (v >> 4) & 15
    elif v >= 0x2000:
        c = {0x2000: 0x60, 0x2100: 0x61, 0x2200: 0x62}[v]
    elif v == 255:
        c = 0x7F
    else:
        assert v <= 16 or v == 20, 'map value $%X' % v
        c = v
    return c | b


def anim_tables(nexttile, ntiles):
    """tile_anim0..3 as tile numbers (KEENMAIN.C)"""
    a = [[i] * 4 for i in range(ntiles)]
    i = 0
    while i < ntiles:
        n = nexttile[i]
        if n == 2:
            a[i] = [i, i + 1, i, i + 1]
            a[i + 1] = [i + 1, i, i + 1, i]
            i += 1
        elif n == 4:
            for k in range(4):
                a[i + k] = [i + (k + f) % 4 for f in range(4)]
            i += 3
        i += 1
    return a


def masked_tiles(info, tiles):
    """the see-through foreground tiles, and their two pages each: the original
    draws (cell AND mask) OR (tile AND NOT mask) plane by plane, with the next
    tile as the mask. Page 1 is ANDed in ($E0 keeps it from being 0 and clears
    bit 4 of the opaque black), page 2 is ORed in."""
    nums = [t for t in range(len(tiles)) if info['intile'][t] == -2]
    assert len(nums) <= 31, 'too many see-through tiles'
    blob = b''
    for t in nums:
        g, k = tiles[t], tiles[t + 1]
        blob += bytes(0xE0 | y for y in k) + bytes(x & ~y & 15 for x, y in zip(g, k))
    return nums, blob


def end_text(et):
    """ENDTEXT with a note before the 1990 ordering details"""
    k = et.index(b'Just in case')
    return (et[:k] + b'~Note: the ordering details below are\x1f\n'
            b'~from 1990 and are out of date.\r\n\r\n\r\n') + et[k:]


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


def sounds_blob(raw):
    """the PC speaker sounds (PIT divisors at 145.6 Hz, 0 = rest) -> header
    (priority, offset lo, offset hi, 46 each) + per sound the POKEY
    joined-channel divisors N = 3/4 d - 7 (1.79 MHz: f = 1.79M/(2(N+7)), the
    PC's f = 1.19M/d) as 16-bit words: 0 = rest, $FFFF = end, and $80 nn = the
    previous value for nn more ticks (so every sound fits in 512 bytes)."""
    n = NUM_SND
    pri, offs, body = [0] * n, [0] * n, bytearray()
    snds = ck.sounds(raw)
    assert len(snds) == n - 1
    for i, (_name, p_, divs) in enumerate(snds, 1):
        pri[i] = p_
        offs[i] = 3 * n + len(body)
        vals = [0 if d == 0 else max(1, round(d * 0.75) - 7) for d in divs]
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
    assert VR_SOUNDS + len(blob) + 512 <= VR_TEXT
    return blob


def assets(src):
    files = ck.read_keen3(src)
    rd = files.__getitem__
    emb = ck.embedded(rd('KEEN3.EXE'))
    head = ck.EgaHead(rd('EGAHEAD.CK3'))
    latch = ck.load_latch(head, rd('EGALATCH.CK3'))
    tiles = ck.decode_tiles(head, latch)
    info = ck.tile_info(emb['TILEINFO'], head.num_tiles)
    masked, mblob = masked_tiles(info, tiles)
    sprites = ck.decode_sprites(head, rd('EGASPRIT.CK3'))
    assert len(sprites) == NUM_KEEN_SPRITES

    sp_blob = bytearray()
    sp_rows = []
    for k in range(NUM_KEEN_SPRITES):
        sp = sprites[k]
        px = bytes((16 if p == 0 else p) if m else 0 for p, m in zip(sp['pixels'], sp['mask']))
        sp_rows.append((VR_SPRITES + len(sp_blob), sp['width'], sp['height']))
        sp_blob += px
    raw = rd('EGAHEAD.CK3')
    hit = []
    for k in range(NUM_KEEN_SPRITES):
        boxes = set(struct.unpack_from('<hhhh', raw, head.sprite_table_start + 128 * k + 32 * j + 8)
                    for j in range(4))
        assert len(boxes) == 1, 'sprite %d hitbox differs between shifts' % k
        hit.append(boxes.pop())

    anim = anim_tables(info['next'], head.num_tiles)
    levels = []
    for n in LEVELS + [WORLDMAP, TITLEMAP, ENDINGMAP]:
        data = rd('LEVEL%02d.CK3' % n)
        lv = ck.Level(data)
        words = map_words(data, lv, 0 if n == WORLDMAP else 4)   # map + 4 rows beyond
        extra = added_tiles(lv, info, n)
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
            if iv == -2 and t < head.num_tiles:             # see-through: $E0 + its number
                iv = 0xE0 + masked.index(t)
            elif not -1 <= iv < 0x80:                       # (a stray map value, no tile)
                assert t >= head.num_tiles, 'tile %d: intile %d' % (t, iv)
                iv = 0
            intile[k] = iv & 255
            tnum_lo[k], tnum_hi[k] = t & 255, (t >> 8) & 255
        assert len(animated) <= (192 if n == WORLDMAP else 208), 'too many animated tiles' 
        start = [(i % lv.width, i // lv.width) for i, v in enumerate(lv.info) if v == 255]
        kx, ky = start[-1] if start else (2, 2)       # (level 9 has two: the last one counts)
        hdr = bytearray(256)
        hdr[0:6] = bytes([lv.width, lv.height, len(used) & 255, kx, ky, len(animated)])
        if len(words) > MAP_RAM:
            assert lv.width == WRAP_WIDTH and lv.height + 4 <= 128
            hdr[11] = WRAP_ROWS
        hdr[17:19] = struct.pack('<H', len(words))      # info map offset (world map)
        own = {16: BOSS_TILES, ENDINGMAP: FIN_TILES}.get(n, MAP_TILES)
        hdr[32:32 + len(own)] = bytes(index.get(t, 0) for t in own)
        hdr[48:48 + len(animated)] = bytes(animated)
        spawn = bytearray()
        for i, v in enumerate(lv.info):
            if n not in (WORLDMAP, TITLEMAP, ENDINGMAP) and (1 <= v <= 18 or v == 255):
                spawn += bytes([v, i % lv.width, i // lv.width])
        spawn += bytes(1)
        assert len(spawn) <= SPAWN_MAX, 'level %d: spawn list too long' % n
        info_b = bytes(map_code(v) for v in lv.info) if n == WORLDMAP else b''
        if n == WORLDMAP:                               # the teleporters' destinations; the hidden
            for v in lv.info:                           # plane's sum (test builds check it)
                if v & 0x2F00 == 0xF00:
                    hdr[256 - 16 + (v >> 4 & 15)] = v & 15
            hdr[42:44] = struct.pack('<H', sum(info_b) & 0xFFFF)
        blob = (bytes(hdr) + bytes(mid) + bytes(hi) + bytes(flags) + bytes(intile) + bytes(amid) + bytes(ahi)
                + bytes(tnum_lo) + bytes(tnum_hi) + bytes(spawn) + bytes(256 - len(spawn))
                + bytes(index[t] for t in words))
        blob += info_b
        blob = blob[:44] + struct.pack('<H', sum(blob) & 0xFFFF) + blob[46:]    # checked after every load
        assert len(blob) - 0x1000 <= MAP_RAM or hdr[11], 'level %d map too big' % n
        levels.append((n, blob))
    font = b''.join(ck.decode_font(head, latch))
    pics = {b['name']: b for b in ck.decode_bitmaps(head, latch)}
    story = text_lines(emb['STORYTXT'])
    endtext = text_lines(end_text(emb['ENDTEXT']))
    fin = ck.finale(rd('FINALE.CK3'))
    pics['FINALE1'] = dict(width=320, height=100, pixels=fin[:32000])
    pics['FINALE2'] = dict(width=320, height=100, pixels=fin[32000:])
    snd = sounds_blob(emb['SOUNDS'])
    return dict(head=head, latch=latch, tiles=b''.join(tiles), sprites=bytes(sp_blob), font=font, pics=pics,
                sp_rows=sp_rows, hit=hit, levels=levels, story=story, bosstext=ck.boss_text(rd('KEEN3.EXE')), shiptext=ck.ship_text(rd('KEEN3.EXE')),
                fintext=ck.fin_text(rd('KEEN3.EXE')), endtext=endtext, snd=snd, mtiles=mblob)


def boss_script(text):
    """KEEN3ACT.C BossLevelIntro for the script player of fin.inc: windows (who,
    width, height, lines, WaitVBLs at 70 Hz after it); 24.3 updates a second"""
    out = ['boss_data', ' dta F_SND, S_DOOROPEN, F_SND, S_MORTIMER, F_WAIT, 52']
    k = 0
    for keen, w, h, n, vbl in ((1, 5, 1, 1, 180), (1, 12, 1, 1, 180), (1, 18, 1, 1, 240), (1, 38, 5, 5, 240),
                               (1, 38, 5, 5, 240), (1, 31, 2, 2, 180), (0, 35, 4, 4, 180), (1, 34, 1, 1, 180),
                               (0, 38, 3, 3, 240)):
        x, y = 23 - w // 2, (20 if keen else 18) - h // 2
        out.append(' dta F_WIN, %d, %d, %d, %d, F_TYPE' % (x, y, x + w + 1, y + h + 1))
        for t in text[k:k + n]:
            out.append(' dta ' + ','.join('$%02X' % c for c in t))
        out.append(' dta 0, F_WAIT, %d, F_FULL, F_WAIT, 2' % round(vbl / 70 * 24.3))
        k += n
    assert k == len(text)
    return out + [' dta F_PLAY']


def fin_script(text):
    """KEEN3ACT.C DoFinale for the script player. Waits: 24.3 updates a second"""
    u = lambda vbl: max(1, round(vbl / 70 * 24.3))
    q = lambda t: ' dta ' + ','.join('$%02X' % c for c in t)
    out = ['fin_data', ' dta F_CAM, a(32), a(32), F_SHIP, a(224), a(96), F_SHAPE, SHF_VORT, F_MARK, SHF_KEEN',
           ' dta F_SPACE, F_WAIT, 12']
    k = 0
    for box, n in (((4, 18, 43, 23), 4), ((4, 18, 43, 22), 3), ((4, 18, 43, 22), 3), ((17, 18, 30, 20), 1)):
        out += [' dta F_WIN, %d, %d, %d, %d, F_TYPE' % box, q(b''.join(text[k:k + n])), ' dta 0, F_WAIT, %d' % u(120)]
        k += n
        if n > 1:
            out.append(' dta F_FULL, F_WAIT, 2')
    # TAKEPHOTO: the original's two pages; the flash is on the one without the window
    for i, (x, y, t1, t2, vbl) in enumerate(((19, 5, 58, 72, 20), (3, 8, 60, 61, 10), (5, 8, 60, 61, 5),
                                             (20, 5, 58, 72, 10), (8, 8, 60, 61, 15))):
        out += [' dta F_FULL, F_TILE, %d, %d, %d, F_WAIT, 2' % (x, y, FIN_TILES.index(t1)),
                ' dta F_FLASH, 24, F_SND, S_CLICK, F_WAIT, 3, F_FLASH, 0',
                ' dta F_TILE, %d, %d, %d, F_WAIT, 1, F_WIN, 17, 18, 30, 20, F_PRINT' % (x, y, FIN_TILES.index(t2)),
                q(text[10]), ' dta 0, F_WAIT, %d' % (u(vbl) + (u(120) if i == 4 else 0))]
    out += [' dta F_PICT, F_WAIT, %d, F_WIN, 18, 20, 29, 24, F_TYPE' % u(400), q(text[11]), ' dta 0, F_PRINT',
            q(text[12]), ' dta 0, F_KEY, F_FULL, F_SHAPE, $FF, F_MARK, $FF, F_WAIT, 2, F_TEXT, F_FULL, F_WAIT, 2, F_END']
    return out


def long_text(lines):
    """a text for vtx_get (win.inc): per line its length | $80 (grey), then the characters"""
    assert all(len(t) <= 38 and 0 not in t for _, t in lines)
    return b''.join(bytes([len(t) | (0x80 if grey else 0)]) + t for grey, t in lines)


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
    mhb = ['; generated by mkimage.py - map Keen hitboxes (shapes 31-46), map bank']
    for name, j in (('xl', 0), ('yl', 1), ('xh', 2), ('yh', 3)):
        for k, (lst, pre, rng) in enumerate(((hb, 'hb', hit), (mhb, 'mhb', hit[31:47]))):
            assert all(h[j] & 255 == 0 for h in rng)            # (whole pixels: no low bytes)
            lst.append('%s_%s_hi dta ' % (pre, name) + ','.join('$%02X' % ((h[j] >> 8) & 255) for h in rng))
    open(os.path.join(out, 'hitbox.inc'), 'w').write('\n'.join(hb) + '\n')
    open(os.path.join(out, 'maphb.inc'), 'w').write('\n'.join(mhb) + '\n')
    st = ['; generated by mkimage.py - the story laid out 38 wide (GetLineOffsets)']
    off, st = 0, st + ['VR_TEXT = $%06X' % VR_TEXT]
    for pre, key in (('STORY', 'story'), ('END', 'endtext')):
        lines, count = a[key]
        st += ['%s_N = %d       ; lines' % (pre, len(lines)), '%s_L = %d       ; GetLineOffsets count' % (pre, count),
               '%s_data = $%04X   ; in the window at $4000' % (pre.lower(), 0x4000 + (VR_TEXT & 0x3FFF) + off)]
        off += len(long_text(lines))
    st += boss_script(a['bosstext']) + fin_script(a['fintext'])
    names = ['ship_0', 'ship_1', 'ship_2', 'ship_3', 'ship_key']
    for name, t in zip(names, a['shiptext']):
        st.append(name + ' dta ' + ','.join('$%02X' % c for c in t + b'\0'))
    st += ['ship_lo dta ' + ','.join('<' + n for n in names[:4]), 'ship_hi dta ' + ','.join('>' + n for n in names[:4])]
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
    allp = RES_PICS + ['TITLE', 'FINALE1', 'FINALE2']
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
    toc[0:4] = b'K3VB'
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
    vblocks = [(a['tiles'], VR_TILES), (a['sprites'], VR_SPRITES), (a['font'], VR_FONT), (rpics, VR_RPICS), (a['snd'], VR_SOUNDS),
               (long_text(a['story'][0]) + long_text(a['endtext'][0]), VR_TEXT), (a['mtiles'], VR_MTILES)]
    for k, (blob, va) in enumerate(sorted(vblocks, key=lambda x: x[1])):
        ends = sorted(x[1] for x in vblocks)[1:] + [VR_BUFA]
        assert va + len(blob) <= ends[k], 'VRAM block at $%06X runs into the next' % va
    toc[8] = len(vblocks)
    for k, (blob, va) in enumerate(vblocks):
        p, n = add(blob)
        struct.pack_into('<HHH', toc, 16 + 6 * k, p, n, va >> 8)
    levels = [x for x in a['levels'] if x[0] not in (WORLDMAP, TITLEMAP, ENDINGMAP)]
    # (the disk's extended-RAM cache starts at the world map: what is loaded
    #  most often comes first - the map, the levels, then the title and pictures)
    p, n = add(dict(a['levels'])[WORLDMAP])
    assert n <= 80, 'world map blob over 20K'
    struct.pack_into('<HB', toc, 132, p, n)
    for k, (num, blob) in enumerate(levels):
        p, n = add(blob)
        assert n <= 80, 'level blob over 20K'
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
    open(os.path.join(out, 'KEEN3.ATR'), 'wb').write(hdr + body)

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
    open(os.path.join(out, 'KEEN3.CAR'), 'wb').write(car)
    print('image %d pages (%d KB): program %d bytes, logic bank %d bytes, %d levels; KEEN3.ATR %d sectors, KEEN3.CAR 1 MB'
          % (len(pages), len(image) // 1024, len(prog), len(bank), len(a['levels']), 3 + len(pages)))


if __name__ == '__main__':
    mode, src, out = sys.argv[1:4]
    a = assets(src)
    if mode == 'inc':
        write_incs(a, out)
    else:
        pack(a, out)
