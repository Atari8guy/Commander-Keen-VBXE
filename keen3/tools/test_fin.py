"""test_fin.py - the ending in vbxesim against the original's data (KEEN3ACT.C
DoFinale, PhotoFlash).

    python test_fin.py <keen3 dir> <test build dir> atr|car [png dir]

Every picture without a window (the ceremony, the five photos with their bright
palette) is composed from the level, the tiles and the sprites and compared
pixel for pixel, the pictures with a window above it. FINALE.CK3 is compared
whole. The sounds must come in the original's order.
"""
import os
import re
import sys
from types import SimpleNamespace

from PIL import Image

import ck3data as ck
import keen3ref as kr
import mkimage as mk
from titlenav import through_title
from vbxesim import Machine

KEEN, BUILD, MEDIA = sys.argv[1:4]
SHOTS = sys.argv[4] if len(sys.argv) > 4 else None
labels = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        labels[mm.group(2)] = int(mm.group(1), 16)
rd = lambda n: open(os.path.join(KEEN, n), 'rb').read()
head = ck.EgaHead(rd('EGAHEAD.CK3'))
tiles = ck.decode_tiles(head, ck.load_latch(head, rd('EGALATCH.CK3')))
sprites = ck.decode_sprites(head, rd('EGASPRIT.CK3'))
info = ck.tile_info(ck.embedded(rd('KEEN3.EXE'))['TILEINFO'], head.num_tiles)
raw = rd('LEVEL81.CK3')
lv = ck.Level(raw)
anim = mk.anim_tables(info['next'], head.num_tiles)
EGA = [(170 * (c >> 2 & 1) + 85 * (c >> 3), 170 * (c >> 1 & 1) + 85 * (c >> 3), 170 * (c & 1) + 85 * (c >> 3))
       for c in range(16)]
EGA[6] = (170, 85, 0)
PHOTOS = [(19, 5, 58), (3, 8, 60), (5, 8, 60), (20, 5, 58), (8, 8, 60)]
KEENWALKR1, GRUNTRIGHT1 = 0, 67

m = Machine()
m.pokey_irq = True
data = open(os.path.join(BUILD, 'KEEN3.' + MEDIA.upper()), 'rb').read()
(m.boot_atr if MEDIA == 'atr' else m.boot_car)(data)
m.ram[0x270] = m.ram[0x271] = 228
m.ram[0xD20F] = 0xFF


def R(n, k=1):
    return sum(m.ram[labels[n] + i] << (8 * i) for i in range(k))


def screen():
    w, h, rgb = m.render()
    return Image.frombytes('RGB', (w, h), rgb).crop((0, 24, 320, 224))


def scene(photo, bright):
    words = list(mk.map_words(raw, lv))
    if photo is not None:
        x, y, t = PHOTOS[photo]
        words[y * lv.width + x] = t
    me = SimpleNamespace(lv=lv, originx=2 * kr.TG, originy=2 * kr.TG, words=words, gone=False, placed=[],
                         draws=[(224 * 256, 96 * 256, GRUNTRIGHT1), (248 * 256, 104 * 256, KEENWALKR1)],
                         frame_tile=lambda t: anim[t][0], intile=lambda t: mk.wall(info, 'intile', t))
    px = kr.Keen.compose(me, tiles, sprites)
    pal = [EGA[c & 7 | 8] if bright else EGA[c] for c in range(16)] + [EGA[8 if bright else 0]]
    im = Image.new('RGB', (320, 200))
    im.putdata([pal[c] for c in bytes(px)[:320 * 200]])
    return im


refs = {(p, b): scene(p, b) for p in (None, 0, 1, 2, 3, 4) for b in (False, True)}
fin = ck.finale(rd('FINALE.CK3'))
finale = Image.new('RGB', (320, 200))
finale.putdata([EGA[c] for c in fin[:64000]])

through_title(m, R)
while R('GTICKS', 2) < 5 or R('WINUP'):
    m.run_frames(1)
m.ram[0x2FC] = 0x2A                                     # test key E
seen, bad, snds, on = {}, 0, [], 0
last = None
for frame in range(5500):
    m.run_frames(1)
    if m.os_halt:
        sys.exit(m.os_halt)
    a = R('SACT')
    if a and not on:
        snds.append(R('CURPRI'))
    on = a
    if R('MAPMODE') != 3 and frame > 100:
        break
    if frame < 150 or R('VBILOCK'):
        continue
    im = screen()
    b = im.tobytes()
    if b == last:
        continue
    last = b
    name = next((k for k, r in refs.items() if r.tobytes() == b), None)
    if name is None and R('WINUP'):                     # a window: the picture above it
        top = im.crop((0, 0, 320, 136)).tobytes()
        name = next((('window',) + k for k, r in refs.items() if r.crop((0, 0, 320, 136)).tobytes() == top), None)
    if name is None and b == finale.tobytes():
        name = 'finale'
    if name is None and im.getbbox() is None:
        name = 'black'
    if name is None and im.crop((0, 0, 320, 150)).tobytes() == finale.crop((0, 0, 320, 150)).tobytes():
        name = 'the end'


    if name is None:
        if 'the end' in seen:
            name = 'text'
        else:
            bad += 1
            if SHOTS and bad < 9:
                im.save(os.path.join(SHOTS, 'bad_%s_%05d.png' % (MEDIA, frame)))
    if name == 'the end' and seen.get(name, 0) == 60:   # the ball turns: a button
        m.ram[0x284] = 0
        m.run_frames(8)
        m.ram[0x284] = 1
    seen[name] = seen.get(name, 0) + 1
    if name == 'text' and len(snds) >= 7 and not on:
        break
for k in range(5):
    if (k, True) not in seen:
        bad += 1
        print('photo %d not seen' % k)
if 'finale' not in seen or snds[:7] != [250] * 5 + [255, 255]:
    bad += 1
print('ending (%s): %d frames, sounds %s' % (MEDIA, frame, snds))
print(seen)
print('%d wrong, %d writes over an extended bank' % (bad, m.leaks))
sys.exit(bad + m.leaks > 0)
