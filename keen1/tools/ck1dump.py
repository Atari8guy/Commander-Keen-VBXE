"""ck1dump.py - Milestone 0: dump Keen 1 graphics and levels for inspection.

Usage:  python ck1dump.py <keen1 data dir> <output dir>

Writes:
  tiles.png        all 16x16 tiles, 13 per row, numbered grid
  sprites.png      every sprite on magenta (transparent) with its index
  bitmaps/*.png    title, logos and other full bitmaps
  font.png         8x8 font
  levels/LEVELnn.png   full level render (tiles only)
  levels/LEVELnn.txt   tile numbers (hex) and info plane values
  report.txt       header values and a summary of every file
"""
import os
import sys
from PIL import Image, ImageDraw

import ck1data as ck

PAL = [c for rgb in ck.EGA_PALETTE for c in rgb] + [255, 0, 255] + [0] * (3 * 239)
TRANSPARENT = 16


def indexed(w, h, pixels):
    im = Image.frombytes('P', (w, h), bytes(pixels))
    im.putpalette(PAL)
    return im


def sheet(items, cols, cw, ch, scale=1, gap=1):
    rows = (len(items) + cols - 1) // cols
    im = Image.new('P', (cols * (cw + gap), rows * (ch + gap)), 8)
    im.putpalette(PAL)
    for i, it in enumerate(items):
        im.paste(it, ((i % cols) * (cw + gap), (i // cols) * (ch + gap)))
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    return im


def main(src, dst):
    os.makedirs(os.path.join(dst, 'bitmaps'), exist_ok=True)
    os.makedirs(os.path.join(dst, 'levels'), exist_ok=True)
    rd = lambda n: open(os.path.join(src, n), 'rb').read()
    rep = []

    head = ck.EgaHead(rd('EGAHEAD.CK1'))
    rep.append('EGAHEAD: latch plane %d bytes, sprite plane %d bytes, compression flags %d'
               % (head.latch_plane_size, head.sprite_plane_size, head.compression))
    rep.append('  %d font chars, %d tiles, %d bitmaps, %d sprites'
               % (head.num_fonts, head.num_tiles, head.num_bitmaps, head.num_sprites))

    latch = ck.load_latch(head, rd('EGALATCH.CK1'))
    rep.append('EGALATCH: decompressed to %d bytes (expected %d)'
               % (len(latch), head.latch_plane_size * 4))

    tiles = ck.decode_tiles(head, latch)
    timgs = [indexed(16, 16, t) for t in tiles]
    sh = sheet(timgs, 13, 16, 16, scale=2, gap=1).convert('RGB')
    d = ImageDraw.Draw(sh)
    for i in range(len(tiles)):
        x, y = (i % 13) * 34, (i // 13) * 34
        d.text((x + 1, y + 1), str(i), fill=(255, 255, 255))
    sh.save(os.path.join(dst, 'tiles.png'))

    font = ck.decode_font(head, latch)
    sheet([indexed(8, 8, c) for c in font], 32, 8, 8, scale=3).save(os.path.join(dst, 'font.png'))

    for bm in ck.decode_bitmaps(head, latch):
        indexed(bm['width'], bm['height'], bm['pixels']).save(
            os.path.join(dst, 'bitmaps', bm['name'] + '.png'))
    rep.append('  bitmaps: ' + ', '.join('%s %dx%d' % (b['name'], b['width'], b['height'])
                                        for b in head.bitmaps))

    sprites = ck.decode_sprites(head, rd('EGASPRIT.CK1'))
    simgs = []
    for sp in sprites:
        px = bytes(p if m else TRANSPARENT for p, m in zip(sp['pixels'], sp['mask']))
        simgs.append(indexed(sp['width'], sp['height'], px))
    mw = max(s['width'] for s in sprites)
    mh = max(s['height'] for s in sprites)
    ssheet = sheet(simgs, 10, mw, mh + 10, scale=2, gap=2).convert('RGB')
    d = ImageDraw.Draw(ssheet)
    for i in range(len(sprites)):
        d.text(((i % 10) * (mw + 2) * 2, (i // 10) * (mh + 12) * 2 + mh * 2 + 2),
               str(i), fill=(255, 255, 0))
    ssheet.save(os.path.join(dst, 'sprites.png'))
    rep.append('EGASPRIT: %d sprites decoded; first %s, last %s'
               % (len(sprites), sprites[0]['name'], sprites[-1]['name']))

    rep.append('LEVELS:')
    for n in list(range(1, 17)) + [80, 81, 90]:
        fn = 'LEVEL%02d.CK1' % n
        if not os.path.exists(os.path.join(src, fn)):
            continue
        lv = ck.Level(rd(fn))
        im = Image.new('P', (lv.width * 16, lv.height * 16))
        im.putpalette(PAL)
        bad = 0
        for y in range(lv.height):
            for x in range(lv.width):
                t = lv.tile(x, y)
                if t >= len(timgs):
                    bad += 1
                    continue
                im.paste(timgs[t], (x * 16, y * 16))
        im.save(os.path.join(dst, 'levels', 'LEVEL%02d.png' % n))
        with open(os.path.join(dst, 'levels', 'LEVEL%02d.txt' % n), 'w') as f:
            f.write('LEVEL%02d  %d x %d tiles\n\nTILE PLANE (hex)\n' % (n, lv.width, lv.height))
            for y in range(lv.height):
                f.write(' '.join('%03x' % lv.tile(x, y) for x in range(lv.width)) + '\n')
            f.write('\nINFO PLANE (hex, 0 shown as .)\n')
            for y in range(lv.height):
                f.write(' '.join(('%04x' % v if v else '   .')
                                 for v in lv.info[y * lv.width:(y + 1) * lv.width]) + '\n')
        used = len(set(lv.tiles))
        rep.append('  %s %3d x %3d, %3d distinct tiles, %d out-of-range'
                   % (fn, lv.width, lv.height, used, bad))

    open(os.path.join(dst, 'report.txt'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
