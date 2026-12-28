"""test_m5.py - the world map (M5a) in vbxesim next to mapref.py.

    python test_m5.py <keen1 dir> <build dir> atr|car <frames> [seed] [png dir]

Boots KEEN1.ATR or KEEN1.CAR, which starts on the world map, and plays it with
random input next to the reference: every map update is compared (Keen,
camera, the sprite drawn) and quiet frames are compared pixel for pixel.
When the Atari enters a level the level number must be the one the reference
entered; the harness then ends that level at once (completed, died or the
secret warp, chosen at random) by setting the game's own flags, and both
sides go back to the map: done marks, lives, game over, warp spot 2.
"""
import os
import random
import re
import sys
import time

from PIL import Image

import ck1data as ck
import ck1vbxe as cv
import keenref as kr
import mapref as mr
from vbxesim import Machine

KEEN, BUILD, MEDIA = sys.argv[1], sys.argv[2], sys.argv[3]
FRAMES = int(sys.argv[4])
SEED = int(sys.argv[5]) if len(sys.argv) > 5 else 1
SHOTS = sys.argv[6] if len(sys.argv) > 6 else None
DIRS = {0: None, 1: 'n', 2: 's', 4: 'w', 8: 'e', 9: 'ne', 5: 'nw', 10: 'se', 6: 'sw'}
STICK = {None: 15, 'n': 14, 's': 13, 'w': 11, 'e': 7, 'ne': 6, 'nw': 10, 'se': 5, 'sw': 9}

labels = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        labels[mm.group(2)] = int(mm.group(1), 16)

rd = lambda n: open(os.path.join(KEEN, n), 'rb').read()
head = ck.EgaHead(rd('EGAHEAD.CK1'))
tiles = ck.decode_tiles(head, ck.load_latch(head, rd('EGALATCH.CK1')))
sprites = ck.decode_sprites(head, rd('EGASPRIT.CK1'))
kr.load_hitboxes(rd('EGAHEAD.CK1'), head, 119)
info = cv.tile_info(os.path.join(KEEN, 'KEEN1.EXE'), head.num_tiles)
mapraw = rd('LEVEL80.CK1')
maplv = ck.Level(mapraw)

m = Machine()
data = open(os.path.join(BUILD, 'KEEN1.ATR' if MEDIA == 'atr' else 'KEEN1.CAR'), 'rb').read()
if MEDIA == 'atr':
    m.boot_atr(data)
else:
    m.boot_car(data, 0)
m.ram[0x270] = m.ram[0x271] = 228
m.ram[0xD20F] = 0xFF
R = lambda n, k=1: sum(m.ram[labels[n] + i] << (8 * i) for i in range(k))


def W(n, v, k=1):
    for i in range(k):
        m.ram[labels[n] + i] = (v >> (8 * i)) & 255


def s24(v):
    return v - 0x1000000 if v & 0x800000 else v


def wait_idle():
    w = labels['WAIT']
    for _ in range(12000000):
        if w <= m.mpu.pc < w + 4 and not m.ram[labels['VBILOCK']]:
            return
        m.step()
    raise RuntimeError('main loop never idle')


t0 = time.time()
from titlenav import through_title
through_title(m, R)
for _ in range(9000):                    # until the map runs
    m.run_frames(1)
    if m.os_halt:
        sys.exit('OS HALT: ' + m.os_halt)
    if R('MAPMODE') and R('GTICKS', 2):
        break
print('%s on the map after %d emulated frames' % (MEDIA, m.cycles // 29868))


def atari_state():
    return dict(x=s24(R('KX', 3)), y=s24(R('KY', 3)), originx=s24(R('OX3', 3)), originy=s24(R('OY3', 3)),
                shape=R('SPS') if R('NSPR') else -1)


def new_map(leveldone, pos=None, warped=False):
    w = mr.WorldMap(maplv, info, cv.map_words(mapraw, maplv), leveldone, pos, warped)
    return w


rng = random.Random(SEED)
leveldone = [False] * 16
lives = 4
ref = new_map(leveldone)
# the Atari already ran some passes: replay them with no input
for _ in range(R('GTICKS', 2)):
    ref.step(None, 0, 0)
gt = R('GTICKS', 2)
stats = dict(updates=0, entered=0, completed=0, died=0, warps=0, gameovers=0, teleports=0, mism=0, screens=0, scrbad=0)
d, b, left = None, 0, 0
quiet = 0
in_level = None
ended_at = 0
for frame in range(FRAMES):
    if left == 0:
        d = rng.choice([None, 'e', 'w', 'n', 's', 'ne', 'nw', 'se', 'sw', 'e', 'w', 'n', 's'])
        b = 1 if rng.random() < 0.35 else 0
        left = rng.randint(4, 40)
    left -= 1
    if in_level is None and frame % 120 == 60 and not ref.tele and not R('WINUP'):   # drop Keen beside something
        wait_idle()
        gnow = R('GTICKS', 2)
        if gnow == gt:
            cells = [(i % maplv.width, i // maplv.width) for i, v in enumerate(maplv.info) if v and v != 255]
            cx, cy = rng.choice(cells)
            dx, dy = rng.choice([(-1, 0), (1, 0), (0, -1), (0, 1)])
            X, Y = (cx + dx) * kr.TG, (cy + dy) * kr.TG
            ref.x, ref.y = X, Y
            ref.originx, ref.originy = X - 9 * kr.TG, Y - 3 * kr.TG
            ref.clamp_origin()
            W('KX', X, 3)
            W('KY', Y, 3)
            W('OX3', ref.originx, 3)
            W('OY3', ref.originy, 3)
            d = {(-1, 0): 'e', (1, 0): 'w', (0, -1): 's', (0, 1): 'n'}[(dx, dy)]
            quiet = -1000
            b, left = 1, rng.randint(8, 20)
    m.ram[0x278] = STICK[d]
    m.ram[0x284] = 0 if b else 1
    m.run_frames(1)
    if m.os_halt:
        sys.exit('OS HALT: ' + m.os_halt)
    gnow = R('GTICKS', 2)
    gd = (gnow - gt) & 0xFFFF
    gt = gnow
    if in_level is not None:
        if R('MAPMODE') == 2 or R('LIVES') == 255:   # game over (M6b: GAME OVER, the high
            through_title(m, R)                     # scores), the title screen, New Game
        if R('MAPMODE') == 1:                # back on the map
            if os.environ.get('DBG'):
                print('  back on map frame %d: atari x %d y %d, warped %s ref-pos %s lives %d' % (frame, R('KX', 3) >> 12, R('KY', 3) >> 12, warped, pos and (pos[0] >> 12, pos[1] >> 12), R('LIVES')))
            in_level = None
            ref = new_map(leveldone, pos, warped)
            m.ram[0x284] = 1                  # buttons up: the Keens-left window times out
            m.ram[0x278] = 15
            wait_idle()                       # the map is loaded and drawn, no pass yet
            gt = R('GTICKS', 2)
            quiet = 0
            continue
        if frame >= ended_at and R('STARTS') != starts0 and R('LTICKS', 2) >= 2 and not ended:   # level running
            ended = True
            r = rng.random()
            warped = False
            if r < 0.5:
                W('DONE', 1)
                leveldone[in_level - 1] = True
                stats['completed'] += 1
            elif r < 0.65:
                W('DONE', 2)
                if os.environ.get('DBG'):
                    print('  warp poke frame %d level %d lticks %d' % (frame, R('LEVEL') + 1, R('LTICKS', 2)))
                warped = True
                stats['warps'] += 1
            else:
                W('GONE', 1)
                stats['died'] += 1
                lives -= 1
                if lives < 0:
                    lives, leveldone, pos = 4, [False] * 16, None
                    stats['gameovers'] += 1
        continue
    if not gd:
        if quiet < 0:
            continue
        quiet += 1
        if 2 <= quiet <= 20:
            if R('WINUP'):
                stats['window_frames'] = stats.get('window_frames', 0) + 1
                quiet = 0
                continue
            wait_idle()
            if R('PEND') or m.blit_addr is not None or R('WINUP'):
                continue
            quiet = 99
            want = ref.compose(tiles, sprites)
            w, h, rgb = m.render()
            pal = m.palette[1]
            bad = sum(1 for i in range(320 * 200) if tuple(rgb[(24 * 320 + i) * 3:(24 * 320 + i) * 3 + 3]) != pal[want[i]])
            stats['screens'] += 1
            if bad:
                stats['scrbad'] += 1
                if stats['scrbad'] <= 3:
                    print('  frame %d: screen differs in %d pixels' % (frame, bad))
                    if SHOTS:
                        Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, 'm5_bad_%d.png' % frame))
                        img = Image.new('RGB', (320, 200))
                        img.putdata([pal[p] for p in want])
                        img.save(os.path.join(SHOTS, 'm5_want_%d.png' % frame))
            if SHOTS and stats['screens'] % 40 == 1:
                Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, 'm5_%04d.png' % frame))
        continue
    quiet = 0
    cd = m.ram[labels['CDIR']]
    used = (DIRS.get(cd & 15), m.ram[labels['BTN1']], m.ram[labels['BTN2']])
    entered = 0
    for _ in range(gd):
        tele0 = bool(ref.tele)
        n = ref.step(*used)
        stats['updates'] += 1
        if ref.tele and not tele0:
            stats['teleports'] += 1
        if n and not leveldone[n - 1]:
            entered = n
            pos = (ref.x, ref.y, ref.originx, ref.originy)
            break
    if entered or not R('MAPMODE'):
        lv = R('LEVEL') + 1
        if R('MAPMODE') or lv != entered:
            stats['mism'] += 1
            print('  frame %d: atari level %s (map %d), reference entered %d' % (frame, lv, R('MAPMODE'), entered))
        in_level = entered or lv
        stats['entered'] += 1
        ended_at = frame + rng.randint(5, 30)
        ended = False
        starts0 = R('STARTS')
        if R('VBILOCK') == 0 and R('MAPMODE') == 0:
            starts0 = -1                     # (already started: shouldn't happen)
        continue
    a, r = atari_state(), ref.state()
    if a != r:
        stats['mism'] += 1
        if stats['mism'] <= 5:
            print('  frame %d: atari vs ref %s' % (frame, {k: (a[k], r[k]) for k in a if a[k] != r[k]}))
print('map (%s): %d frames, %s, %.0fs host' % (MEDIA, FRAMES, stats, time.time() - t0))
if m.leaks:
    print('MISMATCH: %d writes through the VBXE window over an extended bank' % m.leaks)
    sys.exit(1)
