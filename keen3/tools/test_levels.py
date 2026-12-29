"""test_levels.py - boot KEEN3.ATR or KEEN3.CAR in vbxesim and play next to the
keen3ref.py model of the original C code with identical input.

Compared after every logic update: position, speeds, state, shape, camera,
score, Keens, ammo, pogo, keycards. The whole map is compared too, in level 15
partly in the row window and partly in VRAM. On quiet frames the screen is
compared pixel for pixel with what the original would draw (animated tiles,
placed tiles, foreground tiles over Keen). Deaths restart the level and the
exit leads to the next one, on both sides.

With 'warp', Keen is dropped next to the level's items, doors, keycards,
hazards and exit in turn (the same poke on both sides), so the M3 code gets
exercised by random play, and is sometimes given the pogo stick and ray
gun charges (the T cheat, poked on both sides) so pogo and shots get used.
Input uses the Fire + Space scheme: random fire, Space and both together.

Usage: python test_levels.py <keen3 dir> <build_t dir> atr|car|car127 <first level> <last level>
                         <frames per level> [seed] [warp] [png dir]
"""
import os
import random
import re
import sys
import time

from PIL import Image

import ck3data as ck
import mkimage as mk
import keen3ref as kr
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
head = ck.EgaHead(rd('EGAHEAD.CK3'))
tiles = ck.decode_tiles(head, ck.load_latch(head, rd('EGALATCH.CK3')))
sprites = ck.decode_sprites(head, rd('EGASPRIT.CK3'))
kr.load_hitboxes(rd('EGAHEAD.CK3'), head, len(sprites))
info = ck.tile_info(ck.embedded(rd('KEEN3.EXE'))['TILEINFO'], head.num_tiles)
m = Machine()
data = open(os.path.join(BUILD, 'KEEN3.ATR' if MEDIA == 'atr' else 'KEEN3.CAR'), 'rb').read()
if MEDIA == 'atr':
    m.boot_atr(data)
else:
    m.boot_car(data, 127 if MEDIA == 'car127' else 0)
OBF = {}
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'objfields.inc')):
    mm = re.match(r'(OB_\w+)\s*=\s*OB\+(\d+)\*MAXOBJ', line)
    if mm:
        OBF[mm.group(1)] = int(mm.group(2))
OBBASE, MAXOBJ = 0x72C0 - 0x4000, 80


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


WRAP, VR_MAP = 80, 0x07C000


def map_differs(ref):
    """cells whose tile number is not the reference's. Level 15: rows in the
    row window from main memory, the others from VRAM"""
    w, h = ref.lv.width, ref.lv.height
    wrap = m.ram[labels['LVTAB'] + 11]
    top = R('WTOP')
    out = []
    for y in range(h):
        row = m.ram[labels['ROWLO'] + y] | m.ram[labels['ROWHI'] + y] << 8
        cells = m.ram[row:row + w]
        if wrap and not top <= y < top + WRAP:
            cells = m.vram[VR_MAP + y * w:VR_MAP + y * w + w]
        for x in range(w):
            k = cells[x]
            t = m.ram[labels['TNLO'] + k] | m.ram[labels['TNHI'] + k] << 8
            if t != ref.words[y * w + x]:
                out.append((x, y, t, ref.words[y * w + x]))
    if wrap:
        cam = ref.originy >> 12
        stats['wtops'] = stats.get('wtops', set()) | {top}
        if not (top <= max(cam - 18, 0) and min(cam + 32, h + 4) <= top + WRAP):
            out.append(('row window at', top, 'camera row', cam))
    return out


def row_sync():
    """a warp moves the camera at once: let the game's own code slide the window"""
    if not m.ram[labels['LVTAB'] + 11]:
        return
    c = m.mpu
    regs = c.pc, c.a, c.x, c.y, c.p, c.sp
    m.call(labels['VIEW_CALC'])
    m.call(labels['ROW_SLIDE'])
    c.pc, c.a, c.x, c.y, c.p, c.sp = regs


def expected_palette(ref):
    """the EGA colours"""
    e = [(0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170), (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
         (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255), (255, 85, 85), (255, 85, 255), (255, 255, 85),
         (255, 255, 255)]
    return [tuple(c & 0xFE for c in rgb) for rgb in e + [(0, 0, 0)]]


def ankh():                            # ankhtime (an equate: keen.lab has it too)
    return m.ram[0x872] | m.ram[0x873] << 8


def atari_state():
    lives = R('LIVES')
    return dict(x=R('KX', 3), y=R('KY', 3), xspeed=s16(R('XSPD', 2)), yspeed=s16(R('YSPD', 2)),
                think=R('THINK'), shape=R('SHAPE'), originx=R('OX3', 3), originy=R('OY3', 3),
                score=R('SCORE', 4), lives=lives - 256 if lives > 127 else lives, ammo=R('AMMO', 2),
                pogo=R('POGO'), keys=R('KCARDS'), border=R('BORDER'), ankh=ankh(),
                objects=tuple((i, OBR('OB_CLS', i), OBR('OB_THK', i), s24(OBR('OB_X', i, 3)), s24(OBR('OB_Y', i, 3)),
                               OBR('OB_SHP', i)) for i in range(1, R('NUMOBJ')) if OBR('OB_CLS', i)))


def level_words(n):
    lv = ck.Level(rd('LEVEL%02d.CK3' % n))
    return lv, mk.map_words(rd('LEVEL%02d.CK3' % n), lv)


def new_ref(n, game, prev_x=0, prev_y=0):
    lv, words = level_words(n)
    return kr.Keen(lv, info, words, game, n, prev_x, prev_y)


def warp_targets(ref):
    """map cells with something to touch: (x, y) of a free cell above it"""
    out = []
    lv = ref.lv
    for y in range(2, lv.height - 2):
        for x in range(2, lv.width - 2):
            tt = ref.intile(ref.gettile(x, y))
            if tt in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 27, 28):
                out.append((x, y, tt))
            if tt == -2 and (x + y) % 9 == 0:    # see-through tiles: be seen behind them
                out.append((x, y, 50))
    return out


def order(t, rng):
    rng.shuffle(t)
    special = [c for c in t if 2 <= c[2] <= 5]
    t = [c for c in t if c not in special[:3]] + special[:3]
    # FOCUS="27,1,1,17": these kinds of tile first, in this order
    first = []
    for kind in filter(None, os.environ.get('FOCUS', '').split(',')):
        found = [c for c in t if c[2] == int(kind) and c not in first]
        first += found[:1]
    return [c for c in t if c not in first] + first[::-1]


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
    row_sync()
    if m.ram[labels['LVTAB'] + 11]:
        ref.ox, ref.oy = ref.originx >> 12, ref.originy >> 12
        W('OXT', ref.ox)
        W('OYT', ref.oy)
    if m.ram[labels['LVTAB'] + 11]:        # level 15: who was awake at the old place would run once
        for i, o in enumerate(ref.objlist[1:], 1):     # more without its rows in main memory (no
            if o.obclass and not -8 <= (o.y >> 12) - (ref.originy >> 12) <= 18:   # jumps like this in play)
                o.active = False
                m.xram[OBBASE + OBF['OB_ACT'] * MAXOBJ + i] = 0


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
    sp_u = sp_f = lag = 0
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
        ks = int(os.environ.get('KSHOT', 0))       # level 16: the test key K every so many frames
        if ks and frame % ks == ks - 1 and not ended:
            wait_idle()
            gnow = R('GTICKS', 2)
            if gnow != gt and R('STARTS') == st:
                cd = m.ram[labels['CDIR0']]
                used = (DIRS.get(cd & 15), m.ram[labels['BTN1']], m.ram[labels['BTN2']])
                for _ in range((gnow - gt) & 0xFFFF):
                    rstep(ref)
                    stats['updates'] += 1
                gt = gnow
            ref.krq = 1
            W('KRQ', 1)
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
            hunt = [o for o in live if str(o.obclass) in os.environ.get('HUNT', '').split(',') and o.think not in (kr.DYING, kr.DEADTHINK)]
            if hunt:                                 # HUNT="4,5,6": beside one of these, and shoot
                o = min(hunt, key=lambda o: (o.health, rng.random()))
                side = rng.choice((-1, 1))
                x = min(max((o.x >> 12) - 3 * side, 3), ref.lv.width - 4)
                y, tt = min(max((o.y >> 12) + 1 + (o.obclass != kr.MEEPOBJ), 4), ref.lv.height - 3), 200
                go = 'e' if side > 0 else 'w'
                script += [(go, 0, 0)] * 9 + ([(go, 1, 1)] * 4 + [(None, 0, 0)] * 9) * 6
                ref.ankhtime = 600                   # (nobody stops him)
                m.ram[0x872], m.ram[0x873] = 600 & 255, 600 >> 8
            elif live and rng.random() < 0.7:          # onto or next to an actor
                kinds = sorted({o.obclass for o in live})
                k = rng.choice(kinds)
                o = rng.choice([o for o in live if o.obclass == k])
                x = min(max((o.x >> 12) + rng.choice([-3, -1, 0, 0, 0, 1, 3]), 3), ref.lv.width - 4)
                y = min(max((o.y >> 12) + rng.choice([0, 0, 1, 2]), 4), ref.lv.height - 3)
                tt = 200 if rng.random() < 0.6 else 70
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
            if os.environ.get('LAGLOG'):
                lag = 0 if gd else lag + 1
                if lag == 4:
                    print('  frame %d: no update for 4 frames, pc %04X think %d numobj %d' % (frame, m.mpu.pc, R('THINK'), R('NUMOBJ')))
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
            if ref.ankhtime:
                stats['ankh'] = stats.get('ankh', 0) + 1
                if ref.think not in (kr.DEAD,) and any(
                        ref.intile(ref.gettile(x, y)) == 1
                        for x in range(kr.tile(ref.left), kr.tile(ref.right) + 1)
                        for y in range(kr.tile(ref.top), kr.tile(ref.bottom) + 1)):
                    stats['ankh_hazard'] = stats.get('ankh_hazard', 0) + 1   # saved by it
                if ref.ankhtime <= 250:
                    stats['ankh_blink'] = stats.get('ankh_blink', 0) + 1
            if ref.temp4:
                stats['riding'] = stats.get('riding', 0) + 1
            for o in ref.objlist[1:]:          # who touches Keen, by class
                if o.obclass and o.active and ref.collide(ref.objlist[0], o):
                    k = 'touch%d' % o.obclass
                    stats[k] = stats.get(k, 0) + 1
            stats['objs'] = max(stats.get('objs', 0), len(ref.objlist))
            if ref.think == kr.FROZEN and ('k', kr.FROZEN) not in seen0:
                stats['stuns'] = stats.get('stuns', 0) + 1
            stats['kills'] = stats.get('kills', 0) + sum(o.think == kr.DYING and o.temp1 == 0 for o in ref.objlist[1:])
            seen1 = {(o.obclass, o.think) for o in ref.objlist} | {('k', ref.think)}
            if ref.gone or ref.done:
                ended = True
        stats['shots'] += max(0, ammo0 - ref.game.ammo)
        if ref.think == kr.POGOAIR:
            stats['pogos'] += 1
        if ref.game.score != score0:
            stats['items'] += 1
        if sum(p["type"] == 1 for p in ref.pobjs) > doors0:
            stats['doors'] += 1
        if ended and LV == 16 and ref.done:             # the machine is beaten: the ending comes
            print('  frame %d: the machine is beaten, mapmode %d' % (frame, R('MAPMODE')))
            break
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
            ref = new_ref(LV, g, *((ref.x, ref.y) if g is ref.game else (0, 0)))   # new game: 0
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
                    if 'objects' in diff:              # only the ones that differ
                        A, B = (dict((o[0], o[1:]) for o in v) for v in diff['objects'])
                        diff['objects'] = {i: (A.get(i), B.get(i)) for i in sorted(A.keys() | B.keys()) if A.get(i) != B.get(i)}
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
    if os.environ.get('SPAN'):
        v = sorted(SP['all'], key=lambda e: -e[0])
        print('  longest passes:', [(round(d, 2),) + tuple(e) for d, *e in v[:4]], '; over 2.5 frames: %d of %d' % (sum(e[0] > 2.5 for e in v), len(v)))
        SP['all'].clear()
    print('  speed %.1f%% (%d updates in %d running frames)' % (100.0 * sp_u / max(1e-9, sp_f * R('TICADD', 2) / 256 / 6), sp_u, sp_f))
    print('LEVEL%02d (%s): %d frames, %d state mismatches, %d screens, %d differ; score %d lives %d '
          'keys %d, %d window places; VBI lists %d, beam margin %.1f, %d late, max %d bytes, drops %d'
          % (LV, MEDIA, FRAMES, mism, screens, scrbad, ref.game.score, ref.game.lives,
             R('KCARDS'), len(stats.get('wtops', ())), m.race_lists, m.race_min, m.race_bad, m.race_maxbytes, R('DROPS', 2)))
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
    for _ in range(40):                      # (a test build's I window took some of the keys)
        if m.ram[labels['LEVEL']] == LV - 1 and not m.ram[labels['WINUP']]:
            break
        m.ram[0x2FC] = 0x0C if m.ram[labels['WINUP']] else KEY_N
        m.run_frames(120)
        while m.ram[labels['VBILOCK']]:
            m.run_frames(1)
    assert m.ram[labels['LEVEL']] == LV - 1, ('level select failed', LV, m.ram[labels['LEVEL']])


if os.environ.get('SPAN'):               # how long one pass of the main loop takes, in frames
    _st0, _w, SP = m.step, labels['WAIT'], dict(t=0, inn=True, all=[], parts={}, lk=-1)
    _marks = {labels[k]: k for k in ('LOGIC', 'COLLISIONS', 'SPRITE_LIST', 'RENDER', 'SPR_PREP', 'CK_SOME', 'LATE_IDLE') if k in labels}

    def _sst():
        pc = m.mpu.pc
        if _w <= pc < _w + 5:
            if not SP['inn']:
                d = (m.cycles - SP['t']) / vbxesim.FRAME_CYCLES
                if not m.ram[labels['VBILOCK']] and SP['lk'] == R('STARTS'):
                    SP['all'].append((d, R('NUMOBJ'), R('NSPR'), SP['parts']))
            SP['inn'], SP['t'], SP['parts'], SP['lk'] = True, m.cycles, {}, R('STARTS')
        else:
            SP['inn'] = False
            if pc in _marks:
                SP['parts'][_marks[pc]] = round((m.cycles - SP['t']) / vbxesim.FRAME_CYCLES, 2)
        _st0()
    m.step = _sst
if os.environ.get('INTRO') is None:      # level 16: the game goes on at once instead of Mortimer's talk
    _st1 = m.step

    def _nointro():
        if m.mpu.pc == labels['LG_NB'] and m.portb == R('PB_BANK') and R('MAPMODE') == 3:
            W('MENTER', 0)
            W('MAPMODE', 0)
        _st1()
    m.step = _nointro


total = 0
t0 = time.time()
for LV in range(FIRST, LAST + 1):
    select(LV)
    total += play(LV, kr.Game())
print('total: %s, %.0fs host' % (dict(stats, **kr.Keen.counts), time.time() - t0))
if m.leaks:
    print('MISMATCH: %d writes through VBXE\'s window over an extended bank' % m.leaks)
    total += 1
sys.exit(1 if total else 0)
