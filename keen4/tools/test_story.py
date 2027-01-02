#!/usr/bin/env python3
"""
test_story.py <Keen 4 folder> <build folder> atr|car|car127 all|time|keys

The story between the demos, as the title starts it on the real image. all: every picture (the clock is put on by the
test) against what CK_ScrollSWText draws, where a dot may come from the one beside it, see tools/story.py; then
the next demo. time: how long loading takes and how fast it scrolls, with the blitter at its real speed.
keys: the ways out.
"""
import os
import sys

ARGS, PART = sys.argv[1:4], sys.argv[4]
sys.argv = ['test_demo.py'] + ARGS
import story                                        # noqa: E402
import test_demo as d                               # noqa: E402

t, lab, HZ = d.t, d.lab, 1773447
bad = 0


def check(what, ok):
    global bad
    bad += not ok
    print('%-60s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def go():
    g = d.Title(1)
    g.ram[lab['msgr']] = 0
    g.until('menu.tstory')
    was = g.cycles
    g.until('story.sw_1')
    print('   %.1f s to load' % ((g.cycles - was) / HZ))
    return g


def colours(g):
    return [tuple(g.palette[1][i]) for i in (0, 5, 6, 7, 8, 15, 16, 32, 64, 128)] if hasattr(g, 'palette') else None


def everything():
    g, text, n, worst, off, dots = go(), story.strip(t.K), 0, 0, 0, 0
    pos = 0
    while pos <= len(text) + 400:
        g.until('story.sw_3')
        while g.blit_addr is not None:
            g.step()
        have = (g.b('story.swpos') | g.b('story.swpos', 1) << 8)
        if have != pos:
            check('line %d, should be %d' % (have, pos), False)
            return
        if pos % 11 == 0 or pos < 2:
            at = (0x14000, 0x24000)[1 - g.b('back')]
            back, near = story.picture(t.K, pos, text, 1)
            _, same = story.picture(t.K, pos, text)
            p = g.vram[at:at + 64000]
            white = [v >= 16 for v in p]
            wrong = [i for i in range(64000) if white[i] != (near[i] == 1) and near[i] != 2 or not white[i] and p[i] != back[i]]
            if wrong:
                check('line %d: %d dots wrong, first %d,%d' % (pos, len(wrong), wrong[0] % 320, wrong[0] // 320), False)
                return
            off += sum(a != b for a, b in zip(white, same))
            dots += sum(same)
            n += 1
        # five lines at once at most
        step = (1, 2, 3, 5)[pos % 4]
        g.ram[lab['tcnt']] = g.b('story.swlast') + 4 * step & 255
        g.ram[lab['story.swsync']] = 0
        pos += step
        if pos <= len(text) + 400:
            g.until('story.sw_1')
    check('%d pictures; %.1f%% of the dots of the text are the ones beside' % (n, 100 * off / dots), True)
    g.until('titles')
    check('afterwards', g.b('msgr') == 0 and g.b('muon') == 0 and g.b('demo') == 0)
    g.until('load_level')
    check('the next demo', g.b('demo') == 2)


def timing():
    g = go()
    g.instant_blit = False
    g.until('story.sw_3')
    was, n, at = g.cycles, 0, 0
    slow = 0
    for _ in range(40):
        g.until('story.sw_1')
        a = g.cycles
        g.until('story.sw_3')
        slow = max(slow, g.cycles - a)
    took, lines = (g.cycles - was) / HZ, g.b('story.swpos')
    print('   %d lines in %.2f s, 40 pictures; the slowest took %.0f ms' % (lines, took, slow / HZ * 1000))
    check('as fast as the original: 17.5 lines a second', abs(lines / took - 70.09 / 4) < 1)


def ways():
    for what, addr, v in (('a key', 0x2FC, 0x21), ('fire', 0x284, 0), ('HELP', 0x2DC, 0x11)):
        g = go()
        for _ in range(3):
            g.until('story.sw_3')
            g.step()
        g.ram[addr] = v
        g.until('titles')
        g.ram[0x284] = 1
        ok = g.b('msgr') == 1
        g.until('menu.thelp' if what == 'HELP' else 'menu.tm_loop', 200_000_000)
        check(what + ': ' + ('help' if what == 'HELP' else 'the menu'), ok and g.b('dseq') == 0)
        if what == 'a key':
            black = bytes(v or d.mk.BLACK for v in d.mk.menu(t.K, 0, 0))
            p = bytes(v or d.mk.BLACK for v in g.vram[0x24000:0x24000 + 64000])
            check('  its picture', p == black)


if __name__ == '__main__':
    dict(all=everything, time=timing, keys=ways)[PART]()
    print('%d wrong' % bad)
    sys.exit(bad > 0)
