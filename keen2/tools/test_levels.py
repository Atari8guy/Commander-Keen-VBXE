"""test_levels.py - boot KEEN2.ATR or KEEN2.CAR in vbxesim and play next to the
keen2ref.py model of the original C code with identical input.

Compared after every logic update: position, speeds, state, shape, camera,
score, Keens, ammo, pogo, keycards, ship parts. On quiet frames the screen is
compared pixel for pixel with what the original would draw (animated tiles,
placed tiles, foreground tiles over Keen). Deaths restart the level and the
exit leads to the next one, on both sides.

With 'warp', Keen is dropped next to the level's items, doors, keycards,
hazards and exit in turn (the same poke on both sides), so the M3 code gets
exercised by random play, and is sometimes given the pogo stick and ray
gun charges (the T cheat, poked on both sides) so pogo and shots get used.
Input uses the Fire + Space scheme: random fire, Space and both together.

Usage: python test_levels.py <keen2 dir> <build_t dir> atr|car|car127 <first level> <last level>
                         <frames per level> [seed] [warp] [png dir]
"""
import os
import random
import re
import sys
import time

from PIL import Image

import ck2data as ck
import mkimage as mk
import keen2ref as kr
import vbxesim
from vbxesim import Machine

KEEN, BUILD, MEDIA = sys.argv[1], sys.argv[2], sys.argv[3]
FIRST, LAST = int(sys.argv[4]), int(sys.argv[5])
FRAMES = int(sys.argv[6])
SEED = int(sys.argv[7]) if len(sys.argv) > 7 else 1
WARP = len(sys.argv) > 8 and sys.argv[8] == 'warp'
SHOTS = sys.argv[9] if len(sys.argv) > 9 else None
KEYS = [0x1F, 0x1E, 0x1A, 0x18, 0x1D, 0x1B, 0x33, 0x35, 0x30, 0x32]   # 1..9, 0
KEY_N = 0x23
DIRS = {0: None, 1: 'n', 2: 's', 4: 'w', 8: 'e', 9: 'ne', 5: 'nw', 10: 'se', 6: 'sw'}
STICK = {None: 15, 'n': 14, 's': 13, 'w': 11, 'e': 7, 'ne': 6, 'nw': 10, 'se': 5, 'sw': 9}

labels = {}
for line in open(os.path.join(BUILD, 'keen.lab')):
    mm = re.match(r'\s*\S+\s+([0-9A-Fa-f]{4})\s+(\S+)\s*$', line)
    if mm:
        labels[mm.group(2)] = int(mm.group(1), 16)

rd = lambda n: open(os.path.join(KEEN, n), 'rb').read()
head = ck.EgaHead(rd('EGAHEAD.CK2'))
tiles = ck.decode_tiles(head, ck.load_latch(head, rd('EGALATCH.CK2')))
sprites = ck.decode_sprites(head, rd('EGASPRIT.CK2'))
kr.load_hitboxes(rd('EGAHEAD.CK2'), head, len(sprites))
info = ck.tile_info(ck.embedded(rd('KEEN2.EXE'))['TILEINFO'], head.num_tiles)
m = Machine()
data = open(os.path.join(BUILD, 'KEEN2.ATR' if MEDIA == 'atr' else 'KEEN2.CAR'), 'rb').read()
if MEDIA == 'atr':
    m.boot_atr(data)
else:
    m.boot_car(data, 127 if MEDIA == 'car127' else 0)
OBF = {}
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'objfields.inc')):
    mm = re.match(r'(OB_\w+)\s*=\s*OB\+(\d+)\*MAXOBJ', line)
    if mm:
        OBF[mm.group(1)] = int(mm.group(2))
OBBASE, MAXOBJ = 0x7800 - 0x4000, 48


def OBR(name, slot, n=1):
    return sum(m.xram[OBBASE + OBF[name + ('' if i == 0 else str(i))] * MAXOBJ + slot] << (8 * i)
               for i in range(n))


if os.environ.get('PROF'):
    import bisect, atexit, collections
    prof = collections.Counter()
    _ostep = m.step
    def _pstep():
        pc = m.mpu.pc
        c0 = m.mpu.processorCycles
        _ostep()
        prof[pc] += m.mpu.processorCycles - c0
    m.step = _pstep
    def _report():
        labs = sorted((v, k) for k, v in labels.items() if not k.startswith(('VB_', 'VR_')) and 0x800 <= v < 0x7800)
        keys = [v for v, k in labs]
        by = collections.Counter()
        for pc, c in prof.items():
            if os.environ.get('PROFBANK') and not 0x4000 <= pc < 0x8000:
                continue
            if os.environ.get('PROFMAIN') and 0x4000 <= pc < 0x8000:
                continue
            i = bisect.bisect_right(keys, pc) - 1
            by[labs[i][1] if i >= 0 else '?'] += c
        tot = sum(by.values())
        bank = sum(c for pc, c in prof.items() if 0x4000 <= pc < 0x8000)
        print('  bank (logic) %.1f%%, cycles per update %d, total per frame %d' % (100 * bank / tot, bank / max(1, stats['updates'] - 40), tot / 500))
        for k, c in by.most_common(int(os.environ.get('PROFN', '30'))):
            print('  %-14s %5.1f%%' % (k, 100 * c / tot))
    atexit.register(_report)
m.ram[0x270] = m.ram[0x271] = 228      # Joy2B+ buttons up
m.ram[0xD20F] = 0xFF                   # no key held
t0 = time.time()
for _ in range(4000):
    m.run_frames(1)
    if m.os_halt:
        sys.exit('OS HALT: ' + m.os_halt)
    if m.regs[0] & 1:
        break
R = lambda n, k=1: sum(m.ram[labels[n] + i] << (8 * i) for i in range(k))
_p = m.portb                       # the object table's place in extended RAM: the bank the
m.portb = R('PB_BANK')             # game's PORTB value picks (not the first with a U1MB)
OBBASE += m._xb() * 0x4000
m.portb = _p
from titlenav import through_title
through_title(m, R)
print('%s booted in %.1fs host, %d emulated frames' % (MEDIA, time.time() - t0, m.cycles // 29868))
m.run_frames(10)


INPUTS = []                            # the input every update really used
m.on_watch = lambda: INPUTS.append((DIRS.get(m.ram[labels['CDIR0']] & 15), m.ram[labels['BTN1']], m.ram[labels['BTN2']]))
m.watch = labels['GTICKS']


def rstep(ref):
    """the reference's next update, with the input the Atari's had"""
    ref.step(*INPUTS.pop(0))


def W(n, v, k=1):
    for i in range(k):
        m.ram[labels[n] + i] = (v >> (8 * i)) & 255


def s24(v):
    return v - 0x1000000 if v & 0x800000 else v


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def bridges():
    p = lambda n, i: m.ram[labels[n] + i]
    s8 = lambda v: v - 256 if v > 127 else v
    return tuple((i, p('PO_TYPE', i), p('PO_X', i), p('PO_Y', i), p('PO_T1', i), s8(p('PO_T4', i)))
                 for i in range(R('POBJCOUNT')) if p('PO_TYPE', i) >= kr.P_BRCREATE)


def map_differs(ref):
    """cells whose tile number is not the reference's"""
    w, h = ref.lv.width, ref.lv.height
    out = []
    for y in range(h):
        row = m.ram[labels['ROWLO'] + y] | m.ram[labels['ROWHI'] + y] << 8
        for x in range(w):
            k = m.ram[row + x]
            t = m.ram[labels['TNLO'] + k] | m.ram[labels['TNHI'] + k] << 8
            if t != ref.words[y * w + x]:
                out.append((x, y, t, ref.words[y * w + x]))
    return out


def expected_palette(ref):
    """the EGA colours, or colors[1] with the lights off"""
    e = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170), (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
         (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255), (255, 85, 85), (255, 85, 255), (255, 255, 85),
         (255, 255, 255)]
    if not ref.lightson:
        e = [(0, 0, 0)] * 8 + e[:8]
    return [tuple(c & 0xFE for c in rgb) for rgb in e + [(0, 0, 0)]]


def atari_state():
    lives = R('LIVES')
    return dict(x=R('KX', 3), y=R('KY', 3), xspeed=s16(R('XSPD', 2)), yspeed=s16(R('YSPD', 2)),
                think=R('THINK'), shape=R('SHAPE'), originx=R('OX3', 3), originy=R('OY3', 3),
                score=R('SCORE', 4), lives=lives - 256 if lives > 127 else lives, ammo=R('AMMO', 2),
                pogo=R('POGO'), keys=R('KCARDS'), parts=R('PARTS'),
                border=R('BORDER'), touched=R('TOUCHED'), lights=R('LIGHTSON'), bridges=bridges(),
                objects=tuple((i, OBR('OB_CLS', i), OBR('OB_THK', i), s24(OBR('OB_X', i, 3)), s24(OBR('OB_Y', i, 3)),
                               OBR('OB_SHP', i)) for i in range(1, R('NUMOBJ')) if OBR('OB_CLS', i)))


def level_words(n):
    lv = ck.Level(rd('LEVEL%02d.CK2' % n))
    return lv, mk.map_words(rd('LEVEL%02d.CK2' % n), lv)


def new_ref(n, game, prev_x=0):
    lv, words = level_words(n)
    return kr.Keen(lv, info, words, game, n, prev_x)


def warp_targets(ref):
    """map cells with something to touch: (x, y) of a free cell above it"""
    out = []
    lv = ref.lv
    for y in range(2, lv.height - 2):
        for x in range(2, lv.width - 2):
            tt = ref.intile(ref.gettile(x, y))
            if tt in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22):
                out.append((x, y, tt))
            if tt == -2 and (x + y) % 9 == 0:    # see-through tiles: be seen behind them
                out.append((x, y, 50))
            if tt in (23, 25, 26) and not (x + 3 < ref.lv.width and y + 5 < ref.lv.height
                                           and ref.gettile(x + 3, y + 5) == 479):   # (not the end of the world)
                out += [(x, y, 60)] * 3
    return out


def order(t, rng):
    rng.shuffle(t)
    special = [c for c in t if 2 <= c[2] <= 5]
    t = [c for c in t if c not in special[:3]] + special[:3]
    sw = [c for c in t if c[2] == 60]              # every other warp goes to a switch
    if sw:
        rest = [c for c in t if c[2] != 60]
        out = []
        while rest or sw:
            out += ([rest.pop()] if rest else []) + ([sw.pop()] if sw else [])
        t = out[::-1]
    return t


def wait_idle():
    """run until the main loop waits for the next frame (nothing half done)"""
    w = labels['WAIT']
    saved = m.ram[0x284]
    for i in range(12000000):
        if w <= m.mpu.pc < w + 4 and not m.ram[labels['VBILOCK']]:
            m.ram[0x284] = saved
            return
        if m.ram[labels['WINUP']] and i == 150000 and os.environ.get('WINSHOT'):
            w_, h_, rgb_ = m.render()
            Image.frombytes('RGB', (w_, h_), rgb_).save(os.environ['WINSHOT'])
        if m.ram[labels['WINUP']]:            # a window: press and let go of fire
            m.ram[0x284] = 0 if (i // 200000) % 2 else 1
            stats['windows'] = stats.get('windows', 0) + (1 if i % 200000 == 0 else 0)
        m.step()
    raise RuntimeError('main loop never idle')


def warp(ref, x, y):
    """same poke on both sides: Keen falls onto tile (x, y) from above"""
    X, Y = x * 4096, (y - 2) * 4096
    ref.x, ref.y = X, Y
    ref.xspeed = ref.yspeed = 0
    ref.think = kr.JUMP
    ref.originx = min(max(X - 10 * 4096, ref.originxmin), ref.originxmax)
    ref.originy = min(max(Y - 5 * 4096, ref.originymin), ref.originymax)
    ref.save(ref.objlist[0])
    W('KX', X, 3)
    W('KY', Y, 3)
    W('XSPD', 0, 2)
    W('YSPD', 0, 2)
    W('THINK', 2)
    m.xram[OBBASE + OBF['OB_THK'] * MAXOBJ] = 2   # slot 0 too (obon is copied in)
    for name, v, n in (('OB_X', X, 3), ('OB_Y', Y, 3), ('OB_XS', 0, 2), ('OB_YS', 0, 2)):
        for i in range(n):
            m.xram[OBBASE + OBF[name + ('' if i == 0 else str(i))] * MAXOBJ] = (v >> (8 * i)) & 255
    W('OX3', ref.originx, 3)
    W('OY3', ref.originy, 3)


stats = dict(masked=0, shots=0, pogos=0, levels=0, deaths=0, exits=0, items=0, doors=0, mism=0, scrbad=0, screens=0, updates=0)


def play(LV, game):
    ref = new_ref(LV, game)
    wait_idle()                            # no update half done
    lt = R('LTICKS', 2)
    del INPUTS[:len(INPUTS) - lt]
    for _ in range(lt):
        rstep(ref)
    assert atari_state() == ref.state(), ('start differs', LV, atari_state(), ref.state())
    rng = random.Random(SEED * 100 + LV)
    targets = order(warp_targets(ref), rng) if WARP else []
    gt, st = R('GTICKS', 2), R('STARTS')
    ended = False
    quiet = 0
    prev_a = prev_r = None
    mism = scrbad = screens = 0
    d, b, b2, left = None, 0, 0, 0
    next_warp = 30
    # SCEN="x,y:tokens": at frame 30 warp there (with the T cheat), then play the
    # tokens: <dir or .><frames>[s] (s = shoot: fire + Space,
    # j = jump: fire, p = Space), e.g. "e8 .4 es3 .600"
    scen = os.environ.get('SCEN')
    script = []
    flips0 = 0
    sp_u = sp_f = 0
    cyc0 = m.cycles
    for frame in range(FRAMES):
        if scen and frame == 30:
            pos, toks = scen.split(':')
            sx, sy = map(int, pos.split(','))
            wait_idle()
            gnow = R('GTICKS', 2)
            if gnow != gt and R('STARTS') == st:
                cd = m.ram[labels['CDIR0']]
                used = (DIRS.get(cd & 15), m.ram[labels['BTN1']], m.ram[labels['BTN2']])
                for _ in range((gnow - gt) & 0xFFFF):
                    rstep(ref)
                    stats['updates'] += 1
                gt = gnow
            if os.environ.get('SCENKEY'):          # the game's own W key does the Atari side
                Xw, Yw = sx * 4096, (sy - 2) * 4096
                ref.x, ref.y, ref.xspeed, ref.yspeed, ref.think = Xw, Yw, 0, 0, kr.JUMP
                ref.originx = min(max(Xw - 10 * 4096, ref.originxmin), ref.originxmax)
                ref.originy = min(max(Yw - 5 * 4096, ref.originymin), ref.originymax)
                ref.save(ref.objlist[0])
                m.ram[0x2FC] = 0x2E
                m.run_frames(1)
                wait_idle()
                for _ in range((R('GTICKS', 2) - gt) & 0xFFFF):   # updates after the key
                    rstep(ref)
                    stats['updates'] += 1
                gt = R('GTICKS', 2)
            else:
                warp(ref, sx, sy)
            ref.game.pogo, ref.game.ammo = True, 100
            ref.game.keys = [True] * 4
            W('POGO', 1)
            W('AMMO', 100, 2)
            W('KCARDS', 15)
            quiet = -1000
            for t in toks.split():
                sh, sp = t.endswith('s'), t.endswith('p')     # p: Space alone
                jp = t.endswith('j')                          # j: fire alone
                t = t.rstrip('spj')
                dd = t.rstrip('0123456789')
                n = int(t[len(dd):])
                script += [(None if dd in ('', '.') else dd, 1 if sh or jp else 0, 1 if sh or sp else 0)] * n
            scen = None
            left = 0
        if os.environ.get('PROF') and frame == 100:
            prof.clear()
        if script:
            d, b, b2 = script.pop(0)
            left = 1 if script else 0
        elif left == 0:
            d = rng.choice([None, 'e', 'w', 'e', 'w', 'ne', 'nw', 'se', 'sw', 'n', 's'])
            b = rng.choice([0, 0, 1])
            b2 = rng.choice([0, 0, 0, 1, 1, 2])   # 2: Space together with fire (shoot)
            if b2 == 2:
                b, b2 = 1, 1
            left = rng.randint(3, 45)
        left -= 1
        if WARP and targets and frame >= next_warp and not script and not ended and ref.think in (kr.WALK, kr.JUMP, kr.POGOAIR):
            wait_idle()
            gnow = R('GTICKS', 2)              # an update finished while waiting:
            if gnow != gt and R('STARTS') == st:   # it ran before the warp
                cd = m.ram[labels['CDIR0']]
                used = (DIRS.get(cd & 15), m.ram[labels['BTN1']], m.ram[labels['BTN2']])
                for _ in range((gnow - gt) & 0xFFFF):
                    rstep(ref)
                    stats['updates'] += 1
                gt = gnow
            live = [o for o in ref.objlist[1:] if o.obclass in range(kr.GRUNTOBJ, kr.VOLATILEOBJ)]
            if live and rng.random() < 0.7:          # onto or next to an actor
                kinds = sorted({o.obclass for o in live})
                k = rng.choice(kinds)
                o = rng.choice([o for o in live if o.obclass == k])
                x = min(max((o.x >> 12) + rng.choice([-3, -1, 0, 0, 0, 1, 3]), 3), ref.lv.width - 4)
                y = min(max((o.y >> 12) + rng.choice([0, 0, 1, 2]), 4), ref.lv.height - 3)
                tt = 200 if rng.random() < 0.6 else 70
                if o.obclass == kr.SPARKOBJ:         # shoot the spark, or just touch it
                    side = rng.choice([-4, 0, 4])
                    x, y, tt = (o.x >> 12) + side, (o.y >> 12) + rng.choice([1, 2, 2]), 201
                    if side:
                        dr = 'e' if side < 0 else 'w'
                        script += [(dr, 0, 0)] * 6 + [(dr, 1, 1)] * 5 + [(None, 0, 0)] * 30
            else:
                x, y, tt = targets.pop()
            warp(ref, x, y)
            if tt >= 100 or rng.random() < 0.5:      # the T cheat on both sides
                ref.game.pogo, ref.game.ammo = True, 100
                ref.game.keys = [True] * 4
                W('POGO', 1)
                W('AMMO', 100, 2)
                W('KCARDS', 15)
            if 2 <= tt <= 5 and rng.random() < 0.8:   # a door: give its keycard
                ref.game.keys[tt - 2] = True
                W('KCARDS', R('KCARDS') | 1 << (tt - 2))
            quiet = -1000                  # nothing to compare until it has moved
            next_warp = frame + rng.randint(40, 120)
            if tt == 60:                     # a switch: flip it a few times, then try its bridge
                for _ in range(rng.randint(1, 4)):
                    script += [(None, 0, 0)] * rng.choice([1, 6, 12, 20, 45]) + [(None, 0, 1)] * rng.randint(3, 8)
                    script += [(None, 0, 0)] * rng.choice([4, 30, 100, 200])
                br = next(((a, c) for sx, sy, a, c in mk.bridge_switches(ref.lv, info) if (sx, sy) == (x, y)), None)
                if br:
                    for off in (rng.randint(0, 3), rng.randint(-3, 0)):
                        targets.append((br[0] + off, br[1], 61))
        m.ram[0x278] = STICK[d]
        m.ram[0x284] = 0 if b else 1
        m.ram[0xD20F] = 0xFB if b2 else 0xFF
        m.ram[0xD209] = 0x21
        score0, doors0, ammo0 = ref.game.score, sum(p["type"] == 1 for p in ref.pobjs), ref.game.ammo
        m.run_frames(1)
        if m.os_halt:
            sys.exit('OS HALT: ' + m.os_halt)
        gnow, snow = R('GTICKS', 2), R('STARTS')
        gd = (gnow - gt) & 0xFFFF
        started = snow != st
        new = R('LTICKS', 2) if started else 0
        old = gd - new
        if not (m.ram[labels['VBILOCK']] or m.ram[labels['WINUP']] or started):
            sp_f += (m.cycles - cyc0) / vbxesim.FRAME_CYCLES
            sp_u += gd
        cyc0 = m.cycles
        gt, st = gnow, snow
        if os.environ.get('DBG') and frame >= int(os.environ.get('DBGF', '0')):
            import copy
            ref_prev = copy.deepcopy(ref)
        # the input the Atari's update really used (it samples once per call,
        # which can be just before the frame changed when it runs late)
        if gd == 1:
            cd = m.ram[labels['CDIR0']]
            used = (DIRS.get(cd & 15), m.ram[labels['BTN1']], m.ram[labels['BTN2']])
            if used != (d, b, b2):
                stats['late_input'] = stats.get('late_input', 0) + 1
            d, b, b2 = used
        for _ in range(old):
            if ended:
                mism += 1
                print('  frame %d: atari kept going after the level ended on the reference' % frame)
                break
            seen0 = {(o.obclass, o.think) for o in ref.objlist} | {('k', ref.think)}
            rstep(ref)
            stats['updates'] += 1
            stats['flips'] = stats.get('flips', 0) + (ref.flips != flips0)
            flips0 = ref.flips
            for p in ref.pobjs:
                if p['type'] == kr.P_BRIDLE and not p.get('seen'):
                    p['seen'] = True
                    stats['bridges'] = stats.get('bridges', 0) + 1
            if ref.temp4:
                stats['riding'] = stats.get('riding', 0) + 1
            if ref.think == kr.FROZEN and ('k', kr.FROZEN) not in seen0:
                stats['stuns'] = stats.get('stuns', 0) + 1
            stats['kills'] = stats.get('kills', 0) + sum(o.think == kr.DYING and o.temp1 == 0 for o in ref.objlist[1:])
            stats['elites'] = stats.get('elites', 0) + sum(o.think == kr.DYING and o.temp1 == 0 and o.shapenum == 100 for o in ref.objlist[1:])
            seen1 = {(o.obclass, o.think) for o in ref.objlist} | {('k', ref.think)}
            if ref.gone or ref.done:
                ended = True
            stats['eshots'] = stats.get('eshots', 0) + getattr(ref, 'eshots', 0)
            stats['rays'] = stats.get('rays', 0) + getattr(ref, 'rays', 0)
            ref.eshots = ref.rays = 0
        if ref.doomed:
            print('  frame %d: a Tantalus switch was flipped: end of the test' % frame)
            break
        stats['shots'] += max(0, ammo0 - ref.game.ammo)
        if ref.think == kr.POGOAIR:
            stats['pogos'] += 1
        if ref.game.score != score0:
            stats['items'] += 1
        if sum(p["type"] == 1 for p in ref.pobjs) > doors0:
            stats['doors'] += 1
        if started:
            if not ended:
                mism += 1
                print('  frame %d: atari restarted, the reference did not end' % frame)
            g = ref.game
            if ref.done:
                stats['exits'] += 1
                LV = LV % 16 + 1
                print('  frame %d: level done -> level %d (score %d)' % (frame, LV, g.score))
            else:
                stats['deaths'] += 1
                if g.lives < 0:
                    g = kr.Game()
                print('  frame %d: died -> restart level %d (lives %d)' % (frame, LV, g.lives))
            ref = new_ref(LV, g, ref.x if g is ref.game else 0)   # new game: x = 0
            ended = False
            if WARP:
                targets = order(warp_targets(ref), rng)
                next_warp = frame + 30
            for _ in range(new):
                rstep(ref)
                stats['updates'] += 1
        if gd and not ended:
            quiet = 0 if quiet > -1000 or gd else quiet
            wait_idle()                        # not in the middle of the next update
            g2 = R('GTICKS', 2)
            if R('STARTS') != st:
                continue
            for _ in range((g2 - gt) & 0xFFFF):
                cd = m.ram[labels['CDIR0']]
                rstep(ref)
                stats['updates'] += 1
                sp_u += 1
                ended = ended or ref.gone or ref.done
            gt = g2
            if ended:
                continue
            a, r = atari_state(), ref.state()
            if a != r and mism == 0 and os.environ.get('DBG'):
                print('PREV A', prev_a)
                print('PREV R', prev_r)
                print('NOW  A', a)
                print('NOW  R', r)
                print('ref keen think', ref.think, 'xs', ref.xspeed, 'ys', ref.yspeed, 'gd', gd, 'input', d, b, b2)
                for sl in range(1, R('NUMOBJ')):
                    o = ref.objlist[sl] if sl < len(ref.objlist) else None
                    av = dict(cls=OBR('OB_CLS', sl), thk=OBR('OB_THK', sl), x=s24(OBR('OB_X', sl, 3)), y=s24(OBR('OB_Y', sl, 3)),
                              xs=s16(OBR('OB_XS', sl, 2)), ys=s16(OBR('OB_YS', sl, 2)), t1=s16(OBR('OB_T1', sl, 2)),
                              t2=s16(OBR('OB_T2', sl, 2)), act=OBR('OB_ACT', sl), l=s24(OBR('OB_L', sl, 3)))
                    rv = o and dict(cls=o.obclass, thk=o.think, x=o.x, y=o.y, xs=o.xspeed, ys=o.yspeed, t1=o.temp1,
                                    t2=o.temp2, act=int(bool(o.active)), l=o.left)
                    if av != rv:
                        print('   slot', sl, 'A', av)
                        print('   slot', sl, 'R', rv)
                rp0 = ref_prev
                for sl in range(1, len(rp0.objlist)):
                    o = rp0.objlist[sl]
                    if o.obclass == 2 and sl in (9, 11, 12):
                        print('   prev R slot', sl, o.x, o.y, o.xspeed, o.yspeed, o.think, o.active)
                rp = ref_prev
                orig_hurt, orig_kill = rp.hurt, rp.kill
                def th(): print('   HURT at x,y', rp.x, rp.y, 'think', rp.think); orig_hurt()
                def tk(): print('   KILL at x,y', rp.x, rp.y, 'think', rp.think); orig_kill()
                rp.hurt, rp.kill = th, tk
                ohk = rp.hurt_keen
                def thk(): print('   HURT_KEEN0 obj0', rp.objlist[0].x, rp.objlist[0].y); ohk()
                rp.hurt_keen = thk
                rp.step(d, b, b2)
                print('   after', rp.x, rp.y)
            if a == r:
                prev_a, prev_r = a, r
            if a != r:
                mism += 1
                if mism <= 5:
                    diff = {k: (a[k], r[k]) for k in a if a[k] != r[k]}
                    print('  frame %d level %d: atari vs ref %s' % (frame, LV, diff))
            continue
        if ended:
            continue
        quiet += 1
        if quiet < 2 or quiet > 20:
            continue
        wait_idle()                        # the render that went with the last update is done
        if R('LATEH') < R('NLATE'):            # animated cells still queued: look again
            stats['queued'] = stats.get('queued', 0) + 1
            continue
        if R('PEND') or m.blit_addr is not None or R('WINUP'):
            continue
        quiet = 99                         # once per quiet stretch
        cells = map_differs(ref)
        if cells:
            mism += 1
            print('  frame %d level %d: map differs %s' % (frame, LV, cells[:6]))
        ref.masked_drawn = False
        want = ref.compose(tiles, sprites)
        stats['masked'] += ref.masked_drawn
        w, h, rgb = m.render()
        pal = expected_palette(ref)
        stats['dark'] = stats.get('dark', 0) + (not ref.lightson)
        if [tuple(v & 0xFE for v in c) for c in m.palette[1][:17]] != pal:
            mism += 1
            print('  frame %d level %d: wrong palette' % (frame, LV), m.palette[1][:17])
        pal = m.palette[1]
        bad = 0
        for i in range(320 * 200):
            o = (24 * 320 + i) * 3
            if tuple(rgb[o:o + 3]) != pal[want[i]]:
                bad += 1
        screens += 1
        if bad:
            scrbad += 1
            if scrbad <= 3:
                print('  frame %d level %d: screen differs in %d pixels (keen %d,%d cam %d,%d think %d)'
                      % (frame, LV, bad, ref.x >> 8, ref.y >> 8, ref.originx >> 8, ref.originy >> 8, ref.think))
                if SHOTS:
                    Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, 'm3_bad_%d_%d.png' % (LV, frame)))
                    img = Image.new('RGB', (320, 200))
                    img.putdata([pal[p] for p in want])
                    img.save(os.path.join(SHOTS, 'm3_want_%d_%d.png' % (LV, frame)))
        if SHOTS and screens % int(os.environ.get("SHOTEVERY", "50")) == 1:
            Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, 'm3_L%d_%04d.png' % (LV, frame)))
    if os.environ.get('SHOWSTATS'): print(stats, 'winup', R('WINUP'), 'showmsg', R('SHOWMSG'), 'gticks', R('GTICKS', 2), 'kx', R('KX', 3) >> 12, 'ky', R('KY', 3) >> 12)
    if os.environ.get('WINSHOT') and R('WINUP'): Image.frombytes('RGB', m.render()[:2], m.render()[2]).save(os.environ['WINSHOT'])
    # speed: updates against the time that passed, without the loading pauses
    print('  speed %.1f%% (%d updates in %d running frames)' % (100.0 * sp_u / max(1e-9, sp_f * R('TICADD', 2) / 256 / 6), sp_u, sp_f))
    print('LEVEL%02d (%s): %d frames, %d state mismatches, %d screens, %d differ; score %d lives %d '
          'keys %d parts %d; VBI lists %d, beam margin %.1f, %d late, max %d bytes, drops %d'
          % (LV, MEDIA, FRAMES, mism, screens, scrbad, ref.game.score, ref.game.lives,
             R('KCARDS'), R('PARTS'), m.race_lists, m.race_min, m.race_bad, m.race_maxbytes, R('DROPS', 2)))
    stats['mism'] += mism
    stats['scrbad'] += scrbad
    stats['screens'] += screens
    m.race_min, m.race_bad, m.race_lists, m.race_maxbytes = 1e9, 0, 0, 0
    return mism + scrbad


def select(LV):
    m.ram[0x278] = 15
    m.ram[0x284] = 1
    m.ram[0xD20F] = 0xFF
    m.run_frames(2)
    while m.ram[labels['WINUP']] or m.ram[labels['VBILOCK']]:   # (the Keens-left window)
        m.run_frames(1)
    m.run_frames(2)
    if LV <= 10:
        m.ram[0x2FC] = KEYS[LV - 1]
    else:
        m.ram[0x2FC] = KEYS[9]
        m.run_frames(3)
        while m.ram[labels['VBILOCK']] or m.ram[0x2FC] != 0xFF:
            m.run_frames(1)
        for _ in range(LV - 11):
            m.ram[0x2FC] = KEY_N
            m.run_frames(3)
            while m.ram[labels['VBILOCK']] or m.ram[0x2FC] != 0xFF:
                m.run_frames(1)
        m.ram[0x2FC] = KEY_N
    m.run_frames(3)
    while m.ram[labels['VBILOCK']] or m.ram[0x2FC] != 0xFF:
        m.run_frames(1)
    m.run_frames(10)
    assert m.ram[labels['LEVEL']] == LV - 1, ('level select failed', LV, m.ram[labels['LEVEL']])


total = 0
t0 = time.time()
for LV in range(FIRST, LAST + 1):
    select(LV)
    total += play(LV, kr.Game())
print('total: %s, %.0fs host' % (stats, time.time() - t0))
if m.leaks:
    print('MISMATCH: %d writes through the VBXE window over an extended bank' % m.leaks)
    total += 1
sys.exit(1 if total else 0)
