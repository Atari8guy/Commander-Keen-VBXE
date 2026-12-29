"""test_snd.py - every sound played by the game in vbxesim, POKEY's registers
tick by tick against the PC speaker data in KEEN3.EXE.

    python test_snd.py <keen3 dir> <build dir> atr|car
"""
import os
import re
import sys

os.environ['POKEYIRQ'] = '1'
import ck3data as ck
from titlenav import through_title
from vbxesim import Machine

KEEN, BUILD, MEDIA = sys.argv[1:4]
labels = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        labels[mm.group(2)] = int(mm.group(1), 16)
snds = ck.sounds(ck.embedded(open(os.path.join(KEEN, 'KEEN3.EXE'), 'rb').read())['SOUNDS'])
m = Machine()
m.pokey_irq = True
data = open(os.path.join(BUILD, 'KEEN3.ATR' if MEDIA == 'atr' else 'KEEN3.CAR'), 'rb').read()
(m.boot_atr if MEDIA == 'atr' else m.boot_car)(data)
m.ram[0x270] = m.ram[0x271] = 228
m.ram[0xD20F] = 0xFF
R = lambda n, k=1: sum(m.ram[labels[n] + i] << (8 * i) for i in range(k))
through_title(m, R)
m.run_frames(900)                      # (the map comes from disk first)
TICK = 108 * 114                       # POKEY timer 4, in CPU cycles
bad = 0
worst = 0
for n, (name, pri, divs) in enumerate(snds, 1):
    while R('SACT') or R('SREQ'):
        m.run_frames(1)
    m.pokey_log.clear()
    m.ram[labels['SREQP']], m.ram[labels['CURPRI']], m.ram[labels['SREQ']] = pri, 0, n
    m.run_frames(6)
    for _ in range(2000):
        if not R('SACT'):
            break
        m.run_frames(1)
    f, c, ev = [0, 0], 0, []           # (cycle, N or 0) at each AUDC2 write
    for cyc, a, v in m.pokey_log:
        if a == 0xD200:
            f[0] = v
        elif a == 0xD202:
            f[1] = v
        elif a == 0xD203:
            ev.append((cyc, f[0] | f[1] << 8 if v & 15 else 0))
    got = []
    for (c0, v), (c1, _) in zip(ev, ev[1:]):
        got += [v] * round((c1 - c0) / TICK)
    want = [0 if d == 0 else max(1, round(d * 0.75) - 7) for d in divs]
    for d, v in zip(divs, want):       # the pitch: POKEY 1789773 / 2(N + 7), PC 1193182 / d
        if d:
            worst = max(worst, abs((1789773 / 2 / (v + 7)) / (1193182 / d) - 1))
    if m.ram[labels['SHDR'] + n] != pri or got != want:
        bad += 1
        print('  sound %d %s: %d ticks, expected %d' % (n, name, len(got), len(want)))
print('sounds (%s): %d played, %d differ, pitch within %.2f%%' % (MEDIA, len(snds), bad, worst * 100))
