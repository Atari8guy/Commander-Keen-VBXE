"""ck2dump.py - Milestone 0: dump Keen 2 graphics and levels for inspection.

Usage:  python ck2dump.py <keen2 data dir> <output dir>

Writes:
  tiles.png        all 16x16 tiles, 13 per row, numbered grid
  sprites.png      every sprite on magenta (transparent) with its index
  bitmaps/*.png    title, logos and other full bitmaps
  font.png         8x8 font
  levels/LEVELnn.png   full level render (tiles only)
  levels/LEVELnn.txt   tile numbers (hex) and info plane values
  finale.png       the ending picture
  texts/*.txt      story, help, previews and end text from KEEN2.EXE
  sounds/*.wav     the 42 PC speaker sounds
  report.txt       header values and a summary of every file
"""
import os
import sys
import wave
from PIL import Image, ImageDraw

import ck2data as ck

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


def write_wav(path, vals, rate=22050):
    out, phase, t = bytearray(), 0.0, 0.0
    for d in vals:                             # one PIT divisor per 1/145.6 s
        t += rate / 145.6
        while len(out) < int(t):
            if d:
                phase = (phase + 1193182.0 / d / rate) % 1.0
                out.append(168 if phase < 0.5 else 88)
            else:
                out.append(128)
    with wave.open(path, 'wb') as w:
        w.setparams((1, 1, rate, 0, 'NONE', ''))
        w.writeframes(bytes(out))


def main(src, dst):
    os.makedirs(os.path.join(dst, 'bitmaps'), exist_ok=True)
    os.makedirs(os.path.join(dst, 'levels'), exist_ok=True)
    files = ck.read_keen2(src)
    bad = ck.bad_files(files)
    if bad:
        sys.exit('Not Keen 2 v1.31: ' + ' '.join(bad))
    rd = files.__getitem__
    emb = ck.embedded(files['KEEN2.EXE'])
    rep = []

    head = ck.EgaHead(rd('EGAHEAD.CK2'))
    rep.append('EGAHEAD: latch plane %d bytes, sprite plane %d bytes, compression flags %d'
               % (head.latch_plane_size, head.sprite_plane_size, head.compression))
    rep.append('  %d font chars, %d tiles, %d bitmaps, %d sprites'
               % (head.num_fonts, head.num_tiles, head.num_bitmaps, head.num_sprites))

    latch = ck.load_latch(head, rd('EGALATCH.CK2'))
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

    sprites = ck.decode_sprites(head, rd('EGASPRIT.CK2'))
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
        fn = 'LEVEL%02d.CK2' % n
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

    indexed(320, 200, ck.finale(rd('FINALE.CK2'))).save(os.path.join(dst, 'finale.png'))
    os.makedirs(os.path.join(dst, 'texts'), exist_ok=True)
    for n in ('STORYTXT', 'HELPTEXT', 'PREVIEWS', 'ENDTEXT'):
        open(os.path.join(dst, 'texts', n + '.txt'), 'wb').write(emb[n].split(b'\x1a')[0].replace(b'\x1f', b''))
    os.makedirs(os.path.join(dst, 'sounds'), exist_ok=True)
    snd = ck.sounds(emb['SOUNDS'])
    for k, (name, pri, vals) in enumerate(snd, 1):
        write_wav(os.path.join(dst, 'sounds', '%02d_%s.wav' % (k, name)), vals)
    rep.append('SOUNDS: %d sounds, %s to %s' % (len(snd), snd[0][0], snd[-1][0]))

    open(os.path.join(dst, 'report.txt'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
