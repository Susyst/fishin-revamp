"""v0.7 boss models: Old Mossback, the Venomfin, Gloomjaw, Thunderhide, their projectiles and the hatchling.
Every body faces -z (the datapack turns the fixed display around), like the Leviathan's parts."""
from boxes import Box, BoxModel, noise, solid, spots, Mat
from art import C
from props import head, B, eye_face, NONE_DISP, KELP, KELP_LT, ROCK, CORAL, CORAL_LT

DISP = {'gui': {'rotation': [20, 135, 0], 'translation': [0, 0, 0], 'scale': [0.4, 0.4, 0.4]}}


def bands(cols, width=2, along='x'):
    """Stripes across a face (along its texture x or y), with a little shading noise."""
    cs = [C(c) for c in cols]

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (w, h), (0, 0, 0, 0))
        px = im.load()
        for y in range(h):
            for x in range(w):
                k = (x if along == 'x' else y) // width
                c = cs[k % len(cs)]
                if rnd.random() < 0.18:
                    c = tuple(int(v * 0.88) for v in c[:3]) + (255,)
                px[x, y] = c
        return im
    return Mat(f)


def hexes(base, line, glow=None):
    """A turtle-shell plate pattern: darker seams every few pixels."""
    cb, cl = C(base[0]), C(line)
    alt = [C(c) for c in base]

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (w, h), (0, 0, 0, 0))
        px = im.load()
        for y in range(h):
            for x in range(w):
                seam = (x + (y // 4) * 2) % 5 == 0 or y % 4 == 0
                c = cl if seam else alt[(x * 7 + y * 3) % len(alt)]
                if not seam and rnd.random() < 0.15:
                    c = tuple(min(255, int(v * 1.12)) for v in c[:3]) + (255,)
                px[x, y] = c
        return im
    return Mat(f)


# ---------------------------------------------------------------- materials
SHELL = hexes(['#4A5A2A', '#56662F', '#3F4E24'], '#2A3418')
SHELL_TOP = hexes(['#5E7034', '#6B7E3A', '#51622C'], '#33401C')
MOSS = spots(['#4C8A2A', '#5C9E33', '#3F7A22'], '#9BD84A', every=4)
SKIN = noise(['#6E7A4A', '#7C8854', '#626D40'])
SKIN_DK = noise(['#55603A', '#4A5432'])
BELLY = noise(['#C9B98A', '#D8C898', '#BBAA7C'])
BEAK = noise(['#3A3A2A', '#4A4A34'])
WOOD = noise(['#5A3E24', '#6B4A2C', '#4E3520'])
LEAF = spots(['#3F8A2A', '#4C9E33', '#357A22'], '#B6F07A', every=5)
AMBER = solid('#FFC65A')

V_RED = '#C8264A'
V_WHITE = '#F6E6EE'
V_BODY = bands([V_RED, V_RED, V_WHITE, '#7A1050'], 2)
V_BODY_UP = bands([V_RED, '#9A1A3A', V_WHITE], 2)
V_FIN = bands([V_RED, V_WHITE], 1, along='y')
V_HEAD = noise(['#B32244', '#C8264A', '#A61E3E'])
V_TIP = solid('#C8FF4A')
V_PINK = noise(['#FF4FB8', '#FF7FCB'])

G_BODY = spots(['#0E2A2E', '#12343A', '#0A2226'], '#1E5A5A', every=5)
G_TOP = noise(['#0A1E22', '#0E262A'])
G_JAW = noise(['#16363A', '#1C4044', '#12302E'])
G_MOUTH = solid('#05090B')
FANG = noise(['#E8F2EE', '#D2E2DC', '#F6FFFA'])
G_STALK = noise(['#1E4A4A', '#245656'])
G_LURE = noise(['#FFF27A', '#F2FFB0', '#E6FF8A'])
G_LURE_DIM = noise(['#3A4A3A', '#2E3A30'])
G_GLOW = noise(['#3FF2C0', '#5EF2D0'])
G_FIN = noise(['#163E40', '#1A4A4A', '#123234'])

M_TOP = spots(['#2A1F6B', '#30247A', '#241A5E'], '#4A3CA8', every=6)
M_WING = noise(['#30247A', '#2A1F6B', '#362A88'])
M_BELLY = noise(['#E8E4FF', '#D8D2F6', '#F2F0FF'])
M_VEIN = noise(['#7FF2FF', '#A8F8FF'])
M_EDGE = noise(['#9C8CFF', '#B0A2FF'])
M_SPARK = solid('#FFE14D')


def mossback(withdrawn=False):
    bx = [
        Box((0, 3, -2), (16, 5, 18), BELLY),                                       # plastron
        Box((-1, 5, -3), (17, 11, 19), SHELL),                                     # shell
        Box((1, 11, -1), (15, 14, 17), SHELL_TOP),                                 # dome
        Box((3, 14, 2), (13, 15.5, 14), SHELL_TOP),
        Box((2, 14, 0), (14, 14.6, 16), MOSS),                                     # the island: moss,
        Box((-1.3, 7, -3.3), (17.3, 7.6, 19.3), MOSS),                             # a moss band round the rim
        Box((6.5, 15.5, 7), (8.5, 21.5, 9), WOOD),                                 # a little tree,
        Box((4, 21, 5), (11, 24, 12), LEAF),
        Box((5, 24, 6), (10, 25, 11), LEAF),
        Box((11, 14.6, 2), (13, 18, 4), CORAL), Box((11.4, 18, 2.4), (12.6, 19.5, 3.6), CORAL_LT),   # coral,
        Box((3, 14.6, 12), (4, 20, 13), KELP), Box((4.5, 14.6, 13.5), (5.5, 18, 14.5), KELP_LT),     # kelp,
        Box((9, 14.6, 11), (12, 16.4, 14), ROCK),                                  # and a rock
        Box((1.5, 14.6, 4), (2.5, 15.4, 5), AMBER, light=12),                      # glowing amber barnacles
        Box((13.5, 12, 13), (14.5, 13, 14), AMBER, light=12),
        Box((8.5, 14.6, 15), (9.5, 15.4, 16), AMBER, light=12),
    ]
    if withdrawn:
        bx += [Box((4, 5.5, -3.2), (12, 10, -3.0), SKIN_DK), Box((6.5, 3.5, 18.8), (9.5, 5, 19.1), SKIN_DK)]
        return bx
    face = eye_face(SKIN, [(0.05, 0.3, 0.22, 0.2), (0.73, 0.3, 0.22, 0.2)], white='#FFC65A', pupil='#1A1A10')
    bx += [
        Box((5, 5, -7), (11, 10, -3), SKIN),                                       # neck
        Box((4, 6, -13), (12, 12, -7), SKIN, faces={'north': face}),               # head
        Box((5, 5.4, -14), (11, 8.5, -13), BEAK),                                  # beak
        Box((3.8, 9.5, -11.5), (4.0, 10.5, -9.5), AMBER, light=14),                # side eyes
        Box((12.0, 9.5, -11.5), (12.2, 10.5, -9.5), AMBER, light=14),
        Box((5, 12, -12), (11, 12.6, -8), MOSS),                                   # moss on its brow
        Box((1, 0, 0), (5, 3, 4), SKIN_DK), Box((11, 0, 0), (15, 3, 4), SKIN_DK),  # stubby front legs
        Box((-6, 2.5, -1), (0, 4, 5), SKIN, rot=('y', -22.5, (0, 3, 2))),          # front flippers
        Box((16, 2.5, -1), (22, 4, 5), SKIN, rot=('y', 22.5, (16, 3, 2))),
        Box((-3, 0, 12), (2, 4, 17), SKIN_DK), Box((14, 0, 12), (19, 4, 17), SKIN_DK),   # back legs
        Box((6.5, 3, 19), (9.5, 5, 23), SKIN),                                     # tail
    ]
    return bx


def hatchling():
    face = eye_face(SKIN, [(0.1, 0.3, 0.3, 0.3), (0.6, 0.3, 0.3, 0.3)], white='#FFC65A', pupil='#1A1A10')
    return [
        B(-4.5, -3.5, -3.5, 4.5, 1.0, 4.5, SHELL),
        B(-3.5, 1.0, -2.5, 3.5, 2.6, 3.5, SHELL_TOP),
        B(-2.5, 2.6, -1.5, 2.5, 3.2, 2.5, MOSS),
        B(-0.4, 3.2, 0.0, 0.4, 4.6, 0.8, KELP_LT),                                 # a sprout
        B(-1.6, -3.0, -6.6, 1.6, 0.0, -3.5, SKIN, faces={'north': face}),          # head
        B(-6.5, -3.4, -2.0, -4.5, -2.6, 1.5, SKIN), B(4.5, -3.4, -2.0, 6.5, -2.6, 1.5, SKIN),   # flippers
        B(-4.0, -4.0, 2.0, -2.5, -3.5, 4.0, SKIN_DK), B(2.5, -4.0, 2.0, 4.0, -3.5, 4.0, SKIN_DK),
    ]


def venomfin():
    face = eye_face(V_HEAD, [(0.05, 0.25, 0.25, 0.25), (0.7, 0.25, 0.25, 0.25)], white='#C8FF4A', pupil='#1A0010')
    bx = [
        Box((5, 5, -4), (11, 11, 10), V_BODY, faces={'up': V_BODY_UP}),            # striped body
        Box((5.5, 5.5, -8), (10.5, 10.5, -4), V_HEAD, faces={'north': face}),      # head
        Box((6.5, 5.5, -9), (9.5, 7, -8), V_HEAD),                                 # mouth
        Box((6.5, 6, 10), (9.5, 10, 13), V_BODY),                                  # tail stock
        Box((7.5, 3, 13), (8.5, 13, 17), V_FIN),                                   # tail fan
        Box((6, 10.5, -7), (6.6, 13.5, -6.4), V_PINK), Box((9.4, 10.5, -7), (10, 13.5, -6.4), V_PINK),   # feelers
        Box((7.5, 1, 0), (8.5, 5, 1), V_FIN), Box((7.5, 0, 4), (8.5, 5, 5), V_FIN),   # belly spines
        Box((7.5, -0.6, 4), (8.5, 0, 5), V_TIP, light=15),
    ]
    # a crown of tall dorsal spines, each with a glowing poison tip
    for i, (z, h) in enumerate(((-3, 9), (-1, 12), (1, 13), (3, 12), (5, 11), (7, 9), (9, 7))):
        bx.append(Box((7.5, 11, z), (8.5, 11 + h, z + 0.9), V_FIN, rot=('x', 22.5, (8, 11, z))))
        bx.append(Box((7.6, 11 + h, z + 0.05), (8.4, 12 + h, z + 0.85), V_TIP, light=15, rot=('x', 22.5, (8, 11, z))))
    # feathered pectoral fans: rays fanning out from each side
    for i, a in enumerate((-45, -22.5, 0, 22.5)):
        z = 0 + i * 2.2
        bx.append(Box((-5, 7.6, z), (5, 8.4, z + 1.2), V_FIN, rot=('z', a, (5, 8, z))))
        bx.append(Box((11, 7.6, z), (21, 8.4, z + 1.2), V_FIN, rot=('z', -a, (11, 8, z))))
        bx.append(Box((-5.6, 7.7, z + 0.2), (-5, 8.3, z + 1.0), V_TIP, light=13, rot=('z', a, (5, 8, z))))
        bx.append(Box((21, 7.7, z + 0.2), (21.6, 8.3, z + 1.0), V_TIP, light=13, rot=('z', -a, (11, 8, z))))
    return bx


def gloomjaw(dim=False):
    lure = G_LURE_DIM if dim else G_LURE
    ll = None if dim else 15
    teeth = []
    for i, x in enumerate((1.5, 3.5, 5.5, 7.5, 9.5, 11.5, 13.5)):
        h = 3.2 if i in (1, 5) else 2.2
        teeth.append(Box((x, 2.6 - h + 1, -6.4), (x + 0.8, 2.6, -5.6), FANG))              # upper fangs
        teeth.append(Box((x + 0.9, 3, -9.6), (x + 1.6, 3 + h, -8.9), FANG))               # lower needles
    bx = [
        Box((1, 3, -6), (15, 13, 10), G_BODY, faces={'up': G_TOP}),                # the huge head-body
        Box((2, 13, -4), (14, 15, 8), G_TOP),
        Box((0, -1, -10), (16, 3, 4), G_JAW),                                      # jutting lower jaw
        Box((1.5, 2.6, -9), (14.5, 3.1, -6), G_MOUTH),                             # inside the mouth
        Box((0.8, 9, -3), (1.0, 10.6, -1.4), G_GLOW, light=12),                    # small cold eyes
        Box((15.0, 9, -3), (15.2, 10.6, -1.4), G_GLOW, light=12),
        Box((0.8, 6, 1), (1.0, 6.6, 8), G_GLOW, light=10),                         # glowing side lines
        Box((15.0, 6, 1), (15.2, 6.6, 8), G_GLOW, light=10),
        Box((7, 15, 1), (9, 19, 7), G_FIN),                                        # ragged dorsal fin
        Box((-4, 4, 2), (1, 5, 7), G_FIN, rot=('z', 22.5, (1, 4.5, 4.5))),        # pectoral fins
        Box((15, 4, 2), (20, 5, 7), G_FIN, rot=('z', -22.5, (15, 4.5, 4.5))),
        Box((5, 5, 10), (11, 10, 15), G_BODY),                                     # tail
        Box((7.5, 2, 15), (8.5, 14, 19), G_FIN),
        # the lure: a stalk from the brow arching forward, and the bulb hanging off it
        Box((7.4, 15, -3), (8.6, 22, -1.8), G_STALK, rot=('x', -22.5, (8, 15, -2.4))),
        Box((7.4, 21, -10), (8.6, 22.2, -3), G_STALK),
        Box((7.6, 18, -10.2), (8.4, 21, -9.4), G_STALK),
        Box((6.5, 15, -11.3), (9.5, 18, -8.3), lure, light=ll),
        Box((7, 14.4, -10.8), (9, 15, -8.8), lure, light=ll),
    ] + teeth
    return bx


def thunderhide():
    bx = [
        Box((2, 6, -6), (14, 10, 14), M_TOP),                                      # body
        Box((3, 5.4, -5), (13, 6, 13), M_BELLY),                                   # belly
        Box((3, 6.5, -11), (5, 9, -6), M_TOP), Box((11, 6.5, -11), (13, 9, -6), M_TOP),   # head lobes
        Box((2.8, 8, -9), (3.0, 9, -7.5), M_VEIN, light=15), Box((13.0, 8, -9), (13.2, 9, -7.5), M_VEIN, light=15),  # eyes
        Box((7.4, 7.4, 14), (8.6, 8.4, 31), M_TOP),                                # whip tail
        Box((7.2, 7.2, 30), (8.8, 8.6, 32), M_SPARK, light=15),
        Box((5, 10, 0), (11, 10.6, 10), M_EDGE),                                   # back ridge
    ]
    for side in (-1, 1):
        def X(a, b):
            # mirror x across the body centre (8) for the right wing
            return (a, b) if side < 0 else (16 - b, 16 - a)
        x0, x1 = X(-14, 2)
        bx.append(Box((x0, 7, -2), (x1, 8.6, 10), M_WING, faces={'down': M_BELLY}))
        x0, x1 = X(-8, 2)
        bx.append(Box((x0, 7.1, -5), (x1, 8.5, -2), M_WING, faces={'down': M_BELLY}))
        x0, x1 = X(-10, 2)
        bx.append(Box((x0, 7.1, 10), (x1, 8.4, 13), M_WING, faces={'down': M_BELLY}))
        x0, x1 = X(-16, -14)
        bx.append(Box((x0, 7.3, 1), (x1, 8.3, 7), M_EDGE, light=8))                # wingtips
        for z in (0.5, 4.5, 8.5):                                                  # electric veins on top
            x0, x1 = X(-13, 1)
            bx.append(Box((x0, 8.6, z), (x1, 8.8, z + 0.6), M_VEIN, light=14))
    return bx


def projectiles():
    M = {}
    moss = noise(['#4A5148', '#5A6357', '#3E4440'])
    M['moss_stone'] = BoxModel('moss_stone', [
        Box((5, 5, 5), (11, 11, 11), moss), Box((4.4, 6, 6), (11.6, 10, 10), moss),
        Box((6, 10.4, 6), (10, 11.6, 10), MOSS), Box((5.6, 10.6, 5.6), (7, 11.4, 7), noise(['#9BD84A']), light=10),
    ], display=NONE_DISP, seed=301)
    M['venom_needle'] = BoxModel('venom_needle', [
        Box((7.4, 7.4, 2), (8.6, 8.6, 14), V_FIN, light=8),
        Box((7.6, 7.6, 0.5), (8.4, 8.4, 2), V_TIP, light=15),
        Box((7.6, 7.6, 14), (8.4, 8.4, 15.5), V_TIP, light=15),
    ], display=NONE_DISP, seed=302)
    M['gloom_orb'] = BoxModel('gloom_orb', [
        Box((5.5, 5.5, 5.5), (10.5, 10.5, 10.5), G_TOP), Box((4.8, 6.4, 6.4), (11.2, 9.6, 9.6), G_TOP),
        Box((6.4, 4.8, 6.4), (9.6, 11.2, 9.6), G_TOP), Box((6.4, 6.4, 4.8), (9.6, 9.6, 11.2), G_TOP),
        Box((6.8, 6.8, 4.6), (9.2, 9.2, 11.4), G_GLOW, light=15),
    ], display=NONE_DISP, seed=303)
    M['storm_orb'] = BoxModel('storm_orb', [
        Box((5.5, 5.5, 5.5), (10.5, 10.5, 10.5), M_VEIN, light=15),
        Box((4.8, 7.4, 7.4), (11.2, 8.6, 8.6), M_SPARK, light=15),
        Box((7.4, 4.8, 7.4), (8.6, 11.2, 8.6), M_SPARK, light=15),
        Box((7.4, 7.4, 4.8), (8.6, 8.6, 11.2), M_EDGE, light=15),
    ], display=NONE_DISP, seed=304)
    return M


def build():
    M = {
        'mossback_body': BoxModel('mossback_body', mossback(), display=DISP, seed=311, tex_size=128),
        'mossback_shell': BoxModel('mossback_shell', mossback(True), display=DISP, seed=311, tex_size=128),
        'hatchling_head': head('hatchling_head', hatchling(), seed=312),
        'venomfin_body': BoxModel('venomfin_body', venomfin(), display=DISP, seed=313, tex_size=128),
        'gloomjaw_body': BoxModel('gloomjaw_body', gloomjaw(), display=DISP, seed=314, tex_size=128),
        'gloomjaw_dim': BoxModel('gloomjaw_dim', gloomjaw(True), display=DISP, seed=314, tex_size=128),
        'thunderhide_body': BoxModel('thunderhide_body', thunderhide(), display=DISP, seed=315, tex_size=128),
    }
    M.update(projectiles())
    return M
