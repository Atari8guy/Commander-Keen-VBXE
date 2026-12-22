"""mapref.py - Python transcription of Keen 1's world map (KEENDEMO.C WorldMap,
ScanWorldMap, GetPlayerPosition, WarpToSecretLevel; KEENSCRN.C ClipMapKeen,
ControlMapKeen, CheckMapKeenTiles), for checking the 6502 port update by update.

One step() = one pass of the map loop (one update on the Atari, 6 tics).
The teleporter animations take 16 steps each, then Keen waits there until
both buttons are up.
"""
from ck1vbxe import wall
from keenref import TG, PG, HITBOX, anim_tables

MAPKEENR1, MAPKEEND1, MAPKEENL1, MAPKEENU1 = 32, 36, 40, 44
WARPSPOTS = [(28 * TG, 6 * TG, 1), (36 * TG, 5 * TG, 1), (62 * TG, 37 * TG, 0)]
SHIP = 20


class WorldMap:
    def __init__(self, level, info, words, leveldone, pos=None, warped=False):
        """level: ck1data.Level of LEVEL80; words: plane 0 + what follows it;
        leveldone: 16 booleans; pos: (x, y, originx, originy) saved, or None
        for a new game"""
        self.lv = level
        self.words = list(words)
        self.infos = list(level.info) + [0] * (4 * level.width)
        self.intile = lambda v: (lambda r: r - 65536 if r >= 32768 else r)(wall(info, 'intile', v))
        self.anim_t = anim_tables(info['next'], info['ntiles'])
        w = lambda kind: (lambda v: wall(info, kind, v))
        self.north, self.east, self.south, self.west = w('north'), w('east'), w('south'), w('west')
        W, H = level.width, level.height
        self.originxmin = 2 * TG
        self.originymin = 2 * TG
        self.originxmax = (W - 21 - 1) * TG
        self.originymax = (H - 14 - 1) * TG + 8 * PG
        self.inttime = 0
        self.scan(leveldone)
        if pos is None:
            sx, sy = next((i % W, i // W) for i, v in enumerate(level.info) if v == 255)
            x, y = sx * TG, sy * TG
            pos = (x, y, x - 9 * TG, y - 3 * TG)
        self.x, self.y, self.originx, self.originy = pos
        self.clamp_origin()               # (port: the original doesn't clamp here)
        self.shapenum = MAPKEEND1
        self.anim = 0
        self.levelnumber = 0
        self.tele = None                  # teleport in progress: list of pending steps
        self.tanim = 0                    # the original's uninitialised 'anim'
        self.tanim_tick = 0
        self.hidden = False               # teleporter animation: no sprite drawn
        if warped:                        # WarpToSecretLevel
            sx, sy, tag = WARPSPOTS[2]
            self.x, self.y = sx, sy
            self.originx, self.originy = sx - 9 * TG, sy - 3 * TG
            self.clamp_origin()
            self.tele = self.tele_steps([(sx, sy, tag)], wait=True)

    # ---- map planes
    def gettile(self, x, y):
        return self.words[y * self.lv.width + x]

    def settile(self, x, y, t):
        self.words[y * self.lv.width + x] = t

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
                    t = 0
                    if (self.getinfo(x + 1, y) & 0x7FFF) == v:
                        t = 1
                        self.entrances[v - 1] = (x, y, t)
                        x += 1
                    else:
                        self.entrances[v - 1] = (x, y, t)
                x += 1
        for i in range(16):
            if leveldone[i] and self.entrances[i]:
                x, y, t = self.entrances[i]
                W = self.lv.width
                if t == 0:
                    self.infos[y * W + x] = 0
                    self.settile(x, y, 77)
                else:
                    for dx, dy, tile in ((0, 0, 78), (1, 0, 79), (0, 1, 80), (1, 1, 81)):
                        self.infos[(y + dy) * W + x + dx] = 0
                        self.settile(x + dx, y + dy, tile)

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
        tl, tr = left // TG, right // TG
        if self.ymove > 0:
            if bottom // TG != (bottom - self.ymove) // TG:
                tb = bottom // TG
                for x in range(tl, tr + 1):
                    if self.blocks(x, tb, self.north):
                        extra = (bottom + 1) % TG
                        self.ymove -= extra
                        top -= extra
                        bottom -= extra
                        result = True
                        break
        elif self.ymove < 0:
            if top // TG != (top - self.ymove) // TG:
                tt = top // TG
                for x in range(tl, tr + 1):
                    if self.blocks(x, tt, self.south):
                        extra = TG - top % TG
                        self.ymove += extra
                        top += extra
                        bottom += extra
                        result = True
                        break
        left += self.xmove
        right += self.xmove
        tt, tb = top // TG, bottom // TG
        if self.xmove > 0:
            if right // TG != (right - self.xmove) // TG:
                tr = right // TG
                for y in range(tt, tb + 1):
                    if self.blocks(tr, y, self.west):
                        extra = (right + 1) % TG
                        self.xmove -= extra
                        result = True
                        break
        elif self.xmove < 0:
            if left // TG != (left - self.xmove) // TG:
                tl = left // TG
                for y in range(tt, tb + 1):
                    if self.blocks(tl, y, self.east):
                        extra = TG - left % TG
                        self.xmove += extra
                        result = True
                        break
        return result

    # ---- teleporters
    def tele_steps(self, spots, wait):
        steps = []
        for (sx, sy, tag) in spots:
            steps += [('anim', sx // TG, sy // TG, 342 if tag else 338)] * 16
            steps.append(('put', sx // TG, sy // TG, 99 if tag else 325))
        if wait:
            steps.append(('wait',))
        return steps

    def tele_step(self, b1, b2):
        """one pass while teleporting; the 'put' and 'move' entries take no pass"""
        self.last_anim = False
        while self.tele:
            s = self.tele[0]
            if s[0] == 'anim':
                self.tele.pop(0)
                self.tanim = (self.tanim + 1) % 4 if self.tanim_tick == 0 else self.tanim
                self.tanim_tick ^= 1
                self.settile(s[1], s[2], self.tanim + s[3])
                self.last_anim = True
                return
            if s[0] == 'put':
                self.tele.pop(0)
                self.settile(s[1], s[2], s[3])
                continue
            if s[0] == 'move':
                self.tele.pop(0)
                self.x, self.y = s[1], s[2]
                self.originx, self.originy = s[1] - 9 * TG, s[2] - 3 * TG
                self.clamp_origin()
                self.tanim_tick = 0
                continue
            if s[0] == 'wait':
                if b1 or b2:
                    return
                self.tele.pop(0)
                return
        return

    # ---- one pass of the map loop
    def step(self, d, b1, b2):
        """returns a level number (1-16) to enter, else 0"""
        self.inttime = (self.inttime + 6) & 0xFFFF
        if self.tele:
            self.tele_step(b1, b2)
            self.anim = 0
            self.hidden = self.last_anim
            return 0
        self.hidden = False
        self.levelnumber = 0
        spot = None
        self.hitbox()
        if b1 or b2:
            for x in range(self.left // TG, self.right // TG + 1):
                for y in range(self.top // TG, self.bottom // TG + 1):
                    v = self.getinfo(x, y)
                    if v:
                        spot = (x, y)
                        self.levelnumber = 0 if v == 255 else v
        self.xmove = self.ymove = 0
        dx = {'nw': -1, 'w': -1, 'sw': -1, 'ne': 1, 'e': 1, 'se': 1}.get(d, 0)
        dy = {'nw': -1, 'n': -1, 'ne': -1, 'sw': 1, 's': 1, 'se': 1}.get(d, 0)
        self.xmove, self.ymove = dx * 4 * PG, dy * 4 * PG
        if d in ('nw', 'n', 'ne'):
            self.shapenum = MAPKEENU1
        elif d == 'e':
            self.shapenum = MAPKEENR1
        elif d in ('se', 's', 'sw'):
            self.shapenum = MAPKEEND1
        elif d == 'w':
            self.shapenum = MAPKEENL1
        move = bool(self.xmove | self.ymove)
        self.anim = (self.inttime >> 4) & 3 if move else 0
        self.clip()
        self.x += self.xmove
        self.y += self.ymove
        if self.xmove > 0 and self.x - self.originx > 11 * TG:
            self.originx = min(self.originx + self.xmove, self.originxmax)
        elif self.xmove < 0 and self.x - self.originx < 9 * TG:
            self.originx = max(self.originx + self.xmove, self.originxmin)
        if self.ymove > 0 and self.y - self.originy > 7 * TG:
            self.originy = min(self.originy + self.ymove, self.originymax)
        elif self.ymove < 0 and self.y - self.originy < 3 * TG:
            self.originy = max(self.originy + self.ymove, self.originymin)
        n = self.levelnumber
        if n:
            if n == SHIP:                 # the ship: "missing parts" window (M5b)
                return 0
            if n & 0x20:                  # teleporter
                t1 = (n & 3) - 1
                t2 = ((n >> 2) & 3) - 1
                tx, ty, tag2 = WARPSPOTS[t2]
                dx_, dy_, tag1 = WARPSPOTS[t1]
                self.tanim_tick = 0
                sx, sy = spot
                self.tele = ([('anim', sx, sy, 342 if tag2 else 338)] * 16 + [('put', sx, sy, 99 if tag2 else 325)]
                             + [('move', dx_, dy_)] + [('anim', dx_ // TG, dy_ // TG, 342 if tag1 else 338)] * 16
                             + [('put', dx_ // TG, dy_ // TG, 99 if tag1 else 325), ('wait',)])
                return 0
            return n & 0x7F
        return 0

    def drawn_shape(self):
        return self.shapenum + self.anim

    def frame_tile(self, t):
        if t >= len(self.anim_t):
            return 0
        return self.anim_t[t][(self.inttime >> 4) & 3]

    def compose(self, tiles, sprites):
        """the view after this pass (the level renderer's rules)"""
        import keenref
        self.gone = False
        self.placed = []
        self.draws = [] if self.hidden else [(self.x, self.y, self.drawn_shape())]
        return keenref.Keen.compose(self, tiles, sprites)

    def state(self):
        return dict(x=self.x, y=self.y, originx=self.originx, originy=self.originy,
                    shape=-1 if self.hidden else self.drawn_shape())
