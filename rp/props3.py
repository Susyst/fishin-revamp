"""v0.8.1 Mythic boss models: Hringorm's segments, Kerys, Timingila, and their projectiles and rune pools.
Every body faces -z (the way its hitbox looks). Light is kept to small eyes and runes: no glowing stripes."""
import math

from boxes import Box, BoxModel, noise, solid, spots, Mat
from art import C
from props import NONE_DISP

DISP = {'gui': {'rotation': [20, 135, 0], 'translation': [0, 0, 0], 'scale': [0.32, 0.32, 0.32]}}


def scales(base, edge, every=3):
    """Overlapping scale rows: a darker lip at the bottom of each scale, offset every other row."""
    cb = [C(c) for c in base]
    ce = C(edge)

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0))
        px = im.load()
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                row = y // every
                xx = x + (every // 2 if row % 2 else 0)
                lip = y % every == every - 1 or (xx % every == 0 and y % every == every - 2)
                c = ce if lip else cb[(xx // every + row) % len(cb)]
                if not lip and rnd.random() < 0.12:
                    c = tuple(min(255, int(v * 1.1)) for v in c[:3]) + (255,)
                px[x, y] = c
        return im
    return Mat(f)


def runes(base, glyph, every=6):
    """Dark stone-like hide with small angular rune marks (the only light on Hringorm)."""
    cb = [C(c) for c in base]
    cg = C(glyph)

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0))
        px = im.load()
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                px[x, y] = rnd.choice(cb)
        W, H = im.size
        for gy in range(1, H - 2, every):
            for gx in range(1 + (gy // every) % 2 * 2, W - 2, every):
                k = rnd.randrange(3)
                pts = [(0, 0), (0, 1), (0, 2), (1, k)] if k else [(0, 0), (1, 1), (2, 2), (0, 2)]
                for dx, dy in pts:
                    if gx + dx < W and gy + dy < H:
                        px[gx + dx, gy + dy] = cg
        return im
    return Mat(f)


def suckers(base, ring, every=4):
    cb = [C(c) for c in base]
    cr = C(ring)

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0))
        px = im.load()
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                c = rnd.choice(cb)
                if (x % every in (1, 2)) and (y % every in (1, 2)) and ((x // every + y // every) % 2 == 0):
                    c = cr
                px[x, y] = c
        return im
    return Mat(f)


def rune_disc(col, faint):
    """A flat rune circle: an outer ring, an inner ring and rune ticks between them."""
    c, fa = tuple(col), tuple(faint)

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (w, h), (0, 0, 0, 0))
        px = im.load()
        r = w / 2
        for y in range(h):
            for x in range(w):
                d = math.hypot(x + 0.5 - r, y + 0.5 - r)
                a = math.atan2(y + 0.5 - r, x + 0.5 - r)
                if r - 2.5 <= d <= r - 0.5 or r * 0.62 - 1 <= d <= r * 0.62:
                    px[x, y] = c
                elif r * 0.66 < d < r - 3.5 and int((a + math.pi) / (2 * math.pi) * 24) % 2 == 0 \
                        and abs(((a + math.pi) / (2 * math.pi) * 24) % 1 - 0.5) < 0.18:
                    px[x, y] = c
                elif d < r - 2.5:
                    px[x, y] = fa
        return im
    return Mat(f)


# ---------------------------------------------------------------- palettes
H_SCALE = scales(['#22403F', '#294B4A', '#1C3634'], '#0F201F')
H_BACK = runes(['#16292A', '#1A2F30', '#132425'], '#8FE8F2')
H_BELLY = noise(['#8FA59A', '#9CB2A6', '#83988D'])
H_FIN = noise(['#4F7A80', '#5A878C', '#466E74'])
H_FROST = noise(['#D8F2F2', '#C6E6E8', '#E8FAFA'])
H_EYE = solid('#9FF2FF')
H_MOUTH = solid('#081012')
FANG = noise(['#E8F2EE', '#D2E2DC', '#F6FFFA'])

K_MANTLE = spots(['#7A1E3A', '#862443', '#6C1A33'], '#A8385A', every=5)
K_MANTLE_DK = noise(['#551228', '#5E152C', '#4B1024'])
K_ARM = suckers(['#8E2848', '#7E2240', '#962C4E'], '#E8B8C8')
K_ARM_TIP = noise(['#B24466', '#C25073', '#A63C5C'])
K_EYE = solid('#FFD25A')
K_PUPIL = solid('#1A0610')
K_FIN = noise(['#9A3456', '#A63C60', '#8E2E4E'])
K_BEAK = noise(['#2A2024', '#3A2E30'])

T_HIDE = scales(['#1E2450', '#232A5C', '#1A1F46'], '#10142E', every=4)
T_BELLY = noise(['#C8B48A', '#D6C49A', '#BBA77C'])
T_GOLD = noise(['#E8B04A', '#F2C25A', '#D69E3C'])
T_GOLD_DK = noise(['#A87A2A', '#B88A32'])
T_RUBY = solid('#E83A4A')
T_MOUTH = solid('#0A0612')
T_ARM = suckers(['#262E66', '#2C3572', '#20285A'], '#C8B48A')


# ---------------------------------------------------------------- Hringorm
def hringorm():
    M = {}
    teeth = []
    for i, x in enumerate((1.0, 3.6, 6.2, 8.8, 11.4, 14.0)):
        h = 2.4 if i in (1, 4) else 1.5
        teeth.append(Box((x, 1.0 - h, -11.0), (x + 1.0, 1.0, -10.0), FANG))
        teeth.append(Box((x + 0.6, -1.2, -9.6), (x + 1.4, -1.2 + h, -8.8), FANG))
    M['hringorm_head'] = BoxModel('hringorm_head', [
        Box((-1.0, 0.0, -2.0), (17.0, 12.0, 20.0), H_SCALE, faces={'up': H_BACK}),       # skull
        Box((0.5, 1.0, -12.0), (15.5, 9.0, -2.0), H_SCALE, faces={'up': H_BACK}),         # long snout
        Box((0.5, -4.0, -11.0), (15.5, -1.0, 12.0), H_BELLY),                             # lower jaw
        Box((1.0, -1.0, -10.5), (15.0, 1.0, 6.0), H_MOUTH),                               # the gape
        Box((-1.3, 6.5, 0.5), (-1.0, 8.5, 3.5), H_EYE, light=12),                         # small cold eyes
        Box((17.0, 6.5, 0.5), (17.3, 8.5, 3.5), H_EYE, light=12),
        Box((-2.0, 8.5, -1.0), (4.0, 11.0, 6.0), H_FIN), Box((12.0, 8.5, -1.0), (18.0, 11.0, 6.0), H_FIN),   # brows
        # antler-like frost horns sweeping back
        Box((1.0, 11.0, 6.0), (3.0, 13.0, 24.0), H_FROST, rot=('x', 22.5, (2.0, 12.0, 6.0))),
        Box((13.0, 11.0, 6.0), (15.0, 13.0, 24.0), H_FROST, rot=('x', 22.5, (14.0, 12.0, 6.0))),
        Box((-3.0, 10.0, 10.0), (1.0, 11.5, 12.0), H_FROST, rot=('z', 22.5, (1.0, 10.5, 11.0))),
        Box((15.0, 10.0, 10.0), (19.0, 11.5, 12.0), H_FROST, rot=('z', -22.5, (15.0, 10.5, 11.0))),
        Box((7.0, 12.0, 4.0), (9.0, 17.0, 18.0), H_FIN),                                  # crest
        Box((-5.0, 0.0, 13.0), (-1.0, 10.0, 15.0), H_FIN, rot=('y', -22.5, (-1.0, 5, 14))),   # gill frills
        Box((17.0, 0.0, 13.0), (21.0, 10.0, 15.0), H_FIN, rot=('y', 22.5, (17.0, 5, 14))),
    ] + teeth, display=DISP, seed=401, tex_size=128)

    def body(fin):
        bx = [
            Box((0.0, 0.0, -2.0), (16.0, 13.0, 18.0), H_SCALE, faces={'up': H_BACK}),
            Box((1.0, -0.6, -1.0), (15.0, 0.0, 17.0), H_BELLY),
        ]
        for z in (0.0, 6.0, 12.0):
            bx.append(Box((7.0, 13.0, z), (9.0, 15.5, z + 4.0), H_FROST))                 # ice spines
        if fin:
            bx += [
                Box((7.3, 13.0, -1.0), (8.7, 23.0, 14.0), H_FIN, rot=('x', 22.5, (8, 13.0, -1.0))),
                Box((-5.0, 2.0, 2.0), (0.0, 3.0, 10.0), H_FIN, rot=('z', -22.5, (0, 2.5, 6))),
                Box((16.0, 2.0, 2.0), (21.0, 3.0, 10.0), H_FIN, rot=('z', 22.5, (16, 2.5, 6))),
            ]
        return bx
    M['hringorm_body'] = BoxModel('hringorm_body', body(False), display=DISP, seed=402)
    M['hringorm_fin'] = BoxModel('hringorm_fin', body(True), display=DISP, seed=403)
    M['hringorm_tail'] = BoxModel('hringorm_tail', [
        Box((2.0, 2.0, -2.0), (14.0, 11.0, 12.0), H_SCALE, faces={'up': H_BACK}),
        Box((4.0, 3.0, 12.0), (12.0, 10.0, 20.0), H_SCALE),
        Box((6.0, 4.5, 20.0), (10.0, 8.5, 26.0), H_SCALE),
        Box((-6.0, 5.8, 22.0), (22.0, 7.2, 30.0), H_FIN),                                 # the fluke
        Box((6.5, 8.5, 21.0), (9.5, 10.0, 26.0), H_FROST),
    ], display=DISP, seed=404)
    M['rune_shard'] = BoxModel('rune_shard', [
        Box((7.0, 7.0, 2.0), (9.0, 9.0, 13.0), H_FROST, light=10),
        Box((7.4, 7.4, 0.0), (8.6, 8.6, 2.0), H_EYE, light=15),
        Box((6.5, 7.5, 5.0), (9.5, 8.5, 9.0), runes(['#16292A'], '#8FE8F2', 3), light=8),
    ], display=NONE_DISP, seed=405)
    M['rune_circle'] = BoxModel('rune_circle', [
        Box((0, 8, 0), (16, 8.05, 16), rune_disc((120, 255, 170, 230), (60, 200, 120, 40)), light=15,
            skip=('north', 'south', 'east', 'west')),
    ], display={'gui': {'rotation': [90, 0, 0], 'translation': [0, 0, 0], 'scale': [0.8, 0.8, 0.8]}},
        seed=406, ppu=4, tex_size=128)
    return M


# ---------------------------------------------------------------- Kerys: an upright giant squid, arms fanned out
def kerys(spread=False):
    eye = [Box((1.6, 7.0, -4.2), (5.4, 11.0, -4.0), K_EYE, light=12),
           Box((10.6, 7.0, -4.2), (14.4, 11.0, -4.0), K_EYE, light=12),
           Box((2.8, 8.0, -4.4), (4.2, 10.4, -4.2), K_PUPIL),
           Box((11.8, 8.0, -4.4), (13.2, 10.4, -4.2), K_PUPIL)]
    bx = [
        Box((1.0, 4.0, -4.0), (15.0, 14.0, 8.0), K_MANTLE),                               # head
        Box((2.0, 14.0, -2.0), (14.0, 30.0, 8.0), K_MANTLE, faces={'south': K_MANTLE_DK}),  # mantle rising behind
        Box((4.0, 30.0, 0.0), (12.0, 36.0, 6.0), K_MANTLE),                               # mantle tip
        Box((-5.0, 24.0, 1.0), (2.0, 32.0, 2.0), K_FIN, rot=('z', 22.5, (2, 28, 1.5))),   # fins at the tip
        Box((14.0, 24.0, 1.0), (21.0, 32.0, 2.0), K_FIN, rot=('z', -22.5, (14, 28, 1.5))),
        Box((6.0, 2.0, -5.0), (10.0, 4.0, -2.0), K_BEAK),                                 # beak under the eyes
    ] + eye
    # eight arms: a fan of four in front (curling up, ready to strike) and two each side hanging down
    tilt = -45 if spread else -22.5
    for i, x in enumerate((1.0, 4.6, 8.2, 11.8)):
        bx.append(Box((x, -14.0, -4.0), (x + 3.2, 4.0, -1.0), K_ARM, rot=('x', tilt, (x + 1.6, 4.0, -2.5))))
        bx.append(Box((x + 0.6, -20.0, -3.6), (x + 2.6, -14.0, -1.4), K_ARM_TIP, rot=('x', tilt, (x + 1.6, 4.0, -2.5))))
    for side, x0 in ((-1, -2.0), (1, 15.0)):
        for z in (0.5, 5.0):
            bx.append(Box((x0, -12.0, z), (x0 + 3.0, 5.0, z + 3.0), K_ARM,
                          rot=('z', 22.5 * side if not spread else 45 * side, (x0 + 1.5, 5.0, z + 1.5))))
    # two long feeding tentacles reaching forward along the water
    for x in (3.0, 11.0):
        bx.append(Box((x, -2.0, -26.0), (x + 2.0, 0.0, -2.0), K_ARM))
        bx.append(Box((x - 0.8, -2.6, -30.0), (x + 2.8, 0.6, -25.0), K_ARM_TIP))
    return bx


# ---------------------------------------------------------------- Timingila: a whale-kraken wearing temple gold
def timingila(open_maw=False):
    jaw_y = -9.0 if open_maw else -5.0
    teeth = []
    for i, x in enumerate((1.0, 3.8, 6.6, 9.4, 12.2)):
        teeth.append(Box((x, 0.0 - (2.6 if i % 2 else 1.6), -13.6), (x + 1.4, 0.0, -12.4), FANG))
        teeth.append(Box((x + 0.7, jaw_y + 3.0, -12.6), (x + 1.9, jaw_y + 3.0 + (2.2 if i % 2 else 1.4), -11.6), FANG))
    bx = [
        Box((-1.0, 0.0, -14.0), (17.0, 14.0, 14.0), T_HIDE, faces={'down': T_BELLY}),    # the great head
        Box((0.0, jaw_y, -13.0), (16.0, jaw_y + 3.0, 10.0), T_BELLY, faces={'up': T_MOUTH}),   # lower jaw
        Box((0.5, jaw_y + 3.0, -12.5), (15.5, 0.0, 6.0), T_MOUTH),                        # the maw
        Box((1.0, 1.0, 14.0), (15.0, 13.0, 26.0), T_HIDE),                                # body
        Box((4.0, 3.0, 26.0), (12.0, 11.0, 32.0), T_HIDE),
        Box((-6.0, 6.2, 28.0), (22.0, 7.8, 32.0), T_HIDE),                                # flukes
        # temple gold: a circlet round the brow with a ruby, and two rings on the body
        Box((-1.4, 10.0, -14.4), (17.4, 12.0, -6.0), T_GOLD),
        Box((6.6, 10.4, -14.8), (9.4, 13.6, -14.4), T_RUBY, light=10),
        Box((0.6, 0.6, 16.0), (15.4, 13.4, 18.0), T_GOLD),
        Box((0.6, 0.6, 21.0), (15.4, 13.4, 22.0), T_GOLD_DK),
        Box((-1.3, 7.0, -8.0), (-1.0, 9.0, -5.0), T_RUBY, light=12),                      # eyes
        Box((17.0, 7.0, -8.0), (17.3, 9.0, -5.0), T_RUBY, light=12),
        Box((7.0, 14.0, -4.0), (9.0, 20.0, 8.0), T_GOLD_DK, rot=('x', 22.5, (8, 14, -4))),   # gilded crest
        Box((-6.0, 1.0, 2.0), (-1.0, 2.5, 12.0), T_HIDE, rot=('z', -22.5, (-1, 1.8, 7))),    # flippers
        Box((17.0, 1.0, 2.0), (22.0, 2.5, 12.0), T_HIDE, rot=('z', 22.5, (17, 1.8, 7))),
    ] + teeth
    # kraken arms trailing from under the jaw, curling outward
    for i, (x, a) in enumerate(((0.0, -22.5), (4.5, 0), (9.5, 0), (14.0, 22.5))):
        bx.append(Box((x, -14.0, -2.0), (x + 2.6, jaw_y, 1.0), T_ARM, rot=('z', a, (x + 1.3, jaw_y, -0.5))))
        bx.append(Box((x + 0.4, -15.0, -2.0), (x + 2.2, -14.0, -9.0), T_ARM, rot=('z', a, (x + 1.3, jaw_y, -0.5))))
    return bx


def projectiles():
    M = {}
    M['kerys_ink'] = BoxModel('kerys_ink', [
        Box((5.5, 5.5, 5.5), (10.5, 10.5, 10.5), noise(['#1A0A14', '#24101C', '#140810'])),
        Box((4.8, 6.4, 6.4), (11.2, 9.6, 9.6), noise(['#1A0A14', '#24101C'])),
        Box((6.4, 4.8, 6.4), (9.6, 11.2, 9.6), noise(['#1A0A14', '#24101C'])),
        Box((6.8, 6.8, 4.6), (9.2, 9.2, 11.4), solid('#C2386A'), light=10),
    ], display=NONE_DISP, seed=411)
    M['gold_disc'] = BoxModel('gold_disc', [
        Box((3.0, 7.4, 3.0), (13.0, 8.6, 13.0), T_GOLD, light=8),
        Box((5.0, 7.2, 5.0), (11.0, 8.8, 11.0), T_GOLD_DK),
        Box((7.0, 7.0, 7.0), (9.0, 9.0, 9.0), T_RUBY, light=14),
    ], display=NONE_DISP, seed=412)
    return M


def build():
    M = hringorm()
    M['kerys_body'] = BoxModel('kerys_body', kerys(), display=DISP, seed=421, tex_size=128, scale=0.75, offset=(2, 0, 8))
    M['kerys_spread'] = BoxModel('kerys_spread', kerys(True), display=DISP, seed=421, tex_size=128, scale=0.75, offset=(2, 0, 8))
    M['timingila_body'] = BoxModel('timingila_body', timingila(), display=DISP, seed=431, tex_size=128)
    M['timingila_maw'] = BoxModel('timingila_maw', timingila(True), display=DISP, seed=431, tex_size=128)
    M.update(projectiles())
    return M
