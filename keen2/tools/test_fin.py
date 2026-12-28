"""test_fin.py - both endings in vbxesim, picture by picture against the
original's formulas (KEEN2ACT.C TheEarthExplodes and DoFinale).

    python test_fin.py <keen2 dir> <build dir> atr|car boom|good [png dir]

Every step of the two flights, of the explosion and of the Vorticon ship is
composed from the level, the sprites and the C source's arithmetic and
compared pixel for pixel. The text windows go to PNG files to be looked at.
"""
import os
import re
import sys
from types import SimpleNamespace

from PIL import Image

import ck2data as ck
import keen2ref as kr
import mkimage as mk
from titlenav import through_title
from vbxesim import Machine

KEEN, BUILD, MEDIA, WHICH = sys.argv[1:5]
SHOTS = sys.argv[5] if len(sys.argv) > 5 else None
labels = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        labels[mm.group(2)] = int(mm.group(1), 16)
rd = lambda n: open(os.path.join(KEEN, n), 'rb').read()
head = ck.EgaHead(rd('EGAHEAD.CK2'))
tiles = ck.decode_tiles(head, ck.load_latch(head, rd('EGALATCH.CK2')))
sprites = ck.decode_sprites(head, rd('EGASPRIT.CK2'))
info = ck.tile_info(ck.embedded(rd('KEEN2.EXE'))['TILEINFO'], head.num_tiles)
raw = rd('LEVEL81.CK2')
lv = ck.Level(raw)
words = mk.map_words(raw, lv)
anim = mk.anim_tables(info['next'], len(info['next']))
m = Machine()
data = open(os.path.join(BUILD, 'KEEN2.ATR' if MEDIA == 'atr' else 'KEEN2.CAR'), 'rb').read()
(m.boot_atr if MEDIA == 'atr' else m.boot_car)(data)
m.ram[0x270] = m.ram[0x271] = 228
m.ram[0xD20F] = 0xFF
BANK1 = 0x4000 * (1 if not m.u1mb else ((0xE7 >> 2) & 3) | (((0xE7 >> 5) & 7) << 2) | (1 << 5))


def R(n, k=1):
    a = labels[n]
    if a >= 0x4000 and a < 0x8000:                       # a variable in the map bank
        return sum(m.xram[BANK1 + a - 0x4000 + i] << (8 * i) for i in range(k))
    return sum(m.ram[a + i] << (8 * i) for i in range(k))


T, P = 4096, 256
FIRE, CHUNK, LIL, LAME, SHIP, SHOT = 60, 64, 68, 72, 132, 58
EXPL = [0, 0, 1, 1, 2, 2, 3, 3, 2, 2, 3, 3, 2, 2, 3, 3, 2, 2, 1, 1, 0, 0] + [-1] * 57
EX, EY = [2, 1, 3, 1, 3, 0, 2, 2, 4], [2, 1, 1, 3, 3, 2, 0, 4, 2]


def boom(n):
    """TheEarthExplodes, step n: sprites in drawing order"""
    ex, ey, d = 47 * T, 22 * T, []
    f = (n // 2) % 4
    if n >= 15:
        k = 10 * P * (n - 15)
        for a, b in ((k // 2, k), (k, k // 2)):
            d += [(ex - a, ey - b, f + LIL), (ex + a + T, ey - b, f + LIL),
                  (ex - a, ey + b + T, f + LIL), (ex + a + T, ey + b + T, f + LIL)]
    if n >= 20:
        k = ((n - 20) << 3) * P
        d += [(ex - k, ey - k, f + CHUNK), (ex + k + T, ey - k, f + CHUNK),
              (ex - k, ey + k + T, f + CHUNK), (ex + k + T, ey + k + T, f + CHUNK)]
    for i in range(9):
        s = n - 2 * i
        if s >= 0 and EXPL[s] != -1:
            d.append(((EX[i] + 94) * T // 2, (EY[i] + 44) * T // 2, EXPL[s] + FIRE))
    return d


def expected(kind, n):
    w = list(words)
    if kind == 'shot':
        x, y = n * (41 * T) // 20 + 6 * T, n * (17 * T) // 20 + 5 * T
        return x - 6 * T, y - 5 * T, [(x, y, n % 2 + SHOT)], w
    if kind == 'boom':
        if n >= 20:
            for i in range(9):
                w[(22 + i // 3) * lv.width + 47 + i % 3] = 155
        return 41 * T, 17 * T, boom(n), w
    if kind == 'ship':
        x, y = n * (648 * P) // 120 + 7 * T, n * (312 * P) // 120 + 3 * T
        return x - 7 * T, y - 3 * T, [(x, y, SHIP)], w
    return 0, 12 * T, [(10 * T - (n + 1) * P, 17 * T - (n + 1) * P, LAME)], w


def compose(kind, n):
    ox, oy, draws, w = expected(kind, n)
    it = R('INTTIME', 2)
    me = SimpleNamespace(lv=lv, originx=ox, originy=oy, words=w, gone=False, placed=[], draws=draws,
                         frame_tile=lambda t: anim[t][(it >> 4) & 3],
                         intile=lambda t: mk.wall(info, 'intile', t))
    return kr.Keen.compose(me, tiles, sprites)


def shot(name):
    if SHOTS:
        w, h, rgb = m.render()
        Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, '%s_%s.png' % (WHICH, name)))


def idle():
    w = labels['WAIT']
    for _ in range(3000000):
        if w <= m.mpu.pc < w + 4 and not R('VBILOCK'):
            return True
        m.step()
    return False


through_title(m, R)
for _ in range(2000):
    m.run_frames(1)
    if R('MAPMODE') == 1 and not R('VBILOCK') and not R('WINUP') and not R('SHOWLV'):
        break
m.ram[0x2FC] = 0x16 if WHICH == 'boom' else 0x2A
seen, bad, windows, path, last = {}, 0, 0, 0, None
frames = skipped = 0
snd, texts = [], 0
prevwin = (0, 0)
while frames < 20000:
    m.run_frames(1)
    frames += 1
    if m.os_halt:
        sys.exit(m.os_halt)
    if R('MAPMODE') != 3:
        if seen:
            break
        continue
    if not idle():                                        # (the end text waits for a key)
        shot('text')
        texts += 1
        m.ram[0x284] = 0
        m.run_frames(6)
        m.ram[0x284] = 1
        m.run_frames(6)
        frames += 12
        continue
    mode = R('FMODE')
    if mode == 3:
        prevwin = (R('WXL'), R('WYL'))
    if prevwin != (0, 0) and mode != 3:
        windows += 1
        shot('win%02d' % windows)
        prevwin = (0, 0)
    if WHICH == 'boom':
        key = ('boom', R('FPN') - 1) if R('NSPR') > 1 or R('SPS') != SHOT and R('SPS') != SHOT + 1 and R('NSPR') else \
              ('shot', R('FPN') - 1) if R('NSPR') == 1 else None
    else:
        key = ('ship', R('FPN') - 1) if R('FSHAPE') == SHIP and R('FPN') else \
              ('lame', 119 - R('FCNT')) if R('FSHAPE') == LAME and mode == 1 else None
    for _ in range(3):                                    # (the picture may still be on its way)
        if key is None or key in seen or not (R('PEND') or m.blit_addr is not None):
            break
        m.run_frames(1)
        frames += 1
        if not idle() or R('FPN') - 1 != key[1] and key[0] != 'lame':
            break
    if key is None or key in seen or R('PEND') or m.blit_addr is not None or R('WINUP') or R('FNOREN'):
        continue
    ox = expected(*key)[0]
    want = compose(*key)
    w, h, rgb = m.render()
    pal = m.palette[1]
    n = sum(tuple(rgb[(24 * 320 + i) * 3:(24 * 320 + i) * 3 + 3]) != pal[want[i]] for i in range(320 * 200))
    seen[key] = n
    if n:
        bad += 1
        if bad <= 5:
            print('  %s step %d: %d pixels differ' % (key + (n,)))
            shot('bad_%s_%d' % key)
    elif key[1] % 10 == 5:
        shot('%s_%03d' % key)
total = {}
for k, n in seen:
    total[k] = total.get(k, 0) + 1
print('%s (%s): pictures compared %s, %d differ; %d text windows, end text %d; %d frames; then mapmode %d, drops %d'
      % (WHICH, MEDIA, total, bad, windows, texts, frames, R('MAPMODE'), R('DROPS', 2)))
if m.leaks:
    print('MISMATCH: %d writes through the VBXE window over an extended bank' % m.leaks)
    sys.exit(1)
