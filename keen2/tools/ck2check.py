"""ck2check.py - checks the Keen 2 data against the port's limits and against
what the original source (KEEN2ACT.C, KEENACTS.C) does with it.

Usage:  python ck2check.py <Keen 2 folder or zip>
"""
import sys

import ck2data as ck

# ---- VRAM layout of the Keen 2 port (see docs/DEVLOG.md)
VR_TILES, VR_SPRITES, VR_BUFA, VR_PICS = 0x010000, 0x03B100, 0x049000, 0x074000
VR_RPICS, VR_SOUNDS, VR_RPICS2 = 0x00A000, 0x00D200, 0x00F000
RES_PICS = ['IDLOGO', 'HIGHSCOR', 'NAME', 'SCORE', 'GAMEOVER']   # small pictures always in VRAM
RES_PICS2 = ['SAVED']                    # (no room after the others; Keen 1 had the windows here)
SCREEN = 336 * 224                       # one full redraw
MAP_MAX = 0xB000 - 0x8500                # main RAM for the current map

SPAWN = {1: 'Grunt', 2: 'Youth', 3: 'Elite', 4: 'Scrub', 5: 'Guard', 6: 'platform', 7: 'spark'}
RAYS = {4: 'London', 6: 'Cairo', 7: 'Sydney', 9: 'New York', 11: 'Paris', 13: 'Rome', 15: 'Moscow',
        16: 'Washington D.C.'}          # SparkContact
SWITCH = (480, 493)                      # ToggleSwitch: off/on
LIGHT, BRIDGE, RAYBASE, ELDER = 271, 270, 479, 559
BASE = {143, 276, 270}                   # taken items, doors, bridges
RAYTILES = {143, 546, 547, 548, 506, 492, 505, 549, 533}     # TantalusExplode
MAPTILES = {77, 78, 79, 80, 81, 325, 99} | set(range(338, 346))


def packed(vals):
    """bytes of a sound as the Keen 1 driver packs it (word per note, + word per repeat, end)"""
    n, k = 2, 0
    while k < len(vals):
        run = 1
        while k + run < len(vals) and vals[k + run] == vals[k] and run < 255:
            run += 1
        n += 4 if run > 1 else 2
        k += run
    return n


def s8(v):
    return v - 256 if v > 127 else v


def switches(lv, info):
    """(x, y, kind, target) for every tile Keen can flip (intile 23, 25, 26)"""
    out = []
    for y in range(lv.height):
        for x in range(lv.width):
            t = lv.tile(x, y)
            if t >= len(info['intile']) or info['intile'][t] not in (23, 25, 26):
                continue
            iv = lv.info[y * lv.width + x]
            if x + 3 < lv.width and y + 5 < lv.height and lv.tile(x + 3, y + 5) == RAYBASE:
                out.append((x, y, 'ray', None))
            elif t == LIGHT:
                out.append((x, y, 'light', None))
            else:
                out.append((x, y, 'bridge', (x + s8(iv & 255), y + s8(iv >> 8))))
    return out


def bridge(lv, info, tx, ty):
    """the cells BridgeCreate fills"""
    d = -1 if info['west'][lv.tile(tx + 1, ty)] else 1
    t, cells = lv.tile(tx, ty), []
    while 0 <= tx < lv.width and lv.tile(tx, ty) == t:
        cells.append(tx)
        tx += d
    return cells


def main(src):
    files = ck.read_keen2(src)
    bad = ck.bad_files(files)
    if bad:
        sys.exit('Not Keen 2 v1.31: ' + ' '.join(bad))
    emb = ck.embedded(files['KEEN2.EXE'])
    head = ck.EgaHead(files['EGAHEAD.CK2'])
    info = ck.tile_info(emb['TILEINFO'], head.num_tiles)
    sprites = ck.decode_sprites(head, files['EGASPRIT.CK2'])
    fails = []

    def check(ok, text):
        print(('  ok    ' if ok else '  FAIL  ') + text)
        if not ok:
            fails.append(text)

    print('VRAM')
    te = VR_TILES + 256 * head.num_tiles
    se = VR_SPRITES + sum(s['width'] * s['height'] for s in sprites)
    check(te <= VR_SPRITES, '%d tiles end at $%06X, sprites start at $%06X' % (head.num_tiles, te, VR_SPRITES))
    check(se <= VR_BUFA, '%d sprites end at $%06X, scroll area starts at $%06X' % (len(sprites), se, VR_BUFA))
    check(VR_BUFA + 2 * SCREEN <= VR_PICS, 'the two full-redraw positions do not overlap')
    snd = ck.sounds(emb['SOUNDS'])
    check(len(snd) == 42, '%d sounds' % len(snd))

    blob = sum(packed(v) for _, _, v in snd) + 3 * (len(snd) + 1)
    check(max(packed(v) for _, _, v in snd) <= 512, 'every sound fits the 512 byte play buffer')
    check(VR_SOUNDS + blob + 512 <= VR_RPICS2, 'sounds take %d bytes of VRAM' % blob)
    size = {b['name']: b['width'] * b['height'] for b in head.bitmaps}
    for va, end, names in ((VR_RPICS, VR_SOUNDS, RES_PICS), (VR_RPICS2, VR_TILES, RES_PICS2)):
        t = sum(size[k] for k in names)
        check(va + t <= end, '%s: %d of %d bytes' % (', '.join(names), t, end - va))

    print('LEVELS')
    total = {}
    for n in ck.LEVELS + [ck.WORLDMAP, ck.ENDINGMAP, ck.TITLEMAP]:
        lv = ck.Level(files['LEVEL%02d.CK2' % n])
        used = set(lv.tiles) | BASE
        line = 'level %2d  %3dx%-2d' % (n, lv.width, lv.height)
        ok = True
        if n in ck.LEVELS:
            c = {}
            for v in lv.info:
                if v in SPAWN:
                    c[SPAWN[v]] = c.get(SPAWN[v], 0) + 1
                    total[SPAWN[v]] = total.get(SPAWN[v], 0) + 1
            sw = switches(lv, info)
            sparks = [(i % lv.width, i // lv.width) for i, v in enumerate(lv.info) if v == 7]
            used |= set(SWITCH)
            if n in RAYS:
                used |= RAYTILES
                x, y = sparks[0] if sparks else (0, 0)
                ok &= len(sparks) == 1 and (x - 3, y + 4, 'ray', None) in sw
            else:
                ok &= not sparks and not any(s[2] == 'ray' for s in sw)
            ok &= sum(v == 255 for v in lv.info) == 1
            kids = ', '.join('%d %s' % (v, k) for k, v in c.items())
            line += '  ' + kids
            for x, y, kind, tgt in sw:
                if kind == 'bridge':
                    cells = bridge(lv, info, *tgt)
                    line += '; bridge switch (%d,%d) -> (%d,%d) %d tiles' % (x, y, tgt[0], tgt[1], len(cells))
                    ok &= 0 < len(cells) < 60
                elif kind == 'light':
                    line += '; light switch (%d,%d)' % (x, y)
                else:
                    line += '; %s ray' % RAYS.get(n, '?')
            if ELDER in lv.tiles:
                line += '; Elder message'
            if any(0 <= t < len(info['intile']) and info['intile'][t] == 24 for t in lv.tiles):
                line += '; warp tile'
        if n == ck.WORLDMAP:
            used |= MAPTILES
        size = lv.width * (lv.height + 4)
        ok &= len(used) <= 256 and size <= MAP_MAX and max(used) < head.num_tiles + 0x10000
        check(ok, line + '  [%d tiles, map %d]' % (len(used), size))
    print('  in all: ' + ', '.join('%d %s' % (v, k) for k, v in sorted(total.items(), key=lambda z: -z[1])))
    print('\n%s' % ('%d problem(s)' % len(fails) if fails else 'Everything fits.'))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
