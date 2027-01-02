"""creatures.py - what moves in Keen 4's levels besides Keen: creatures and platforms.

Names and rules follow Omnispeak (David Gow and others, GPL v2 or later: ck4_obj1.c
to ck4_obj3.c, ck_obj.c); where the program itself does something else, it is right. Pictures, times and speeds are read from the action table in
the player's own KEEN4E.EXE, at the addresses below.

CREATURES: {name: (numbers in the map's third plane that place it: {number: lowest
difficulty 0-2}, actions: [(name, address, think, draw, touch)])}. An action of more than
255 tics is there twice: the port's timers are bytes.
"""


def chain(name, adr, n, think='none', draw='none', col='none'):
    """n actions in a row in the table, all alike"""
    return [('%s%d' % (name, i), adr + 30 * i, think, draw, col) for i in range(n)]


CREATURES = {
    'slug': ({22: 0, 43: 1, 44: 2}, [
        ('SLUG0', 0x2012, 'none', 'walk3', 'slug'), ('SLUG1', 0x2030, 'slug', 'walk3', 'slug'), ('SLUGSQ', 0x204E, 'slime', 'walk3', 'slug'),
        ('SLUGST0', 0x206C, 'fall', 'stunned', 'none'), ('SLUGST1', 0x208A, 'fall', 'stunned', 'none'),
        ('SLIME0', 0x20A8, 'none', 'none', 'lethal'), ('SLIME0B', 0x20A8, 'none', 'none', 'lethal'), ('SLIME1', 0x20C6, 'none', 'none', 'none')]),
    'mushroom': ({21: 0}, chain('MUSH', 0x20E4, 2, 'mush', 'mush', 'deadly')),
    'skypest': ({8: 0, 45: 1, 46: 2}, chain('SKY', 0x2486, 2, 'sky', 'sky', 'sky') + [('SKYSQ', 0x24C2, 'none', 'none', 'none')] +
                chain('SKYP', 0x24E0, 16, col='skyrest') + [('SKYP16', 0x26C0, 'skyoff', 'none', 'skyrest')]),
    'worm': ({7: 0, 51: 1, 52: 2}, [
        ('WORM', 0x26DE, 'worm', 'walk2', 'none'), ('WORMP0', 0x26FC, 'none', 'none', 'shot'), ('WORMP1', 0x271A, 'none', 'none', 'shot'),
        ('WORMP2', 0x2738, 'wormleft', 'none', 'shot'), ('WORMP3', 0x2756, 'none', 'none', 'shot'), ('WORMP4', 0x2774, 'none', 'none', 'shot'),
        ('WORMP5', 0x2792, 'none', 'none', 'shot'), ('WORMP6', 0x27B0, 'wormright', 'none', 'shot'), ('WORMP7', 0x27CE, 'search', 'none', 'none')] +
        chain('WORMB', 0x27EC, 5, col='worm') + [('WORMST', 0x2882, 'fall', 'stunned', 'none')]),
    'bounder': ({12: 0}, chain('BOUND', 0x2F12, 2, 'fall', 'bounder', 'bounder') + chain('BOUNDH', 0x2F4E, 2, 'fall', 'bounder', 'bounder') +
                chain('BOUNDST', 0x2F8A, 2, 'fall', 'stunned')),
    'lick': ({14: 0, 47: 1, 48: 2}, [
        ('LICK0', 0x2FC6, 'lick', 'none', 'lickshot'), ('LICK1', 0x2FE4, 'fall', 'lick', 'lickshot'), ('LICK2', 0x3002, 'fall', 'lick', 'lickshot'),
        ('LICK3', 0x3020, 'none', 'none', 'lickshot')] + chain('LICKF', 0x303E, 8, col='lick') + chain('LICKST', 0x312E, 2, 'fall', 'stunned')),
    'plat': ({27: 0, 28: 0, 29: 0, 30: 0}, [('PLAT', 0x316A, 'axis', 'none', 'none')]),
    'fallplat': ({32: 0}, [('FPLAT0', 0x3188, 'fpsit', 'none', 'none'), ('FPLAT1', 0x31A6, 'fpfall', 'none', 'none'),
                           ('FPLAT2', 0x31C4, 'fprise', 'none', 'none')]),
    'council': ({4: 0}, chain('COUNC', 0x1FB8, 2, 'council', 'walk2') + [('COUNCP', 0x1FF4, 'none', 'none', 'none')]),
    'egg': ({13: 0}, [('EGG', 0x2120, 'none', 'none', 'egg'), ('SHELL', 0x213E, 'none', 'none', 'none')] + chain('CHIP', 0x215C, 3, 'fall', 'chip')),
    'bird': ({77: 1, 78: 2}, [('BIRD', 0x21B6, 'none', 'bird', 'birdrest')] + chain('BIRDW', 0x21D4, 3, 'none', 'bird', 'bird') +
             [('BIRDW3', 0x222E, 'birdwalk', 'bird', 'bird')] + chain('BIRDF', 0x224C, 4, 'birdfly', 'birdfly', 'bird') +
             [('BIRDST', 0x22E2, 'fall', 'none', 'birdrest')] + chain('BIRDR', 0x2300, 3, col='birdrest') + [('BIRDR3', 0x235A, 'birdup', 'none', 'birdrest')]),
    'arachnut': ({20: 0, 73: 1, 74: 2}, chain('ARACH', 0x2378, 3, 'none', 'walk2', 'arach') + [('ARACH3', 0x23D2, 'arach', 'walk2', 'arach')] +
                 chain('ARAST', 0x23F0, 5, col='arachst')),
    'cloud': ({9: 0}, [('CLOUD', 0x28A0, 'none', 'none', 'cloud'), ('CLOUDUP', 0x28BE, 'none', 'cloud', 'none'), ('CLOUDM', 0x28DC, 'cloud', 'cloud', 'none'),
                       ('CLOUDC', 0x28FA, 'cloudaim', 'cloud', 'none'), ('CLOUDG', 0x2918, 'glide', 'cloud', 'none')] + chain('CLOUDS', 0x2936, 3) +
              [('CLOUDS3', 0x2990, 'bolt', 'none', 'none')] + chain('CLOUDT', 0x29AE, 5) + chain('BOLT', 0x2A44, 6, col='lethal')),
    'berkeloid': ({5: 0, 49: 1, 50: 2}, chain('BERK', 0x2AF8, 4, 'berk', 'berk', 'deadly') + chain('BERKT', 0x2B70, 5, 'show', 'hover', 'deadly') +
                  [('BERKT5', 0x2C06, 'throw', 'hover', 'deadly')] + chain('BERKU', 0x2C24, 5, 'show', 'hover', 'deadly') + [('BERKU5', 0x2CBA, 'thrown', 'hover', 'deadly')] +
                  chain('FIRE', 0x2CD8, 2, 'fall2', 'fire', 'lethal') + chain('FIREG', 0x2D14, 9, col='deadly')),
    'inchworm': ({11: 0}, chain('POOF', 0x2E22, 4) + chain('INCH', 0x2E9A, 2, 'arach', 'walk2', 'inch')),
    'foot': ({10: 0}, [('FOOT', 0x2EF4, 'none', 'none', 'none')]),
    'smirky': ({18: 0}, [('SMIRK0', 0x31E2, 'none', 'none', 'smirk'), ('SMIRK1', 0x3200, 'smirk', 'none', 'smirk')] + chain('SMTELE', 0x321E, 3, col='smirk') +
               [('SMTELE3', 0x3278, 'teleport', 'none', 'smirk')] + chain('SMHERE', 0x3296, 4, col='smirk') + chain('SMJUMP', 0x330E, 4, 'fall2', 'smirk', 'smirk') +
               chain('SMIST', 0x3386, 2, 'fall', 'stunned') + chain('STOLEN', 0x33C2, 4)),
    'mimrock': ({19: 0}, [('MIMR', 0x343A, 'mimwait', 'walk2', 'none')] + chain('MIMW', 0x3458, 6, 'mimwalk', 'walk2', 'mim') +
                chain('MIMJ', 0x350C, 3, 'fall2', 'mimjump', 'mimjump') + [('MIMB', 0x3566, 'fall', 'mimland', 'mim')] + chain('MIMST', 0x3584, 2, 'fall', 'stunned')),
    'dopefish': ({15: 0, 87: 1, 88: 2}, chain('DOPE', 0x35C0, 2, 'fish', 'fish', 'dope') + [
        ('DOPEEAT', 0x35FC, 'eat', 'none', 'none'), ('BURP0', 0x361A, 'none', 'none', 'none'), ('BURP1', 0x3638, 'burp', 'none', 'none'),
        ('BURP2', 0x3656, 'none', 'none', 'none'), ('BURP3', 0x3674, 'back', 'none', 'none'), ('EATEN', 0x36B0, 'none', 'none', 'none'),
        ('EATEN1', 0x36CE, 'eaten', 'none', 'none')] + chain('DBUB', 0x36EC, 4, 'dbub')),
    'schoolfish': ({16: 0}, [('FISHEAT', 0x3692, 'none', 'none', 'none')] + chain('FISH', 0x3764, 2, 'fish', 'fish')),
    'sprite': ({17: 0, 23: 1, 24: 2}, [('SPRITE', 0x37A0, 'sprite', 'none', 'lethal'), ('SPRITEA', 0x37BE, 'aim', 'none', 'lethal'),
                                       ('SPRITES', 0x37DC, 'spit', 'none', 'lethal'), ('SPRITET', 0x37FA, 'none', 'none', 'lethal')] +
               chain('SPIT', 0x3818, 4, 'none', 'missile', 'lethal')),
    'mine': ({69: 0, 70: 0, 71: 0, 72: 0}, [('MINE', 0x3890, 'axis', 'none', 'mine')] + chain('MINEX', 0x38AE, 2)),
    'lindsey': ({6: 0}, chain('LINDS', 0x38EA, 4, 'float')),
    'dart': (dict([(v, 0) for v in range(53, 57)] + [(v, 1) for v in range(79, 83)] + [(v, 2) for v in range(83, 87)]),
             [('DARTGUN', 0x3962, 'dart', 'none', 'none')] + chain('DARTH', 0x3980, 2, 'none', 'missile', 'lethal') + chain('DARTU', 0x39BC, 2, 'none', 'missile', 'lethal') +
             chain('DARTD', 0x39F8, 2, 'none', 'missile', 'lethal')),
    'wetsuit': ({35: 0}, [('WETSUIT', 0x3A34, 'none', 'none', 'wetsuit')]),
    # the map (level 0): Keen there, the flags of finished levels, the city that comes and goes
    'mapkeen': ({3: 0}, chain('MFOOT', 0x1492, 2, 'mfoot') + [('MSWIM', 0x14CE, 'mswim', 'none', 'none'), ('MSTART', 0x14EC, 'mstill', 'none', 'none'),
                         ('MSTARTB', 0x14EC, 'mstill', 'none', 'none')] + chain('MWAVE', 0x150A, 4, 'mstill') + [('MWAVE4', 0x1582, 'mwalk', 'none', 'none'),
                         ('MWALK', 0x15A0, 'mwalk', 'none', 'none')]),
    'flag': ({}, chain('FLAG', 0x15EE, 4) + [('FLIP0', 0x1666, 'fthrown', 'none', 'none')] + chain('FLIPA', 0x1684, 5, 'ffall') + [('FLIP6', 0x171A, 'fland', 'none', 'none')]),
    'mirage': ({33: 0}, [('MIR0', 0x1DFC, 'none', 'none', 'none'), ('MIR0B', 0x1DFC, 'mirage', 'none', 'none'), ('MIR1', 0x1E1A, 'mirage', 'none', 'none'),
                        ('MIR2', 0x1E38, 'mirage', 'none', 'none'), ('MIR3', 0x1E56, 'mirage', 'none', 'none'), ('MIR4', 0x1E74, 'none', 'none', 'none'),
                        ('MIR4B', 0x1E74, 'mirage', 'none', 'none'), ('MIR5', 0x1E92, 'mirage', 'none', 'none'), ('MIR6', 0x1EB0, 'mirage', 'none', 'none'),
                        ('MIR7', 0x1ECE, 'mirage', 'none', 'none')]),
}
# a creature that can turn into, or make, another one
MAPONLY = ('mapkeen', 'flag', 'mirage')                 # they start in their own way
# Keen on the map: the first of his three pictures (walking, walking, standing) for north, north-east, ...; the same in the water (two each)
MWALKS, MSWIMS = (260, 275, 257, 266, 263, 269, 254, 272), (280, 288, 282, 290, 284, 292, 286, 294)
MSTAND = 256
# the mirage: for each of its actions the column of its tiles in the map's row 60 (6 x 4 of them)
MIRAGE = {'MIR0B': 8, 'MIR1': 14, 'MIR2': 20, 'MIR3': 26, 'MIR4B': 20, 'MIR5': 14, 'MIR6': 8, 'MIR7': 2}
WITH = {'mapkeen': ('flag',), 'egg': ('bird',), 'inchworm': ('foot',), 'dopefish': ('schoolfish',)}
# what Keen and the shots have to know about an object: o_kind in objects.inc
KINDS = ('friend', 'item', 'shot', 'plat', 'bounder', 'stunned', 'deadly', 'other', 'berkeloid', 'bird', 'schoolfish', 'dopefish', 'inchworm', 'foot', 'council',
         'lindsey')
KIND = {'mushroom': 'deadly', 'arachnut': 'deadly', 'fallplat': 'plat'}
KIND.update((c, c) for c in KINDS if c in CREATURES)
# where it starts: y from its tile, layer, first action
START = {'slug': (-0x71, 2, 'SLUG0'), 'mushroom': (-0xF1, 0, 'MUSH0'), 'skypest': (0, 0, 'SKY0'), 'worm': (0x8F, 0, 'WORM'),
         'bounder': (-0x80, 0, 'BOUND0'), 'lick': (0, 2, 'LICK2'), 'plat': (0, 0, 'PLAT'), 'fallplat': (0, 0, 'FPLAT0'),
         'council': (-369, 0, 'COUNC0'), 'egg': (-0x71, 2, 'EGG'), 'bird': (-0xF1, 2, 'BIRD'), 'arachnut': (-0x171, 0, 'ARACH0'), 'cloud': (0, 2, 'CLOUD'),
         'berkeloid': (-0x200, 2, 'BERK0'), 'inchworm': (0, 2, 'INCH0'), 'foot': (-0x300, 0, 'FOOT'), 'smirky': (-0x180, 3, 'SMIRK0'), 'mimrock': (-0xD0, 3, 'MIMR'),
         'dopefish': (-0x300, 2, 'DOPE0'), 'schoolfish': (0, 0, 'FISH0'), 'sprite': (0, 0, 'SPRITE'), 'mine': (0, 0, 'MINE'), 'lindsey': (-0x100, 0, 'LINDS0'),
         'dart': (0, 0, 'DARTGUN'), 'wetsuit': (-0x100, 0, 'WETSUIT')}
# a dart gun (up, right, down, left): x, y from its tile, the picture that is its hitbox (nothing is drawn)
GUNS = [(0x90, -0x30, 0x17C), (0x80, 0x50, 0x180), (0x90, 0, 0x17E), (-0x30, 0x70, 0x182)]
# CK_PhysFullClipToWalls: the box of those that swim or fly
BOXES = {'bird': (0x400, 0x200), 'schoolfish': (0x100, 0x80), 'dopefish': (0x580, 0x400)}
JANITOR = 14                            # the level whose council member is none
# pictures besides the actions' own (chunk numbers): the stars over a stunned creature, a platform's flames
STARS, FLAMES = range(164 + 124, 167 + 124), range(485, 491)
# a stunned creature's stars: x, y from its place
STARAT = {'slug': (0, -0x80), 'worm': (0x40, -350), 'bounder': (0x40, -0x80), 'lick': (0, -0x80), 'smirky': (0x80, 0), 'mimrock': (0, 0)}


def who(info):
    """the creatures of a level, from its third plane"""
    here = {c for c, (nums, _) in CREATURES.items() if set(nums) & set(info)}
    for c in list(here):
        here.update(WITH.get(c, ()))
    return [c for c in CREATURES if c in here]
