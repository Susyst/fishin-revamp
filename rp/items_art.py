"""16x16 item textures for every custom item."""
import math
from PIL import Image
from art import (VTEX, C, ramp, ascii_sprite, add_outline, vanilla, gmap, hue_mask, put, overlay, Shape, shaded,
                 flip_h, lum)

T = {}          # name -> Image


def sparkle(im, pts, col='#FFFFFF'):
    return put(im, pts, col)


# ====================================================================== recoloured vanilla art
def recolours():
    T['ench_cod'] = sparkle(gmap(vanilla('item/cod'), ramp('#0B2F36', '#125965', '#1C8790', '#36B9B1', '#79E2CF', '#D6FFF3')),
                            [(13, 2), (3, 13)], '#FFF7B0')
    T['ench_salmon'] = sparkle(gmap(vanilla('item/salmon'), ramp('#3E140E', '#7E2919', '#BF4A2A', '#EC8445', '#FFBE74', '#FFF0C4')),
                               [(2, 3), (13, 12)], '#FFFFFF')
    T['ench_prismarine'] = sparkle(gmap(vanilla('item/prismarine_crystals'),
                                        ramp('#0C3532', '#16605A', '#2E9686', '#62CDB6', '#A6F2DF', '#F4FFFC')),
                                   [(1, 2), (14, 13)], '#FFFFFF')
    T['ench_ink'] = sparkle(gmap(vanilla('item/ink_sac'), ramp('#0B0614', '#211037', '#3D1E66', '#6738A3', '#9F66DB', '#E0C6FF')),
                            [(3, 3), (12, 12)], '#F3D9FF')
    T['reef_scale'] = gmap(vanilla('item/turtle_scute'), ramp('#3E101B', '#771F34', '#B53852', '#E46883', '#FFA7B9', '#FFE3EA'))
    heart = gmap(vanilla('item/heart_of_the_sea'), ramp('#330913', '#6C1529', '#A92844', '#DB4E68', '#FF8C9E', '#FFDCE3'))
    # little coral branches on top
    put(heart, [(10, 1), (11, 2), (12, 1), (9, 2)], '#FF6F86')
    T['coral_heart'] = heart
    T['sea_salt'] = gmap(vanilla('item/sugar'), ramp('#5E7685', '#8CA7B7', '#BBD3E0', '#E3F2F8', '#FFFFFF'))
    T['kelp_essence'] = gmap(vanilla('item/experience_bottle'), ramp('#0E2611', '#1C4A1E', '#2C7529', '#47A73A', '#86D85B', '#D6FFB0'))
    deep = gmap(vanilla('item/heart_of_the_sea'), ramp('#04051A', '#0B1140', '#15236D', '#2244A1', '#3A84D4', '#8FE3FF'))
    put(deep, [(7, 7), (8, 7), (7, 8)], '#BFF6FF')
    T['heart_of_deep'] = deep
    T['trophy_fish'] = sparkle(gmap(vanilla('item/tropical_fish'), ramp('#3B2204', '#774809', '#B5750E', '#E4A622', '#FFD757', '#FFF6C2')),
                               [(13, 3), (2, 12)], '#FFFFFF')
    T['riptide_feather'] = gmap(vanilla('item/feather'), ramp('#0A2B47', '#14567C', '#278BBB', '#59C3E6', '#A6EAFF', '#F0FFFF'))
    T['sea_book'] = gmap(vanilla('item/enchanted_book'), ramp('#062A2C', '#0D4C4F', '#15727A', '#2AA5A8', '#5ED6CF'),
                         mask=hue_mask(330, 60, 0.25))
    alm = gmap(vanilla('item/written_book'), ramp('#0A1A33', '#132E57', '#1D4680', '#2E64A8', '#4B8AD0'),
               mask=hue_mask(330, 50, 0.3))
    # gold fish emblem on the cover
    put(alm, [(7, 5), (8, 5), (9, 6), (8, 6), (7, 6), (6, 5), (10, 5)], '#F2C14E')
    put(alm, [(8, 5)], '#FFE9A3')
    T['almanac'] = alm


# ====================================================================== fishing rods
def rods():
    stick = hue_mask(10, 50, 0.2)
    drift = ramp('#4B4237', '#7A6E5D', '#A89A84', '#CFC3AD', '#EDE4D3')
    coral = ramp('#4A0F1F', '#86203A', '#C23B57', '#EE6E86', '#FFB0BF')
    for name, rmp, line in [('driftwood_rod', drift, None), ('coral_rod', coral, '#FFD7E0')]:
        for cast in (False, True):
            im = gmap(vanilla('item/fishing_rod_cast' if cast else 'item/fishing_rod'), rmp, mask=stick)
            if name == 'coral_rod':
                # coral branch on the tip
                put(im, [(13, 1), (12, 0), (14, 0)], '#FF6F86')
            T[name + ('_cast' if cast else '')] = im


# ====================================================================== conches (procedural)
def conch(rmp, accent=None, aperture=('#F2B8B8', '#B9676F')):
    """Spiral horn shell: a curved tube that widens from the tip to a pink mouth, with ridges."""
    pts = []
    N = 46
    for i in range(N):
        t = i / (N - 1)
        # quadratic bezier tip (14.2,1.8) -> ctrl (12.5,10.5) -> mouth (4.6,10.4)
        x = (1 - t) ** 2 * 14.4 + 2 * (1 - t) * t * 13.0 + t * t * 6.0
        y = (1 - t) ** 2 * 1.6 + 2 * (1 - t) * t * 10.6 + t * t * 9.8
        r = 0.7 + 3.9 * t ** 1.2
        sh = Shape(x, y, r, r, 0, 1.0, t)
        pts.append(sh)

    def band(x, y, s):
        t = s.tag
        if t > 0.93:
            return 0.0
        return -0.22 if (t * 7.5) % 1.0 < 0.2 else 0.0
    im = shaded(16, 16, pts, rmp, band=band, ambient=0.18)
    # mouth: ellipse at the wide end, facing the viewer
    end, prev = pts[-1], pts[-5]
    dx, dy = end.cx - prev.cx, end.cy - prev.cy
    ang = math.degrees(math.atan2(dy, dx))
    mouth = Shape(end.cx - 0.6, end.cy, 1.9, end.rx * 0.95, ang)
    px = im.load()
    for y in range(16):
        for x in range(16):
            u, v = mouth.local(x + 0.5, y + 0.5)
            if px[x, y][3] and u * u + v * v < 1:
                px[x, y] = C(aperture[0]) if (u > -0.1 and v < 0.35) else C(aperture[1])
    im = add_outline(im, rmp[0])
    if accent:
        accent(im)
    return im


def conches():
    calm = ramp('#5E3B22', '#9A6A3E', '#CF9D63', '#EBC791', '#FBE6C0', '#FFF8E8')
    moon = ramp('#2A2440', '#4D4573', '#7C74A8', '#AFA9D6', '#DCD8F5', '#FFFFFF')
    storm = ramp('#0E1626', '#1F2E4D', '#344C78', '#5475A6', '#8BA8D4', '#D6E4FF')
    T['calm_conch'] = conch(calm)

    def moon_acc(im):
        put(im, [(10, 7), (11, 8), (11, 9), (10, 10)], '#FFF6B8')
    T['moon_conch'] = conch(moon, moon_acc, ('#C9B8F0', '#8C78C4'))

    def storm_acc(im):
        put(im, [(11, 6), (10, 7), (11, 7), (11, 8), (10, 9)], '#FFE14D')
    T['storm_conch'] = conch(storm, storm_acc, ('#7FB2E8', '#3F6AA8'))


# ====================================================================== orbs: callings, pearl, bubble
def orb(rmp, symbol=None, sym_col=None, rim='#1A1A2A', size=6.3):
    im = shaded(16, 16, [Shape(8, 8, size, size, 0, 0.8)], rmp, spec=0.96, ambient=0.35)
    if symbol:
        for y, row in enumerate(symbol):
            for x, ch in enumerate(row):
                if ch != '.':
                    im.putpixel((x + 4, y + 4), C(sym_col[ch]))
    # glass shine
    put(im, [(5, 4), (4, 5), (5, 5)], '#FFFFFF')
    return add_outline(im, C(rim))


SYM = {
    'vitality': (['........',
                  '.oo..oo.',
                  'oHHooHHo',
                  'oHWHHHHo',
                  'oHHHHHHo',
                  '.oHHHHo.',
                  '..oHHo..',
                  '...oo...'], {'o': '#4A0610', 'H': '#FF6478', 'W': '#FFFFFF'}),
    'hunt': (['...oo...',
              '..oWHo..',
              '..oWHo..',
              '.oWHHHo.',
              '.oWHHHo.',
              'oWHHHHHo',
              'oHHooHHo',
              '.oo..oo.'], {'o': '#3D0707', 'H': '#F3E2CF', 'W': '#FFFFFF'}),
    'shell': (['..oooo..',
               '.oWHWHo.',
               'oWHoHoHo',
               'oHoHoHHo',
               '.oHoHHo.',
               '..oHHo..',
               '.oooooo.',
               '........'], {'o': '#0B2A57', 'H': '#BFE4FF', 'W': '#FFFFFF'}),
    'current': (['........',
                 'oo..oo..',
                 'oWo.oWo.',
                 '.oHo.oHo',
                 '.oHo.oHo',
                 'oHo.oHo.',
                 'oo..oo..',
                 '........'], {'o': '#04323D', 'H': '#D8FFFF', 'W': '#FFFFFF'}),
    'fortune': (['..oooo..',
                 '.oWHHHo.',
                 'oWHooHHo',
                 'oHo..oHo',
                 'oHo..oHo',
                 'oHHooHHo',
                 '.oHHHHo.',
                 '..oooo..'], {'o': '#5A3A00', 'H': '#FFE266', 'W': '#FFFFFF'}),
}


def orbs():
    rmps = {
        'vitality': ramp('#3B0A14', '#6E1426', '#A82540', '#D94A62', '#FF8A9C', '#FFE0E6'),
        'hunt': ramp('#2E0B0B', '#5C1616', '#8F2B22', '#C24E36', '#EB8A5E', '#FFD8BE'),
        'shell': ramp('#0A1E3D', '#123869', '#1F5A9C', '#3A86CC', '#77B8EC', '#D5EEFF'),
        'current': ramp('#04262E', '#08475A', '#0F6F86', '#2AA0B3', '#6BD3DB', '#D2FFFF'),
        'fortune': ramp('#3A2604', '#6E4A08', '#A8740F', '#D9A424', '#FBD45C', '#FFF4C0'),
    }
    for cid, rmp in rmps.items():
        rows, cols = SYM[cid]
        T['calling_' + cid] = orb(rmp, rows, cols)




# ====================================================================== drawing helpers
def bez(p0, p1, p2, t):
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])


def stroke(im, p0, p1, p2, w0, w1, rmp, segs=None, n=80):
    """Thick shaded quadratic curve. rmp: [dark, mid, light]. segs: number of colour bands along it."""
    px = im.load()
    W, H = im.size
    cover = {}
    for i in range(n + 1):
        t = i / n
        cx, cy = bez(p0, p1, p2, t)
        r = (w0 + (w1 - w0) * t) / 2
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if 0 <= x < W and 0 <= y < H:
                    dx, dy = x + 0.5 - cx, y + 0.5 - cy
                    d = math.hypot(dx, dy)
                    if d <= r + 0.15:
                        side = (dx + dy) / (r + 0.01)   # -: top-left (lit), +: bottom-right
                        if (x, y) not in cover or d < cover[(x, y)][0]:
                            cover[(x, y)] = (d, side, t)
    for (x, y), (d, side, t) in cover.items():
        k = 2 if side < -0.35 else (0 if side > 0.45 else 1)
        if segs and int(t * segs) % 2 == 1 and k > 0:
            k -= 1
        px[x, y] = rmp[k]
    return im


def blank():
    return Image.new('RGBA', (16, 16), (0, 0, 0, 0))


def ring(im, cx, cy, rx, ry, thick, colfn):
    """Elliptical ring; colfn(angle_deg, inner_frac) -> RGBA or None."""
    px = im.load()
    for y in range(16):
        for x in range(16):
            u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(u, v)
            if 1 - thick <= d <= 1:
                a = (math.degrees(math.atan2(v, u)) + 360) % 360
                c = colfn(a, (d - (1 - thick)) / thick)
                if c:
                    px[x, y] = c
    return im


# ====================================================================== materials and drops (hand drawn)
def drops():
    # ---- Brine Hook: a big rusty iron hook tied to a scrap of rope
    pal = {'1': '#3B3F4A', '2': '#6F7584', '3': '#AEB6C4', '4': '#E9EFF7', 'r': '#7E3F22', 'R': '#B4683A',
           'y': '#C9A66B', 'Y': '#8A6A3B', 'b': '#E2D9C2'}
    T['brine_hook'] = ascii_sprite([
        '................',
        '....yY..........',
        '.....Yy.33......',
        '.......3..2.....',
        '.......3..2.....',
        '........32......',
        '........3r......',
        '........32......',
        '........3R......',
        '...4....32......',
        '...32...3r......',
        '..432...32......',
        '...32...32......',
        '...b32.32.......',
        '....3322R.......',
        '.....111........'], pal, outline='#17181D')
    # ---- Tide Tonic (v0.6.1): a round flask of glowing sea-water with a kelp cork
    pal = {'g': '#D8F4FF', 'G': '#8FC7DE', 'w': '#2FC8F0', 'W': '#5EF2E0', 'd': '#0B3F9A', 'f': '#FFFFFF',
           'k': '#2A6420', 'K': '#4C9A33', 'b': '#1E8A7A'}
    T['tide_tonic'] = ascii_sprite([
        '................',
        '......kKk.......',
        '......KkK.......',
        '.......g........',
        '......gGg.......',
        '......g.G.......',
        '....gg...Gg.....',
        '...g.fWWWW.G....',
        '..g.fWWwwwWdG...',
        '..gWWwwfwwwdG...',
        '..gWwwwwwwwdG...',
        '..gbwwwwwwddG...',
        '...gbbwwwddG....',
        '....GGddddG.....',
        '......GGG.......',
        '................'], pal, outline='#0A1A2A')
    # ---- Shark Tooth
    pal = {'y': '#C7A777', 'Y': '#8E7148', '4': '#FFFFFF', '3': '#EDE8DC', '2': '#CFC6B2', '1': '#A39A86'}
    T['shark_tooth'] = ascii_sprite([
        '................',
        '................',
        '....YyyyyyyY....',
        '....Y4433322Y...',
        '.....443332.....',
        '.....443322.....',
        '......43322.....',
        '......4332......',
        '......4332......',
        '.......432......',
        '.......432......',
        '.......43.......',
        '........3.......',
        '................',
        '................',
        '................'], pal, outline='#2A2218')
    # serrations
    put(T['shark_tooth'], [(5, 6), (11, 6), (6, 8), (10, 8)], '#2A2218')
    # ---- Dolphin Fin
    pal = {'1': '#344A5C', '2': '#56748B', '3': '#7E9EB6', '4': '#B6D0E2', 'w': '#DCEAF2', 'W': '#A9BFCC'}
    T['dolphin_fin'] = ascii_sprite([
        '................',
        '...........44...',
        '..........432...',
        '.........4321...',
        '........4322....',
        '.......43221....',
        '......433221....',
        '.....4332211....',
        '....43322221....',
        '...433222211....',
        '..4332222211....',
        '.43322222221....',
        '.33222222222111.',
        '.wwwwwwwwwwwwWW.',
        '................',
        '................'], pal, outline='#1B2630')
    # ---- Kraken Ink
    pal = {'g': '#A9C2D4', 'G': '#62798D', 'k': '#140B22', 'K': '#2B1849', 'p': '#8A4FD8', 'P': '#D2A8FF',
           'c': '#7E5230', 'C': '#B07A48', 't': '#6B3FA0', 'T': '#A77BDB'}
    T['kraken_ink'] = ascii_sprite([
        '................',
        '..........tT....',
        '......cC.t..T...',
        '......cC.t......',
        '.....gGGgt......',
        '......gG........',
        '.....gGGGg......',
        '....gkkKKKg.....',
        '...gkkKPKKKg....',
        '...gkKPPpKkg....',
        '...gkKKpKKkg....',
        '...gkkKKKkkg....',
        '....gkkkkkg.....',
        '.....ggggg......',
        '................',
        '................'], pal, outline='#0E0716')
    # ---- Tangled Kelp: a ball of knotted kelp with leaf tips
    g = ramp('#173B12', '#24561B', '#357626', '#4F9A34', '#78C24A', '#B4E77C')

    def strands(x, y, s):
        a = math.sin(x * 1.5 + y * 0.8)
        b = math.sin(x * 0.7 - y * 1.7 + 1.3)
        return -0.32 if (a > 0.55 or b > 0.65) else 0.05
    kelp = shaded(16, 16, [Shape(8, 9, 5.4, 4.8, 0, 1.0)], g, band=strands, ambient=0.25)
    put(kelp, [(2, 2), (3, 3), (3, 4), (13, 1), (12, 2), (12, 3), (14, 12), (13, 13)], '#4F9A34')
    put(kelp, [(2, 1), (14, 1), (15, 13)], '#78C24A')
    T['tangled_kelp'] = add_outline(kelp, C('#0D200A'))
    # ---- Prismarine Core: a glowing orb in a prismarine cage
    core = shaded(16, 16, [Shape(8, 8, 4.6, 4.6, 0, 1.0)],
                  ramp('#0B4B52', '#14818A', '#2DBFC0', '#7FF0E6', '#E8FFFB'), ambient=0.35, spec=0.85)
    cage = ascii_sprite([
        '................',
        '..aBBBBBBBBBBa..',
        '..B..........B..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..B..........b..',
        '..abbbbbbbbbba..',
        '................'], {'a': '#E6C35C', 'B': '#5FA79A', 'b': '#2C6B62'})
    T['prismarine_core'] = add_outline(overlay(cage, core), C('#0D2B28'))
    # ---- Bubble Charm: three bubbles hanging from a silver charm ring
    im = blank()
    for (cx, cy, r) in [(6.0, 10.0, 3.6), (11.0, 9.0, 2.6), (9.5, 4.6, 2.0)]:
        px = im.load()
        for y in range(16):
            for x in range(16):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if d <= r:
                    edge = d > r - 1.0
                    px[x, y] = C('#5EB6E8') if edge else C('#BCE6FF', 120)
        put(im, [(int(cx - r / 2), int(cy - r / 2))], '#FFFFFF')
    put(im, [(8, 1), (9, 1), (7, 2), (10, 2), (8, 3), (9, 3)], '#C8D0DA')
    put(im, [(9, 2)], '#6E7886')
    T['bubble_charm'] = im


# ====================================================================== equipment
def necklace(chain, pendant, pal):
    im = blank()
    px = im.load()
    for i in range(41):
        t = i / 40
        x, y = bez((2.5, 1.5), (8, 17), (13.5, 1.5), t)
        px[int(x), int(y)] = C(chain[i % 2])
    pend = ascii_sprite(pendant, pal)
    im.alpha_composite(pend, (0, 0))
    return add_outline(im, C('#1C1712'))


def bracelet(cols, gem=None):
    im = blank()

    def f(a, inner):
        seg = int(a // 30) % 2
        top = 180 <= a <= 360
        base = cols[1] if seg else cols[2]
        if inner > 0.6 and top:
            base = cols[3]
        if inner < 0.3 and not top:
            base = cols[0]
        return C(base)
    ring(im, 8, 8.5, 6.2, 4.6, 0.42, f)
    if gem:
        put(im, [(7, 12), (8, 12), (7, 13), (8, 13)], gem[0])
        put(im, [(7, 12)], gem[1])
    return add_outline(im, C('#16121A'))


CLOAK = [
    '................',
    '.....tttttt.....',
    '....t1kkkk1t....',
    '...t12kKKk21t...',
    '...122kKKk221...',
    '..12322kk22321..',
    '..12322222232 1.',
    '..123222222321..',
    '.1232222222321..',
    '.12322222223221.',
    '.123222222232 1.',
    '.1232222222232 1',
    '.12322222222321.',
    '.1t2t2t2t2t2t21.',
    '..tttttttttttt..',
    '................',
]


def cloak(rmp, trim, clasp):
    pal = {'1': rmp[0], '2': rmp[1], '3': rmp[2], 't': trim, 'k': clasp[0], 'K': clasp[1]}
    rows = [r.replace(' ', '2') for r in CLOAK]
    return ascii_sprite(rows, pal, outline='#101410')


def belt(strap, buckle_rows, buckle_pal):
    im = blank()

    def f(a, inner):
        front = 0 <= a <= 180
        c = strap[2] if inner > 0.55 else strap[1]
        if not front:
            c = strap[0]
        return C(c)
    ring(im, 8, 8, 7.0, 4.0, 0.45, f)
    b = ascii_sprite(buckle_rows, buckle_pal)
    im.alpha_composite(b, (0, 0))
    return add_outline(im, C('#15100C'))


def equipment():
    shell = ['................'] * 9 + [
        '.......pPp......',
        '......pWpPp.....',
        '......pPpPp.....',
        '.......pPp......',
        '........p.......',
        '................',
        '................']
    T['shell_necklace'] = necklace(('#C9A66B', '#8A6A3B'), shell,
                                   {'p': '#F3B6C0', 'P': '#D4798A', 'W': '#FFFFFF'})
    hook = ['................'] * 8 + [
        '.......gGg......',
        '......gYyYg.....',
        '......gyYyg.....',
        '.......gGg......',
        '........s.......',
        '.......s.s......',
        '........s.......',
        '................']
    T['angler_pendant'] = necklace(('#F2C14E', '#A87A1C'), hook,
                                   {'g': '#A87A1C', 'G': '#F2C14E', 'y': '#FFE9A3', 'Y': '#E0A93A', 's': '#C9D2DD'})
    pearl = ['................'] * 8 + [
        '.......ooo......',
        '......oPpPo.....',
        '......oWPpo.....',
        '......oPpPo.....',
        '.......ooo......',
        '................',
        '................',
        '................']
    T['pearl_abyss'] = necklace(('#C9D2DD', '#7C8794'), pearl,
                                {'o': '#0B0F2A', 'P': '#1E2B6B', 'p': '#4A6FD0', 'W': '#BFE6FF'})
    T['coral_bracelet'] = bracelet(('#6E1527', '#C23B57', '#EE6E86', '#FFC2CE'))
    T['ink_bracelet'] = bracelet(('#0D0716', '#2A1446', '#45236E', '#7A4FB8'), gem=('#B67CFF', '#F0DDFF'))
    T['kelp_cloak'] = cloak(['#1E4A17', '#2F6E22', '#4C9A33'], '#7FBF4A', ('#E8D8B0', '#B89F6A'))
    T['reef_cloak'] = cloak(['#0F4A4A', '#177070', '#2AA19A'], '#EE6E86', ('#F2C14E', '#A87A1C'))
    rope = ['................'] * 9 + [
        '.......kK.......',
        '......kKkK......',
        '.......Kk.......',
        '......k..K......',
        '................',
        '................',
        '................']
    T['rope_belt'] = belt(('#6E522B', '#A8834B', '#D2B07A'), rope, {'k': '#E2C893', 'K': '#8A6A3B'})
    anchor = ['................'] * 8 + [
        '.......ii.......',
        '......iIIi......',
        '.......Ii.......',
        '.....i.Ii.i.....',
        '.....iIIIIi.....',
        '......iiii......',
        '................',
        '................']
    T['anchor_belt'] = belt(('#2A1E14', '#4E3826', '#7A5A3E'), anchor, {'i': '#6F7584', 'I': '#D6DCE6'})
    comb = [
        '................',
        '................',
        '................',
        '....gGGGGGGg....',
        '...gYYYYYYYYg...',
        '...gYyyWpyyYg...',
        '...gYyypPyyYg...',
        '...gggggggggg...',
        '...t.t.t.t.t.t..',
        '...t.t.t.t.t.t..',
        '...t.t.t.t.t.t..',
        '...T.T.T.T.T.T..',
        '................',
        '................',
        '................',
        '................']
    T['mermaid_comb'] = ascii_sprite(comb, {'g': '#9A6A12', 'G': '#E0A93A', 'Y': '#F2C14E', 'y': '#FFE29A',
                                            'W': '#FFFFFF', 'p': '#E9F4FF', 'P': '#A9C8E8',
                                            't': '#F2C14E', 'T': '#9A6A12'}, outline='#2B1D05')


# ====================================================================== rod weapons
def whip(lash, tip_fn=None, segs=None, grip=('#3A2414', '#6B4526', '#9A6A3E'), wrap='#C9A66B'):
    im = blank()
    # lash: from the grip to the top right with an S curve
    stroke(im, (5.2, 10.6), (6.0, 2.0), (13.6, 2.2), 2.4, 1.2, [C(c) for c in lash], segs=segs)
    # grip
    stroke(im, (1.8, 14.2), (3.4, 12.6), (5.4, 10.4), 2.6, 2.6, [C(c) for c in grip])
    put(im, [(3, 12), (4, 11)], wrap)
    put(im, [(1, 14)], '#E6C35C')
    if tip_fn:
        tip_fn(im)
    return add_outline(im, C('#120E0A'))


def rod_weapons():
    def kelp_tip(im):
        put(im, [(14, 1), (15, 2), (13, 0)], '#9AD45C')
        put(im, [(8, 3), (6, 6)], '#9AD45C')
    T['kelp_whip'] = whip(('#24561B', '#3F8A2A', '#7CC24A'), kelp_tip, segs=6)

    def brine_tip(im):
        put(im, [(13, 1), (14, 1), (13, 2), (14, 2), (15, 1), (14, 0)], '#DDF3FF')
        put(im, [(14, 1)], '#FFFFFF')
        put(im, [(15, 3), (12, 0)], '#9ED2F0')
    T['brine_flail'] = whip(('#2E4A66', '#5B87AE', '#A9D3F2'), brine_tip, segs=7,
                            grip=('#1E2733', '#3B4A5C', '#61758C'), wrap='#9ED2F0')

    def coral_tip(im):
        put(im, [(14, 1), (15, 0), (13, 0), (15, 2)], '#FF8FA3')
        put(im, [(9, 2), (7, 4), (6, 7)], '#FFC2CE')
    T['coral_lash'] = whip(('#7A1830', '#C23B57', '#FF8FA3'), coral_tip, segs=8,
                           grip=('#2B1D1D', '#5A3A3A', '#8A5A5A'), wrap='#F2C14E')


# ====================================================================== tier 3: the Abyss
ABYSSR = ramp('#07060F', '#150F2C', '#271C4E', '#3E2C74', '#6A4AA8', '#5EF2E0')


def glow_tips(im, thresh=0.82, col='#5EF2E0'):
    """Make the brightest highlights glow: the Abyss gear lights its own edges."""
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            c = px[x, y]
            if c[3] and lum(c) > thresh * 255 and c[2] > c[0]:
                px[x, y] = C(col)
    return im


def abyss():
    T['siren_scale'] = sparkle(gmap(vanilla('item/armadillo_scute'),
                                    ramp('#1A0A2E', '#3E1F66', '#6A3E9A', '#4E8CB0', '#7FE3E8', '#E6FFFF')),
                               [(10, 4), (6, 9)])
    T['siren_voice'] = sparkle(gmap(vanilla('item/echo_shard'),
                                    ramp('#1A0A2E', '#3E1F66', '#7A3EB0', '#C77DFF', '#F0D6FF', '#FFFFFF')),
                               [(4, 3), (12, 11), (3, 12)], '#FFE9FF')
    T['glow_gland'] = gmap(vanilla('item/glow_ink_sac'),
                           ramp('#0E2A26', '#1E5A4E', '#3FA88A', '#8FE8B0', '#E6FFB8', '#FFFFFF'))
    # Abyssal Rod: a black-violet rod with a glowing lure hanging at the tip
    stick = hue_mask(10, 50, 0.2)
    for cast in (False, True):
        im = gmap(vanilla('item/fishing_rod_cast' if cast else 'item/fishing_rod'),
                  ramp('#0B0818', '#1E1840', '#3A2E6E', '#6A5AB0', '#A99AE8'), mask=stick)
        put(im, [(13, 1), (14, 0)], '#5EF2E0')
        put(im, [(12, 0)], '#E6FFB8')
        T['abyssal_rod' + ('_cast' if cast else '')] = im

    def ink_tip(im):
        put(im, [(13, 1), (14, 1), (13, 2), (14, 2), (15, 0)], '#2A1847')
        put(im, [(14, 1)], '#9F66DB')
        put(im, [(15, 4), (12, 3), (9, 5)], '#5E3A9A')
    T['ink_flay'] = whip(('#140B22', '#2A1847', '#5E3A9A'), ink_tip, segs=7,
                         grip=('#120A1C', '#2A1446', '#45236E'), wrap='#9F66DB')

    def chord_tip(im):
        put(im, [(13, 0), (13, 1), (13, 2), (12, 3), (11, 3), (12, 2), (14, 0), (15, 1)], '#F0D6FF')
        put(im, [(11, 3)], '#C77DFF')
        put(im, [(8, 2), (6, 5)], '#E6FFFF')
    T['siren_chord'] = whip(('#6A4A98', '#B080E0', '#F0DDFF'), chord_tip, segs=9,
                            grip=('#5A3A0E', '#A87A1C', '#F2C14E'), wrap='#F4F1FF')
    siren = ramp('#1A0A2E', '#3E1F66', '#6A3E9A', '#4E8CB0', '#9FE6EE', '#F4F1FF')

    def siren_acc(im):
        put(im, [(12, 4), (11, 6), (12, 8)], '#F4F1FF')
    T['siren_horn'] = conch(siren, siren_acc, ('#F0B3E6', '#A0408C'))
    gem = ['................'] * 8 + [
        '.......ooo......',
        '......oVvVo.....',
        '......oWVvo.....',
        '......ovVvo.....',
        '.......oVo......',
        '........o.......',
        '................',
        '................']
    T['siren_pendant'] = necklace(('#F4F1FF', '#B8B0D6'), gem,
                                  {'o': '#26133F', 'V': '#8C4FB0', 'v': '#C77DFF', 'W': '#F0D6FF'})
    T['abyssal_cloak'] = cloak(['#07060F', '#141030', '#22204A'], '#5EF2E0', ('#C77DFF', '#F0D6FF'))
    # armour icons: iron shapes in abyss colours with glowing seams; the helmet gets two lit eyes
    for p in ('helmet', 'chestplate', 'leggings', 'boots'):
        T[f'abyssal_{p}'] = glow_tips(gmap(vanilla(f'item/iron_{p}'), ABYSSR), 0.55)
    put(T['abyssal_helmet'], [(5, 7), (10, 7)], '#E6FFFF')


TEMPR = ramp('#060A1C', '#0F1C46', '#1E3A82', '#2E56B0', '#6E9BE0', '#FFE14D')


def tempest():
    T['storm_core'] = sparkle(gmap(vanilla('item/heart_of_the_sea'),
                                   ramp('#0A0F2A', '#16307A', '#2E6BE0', '#8FC0FF', '#FFF3A0', '#FFFFFF')),
                              [(2, 2), (13, 3), (12, 13)], '#FFE14D')
    put(T['storm_core'], [(7, 6), (8, 7), (7, 8), (8, 9)], '#FFE14D')
    T['leviathan_scale'] = sparkle(gmap(vanilla('item/turtle_scute'),
                                        ramp('#06141C', '#0E3440', '#1A6670', '#2FA8A0', '#8FF0D6', '#F0FFFA')),
                                   [(11, 4), (5, 10)], '#FFE14D')
    T['leviathan_fang'] = ascii_sprite([
        '................',
        '..........ab....',
        '.........abWb...',
        '........abWWb...',
        '.......abWWb....',
        '......abWWWb....',
        '.....abWWWb.....',
        '....aabWWb......',
        '...aabWWWb......',
        '...abWWWb.......',
        '..abWWWb........',
        '..abWWb.........',
        '..aWWb..........',
        '..aWb...........',
        '...ty...........',
        '................'], {'a': '#6A7080', 'b': '#B8C2CC', 'W': '#F0F4F6', 't': '#2FA8A0', 'y': '#8FF0D6'},
        outline='#1A1A24')
    put(T['leviathan_fang'], [(11, 2), (10, 3)], '#FFFFFF')
    T['trident_shard'] = sparkle(gmap(vanilla('item/prismarine_shard'),
                                      ramp('#2A1A04', '#6E4A0C', '#B8861C', '#2FA8A0', '#9FF5E8', '#FFFFFF')),
                                 [(3, 3), (12, 12)], '#FFF3A0')
    # Stormcaller Rod: a dark storm-blue rod with a gold ferrule and a lightning tip
    stick = hue_mask(10, 50, 0.2)
    for cast in (False, True):
        im = gmap(vanilla('item/fishing_rod_cast' if cast else 'item/fishing_rod'),
                  ramp('#0A0F24', '#1A2E66', '#2E56B0', '#6E9BE0', '#C8E0FF'), mask=stick)
        put(im, [(13, 1), (14, 0), (12, 2)], '#FFE14D')
        put(im, [(15, 0)], '#FFFFFF')
        put(im, [(4, 11)], '#F2C14E')
        T['stormcaller_rod' + ('_cast' if cast else '')] = im

    def storm_tip(im):
        put(im, [(13, 1), (14, 0), (15, 1), (14, 2), (13, 3)], '#FFE14D')
        put(im, [(14, 1)], '#FFFFFF')
        put(im, [(9, 2), (7, 4), (11, 2)], '#BFE6FF')
    T['stormlash'] = whip(('#1A2E66', '#3A6FD0', '#BFE0FF'), storm_tip, segs=9,
                          grip=('#141018', '#3A2A10', '#9A6A12'), wrap='#FFE14D')
    scale = ['................'] * 8 + [
        '.......ooo......',
        '......oTtTo.....',
        '......oWTto.....',
        '......otTto.....',
        '.......oTo......',
        '........y.......',
        '................',
        '................']
    T['leviathan_pendant'] = necklace(('#FFE14D', '#9A6A12'), scale,
                                      {'o': '#06141C', 'T': '#1A6670', 't': '#2FA8A0', 'W': '#8FF0D6', 'y': '#FFE14D'})
    bolt = ['................'] * 8 + [
        '........yy......',
        '.......yY.......',
        '......yYYyy.....',
        '.........Yy.....',
        '........Yy......',
        '........y.......',
        '................',
        '................']
    T['storm_belt'] = belt(('#0F1C46', '#1E3A82', '#3A6FD0'), bolt, {'y': '#FFB21F', 'Y': '#FFE14D'})
    # armour: iron shapes in storm blue with gold-lit seams; the helmet gets two yellow eyes
    for p in ('helmet', 'chestplate', 'leggings', 'boots'):
        T[f'tempest_{p}'] = gmap(vanilla(f'item/iron_{p}'), TEMPR)
    put(T['tempest_helmet'], [(5, 7), (10, 7)], '#FFE14D')
    # Undertow: a long curved blade of deep water with a foam edge and a gold hilt
    sw = gmap(vanilla('item/iron_sword'), ramp('#030A1A', '#0A2A4A', '#13557A', '#2FA8C0', '#8FF0F0', '#FFFFFF'))
    px = sw.load()
    for x in range(16):
        for y in range(16):
            if px[x, y][3] and x + y >= 21 and x <= 6:
                px[x, y] = C('#F2C14E') if (x + y) % 2 else C('#9A6A12')
    put(sw, [(13, 1), (11, 3), (9, 5)], '#FFFFFF')
    T['undertow'] = sw
    # Squall Trident: aqua prongs, gold binding, a pale-blue shaft
    tr = gmap(vanilla('item/trident'), ramp('#06141C', '#0E3A4A', '#1F7A8C', '#4FD0D6', '#BFF8F2', '#FFFFFF'))
    put(tr, [(7, 8), (8, 7)], '#FFE14D')
    put(tr, [(13, 1), (14, 2), (11, 1)], '#FFFFFF')
    T['squall_trident'] = tr
    dr = gmap(vanilla('item/trident'), ramp('#1A1008', '#3B2614', '#6B4A2A', '#9C7A4E', '#C9B07A', '#EFE3BE'))
    put(dr, [(7, 8), (8, 7)], '#4E9A3A')
    put(dr, [(13, 1), (14, 2)], '#FFFFFF')
    T['driftwood_trident'] = dr
    cs = gmap(vanilla('item/trident'), ramp('#2A0812', '#6E1A33', '#B8324F', '#FF6F91', '#FFC2D1', '#FFFFFF'))
    put(cs, [(7, 8), (8, 7)], '#FFE8EE')
    put(cs, [(13, 1), (14, 2), (11, 1)], '#FFFFFF')
    T['coral_trident'] = cs


def tempest_layers():
    from PIL import Image as _I

    def eq(path):
        return _I.open(f'{VTEX}/entity/equipment/{path}.png').convert('RGBA')
    LAYERS[('humanoid', 'tempest')] = gmap(eq('humanoid/iron'), TEMPR)
    LAYERS[('humanoid_leggings', 'tempest')] = gmap(eq('humanoid_leggings/iron'), TEMPR)


MYTHR = ramp('#0A0614', '#1E1236', '#3A1E5A', '#5E3A8A', '#C08A2E', '#F2E0A8')


def mythic_layers():
    from PIL import Image as _I

    def eq(path):
        return _I.open(f'{VTEX}/entity/equipment/{path}.png').convert('RGBA')
    LAYERS[('humanoid', 'mythbound')] = gmap(eq('humanoid/iron'), MYTHR)
    LAYERS[('humanoid_leggings', 'mythbound')] = gmap(eq('humanoid_leggings/iron'), MYTHR)


POSR = ramp('#06222A', '#0E4A54', '#1E8A8E', '#3FCFC0', '#FFD54A', '#FFF6D0')
GOLDR = ramp('#3A2404', '#7A5410', '#C08A2E', '#F2C14E', '#FFE29A', '#FFFFFF')


def poseidon():
    # Poseidon's Crest: a gold medallion with a trident struck in it
    T['poseidon_crest'] = ascii_sprite([
        '................',
        '.....oooooo.....',
        '...ooGGGGGGoo...',
        '..oGGgAgAgAgGo..',
        '..oGgaAgAgAgaGo.',
        '.oGga.AAAAA.agGo',
        '.oGga...A...agGo',
        '.oGga...A...agGo',
        '.oGgag..A..gagGo',
        '.oGgaaa.A.aaagGo',
        '..oGga..A..agGo.',
        '..oGGgaaWaagGGo.',
        '...ooGGGGGGGoo..',
        '.....oooooooo...',
        '................',
        '................'], {'o': '#3A2404', 'G': '#C08A2E', 'g': '#F2C14E', 'a': '#FFE29A', 'A': '#2FA8A0', 'W': '#9FF5E8'})
    put(T['poseidon_crest'], [(4, 3), (12, 12)], '#FFFFFF')
    # Tidal Essence: a held drop of the whole tide, aqua with a gold heart
    T['tidal_essence'] = sparkle(gmap(vanilla('item/ghast_tear'),
                                      ramp('#06222A', '#0E5A64', '#1FA8A8', '#5FF2E0', '#C8FFF6', '#FFFFFF')),
                                 [(3, 2), (12, 12), (13, 4)], '#FFD54A')
    put(T['tidal_essence'], [(7, 8), (8, 8)], '#FFD54A')
    # the Trident Offering: a gold trident bound with a Leviathan-scale ribbon
    off = gmap(vanilla('item/trident'), GOLDR)
    put(off, [(6, 9), (7, 8), (8, 7), (9, 6)], '#2FA8A0')
    put(off, [(5, 10), (10, 5)], '#8FF0D6')
    T['trident_offering'] = sparkle(off, [(14, 1), (2, 13)], '#FFFFFF')
    # Poseidon's Rod: gold, with an aqua line and a pearl tip
    stick = hue_mask(10, 50, 0.2)
    for cast in (False, True):
        im = gmap(vanilla('item/fishing_rod_cast' if cast else 'item/fishing_rod'), GOLDR, mask=stick)
        put(im, [(13, 1), (14, 0), (12, 2)], '#5FF2E0')
        put(im, [(15, 0)], '#FFFFFF')
        put(im, [(4, 11), (5, 10)], '#2FA8A0')
        T['poseidon_rod' + ('_cast' if cast else '')] = im
    # v0.8 Relic Shard: a broken corner of an ancient tablet, gold-rimmed, a glowing rune cut into it
    T['relic_shard'] = ascii_sprite([
        '................',
        '.......o........',
        '......oGo.......',
        '.....oGgGo......',
        '....oGgssGo.....',
        '...oGgsAssGo....',
        '..oGgssAsssGo...',
        '..oGsAAAAAssGo..',
        '.oGgssAsAssssGo.',
        '.oGsssAsAsssssGo',
        'oGgssssssssssGo.',
        'oGsssssssssGoo..',
        'oGGGsssssGGo....',
        '.ooGGGGGGoo.....',
        '...ooooooo......',
        '................'], {'o': '#2A1A04', 'G': '#C08A2E', 'g': '#FFE29A', 's': '#3A4A6E', 'A': '#5FF2E0'})
    put(T['relic_shard'], [(7, 1), (13, 9)], '#FFFFFF')
    put(T['relic_shard'], [(5, 10), (9, 12), (11, 8)], '#56688F')
    # armour: iron shapes, deep sea-teal that turns to gold where the light hits
    for p in ('helmet', 'chestplate', 'leggings', 'boots'):
        T[f'poseidon_{p}'] = gmap(vanilla(f'item/iron_{p}'), POSR)
    put(T['poseidon_helmet'], [(5, 7), (10, 7)], '#5FF2E0')
    put(T['poseidon_chestplate'], [(7, 5), (8, 5), (7, 6), (8, 6)], '#5FF2E0')
    # the Crown of Poseidon: five gold points with sea-glass gems
    T['crown_of_poseidon'] = ascii_sprite([
        '................',
        '................',
        '..W....W....W...',
        '..g...gWg...g...',
        '.gGg..gGg..gGg..',
        '.gGg.gGGGg.gGg..',
        '.gGGgGGGGGgGGg..',
        '.gGGGGAGAGGGGg..',
        '.oGGAGGWGGAGGo..',
        '.oGGGGGGGGGGGo..',
        '.oaaaaaaaaaaao..',
        '.oooooooooooooo.',
        '................',
        '................',
        '................',
        '................'], {'o': '#3A2404', 'G': '#C08A2E', 'g': '#F2C14E', 'a': '#FFE29A', 'A': '#2FA8A0', 'W': '#9FF5E8'},
        outline='#1A1004')
    # Trident of Poseidon: bright gold with a sea-glass core
    tr = gmap(vanilla('item/trident'), GOLDR)
    put(tr, [(7, 8), (8, 7)], '#5FF2E0')
    put(tr, [(13, 1), (14, 2), (11, 1), (12, 0)], '#FFFFFF')
    T['poseidon_trident'] = tr


def poseidon_layers():
    from PIL import Image as _I

    def eq(path):
        return _I.open(f'{VTEX}/entity/equipment/{path}.png').convert('RGBA')
    LAYERS[('humanoid', 'poseidon')] = gmap(eq('humanoid/iron'), POSR)
    LAYERS[('humanoid_leggings', 'poseidon')] = gmap(eq('humanoid_leggings/iron'), POSR)
    # the Crown, worn: a gold band round the top of the head with five points and gems
    im = _I.new('RGBA', (64, 32), (0, 0, 0, 0))
    px = im.load()
    gold, gold_l, gold_d, gem = C('#F2C14E'), C('#FFE29A'), C('#9A6A12'), C('#5FF2E0')
    # outer (hat) layer faces: right 32..40, front 40..48, left 48..56, back 56..64, rows 8..16
    for f0 in (32, 40, 48, 56):
        for x in range(f0, f0 + 8):
            px[x, 11] = gold_d
            px[x, 10] = gold
            if (x - f0) % 3 == 1:
                px[x, 9] = gold
                px[x, 8] = gold_l
    for x in (41, 44, 47):
        px[x, 10] = gem
    px[44, 8], px[44, 9] = C('#FFFFFF'), gold_l
    LAYERS[('humanoid', 'poseidon_crown')] = im



# ====================================================================== v0.5 weapon roster
def spear(shaft, head, band):
    im = blank()
    for i in range(10):
        put(im, [(1 + i, 14 - i)], shaft[1])
        put(im, [(2 + i, 14 - i)], shaft[0])
    put(im, [(10, 5), (11, 5), (10, 4)], band)
    put(im, [(11, 4), (12, 3), (13, 2), (14, 1)], head[1])
    put(im, [(12, 4), (13, 3), (14, 2)], head[0])
    put(im, [(11, 3), (12, 2), (13, 1), (14, 0)], head[2])
    return add_outline(im, C('#0B0B14'))


def cannon(body, ring_col, accent):
    im = blank()
    for i in range(9):
        x, y = 3 + i, 12 - i
        put(im, [(x, y)], body[1])
        put(im, [(x + 1, y)], body[2])
        put(im, [(x, y + 1)], body[0])
    put(im, [(11, 2), (12, 2), (13, 2), (13, 3), (13, 4), (11, 1), (14, 3)], ring_col)
    put(im, [(12, 3)], '#05070C')
    put(im, [(2, 12), (2, 13), (3, 14), (4, 14)], body[0])
    put(im, [(6, 12), (5, 13)], body[1])
    put(im, [(6, 9), (8, 7), (10, 5)], accent)
    return add_outline(im, C('#0B0B14'))


def wand(shaft, rim, fill, shine='#FFFFFF'):
    im = blank()
    for i in range(7):
        put(im, [(2 + i, 13 - i)], shaft[i % 2])
    put(im, [(10, 2), (11, 2), (12, 2), (9, 3), (13, 3), (9, 4), (13, 4), (9, 5), (13, 5), (10, 6), (11, 6), (12, 6)], rim)
    put(im, [(10, 3), (11, 3), (12, 3), (10, 4), (11, 4), (12, 4), (10, 5), (11, 5), (12, 5)], fill)
    put(im, [(10, 3), (11, 3)], shine)
    put(im, [(14, 1), (8, 1)], rim)
    return add_outline(im, C('#0B0B14'))


def roster():
    T['brine_cannon'] = cannon(('#2E4A66', '#5B87AE', '#A9D3F2'), '#E8FBFF', '#5FD6C9')
    T['abyssal_geyser'] = cannon(('#140B22', '#2A1847', '#5E3A9A'), '#B26BFF', '#E6D2FF')
    T['coral_polespear'] = spear(('#B8A58A', '#EDE3CF'), ('#B8324F', '#FF6F91', '#FFE8EE'), '#5FD6C9')
    T['undertow'] = spear(('#6B4A12', '#F2C14E'), ('#0A2A4A', '#2FA8C0', '#BFF8F2'), '#FFFFFF')
    T['bubble_wand'] = wand(('#5B87AE', '#A9D3F2'), '#BFF8F2', '#2FA8C0')
    T['anchor_mace'] = gmap(vanilla('item/mace'), ramp('#0A0F1C', '#1E2A44', '#3A4F78', '#6A86B8', '#A9C2E8', '#EAF2FF'))
    put(T['anchor_mace'], [(5, 10), (10, 5)], '#B26BFF')
    T['twin_tides'] = gmap(vanilla('item/mace'), ramp('#0B2A2A', '#1A6B66', '#2FB8A8', '#5FF2E0', '#FFE14D', '#FFFFFF'))
    put(T['twin_tides'], [(7, 8), (8, 7)], '#FFC83D')


def build():
    recolours()
    rods()
    conches()
    orbs()
    drops()
    equipment()
    rod_weapons()
    armor()
    abyss()
    abyss_layers()
    tempest()
    tempest_layers()
    mythic_layers()
    poseidon()
    poseidon_layers()
    roster()
    pearls()
    v07()
    return T


def pearls():
    """v0.6 booster pearls: a lustrous pearl in a silver claw setting, each with its own glow and glyph."""
    kinds = {
        'sharp': (ramp('#3A0A12', '#7A1424', '#C42A40', '#FF5E6E', '#FFB0B8', '#FFF0F2'),
                  ['..W..', '.WHW.', '..H..', '..H..', '.....'], '#FFFFFF'),
        'swift': (ramp('#3A2A04', '#7A5A08', '#C49412', '#FFD45E', '#FFEDA8', '#FFFBEA'),
                  ['..WW.', '.WW..', 'WWWW.', '..WW.', '.WW..'], '#FFFFFF'),
        'vital': (ramp('#3A0A22', '#7A1448', '#C42A78', '#FF8FB8', '#FFC8DC', '#FFF2F7'),
                  ['.W.W.', 'WWWWW', 'WWWWW', '.WWW.', '..W..'], '#FFFFFF'),
        'guard': (ramp('#0A1A3A', '#14347A', '#2A5AC4', '#6FA8FF', '#B8D6FF', '#F0F7FF'),
                  ['WWWWW', 'WHHHW', 'WHHHW', '.WHW.', '..W..'], '#FFFFFF'),
        'tide': (ramp('#04262E', '#08475A', '#0F8F9E', '#5EF2E0', '#B0FFF4', '#F0FFFE'),
                 ['.....', 'W..W.', '.WW.W', '....W', '.....'], '#FFFFFF'),
        'lucky': (ramp('#0E2A06', '#1E5A0C', '#3A9A1A', '#9DFF7A', '#D2FFC0', '#F6FFF0'),
                  ['.W.W.', 'WWWWW', '.WHW.', 'WWWWW', '.W.W.'], '#FFFFFF'),
        # v0.7.1 Tideborn Pearl: white-gold with a sea-glass wave crest
        'tideborn': (ramp('#2A1C04', '#6A4A0C', '#B88A22', '#FFE08A', '#FFF3C8', '#FFFDF4'),
                     ['W.W.W', 'WWWWW', '.....', '.HHH.', 'HH.HH'], '#5EF2E0'),
    }
    for k, (rmp, glyph, gcol) in kinds.items():
        im = shaded(16, 16, [Shape(7.5, 7.5, 5.6, 5.6, 0, 0.85)], rmp, spec=0.97, ambient=0.4)
        for y, row in enumerate(glyph):
            for x, ch in enumerate(row):
                if ch in 'WH':
                    f = 0.75 if ch == 'W' else 0.45
                    r, g, b, a = im.getpixel((x + 6, y + 5))
                    wr, wg, wb, _ = C(gcol)
                    im.putpixel((x + 6, y + 5), (int(r + (wr - r) * f), int(g + (wg - g) * f), int(b + (wb - b) * f), max(a, 255)))
        put(im, [(5, 4), (6, 4), (5, 5)], '#FFFFFF')
        im = add_outline(im, C('#141020'))
        # four silver claws gripping the pearl
        claw, claw_d = ('#FFE7A0', '#B8862A') if k == 'tideborn' else ('#D6DEE8', '#8C98AA')
        put(im, [(3, 4), (12, 4), (3, 11), (12, 11)], claw)
        put(im, [(4, 3), (11, 3), (4, 12), (11, 12)], claw_d)
        put(im, [(13, 13), (2, 2)], '#FFFFFF')
        T['boost_' + k] = im


# ====================================================================== armor icons and layers
SHORE = ramp('#163231', '#244F4A', '#357A6F', '#56A593', '#90D4BC', '#D8F5E8')
REEF = ramp('#3A0D18', '#6E1D35', '#A9354F', '#D9637A', '#FF9DB0', '#FFE0E6')
TIDE = ramp('#0A1430', '#13265A', '#21408A', '#3A64BA', '#6E9BE0', '#BFD8FF')
LAYERS = {}


def armor():
    pieces = ['helmet', 'chestplate', 'leggings', 'boots']
    for p in pieces:
        base = gmap(vanilla(f'item/leather_{p}'), SHORE)
        ov = gmap(vanilla(f'item/leather_{p}_overlay'), ramp('#6B4F24', '#B08A4E', '#E2C48A'))
        T[f'shoreline_{p}'] = overlay(base, ov)
        T[f'reef_{p}'] = gmap(vanilla(f'item/chainmail_{p}'), REEF)
    tb = gmap(vanilla('item/iron_boots'), TIDE)
    px = tb.load()
    # gold cuffs on the top row of each boot
    for x in range(16):
        for y in range(16):
            if px[x, y][3] and y in (6, 7) and px[x, y][:3] != TIDE[0][:3]:
                px[x, y] = C('#F2C14E') if y == 6 else C('#B8862A')
    T['tidewalker_boots'] = tb
    # ---- worn layers (64x32)
    from PIL import Image as _I

    def eq(path):
        return _I.open(f'{VTEX}/entity/equipment/{path}.png').convert('RGBA')
    lth = gmap(eq('humanoid/leather'), SHORE)
    LAYERS[('humanoid', 'shoreline')] = lth
    LAYERS[('humanoid_leggings', 'shoreline')] = gmap(eq('humanoid_leggings/leather'), SHORE)
    LAYERS[('humanoid', 'reef')] = gmap(eq('humanoid/chainmail'), REEF)
    LAYERS[('humanoid_leggings', 'reef')] = gmap(eq('humanoid_leggings/chainmail'), REEF)
    tw = gmap(eq('humanoid/iron'), TIDE)
    LAYERS[('humanoid', 'tidewalker')] = tw


def abyss_layers():
    from PIL import Image as _I

    def eq(path):
        return _I.open(f'{VTEX}/entity/equipment/{path}.png').convert('RGBA')
    LAYERS[('humanoid', 'abyssal')] = glow_tips(gmap(eq('humanoid/iron'), ABYSSR), 0.55)
    LAYERS[('humanoid_leggings', 'abyssal')] = glow_tips(gmap(eq('humanoid_leggings/iron'), ABYSSR), 0.55)


def v07():
    """v0.7 boss drops and the equipment made from them."""
    # ---- Mossback Shell: a curved shell plate, seams and a tuft of moss
    pal = {'1': '#2A3418', '2': '#4A5A2A', '3': '#5E7034', '4': '#7C9244', 'm': '#5C9E33', 'M': '#9BD84A', 'a': '#FFC65A'}
    T['mossback_shell'] = ascii_sprite([
        '................',
        '.....mMm........',
        '...mmMmm222.....',
        '..m3333212222...',
        '..3343321334322.',
        '.234433213443321',
        '.2344331a344331.',
        '.1233321233321..',
        '.1222211222221..',
        '.21111222111112.',
        '..2233312333322.',
        '..1233312333221.',
        '...11122211111..',
        '.....1111111....',
        '................',
        '................'], pal, outline='#141A0C')
    # ---- Venom Spine: a long red-and-white spine with a glowing green tip
    pal = {'r': '#C8264A', 'R': '#E0476A', 'w': '#F6E6EE', 'g': '#C8FF4A', 'G': '#F0FFC0', 'd': '#7A1050'}
    T['venom_spine'] = ascii_sprite([
        '..............Gg',
        '.............gg.',
        '............wd..',
        '...........rw...',
        '..........Rr....',
        '.........ww.....',
        '........rd......',
        '.......Rr.......',
        '......ww........',
        '.....rd.........',
        '....Rr..........',
        '...ww...........',
        '..rd............',
        '.dr.............',
        '.d..............',
        '................'], pal, outline='#2A0614')
    # ---- Gloom Lure: a glowing bulb on a short curled stalk
    pal = {'s': '#1E4A4A', 'S': '#2E6A6A', 'y': '#FFF27A', 'Y': '#FFFFFF', 'g': '#E6FF8A', 'G': '#3FF2C0'}
    T['gloom_lure'] = ascii_sprite([
        '................',
        '....sSSs........',
        '...s....S.......',
        '...s.....S......',
        '....s.....S.....',
        '..........S.....',
        '..........s.....',
        '.........GgG....',
        '........GgyyG...',
        '.......GgyYYyG..',
        '.......GyyYYyG..',
        '.......GgyyygG..',
        '........GgggG...',
        '.........GGG....',
        '................',
        '................'], pal, outline='#061416')
    for x, y in ((10, 9), (11, 9)):
        T['gloom_lure'].putpixel((x, y), C('#FFFFFF'))
    # ---- Manta Wing: a dark violet wingtip with glowing veins
    pal = {'1': '#1A1250', '2': '#2A1F6B', '3': '#3A2C8A', '4': '#9C8CFF', 'v': '#7FF2FF', 'V': '#FFFFFF', 'b': '#E8E4FF'}
    T['manta_wing'] = ascii_sprite([
        '................',
        '..............4.',
        '............443.',
        '..........44v32.',
        '........443v321.',
        '......4433v3221.',
        '....443vv33221..',
        '..44vvV333221...',
        '.4333332222b1...',
        '..222222221bb...',
        '...1111111bb....',
        '.....bbbbbb.....',
        '................',
        '................',
        '................',
        '................'], pal, outline='#0C0826')
    # ---- equipment
    buckle = ['................'] * 8 + [
        '......mmmm......',
        '.....m2332m.....',
        '.....m3443m.....',
        '.....m2332m.....',
        '......mMMm......',
        '................',
        '................',
        '................']
    T['mossback_belt'] = belt(('#2A3418', '#4A5A2A', '#6B7E3A'), buckle,
                              {'m': '#5C9E33', 'M': '#9BD84A', '2': '#4A5A2A', '3': '#5E7034', '4': '#FFC65A'})
    spines = ['................'] * 8 + [
        '.....g.g.g......',
        '.....r.w.r......',
        '.....rwrwr......',
        '......rRr.......',
        '.......R........',
        '................',
        '................',
        '................']
    T['venom_necklace'] = necklace(('#F6E6EE', '#C8264A'), spines,
                                   {'g': '#C8FF4A', 'r': '#C8264A', 'R': '#FF4FB8', 'w': '#F6E6EE'})
    T['gloom_cloak'] = cloak(['#08262A', '#0E3A3E', '#16504F'], '#3FF2C0', ('#FFF27A', '#B8A83A'))
    T['manta_bracelet'] = bracelet(('#120C38', '#2A1F6B', '#3A2C8A', '#9C8CFF'), gem=('#7FF2FF', '#FFFFFF'))
