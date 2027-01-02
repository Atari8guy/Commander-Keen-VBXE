"""test_save.py - saved games and the menu in the middle of a game, on the real image in the simulator.

  python test_save.py <keen4 dir> <build dir> atr|car|car127 <part> [seed]

part: a level 0-18: plays there, saves with the keys a player would use, loads that in a machine just
started and compares memory, maps and picture, then plays on with the same input in both.
menu: the cards and switches in a game, and its ways out. disks: no disk, another one, a write-protected
one, a game of another build. names: what can be typed. title: load from the title.
"""
import os
import random
import sys

ARGS, PART, SEED = sys.argv[1:4], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 1
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import ck4data as ck                                # noqa: E402
import mkimage as mk                                # noqa: E402
import test_levels as t                             # noqa: E402

lab, W = t.lab, mk.WORDS
ESC, RET, DEL, YES, NO, UP, DOWN = 0x1C, 0x0C, 0x34, 0x2B, 0x23, 0x0E, 0x0F
SLOT = (0x1F, 0x1E, 0x1A, 0x18, 0x1D, 0x1B)
CODE = {c: i for i in range(127, -1, -1) for c in [chr(t.Machine().ram[0xFB51 + i])]} if PART != 'menu' else {}
bad = 0


def check(what, ok):
    global bad
    bad += not ok
    print('%-60s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def blank():
    d = open(os.path.join(ARGS[1], 'KEEN4-SAVE.ATR'), 'rb').read()[16:]
    return [d[i:i + 128] for i in (0, 128, 256)] + [d[i:i + 256] for i in range(384, len(d), 256)]


class Save(t.Game):
    def __init__(self, n):
        super().__init__(n)
        self.ram[lab['fixt']] = 3
        self.ram[lab['titles']:lab['titles'] + 3] = self.title
        self.stub = bytes(self.ram[lab['message']:lab['message'] + 3])
        if self.atr is None:
            self.atr = blank()
        self.ram[0xD20F] = 0xFF

    def real(self, on):
        self.ram[lab['message']:lab['message'] + 3] = self.keep if on else self.stub

    def update(self, p, out=True):
        x, y, f, s = p
        self.ram[0x278] = 15 & ~({-1: 4, 1: 8}.get(x, 0) | {-1: 1, 1: 2}.get(y, 0))
        self.ram[0x284], self.ram[0xD20F], self.ram[0xD209] = 1 - f, 0xFB if s else 0xFF, 0x21
        self.until('step')
        if not out:                                     # (he stays in the level)
            self.until('stepend')
            self.ram[lab['leave']] = 0
        self.until('main')

    def key(self, c, to='menu.tm_loop'):
        self.ram[0x278], self.ram[0x284], self.ram[0xD20F] = 15, 1, 0xFF
        self.ram[0x2FC] = c
        for _ in range(9_000_000):
            if self.ram[0x2FC] != c:
                break
            self.step()
        self.until(to)

    def type(self, s):
        for c in s:
            self.key(CODE[c], 'menu.ty_1')

    def menu(self):
        self.real(True)
        self.key(ESC)

    def seen(self):
        """the newest picture (pend: it will be shown in the next frame)"""
        while self.blit_addr is not None:
            self.step()
        a = 0x14000 + 0x10000 * (self.b('back') if self.b('pend') else 1 - self.b('back'))
        return bytes(self.vram[a:a + 64000])

    def maps(self):
        n = self.ram[t.HDR + 9] * 256
        return [bytes(self.xram[b * 0x4000:b * 0x4000 + n]) for b in (1, 2, 3)]


def card(what, g, *a, **o):
    have, want = g.seen(), bytes(v or mk.BLACK for v in mk.menu(t.K, *a, **o))
    have = bytes(v or mk.BLACK for v in have)
    if have != want:
        d = [(i % 320, i // 320) for i in range(64000) if have[i] != want[i]]
        print('   %d dots differ, x %d-%d, y %d-%d' % (len(d), min(x for x, y in d), max(x for x, y in d), d[0][1], d[-1][1]))
        from PIL import Image
        for nm, p in (('have', have), ('want', want)):
            im = Image.frombytes('P', (320, 200), p)
            im.putpalette([c for q in ck.EGA_PALETTE for c in q] + [0] * 720)
            im.save(os.path.join(os.environ.get('TMPDIR', '.'), 'menu_%s_%s.png' % (PART, nm)))
    check(what, have == want)


def names(*s):
    return list(s) + [None] * (mk.SLOTS - len(s))


def save(g, slot, name, old=''):
    g.key(0x3E)                                         # S, Return, its number, Return
    g.key(RET)
    g.key(SLOT[slot])
    g.key(RET, 'menu.ty_1')
    for _ in old:
        g.key(DEL, 'menu.ty_1')
    g.type(name)
    g.key(RET)


def load(g, slot, asks):
    g.key(0x00)                                         # L
    g.key(RET)
    g.key(SLOT[slot])
    if asks:
        g.key(RET, 'menu.co_4')
        g.real(True)
        g.ram[0x2FC] = YES
    else:
        g.ram[0x2FC] = RET
    for v in (lab["m_restore"], 0):                                   # (levels have code at the same addresses)
        while g.b('lslot') != v:
            g.step()
    g.until('main')


def compare(a, b, ram, maps):
    """memory of b against what a had: names of what differs"""
    inv = sorted((v, k) for k, v in lab.items() if '.' not in k and 0x80 <= v < 0xC000)
    out = {}
    for i in list(range(0x80, 0x100)) + list(range(0x900, lab['lvt'])) + list(range(0x7000, 0x8000)) + list(range(0x8000, 0x85C0)) + list(range(0xA100, 0xB600)) + list(range(0xBAE0, 0xBF00)):
        if ram[i] != b.ram[i]:
            v, k = max((v, k) for v, k in inv if v <= i)
            out.setdefault('%s@%04X' % (k, v), []).append((i - v, ram[i], b.ram[i]))
    print('   different:', ' '.join('%s%s' % (k, v[:3]) for k, v in out.items()))
    check('  the maps', maps == b.maps())


def differ(a, b):
    """True: nothing does"""
    for k in a:
        for i, (x, y) in enumerate(zip(a[k], b[k]) if k == 'objects' and len(a[k]) == len(b[k]) else [(a[k], b[k])]):
            if x != y:
                print('  ', k, i, x, y)
    return a == b


def level(n):
    rng = random.Random(SEED * 1000 + n)
    g = Save(n)
    keys = t.walker(rng) if n == 0 else t.player(rng)
    if n:
        r = t.kr.Ref(t.A, n)
        r.reset()
        g.ram[t.HDR + 6], g.ram[t.HDR + 7] = t.free_place(r, rng)
        g.call(lab['start_level'])
        g.mpu.pc = lab['main']
    for i in range(4):
        g.ram[lab['gems'] + i] = 1
    for _ in range(130):
        g.ram[lab['lives']] = 3
        g.update(next(keys), False)
    for f, v in (('score', 0x34), ('lives', 7), ('shots', 42), ('council', 3), ('wetsuit', 1), ('diffic', 2)):
        g.ram[lab[f]] = v
    g.until('step')
    g.until('stepend')
    while g.b('dead') or g.b('leave'):
        if g.b('leave'):                                # (back to the start)
            g.ram[lab['leave']], g.ram[lab['dead']] = 0, 1
        g.until('main')
        g.until('step')
        g.until('stepend')
    g.until('main')
    g.ram[lab['safe']], g.ram[lab['msgq']] = 200, 0     # (no window: the real message clears it)
    g.update((0, 0, 0, 0))
    g.menu()
    was = g.state()                                     # (there was one more update)
    save(g, n % 6, 'Level %d' % n)
    card('saved', g, 3, n % 6, True, names=['Level %d' % n if i == n % 6 else None for i in range(6)])
    d = g.atr[len(g.atr) - 242 if g.ram[lab['sdev']] == 0 else 3]
    print('   %d pages' % d[8 + 40 * (n % 6)])
    g.key(ESC)
    card('the main menu', g, 0, 2, True)
    g.key(0x28)
    g.key(RET, 'main')
    check('back in the game', was == g.state())
    ram, maps = bytes(g.ram), g.maps()                  # (now with the picture: animated tiles)
    b = Save((n + 5) % 19)                              # another one, in another level
    b.atr = g.atr
    b.menu()
    load(b, n % 6, True)
    b.nums, b.acts = g.nums, g.acts
    b.ram[t.HDR + 6:t.HDR + 8] = ram[t.HDR + 6:t.HDR + 8]   # (where he comes back to: changed above)
    check('loaded: level %d, the same things' % n, b.b('level') == n and differ(was, b.state()))
    compare(g, b, ram, maps)
    for m in (g, b):
        m.real(False)
    for i in range(90):
        p = next(keys)
        g.update(p)
        b.update(p)
        if os.environ.get('VARS') and i < 2:
            compare(g, b, bytes(g.ram), g.maps())
        if g.b('level') != n:
            check('they both leave the level, update %d' % i, b.b('level') == g.b('level'))
            return
        if not differ(g.state(), b.state()):
            check('they go on alike, update %d' % i, False)
            return
        if i % 10 == 0:
            if g.seen() != b.seen():
                check('the same picture, update %d' % i, False)
                return
    check('they go on alike, 90 updates', g.maps() == b.maps())


def menus():
    g = Save(3)
    for _ in range(20):
        g.update((1, 0, 0, 0))
    g.menu()
    was = g.state()
    card('Esc in a game', g, 0, 4, True)
    g.key(DOWN)
    g.key(DOWN)
    card('paddle war', g, 0, 6, True)
    g.key(RET, 'menu.pw_1')
    g.until('menu.pw_4')
    g.until('menu.pw_1')
    have, want = (bytes(v or mk.BLACK for v in p) for p in (g.seen(), mk.paddle_war(t.K, 0, 0, None, 148, 148)))
    check('  it starts', have == want)
    g.key(ESC)
    card('  and back', g, 0, 6, True)
    g.key(0x12)
    g.key(RET)
    card('configure', g, 4, 0)
    g.key(RET)
    card('sound', g, 5, 1)
    g.key(UP)
    g.key(RET)
    card('no sound', g, 5, 0, sfx=0)
    g.key(ESC)
    g.key(0x25)
    g.key(RET)
    card('music', g, 6, 1)
    g.key(0x23)
    g.key(0x0C)
    card('no music', g, 6, 0, mus=0)
    g.key(ESC)
    g.key(0x08)
    g.key(RET)
    card('options', g, 7, 0)
    g.key(RET)
    card('no score box', g, 7, 0, box=False)
    g.key(ESC)
    card('back', g, 4, 2)
    g.key(ESC)
    card('back: the main menu', g, 0, 3, True)
    g.key(ESC, 'menu.co_4')
    card('Esc: really quit?', g, 0, 3, True, dialog=(W['QUIT'], W['QUITY'], W['BACKOUT']))
    g.key(NO)
    card('no', g, 0, 3, True)
    g.key(0x23)
    g.key(RET)
    card('new game', g, 1, 1)
    g.key(RET, 'menu.co_4')
    card('  one is going on', g, 1, 1, dialog=(W['INGAME'], W['NEWY'], W['BACKOUT']))
    g.key(ESC)
    g.key(ESC)
    g.key(0x28)
    g.key(RET, 'main')
    check('back in the game', was == g.state())
    check('the switches: no sound, no music, no score box', g.ram[lab['play']] == 0x60 and g.b('muon') == 0 and g.ram[lab['scorebox']] == 0x60)
    n = len(g.snds)
    for _ in range(12):
        g.update((1, 0, 1, 0))
    check('  nothing is heard', g.b('curpri') == 0 and g.b('sreq') == 0 and len(g.snds) > n)
    g.menu()
    g.key(0x12)
    g.key(RET)
    g.key(RET)
    card('sound again: still off', g, 5, 0, sfx=0)
    g.key(DOWN)
    g.key(RET)
    card('  on', g, 5, 1)
    g.key(ESC)
    g.key(0x25)
    g.key(RET)
    g.key(DOWN)
    g.key(RET)
    card('music on', g, 6, 1)
    g.key(ESC)
    g.key(ESC)
    g.key(0x2A)
    g.key(RET, 'menu.co_4')
    card('end game', g, 0, 5, True, dialog=(W['END'], W['ENDY'], W['BACKOUT']))
    g.ram[0x2FC] = YES
    g.until('titles')
    check('  yes: the title', g.b('score') == 0 and g.b('lives') == 3 and g.ram[lab['play']] == 8)
    g.ram[lab['titles']] = 0x60
    g.until('main')
    g.ram[lab['titles']:lab['titles'] + 3] = g.title
    g.until('step')
    g.until('main')
    g.menu()
    g.key(0x23)
    g.key(RET)
    g.key(0x39)
    g.key(RET, 'menu.co_4')
    g.ram[0x2FC] = YES
    g.until('load_level')
    check('a new game, hard', g.b('level') == 0 and g.b('diffic') == 2 and g.b('score') == 0)


def disks():
    g = Save(1)
    first = [bytes(s) for s in g.atr]
    g.menu()
    g.sio_fail = lambda cmd, sec: True
    g.key(0x3E)
    g.key(RET, 'menu.co_4')
    no = (W['NODISK'], W['ANYKEY'])
    card('no disk', g, 0, 2, True, dialog=no)
    g.key(RET)
    g.sio_fail = None
    other = [bytes([i % 251]) * len(s) for i, s in enumerate(blank())]
    g.atr = other[:]
    g.key(RET, 'menu.co_4')
    card('another disk', g, 0, 2, True, dialog=no)
    g.key(RET)
    check('  nothing written on it', g.atr == other)
    g.atr = first[:]
    save(g, 0, 'One')
    good = g.atr[:]
    check('saved', good != first)
    card('  its name', g, 3, 0, names=names('One'))
    g.key(SLOT[1])
    g.key(RET, 'menu.ty_1')
    g.type('Two')
    g.atr = other[:]
    g.key(RET, 'menu.co_4')
    card('the disk was changed before it is written', g, 3, 1, names=names('One'), dialog=no)
    check('  nothing written on it', g.atr == other)
    g.atr = good[:]
    g.key(RET)
    g.key(RET, 'menu.ty_1')
    g.type('Two')
    g.sio_fail = lambda cmd, sec: cmd == 0x57
    g.key(RET, 'menu.co_4')
    card('write-protected', g, 3, 1, names=names('One'), dialog=(W['NOWRITE'], W['ANYKEY']))
    check('  nothing written', g.atr == good)
    g.key(RET)
    g.sio_fail = None
    g.key(SLOT[0])
    g.key(RET, 'menu.ty_1')
    count = [0]

    def later(cmd, sec):
        count[0] += cmd == 0x57
        return cmd == 0x57 and count[0] > 4
    g.sio_fail = later
    g.key(RET, 'menu.co_4')
    g.sio_fail = None
    g.key(RET)
    card('an error while writing: the old one is gone, not half there', g, 3, 0, names=names())
    g.atr = good[:]
    i = next(i for i, s in enumerate(g.atr) if s[:4] == b'K4SV')
    s = bytearray(g.atr[i])
    s[12] ^= 1
    g.atr[i] = bytes(s)
    g.key(ESC)
    g.key(0x00)
    g.key(RET)
    card('load: one game', g, 2, 0, names=names('One'))
    g.key(RET, 'menu.co_4')
    card('  saved by another build', g, 2, 0, names=names('One'), dialog=(W['OTHER'], W['ANYKEY']))
    g.key(RET)
    g.key(DOWN)
    g.key(RET)
    card('an empty one: nothing', g, 2, 1, names=names('One'))
    g.atr = good[:]
    s = bytearray(g.atr[i])
    s[10] ^= 1
    g.atr[i] = bytes(s)
    g.key(ESC)
    g.key(RET)
    g.key(SLOT[0])
    g.ram[0x2FC] = RET                                  # (no question: it has just been saved)
    g.until('titles')
    check('damaged: the end, without points', g.b('level') == 1 and g.b('lives') == 255 and not any(g.ram[lab['score']:lab['score'] + 3]))


def typed():
    g = Save(2)
    g.menu()
    g.key(0x3E)
    g.key(RET)
    card('save', g, 3, 0)
    g.key(RET, 'menu.ty_1')
    g.type('Ab 1!')
    for on in (True, False):
        while g.b('menu.ton') != on:
            g.step()
        g.until('menu.ty_1')
        card('typing, cursor %d' % on, g, 3, 0, typing=('Ab 1!', on))
    g.key(DEL, 'menu.ty_1')
    g.key(DEL, 'menu.ty_1')
    g.key(0x81, 'menu.ty_1')
    g.key(ESC)
    card('Esc: nothing saved', g, 3, 0)
    g.key(RET, 'menu.ty_1')
    for _ in range(3):
        g.key(DEL, 'menu.ty_1')
    g.key(RET)
    card('no name', g, 3, 0, names=names('Untitled'))
    g.key(SLOT[5])
    g.key(RET, 'menu.ty_1')
    for _ in range(40):
        g.key(CODE['i'], 'menu.ty_1')
    g.key(RET)
    card('32 letters', g, 3, 5, names=['Untitled'] + [None] * 4 + ['i' * 32])
    g.key(SLOT[4])
    g.key(RET, 'menu.ty_1')
    for _ in range(40):
        g.key(CODE['W'], 'menu.ty_1')
    g.key(RET)
    w = mk.glyph(t.K, ord('W'))[0]
    card('as many as there is room for', g, 3, 4, names=['Untitled'] + [None] * 3 + ['W' * -(-138 // w), 'i' * 32])
    g.key(SLOT[0])
    g.key(RET, 'menu.ty_1')
    g.type('x')
    g.key(RET)
    card('the old name goes on', g, 3, 0, names=['Untitledx'] + [None] * 3 + ['W' * -(-138 // w), 'i' * 32])


def title():
    g = Save(4)
    g.menu()
    save(g, 2, 'From here')
    b = Save(4)
    b.atr, b.ram[lab['msg']] = g.atr, 0
    b.real(True)
    b.mpu.pc = lab['mn_t']
    b.until('menu.tti_3')
    b.key(RET)
    card('the menu of the title', b, 0, 0)
    b.key(0x3E)
    b.key(RET)
    card('save: not without a game', b, 0, 2)
    load(b, 2, False)
    check('loaded', b.b('level') == 4 and b.state() == g.state() and b.maps() == g.maps())


if __name__ == '__main__':
    if PART.isdigit():
        level(int(PART))
    else:
        dict(menu=menus, disks=disks, names=typed, title=title)[PART]()
    print('%d wrong' % bad)
    sys.exit(bad > 0)
