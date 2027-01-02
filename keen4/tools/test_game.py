#!/usr/bin/env python3
"""
test_game.py <Keen 4 folder> <build folder> atr|car|car127 [easy|normal|hard]

The whole game in one go, on the real image, from the title to the title: a new game from the menu, over the map into every
level, a life lost, all eight council members, the ending, a place in the high scores, the next demo. Nothing is
loaded anew or reset in between. Nobody plays it: the test takes Keen to the doors on the map, the way out or
the council member; what happens there is up to the game. Each time a level (or the map) starts,
everything has to be where the model puts it. At the end the program and the pictures that stay in VRAM are as at the start.
"""
import sys

ARGS, DIFF = sys.argv[1:4], sys.argv[4] if len(sys.argv) > 4 else 'normal'
sys.argv = ['test_scores.py'] + ARGS + ['none']
import test_scores as sc                            # noqa: E402

d, t, lab, kr = sc.d, sc.t, sc.lab, sc.kr
K, A, bad = t.K, t.A, 0
DIFFS = ('easy', 'normal', 'hard')
COUNCIL = [n for n in range(1, 18) if 4 in K.level(n).info and n != kr.cr.JANITOR]
ORDER = [n for n in range(1, 19) if n not in COUNCIL] + COUNCIL
if "ONLY" in __import__("os").environ: ORDER = [int(v) for v in __import__("os").environ["ONLY"].split(",")]
HZ = 1773447


def check(what, ok):
    global bad
    bad += not ok
    print('%-64s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)
    return ok


def go(g, *names, limit=150_000_000):
    """to one of these places; on the way he presses fire whenever a window waits for it"""
    at, pressed, msrel = {lab[n]: n for n in names}, lab['pressed'], lab['msrel']
    inside = lab['lvt']
    for _ in range(limit):
        pc = g.mpu.pc
        if pc in at and (at[pc] != 'lv19.hsc_go' or g.b('level') == 19 and g.b('demo') == 5):       # (other code has been there, too)
            return at[pc]
        if pc >= inside and g.ram[pc] == CODE.get(pc):
            g.ram[0x284] = int(pc == msrel)
        g.step()
    raise RuntimeError('never got to %s (pc $%04X)' % (names, g.mpu.pc))


def words(g):
    """the window codes he presses fire in: the messages' code is only there meanwhile"""
    v = lab['msgvp'] * 256 - lab['lvt']
    return {lab[n]: g.vram[v + lab[n]] for n in ('pressed', 'msrel', 'ag_1')}


def starts(g, n, q):
    """level n has been loaded: as in the model q?"""
    go(g, 'sl_0')
    was = g.state_()
    for k in ('score', 'nextlife', 'lives', 'shots', 'drops'):
        setattr(q, k, was[k])
    q.rndix = g.b('rndix')
    go(g, 'main')
    g.nums, g.acts = A['lv'][n]['nums'], [kr.NAMES[i] for i in A['lv'][n]['acts']]
    q.reset()
    a, b = t.refstate(q), g.state()
    if not check('  level %d starts as it should' % n if n else '  the map, as it should be', g.b('level') == n and a == b):
        for k in a:
            if a[k] != b[k]:
                print('    %s is %s, should be %s' % (k, str(b[k])[:200], str(a[k])[:200]))


def state_(self):
    bcd = lambda n: int('%02x%02x%02x' % (self.b(n, 2), self.b(n, 1), self.b(n))) * 100
    return dict(score=bcd('score'), nextlife=bcd('nextlife'), lives=self.b('lives'), shots=self.b('shots'), drops=self.b('drops'))


def update(g, *ends):
    g.step()
    return go(g, 'main', *ends)


def put(g, x=None, y=None):
    for n, v in (('posx', x), ('posy', y)):
        if v is not None:
            g.ram[lab[n]], g.ram[lab[n] + 1] = v & 255, v >> 8 & 255


def door(n):
    """a place on the map where he touches the door of level n"""
    r = kr.Ref(A, 0)
    w, doors = r.lv.w, [i for i, v in enumerate(r.info) if v == 0xC000 + n]
    if n == 9:                                          # Miragia: only now and then (its door on the map is elsewhere)
        return 15 * 256, 26 * 256
    for free in (True, False):
        for i in doors:
            for p in range(16):
                x, y = i % w - p % 4, i // w - p // 4 + 1
                r.mappos = x * 256, y * 256
                if not free or not any(r.solid(x + a, y + b) for a in range(2) for b in range(2)):
                    r.reset()
                    if any(r.x1 >> 8 <= j % w <= r.x2 >> 8 and r.y1 >> 8 <= j // w <= r.y2 >> 8 for j in doors):
                        return r.mappos
    sys.exit('level %d: no place at its door' % n)


def enter(g, n):
    x, y = door(n)
    for u in range(900):
        space = u % 4 > 1
        g.ram[0xD20F], g.ram[0xD209] = 0xFB if space else 0xFF, 0x21
        g.ram[0x278] = 14 if n == 9 and {'MIR3', 'MIR4', 'MIR4B'} & {o[3] for o in g.state()['objects']} else 15       # (when the city is there)
        if u % (300 if n != 9 else 900) == 0:                                # (like after a life on the map)
            for name, v in (('mapx', x), ('mapy', y)):
                g.ram[lab[name]], g.ram[lab[name] + 1] = v & 255, v >> 8
            g.call(lab['start_level'])
            g.mpu.pc = lab['main']
        if update(g, 'next_level') == 'next_level':
            break
    g.ram[0xD20F], g.ram[0x278] = 0xFF, 15
    return check('level %2d %s: entered' % (n, K.level(n).name), g.b('goto_lv') == n)


def leave(g, n):
    """the way out, or to the council member"""
    for u in range(600):
        g.ram[lab['safe']] = 200
        if u % 60 == 0:
            if n in COUNCIL:                            # (a new start of the level, where they stand)
                lv = K.level(n)
                i = lv.info.index(4)
                g.ram[t.HDR + 6], g.ram[t.HDR + 7] = i % lv.w, i // lv.w
                g.call(lab['start_level'])
                g.mpu.pc = lab['main']
            else:
                put(g, (K.level(n).w - 2) * 256)
        if update(g, 'next_level', 'lv19.hsc_go') != 'main':       # (the eighth: the ending, all its pages, and then there)
            return True
    return False


def main():
    global CODE
    t.Game.state_ = state_
    CODE = {}
    g = d.Title(0)
    CODE = words(g)
    diff = DIFFS.index(DIFF)
    g.until('menu.tti_3')
    program = bytes(g.ram[0x900:lab['lvt']])
    a = A['vr_spr']
    stay = bytes(g.vram[a:0x7FE00])
    began = g.cycles
    for key in (0x21, 0x0C, (0x2A, 0x23, 0x39)[diff], 0x0C):        # any key; New Game; E, N, H; Return
        g.ram[0x2FC] = key
        for _ in range(60_000_000):
            if g.ram[0x2FC] == 0xFF and g.mpu.pc in (lab['menu.tm_loop'], lab['load_level']):
                break
            g.step()
    go(g, 'load_level')
    check('a new game, %s' % DIFF, g.b('diffic') == diff and g.b('level') == 0 and g.b('lives') == 3)
    r = kr.Ref(A, 0)
    r.diff = diff
    starts(g, 0, r)
    done, council = set(), 0
    for n in ORDER:
        if not enter(g, n):
            return
        here = r.mappos = g.w('mapx'), g.w('mapy')
        q = kr.Ref(A, n)
        q.diff = diff
        starts(g, n, q)
        if n == 3:                                      # a life
            g.ram[lab['dead']] = 1
            starts(g, n, q)
            check('  one life less', g.b('lives') == 2)
            g.ram[lab['lives']] = 3
        for _ in range(12):
            g.ram[lab['safe']] = 200
            update(g)
        if council == 7:                                # (somebody who plays has some by now)
            g.ram[lab['score']:lab['score'] + 3] = bytes((0x43, 0x05, 0))
        if not check('  done', leave(g, n)):
            return
        if n < 18:
            done.add(n)
        council += n in COUNCIL
        if council == 8:
            break
        r.done, r.last, r.foot = set(done), n if n < 18 else 0, bool(g.b('foot'))
        r.mappos = here
        go(g, 'load_level')
        r.foot = bool(g.b('foot'))
        starts(g, 0, r)
        check('  flags: %d, council members: %d' % (len(done), council), {i for i in range(19) if g.b('done', i)} == done and g.b('council') == council)
    check('eight council members', council == 8)
    took = (g.cycles - began) / HZ
    go(g, 'lv19.hsc_go')
    g.ram[0x284] = 1
    check('after the ending: the high scores', g.b('level') == 19 and g.b('council') == 8 and g.b('lives') == 255)
    sc.typing(g, 'All of it')
    sc.typing(g, [sc.RET])
    check('  his name', ('All of it', 54300, 8) in sc.table(g.ram[lab['lv19.ht']:]))
    g.until('titles')
    g.until('menu.tti_3', 400_000_000)
    check('the title', g.b('lives') == 3 and g.b('council') == 0 and not any(g.b('done', i) for i in range(19)))
    now = bytes(g.ram[0x900:lab['lvt']])
    inv = sorted((v, k) for k, v in lab.items() if '.' not in k and 0x900 <= v < lab['lvt'])
    print('   changed in the program:', ' '.join(sorted({max(x for x in inv if x[0] <= i + 0x900)[1] for i in range(len(now)) if now[i] != program[i]})))
    check('the pictures that stay in VRAM are as they were', bytes(g.vram[a:0x7FE00]) == stay)
    g.until('load_level')
    check('then the first demo', g.b('demo') == 1)
    print('   %.0f minutes of the Atari' % (took / 60))


if __name__ == '__main__':
    main()
    print('%d wrong' % bad)
    sys.exit(bad > 0)
