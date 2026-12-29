"""test_start.py - cold starts and the first gate, in vbxesim.

    python test_start.py <keen3 dir> <build dir> atr|car <starts> [seed]

Each start is a new machine with other junk in its RAM and VRAM, and now and
then a lost cartridge switch-off (LOSEOFF). New Game, then: every cell of the
world map and its hidden data against LEVEL80.CK3, and Keen pushed at each
gate from every free side (the cells that block must keep him out).
"""
import os
import random
import re
import sys

import ck3data as ck
import mkimage as mk
from titlenav import through_title
import vbxesim

KEEN, BUILD, MEDIA, STARTS = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
rng = random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 1)
labels = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        labels[mm.group(2)] = int(mm.group(1), 16)
raw = open(os.path.join(KEEN, 'LEVEL80.CK3'), 'rb').read()
lv = ck.Level(raw)
words = mk.map_words(raw, lv)
W, H = lv.width, lv.height
image = open(os.path.join(BUILD, 'KEEN3.' + MEDIA.upper()), 'rb').read()
GATES = {n: [(i % W, i // W) for i, v in enumerate(lv.info) if v == 0x8000 | n] for n in range(1, 17)}
GATES = {n: c for n, c in GATES.items() if c}
bad = pushes = lost = still = 0
for n in range(STARTS):
    os.environ['RANDRAM'] = str(rng.randint(1, 250))
    os.environ['RANDVRAM'] = '1'
    os.environ['LOSEOFF'] = str(rng.choice([0, 0, 3, 7, 9])) if MEDIA == 'car' else '0'
    os.environ['U1MB'] = rng.choice(['0', '1'])
    if os.environ['U1MB'] == '0':
        del os.environ['U1MB']
    m = vbxesim.Machine()
    R = lambda s, k=1: sum(m.ram[labels[s] + i] << (8 * i) for i in range(k))
    (m.boot_atr if MEDIA == 'atr' else m.boot_car)(image)
    m.ram[0x270] = m.ram[0x271] = 228
    m.ram[0xD20F] = 0xFF
    through_title(m, R)
    m.ram[0x278], m.ram[0x284] = 15, 1
    calm = 0
    for _ in range(1500):                      # the Keens-left window comes and goes by itself
        m.run_frames(1)
        if _ % 100 == 99 and R('WINUP'):       # (a test build reports repaired switch-offs)
            m.ram[0x2FC] = 0x0C
        calm = calm + 1 if R('MAPMODE') == 1 and not R('VBILOCK') and not R('WINUP') else 0
        if calm == 130:
            break
    else:
        sys.exit('start %d: the map never ran' % (n + 1))
    if m.os_halt:
        sys.exit('OS HALT: ' + m.os_halt)
    io, wrong = R('INFOOFS', 2), 0
    for y in range(H):
        row = m.ram[labels['ROWLO'] + y] | m.ram[labels['ROWHI'] + y] << 8
        for x in range(W):
            k = m.ram[row + x]
            t = m.ram[labels['TNLO'] + k] | m.ram[labels['TNHI'] + k] << 8
            wrong += t != words[y * W + x] or m.ram[row + io + x] != mk.map_code(lv.info[y * W + x])
    if os.environ.get('OPENGATE'):             # the test's own check: the fault as it was
        for x, y in GATES[2]:                  # seen on the real machine must be found
            a = (m.ram[labels['ROWLO'] + y] | m.ram[labels['ROWHI'] + y] << 8) + io + x
            m.ram[a] &= 0x7F
    through = []
    for g, cells in GATES.items():
        for cx, cy in cells:
            for dx, dy, stick in ((-1, 0, 7), (1, 0, 11), (0, -1, 13), (0, 1, 14)):
                if lv.info[(cy + dy) * W + cx + dx]:
                    continue
                x, y = (cx + dx) << 12, (cy + dy) << 12
                ox = min(max(x - (9 << 12), 2 << 12), (W - 22) << 12)
                oy = min(max(y - (3 << 12), 2 << 12), (H - 15) << 12)
                for name, v in (('KX', x), ('KY', y), ('OX3', ox), ('OY3', oy)):
                    for i in range(3):
                        m.ram[labels[name] + i] = v >> (8 * i) & 255
                m.ram[0x278] = stick
                m.run_frames(40)
                m.ram[0x278] = 15
                pushes += 1
                # (his hitbox stops him 9 of 16 pixels before a gate's west side)
                # so a push of more than half a tile means that he got in
                gone = (x - R('KX', 3)) * dx + (y - R('KY', 3)) * dy
                still += gone <= 0             # (he always moves a little first)
                if gone > 0x800 or R('MAPMODE') != 1:
                    through.append((g, cx, cy, dx, dy))
    lost += getattr(m, 'off_lost', 0)
    bad += bool(wrong or through)
    if wrong or through:
        print('start %d: %d cells wrong, through gates %s' % (n + 1, wrong, through[:6]))
print('%s: %d cold starts, %d bad; gates %s, %d pushes (%d without a move), %d lost switch-offs'
      % (MEDIA, STARTS, bad, {g: c for g, c in GATES.items()}, pushes, still, lost))
sys.exit(1 if bad or still else 0)
