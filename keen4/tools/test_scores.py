#!/usr/bin/env python3
"""
test_scores.py <Keen 4 folder> <build folder> atr|car|car127 show|first|last|disk|ways

The high scores on the real image in the simulator. show: as they come between the demos, with other names in them:
all of recording 5, every eighth picture. first, last: a game ends with enough points for that place, a name is typed;
then the game starts again with the same disk. disk: with no disk, a wrong one and a write-protected one. ways: too few points,
Esc, fire.
"""
import os
import sys

ARGS, PART = sys.argv[1:4], sys.argv[4]
sys.argv = ['test_demo.py'] + ARGS
import test_demo as d                               # noqa: E402

t, lab, kr, mk = d.t, d.lab, d.kr, d.mk
CODE = {c: i for i in range(127, -1, -1) for c in [chr(t.Machine().ram[0xFB51 + i])]}
DEL, RET, ESC = 0x34, 0x0C, 0x1C
NEW = [('The quick, brown (f', 98765400, 8), ('jumps_over-the*lazy', 1203000, 3)] + [(n, 10000, 0) for n in
      ('Jason Blochowiak', 'Adrian Carmack', 'John Carmack', 'Tom Hall', 'John Romero')] + [('DOG!?=+', 90000, 1)]
OLD = [(n, 10000, 0) for n in ("Id Software - '91", '', 'Jason Blochowiak', 'Adrian Carmack', 'John Carmack', 'Tom Hall', 'John Romero', '')]
PAGE = 3 + 1 + mk.SLOTS * mk.SLOT_PAGES             # of KEEN4-SAVE.ATR, as an index of its sectors
bad = 0


def check(what, ok):
    global bad
    bad += not ok
    print('%-60s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def page(table):
    out = b'K4HS'
    for name, points, council in table:
        out += name.encode() + bytes(20 - len(name)) + int(str(points // 100), 16).to_bytes(3, 'little') + bytes([council])
    return out


def table(p):
    return [(bytes(e[:20]).split(b'\0')[0].decode(), 100 * int(e[20:23][::-1].hex()), e[23]) for e in (p[4 + 24 * i:28 + 24 * i] for i in range(8))]


def blank():
    b = open(os.path.join(ARGS[1], 'KEEN4-SAVE.ATR'), 'rb').read()[16:]
    s = [b[i:i + 128] for i in (0, 128, 256)] + [b[i:i + 256] for i in range(384, len(b), 256)]
    s[3] = b'K4SV' + bytes(252)
    s[PAGE] = bytes(256)
    return s


def start(seq=0, disk=None):
    g = d.Title(seq)
    if g.atr is None:
        g.atr = disk
    elif disk:                                          # (the game's own disk: what it has in that place)
        g.atr[-1] = disk[PAGE]
    return g


def sector(g):
    return g.atr[PAGE] if ARGS[2] != 'atr' else g.atr[-1]


def over(g, points, council):
    """a game ends"""
    g.ram[lab['lives']] = 255
    g.ram[lab['score']:lab['score'] + 3] = int(str(points // 100), 16).to_bytes(3, 'little')
    g.ram[lab['council']] = council


def model():
    r = kr.Ref(t.A, 19)
    r.diff, r.rndix = t.HARD, 0
    r.reset()
    r.rndix = 0
    return r


def same(g, r, tab):
    return g.render()[2][24 * 960:224 * 960] == b''.join(bytes(c for v in row for c in t.ck.EGA_PALETTE[v]) for row in t.picture(r, True, tab))


def shown(g):
    """the next picture is up"""
    while not g.b('pend'):
        g.step()
    while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
        g.step()


def plays(g, tab, every=8, updates=999):
    """(updates, pictures, what is wrong) of recording 5 with this table"""
    level, keys = d.demo(4)
    r, wrong, pictures, there = model(), 0, 0, False
    g.nums, g.acts = t.A['lv'][19]['nums'], [kr.NAMES[i] for i in t.A['lv'][19]['acts']]
    for u, (x, y, jump, pogo) in enumerate(keys[:updates]):
        if not there:
            g.until('step')
        there = False
        tt, last = g.b('tt'), g.b('tlast')
        g.until('stepend')
        r.update(x, y, jump, pogo, tt, last + 256)
        want, have = t.refstate(r), g.state()
        for k in ('lives', 'score'):
            want.pop(k, 0), have.pop(k, 0)
        if want != have:
            print('   update %d: %s' % (u, {k: (have[k], want[k]) for k in want if want[k] != have[k]}))
            return u, pictures, wrong + 1
        g.until('main')
        if u % every == every - 1 or u == 1:
            there = True
            g.until('step')
            while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:
                g.ram[lab['tcnt']] = g.b('dem.dclk')
                g.step()
            pictures += 1
            wrong += not same(g, r, tab)
    return u + 1, pictures, wrong


def typing(g, keys):
    for c in keys:
        g.until('lv19.hn_2')
        c = CODE[c] if isinstance(c, str) else c
        g.ram[0x2FC] = c
        while g.ram[0x2FC] == c:
            g.step()


def show():
    g = start(3, blank())
    g.vram[0x7FE00:0x7FE00 + 200] = page(NEW) + bytes(3) + b'\1'
    u, p, w = plays(g, NEW)
    check('recording 5: %d updates, %d pictures' % (u, p), not w and u == 271)
    g.until('titles')
    check('then the next one', g.b('msgr') == 0 and g.b('dseq') == 4)


def place(first):
    points, council, n = (123400, 8, 0) if first else (10100, 0, 7)
    was = OLD if first else [(a, 20000, 2) for a, _, _ in OLD[:7]] + [('Last', 10000, 1)]
    disk = blank()
    if not first:
        disk[PAGE] = page(was) + bytes(56)
    g = start(0, disk)
    over(g, points, council)
    g.until('lv19.hn_2')
    tab = was[:n] + [('', points, council)] + was[n:7]
    check('the new place, no name yet', table(g.ram[lab['lv19.ht']:]) == tab)
    g.ram[lab['lv19.hblnk']] = g.b('tcnt')
    typing(g, 'Me, mx')
    typing(g, [DEL, DEL, 'M', 'y', 's', 'e', 'l', 'f'])
    g.until('lv19.hn_2')
    if g.b('lv19.hcon'):                                # (the cursor off)
        g.ram[lab['lv19.hblnk']] = g.b('tcnt') - 40 & 255
        g.until('lv19.hn_1')
        g.until('lv19.hn_2')
    while g.b('pend') or g.blit_addr is not None:
        g.step()
    tab[n] = ('Me, Myself', points, council)
    check('the picture with it', same(g, model(), tab))
    typing(g, [RET])
    u, p, w = plays(g, tab, 40)
    check('then recording 5: %d updates, %d pictures' % (u, p), not w and u == 271)
    check('on the disk', sector(g)[:4] == b'K4HS' and table(sector(g)) == tab)
    g.until('titles')
    g.until('menu.tti_3')
    check('then the title', g.b('dseq') == 0 and g.b('lives') == 3)
    disk = g.atr
    g = d.Title(3)
    g.atr = disk
    u, p, w = plays(g, tab, 20, 41)
    check('a new start with the same disk: %d pictures' % p, not w)


def disks():
    for what, disk in (('no disk', None), ('another disk', [bytes(128)] * 3 + [b'\x11' * 256] * 700), ('write-protected', blank())):
        g = start(0, disk)
        if what == 'write-protected':
            g.sio_fail = lambda cmd, sec: cmd == 0x57
        over(g, 5000000, 2)
        if what == 'no disk':
            g.sio_fail = lambda cmd, sec: True
        before = list(disk or [])
        typing(g, 'Ann')
        typing(g, [RET])
        tab = [('Ann', 5000000, 2)] + OLD[:7]
        u, p, w = plays(g, tab, 20, 41)
        check('%s: goes on, %d pictures' % (what, p), not w and (g.atr or []) == before)


def ways():
    g = start(0, blank())
    over(g, 10000, 8)
    u, p, w = plays(g, OLD, 20, 41)
    check('not enough points: only the table', not w and g.b('lives') == 3)
    for what, end in (('Esc: no name', ESC), ('fire: as Return', None), ('a long one', RET)):
        g = start(0, blank())
        over(g, 20000, 0)
        typing(g, 'Wide mmmmmmmmmmmmmmm' if end == RET else 'Bob')
        if end:
            typing(g, [end])
        else:
            g.until('lv19.hn_2')
            g.ram[0x284] = 0
            g.until('lv19.hn_9')
            g.ram[0x284] = 1
        name = {ESC: '', None: 'Bob'}.get(end)
        if name is None:                                # (until it is 112 wide, or 19 letters)
            f, name = t.K.chunk(3), ''
            for c in 'Wide mmmmmmmmmmmmmmm':
                if sum(f[514 + ord(v)] for v in name) < 112 and len(name) < 19:
                    name += c
        u, p, w = plays(g, [(name, 20000, 0)] + OLD[:7], 20, 41)
        check('%s ("%s")' % (what, name), not w and g.b('demo') == 5)


if __name__ == '__main__':
    dict(show=show, first=lambda: place(True), last=lambda: place(False), disk=disks, ways=ways)[PART]()
    print('%d wrong' % bad)
    sys.exit(bad > 0)
