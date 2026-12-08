import math
import zlib
"""3D models: creature/boss headgear, the anchor, chests, projectiles, the Matriarch's crown, coral spikes."""
from boxes import Box, BoxModel, noise, solid, wood, metal, spots, streaks, painted, Mat
from art import C

HEAD_DISPLAY = {
    'head': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]},
    'gui': {'rotation': [30, 225, 0], 'translation': [0, 0, 0], 'scale': [0.5, 0.5, 0.5]},
    'ground': {'rotation': [0, 0, 0], 'translation': [0, 3, 0], 'scale': [0.3, 0.3, 0.3]},
    'fixed': {'rotation': [0, 180, 0], 'translation': [0, 0, 0], 'scale': [0.6, 0.6, 0.6]},
    'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [0.3, 0.3, 0.3]},
    'firstperson_righthand': {'rotation': [0, 45, 0], 'translation': [0, 0, 0], 'scale': [0.3, 0.3, 0.3]},
}


def head(name, boxes, seed=1, tex=64):
    # design units = head pixels (head spans -4..4); model = 8 + 1.6 * hp
    return BoxModel(name, boxes, scale=1.6, offset=(8, 8, 8), ppu=1, display=HEAD_DISPLAY, tex_size=tex, seed=seed)


def B(x1, y1, z1, x2, y2, z2, mat, **kw):
    return Box((x1, y1, z1), (x2, y2, z2), mat, **kw)


# ---------------------------------------------------------------- materials
FELT = noise(['#1A1F2E', '#222838', '#1E2433'])
GOLD = metal('#9A6A12', '#E0A93A', '#FFE29A')
BEARD = streaks(['#0F2A26', '#163B34', '#1F4E44', '#2C6658'])
BONE = solid('#EDE6D3')
RED_DOTS = spots(['#B3242B', '#A21F27', '#C22A31'], '#F2E6DA', every=4)
BLACK = noise(['#141414', '#1C1C1C'])
KELP = streaks(['#1D4A17', '#2A6420', '#357A28', '#4C9A33'])
KELP_LT = streaks(['#357A28', '#4C9A33', '#6FB548'])
INK = spots(['#1A1030', '#21153D', '#1D1236'], '#5E3A9A', every=5)
INK_LT = noise(['#2E1C52', '#3A2466'])
BRASS = metal('#7A4F14', '#C08A2E', '#F0C46A', rivet='#5A3A0E')
BRASS_N = noise(['#B07A24', '#C08A2E', '#A06C1E'])
COPPER = metal('#6B3A1F', '#B8643A', '#E89A6A', rivet='#4A2614')
GLASS = noise(['#9FD6EE', '#B9E6F7', '#8CC7E3'])
ROCK = noise(['#4A5148', '#5A6357', '#3E4440', '#646D5F'])
BARN = noise(['#E2DCC6', '#D3CBB0', '#EFE9D6'])
BARN_TOP = painted(['oo', 'oo'], {'o': '#5A5242'}, noise(['#7A715C', '#5A5242']))
SQUID = noise(['#1E4B6E', '#245A82', '#1A4262'])
SQUID_LT = noise(['#2F6E99', '#3A7FAD'])
CORAL = spots(['#C23B57', '#B23250', '#D04A64'], '#7A1830', every=3)
CORAL_LT = noise(['#EE6E86', '#FF8FA3', '#E25D77'])
FIRE = noise(['#F2A93A', '#FFC85A', '#E89A2A'])
TUBE = noise(['#3A5BD8', '#4A6CE8'])
PEARL = noise(['#F4F1FF', '#E2DEF5', '#FFFFFF'])
IRON = metal('#2E3036', '#4A4E57', '#6F7584')
IRON_N = noise(['#3A3D44', '#4A4E57', '#42464E'])
RUST = noise(['#5A3A28', '#6B4430', '#4E3222'])


def face_mat(skin, rows, pal):
    """A head cube: the front gets the painted face (8x8 rows), the other sides mottled skin."""
    sk = [C(c) for c in skin]

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (w, h), (0, 0, 0, 0))
        px = im.load()
        for y in range(h):
            for x in range(w):
                c = rnd.choices(sk, [5, 2, 1])[0]
                if face == 'down':
                    c = tuple(int(v * 0.7) for v in c[:3]) + (255,)
                px[x, y] = c
        if face == 'north':
            for y, row in enumerate(rows[:h]):
                for x, ch in enumerate(row[:w]):
                    if ch != '.':
                        px[x, y] = C(pal[ch])
        return im
    return Mat(f)


FACES = {
    'sea_walker': face_mat(['#4F8A78', '#3B6E60', '#69A590'], [
        '........', '........', '.kk..kk.', '.kc..ck.', '...dd...', '..b.....', '.dmmmmd.', '..mtm...'],
        {'k': '#1A2E28', 'c': '#9FF5E8', 'd': '#2A5247', 'm': '#152620', 't': '#D9D2BC', 'b': '#BDB59C'}),
    'barnacle_brute': face_mat(['#3E4A52', '#2C353C', '#56636B'], [
        '........', '.bbbbbb.', '.ko..ok.', '........', '...dd...', '.mmmmmm.', '.tm..mt.', '.t....t.'],
        {'b': '#1E252A', 'k': '#141A1E', 'o': '#FFB347', 'd': '#2C353C', 'm': '#11161A', 't': '#E2DCC6'}),
    'boarding_pirate': face_mat(['#5E8F6A', '#4A7556', '#76A884'], [
        'pppppppp', '.pp.....', '.pp..ky.', '.pp.....', '...dd...', '.s.s.s.s', '.mttttm.', '..mmmm..'],
        {'p': '#141414', 'k': '#1A2A1E', 'y': '#F2D04A', 'd': '#3A5E46', 's': '#3A5E46', 'm': '#1A2A1E', 't': '#EFE6D6'}),
    'brinebeard': face_mat(['#4F7F6A', '#3B6252', '#669A82'], [
        '........', '.dddddd.', '.ky..yk.', '.kk..kk.', '...nn...', '........', '........', '........'],
        {'d': '#2A4A3C', 'k': '#16261F', 'y': '#D8F25A', 'n': '#2A4A3C'}),
    'lurker': face_mat(['#141B2E', '#0C111F', '#1F2A45'], [
        '........', '.dd..dd.', '........', '........', '...nn...', 'mmmmmmmm', 'mtmmtmmt', '.mmmmmm.'],
        {'d': '#0A0E1A', 'n': '#0A0E1A', 'm': '#05070D', 't': '#DCE8F0'}),
    'siren': face_mat(['#8FBFC9', '#79A3AD', '#AFD8DE'], [
        '........', '.ll..ll.', '.wv..vw.', '........', '...n....', '........', '..pppp..', '........'],
        {'l': '#1B3F4A', 'w': '#F4FAFF', 'v': '#8C4FB0', 'n': '#79A3AD', 'p': '#B05A86'}),
    'siren_thrall': face_mat(['#7A8C8F', '#5F6F72', '#94A6A8'], [
        '........', '.ll..ll.', '.gg..gg.', '........', '...n....', '........', '..pppp..', '........'],
        {'l': '#2E3A3C', 'g': '#C77DFF', 'n': '#5F6F72', 'p': '#4E5C5E'}),
    'siren_queen': face_mat(['#A9C9D6', '#8FB0BE', '#C4E0EA'], [
        '........', '.ll..ll.', '.wv..vw.', '.l....l.', '...n....', '........', '..pppp..', '...pp...'],
        {'l': '#26133F', 'w': '#FFFFFF', 'v': '#C77DFF', 'n': '#8FB0BE', 'p': '#9E3A78'}),
}

# abyss materials
ABYSS = noise(['#0C111F', '#141B2E', '#1F2A45'])
ABYSS_SC = spots(['#141B2E', '#18213A', '#0C111F'], '#26335A', every=3)
LURE = noise(['#5EF2E0', '#9CFFF3', '#3FD6C6'])
FANG = noise(['#DCE8F0', '#BFD8E6'])
BRONZE = metal('#6E4A18', '#B8862A', '#F0C870', rivet='#3A2408')


def _patina(w, h, face, rnd):
    """Polished bronze with green verdigris running down from the top in streaks."""
    from PIL import Image as _I
    im = _I.new('RGBA', (w, h), (0, 0, 0, 0))
    px = im.load()
    base = [C('#A8782A'), C('#B8862A'), C('#C99A3A'), C('#94681F')]
    runs = {x: rnd.randint(0, max(1, h // 2)) if rnd.random() < 0.35 else -1 for x in range(w)}
    for y in range(h):
        for x in range(w):
            c = rnd.choices(base, [3, 4, 2, 2])[0]
            if face in ('north', 'south', 'east', 'west'):
                if y <= runs[x]:
                    c = C('#4E8C74') if (y + x) % 3 else C('#6FB39A')
                elif x in (0, w - 1):
                    c = C('#7A5220')
                elif y == 1:
                    c = C('#F0C870')
            elif face == 'up':
                c = C('#5E9C84') if rnd.random() < 0.4 else c
            px[x, y] = c
    return im


BRONZE_N = Mat(_patina)
VIOLET = noise(['#8C4FB0', '#A066C8', '#7A3E9E'])
VIOLET_LT = noise(['#C98AE6', '#E0B3FF', '#B878D8'])
GEM = noise(['#C77DFF', '#E0B3FF', '#A855F7'])
AQUA = noise(['#7FE3E8', '#A9F2F5', '#5FC1C9'])


def hair(base, dark, light):
    return streaks([dark, base, base, light])


def build_props():
    M = {}
    # ---- Brinebeard's tricorn hat with a seaweed beard
    M['brinebeard_hat'] = head('brinebeard_hat', [
        B(-4.5, 3.6, -4.5, 4.5, 7.0, 4.5, FELT),                          # crown
        B(-4.0, 7.0, -4.0, 4.0, 7.6, 4.0, FELT),
        B(-6.2, 3.2, -6.2, 6.2, 4.0, 6.2, FELT),                          # brim
        B(-6.2, 4.0, 5.2, 6.2, 6.4, 6.2, FELT),                           # back wall
        B(-6.2, 4.0, -4.0, -5.2, 6.4, 6.2, FELT),                         # left wall
        B(5.2, 4.0, -4.0, 6.2, 6.4, 6.2, FELT),                           # right wall
        B(-6.2, 4.0, -6.2, 0.4, 6.0, -5.4, FELT, rot=('y', 22.5, (-6.2, 5, -6.2))),
        B(-0.4, 4.0, -6.2, 6.2, 6.0, -5.4, FELT, rot=('y', -22.5, (6.2, 5, -6.2))),
        B(-6.3, 6.4, 5.1, 6.3, 6.8, 6.3, GOLD),                           # gold trim
        B(-1.2, 4.6, -4.7, 1.2, 6.6, -4.4, BONE),                         # skull emblem
        B(-1.8, 5.0, -4.6, 1.8, 5.6, -4.45, BONE),
        B(-4.4, -7.4, -5.2, 4.4, -1.4, -4.1, BEARD),                      # beard
        B(-3.4, -9.0, -5.0, 3.4, -7.4, -4.2, BEARD),
        B(-2.0, -10.4, -4.8, 2.0, -9.0, -4.3, BEARD),
        B(-4.7, -5.0, -4.6, -4.1, -0.6, 1.0, BEARD),                      # sideburns
        B(4.1, -5.0, -4.6, 4.7, -0.6, 1.0, BEARD),
        B(-3.6, -1.8, -5.4, 3.6, -0.8, -4.4, BEARD),                      # moustache
        B(-0.6, -9.4, -5.1, 0.6, -8.0, -4.4, GOLD),                       # beard bead
    ], seed=11)
    # ---- Pirate bandana with an eyepatch
    M['pirate_bandana'] = head('pirate_bandana', [
        B(-4.35, 1.4, -4.35, 4.35, 4.45, 4.35, RED_DOTS),
        B(-1.0, 0.4, 4.3, 1.0, 2.4, 5.3, RED_DOTS),                       # knot
        B(-1.6, -2.6, 4.4, -0.2, 0.6, 4.9, RED_DOTS, rot=('z', 15, (-1, 0.6, 4.6))),
        B(0.2, -2.2, 4.4, 1.6, 0.6, 4.9, RED_DOTS, rot=('z', -12, (1, 0.6, 4.6))),
        B(-4.38, -0.2, -4.38, 4.38, 0.4, 4.38, BLACK),                    # strap
        B(0.8, -1.8, -4.6, 3.2, 0.6, -4.3, BLACK),                        # patch
        B(-4.6, 1.2, -1.0, -4.3, 2.4, 1.0, solid('#F2C14E')),             # gold earring stud
    ], seed=12)
    # ---- Sea Walker kelp hood
    M['sea_walker_hood'] = head('sea_walker_hood', [
        B(-4.7, 4.0, -4.7, 4.7, 4.9, 4.7, KELP),
        B(-4.9, -3.4, -4.7, -4.1, 4.0, 4.7, KELP),
        B(4.1, -3.4, -4.7, 4.9, 4.0, 4.7, KELP),
        B(-4.7, -4.0, 4.1, 4.7, 4.0, 4.9, KELP),
        B(-4.7, 2.4, -5.4, 4.7, 4.1, -4.1, KELP_LT),                      # peak over the brow
        B(-4.9, -6.4, -5.2, -3.5, 2.4, -4.2, KELP_LT),                    # hanging strands
        B(3.5, -5.2, -5.2, 4.9, 2.4, -4.2, KELP_LT),
        B(-1.2, -1.0, -5.3, 0.0, 2.4, -4.6, KELP),
        B(-4.0, -7.2, 4.2, -2.6, -4.0, 5.0, KELP),
        B(1.6, -6.4, 4.2, 3.0, -4.0, 5.0, KELP),
        B(-1.0, 4.9, -1.0, 1.0, 6.4, 1.0, KELP_LT, rot=('z', 20, (0, 4.9, 0))),
    ], seed=13)
    # ---- Ink Spitter's squid-mantle hood
    M['ink_hood'] = head('ink_hood', [
        B(-4.7, 3.6, -4.7, 4.7, 5.4, 4.7, INK),
        B(-3.6, 5.4, -3.6, 3.6, 7.2, 3.6, INK),
        B(-2.2, 7.2, -2.2, 2.2, 8.8, 2.2, INK),
        B(-1.0, 8.8, -1.0, 1.0, 9.8, 1.0, INK_LT),
        B(-4.9, -3.0, -4.7, -4.1, 3.6, 4.7, INK),
        B(4.1, -3.0, -4.7, 4.9, 3.6, 4.7, INK),
        B(-4.7, -3.6, 4.1, 4.7, 3.6, 4.9, INK),
        B(-4.6, 2.6, -5.3, 4.6, 3.8, -4.1, INK_LT),
        B(-4.6, -7.0, -5.2, -3.4, 2.6, -4.3, INK_LT),                     # tentacles
        B(-2.6, -5.0, -5.4, -1.6, 2.6, -4.6, INK),
        B(1.6, -6.0, -5.4, 2.6, 2.6, -4.6, INK),
        B(3.4, -7.6, -5.2, 4.6, 2.6, -4.3, INK_LT),
        B(-3.4, 4.2, -4.9, -1.6, 5.4, -4.6, solid('#F2E6FF')),            # mantle eyes
        B(1.6, 4.2, -4.9, 3.4, 5.4, -4.6, solid('#F2E6FF')),
        B(-2.8, 4.4, -5.0, -2.0, 5.0, -4.85, solid('#120A1C')),
        B(2.0, 4.4, -5.0, 2.8, 5.0, -4.85, solid('#120A1C')),
    ], seed=14)
    # ---- Drowned Diver's brass helmet (hides the whole head)
    M['diver_helmet'] = head('diver_helmet', [
        B(-4.8, -4.2, -4.8, 4.8, 4.8, 4.8, BRASS_N),
        B(-3.8, 4.8, -3.8, 3.8, 5.8, 3.8, BRASS_N),
        B(-2.0, 5.8, -2.0, 2.0, 6.4, 2.0, BRASS),
        B(-3.0, -2.6, -5.5, 3.0, 2.8, -4.7, BRASS),                       # faceplate frame
        B(-2.3, -1.9, -5.7, 2.3, 2.1, -5.4, GLASS),                       # glass
        B(-0.25, -1.9, -5.8, 0.25, 2.1, -5.6, BRASS),                     # grille
        B(-2.3, -0.1, -5.8, 2.3, 0.4, -5.6, BRASS),
        B(-5.5, -1.4, -1.4, -4.7, 1.4, 1.4, BRASS),                       # side ports
        B(-5.7, -0.9, -0.9, -5.4, 0.9, 0.9, GLASS),
        B(4.7, -1.4, -1.4, 5.5, 1.4, 1.4, BRASS),
        B(5.4, -0.9, -0.9, 5.7, 0.9, 0.9, GLASS),
        B(-5.3, -5.4, -5.3, 5.3, -4.2, 5.3, COPPER),                      # collar
        B(-0.9, -1.2, 4.7, 0.9, 0.8, 6.6, COPPER),                        # air hose
        B(-0.7, -3.4, 6.2, 0.7, -1.0, 7.0, COPPER),
    ], seed=15)
    # ---- Barnacle Brute's barnacle crown
    bar = []
    for (x, y, z, s) in [(-3.4, 4.6, -3.0, 1.6), (0.4, 4.6, -3.6, 2.0), (2.8, 4.6, 0.6, 1.8), (-1.4, 4.6, 1.6, 2.2),
                         (-3.6, 4.6, 2.6, 1.4), (3.0, 4.6, -3.2, 1.4), (-4.9, 1.0, -1.0, 1.3), (4.6, 0.6, 1.2, 1.5)]:
        top = y + s * 0.8
        if x < -4.5 or x > 4.5:
            bar.append(B(x, y, z, x + 0.5 if x > 0 else x + 0.3, y + s, z + s, BARN))
        else:
            bar.append(B(x, y, z, x + s, top, z + s, BARN, faces={'up': BARN_TOP}))
    M['barnacle_crown'] = head('barnacle_crown', [
        B(-4.6, 1.8, -4.6, 4.6, 4.6, 4.6, ROCK),
        B(-4.8, -1.8, -2.4, -4.3, 1.8, 4.6, ROCK),
        B(4.3, -1.8, -2.4, 4.8, 1.8, 4.6, ROCK),
        B(-4.6, 0.0, 4.2, 4.6, 1.8, 4.8, ROCK),
        B(-4.6, 4.6, -4.6, -3.2, 6.6, -3.2, ROCK),                        # crown points
        B(-0.8, 4.6, -4.8, 0.8, 7.4, -3.4, ROCK),
        B(3.2, 4.6, -4.6, 4.6, 6.6, -3.2, ROCK),
    ] + bar, seed=16)
    # ---- Brine Squid: the whole head is a squid
    eyes = painted(['bbbbbbbbbb', 'bbbbbbbbbb', 'bwwbbbbwwb', 'bwkbbbbkwb', 'bbbbbbbbbb', 'bbbbbbbbbb',
                    'bbbbbbbbbb', 'bbbbbbbbbb', 'bbbbbbbbbb', 'bbbbbbbbbb', 'bbbbbbbbbb'],
                   {'b': '#245A82', 'w': '#F4FAFF', 'k': '#0A1622'}, SQUID)
    tent = []
    for i, (x, z) in enumerate([(-4.0, -4.0), (-1.0, -4.4), (2.0, -4.0), (3.4, -1.0), (3.4, 2.4), (0.4, 3.4),
                                (-3.0, 3.4), (-4.4, 0.4)]):
        ln = 4.6 + (i % 3) * 1.2
        tent.append(B(x, -5.0 - ln, z, x + 1.2, -5.0, z + 1.2, SQUID_LT if i % 2 else SQUID))
    M['squid_head'] = head('squid_head', [
        B(-5.0, -5.0, -5.0, 5.0, 6.0, 5.0, SQUID, faces={'north': eyes}),
        B(-3.8, 6.0, -3.8, 3.8, 7.6, 3.8, SQUID_LT),
        B(-2.0, 7.6, -2.0, 2.0, 8.6, 2.0, SQUID_LT),
    ] + tent, seed=17)
    # ---- Reef Knight's coral helm with a crest
    def visor_fn(w, h, face, rnd):
        im = CORAL.paint(w, h, face, rnd)
        px = im.load()
        sy = int(h * 0.42)
        for x in range(1, w - 1):
            px[x, sy] = C('#1A0610')
        for y in range(sy + 1, min(h - 1, sy + 4)):
            px[w // 2, y] = C('#1A0610')
            if w % 2 == 0:
                px[w // 2 - 1, y] = C('#1A0610')
        for x in range(w):
            px[x, 0] = C('#EE6E86')
        return im
    visor = Mat(visor_fn)
    M['coral_helm'] = head('coral_helm', [
        B(-4.6, -4.5, -4.6, 4.6, 4.6, 4.6, CORAL, faces={'north': visor}),
        B(-3.6, 4.6, -3.6, 3.6, 5.4, 3.6, CORAL),
        B(-0.6, 5.4, -3.8, 0.6, 9.4, 3.2, FIRE),                          # crest
        B(-0.5, 7.0, 3.0, 0.5, 8.6, 5.6, FIRE, rot=('x', -30, (0, 7, 3))),
        B(-0.5, 6.4, -5.6, 0.5, 8.0, -3.6, FIRE, rot=('x', 30, (0, 6.4, -3.6))),
        B(-5.6, 1.0, -0.6, -4.6, 4.2, 0.6, CORAL_LT, rot=('z', 25, (-4.6, 1, 0))),   # side horns
        B(4.6, 1.0, -0.6, 5.6, 4.2, 0.6, CORAL_LT, rot=('z', -25, (4.6, 1, 0))),
        B(-5.0, -5.2, -5.0, 5.0, -4.4, 5.0, solid('#7A1830')),             # gorget
    ], seed=18)
    abyss_heads(M)
    # ---- faces: creatures are invisible zombies wearing a skin, so their headgear needs a head under it
    for prop_name, face in (('sea_walker_hood', 'sea_walker'), ('barnacle_crown', 'barnacle_brute'),
                            ('pirate_bandana', 'boarding_pirate'), ('brinebeard_hat', 'brinebeard')):
        src = M[prop_name]
        M[f'{face}_face'] = head(f'{face}_face', [B(-4, -4, -4, 4, 4, 4, FACES[face])] + list(src.boxes), seed=src.seed + 7)
    return M


def siren_hair(base, dark, light, long=12.0):
    """Long flowing hair: a cap over the crown and sides, a thick fall down the back past the
    shoulders, and two locks framing the face."""
    H = hair(base, dark, light)
    H2 = hair(light, base, light)
    return [
        B(-4.5, 2.6, -4.5, 4.5, 4.6, 4.5, H),                              # crown
        B(-4.6, -3.0, -3.6, -4.1, 2.6, 4.5, H),                            # sides
        B(4.1, -3.0, -3.6, 4.6, 2.6, 4.5, H),
        B(-4.5, -4.0, 4.0, 4.5, 2.6, 4.7, H),                              # back of the head
        B(-4.2, -long, 4.2, 4.2, -4.0, 5.4, H, rot=('x', 22.5, (0, -4, 4.6))),   # the fall down the back
        B(-3.0, -long - 1.6, 4.6, 3.0, -long, 5.4, H2, rot=('x', 22.5, (0, -4, 4.6))),
        B(-4.6, -7.0, -4.4, -3.6, -2.0, -2.6, H),                          # face-framing locks
        B(3.6, -7.0, -4.4, 4.6, -2.0, -2.6, H),
        B(-4.4, 3.4, -4.7, 4.4, 4.4, -4.2, H2),                            # fringe
        B(-4.6, 2.0, -4.7, -2.0, 3.4, -4.2, H),
        B(1.0, 2.0, -4.7, 4.6, 3.4, -4.2, H),
    ]


def fin_ears(mat):
    return [
        B(-5.8, -1.6, -0.6, -4.4, 2.6, 2.6, mat, rot=('y', -22.5, (-4.4, 0, 1))),
        B(4.4, -1.6, -0.6, 5.8, 2.6, 2.6, mat, rot=('y', 22.5, (4.4, 0, 1))),
    ]


def abyss_heads(M):
    # ---- Deep Lurker: a black scaled head with a jutting fanged jaw, a fin crest and glowing eyes
    eye = solid('#5EF2E0')
    M['lurker_face'] = head('lurker_face', [
        B(-4, -4, -4, 4, 4, 4, FACES['lurker']),
        B(-4.4, -6.2, -5.6, 4.4, -3.6, 1.0, ABYSS_SC),                      # lower jaw jutting forward
        B(-4.0, -3.6, -5.4, -3.2, -2.4, -4.6, FANG), B(-1.8, -3.6, -5.4, -1.0, -2.2, -4.6, FANG),
        B(1.0, -3.6, -5.4, 1.8, -2.2, -4.6, FANG), B(3.2, -3.6, -5.4, 4.0, -2.4, -4.6, FANG),
        B(-3.4, 0.6, -4.35, -1.4, 1.8, -4.05, eye, light=15),               # glowing eyes
        B(1.4, 0.6, -4.35, 3.4, 1.8, -4.05, eye, light=15),
        B(-0.5, 4.0, -3.0, 0.5, 7.4, 4.4, ABYSS),                           # fin crest
        B(-0.4, 7.4, -1.0, 0.4, 8.6, 2.6, ABYSS),
        B(-0.55, 5.0, -2.0, 0.55, 5.6, 3.6, LURE, light=10),
        B(-5.4, -3.0, -2.0, -4.0, 1.8, 2.8, ABYSS, rot=('y', -22.5, (-4, 0, 0))),   # gill frills
        B(4.0, -3.0, -2.0, 5.4, 1.8, 2.8, ABYSS, rot=('y', 22.5, (4, 0, 0))),
        B(-5.0, -2.4, -1.0, -4.3, 1.2, 0.0, LURE, light=8),
        B(4.3, -2.4, -1.0, 5.0, 1.2, 0.0, LURE, light=8),
    ], seed=61)
    # ---- Siren: aqua skin, violet eyes, long dark-teal hair, fin ears and a shell clip
    shell = noise(['#FFB3C1', '#FFD0DA', '#EE6E86'])
    fin = noise(['#C9B8F0', '#9F8BD6', '#E0D6FA'])
    M['siren_face'] = head('siren_face', [B(-4, -4, -4, 4, 4, 4, FACES['siren'])]
                           + siren_hair('#1E5A66', '#123A44', '#2E8C9A') + fin_ears(fin) + [
        B(-5.0, 2.0, -2.0, -4.4, 3.8, 0.0, shell), B(-5.2, 2.4, -1.6, -4.8, 3.4, -0.4, PEARL),
    ], seed=62)
    # ---- Siren thrall: the same shape, grey and drowned, with the queen's glow in its eyes
    M['siren_thrall_face'] = head('siren_thrall_face', [B(-4, -4, -4, 4, 4, 4, FACES['siren_thrall'])]
                                  + siren_hair('#3A3F4A', '#24282F', '#4E5460', long=9.0) + fin_ears(noise(['#8F86A8', '#6E6688'])) + [
        B(-3.4, 1.4, -4.3, -1.6, 2.2, -4.05, GEM, light=12), B(1.6, 1.4, -4.3, 3.4, 2.2, -4.05, GEM, light=12),
    ], seed=63)
    # ---- Bellringer: the whole head is a verdigris bronze bell with a slit and two embers
    def slit_fn(w, h, face, rnd):
        im = _patina(w, h, face, rnd)
        px = im.load()
        for y in (h // 2 - 1, h // 2):
            for x in range(1, w - 1):
                px[x, y] = C('#0A0806')
        return im
    slit = Mat(slit_fn)
    ember = noise(['#FFB347', '#FFD27A', '#FF8A2A'])
    M['bellringer_face'] = head('bellringer_face', [
        B(-5.8, -5.6, -5.8, 5.8, -4.2, 5.8, BRONZE),                         # lip
        B(-5.0, -4.2, -5.0, 5.0, -0.6, 5.0, BRONZE_N, faces={'north': slit}),
        B(-4.6, -0.6, -4.6, 4.6, 2.8, 4.6, BRONZE_N),
        B(-4.0, 2.8, -4.0, 4.0, 4.8, 4.0, BRONZE_N),
        B(-3.0, 4.8, -3.0, 3.0, 5.8, 3.0, BRONZE),                           # shoulder
        B(-1.8, 5.8, -0.5, -0.8, 8.2, 0.5, IRON_N), B(0.8, 5.8, -0.5, 1.8, 8.2, 0.5, IRON_N),   # hanging loop
        B(-1.8, 7.4, -0.5, 1.8, 8.4, 0.5, IRON_N),
        B(-3.0, -2.8, -5.3, -1.0, -1.4, -5.05, ember, light=15),            # embers in the slit
        B(1.0, -2.8, -5.3, 3.0, -1.4, -5.05, ember, light=15),
        B(-5.9, -4.4, -5.9, 5.9, -4.0, -5.4, solid('#4E8C74')),              # green patina streak on the lip
        B(-4.7, 0.6, -4.7, -3.2, 2.0, -4.5, BARN), B(3.0, -3.4, -5.1, 4.2, -2.4, -4.9, BARN),
        B(-0.6, -9.2, -0.6, 0.6, -5.6, 0.6, IRON_N),                         # clapper chain
        B(-1.4, -10.8, -1.4, 1.4, -9.2, 1.4, BRONZE),
    ], seed=64)
    # ---- Siren Queen: a pearl-and-gold crown with a violet heart gem, longer hair woven with pearls
    crown = noise(['#F2C14E', '#E0A93A', '#FFE29A'])
    spires = []
    for (x, z, h) in [(-3.6, -4.4, 3.0), (-1.2, -4.8, 4.2), (1.2, -4.8, 4.2), (3.6, -4.4, 3.0),
                      (-4.6, -1.0, 2.6), (4.6, -1.0, 2.6), (-4.6, 2.6, 2.2), (4.6, 2.6, 2.2), (0, 4.6, 2.6)]:
        x0 = x - 0.5 if x <= 0 else x - 0.5
        spires.append(B(x0, 5.4, z - 0.5, x0 + 1.0, 5.4 + h, z + 0.5, crown))
        spires.append(B(x0 - 0.1, 5.4 + h, z - 0.6, x0 + 1.1, 6.6 + h, z + 0.6, PEARL, light=10))
    M['siren_queen_face'] = head('siren_queen_face', [B(-4, -4, -4, 4, 4, 4, FACES['siren_queen'])]
                                 + siren_hair('#3A1F5C', '#26133F', '#6A3E9A', long=13.2) + fin_ears(fin) + [
        B(-4.9, 4.4, -4.9, 4.9, 5.4, 4.9, crown),                             # crown band
        B(-1.0, 4.0, -5.4, 1.0, 6.4, -4.8, GEM, light=15),                    # heart gem
        B(-0.5, 6.4, -5.3, 0.5, 7.0, -4.9, PEARL, light=10),
        B(-3.0, -6.0, 5.0, -2.0, -5.0, 6.0, PEARL, rot=('x', 22.5, (0, -4, 4.6))),   # pearls in the hair
        B(2.0, -9.0, 5.0, 3.0, -8.0, 6.0, PEARL, rot=('x', 22.5, (0, -4, 4.6))),
        B(-1.0, -12.0, 5.0, 0.0, -11.0, 6.0, PEARL, rot=('x', 22.5, (0, -4, 4.6))),
    ] + spires, seed=65)


def siren_props():
    M = {}
    # ---- the Siren Queen's scepter: gold shaft, pearl pommel, a coral crescent cradling a violet orb
    gold_d = metal('#7A5410', '#C08A2E', '#F2C14E')
    disp = {
        'thirdperson_righthand': {'rotation': [0, 90, 0], 'translation': [0, 4, 0.5], 'scale': [1.0, 1.0, 1.0]},
        'thirdperson_lefthand': {'rotation': [0, -90, 0], 'translation': [0, 4, 0.5], 'scale': [1.0, 1.0, 1.0]},
        'firstperson_righthand': {'rotation': [0, 90, 20], 'translation': [0, 2, 0], 'scale': [0.6, 0.6, 0.6]},
        'gui': {'rotation': [0, 0, -45], 'translation': [0, 0, 0], 'scale': [0.6, 0.6, 0.6]},
        'ground': {'rotation': [0, 0, 0], 'translation': [0, 2, 0], 'scale': [0.4, 0.4, 0.4]},
        'fixed': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [0.6, 0.6, 0.6]},
    }
    M['siren_scepter'] = BoxModel('siren_scepter', [
        Box((7.3, -2.0, 7.3), (8.7, 18.0, 8.7), gold_d),
        Box((7.0, 2.0, 7.0), (9.0, 3.0, 9.0), VIOLET), Box((7.0, 5.0, 7.0), (9.0, 6.0, 9.0), VIOLET),
        Box((7.0, 8.0, 7.0), (9.0, 9.0, 9.0), VIOLET),
        Box((6.7, -3.6, 6.7), (9.3, -1.6, 9.3), PEARL),
        Box((6.2, 18.0, 6.2), (9.8, 19.4, 9.8), GOLD),
        Box((4.4, 18.6, 7.4), (5.8, 25.0, 8.6), CORAL_LT, rot=('z', 22.5, (5.8, 18.6, 8))),
        Box((10.2, 18.6, 7.4), (11.6, 25.0, 8.6), CORAL_LT, rot=('z', -22.5, (10.2, 18.6, 8))),
        Box((2.8, 24.4, 7.3), (4.4, 26.0, 8.7), PEARL, light=10),
        Box((11.6, 24.4, 7.3), (13.2, 26.0, 8.7), PEARL, light=10),
        Box((6.2, 20.0, 6.2), (9.8, 23.6, 9.8), GEM, light=15),
        Box((6.8, 19.4, 6.8), (9.2, 24.2, 9.2), VIOLET_LT, light=15),
        Box((7.5, 24.2, 7.5), (8.5, 27.0, 8.5), PEARL, light=12),
    ], ppu=1, display=disp, tex_size=64, seed=71, gui_light='front')
    # ---- her crystal ring: six crystals circling at waist height (spun by the datapack)
    ring = []
    for i in range(6):
        a = math.radians(i * 60)
        cx, cz = 8 + 11 * math.cos(a), 8 + 11 * math.sin(a)
        lo = 5.0 if i % 2 else 6.5
        mat, lt = (GEM, VIOLET_LT) if i % 2 == 0 else (AQUA, noise(['#E6FFFF', '#C9F7FA']))
        ring.append(Box((cx - 1.1, lo, cz - 1.1), (cx + 1.1, lo + 5.0, cz + 1.1), mat, light=14,
                        rot=('y', 45, (cx, lo, cz))))
        ring.append(Box((cx - 0.6, lo + 5.0, cz - 0.6), (cx + 0.6, lo + 6.6, cz + 0.6), lt, light=15,
                        rot=('y', 45, (cx, lo, cz))))
        ring.append(Box((cx - 0.6, lo - 1.4, cz - 0.6), (cx + 0.6, lo, cz + 0.6), lt, light=15,
                        rot=('y', 45, (cx, lo, cz))))
    M['siren_crystals'] = BoxModel('siren_crystals', ring, display=NONE_DISP, seed=72)
    # ---- a single crystal shard she fires
    M['siren_crystal'] = BoxModel('siren_crystal', [
        Box((7, 7, 3.5), (9, 9, 12.5), GEM, light=14),
        Box((7.5, 7.5, 1.5), (8.5, 8.5, 14.5), VIOLET_LT, light=15),
        Box((6.4, 7.6, 6.5), (9.6, 8.4, 9.5), AQUA, light=12),
        Box((7.6, 6.4, 6.5), (8.4, 9.6, 9.5), AQUA, light=12),
    ], display=NONE_DISP, seed=73)
    return M


# ---------------------------------------------------------------- anchor (held and dropped)
def anchor():
    R = RUST
    boxes = [
        Box((7.2, 1.0, 7.2), (8.8, 14.0, 8.8), IRON_N),
        Box((6.0, 14.0, 7.4), (10.0, 14.8, 8.6), IRON),
        Box((6.0, 16.6, 7.4), (10.0, 17.4, 8.6), IRON),
        Box((6.0, 14.8, 7.4), (6.8, 16.6, 8.6), IRON),
        Box((9.2, 14.8, 7.4), (10.0, 16.6, 8.6), IRON),
        Box((3.0, 11.4, 7.3), (13.0, 12.6, 8.7), R),                       # stock
        Box((2.4, 11.2, 7.1), (3.4, 12.8, 8.9), IRON),
        Box((12.6, 11.2, 7.1), (13.6, 12.8, 8.9), IRON),
        Box((3.2, 1.0, 7.3), (12.8, 2.4, 8.7), IRON_N),                    # crown bar
        Box((2.6, 1.0, 7.3), (4.0, 5.4, 8.7), IRON_N),                     # arms
        Box((12.0, 1.0, 7.3), (13.4, 5.4, 8.7), IRON_N),
        Box((1.4, 4.4, 7.5), (4.2, 6.0, 8.5), IRON, rot=('z', 45, (2.8, 5.2, 8))),     # flukes
        Box((11.8, 4.4, 7.5), (14.6, 6.0, 8.5), IRON, rot=('z', -45, (13.2, 5.2, 8))),
        Box((7.0, -0.6, 7.3), (9.0, 1.0, 8.7), IRON),                      # crown point
        Box((8.8, 6.0, 7.6), (9.6, 6.8, 8.4), BARN),                       # barnacles
        Box((6.4, 9.0, 7.7), (7.2, 9.8, 8.3), BARN),
        Box((4.4, 1.4, 8.7), (5.4, 2.2, 9.2), BARN),
    ]
    disp = {
        'thirdperson_righthand': {'rotation': [0, 90, 180], 'translation': [0, 5, 0.5], 'scale': [1.1, 1.1, 1.1]},
        'thirdperson_lefthand': {'rotation': [0, -90, 180], 'translation': [0, 5, 0.5], 'scale': [1.1, 1.1, 1.1]},
        'firstperson_righthand': {'rotation': [0, 90, 20], 'translation': [0, 2, 0], 'scale': [0.6, 0.6, 0.6]},
        'gui': {'rotation': [0, 0, 0], 'translation': [0, -0.6, 0], 'scale': [0.85, 0.85, 0.85]},
        'ground': {'rotation': [0, 0, 0], 'translation': [0, 2, 0], 'scale': [0.4, 0.4, 0.4]},
        'fixed': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [0.8, 0.8, 0.8]},
    }
    return BoxModel('anchor', boxes, ppu=1, display=disp, tex_size=64, seed=21, gui_light='front')


# ---------------------------------------------------------------- chests
def chest(name, wood_m, band_m, latch_m, extras=()):
    boxes = [
        Box((1, 0, 2), (15, 9, 14), wood_m),
        Box((1, 9, 2), (15, 13, 14), wood_m),
        Box((1.5, 13, 2.5), (14.5, 13.6, 13.5), wood_m),
        Box((3, -0.01, 1.8), (4.4, 13.8, 14.2), band_m),
        Box((11.6, -0.01, 1.8), (13, 13.8, 14.2), band_m),
        Box((7, 6.5, 1.2), (9, 10.5, 2), latch_m),
        Box((0.96, 8.8, 1.96), (15.04, 9.2, 14.04), solid('#140E08')),
    ] + list(extras)
    disp = {
        'gui': {'rotation': [30, 225, 0], 'translation': [0, 0, 0], 'scale': [0.625, 0.625, 0.625]},
        'ground': {'rotation': [0, 0, 0], 'translation': [0, 3, 0], 'scale': [0.3, 0.3, 0.3]},
        'fixed': {'rotation': [0, 180, 0], 'translation': [0, 0, 0], 'scale': [0.8, 0.8, 0.8]},
        'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [0.375, 0.375, 0.375]},
        'firstperson_righthand': {'rotation': [0, 45, 0], 'translation': [0, 0, 0], 'scale': [0.4, 0.4, 0.4]},
        'firstperson_lefthand': {'rotation': [0, 225, 0], 'translation': [0, 0, 0], 'scale': [0.4, 0.4, 0.4]},
        'head': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]},
    }
    return BoxModel(name, boxes, ppu=1, display=disp, tex_size=64, seed=zlib.crc32(name.encode()) % 1000, gui_light='side')


def chests():
    M = {}
    drift = wood('#5C4A36', '#7E6A50', '#9C8768', '#3E3124')
    M['sea_chest'] = chest('sea_chest', drift, metal('#3B3F4A', '#6F7584', '#AEB6C4'), solid('#C9D2DD'), [
        Box((2, 9.2, 1.9), (3, 10.2, 2.4), BARN), Box((13.2, 3, 1.9), (14.2, 4, 2.4), BARN),
        Box((9.6, 13.6, 9), (10.6, 14.2, 10), BARN),
        Box((5.0, 0, 1.9), (6.4, 3.0, 2.2), KELP_LT),
    ])
    dark = wood('#2E1F14', '#45301F', '#5C4029', '#1E140C')
    M['great_sea_chest'] = chest('great_sea_chest', dark, GOLD, solid('#FFE29A'), [
        Box((1, 12.6, 1.8), (15, 13.4, 14.2), GOLD),
        Box((6.6, 13.6, 7.2), (9.4, 14.6, 8.8), solid('#3FA0E0'), light=8),
    ])
    abyss = wood('#0B1A33', '#12284D', '#1A3766', '#06101F')
    glow = noise(['#5EF2E0', '#9CFFF3', '#3FD6C6'])
    M['will_of_ocean'] = chest('will_of_ocean', abyss, GOLD, glow, [
        Box((1, 12.6, 1.8), (15, 13.4, 14.2), GOLD),
        Box((1, 4.2, 1.8), (15, 5.0, 14.2), GOLD),
        Box((6.4, 13.6, 6.4), (9.6, 15.2, 9.6), glow, light=15),
        Box((7.2, 15.2, 7.2), (8.8, 16.4, 8.8), PEARL, light=15),
        Box((1.6, 1.0, 1.9), (2.6, 2.6, 2.4), glow, light=12), Box((13.4, 1.0, 1.9), (14.4, 2.6, 2.4), glow, light=12),
    ])
    # v0.6 Tidal Cache: sea-blue planks bound in silver, a cresting wave of foam over the lid, a pearl latch
    tide_wood = wood('#0B2F5C', '#12447E', '#1C5DA0', '#071E3D')
    silver = metal('#4A5566', '#8C98AA', '#D6DEE8')
    foam = noise(['#E8FFFF', '#C8F6FF', '#FFFFFF'])
    sea = noise(['#2FC8F0', '#5EDCF5', '#1FA8D8'])
    M['tidal_cache'] = chest('tidal_cache', tide_wood, silver, PEARL, [
        Box((1, 12.6, 1.8), (15, 13.4, 14.2), silver),
        Box((2, 13.6, 4), (14, 14.6, 12), sea, light=6),
        Box((3, 14.6, 5), (13, 15.6, 9), sea, light=8),
        Box((4, 15.6, 6), (12, 16.8, 8.5), foam, light=10),
        Box((9, 16.8, 6.5), (12, 17.8, 8.0), foam, light=12),
        Box((6.8, 6.8, 0.9), (9.2, 9.2, 1.6), PEARL, light=14),
        Box((1, 4.2, 1.8), (15, 5.0, 14.2), sea, light=9),
    ])
    return M


# ---------------------------------------------------------------- projectiles and boss parts (item_display "none")
NONE_DISP = {'gui': {'rotation': [30, 45, 0], 'translation': [0, 0, 0], 'scale': [0.8, 0.8, 0.8]}}


def fx_models():
    M = {}
    ball = noise(['#1E2024', '#2A2C31', '#34373D'])
    M['cannonball'] = BoxModel('cannonball', [
        Box((5, 5, 5), (11, 11, 11), ball), Box((4.2, 6, 6), (11.8, 10, 10), ball),
        Box((6, 4.2, 6), (10, 11.8, 10), ball), Box((6, 6, 4.2), (10, 10, 11.8), ball),
        Box((6.6, 10.6, 6.6), (8.0, 11.9, 8.0), solid('#6F7584')),
    ], display=NONE_DISP, seed=31)
    ink = noise(['#140B22', '#1E1233', '#2A1847'])
    M['ink_ball'] = BoxModel('ink_ball', [
        Box((5.5, 5.5, 5.5), (10.5, 10.5, 10.5), ink), Box((4.8, 6.4, 6.4), (11.2, 9.6, 9.6), ink),
        Box((6.4, 4.8, 6.4), (9.6, 11.2, 9.6), ink), Box((6.4, 6.4, 4.8), (9.6, 9.6, 11.2), ink),
        Box((6.6, 9.8, 6.4), (7.8, 10.9, 7.4), solid('#9F66DB'), light=10),
    ], display=NONE_DISP, seed=32)
    shard = noise(['#FF8FA3', '#FFB3C1', '#EE6E86'])
    M['coral_shard'] = BoxModel('coral_shard', [
        Box((7, 7, 4), (9, 9, 12), shard, light=10),
        Box((7.5, 7.5, 2), (8.5, 8.5, 14), noise(['#FFD0DA', '#FFE6EC']), light=12),
        Box((6.6, 7.6, 6.5), (9.4, 8.4, 9.5), shard, light=10),
    ], display=NONE_DISP, seed=33)
    sp = noise(['#C23B57', '#D04A64', '#B23250'])
    sp_lt = noise(['#EE6E86', '#FF8FA3'])
    M['coral_spike'] = BoxModel('coral_spike', [
        Box((6.8, 8, 6.8), (9.2, 22, 9.2), sp),
        Box((7.3, 22, 7.3), (8.7, 27, 8.7), sp_lt),
        Box((4.6, 8, 7.2), (6.2, 16, 8.8), sp_lt, rot=('z', 22.5, (6.2, 8, 8))),
        Box((9.8, 8, 7.2), (11.4, 18, 8.8), sp, rot=('z', -22.5, (9.8, 8, 8))),
        Box((7.2, 8, 9.8), (8.8, 15, 11.4), FIRE, rot=('x', 22.5, (8, 8, 9.8))),
        Box((7.2, 8, 4.6), (8.8, 14, 6.2), TUBE, rot=('x', -22.5, (8, 8, 6.2))),
        Box((5.5, 7.6, 5.5), (10.5, 8.6, 10.5), noise(['#C2B280', '#D8C898'])),
    ], display=NONE_DISP, seed=34)
    # Matriarch's crown: base at y=8 (model centre), sits on her back
    band = noise(['#E0A93A', '#F2C14E', '#C99A2E'])
    crown = [
        Box((3, 8, 3), (13, 10, 4), band), Box((3, 8, 12), (13, 10, 13), band),
        Box((3, 8, 4), (4, 10, 12), band), Box((12, 8, 4), (13, 10, 12), band),
        Box((7.2, 10, 2.6), (8.8, 16.5, 4.2), CORAL_LT),                   # front tall spire
        Box((7.4, 16.5, 2.8), (8.6, 18.0, 4.0), PEARL, light=12),
        Box((6.8, 9.0, 2.4), (9.2, 11.2, 3.0), PEARL, light=10),           # front pearl
        Box((3.0, 10, 3.0), (4.4, 14.5, 4.4), FIRE), Box((11.6, 10, 3.0), (13.0, 14.5, 4.4), FIRE),
        Box((3.0, 10, 11.6), (4.4, 13.5, 13.0), TUBE), Box((11.6, 10, 11.6), (13.0, 13.5, 13.0), TUBE),
        Box((3.0, 10, 7.2), (4.2, 15.0, 8.8), CORAL), Box((11.8, 10, 7.2), (13.0, 15.0, 8.8), CORAL),
        Box((7.2, 10, 11.8), (8.8, 14.0, 13.0), CORAL_LT),
        Box((5.2, 12.4, 2.8), (6.8, 13.6, 4.0), FIRE, rot=('z', 30, (6, 12, 3.4))),
        Box((9.2, 12.4, 2.8), (10.8, 13.6, 4.0), FIRE, rot=('z', -30, (10, 12, 3.4))),
        Box((1.8, 12.0, 7.4), (3.0, 16.0, 8.6), CORAL_LT, rot=('z', 25, (3, 12, 8))),
        Box((13.0, 12.0, 7.4), (14.2, 16.0, 8.6), CORAL_LT, rot=('z', -25, (13, 12, 8))),
    ]
    M['matriarch_crown'] = BoxModel('matriarch_crown', crown, display=NONE_DISP, seed=35)
    return M


# ---------------------------------------------------------------- creature bodies (ride invisible guardians)
def fish_side(back, mid, belly, line=None, spot=None):
    """Side of a fish: dark back fading to a pale belly, an optional lateral line and spots."""
    cb, cm, cl = C(back), C(mid), C(belly)

    def f(w, h, face, rnd):
        from PIL import Image as _I
        im = _I.new('RGBA', (w, h), (0, 0, 0, 0))
        px = im.load()
        for y in range(h):
            t = y / max(1, h - 1)
            for x in range(w):
                if face == 'up':
                    c = cb if rnd.random() > 0.2 else cm
                elif face == 'down':
                    c = cl
                else:
                    c = cb if t < 0.4 else (cm if t < 0.78 else cl)
                    if line and abs(t - 0.5) < 0.5 / h:
                        c = C(line)
                    if spot and t < 0.5 and rnd.random() < 0.08:
                        c = C(spot)
                    if (x + y) % 3 == 0 and t < 0.7 and rnd.random() < 0.5:
                        c = tuple(int(v * 0.86) for v in c[:3]) + (255,)
                px[x, y] = c
        return im
    return Mat(f)


def creature_bodies():
    M = {}
    disp = {'gui': {'rotation': [20, 135, 0], 'translation': [0, 0, 0], 'scale': [0.5, 0.5, 0.5]}}
    # ---- Reef Stalker: a long coral-spined predator fish, head toward -z
    body = fish_side('#0F4C5C', '#1F7A8C', '#CFE9E4', line='#7FE3D6', spot='#FF8FA3')
    head_s = fish_side('#0F4C5C', '#1F7A8C', '#CFE9E4')
    belly = solid('#DCEFEA')
    spine = noise(['#FF8FA3', '#EE6E86', '#FFB3C1'])
    spine_d = noise(['#C23B57', '#D04A64'])
    fin = noise(['#3FB1C4', '#2C93A6', '#5CC9D9'])
    eye = painted(['ky', 'kk'], {'k': '#101418', 'y': '#FFE14D'}, head_s)
    teeth = solid('#F4F1E6')
    M['reef_stalker_body'] = BoxModel('reef_stalker_body', [
        Box((4.5, 4.0, -1.0), (11.5, 11.0, 13.0), body),                 # body
        Box((5.0, 3.4, 0.0), (11.0, 4.0, 12.0), belly),
        Box((5.0, 4.6, -6.0), (11.0, 10.4, -1.0), head_s,                  # head
            faces={'east': painted(['bbbbb', 'bkybb', 'bkkbb', 'bbbbb', 'bbbbb', 'bbbbb'],
                                   {'b': '#1F7A8C', 'k': '#101418', 'y': '#FFE14D'}, head_s),
                   'west': painted(['bbbbb', 'bbykb', 'bbkkb', 'bbbbb', 'bbbbb', 'bbbbb'],
                                   {'b': '#1F7A8C', 'k': '#101418', 'y': '#FFE14D'}, head_s)}),
        Box((5.6, 3.0, -8.0), (10.4, 5.0, -1.0), head_s),                  # underbite jaw
        Box((6.0, 5.0, -7.8), (6.8, 6.0, -6.8), teeth), Box((9.2, 5.0, -7.8), (10.0, 6.0, -6.8), teeth),
        Box((7.6, 5.0, -8.1), (8.4, 5.8, -7.5), teeth),
        Box((6.0, 5.4, 13.0), (10.0, 9.6, 18.0), body),                    # tail stock
        Box((7.5, 7.0, 17.0), (8.5, 13.5, 20.0), fin, rot=('x', -30, (8, 7.5, 17.5))),   # forked tail
        Box((7.5, 1.5, 17.0), (8.5, 8.0, 20.0), fin, rot=('x', 30, (8, 7.5, 17.5))),
        Box((3.0, 4.6, 2.0), (4.5, 6.0, 7.0), fin, rot=('z', -25, (4.5, 5.3, 4.5))),   # pectoral fins
        Box((11.5, 4.6, 2.0), (13.0, 6.0, 7.0), fin, rot=('z', 25, (11.5, 5.3, 4.5))),
        Box((7.4, 11.0, -0.5), (8.6, 15.5, 1.0), spine),                   # coral dorsal spines
        Box((7.4, 11.0, 3.0), (8.6, 16.5, 4.5), spine),
        Box((7.4, 11.0, 6.5), (8.6, 15.0, 8.0), spine),
        Box((7.4, 11.0, 10.0), (8.6, 13.5, 11.5), spine),
        Box((7.0, 15.0, 2.6), (9.0, 15.6, 4.9), spine_d),
        Box((7.0, 13.6, -0.8), (9.0, 14.2, 1.3), spine_d),
        Box((7.6, 1.6, 6.0), (8.4, 3.4, 10.0), fin),                       # belly fin
    ], display=disp, seed=41)
    # ---- Coral Guard: a lumpy coral-grown sentinel with one big eye (boss minion)
    reef = noise(['#B23250', '#C23B57', '#8E2E47', '#D04A64'])
    knob = noise(['#FF8FA3', '#FFB3C1'])
    tube = noise(['#E8A33A', '#F2C14E'])
    big_eye = painted(['wwww', 'wgkw', 'wkgw', 'wwww'],
                      {'w': '#F4F1E6', 'g': '#2FD6A0', 'k': '#0B1A14'}, reef)
    M['coral_guard_body'] = BoxModel('coral_guard_body', [
        Box((4.0, 3.0, 4.0), (12.0, 13.0, 12.0), reef, faces={'north': big_eye}),     # rounded core
        Box((3.0, 4.0, 5.0), (13.0, 12.0, 11.0), reef),
        Box((5.0, 4.0, 3.0), (11.0, 12.0, 13.0), reef, faces={'north': big_eye}),
        Box((5.0, 2.0, 5.0), (11.0, 14.0, 11.0), reef),
        Box((5.6, 5.6, 2.4), (10.4, 10.4, 3.0), solid('#2B0E18')),                    # eye socket rim
        Box((6.2, 6.2, 2.2), (9.8, 9.8, 2.6), big_eye, light=9),
        Box((4.0, 14.0, 4.0), (5.4, 18.0, 5.4), tube), Box((10.6, 14.0, 9.0), (12.0, 17.0, 10.4), tube),
        Box((7.3, 14.0, 10.0), (8.7, 19.5, 11.4), knob), Box((6.6, 18.0, 9.4), (9.4, 19.0, 12.0), knob),
        Box((13.0, 8.0, 5.6), (16.5, 9.4, 7.0), tube), Box((15.2, 9.4, 5.6), (16.6, 12.0, 7.0), tube),
        Box((-0.5, 6.0, 9.0), (3.0, 7.4, 10.4), knob), Box((-0.5, 7.4, 9.0), (0.9, 10.0, 10.4), knob),
        Box((6.0, 0.0, 7.0), (7.4, 2.0, 8.4), tube), Box((9.4, 0.5, 4.0), (10.8, 2.0, 5.4), knob),
    ], display=disp, seed=43)
    # ---- Angler: a round black deep-sea fish with a huge fanged underbite and a glowing lure
    hide = fish_side('#241C34', '#3A2E50', '#6A5A84', spot='#4E3E66')
    jaw = fish_side('#342A48', '#4A3E62', '#7A6A94')
    gum = solid('#5E1E32')
    tooth = noise(['#EEF4F8', '#D6E4EE'])
    fin_a = noise(['#3A2E4E', '#4A3A5E', '#2A2038'])
    eye_a = painted(['ww', 'wk'], {'w': '#E6F7FF', 'k': '#0A0A10'}, hide)
    teeth = []
    for i, x in enumerate((3.2, 5.0, 6.8, 8.6, 10.4, 12.0)):
        h = 2.6 if i in (1, 4) else 1.8
        teeth.append(Box((x, 6.0, -3.6), (x + 0.8, 6.0 + h, -2.8), tooth))
    for z in (-1.4, 0.6):
        teeth.append(Box((2.9, 6.0, z), (3.6, 7.6, z + 0.7), tooth))
        teeth.append(Box((12.4, 6.0, z), (13.1, 7.6, z + 0.7), tooth))
    M['angler_body'] = BoxModel('angler_body', [
        Box((3.0, 4.0, -1.0), (13.0, 13.0, 9.0), hide),                   # round body
        Box((4.0, 3.0, 0.0), (12.0, 14.0, 8.0), hide),
        Box((3.6, 6.4, -2.6), (12.4, 12.6, -1.0), hide,                   # brow over the gape
            faces={'east': eye_a, 'west': eye_a}),
        Box((2.6, 1.6, -4.0), (13.4, 6.0, 2.0), jaw),                     # huge lower jaw
        Box((3.4, 5.6, -3.4), (12.6, 6.1, 1.4), gum),
        Box((5.0, 7.0, -3.0), (11.0, 9.0, -2.6), solid('#0A0610')),          # the dark gape
        Box((3.2, 9.6, -2.8), (4.2, 10.6, -2.55), solid('#E6F7FF'), light=6),   # small pale eyes
        Box((11.8, 9.6, -2.8), (12.8, 10.6, -2.55), solid('#E6F7FF'), light=6),
        Box((7.5, 13.5, 0.0), (8.5, 19.0, 1.0), fin_a, rot=('x', -22.5, (8, 13.5, 0.5))),   # lure stalk
        Box((7.5, 18.0, -5.2), (8.5, 19.0, 1.0), fin_a),
        Box((7.6, 15.8, -5.6), (8.4, 18.0, -4.8), fin_a),
        Box((6.2, 13.2, -7.0), (9.8, 16.4, -3.4), LURE, light=15),             # the glowing bulb
        Box((6.8, 12.6, -6.4), (9.2, 17.0, -4.0), noise(['#E6FFB8', '#FFF7C2']), light=15),
        Box((5.2, 5.0, 9.0), (10.8, 11.0, 13.0), hide),                    # tail stock
        Box((7.5, 2.0, 12.0), (8.5, 15.0, 16.5), fin_a),                   # tail fin
        Box((1.2, 5.0, 2.0), (3.0, 8.0, 6.0), fin_a, rot=('z', -22.5, (3, 6.5, 4))),   # pectoral fins
        Box((13.0, 5.0, 2.0), (14.8, 8.0, 6.0), fin_a, rot=('z', 22.5, (13, 6.5, 4))),
        Box((7.4, 14.0, 3.0), (8.6, 16.0, 8.0), fin_a),                    # dorsal fin
        Box((2.8, 10.0, 3.0), (3.2, 10.6, 3.6), LURE, light=10),           # photophores
        Box((12.8, 10.0, 3.0), (13.2, 10.6, 3.6), LURE, light=10),
        Box((2.8, 7.4, 6.0), (3.2, 8.0, 6.6), LURE, light=10),
        Box((12.8, 7.4, 6.0), (13.2, 8.0, 6.6), LURE, light=10),
    ] + teeth, display=disp, seed=44)
    return M


# ====================================================================== tier 4: the Tempest
STORM_SQ = spots(['#1A1F5C', '#22307A', '#162060'], '#5EC8FF', every=4)
STORM_SQ_LT = noise(['#2E4AA8', '#3A5CC8', '#2A40A0'])
ELEC = noise(['#7FE3FF', '#BFF6FF', '#5EC8FF'])
BOLT_Y = noise(['#FFE14D', '#FFF3A0', '#FFD21F'])
LEV = spots(['#0E2A3A', '#12384C', '#0A2230'], '#1F5A6E', every=3)
LEV_DK = noise(['#081A24', '#0B2230', '#06141C'])
LEV_BELLY = noise(['#8FB8B0', '#A8CCC2', '#7AA69E'])
LEV_FIN = noise(['#1A6670', '#2FA8A0', '#16545C'])
KRAKEN = spots(['#123A34', '#184A42', '#0E2E2A'], '#2E7A6A', every=3)
KRAKEN_LT = noise(['#2E7A6A', '#3A8E7C'])
SUCKER = noise(['#D9C8B0', '#EADCC6'])
STORM_PLATE = metal('#141F3A', '#22335A', '#5A7AC0', rivet='#0B111F')


def eye_face(base, eyes, white='#FFE14D', pupil='#101418', glow_px=None):
    """A face drawn over a material: eyes = [(x0, y0, w, h)] in fractions of the face."""
    def f(w, h, face, rnd):
        im = base.paint(w, h, face, rnd)
        if face != 'north':
            return im
        px = im.load()
        for (fx, fy, fw, fh) in eyes:
            x0, y0 = int(fx * w), int(fy * h)
            x1, y1 = max(x0 + 1, int((fx + fw) * w)), max(y0 + 1, int((fy + fh) * h))
            for y in range(y0, min(h, y1)):
                for x in range(x0, min(w, x1)):
                    px[x, y] = C(white)
            px[min(w - 1, (x0 + x1) // 2), min(h - 1, (y0 + y1) // 2)] = C(pupil)
        return im
    return Mat(f)


def tempest_props():
    M = {}
    # ---- Thunder Squid: an indigo mantle striped with light, huge eyes, tentacles with sparking tips
    eyes = eye_face(STORM_SQ, [(0.12, 0.35, 0.28, 0.3), (0.6, 0.35, 0.28, 0.3)], white='#E6FAFF', pupil='#0A0E2A')
    tent = []
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        x, z = 3.4 * math.cos(a) - 0.7, 3.4 * math.sin(a) - 0.7
        ln = 6.0 + (i % 3) * 1.5
        tent.append(B(x, -5.0 - ln, z, x + 1.4, -5.0, z + 1.4, STORM_SQ_LT if i % 2 else STORM_SQ))
        tent.append(B(x + 0.1, -5.6 - ln, z + 0.1, x + 1.3, -5.0 - ln, z + 1.3, BOLT_Y, light=15))
    M['thunder_squid_head'] = head('thunder_squid_head', [
        B(-5.0, -5.0, -5.0, 5.0, 4.0, 5.0, STORM_SQ, faces={'north': eyes}),
        B(-4.4, 4.0, -4.4, 4.4, 9.0, 4.4, STORM_SQ),                          # mantle
        B(-3.2, 9.0, -3.2, 3.2, 12.0, 3.2, STORM_SQ_LT),
        B(-1.8, 12.0, -1.8, 1.8, 13.6, 1.8, STORM_SQ_LT),
        B(-7.0, 8.0, -0.6, -4.4, 11.0, 0.6, STORM_SQ_LT, rot=('z', 22.5, (-4.4, 8, 0))),   # side fins
        B(4.4, 8.0, -0.6, 7.0, 11.0, 0.6, STORM_SQ_LT, rot=('z', -22.5, (4.4, 8, 0))),
        B(-4.5, 5.0, -4.55, -3.5, 11.0, -4.35, ELEC, light=13),              # glowing stripes
        B(-0.5, 6.0, -4.55, 0.5, 12.0, -4.35, BOLT_Y, light=15),
        B(3.5, 5.0, -4.55, 4.5, 11.0, -4.35, ELEC, light=13),
        B(-0.5, 4.0, 4.35, 0.5, 12.0, 4.55, ELEC, light=13),
        B(-1.6, -14.5, -0.4, -0.4, -5.0, 0.8, STORM_SQ_LT),                  # two long arms
        B(0.4, -14.5, -0.4, 1.6, -5.0, 0.8, STORM_SQ_LT),
        B(-1.8, -15.0, -0.6, -0.2, -14.0, 1.0, BOLT_Y, light=15),
        B(0.2, -15.0, -0.6, 1.8, -14.0, 1.0, BOLT_Y, light=15),
    ] + tent, seed=171)

    # ---- Maelstrom Kraken: a huge sea-green dome, yellow slit eyes, a beak, a skirt of sucker-lined arms
    keyes = eye_face(KRAKEN, [(0.1, 0.42, 0.3, 0.14), (0.6, 0.42, 0.3, 0.14)], white='#FFD21F', pupil='#0A0A0A')
    arms = []
    for i in range(10):
        a = i * math.pi / 5
        x, z = 5.0 * math.cos(a) - 1.0, 5.0 * math.sin(a) - 1.0
        ln = 6.0 + (i % 3) * 2.0
        arms.append(B(x, -3.0 - ln, z, x + 2.0, -3.0, z + 2.0, KRAKEN_LT if i % 2 else KRAKEN))
        arms.append(B(x + 0.4, -2.6 - ln, z - 0.05 if z < 0 else z + 1.75, x + 1.6, -4.0, z + 0.25 if z < 0 else z + 2.05, SUCKER))
        cx = 1 if x >= 0 else -1
        arms.append(B(x + (1.6 if cx > 0 else -1.2), -4.4 - ln, z + 0.4, x + (3.0 if cx > 0 else 0.4), -3.0 - ln + 0.2, z + 1.6, KRAKEN_LT))
    M['kraken_head'] = head('kraken_head', [
        B(-6.0, -3.0, -6.0, 6.0, 7.0, 6.0, KRAKEN, faces={'north': keyes}),
        B(-5.4, 7.0, -5.4, 5.4, 11.0, 5.4, KRAKEN),
        B(-4.2, 11.0, -4.0, 4.2, 13.6, 4.6, KRAKEN_LT),
        B(-2.6, 13.6, -2.0, 2.6, 15.0, 3.4, KRAKEN_LT),
        B(-1.6, -3.0, -7.0, 1.6, 0.0, -6.0, noise(['#2A2018', '#3A2E22'])),     # beak
        B(-0.8, -3.6, -7.6, 0.8, -1.6, -6.8, noise(['#1A140E'])),
        B(-6.1, 2.0, -6.1, 6.1, 2.6, 6.1, noise(['#5EF2E0', '#3FD6C6']), light=9),   # glowing band
        B(-6.6, 3.2, -2.0, -6.0, 6.4, 2.0, KRAKEN_LT), B(6.0, 3.2, -2.0, 6.6, 6.4, 2.0, KRAKEN_LT),
        B(-1.0, -14.8, -1.0, 1.0, -3.0, 1.0, KRAKEN),                          # the long feeding arm
    ] + arms, seed=172)

    # ---- Storm Rider: a drowned face under a storm-plate helm with a lit visor and a gold bolt crest
    face = face_mat(['#5E7E8A', '#4A6874', '#769AA6'], [
        '........', '........', '........', '........', '...nn...', '........', '.mmmmmm.', '..mtm...'],
        {'n': '#3A5864', 'm': '#18262C', 't': '#D9D2BC'})
    visor = Mat(lambda w, h, face_, rnd: _visor(w, h, face_, rnd))
    M['storm_rider_face'] = head('storm_rider_face', [
        B(-4, -4, -4, 4, 4, 4, face),
        B(-4.6, 0.6, -4.6, 4.6, 4.8, 4.6, STORM_PLATE, faces={'north': visor}),
        B(-4.8, -4.2, -3.0, -4.0, 0.6, 4.6, STORM_PLATE), B(4.0, -4.2, -3.0, 4.8, 0.6, 4.6, STORM_PLATE),   # cheek guards
        B(-4.0, -4.6, 3.6, 4.0, 0.6, 4.8, STORM_PLATE),
        B(-3.4, 1.6, -4.8, 3.4, 2.4, -4.55, BOLT_Y, light=15),                # the lit visor slit
        B(-0.5, 4.8, -2.0, 0.5, 7.2, 0.0, BOLT_Y, light=12),                  # zig-zag crest
        B(-0.5, 6.4, 0.0, 0.5, 8.6, 2.0, BOLT_Y, light=12),
        B(-0.5, 5.0, 2.0, 0.5, 7.4, 4.2, BOLT_Y, light=12),
        B(-4.9, 3.6, -1.0, -4.5, 4.4, 1.0, GOLD), B(4.5, 3.6, -1.0, 4.9, 4.4, 1.0, GOLD),
    ], seed=173)

    # ---- Tempest Eel (rides an invisible guardian): long, banded, sparking; head toward -z
    disp = {'gui': {'rotation': [20, 135, 0], 'translation': [0, 0, 0], 'scale': [0.4, 0.4, 0.4]}}
    eel = fish_side('#0F1C46', '#1E3A82', '#BFD8FF', line='#7FE3FF')
    boxes = []
    zs = list(range(-4, 28, 4))
    for i, z in enumerate(zs):
        w = 6.0 - i * 0.55
        dx = 1.6 * math.sin(i * 0.9)
        boxes.append(Box((8 - w / 2 + dx, 7 - w / 2, z), (8 + w / 2 + dx, 7 + w / 2, z + 4.4), eel))
        boxes.append(Box((8 - 0.4 + dx, 7 + w / 2, z + 0.4), (8 + 0.4 + dx, 7 + w / 2 + 1.6, z + 4.0), BOLT_Y if i % 2 else ELEC, light=12))
    head_m = fish_side('#0F1C46', '#1E3A82', '#BFD8FF')
    boxes += [
        Box((4.4, 3.8, -10.0), (11.6, 10.2, -4.0), head_m),
        Box((4.8, 2.4, -11.0), (11.2, 4.4, -5.0), head_m),                    # lower jaw
        Box((5.2, 4.2, -10.6), (10.8, 4.8, -6.0), noise(['#0A0E2A'])),        # the gape
        Box((4.2, 7.4, -9.0), (5.0, 8.6, -7.6), BOLT_Y, light=15),            # eyes
        Box((11.0, 7.4, -9.0), (11.8, 8.6, -7.6), BOLT_Y, light=15),
        Box((5.6, 4.4, -10.8), (6.2, 5.4, -10.2), FANG), Box((9.8, 4.4, -10.8), (10.4, 5.4, -10.2), FANG),
        Box((3.0, 5.0, -5.0), (4.4, 7.0, -2.0), ELEC, light=10, rot=('z', 22.5, (4.4, 6, -3.5))),   # gill fins
        Box((11.6, 5.0, -5.0), (13.0, 7.0, -2.0), ELEC, light=10, rot=('z', -22.5, (11.6, 6, -3.5))),
        Box((7.6, 4.0, 30.0), (8.4, 12.0, 32.0), ELEC, light=12),             # tail fin
    ]
    M['tempest_eel_body'] = BoxModel('tempest_eel_body', boxes, display=disp, seed=174)

    # ---- The Leviathan: head, body (plain and finned) and tail; every part's front is -z
    ldisp = {'gui': {'rotation': [20, 135, 0], 'translation': [0, 0, 0], 'scale': [0.35, 0.35, 0.35]}}
    teeth = []
    for i, x in enumerate((1.0, 3.6, 6.2, 8.8, 11.4, 14.0)):
        h = 2.2 if i in (0, 5) else 1.4
        teeth.append(Box((x, -1.0 - h + 1.0, -11.0 + i * 0.0), (x + 1.0, 0.0, -10.0), FANG))
        teeth.append(Box((x + 0.6, -1.0, -9.6), (x + 1.4, 0.2 + h - 1.0, -8.8), FANG))
    M['leviathan_head'] = BoxModel('leviathan_head', [
        Box((-2.0, 0.0, -2.0), (18.0, 13.0, 22.0), LEV),                       # skull
        Box((0.0, 0.0, -12.0), (16.0, 9.0, -2.0), LEV),                        # upper jaw
        Box((1.0, 9.0, -10.0), (15.0, 11.0, -2.0), LEV_DK),                    # snout ridge
        Box((0.0, -5.0, -11.0), (16.0, -1.0, 14.0), LEV_BELLY, faces={'up': noise(['#0A2230'])}),   # lower jaw
        Box((0.5, -1.0, -10.5), (15.5, 0.0, 8.0), ELEC, light=15),             # the glow in its throat
        Box((-2.3, 6.0, 0.0), (-2.0, 9.0, 4.0), BOLT_Y, light=15),             # eyes
        Box((18.0, 6.0, 0.0), (18.3, 9.0, 4.0), BOLT_Y, light=15),
        Box((-3.0, 9.0, -1.0), (4.0, 11.5, 6.0), LEV_DK),                      # brows
        Box((12.0, 9.0, -1.0), (19.0, 11.5, 6.0), LEV_DK),
        Box((0.0, 12.0, 10.0), (3.0, 15.0, 27.0), FANG, rot=('x', 22.5, (1.5, 13.5, 10.0))),   # swept horns
        Box((13.0, 12.0, 10.0), (16.0, 15.0, 27.0), FANG, rot=('x', 22.5, (14.5, 13.5, 10.0))),
        Box((7.0, 13.0, 2.0), (9.0, 19.0, 7.0), LEV_FIN),                      # crest
        Box((7.0, 13.0, 9.0), (9.0, 21.0, 14.0), LEV_FIN),
        Box((7.0, 13.0, 16.0), (9.0, 19.5, 21.0), LEV_FIN),
        Box((7.4, 19.0, 9.5), (8.6, 21.5, 13.5), ELEC, light=13),
        Box((-6.0, 0.0, 14.0), (-2.0, 11.0, 16.0), LEV_FIN, rot=('y', -22.5, (-2.0, 5, 15))),   # gill frills
        Box((18.0, 0.0, 14.0), (22.0, 11.0, 16.0), LEV_FIN, rot=('y', 22.5, (18.0, 5, 15))),
        Box((-2.3, 3.0, 8.0), (-2.0, 4.0, 20.0), ELEC, light=12),              # glowing lines along the skull
        Box((18.0, 3.0, 8.0), (18.3, 4.0, 20.0), ELEC, light=12),
        Box((-1.5, 2.0, -11.0), (-0.5, 3.0, 4.0), LEV_FIN),                    # barbels
        Box((16.5, 2.0, -11.0), (17.5, 3.0, 4.0), LEV_FIN),
    ] + teeth, display=ldisp, seed=181, tex_size=128)

    def body(fin):
        bx = [
            Box((0.0, 0.0, -2.0), (16.0, 14.0, 18.0), LEV),
            Box((1.0, -0.6, -1.0), (15.0, 0.0, 17.0), LEV_BELLY),
            Box((-0.3, 6.0, -2.0), (0.0, 7.2, 18.0), ELEC, light=12),
            Box((16.0, 6.0, -2.0), (16.3, 7.2, 18.0), ELEC, light=12),
            Box((2.0, 14.0, 0.0), (14.0, 14.6, 16.0), LEV_DK),
        ]
        for z in (1.0, 7.0, 13.0):
            bx.append(Box((7.2, 14.6, z), (8.8, 16.6, z + 3.0), LEV_FIN))
        if fin:
            bx += [
                Box((7.3, 14.6, -1.0), (8.7, 25.0, 14.0), LEV_FIN, rot=('x', 22.5, (8, 14.6, -1.0))),   # sail fin
                Box((7.5, 15.0, 2.0), (8.5, 24.0, 4.0), BOLT_Y, light=14, rot=('x', 22.5, (8, 14.6, -1.0))),
                Box((-5.0, 2.0, 2.0), (0.0, 3.0, 10.0), LEV_FIN, rot=('z', -22.5, (0, 2.5, 6))),        # side fins
                Box((16.0, 2.0, 2.0), (21.0, 3.0, 10.0), LEV_FIN, rot=('z', 22.5, (16, 2.5, 6))),
            ]
        return bx
    M['leviathan_body'] = BoxModel('leviathan_body', body(False), display=ldisp, seed=182)
    M['leviathan_fin'] = BoxModel('leviathan_fin', body(True), display=ldisp, seed=183)
    M['leviathan_tail'] = BoxModel('leviathan_tail', [
        Box((2.0, 2.0, -2.0), (14.0, 12.0, 12.0), LEV),
        Box((4.0, 3.0, 12.0), (12.0, 11.0, 20.0), LEV),
        Box((6.0, 4.5, 20.0), (10.0, 9.5, 25.0), LEV_DK),
        Box((-8.0, 6.2, 22.0), (24.0, 7.8, 31.0), LEV_FIN),                    # the fluke
        Box((-8.0, 6.0, 29.5), (24.0, 8.0, 31.5), ELEC, light=13),
        Box((7.3, 12.0, 0.0), (8.7, 20.0, 14.0), LEV_FIN, rot=('x', 22.5, (8, 12, 0))),
        Box((1.7, 6.0, -2.0), (2.0, 7.0, 12.0), ELEC, light=12),
        Box((14.0, 6.0, -2.0), (14.3, 7.0, 12.0), ELEC, light=12),
    ], display=ldisp, seed=184)

    # ---- Squall Trident bolt: a spectral trident of light, points toward -z
    spec = noise(['#9FF5E8', '#BFF8F2', '#7FE3E8'])
    tip = noise(['#FFFFFF', '#E6FFFF'])
    M['squall_bolt'] = BoxModel('squall_bolt', [
        Box((7.5, 7.5, -2.0), (8.5, 8.5, 18.0), spec, light=15),
        Box((7.3, 7.3, -9.0), (8.7, 8.7, -2.0), spec, light=15),
        Box((7.6, 7.6, -11.0), (8.4, 8.4, -9.0), tip, light=15),
        Box((4.6, 7.5, -1.0), (11.4, 8.5, 0.2), spec, light=15),
        Box((4.6, 7.5, -7.0), (5.6, 8.5, -1.0), spec, light=15),
        Box((10.4, 7.5, -7.0), (11.4, 8.5, -1.0), spec, light=15),
        Box((4.8, 7.7, -8.4), (5.4, 8.3, -7.0), tip, light=15),
        Box((10.6, 7.7, -8.4), (11.2, 8.3, -7.0), tip, light=15),
        Box((7.2, 7.2, 1.0), (8.8, 8.8, 2.4), BOLT_Y, light=15),
    ], display=NONE_DISP, seed=185)
    # ---- v0.6 Wave Warden: a drowned face behind a helm that curls up into a breaking wave, eyes of sea-light
    wface = face_mat(['#4E6E78', '#3E5C66', '#628892'], [
        '........', '........', '.ee..ee.', '........', '...nn...', '.kkkkkk.', '.kmmmmk.', '..kkkk..'],
        {'e': '#9CFFF3', 'n': '#2E4A54', 'm': '#0E1A20', 'k': '#2C6658'})
    wplate = metal('#0B2F5C', '#16508E', '#5EA8E0', rivet='#071E3D')
    wfoam = noise(['#E8FFFF', '#C8F6FF', '#FFFFFF'])
    wsea = noise(['#2FC8F0', '#5EDCF5', '#1FA8D8'])
    M['wave_warden_face'] = head('wave_warden_face', [
        B(-4, -4, -4, 4, 4, 4, wface),
        B(-4.6, 1.2, -4.6, 4.6, 4.8, 4.6, wplate),
        B(-4.8, -4.4, -2.6, -4.0, 1.2, 4.6, wplate), B(4.0, -4.4, -2.6, 4.8, 1.2, 4.6, wplate),
        B(-4.0, -4.6, 3.8, 4.0, 1.2, 4.8, wplate),
        B(-3.0, 1.0, -4.8, -0.6, 1.6, -4.55, wsea, light=15), B(0.6, 1.0, -4.8, 3.0, 1.6, -4.55, wsea, light=15),
        # the crest: a wave that rises at the back and curls forward over the brow
        B(-1.2, 4.8, 0.0, 1.2, 7.4, 4.6, wsea, light=8),
        B(-1.2, 7.4, -1.6, 1.2, 9.0, 3.0, wsea, light=10),
        B(-1.2, 8.2, -3.4, 1.2, 9.4, -1.0, wfoam, light=12),
        B(-1.0, 6.8, -4.2, 1.0, 8.2, -2.6, wfoam, light=12),
        B(-4.9, 3.0, -1.0, -4.5, 4.2, 1.6, wfoam, light=10), B(4.5, 3.0, -1.0, 4.9, 4.2, 1.6, wfoam, light=10),
        # a kelp beard
        B(-2.4, -6.6, -4.4, -1.2, -4.0, -3.8, KELP_LT), B(-0.6, -7.4, -4.4, 0.6, -4.0, -3.8, KELP_LT),
        B(1.2, -6.2, -4.4, 2.4, -4.0, -3.8, KELP_LT),
    ], seed=181)
    # ---- v0.8 Tide Sovereign: the Warden's crowned elder. A pale sea-glass face, a white-gold helm, a five-point
    # crown of gold set with glowing sea-glass, a foam wave curling behind it and a beard of pearl-white foam
    sface = face_mat(['#7FB8B0', '#6AA39C', '#94CCC4'], [
        '........', '.gg..gg.', '.ew..we.', '........', '...nn...', '.ffffff.', '.fmmmmf.', '..ffff..'],
        {'g': '#F2C14E', 'e': '#5FF2E0', 'w': '#FFFFFF', 'n': '#4E8A82', 'm': '#0E2A30', 'f': '#E8FFFF'})
    splate = metal('#C8D6E0', '#EEF6FA', '#FFFFFF', rivet='#9AB0BE')
    sgold = metal('#9A6A12', '#E0A93A', '#FFE9A8', rivet='#7A5410')
    sglass = noise(['#5FF2E0', '#8FF8EC', '#3FD6C6'])
    sfoam = noise(['#F0FFFF', '#D8F8FF', '#FFFFFF'])
    crown = []
    for (x, z, h) in [(-3.2, -4.7, 2.8), (-1.6, -4.9, 3.8), (0.0, -5.0, 5.0), (1.6, -4.9, 3.8), (3.2, -4.7, 2.8)]:
        crown.append(B(x - 0.55, 4.6, z, x + 0.55, 4.6 + h, z + 1.0, sgold))
        crown.append(B(x - 0.45, 4.6 + h, z + 0.05, x + 0.45, 5.5 + h, z + 0.95, sglass, light=15))
    M['tide_sovereign_face'] = head('tide_sovereign_face', [
        B(-4, -4, -4, 4, 4, 4, sface),
        B(-4.6, 1.4, -4.6, 4.6, 4.6, 4.6, splate),
        B(-4.8, -4.4, -2.6, -4.0, 1.4, 4.6, splate), B(4.0, -4.4, -2.6, 4.8, 1.4, 4.6, splate),
        B(-4.0, -4.6, 3.8, 4.0, 1.4, 4.8, splate),
        # the gold circlet with a sea-glass jewel over the brow
        B(-4.8, 3.6, -4.8, 4.8, 4.8, 4.8, sgold),
        B(-0.8, 2.6, -5.0, 0.8, 4.0, -4.7, sglass, light=15),
        # the wave behind the crown, curling forward
        B(-1.2, 4.8, 1.0, 1.2, 8.0, 4.8, sfoam, light=10),
        B(-1.2, 8.0, -0.6, 1.2, 9.6, 3.6, sglass, light=12),
        # a beard of pearl-white foam
        B(-2.6, -7.0, -4.4, -1.2, -4.0, -3.8, sfoam), B(-0.7, -8.2, -4.4, 0.7, -4.0, -3.8, sfoam),
        B(1.2, -6.6, -4.4, 2.6, -4.0, -3.8, sfoam),
    ] + crown, seed=191)
    return M


def _visor(w, h, face, rnd):
    im = STORM_PLATE.paint(w, h, face, rnd)
    px = im.load()
    for x in range(w):
        px[x, h - 1] = C('#F2C14E')
    return im


# ---------------------------------------------------------------- Poseidon
SEA_SKIN = ['#6FA8A0', '#5A938C', '#86BEB5']
FOAM_BEARD = streaks(['#E6F4F4', '#C8E2E4', '#F8FFFF', '#A9CDD0'])
SEA_GLASS = noise(['#5FF2E0', '#8FF8EC', '#3FD6C6'])
GOLD_HI = metal('#7A5410', '#E0A93A', '#FFE9A8', rivet='#5A3A0E')


def poseidon_props():
    M = {}
    face = face_mat(SEA_SKIN, [
        '........', '.bb..bb.', '.ew..we.', '........', '...nn...', '.mmmmmm.', '........', '........'],
        {'b': '#E6F4F4', 'e': '#5FF2E0', 'w': '#FFFFFF', 'n': '#4E8A82', 'm': '#C8E2E4'})
    crown = []
    # five tall points on the front half, shorter ones round the back, each tipped with sea glass
    for (x, z, h) in [(-3.4, -4.6, 3.4), (-1.6, -4.9, 4.6), (0.0, -5.0, 6.0), (1.6, -4.9, 4.6), (3.4, -4.6, 3.4),
                      (-4.7, -1.5, 2.8), (4.7, -1.5, 2.8), (-4.7, 2.0, 2.4), (4.7, 2.0, 2.4), (0.0, 4.7, 2.6)]:
        crown.append(B(x - 0.5, 5.2, z - 0.5, x + 0.5, 5.2 + h, z + 0.5, GOLD_HI))
        crown.append(B(x - 0.6, 5.2 + h, z - 0.6, x + 0.6, 6.4 + h, z + 0.6, SEA_GLASS, light=12))
    M['poseidon_face'] = head('poseidon_face', [
        B(-4, -4, -4, 4, 4, 4, face),
        # flowing hair down the back
        B(-4.5, -7.0, 0.5, 4.5, 4.6, 4.8, FOAM_BEARD),
        B(-4.6, 0.0, -4.0, -4.0, 4.6, 0.5, FOAM_BEARD), B(4.0, 0.0, -4.0, 4.6, 4.6, 0.5, FOAM_BEARD),
        B(-4.6, 4.0, -4.6, 4.6, 4.8, 4.8, FOAM_BEARD),
        # the great beard, in two tiers, with a moustache
        B(-4.2, -9.5, -4.9, 4.2, -2.6, -3.6, FOAM_BEARD),
        B(-3.0, -12.0, -4.6, 3.0, -9.5, -3.4, FOAM_BEARD),
        B(-1.2, -13.6, -4.2, 1.2, -12.0, -3.2, FOAM_BEARD),
        B(-3.6, -2.2, -4.7, -0.4, -1.4, -4.0, FOAM_BEARD), B(0.4, -2.2, -4.7, 3.6, -1.4, -4.0, FOAM_BEARD),
        # crown band with a sea-glass jewel
        B(-4.8, 4.2, -4.8, 4.8, 5.4, 4.8, GOLD_HI),
        B(-1.0, 3.8, -5.3, 1.0, 5.8, -4.8, SEA_GLASS, light=15),
    ] + crown, seed=91)

    # his trident: a long gold shaft, three barbed prongs, a sea-glass heart; held like a staff
    disp = {
        'thirdperson_righthand': {'rotation': [0, 90, 0], 'translation': [0, 6, 0.5], 'scale': [1.0, 1.0, 1.0]},
        'thirdperson_lefthand': {'rotation': [0, -90, 0], 'translation': [0, 6, 0.5], 'scale': [1.0, 1.0, 1.0]},
        'firstperson_righthand': {'rotation': [0, 90, 20], 'translation': [0, 2, 0], 'scale': [0.5, 0.5, 0.5]},
        'gui': {'rotation': [0, 0, -45], 'translation': [0, 0, 0], 'scale': [0.5, 0.5, 0.5]},
        'ground': {'rotation': [0, 0, 0], 'translation': [0, 2, 0], 'scale': [0.4, 0.4, 0.4]},
        'fixed': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [0.5, 0.5, 0.5]},
    }
    shaft = metal('#7A5410', '#C08A2E', '#F2C14E')
    M['poseidon_spear'] = BoxModel('poseidon_spear', [
        Box((7.3, -12.0, 7.3), (8.7, 20.0, 8.7), shaft),
        Box((7.0, -13.6, 7.0), (9.0, -12.0, 9.0), SEA_GLASS, light=12),
        Box((7.0, -4.0, 7.0), (9.0, -3.0, 9.0), GOLD_HI), Box((7.0, 4.0, 7.0), (9.0, 5.0, 9.0), GOLD_HI),
        Box((3.0, 20.0, 7.2), (13.0, 21.6, 8.8), GOLD_HI),                 # cross guard
        Box((6.4, 19.0, 6.4), (9.6, 22.6, 9.6), SEA_GLASS, light=15),       # heart
        Box((7.2, 21.6, 7.2), (8.8, 31.0, 8.8), GOLD_HI),                  # middle prong
        Box((7.5, 31.0, 7.5), (8.5, 32.0, 8.5), SEA_GLASS, light=15),
        Box((3.0, 21.6, 7.3), (4.4, 28.6, 8.7), GOLD_HI),                  # side prongs
        Box((11.6, 21.6, 7.3), (13.0, 28.6, 8.7), GOLD_HI),
        Box((3.2, 28.6, 7.5), (4.2, 30.0, 8.5), SEA_GLASS, light=15),
        Box((11.8, 28.6, 7.5), (12.8, 30.0, 8.5), SEA_GLASS, light=15),
        Box((4.4, 25.0, 7.6), (5.4, 26.0, 8.4), GOLD_HI), Box((10.6, 25.0, 7.6), (11.6, 26.0, 8.4), GOLD_HI),  # barbs
    ], ppu=1, display=disp, tex_size=64, seed=92, gui_light='front')

    # Wrath of the Sea: a gold spectral trident that points toward -z
    gold_s = noise(['#FFE29A', '#F2C14E', '#FFF3C8'])
    tip = noise(['#FFFFFF', '#E6FFFF'])
    M['poseidon_bolt'] = BoxModel('poseidon_bolt', [
        Box((7.5, 7.5, -2.0), (8.5, 8.5, 18.0), gold_s, light=15),
        Box((7.3, 7.3, -9.0), (8.7, 8.7, -2.0), gold_s, light=15),
        Box((7.6, 7.6, -11.0), (8.4, 8.4, -9.0), tip, light=15),
        Box((4.6, 7.5, -1.0), (11.4, 8.5, 0.2), gold_s, light=15),
        Box((4.6, 7.5, -7.0), (5.6, 8.5, -1.0), gold_s, light=15),
        Box((10.4, 7.5, -7.0), (11.4, 8.5, -1.0), gold_s, light=15),
        Box((4.8, 7.7, -8.4), (5.4, 8.3, -7.0), tip, light=15),
        Box((10.6, 7.7, -8.4), (11.2, 8.3, -7.0), tip, light=15),
        Box((7.2, 7.2, 1.0), (8.8, 8.8, 2.4), SEA_GLASS, light=15),
    ], display=NONE_DISP, seed=93)
    return M

