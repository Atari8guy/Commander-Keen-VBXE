"""keen4ref.py - reference model of Keen 4 v1.4's Keen, transcribed from
Omnispeak (David Gow and others, GPL v2 or later: ck_play.c, ck_phys.c, ck_keen.c,
ck4_misc.c), which follows the original program. Used only to test the 6502
port update by update, with the tics the port itself measures.
Copyright (C) 2012 David Gow, (C) 2017-2021 Omnispeak authors; rewritten in Python
in 2026-2027. No warranty; see ../../COPYING.

So far: animated tiles, walking, jumping, slopes, the pogo stick, holding on to edges,
looking up and down, jumping down through platforms, shooting, poles, doors, switches, gems
and their doors, things to pick up, dying; swimming, its bubbles; both cameras.
The creatures and platforms of creatures.py. Where Omnispeak and the program differ
(the treasure eaters, mimrocks, berkeloids, landing birds), it does what the program does.

Positions are in 1/16 pixels: 256 a tile.
"""
import creatures as cr
import mkimage as mk

NAMES = [a[0] for a in mk.ACTIONS]
SLOPE = [[256] * 16, [0] * 16, [8 * i for i in range(16)], [128 + 8 * i for i in range(16)], [16 * i for i in range(16)],
         [120 - 8 * i for i in range(16)], [248 - 8 * i for i in range(16)], [240 - 16 * i for i in range(16)]]
RUNVEL = [0, 0, 4, 4, 8, -4, -4, -8]          # by the slope under his feet
FRAME, ONCE, SCALED = 2, (0, 1), (1, 4)
POLEOFF = {-1: -8, 0: 0, 1: 8}
OFF, ON, ALWAYS, SEEN = 0, 1, 2, 3              # objects: asleep, awake, never asleep, only while near
# what an object has (Keen's own are attributes of Ref, where the shared rules look for them)
FIELDS = ('act timer chunk vis dir diry clip zlay topti botti leftti rightti velx vely deltay x y x1 x2 xm y1 y2 '
          'user1 user2 kind on deltax wait was user3 prey box').split()     # wait: times not to think; was: a stunned creature's kind


class Ref:
    def __init__(self, a, n, start=None):
        """a = mkimage.assets(), n = level; start = (x, y) instead of the level's own"""
        self.k, self.lv = a['k'], a['k'].level(n)
        self.acts = {nm: x for nm, x in zip(NAMES, a['act'])}
        self.rnd = mk.rndtab(a['k'])
        self.swim = 42 in self.lv.info
        self.map = n == 0
        i = next(i for i, v in enumerate(self.lv.info) if v in ((3,) if self.map else (1, 2, 42)))
        self.start = start or (i % self.lv.w, i // self.lv.w)
        self.sdir = -1 if self.lv.info[i] == 2 else 1
        self.cols = [1, self.lv.w - 2] + [i % self.lv.w for i, v in enumerate(self.lv.info) if v == 26]
        self.rows = [1, self.lv.h - 2] + [i // self.lv.w for i, v in enumerate(self.lv.info) if v == 25]
        self.maxx, self.maxy = self.lv.w - 22, self.lv.h - 15
        self.rndix, self.snds = 0, []
        self.newgame()
        self.moon = 0                               # 1: he is where he can see it, 2: has seen it
        self.diff = 1                               # 0 easy, 1 normal, 2 hard
        self.demo = False                           # (no lives for points in the original's demos)
        self.reset()

    def newgame(self):
        self.score, self.nextlife, self.drops, self.lives, self.shots = 0, 20000, 0, 3, 5
        self.council, self.wetsuit = 0, False           # members found
        self.done, self.last, self.foot, self.mappos = set(), None, False, None      # levels; the one he comes from; by foot; where he was on the map

    def reset(self):
        k = self.k
        self.gems, self.safe, self.sincepole, self.slid, self.still = [0] * 4, 0, 0, False, False
        self.info = list(self.lv.info)
        self.diry, self.user1, self.user2, self.kind, self.on, self.iskeen = 1, 0, 0, 'keen', ALWAYS, True
        self.deltax, self.wait, self.was, self.user3, self.prey, self.box, self.plat, self.me = 0, 0, 0, 0, None, False, None, None
        tm, cells = mk.timers(k, self.lv)
        self.back, self.fore, self.cells = (mk.below(self.lv, p) for p in (self.lv.back, self.lv.fore, cells))
        self.timers = [[p, t, (k.back_time, k.fore_time)[p][t]] for p, t in tm]
        self.shown, self.view = {}, None
        self.velx = self.vely = self.jmpt = self.timer = self.bubt = 0
        self.topti = self.botti = self.leftti = self.rightti = self.deltay = 0
        self.jmpw = self.pogw = self.shtw = self.jmpp = self.pogp = self.shtp = self.pogt = 0
        self.dead = self.leave = False
        self.bub = []
        self.dir, self.zlay = self.sdir, 1
        self.x, self.y = self.start[0] * 256, self.start[1] * 256 - (0 if self.swim else 241)
        self.act = 'SWIM0' if self.swim else 'STAND'
        self.x1 = self.x2 = self.xm = self.y1 = self.y2 = 0
        self.nx = self.ny = 0
        self.eaten = False
        self.dark = 2                                   # updates until the picture is there: far objects go to sleep at once
        if self.map:
            return self.mapstart()
        self.setchunk()
        self.clip = 0
        if self.swim:
            self.clip = 2
        else:
            self.phys()
            self.clip = 1
        self.phys()
        self.centre()
        self.obs = []
        for i, v in enumerate(self.info):
            if 57 <= v <= 68 or v == 34 and self.shots < 5:
                n = v - 57 if v != 34 else 11
                o = self.newobj(x=i % self.lv.w * 256, y=i // self.lv.w * 256, kind='item', user1=n, zlay=2, diry=-1, clip=0,
                                chunk=mk.ITEM[n] - mk.ck.SPRITES[0], on=OFF)
                self.setact(o, 'ITEM1')
            else:
                self.creature(v, i % self.lv.w * 256, i // self.lv.w * 256)
        self.look()

    # ---- objects: CK_GetNewObj, CK_SetAction
    def newobj(self, **v):
        o = dict.fromkeys(FIELDS, 0)
        o.update(kind='friend', clip=1, on=ON, act=None, chunk=None)
        o.update(v)
        self.obs.append(o)
        return o

    def as_object(self, o, do, *a):
        """do() with object o in Keen's place"""
        keen = {f: getattr(self, f) for f in FIELDS}
        was, self.iskeen, me, self.me = self.iskeen, False, self.me, o
        if was:
            self.K = keen
        for f in FIELDS:
            setattr(self, f, o[f])
        do(*a)
        for f in FIELDS:
            o[f] = getattr(self, f)
            setattr(self, f, keen[f])
        self.iskeen, self.me = was, me

    def snd(self, n):
        """SD_PlaySound: the sounds of this update"""
        self.snds.append(n)

    def visible(self):
        """CK_ObjectVisible"""
        sx, sy = self.scrx >> 8, self.scry >> 8
        return self.x2 >> 8 >= sx and self.y2 >> 8 >= sy and self.x1 >> 8 <= sx + 20 and self.y1 >> 8 <= sy + 13

    def setact(self, o, act):
        self.as_object(o, self.setact1, act)

    def setact1(self, act):
        self.act = act
        self.setchunk()
        clip, self.clip = self.clip, 0
        self.nx = self.ny = 0
        self.phys()
        self.clip = clip
        if clip:
            self.phys()

    def drop(self, o):
        """CK_RemoveObj for another one"""
        for i, q in enumerate(self.obs):
            if q is o:
                del self.obs[i]
                self.obi -= i < self.obi
                return

    def rect(self, o):
        """its tiles: x1, x2, y1, y2"""
        if o['box']:
            w, h = cr.BOXES[o['was'] if o['kind'] == 'stunned' else o['kind']]
            return o['x'] >> 8, o['x'] + w >> 8, o['y'] >> 8, o['y'] + h >> 8
        return tuple(o[f] >> 8 for f in ('x1', 'x2', 'y1', 'y2'))

    # ---- tiles
    def tile(self, x, y):
        return self.fore[y * self.lv.w + x]

    def solid(self, x, y):
        t, k = self.tile(x, y), self.k
        return k.top[t] or k.right[t] or k.bottom[t] or k.left[t]

    def side(self, x, y):
        return (self.k.left if self.dir == 1 else self.k.right)[self.tile(x, y)]

    # ---- CK_HandleInput, CK_RunAction, CK_ActionThink
    def buttons(self, jump, pogo):
        """CK_HandleInput, "two-button firing": both together shoot, so pogo waits a little"""
        if jump and pogo:
            self.shtp, self.jmpp, self.pogp, self.jmpw, self.pogw = 1, 0, 0, 0, 0
            return
        self.shtp = self.shtw = 0
        self.jmpp = jump
        if not jump:
            self.jmpw = 0
        if pogo:
            if self.pogt <= 8:
                self.pogt += self.tt
            else:
                self.pogp = 1
        elif self.pogt:                                 # let go at once: pogo now
            self.pogp, self.pogt = 1, 0
        else:
            self.pogp = self.pogw = 0

    def update(self, xdir, ydir, jump, pogo, tt, last):
        """one update of tt tics, ending at clock last; jump, pogo = the two buttons"""
        self.xdir, self.ydir, self.tt, self.last, self.snds = xdir, ydir, tt, last, []
        self.buttons(jump, pogo)
        self.safe = max(0, self.safe - tt)              # (the original takes the next update's tics, too)
        if ydir != -1:
            self.slid = False
        self.sincepole = min(255, self.sincepole + tt)
        self.run_action()
        self.objects()
        self.bubbles()
        if self.plat:
            self.ride()
        self.collide()
        (self.water if self.map else self.special)()
        if self.y2 >> 8 & 255 >= self.lv.h - 1:
            self.dead = True
        if self.vis and not self.dead:                  # (drawing may set it again, for the next update)
            self.vis = False
            getattr(self, 'd_' + mk.ACTIONS[NAMES.index(self.act)][2])()
        self.obi = 0
        while self.obi < len(self.obs):                 # (a new one is drawn, too)
            o = self.obs[self.obi]
            self.obi += 1
            if o['on'] and self.rect(o)[3] >= self.lv.h - 1:
                self.drop(o)
            elif o['on'] and o['vis']:
                o['vis'] = False
                self.as_object(o, getattr(self, 'd_' + mk.ACTIONS[NAMES.index(o['act'])][2]))
                if o['act'] is None:
                    self.drop(o)
        (self.mapcam if self.swim or self.map else self.camera)()
        self.look()
        self.animate()
        self.dark = max(0, self.dark - 1)

    def objects(self):
        """wake the objects near the picture, run those awake"""
        sx, sy, self.obi = self.scrx >> 8, self.scry >> 8, 0
        while self.obi < len(self.obs):                 # (new ones join at the end and run, too)
            o = self.obs[self.obi]
            self.obi += 1
            x1, x2, y1, y2 = self.rect(o)
            if not o['on'] and x2 >= sx - 1 and x1 <= sx + 21 and y1 <= sy + 14 and y2 >= sy - 1:
                o['on'], o['vis'] = ON, True
            if not o['on']:
                continue
            if o['on'] != ALWAYS and (x2 < max(0, sx - 4) or x1 > sx + 24 or y1 > sy + 17 or y2 < max(0, sy - 4)):
                if o['on'] == SEEN:
                    self.drop(o)
                    continue
                if self.random() < self.tt * 2 or self.dark:
                    o['on'] = OFF
                    continue
            self.as_object(o, self.run_action)
            if o['act'] is None:
                self.drop(o)

    def setchunk(self):
        a = self.acts[self.act]
        if a[1] is not None:
            self.chunk = a[1] if self.dir == 1 else a[0]

    def run_action(self):
        old = self.chunk
        self.deltax = self.deltay = self.nx = self.ny = 0
        prev = self.act
        left = self.action_think(self.tt)
        while True:
            if self.act != prev:
                self.timer, prev = 0, self.act
            if not left or prev is None:
                break
            a = self.acts[prev]
            left = self.action_think(left if a[3] or a[5] > left else a[5] - 1)
        if self.act is None:
            return
        self.setchunk()
        if self.chunk != old or self.nx or self.ny or self.topti == 0x19:
            self.phys()

    def action_think(self, time):
        now = self.act
        a = self.acts[now]
        typ, timer = a[2], a[5]
        name = mk.ACTIONS[NAMES.index(now)][1]

        def think():
            if self.wait and name != 'none':
                self.wait -= 1
            else:
                getattr(self, 't_' + name)()
        if typ == FRAME:
            think()
            return 0
        t = time + self.timer
        if timer > t or not timer:
            self.timer = t
            if typ in SCALED:
                self.nx += a[6] * time * self.dir
                self.ny += a[7] * time * self.diry
            if typ not in ONCE:
                think()
            return 0
        n = timer - self.timer if typ in SCALED else 1
        self.timer = 0
        self.nx += a[6] * n * self.dir
        self.ny += a[7] * n * self.diry
        think()
        if self.act == now:
            self.act = None if a[8] is None else NAMES[a[8]]
        elif timer == 250:                              # (the first part of a longer one: it isn't over)
            return 0
        return t - timer

    def setact2(self, act):
        self.act, self.timer = act, 0
        self.setchunk()
        self.vis = True
        self.nx = self.ny = 0
        if self.topti != 0x19:
            self.normal()                               # (even with clip 2)

    # ---- CK_PhysUpdateNormalObj and its parts
    def tilerows(self):
        """its top and bottom row; after CK_PhysFullClipToWalls those of the box"""
        return (self.y >> 8, self.y + cr.BOXES[self.was if self.kind == 'stunned' else self.kind][1] >> 8) if self.box else (self.y1 >> 8, self.y2 >> 8)

    def hitbox(self):
        self.box = False
        t = self.k.sprites[self.chunk]
        self.x1, self.x2, self.y1, self.y2 = self.x + t[4], self.x + t[6], self.y + t[5], self.y + t[7]
        self.xm = (self.x2 - self.x1) // 2 + self.x1

    def movex(self, d):
        self.x, self.x1, self.x2 = self.x + d, self.x1 + d, self.x2 + d

    def movey(self, d):
        self.y, self.y1, self.y2 = self.y + d, self.y1 + d, self.y2 + d

    def phys(self):
        (self.fullclip if self.clip == 2 else self.normal)()

    def normal(self):
        oldx, oldy, stick, was = self.x, self.y, False, self.tilerows()
        if self.acts[self.act][4]:
            stick = self.topti != 0x19
            self.ny = abs(self.nx) + 16 if stick else 145
        self.nx = max(-239, min(239, self.nx))
        self.ny = max(-239, min(255, self.ny))
        self.x += self.nx
        self.y += self.ny
        self.vis = True
        if self.chunk is None:
            return
        ox, o1, o2 = self.xm, self.y1, self.y2
        r1, r2 = was
        self.hitbox()
        self.topti = self.botti = self.leftti = self.rightti = 0
        if self.clip:
            dx, dy1, dy2 = abs(self.xm - ox), self.y1 - o1, self.y2 - o2
            self.clipvert(dx, dy1, dy2, r1, r2)
            if self.iskeen and not self.topti and dy2 > 0:
                self.clipdown(dy2)
            if self.iskeen and not self.botti and dy1 < 0:
                self.clipup(dy1)
            self.cliphorz()
        if not self.topti and stick:
            self.x, self.y = oldx + self.nx, oldy
            self.hitbox()
        self.deltax += self.x - oldx
        self.deltay += self.y - oldy

    def clipvert(self, dx, dy1, dy2, r1, r2):
        mid, col = self.xm >> 4 & 15, self.xm >> 8
        for y in range(r2 - 1, (self.y2 >> 8) + 1):
            t = self.k.top[self.tile(col, y)]
            d = SLOPE[t & 7][mid] - (self.y2 - y * 256) - 1
            if t and -(dx + dy2 + 16) <= d < 0:
                self.topti = t
                return self.movey(d)
        for y in range(r1 + 1, (self.y1 >> 8) - 1, -1):
            t = self.k.bottom[self.tile(col, y)]
            d = (y + 1) * 256 - SLOPE[t & 7][mid] - self.y1
            if t and 0 < d <= dx - dy1 + 16 and -256 < self.ny + d < 256:
                self.botti = t
                return self.movey(d)

    def clipdown(self, dy2):
        foot = self.x2 if self.dir == 1 else self.x1
        x, y = foot >> 8, self.y2 >> 8
        top = lambda q: self.k.top[self.tile(x, q)]
        if self.side(x, y - 2) or top(y - 1) or self.side(x, y - 1) or top(y) != 1:
            return
        d = y * 256 - 1 - self.y2
        if d >= -dy2:
            self.topti = 1
            self.movey(d)
            self.movex(foot - self.xm)

    def clipup(self, dy1):
        x, mid = (self.x2 >> 8, 0) if self.dir == 1 else (self.x1 >> 8, 15)
        y = self.y1 >> 8
        bot = lambda q: self.k.bottom[self.tile(x, q)]
        if self.side(x, y + 2) or self.side(x, y + 3) or bot(y + 1) or not bot(y):
            return
        d = (y + 1) * 256 - SLOPE[bot(y) & 7][mid] - self.y1
        if 0 <= d <= -dy1:
            self.botti = bot(y)
            self.movey(d)

    def cliphorz(self):
        ys = range((self.y1 >> 8) + (self.botti > 1), (self.y2 >> 8) - (self.topti > 1) + 1)
        for y in ys:
            self.rightti = self.k.right[self.tile(self.x1 >> 8, y)]
            if self.rightti:
                return self.movex(256 - (self.x1 & 255))
        for y in ys:
            self.leftti = self.k.left[self.tile(self.x2 >> 8, y)]
            if self.leftti:
                return self.movex(-(self.x2 & 255) - 1)

    # ---- speeds: they change every other tic
    def ticks(self):
        return range(self.last - self.tt, self.last)

    def gravhigh(self):
        for t in self.ticks():
            if t & 1:
                if -4 <= self.vely < 0:
                    self.ny += self.vely
                    self.vely = 0
                    return
                self.vely = min(70, self.vely + 4)
            self.ny += self.vely

    def gravkeen(self):
        """jumping and on the pogo stick: weaker in the easy game"""
        (self.gravhigh if self.diff else self.gravmid)()

    def gravmid(self):
        for t in self.ticks():
            if t & 1:
                if -3 <= self.vely < 0:
                    self.ny += self.vely
                    self.vely = 0
                    return
                self.vely = min(70, self.vely + 3)
            self.ny += self.vely

    def damp(self):
        neg, a = self.velx < 0, (self.velx < 0) - (self.velx > 0)
        for t in self.ticks():
            if t & 1:
                self.velx += a
                if (self.velx < 0) != neg:
                    self.velx = 0
            self.nx += self.velx

    def accel(self, a, lim=24):
        neg = self.velx < 0
        for t in self.ticks():
            if t & 1:
                self.velx += a
                if (self.velx < 0) != neg:
                    neg = self.velx < 0
                    self.dir = -1 if neg else 1
                self.velx = max(-lim, min(lim, self.velx))
            self.nx += self.velx

    # ---- ck_keen.c: on the ground
    def t_none(self):
        pass

    def d_none(self):
        pass

    def t_stand(self):
        if self.xdir or self.ydir or self.jmpp or self.pogp or self.shtp:
            self.user1 = self.user2 = 0
            self.act = 'STAND'
            return self.ground()
        if self.topti & ~7 != 0x18:
            self.user1 += self.tt
        if self.user2 < 3 and self.user1 > (200, 300, 700)[self.user2]:
            self.act = ('IDLE', 'MOON1' if self.moon == 1 else 'BORED1', 'BOOK1')[self.user2]
            if self.act == 'MOON1':
                self.moon = 2
            self.user1, self.user2 = 0, self.user2 + 1

    def t_read(self):
        if self.xdir or self.jmpp or self.pogp:
            self.act, self.user1, self.user2 = 'STOW1', 0, 0

    def newpress(self):
        return self.jmpp and not self.jmpw or self.pogp and not self.pogw

    def t_looku(self):
        if self.ydir != -1 or self.xdir or self.newpress() or self.shtp:
            self.act = 'STAND'
            self.ground()

    def t_lookd(self):
        if self.jmpp and not self.jmpw and self.topti & 7 == 1:
            self.jmpw = 1
            x, y = self.xm >> 8, self.y2 >> 8
            for q in (y, y + 1):
                t = self.tile(x, q)
                if self.k.left[t] or self.k.bottom[t] or self.k.right[t]:
                    return
            d = max(self.tt, 4) * 16 + (self.plat['deltay'] if self.plat else 0)
            self.plat = None
            self.y2 += d
            self.y += d
            self.nx = self.ny = self.velx = self.vely = 0
            self.act = 'FALL1'
            self.snd(20)
        elif self.ydir != 1 or self.xdir or self.newpress():
            self.act = 'LOOKD4'

    def ground(self):
        if self.xdir:
            self.act = 'RUN1'
            self.t_run()
            self.nx = self.dir * (self.acts[self.act][6] >> 2) * self.tt
        elif not (self.shoot() or self.jump(0) or self.pogo(0)) and self.ydir:
            if self.climb() or self.ydir < 0 and not self.slid and self.pressup():
                return
            self.act = 'LOOKU1' if self.ydir < 0 else 'LOOKD1'

    def newshot(self):
        new, self.shtw = self.shtp and not self.shtw, self.shtp
        return new

    def shoot(self):
        if not self.newshot():
            return False
        self.act = 'SHOOTU1' if self.ydir < 0 else 'SHOOT1'
        return True

    def airshoot(self, kind):
        if not self.newshot():
            return False
        self.act = kind + ('U', '', 'D')[self.ydir + 1] + '1'
        return True

    def t_shoot(self):
        """CK_KeenSpawnShot, CK_SpawnShot"""
        r = self.dir == 1
        x, y, dx, dy = {'SHOOT1': (256 if r else -128, 64, 1, 0), 'PSHOOT1': (256 if r else -128, 64, 1, 0),
                        'JSHOOT2': (256 if r else 0, 32, 1, 0), 'JSHOOTD2': (128, 288, 0, 1), 'JSHOOTU2': (80, -160, 0, -1),
                        'SHOOTU1': (80, -160, 0, -1), 'PSHOOTU1': (96 if r else 192, 64, 0, -1),
                        'PSHOOTD1': (96 if r else 192, 384, 0, 1)}[self.act]
        self.snd(4 if self.shots else 21)
        if self.shots:
            self.shots -= 1
            self.setact(self.newobj(x=self.x + x, y=self.y + y, kind='shot', on=ALWAYS, dir=dx if r else -dx, diry=dy), 'SHOT1')
            self.nx = self.ny = 0

    def t_fall(self):
        """CK_Fall"""
        self.gravhigh()
        self.nx = self.velx * self.tt

    def t_shot(self):
        """CK_ShotThink: gone when far from the picture; out of it, it wakes what it hits"""
        sx, sy, me = self.scrx >> 8, self.scry >> 8, self.me
        out = self.x2 >> 8 < sx or self.y2 >> 8 < sy or self.x1 >> 8 > sx + 20 or self.y1 >> 8 > sy + 13
        if (self.x2 >> 8) + 10 < sx or (self.x1 >> 8) - 10 > sx + 20 or (self.y2 >> 8) + 6 < sy or (self.y1 >> 8) - 6 > sy + 13:
            self.act = None
        elif out:
            for o in list(self.obs):
                if not o['on'] and self.x2 > o['x1'] and self.x1 < o['x2'] and self.y1 < o['y2'] and self.y2 > o['y1'] and o['act'] in mk.TOUCH:
                    me.update((f, getattr(self, f)) for f in FIELDS)
                    self.touch(o, me)
                    o['vis'], o['on'] = True, ON
                    for f in FIELDS:
                        setattr(self, f, me[f])

    def d_shot(self):
        """CK_ShotDrawFunc: it ends at a wall, but goes through the holes for poles"""
        a, b = self.x1 >> 8, self.x2 >> 8
        if a != b:
            if self.topti == 1:
                if self.k.top[self.tile(b, (self.y1 >> 8) - 1)] == 17:
                    self.topti, self.x = 17, (self.x & ~255) + 256
            elif self.topti == 17:
                self.x &= ~255
            if self.botti == 1:
                if self.k.bottom[self.tile(b, (self.y2 >> 8) + 1)] == 17:
                    self.botti, self.x = 17, (self.x & ~255) + 256
            elif self.botti == 17:
                self.x &= ~255
        if self.topti == 17 or self.botti == 17:
            self.movey(64 * self.tt * self.diry)
        elif self.topti or self.botti or self.leftti or self.rightti:
            self.kind = 'friend'
            self.setact2('HIT1')
            self.snd(25)

    def jump(self, velx):
        if not self.jmpp or self.jmpw:
            return False
        self.jmpw, self.velx, self.vely, self.ny, self.jmpt, self.act = 1, velx, -40, 0, 18, 'JUMP1'
        self.snd(2)
        return True

    def pogo(self, velx):
        if not self.pogp or self.pogw:
            return False
        self.pogw, self.velx, self.vely, self.jmpt, self.act = 1, velx, -48, 24, 'POGO1'
        self.snd(2)
        if not velx:                                    # from standing only
            self.ny = 0
        return True

    def t_run(self):
        if not self.xdir:
            self.act = 'STAND'
            return self.ground()
        self.dir = self.xdir
        if self.ydir and self.climb() or self.ydir < 0 and (self.slid or self.pressup()):
            return
        if self.shoot():
            return
        if self.jump(16 * self.dir):
            self.nx = self.ny = 0
        if self.pogo(16 * self.dir):
            self.nx = 0
        else:
            self.nx += RUNVEL[self.topti & 7] * self.tt
            if self.act in ('RUN2', 'RUN4'):
                self.user3 = 0
            elif self.act in ('RUN1', 'RUN3') and not self.user3:
                self.user3 = 1
                self.snd(self.act == 'RUN3')

    def d_ground(self):
        if not self.topti:
            self.snd(20)
            self.velx, self.vely, self.jmpt = 8 * self.dir, 0, 0
            self.setact2('FALL1')
        elif self.topti & ~7 == 8:
            self.kill()

    def d_run(self):
        self.d_ground()
        if self.rightti and self.dir == -1 or self.leftti and self.dir == 1:
            self.timer, self.act = 0, 'STAND'
            self.setchunk()

    # ---- in the air
    def polestop(self):
        if self.botti == 17:
            self.nx = self.velx = 0

    def t_jump(self):
        if self.jmpt:
            if self.jmpt <= self.tt:
                self.ny, self.jmpt = self.vely * self.jmpt, 0
            else:
                self.jmpt -= self.tt
                self.ny = self.vely * self.tt
                if not self.jmpp:
                    self.jmpt = 0
            if not self.jmpt:
                self.act = NAMES[self.acts[self.act][8]]
        else:
            self.gravkeen()
            if self.vely > 0 and self.act not in ('FALL1', 'FALL2'):
                self.act = NAMES[self.acts[self.act][8]]
        if self.xdir:
            self.dir = self.xdir
            self.accel(2 * self.xdir)
        else:
            self.damp()
        self.polestop()
        if self.airshoot('JSHOOT'):
            return
        if self.pogp and not self.pogw:
            self.pogw, self.act, self.jmpt = 1, 'POGO2', 0
        elif self.ydir == -1:
            self.climb()

    def d_bump(self):
        if self.rightti and self.dir == -1 or self.leftti and self.dir == 1:
            self.velx = 0
        if self.botti == 17:
            self.y -= 32
            self.y1 -= 32
            self.velx = 0
            self.x = (self.xm >> 8) * 256 - 32
        elif self.botti:
            self.vely = max(0, self.vely + 16) if self.botti > 1 else 0
            self.jmpt = 0
            self.snd(15)

    def d_jump(self):
        self.d_bump()
        if self.topti:
            self.deltay = 0
            if self.topti & ~7 == 8:
                self.kill()
            elif self.topti != 0x19 or not self.jmpt:
                self.user1 = self.user2 = 0
                self.snd(3)
                self.setact2({'JSHOOT1': 'SHOOT1', 'JSHOOTU1': 'SHOOTU1'}.get(self.act) or ('RUN1' if self.xdir else 'STAND'))
        elif self.deltay > 0 and self.xdir:             # an edge to hold on to?
            edge = (self.y1 - 64 & ~255) + 64
            if not self.y1 - self.deltay < edge <= self.y1:
                return
            x = (self.x2 >> 8) + bool(self.leftti) if self.xdir == 1 else (self.x1 >> 8) - bool(self.rightti)
            y = edge >> 8
            t = self.tile(x, y)
            if self.solid(x, y - 1) or not self.k.top[t] or not (self.k.left if self.xdir == 1 else self.k.right)[t]:
                return
            self.dir = self.xdir
            self.x = (self.x & ~255) + 256 if self.dir == 1 else (self.x & ~255) + 128
            self.y, self.clip, self.vely, self.deltay = y * 256, 0, 0, 0
            self.setact2('HANG1')

    def t_bounce(self):
        self.vely, self.ny, self.jmpt = -48, -288, 24
        self.snd(7)

    def t_pogo(self):
        if not self.jmpt:
            self.gravkeen()
        else:
            if self.jmpp or self.jmpt <= 9:
                self.ny += self.vely * self.tt
            else:
                self.gravhigh()
            self.jmpt = max(0, self.jmpt - self.tt)
            if not self.jmpt and self.acts[self.act][8] is not None:
                self.act = NAMES[self.acts[self.act][8]]
        if self.xdir:
            if not self.velx:
                self.dir = self.xdir
            self.accel(self.xdir)
        elif self.velx:
            self.dir = 1 if self.velx > 0 else -1
            self.nx += self.velx * self.tt
        self.polestop()
        if self.airshoot('JSHOOT'):
            return
        if self.pogp and not self.pogw:
            self.pogw, self.act = 1, 'FALL1'

    def d_pogo(self):
        self.d_bump()
        if self.topti:
            self.deltay = 0
            if self.topti & ~7 == 8:
                self.kill()
            elif self.topti != 0x19 or not self.jmpt:
                self.vely, self.jmpt = -48, 24
                self.snd(7)
                self.setact2('POGO2')

    # ---- holding on, climbing up
    def t_hang(self):
        if self.ydir == -1 or self.xdir == self.dir:
            self.act = 'PULL1'
            x, self.ny = (self.x2 >> 8, -256) if self.dir == 1 else (self.x1 >> 8, -128)
            if not self.k.misc[self.tile(x, (self.y1 >> 8) - 1)] & 0x80:
                self.zlay = 3
        elif self.ydir == 1 or self.xdir:
            self.act, self.clip = 'FALL1', 1

    def t_pull1(self):
        if self.dir == 1:
            self.nx = 128
        else:
            self.ny = -128

    def t_pull2(self):
        self.nx, self.ny = self.dir * 128, -128

    def t_pull3(self):
        self.ny = -128

    def t_pull4(self):
        self.clip = self.zlay = 1
        self.ny = 128

    # ---- poles
    def misc(self, x, y):
        return self.k.misc[self.tile(x, y)]

    def climb(self):
        """CK_KeenTryClimbPole"""
        if self.sincepole < 19:
            return False
        x = self.xm >> 8
        if self.misc(x, self.y1 + 96 >> 8 if self.ydir == -1 else (self.y2 >> 8) + 1) & 127 != 1:
            return False
        self.x = 128 + (x - 1) * 256
        self.nx, self.ny, self.clip, self.act = 0, self.ydir * 32, 0, 'POLE'
        return True

    def polekeys(self):
        self.dir = self.xdir or self.dir
        self.airshoot('PSHOOT')
        if self.jmpp and not self.jmpw:
            self.jmpw, self.velx, self.vely, self.clip, self.jmpt = 1, POLEOFF[self.xdir], -20, 1, 10
            self.snd(2)
            self.act, self.diry, self.sincepole = 'JUMP1', 1, 0

    def t_pole(self):
        if self.ydir == 1:
            self.act, self.diry = 'POLEDN1', 1
            return self.t_poledn()
        if self.ydir == -1:
            self.act, self.diry = 'POLEUP1', -1
            return
        if self.xdir and self.k.top[self.tile(self.xm >> 8, (self.y2 >> 8) + 1)]:
            self.velx, self.vely, self.clip, self.jmpt, self.act, self.diry = 0, 0, 1, 0, 'FALL1', 1
            self.snd(20)
            return
        self.polekeys()

    def t_poleup(self):
        if self.misc(self.xm >> 8, self.y1 >> 8) & 127 != 1:
            self.ny, self.act = 0, 'POLE'
        elif not self.ydir:
            self.act, self.diry = 'POLE', 0
        elif self.ydir == 1:
            self.act, self.diry = 'POLEDN1', 1
            self.t_poledn()
        self.polekeys()

    def t_poledn(self):
        if self.misc(self.xm >> 8, self.y2 - 64 >> 8) & 127 != 1:
            self.act, self.jmpt, self.velx, self.vely, self.clip = 'FALL1', 0, POLEOFF[self.xdir], 0, 1
            self.snd(20)
            return
        if not self.ydir:
            self.act, self.diry = 'POLE', 0
        elif self.ydir == -1:
            self.act, self.diry = 'POLEUP1', -1
        self.polekeys()

    def d_poledn(self):
        if self.k.top[self.tile(self.xm >> 8, self.y2 >> 8)] == 1:
            self.movey(-(self.y2 & 255) - 1)
            self.clip = 1
            self.setact2('LOOKD1')

    # ---- switches, doors, gems
    def pressup(self):
        """CK_KeenPressUp"""
        x, y = self.xm >> 8, self.y1 >> 8
        m = self.misc(x, y)
        if m in (5, 6, 15):
            to, act = x * 256 - 64, 'SWITCH1'
        elif m == 2:
            to, act = x * 256 + 96 - 256 * (self.misc(x - 1, y) == 2), 'DOOR0'
        else:
            return False
        if self.x == to:
            self.act = act
            if m == 2:
                self.safe, self.zlay = 110, 0
        else:
            self.user1, self.act = to, 'SLIDE'
        self.slid = True
        return True

    def t_slide(self):
        d = self.user1 - self.x
        if d < 0:
            self.nx -= 16 * self.tt
            if self.nx > d:
                return
        elif d > 0:
            self.nx += 16 * self.tt
            if self.nx < d:
                return
        self.nx, self.user1 = d, 0
        if not self.pressup():
            self.act = 'STAND'

    def t_door0(self):
        self.snd(0)

    def t_door1(self):
        self.snd(1)

    def t_door(self):
        to = self.info[(self.y2 >> 8) * self.lv.w + (self.x1 >> 8)]
        if not to >> 8:                                 # the way out (the original puts him outside the map)
            self.leave = True
            return
        self.x, self.y = to & 0xFF00, (to & 255) * 256 - 241
        self.zlay, self.clip = 1, 0
        self.setact2(NAMES[self.acts[self.act][8]])
        self.clip = 1
        self.centre()

    def change(self, x, y, t):
        """RF_ReplaceTiles, one foreground tile"""
        i = y * self.lv.w + x
        self.fore[i] = t
        self.shown.pop(i, None)

    def t_switch(self):
        x, y, w = self.xm >> 8, self.y1 >> 8, self.lv.w
        t, to = self.tile(x, y), self.info[y * w + x]
        self.change(x, y, t + self.k.fore_next[t])
        self.snd(21)
        tx, ty = to >> 8, to & 255
        if self.k.misc[t] == 15:                        # a bridge, two rows
            for q, r in ((tx, ty), (tx - 1, ty + 1)):
                while q < w and self.k.fore_next[self.tile(q, r)]:
                    self.change(q, r, self.tile(q, r) + self.k.fore_next[self.tile(q, r)])
                    q += 1
        else:                                           # a block for moving platforms
            self.info[ty * w + tx] ^= 0x1F

    def t_placegem(self):
        x, y = self.xm >> 8, self.y2 >> 8
        to = self.info[y * self.lv.w + x]
        self.change(x, y, self.tile(x, y) + 18)
        self.snd(18)
        x, y, n = to >> 8, to & 255, 1
        while self.tile(x, y + n) == self.tile(x, y):
            n += 1
        self.setact(self.newobj(x=x, y=y, user1=n, clip=0, on=ALWAYS), 'OPEN1')
        self.nx = self.ny = 0

    def t_open(self):
        for i in range(self.user1 + 2):
            self.change(self.x, self.y + i, self.tile(self.x, self.y + i) + 1)

    # ---- things to take
    def t_item(self):
        self.vis = True
        self.chunk += 1
        first = mk.ITEM[self.user1] - mk.ck.SPRITES[0]
        if self.chunk == first + 2:
            self.chunk = first

    def points(self, n):
        self.score += n * 100
        if not self.demo and self.score >= self.nextlife:
            self.snd(17)
            self.lives += 1
            self.nextlife *= 2

    def gain(self, n, tile):
        self.snd(mk.ITEMSND[n])
        self.points(mk.POINTS[n])
        if n < 4:
            self.gems[n] = 1 if tile else self.gems[n] + 1
        elif n == 10:
            self.lives += 1
        elif n == 11:
            self.shots += 5 if self.diff else 8

    def take(self, o):
        n = o['user1']
        o.update(kind='friend', zlay=3, chunk=mk.TAKEN[n] - mk.ck.SPRITES[0])
        self.gain(n, False)
        self.as_object(o, self.setact2, 'NOTIFY')

    def tiles(self):
        """the tiles Keen touches: x1, x2, y1, y2; another box while he swims"""
        box = (self.x, self.x + 0x280, self.y, self.y + 0x180) if self.clip == 2 else (self.x1, self.x2, self.y1, self.y2)
        return [v >> 8 for v in box]

    def special(self):
        """CK_KeenCheckSpecialTileInfo"""
        self.moon = self.moon if self.moon == 2 else 0
        y = self.tiles()[2]
        while y <= self.tiles()[3]:                     # (dying changes the hitbox)
            x = self.tiles()[0]
            while x <= self.tiles()[1]:
                m = self.misc(x, y) & 127
                if m == 3:
                    self.kill()
                elif m == 4:
                    self.change(x, y, 0)
                    self.setact(self.newobj(x=x * 256, y=y * 256, clip=0, zlay=3), 'LIFE1')
                    self.drops += 1
                    self.snd(10)
                    if self.drops == 100:
                        self.drops = 0
                        self.snd(17)
                        self.lives += 1
                        o = self.newobj(x=x * 256, y=y * 256, zlay=3, diry=-1, chunk=mk.SPLASH - mk.ck.SPRITES[0])
                        self.setact(o, 'NOTIFY')
                        o['clip'] = 0
                elif 7 <= m <= 10:
                    if y == self.tiles()[3] and self.topti and self.act != 'PLACEGEM' and self.gems[m - 7]:
                        if self.x == x * 256 - 64:
                            self.gems[m - 7] -= 1
                            self.setact2('PLACEGEM')
                        else:
                            self.user1, self.act = x * 256 - 64, 'SLIDE'
                    return
                elif m == 16:
                    self.moon = self.moon or 1
                elif 21 <= m <= 29:
                    self.change(x, y, 0)
                    self.gain(m - 17, True)
                    o = self.newobj(x=x * 256, y=y * 256, zlay=3, diry=-1, chunk=mk.TAKEN[m - 17] - mk.ck.SPRITES[0])
                    self.setact(o, 'NOTIFY')
                    o['clip'] = 0
                x += 1
            y += 1

    # ---- Keen hit
    def kill(self):
        if self.safe:
            return
        self.safe, self.still, self.clip, self.zlay, self.moon = 30, True, 0, 3, 0
        self.setact2(('SDIE' if self.swim else 'DIE') + ('0' if self.random() < 128 else '1'))
        self.velx, self.vely = 16, -40
        self.snd(23)

    def t_die(self):
        self.gravmid()
        self.nx = self.velx * self.tt
        sx, sy = self.scrx >> 8, self.scry >> 8
        if self.x2 >> 8 < sx or self.y2 >> 8 < sy or self.x1 >> 8 > sx + 20 or self.y1 >> 8 > sy + 13:
            self.dead = True

    # ---- what touches what: CK_PlayLoop, CK_KeenColFunc
    def collide(self):
        i, get = 0, lambda o, f: getattr(self, f) if o is None else o[f]
        while i <= len(self.obs):                       # (None: Keen; new ones join at the end)
            a, j = self.obs[i - 1] if i else None, i
            i += 1
            while get(a, 'on') and j < len(self.obs):
                b = self.obs[j]
                j += 1
                if b['on'] and get(a, 'x2') > b['x1'] and get(a, 'x1') < b['x2'] and get(a, 'y1') < b['y2'] and get(a, 'y2') > b['y1']:
                    self.touch(a, b)
                    self.touch(b, a)
                    if j > len(self.obs) or self.obs[j - 1] is not b:       # (it is gone)
                        j -= 1

    def touch(self, a, b):
        """the rule of a's action for b; None is Keen"""
        name = mk.TOUCH.get(self.act if a is None else a['act'])
        if name and not (b is None and self.eaten):
            getattr(self, 'c_' + name)(a, b)

    def c_keen(self, _, b):
        if b['kind'] == 'item':
            self.take(b)
        elif b['kind'] == 'plat' or b['kind'] == 'stunned' and b['was'] == 'bounder':
            if not self.plat:
                self.pushy(b)
        elif b['kind'] == 'bounder':
            self.pushxy(b)
        elif b['kind'] == 'lindsey' or b['kind'] == 'council' and self.topti and self.lv.n == cr.JANITOR:
            self.drop(b)                                # (after a message)
        elif b['kind'] == 'council' and self.topti:
            self.leave = True
            self.council += 1
            self.snd(31)
        elif b['kind'] == 'foot':
            self.leave = True

    def c_busy(self, _, b):
        """CK_KeenSpecialColFunc: looking, on a pole, at an edge"""
        if b['kind'] in ('plat', 'bounder'):
            if b['kind'] == 'bounder':
                self.zlay = 1
            self.clip = 1
            self.setact2('FALL1')
            self.jmpt = self.velx = self.vely = 0
            (self.pushy if b['kind'] == 'plat' else self.pushxy)(b)
        elif b['kind'] in ('mushroom', 'arachnut', 'berkeloid'):
            self.kill()

    def simple(self):
        """CK_PhysUpdateSimpleObj"""
        oldx, oldy, ox, o1, o2 = self.x, self.y, self.xm, self.y1, self.y2
        self.x += self.nx
        self.y += self.ny
        self.vis = True
        self.hitbox()
        if self.clip:
            self.clipvert(abs(self.xm - ox), self.y1 - o1, self.y2 - o2, o1 >> 8, o2 >> 8)
            self.cliphorz()
        self.deltax += self.x - oldx
        self.deltay += self.y - oldy

    def pushy(self, b):
        """CK_PhysPushY: b carries Keen"""
        d = self.y2 - b['y1']
        if 0 <= d <= self.deltay - b['deltay']:
            self.plat, self.ny = b, -d                  # (nx is what the last one to move left there, as in the original)
            act = self.acts[self.act]
            self.acts[self.act] = act[:4] + (0,) + act[5:]
            self.phys()
            self.acts[self.act] = act
            if not self.botti:
                self.topti = 0x19

    def pushxy(self, b):
        """CK_PhysPushXY"""
        dx, dy = b['deltax'] - self.deltax, self.deltay - b['deltay']
        self.nx = self.ny = 0
        left, right, top, bottom = b['x2'] - self.x1, self.x2 - b['x1'], b['y2'] - self.y1, self.y2 - b['y1']
        if 0 < left <= dx + 1:
            self.nx, self.velx = left, 0
            self.simple()
            self.rightti = 1
        elif 0 < right <= 1 - dx:
            self.nx, self.velx = -right, 0
            self.simple()
            self.leftti = 1
        elif 0 <= bottom <= dy:
            self.plat, self.ny = b, -bottom
            self.simple()
            if not self.botti:
                self.topti = 0x19
        elif 0 <= top <= dy:
            self.ny = top
            self.phys()
            self.botti = 0x19

    def ride(self):
        """CK_KeenRidePlatform"""
        p = self.plat
        if self.x2 < p['x1'] or self.x1 > p['x2']:
            self.plat = None
        elif self.deltay < 0:
            self.plat = None
            if p['deltay'] < 0:
                self.nx, self.ny = 0, p['deltay']
                self.simple()
        else:
            self.nx, self.ny = p['deltax'], p['y1'] - self.y2 - 16
            self.simple()
            self.x |= p['x'] & 31
            if self.botti:
                self.plat = None
            else:
                self.topti = 0x19

    def shothit(self, b):
        b['kind'] = 'friend'
        self.as_object(b, self.setact2, 'HIT1')
        self.snd(25)

    def stun(self, a, b, act):
        """CK_StunCreature: shot b hits a"""
        self.shothit(b)
        a.update(user1=0, user2=0, was=a['kind'])
        self.as_object(a, self.setact2, act)
        a.update(kind='stunned', vely=max(-0x30, a['vely'] - 0x18))

    def c_shot(self, a, b):
        if b and b['kind'] == 'shot':
            self.stun(a, b, 'WORMST')

    def c_lethal(self, a, b):
        if b is None:
            self.kill()

    def c_deadly(self, a, b):
        if b is None:
            self.kill()
        elif b['kind'] == 'shot':
            self.shothit(b)

    # ---- creatures: ck4_obj1.c, ck4_obj2.c, ck_misc.c
    def creature(self, v, x, y):
        for name, (nums, _) in cr.CREATURES.items():
            if v in nums:
                if nums[v] <= self.diff:
                    side = lambda: 1 if self.random() < 128 else -1
                    act, o = getattr(self, 'n_' + name)(v, x, y, side)
                    o = self.newobj(**dict(dict(x=x, y=y, kind=name, zlay=0, diry=1), **o))
                    self.setact(o, act)
                    if name == 'dart':
                        o['chunk'] = None
                    if o['on'] != ALWAYS:
                        o['on'] = OFF
                return

    def n_slug(self, v, x, y, side):
        return 'SLUG0', dict(y=y - 0x71, zlay=2, dir=side())

    def n_mushroom(self, v, x, y, side):
        return 'MUSH0', dict(y=y - 0xF1, dir=1)

    def n_skypest(self, v, x, y, side):
        return 'SKY0', dict(dir=side(), diry=side())

    def n_worm(self, v, x, y, side):
        return 'WORM', dict(y=y + 0x8F, dir=side())

    def n_bounder(self, v, x, y, side):
        return 'BOUND0', dict(y=y - 0x80)

    def n_lick(self, v, x, y, side):
        return 'LICK2', dict(zlay=2, dir=side(), wait=self.random() // 64)

    def n_plat(self, v, x, y, side):
        return 'PLAT', dict(kind='plat', on=ALWAYS, dir=(0, 1, 0, -1)[v - 27], diry=(-1, 0, 1, 0)[v - 27])

    def n_fallplat(self, v, x, y, side):
        return 'FPLAT0', dict(kind='plat', on=ALWAYS, clip=0, user1=y)

    def atwall(self):
        return self.dir == 1 and self.leftti or self.dir == -1 and self.rightti

    def d_walk2(self, times=1, danger=99):
        """CK_BasicDrawFunc2: turn round at walls and edges"""
        if self.atwall():
            times = 1
        elif self.topti and self.topti < danger:
            return
        self.x -= self.deltax * times
        self.dir = -self.dir
        self.wait = self.random() // 32
        self.setact2(self.act)

    def d_walk3(self):
        """CK_BasicDrawFunc3: ... and at dangerous ground"""
        self.d_walk2(2, 8)

    def d_stunned(self):
        """CK_BasicDrawFunc4"""
        if self.leftti or self.rightti:
            self.velx = 0
        if self.botti:
            self.vely = 0
        if self.topti:
            self.velx = self.vely = 0
            if self.acts[self.act][8] is not None:
                self.setact2(NAMES[self.acts[self.act][8]])
        self.user1 += self.tt                           # the stars' pictures
        if self.user1 > 10:
            self.user1 -= 10
            self.user2 = (self.user2 + 1) % 3

    def to_keen(self):
        return 1 if self.x < self.K['x'] else -1

    def limited(self, v, a, lim):
        """CK_PhysAccelHorz2, CK_PhysAccelVert1: (new speed, way)"""
        way = 0
        for t in self.ticks():
            if t & 1:
                v = max(-lim, min(lim, v + a))
            way += v
        return v, way

    def t_slug(self):
        if self.random() < 0x10:
            self.dir, self.act = self.to_keen(), 'SLUGSQ'
            self.snd(46)

    def t_slime(self):
        self.setact(self.newobj(x=self.x, y=self.y2 - 0x80, on=SEEN), 'SLIME0')

    def c_slug(self, a, b):
        if b is None:
            self.kill()
        elif b['kind'] == 'shot':
            self.stun(a, b, 'SLUGST0' if self.random() < 128 else 'SLUGST1')
            a.update(vely=-24, velx=a['dir'] * 8)

    def t_mush(self):
        self.dir = 1 if self.K['x'] > self.x else -1
        self.gravmid()

    def d_mush(self):
        if self.botti:
            self.vely = 0
        if self.topti:
            self.user1 += 1
            self.vely = -40
            if self.user1 == 3:
                self.user1, self.vely = 0, -68
            self.snd(28 if self.user1 else 16)

    def t_sky(self):
        if self.random() < self.tt:
            self.dir = -self.dir
        if self.diry == -1 and self.random() < self.tt:
            self.diry = 1
        if self.diry == 1 and self.random() < self.tt * 2:
            self.diry = -1
        self.accel(self.dir, 20)
        self.vely, way = self.limited(self.vely, self.diry, 20)
        self.ny += way

    def t_skyoff(self):
        self.diry, self.vely, self.ny = -1, -16, -144

    def d_sky(self):
        if self.botti:
            self.vely, self.diry = 8, 1
        if self.topti and not self.rightti and not self.leftti:
            self.y += 0x80
            self.setact2('SKYP0')
        if self.leftti:
            self.velx, self.dir = 0, -1
        if self.rightti:
            self.velx, self.dir = 0, 1

    def c_sky(self, a, b):
        if b is None:
            self.kill()
        elif b['kind'] == 'shot':
            if b['dir']:
                a['velx'] = 20 * b['dir']
            else:
                a['vely'] = 20 * b['diry']
            self.shothit(b)

    def c_skyrest(self, a, b):
        if b is None and self.act in ('POGO1', 'POGO2', 'POGO3'):
            self.as_object(a, self.setact2, 'SKYSQ')
            self.snd(22)
            a['kind'] = 'friend'

    def t_wormright(self):
        if self.K['x'] > self.x:
            self.dir, self.act = 1, 'WORM'

    def t_wormleft(self):
        if self.K['x'] < self.x:
            self.dir, self.act = -1, 'WORM'

    def t_search(self):
        self.dir = 1 if self.K['x'] > self.x else -1

    def t_worm(self):
        dx, dy = self.K['x'] - self.x, self.K['y2'] - self.y2
        if abs(dx) > 0x300 and self.random() < 6:
            self.act = 'WORMP0'
        elif abs(dy) <= 0x100 and (self.dir == 1 and 0x80 < dx < 0x180 or self.dir == -1 and -0x200 < dx < -0x80):
            self.act = 'WORMB0'
            self.snd(5)

    def c_worm(self, a, b):
        if b is None and (a['dir'] == 1 and a['x'] <= self.x or a['dir'] == -1 and a['x'] >= self.x):
            return self.kill()
        self.c_shot(a, b)

    def c_bounder(self, a, b):
        if b and b['kind'] == 'shot':
            self.shothit(b)
            a.update(user1=0, user2=0, was='bounder')
            self.as_object(a, self.setact2, 'BOUNDST0')
            a.update(kind='stunned', vely=a['vely'] - 32)

    def d_bounder(self):
        if self.botti:
            self.vely = 0
        if self.topti:
            self.user2 += 1
            self.vely = -50
            if self.visible():
                self.snd(16)
            if self.plat is self.me:
                self.user2 = 0
                self.dir = -1 if self.K['x1'] < self.x1 - 0x40 else 1 if self.K['x2'] > self.x2 + 0x40 else 0
                self.velx = 24 * self.dir
            elif self.user2 > 2 and self.user1:
                self.user1, r = 0, self.random()
                self.dir = -1 if r < 100 else 1 if r < 200 else 0
                self.velx = 24 * self.dir
            else:
                self.user1, self.velx, self.dir = 1, 0, 0
                self.setact2('BOUND0')
            self.setact2('BOUNDH0' if self.dir else 'BOUND0')
        if self.leftti or self.rightti:
            self.dir, self.velx = -self.dir, -self.velx

    def t_lick(self):
        dx, dy = self.K['x'] - self.x, self.K['y'] - self.y
        self.dir = 1 if dx >= 0 else -1
        if abs(dy) <= 0x100 and (self.dir == 1 and -0x20 < dx < 0x180 or self.dir == -1 and -0x200 < dx < 0x20):
            self.snd(32)
            return self.setact2('LICKF0')
        far = abs(dx) > 0x300
        self.velx, self.vely = self.dir * (32 if far else 16), -32 if far else -16

    def c_lickshot(self, a, b):
        if b and b['kind'] == 'shot':
            self.stun(a, b, 'LICKST0')
            a['vely'] += 16

    def c_lick(self, a, b):
        if b is None and (a['dir'] == 1 and self.x > a['x'] or a['dir'] == -1 and self.x < a['x']):
            return self.kill()
        self.c_lickshot(a, b)

    def d_lick(self):
        if self.topti:
            self.setact2('LICK3')

    # ---- council members
    def n_council(self, v, x, y, side):
        return 'COUNC0', dict(y=y - 369, dir=side())

    def t_council(self):
        if self.random() < self.tt * 8:
            self.act = 'COUNCP'

    # ---- birds, their eggs
    def n_egg(self, v, x, y, side):
        return 'EGG', dict(y=y - 0x71, zlay=2, dir=1)

    def n_bird(self, v, x, y, side):
        info = self.lv.info
        first = (y >> 8) * self.lv.w + (x >> 8) < min(info.index(n) for n in (1, 2) if n in info)     # (Keen isn't there yet: he is at 0)
        return 'BIRD', dict(y=y - 0xF1, zlay=2, dir=1 if x < self.x and not first else -1)

    def c_egg(self, a, b):
        if b and b['kind'] != 'shot':
            return
        if b:
            self.shothit(b)
        a.update(kind='friend', on=SEEN)
        self.setact(a, 'SHELL')
        x, y = a['x'], a['y']
        self.setact(self.newobj(x=x, y=y - 0x80, kind='bird', dir=1 if x < (self.x if self.iskeen else self.K['x']) else -1, diry=1), 'BIRD')
        for i, (vx, vy) in enumerate(((-28, -40), (28, -40), (0, -56))):
            self.setact(self.newobj(x=x, y=y, velx=vx, vely=vy, on=SEEN), 'CHIP%d' % i)

    def d_chip(self):
        if self.topti:
            self.velx = self.vely = 0

    def t_birdup(self):
        self.kind = 'bird'

    def t_birdwalk(self):
        self.dir = self.to_keen()
        if self.y2 >= self.K['y2'] + 0x300 and self.K['topti']:
            self.chunk = self.acts['BIRDF0'][0]         # CK_PreviewClipRects
            self.hitbox()
            if not any(self.solid(x, y) for y in range(self.y1 >> 8, (self.y2 >> 8) + 1) for x in range(self.x1 >> 8, (self.x2 >> 8) + 1)):
                self.act, self.clip, self.vely, self.user1 = 'BIRDF0', 2, -8, 0

    def swimto(self, lim):
        if not self.user1:
            self.dir = self.to_keen()
        self.velx, way = self.limited(self.velx, self.dir, lim)
        self.nx += way
        self.vely, way = self.limited(self.vely, 1 if self.y < self.K['y'] else -1, lim)
        self.ny += way

    def t_birdfly(self):
        self.swimto(16)

    def c_birdrest(self, a, b):
        if b and b['kind'] == 'shot':
            a['velx'] = 0
            self.stun(a, b, 'BIRDST')

    def c_bird(self, a, b):
        if b is None:
            self.kill()
        elif b['kind'] == 'shot':
            a['clip'] = 1
            self.c_birdrest(a, b)

    def d_bird(self):
        if self.atwall():
            self.d_walk2()
        if not self.topti:
            self.vely, self.clip = -16, 2
            self.setact2('BIRDF0')

    def d_birdfly(self):
        if self.botti or self.topti:
            self.user1 = self.user1 or 1
        if self.rightti and self.velx < 0 or self.leftti and self.velx > 0:
            self.velx, self.dir = 0, -self.dir
        if self.topti == 1 and 0 <= self.K['y2'] - self.y2 < 0x80:
            act, self.clip = self.act, 1
            self.setact2('BIRDW0')
            self.nx, self.ny = 0, 0x80
            self.simple()
            if not self.topti:
                self.clip = 2
                self.setact2(act)
        elif not self.botti and not self.topti:
            self.user1 = 0

    # ---- arachnuts
    def n_arachnut(self, v, x, y, side):
        return 'ARACH0', dict(y=y - 0x171, dir=side())

    def t_arach(self):
        self.dir = -1 if self.x > self.K['x'] else 1

    def c_arachst(self, a, b):
        if b and b['kind'] == 'shot':
            self.stun(a, b, 'ARAST0')

    def c_arach(self, a, b):
        if b is None:
            return self.kill()
        self.c_arachst(a, b)

    # ---- clouds
    def n_cloud(self, v, x, y, side):
        return 'CLOUD', dict(zlay=2, dir=1)

    def c_cloud(self, a, b):
        if b is None:
            self.as_object(a, self.setact2, 'CLOUDUP')

    def t_cloud(self):
        k = self.K
        if self.random() < self.tt:
            self.dir = -1 if k['x'] < self.x else 1
        self.accel(self.dir, 10)
        if k['y2'] >= self.y2 and k['y1'] - self.y2 <= 0x400 and self.x1 < k['x2'] and self.x2 > k['x1']:
            self.act = 'CLOUDC'

    def t_cloudaim(self):
        self.accel(self.dir, 10)
        at = self.x & 0x7F
        if self.nx < 0 and at + self.nx <= 0:
            self.nx, self.act = -at, 'CLOUDS0'
        if self.nx > 0 and at + self.nx >= 0x80:
            self.nx, self.act = 0x80 - at, 'CLOUDS0'

    def t_glide(self):
        self.nx, self.ny = self.velx * self.tt, self.vely * self.tt

    def d_cloud(self):
        if self.leftti:
            self.velx, self.dir = 0, -1
        elif self.rightti:
            self.velx, self.dir = 0, 1

    def t_bolt(self):
        self.setact(self.newobj(x=self.x + 0x100, y=self.y + 0x100, kind='other', on=SEEN, clip=0), 'BOLT0')
        self.snd(39)

    # ---- berkeloids
    def n_berkeloid(self, v, x, y, side):
        return 'BERK0', dict(y=y - 0x200, zlay=2, dir=side(), user2=8)

    def t_berk(self):
        k = self.K
        if self.random() < 0x20:
            self.dir = -1 if k['x'] < self.x else 1
        if self.random() < 8:
            self.act = 'BERKT0'
        elif self.random() <= 0x40 and abs(k['y'] - self.y) <= 0x100 and (k['x'] - self.x) * self.dir > 0:
            self.act = 'BERKT0'
            self.snd(33)

    def t_show(self):
        self.vis = True

    def t_throw(self):
        d = self.dir
        self.setact(self.newobj(x=self.x + (0x200 if d == 1 else -0x100), y=self.y + 0x80, kind='berkeloid', on=SEEN, velx=48 * d, vely=-8, dir=d), 'FIRE0')
        self.vis = True

    def t_thrown(self):
        self.wait, self.vis = 4, True

    def d_hover(self):
        self.user1 += self.user2 * self.tt
        if self.user1 > 0:
            self.user1, self.user2 = 0, -8
        elif self.user1 < -0x100:
            self.user1, self.user2 = -0x100, 8

    def d_berk(self):
        self.d_walk2(2)
        self.d_hover()

    def t_fall2(self):
        self.gravmid()
        self.nx = self.velx * self.tt

    def d_fire(self):
        if self.rightti or self.leftti:
            self.velx = 0
        if self.topti:
            self.snd(40)
            self.setact2('FIREG0')

    # ---- inchworms: twelve in one place are a foot
    def n_inchworm(self, v, x, y, side):
        return 'INCH0', dict(zlay=2, dir=side(), timer=self.random() // 32)

    def n_foot(self, v, x, y, side):
        return 'FOOT', dict(y=y - 0x300)

    def c_inch(self, a, b):
        if not b or b['kind'] != 'inchworm':
            return
        if a['user1'] != self.last & 255:
            a['user1'], a['user2'] = self.last & 255, 0
        a['user2'] += 1
        if a['user2'] == 11:
            self.snd(45)
            a['y'] -= 0x500
            a['kind'] = 'foot'
            self.as_object(a, self.setact2, 'FOOT')
            for x, y in ((-0x80, 0x100), (0x100, 0x180), (0x280, 0x100), (0, -0x80)):
                self.setact(self.newobj(x=a['x'] + x, y=a['y'] + y, zlay=3), 'POOF0')
            self.obs[:] = [o for o in self.obs if o['kind'] != 'inchworm']

    # ---- treasure eaters
    def n_smirky(self, v, x, y, side):
        return 'SMIRK0', dict(y=y - 0x180, zlay=3, dir=side())

    def goodie(self, x, y):
        m = self.misc(x, y) & 127
        return m == 4 or 21 <= m <= 28

    def t_smirk(self):
        self.act = 'SMJUMP0'
        up = any(o['kind'] == 'item' and o['on'] == ON and o['x2'] > self.x1 and o['x1'] < self.x2 and o['y2'] < self.y1 < o['y2'] + 0x300 for o in self.obs)
        if up or any(self.goodie(x, y) for y in range((self.y1 >> 8) - 3, self.y1 >> 8) for x in range(self.x1 >> 8, (self.x2 >> 8) + 1)):
            self.velx, self.vely = 0, -48
        elif self.user1 >= 2:
            self.act = 'SMTELE0'
        else:
            x, y = (self.xm >> 8) + 4 * self.dir, (self.y2 >> 8) - 2
            if not any(self.k.top[self.tile(x, q)] for q in range(y, y + 4)):
                self.user1 += 1
                if self.user1 == 2:
                    self.act = 'SMTELE0'
                    self.snd(30)
                    return
                self.dir = -self.dir
            self.velx, self.vely = 20 * self.dir, -24

    def t_teleport(self):
        self.user1 = 0
        for o in self.obs:
            if o['kind'] == 'item':
                self.x, self.y = o['x'] - 0x80, o['y']
                return self.setact1('SMHERE0')
        self.act = None

    def stop(self, a, b, act, vely):
        """shot b stuns a, and it goes up by vely"""
        self.shothit(b)
        a.update(user1=0, user2=0, was=a['kind'])
        self.as_object(a, self.setact2, act)
        a.update(kind='stunned', vely=a['vely'] + vely)

    def c_smirk(self, a, b):
        if b and b['kind'] == 'item':
            b.update(kind='friend', zlay=3)
            self.as_object(b, self.setact2, 'STOLEN0')
            self.snd(29)
        elif b and b['kind'] == 'shot':
            self.stop(a, b, 'SMIST0', -16)

    def d_smirk(self):
        for y in range(self.y1 >> 8, (self.y2 >> 8) + 1):
            for x in range(self.x1 >> 8, (self.x2 >> 8) + 1):
                if self.goodie(x, y):
                    self.change(x, y, 0)
                    self.as_object(self.newobj(x=x * 256, y=y * 256, zlay=3, clip=0, on=SEEN), self.setact2, 'STOLEN0')
        if self.topti:
            self.setact2('SMIRK0')
        if self.leftti or self.rightti:
            self.user1 += 1
            self.dir, self.velx = -self.dir, 0
        if self.topti:
            self.vely = 0

    # ---- mimrocks
    def n_mimrock(self, v, x, y, side):
        return 'MIMR', dict(y=y - 0xD0, zlay=3, dir=1)

    def t_mimwait(self):
        k = self.K
        way = -1 if k['x'] < self.x else 1
        if abs(self.y2 - k['y2']) <= 0x500 and abs(self.x - k['x']) > 0x300 and k['dir'] == way:
            self.dir, self.act = way, 'MIMW0'

    def t_mimwalk(self):
        k = self.K
        if abs(self.y2 - k['y2']) > 0x500 or self.dir != k['dir']:
            self.act = 'MIMR'
        elif abs(self.x - k['x']) < 0x400:
            self.velx, self.vely = 20 * self.dir, -40
            self.ny, self.act = -40 * self.tt, 'MIMJ0'

    def c_mim(self, a, b):
        if b and b['kind'] == 'shot':
            self.stop(a, b, 'MIMST0', -16)

    def c_mimjump(self, a, b):
        if b is None:
            return self.kill()
        self.c_mim(a, b)

    def d_mimjump(self):
        if self.topti:
            self.vely = -20
            self.snd(15)
            self.setact2('MIMB')
        if self.leftti or self.rightti:
            self.velx = 0
        if self.topti or self.botti:
            self.vely = 0

    def d_mimland(self):
        if self.topti:
            self.snd(15)
            self.setact2('MIMR')
        if self.leftti or self.rightti:
            self.velx = 0
        if self.topti:
            self.vely = 0

    # ---- the dopefish, the small fish
    def n_dopefish(self, v, x, y, side):
        return 'DOPE0', dict(y=y - 0x300, zlay=2, clip=2, dir=side())

    def n_schoolfish(self, v, x, y, side):
        return 'FISH0', dict(clip=2, dir=1)

    def t_fish(self):
        self.swimto(10)

    def d_fish(self):
        if self.botti or self.topti:
            self.user1 = self.user1 or 1
        if self.rightti or self.leftti:
            self.velx, self.dir, self.user1 = 0, -self.dir, 1
        if not self.botti and not self.topti:
            self.user1 = 0

    def c_dope(self, a, b):
        if b is None:
            self.eaten, self.clip = True, 0
            self.snd(23)
            self.setact2('EATEN')
            b = 'keen'
            xm = self.xm
        elif b['kind'] == 'schoolfish':
            self.as_object(b, self.setact2, 'FISHEAT')
            xm = b['xm']
        else:
            return
        a.update(user2=a['x'], user3=a['y'], prey=b, dir=-1 if xm < a['xm'] else 1)
        self.as_object(a, self.setact2, 'DOPEEAT')
        a['clip'] = 0

    def goto(self, dx, dy):
        """by dx, dy, 32 a tic; True: there"""
        d = 32 * self.tt
        self.nx, self.ny = max(-d, min(d, dx)), max(-d, min(d, dy))
        return (self.nx, self.ny) == (dx, dy)

    def t_eat(self):
        p = self.K if self.prey == 'keen' else self.prey
        if self.goto(p['x2'] + 0x20 - self.x2 if self.dir == 1 else p['x1'] - 0x20 - self.x1, p['y'] - 0x100 - self.y):
            if p is self.K:
                p.update(act='EATEN1', timer=0, chunk=None, vis=True)
                self.nx = self.ny = 0
            else:
                self.drop(p)
            self.act = 'BURP0'

    def t_back(self):
        if self.goto(self.user2 - self.x, self.user3 - self.y):
            self.act, self.clip = 'DOPE0', 2

    def t_burp(self):
        self.setact(self.newobj(x=self.x + 0x380, y=self.y + 0x200, zlay=3, on=SEEN, clip=0, velx=4, vely=-20), 'DBUB0')
        self.snd(42)

    def t_dbub(self):
        self.t_glide()
        if self.random() < self.tt * 16:
            self.velx = -self.velx
        if self.y < 0x300:
            self.act = None

    def t_eaten(self):
        self.dead = True

    # ---- sprites, mines, the princess, dart guns, the wetsuit
    def n_sprite(self, v, x, y, side):
        return 'SPRITE', dict(clip=0, user1=y, dir=1)

    def level_with(self):
        return self.K['y1'] < self.y2 and self.K['y2'] > self.y1

    def t_float(self):
        self.vely, way = self.limited(self.vely, self.diry, 8)
        self.ny += way
        if self.user1 - self.y > 0x20:
            self.diry = 1
        if self.y - self.user1 > 0x20:
            self.diry = -1

    def t_sprite(self):
        self.t_float()
        if self.level_with():
            self.dir, self.act = -1 if self.K['x'] < self.x else 1, 'SPRITEA'

    def t_aim(self):
        if self.level_with():
            self.act = 'SPRITES'

    def t_spit(self):
        self.snd(4)
        self.setact(self.newobj(x=self.x, y=self.y + 0x80, kind='other', on=SEEN, dir=self.dir), 'SPIT0')
        self.snd(38)

    def d_missile(self):
        if self.topti or self.botti or self.leftti or self.rightti:
            self.act = None

    def n_mine(self, v, x, y, side):
        return 'MINE', dict(on=ALWAYS, dir=(0, 1, 0, -1)[v - 69], diry=(-1, 0, 1, 0)[v - 69])

    def c_mine(self, a, b):
        if b is None:
            self.as_object(a, self.setact2, 'MINEX0')
            self.snd(37)
            self.kill()

    def n_lindsey(self, v, x, y, side):
        return 'LINDS0', dict(y=y - 0x100, user1=y - 0x100)

    def n_dart(self, v, x, y, side):
        d = (v - 53 if v < 57 else v - 79) & 3
        dx, dy, s = cr.GUNS[d]
        return 'DARTGUN', dict(x=x + dx, y=y + dy, clip=0, user1=d, user2=s, chunk=s - mk.ck.SPRITES[0], diry=0)

    def t_dart(self):
        d = self.user1
        self.setact(self.newobj(x=self.x, y=self.y, kind='other', on=SEEN, dir=(0, 1, 0, -1)[d], diry=(-1, 0, 1, 0)[d]), ('DARTU0', 'DARTH0', 'DARTD0', 'DARTH0')[d])
        self.snd(41)

    def n_wetsuit(self, v, x, y, side):
        return 'WETSUIT', dict(y=y - 0x100)

    def c_wetsuit(self, a, b):
        if b is None and self.topti:
            self.leave = self.wetsuit = True
            self.snd(45)

    # ---- platforms: ck_obj.c
    def block(self, x, y):
        return y < self.lv.h and self.info[y * self.lv.w + x] == 0x1F

    def t_axis(self):
        if self.nx or self.ny:
            return
        self.nx, self.ny = self.dir * 12 * self.tt, self.diry * 12 * self.tt
        if self.dir:
            e = self.x2 if self.dir == 1 else self.x1
            n = e + self.nx
            if e >> 8 != n >> 8 and self.block(n >> 8, self.y1 >> 8):
                self.nx += -(n & 255) if self.dir == 1 else -n & 255
                self.dir = -self.dir
        else:
            e = self.y2 if self.diry == 1 else self.y1
            n = e + self.ny
            if e >> 8 != n >> 8 and self.block(self.x1 >> 8, n >> 8):
                if self.block(self.x1 >> 8, (n >> 8) - 2 * self.diry):
                    self.vis, self.ny = True, 0
                else:
                    self.ny += -(n & 255) if self.diry == 1 else 256 - (n & 255)
                    self.diry = -self.diry

    def t_fpsit(self):
        if self.plat is self.me:
            self.ny, self.vely = self.tt * 16, 0
            if self.y + self.ny - self.user1 >= 0x80:
                self.act = 'FPLAT1'

    def t_fpfall(self):
        self.gravhigh()
        n = self.y2 + self.ny >> 8
        if self.y2 >> 8 != n and self.block(self.x1 >> 8, n):
            self.ny = 255 - (self.y2 & 255)
            if self.plat is not self.me:
                self.act = 'FPLAT2'

    def t_fprise(self):
        if self.plat is self.me:
            self.vely, self.act = 0, 'FPLAT1'
        elif self.y <= self.user1:
            self.ny, self.act = self.user1 - self.y, 'FPLAT0'

    # ---- ck4_misc.c: swimming
    def random(self):
        self.rndix = self.rndix + 1 & 255
        return self.rnd[self.rndix]

    def t_swim(self):
        left, up = self.velx < 0, self.vely < 4
        self.bubt += self.tt
        if self.bubt > 60:
            self.bubt = 0
            self.bub.append([self.x + (0 if self.dir == -1 else 0x180), self.y, 4, 'BUB%d' % (self.random() // 64)])
            self.nx = self.ny = 0                       # (making the bubble clears them)
            self.snd(36)
        if self.jmpp and not self.jmpw:
            self.jmpw = 1
            self.velx = self.xdir * 18 or self.velx
            self.vely = self.ydir * 18 or self.vely
            self.act = NAMES[self.acts[self.act][8]]
        self.dir = self.xdir or self.dir
        drag = lambda v, m: -3 if v > 12 else -1 if v > m else 1 if v > -12 else 3
        for t in self.ticks():
            if not t & 7:
                self.velx += drag(self.velx, 0) + 2 * self.xdir
                if not self.xdir and (self.velx < 0) != left:
                    self.velx = 0
                self.vely += drag(self.vely, 4) + 2 * self.ydir
                if not self.ydir and self.vely > 4 and up:
                    self.vely = 0
            self.nx += self.velx
            self.ny += self.vely

    def d_swim(self):
        if self.rightti or self.leftti:
            self.velx = 0
        if self.topti and self.vely > 0 or self.botti and self.vely < 0:
            self.vely = 0

    def fullclip(self):
        """CK_PhysFullClipToWalls"""
        nx = self.nx = max(-239, min(239, self.nx))
        ny = self.ny = max(-239, min(239, self.ny))
        oldy = self.y
        self.x += nx
        self.y += ny
        self.vis = True
        self.topti = self.botti = self.leftti = self.rightti = 0

        def side():
            if nx > 0:
                self.leftti = 1
            else:
                self.rightti = 1
        if self.stuck():
            self.x -= nx
            if not self.stuck():
                side()
            else:
                if ny > 0:
                    self.topti = 1
                else:
                    self.botti = 1
                self.x += nx
                self.y -= ny
                if self.stuck():
                    self.x -= nx
                    side()
        self.deltay += self.y - oldy
        self.hitbox()
        self.box = not self.iskeen

    def stuck(self):
        w, h = (0x280, 0x180) if self.iskeen else cr.BOXES[self.kind]
        return any(self.solid(x, y) for y in range(self.y >> 8, (self.y + h >> 8) + 1)
                   for x in range(self.x >> 8, (self.x + w >> 8) + 1))

    def bubbles(self):
        sx, sy, out = self.scrx >> 8, self.scry >> 8, []
        for b in self.bub:
            if not (sx - 4 <= b[0] + 112 >> 8 and b[0] >> 8 <= sx + 24 and sy - 4 <= b[1] + 112 >> 8 and b[1] >> 8 <= sy + 17):
                continue
            y = b[1]
            b[0] += b[2] * self.tt
            b[1] -= 24 * self.tt
            if self.random() < 16 * self.tt:
                b[2] = -b[2]
            if y >= 0x300:
                out.append(b)
        self.bub = out

    # ---- id_rf.c: animated tiles, in the 21 x 14 tiles of the buffer only
    def look(self):
        """cells that came into the buffer join the list, the others leave it"""
        v = (self.scrx >> 8, self.scry >> 8)
        if v != self.view:
            old, self.view, self.shown = self.shown, v, {}
            for y in range(v[1], v[1] + 14):
                for x in range(v[0], v[0] + 21):
                    i = y * self.lv.w + x
                    if i in old:
                        self.shown[i] = old[i]
                    elif self.cells[i]:
                        p = self.timers[self.cells[i] - 1][0]
                        t = (self.back, self.fore)[p][i]
                        if (self.k.back_next, self.k.fore_next)[p][t] and (self.k.back_time, self.k.fore_time)[p][t]:
                            self.shown[i] = t

    def animate(self):
        for t in self.timers:
            t[2] -= self.tt
            if t[2] <= 0:
                t[1] += (self.k.back_next, self.k.fore_next)[t[0]][t[1]]
                t[2] += (self.k.back_time, self.k.fore_time)[t[0]][t[1]]
        for i, t in self.shown.items():
            p, now, _ = self.timers[self.cells[i] - 1]
            if now != t:
                self.shown[i] = (self.back, self.fore)[p][i] = now

    # ---- the map: CK_SpawnMapKeen, CK_MapLevelMarkAsDone
    def mapstart(self):
        if self.mappos:
            self.x, self.y = self.mappos
        else:
            self.x, self.y = self.start[0] * 256, self.start[1] * 256
        self.dir = self.diry = self.topti = self.user3 = 0
        self.entered = None
        if self.foot:
            self.zlay, self.clip = 3, 0
            tx, ty, self.user1 = (0x1E00, 0x3700, 280) if self.x < 0x1400 else (0x1000, 0x2F00, 140)
            q = lambda a: int(a / self.user1) + 1
            self.velx, self.vely = q(tx - self.x), q(ty - self.y)
            self.setact1('MFOOT0')
        else:
            self.user1, self.user2, self.user3, self.chunk = 6, 3, 0, cr.MSTAND - mk.ck.SPRITES[0]
            self.clip = 1
            self.setact1('MSTART')
        self.foot = False
        self.centre()
        self.obs, w = [], self.lv.w
        i = self.info.index(33)
        self.newobj(x=i % w, y=i // w, on=ALWAYS, act='MIR0', kind='mirage')
        for i, v in enumerate(self.info):
            if v & 255 in self.done and 1 <= v & 255 <= 17:
                self.info[i] = 0
                if v >> 8 == 0xD0:
                    self.fore[i] = 0
                elif v >> 8 == 0xF0:
                    self.flag(i % w * 256 + 0x60, i // w * 256, v & 255 == self.last)
        self.look()

    def flag(self, x, y, thrown):
        """CK_MapFlagSpawn, CK_FlippingFlagSpawn"""
        if not thrown:
            return self.setact(self.newobj(x=x, y=y - 0x1E0, clip=0, zlay=3, timer=self.random() // 16, kind='flag'), 'FLAG0')
        fx, fy = self.x - 256, self.y - 256
        if self.mappos:
            fx, fy = self.mappos[0] - 256, self.mappos[1] - 256
        o = self.newobj(x=fx, y=fy, clip=0, zlay=3, on=ALWAYS, kind='flag', user1=x, user2=y - 0x260)
        q, self.path = lambda a, b: int(a / b), []
        for i in range(30):
            up = i * 0x30 if i < 10 else i * 16 + 0x140 if i < 15 else (20 - i) * 16 + 0x1E0 if i < 20 else (29 - i) * 0x30
            self.path.append((fx + q((x - fx) * min(i, 24), 24), fy + q((y - 0x260 - fy) * i, 30) - up))
        self.setact(o, 'FLIP0')

    def t_fthrown(self):
        self.act = 'FLIPA0'
        self.snd(43)

    def t_ffall(self):
        self.user3 = min(58, self.user3 + self.tt)
        self.x, self.y = self.path[self.user3 // 2]
        self.vis = True

    def t_fland(self):
        self.x, self.y = self.user1, self.user2 + 0x80
        self.snd(44)

    def t_mirage(self):
        k = self.K
        if self.act == 'MIR0B' and k['x2'] >> 8 >= self.x and k['x1'] >> 8 <= self.x + 5 and k['y1'] >> 8 >= self.y and k['y2'] >> 8 <= self.y + 4:
            self.act = 'MIR7'                           # it goes on while he is there
            return
        w, sx = self.lv.w, cr.MIRAGE[self.act]
        for y in range(4):
            for x in range(6):
                a, b = (60 + y) * w + sx + x, (self.y + y) * w + self.x + x
                assert self.back[a] == self.back[b] and not self.cells[a] and not self.cells[b]
                self.fore[b], self.info[b] = self.fore[a], self.info[a]

    def enter(self):
        """CK_ScanForLevelEntry"""
        for y in range(self.y1 >> 8, (self.y2 >> 8) + 1):
            for x in range(self.x1 >> 8, (self.x2 >> 8) + 1):
                v = self.info[y * self.lv.w + x]
                if 0xC001 <= v <= 0xC012:
                    self.mappos, self.entered, self.leave = (self.x, self.y), v - 0xC000, True      # (the last one counts)
        if self.leave:
            self.snd(12)

    def compass(self):
        """0 north, 1 north-east ... 7 north-west"""
        return {(0, -1): 0, (1, -1): 1, (1, 0): 2, (1, 1): 3, (0, 1): 4, (-1, 1): 5, (-1, 0): 6, (-1, -1): 7}.get((self.xdir, self.ydir))

    def t_mstill(self):
        if self.compass() is not None:
            self.act, self.user2 = 'MWALK', 0
            self.t_mwalk()
        if self.jmpp or self.pogp or self.shtp:
            self.enter()

    def t_mwalk(self):
        if self.user3 == 0:
            self.dir, self.diry = self.xdir, self.ydir
            if self.jmpp or self.pogp or self.shtp:
                self.enter()
            if self.compass() is None:
                self.act, self.chunk = 'MSTART', cr.MWALKS[self.user1] + 2 - mk.ck.SPRITES[0]
                return
            self.user1 = self.compass()
        else:
            self.user3 = max(0, self.user3 - 4)
        self.user2 = (self.user2 + 1) % 4
        if self.user2 & 1:
            self.snd(self.user2 // 2)
        self.chunk = cr.MWALKS[self.user1] + (1, 2, 0, 2)[self.user2] - mk.ck.SPRITES[0]

    def t_mswim(self):
        if self.user3:
            self.user3 = max(0, self.user3 - 6)
        else:
            self.dir, self.diry = self.xdir, self.ydir
            if self.compass() is not None:
                self.user1 = self.compass()
        self.chunk = cr.MSWIMS[self.user1] + self.user2 - mk.ck.SPRITES[0]
        self.user2 ^= 1
        self.snd(27 - self.user2)

    def t_mfoot(self):
        self.user1 -= self.tt
        self.nx, self.ny = self.velx * self.tt, self.vely * self.tt
        if self.user1 <= 0:
            self.nx += self.velx * self.user1
            self.ny += self.vely * self.user1
            self.zlay, self.user1, self.user2, self.user3, self.dir, self.diry, self.clip = 1, 6, 3, 0, 0, 0, 1
            self.act, self.chunk = 'MSTART', cr.MSTAND - mk.ck.SPRITES[0]

    def water(self):
        """CK4_MapMiscFlagsCheck"""
        if self.user3:
            return
        m = self.misc(self.xm >> 8, self.y1 + (self.y2 - self.y1) // 2 >> 8)
        if m not in (11, 12, 13, 14):
            return
        if not self.wetsuit:
            self.snd(14)
            self.nx, self.ny, self.dir, self.diry = -self.deltax, -self.deltay, 0, 0
            return self.phys()
        self.user1 = (4, 6, 0, 2)[m - 11]               # down the bank; in the water: up
        if self.act == 'MSWIM':
            self.user1 ^= 4
        self.dir, self.diry = {0: (0, -1), 2: (1, 0), 4: (0, 1), 6: (-1, 0)}[self.user1]
        self.user2, self.user3 = 0, 18
        self.setact2('MWALK' if self.act == 'MSWIM' else 'MSWIM')

    # ---- cameras: CK_CentreCamera, CK_MapCamera, CK_NormalCamera
    def centre(self):
        self.scrypx = 140
        self.scrx = min(max(self.x - 152 * 16, 0x200), self.maxx * 256)
        self.scry = min(max(self.y - 80 * 16 if self.map else self.y2 - 140 * 16, 0x200), self.maxy * 256)
        for name, blocks, size in (('scrx', self.cols, 20), ('scry', self.rows, 13)):
            s = getattr(self, name) >> 8
            for b in blocks:                            # one in the picture: to its nearer side
                if s <= b <= s + size:
                    setattr(self, name, (b + 1 if b <= s + size // 2 else b - size) * 256)
                    break

    def scroll(self, dx, dy):
        for name, d, blocks, size in (('scrx', dx, self.cols, 20), ('scry', dy, self.rows, 13)):
            d = max(-255, min(255, d))
            if d:
                s = getattr(self, name) + d
                for b in blocks:
                    if d > 0 and s >> 8 == b - size:
                        s = b - size << 8
                        break
                    if d < 0 and s >> 8 == b:
                        s = b + 1 << 8
                        break
                setattr(self, name, s)

    def mapcam(self):
        if self.still:
            return
        sx, sy = self.scrx, self.scry
        dx = self.x1 - sx - 144 * 16 if self.x1 < sx + 144 * 16 else self.x2 + 16 - sx - 192 * 16 if self.x2 > sx + 192 * 16 else 0
        dy = self.y1 - sy - 80 * 16 if self.y1 < sy + 80 * 16 else self.y2 - sy - 112 * 16 if self.y2 > sy + 112 * 16 else 0
        self.scroll(dx, dy)

    def camera(self):
        if self.still:
            return
        if self.x1 < 0x200 or self.x2 > (self.maxx + 20) * 256:
            self.leave = True
            return
        if self.y2 > (self.maxy + 13) * 256:
            self.y -= self.y2 - (self.maxy + 13) * 256
            self.snd(20)
            return self.kill()
        dx = dy = 0
        if self.x < self.scrx + 144 * 16:
            dx = self.x - self.scrx - 144 * 16
        elif self.x > self.scrx + 192 * 16:
            dx = self.x - self.scrx - 192 * 16
        if self.act == 'LOOKU2':
            n = min(self.tt, 167 - self.scrypx)
            self.scrypx += n
            dy = -16 * n
        elif self.act == 'LOOKD3':
            n = min(self.tt, self.scrypx - 33)
            self.scrypx -= n
            dy = 16 * n
        if self.clip and not self.topti:
            self.scrypx = 140
        elif self.act not in ('PULL1', 'PULL2', 'PULL3', 'PULL4'):
            dy += self.deltay
            d = self.y2 - (self.scry + dy + 16 * self.scrypx)
            n = abs(d)
            n = max(min(n >> 3, 48) * self.tt, min(16, n))
            dy += n if d > 0 else -n
        if self.y2 < self.scry + dy + 32 * 16:
            dy += self.y2 - (self.scry + dy + 32 * 16)
        if self.y2 > self.scry + dy + 168 * 16:
            dy += self.y2 - (self.scry + dy + 168 * 16)
        self.scroll(dx, dy)
