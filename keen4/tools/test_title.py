"""test_title.py - the title screen and the menu of the real image in the simulator.

  python test_title.py <keen4 dir> <build dir> atr|car|car127 cards|easy|normal|return

cards: goes through both cards with stick, fire and keys, compares each picture
with the one mkimage.py draws, and starts a hard game. easy, normal: starts that
game with the keyboard, loses all lives and looks for the title again. About a
minute each. return: from the menu back to the demos.
"""
import os
import sys

ARGS, PART = sys.argv[1:4], sys.argv[4]
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import mkimage as mk                                # noqa: E402
import test_levels as t                             # noqa: E402

lab, FRAME = t.lab, 30000


class Title(t.Game):
    def __init__(self):
        t.Machine.__init__(self)
        self.instant_blit, self.snds = True, []
        data = open(os.path.join(ARGS[1], 'KEEN4.ATR' if ARGS[2] == 'atr' else 'KEEN4.CAR'), 'rb').read()
        if ARGS[2] == 'atr':
            self.boot_atr(data)
        else:
            self.boot_car(data, 127 if ARGS[2] == 'car127' else 0)
        self.ram[0xD20F] = 0xFF                             # (no key is down)
        self.stick(15, 1)
        self.until('titles')

    def stick(self, s, f):
        self.ram[0x278], self.ram[0x284] = s, f

    def run(self, frames):
        end = self.cycles + frames * FRAME
        while self.cycles < end:
            self.step()

    def push(self, s=15, f=1, frames=4):
        self.stick(s, f)
        self.run(frames)
        self.stick(15, 1)
        self.run(8)

    def key(self, c):
        self.ram[0x2FC] = c
        self.run(8)

    def screen(self, n):
        a = (0x14000, 0x24000)[n]
        return bytes(self.vram[a:a + 64000])

    def shown(self):
        return 1 - self.b('back')


bad = 0


def check(what, ok):
    global bad
    bad += not ok
    print('%-52s %s' % (what, 'ok' if ok else 'WRONG'))


def card(g, c, lit, what):
    for _ in range(3):                                  # (not while the mark is out)
        if g.b('menu.ton'):
            break
        g.run(30)
    want = bytes(v or mk.BLACK for v in mk.menu(t.K, c, lit))
    have = bytes(v or mk.BLACK for v in g.screen(1))
    check(what, g.shown() == 1 and g.b('menu.card') == c and g.b('menu.item') == lit and have == want)


def start(g, level):
    for _ in range(40_000_000):
        if g.mpu.pc == lab['main']:
            break
        g.step()
    check('  a game starts, difficulty %d' % level, g.mpu.pc == lab['main'] and g.b('diffic') == level and g.b('level') == 0
          and g.b('lives') == 3 and g.b('shots') == 5 and g.b('dead') == 0)


UP, DOWN = 14, 13
g = Title()
g.until('menu.tti_3')
title = bytes(v or mk.BLACK for v in t.K.picture(mk.TITLE)[2])
check('title', g.shown() == 0 and g.screen(0) == title)
check('display on', g.regs[0] & 1 if hasattr(g, 'regs') else True)
if PART == 'cards':
    g.push(f=0)
    card(g, 0, 0, 'fire: main menu')
    g.push(UP)
    card(g, 0, 0, 'up: stays at the first')
    g.push(DOWN)
    card(g, 0, 1, 'down')
    g.key(0x0A)
    g.push(f=0)
    g.run(20)
    p, want = g.screen(1), mk.paddle_war(t.K, 0, 0, None, 148, 148)
    check('fire on paddle war: it starts', bytes(v or mk.BLACK for v in p) == bytes(v or mk.BLACK for v in want))
    g.key(0x1C)
    card(g, 0, 6, 'Esc: back to the menu')
    g.push(DOWN, frames=150)
    card(g, 0, 7, 'down held: to the last, no further')
    n = g.screen(1)
    g.run(33)
    check('the mark blinks', g.screen(1) != n or g.b('menu.ton') == 0)
    g.key(0x1C)
    check('Esc: title', g.shown() == 0 and g.screen(0) == title)
    g.key(0x21)
    card(g, 0, 0, 'space: main menu')
    g.key(0x3E)
    card(g, 0, 2, 'S: save game')
    g.key(0x23)
    card(g, 0, 0, 'N: new game')
    g.key(0x0C)
    card(g, 1, 1, 'Return: new game menu, normal')
    g.key(0x1C)
    card(g, 0, 0, 'Esc: main menu')
    g.push(f=0)
    card(g, 1, 1, 'fire: new game menu')
    g.push(DOWN)
    card(g, 1, 2, 'down: hard')
    g.push(DOWN)
    card(g, 1, 2, 'down: stays')
    g.stick(15, 0)
    g.run(20)
    check('fire held: waits', g.mpu.pc < 0x900 or g.b('menu.card') == 1)
    g.stick(15, 1)
    start(g, 2)
elif PART == 'return':
    g.key(0x21)
    g.key(0x28)
    card(g, 0, 4, 'R: return to demo')
    g.ram[0x2FC] = 0x0C
    g.until('load_level')
    check('the first demo', g.b('demo') == 1)
else:
    level = ('easy', 'normal').index(PART)
    for k in (0x21, 0x0C) + (0x2A,) * (level == 0):
        g.key(k)
    card(g, 1, level, 'the keyboard: new game menu')
    g.ram[0x2FC] = 0x0C
    start(g, level)
    g.ram[lab['lives']], g.ram[lab['score']], g.ram[lab['dead']], g.ram[lab['level']] = 0, 5, 1, 3
    g.until('menu.tti_3')
    check('last life lost: title', g.shown() == 0 and g.screen(0) == title)
    g.push(f=0)
    card(g, 0, 0, 'fire: main menu')
print('%d wrong' % bad)
sys.exit(bad > 0)
