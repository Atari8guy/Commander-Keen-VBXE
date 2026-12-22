"""ck2data.py - readers for the Commander Keen 2 (v1.31) data files.

Copied from the Keen 1 port's ck1data.py. What differs in Episode 2:
  - EGALATCH.CK2 and EGASPRIT.CK2 are not compressed (Keen 1's are LZW)
  - the sounds, texts and tile tables are all inside KEEN2.EXE, at the
    places K1n9_Duk3's STATIC/ripck2.pat gives for v1.31

  EGAHEAD.CK2   header + bitmap table + sprite table
  EGALATCH.CK2  4 EGA planes: 8x8 font, 16x16 tiles, bitmaps
  EGASPRIT.CK2  5 planes (4 colour + mask) of sprites
  LEVELnn.CK2   RLEW (0xFEFE) compressed map: header + tile plane + info plane
"""
import hashlib
import os
import struct
import zipfile

# Standard EGA 16-colour palette (RGB)
EGA_PALETTE = [
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
]


# ---------------------------------------------------------------- RLEW
def rlew_decompress(src: bytes, key=0xFEFE):
    out_bytes = struct.unpack_from('<I', src, 0)[0]
    words = []
    i = 4
    while len(words) * 2 < out_bytes:
        w = struct.unpack_from('<H', src, i)[0]
        if w == key:
            count, value = struct.unpack_from('<HH', src, i + 2)
            words.extend([value] * count)
            i += 6
        else:
            words.append(w)
            i += 2
    return words


# ---------------------------------------------------------------- header
class EgaHead:
    def __init__(self, data: bytes):
        self.raw = data
        (self.latch_plane_size, self.sprite_plane_size,
         self.bitmap_table_start, self.sprite_table_start) = struct.unpack_from('<IIII', data, 0)
        self.num_fonts = struct.unpack_from('<H', data, 16)[0]
        self.font_location = struct.unpack_from('<I', data, 18)[0]
        self.num_tiles = struct.unpack_from('<H', data, 28)[0]
        self.tile_location = struct.unpack_from('<I', data, 30)[0]
        self.num_bitmaps = struct.unpack_from('<H', data, 34)[0]
        self.bitmap_location = struct.unpack_from('<I', data, 36)[0]
        self.num_sprites = struct.unpack_from('<H', data, 40)[0]
        self.sprite_location = struct.unpack_from('<I', data, 42)[0]
        self.compression = struct.unpack_from('<H', data, 46)[0]

        self.bitmaps = []
        for i in range(self.num_bitmaps):
            o = self.bitmap_table_start + 16 * i
            wb, h, loc = struct.unpack_from('<HHI', data, o)
            name = data[o + 8:o + 16].split(b'\0')[0].decode('ascii', 'replace').strip()
            self.bitmaps.append(dict(width=wb * 8, height=h, location=loc, name=name))

        self.sprites = []
        for i in range(self.num_sprites):
            o = self.sprite_table_start + 128 * i
            wb, h, loc_off, loc, hl, hu, hr, hb = struct.unpack_from('<HHHHhhhh', data, o)
            name = data[o + 16:o + 28].split(b'\0')[0].decode('ascii', 'replace').strip()
            self.sprites.append(dict(width=wb * 8, height=h, loc_off=loc_off, location=loc,
                                     hitbox=(hl >> 8, hu >> 8, hr >> 8, hb >> 8), name=name))

    @property
    def latch_compressed(self):
        return bool(self.compression & 2)


def _plane_bits(buf, offset, count_pixels):
    """Yield count_pixels bits MSB-first starting at byte offset."""
    for i in range(count_pixels):
        yield (buf[offset + (i >> 3)] >> (7 - (i & 7))) & 1


def load_latch(head: EgaHead, data: bytes) -> bytes:
    assert not head.latch_compressed, 'compressed graphics: not Keen 2 v1.31'
    raw = data
    assert len(raw) >= head.latch_plane_size * 4, 'latch data too short'
    return raw


def decode_tiles(head: EgaHead, latch: bytes):
    """Return list of 16x16 tiles, each a bytes of 256 EGA colour indices."""
    ps = head.latch_plane_size
    n = head.num_tiles
    tiles = [bytearray(256) for _ in range(n)]
    for p in range(4):
        base = p * ps + head.tile_location
        for t in range(n):
            tb = base + t * 32
            tile = tiles[t]
            for y in range(16):
                b0, b1 = latch[tb + y * 2], latch[tb + y * 2 + 1]
                row = (b0 << 8) | b1
                for x in range(16):
                    if row & (0x8000 >> x):
                        tile[y * 16 + x] |= 1 << p
    return [bytes(t) for t in tiles]


def decode_font(head: EgaHead, latch: bytes):
    ps = head.latch_plane_size
    chars = [bytearray(64) for _ in range(head.num_fonts)]
    for p in range(4):
        base = p * ps + head.font_location
        for c in range(head.num_fonts):
            for y in range(8):
                b = latch[base + c * 8 + y]
                for x in range(8):
                    if b & (0x80 >> x):
                        chars[c][y * 8 + x] |= 1 << p
    return [bytes(c) for c in chars]


def decode_bitmaps(head: EgaHead, latch: bytes):
    ps = head.latch_plane_size
    out = []
    for bm in head.bitmaps:
        w, h = bm['width'], bm['height']
        px = bytearray(w * h)
        for p in range(4):
            base = p * ps + head.bitmap_location + bm['location']
            for i in range(w * h):
                if latch[base + (i >> 3)] & (0x80 >> (i & 7)):
                    px[i] |= 1 << p
        out.append(dict(bm, pixels=bytes(px)))
    return out


def decode_sprites(head: EgaHead, data: bytes):
    """Return list of sprites with 'pixels' (EGA colour) and 'mask' (1 = opaque; the file stores 1 = transparent)."""
    assert not head.latch_compressed, 'compressed graphics: not Keen 2 v1.31'
    raw = data
    ps = head.sprite_plane_size
    out = []
    for sp in head.sprites:
        w, h = sp['width'], sp['height']
        px = bytearray(w * h)
        mask = bytearray(w * h)
        start = sp['location'] * 16 + sp['loc_off']
        for p in range(5):
            base = p * ps + start
            for i in range(w * h):
                bit = (raw[base + (i >> 3)] >> (7 - (i & 7))) & 1
                if p < 4:
                    if bit:
                        px[i] |= 1 << p
                else:
                    mask[i] = bit ^ 1
        out.append(dict(sp, pixels=bytes(px), mask=bytes(mask)))
    return out


# ---------------------------------------------------------------- levels
class Level:
    def __init__(self, data: bytes):
        words = rlew_decompress(data)
        self.width, self.height, self.num_planes = words[0], words[1], words[2]
        self.header = words[:16]
        self.plane_bytes = words[7]
        pw = self.plane_bytes // 2
        n = self.width * self.height
        self.tiles = words[16:16 + n]
        self.info = words[16 + pw:16 + pw + n]
        assert len(self.tiles) == n and len(self.info) == n, 'level planes truncated'

    def tile(self, x, y):
        return self.tiles[y * self.width + x]


# ---------------------------------------------------------------- the player's files
LEVELS = list(range(1, 17))
WORLDMAP, ENDINGMAP, TITLEMAP = 80, 81, 90

# Keen 2 v1.31 (the GOG edition): the files the converter reads, with their MD5
V131 = {
    'EGAHEAD.CK2':  '0311f19326f87f4bcd95472d3a5f8e19',
    'EGALATCH.CK2': '11369fa63d5219ec9acba66f405a8781',
    'EGASPRIT.CK2': '2247c907e819be12fcb510d4d48b0a28',
    'FINALE.CK2':   '0b409a80da8b8883f48c7742014d62f9',
    'KEEN2.EXE':    'ebb6a4a7df66063510996ebacc527fa7',
    'LEVEL01.CK2':  '6f5537332f39059d0e52e912a7e74a41',
    'LEVEL02.CK2':  'b9ed4769f2a61d13885695d24f4cf970',
    'LEVEL03.CK2':  'be0263f823071224055c42b3a5c12345',
    'LEVEL04.CK2':  'bab08532f4ba08aada35474638d7d419',
    'LEVEL05.CK2':  '1cf3b6bce9c81b035d0258143d91e9a4',
    'LEVEL06.CK2':  '403329b71eeeb9c4779228c7016e4a93',
    'LEVEL07.CK2':  '20448c54ba554785fd479263055a8774',
    'LEVEL08.CK2':  '62089b7d0bb4cc42cb8a0d8cdd6a32f4',
    'LEVEL09.CK2':  'b6b5d0d1c839ff7c2f4bd7fea5177e6f',
    'LEVEL10.CK2':  'a3bb533ac0081d5af7f303de3f9ace2a',
    'LEVEL11.CK2':  'c0a33cd02ad8d04e9585d5b7973df61c',
    'LEVEL12.CK2':  '9776199572df8db0e9d69157c9e20118',
    'LEVEL13.CK2':  '2544ec5775dedfa8aa759ceec7ea9970',
    'LEVEL14.CK2':  'c202b8ee85e53b8c075f9f0e45bee6c7',
    'LEVEL15.CK2':  '00e702807a84301b080df1523262b7a6',
    'LEVEL16.CK2':  '14c93e7541131a9e7d1e6fb4f57c6ecf',
    'LEVEL80.CK2':  'a84553d13129d9dad84e04044c83e83d',
    'LEVEL81.CK2':  'd314118e316d393060e9fa4906b8026b',
    'LEVEL90.CK2':  '88c826e6c27b2762e482b2c732eade38',
}

# inside the unpacked KEEN2.EXE v1.31 (offset, length)
EMBEDDED = {
    'SOUNDS':   (0x12730, 0x310A),
    'ENDTEXT':  (0x15840, 0x37C),
    'HELPTEXT': (0x15BC0, 0x7DE),
    'PREVIEWS': (0x163A0, 0x715),
    'STORYTXT': (0x16AC0, 0xC98),
    'TILEINFO': (0x17828, 0x204C),
}


class DataError(Exception):
    pass


def read_keen2(src):
    """The needed Keen 2 files from a folder or zip: {NAME: bytes}."""
    found = {}
    if os.path.isfile(src) and zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                name = os.path.basename(info.filename).upper()
                if name in V131 and name not in found:
                    found[name] = z.read(info)
    elif os.path.isdir(src):
        for base, _, files in os.walk(src):
            for f in files:
                if f.upper() in V131 and f.upper() not in found:
                    with open(os.path.join(base, f), 'rb') as fh:
                        found[f.upper()] = fh.read()
    else:
        raise DataError('%s is not a folder or a zip file.' % src)
    missing = sorted(set(V131) - set(found))
    if missing:
        raise DataError('These Commander Keen 2 files are missing from %s:\n  %s' % (src, ' '.join(missing)))
    return found


def bad_files(found):
    """names of the files that are not v1.31"""
    return sorted(n for n in V131 if hashlib.md5(found[n]).hexdigest() != V131[n])


def embedded(exe):
    """the data files linked into KEEN2.EXE: {name: bytes}"""
    from unlzexe import unlz91
    img = unlz91(exe)
    return {k: img[o:o + n] for k, (o, n) in EMBEDDED.items()}


def tile_info(raw, ntiles):
    """TILEINFO: six tables of signed words, one entry per tile"""
    assert len(raw) == ntiles * 12, 'TILEINFO size'
    names = ['next', 'intile', 'north', 'east', 'south', 'west']
    return {n: struct.unpack_from('<%dh' % ntiles, raw, k * ntiles * 2) for k, n in enumerate(names)}


def sounds(raw):
    """[(name, priority, [PIT divisor per 1/145.6 s, 0 = rest])], sound 1 first"""
    out = []
    assert raw[:3] == b'SND'
    i = 1
    while True:
        off, pri, _rate = struct.unpack_from('<HBB', raw, i * 16)
        first = struct.unpack_from('<H', raw, 16)[0]
        if i * 16 >= first:
            break
        name = raw[i * 16 + 4:i * 16 + 16].split(b'\0')[0].decode('ascii')
        if name.startswith('__'):                 # unused slots after EARTHPOW
            break
        vals, q = [], off
        while True:
            d = struct.unpack_from('<H', raw, q)[0]
            q += 2
            if d == 0xFFFF:
                break
            vals.append(d)
        out.append((name, pri, vals))
        i += 1
    return out


def finale(raw):
    """FINALE.CK2: RLE (dword size; code < $80: next byte code+3 times, else
    code-$7F literal bytes) -> 4 planes $2000 apart -> 320x200 colour indices"""
    size = struct.unpack_from('<I', raw, 0)[0]
    out, i = bytearray(), 4
    while len(out) < size:
        c = raw[i]
        i += 1
        if c < 0x80:
            out += bytes([raw[i]]) * (c + 3)
            i += 1
        else:
            out += raw[i:i + c - 0x7F]
            i += c - 0x7F
    pix = bytearray(320 * 200)
    for p in range(4):
        for k in range(8000):
            b = out[p * 0x2000 + k]
            for bit in range(8):
                if b & (0x80 >> bit):
                    pix[k * 8 + bit] |= 1 << p
    return bytes(pix)
