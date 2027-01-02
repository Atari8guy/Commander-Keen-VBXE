"""ck4check.py - checks the Keen 4 data against the port's limits.

Usage:  python ck4check.py <Keen 4 folder or zip>
"""
import sys

import ck4data as ck
import mkimage as mk

PLANE = 0x4000                           # one bank for each plane of the map


def main(src):
    files = ck.read_keen4(src)
    bad = ck.bad_files(files)
    print('files: ' + ('not v1.4 EGA: ' + ' '.join(bad) if bad else 'v1.4 EGA'))
    a = mk.assets(files)
    k, errors = a['k'], list(bad)

    def need(ok, text):
        if not ok:
            errors.append(text)
            print('  PROBLEM: ' + text)
    need(len(a['nums']) < 256, 'more than 255 sprites')
    print("Keen: %d actions, %d sprites, %d bytes of VRAM from $%06X" % (len(a['act']), len(a['nums']), len(a['spr']), a['vr_spr']))
    print('\nlevel  size     back  fore  over  VRAM free  name')
    for n in mk.levels(k):
        lv = k.level(n)
        parts, nb, nf = mk.level(k, lv, lambda kind, t: 0)
        over = sum(k.misc[t] >> 7 for t in set(lv.fore))
        free = a['vr_spr'] - mk.MAP_SAVE - mk.VR_TILES - (nb + nf) * 256
        print('%5d  %3dx%-3d  %4d  %4d  %4d  %9d  %s' % (n, lv.w, lv.h, nb, nf, over, free, lv.name))
        need(lv.w * lv.h <= PLANE, 'level %d: map bigger than a bank' % n)
        need(lv.w < 256 and lv.h < 256, 'level %d: wider or higher than 255' % n)
        need(nb <= 512 and nf <= 512, 'level %d: more than 512 tiles of a kind' % n)
        need(free >= 0, 'level %d: tiles run into the map' % n)
        cells = mk.timers(k, lv)[1]
        most = max(sum(c > 0 for r in range(14) for c in cells[(y + r) * lv.w + x:(y + r) * lv.w + x + 21])
                   for y in range(lv.h - 13) for x in range(lv.w - 20))
        need(most <= 90, 'level %d: %d animated tiles in the picture' % (n, most))
    print('\n%d problems' % len(errors))
    return not errors


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        sys.exit(0 if main(sys.argv[1]) else 1)
    except ck.DataError as e:
        sys.exit(str(e))
