"""ck4data.py - readers for the Commander Keen 4 (v1.4 EGA) data files.

Keen 4 is another program than Keen 1-3, with other files. The tables the
original keeps inside its program (graphics, map and sound headers, Huffman
dictionaries, tile properties, sprite sequences) are read from the unpacked
KEEN4E.EXE (LZEXE), at the places below for v1.4 EGA.

  EGAGRAPH.CK4  Huffman compressed chunks: pictures, sprites, 16x16 tiles
  GAMEMAPS.CK4  levels, Carmack and RLEW compressed: background, foreground
                and info plane
  AUDIO.CK4     sounds and music (not used yet)
"""
import os
import struct
import zipfile
import zlib

from unlzexe import unlz91

# Standard EGA 16-colour palette (RGB)
EGA_PALETTE = [
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
]

# CRC-32 of the v1.4 EGA files, and of the unpacked program
V14 = {'KEEN4E.EXE': 0x6646b983, 'EGAGRAPH.CK4': 0x4acfd648, 'GAMEMAPS.CK4': 0xe553f51f, 'AUDIO.CK4': 0x4ac87d4a}
IMAGE_CRC = 0x9de39b41

# offsets in the unpacked program
X_EGAHEAD, X_MAPHEAD, X_TILEINFO, X_EGADICT = 0x21080, 0x24830, 0x249C2, 0x358F6
X_DATASEG = 0x2EE70
# graphics chunks: first number, count
NUM_CHUNKS = 4751
PICS, MPICS, SPRITES = (6, 115), (121, 3), (124, 397)
TILES8, TILES8M, TILES16, TILES16M = (521, 104), (522, 20), (523, 1296), (1819, 2916)


class DataError(Exception):
    pass


def read_keen4(src):
    """{NAME: bytes} of the Keen 4 files, from a folder (searched) or a zip"""
    out = {}
    if os.path.isdir(src):
        for root, dirs, files in os.walk(src):
            dirs.sort()
            for f in sorted(files):
                if f.upper() in V14 and f.upper() not in out:
                    with open(os.path.join(root, f), 'rb') as h:
                        out[f.upper()] = h.read()
    elif zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            for i in sorted(z.namelist()):
                b = i.replace('\\', '/').split('/')[-1].upper()
                if b in V14 and b not in out:
                    out[b] = z.read(i)
    else:
        raise DataError('%s is not a folder or a zip file.' % src)
    miss = [w for w in V14 if w not in out]
    if miss:
        raise DataError('These Commander Keen 4 files are missing: %s' % ' '.join(miss))
    return out


def bad_files(files):
    """names of the files that don't match v1.4 EGA"""
    return [f for f, c in V14.items() if zlib.crc32(files[f]) != c]


def huff(src, size, tree):
    """the Huffman code of the graphics and sound files: bits from the lowest up, 255 nodes, root 254"""
    out = bytearray()
    node = 254
    for b in src:
        for _ in range(8):
            v = tree[node][b & 1]
            b >>= 1
            if v < 256:
                out.append(v)
                if len(out) == size:
                    return bytes(out)
                node = 254
            else:
                node = v - 256
    raise DataError('a compressed chunk ends too early')


def carmack(src, size):
    """size = bytes wanted"""
    out, p = [], 0
    while len(out) * 2 < size:
        lo, hi = src[p], src[p + 1]
        p += 2
        if hi in (0xA7, 0xA8):
            if lo == 0:
                out.append(src[p] | hi << 8)
                p += 1
                continue
            if hi == 0xA7:
                q = len(out) - src[p]
                p += 1
            else:
                q = src[p] | src[p + 1] << 8
                p += 2
            for i in range(lo):
                out.append(out[q + i])
        else:
            out.append(lo | hi << 8)
    return out


def rlew(words, size, tag):
    out, i = [], 0
    while len(out) * 2 < size:
        w = words[i]
        i += 1
        if w == tag:
            out += [words[i + 1]] * words[i]
            i += 2
        else:
            out.append(w)
    return out


class Level:
    pass


class Keen:
    """all of the episode's data, from a folder, a zip or read_keen4's result"""
    def __init__(self, src):
        f = src if isinstance(src, dict) else read_keen4(src)
        self.exe = im = bytes(unlz91(f['KEEN4E.EXE']))
        if zlib.crc32(im) != IMAGE_CRC:
            raise DataError('The unpacked KEEN4E.EXE is not v1.4 EGA.')
        self.gtree = [struct.unpack_from('<2H', im, X_EGADICT + 4 * i) for i in range(255)]
        self.ghead = [int.from_bytes(im[X_EGAHEAD + 3 * i:X_EGAHEAD + 3 * i + 3], 'little') for i in range(NUM_CHUNKS + 1)]
        self.graph, self.maps = f['EGAGRAPH.CK4'], f['GAMEMAPS.CK4']
        a, b = TILES16[1], TILES16M[1]                # tile properties, one byte each
        cut = lambda k, c: im[X_TILEINFO + k:X_TILEINFO + k + c]
        self.back_time, self.back_next = cut(0, a), struct.unpack('%db' % a, cut(a, a))
        self.top, self.right, self.bottom, self.left = (cut(2 * a + i * b, b) for i in range(4))
        self.fore_next = struct.unpack('%db' % b, cut(2 * a + 4 * b, b))
        self.misc, self.fore_time = cut(2 * a + 5 * b, b), cut(2 * a + 6 * b, b)
        self.picdim, self.mpicdim = self._table(0, PICS[1]), self._table(1, MPICS[1])
        s = self.chunk(2)
        self.sprites = [struct.unpack_from('<2H6h', s, 18 * i) for i in range(SPRITES[1])]
        # (width in bytes, height, origin x, y, hitbox x1, y1, x2, y2 in 1/16 pixels)

    def _table(self, c, count):
        d = self.chunk(c)
        return [struct.unpack_from('<2H', d, 4 * i) for i in range(count)]

    def chunk(self, c):
        """graphics chunk c, unpacked; None if the file leaves it out"""
        p = self.ghead[c]
        if p == 0xFFFFFF:
            return None
        q = next((x for x in self.ghead[c + 1:] if x != 0xFFFFFF), len(self.graph))
        if c == TILES8[0]:
            size = 32 * TILES8[1]
        elif c == TILES8M[0]:
            size = 40 * TILES8M[1]
        elif TILES16[0] <= c < sum(TILES16):
            size = 128
        elif TILES16M[0] <= c < sum(TILES16M):
            size = 160
        else:
            size = struct.unpack_from('<I', self.graph, p)[0]
            p += 4
        return huff(self.graph[p:q], size, self.gtree)

    @staticmethod
    def planes(d, wb, h, masked):
        """EGA planes -> bytes 0-15, 255 = see-through"""
        n, out = wb * h, bytearray()
        o = n if masked else 0
        for i in range(n):
            pl = [d[o + k * n + i] for k in range(4)]
            m = d[i] if masked else 0
            for b in (128, 64, 32, 16, 8, 4, 2, 1):
                out.append(255 if m & b else sum(1 << k for k in range(4) if pl[k] & b))
        return bytes(out)

    def tile16(self, t):
        d = self.chunk(TILES16[0] + t)
        return self.planes(d, 2, 16, False) if d else None

    def tile16m(self, t):
        d = self.chunk(TILES16M[0] + t)
        return self.planes(d, 2, 16, True) if d else None

    def sprite(self, s):
        """(width, height, pixels) or None"""
        d = self.chunk(SPRITES[0] + s)
        w, h = self.sprites[s][:2]
        return (w * 8, h, self.planes(d, w, h, True)) if d else None

    def picture(self, p, masked=False):
        d = self.chunk((MPICS if masked else PICS)[0] + p)
        w, h = (self.mpicdim if masked else self.picdim)[p]
        return (w * 8, h, self.planes(d, w, h, masked)) if d else None

    def level(self, n):
        im = self.exe
        tag, = struct.unpack_from('<H', im, X_MAPHEAD)
        o, = struct.unpack_from('<I', im, X_MAPHEAD + 2 + 4 * n)
        if o in (0, 0xFFFFFFFF):
            return None
        h = struct.unpack_from('<3I3H2H16s', self.maps, o)
        lv = Level()
        lv.n, lv.w, lv.h, lv.name = n, h[6], h[7], h[8].split(b'\0')[0].decode('latin1')
        pl = []
        for p, c in zip(h[:3], h[3:6]):
            d = self.maps[p:p + c]
            w = carmack(d[2:], struct.unpack_from('<H', d)[0])
            pl.append(rlew(w[1:], w[0], tag))
        lv.back, lv.fore, lv.info = pl
        return lv
