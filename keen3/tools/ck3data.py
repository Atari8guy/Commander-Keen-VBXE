"""ck3data.py - readers for the Commander Keen 3 (v1.31) data files.

It started as the Keen 2 port's ck2data.py. As in Episode 2 the graphics are not
compressed, and the sounds, texts and tile tables are inside KEEN3.EXE, at the
places K1n9_Duk3's STATIC/ripck3.pat gives for v1.31. What differs:
  - 624 tiles, but the tile tables have 715 entries (the last 91 are not used)

  EGAHEAD.CK3   header + bitmap table + sprite table
  EGALATCH.CK3  4 EGA planes: 8x8 font, 16x16 tiles, bitmaps
  EGASPRIT.CK3  5 planes (4 colour + mask) of sprites
  LEVELnn.CK3   RLEW (0xFEFE) compressed map: header + tile plane + info plane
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
    assert not head.latch_compressed, 'compressed graphics: not Keen 3 v1.31'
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
    assert not head.latch_compressed, 'compressed graphics: not Keen 3 v1.31'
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

# Keen 3 v1.31 (the GOG edition): the files the converter reads, with their MD5
V131 = {
    'EGAHEAD.CK3':  '3f7c08d71323b77707e0a771dcee3eaa',
    'EGALATCH.CK3': 'de588c164eae25403a144e2b6f53b4b7',
    'EGASPRIT.CK3': '815739653172d23c3fc839e80c111126',
    'FINALE.CK3':   '47ec73f0d727e756c9158b988a3f9a08',
    'KEEN3.EXE':    '441f21f7b045a8446f8067bb84afb75d',
    'LEVEL01.CK3':  'c5ea5d1e9797c14182afbc18aba63ba8',
    'LEVEL02.CK3':  'a85b95783ad529fca87d07a7dcf7a23e',
    'LEVEL03.CK3':  '8cc6b40384d9c31b280a2aa0f025f958',
    'LEVEL04.CK3':  '76c92ee97b119c416fd692e8fe40a00c',
    'LEVEL05.CK3':  '95ccd6db3c44e6758145136eb8138299',
    'LEVEL06.CK3':  'ffb27e921840f672ad1b4af19eda1c1d',
    'LEVEL07.CK3':  'b7f4590036b56ad6fbeeba1ecb520651',
    'LEVEL08.CK3':  'e1a736a399c001b271d894ef1b380aae',
    'LEVEL09.CK3':  '40ece39678d0f0379bee8f2f6529b0ae',
    'LEVEL10.CK3':  'e7e63cecf3e04600b359181e66b8a5e2',
    'LEVEL11.CK3':  '9b8429fd7aea5a458f2bd45339a87fb7',
    'LEVEL12.CK3':  '0c5217fda750948f21b940a537acccf2',
    'LEVEL13.CK3':  '2537f8cec4914b40515e2deb70e82b9b',
    'LEVEL14.CK3':  '1da7d7388b4e284fd71c16b229c8b689',
    'LEVEL15.CK3':  '8a0d0903810b5a3fc704f6bfbf86b2a8',
    'LEVEL16.CK3':  'dd7716d8f6ff4f0f44d2a923fc7278f3',
    'LEVEL80.CK3':  '6082480ce083fe86663fea3753feea5c',
    'LEVEL81.CK3':  '11af6e2eeeeffe639fe48707c4757aba',
    'LEVEL90.CK3':  '9e2ef055188ec4fbee75a9ead1cfc1c9',
}

# inside the unpacked KEEN3.EXE v1.31 (offset, length)
EMBEDDED = {
    'SOUNDS':   (0x13A70, 0x3F60),
    'HELPTEXT': (0x179D0, 0x7CC),
    'ENDTEXT':  (0x181A0, 0x33C),
    'PREVIEWS': (0x184E0, 0x6E4),
    'STORYTXT': (0x18BD0, 0xC23),
    'TILEINFO': (0x198C8, 0x2184),
}


class DataError(Exception):
    pass


def read_keen3(src):
    """The needed Keen 3 files from a folder or zip: {NAME: bytes}."""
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
        raise DataError('These Commander Keen 3 files are missing from %s:\n  %s' % (src, ' '.join(missing)))
    return found


def bad_files(found):
    """names of the files that are not v1.31"""
    return sorted(n for n in V131 if hashlib.md5(found[n]).hexdigest() != V131[n])


def embedded(exe):
    """the data files linked into KEEN3.EXE: {name: bytes}"""
    from unlzexe import unlz91
    img = unlz91(exe)
    return {k: img[o:o + n] for k, (o, n) in EMBEDDED.items()}


def boss_text(exe):
    """the 23 strings of BossLevelIntro, one after the other in the EXE's data"""
    from unlzexe import unlz91
    img = unlz91(exe)
    out = img[0x1C08D:0x1C08D + 0x400].split(b'\0')[:23]
    assert out[0] == b'No...' and out[22].endswith(b'Clown!"'), 'boss text'
    return out


def fin_text(exe):
    """DoFinale's strings: 11 lines and "The End..." with its 4 blanks"""
    from unlzexe import unlz91
    img = unlz91(exe)
    out = img[0x1C36D:0x1C36D + 0x240].split(b'\0')[:14]
    assert out[0].startswith(b'With Mortimer') and out[11:] == [b'finale.ck3', b'The End...\n For now!\n', b'    '], \
        'ending text'
    return out[:11] + out[12:]


def ship_text(exe):
    """CheckMapKeenTiles' four remarks at the ship (4 + 3 + 4 + 4 lines) and "press a key:"."""
    from unlzexe import unlz91
    img = unlz91(exe)
    out = img[0x1CE04:0x1CE04 + 0x300].split(b'\0')[:17]
    assert out[0].startswith(b'You enter') and out[15:] == [b'\n         press a ', b'key:'], 'ship text'
    return [b''.join(out[a:b]) for a, b in ((0, 4), (4, 7), (7, 11), (11, 15), (15, 17))]


def tile_info(raw, ntiles):
    """TILEINFO: six tables of signed words, one entry per tile"""
    n = len(raw) // 12                           # (715 entries for 624 tiles)
    assert n >= ntiles, 'TILEINFO size'
    ntiles = n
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
        if name.startswith('__'):                 # unused slots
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
    """FINALE.CK3: RLE (dword size; code < $80: next byte code+3 times, else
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
