"""ck4dump.py - writes the Keen 4 graphics and levels as PNGs, to look at.
Needs Pillow. The pictures hold id Software's graphics: don't publish them.

Usage:  python ck4dump.py <Keen 4 folder or zip> <output folder>
"""
import os
import sys

from PIL import Image

import ck4data as ck

KEY = (255, 0, 255)                      # see-through


def image(w, h, px):
    return Image.frombytes('RGB', (w, h), b''.join(bytes(KEY if v == 255 else ck.EGA_PALETTE[v]) for v in px))


def sheet(tiles, across=18):
    im = Image.new('RGB', (across * 16, (len(tiles) + across - 1) // across * 16), KEY)
    for i, px in enumerate(tiles):
        if px:
            im.paste(image(16, 16, px), (i % across * 16, i // across * 16))
    return im


def main(src, out):
    k = ck.Keen(src)
    for d in ('sprites', 'levels'):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    sheet([k.tile16(t) for t in range(ck.TILES16[1])]).save(os.path.join(out, 'tiles_back.png'))
    sheet([k.tile16m(t) for t in range(ck.TILES16M[1])]).save(os.path.join(out, 'tiles_fore.png'))
    for s in range(ck.SPRITES[1]):
        if k.ghead[ck.SPRITES[0] + s] != 0xFFFFFF:
            w, h, px = k.sprite(s)
            if w and h:
                image(w, h, px).save(os.path.join(out, 'sprites', '%03d.png' % s))
    for n in range(25):
        lv = k.level(n)
        if not lv:
            continue
        buf = Image.new('RGB', (lv.w * 16, lv.h * 16))
        back, fore = {}, {}
        for i, (b, f) in enumerate(zip(lv.back, lv.fore)):
            at = (i % lv.w * 16, i // lv.w * 16)
            if b not in back:
                p = k.tile16(b)
                back[b] = image(16, 16, p) if p else None
            if back[b]:
                buf.paste(back[b], at)
            if f and f not in fore:
                p = k.tile16m(f)
                fore[f] = (image(16, 16, p), Image.frombytes('L', (16, 16), bytes(0 if v == 255 else 255 for v in p))) if p else None
            if f and fore[f]:
                buf.paste(fore[f][0], at, fore[f][1])
        buf.save(os.path.join(out, 'levels', '%02d.png' % n))
        print('level %2d: %s' % (n, lv.name))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        main(sys.argv[1], sys.argv[2])
    except ck.DataError as e:
        sys.exit(str(e))
