"""v0.8.3 Furfsky-style 16x16 item sprites: hand-placed pixels, coloured outlines, top-left light.

Each sprite is a 16x16 grid of the INTERIOR only; outlines are added automatically around it, coloured
by the part they wrap. Letters:  1-4 main ramp (dark->light), 5 specular,  a b c accent ramp,  h i j handle ramp,
g = accent glint.  Outline colours come from each ramp's 'o' entry.
"""
from PIL import Image

T = {}
GROUP = {**{k: 'm' for k in '12345'}, **{k: 'a' for k in 'abcg'}, **{k: 'h' for k in 'hij'}}


def H(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def pal(main, acc, hand):
    """main = (o,1,2,3,4,5), acc = (o,a,b,c,g), hand = (o,h,i,j) hex strings."""
    p = {}
    for keys, cols, g in (('o12345', main, 'm'), ('oabcg', acc, 'a'), ('ohij', hand, 'h')):
        for k, c in zip(keys, cols):
            p[(g, k)] = H(c)
    return p


def sprite(rows, p, outline=True, diag=False):
    rows = [r.ljust(16, '.') for r in rows] + ['.' * 16] * (16 - len(rows))
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in GROUP:
                px[x, y] = p[(GROUP[ch], ch)]
    if outline:
        order = {'m': 0, 'a': 1, 'h': 2}
        adds = {}
        for y in range(16):
            for x in range(16):
                if rows[y][x] in GROUP:
                    continue
                best = None
                nb = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (-1, -1), (1, -1), (-1, 1)] if diag else [])
                for dx, dy in nb:
                    X, Y = x + dx, y + dy
                    if 0 <= X < 16 and 0 <= Y < 16 and rows[Y][X] in GROUP:
                        g = GROUP[rows[Y][X]]
                        if best is None or order[g] < order[best]:
                            best = g
                if best:
                    adds[(x, y)] = p[(best, 'o')]
        for (x, y), c in adds.items():
            px[x, y] = c
    return im


# ---------------------------------------------------------------- palettes  (o, 1..5) / (o, a, b, c, g) / (o, h, i, j)
WOOD = ('#2B1A10', '#5A3A22', '#7E5532', '#A3743F')
DARKWOOD = ('#160C10', '#36202A', '#4E3040', '#6A4458')
DRIFT = ('#2E2A24', '#6E665A', '#9C9280', '#C8BDA6', '#E6DCC4', '#FFF8E8')
STONE = ('#22262A', '#4C5458', '#6E787A', '#949E9C', '#BCC6C0', '#EEF4EE')
KELP = ('#14301C', '#2E5E2E', '#4C8A3A', '#7DB84E', '#C8F08A')
TEALG = ('#082A2E', '#137070', '#26B0A0', '#7EEEDC', '#E8FFFA')
CORAL = ('#3A0D18', '#7A2038', '#B13A55', '#DE6A7E', '#FF9EAE', '#FFE6EA')
BONE = ('#3A2A2A', '#A08478', '#C8B0A0', '#EADCCC')
GLOOM = ('#0C0720', '#281A4C', '#3F2D74', '#5C46A0', '#8670CC', '#CBBDF5')
GLOOMH = ('#07040F', '#1A1230', '#2A1E48', '#3C2C64')
CYAN = ('#06303A', '#178C8C', '#3FD8C8', '#A8FFF0', '#F0FFFF')
STEEL = ('#0A1230', '#1E3466', '#30519A', '#4F78C8', '#86AEEA', '#DCEBFF')
STEELH = ('#080C1C', '#1A2244', '#283466', '#3A4C8A')
GOLD = ('#3E2604', '#A06E16', '#DCA42C', '#FFDC6E', '#FFF6CC')
GOLDM = ('#3E2604', '#8A5C12', '#C08A22', '#EBBE46', '#FFE28A', '#FFFCE8')
TEALH = ('#06222A', '#0E4A54', '#1E7A80', '#3FB0A8')
SILVER = ('#1A1830', '#5E5E86', '#9898BE', '#C8CAE6', '#ECEEFF', '#FFFFFF')
VIOLET = ('#1E0838', '#5A1E9A', '#8E44D8', '#C890FF', '#FFFFFF')
MYTHH = ('#0E0818', '#2A1A3E', '#3E2A5A', '#5A4080')

TRIDENTS = {
    'driftwood_trident': ([
        '',
        '..........4...4',
        '.........3...4',
        '........3...3',
        '.......2...3',
        '......2...2...4',
        '.......3.2...3',
        '........b...3',
        '.......b.2.2',
        '......j...1',
        '.....i',
        '....j',
        '...i',
        '..h',
        '.a',
    ], pal(DRIFT, KELP, WOOD)),
    'reefspine_trident': ([
        '',
        '..........5...5',
        '.........4...4',
        '........3...3',
        '.......3...3',
        '.....42...2...5',
        '......2c.2...4',
        '.......bg...3',
        '.......ab2.2',
        '......j...21',
        '.....i......1',
        '....j',
        '...i',
        '..a',
        '.b',
    ], pal(CORAL, TEALG, BONE)),
    'gloomtide_trident': ([
        '',
        '..........45..5',
        '.........4...4',
        '........3...3',
        '.......3...c..4',
        '......2...3...3',
        '.......3.2...3',
        '........b...2',
        '.......a.2.2',
        '......jh..1',
        '.....jh',
        '....jh',
        '...jh',
        '..jh',
        '.ca',
    ], pal(GLOOM, CYAN, GLOOMH)),
    'squall_trident': ([
        '',
        '..........4...5',
        '.........3...4',
        '........3...4',
        '.......2...3',
        '......2...3...4',
        '.......2.2...3',
        '........c...3',
        '.......cb2.2',
        '......jh..1',
        '.....jh',
        '....cb',
        '...jh',
        '..jh',
        '.ba',
    ], pal(STEEL, GOLD, STEELH)),
    'poseidon_trident': ([
        '.........5....5',
        '........4....4',
        '.......4....4',
        '......3....3.....',
        '.....3....3....5',
        '....2c...3....4',
        '.....bcbg3...3',
        '......bgcb..3',
        '.......aj3b3',
        '......jibab',
        '.....ji..a',
        '....ji',
        '...cb',
        '..ji',
        '.ba',
    ], pal(GOLDM, TEALG, TEALH)),
}

PIKES = {
    'barnacle_pike': ([
        '',
        '..............5',
        '............44',
        '...........433',
        '..........4322',
        '.........4321',
        '........b221',
        '.......bc11',
        '......jc',
        '.....i',
        '....jb',
        '...i',
        '..j',
        '.h',
    ], pal(STONE, ('#2A2420', '#8C8070', '#D8CCB4', '#FFF6E0', '#FFFFFF'), WOOD)),
    'coral_polespear': ([
        '',
        '..............5',
        '............44',
        '...........433',
        '..........4322',
        '.........4321',
        '......4.b221',
        '.......3bc11',
        '.......gj2',
        '......ja..1',
        '.....i',
        '....j',
        '...i',
        '..a',
        '.b',
    ], pal(CORAL, TEALG, BONE)),
    'abyssal_pike': ([
        '..............5',
        '.............4',
        '............43',
        '...........432',
        '..........4c21',
        '.........4c21',
        '........3c21',
        '.......cb11',
        '......jgb',
        '.....jh',
        '....jh',
        '...jh',
        '..jh',
        '.ac',
    ], pal(GLOOM, CYAN, GLOOMH)),
    'undertow': ([
        '',
        '..............5',
        '............44',
        '...........433',
        '..........4322',
        '.........4321',
        '........b221.2',
        '.......bc1121',
        '......jc',
        '.....jh',
        '....cb',
        '...jh',
        '..jh',
        '.ba',
    ], pal(STEEL, GOLD, STEELH)),
    'sovereign_pike': ([
        '',
        '..............5',
        '............44',
        '...........433',
        '..........4322',
        '.........4321',
        '.....4..b221',
        '......3cg11',
        '.......cb2',
        '......jb..1',
        '.....jh',
        '....cb',
        '...jh',
        '..jh',
        '.ba',
    ], pal(GOLDM, TEALG, TEALH)),
}

SWORDS = {
    'lord_of_the_sea': ([
        '..............5',
        '............454',
        '...........4c3',
        '..........4c32',
        '.........4c32',
        '........4c32',
        '.......4c32',
        '..b...4332',
        '...c.4321',
        '....cg21',
        '.....cg',
        '....jbcb',
        '...ji..a',
        '..ji',
        '.gb',
    ], pal(SILVER, GOLD, MYTHH)),
}
# the Lord's gem pixels are violet, the gold ramp's glint is not
GEMS = {'lord_of_the_sea': VIOLET[3]}

ROD_STICK = [
    '..............4',
    '.............3',
    '............3',
    '...........2',
    '..........2',
    '.........1',
    '........1',
    '.......j',
    '......i',
    '.....i',
    '....jbc',
    '...ib',
    '..h',
    '.h',
]
ROD_LINE = [(14, y) for y in range(2, 10)] + [(13, 10), (12, 11)]
RODS = {
    'driftwood_rod': (DRIFT, KELP, WOOD, '#D8D0C0', '#C8CCD0'),
    'coral_rod': (CORAL, TEALG, BONE, '#FFD6DE', '#9FE8DA'),
    'abyssal_rod': (GLOOM, CYAN, GLOOMH, '#B8A8E8', '#5EF2E0'),
    'stormcaller_rod': (STEEL, GOLD, STEELH, '#C8DAF8', '#FFDC6E'),
    'poseidon_rod': (GOLDM, TEALG, TEALH, '#FFF0C0', '#7EEEDC'),
    'mythcaller_rod': (SILVER, GOLD, MYTHH, '#E8E4FF', '#C890FF'),
}


def rod(main, acc, hand, line, hook, cast=False):
    im = sprite(ROD_STICK, pal(main, acc, hand))
    if not cast:
        px = im.load()
        for x, y in ROD_LINE:
            px[x, y] = H(line)
        hk = H(hook)
        for x, y in ((11, 12), (11, 13), (12, 13), (13, 12)):
            px[x, y] = hk
        px[10, 11] = H(line)
    return im



# ---------------------------------------------------------------- armour: vanilla iron silhouettes + tier trims
SHOREA = ('#0C2A2A', '#1E5450', '#2F7E72', '#4FA894', '#86D2B8', '#D2F5E6')
TIDEA = ('#0A1430', '#16285E', '#24468E', '#3C68BC', '#72A0E4', '#C8E0FF')
ARMOUR = {   # set: (main ramp, trim (o,a,b,c,g), gem hex)
    'shoreline': (('#2E2214', '#6E5434', '#9A7A4C', '#C4A46A', '#E6CC94', '#FFF4D8'), TEALG[:4] + ('#FFFFFF',), '#FF9EAE'),
    'reef': (CORAL, ('#2E2A24', '#A89C88', '#D8CCB4', '#FFF6E0', '#FFFFFF'), '#3FD8C8'),
    'abyssal': (GLOOM, CYAN, '#A8FFF0'),
    'tempest': (STEEL, GOLD, '#FFF6CC'),
    'poseidon': (TEALG[:1] + ('#0E4A54', '#1E7A80', '#2EAE9E', '#6EE0CC', '#D8FFF6'), GOLD, '#FFFFFF'),
    'mythbound': (SILVER, GOLD, VIOLET[3]),
}
TRIM = {   # piece: rows of trim letters laid over the gradient-mapped vanilla piece (a b c = trim ramp, g = gem)
    'helmet': ['', '', '', '', '......cc', '.......', '.......g', '....bbbbbbb', '....a', '....a', '....a'],
    'chestplate': ['', '', '', '..c.........c', '..b.........b', '..a..c...c..a', '.....bbbbb', '.......g', '.......b',
                   '', '', '', '....aaaaaaaa'],
    'leggings': ['', '', '', '....ccbgbccb', '', '', '', '', '....b......b', '....a......a'],
    'boots': ['', '', '', '', '....cc....cc', '....bb....bb', '', '', '', '', '..c.......c', '..b.......b'],
}


def armour_piece(piece, main, trim, gem):
    from art import gmap, vanilla, C
    im = gmap(vanilla(f'item/iron_{piece}'), [C(h) for h in main])
    px = im.load()
    tp = pal(main, trim[:4] + (gem,), MYTHH)
    for y, r in enumerate(TRIM[piece]):
        for x, ch in enumerate(r):
            if ch in 'abcg' and px[x, y][3] and px[x, y][:3] != H(main[0])[:3]:
                px[x, y] = tp[('a', ch)]
    return im


# ---------------------------------------------------------------- equipment: one shape per slot, tier colours
EQUIP = {   # set: (metal ramp o,1..5, gem ramp o,a,b,c,g, cloth ramp o,h,i,j)
    'tidepool': (DRIFT, TEALG, ('#0C2A2A', '#1E5450', '#2F7E72', '#4FA894')),
    'reefguard': (GOLDM, CORAL[:1] + CORAL[2:], ('#3A0D18', '#7A2038', '#B13A55', '#DE6A7E')),
    'gloomtide': (SILVER, CYAN, GLOOMH),
    'stormwrack': (GOLDM, STEEL[:1] + STEEL[3:] + ('#FFFFFF',), STEELH),
    'sovereign': (GOLDM, TEALG, ('#06222A', '#0E4A54', '#1E7A80', '#3FB0A8')),
}
NECK = ['', '', '', '', '', '', '.......c', '......4b2', '.....4cgb1', '.....3bba1', '......2a1', '.......1']
NECK_CHAIN = [(3, 1), (3, 2), (4, 3), (4, 4), (5, 5), (6, 6), (12, 1), (12, 2), (11, 3), (11, 4), (10, 5), (9, 6)]
CLOAK = ['',
         '....3445543',
         '....jjjgjjh',
         '...jjijiiihh',
         '...jiijiihhh',
         '..jjiijiihihh',
         '..jiijiihihhh',
         '..jiijiihihhh',
         '.jjiijiihihhhh',
         '.jiijiihihhhhh',
         '.jiijiihihhhhh',
         '.4433332222221',
         '..2.2..2..2.2']
BELT = ['', '', '', '', '', '......4553', '.jjjjj4..3hhhh', '.iiiii3..2hhhh', '.hhhhh2112hhhh', '..........bc', '..........cb',
        '..........ba']
BRACE = ['', '', '',
         '.....4445',
         '...443....33',
         '..43........2',
         '.43..........1',
         '.3...........1',
         '.32.........11',
         '..32.......11',
         '...3221bgb11',
         '......acga',
         '.......aa']


def equip_piece(kind, metal, gem, cloth):
    p = pal(metal, gem, cloth)
    if kind == 'neck':
        im = sprite(NECK, p)
        px = im.load()
        for k, (x, y) in enumerate(NECK_CHAIN):
            px[x, y] = H(metal[3] if k % 2 else metal[2])
        return im
    return sprite({'cloak': CLOAK, 'belt': BELT, 'brace': BRACE}[kind], p)


# ---------------------------------------------------------------- treasure chests
CHEST = ['',
         '',
         '...4444444443',
         '..433333333322',
         '.43333333333221',
         '.33333333332221',
         '.bbbbbbccbbbbba',
         '.3333334c222221',
         '.3333334a222221',
         '.33333322222221',
         '.33333322222211',
         '.22222222222111',
         '.bbbbbbbbbbbbba']
CHESTS = {
    'sea_chest': (('#2B1A10', '#5A3A22', '#6E4628', '#8A5A32', '#A8743F', '#C89858'), TEALG),
    'great_sea_chest': (('#1E1008', '#4A2A14', '#5E361A', '#7A4A24', '#9A6232', '#BC8648'), GOLD),
    'will_of_ocean': ((GLOOMH[0],) + GLOOM[1:], GOLD),
    'tidal_cache': (('#082A2E', '#0E4A54', '#1E7A80', '#2EAE9E', '#6EE0CC', '#D8FFF6'), ('#2A2E3A', '#8890A8', '#C0C8DC', '#F0F4FF', '#FFFFFF')),
}
CHEST_GEM = {'will_of_ocean': '#A8FFF0', 'great_sea_chest': '#FF9EAE'}


# ---------------------------------------------------------------- Mythic drops (vanilla shapes, new ramps)
ICE = ('#0C1C2E', '#22486A', '#3C7AA0', '#6AB4D4', '#AEE6F2', '#F2FFFF')
SUN = ('#4A1A04', '#A04A0C', '#E08A1C', '#FFC23C', '#FFEC8C', '#FFFFF0')
IVORY = ('#3A2A1A', '#8A7458', '#BCA888', '#E2D4B8', '#FAF2E0', '#FFFFFF')
INK = ('#08040E', '#20142E', '#3A2450', '#5E3E7A', '#9070B0', '#D8C8F0')
MYTHIC_MATS = {
    'hringorm_scale': ('turtle_scute', ICE),
    'timingila_tusk': ('goat_horn', IVORY),
    'swallowed_sun': ('heart_of_the_sea', SUN),
}
HILT = ['', '', '', '', '', '', '...........5', '..........43', '.....c...432', '......c.32', '.......cb', '......jbc',
        '.....ji..c', '....ji', '...ji', '..ga']
BEAK = ['', '', '', '.....3444', '...44333334', '..4333222234', '.43322211.23', '.3322211...21', '.322211....21', '..2211.....1',
        '...11......1']
RUNE = ['', '', '.....44443', '....4333332', '....43c3c32', '....433c332', '....43c3c32', '....4c333c2', '....43c3c32',
        '....433c332', '....43c3c22', '....3222221', '.....22111']
BLADE = ['', '..............5', '............454', '...........4c3', '..........4c32', '.........4c32', '........4c32',
         '.......4c32', '......4c32', '.....4c32', '....5432', '...4.21', '....3.1']
def build():
    for group in (TRIDENTS, PIKES, SWORDS):
        for n, (rows, p) in group.items():
            if n in GEMS:
                p = dict(p)
                p[('a', 'g')] = H(GEMS[n])
            T[n] = sprite(rows, p)
    for n, cols in RODS.items():
        T[n] = rod(*cols)
        T[n + '_cast'] = rod(*cols, cast=True)
    for s, (main, trim, gem) in ARMOUR.items():
        for piece in ('helmet', 'chestplate', 'leggings', 'boots'):
            T[f'{s}_{piece}'] = armour_piece(piece, main, trim, gem)
    T['tidewalker_boots'] = armour_piece('boots', TIDEA, GOLD, '#FFFFFF')
    for s, cols in EQUIP.items():
        for k in ('neck', 'cloak', 'belt', 'brace'):
            T[f'{s}_{k}'] = equip_piece(k, *cols)
    for n, (main, trim) in CHESTS.items():
        T[n] = sprite(CHEST, pal(main, trim[:4] + (CHEST_GEM.get(n, trim[4]),), WOOD))
    from art import gmap, vanilla, C
    for n, (v, rmp) in MYTHIC_MATS.items():
        T[n] = gmap(vanilla(f'item/{v}'), [C(h) for h in rmp])
    T['kerys_hilt'] = sprite(HILT, pal(SILVER, GOLD[:4] + (VIOLET[3],), MYTHH))
    T['kerys_beak'] = sprite(BEAK, pal(INK, VIOLET, MYTHH))
    T['coil_rune'] = sprite(RUNE, pal(STONE, CYAN, MYTHH))
    T['hringorm_coil'] = sprite(BRACE, pal(ICE, CYAN[:4] + ('#FF5A5A',), MYTHH))
    T['timingila_blade'] = sprite(BLADE, pal(SILVER, GOLD, MYTHH))
    return T
