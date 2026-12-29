"""mapref.py - Python transcription of Keen 3's world map (KEENDEMO.C WorldMap,
UpdateMessie, ScanWorldMap, GetPlayerPosition; KEENSCRN.C ClipMapKeen,
ControlMapKeen, CheckMapKeenTiles), for checking the 6502 port update by update.

One step() = one pass of the map loop (one update on the Atari, 6 tics).
"""
from mkimage import anim_tables, wall
from keen3ref import TG, PG, HITBOX
import keen3ref

MAPKEENR1, MAPKEEND1, MAPKEENL1, MAPKEENU1 = 31, 35, 39, 43
MESSIE, KESSIE = 130, 138                           # LD1 LD2 RD1 RD2 UR1 UR2 UL1 UL2 each
MESSIE_DIR = (6, 6, 4, 0, 0, 2, 0, 2, 2)            # (ymove, xmove) = (-, 0, +) x (-, 0, +)
CTRL = {'n': (0, -1), 'ne': (1, -1), 'e': (1, 0), 'se': (1, 1), 's': (0, 1), 'sw': (-1, 1), 'w': (-1, 0),
        'nw': (-1, -1)}


class Messie:
    """her globals: they live as long as a game, not as long as the map"""
    def __init__(self, level):
        W = level.width
        y = next(y for y in range(level.height) if level.info[y * W + W // 2] == 0x2000)
        self.x, self.y, self.old = W // 2 * TG, y * TG, (W // 2, y)
        self.xmove, self.ymove, self.count, self.shape = -2 * PG, 0, 8, MESSIE
        self.state = self.cooldown = 0

    def copy(self):
        m = object.__new__(Messie)
        m.__dict__.update(self.__dict__)
        return m


class WorldMap:
    def __init__(self, level, info, words, leveldone, pos=None, messie=None):
        """level: ck3data.Level of LEVEL80; words: plane 0 + what follows it;
        leveldone: 16 booleans; pos: (x, y, originx, originy) saved, or None
        for a new game; messie: the game's Messie (None: a new one)"""
        self.messie = messie or Messie(level)
        self.manim = self.mframe = 0      # WorldMap's own anim counter
        self.tele = None                  # [pass, from, to] while a teleporter works
        self.tele_n = self.rides = self.ships = 0
        self.lv = level
        self.words = list(words)
        self.infos = list(level.info) + [0] * (4 * level.width)
        self.intile = lambda v: (lambda r: r - 65536 if r >= 32768 else r)(wall(info, 'intile', v))
        self.anim_t = anim_tables(info['next'], len(info['next']))
        w = lambda kind: (lambda v: wall(info, kind, v))
        self.north, self.east, self.south, self.west = w('north'), w('east'), w('south'), w('west')
        W, H = level.width, level.height
        self.originxmin = self.originymin = 2 * TG
        self.originxmax = (W - 21 - 1) * TG
        self.originymax = (H - 14 - 1) * TG + 8 * PG
        self.inttime = 0
        self.scan(leveldone)
        if pos is None:
            sx, sy = next((i % W, i // W) for i, v in enumerate(level.info) if v == 255)
            pos = (sx * TG, sy * TG, (sx - 9) * TG, (sy - 3) * TG)
        self.x, self.y, self.originx, self.originy = pos
        self.clamp_origin()               # (port: the original doesn't clamp here)
        self.shapenum = MAPKEEND1
        self.anim = 0
        self.blocked = 0                  # bumps, for the test's statistics

    def gettile(self, x, y):
        return self.words[y * self.lv.width + x]

    def getinfo(self, x, y):
        return self.infos[y * self.lv.width + x]

    def scan(self, leveldone):
        """ScanWorldMap, then the done tiles for completed levels"""
        W, H = self.lv.width, self.lv.height
        self.entrances = [None] * 16
        for y in range(H):
            x = 0
            while x < W:
                v = self.getinfo(x, y) & 0x7FFF
                if 0 < v <= 16 and self.entrances[v - 1] is None:
                    two = (self.getinfo(x + 1, y) & 0x7FFF) == v
                    self.entrances[v - 1] = (x, y, int(two))
                    x += two
                x += 1
        self.warps = {v >> 4 & 15: (i % W, i // W) for i, v in enumerate(self.lv.info) if v & 0x7F00 == 0xF00}
        for i in range(16):
            if leveldone[i] and self.entrances[i]:
                x, y, two = self.entrances[i]
                cells = ((0, 0, 52), (1, 0, 53), (0, 1, 54), (1, 1, 55)) if two else ((0, 0, 56),)
                for dx, dy, tile in cells:
                    self.infos[(y + dy) * W + x + dx] = 0
                    self.words[(y + dy) * W + x + dx] = tile

    def clamp_origin(self):
        self.originx = min(max(self.originx, self.originxmin), self.originxmax)
        self.originy = min(max(self.originy, self.originymin), self.originymax)

    def hitbox(self):
        xl, yl, xh, yh = HITBOX[self.shapenum]
        self.left, self.right = self.x + xl, self.x + xh
        self.top, self.bottom = self.y + yl, self.y + yh

    def blocks(self, x, y, wallf):
        return wallf(self.gettile(x, y)) or (self.getinfo(x, y) & 0x8000)

    def clip(self):
        """ClipMapKeen (speeds are always 0 on the map)"""
        result = False
        left, right, top, bottom = self.left, self.right, self.top, self.bottom
        bottom += self.ymove
        top += self.ymove
        cols = range(left // TG, right // TG + 1)
        if self.ymove > 0 and bottom // TG != (bottom - self.ymove) // TG:
            if any(self.blocks(x, bottom // TG, self.north) for x in cols):
                extra = (bottom + 1) % TG
                self.ymove -= extra
                top -= extra
                bottom -= extra
                result = True
        elif self.ymove < 0 and top // TG != (top - self.ymove) // TG:
            if any(self.blocks(x, top // TG, self.south) for x in cols):
                extra = TG - top % TG
                self.ymove += extra
                top += extra
                bottom += extra
                result = True
        left += self.xmove
        right += self.xmove
        rows = range(top // TG, bottom // TG + 1)
        if self.xmove > 0 and right // TG != (right - self.xmove) // TG:
            if any(self.blocks(right // TG, y, self.west) for y in rows):
                self.xmove -= (right + 1) % TG
                result = True
        elif self.xmove < 0 and left // TG != (left - self.xmove) // TG:
            if any(self.blocks(left // TG, y, self.east) for y in rows):
                self.xmove += TG - left % TG
                result = True
        return result

    def scroll(self, x, y, xmove, ymove):
        if xmove > 0 and x - self.originx > 11 * TG:
            self.originx = min(self.originx + xmove, self.originxmax)
        elif xmove < 0 and x - self.originx < 9 * TG:
            self.originx = max(self.originx + xmove, self.originxmin)
        if ymove > 0 and y - self.originy > 7 * TG:
            self.originy = min(self.originy + ymove, self.originymax)
        elif ymove < 0 and y - self.originy < 3 * TG:
            self.originy = max(self.originy + ymove, self.originymin)

    def update_messie(self, d):
        """UpdateMessie"""
        m = self.messie
        if m.count <= 8:
            m.x += m.xmove
            m.y += m.ymove
        sign = lambda v: (v > 0) - (v < 0)
        m.shape = (KESSIE if m.state else MESSIE) + MESSIE_DIR[(sign(m.ymove) + 1) * 3 + sign(m.xmove) + 1]
        m.count -= 1
        if m.count == 0:
            m.count = 8
            tx, ty = m.x // TG, m.y // TG
            for x, y in [(x, y) for x in (tx - 1, tx, tx + 1) for y in (ty - 1, ty, ty + 1)]:
                v = self.getinfo(x, y)
                if v in (0x2100, 0x2000) and (x, y) != (tx, ty) and (x, y) != m.old:
                    m.xmove, m.ymove = sign(x - tx) * 2 * PG, sign(y - ty) * 2 * PG
                    m.old = (tx, ty)
                    if v == 0x2100:
                        m.count = 130
                    break
        if m.state:
            if d:                               # (no direction: the original reads past its table, but
                dx, dy = CTRL[d]                # what is there is never a shore on this map)
                if self.getinfo(m.x // TG + dx, m.y // TG + dy) == 0x2200:
                    m.state, m.cooldown = 0, 30
                    self.x, self.y = m.x + dx * TG, m.y + dy * TG
            self.scroll(m.x, m.y, m.xmove, m.ymove)

    def tele_tile(self, spot, tile):
        x, y = self.warps[spot]
        self.words[y * self.lv.width + x] = tile

    def tele_pass(self):
        """CheckMapKeenTiles, a teleporter: 4 tiles twice here, then there; one tile
        is two updates (WaitVBL(4) and the refresh). True: Keen is there."""
        n, a, b = self.tele
        if n == 32:
            self.tele_tile(b, 134)
            self.x, self.y = (v * TG for v in self.warps[b])
            self.tele = None
            return True
        if n == 16:
            self.tele_tile(a, 134)
            x, y = self.warps[b]
            self.originx, self.originy = (x - 10 if x >= 10 else 2) * TG, (y - 6 if y >= 6 else 2) * TG
            self.clamp_origin()                 # (port)
        if n % 2 == 0:
            self.tele_tile(b if n >= 16 else a, 130 + (n // 2 & 3))
            self.mframe = (self.manim & 2) >> 1
            self.manim += 1
        self.tele[0] += 1
        return False

    def step(self, d, b1, b2):
        """one pass of the map loop; returns a level number (1-16) to enter, else 0"""
        self.inttime = (self.inttime + 6) & 0xFFFF
        self.ship = False
        if self.tele and not self.tele_pass():
            self.draws = []
            return 0
        self.update_messie(d)
        self.draws, number = [], 0
        if self.messie.state == 0:
            number = self.control(d or '', b1, b2)
        self.mframe = (self.manim & 2) >> 1     # (a teleporter's first tile shows the same one)
        if self.tele:
            self.draws = []
            self.tele_pass()
        else:
            self.manim += 1
        return number

    def control(self, d, b1, b2):
        """ControlMapKeen"""
        number = 0
        self.hitbox()
        if b1 or b2:
            for x in range(self.left // TG, self.right // TG + 1):
                for y in range(self.top // TG, self.bottom // TG + 1):
                    v = self.getinfo(x, y)
                    if v:
                        number = 0 if v == 255 else v
        dx, dy = ('e' in d) - ('w' in d), ('s' in d) - ('n' in d)
        self.xmove, self.ymove = dx * 4 * PG, dy * 4 * PG
        if d:
            self.shapenum = (MAPKEENU1 if dy < 0 else MAPKEEND1 if dy > 0 else MAPKEENR1 if dx > 0 else MAPKEENL1)
        self.anim = (self.inttime >> 4) & 3 if d else 0
        self.blocked += self.clip()
        self.x += self.xmove
        self.y += self.ymove
        self.scroll(self.x, self.y, self.xmove, self.ymove)
        self.draws = [(self.x, self.y, self.shapenum + self.anim)]
        m = self.messie
        if m.cooldown:
            m.cooldown -= 1
        elif m.x <= self.x <= m.x + 32 * PG and m.y <= self.y <= m.y + 24 * PG:
            m.state, m.cooldown = 1, 30
            self.rides += 1
        if number == 20:
            self.ship = True
            self.ships += 1
        elif number & 0x7F00 == 0xF00:
            self.tele = [0, number >> 4 & 15, number & 15]
            self.tele_n += 1
        elif not number & 0x7F00:
            return number & 0xFF
        return 0

    def frame_tile(self, t):
        return self.anim_t[t][(self.inttime >> 4) & 3] if t < len(self.anim_t) else 0

    def compose(self, tiles, sprites):
        """the view after this pass (the level renderer's rules)"""
        self.gone, self.placed = False, []
        self.draws = self.sprites()
        return keen3ref.Keen.compose(self, tiles, sprites)

    def sprites(self):
        return self.draws[:1] * (len(self.draws) > 0 and self.draws[0][2] < MESSIE) + [
            (self.messie.x, self.messie.y, self.messie.shape + self.mframe)]

    def state(self):
        m = self.messie
        return dict(x=self.x, y=self.y, originx=self.originx, originy=self.originy, sprites=[
            (x // PG, y // PG, n) for x, y, n in self.sprites()], ride=m.state, cool=m.cooldown, count=m.count)
