#!/usr/bin/env python3
"""
test_message.py <Keen 4 folder> <build folder> atr|car|car127 <part...>

The windows over the picture, pixel by pixel, and that the game goes on as it was.
Parts: talk (everybody who says something), again (dying: try again, or to the map),
over (the last life), enter (the window and the countdown while a level is loaded).
"""
import os
import sys

ARGS, PARTS = sys.argv[1:4], sys.argv[4:]
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import mkimage as mk                                # noqa: E402
import test_levels as t                             # noqa: E402

lab, bad = t.lab, 0
WIN, BLACK = mk.message_pictures(t.K), mk.BLACK
GEO = [((40 - w) // 2 * 8 - 8, (25 - h) // 2 * 8 - 8, w * 8 + 16, h * 8 + 16) for w, h in mk.KINDS] + [(216, 64, 48, 64)]


def check(what, ok):
    global bad
    bad += not ok
    print('%-46s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def seen(g):
    a = (0x24000, 0x14000)[g.b('back')]
    return bytes(g.vram[a:a + 64000])


def over(scr, name):
    px, kind = WIN[name]
    x, y, w, h = GEO[kind]
    scr = bytearray(scr)
    for j in range(h):
        for i in range(w):
            if px[j * w + i] != 255:
                scr[(y + j) * 320 + x + i] = px[j * w + i] or BLACK
    return bytes(scr)


def frame(scr, n, c):
    scr, y = bytearray(scr), 56 + AGAIN[n]
    for j in range(14):
        for i in range(153):
            if j in (0, 1, 12, 13) or i in (0, 1, 151, 152):
                scr[(y + j) * 320 + 84 + i] = c
    return bytes(scr)


AGAIN, = {v.choices for nm, v in mk.windows(t.K).items() if nm[:5] == 'again'}


def run(g, frames):
    end = g.cycles + frames * 30000
    while g.cycles < end:
        g.step()


def push(g, s=15, f=1, key=None):
    g.ram[0x278], g.ram[0x284] = s, f
    if key:
        g.ram[0x2FC] = key
    run(g, 3)
    g.ram[0x278], g.ram[0x284] = 15, 1


def game(level):
    g = t.Game(level)
    g.ram[lab['message']:lab['message'] + 3] = g.keep
    g.ram[0x278], g.ram[0x284], g.ram[0xD20F], g.ram[0x2FC] = 15, 1, 0xFF, 0xFF
    for _ in range(3):
        g.until('step')
        g.until('main')
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
        g.step()
    return g


def talk(g, n, names, what):
    """message n shows these windows, one over the other; then the game goes on"""
    g.until('step')
    g.until('stepend')
    was, code = None, bytes(g.ram[lab['lvt']:0x7000])
    g.ram[lab['msgq']] = n
    g.until('message')
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
        g.step()
    scr = seen(g)
    for i, nm in enumerate(names):
        g.until('pressed')
        scr = over(scr, nm)
        check('%s, window %d' % (what, i + 1), seen(g) == scr)
        push(g, f=0) if i % 2 else push(g, key=0x21)
    g.until('main')
    check('%s: the level is as it was' % what, bytes(g.ram[lab['lvt']:0x7000]) == code and g.b('msgq') == 0)
    g.until('step')
    g.until('main')


if 'talk' in PARTS:
    for level, council in ((7, 3), (5, 7)):
        g = game(level)
        i = int(level != 7)
        g.ram[lab['council']] = council
        talk(g, 4, ['lindsey%d' % i, 'thanks%d' % i, 'talk2'], 'Lindsey, level %d' % level)
        talk(g, 8, ['council0', 'keen%d' % (council - 1), 'talk2'], 'council member %d' % council)
        if i:
            talk(g, 5, ['janitor%d' % j for j in range(5)], 'janitor')
            talk(g, 7, ['suit', 'talk2'], 'wetsuit')
            talk(g, 6, ['swim'], "can't swim")
if 'again' in PARTS:
    for level, way in ((1, 'again'), (13, 'map'), (16, 'esc')):
        g = game(level)
        g.ram[lab['dead']], lives = 1, g.b('lives')
        g.until('message')
        while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
            g.step()
        scr = over(seen(g), 'again%d' % level)
        g.until('ag_1')
        run(g, 2)
        check('level %d: the question' % level, seen(g) in (frame(scr, 0, 12), frame(scr, 0, 1)))
        a = seen(g)
        for _ in range(20):
            run(g, 1)
            if seen(g) != a and g.blit_addr is None:
                break
        run(g, 1)
        check('  it blinks', seen(g) != a and seen(g) in (frame(scr, 0, 12), frame(scr, 0, 1)))
        push(g, s=13)
        run(g, 2)
        check('  down', seen(g) in (frame(scr, 1, 12), frame(scr, 1, 1)))
        if way == 'again':
            push(g, s=14)
            run(g, 2)
            check('  up', seen(g) in (frame(scr, 0, 12), frame(scr, 0, 1)))
        push(g, key=0x1C) if way == 'esc' else push(g, f=0)
        g.until('main')
        check('  then: %s' % way, g.b('level') == (level if way == 'again' else 0) and g.b('lives') == lives - 1 and g.b('dead') == 0)
if 'over' in PARTS:
    g = game(2)
    g.ram[lab['lives']], g.ram[lab['dead']], g.ram[lab['council']] = 0, 1, 5
    g.until('message')
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
        g.step()
    scr = over(seen(g), 'over')
    g.until('pressed')
    check('game over', seen(g) == scr)
    at = g.cycles
    g.until('titles')
    check('  for four seconds (%.1f)' % ((g.cycles - at) / 1773447), 3.5 < (g.cycles - at) / 1773447 < 4.7)
    check('  a new game', g.b('council') == 0 and g.b('lives') == 3)
if 'enter' in PARTS:
    g = game(0)
    for level in (4, 18, 0):
        g.ram[lab['level']] = level
        g.until('main')
        g.mpu.pc = lab['load_level']
        sp = g.mpu.sp                                       # (as if main had called it)
        for v in (lab['main'] - 1 >> 8, lab['main'] - 1 & 255):
            g.ram[0x100 + g.mpu.sp] = v
            g.mpu.sp = g.mpu.sp - 1 & 255
        g.until('message')
        while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
            g.step()
        scr = over(seen(g), 'enter%d' % level)
        ok = []
        for i in range(5):
            g.until('cdown')
            if i == 0:
                check('into level %d' % level, seen(g) == scr)
            g.step()
            run(g, 1)
            px, scr = WIN['count'][0][576 * i:576 * i + 576], bytearray(scr)
            for j in range(24):
                scr[(104 + j) * 320 + 80:(104 + j) * 320 + 104] = bytes(v or BLACK for v in px[24 * j:24 * j + 24])
            ok.append(seen(g) == bytes(scr))
        check('  the countdown %s' % ok, all(ok))
        g.until('main')
        check('  there', g.b('level') == level and g.b('cdn') == 0 and g.mpu.sp == sp)
print('%d wrong' % bad)
sys.exit(bad > 0)
