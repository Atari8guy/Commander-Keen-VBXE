"""mapref.py - Python transcription of Keen 2's world map (KEENDEMO.C WorldMap,
ScanWorldMap, GetPlayerPosition; KEENSCRN.C ClipMapKeen, ControlMapKeen), for
checking the 6502 port update by update.

One step() = one pass of the map loop (one update on the Atari, 6 tics).
"""
from mkimage import anim_tables, wall
from keen2ref import TG, PG, HITBOX
import keen2ref

MAPKEENR1, MAPKEEND1, MAPKEENL1, MAPKEENU1 = 32, 36, 40, 44


class WorldMap:
    def __init__(self, level, info, words, leveldone, pos=None):
        """level: ck2data.Level of LEVEL80; words: plane 0 + what follows it;
        leveldone: 16 booleans; pos: (x, y, originx, originy) saved, or None
        for a new game"""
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
        for i in range(16):
            if leveldone[i] and self.entrances[i]:
                x, y, two = self.entrances[i]
                cells = ((0, 0, 78), (1, 0, 79), (0, 1, 80), (1, 1, 81)) if two else ((0, 0, 77),)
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

    def step(self, d, b1, b2):
        """one pass of the map loop; returns a level number (1-16) to enter, else 0"""
        self.inttime = (self.inttime + 6) & 0xFFFF
        number = 0
        self.hitbox()
        if b1 or b2:
            for x in range(self.left // TG, self.right // TG + 1):
                for y in range(self.top // TG, self.bottom // TG + 1):
                    v = self.getinfo(x, y)
                    if v:
                        number = 0 if v == 255 else v
        d = d or ''
        dx, dy = ('e' in d) - ('w' in d), ('s' in d) - ('n' in d)
        self.xmove, self.ymove = dx * 4 * PG, dy * 4 * PG
        if d:
            self.shapenum = (MAPKEENU1 if dy < 0 else MAPKEEND1 if dy > 0 else MAPKEENR1 if dx > 0 else MAPKEENL1)
        self.anim = (self.inttime >> 4) & 3 if d else 0
        self.blocked += self.clip()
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
        return number & 0xFF & 0x7F if number & 0x8000 else number

    def frame_tile(self, t):
        return self.anim_t[t][(self.inttime >> 4) & 3] if t < len(self.anim_t) else 0

    def compose(self, tiles, sprites):
        """the view after this pass (the level renderer's rules)"""
        self.gone, self.placed = False, []
        self.draws = [(self.x, self.y, self.shapenum + self.anim)]
        return keen2ref.Keen.compose(self, tiles, sprites)

    def state(self):
        return dict(x=self.x, y=self.y, originx=self.originx, originy=self.originy, shape=self.shapenum + self.anim)
