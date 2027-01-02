"""test_levels.py - boot KEEN4.ATR or KEEN4.CAR in vbxesim and play next to the
keen4ref.py model of the original with identical input.

Compared after every logic update: position, speeds, action, sprite, tiles he
touches, camera, the other objects, the sounds, score and gems, the bubbles. About every eighth update the screen is
compared pixel for pixel with one put together here from the game files, and the
list of animated tiles with the model's.
Deaths restart the level, and leaving it at the side leads to the next one, on
both sides; then the test goes on with the next level of its list.

With 'warp', Keen starts at random free places instead, a new one every 50
updates (the same poke on both sides), so random play sees the whole level. Most
of them are near creatures, platforms, poles, doors, switches and gem holders, and he has all four gems.

HUNT=slug,lick,... (creatures.py) starts him next to one of these instead, to shoot
it, jump on it or wait for what it does (with 'wait' only that).
EVERY=300: so many updates in one place.
DIFFICULTY=0 or 2 is the easy or the hard game (1, normal, if it is not given).

The random player runs and jumps one way for a while, pogos, looks up and down,
holds the stick up or down on his way (poles, doors, switches), and in between
presses anything.

Usage: python test_levels.py <keen4 dir> <build_t dir> atr|car|car127 <first level> <last level>
                         <updates per level> [seed] [warp] [png dir]
"""
import os
import random
import re
import sys
import time
from collections import Counter

from PIL import Image

import ck4data as ck
import sound                                        # noqa: E402
import keen4ref as kr
import mkimage as mk
from vbxesim import Machine

KEEN, BUILD, MEDIA = sys.argv[1], sys.argv[2], sys.argv[3]
FIRST, LAST, UPDATES = (int(x) for x in sys.argv[4:7])
SEED = int(sys.argv[7]) if len(sys.argv) > 7 else 1
WARP = len(sys.argv) > 8 and sys.argv[8] == 'warp'
IDLE = os.environ.get('IDLE') == '1'
HUNT = [c for c in os.environ.get('HUNT', '').split(',') if c]
HARD = int(os.environ.get('DIFFICULTY', '1'))             # 0 easy, 1 normal, 2 hard
EVERY = int(os.environ.get('EVERY', 400 if IDLE else 200 if 'wait' in HUNT else 70 if HUNT else 50))             # updates in one place
SHOTS = sys.argv[9] if len(sys.argv) > 9 else None

lab = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        lab[mm.group(2).lower()] = int(mm.group(1), 16)
A = mk.assets(KEEN)
K = A['k']
LEVELS = mk.levels(K)
HDR, PLAY = lab['hdr'], lab['play']


def px(name, n, cache={}):
    """pixels of a tile or sprite, decoded once"""
    if (name, n) not in cache:
        cache[name, n] = getattr(K, name)(n)
    return cache[name, n]


class Game(Machine):
    def __init__(self, n):
        super().__init__()
        self.snds = []                                      # the sounds asked for
        self.nums, self.acts = A['lv'][n]['nums'], [kr.NAMES[i] for i in A['lv'][n]['acts']]
        self.instant_blit = os.environ.get('REALBLIT') != '1'
        data = open(os.path.join(BUILD, 'KEEN4.ATR' if MEDIA == 'atr' else 'KEEN4.CAR'), 'rb').read()
        if MEDIA == 'atr':
            self.boot_atr(data)
        else:
            self.boot_car(data, 127 if MEDIA == 'car127' else 0)
        self.until('titles')                                # (test_title.py is for these)
        self.title = bytes(self.ram[lab['titles']:lab['titles'] + 3])
        self.ram[lab['titles']:lab['titles'] + 3] = bytes((0x4C, lab['newgame'] & 255, lab['newgame'] >> 8))
        at = lab['message']
        self.keep = bytes(self.ram[at:at + 3])                # (test_message.py is for these; the answer is always: try again)
        self.ram[at:at + 3] = b'\xa9\x00\x60'
        self.until('load_level')
        self.ram[lab['diffic']] = HARD
        self.ram[lab['level']] = LEVELS.index(n)
        self.until('main')

    def until(self, name, limit=60_000_000):
        for _ in range(limit):
            if self.mpu.pc == PLAY:
                self.snds.append(self.mpu.a)
            if self.mpu.pc == lab[name]:
                return
            self.step()
        raise RuntimeError('never got to %s (pc $%04X), OS: %s' % (name, self.mpu.pc, self.os_halt))

    def b(self, n, o=0):
        return self.ram[lab[n] + o]

    def w(self, n):
        return self.ram[lab[n]] | self.ram[lab[n] + 1] << 8

    def s(self, n):
        return self.b(n) - 256 if self.b(n) > 127 else self.b(n)

    def state(self):
        bub = [(self.b('bx0', i) | self.b('bx1', i) << 8, self.b('by0', i) | self.b('by1', i) << 8, self.s('bvx') if i == 0 else None,
                self.nums[self.b('bch', i)]) for i in range(self.b('nbub'))]
        N = lab['numobj']
        f = lambda o, k: self.ram[lab['obj'] + k * N + o]
        obs = [(f(o, 0) | f(o, 1) << 8, f(o, 2) | f(o, 3) << 8, None if f(o, 16) == 255 else self.nums[f(o, 16)], self.acts[f(o, 14)],
                f(o, 15), f(o, 34), f(o, 21), f(o, 26), f(o, 27), f(o, 28), f(o, 30), self.ram[lab['obj2'] + 2 * N + o]) for o in (self.b('olist', i) for i in range(self.b('nobs')))]
        bcd = lambda n: int('%02x%02x%02x' % (self.b(n, 2), self.b(n, 1), self.b(n))) * 100
        return dict(objects=obs, score=bcd('score'), nextlife=bcd('nextlife'), gems=[self.b('gems', i) for i in range(4)],
                    lives=self.b('lives'), shots=self.b('shots'), drops=self.b('drops'), safe=self.b('safe'), ydir=self.s('diry'), random=self.b('rndix'),
                    x=self.w('posx'), y=self.w('posy'), velx=self.s('velx'), vely=self.s('vely'), act=self.acts[self.b('act')] if self.b('act') < 255 else None,
                    timer=self.b('atimer'), dir=self.s('dir'), sprite=None if self.b('chunk') == 255 else self.nums[self.b('chunk')], jmpt=self.b('jmpt'),
                    top=self.b('topti'), bottom=self.b('botti'), left=self.b('leftti'), right=self.b('rightti'),
                    scrx=self.w('scrx'), scry=self.w('scry'), z=self.b('zlay'), clip=self.b('clipd'),
                    dead=bool(self.b('dead')), leave=bool(self.b('leave')), bubbles=bub)


def refstate(r):
    bub = [(b[0] & 0xFFFF, b[1] & 0xFFFF, b[2] if i == 0 else None, r.acts[b[3]][0]) for i, b in enumerate(r.bub)]
    obs = [(o['x'], o['y'], o['chunk'], o['act'], o['timer'] & 255, o['on'], o['zlay'], o['velx'] & 255, o['vely'] & 255, o['user1'] & 255 if o['kind'] != 'flag' else 0, o['user2'] & 255 if o['kind'] != 'flag' else 0, o['wait'])
           for o in r.obs]
    return dict(objects=obs, score=r.score, nextlife=r.nextlife, gems=r.gems[:], lives=r.lives, shots=r.shots, drops=r.drops, safe=r.safe, ydir=r.diry,
                random=r.rndix, x=r.x & 0xFFFF, y=r.y & 0xFFFF, velx=r.velx, vely=r.vely, act=r.act, timer=r.timer, dir=r.dir, sprite=r.chunk, jmpt=r.jmpt,
                top=r.topti, bottom=r.botti, left=r.leftti, right=r.rightti, scrx=r.scrx, scry=r.scry, z=r.zlay, clip=r.clip,
                dead=r.dead, leave=r.leave, bubbles=bub)


def extras(o, r):
    """the flames of a platform, the stars of a stunned creature: (layer, sprite, x, y)"""
    if o['kind'] == 'stunned':
        if o['was'] not in kr.cr.STARAT:
            return []
        x, y = kr.cr.STARAT[o['was']]
        return [(3, kr.cr.STARS[o['user2']] - ck.SPRITES[0], o['x'] + x, o['y'] + y)]
    if o['kind'] != 'plat' or not o['clip']:
        return []
    di = r.last >> 2 & 1
    at = [(0, 0, -0x10, 0x30)] if o['dir'] == 1 else [(1, 0, 0x300, 0x50)] if o['dir'] == -1 else [(0, 4, 0x20, 0x90), (0, 2, 0x2E0, 0x80)] if di or o['diry'] < 0 else []
    return [(z, 485 + n + di - ck.SPRITES[0], o['x'] + x, o['y'] + y) for z, n, x, y in at]


def scores(buf, table):
    """the high scores, CK_OverlayHighScores: [(name, points, council members)]"""
    f = K.chunk(3)
    tile = mk.textpages.tile8(K, 0x47)

    def text(codes, x, y):
        for c in codes:
            w, o = f[514 + c], f[2 + 2 * c] | f[3 + 2 * c] << 8
            for j in range(10):
                for i in range(w):
                    if f[o + j * ((w + 7) // 8) + i // 8] & 128 >> i % 8:
                        buf[y + j][x + i] ^= 15
            x += w
        return x
    for n, (name, points, council) in enumerate(table):
        y = 51 + 16 * n
        text(name.encode(), 24, y)
        for c in range(council):
            for i, v in enumerate(tile):
                buf[y + 1 + i // 8][0x98 + 8 * c + i % 8] = v
        digits = [ord(c) + 0x51 for c in str(points)]
        text(digits, 0x128 - sum(f[514 + c] for c in digits), y)


def picture(r, demo=False, table=None):
    """what the original would show, as rows of colour numbers"""
    sx, sy, lv = r.scrx >> 4, r.scry >> 4, r.lv
    buf = [bytearray(320) for _ in range(200)]

    def put(p, w, h, x, y):
        for j in range(max(0, -y), min(h, 200 - y)):
            row = buf[y + j]
            for i in range(max(0, -x), min(w, 320 - x)):
                v = p[j * w + i]
                if v != 255:
                    row[x + i] = v

    def sprite(n, x, y):
        w, h, p = px('sprite', n)
        t = K.sprites[n]
        put(p, w, h, (x + t[2] >> 4) - sx, (y + t[3] >> 4) - sy)
    cells = [(cx, cy, cy * lv.w + cx) for cy in range(sy >> 4, (sy + 199 >> 4) + 1) for cx in range(sx >> 4, (sx + 319 >> 4) + 1)]
    for cx, cy, o in cells:
        b, f = px('tile16', r.back[o]), r.fore[o] and px('tile16m', r.fore[o])
        for p in (b, f):
            if p:
                put(p, 16, 16, cx * 16 - sx, cy * 16 - sy)
    if table:
        scores(buf, table)
    things = [t for o in r.obs[::-1] if o['on'] and o['chunk'] is not None for t in [(o['zlay'], o['chunk'], o['x'], o['y'] + (o['user1'] if o['kind'] == 'berkeloid' else 0))] + extras(o, r)] + [(r.zlay, r.chunk, r.x, r.y)] * (r.chunk is not None)
    for z in range(4):
        if z == 3:
            for cx, cy, o in cells:
                if r.fore[o] and K.misc[r.fore[o]] & 0x80:
                    put(px('tile16m', r.fore[o]), 16, 16, cx * 16 - sx, cy * 16 - sy)
        for t in things:
            if t[0] == z:
                sprite(*t[1:])
    for b in r.bub:
        sprite(r.acts[b[3]][0], b[0], b[1])
    if table:
        return buf
    if demo:
        sprite(mk.SIGN, r.scrx + 0x800, r.scry + 0x80)
        return buf
    sprite(mk.BOX, r.scrx + 0x40, r.scry + 0x40)
    for c, (x, y) in zip('%9d%2d%2d' % (r.score, min(99, r.lives), min(99, r.shots)), mk.DIGITS):
        put(mk.digits(K)[int(c) + 1 if c > ' ' else 0], 8, 8, x + 4, y + 4)
    return buf


def player(rng):
    """endless (x direction, y direction, fire, space)"""
    while True:
        x, m = rng.choice((-1, 1)), rng.random()
        if rng.random() < .5:                           # a shot: both buttons
            for n, *p in ((rng.randint(0, 9), x, rng.randint(-1, 1), rng.randint(0, 1), 0), (rng.randint(1, 3), rng.choice((0, 0, x)), rng.choice((-1, 0, 0, 1)), 1, 1),
                          (rng.randint(1, 12), rng.choice((0, x)), rng.randint(-1, 1), 0, 0)):
                for _ in range(n):
                    yield p
        plan = []
        if m < .45:
            for _ in range(rng.randint(1, 4)):
                plan += [(rng.randint(1, 8), x, 0, 0, 0), (rng.randint(2, 9), x, 0, 1, 0), (rng.randint(6, 22), x, rng.choice((0, 0, 0, -1, 1)), 0, 0)]
        elif m < .62:
            plan = [(rng.randint(1, 4), 0, 0, 0, 0), (rng.randint(5, 40), 0, rng.choice((-1, 1)), 0, 0), (rng.randint(1, 4), 0, 1, 1, 0), (rng.randint(1, 8), 0, 0, 0, 0)]
        elif m < .7:
            plan = [(1, x, 0, 0, 1), (rng.randint(5, 40), x, 0, rng.randint(0, 1), 0), (1, rng.randint(-1, 1), 0, 0, 1), (rng.randint(3, 9), 0, 0, 0, 0)]
        elif m < .76:
            plan = [(rng.randint(1, 30), x, 0, 0, 0)]
        elif m < .93:
            y = rng.choice((-1, -1, 1))
            for _ in range(rng.randint(1, 4)):
                plan += [(rng.randint(1, 6), x, 0, 0, 0), (rng.randint(1, 4), x, y, 0, 0), (rng.randint(0, 9), x, y, rng.randint(0, 1), 0),
                         (rng.randint(3, 40), 0, y, 0, 0), (rng.randint(0, 2), 0, rng.choice((-1, 0, 1)), 1, 1), (rng.randint(0, 9), 0, y, 0, 0),
                         (rng.randint(0, 2), x, 0, 1, 0)]
        else:
            plan = [(rng.randint(1, 4), rng.randint(-1, 1), rng.randint(-1, 1), rng.randint(0, 1), rng.randint(0, 1)) for _ in range(8)]
        for n, *p in plan:
            for _ in range(n):
                yield p


def idle(rng):
    """IDLE=1: nothing for long, then something"""
    while True:
        for _ in range(rng.choice((20, 130, 280))):
            yield 0, 0, 0, 0
        p = rng.choice(((1, 0, 0, 0), (0, -1, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 1, 1), (0, 0, 0, 1)))
        for _ in range(rng.randint(1, 9)):
            yield p


def hunter(rng, r):
    """HUNT: shoots at the creature, hops on it with the pogo stick, or waits"""
    while True:
        m, near = .9 if 'wait' in HUNT else rng.random(), [o for o in r.obs if o['on'] and o['kind'] not in ('item', 'shot', 'friend', 'stunned')]
        o = min(near, key=lambda o: abs(o['x'] - r.x) + abs(o['y'] - r.y)) if near else None
        x = rng.choice((-1, 1)) if o is None else 1 if o['x'] > r.x else -1
        if m < .6:
            y = -1 if o and o['y2'] < r.y1 else 0
            plan = [(1, x, 0, 0, 0), (1, 0, y, 0, 0), (1, 0, y, 1, 1), (8, 0, y, 0, 0)] if rng.random() < .6 else [(2, x, 0, 1, 0), (2, x, 0, 0, 0), (1, x, 0, 1, 1), (8, x, 0, 0, 0)]
        elif m < .75:
            plan = [(1, x, 0, 0, 1), (25, x if rng.random() < .5 else 0, 0, 1, 0), (1, 0, 0, 0, 1)]
        else:
            plan = [(rng.choice((10, 40, 70)), 0, 0, 0, 0)]
        rock = [o for o in near if o['act'][:3] == 'MIM' and abs(o['y2'] - r.y2) < 0x500]
        if rock and rng.random() < .8:                      # it comes when he looks away
            o = min(rock, key=lambda o: abs(o['x'] - r.x))
            d = 1 if r.x > o['x'] else -1
            plan = [(rng.randint(2, 8), d, 0, 0, 0), (rng.randint(5, 50), 0, 0, 0, 0)]
            if rng.random() < .7:
                plan += [(2, -d, 0, 0, 0), (1, 0, 0, 0, 1), (4, 0, 0, 0, 0)]
        if any(o['on'] and (o['kind'] == 'stunned' or o['act'][:5] in ('ARAST', 'BIRDS', 'BIRDR')) for o in r.obs) and rng.random() < .9:
            plan = [(40, 0, 0, 0, 0)]                       # does it get up?
        for n, *p in plan:
            for _ in range(n):
                yield p


def walker(rng):
    """for the map: endless (x direction, y direction, fire, space)"""
    while True:
        p, b = (rng.randint(-1, 1), rng.randint(-1, 1)), rng.random() < .25
        for _ in range(rng.randint(1, 12) if b else rng.choice((rng.randint(1, 30), rng.randint(1, 30), 130))):
            yield p + ((rng.randint(0, 1), rng.randint(0, 1)) if b else (0, 0))


def map_place(g, r, rng):
    """somewhere on the map, some levels done, back from one of them perhaps, perhaps by foot"""
    lv, near = r.lv, rng.random()
    spots = [i for i, t in enumerate(lv.fore) if K.misc[t] in (11, 12, 13, 14)] if near < .35 else [i for i, v in enumerate(lv.info) if 0xC001 <= v <= 0xC012] if near < .6 else \
        [y * lv.w + x for x in range(12, 20) for y in range(18, 25)] if near < .8 else range(3 * lv.w, 58 * lv.w)
    while True:
        i = rng.choice(spots)
        x, y = i % lv.w + rng.randint(-3, 3), i // lv.w + rng.randint(-3, 3)
        if 2 < x < lv.w - 4 and 2 < y < 58 and not any(r.solid(x + a, y + b) for a in (0, 1) for b in (0, 1)):
            break
    p = rng.choice((0, .3, .7, 1))
    r.done, r.last, r.foot, r.mappos = {n for n in range(1, 18) if rng.random() < p}, rng.choice((0, 0, rng.randint(1, 17))), rng.random() < .15, (x * 256, y * 256)
    if r.foot:
        r.last = rng.choice((7, 11, 14))
    r.done |= {r.last} - {0}
    r.wetsuit = rng.random() < .6
    for f, v in (('mapx', 0), ('mapx', x), ('mapy', 0), ('mapy', y)):
        g.ram[lab[f] + (v > 0)] = v
    g.ram[lab['last']], g.ram[lab['foot']], g.ram[lab['wetsuit']] = r.last, r.foot, r.wetsuit
    for n in range(19):
        g.ram[lab['done'] + n] = n in r.done


def free_place(r, rng):
    lv = r.lv
    hot = [i for i, t in enumerate(lv.fore) if K.misc[t] & 127 in ((16,) if IDLE else (1, 2, 5, 6, 7, 8, 9, 10, 15))]
    here = [] if IDLE else [i for i, v in enumerate(lv.info) if any(v in nums and nums[v] <= HARD for c, (nums, _) in kr.cr.CREATURES.items() if not HUNT or c in HUNT)]
    rare = [i for i in hot if K.misc[lv.fore[i]] & 127 > 2] or hot
    for tries in range(10 ** 9):
        x, y = rng.randrange(3, lv.w - 6), rng.randrange(3, lv.h - 6)
        if here and tries < 300 and (HUNT or rng.random() < .6):
            i = rng.choice(here)
            x, y = max(3, min(lv.w - 7, i % lv.w + rng.randint(-6, 5))), max(3, min(lv.h - 7, i // lv.w + rng.randint(-4, 0 if HUNT else 2)))
        elif hot and rng.random() < .8:
            i = rng.choice(rng.choice((hot, rare)))
            x, y = max(3, min(lv.w - 7, i % lv.w + rng.randint(-3, 2))), max(3, min(lv.h - 7, i // lv.w + rng.randint(-4, 2)))
        if any(r.solid(x + i, y + j) for i in (-1, 0, 1, 2, 3) for j in (-1, 0, 1, 2)):
            continue
        if any(r.maxy <= b < y < r.maxy + 8 for b in r.rows[2:]):   # the camera would start below its end, in the original, too
            continue
        if r.swim or any(K.top[r.tile(x, q)] for q in range(y, min(y + 12, lv.h - 2))):
            return x, y


def play(n, updates):
    rng = random.Random(SEED * 1000 + n)
    g, r = Game(n), kr.Ref(A, n)
    r.diff, r.rndix = HARD, 0
    r.reset()
    keys, res = walker(rng) if n == 0 else hunter(rng, r) if HUNT else (idle if IDLE else player)(rng), Counter()
    want, have = refstate(r), g.state()
    entered = False
    for u in range(updates):
        if WARP and u % EVERY == 0 or entered:
            entered = False
            if n == 0:
                map_place(g, r, rng)
            else:
                r.start = free_place(r, rng)
                g.ram[HDR + 6], g.ram[HDR + 7] = r.start
            g.ram[lab['curpri']] = g.ram[lab['sreq']] = 0   # (it would wait for the end of a sound)
            g.call(lab['start_level'])
            g.mpu.pc = lab['main']
            r.reset()
            for i in range(4):
                g.ram[lab['gems'] + i] = r.gems[i] = 1
            if HUNT:
                g.ram[lab['shots']] = r.shots = 20
        if (HUNT or WARP) and r.lives < 2:                            # (the last life ends the game: no random places)
            g.ram[lab['lives']] = r.lives = 3
        x, y, fire, space = next(keys)
        g.ram[0x278] = 15 & ~({-1: 4, 1: 8}.get(x, 0) | {-1: 1, 1: 2}.get(y, 0))
        g.ram[0x284] = 1 - fire
        g.ram[0xD20F], g.ram[0xD209] = 0xFB if space else 0xFF, 0x21
        if IDLE or HUNT and (u // EVERY % 2 or 'wait' in HUNT or 'EVERY' in os.environ):
            g.ram[lab['tcnt']] = g.b('tlast') + 5 & 255     # (the most tics an update can have)
        g.snds = []
        g.until('step')
        tt, last = g.b('tt'), g.b('tlast')
        g.until('stepend')
        before = have
        r.update(x, y, fire, space, tt, last + 256)
        want, have = refstate(r), g.state()
        want['sounds'], have['sounds'], before['sounds'] = [int(v) for v in r.snds], g.snds, None
        res['updates'] += 1
        res['sounds'] += len(g.snds)
        res.update('snd_' + sound.NAMES[v] for v in g.snds)
        res['shots'] += before['shots'] > want['shots']
        res['tics'] += tt
        res[r.act[:4]] += 1
        res['carried'] += r.plat is not None
        res.update('o_' + o['act'] for o in r.obs if o['on'] and o['kind'] not in ('item', 'shot'))
        if want != have:
            print('level %d update %d, stick %d,%d fire %d space %d, %d tics' % (n, u, x, y, fire, space, tt))
            for k in want:
                if k == 'objects' and len(want[k]) == len(have[k]):
                    for i, (q, v) in enumerate(zip(want[k], have[k])):
                        if q != v:
                            print('   object %d was %s, is %s, should be %s' % (i, before[k][i] if i < len(before[k]) else None, v, q))
                elif want[k] != have[k]:
                    print('   %-8s was %s, is %s, should be %s' % (k, before[k], have[k], want[k]))
            res['mismatches'] += 1
            return res
        dead, leave = r.dead, r.leave
        if leave and n == 0 and WARP:                       # into a level: no, to another place on the map
            if (g.b('goto_lv'), g.w('mapx'), g.w('mapy')) != (r.entered,) + r.mappos:
                print('level 0 update %d: into level %d, should be %d' % (u, g.b('goto_lv'), r.entered))
                res['mismatches'] += 1
            res['left'] += 1
            g.ram[lab['leave']], entered = 0, True
            continue
        g.until('main')
        if leave:
            res['left'] += 1
            return res
        if dead:
            res['deaths'] += 1
            r.lives -= 1
            if r.lives < 0:
                r.newgame()
            r.reset()
            r.last = g.b('tlast')                       # (the clock the first picture's flames go by)
        if u % 8 == 0:
            clock = g.b('tcnt')                         # the picture goes up; no new update meanwhile
            while g.b('pend') or g.blit_addr is not None or g.mpu.p & 4:   # (and not in the middle of an interrupt)
                g.ram[lab['tcnt']] = g.b('tlast')
                g.step()
            g.ram[lab['tcnt']] = clock
            w, h, rgb = g.render()
            pic = b''.join(bytes(c for v in row for c in ck.EGA_PALETTE[v]) for row in picture(r))
            res['screens'] += 1
            cells = sorted((g.b('oa_x', i), g.b('oa_y', i), g.b('oa_tm', i)) for i in range(g.b('noa')))
            if rgb[24 * 960:224 * 960] != pic or cells != sorted((i % r.lv.w, i // r.lv.w, r.cells[i] - 1) for i in r.shown):
                res['bad screens'] += 1
                print('level %d update %d: the screen differs' % (n, u))
            if SHOTS and u % 200 == 0:
                Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, 'level%02d_%04d.png' % (n, u)))
    res['leaks'] = g.leaks
    res['hundreds of points'] = r.score // 100
    return res


def main():
    t, total = time.time(), Counter()
    for n in LEVELS:
        if FIRST <= n <= LAST:
            res = play(n, UPDATES)
            total += res
            print('level %2d: %s' % (n, ', '.join('%d %s' % (res[k], k) for k in ('updates', 'mismatches', 'screens', 'bad screens', 'deaths', 'left'))), flush=True)
    print('%s, %.0f s: %s' % (MEDIA, time.time() - t, dict(total)))
    sys.exit(1 if total['mismatches'] or total['bad screens'] or total['leaks'] else 0)


if __name__ == '__main__':
    main()
