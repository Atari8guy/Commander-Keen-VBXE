#!/usr/bin/env python3
"""
test_status.py <Keen 4 folder> <build folder> atr|car|car127 <part...>

The status window (Return) and the pause (P). Parts: 0-18 (in that level: every step of the window down and up,
pixel by pixel, then the pause; the game and its pictures go on as they were).
"""
import random
import sys

ARGS, PARTS = sys.argv[1:4], sys.argv[4:]
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import mkimage as mk                                # noqa: E402
import textpages as tp                              # noqa: E402
import test_levels as t                             # noqa: E402

lab, kr, bad = t.lab, t.kr, 0
NAMES = mk.words(t.K, mk.X_NAMES, 19)
RETURN, P, STEP = 0x0C, 0x0A, 168 // 8


def check(what, ok):
    global bad
    bad += not ok
    print('%-52s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def seen(g):
    a = (0x24000, 0x14000)[g.b('back')]
    return bytes(g.vram[a:a + 64000])


def over(scr, px, down):
    """the window, so far down that `down` lines can be seen"""
    scr = bytearray(scr)
    for y in range(down):
        for x in range(320):
            v = px[(168 - down + y) * 320 + x]
            if v != tp.CLEAR:
                scr[y * 320 + x] = v or mk.BLACK
    return bytes(scr)


def quiet(g):
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
        g.step()


def one(g, r):
    """an update, in the game and in the model"""
    g.until('step')
    tt, last = g.b('tt'), g.b('tlast')
    g.until('stepend')
    r.update(0, 0, 0, 0, tt, last + 256)


def level(n):
    rnd = random.Random(n)
    g, r = t.Game(n), kr.Ref(t.A, n)
    g.ram[lab['message']:lab['message'] + 3] = g.keep
    r.diff, r.rndix = t.HARD, 0
    r.reset()
    g.ram[0x278], g.ram[0x284], g.ram[0xD20F], g.ram[0x2FC] = 15, 1, 0xFF, 0xFF

    def update(count, what):
        ok = pic = True
        for _ in range(count):
            one(g, r)
            ok &= t.refstate(r) == g.state()
            g.until('main')
            clock = g.b('tcnt')
            while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
                g.ram[lab['tcnt']] = g.b('tlast')   # (it waits in main)
                g.step()
            if g.b('dark') == 0:
                pic &= g.render()[2][24 * 960:224 * 960] == b''.join(bytes(c for v in row for c in t.ck.EGA_PALETTE[v]) for row in t.picture(r))
            g.ram[lab['tcnt']] = clock
        if what:
            check('  %s: it goes on' % what, ok)
            check('  %s: the pictures' % what, pic)

    def steps(to):
        """all steps until the program gets there: (how far down, all right)"""
        pos, ok = [], True
        while g.mpu.pc != lab[to]:
            g.step()
            if g.mpu.pc == lab['stend_']:
                pos.append(g.b('stp'))
                ok &= seen(g) == over(scr, px, 8 * pos[-1])
        return pos, ok
    update(3, None)
    for _ in range(40):
        if g.b('dark'):
            update(1, None)
    for _ in range(2):
        v = dict(score=rnd.choice((0, 1, 20, 12345, 999999)), rescued=rnd.randrange(9), gems=[rnd.randrange(2) for _ in range(4)], shots=rnd.choice((0, 7, 99, 105, 255)),
                 lives=rnd.choice((0, 9, 10, 99)), drops=rnd.randrange(100), difficulty=rnd.randrange(3), wetsuit=rnd.randrange(2), extra=rnd.choice((200, 400, 51200)))
        bcd = lambda x: [int(('%06d' % x)[4 - 2 * i:6 - 2 * i], 16) for i in range(3)]
        put = {'score': bcd(v['score']), 'nextlife': bcd(v['extra']), 'council': [v['rescued']], 'gems': v['gems'], 'shots': [v['shots']],
               'lives': [v['lives']], 'drops': [v['drops']], 'diffic': [v['difficulty']], 'wetsuit': [v['wetsuit']]}
        g.ram[0x2FC] = RETURN
        one(g, r)
        g.until('message')
        keep = {nm: bytes(g.ram[lab[nm]:lab[nm] + len(x)]) for nm, x in put.items()}
        for nm, x in put.items():                   # (only while the window is there)
            g.ram[lab[nm]:lab[nm] + len(x)] = bytes(x)
        code = bytes(g.ram[lab['lvt']:0x7000])
        check('level %d: Return' % n, g.mpu.a == lab['m_status'])
        quiet(g)
        scr, at, muon = seen(g), g.cycles, g.b('muon')
        px = tp.status(t.K, NAMES[n], v['score'] * 100, v['extra'] * 100, v['rescued'], v['difficulty'], v['gems'], v['shots'], v['lives'], v['drops'], v['wetsuit'])
        g.until('ststep')
        wait, at = (g.cycles - at) / 1773447, g.cycles
        pos, ok = steps('button')
        check('  down: %s (%.1f s to draw it, then %.1f s)' % (pos, wait, (g.cycles - at) / 1773447),
              ok and pos[0] == 2 and pos[-1] == STEP and all(2 <= b - a <= 5 or b == STEP for a, b in zip(pos, pos[1:])))
        check('  the music goes on', g.b('muon') == muon)
        g.until('bu_1')
        g.ram[0x284] = 0
        g.until('pr_x')
        g.ram[0x284] = 1
        pos, ok = steps('hdone')
        check('  up: %s' % pos, ok and pos[0] == STEP - 2 and pos[-1] == 0 and seen(g) == scr)
        for nm, x in keep.items():
            g.ram[lab[nm]:lab[nm] + len(x)] = x
        g.until('main')
        check('  the level is as it was', bytes(g.ram[lab['lvt']:0x7000]) == code and g.b('msgr') == 0 and g.b('muon') == muon)
        update(8, 'after the window')
    g.ram[0x2FC] = P                                # the pause
    one(g, r)
    g.until('message')
    code = bytes(g.ram[lab['lvt']:0x7000])
    check('P', g.mpu.a == lab['m_pause'])
    quiet(g)
    scr, muon = bytearray(seen(g)), g.b('muon')
    px = mk.windows(t.K)['paused'].px
    for y in range(40):
        for x in range(80):
            if px[80 * y + x] != 255:
                scr[(80 + y) * 320 + 120 + x] = px[80 * y + x] or mk.BLACK
    g.until('bu_1')
    check('  the window, and no music', seen(g) == bytes(scr) and g.b('muon') == 0)
    for _ in range(40000):
        g.step()
    g.ram[0x2FC] = 0x21
    g.until('main')
    check('  the music again', g.b('muon') == muon and bytes(g.ram[lab['lvt']:0x7000]) == code)
    update(8, 'after the pause')


for part in PARTS:
    level(int(part))
print('%d wrong' % bad)
sys.exit(bad > 0)
