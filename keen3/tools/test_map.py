"""test_map.py - the world map, Messie, the teleporters, the ship and saved games
in vbxesim, next to mapref.py.

    python test_map.py <keen3 dir> <build dir> atr|car <frames> [seed] [png dir]

Plays the map with random input, now and then set down beside a level, a gate, a
teleporter, the ship or Messie: every map update is compared (Keen, camera,
Messie, the sprite list), quiet frames pixel for pixel, and the whole map after
each return and each trip. A level entered is ended at once by the game's own
flags (completed or died), and score, Keens, shots and done levels are compared
with a model of the original's rules. Now and then the game is saved to a random
slot, or the machine is switched off, booted again from the disk or cartridge as
it was left, and a random slot is continued.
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
import mapref as mr
from titlenav import through_title
from vbxesim import Machine

KEEN, BUILD, MEDIA = sys.argv[1], sys.argv[2], sys.argv[3]
FRAMES = int(sys.argv[4])
SEED = int(sys.argv[5]) if len(sys.argv) > 5 else 1
RIDE = os.environ.get('RIDE')                       # 1: only Messie, long rides, off at the shores; tele: teleporters
SHOTS = sys.argv[6] if len(sys.argv) > 6 else None
DIRS = {0: None, 1: 'n', 2: 's', 4: 'w', 8: 'e', 9: 'ne', 5: 'nw', 10: 'se', 6: 'sw'}
STICK = {None: 15, 'n': 14, 's': 13, 'w': 11, 'e': 7, 'ne': 6, 'nw': 10, 'se': 5, 'sw': 9}
DIGIT = [0x32, 0x1F, 0x1E, 0x1A, 0x18, 0x1D, 0x1B, 0x33, 0x35, 0x30]    # KBCODE of 0-9
K_S, K_RET, K_ESC, K_Y, K_N = 0x3E, 0x0C, 0x1C, 0x2B, 0x23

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
mapraw = rd('LEVEL80.CK3')
maplv = ck.Level(mapraw)
mapwords = mk.map_words(mapraw, maplv)
image = open(os.path.join(BUILD, 'KEEN3.ATR' if MEDIA == 'atr' else 'KEEN3.CAR'), 'rb').read()

m = None
R = lambda n, k=1: sum(m.ram[labels[n] + i] << (8 * i) for i in range(k))
INPUTS = []


def W(n, v, k=1):
    for i in range(k):
        m.ram[labels[n] + i] = (v >> (8 * i)) & 255


def power_on(old=None):
    """a cold start, from the disk or cartridge as `old` left it"""
    global m
    data = image
    if old is not None:
        data = image[:16] + b''.join(bytes(x) for x in (old.atr if MEDIA == 'atr' else old.car))
        assert len(data) == len(image)
    m = Machine()
    if os.environ.get('POKEYIRQ'):
        m.pokey_irq = True
    (m.boot_atr if MEDIA == 'atr' else m.boot_car)(data)
    m.ram[0x270] = m.ram[0x271] = 228
    m.ram[0xD20F] = 0xFF
    m.on_watch = lambda: INPUTS.append((DIRS.get(m.ram[labels['CDIR']] & 15), R('BTN1'), R('BTN2')))
    m.watch = labels['GTICKS']


def run(n):
    m.run_frames(n)
    if m.os_halt:
        sys.exit('OS HALT: ' + m.os_halt)


def key(code, n=25):
    m.ram[0x2FC] = code
    run(n)


def wait_idle():
    w = labels['WAIT']
    for _ in range(12000000):
        if w <= m.mpu.pc < w + 4 and not R('VBILOCK'):
            return
        m.step()
    raise RuntimeError('main loop never idle')


def map_running(limit=12000):
    """until the map runs and no window is up"""
    m.ram[0x284], m.ram[0x278] = 1, 15
    for _ in range(limit):
        run(1)
        if R('MAPMODE') == 1 and not R('VBILOCK') and not R('WINUP') and not R('SHOWLV'):
            wait_idle()
            if not R('WINUP') and not R('SHOWLV'):
                return
    shot('never')
    raise RuntimeError('the map never came: frame %d, map %d, window %d, lock %d, pc %04X, seen %s' % (
        frame, R('MAPMODE'), R('WINUP'), R('VBILOCK'), m.mpu.pc, stats))


s24 = lambda v: v - 0x1000000 if v & 0x800000 else v
def B(n, k=1):                                      # a variable in the map bank (extended RAM)
    keep, m.portb = m.portb, R('PB_BANK') | 4
    base, m.portb = m._xb() * 0x4000, keep
    return sum(m.xram[base + labels[n] - 0x4000 + i] << (8 * i) for i in range(k))


def atari_map():
    n = R('NSPR')
    s16 = lambda v: v - 0x10000 if v & 0x8000 else v
    at = lambda name, i: m.ram[labels[name] + i]
    return dict(x=s24(R('KX', 3)), y=s24(R('KY', 3)), originx=s24(R('OX3', 3)), originy=s24(R('OY3', 3)),
                sprites=[(s16(at('SPX_LO', i) | at('SPX_HI', i) << 8), s16(at('SPY_LO', i) | at('SPY_HI', i) << 8),
                          at('SPS', i)) for i in range(n)], ride=B('MESTATE'), cool=B('MECOOL'), count=B('MECNT'))


class Game:
    """what the original keeps in gamestate"""
    def __init__(self):
        self.score, self.next, self.lives, self.ammo = 0, 20000, 4, 5
        self.done, self.pos, self.messie = [False] * 16, None, None

    def copy(self):
        g = Game()
        g.__dict__.update(self.__dict__)
        g.done = list(self.done)
        return g

    def state(self):
        return dict(score=self.score, next=self.next, lives=self.lives, ammo=self.ammo,
                    done=sum(v << i for i, v in enumerate(self.done)), keys=0, pogo=1)


def atari_game():
    return dict(score=R('SCORE', 4), next=R('NEXTEX', 4), lives=R('LIVES'), ammo=R('AMMO', 2),
                done=sum((R('LEVELDONE', 16) >> (8 * i) & 1) << i for i in range(16)), keys=R('KCARDS'), pogo=R('POGO'))


stats = dict(updates=0, bumps=0, entered=0, completed=0, died=0, gameovers=0, saves=0, restores=0, poweroffs=0,
             windows=0, mism=0, screens=0, scrbad=0, teleports=0, rides=0, landings=0, ships=0)


def bad(text):
    stats['mism'] += 1
    if stats['mism'] <= 8:
        print('  frame %d: %s' % (frame, text))


def map_start(game):
    """the map was just loaded: replay the passes it already ran, compare all"""
    global ref, gt
    ref = mr.WorldMap(maplv, info, mapwords, game.done, game.pos, game.messie)
    game.messie = ref.messie
    a, r = atari_game(), game.state()
    if a != r:
        bad('game state, atari vs model %s' % {k: (a[k], r[k]) for k in a if a[k] != r[k]})
    map_cells()


def map_cells():
    """the map in RAM against the model's"""
    W_, H = maplv.width, maplv.height
    io = R('INFOOFS', 2)
    for y in range(H):
        row = m.ram[labels['ROWLO'] + y] | m.ram[labels['ROWHI'] + y] << 8
        for x in range(W_):
            k = m.ram[row + x]
            t = m.ram[labels['TNLO'] + k] | m.ram[labels['TNHI'] + k] << 8
            if t != ref.words[y * W_ + x] or m.ram[row + io + x] != mk.map_code(ref.infos[y * W_ + x]):
                return bad('map cell %d,%d differs' % (x, y))


def replay():
    """the reference catches up with the Atari; returns a level it enters"""
    global gt
    n = (R('GTICKS', 2) - gt) & 0xFFFF
    gt = (gt + n) & 0xFFFF
    use = INPUTS[len(INPUTS) - n:]
    INPUTS.clear()
    for k, used in enumerate(use):
        ride, tele = ref.messie.state, ref.tele
        e = ref.step(*used)
        stats['updates'] += 1
        stats['teleports'] += ref.tele is not None and tele is None
        stats['rides'] += ref.messie.state > ride
        stats['landings'] += ref.messie.state < ride
        stats['ships'] += ref.ship
        if e:
            return e
    return 0


def shot(name):
    if SHOTS:
        w, h, rgb = m.render()
        Image.frombytes('RGB', (w, h), rgb).save(os.path.join(SHOTS, name + '.png'))


def new_start():
    """Keens-left window away, map running, reference beside it"""
    global gt
    map_running()
    gt = (R('GTICKS', 2) - len(starts())) & 0xFFFF
    map_start(game)
    for used in starts():
        ref.step(*used)
    gt = R('GTICKS', 2)
    INPUTS.clear()


def starts():
    n = R('INTTIME', 2) // 6                       # passes since the map was loaded (LTICKS also counts
    return INPUTS[len(INPUTS) - n:] if n else []   # the extra picture after a game over)


t0 = time.time()
frame = 0
rng = random.Random(SEED)
power_on()
through_title(m, R)
game, slots = Game(), {}
ref, gt = None, 0
new_start()
d, b, left, quiet, shipwins = None, 0, 0, 0, 0
next_event = 300
while frame < FRAMES:
    frame += 1
    if left == 0:
        d = rng.choice([None, 'e', 'w', 'n', 's', 'ne', 'nw', 'se', 'sw', 'e', 'w', 'n', 's'])
        b = 1 if rng.random() < 0.3 and not RIDE else 0
        left = rng.randint(4, 40)
    left -= 1
    if ref.messie.state and rng.random() < 0.5:       # riding: look for a shore
        mx, my = ref.messie.x // kr.TG, ref.messie.y // kr.TG
        for k, (dx, dy) in mr.CTRL.items():
            if ref.getinfo(mx + dx, my + dy) == 0x2200 and rng.random() < 0.3:
                d, left = k, 3
    if frame % 110 == 60 and not ref.messie.state and not ref.tele:  # set Keen down beside something
        wait_idle()
        if replay():
            sys.exit('test: entered a level while waiting')
        kinds = [lambda v: v & 0x7FFF <= 16, lambda v: v & 0xF00 == 0xF00, lambda v: v == 20, None]
        kind = rng.choice([kinds[0], kinds[0], kinds[1], kinds[1], kinds[2], None, None]) if not RIDE else None
        cells = [(i % maplv.width, i // maplv.width) for i, v in enumerate(ref.infos) if v and v != 255 and kind and kind(v)]
        if ref.tele or ref.messie.state:
            cells = []
        elif kind is None:
            cells = [((ref.messie.x + kr.TG // 2) // kr.TG, (ref.messie.y + kr.TG // 2) // kr.TG)]
        if cells:
            cx, cy = rng.choice(cells)
            dx, dy = rng.choice([(-1, 0), (1, 0), (0, -1), (0, 1)])
            ref.x, ref.y = (cx + dx) * kr.TG, (cy + dy) * kr.TG
            ref.originx, ref.originy = ref.x - 9 * kr.TG, ref.y - 3 * kr.TG
            ref.clamp_origin()
            for n, v in (('KX', ref.x), ('KY', ref.y), ('OX3', ref.originx), ('OY3', ref.originy)):
                W(n, v, 3)
            d = {(-1, 0): 'e', (1, 0): 'w', (0, -1): 's', (0, 1): 'n'}[(dx, dy)]
            if RIDE == 'tele':                      # every teleporter in turn, a short press on it
                cx, cy = ref.warps[stats['teleports'] % 16]
                ref.x, ref.y = cx * kr.TG, cy * kr.TG
                ref.originx, ref.originy = ref.x - 9 * kr.TG, ref.y - 3 * kr.TG
                ref.clamp_origin()
                for n, v in (('KX', ref.x), ('KY', ref.y), ('OX3', ref.originx), ('OY3', ref.originy)):
                    W(n, v, 3)
                d = None
            quiet, b, left = -1000, rng.randint(0, 1) if not RIDE else 0, rng.randint(8, 20)
            if RIDE == 'tele':
                b, left = 1, 4
    m.ram[0x278], m.ram[0x284] = STICK[d], 0 if b else 1
    run(1)
    if R('MAPMODE') == 1 and R('WINUP') and not R('VBILOCK'):        # a remark at the ship
        m.ram[0x284] = 1                           # (it waits for the button to be let go)
        run(60)
        shot('ship_%05d' % frame)
        key(K_RET, 1)
        m.ram[0x284] = 1
        for _ in range(100):
            if R('GTICKS', 2) != gt:
                break
            run(1)
        stats['windows'] += 1
        shipwins += 1
        wait_idle()
    entered = replay() if R('GTICKS', 2) != gt else None
    if entered or R('MAPMODE') != 1:               # ---- into a level
        for _ in range(60):                        # (test builds check the map's data first)
            if R('MAPMODE') != 1 or R('WINUP'):
                break
            run(1)
        lv = R('LEVEL')
        if lv + 1 != entered or game.done[lv]:
            bad('atari level %d, reference %s' % (lv + 1, entered))
        stats['entered'] += 1
        game.pos = (ref.x, ref.y, ref.originx, ref.originy)
        m.ram[0x278], m.ram[0x284] = 15, 1
        for _ in range(6000):
            run(1)
            if R('MAPMODE') == 0 and not R('VBILOCK') and R('LTICKS', 2) >= 2:
                break
        else:
            sys.exit('level %d never started' % (lv + 1))
        wait_idle()
        ankh = 0
        won = rng.random() < 0.7 and lv != 15            # (16 completed: the ending)
        if rng.random() < 0.6:                      # play: a score, shots, keycards
            game.score += rng.choice([100, 500, 5000])
            W('SCORE', game.score, 4)
            game.ammo = rng.randint(0, 300)
            W('AMMO', game.ammo, 2)
            W('KCARDS', rng.randint(0, 15))
            ankh = rng.randint(100, 2800)
            W('ANKHT', ankh, 2)
        W('DONE' if won else 'GONE', 1)
        if won:
            game.done[lv] = True
            stats['completed'] += 1
        else:
            stats['died'] += 1
            game.lives -= 1
        if game.lives < 0:
            stats['gameovers'] += 1
            run(5)
            through_title(m, R)
            game, ankh = Game(), 0
        for _ in range(3000):                       # the Keens-left window after a death
            if R('MAPMODE') == 1 and not R('VBILOCK'):
                break
            run(1)
        if won:
            run(4)
            if R('WINUP'):
                bad('a window after completing a level')
        else:
            for _ in range(200):
                if R('WINUP'):
                    break
                run(1)
            else:
                bad('no Keens-left window')
            stats['windows'] += 1
        new_start()
        if not max(ankh - 40, 0) <= R('ANKHT', 2) <= ankh:      # what is left of it shows on the map
            bad('Ankh time %d, set to %d' % (R('ANKHT', 2), ankh))
        quiet = left = 0
        continue
    if entered is None:
        quiet += 1
        if 2 <= quiet <= 20 and not (RIDE and frame % (5 if RIDE == 'tele' else 20)):
            wait_idle()
            if R('GTICKS', 2) != gt or R('PEND') or m.blit_addr is not None or R('WINUP'):
                continue
            quiet = 99
            want = ref.compose(tiles, sprites)
            w, h, rgb = m.render()
            pal = m.palette[1]
            n = sum(tuple(rgb[(24 * 320 + i) * 3:(24 * 320 + i) * 3 + 3]) != pal[want[i]] for i in range(320 * 200))
            stats['screens'] += 1
            if n:
                stats['scrbad'] += 1
                if stats['scrbad'] <= 3:
                    print('  frame %d: screen differs in %d pixels' % (frame, n))
                    shot('map_bad_%d' % frame)
            elif stats['screens'] % 40 == 1:
                shot('map_%05d' % frame)
        continue
    quiet = 0 if quiet > -1000 or quiet < -1000 else quiet
    a, r = atari_map(), ref.state()
    wait_idle()
    if R('GTICKS', 2) == gt and a != r:
        a = atari_map()
        if a != r:
            bad('atari vs ref %s' % {k: (a[k], r[k]) for k in a if a[k] != r[k]})
    if stats['updates'] % 400 == 0:
        map_cells()
    if frame < next_event or ref.tele or RIDE:
        continue
    next_event = frame + rng.randint(250, 700)     # ---- save, status screen, or power off
    m.ram[0x278], m.ram[0x284] = 15, 1
    left = 0
    run(6)
    wait_idle()
    if replay():
        sys.exit('test: entered a level while waiting')
    if ref.tele:
        continue
    here = (ref.x, ref.y, ref.originx, ref.originy)
    if ref.messie.state:                           # (riding: saved where he got on, the camera there too)
        here = (ref.x, ref.y, ref.x - 9 * kr.TG, ref.y - 3 * kr.TG)
        stats['ridesaves'] = stats.get('ridesaves', 0) + 1
    what = rng.random()
    if what < 0.25:
        key(K_RET, 60)
        if not R('WINUP'):
            bad('no status screen')
        shot('status_%05d' % frame)
        key(K_RET, 40)
        stats['windows'] += 1
    elif what < 0.7 or not slots:
        n = rng.choice(list(slots) or [1]) if rng.random() < 0.3 else rng.randint(1, 9)
        key(K_S, 40)
        if n in slots and rng.random() < 0.4:      # don't overwrite after all
            key(DIGIT[n], 60)
            key(K_ESC, 40)
        else:
            key(DIGIT[n], 60)
            if n in slots:
                shot('overwrite')
                key(K_Y, 60)
            if not R('WINUP'):
                bad('no window after saving')
            shot('saved')
            key(K_RET, 40)
            slots[n] = game.copy()
            slots[n].pos, slots[n].messie = here, None
            stats['saves'] += 1
    else:
        stats['poweroffs'] += 1
        power_on(m)
        INPUTS.clear()
        for _ in range(40000):                     # the title, then the menu
            run(1)
            if R('MAPMODE') == 2 and not R('VBILOCK'):
                break
        run(60)
        for _ in range(10):
            if R('WINUP') and R('TTX') == 2:
                break
            key(K_RET, 60)
        m.ram[0x278] = 13                          # down to Continue Game, fire
        for _ in range(60):
            run(1)
            if R('WMP') == 1:
                break
        m.ram[0x278] = 15
        run(40)
        m.ram[0x284] = 0
        run(6)
        m.ram[0x284] = 1
        run(100)
        shot('continue')
        empty = [k for k in range(1, 10) if k not in slots]
        if empty:                                  # a slot never used
            key(DIGIT[rng.choice(empty)], 60)
            shot('empty')
            key(K_RET, 40)
        n = rng.choice(list(slots))
        key(DIGIT[n], 10)
        game = slots[n].copy()
        stats['restores'] += 1
        new_start()
        if (s24(R('KX', 3)), s24(R('KY', 3))) != (ref.x, ref.y):
            bad('restored somewhere else')
        continue
    for _ in range(100):
        if not R('WINUP'):
            break
        run(1)
    else:
        bad('a window stays up')
    wait_idle()
    n = (R('GTICKS', 2) - gt) & 0xFFFF
    for used in INPUTS[len(INPUTS) - n:]:
        ref.step(*used)
    INPUTS.clear()
    gt = R('GTICKS', 2)
stats['bumps'] = ref.blocked
if shipwins != stats['ships']:
    print('MISMATCH: %d windows at the ship, model %d' % (shipwins, stats['ships']))
if m.leaks:
    print("MISMATCH: %d writes through VBXE's window over an extended bank" % m.leaks)
print('map (%s): %d frames, %d flash writes, %d erases' % (MEDIA, FRAMES, getattr(m, 'flash_writes', 0), getattr(m, 'flash_erases', 0)))
print('total: %s, %ds host' % (stats, time.time() - t0))
