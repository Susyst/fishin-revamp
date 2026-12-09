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
    for g in 'mah':
        p[(g, 'o')] = H('#08060E')      # v0.8.4: near-black outlines everywhere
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
LUM = {
    'drift': ['#4A3A28', '#7E6A4E', '#B0A080', '#DCD0B0', '#FFF8E8'],
    'stone': ['#2E3640', '#56626E', '#8A98A4', '#C2CED6', '#F4FAFF'],
    'coral': ['#6A0E2A', '#B02048', '#F0507A', '#FF9AB4', '#FFE8F0'],
    'void': ['#3A0E6A', '#6A1EB0', '#A63AE8', '#E080FF', '#FFE0FF'],
    'storm': ['#0A2A6A', '#1650B8', '#3A8CF0', '#90C8FF', '#F0F8FF'],
    'gold': ['#5A3204', '#A86A0C', '#E8A820', '#FFE060', '#FFFAD0'],
    'cyan': ['#0E4A6A', '#1486A8', '#2CC8D8', '#8AF6F0', '#E8FFFF'],
    'silver': ['#3A3A5A', '#7A7AA0', '#B8BCD8', '#E6EAFF', '#FFFFFF'],
    'kelp': ['#0E3A1C', '#1E6A2E', '#3AA048', '#7EE07A', '#DAFFD0'],
    'teal': ['#06403E', '#0E7A70', '#1EB8A0', '#70F0D8', '#E0FFF8'],
    'ice': ['#0C3A5E', '#1A6EA0', '#4AAEDC', '#A8E6FA', '#F4FFFF'],
    'sun': ['#7A2A04', '#C25A0C', '#F09A1C', '#FFD050', '#FFFCE0'],
    'ink': ['#140A24', '#2A1848', '#46286E', '#6C4A9A', '#B49ADC'],
}
LUMV = ['#2A0E5A', '#5A1EA0', '#8A3AD8', '#C080FF', '#F0D8FF']
LUMS = ['#0A2A6A', '#1650B8', '#3A8CF0', '#90C8FF', '#F0F8FF']
ARMOUR = {   # set: (main ramp o,1..5, trim (o,a,b,c,g), gem hex) - luminous ramps to match the weapons
    'shoreline': (('#08060E',) + tuple(LUM['drift']), ('#08060E',) + tuple(LUM['teal'][1:4]) + ('#FFFFFF',), '#FF9EAE'),
    'reef': (('#08060E',) + tuple(LUM['coral']), ('#08060E',) + tuple(LUM['drift'][2:5]) + ('#FFFFFF',), '#3FF0D0'),
    'abyssal': (('#08060E',) + tuple(LUM['void']), ('#08060E',) + tuple(LUM['cyan'][1:4]) + ('#FFFFFF',), '#A8FFF0'),
    'tempest': (('#08060E',) + tuple(LUM['storm']), ('#08060E',) + tuple(LUM['gold'][1:4]) + ('#FFFFFF',), '#FFF6CC'),
    'poseidon': (('#08060E',) + tuple(LUM['teal']), ('#08060E',) + tuple(LUM['gold'][1:4]) + ('#FFFFFF',), '#FFFFFF'),
    'mythbound': (('#08060E',) + tuple(LUM['silver']), ('#08060E',) + tuple(LUM['gold'][1:4]) + ('#FFFFFF',), '#C060FF'),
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
    im = gmap(vanilla(f'item/iron_{piece}'), [C('#08060E')] + [C(h) for h in main[1:]])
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

# ================================================================ v0.8.4 look: S/A-tier Skyblock-pack weapons
# Slim luminous heads/blades on near-black handles, auto-shaded (lit top-left edges, brighter toward the tip),
# near-black outlines.  Shapes are built from diagonal bands: s = x + y (across the item), d = x - y (along it).
OL = '#08060E'
DK = {'h': ['#0C0C16', '#1C1C2C', '#2E2E44'], 'a': ['#14142A', '#262840', '#3C3E5C', '#5A5E80', '#8088A8']}


def _g():
    return [['.'] * 16 for _ in range(16)]


def _band(g, s0, s1, d0, d1, ch):
    for y in range(16):
        for x in range(16):
            if s0 <= x + y <= s1 and d0 <= x - y <= d1:
                g[y][x] = ch


def _put(g, pts, ch):
    for x, y in pts:
        if 0 <= x < 16 and 0 <= y < 16:
            g[y][x] = ch


def lum_render(g, ramps, outline=OL):
    """'M' main, 'A' accent, 'J' handle are auto-shaded from their ramps; other letters are fixed colours in ramps."""
    auto = {'M': 'm', 'A': 'a', 'J': 'h'}
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y in range(16):
        for x in range(16):
            ch = g[y][x]
            if ch == '.':
                continue
            if ch in auto:
                r = ramps[auto[ch]]
                same = lambda X, Y: 0 <= X < 16 and 0 <= Y < 16 and g[Y][X] == ch
                lit = not same(x, y - 1) or not same(x - 1, y)
                shd = not same(x, y + 1) or not same(x + 1, y)
                lv = 2 + (1 if lit and not shd else 0) - (1 if shd and not lit else 0)
                t = (x - y + 15) / 30
                lv += (1 if t > 0.72 else 0) - (1 if t < 0.3 else 0)
                px[x, y] = H(r[max(0, min(len(r) - 1, lv))])
            else:
                px[x, y] = H(ramps[ch])
    filled = lambda X, Y: 0 <= X < 16 and 0 <= Y < 16 and g[Y][X] != '.'
    for y in range(16):
        for x in range(16):
            if g[y][x] == '.' and any(filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = H(outline)
    return im


def L(main, gem='#FF4A8A', acc=None, hand=None, **fixed):
    r = dict(DK)
    r['m'] = LUM[main]
    r['G'] = gem
    if acc:
        r['a'] = LUM[acc]
    if hand:
        r['h'] = hand
    r.update(fixed)
    return r


def trident2(kind):
    g = _g()
    _band(g, 15, 16, 1, 13, 'M')       # centre prong
    _band(g, 11, 12, 1, 9, 'M')        # left prong
    _band(g, 19, 20, 1, 9, 'M')        # right prong
    _band(g, 11, 20, 0, 1, 'M')        # crossbar
    _band(g, 15, 15, -13, -1, 'J')     # slim shaft
    _put(g, [(7, 7), (8, 7)], 'G')
    _put(g, [(1, 14)], 'A')
    if kind == 'driftwood':
        _put(g, [(4, 11), (5, 10)], 'K')                      # kelp twine
    if kind == 'reefspine':
        _put(g, [(5, 5), (4, 5), (10, 10), (10, 11)], 'M')    # coral barbs
        _put(g, [(4, 11)], 'A')
    if kind == 'gloomtide':
        _put(g, [(11, 0), (12, 0), (10, 0)], '.')
        _put(g, [(10, 1), (11, 1), (14, 4), (15, 4), (15, 3)], 'M')   # hooked tips
        _put(g, [(6, 10), (3, 13)], 'A')
    if kind == 'squall':
        _put(g, [(6, 9), (7, 8), (5, 10)], 'A')               # gold collar
        _put(g, [(13, 3), (12, 4)], 'W')                      # spark on the centre prong
    if kind == 'poseidon':
        _band(g, 11, 20, -1, -1, 'A')                         # gold under-crown
        _put(g, [(5, 4), (11, 10)], 'A')
        _put(g, [(7, 7), (8, 7), (7, 8)], 'G')
        _put(g, [(4, 11), (3, 12)], 'A')
    return g


def pike2(kind):
    g = _g()
    _band(g, 15, 16, -1, 13, 'M')      # long slim blade
    _band(g, 14, 17, 2, 7, 'M')        # leaf swell
    _band(g, 15, 15, 14, 14, 'M')
    _band(g, 13, 18, -3, -2, 'A')      # collar
    _band(g, 15, 15, -13, -4, 'J')
    _put(g, [(1, 14)], 'A')
    if kind == 'barnacle':
        _put(g, [(4, 11), (2, 13), (10, 3)], 'W')             # barnacles
    if kind == 'coral':
        _put(g, [(5, 8), (4, 8), (9, 12), (9, 13)], 'M')      # coral barbs off the collar
    if kind == 'abyssal':
        _put(g, [(12, 6), (13, 6), (13, 7)], 'M')             # back hook
        _put(g, [(9, 6)], 'G')
    if kind == 'undertow':
        _put(g, [(11, 8), (12, 8), (12, 7), (13, 7)], 'M')    # wave curl
        _put(g, [(4, 11), (3, 12)], 'A')
    if kind == 'sovereign':
        _band(g, 11, 20, -3, -2, 'A')
        _put(g, [(7, 8), (8, 8)], 'G')
        _put(g, [(3, 12)], 'A')
    return g


def lord2():
    g = _g()
    _band(g, 14, 17, -2, 12, 'M')
    _band(g, 15, 16, 13, 13, 'M')
    _band(g, 10, 21, -4, -3, 'A')
    _band(g, 15, 16, -12, -5, 'J')
    _put(g, [(6, 9), (7, 9)], 'G')
    _put(g, [(1, 14), (2, 14), (1, 13)], 'A')
    _put(g, [(12, 3), (10, 5)], 'W')
    return g


def rod2(cast, line, hook):
    g = _g()
    _band(g, 15, 15, 1, 13, 'M')
    _band(g, 15, 15, -13, 0, 'J')
    _put(g, [(5, 10), (6, 10), (5, 11)], 'A')            # reel
    _put(g, [(14, 1)], 'G')
    im = None
    return g


ROD2 = {   # rod: (main lum, gem, accent lum, line, hook)
    'driftwood_rod': ('drift', '#4CE080', 'kelp', '#E8E0D0', '#C8CCD0'),
    'coral_rod': ('coral', '#3FF0D0', 'teal', '#FFD6DE', '#9FE8DA'),
    'abyssal_rod': ('void', '#5EF2E0', 'cyan', '#D8C8FF', '#5EF2E0'),
    'stormcaller_rod': ('storm', '#FFE060', 'gold', '#D8E8FF', '#FFDC6E'),
    'poseidon_rod': ('gold', '#3FF0D0', 'teal', '#FFF0C0', '#7EEEDC'),
    'mythcaller_rod': ('silver', '#C060FF', 'gold', '#F0E8FF', '#C890FF'),
}
WEAP2 = {
    'driftwood_trident': (trident2, 'driftwood', L('drift', '#4CE080', K='#3AA048')),
    'reefspine_trident': (trident2, 'reefspine', L('coral', '#3FF0D0', 'teal')),
    'gloomtide_trident': (trident2, 'gloomtide', L('void', '#5EF2E0', 'cyan')),
    'squall_trident': (trident2, 'squall', L('storm', '#FFE060', 'gold', W='#FFFFFF')),
    'poseidon_trident': (trident2, 'poseidon', L('teal', '#FFFFFF', 'gold')),
    'barnacle_pike': (pike2, 'barnacle', L('stone', acc='drift', W='#FFF6E0')),
    'coral_polespear': (pike2, 'coral', L('coral', acc='teal')),
    'abyssal_pike': (pike2, 'abyssal', L('void', '#5EF2E0', 'cyan')),
    'undertow': (pike2, 'undertow', L('storm', acc='gold')),
    'sovereign_pike': (pike2, 'sovereign', L('gold', '#3FF0D0', 'teal')),
}


def build_v2():
    out = {}
    for n, (fn, kind, r) in WEAP2.items():
        out[n] = lum_render(fn(kind), r)
    lr = L('silver', '#C060FF', 'gold', W='#FFFFFF')
    out['lord_of_the_sea'] = lum_render(lord2(), lr)
    hilt, blade = lord2(), lord2()
    for y in range(16):
        for x in range(16):
            if hilt[y][x] in 'MW':
                hilt[y][x] = 'M' if x - y in (-2, -1) else '.'
            if blade[y][x] not in 'MW' or x - y < -2:
                blade[y][x] = '.'
    _put(blade, [(5, 9), (6, 10), (5, 10)], '.')
    out['kerys_hilt'] = lum_render(hilt, lr)
    out['timingila_blade'] = lum_render(blade, lr)
    for n, (m, gem, acc, line, hook) in ROD2.items():
        r = L(m, gem, acc)
        out[n + '_cast'] = lum_render(rod2(True, line, hook), r)
        im = out[n + '_cast'].copy()
        px = im.load()
        for x, y in [(15, y) for y in range(2, 10)] + [(14, 10), (13, 11)]:
            px[x, y] = H(line)
        for x, y in ((12, 12), (12, 13), (13, 13), (14, 12)):
            px[x, y] = H(hook)
        out[n] = im
    return out

# ---------------------------------------------------------------- v0.8.4 equipment in the luminous look
NECK2 = ['', '', '', '', '', '', '.......AA', '.......MM', '......MMMM', '.....MMWGMM', '.....MMGGMM', '......MMMM', '.......MM']
EQ2 = {   # set: (lum main, lum accent, gem, cloth ramp dark->light)
    'tidepool': ('teal', 'drift', '#FF9EAE', ['#06201E', '#0C3A36', '#145450', '#1E6E68', '#2A8A80']),
    'reefguard': ('coral', 'gold', '#3FF0D0', ['#200612', '#3A0C20', '#561430', '#701E40', '#8A2A50']),
    'gloomtide': ('void', 'cyan', '#5EF2E0', ['#0C0618', '#180E2C', '#241640', '#302054', '#3E2A6A']),
    'stormwrack': ('storm', 'gold', '#FFE060', ['#060C20', '#0C1838', '#142450', '#1C3268', '#264080']),
    'sovereign': ('gold', 'teal', '#FFFFFF', ['#06201E', '#0C3A36', '#145450', '#1E6E68', '#2A8A80']),
}


def _conv(rows, table):
    g = _g()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if x < 16 and ch in table:
                g[y][x] = table[ch]
    return g


def equip2(kind, main, acc, gem, cloth):
    r = L(main, gem, acc, hand=cloth, W='#FFFFFF')
    if kind == 'neck':
        im = lum_render(_conv(NECK2, {'A': 'A', 'M': 'M', 'G': 'G', 'W': 'W'}), r)
        px = im.load()
        chain = [(3, 1), (3, 2), (4, 3), (4, 4), (5, 5), (6, 6), (12, 1), (12, 2), (11, 3), (11, 4), (10, 5), (9, 6)]
        for k, (x, y) in enumerate(chain):
            px[x, y] = H(LUM[acc][3 if k % 2 else 1])
        return im
    if kind == 'brace':
        g = _conv(BRACE, {**{d: 'M' for d in '12345'}, 'a': 'A', 'b': 'A', 'c': 'A', 'g': 'G'})
    elif kind == 'belt':
        g = _conv(BELT, {**{d: 'M' for d in '12345'}, 'h': 'J', 'i': 'J', 'j': 'J', 'a': 'A', 'b': 'A', 'c': 'A'})
        _put(g, [(3, 7), (12, 7)], 'G')
    else:
        g = _conv(CLOAK, {**{d: 'M' for d in '12345'}, 'h': 'J', 'i': 'J', 'j': 'J', 'g': 'G'})
    return lum_render(g, r)


def unify(im):
    """Bring a vanilla-based sprite into the same look: near-black outline, punchier colour, no stray glow."""
    import colorsys
    im = im.convert('RGBA')
    if im.size != (16, 16):
        return im
    src = im.load()
    out = im.copy()
    px = out.load()
    op = lambda x, y: 0 <= x < 16 and 0 <= y < 16 and src[x, y][3] >= 200
    for y in range(16):
        for x in range(16):
            c = src[x, y]
            if c[3] < 200:
                px[x, y] = (0, 0, 0, 0)       # drop faint glow pixels
                continue
            h, l, sat = colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))
            edge = any(not op(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and l < 0.3:
                px[x, y] = H(OL)
                continue
            sat = min(1.0, sat * 1.25)
            l = min(1.0, max(0.0, (l - 0.5) * 1.1 + 0.52))
            r, g, b = colorsys.hls_to_rgb(h, l, sat)
            px[x, y] = (round(r * 255), round(g * 255), round(b * 255), 255)
    # outline any opaque sprite whose edge was not dark
    for y in range(16):
        for x in range(16):
            if px[x, y][3] == 0 and any(op(x + dx, y + dy) and src[x + dx, y + dy][3] and
                                        colorsys.rgb_to_hls(*(v / 255 for v in src[x + dx, y + dy][:3]))[1] >= 0.3
                                        and any(not op(x + dx + ex, y + dy + ey) for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = H(OL)
    return out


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
            T[f'{s}_{k}'] = equip2(k, *EQ2[s])
    for n, (main, trim) in CHESTS.items():
        T[n] = sprite(CHEST, pal(main, trim[:4] + (CHEST_GEM.get(n, trim[4]),), WOOD))
    from art import gmap, vanilla, C
    for n, (v, rmp) in MYTHIC_MATS.items():
        T[n] = gmap(vanilla(f'item/{v}'), [C('#08060E')] + [C(h) for h in rmp[1:]])
    T['kerys_hilt'] = sprite(HILT, pal(SILVER, GOLD[:4] + (VIOLET[3],), MYTHH))
    T['kerys_beak'] = sprite(BEAK, pal(INK, VIOLET, MYTHH))
    T['coil_rune'] = sprite(RUNE, pal(STONE, CYAN, MYTHH))
    T['hringorm_coil'] = sprite(BRACE, pal(ICE, CYAN[:4] + ('#FF5A5A',), MYTHH))
    T.update(build_v2())
    return T


def calm(im, sat=0.8, top=0.86, halo=False):
    """v0.8.7: tone a sprite down: less saturation and highlights capped below white (no flashy glints)."""
    import colorsys
    im = im.convert('RGBA')
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]
            if not a:
                continue
            if halo:    # drop the soft glow halo, keep the sprite solid
                if a < 150:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                a = 255
            h, l, s_ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if l > 0.7:
                l = 0.7 + (l - 0.7) * (top - 0.7) / 0.3
            r2, g2, b2 = colorsys.hls_to_rgb(h, l, s_ * sat)
            px[x, y] = (round(r2 * 255), round(g2 * 255), round(b2 * 255), a)
    return im
