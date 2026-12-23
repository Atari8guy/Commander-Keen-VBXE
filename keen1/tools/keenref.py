"""keenref.py - reference model of Keen 1 v1.31 player movement, transcribed
from K1n9_Duk3's reconstructed source (KEENACTS.C: KeenWalk, KeenStartJump,
KeenJump, AccelerateX, DoGravity, MoveObon, ClipMoveObon,
PlayerCheckMapBorders, ScrollScreen; KEEN1ACT.C LoadLevel; KEENMAIN.C
ReadLevel bounds).

Used only to test the 6502 port tick by tick. Fixed at tics = 6 per update
(MINTICS), which is what the original runs at on any fast enough machine.
M3 adds PlayerCheckTiles (hazards, doors and keycards, items, ship parts,
ammo, pogo, exit, Yorp messages), KeenDead, KeenExit, OpenDoor/DoorThink,
GivePoints, tile animation and the expected screen (background, Keen,
placed tiles, foreground tiles) in the original's drawing order.
M4a adds the object list (objlist, FindFreeObj, RemoveInactive, contacts,
sprites placed in reverse order), the second button, KeenShoot,
KeenPogoAir, KeenPogoGround, the player's shots and splashes.
M4b adds LoadLevel's spawning, Rnd (the second random generator), Yorps
(YorpWalk, YorpStand, YorpStunned, YorpContact), Gargs (GargWalk, GargStand,
GargContact), DyingThink, DeadThink and KeenContact for them, and the
difference between KillKeen and HurtKeen.
M4c adds the pobj list (doors, cannons, border flash, falling block, with
FindFreePObj's slot reuse), Vorticons, Butler and Tank robots, the Tank's
shots (SpawnEnemyShot, EnemyShotContact), ice cannons (CannonThink,
SpawnIceball, IceballThink, IcechunkThink, IceballContact), KeenFrozen and
the level 16 chain (ChainContact, BlockFall).
Switches, teleporters and Yorp messages come later.
"""
TICS = 6
TG = 1 << 12          # TILEGLOBAL
PG = 1 << 8           # PIXGLOBAL
BLOCK_LEFT, BLOCK_DOWN, BLOCK_RIGHT, BLOCK_UP = 1, 2, 4, 8
WALK, STARTJUMP, JUMP, DEAD, EXIT, SHOOT, POGOAIR, POGOGROUND, SHOT, SPLASH, \
    YORPWALK, YORPSTAND, YORPSTUN, GARGWALK, GARGSTAND, DYING, DEADTHINK, \
    VORTWALK, VORTJUMP, VORTSTAND, BUTLERWALK, BUTLERSTAND, TANKMOVE, TANKFALL, TANKSTAND, \
    TANKFIRE, ICEBALL, ICECHUNK, REMOVE, FROZEN, NULLTHINK = range(31)
NOTHING, KEENOBJ, YORPOBJ, GARGOBJ, VORTOBJ, BUTLEROBJ, TANKOBJ, CLASS7, CHAINOBJ, VOLATILEOBJ, \
    SHOTOBJ, ENEMYSHOTOBJ, ICECHUNKOBJ, SPLASHOBJ, DEADOBJ, ICEBALLOBJ = range(16)
C_NULL, C_KEEN, C_SHOT, C_YORP, C_GARG, C_VORT, C_BUTLER, C_TANK, C_ESHOT, C_ICEBALL, C_CHAIN = range(11)
P_NOTHING, P_DOOR, P_CANNON, P_FLASH, P_BLOCK = range(5)
VORTLEFT1, VORTRIGHT1, VORTSTAND1, VORTJUMPL, VORTJUMPR, VORTDIE1 = 70, 74, 78, 80, 81, 82
CANLEFT1, CANRIGHT1, CANSTAND1 = 88, 92, 96
TANKLEFT1, TANKRIGHT1, TANKSTAND1 = 98, 102, 106
TANKSHOT, ICESHOT, ICECHUNK_SPR, CHAIN_SPR = 109, 112, 113, 114
KEENSICLE1, KEENMELT = 28, 31
YORPSTAND1, YORPRIGHT1, YORPLEFT1, YORPSTUN1, YORPCORPSE1 = 48, 52, 54, 56, 58
GARGSTAND1, GARGRIGHT1, GARGLEFT1, GARGCORPSE1 = 60, 64, 66, 68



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
KEENSHOT, SHOTSPLASHR, SHOTSPLASHL = 108, 110, 111
MAXOBJ = 48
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
        self.ammo = 0
        self.pogo = False
        self.keys = [False] * 4
        self.parts = [False] * 4


def anim_tables(nexttile, ntiles):
    """tile_anim0..3 as tile numbers (KEENMAIN.C)"""
    a = [[i] * 4 for i in range(ntiles)]
    i = 0
    while i < ntiles:
        n = nexttile[i]
        if n == 2:
            a[i] = [i, i + 1, i, i + 1]
            a[i + 1] = [i + 1, i, i + 1, i]
            i += 1
        elif n == 4:
            for k in range(4):
                a[i + k] = [i + (k + f) % 4 for f in range(4)]
            i += 3
        i += 1
    return a
KEENWALKR1, KEENWALKL1, KEENJUMPR1, KEENJUMPR6, KEENJUMPL1, KEENJUMPL6 = 0, 4, 8, 13, 14, 19
# hitbox of every walk/jump shape, all shifts (EGAHEAD.CK1), global units
XL, YL, XH, YH = 1024, 256, 2816, 5888
HITBOX = {}                 # shape -> (xl, yl, xh, yh) from EGAHEAD (load_hitboxes)


def load_hitboxes(egahead, head, count=24):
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
    def __init__(self, level, info, words, game=None, number=1, prev_x=0):
        """level: ck1data.Level; info: wall tables from KEEN1.EXE (ck1vbxe.tile_info);
        words: plane 0 plus what follows it in memory (ck1vbxe.map_words)"""
        from ck1vbxe import wall
        self.lv = level
        self.number = number
        self.words = list(words)
        self.game = game or Game()
        self.info = info
        self.intile = lambda v: (lambda r: r - 65536 if r >= 32768 else r)(wall(info, 'intile', v))
        self.anim = anim_tables(info['next'], info['ntiles'])
        w = lambda kind: (lambda v: wall(info, kind, v))
        self.north, self.east, self.south, self.west = w('north'), w('east'), w('south'), w('west')
        W, H = level.width, level.height
        self.originxmin = 2 * TG
        self.originymin = 2 * TG
        self.originxmax = (W - 21 - 1) * TG
        self.originymax = (H - 14 - 1) * TG + 8 * PG
        self.playerxmax = (W - 3) * TG
        self.playerymax = H * TG
        sx, sy = next((i % W, i // W) for i, v in enumerate(level.info) if v == 255)
        self.start = (sx, sy)
        self.prev_x = prev_x          # objlist[0].x left from before (SpawnYorp reads it)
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
        self.pobjs = []               # pobjlist: doors, cannons, border flash, falling block
        self.health = 0
        self.border = 3               # EGA border colour (BorderFlash)
        self.placed = []              # tiles placed this update: (phase, tile, x, y global)
        self.draw = (self.x, self.y, self.shapenum)   # Keen's sprite as placed
        self.parts_at_start = list(self.game.parts)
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
        k.x = self.prev_x
        self.objlist = [k]
        W = self.lv.width
        for i, v in enumerate(self.lv.info):      # LoadLevel: rows, then columns
            x, y = i % W, i // W
            if v == 1:
                self.spawn_yorp(x, y)
            elif v == 2:
                self.spawn_garg(x, y)
            elif v == 3:
                self.spawn_vort(x, y)
            elif v == 4:
                self.spawn_butler(x, y)
            elif v == 5:
                self.spawn_tank(x, y)
            elif 6 <= v <= 9:
                pob = self.find_free_pobj()
                pob.update(type=P_CANNON, temp1=v - 6, x=x, y=y)
            elif v == 10:
                ob = self.find_free()
                ob.obclass = CHAINOBJ
                ob.x, ob.y = x * TG, y * TG
                ob.think = NULLTHINK
                ob.contact = C_CHAIN
                ob.shapenum = CHAIN_SPR
            elif v == 255:
                k.x, k.y = x * TG, y * TG + 8 * PG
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

    def spawn_yorp(self, x, y):
        ob = self.find_free()
        ob.obclass = YORPOBJ
        ob.x = x * TG
        ob.y = y * TG + 8 * PG
        ob.think = YORPWALK
        ob.xspeed = 60 if ob.x < self.objlist[0].x else -60
        ob.contact = C_YORP
        ob.shapenum = YORPSTAND1

    def find_free_pobj(self):
        for i, p in enumerate(self.pobjs):
            if p['type'] == P_NOTHING:
                self.pobjs[i] = dict(type=0, x=0, y=0, temp1=0, temp2=0, temp3=0, temp4=0)
                return self.pobjs[i]
        assert len(self.pobjs) < 16, 'pobj list full'
        self.pobjs.append(dict(type=0, x=0, y=0, temp1=0, temp2=0, temp3=0, temp4=0))
        return self.pobjs[-1]

    def spawn_vort(self, x, y):
        ob = self.find_free()
        ob.obclass = VORTOBJ
        ob.x, ob.y = x * TG, y * TG
        ob.think = VORTWALK
        ob.contact = C_VORT
        ob.health = 104 if self.number == 16 else 3
        ob.xspeed = -90 if ob.x > self.objlist[0].x else 90
        ob.shapenum = VORTSTAND1

    def spawn_butler(self, x, y):
        ob = self.find_free()
        ob.obclass = BUTLEROBJ
        ob.x, ob.y = x * TG, y * TG
        ob.xspeed = -90 if ob.x < self.objlist[0].x else 90
        ob.think = BUTLERWALK
        ob.contact = C_BUTLER
        ob.shapenum = CANSTAND1

    def spawn_tank(self, x, y):
        ob = self.find_free()
        ob.obclass = TANKOBJ
        ob.x, ob.y = x * TG, y * TG + 8 * PG
        ob.xspeed = -90 if ob.x < self.objlist[0].x else 90
        ob.think = TANKFALL
        ob.contact = C_TANK
        ob.shapenum = TANKSTAND1

    def splash_now(self, ob):
        ob.obclass = SPLASHOBJ
        ob.think = SPLASH
        ob.temp1 = 0
        self.splash_shape(ob)

    def spawn_enemy_shot(self, x, y, xspeed):
        ob = self.find_free()
        ob.obclass = ENEMYSHOTOBJ
        ob.x = x
        ob.y = y + 5 * PG
        ob.think = SHOT
        ob.xspeed = xspeed
        ob.contact = C_ESHOT
        ob.shapenum = TANKSHOT
        if xspeed >= 0:
            if self.east(self.gettile(tile(x) + 1, tile(y) + 1)):
                self.splash_now(ob)
        elif self.west(self.gettile(tile(x), tile(y) + 1)):
            self.splash_now(ob)

    def spawn_iceball(self, x, y, direction):
        ob = self.find_free()
        ob.obclass = ICEBALLOBJ
        ob.x, ob.y = x, y
        ob.think = ICEBALL
        if direction == 0:
            ob.x += TG
            ob.yspeed, ob.xspeed = -200, 200
        elif direction == 1:
            ob.yspeed, ob.xspeed = -200, 0
        elif direction == 2:
            ob.yspeed, ob.xspeed = 200, 0
        else:
            ob.yspeed, ob.xspeed = -200, -200
        ob.contact = C_ICEBALL
        ob.shapenum = ICESHOT

    # ---- Vorticons
    def vort_walk(self, d, b1):
        self.shapenum = (VORTRIGHT1 if self.xspeed > 0 else VORTLEFT1) + ((self.inttime >> 4) & 3)
        if self.rnd() < TICS << 1:
            self.yspeed = -self.rndg(300)
            self.think = VORTJUMP
        elif self.rnd() < TICS << 1:
            self.xspeed = {-90: -120, -120: -90, 90: 120, 120: 90}.get(self.xspeed, self.xspeed)
        self.gravity()
        block = self.move()
        if block & BLOCK_RIGHT:
            self.xspeed = -90
        if block & BLOCK_LEFT:
            self.xspeed = 90

    def vort_jump(self, d, b1):
        self.shapenum = VORTJUMPL if self.xspeed > 0 else VORTJUMPR
        self.gravity()
        block = self.move()
        if block & BLOCK_DOWN:
            self.think = VORTSTAND
            self.temp1 = 0
        if block & BLOCK_RIGHT:
            self.xspeed = -90
        if block & BLOCK_LEFT:
            self.xspeed = 90

    def vort_stand(self, d, b1):
        self.xspeed = 0
        self.shapenum = ((self.inttime >> 5) & 3) + VORTSTAND1     # (frames 3-4 are jump shapes)
        self.temp1 += TICS
        if self.temp1 >= 80:
            self.xspeed = -90 if self.x > self.objlist[0].x else 90
            self.think = VORTWALK
        self.gravity()
        self.move()

    # ---- Butler robots
    def butler_walk(self, d, b1):
        self.shapenum = (CANLEFT1 if self.xspeed > 0 else CANRIGHT1) + ((self.inttime >> 5) & 3)
        self.gravity()
        block = self.move()
        if not block & BLOCK_DOWN:
            self.xmove = s16(-self.xmove * 2)
            self.ymove = 0
            self.temp2 = -self.xspeed
            self.think = BUTLERSTAND
            self.temp1 = self.xspeed = 0
        if block & BLOCK_RIGHT:
            self.temp2 = -90
            self.think = BUTLERSTAND
            self.temp1 = self.xspeed = 0
        if block & BLOCK_LEFT:
            self.temp2 = 90
            self.think = BUTLERSTAND
            self.temp1 = self.xspeed = 0

    def butler_stand(self, d, b1):
        self.temp1 += TICS
        if self.temp1 > 50:
            self.think = BUTLERWALK
            self.xspeed = self.temp2
        self.shapenum = ((self.inttime >> 5) & 1) + CANSTAND1
        self.gravity()
        self.move()

    # ---- Tank robots (v1.31)
    def tank_move(self, d, b1):
        self.shapenum = (TANKLEFT1 if self.xspeed > 0 else TANKRIGHT1) + ((self.inttime >> 3) & 3)
        if self.rnd() < TICS:
            self.think = TANKFIRE
            self.temp1 = self.temp2 = 0
            self.temp3 = self.xspeed
            self.xspeed = 0
        self.gravity()
        block = self.move()
        self.ymove = self.yspeed = 0
        if not block & BLOCK_DOWN:
            if self.shapenum < TANKRIGHT1:
                self.xmove = TICS * -180
                self.temp2 = -90
            else:
                self.xmove = TICS * 180
                self.temp2 = 90
            self.think = TANKSTAND
            self.temp1 = self.xspeed = 0
        else:
            if block & BLOCK_RIGHT:
                self.temp2 = -90
                self.think = TANKSTAND
                self.temp1 = self.xspeed = 0
            if block & BLOCK_LEFT:
                self.temp2 = 90
                self.think = TANKSTAND
                self.temp1 = self.xspeed = 0

    def tank_fall(self, d, b1):
        self.gravity()
        if self.move() & BLOCK_DOWN:
            self.think = TANKMOVE

    def tank_stand(self, d, b1):
        self.temp1 += TICS
        self.shapenum = ((self.inttime >> 4) & 1) + TANKSTAND1
        if self.temp1 > 50:
            self.think = TANKMOVE
            self.xspeed = self.temp2

    def tank_fire(self, d, b1):
        self.temp1 += TICS
        if self.temp2 == 0 and self.temp1 > 80:
            self.spawn_enemy_shot(self.x, self.y, -350 if self.temp3 < 0 else 350)
            self.temp2 = 1
        if self.temp1 > 120:
            self.temp2 = -90 if self.x > self.objlist[0].x else 90
            self.temp1 = 0
            self.think = TANKSTAND

    # ---- ice
    def iceball(self, d, b1):
        if self.move():
            self.obclass = NOTHING
            for xs, ys in ((300, 300), (300, -300), (-300, 300), (-300, -300)):
                ob = self.find_free()
                ob.obclass = ICECHUNKOBJ
                ob.think = ICECHUNK
                ob.contact = C_NULL
                ob.x, ob.y = self.x, self.y
                ob.xspeed, ob.yspeed = xs, ys
                ob.shapenum = ICECHUNK_SPR

    def icechunk(self, d, b1):
        self.temp1 += TICS
        if self.temp1 > 60:
            self.obclass = NOTHING
        else:
            self.gravity()
            self.xmove = s16(self.xmove + self.xspeed * TICS)
            self.ymove = s16(self.ymove + self.yspeed * TICS)

    def remove(self, d, b1):
        self.obclass = NOTHING

    def null(self, d, b1):
        pass

    def frozen(self, d, b1):
        self.shapenum = ((self.inttime >> 5) & 1) + KEENSICLE1
        self.temp1 -= TICS
        if self.temp1 < 0:
            self.shapenum = KEENMELT
            if self.temp1 < -50:
                self.think = WALK
        self.gravity()
        self.move()
        self.borders()

    # ---- pobj thinks
    def cannon_think(self, pob):
        t = (self.inttime & 0xFFFF) >> 7
        if t != pob['temp2']:
            pob['temp2'] = t
            x, y = pob['x'], pob['y']
            if self.ox - 4 < x and self.oy - 4 < y and self.ox + 24 > x and self.oy + 14 > y:
                self.spawn_iceball(x * TG, y * TG, pob['temp1'])

    def border_flash(self, pob):
        pob['temp1'] += TICS
        if pob['temp1'] > 300:
            self.border = 3
            pob['type'] = P_NOTHING
        else:
            self.border = 14 if (self.inttime >> 6) & 1 else 3

    def block_fall(self, pob):
        t = (self.inttime & 0xFFFF) // 32
        if t == pob['temp2']:
            return
        pob['temp2'] = t
        x, y = pob['x'], pob['y']
        for xx in range(x - 4, x + 5):
            top, bot = (476, 489) if xx == x - 4 else (478, 491) if xx == x + 4 else (477, 490)
            self.settile(xx, y, 155)
            self.settile(xx, y + 1, top)
            self.settile(xx, y + 2, bot)
        pob['y'] += 1
        pob['temp1'] += 1
        if pob['temp1'] == 4:
            pob['type'] = P_NOTHING

    def spawn_garg(self, x, y):
        ob = self.find_free()
        ob.obclass = GARGOBJ
        ob.x = x * TG
        ob.y = y * TG
        ob.think = GARGSTAND
        ob.contact = C_GARG
        ob.shapenum = GARGSTAND1

    # ---------------------------------------------------------------- enemies
    def yorp_walk(self, d, b1):
        if self.yspeed == 0:
            if self.rnd() < TICS:
                self.yspeed = -self.rndg(128)
            elif self.rnd() < TICS:
                self.think = YORPSTAND
                self.temp1 = 0
        self.shapenum = (YORPRIGHT1 if self.xspeed > 0 else YORPLEFT1) + ((self.inttime >> 4) & 1)
        self.gravity()
        block = self.move()
        if block & BLOCK_RIGHT:
            self.xspeed = -60
        if block & BLOCK_LEFT:
            self.xspeed = 60

    def yorp_stand(self, d, b1):
        self.xspeed = 0
        self.shapenum = ((self.inttime >> 5) & 3) + YORPSTAND1
        self.temp1 += TICS
        if self.temp1 >= 200:
            self.xspeed = 60 if self.x < self.objlist[0].x else -60
            self.think = YORPWALK
        self.gravity()
        self.move()

    def yorp_stunned(self, d, b1):
        self.shapenum = ((self.inttime >> 4) & 1) + YORPSTUN1
        self.temp1 += TICS
        if self.temp1 >= 800:
            self.temp1 = 0
            self.think = YORPSTAND
        self.xspeed = 0
        self.gravity()
        self.move()

    def garg_walk(self, d, b1):
        if self.yspeed == 0 and -220 < self.xspeed < 220 and self.rnd() < TICS:
            self.think = GARGSTAND
            self.temp1 = 0
        self.shapenum = (GARGRIGHT1 if self.xspeed > 0 else GARGLEFT1) + ((self.inttime >> 4) & 1)
        self.gravity()
        block = self.move()
        if block & BLOCK_RIGHT:
            self.xspeed = -60
        if block & BLOCK_LEFT:
            self.xspeed = 60
        if block & BLOCK_DOWN:
            self.temp1 = 0
        elif abs(self.xspeed) == 220 and self.temp1 == 0:
            self.temp1 = 1
            self.yspeed = -200

    def garg_stand(self, d, b1):
        self.xspeed = 0
        self.shapenum = ((self.inttime >> 5) & 3) + GARGSTAND1
        self.temp1 += TICS
        self.gravity()
        self.move()
        if self.temp1 >= 80:
            k = self.objlist[0]
            self.xspeed = 220 if self.y + 8 * PG == k.y else 60
            if self.x > k.x:
                self.xspeed = -self.xspeed
            self.think = GARGWALK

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

    def hurt_keen(self):
        """HurtKeen: on objlist[0] itself (no cheat or ankh here)"""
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
        for x in range(tl, tr + 1):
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
        if not block & BLOCK_DOWN:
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

    def contact_fn(self, ob, hit):
        if ob.contact == C_KEEN:
            if hit.obclass == YORPOBJ:
                if hit.think == YORPSTUN:
                    return
                if ob.yspeed <= 0 or ob.y + 8 * PG > hit.y:
                    ob.yspeed = 0
                    ob.xspeed = 240 if hit.xspeed > 0 else -240
                else:
                    hit.think = YORPSTUN
                    hit.temp1 = 0
                    ob.yspeed = 0
                    ob.think = WALK
            elif hit.obclass in (BUTLEROBJ, TANKOBJ):
                ob.yspeed = 0
                ob.xspeed = 240 if hit.xspeed > 0 else -240
            elif hit.obclass in (GARGOBJ, VORTOBJ, ENEMYSHOTOBJ):
                if hit.obclass == ENEMYSHOTOBJ and ob.think == FROZEN:
                    ob.temp1 = 0
                else:
                    self.hurt_keen()
            elif hit.obclass == ICEBALLOBJ:
                ob.think = FROZEN
                ob.xspeed, ob.yspeed = hit.xspeed, hit.yspeed
                ob.temp1 = 800
            return
        if ob.contact == C_VORT:
            if hit.obclass in (SHOTOBJ, ENEMYSHOTOBJ):
                ob.health -= 1
                if ob.health + 1 == 0:
                    ob.temp1 = 0
                    ob.temp2 = 6
                    ob.shapenum = VORTDIE1
                    ob.contact = C_NULL
                    ob.think = DYING
                    pob = self.find_free_pobj()
                    pob.update(type=P_FLASH, temp1=0)
            return
        if ob.contact == C_BUTLER:
            if hit.obclass == SHOTOBJ:
                ob.temp1 = 0
            return
        if ob.contact == C_TANK:
            return
        if ob.contact == C_ESHOT:
            if hit.obclass in (TANKOBJ, DEADOBJ):
                return
            ob.think = SPLASH
            ob.temp1 = 0
            ob.contact = C_NULL
            self.splash_shape(ob)
            return
        if ob.contact == C_ICEBALL:
            if hit.obclass == KEENOBJ:
                ob.think = REMOVE
            return
        if ob.contact == C_CHAIN:
            if hit.obclass == SHOTOBJ:
                ob.think = SPLASH
                ob.temp1 = 0
                ob.contact = C_NULL
                self.splash_shape(ob)
                pob = self.find_free_pobj()
                pob.update(type=P_BLOCK, x=tile(ob.x), y=tile(ob.y) + 1, temp1=0)
                for v in reversed(self.objlist[:len(self.objlist)]):
                    if v.obclass == VORTOBJ:
                        v.temp1 = 0
                        v.temp2 = 6
                        v.shapenum = VORTDIE1
                        v.contact = C_NULL
                        v.think = DYING
                        break
            return
        if ob.contact in (C_YORP, C_GARG):
            if hit.obclass in (SHOTOBJ, ENEMYSHOTOBJ):
                ob.temp1 = 0
                ob.temp2 = 2
                ob.shapenum = YORPCORPSE1 if ob.contact == C_YORP else GARGCORPSE1
                ob.think = DYING
                ob.contact = C_NULL
                ob.yspeed = -80
            return
        if ob.contact == C_SHOT:
            if hit.obclass in (KEENOBJ, DEADOBJ):
                return
            ob.think = SPLASH
            ob.contact = C_NULL
            ob.temp1 = 0
            self.splash_shape(ob)
        # C_KEEN: nothing in M4a (no enemies yet); C_NULL: nothing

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
        self.placed += [(0, 160, tx * TG, ty * TG), (0, 160, tx * TG, (ty + 1) * TG),
                        (0, 143, (tx + 1) * TG, ty * TG), (0, 143, (tx + 1) * TG, (ty + 1) * TG)]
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
        self.settile(x, ty, 143)
        self.settile(x, ty + 1, 143)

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
                    self.settile(x, y, 143 if t < 305 else 276)
                elif 11 <= tt <= 14:
                    g.parts[tt - 11] = True
                    self.give_points(10000)
                    self.settile(x, y, 143)
                elif tt in (15, 16):
                    if tt == 15:
                        g.ammo += 5
                    else:
                        g.pogo = True
                    self.settile(x, y, 143)
                elif tt == 17:
                    if self.think == WALK:
                        self.think = EXIT
                        self.temp1, self.temp2 = x + 2, y
                elif 18 <= tt <= 21:
                    g.keys[tt - 18] = True
                    self.settile(x, y, 143)
                elif tt == 22:
                    self.settile(x, y, 434 if self.number == 11 else 315)
                elif tt == 24:                  # the secret warp: LevelDone = ex_warped
                    self.done = True
                    self.warped = True

    def step(self, d, b1, b2=0):
        """One logic update (PlayLoop). d: None or 'n','ne','e','se','s','sw','w','nw'."""
        self.inttime += TICS
        self.placed = []
        self.ctrl = (d, b1, b2)
        thinks = (self.walk, self.startjump, self.jump, self.dead_think, self.exit_think, self.shoot,
                  self.pogo_air, self.pogo_ground, self.shot_think, self.shot_splash,
                  self.yorp_walk, self.yorp_stand, self.yorp_stunned, self.garg_walk, self.garg_stand,
                  self.dying, self.dead_obj, self.vort_walk, self.vort_jump, self.vort_stand,
                  self.butler_walk, self.butler_stand, self.tank_move, self.tank_fall, self.tank_stand,
                  self.tank_fire, self.iceball, self.icechunk, self.remove, self.frozen, self.null)
        i = 0
        while i < len(self.objlist):              # objects spawned now run now
            ob = self.objlist[i]
            if ob.obclass != NOTHING:
                self.load(ob)
                if self.active:
                    if i == 0 or not self.remove_inactive():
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
                        if self.think == YORPSTUN:
                            self.think = YORPSTAND
                            self.temp1 = 0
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
        n = len(self.objlist)
        for i in range(n):
            ob = self.objlist[i]
            if ob.obclass != NOTHING and ob.active:
                for j in range(i + 1, n):
                    ob2 = self.objlist[j]
                    if ob2.obclass != NOTHING and ob2.active and self.collide(ob, ob2):
                        self.contact_fn(ob, ob2)
                        self.contact_fn(ob2, ob)
        self.ox, self.oy = tile(self.originx), tile(self.originy)
        self.draws = [(ob.x, ob.y, ob.shapenum) for ob in reversed(self.objlist)
                      if ob.obclass != NOTHING and ob.active]
        self.load(self.objlist[0])
        self.draw = (self.x, self.y, self.shapenum)
        self.check_tiles()
        self.save(self.objlist[0])
        for pob in self.pobjs:
            if pob['type'] == P_DOOR:
                self.door_think(pob)
            elif pob['type'] == P_CANNON:
                self.cannon_think(pob)
            elif pob['type'] == P_FLASH:
                self.border_flash(pob)
            elif pob['type'] == P_BLOCK:
                self.block_fall(pob)
        self.ctrl2 = self.ctrl
        if self.gone:                 # flew off: restart the level, lose its parts
            self.game.parts = list(self.parts_at_start)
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
                    parts=sum(1 << k for k in range(4) if g.parts[k]),
                    border=self.border, objects=self.objects())

    def objects(self):
        """the other live objects: (slot, class, think, x, y, shape)"""
        return tuple((i, o.obclass, o.think, o.x, o.y, o.shapenum)
                     for i, o in enumerate(self.objlist) if i and o.obclass != NOTHING)
