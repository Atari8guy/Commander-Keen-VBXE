#!/usr/bin/env python3
"""
test_paddle.py <Keen 4 folder> <build folder> atr|car|car127 game|lost|won [seed]

Paddle War on the real image in the simulator, against a model of USL_PlayPaddleWar: points, paddles, ball and
speed after every picture, the sounds, and the pictures themselves. game: 1500 pictures.
lost, won: until somebody has 21 points, with the words at the end.
"""
import os
import random
import sys

ARGS, PART, SEED = sys.argv[1:4], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 1
sys.argv = ['test_save.py'] + ARGS + ['none']
import test_save as s                               # noqa: E402

t, lab, mk, W = s.t, s.lab, s.mk, s.W
KEY, N = 0x0A, t.sound.NAMES.index
RND = mk.rndtab(t.K)
bad = 0


class Model:
    def __init__(self, rndix):
        self.ix = rndix
        self.keen_x = self.comp_x = 148
        self.rx = self.ry = self.ys = self.xs = 0
        self.keen = self.comp = self.count = 0
        self.new, self.seen, self.keen_won, self.done = True, False, False, False
        self.ball, self.snds = None, []

    def rnd(self):
        self.ix = self.ix + 1 & 255
        return RND[self.ix]

    def tic(self, stick):
        if stick < 0:
            self.keen_x -= 2 * (self.keen_x > 78)
        elif stick > 0:
            self.keen_x += 2 * (self.keen_x < 219)
        if self.new:
            self.seen, self.delay, self.speedup, self.new = False, 70, 10, False
        if self.seen:
            self.count += 1
            if (self.count - 1) % 3:
                x = self.rx // 4
                if not x & 1:
                    x += self.rnd() & 1
                if self.comp_x + 6 < x and self.comp_x < 219:
                    self.comp_x += 1
                elif self.comp_x + 6 > x and self.comp_x > 78:
                    self.comp_x -= 1
        else:
            self.delay -= 1
            if self.delay:
                return
            self.seen, self.xs, self.ys = True, 1 - self.rnd() % 3, -3 if self.keen_won else 3
            self.rx, self.ry = 612, 396
        if not 78 <= (self.rx + self.xs) // 4 <= 228:
            self.snds.append(N('WALL'))
            self.xs = -self.xs
        self.rx += self.xs
        y = (self.ry + self.ys) // 4
        if y > 137 or y < 62:
            self.new, self.keen_won = True, y < 62
            self.keen += y < 62
            self.comp += y > 137
            self.snds.append(N('KSCORE' if y < 62 else 'CSCORE'))
            if 21 in (self.keen, self.comp):
                self.done = True
                return
        self.ry += self.ys
        x, y = self.ball = self.rx // 4, self.ry // 4
        if self.new:
            return
        at = None
        if self.ys < 0 and 66 <= y < 69 and self.comp_x - 5 <= x < self.comp_x + 11:
            at = self.comp_x
            self.snds.append(N('CPADDLE'))
        elif self.ys > 0 and 132 <= y < 135 and self.keen_x - 5 <= x < self.keen_x + 11:
            if self.ys // 4 < 3:
                self.speedup -= 1
                if not self.speedup:
                    self.ys, self.speedup = self.ys + 1, 10
            at = self.keen_x
            self.snds.append(N('PADDLE'))
        if at is not None:
            self.ys, self.xs = -self.ys, (x + 5 - at) // 2 - 4 or -1


def check(what, ok):
    global bad
    bad += not ok
    print('%-60s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def sgn(v):
    return v - 256 if v > 127 else v


def play(g, rng, goal, pictures, every=40):
    """(frames, pictures, wrong)"""
    g.snds = []
    g.until('menu.pw_1')
    m, last, frames, seen, aim = Model(g.b('rndix')), g.b('menu.plast'), 0, 0, 0
    if goal == 'won':                                   # (it is hard to beat)
        m.keen = g.ram[lab['menu.psk']] = 17
        g.ram[lab['menu.pshow']] = 1
    while True:
        # the stick: to where the ball is going, or away from it
        if goal == 'lost':
            stick = rng.choice((-1, 0, 1)) if frames % 9 == 0 else aim
        else:
            if not m.seen or m.ys < 0:
                aim_at = None
            elif frames % 30 == 0 or aim_at is None:
                aim_at = rng.choice((-5, 6, 0, 1))
            stick = 0 if aim_at is None or abs(m.rx // 4 - aim_at - 5 - m.keen_x) < 3 else 1 if m.rx // 4 - aim_at - 5 > m.keen_x else -1
        aim = stick
        keys = frames // 200 % 2
        g.ram[0x278] = 15 if keys else 15 & ~{-1: 4, 1: 8}.get(stick, 0)
        g.ram[0xD20F], g.ram[0xD209] = 0xFB if keys and stick else 0xFF, {-1: 6, 1: 7, 0: 0xFF}[stick]
        g.ram[lab['tcnt']] = g.b('menu.plast') + rng.choice((1, 1, 2, 2, 3, 4, 7)) & 255    # (not to wait: the simulator is slow)
        g.until('menu.pw_2')
        g.step()
        tics = g.b('menu.pn') or g.mpu.a
        drawn = m.ball if m.seen else None, m.keen_x, m.comp_x
        g.until('menu.pw_4')
        for _ in range(tics):
            if not m.done:
                m.tic(stick)
        have = (g.b('menu.psk'), g.b('menu.psc'), g.b('menu.pkx'), g.b('menu.pcx'), g.b('menu.pvis'), g.b('rndix'), bool(g.b('menu.pdone')))
        want = (m.keen, m.comp, m.keen_x, m.comp_x, int(m.seen), m.ix, m.done)
        if m.seen:
            have += (g.w('menu.prx'), g.w('menu.pry'), sgn(g.b('menu.psx')), sgn(g.b('menu.psy')))
            want += (m.rx, m.ry, m.xs, m.ys)
        if have != want or g.snds != m.snds:
            print('   picture %d, %d tics, stick %d: is %s %s, should be %s %s' % (frames, tics, stick, have, g.snds[-3:], want, m.snds[-3:]))
            return frames, seen, 1
        frames += 1
        if m.done:
            global END
            END = m.keen, m.comp, *drawn
            return frames, seen, 0
        g.until('menu.pw_1')
        if frames % every == 0 or frames < 3:
            while g.blit_addr is not None:              # (no time goes by meanwhile)
                g.ram[lab['tcnt']] = g.b('menu.plast')
                g.step()
            p = g.seen()
            want = mk.paddle_war(t.K, m.keen, m.comp, m.ball if m.seen else None, m.keen_x, m.comp_x)
            if bytes(v or mk.BLACK for v in p) != bytes(v or mk.BLACK for v in want):
                d = [(i % 320, i // 320) for i in range(64000) if (p[i] or mk.BLACK) != (want[i] or mk.BLACK)]
                print('   picture %d: %d dots differ, x %d-%d, y %d-%d' % (frames, len(d), min(x for x, y in d), max(x for x, y in d), d[0][1], d[-1][1]))
                return frames, seen, 1
            seen += 1
        if goal not in ('lost', 'won') and frames >= pictures:
            return frames, seen, 0


def main():
    rng = random.Random(SEED)
    g = s.Save(3)
    g.menu()
    g.key(KEY)                                          # P, Return
    s.card('the entry can be chosen', g, 0, 6, True)
    was = bytes(g.ram[lab['posx']:lab['posx'] + 4])
    g.ram[0x2FC] = s.RET
    frames, seen, wrong = play(g, rng, PART, 1500)
    check('%d pictures, %d looked at, %d:%d' % (frames, seen, g.b('menu.psk'), g.b('menu.psc')), not wrong)
    if PART in ('lost', 'won'):
        check('who has won', (g.b('menu.psk') == 21) == (PART == 'won'))
        g.until('menu.co_4')
        while g.blit_addr is not None:
            g.step()
        while g.blit_addr is not None or g.b('pend'):
            g.step()
        want = mk.menu(t.K, 0, 0, back=mk.paddle_war(t.K, *END), dialog=(W['LOST' if PART == 'lost' else 'WON'], W['PRESS']))
        have = g.seen()
        wrong = [(i % 320, i // 320) for i in range(64000) if (have[i] or mk.BLACK) != (want[i] or mk.BLACK)]
        check('what it says%s' % (wrong and ': %d dots, %s' % (len(wrong), (min(wrong), max(wrong), have[wrong[0][1] * 320 + wrong[0][0]], want[wrong[0][1] * 320 + wrong[0][0]])) or ''), not wrong)
        g.ram[0x278], g.ram[0xD20F] = 15, 0xFF
        g.key(s.RET)
    else:
        g.ram[0x278], g.ram[0xD20F] = 15, 0xFF
        g.key(s.ESC)
    s.card('then the menu', g, 0, 6, True)
    check('the game is as it was', bytes(g.ram[lab['posx']:lab['posx'] + 4]) == was)


if __name__ == '__main__':
    main()
    print('%d wrong' % (bad + s.bad))
    sys.exit(bad + s.bad > 0)
