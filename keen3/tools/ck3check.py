"""ck3check.py - checks the Keen 3 data against the port's limits and against
what the original source (KEEN3ACT.C, KEENACTS.C, KEENDEMO.C) does with it.

Usage:  python ck3check.py <Keen 3 folder or zip>
"""
import sys
from collections import Counter

import ck3data as ck

# ---- VRAM layout of the Keen 3 port (see docs/DEVLOG.md)
VR_TILES, VR_SPRITES, VR_MTILES, VR_BUFA = 0x010000, 0x037000, 0x048200, 0x049600
VR_PICS, VR_LEVEL = 0x073000, 0x07B000
VR_RPICS, VR_SOUNDS, VR_SNDEND = 0x00A000, 0x00D200, 0x00F000
RES_PICS = ['IDLOGO', 'HIGHSCOR', 'NAME', 'SCORE', 'GAMEOVER']   # small pictures always in VRAM
SCREEN = 336 * 224                       # one full redraw
MAP_RAM = 0xAE00 - 0x8500                # main RAM for the current map
MAP_VRAM = 0x080000 - 0x07C000           # its copy in VRAM
MAXOBJ, MAXPOBJ, SPAWNMAX = 80, 16, 0xE0

SPAWN = {1: 'Grunt', 2: 'Youth', 3: 'Woman', 4: 'Meep', 5: 'Ninja', 6: 'Foob', 7: 'Ball', 8: 'Jack',
         9: 'PlatformX', 10: 'PlatformY', 11: 'Grunt', 12: 'Spark', 13: 'Heart', 14: 'TurretE', 15: 'TurretS',
         16: 'Arm', 17: 'FootL', 18: 'FootR'}
POBJ = {14, 15, 16, 17, 18}              # not sprites
TAKEN = set(range(6, 11)) | {15, 16, 18, 19, 20, 21, 27, 28}   # leaves the first tile of its row of 13
DOORS = range(2, 6)                      # leaves the tile on its left
BOSSTILES = {169, 597, 618, 619, 620, 621, 622, 623}
MAPTILES = {52, 53, 54, 55, 56, 130, 131, 132, 133, 134}       # done marks, teleporter


def packed(vals):
    """bytes of a sound as the sound driver packs it (word per note, + word per repeat, end)"""
    n, k = 2, 0
    while k < len(vals):
        run = 1
        while k + run < len(vals) and vals[k + run] == vals[k] and run < 255:
            run += 1
        n += 4 if run > 1 else 2
        k += run
    return n


def added_tiles(lv, info, n):
    """tiles SETTILE can put into level n"""
    out = set()
    for i, t in enumerate(lv.tiles):
        v = info['intile'][t]
        if v in TAKEN:
            out.add(t // 13 * 13)
        elif v in DOORS:
            out.add(lv.tiles[i - 1])
    if n == 16:
        out |= BOSSTILES
    if n == ck.WORLDMAP:
        out |= MAPTILES
    return out


def main(src):
    files = ck.read_keen3(src)
    bad = ck.bad_files(files)
    if bad:
        sys.exit('Not Keen 3 v1.31: ' + ' '.join(bad))
    emb = ck.embedded(files['KEEN3.EXE'])
    head = ck.EgaHead(files['EGAHEAD.CK3'])
    info = ck.tile_info(emb['TILEINFO'], head.num_tiles)
    fails = []

    def check(ok, text):
        print(('  ok    ' if ok else '  FAIL  ') + text)
        if not ok:
            fails.append(text)

    print('VRAM')
    te = VR_TILES + 256 * head.num_tiles
    se = VR_SPRITES + sum(s['width'] * s['height'] for s in head.sprites)
    masked = [t for t in range(head.num_tiles) if info['intile'][t] == -2]
    me = VR_MTILES + 512 * len(masked)
    check(te <= VR_SPRITES, '%d tiles end at $%06X, sprites start at $%06X' % (head.num_tiles, te, VR_SPRITES))
    check(se <= VR_MTILES, '%d sprites end at $%06X, see-through tiles start at $%06X' % (head.num_sprites, se, VR_MTILES))
    check(me <= VR_BUFA, '%d see-through tiles end at $%06X, scroll area starts at $%06X' % (len(masked), me, VR_BUFA))
    check(VR_BUFA + 2 * SCREEN <= VR_PICS, 'the two full-redraw positions do not overlap')
    snd = ck.sounds(emb['SOUNDS'])
    check(len(snd) == 45, '%d sounds' % len(snd))
    blob = sum(packed(v) for _, _, v in snd) + 3 * (len(snd) + 1)
    check(max(packed(v) for _, _, v in snd) <= 512, 'every sound fits the 512 byte play buffer')
    check(VR_SOUNDS + blob + 512 <= VR_SNDEND, 'sounds take %d bytes of VRAM' % blob)
    size = {b['name']: b['width'] * b['height'] for b in head.bitmaps}
    t = sum(size[k] for k in RES_PICS)
    check(VR_RPICS + t <= VR_SOUNDS, '%s: %d of %d bytes' % (', '.join(RES_PICS), t, VR_SOUNDS - VR_RPICS))
    check(size['TITLE'] <= VR_LEVEL - VR_PICS, 'TITLE: %d bytes' % size['TITLE'])

    print('LEVELS')
    total = Counter()
    for n in ck.LEVELS + [ck.WORLDMAP, ck.ENDINGMAP, ck.TITLEMAP]:
        lv = ck.Level(files['LEVEL%02d.CK3' % n])
        w, h = lv.width, lv.height
        play = n in ck.LEVELS
        used = set(lv.tiles) | added_tiles(lv, info, n)
        ok = len(used) <= 256 and max(used) < head.num_tiles
        line = 'level %2d  %3dx%-3d' % (n, w, h)
        msize = w * (h + 4)
        note = '%d tiles, map %d' % (len(used), msize)
        if n == ck.WORLDMAP:
            codes = set(lv.info)
            msize = 2 * w * h
            note = '%d tiles, map and hidden plane %d, %d different hidden values' % (len(used), msize, len(codes))
            ok &= len(codes) <= 256 and msize <= MAP_RAM
            warps = {(v >> 4) & 15: v & 15 for v in lv.info if v & 0x2F00 == 0xF00}
            ok &= sorted(warps) == list(range(16)) and set(warps.values()) <= set(warps)
            path = {(i % w, i // w): v for i, v in enumerate(lv.info) if v in (0x2000, 0x2100)}
            note += ', 16 teleporters, Messie path %d cells, %d stops' % (len(path), sum(v == 0x2100 for v in path.values()))
        elif msize > MAP_RAM:
            ok &= msize <= MAP_VRAM
            note += ' = ROW WINDOW'
        if play:
            c = Counter(SPAWN[v] for v in lv.info if v in SPAWN)
            total += c
            objs = 1 + sum(1 for v in lv.info if v in SPAWN and v not in POBJ)
            pobjs = sum(1 for v in lv.info if v in POBJ)
            spawn = 3 * (objs + pobjs - 1 + sum(v == 255 for v in lv.info)) + 1
            ok &= objs <= MAXOBJ and pobjs + 4 <= MAXPOBJ and spawn <= SPAWNMAX
            kinds = Counter(info['intile'][t] for t in lv.tiles)
            ok &= not any(kinds[k] for k in range(22, 27))     # no switches, messages or warps
            line += '  ' + ', '.join('%d %s' % (v, k) for k, v in c.items())
            note += ', %d object slots' % objs
            starts = [(i % w, i // w) for i, v in enumerate(lv.info) if v == 255]
            if len(starts) != 1:
                note += ', starts %s (the last one counts)' % starts
        check(ok, line + '  [' + note + ']')
    print('  in all: ' + ', '.join('%d %s' % (v, k) for k, v in total.most_common()))
    print('\n%s' % ('%d problem(s)' % len(fails) if fails else 'Everything fits.'))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
