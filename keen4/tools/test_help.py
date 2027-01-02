#!/usr/bin/env python3
"""
test_help.py <Keen 4 folder> <build folder> atr|car|car127 <part...>

The help and the ending, pixel by pixel. Parts: 0-4 (all pages of that topic, opened in a game,
and that the game goes on as it was), title (from the title and the menu, and back),
ending (the eighth council member, every step of every page, the music, then the title).
"""
import os
import sys

ARGS, PARTS = sys.argv[1:4], sys.argv[4:]
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import mkimage as mk                                # noqa: E402
import textpages as tp                              # noqa: E402
import test_levels as t                             # noqa: E402

lab, kr, bad, SLOW = t.lab, t.kr, 0, []
PAGES, AT = tp.pages(t.K)
dark = lambda px: bytes(v or mk.BLACK for v in px)


def check(what, ok):
    global bad
    bad += not ok
    print('%-52s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def seen(g):
    a = (0x24000, 0x14000)[g.b('back')]
    return bytes(g.vram[a:a + 64000])


def on(px, c, down=0):
    """a page with the pointer or an arrow over it"""
    px, (x, y) = bytearray(px), tp.AT[c]
    w, h, q = t.K.picture(c - t.ck.PICS[0])
    for i in range(h):
        px[(y + down + i) * 320 + x:(y + down + i) * 320 + x + w] = q[i * w:i * w + w]
    return dark(px)


def ready(g, at='hv_1'):
    t0 = g.cycles
    g.until(at)
    SLOW.append((g.cycles - t0) / 1773447)


def press(g, stick=15, fire=1, key=0xFF, at='hv_1'):
    """at hv_1: one push, then wait for the next time it asks"""
    g.ram[0x278], g.ram[0x284], g.ram[0x2FC] = stick, fire, key
    g.until('hv_x')
    g.step()
    g.ram[0x278], g.ram[0x284] = 15, 1
    ready(g, at)


def idle(g):
    g.ram[0x278], g.ram[0x284], g.ram[0xD20F], g.ram[0x2FC] = 15, 1, 0xFF, 0xFF


def menu(g, i, what):
    check(what, seen(g) == on(PAGES[AT['menu']].px, tp.POINTER, 24 * i))


UP, DOWN, LEFT, RIGHT = 14, 13, 11, 7


def topic(i):
    g, r = t.Game(2), kr.Ref(t.A, 2)
    g.ram[lab['message']:lab['message'] + 3] = g.keep
    r.diff, r.rndix = t.HARD, 0
    r.reset()
    idle(g)

    def update():
        g.until('step')
        tt, last = g.b('tt'), g.b('tlast')
        g.until('stepend')
        r.update(0, 0, 0, 0, tt, last + 256)
    for _ in range(3):
        g.until('main')
        update()
    code = bytes(g.ram[lab['lvt']:0x7000])
    g.ram[lab['helpfg']] = 0x11
    ready(g)
    menu(g, 0, 'the menu of the help')
    for j in range(i):
        press(g, DOWN)
    menu(g, i, 'down: topic %d' % i)
    if i == 4:
        press(g, DOWN)
        menu(g, 4, 'down: no further')
    a = AT['topic%d' % i]
    n = (AT['topic%d' % (i + 1)] if i < 4 else AT['ending']) - a
    press(g, fire=0)
    for j in range(n):
        if j:
            press(g, *((RIGHT, 1), (DOWN, 1), (15, 0), (15, 1, 7))[j % 4])
        check('  page %d of %d' % (j + 1, n), seen(g) == dark(PAGES[a + j].px))
    press(g, RIGHT)
    check('  right: no further', seen(g) == dark(PAGES[a + n - 1].px))
    press(g, LEFT)
    check('  left', seen(g) == dark(PAGES[a + max(0, n - 2)].px))
    press(g, RIGHT)
    press(g, fire=0)
    menu(g, i, 'fire on the last page: the menu')
    press(g, fire=0)
    press(g, key=0x1C)
    menu(g, i, 'Esc: the menu')
    press(g, UP)
    menu(g, max(0, i - 1), 'up')
    press(g, key=0x1C, at='main')
    check('Esc: the game; its code is back', bytes(g.ram[lab['lvt']:0x7000]) == code)
    check('  the music of the level from its start', g.b('muon') == 1 and g.b('mst_hi') == g.ram[t.HDR + 37] and g.b('mst_b') == g.ram[t.HDR + 38])
    idle(g)
    for _ in range(3):
        update()
        g.until('main')
    check('  it goes on', t.refstate(r) == g.state())
    clock = g.b('tcnt')
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
        g.ram[lab['tcnt']] = g.b('tlast')
        g.step()
    g.ram[lab['tcnt']] = clock
    check('  the picture', g.render()[2][24 * 960:224 * 960] == b''.join(bytes(c for v in row for c in t.ck.EGA_PALETTE[v]) for row in t.picture(r)))


def title():
    g = object.__new__(t.Game)
    t.Machine.__init__(g)
    g.snds, g.instant_blit = [], True
    data = open(os.path.join(ARGS[1], 'KEEN4.ATR' if ARGS[2] == 'atr' else 'KEEN4.CAR'), 'rb').read()
    g.boot_atr(data) if ARGS[2] == 'atr' else g.boot_car(data, 127 if ARGS[2] == 'car127' else 0)
    idle(g)
    g.until('menu.tti_3')
    for what in ('the title', 'the menu'):
        g.ram[lab['helpfg']] = 0x11
        ready(g)
        menu(g, 0, 'HELP in ' + what)
        press(g, key=0x1C, at='menu.tm_loop')
        while g.b('pend') or g.blit_addr is not None or not g.b('menu.ton'):
            g.step()
        check('  Esc: the main menu', dark(seen(g)) == dark(mk.menu(t.K, 0, 0)) and not g.b('muon') and not g.b('msgr'))


def ending():
    g = t.Game(3)
    g.ram[lab['message']:lab['message'] + 3] = g.keep
    idle(g)
    g.until('stepend')
    g.ram[lab['council']], g.ram[lab['msgq']], g.ram[lab['leave']] = 8, lab['m_council'], 1
    g.snds = []
    for _ in range(2000):                           # the council member's words, then Keen's
        g.until('pressed') if g.mpu.pc != lab['pressed'] else g.step()
        if g.b('council') == 8 and g.mpu.pc == lab['pressed']:
            g.ram[0x284] = 0
            g.step()
            g.until('msrel')
            g.ram[0x284] = 1
            for _ in range(3_000_000):
                if g.mpu.pc in (lab['pressed'], lab['ending']):
                    break
                g.step()
            if g.mpu.pc == lab['ending']:
                break
    check('after the words of the eighth: the ending', g.mpu.pc == lab['ending'])
    for i, p in enumerate(PAGES[AT['ending']:AT['menu']]):
        ok, want = True, [(px, n) for px, n in p.states]
        for px, n in want:
            left = n
            while left > 0:
                ready(g, 'tics')
                ok &= seen(g) == dark(px) and g.mpu.a == min(left, g.mpu.a)
                left -= g.mpu.a
                n1 = g.mpu.a
                g.until('tw_1')
                g.ram[lab['tcnt']] = g.b('ms_t') + n1 & 255     # (the time is over)
            ok &= left == 0
        ready(g, 'en_3')
        a = seen(g)
        g.ram[lab['tcnt']] = g.b('ms_t') + 70 & 255
        g.step()
        g.until('en_2')
        g.until('en_3')
        ok &= {a, seen(g)} == {on(p.px, tp.ARROWS[0]), on(p.px, tp.ARROWS[1])}
        check('  page %d, %d steps, the arrow' % (i + 1, len(want)), ok)
        if i == 0:
            s = t.A['songs'][mk.ENDSONG]
            at = lab['endvp'] * 256
            check('  its music', bytes(g.vram[at:at + len(s)]) == s and g.b('muon') == 1 and g.b('mst_hi') == lab['endhi'] and g.b('mst_b') == lab['endbk'])
        g.ram[0x284] = 0
        g.until('en_4')
        g.ram[0x284] = 1
    g.until('titles')
    check('then quiet, no more lives', not g.b('muon') and g.b('council') == 8 and g.b('lives') == 255)
    g.ram[lab['score'] + 1], g.ram[0xD20F] = 0x25, 0xFF
    g.ram[lab['titles']:lab['titles'] + 3] = g.title
    g.sio_fail = lambda cmd, sec: True
    g.until('lv19.hn_2')
    at = lab['lv19.ht'] + 4
    check('the high scores: first place, with eight council members', g.b('level') == 19 and g.b('demo') == 5 and g.ram[at] == 0 and g.ram[at + 21] == 0x25 and g.ram[at + 23] == 8)


for part in PARTS:
    title() if part == 'title' else ending() if part == 'ending' else topic(int(part))
print('the longest wait: %.1f s' % max(SLOW))
print('%d wrong' % bad)
sys.exit(bad > 0)
