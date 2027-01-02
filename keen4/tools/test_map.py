#!/usr/bin/env python3
"""
test_map.py <Keen 4 folder> <build folder> atr|car|car127 <levels...>

Into each of these levels from the map, and back to the map when it is done, the
program's own way. Before, in the level and after that it has to be where the model
(keen4ref.py) is, with the same things on the screen. "2f" = the foot brings him back.
Level 9 is in the city that comes and goes: he walks up to it while it appears.
"""
import os
import sys

ARGS, TODO = sys.argv[1:4], sys.argv[4:]
sys.argv = ['test_levels.py'] + ARGS + ['0', '0', '1']
import test_levels as t                             # noqa: E402

lab, kr, bad = t.lab, t.kr, 0
KEEP = ('score', 'nextlife', 'drops', 'lives', 'shots', 'rndix')


def check(what, ok):
    global bad
    bad += not ok
    print('%-46s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def same(g, r, what):
    a, b = t.refstate(r), g.state()
    check(what, a == b)
    for k in a:
        if a[k] != b[k]:
            print('   %s is %s, should be %s' % (k, str(b[k])[:300], str(a[k])[:300]))
    return a == b


def update(g, r, space=0, up=0):
    g.ram[0x278], g.ram[0x284] = 15 - up, 1
    g.ram[0xD20F], g.ram[0xD209] = 0xFB if space else 0xFF, 0x21
    g.until('step')
    tt, last = g.b('tt'), g.b('tlast')
    g.until('stepend')
    r.update(0, -up, 0, space, tt, last + 256)


def picture(g, r, what):
    g.until('main')
    clock = g.b('tcnt')
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
        g.ram[lab['tcnt']] = g.b('tlast')
        g.step()
    g.ram[lab['tcnt']] = clock
    rgb = g.render()[2]
    check(what, rgb[24 * 960:224 * 960] == b''.join(bytes(c for v in row for c in t.ck.EGA_PALETTE[v]) for row in t.picture(r)))


def loaded(g, n):
    g.until('load_level')
    g.until('main')
    g.nums, g.acts = t.A['lv'][n]['nums'], [kr.NAMES[i] for i in t.A['lv'][n]['acts']]


g, r = t.Game(0), kr.Ref(t.A, 0)
r.diff, r.rndix = t.HARD, 0
r.reset()
same(g, r, 'the map, a new game')
for word in TODO:
    n, foot, w = int(word.rstrip('f')), word.endswith('f'), r.lv.w
    rnd, doors = r.rndix, [i for i, v in enumerate(kr.Ref(t.A, 0).info) if v == 0xC000 + n]
    r.last = g.ram[lab['last']] = 0
    if n == 9:
        doors = []
        r.mappos = 15 * 256, 26 * 256
    for near, i in [(1, i) for i in doors] + [(0, i) for i in doors]:                             # he stands at its door
        for p in range(16):
            x, y = i % w - p % 4, i // w - p // 4 + 1
            r.mappos = x * 256, y * 256
            if not near or not any(r.solid(x + a, y + b) for a in range(2) for b in range(2)):
                r.reset()
                if any(r.x1 >> 8 <= j % w <= r.x2 >> 8 and r.y1 >> 8 <= j // w <= r.y2 >> 8 for j in doors):
                    break
        else:
            continue
        break
    else:
        if doors:
            sys.exit('level %d: no place at its door' % n)
    r.rndix = rnd
    for name, v in zip(('mapx', 'mapy'), r.mappos):
        g.ram[lab[name]], g.ram[lab[name] + 1] = v & 255, v >> 8
    g.call(lab['start_level'])
    g.mpu.pc = lab['main']
    r.reset()
    for u in range(12 if n != 9 else 120):
        if n == 9 and u == 2:                       # (not the whole time it is away)
            r.obs[0]['timer'] = g.ram[lab['obj'] + 15 * lab['numobj'] + g.b('olist')] = 240
        update(g, r, u % 4 > 1, n == 9 and u > 24)
        if r.leave:
            break
        g.until('main')
    check('level %d: entered' % n, r.leave and r.entered == n and g.b('leave') == 1)
    g.until('next_level')
    loaded(g, n)
    check('  it is level %d' % g.b('level'), g.b('level') == n)
    q = kr.Ref(t.A, n)
    q.diff = t.HARD
    for k in KEEP:
        setattr(q, k, getattr(r, k))
    q.reset()
    same(g, q, '  as it should start')
    for u in range(3):
        update(g, q)
    same(g, q, '  three updates')
    if g.mpu.pc == lab['stepend']:
        g.ram[lab['leave']] = 2 if foot else 1
    g.until('next_level')
    loaded(g, 0)
    for k in KEEP:
        setattr(r, k, getattr(q, k))
    if n < 18:
        r.done.add(n)
    r.last, r.foot = n if n < 18 else 0, foot
    r.reset()
    check('  done: on the map', g.b('level') == 0 and [g.b('done', i) for i in range(19)] == [i in r.done for i in range(19)])
    same(g, r, '  where he was')
    for u in range(40):
        update(g, r, u == 30)
        if t.refstate(r) != g.state() or r.leave:
            break
        if u in (8, 39):
            picture(g, r, '  picture %d' % u)
        else:
            g.until('main')
    same(g, r, '  %d updates; he %s' % (u + 1, 'flies' if r.act[:5] == 'MFOOT' else 'stands'))
    check('  his flag is there', n == 18 or foot or any(o['act'][:4] == 'FLAG' for o in r.obs))
    if bad or r.leave:
        break
print('%d wrong' % bad)
sys.exit(bad > 0)
