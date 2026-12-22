"""ck1vbxe.py - Milestone 1 converter: Keen 1 data -> VBXE data XEX segments.

Usage:  python ck1vbxe.py <keen1 data dir> <build dir>

Writes:
  <build>/data.xex   XEX segments, each a 4K chunk loaded to LOADBUF followed by
                     an INIT that copies it into VBXE VRAM (see keenscrl.asm)
  <build>/font.inc   64-char 1bpp font (ASCII 32..95) taken from Keen's own font
  <build>/levels.inc level table (number, width, height) for the spike

VRAM layout (must match keenscrl.asm):
  $010000  611 tiles, 256 bytes each (16x16, 8 bpp, EGA colour index)
  $03A000  sprites (M2): Keen shapes 0..23, w*h bytes each, colour 0 =
           transparent, opaque black stored as 16
  $068000  level blobs, one per 16K bank:
           +$000 header: width, height, tile count, Keen start x, y (tiles)
           +$100 tile-to-VRAM table, middle byte (256 entries)
           +$200 tile-to-VRAM table, high byte   (256 entries)
           +$300 wall flags per index: bits 0-1 north wall value (0-3),
                 bit 2 east, bit 3 south, bit 4 west
           +$400 map, one byte per tile (index into the tables), row-major
"""
import os
import struct
import sys

import ck1data as ck

LOADBUF = 0x8000
INIT_ADDR_SYMBOL = 'vram_chunk'
CHUNK = 4096
VR_TILES = 0x010000
VR_LEVELS = 0x068000
SPIKE_LEVELS = [1, 7, 80, 16, 8, 15]      # keys 1..6 in the M1 spike
VR_SPRITES = 0x03A000
NUM_KEEN_SPRITES = 24
TILEINFO_OFS = 0x130F8                     # v1.31 load image (ripck1.pat)


def tile_info(exe_path, ntiles):
    """nexttile, intile, north, east, south, west wall tables from KEEN1.EXE"""
    from unlzexe import unlz91
    img = unlz91(open(exe_path, 'rb').read())
    names = ['next', 'intile', 'north', 'east', 'south', 'west']
    info = {}
    for k, n in enumerate(names):
        info[n] = struct.unpack_from('<%dH' % ntiles, img, TILEINFO_OFS + k * ntiles * 2)
    # sanity: background tile 143 open, floor 182 solid on top
    assert info['north'][182] and not info['north'][143], 'TILEINFO not found (v1.31 KEEN1.EXE?)'
    info['all'] = sum((list(info[n]) for n in names), [])
    info['ntiles'] = ntiles
    return info


WALL_INDEX = {'next': 0, 'intile': 1, 'north': 2, 'east': 3, 'south': 4, 'west': 5}


def wall(info, kind, v):
    """northwall[v] etc. as the original reads them: the six tables sit back to
    back in a 16-bit data segment, so an out-of-range tile value wraps into a
    neighbouring table. Anything outside the six tables counts as 0."""
    i = (WALL_INDEX[kind] * info['ntiles'] + v) & 0x7FFF
    if i >= 0x4000:
        i -= 0x8000
    return info['all'][i] if 0 <= i < len(info['all']) else 0


def map_words(data, lv, extra_rows=4):
    """Plane 0 as the original sees it: the map, then whatever follows it in
    memory (padding, then the info plane) for extra_rows rows."""
    w = ck.rlew_decompress(data)
    return w[16:16 + lv.width * (lv.height + extra_rows)]


def seg(start, data):
    return struct.pack('<HH', start, start + len(data) - 1) + data


def chunks(addr, data):
    """Yield (vram_addr, bytes) pieces that never cross a 16K VRAM bank."""
    i = 0
    while i < len(data):
        a = addr + i
        room = 0x4000 - (a & 0x3FFF)
        n = min(CHUNK, room, len(data) - i)
        yield a, data[i:i + n]
        i += n


def main(src, out, init_addr, levels=None):
    levels = levels or SPIKE_LEVELS
    rd = lambda n: open(os.path.join(src, n), 'rb').read()
    head = ck.EgaHead(rd('EGAHEAD.CK1'))
    latch = ck.load_latch(head, rd('EGALATCH.CK1'))
    tiles = ck.decode_tiles(head, latch)
    tile_blob = b''.join(tiles)

    pieces = list(chunks(VR_TILES, tile_blob))

    info = tile_info(os.path.join(src, 'KEEN1.EXE'), head.num_tiles)

    # Keen's sprites (M2): opaque black -> 16 so the blitter's transparent
    # mode (skip 0) keeps it
    sprites = ck.decode_sprites(head, rd('EGASPRIT.CK1'))
    sp_blob = bytearray()
    sp_rows = []
    for k in range(NUM_KEEN_SPRITES):
        sp = sprites[k]
        px = bytes((16 if p == 0 else p) if m else 0 for p, m in zip(sp['pixels'], sp['mask']))
        sp_rows.append((VR_SPRITES + len(sp_blob), sp['width'], sp['height'], k))
        sp_blob += px
    pieces += list(chunks(VR_SPRITES, bytes(sp_blob)))
    raw = rd('EGAHEAD.CK1')
    hit = []
    for k in range(NUM_KEEN_SPRITES):
        boxes = set(struct.unpack_from('<hhhh', raw, head.sprite_table_start + 128 * k + 32 * j + 8)
                    for j in range(4))
        assert len(boxes) == 1, 'sprite %d hitbox differs between shifts' % k
        hit.append(boxes.pop())

    lv_rows = []
    for i, n in enumerate(levels):
        lv = ck.Level(rd('LEVEL%02d.CK1' % n))
        words = map_words(rd("LEVEL%02d.CK1" % n), lv)   # map + 4 rows beyond
        used = sorted(set(words))
        assert len(used) <= 256, 'level %d uses %d tiles' % (n, len(used))
        assert lv.width * (lv.height + 4) <= 8192, 'level %d map too big for the spike' % n
        index = {t: k for k, t in enumerate(used)}
        mid = bytearray(256)
        hi = bytearray(256)
        for k, t in enumerate(used):
            a = VR_TILES + (t if t < head.num_tiles else 0) * 256
            mid[k] = (a >> 8) & 0xFF
            hi[k] = (a >> 16) & 0xFF
        flags = bytearray(256)
        for k, t in enumerate(used):
            flags[k] = (min(wall(info, 'north', t), 3) | (4 if wall(info, 'east', t) else 0)
                        | (8 if wall(info, 'south', t) else 0) | (16 if wall(info, 'west', t) else 0))
        start = [(i_ % lv.width, i_ // lv.width) for i_, v in enumerate(lv.info) if v == 255]
        kx, ky = start[0] if start else (2, 2)
        hdr = bytearray(256)
        hdr[0], hdr[1], hdr[2], hdr[3], hdr[4] = lv.width, lv.height, len(used) & 0xFF, kx, ky
        blob = bytes(hdr) + bytes(mid) + bytes(hi) + bytes(flags) + bytes(index[t] for t in words)
        pieces += list(chunks(VR_LEVELS + i * 0x4000, blob))
        lv_rows.append((n, lv.width, lv.height, len(used)))

    xex = bytearray()
    for a, d in pieces:
        body = struct.pack('<H', len(d)) + bytes([a & 0xFF, (a >> 8) & 0xFF, a >> 16]) + d
        xex += seg(LOADBUF, body)
        xex += seg(0x02E2, struct.pack('<H', init_addr))
    open(os.path.join(out, 'data.xex'), 'wb').write(b'\xff\xff' + bytes(xex))

    # 1bpp font from Keen's 8x8 font, ASCII 32..95
    font = ck.decode_font(head, latch)
    lines = ['; generated by ck1vbxe.py - Keen font, ASCII 32..95, 1 bpp']
    for c in range(32, 96):
        g = font[c]
        rows = []
        for y in range(8):
            b = 0
            for x in range(8):
                if g[y * 8 + x] == 0:        # Keen's font is black on white
                    b |= 0x80 >> x
            rows.append('$%02X' % b)
        lines.append(' dta ' + ','.join(rows) + '   ; %r' % chr(c))
    open(os.path.join(out, 'font.inc'), 'w').write('\n'.join(lines) + '\n')

    lines = ['; generated by ck1vbxe.py - spike levels: Keen level number, width, height',
             'NUM_LEVELS = %d' % len(lv_rows),
             'lv_num   dta ' + ','.join('%d' % r[0] for r in lv_rows),
             'lv_w     dta ' + ','.join('%d' % r[1] for r in lv_rows),
             'lv_h     dta ' + ','.join('%d' % r[2] for r in lv_rows)]
    open(os.path.join(out, 'levels.inc'), 'w').write('\n'.join(lines) + '\n')

    lines = ['; generated by ck1vbxe.py - Keen sprites in VRAM and hitboxes (global units)',
             'NUM_SPR = %d' % len(sp_rows),
             'spr_lo   dta ' + ','.join('$%02X' % (r[0] & 255) for r in sp_rows),
             'spr_mid  dta ' + ','.join('$%02X' % ((r[0] >> 8) & 255) for r in sp_rows),
             'spr_hi   dta ' + ','.join('$%02X' % (r[0] >> 16) for r in sp_rows),
             'spr_w    dta ' + ','.join('%d' % r[1] for r in sp_rows),
             'spr_h    dta ' + ','.join('%d' % r[2] for r in sp_rows)]
    for name, j in (('xl', 0), ('yl', 1), ('xh', 2), ('yh', 3)):
        lines.append('hb_%s_lo dta ' % name + ','.join('$%02X' % (h[j] & 255) for h in hit))
        lines.append('hb_%s_hi dta ' % name + ','.join('$%02X' % ((h[j] >> 8) & 255) for h in hit))
    open(os.path.join(out, 'sprites.inc'), 'w').write('\n'.join(lines) + '\n')

    print('tiles: %d (%d bytes), %d VRAM chunks, data.xex %d bytes'
          % (len(tiles), len(tile_blob), len(pieces), len(xex)))
    for r in lv_rows:
        print('  LEVEL%02d %dx%d, %d distinct tiles' % r)


if __name__ == '__main__':
    lv = [int(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
    main(sys.argv[1], sys.argv[2], int(sys.argv[3], 0), lv)
