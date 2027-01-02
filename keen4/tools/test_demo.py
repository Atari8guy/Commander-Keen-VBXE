#!/usr/bin/env python3
"""
test_demo.py <Keen 4 folder> <build folder> atr|car|car127 <0-4...>|title0-3|keys

The original's own recordings: 0-3 the demos, 4 the one for the high scores. They only have what is pressed, for
how many updates of 3 tics, so Keen gets where he should only if everything is like in the original. The
Atari game against the model: every update, every eighth picture.

0-4: only the level, the test presses the keys. title0-3: what somebody sees who touches nothing: the title,
then the game plays recording 0-3 by itself (and goes on to the next one). keys: the ways out of a demo.
"""
import os
import struct
import sys

ARGS, PARTS = sys.argv[1:4], sys.argv[4:]
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import mkimage as mk                                # noqa: E402
import test_levels as t                             # noqa: E402

lab, kr, bad = t.lab, t.kr, 0
DEMOS, TICS = 4746, 3
ORDER = (1, 6, 2, 5, 3, 4)                          # (5: the high scores, test_scores.py; 6: the story, test_story.py)


def demo(n):
    """(level, [(x, y, jump, pogo) for every update])"""
    d = t.K.chunk(DEMOS + n)
    size, = struct.unpack_from('<H', d, 2)
    return d[0], [((c >> 2 & 3) - 1, (c & 3) - 1, c >> 4 & 1, c >> 5 & 1) for k, c in zip(d[4:4 + size:2], d[5:4 + size:2]) for _ in range(k)]


class Title(t.Game):
    """the real image from its start, as it is"""
    def __init__(self, seq=0):
        t.Machine.__init__(self)
        self.instant_blit = True
        data = open(os.path.join(ARGS[1], 'KEEN4.ATR' if ARGS[2] == 'atr' else 'KEEN4.CAR'), 'rb').read()
        if ARGS[2] == 'atr':
            self.boot_atr(data)
        else:
            self.boot_car(data, 127 if ARGS[2] == 'car127' else 0)
        self.snds = []
        self.ram[0xD20F] = 0xFF                             # (no key is down)
        self.ram[0x278], self.ram[0x284], self.ram[0x2FC], self.ram[0x2DC] = 15, 1, 255, 0
        self.until('titles')
        self.ram[lab['dseq']] = seq


def box(g):
    a = t.A['vr_spr']
    return bytes(g.vram[a:a + mk.BOXW * mk.BOXH])


def shown(n):
    """recording n, as the title starts it"""
    global bad
    level, keys = demo(n)
    at = ORDER.index(n + 1)
    g = Title(at)
    if n:                                               # (it goes on without the title)
        g.ram[lab['msgr']] = 0
    else:
        g.until('menu.tti_3')
        was = g.cycles
        g.until('menu.nextd')
        print('   the title for %.1f s' % ((g.cycles - was) / 1773447))
    g.until('step')
    assert (g.b('level'), g.b('demo')) == (level, n + 1)
    r = kr.Ref(t.A, level)
    r.diff, r.rndix = t.HARD, 0
    r.reset()
    r.rndix = 0
    wrong = pictures = 0
    began = g.cycles
    g.nums, g.acts, there = t.A['lv'][level]['nums'], [kr.NAMES[i] for i in t.A['lv'][level]['acts']], True
    for u, (x, y, jump, pogo) in enumerate(keys):
        if not there:
            g.until('step')
        there = False
        tt, last = g.b('tt'), g.b('tlast')
        assert tt == TICS
        g.until('stepend')
        r.update(x, y, jump, pogo, tt, last + 256)
        want, have = t.refstate(r), g.state()
        if want != have:
            print('   update %d: %s' % (u, {k: (have[k], want[k]) for k in want if want[k] != have[k] and k != 'objects'} or 'an object'))
            wrong += 1
            break
        g.until('main')
        if u % 8 == 5:
            there = True
            g.until('step')                             # (the next update waits in controls, until this picture is up)
            while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
                g.ram[lab['tcnt']] = g.b('dem.dclk')
                g.step()
            pictures += 1
            wrong += g.render()[2][24 * 960:224 * 960] != b''.join(bytes(c for v in row for c in t.ck.EGA_PALETTE[v]) for row in t.picture(r, True))
    took = (g.cycles - began) / 1773447
    if not wrong:
        g.until('titles')
        fine = [g.b('demo') == 0, g.b('fixt') == 0, g.b('msgr') == 0, box(g) == mk.scorebox(t.K)[:mk.BOXW * mk.BOXH], g.ram[lab['digits']] == 0xA9]
        g.until('menu.mu_go')
        g.until(('menu.tstory', 'load_level', 'load_level', 'menu.tti_3')[n])
        fine.append(g.b('demo') == (0 if n in (0, 3) else ORDER[at + 1]))
        if not all(fine):
            print('   afterwards:', fine)
            wrong += 1
    bad += wrong
    print('title, demo %d, level %2d: %d of %d updates in %.1f s (%.1f), %d pictures, %d wrong' % (n, level, u + 1, len(keys), took, len(keys) * TICS / 70.09, pictures, wrong), flush=True)


def ways():
    """a key, the trigger, HELP: to the menu; then a game that is as always"""
    global bad
    for what, addr, v in (('a key', 0x2FC, 0x21), ('fire', 0x284, 0), ('HELP', 0x2DC, 0x11)):
        g = Title(3)
        for _ in range(30):
            g.until('stepend')
            g.until('main')
        g.ram[addr] = v
        g.until('titles')
        g.ram[0x284] = 1
        ok = [g.b('msgr') == 1, g.b('demo') == 0]
        g.until('menu.thelp' if what == 'HELP' else 'menu.tm_loop', 200_000_000)
        ok += [g.b('dseq') == 0, g.b('fixt') == 0]
        print('%s: %s' % (what, 'fine' if all(ok) else ok), flush=True)
        bad += not all(ok)


def play(n):
    global bad
    level, keys = demo(n)
    g, r = t.Game(level), kr.Ref(t.A, level)
    r.diff, r.rndix = t.HARD, 0
    r.reset()
    g.ram[lab['rndix']] = r.rndix = 0                   # (once more, after the creatures are there)
    g.ram[lab['fixt']], g.ram[lab['tlast']] = TICS, 0   # (some things go by the clock)
    wrong = pictures = 0
    for u, (x, y, jump, pogo) in enumerate(keys):
        g.ram[0x278] = 15 & ~({-1: 4, 1: 8}.get(x, 0) | {-1: 1, 1: 2}.get(y, 0))
        g.ram[0x284], g.ram[0xD20F], g.ram[0xD209] = 1 - jump, 0xFB if pogo else 0xFF, 0x21
        g.until('step')
        tt, last = g.b('tt'), g.b('tlast')
        g.until('stepend')
        r.update(x, y, jump, pogo, tt, last + 256)
        want, have = t.refstate(r), g.state()
        assert tt == TICS
        if want != have:
            print('   update %d: %s' % (u, {k: (have[k], want[k]) for k in want if want[k] != have[k] and k != 'objects'} or 'an object'))
            wrong += 1
            break
        if r.dead or r.leave:
            break
        g.until('main')
        if u % 8 == 5:
            g.ram[lab['fixt']] = 0                      # no new update until the picture is up
            while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
                g.ram[lab['tcnt']] = g.b('tlast')
                g.step()
            g.ram[lab['fixt']], g.mpu.pc = TICS, lab['main']
            pictures += 1
            wrong += g.render()[2][24 * 960:224 * 960] != b''.join(bytes(c for v in row for c in t.ck.EGA_PALETTE[v]) for row in t.picture(r))
    bad += wrong
    print('demo %d, level %2d: %d of %d updates, %d pictures, %d wrong; at the end x %.1f y %.1f, %d points, %s%s' % (
        n, level, u + 1, len(keys), pictures, wrong, r.x / 256, r.y / 256, r.score, 'dead ' if r.dead else '', 'level done' if r.leave else ''), flush=True)


if __name__ == '__main__':
    for part in PARTS:
        ways() if part == 'keys' else shown(int(part[5:])) if part[:5] == 'title' else play(int(part))
    print('%d wrong' % bad)
    sys.exit(bad > 0)
