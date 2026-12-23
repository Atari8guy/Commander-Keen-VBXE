"""ck1data.py - readers for Commander Keen 1 (v1.31) data files.

Formats (as documented on the Shikadi ModdingWiki and used by the original
engine):
  EGAHEAD.CK1   header + bitmap table + sprite table
  EGALATCH.CK1  4 EGA planes: 8x8 font, 16x16 tiles, bitmaps (LZW if flagged)
  EGASPRIT.CK1  5 planes (4 colour + mask) of sprites (LZW if flagged)
  LEVELnn.CK1   RLEW (0xFEFE) compressed map: header + tile plane + info plane
"""
import struct

# Standard EGA 16-colour palette (RGB)
EGA_PALETTE = [
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
]


# ---------------------------------------------------------------- LZW
def lzw_decompress(src: bytes) -> bytes:
    """Keen 1 LZW: dword output size, word max code width, then MSB-first
    variable-width codes starting at 9 bits. 256 = error, 257 = EOF,
    dictionary entries start at 258."""
    out_size = struct.unpack_from('<I', src, 0)[0]
    max_bits = struct.unpack_from('<H', src, 4)[0]
    pos = 6
    bitbuf = 0
    bitcnt = 0

    def readbits(n):
        nonlocal pos, bitbuf, bitcnt
        while bitcnt < n:
            bitbuf = (bitbuf << 8) | (src[pos] if pos < len(src) else 0)
            pos += 1
            bitcnt += 8
        bitcnt -= n
        v = (bitbuf >> bitcnt) & ((1 << n) - 1)
        bitbuf &= (1 << bitcnt) - 1
        return v

    max_dict = (1 << max_bits) + 1
    dic = [bytes([i]) for i in range(256)] + [None] * (max_dict - 256)
    numbits = 9
    max_index = (1 << numbits) - 1
    dict_index = 258
    add = True
    out = bytearray()

    last = readbits(numbits)
    out += dic[last]
    while len(out) < out_size:
        code = readbits(numbits)
        saved = code
        if code in (256, 257):
            break
        if dic[code] is None:
            code = last
        if add:
            dic[dict_index] = dic[last] + dic[code][:1]
            dict_index += 1
            if dict_index >= max_index:
                if numbits < max_bits:
                    numbits += 1
                    max_index = (1 << numbits) - 1
                elif dict_index >= max_dict - 1:
                    add = False
        out += dic[saved]
        last = saved
    return bytes(out[:out_size])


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
    raw = lzw_decompress(data) if head.latch_compressed else data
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
    raw = lzw_decompress(data) if head.latch_compressed else data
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
