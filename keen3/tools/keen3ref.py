"""keen3ref.py - reference model of Keen 3 v1.31's levels, transcribed from
K1n9_Duk3's reconstructed source (KEENACTS.C and KEEN3ACT.C with EPISODE = 3).
Used only to test the 6502 port update by update, at tics = 6 (MINTICS).

It started as the Keen 2 port's keen2ref.py, without what only that episode has
(Scrubs, Elites, Guards, rays, switches, lights). Milestone 0: Keen, items,
doors, keycards, hazards and the exit with Episode 3's tiles. Milestone 1: the
Ankh. Milestone 2: Grunts, Youths, Balls, Jacks, platforms, turrets (spawns).
"""
TICS = 6
TG = 1 << 12          # TILEGLOBAL
PG = 1 << 8           # PIXGLOBAL
BLOCK_LEFT, BLOCK_DOWN, BLOCK_RIGHT, BLOCK_UP = 1, 2, 4, 8
WALK, STARTJUMP, JUMP, DEAD, EXIT, SHOOT, POGOAIR, POGOGROUND, SHOT, SPLASH, DYING, DEADTHINK, \
    NULLTHINK, GWALK, GJUMP, GSTAND, YWALK, YJUMP, PMOVE, PTURN, FROZEN, BALLT, JACKT, \
    WWALK, WSHOOT, WSHOT, MWALK, MSING, MWAVE, NSTAND, NJUMP, FWALK, FRUN, FYELL, SPARKT, HEARTT = range(36)
NOTHING, KEENOBJ, GRUNTOBJ, YOUTHOBJ, WOMANOBJ, MEEPOBJ, NINJAOBJ, FOOBOBJ, BALLOBJ, JACKOBJ, PLATFORMOBJ, \
    CLASS11, HEARTOBJ, SPARKOBJ, VOLATILEOBJ, SHOTOBJ, ENEMYSHOTOBJ, MEEPWAVEOBJ, SPLASHOBJ, DEADOBJ = range(20)
C_NULL, C_KEEN, C_SHOT, C_GRUNT, C_YOUTH, C_WOMAN, C_MEEP, C_NINJA, C_FOOB, C_WSHOT, C_SPARK, C_HEART = range(12)
P_NOTHING, P_DOOR, P_FLASH, P_TURE, P_TURS, P_ARM, P_FOOT, P_DARMS, P_DMACH = range(9)
SPARK1, HEART1 = 114, 146


class Rnd:
    """IDASM.ASM Rnd: lagged Fibonacci over 17 words, InitRnd(false) state"""
    BASE = [1, 1, 2, 3, 5, 8, 13, 21, 54, 75, 129, 204, 323, 527, 850, 1377, 2227]

    def __init__(self):
        self.a = list(self.BASE)
        self.last = 0
        self.i, self.j = 17, 5
        self(0xFFFF)                      # warm up

    def __call__(self, maxval):
        mask, v = 0xFFFF, maxval
        while True:                       # shl until a bit falls out (CF = 1)
            c = v & 0x8000
            v = (v << 1) & 0xFFFF
            if c:
                break
            mask >>= 1
        ax = (self.a[self.i - 1] + self.a[self.j - 1] + 1) & 0xFFFF
        self.a[self.i - 1] = ax
        ax = (ax + self.last) & 0xFFFF
        self.last = ax
        self.i = self.i - 1 or 17
        self.j = self.j - 1 or 17
        ax &= mask
        if ax > maxval:
            ax >>= 1
        return ax
KEENSHOOTR, KEENSHOOTL = 20, 21
KEENPOGOR1, KEENPOGOL1 = 24, 26
KEENSHOT, SHOTSPLASHR, SHOTSPLASHL = 102, 105, 106
KEENSICLE1, KEENMELT, YOUTHLEFT1 = 28, 30, 47
GRUNTLEFT1, GRUNTRIGHT1, GRUNTSTAND1, GRUNTJUMPL, GRUNTDIE1 = 63, 67, 71, 73, 75
TANKSHOT, VTANKSHOT = 103, 104
PLATFORM1, BALL, JACK1 = 107, 109, 110
WOMANFIREL1, WOMANFIRER1, WOMANL1, WOMANR1, WOMANBL, WOMANBR, WOMANDIE1 = 57, 59, 85, 87, 89, 90, 91
NINJAL1, NINJAR1, NINJAJUMPL, NINJAJUMPR, NINJADIE1 = 77, 79, 81, 82, 83
FOOBL1, FOOBR1, FOOBYELL1, FOOBDIE1 = 93, 95, 97, 99
MEEPR1, MEEPL1, MEEPSINGR, MEEPSINGL, MEEPDIE1, MEEPWAVER1, MEEPWAVEL1 = 118, 120, 122, 123, 124, 126, 128
GODHALO = 61
MAXOBJ = 80
OBFIELDS = ('obclass', 'active', 'x', 'y', 'xspeed', 'yspeed', 'xmove', 'ymove', 'think', 'contact',
            'shapenum', 'baseshape', 'temp1', 'temp2', 'temp3', 'temp4', 'left', 'right', 'top', 'bottom',
            'health')


class Obj:
    def __init__(self):
        for f in OBFIELDS:
            setattr(self, f, 0)
        self.active = True
KEENISDEAD1 = 22
ITEM_SCORES = [500, 100, 200, 1000, 5000]
EXTRASCORE = 20000
RNDTABLE = bytes([
    0, 8, 109, 220, 222, 241, 149, 107, 75, 248, 254, 140, 16, 66, 74, 21, 211, 47, 80, 242, 154, 27, 205, 128,
    161, 89, 77, 36, 95, 110, 85, 48, 212, 140, 211, 249, 22, 79, 200, 50, 28, 188, 52, 140, 202, 120, 68, 145,
    62, 70, 184, 190, 91, 197, 152, 224, 149, 104, 25, 178, 252, 182, 202, 182, 141, 197, 4, 81, 181, 242, 145,
    42, 39, 227, 156, 198, 225, 193, 219, 93, 122, 175, 249, 0, 175, 143, 70, 239, 46, 246, 163, 53, 163, 109,
    168, 135, 2, 235, 25, 92, 20, 145, 138, 77, 69, 166, 78, 176, 173, 212, 166, 113, 94, 161, 41, 50, 239, 49,
    111, 164, 70, 60, 2, 37, 171, 75, 136, 156, 11, 56, 42, 146, 138, 229, 73, 146, 77, 61, 98, 196, 135, 106,
    63, 197, 195, 86, 96, 203, 113, 101, 170, 247, 181, 113, 80, 250, 108, 7, 255, 237, 129, 226, 79, 107, 112,
    166, 103, 241, 24, 223, 239, 120, 198, 58, 60, 82, 128, 3, 184, 66, 143, 224, 145, 224, 81, 206, 163, 45, 63,
    90, 168, 114, 59, 33, 159, 95, 28, 139, 123, 98, 125, 196, 15, 70, 194, 253, 54, 14, 109, 226, 71, 17, 161,
    93, 186, 87, 244, 138, 20, 52, 123, 251, 26, 36, 17, 46, 52, 231, 232, 76, 31, 221, 84, 37, 216, 165, 212,
    106, 197, 242, 98, 43, 39, 175, 254, 145, 190, 84, 118, 222, 187, 136, 120, 163, 236, 249])
assert len(RNDTABLE) == 256


class Game:
    """What survives between levels (gamestate)."""
    def __init__(self):
        self.score = 0
        self.lastextra = 0
        self.lives = 4
        self.ammo = 5
        self.pogo = True
        self.keys = [False] * 4


KEENWALKR1, KEENWALKL1, KEENJUMPR1, KEENJUMPR6, KEENJUMPL1, KEENJUMPL6 = 0, 4, 8, 13, 14, 19
# hitbox of every walk/jump shape, all shifts (EGAHEAD.CK3), global units
XL, YL, XH, YH = 1024, 256, 2816, 5888
HITBOX = {}                 # shape -> (xl, yl, xh, yh) from EGAHEAD (load_hitboxes)


def load_hitboxes(egahead, head, count=148):
    """per-shape hitboxes from the sprite table (the dead shapes differ)"""
    import struct
    for k in range(count):
        HITBOX[k] = struct.unpack_from('<hhhh', egahead, head.sprite_table_start + 128 * k + 8)


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def tile(g):
    return g >> 12


class Keen:
    spawns = tuple(range(1, 19))      # info values that are spawned so far

    def __init__(self, level, info, words, game=None, number=1, prev_x=0, prev_y=0):
        """level: ck3data.Level; info: wall tables from KEEN3.EXE (ck3data.tile_info);
        words: plane 0 plus what follows it in memory (mkimage.map_words)"""
        from mkimage import anim_tables, wall
        self.lv = level
        self.number = number
        self.words = list(words)
        self.game = game or Game()
        self.info = info
        self.intile = lambda v: wall(info, 'intile', v)
        self.anim = anim_tables(info['next'], len(info['next']))
        w = lambda kind: (lambda v: wall(info, kind, v))
        self.north, self.east, self.south, self.west = w('north'), w('east'), w('south'), w('west')
        W, H = level.width, level.height
        self.originxmin = 2 * TG
        self.originymin = 2 * TG
        self.originxmax = (W - 21 - 1) * TG
        self.originymax = (H - 14 - 1) * TG + 8 * PG
        self.playerxmax = (W - 3) * TG
        self.playerymax = H * TG
        sx, sy = [(i % W, i // W) for i, v in enumerate(level.info) if v == 255][-1]   # (level 9 has two)
        self.start = (sx, sy)
        self.prev_x, self.prev_y = prev_x, prev_y     # objlist[0] left from before (spawning reads it)
        self.reset()

    def reset(self):
        sx, sy = self.start
        self.x = sx * TG
        self.y = sy * TG + 8 * PG
        self.xspeed = self.yspeed = 0
        self.xmove = self.ymove = 0
        self.think = WALK
        self.shapenum = KEENWALKL1
        self.baseshape = 0
        self.temp1 = self.temp2 = self.temp3 = 0
        self.lastdir = 1
        self.inttime = 0
        self.rndg = Rnd()
        self.dead = False
        self.gone = False             # obclass = nothing (flew off after dying)
        self.done = False             # LevelDone (exit walked through)
        self.warped = False           # ... through the secret warp instead
        self.rndindex = 0
        self.sparksgone = 0
        self.pobjs = []               # pobjlist: doors, cannons, border flash, falling block
        self.health = 0
        self.ankhtime = 0
        self.border = 3               # EGA border colour (BorderFlash)
        self.placed = []              # tiles placed this update: (phase, tile, x, y global)
        self.draw = (self.x, self.y, self.shapenum)   # Keen's sprite as placed
        self.originx = min(max(self.x - 10 * TG, self.originxmin), self.originxmax)
        self.originy = min(max(self.y - 5 * TG, self.originymin), self.originymax)
        # the clamps in the original run in this order: min then max
        ox = self.x - 10 * TG
        oy = self.y - 5 * TG
        if ox < self.originxmin:
            ox = self.originxmin
        if oy < self.originymin:
            oy = self.originymin
        if ox > self.originxmax:
            ox = self.originxmax
        if oy > self.originymax:
            oy = self.originymax
        self.originx, self.originy = ox, oy
        self.obclass = KEENOBJ
        self.active = True
        self.contact = C_KEEN
        self.temp4 = 0
        self.hitbox()
        k = Obj()
        k.x, k.y = self.prev_x, self.prev_y
        self.objlist = [k]
        W = self.lv.width
        for i, v in enumerate(self.lv.info):      # LoadLevel: rows, then columns
            x, y = i % W, i // W
            if v == 255:
                k.x, k.y = x * TG, y * TG + 8 * PG
            elif v in self.spawns:
                self.spawn_actor(v, x, y)
        self.save(k)
        self.ctrl = (None, 0, 0)
        self.ctrl2 = (None, 0, 0)
        self.ox, self.oy = tile(self.originx), tile(self.originy)
        self.draws = [(self.x, self.y, self.shapenum)]

    def load(self, ob):
        for f in OBFIELDS:
            setattr(self, f, getattr(ob, f))

    def save(self, ob):
        for f in OBFIELDS:
            setattr(ob, f, getattr(self, f))

    def find_free_pobj(self):
        for i, p in enumerate(self.pobjs):
            if p['type'] == P_NOTHING:
                self.pobjs[i] = dict(type=0, x=0, y=0, temp1=0, temp2=0, temp3=0, temp4=0)
                return self.pobjs[i]
        assert len(self.pobjs) < 16, 'pobj list full'
        self.pobjs.append(dict(type=0, x=0, y=0, temp1=0, temp2=0, temp3=0, temp4=0))
        return self.pobjs[-1]

    def border_flash(self, pob):
        pob['temp1'] += TICS
        if pob['temp1'] > 300:
            self.border = 3
            pob['type'] = P_NOTHING
        else:
            self.border = 14 if (self.inttime >> 6) & 1 else 3

    def null(self, d, b1):
        pass

    def dying(self, d, b1):
        self.obclass = DEADOBJ
        self.temp1 += TICS
        if self.temp1 > 40:
            self.temp1 -= 40
            self.shapenum += 1
            self.temp2 -= 1
            if self.temp2 == 1:
                self.think = DEADTHINK
        self.xspeed = 0
        self.gravity()
        self.move()

    def dead_obj(self, d, b1):
        self.temp1 += 1
        self.gravity()
        self.move()

    counts = {}                   # how often a rule was used (test statistics)

    def count(self, what):
        self.counts[what] = self.counts.get(what, 0) + 1

    def hurt_keen(self):
        """HurtKeen: on objlist[0] itself"""
        if self.ankhtime:
            return
        k = self.objlist[0]
        k.think = DEAD
        k.contact = C_NULL
        k.y += 8 * PG
        k.xspeed = k.yspeed = 0
        k.temp1 = 0
        k.shapenum = KEENISDEAD1

    def find_free(self):
        """FindFreeObj: first free slot after Keen's, or a new one at the end"""
        for i in range(1, len(self.objlist)):
            if self.objlist[i].obclass == NOTHING:
                self.objlist[i] = Obj()
                return self.objlist[i]
        assert len(self.objlist) < MAXOBJ, 'object list full'
        self.objlist.append(Obj())
        return self.objlist[-1]

    def gettile(self, x, y):
        return self.words[y * self.lv.width + x]

    def hitbox(self):
        xl, yl, xh, yh = HITBOX[self.shapenum] if HITBOX else (XL, YL, XH, YH)
        self.left = self.x + xl
        self.right = self.x + xh
        self.top = self.y + yl
        self.bottom = self.y + yh

    # ---------------------------------------------------------------- physics
    def accelerate_x(self, amount):
        for i in range(1, TICS + 1):
            self.xspeed += amount
            if self.xspeed > 120:
                self.xspeed = 120
            elif self.xspeed < -120:
                self.xspeed = -120
            if i != TICS:
                self.xmove = s16(self.xmove + self.xspeed)

    def gravity(self):
        for i in range(1, TICS + 1):
            self.yspeed += 3
            if self.yspeed > 200:
                self.yspeed = 200
            elif self.yspeed < -400:
                self.yspeed = -400
            if i != TICS:
                self.ymove = s16(self.ymove + self.yspeed)

    def move(self):
        self.xmove = s16(self.xmove + self.xspeed * TICS)
        self.ymove = s16(self.ymove + self.yspeed * TICS)
        return self.clip()

    def clip(self):
        result = 0
        lim = 15 * PG
        self.xmove = max(-lim, min(lim, self.xmove))
        self.ymove = max(-lim, min(lim, self.ymove))
        self.bottom += self.ymove
        self.top += self.ymove
        tl, tr = tile(self.left), tile(self.right)
        if self.ymove > 0:
            if tile(self.bottom) != tile(self.bottom - self.ymove):
                tb = tile(self.bottom)
                for x in range(tl, tr + 1):
                    if self.north(self.gettile(x, tb)):
                        self.yspeed = 0
                        extra = (self.bottom + 1) % TG
                        self.ymove -= extra
                        self.top -= extra
                        self.bottom -= extra
                        result = BLOCK_DOWN
                        break
        elif self.ymove < 0:
            if tile(self.top) != tile(self.top - self.ymove):
                tt = tile(self.top)
                for x in range(tl, tr + 1):
                    if self.south(self.gettile(x, tt)):
                        self.yspeed = 0
                        extra = TG - self.top % TG
                        self.ymove += extra
                        self.top += extra
                        self.bottom += extra
                        result = BLOCK_UP
                        break
        self.left += self.xmove
        self.right += self.xmove
        tt, tb = tile(self.top), tile(self.bottom)
        if self.xmove > 0:
            if tile(self.right) != tile(self.right - self.xmove):
                tr = tile(self.right)
                for y in range(tt, tb + 1):
                    if self.west(self.gettile(tr, y)):
                        self.xspeed = 0
                        extra = (self.right + 1) % TG
                        self.xmove -= extra
                        self.left -= extra
                        self.right -= extra
                        result |= BLOCK_RIGHT
                        break
        elif self.xmove < 0:
            if tile(self.left) != tile(self.left - self.xmove):
                tl = tile(self.left)
                for y in range(tt, tb + 1):
                    if self.east(self.gettile(tl, y)):
                        self.xspeed = 0
                        extra = TG - self.left % TG
                        self.xmove += extra
                        self.left += extra
                        self.right += extra
                        result |= BLOCK_LEFT
                        break
        return result

    def borders(self):
        if self.originxmin + 8 * PG > self.x:
            self.xspeed = self.xmove = 0
            self.x = self.originxmin + 8 * PG
        elif self.x > self.playerxmax:
            self.xspeed = self.xmove = 0
            self.x = self.playerxmax
        if self.y < self.originymin:
            self.yspeed = self.ymove = 0
            self.y = self.originymin
        elif self.y > self.playerymax:
            self.kill()

    # ---------------------------------------------------------------- thinks
    def jump_setup(self):
        self.temp3 = self.xspeed
        self.xspeed = 0
        self.temp2 = 0
        self.temp1 = 0
        self.baseshape = KEENJUMPR1 if self.lastdir >= 0 else KEENJUMPL1
        self.think = STARTJUMP

    def walk(self, d, b1):
        tl, tr, tb = tile(self.left), tile(self.right), tile(self.bottom) + 1
        floor = 1
        for x in range(tl, tr + 1) if not self.temp4 else ():
            v = self.north(self.gettile(x, tb))
            if v > 1:
                floor = v
        if b1:
            self.jump_setup()
        if floor < 3:
            if d in ('ne', 'e', 'se'):
                self.accelerate_x(2)
                if self.xspeed < 0:
                    d = None
            elif d in ('sw', 'w', 'nw'):
                self.accelerate_x(-2)
                if self.xspeed > 0:
                    d = None
        if floor == 1 and d is None:
            if self.xspeed > 0:
                self.accelerate_x(-3)
                if self.xspeed < 0:
                    self.xspeed = 0
            elif self.xspeed < 0:
                self.accelerate_x(3)
                if self.xspeed > 0:
                    self.xspeed = 0
        if floor == 3:
            if self.lastdir > 0:
                self.xspeed = 180
            elif self.lastdir < 0:
                self.xspeed = -180
        anim = (self.inttime >> 4) & 3 if floor < 3 else 0
        if self.xspeed == 0:
            self.shapenum = KEENWALKR1 if self.lastdir >= 0 else KEENWALKL1
        elif self.xspeed > 0:
            self.shapenum = KEENWALKR1 + anim
            self.lastdir = self.xspeed
        else:
            self.shapenum = KEENWALKL1 + anim
            self.lastdir = self.xspeed
        self.gravity()
        block = self.move()
        self.borders()
        if not block & BLOCK_DOWN and not self.temp4:
            self.think = JUMP
            return
        if b1:
            self.jump_setup()
        b2, p1, p2 = self.ctrl[2], self.ctrl2[1], self.ctrl2[2]
        if b2 and not p2:
            self.temp1 = 0
            self.temp2 = self.xspeed
            self.xspeed = 0
            if self.game.pogo:
                self.think = POGOGROUND      # BUG kept: baseshape not set
        if b1 and b2 and not p1 and not p2:
            self.shoot_setup()
        if self.temp4:
            self.temp4 -= 1

    def shoot_setup(self):
        self.think = SHOOT
        self.temp1 = self.temp2 = self.xmove = 0
        self.shapenum = KEENSHOOTR if self.lastdir > 0 else KEENSHOOTL

    def accelerate_y(self, mx, amount):
        for i in range(1, TICS + 1):
            self.yspeed += amount
            if self.yspeed > mx:
                self.yspeed = mx
            elif self.yspeed < -mx:
                self.yspeed = -mx
            if i != TICS:
                self.ymove = s16(self.ymove + self.yspeed)

    def friction1(self):
        if self.xspeed > 0:
            self.accelerate_x(-1)
            if self.xspeed < 0:
                self.xspeed = 0
        elif self.xspeed < 0:
            self.accelerate_x(1)
            if self.xspeed > 0:
                self.xspeed = 0

    def shoot(self, d, b1):
        self.temp1 += TICS
        if self.temp2 == 0 and self.temp1 > 1:
            if self.game.ammo:
                self.game.ammo -= 1
                self.spawn_shot(self.x, self.y)
            self.temp2 = 1
        if self.temp1 > 30 and not self.ctrl[1] and not self.ctrl[2]:
            self.think = WALK
        self.friction1()
        self.gravity()
        self.move()
        self.borders()

    def pogo_air(self, d, b1):
        if d in ('ne', 'e', 'se'):
            self.accelerate_x(1)
            if self.xspeed < 0:
                d = None
        elif d in ('sw', 'w', 'nw'):
            self.accelerate_x(-1)
            if self.xspeed > 0:
                d = None
        if b1 and self.yspeed < 0:
            self.accelerate_y(200, -1)
        if self.xspeed:
            self.lastdir = self.xspeed
        self.baseshape = KEENPOGOR1 if self.lastdir >= 0 else KEENPOGOL1
        self.shapenum = self.baseshape
        self.gravity()
        block = self.move()
        if block & BLOCK_DOWN:
            self.think = POGOGROUND
            self.temp1 = 0
            self.temp2 = self.xspeed
            self.xspeed = 0
        self.borders()
        b2, p1, p2 = self.ctrl[2], self.ctrl2[1], self.ctrl2[2]
        if b2 and not p2:
            self.think = JUMP
        if b1 and b2:
            self.shoot_setup()
        if self.temp4:
            self.temp4 -= 1

    def pogo_ground(self, d, b1):
        self.xmove = self.xspeed = 0
        self.shapenum = self.baseshape + 1
        self.temp1 += TICS
        if self.temp1 > 22:
            self.think = POGOAIR
            self.temp4 = 0
            self.yspeed -= 200
            self.xspeed = self.temp2
        b2, p2 = self.ctrl[2], self.ctrl2[2]
        if b2 and not p2:
            self.think = WALK
        if b1 and b2:
            self.shoot_setup()
        self.move()
        self.temp4 = 0

    # ---------------------------------------------------------------- shots
    def splash_shape(self, ob):
        ob.shapenum = SHOTSPLASHR if self.rnd() > 128 else SHOTSPLASHL

    def spawn_shot(self, x, y):
        ob = self.find_free()
        ob.obclass = SHOTOBJ
        ob.x = x
        ob.y = y + 9 * PG
        ob.think = SHOT
        ob.yspeed = 0
        ob.contact = C_SHOT
        ob.shapenum = KEENSHOT
        if self.lastdir >= 0:
            ob.xspeed = 400
            wall = self.east(self.gettile(tile(x) + 1, tile(y) + 1))
        else:
            ob.xspeed = -400
            wall = self.west(self.gettile(tile(x), tile(y) + 1))
        if wall:
            ob.obclass = SPLASHOBJ
            ob.think = SPLASH
            ob.temp1 = 0
            self.splash_shape(ob)

    def shot_splash(self, d, b1):
        self.obclass = DEADOBJ
        self.temp1 += TICS
        if self.temp1 > 20:
            self.obclass = NOTHING

    def shot_think(self, d, b1):
        if self.move():
            self.obclass = SPLASHOBJ
            self.think = SPLASH
            self.temp1 = 0
            self.splash_shape(self)

    # ---------------------------------------------------------------- KEEN3ACT.C
    def spawn_actor(self, v, x, y):
        if v in (14, 15):
            self.find_free_pobj().update(type=P_TURE if v == 14 else P_TURS, x=x * TG, y=y * TG)
            return
        if v == 16:                   # SpawnArm
            self.find_free_pobj().update(type=P_ARM, x=x, y=y, temp2=0, temp1=1, temp3=15)
            return
        if v in (17, 18):             # SpawnFoot
            d = -1 if v == 17 else 1
            self.find_free_pobj().update(type=P_FOOT, x=x, y=y, temp3=d, temp1=d, idle=False)
            return
        ob = self.find_free()
        ob.x, ob.y = x * TG, y * TG
        kx = self.objlist[0].x
        if v in (1, 11):
            ob.obclass, ob.think, ob.contact, ob.health = GRUNTOBJ, GWALK, C_GRUNT, 1
            ob.xspeed = -90 if ob.x > kx else 90
            ob.shapenum = GRUNTSTAND1
        elif v == 2:
            ob.obclass, ob.think, ob.contact = YOUTHOBJ, YWALK, C_YOUTH
            ob.xspeed = -250 if ob.x > kx else 250
            ob.shapenum = YOUTHLEFT1
        elif v == 3:
            ob.obclass, ob.think, ob.contact, ob.health = WOMANOBJ, WWALK, C_WOMAN, 5
            ob.xspeed = -50 if ob.x > kx else 50
            ob.shapenum = WOMANL1
        elif v == 4:
            ob.obclass, ob.think, ob.contact, ob.health = MEEPOBJ, MWALK, C_MEEP, 1
            ob.y += 8 * PG
            ob.xspeed = -65 if ob.x > kx else 65
            ob.shapenum = MEEPL1
        elif v == 5:
            ob.obclass, ob.think, ob.contact, ob.health = NINJAOBJ, NSTAND, C_NINJA, 3
            ob.xspeed = -1 if ob.x > kx else 1
            ob.shapenum = NINJAL1
        elif v == 6:
            ob.obclass, ob.think, ob.contact, ob.health = FOOBOBJ, FWALK, C_FOOB, 1
            ob.xspeed = -50 if ob.x > kx else 50
            ob.shapenum = FOOBL1
        elif v == 12:
            ob.obclass, ob.think, ob.contact, ob.shapenum = SPARKOBJ, SPARKT, C_SPARK, SPARK1
        elif v == 13:
            ob.obclass, ob.think, ob.contact, ob.shapenum = HEARTOBJ, HEARTT, C_HEART, SPARK1
        elif v == 9:
            ob.obclass, ob.think, ob.contact = PLATFORMOBJ, PMOVE, C_NULL
            ob.y -= 4 * PG
            ob.xspeed = 75
            ob.shapenum = PLATFORM1
        elif v == 10:
            ob.obclass, ob.think, ob.contact = PLATFORMOBJ, PMOVE, C_NULL
            ob.yspeed = 75
            ob.shapenum = PLATFORM1
        elif v in (7, 8):
            ob.obclass, ob.think, ob.contact = (BALLOBJ, BALLT, C_NULL) if v == 7 else (JACKOBJ, JACKT, C_NULL)
            ob.xspeed = -400 if ob.x > kx else 400
            ob.yspeed = -400 if ob.y > self.objlist[0].y else 400
            ob.shapenum = BALL if v == 7 else JACK1

    def jack(self, d, b1):
        self.shapenum = ((self.inttime >> 3) & 3) + JACK1
        self.ball(d, b1)

    def ball(self, d, b1):
        block = self.move()
        if block & BLOCK_RIGHT:
            self.xspeed = -400
        if block & BLOCK_LEFT:
            self.xspeed = 400
        if block & BLOCK_DOWN:
            self.yspeed = -400
        if block & BLOCK_UP:
            self.yspeed = 400

    def turret_think(self, pob):
        pob['temp1'] += TICS
        if pob['temp1'] < 400:
            return
        pob['temp1'] -= 400
        ob = self.find_free()
        self.count('turret%d' % pob['type'])
        ob.obclass, ob.think, ob.contact = ENEMYSHOTOBJ, SHOT, C_NULL
        if pob['type'] == P_TURE:
            ob.shapenum, ob.xspeed = TANKSHOT, 400
            ob.x, ob.y = pob['x'], pob['y'] + 3 * PG
        else:
            ob.shapenum, ob.yspeed = VTANKSHOT, 400
            ob.x, ob.y = pob['x'] + 4 * PG, pob['y']

    def grunt_walk(self, d, b1):
        self.shapenum = (GRUNTRIGHT1 if self.xspeed > 0 else GRUNTLEFT1) + ((self.inttime >> 4) & 3)
        if self.rnd() < TICS * 2:
            self.yspeed = -self.rndg(300)
            self.think = GJUMP
        elif self.rnd() < TICS * 2:
            self.xspeed = {-90: -120, -120: -90, 90: 120, 120: 90}.get(self.xspeed, self.xspeed)
        self.gravity()
        block = self.move()
        if block & BLOCK_RIGHT:
            self.xspeed = -90
        if block & BLOCK_LEFT:
            self.xspeed = 90
        if not block & BLOCK_DOWN:
            self.think = GJUMP

    def grunt_jump(self, d, b1):
        self.shapenum = GRUNTJUMPL if self.xspeed > 0 else GRUNTJUMPL + 1
        self.gravity()
        block = self.move()
        if block & BLOCK_DOWN:
            self.think = GSTAND
            self.temp1 = 0
        if block & BLOCK_RIGHT:
            self.xspeed = -90
        if block & BLOCK_LEFT:
            self.xspeed = 90

    def grunt_stand(self, d, b1):
        self.xspeed = 0
        self.shapenum = ((self.inttime >> 5) & 3) + GRUNTSTAND1
        self.temp1 += TICS
        if self.temp1 >= 80:
            self.xspeed = -90 if self.x > self.objlist[0].x else 90
            self.think = GWALK
        self.gravity()
        self.move()

    def youth_walk(self, d, b1):
        self.shapenum = (YOUTHLEFT1 + 4 if self.xspeed > 0 else YOUTHLEFT1) + ((self.inttime >> 4) & 3)
        if self.rnd() < TICS * 3:
            self.yspeed = -self.rndg(400)
            self.think = YJUMP
        self.gravity()
        block = self.move()
        if not block & BLOCK_DOWN:
            self.think = YJUMP
        if block & BLOCK_RIGHT:
            self.xspeed = -250
        if block & BLOCK_LEFT:
            self.xspeed = 250

    def youth_jump(self, d, b1):
        self.shapenum = YOUTHLEFT1 + 7 if self.xspeed > 0 else YOUTHLEFT1 + 3
        self.gravity()
        block = self.move()
        if block & BLOCK_DOWN:
            self.think = YWALK
        if block & BLOCK_RIGHT:
            self.xspeed = -250
        if block & BLOCK_LEFT:
            self.xspeed = 250

    # ---- WomanWalk, WomanShoot, SpawnWomanShot, WomanShotThink
    def woman_walk(self, d, b1):
        self.shapenum = (WOMANR1 if self.xspeed > 0 else WOMANL1) + ((self.inttime >> 4) & 1)
        if self.rnd() < TICS:
            self.temp3 = -self.xspeed
            self.temp1 = self.temp2 = self.xspeed = 0
            self.think = WSHOOT
        self.gravity()
        block = self.move()
        if not block & BLOCK_DOWN:
            self.xspeed = -self.xspeed
            self.x += self.xspeed * 2
            self.count('woman edge')
        if block & BLOCK_RIGHT:
            self.xspeed = -50
        if block & BLOCK_LEFT:
            self.xspeed = 50

    def woman_shoot(self, d, b1):
        self.shapenum = WOMANBL if self.temp3 < 0 else WOMANBR
        self.temp1 += TICS
        if self.temp1 < 30:
            return
        if self.temp2 == 0:
            self.temp2 = 1
            self.spawn_woman_shot(self.x, self.y - PG, -150 if self.temp3 < 0 else 150)
        if self.temp1 > 50:
            self.xspeed = self.temp3
            self.think = WWALK

    def spawn_woman_shot(self, x, y, xspeed):
        ob = self.find_free()
        self.count('woman shot')
        ob.obclass, ob.x, ob.y = ENEMYSHOTOBJ, x, y + 13 * PG
        ob.think, ob.xspeed, ob.contact = WSHOT, xspeed, C_WSHOT
        if xspeed >= 0:
            ob.shapenum = ob.temp1 = WOMANFIRER1
            wall = self.east(self.gettile(tile(x) + 1, tile(y) + 1))
        else:
            ob.shapenum = ob.temp1 = WOMANFIREL1
            wall = self.west(self.gettile(tile(x), tile(y) + 1))
        if wall:
            self.count('woman shot in wall')
            ob.obclass, ob.think, ob.temp1 = SPLASHOBJ, SPLASH, 0
            self.splash_shape(ob)

    def woman_shot(self, d, b1):
        self.shapenum = self.temp1 + ((self.inttime >> 3) & 1)
        self.shot_think(d, b1)

    # ---- MeepWalk, MeepSing, MeepWaveThink
    def meep_walk(self, d, b1):
        self.shapenum = (MEEPR1 if self.xspeed > 0 else MEEPL1) + ((self.inttime >> 4) & 1)
        if self.rnd() < TICS:
            self.temp3 = self.xspeed
            self.temp1 = self.temp2 = self.xspeed = 0
            self.think = MSING
        self.gravity()
        block = self.move()
        if not block & BLOCK_DOWN:
            self.temp3 = self.xspeed
            self.temp1 = self.temp2 = self.xspeed = 0
            self.think = MSING
            self.count('meep edge')
        if block & BLOCK_RIGHT:
            self.xspeed = -65
        if block & BLOCK_LEFT:
            self.xspeed = 65

    def meep_sing(self, d, b1):
        self.shapenum = MEEPSINGL if self.temp3 < 0 else MEEPSINGR
        self.temp1 += TICS
        if self.temp1 >= 60:
            if self.temp2 == 0:
                self.temp2 = 1
                self.count('meep wave')
                ob = self.find_free()
                if self.temp3 < 0:
                    ob.x, ob.xspeed = self.x, -200
                    ob.shapenum = ob.temp1 = MEEPWAVEL1
                else:
                    ob.x, ob.xspeed = self.x + TG, 200
                    ob.shapenum = ob.temp1 = MEEPWAVER1
                ob.y = self.y + 4 * PG
                ob.think, ob.contact, ob.obclass = MWAVE, C_NULL, MEEPWAVEOBJ
            if self.temp1 > 80:
                self.xspeed = self.temp3
                self.think = MWALK

    def meep_wave(self, d, b1):
        self.shapenum = self.temp1 + ((self.inttime >> 3) & 1)
        self.xmove = self.xspeed * TICS                 # not clipped

    # ---- NinjaStand, NinjaJump
    def ninja_stand(self, d, b1):
        k = self.objlist[0]
        self.xspeed, self.shapenum = (250, NINJAR1) if self.x < k.x else (-250, NINJAL1)
        self.shapenum += (self.inttime >> 5) & 1
        if abs(k.y - self.y) > 5 * TG:
            return
        if self.rnd() < TICS * 3:
            self.yspeed = -self.rndg(350)
            self.think = NJUMP
            self.count('ninja jump')

    def ninja_jump(self, d, b1):
        self.shapenum = NINJAJUMPR if self.xspeed > 0 else NINJAJUMPL
        self.gravity()
        if self.move() & BLOCK_DOWN:
            self.think = NSTAND

    # ---- FoobWalk, FoobRun, FoobYell
    def foob_walk(self, d, b1):
        self.shapenum = (FOOBR1 if self.xspeed > 0 else FOOBL1) + ((self.inttime >> 5) & 1)
        tx, ty = tile(self.x), tile(self.y)
        if tx > self.ox and ty > self.oy and self.ox + 19 > tx:
            if (self.rnd() < TICS * 2) & (self.oy + 12 > ty):
                self.temp1 = 0
                self.think = FYELL
                self.count('foob yell')
        self.gravity()
        block = self.move()
        if block & BLOCK_RIGHT:
            self.xspeed = -50
        if block & BLOCK_LEFT:
            self.xspeed = 50

    def foob_run(self, d, b1):
        self.shapenum = (FOOBR1 if self.xspeed > 0 else FOOBL1) + ((self.inttime >> 3) & 1)
        self.gravity()
        block = self.move()
        if block & BLOCK_LEFT:
            self.xspeed = -1
            self.count('foob wall')
        elif block & BLOCK_RIGHT:
            self.xspeed = 1
            self.count('foob wall')

    def foob_yell(self, d, b1):
        self.shapenum = ((self.inttime & 0xFFFF) // 10 & 1) + FOOBYELL1
        self.temp1 += TICS
        if self.temp1 > 24:
            self.xspeed = 250 if self.x > self.objlist[0].x else -250
            self.think = FRUN

    # ---- the Mangling Machine
    krq = 0

    def zap(self):                    # test key K: a shot right here
        if self.krq:
            ob = self.find_free()
            self.krq = 0
            self.ankhtime = self.ankhtime & 255 | 512
            ob.obclass, ob.x, ob.y, ob.think, ob.contact, ob.shapenum = SHOTOBJ, self.x, self.y, SHOT, C_SHOT, KEENSHOT

    def spark(self, d, b1):
        self.zap()
        self.shapenum = ((self.inttime >> 3) & 3) + SPARK1

    def heart(self, d, b1):
        if self.sparksgone == 6:
            self.zap()
        self.shapenum = ((self.inttime & 0xFFFF) // 24 & 1) + HEART1

    def explode_tile(self, x, y):
        ob = self.find_free()
        ob.think, ob.obclass, ob.contact = SPLASH, DEADOBJ, C_NULL
        ob.x, ob.y = x * TG, y * TG
        self.splash_shape(ob)
        self.settile(x, y, 169)
        self.count('explode')

    def destroy_arms(self, p):
        p['temp1'] += TICS
        if p['temp1'] >= 30:
            p['temp1'] -= 30
            p['y'] += 1
            if p['y'] == 19:
                p['type'] = P_NOTHING
                return
            for x in (5, 6, 7, 17, 18, 19):
                if self.gettile(x, p['y']) != 169:
                    self.explode_tile(x, p['y'])

    def destroy_machine(self, p):
        p['temp1'] += TICS
        if p['temp1'] < 20:
            return
        p['temp1'] -= 20
        p['y'] += 1
        if p['y'] == 24:
            self.done = 1
            p['type'] = P_NOTHING
        elif p['y'] < 19:
            for x in range(8, 17):
                if self.gettile(x, p['y']) != 169:
                    self.explode_tile(x, p['y'])

    def arm_think(self, p):
        x, y = p['x'], p['y']
        p['temp2'] += TICS
        if p['temp2'] < p['temp3']:
            return
        p['temp2'] -= p['temp3']
        for dx, dy in ((0, 0), (-1, 0), (-1, 1), (-1, 2), (1, 0), (1, 1), (1, 2)):
            self.settile(x + dx, y + dy, 169)
        if p['temp1'] == -1:
            if self.gettile(x, y - 1) != 597:
                p['temp1'], p['temp3'] = 1, 15
                self.count('arm top')
            else:
                y -= 1
        elif self.gettile(x, y + 3) == 471:
            p['temp1'], p['temp3'] = -1, 40
            self.count('arm bottom')
        else:
            self.settile(x, y, 597)
            y += 1
        p['y'] = y
        for dx, dy, t in ((0, 0, 597), (-1, 0, 618), (-1, 1, 620), (-1, 2, 619),
                          (1, 0, 618), (1, 1, 620), (1, 2, 619)):
            self.settile(x + dx, y + dy, t)

    def foot_think(self, p):
        p['temp2'] += TICS
        if p['idle']:                 # FootIdle
            if p['temp2'] > 200:
                p['temp2'], p['idle'] = 0, False
            return
        if p['temp2'] < 35:
            return
        p['temp2'] -= 35
        x, y, d = p['x'], p['y'], p['temp3']
        for k in range(4):
            self.settile(x + k * d, y, 169)
        if p['temp1'] == -1:
            if self.gettile(x, y - 1) != 597:
                p['temp1'] = 1
                self.count('foot top')
            else:
                y -= 1
        elif self.gettile(x, y + 1) == 430:
            p['temp1'], p['idle'], p['temp2'] = -1, True, 0
            self.count('foot slam')
        else:
            self.settile(x, y, 597)
            y += 1
        p['y'] = y
        for k, t in enumerate((622, 623, 623, 621) if d == -1 else (621, 623, 623, 622)):
            self.settile(x + k * d, y, t)

    def platform_move(self, d, b1):
        self.shapenum = ((self.inttime >> 5) & 1) + PLATFORM1
        block = self.move()
        if block & BLOCK_LEFT:
            self.temp2 = 75
            self.temp1 = self.temp3 = self.xspeed = 0
            self.think = PTURN
        elif block & BLOCK_RIGHT:
            self.temp2 = -75
            self.temp1 = self.temp3 = self.xspeed = 0
            self.think = PTURN
        if block & BLOCK_UP:
            self.temp3 = 75
            self.temp1 = self.temp2 = self.yspeed = 0
            self.think = PTURN
            self.count('platform top')
        elif block & BLOCK_DOWN:
            self.count('platform bottom')
            self.yspeed = -75

    def platform_turn(self, d, b1):
        self.temp1 += TICS
        if self.temp1 > 75:
            self.xspeed = self.temp2
            self.yspeed = self.temp3
            self.think = PMOVE

    def frozen(self, d, b1):
        self.shapenum = ((self.inttime >> 5) & 1) + KEENSICLE1
        self.temp1 -= TICS
        if self.temp1 < 0:
            self.shapenum = KEENMELT
            if self.temp1 < -40:
                self.think = WALK
        if self.xspeed > 0:
            self.accelerate_x(-3)
            self.xspeed = max(self.xspeed, 0)
        elif self.xspeed < 0:
            self.accelerate_x(3)
            self.xspeed = min(self.xspeed, 0)
        self.gravity()
        self.move()
        self.borders()

    def ride(self, ob, plat):
        """RideObj"""
        self.rides = getattr(self, 'rides', 0) + 1
        self.count('ride%d' % plat.obclass)
        self.load(ob)
        xinto = plat.right - self.left + 1 if plat.x < self.x else self.right - plat.left + 1
        if plat.y < self.y:
            dymove = plat.ymove - self.ymove + 2
            yinto = plat.bottom - self.top + 1
        else:
            dymove = self.ymove - plat.ymove + 2
            yinto = self.bottom - plat.top + 1
        self.xmove = self.ymove = 0
        if dymove >= yinto:
            if plat.y > self.y:
                self.xmove = plat.xmove
                self.ymove = -yinto - PG // 2
                if self.think == JUMP:
                    self.think = WALK
                elif self.think == POGOAIR:
                    self.think = POGOGROUND
                    self.temp1 = 0
                    self.temp2 = self.xspeed
                    self.xspeed = 0
                self.temp4 = 1
                self.yspeed = plat.yspeed
                if self.yspeed < 0:
                    self.yspeed = -(-self.yspeed // 2)
            else:
                self.ymove = yinto
                self.yspeed = max(self.yspeed, plat.yspeed)
        elif plat.x > self.x:
            self.xmove = -xinto
            self.xspeed = min(self.xspeed, plat.xspeed)
        else:
            self.xmove = xinto
            self.xspeed = max(self.xspeed, plat.xspeed)
        self.clip()
        self.x += self.xmove
        self.y += self.ymove
        self.hitbox()
        self.save(ob)
        if self.think not in (DEAD, EXIT):
            self.scroll()

    def keen_contact(self, ob, hit):
        if hit.obclass in (BALLOBJ, PLATFORMOBJ):
            self.ride(ob, hit)
        elif hit.obclass == YOUTHOBJ:
            if ob.think != FROZEN and not self.ankhtime:
                ob.think = FROZEN
                ob.xspeed, ob.yspeed, ob.temp1 = hit.xspeed, hit.yspeed, 400
        elif hit.obclass in (GRUNTOBJ, NINJAOBJ, JACKOBJ, ENEMYSHOTOBJ, MEEPWAVEOBJ):
            self.hurt_keen()

    def contact_fn(self, ob, hit):
        if ob.contact == C_KEEN:
            self.keen_contact(ob, hit)
            return
        if ob.contact in (C_GRUNT, C_YOUTH):
            if hit.obclass == SHOTOBJ or hit.obclass == ENEMYSHOTOBJ and ob.contact == C_GRUNT:
                ob.temp1, ob.temp2 = 0, 2
                self.count('killed%d by %d' % (ob.obclass, hit.obclass))
                ob.shapenum = GRUNTDIE1 if ob.contact == C_GRUNT else YOUTHLEFT1 + 8
                ob.contact, ob.think = C_NULL, DYING
            return
        if ob.contact in (C_WOMAN, C_MEEP, C_NINJA):
            if hit.obclass != SHOTOBJ:
                return
            left = ob.health = ob.health - 1
            if left + (ob.contact == C_NINJA):          # (health-- there, --health here)
                self.count('hit%d' % ob.obclass)
                return
            self.count('killed%d by %d' % (ob.obclass, hit.obclass))
            ob.temp1, ob.temp2 = 0, 2
            ob.shapenum = {C_WOMAN: WOMANDIE1, C_MEEP: MEEPDIE1, C_NINJA: NINJADIE1}[ob.contact]
            ob.contact, ob.think = C_NULL, DYING
            return
        if ob.contact == C_FOOB:
            if hit.obclass in (KEENOBJ, SHOTOBJ, ENEMYSHOTOBJ):
                self.count('killed%d by %d' % (ob.obclass, hit.obclass))
                ob.temp1, ob.temp2 = 0, 3
                ob.shapenum = FOOBDIE1
                ob.contact, ob.think = C_NULL, DYING
            return
        if ob.contact in (C_SPARK, C_HEART):
            if hit.obclass != SHOTOBJ:
                return
            self.count('spark shot' if ob.contact == C_SPARK else 'heart shot')
            ob.obclass = NOTHING
            self.find_free_pobj().update(type=P_FLASH)
            self.give_points(1000)
            if ob.contact == C_SPARK:
                self.sparksgone += 1
                if self.sparksgone == 6:
                    for p in self.pobjs:
                        if p['type'] == P_ARM:
                            p['type'] = P_NOTHING
                    self.find_free_pobj().update(type=P_DARMS, y=6)
            else:
                for p in self.pobjs:
                    if p['type'] == P_FOOT:
                        p['type'] = P_NOTHING
                self.find_free_pobj().update(type=P_DMACH, y=2)
                del self.objlist[1:]
            return
        if ob.contact in (C_SHOT, C_WSHOT):
            if ob.contact == C_WSHOT:
                if hit.obclass in (WOMANOBJ, DEADOBJ):
                    return
                self.count('woman shot hits %d' % hit.obclass)
            elif hit.obclass in (KEENOBJ, DEADOBJ):
                return
            ob.think = SPLASH
            ob.contact = C_NULL
            ob.temp1 = 0
            self.splash_shape(ob)

    def remove_inactive(self):
        """RemoveInactive (v1.31 branch): True if the object is skipped"""
        W, H = self.lv.width, self.lv.height
        tx, ty = tile(self.x), tile(self.y)
        if self.y < 0:
            self.y = 0
        if self.x > (W - 2) * TG or self.x < 0 or self.y > H * TG:
            self.obclass = NOTHING
            return True
        if self.ox - 8 > tx or self.oy - 8 > ty or self.ox + 28 < tx or self.oy + 18 < ty:
            if self.obclass < VOLATILEOBJ:
                self.active = False
            else:
                self.obclass = NOTHING
            return True
        return False

    def startjump(self, d, b1):
        self.shapenum = self.baseshape + self.temp1 // 6
        if b1:
            self.temp2 += TICS * 6
        elif self.temp1 < 12:
            self.temp1 = 24 - self.temp1
        if d in ('ne', 'e', 'se'):
            self.temp3 = min(self.temp3 + TICS * 2, 120)
        elif d in ('sw', 'w', 'nw'):
            self.temp3 = max(self.temp3 - TICS * 2, -120)
        self.xspeed = 0
        self.temp1 += TICS
        if self.temp1 >= 36:
            self.think = JUMP
            self.yspeed -= self.temp2
            self.xspeed = self.temp3
        self.gravity()
        self.move()
        self.borders()
        if b1 and self.ctrl[2]:
            self.shoot_setup()

    def jump(self, d, b1):
        if d in ('ne', 'e', 'se'):
            self.accelerate_x(2)
            if self.xspeed < 0:
                d = None
        elif d in ('sw', 'w', 'nw'):
            self.accelerate_x(-2)
            if self.xspeed > 0:
                d = None
        if d is None:
            if self.xspeed > 0:
                self.accelerate_x(-1)
                if self.xspeed < 0:
                    self.xspeed = 0
            elif self.xspeed < 0:
                self.accelerate_x(1)
                if self.xspeed > 0:
                    self.xspeed = 0
        self.shapenum = KEENJUMPR6 if self.lastdir > 0 else KEENJUMPL6
        if self.xspeed:
            self.lastdir = self.xspeed
        self.gravity()
        block = self.move()
        if block & BLOCK_DOWN:
            self.think = WALK
            return
        self.borders()
        b2, p1, p2 = self.ctrl[2], self.ctrl2[1], self.ctrl2[2]
        if b2 and not p2 and self.game.pogo:
            self.think = POGOAIR
        if b1 and b2 and not p1 and not p2:
            self.shoot_setup()

    def scroll(self):
        x, y = self.x, self.y
        if self.xmove > 0 and x - self.originx > 11 * TG:
            self.originx = min(self.originx + self.xmove, self.originxmax)
        elif self.xmove < 0 and x - self.originx < 9 * TG:
            self.originx = max(self.originx + self.xmove, self.originxmin)
        if self.ymove > 0 and y - self.originy > 7 * TG:
            self.originy = min(self.originy + self.ymove, self.originymax)
        elif self.ymove < 0 and y - self.originy < 3 * TG:
            self.originy = max(self.originy + self.ymove, self.originymin)

    # ---------------------------------------------------------------- M3
    def rnd(self):
        self.rndindex = (self.rndindex + 1) & 255
        return RNDTABLE[self.rndindex]

    def settile(self, x, y, t):
        self.words[y * self.lv.width + x] = t

    def give_points(self, n):
        g = self.game
        g.score += n
        if g.score - g.lastextra >= EXTRASCORE:
            g.lastextra = (g.score // EXTRASCORE) * EXTRASCORE
            g.lives += 1

    def kill(self):
        """KillKeen on obon. Its copy/paste error zeroes objlist[0].yspeed,
        which the write-back after the think overwrites: yspeed is kept."""
        self.think = DEAD
        self.contact = C_NULL
        self.y += 8 * PG
        self.xspeed = 0
        self.temp1 = 0
        self.shapenum = KEENISDEAD1

    def hurt(self):
        """HurtKeen from PlayerCheckTiles (obon is Keen, written back after)"""
        if self.ankhtime:
            return
        self.kill()
        self.yspeed = 0

    def dead_think(self, d, b1):
        self.temp1 += TICS
        if self.temp1 >= 200:
            self.temp1 = -999
            self.xspeed = self.rnd() - 128
            self.yspeed = -400
        self.shapenum = ((self.inttime >> 4) & 1) + KEENISDEAD1
        self.xmove = s16(self.xspeed * TICS)
        self.ymove = s16(self.yspeed * TICS)
        if self.bottom < self.originy:
            self.gone = True

    def exit_think(self, d, b1):
        tx, ty = self.temp1, self.temp2
        self.xmove = TICS * 60
        self.shapenum = ((self.inttime >> 4) & 3) + KEENWALKR1
        self.lastdir = self.xspeed
        self.placed += [(0, 257, tx * TG, ty * TG), (0, 257, tx * TG, (ty + 1) * TG),
                        (0, 246, (tx + 1) * TG, ty * TG), (0, 246, (tx + 1) * TG, (ty + 1) * TG)]
        if tx * TG <= self.x:
            self.done = True

    def open_door(self, x, y):
        t1 = self.intile(self.gettile(x, y))
        t2 = self.intile(self.gettile(x, y - 1))
        ty = y - 1 if t2 == t1 else y
        pob = self.find_free_pobj()
        pob.update(type=P_DOOR, x=x * TG, y=ty * TG, temp1=0, temp2=self.gettile(x, ty + 3),
                   temp3=self.gettile(x, ty + 2), temp4=self.gettile(x, ty))
        self.game.keys[t1 - 2] = False
        t = self.gettile(x - 1, ty)
        self.settile(x, ty, t)
        self.settile(x, ty + 1, t)

    def door_think(self, pob):
        pob['temp1'] += TICS
        y = pob['temp1'] // 5
        if y > 32:
            y = 32
            pob['type'] = P_NOTHING
        self.placed += [(1, pob['temp4'], pob['x'], pob['y'] + y * PG),
                        (1, pob['temp4'] + 1, pob['x'], pob['y'] + y * PG + TG),
                        (1, pob['temp3'], pob['x'], pob['y'] + 2 * TG),
                        (1, pob['temp2'], pob['x'], pob['y'] + 3 * TG)]

    def check_tiles(self):
        if self.think == DEAD:
            return
        g = self.game
        for x in range(tile(self.left), tile(self.right) + 1):
            for y in range(tile(self.top), tile(self.bottom) + 1):
                t = self.gettile(x, y)
                tt = self.intile(t)
                if not tt:
                    continue
                if tt == 1:
                    self.hurt()
                elif 2 <= tt <= 5:
                    if g.keys[tt - 2]:
                        self.open_door(x, y)
                    elif self.xmove > 0:
                        self.x &= ~(TG - 1)
                    else:
                        self.x = (self.x + TG) & ~(TG - 1)
                elif 6 <= tt <= 10:
                    self.give_points(ITEM_SCORES[tt - 6])
                    self.settile(x, y, t // 13 * 13)
                elif tt in (15, 16):
                    if tt == 15:
                        g.ammo += 5
                    else:
                        g.pogo = True
                    self.settile(x, y, t // 13 * 13)
                elif tt == 17:
                    if self.think == WALK:
                        self.think = EXIT
                        self.contact = C_NULL
                        self.temp1, self.temp2 = x + 2, y
                elif 18 <= tt <= 21:
                    g.keys[tt - 18] = True
                    self.settile(x, y, t // 13 * 13)
                elif tt in (27, 28):
                    if tt == 28:
                        g.ammo += 1
                    else:
                        self.ankhtime += 1400
                    self.settile(x, y, t // 13 * 13)

    def step(self, d, b1, b2=0):
        """One logic update (PlayLoop). d: None or 'n','ne','e','se','s','sw','w','nw'."""
        self.inttime += TICS
        self.placed = []
        self.ctrl = (d, b1, b2)
        thinks = (self.walk, self.startjump, self.jump, self.dead_think, self.exit_think, self.shoot,
                  self.pogo_air, self.pogo_ground, self.shot_think, self.shot_splash,
                  self.dying, self.dead_obj, self.null, self.grunt_walk, self.grunt_jump, self.grunt_stand,
                  self.youth_walk, self.youth_jump, self.platform_move, self.platform_turn, self.frozen,
                  self.ball, self.jack, self.woman_walk, self.woman_shoot, self.woman_shot, self.meep_walk,
                  self.meep_sing, self.meep_wave, self.ninja_stand, self.ninja_jump, self.foob_walk,
                  self.foob_run, self.foob_yell, self.spark, self.heart)
        i = 0
        while i < len(self.objlist):              # objects spawned now run now
            ob = self.objlist[i]
            if ob.obclass != NOTHING:
                self.load(ob)
                if self.active:
                    if i == 0 or self.obclass == PLATFORMOBJ or not self.remove_inactive():
                        self.hitbox()
                        self.xmove = self.ymove = 0
                        thinks[self.think](d, b1)
                        self.x += self.xmove
                        self.y += self.ymove
                        self.hitbox()
                else:
                    tx, ty = tile(self.x), tile(self.y)
                    if self.ox - 2 < tx and self.oy - 2 < ty and self.ox + 23 > tx and self.oy + 12 > ty:
                        self.active = True
                        self.hitbox()
                        self.xmove = self.ymove = 0
                        thinks[self.think](d, b1)
                        self.x += self.xmove
                        self.y += self.ymove
                        self.hitbox()
                self.save(ob)
            i += 1
        self.load(self.objlist[0])
        if self.think not in (DEAD, EXIT):
            self.scroll()
        self.save(self.objlist[0])
        i = 0
        while i < len(self.objlist):          # (the heart shot: numobj = 1)
            ob = self.objlist[i]
            i += 1
            if ob.obclass != NOTHING and ob.active:
                j = i - 1
                while j + 1 < len(self.objlist):
                    j += 1
                    ob2 = self.objlist[j]
                    if ob2.obclass != NOTHING and ob2.active and self.collide(ob, ob2):
                        self.contact_fn(ob, ob2)
                        self.contact_fn(ob2, ob)
        self.ox, self.oy = tile(self.originx), tile(self.originy)
        self.draws = [(ob.x, ob.y, ob.shapenum) for ob in reversed(self.objlist)
                      if ob.obclass != NOTHING and ob.active]
        if self.ankhtime:             # the halo, over Keen
            k = self.objlist[0]
            pos = k.x - 8 * PG, k.y - 8 * PG
            if self.ankhtime > 250:
                self.draws.append(pos + (GODHALO + ((self.inttime >> 4) & 1),))
            elif (self.inttime >> 4) & 1:
                self.draws.append(pos + (GODHALO + ((self.inttime >> 5) & 1),))
            self.ankhtime = max(self.ankhtime - TICS, 0)
        self.load(self.objlist[0])
        self.draw = (self.x, self.y, self.shapenum)
        self.check_tiles()
        self.save(self.objlist[0])
        for pob in self.pobjs:
            if self.krq and pob['type'] >= P_ARM:       # test key K: all the sparks wake
                for ob in self.objlist[1:]:
                    if ob.think == SPARKT:
                        ob.active = True
            if pob['type'] == P_DOOR:
                self.door_think(pob)
            elif pob['type'] == P_FLASH:
                self.border_flash(pob)
            elif pob['type'] in (P_TURE, P_TURS):
                self.turret_think(pob)
            elif pob['type'] == P_ARM:
                self.arm_think(pob)
            elif pob['type'] == P_FOOT:
                self.foot_think(pob)
            elif pob['type'] == P_DARMS:
                self.destroy_arms(pob)
            elif pob['type'] == P_DMACH:
                self.destroy_machine(pob)
        self.ctrl2 = self.ctrl
        if self.gone:                 # flew off: restart the level
            self.game.lives -= 1
        if self.gone or self.done:
            self.game.keys = [False] * 4

    @staticmethod
    def collide(a, b):
        if not a.left or not b.left:
            return False
        return not (a.right < b.left or a.bottom < b.top or a.left > b.right or a.top > b.bottom)

    def frame_tile(self, t):
        if t >= len(self.anim):
            return 0
        return self.anim[t][(self.inttime >> 4) & 3]

    def compose(self, tiles, sprites):
        """The 320 x 200 view the original would show after this update."""
        W = self.lv.width
        ox, oy = self.originx >> 8, self.originy >> 8
        gx, gy = ox & ~15, oy & ~15                 # tile grid origin (pixels)
        bw, bh = 21 * 16, 14 * 16
        buf = bytearray(bw * bh)
        tx0, ty0 = gx >> 4, gy >> 4

        def put_tile(t, px, py):
            img = tiles[t]
            for yy in range(16):
                Y = py + yy
                if 0 <= Y < bh and 0 <= px and px + 16 <= bw:
                    buf[Y * bw + px:Y * bw + px + 16] = img[yy * 16:yy * 16 + 16]

        for r in range(14):
            for c in range(21):
                put_tile(self.frame_tile(self.words[(ty0 + r) * W + tx0 + c]), c * 16, r * 16)
        rects = []
        draws = [] if self.gone else self.draws
        for x, y, shp in draws:
            # the port's clipping (sprite_clip): cut at the buffer's four edges
            sp = sprites[shp]
            px, py = (x >> 8) - gx, (y >> 8) - gy
            w, h = sp['width'], sp['height']
            x0, y0 = max(px, 0), max(py, 0)
            x1, y1 = min(px + w, bw), min(py + h, bh)
            if x0 >= x1 or y0 >= y1:
                continue
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    o = (yy - py) * w + (xx - px)
                    if sp['mask'][o]:
                        buf[yy * bw + xx] = sp['pixels'][o]
            rects.append((x0, y0, x1 - x0, y1 - y0))
        for phase in (0, 'fg', 1):
            if phase == 'fg':
                for px, py, w, h in rects:
                    for r in range(py >> 4, min((py + h - 1) >> 4, 13) + 1):
                        for c in range(px >> 4, min((px + w - 1) >> 4, 20) + 1):
                            t = self.words[(ty0 + r) * W + tx0 + c]
                            if self.intile(t) == -1:
                                put_tile(self.frame_tile(t), c * 16, r * 16)
                            elif self.intile(t) == -2:      # DrawTile, masked: the next tile is the mask
                                for i, (p, k) in enumerate(zip(tiles[t], tiles[t + 1])):
                                    o = (r * 16 + (i >> 4)) * bw + c * 16 + (i & 15)
                                    buf[o] = (buf[o] & k) | (p & ~k & 15)
                                self.masked_drawn = True
                continue
            for ph, t, x, y in self.placed:
                if ph == phase:
                    put_tile(t, (x >> 8) - gx, (y >> 8) - gy)
        fx, fy = ox - gx, oy - gy
        return bytes(b for yy in range(200) for b in buf[(fy + yy) * bw + fx:(fy + yy) * bw + fx + 320])

    def state(self):
        g = self.game
        return dict(x=self.x, y=self.y, xspeed=self.xspeed, yspeed=self.yspeed,
                    think=self.think, shape=self.shapenum,
                    originx=self.originx, originy=self.originy,
                    score=g.score, lives=g.lives, ammo=g.ammo, pogo=int(g.pogo),
                    keys=sum(1 << k for k in range(4) if g.keys[k]),
                    border=self.border, ankh=self.ankhtime, objects=self.objects())

    def objects(self):
        """the other live objects: (slot, class, think, x, y, shape)"""
        return tuple((i, o.obclass, o.think, o.x, o.y, o.shapenum)
                     for i, o in enumerate(self.objlist) if i and o.obclass != NOTHING)
