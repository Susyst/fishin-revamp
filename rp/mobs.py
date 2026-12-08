"""Custom mob skins.

Humanoid sea creatures and Brinebeard are invisible zombies that wear a full custom skin as
"armor": the chest piece paints the torso and both arms, the boots paint the whole legs, and the
head slot holds a 3D head model. All skins are original pixel art painted here at build time,
on the vanilla 64x32 humanoid armour layout.

Every skin is built the same way: a base material per body part, then details (belts, straps,
plates, barnacles, drips), then a light pass (top-lit faces, darker undersides, a soft dark rim on
every face edge) so the silhouette reads clearly from a distance.
"""
import math
import random
from PIL import Image

from art import C

# UV boxes on the 64x32 armour layer: (x, y, w, h, d)
BOXES = {'head': (0, 0, 8, 8, 8), 'body': (16, 16, 8, 12, 4), 'arm': (40, 16, 4, 12, 4), 'leg': (0, 16, 4, 12, 4)}
SIDES = ('front', 'right', 'back', 'left')


def face_rect(part, face):
    x, y, w, h, d = BOXES[part]
    return {'top': (x + d, y, w, d), 'bottom': (x + d + w, y, w, d),
            'right': (x, y + d, d, h), 'front': (x + d, y + d, w, h),
            'left': (x + d + w, y + d, d, h), 'back': (x + d + w + d, y + d, w, h)}[face]


def hexc(c):
    return C(c) if isinstance(c, str) else c


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


def shade(c, f):
    return tuple(max(0, min(255, int(round(c[i] * f)))) for i in range(3)) + (c[3] if len(c) > 3 else 255,)


class Skin:
    def __init__(self, seed):
        self.im = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
        self.px = self.im.load()
        self.rnd = random.Random(seed)

    # ---------------------------------------------------------- addressing
    def each(self, part, faces=SIDES + ('top', 'bottom'), v0=0, v1=99):
        """Yield (x, y, u, v, face, fw, fh) for pixels of a part. v counts down the side faces
        (0 = top of the limb); top/bottom faces report v = -1 / 99."""
        for face in faces:
            fx, fy, fw, fh = face_rect(part, face)
            for j in range(fh):
                v = j if face in SIDES else (-1 if face == 'top' else 99)
                if face in SIDES and not (v0 <= v <= v1):
                    continue
                for i in range(fw):
                    yield fx + i, fy + j, i, v, face, fw, fh

    def fill(self, part, mat, faces=SIDES + ('top', 'bottom'), v0=0, v1=99):
        for x, y, u, v, face, fw, fh in self.each(part, faces, v0, v1):
            c = mat(u, v, face, fw, fh, self.rnd)
            if c is not None:
                self.px[x, y] = hexc(c)

    def set(self, part, face, u, v, col):
        fx, fy, fw, fh = face_rect(part, face)
        if 0 <= u < fw and 0 <= v < fh:
            self.px[fx + u, fy + v] = hexc(col)

    def get(self, part, face, u, v):
        fx, fy, fw, fh = face_rect(part, face)
        return self.px[fx + u, fy + v]

    def around(self, part, v, col_fn):
        """A horizontal ring at row v on all four side faces; col_fn(k, face, u) with k = position round the limb."""
        k = 0
        for face in ('front', 'left', 'back', 'right'):
            fx, fy, fw, fh = face_rect(part, face)
            for u in range(fw):
                c = col_fn(k, face, u)
                if c is not None:
                    self.px[fx + u, fy + v] = hexc(c)
                k += 1

    # ---------------------------------------------------------- details
    def barnacles(self, part, n, faces=SIDES + ('top',), v0=0, v1=99, shell='#BDB59C', dark='#4A4538', hi='#E2DCC6'):
        """Small barnacles: a dark opening with a pale rim pixel or two."""
        spots = [(x, y, u, v, f, fw, fh) for x, y, u, v, f, fw, fh in self.each(part, faces, v0, v1)]
        for _ in range(n):
            x, y, u, v, f, fw, fh = self.rnd.choice(spots)
            fy = face_rect(part, f)[1]
            self.px[x, y] = hexc(dark)
            if y - fy - 1 >= 0:
                self.px[x, y - 1] = hexc(hi)
            side = 1 if u + 1 < fw else -1
            if self.rnd.random() < 0.6 and 0 <= u + side < fw:
                self.px[x + side, y] = hexc(shell)

    def drips(self, part, n, col, glint, faces=SIDES, max_len=6):
        for _ in range(n):
            face = self.rnd.choice(faces)
            fx, fy, fw, fh = face_rect(part, face)
            u = self.rnd.randrange(fw)
            ln = self.rnd.randint(2, max_len)
            for j in range(ln):
                self.px[fx + u, fy + j] = hexc(glint if j == ln - 1 else col)

    def light(self, rim=0.80, top=1.12, bottom=0.72, grad=0.22):
        """Top-lit shading, darker undersides, dark rims on face edges."""
        for part in BOXES:
            for face in SIDES + ('top', 'bottom'):
                fx, fy, fw, fh = face_rect(part, face)
                for j in range(fh):
                    for i in range(fw):
                        c = self.px[fx + i, fy + j]
                        if c[3] == 0:
                            continue
                        f = 1.0
                        if face == 'top':
                            f *= top
                        elif face == 'bottom':
                            f *= bottom
                        else:
                            f *= 1.0 + grad / 2 - grad * (j / max(1, fh - 1))
                            if i in (0, fw - 1):
                                f *= rim
                        self.px[fx + i, fy + j] = shade(c, f)


# ---------------------------------------------------------------- materials: mat(u, v, face, fw, fh, rnd) -> colour
def m_noise(*cols, w=None):
    cs = [hexc(c) for c in cols]
    return lambda u, v, f, fw, fh, r: r.choices(cs, w)[0]


def m_fabric(base, dark, light, fold=3):
    b, d, l = hexc(base), hexc(dark), hexc(light)

    def f(u, v, face, fw, fh, r):
        if face in SIDES and (u + (v // 4)) % fold == 0 and r.random() < 0.7:
            return d
        return l if r.random() < 0.12 else (mix(b, d, 0.25) if r.random() < 0.25 else b)
    return f


def m_skin(base, dark, light, spot):
    b, d, l, s = hexc(base), hexc(dark), hexc(light), hexc(spot)

    def f(u, v, face, fw, fh, r):
        x = r.random()
        return s if x < 0.06 else d if x < 0.25 else l if x < 0.35 else b
    return f


def m_scales(base, dark, light):
    b, d, l = hexc(base), hexc(dark), hexc(light)

    def f(u, v, face, fw, fh, r):
        row = v if face in SIDES else u
        off = (row // 2) % 2
        k = (u + off) % 2
        if row % 2 == 1:
            return d if k == 0 else b
        return l if k == 1 else b
    return f


def m_plates(base, dark, light, rows=4):
    b, d, l = hexc(base), hexc(dark), hexc(light)

    def f(u, v, face, fw, fh, r):
        if face not in SIDES:
            return mix(b, l, 0.3)
        k = v % rows
        if k == rows - 1:
            return d
        if k == 0:
            return l
        return b if r.random() > 0.15 else mix(b, l, 0.4)
    return f


def m_metal(base, dark, light):
    b, d, l = hexc(base), hexc(dark), hexc(light)

    def f(u, v, face, fw, fh, r):
        if face == 'top':
            return l
        if face in SIDES and u == 1:
            return mix(b, l, 0.6)
        return b if r.random() > 0.2 else mix(b, d, 0.5)
    return f


def m_coral(base, dark, light, knob):
    b, d, l, k = hexc(base), hexc(dark), hexc(light), hexc(knob)

    def f(u, v, face, fw, fh, r):
        x = r.random()
        return k if x < 0.10 else l if x < 0.28 else d if x < 0.42 else b
    return f


# ---------------------------------------------------------------- the skins
def sea_walker():
    s = Skin(11)
    skin = m_skin('#4F8A78', '#3B6E60', '#69A590', '#2A5247')
    shirt = m_fabric('#2F5560', '#203C45', '#467380')
    pants = m_fabric('#4E4A3E', '#38352C', '#665F4E')
    s.fill('body', shirt)
    s.fill('arm', shirt, v0=0, v1=4)
    s.fill('arm', skin, v0=5)
    s.fill('arm', skin, faces=('bottom',))
    s.fill('arm', shirt, faces=('top',))
    s.fill('leg', pants, v0=0, v1=7)
    s.fill('leg', skin, v0=8)
    s.fill('leg', skin, faces=('bottom',))
    s.fill('leg', pants, faces=('top',))
    # torn hems
    s.around('arm', 5, lambda k, f, u: '#203C45' if k % 3 == 0 else None)
    s.around('leg', 8, lambda k, f, u: '#38352C' if k % 2 == 0 else None)
    s.around('body', 11, lambda k, f, u: None if k % 3 else '#4F8A78')
    # rope belt
    s.around('body', 9, lambda k, f, u: '#C9A66B' if k % 2 else '#9C7A45')
    s.around('body', 10, lambda k, f, u: '#9C7A45' if k % 2 else '#C9A66B')
    # kelp sash: left shoulder to right hip, wavy
    for v in range(12):
        u = 1 + int(v * 0.55) + (1 if math.sin(v * 1.3) > 0.5 else 0)
        for du, col in ((0, '#2A6420'), (1, '#4C9A33')):
            if 0 <= u + du < 8:
                s.set('body', 'front', u + du, v, col)
    for v in range(0, 10):
        s.set('body', 'back', 6 - v // 3, v, '#357A28')
    # hands and toes
    s.around('arm', 11, lambda k, f, u: '#2A5247')
    s.around('leg', 11, lambda k, f, u: '#2A5247' if k % 2 else '#3B6E60')
    s.barnacles('body', 5, faces=('front', 'back', 'top'), v0=0, v1=4)
    s.barnacles('arm', 3, faces=('top', 'right', 'front'), v0=0, v1=3)
    s.barnacles('leg', 2, faces=('front', 'right'), v0=2, v1=6)
    s.light()
    return s.im


def ink_spitter():
    s = Skin(23)
    robe = m_fabric('#2B1B52', '#1C1038', '#40297A', fold=2)
    trim, glow = '#7E4BD6', '#C9A7FF'
    s.fill('body', robe)
    s.fill('arm', robe)
    s.fill('leg', robe)
    # robe opening with violet trim, a darker inner robe and glowing runes on it
    for v in range(12):
        s.set('body', 'front', 2, v, trim)
        s.set('body', 'front', 5, v, trim)
        s.set('body', 'front', 3, v, '#140A28')
        s.set('body', 'front', 4, v, '#140A28')
    for v in (1, 4, 7, 10):
        s.set('body', 'front', 3 + (v % 2), v, glow)
    for v, u in ((2, 2), (5, 5), (8, 2)):
        s.set('body', 'back', u, v, '#9C6BEF')
        s.set('body', 'back', 7 - u, v + 1, '#6A3FB8')
    # hood rim on the shoulders
    s.fill('body', lambda u, v, f, fw, fh, r: '#6A3FB8' if v in (-1,) and (u + 1) % 3 else '#4A2E8C', faces=('top',))
    s.around('body', 0, lambda k, f, u: '#4A2E8C' if f != 'front' else None)
    # tentacle sleeves: lighter purple with pale suckers
    s.fill('arm', m_noise('#5A3290', '#4A2878', '#6A3FA8'), v0=7)
    for v in (8, 10):
        s.around('arm', v, lambda k, f, u: glow if k % 3 == 1 else None)
    s.around('arm', 6, lambda k, f, u: trim)
    s.fill('arm', m_noise('#4A2878'), faces=('bottom',))
    # robe hem and dark feet
    s.around('leg', 8, lambda k, f, u: trim if k % 2 else '#4A2E8C')
    s.fill('leg', m_noise('#0E0818', '#170D2A'), v0=9)
    s.fill('leg', m_noise('#0E0818'), faces=('bottom',))
    # ink drips: glossy black with a violet glint at the tip
    s.drips('body', 5, '#07040D', '#8E5BE8', faces=('back', 'left', 'right'), max_len=7)
    s.drips('arm', 3, '#07040D', '#8E5BE8', max_len=4)
    s.light(rim=0.78)
    return s.im


def drowned_diver():
    s = Skin(37)
    canvas = m_fabric('#9C8460', '#7A6544', '#B49C74', fold=4)
    brass = m_metal('#B8802A', '#7A4F14', '#F0C46A')
    lead = m_metal('#4A4E57', '#2E3036', '#6F7584')
    s.fill('body', canvas)
    s.fill('arm', canvas)
    s.fill('leg', canvas)
    # brass corselet over the shoulders, rivets on its lower edge
    s.fill('body', brass, v0=0, v1=2)
    s.fill('body', brass, faces=('top',))
    s.around('body', 3, lambda k, f, u: '#5A3A0E' if k % 2 == 0 else '#B8802A')
    s.fill('arm', brass, v0=0, v1=1)
    s.fill('arm', brass, faces=('top',))
    # crossed leather straps
    for v in range(3, 10):
        a = 1 + (v - 3) // 1
        for u in (a, 7 - a):
            if 0 <= u < 8:
                s.set('body', 'front', u, v, '#5A3A22')
    # weight belt: lead blocks
    s.around('body', 9, lambda k, f, u: '#6F7584' if k % 3 else '#2E3036')
    s.around('body', 10, lambda k, f, u: '#4A4E57' if k % 3 else '#2E3036')
    # brass cuffs and rubber gloves
    s.around('arm', 8, lambda k, f, u: '#F0C46A' if k % 2 else '#B8802A')
    s.fill('arm', m_noise('#2A2A2E', '#33333A'), v0=9)
    s.fill('arm', m_noise('#2A2A2E'), faces=('bottom',))
    # lead boots with brass toe caps and a strap
    s.fill('leg', lead, v0=7)
    s.fill('leg', lead, faces=('bottom',))
    s.around('leg', 8, lambda k, f, u: '#5A3A22')
    for u in range(4):
        s.set('leg', 'front', u, 10, '#C08A2E')
        s.set('leg', 'front', u, 11, '#8A5C1A')
    s.barnacles('leg', 2, faces=('front', 'back'), v0=1, v1=6, shell='#C9C2A8')
    s.light()
    return s.im


def barnacle_brute():
    s = Skin(41)
    rock = m_skin('#3E4A52', '#2C353C', '#56636B', '#1E252A')
    shell = m_plates('#B5502E', '#6E2A14', '#E8835A', rows=3)
    s.fill('body', rock)
    s.fill('arm', rock)
    s.fill('leg', rock)
    # crab-shell pauldrons and a chest plate
    s.fill('arm', shell, v0=0, v1=3)
    s.fill('arm', shell, faces=('top',))
    for v in range(1, 6):
        for u in range(1, 7):
            if abs(u - 3.5) + v * 0.5 < 4:
                c = '#E8835A' if v == 1 else ('#6E2A14' if v == 5 or u in (1, 6) else '#B5502E')
                s.set('body', 'front', u, v, c)
    # rope-wrapped forearms
    for v in range(6, 10):
        s.around('arm', v, lambda k, f, u, v=v: '#C9A66B' if (k + v) % 3 == 0 else ('#8A6A3E' if (k + v) % 3 == 1 else None))
    # loincloth of kelp
    s.around('body', 10, lambda k, f, u: '#2A6420' if k % 2 else '#357A28')
    s.around('body', 11, lambda k, f, u: '#1D4A17' if k % 3 else None)
    s.around('leg', 0, lambda k, f, u: '#2A6420' if k % 2 == 0 else None)
    s.around('leg', 11, lambda k, f, u: '#1E252A')
    s.barnacles('body', 14, faces=SIDES + ('top',))
    s.barnacles('arm', 6, faces=SIDES, v0=3)
    s.barnacles('leg', 6, faces=SIDES)
    s.light(rim=0.78)
    return s.im


def reef_knight():
    s = Skin(53)
    coral = m_coral('#C9506B', '#A8405A', '#E0687F', '#F59AAD')
    under = m_fabric('#1F4E57', '#163A41', '#2A6670', fold=2)
    foam, foam_d = '#6FE0C8', '#2E9C86'
    s.fill('body', coral)
    s.fill('arm', under)
    s.fill('leg', under)
    # breastplate: a bright ridge down the middle, darker flanks, dark lower edge
    for face in ('front', 'back'):
        for v in range(0, 7):
            s.set('body', face, 3, v, '#F08FA4')
            s.set('body', face, 4, v, '#E0687F')
            s.set('body', face, 0, v, '#8E2E47')
            s.set('body', face, 7, v, '#8E2E47')
        for u in range(8):
            s.set('body', face, u, 7, '#6E2238')
    # segmented belly plates
    s.around('body', 8, lambda k, f, u: '#E0687F')
    s.around('body', 9, lambda k, f, u: '#8E2E47')
    s.around('body', 10, lambda k, f, u: foam if k % 2 else foam_d)
    s.around('body', 11, lambda k, f, u: '#1F4E57')
    # chest emblem: a gold scallop shell
    shell = ['.gg.', 'gGGg', 'gGgG', '.gg.']
    for j, row in enumerate(shell):
        for i, ch in enumerate(row):
            if ch != '.':
                s.set('body', 'front', 2 + i, 2 + j, '#FFE29A' if ch == 'G' else '#C08A2E')
    # knobby pauldrons with a foam rim, coral vambraces, dark gauntlets
    s.fill('arm', m_coral('#E25D77', '#A8405A', '#FF9DB0', '#FFE3EA'), v0=0, v1=3)
    s.fill('arm', m_coral('#E25D77', '#A8405A', '#FF9DB0', '#FFE3EA'), faces=('top',))
    s.around('arm', 3, lambda k, f, u: foam)
    s.fill('arm', coral, v0=6, v1=9)
    s.around('arm', 6, lambda k, f, u: '#F08FA4')
    s.around('arm', 9, lambda k, f, u: foam_d)
    s.fill('arm', m_noise('#5E1E32', '#7A2840'), v0=10)
    s.fill('arm', m_noise('#5E1E32'), faces=('bottom',))
    # greaves with a bright knee cop and dark sabatons
    s.fill('leg', coral, v0=3, v1=9)
    s.around('leg', 3, lambda k, f, u: '#F08FA4')
    s.around('leg', 5, lambda k, f, u: '#FFC2CF' if f == 'front' else '#E0687F')
    s.around('leg', 6, lambda k, f, u: '#8E2E47')
    s.fill('leg', m_noise('#5E1E32', '#7A2840'), v0=10)
    s.fill('leg', m_noise('#5E1E32'), faces=('bottom',))
    s.around('leg', 10, lambda k, f, u: foam_d if f == 'front' else None)
    s.light()
    return s.im


def boarding_pirate():
    s = Skin(67)
    stripes = lambda u, v, f, fw, fh, r: ('#B3242B' if (v // 2) % 2 == 0 else '#EFE6D6') if f in SIDES else '#B3242B'
    s.fill('body', stripes)
    s.fill('arm', stripes, v0=0, v1=8)
    s.fill('arm', stripes, faces=('top',))
    s.fill('arm', m_skin('#5E8F6A', '#4A7556', '#76A884', '#3A5E46'), v0=9)
    s.fill('arm', m_noise('#3A5E46'), faces=('bottom',))
    # open black vest
    vest = m_fabric('#1C1C1C', '#111111', '#2A2A2A')
    for face in ('back', 'left', 'right'):
        s.fill('body', vest, faces=(face,), v0=0, v1=9)
    for v in range(0, 10):
        for u in (0, 1, 6, 7):
            s.set('body', 'front', u, v, '#1C1C1C' if u in (0, 7) else '#2A2A2A')
    s.fill('body', vest, faces=('top',))
    # belt with a brass buckle
    s.around('body', 10, lambda k, f, u: '#3B2A1E')
    s.set('body', 'front', 3, 10, '#E0A93A')
    s.set('body', 'front', 4, 10, '#E0A93A')
    s.around('body', 11, lambda k, f, u: '#5A4030')
    # breeches and boots
    s.fill('leg', m_fabric('#5A4030', '#3B2A1E', '#6E5240'), v0=0, v1=6)
    s.fill('leg', m_noise('#141414', '#1C1C1C'), v0=7)
    s.fill('leg', m_noise('#141414'), faces=('bottom',))
    s.around('leg', 7, lambda k, f, u: '#3A3A3A')
    s.light()
    return s.im


def brinebeard():
    s = Skin(79)
    coat = m_fabric('#1F2A44', '#141C30', '#2C3A5C')
    gold, gold_d = '#E0A93A', '#9A6A12'
    s.fill('body', coat)
    s.fill('arm', coat)
    s.fill('arm', coat, faces=('top',))
    # white shirt and cravat showing at the collar, gold trim down the opening, two button rows
    for v in range(0, 4):
        for u in (3, 4):
            s.set('body', 'front', u, v, '#EFE9D6' if v < 3 else '#D8D0B8')
    for v in range(4, 12):
        s.set('body', 'front', 3, v, gold_d)
        s.set('body', 'front', 4, v, gold)
    for v in (4, 6, 8):
        s.set('body', 'front', 1, v, gold)
        s.set('body', 'front', 6, v, gold)
    # wide red sash with a gold buckle
    s.around('body', 9, lambda k, f, u: '#8E1F24')
    s.around('body', 10, lambda k, f, u: '#B3242B')
    for u in (3, 4):
        s.set('body', 'front', u, 9, gold)
        s.set('body', 'front', u, 10, gold_d)
    # epaulettes: gold tops with fringe
    s.fill('arm', lambda u, v, f, fw, fh, r: gold if (u + 1) % 2 else '#FFE29A', faces=('top',))
    s.around('arm', 0, lambda k, f, u: gold)
    s.around('arm', 1, lambda k, f, u: gold_d if k % 2 else None)
    # gold cuffs and drowned green hands
    s.around('arm', 8, lambda k, f, u: gold)
    s.around('arm', 9, lambda k, f, u: '#EFE9D6' if k % 2 else '#D8D0B8')
    s.fill('arm', m_skin('#4F7F6A', '#3B6252', '#669A82', '#2A4A3C'), v0=10)
    s.fill('arm', m_noise('#2A4A3C'), faces=('bottom',))
    # coat tails over the thighs, dark trousers, tall boots with gold buckles
    s.fill('leg', m_fabric('#262626', '#1A1A1A', '#333333'))
    s.fill('leg', coat, faces=('front', 'right', 'back'), v0=0, v1=4)
    s.around('leg', 4, lambda k, f, u: gold_d if f in ('front', 'right', 'back') else None)
    s.fill('leg', m_noise('#101010', '#181818', '#141414'), v0=6)
    s.fill('leg', m_noise('#101010'), faces=('bottom',))
    s.around('leg', 6, lambda k, f, u: '#2A2A2A')
    s.set('leg', 'front', 1, 8, gold)
    s.set('leg', 'front', 2, 8, gold)
    s.barnacles('body', 3, faces=('back', 'left'), v0=1, v1=8, shell='#C9C2A8')
    s.barnacles('leg', 2, faces=('back',), v0=6)
    s.light()
    return s.im


# ---------------------------------------------------------------- tier 3: the Abyss
def deep_lurker():
    """A lean ambush hunter from the trench: near-black scales, a pale ribbed belly, rows of glowing
    lure-spots down the flanks and a cyan seam down the spine."""
    s = Skin(101)
    scales = m_scales('#18213A', '#0C1120', '#26335A')
    hide = m_skin('#141B2E', '#0C111F', '#1F2A45', '#2C3A5E')
    glow, glow_d = '#5EF2E0', '#2AA79B'
    s.fill('body', scales)
    s.fill('arm', hide)
    s.fill('arm', scales, faces=('top',))
    s.fill('leg', scales)
    # pale ribbed belly
    for v in range(1, 11):
        for u in range(2, 6):
            s.set('body', 'front', u, v, '#3A4A6E' if v % 2 else '#2A3656')
    for v in range(1, 11, 2):
        s.set('body', 'front', 1, v, '#1F2A45')
        s.set('body', 'front', 6, v, '#1F2A45')
    # glowing lure-spots down both flanks and a seam down the spine
    for face in ('left', 'right'):
        for v in (1, 4, 7, 10):
            s.set('body', face, 1, v, glow)
            s.set('body', face, 2, v + 1 if v < 11 else v, glow_d)
    for v in range(0, 12):
        s.set('body', 'back', 3 if v % 4 < 2 else 4, v, glow_d if v % 3 else glow)
    # long forearms ending in pale hooked claws, glowing dots down the outer arm
    s.fill('arm', m_noise('#0A0E1A', '#101627'), v0=9)
    s.around('arm', 11, lambda k, f, u: '#BFD8E6' if k % 2 == 0 else '#0A0E1A')
    for v in (2, 5, 8):
        s.set('arm', 'right', 1, v, glow)
        s.set('arm', 'left', 2, v, glow)
    # finned shins: a dark ridge down the back of each leg, clawed toes
    for v in range(3, 10):
        s.set('leg', 'back', 1, v, '#0A0E1A')
        s.set('leg', 'back', 2, v, '#2C3A5E')
    s.around('leg', 11, lambda k, f, u: '#BFD8E6' if (f == 'front' and u % 2 == 0) else '#0A0E1A')
    s.set('leg', 'front', 1, 5, glow_d)
    s.set('leg', 'front', 2, 5, glow)
    s.light(rim=0.74)
    return s.im


def _siren(seed, skin, top, tail, fin, gold, mark=None, chains=False):
    """Sirens: bare shoulders, a shell-scale bodice, and the legs painted as one scaled fish tail
    that ends in a pale fin at the feet."""
    s = Skin(seed)
    sk = m_skin(*skin)
    s.fill('body', sk)
    s.fill('arm', sk)
    s.fill('arm', sk, faces=('top', 'bottom'))
    # shell-scale bodice from row 3 down; a pearl strand at the collar
    s.fill('body', m_scales(*top), v0=3, v1=7)
    s.around('body', 2, lambda k, f, u: '#F4F1FF' if (k % 2 == 0 and f in ('front', 'back')) else None)
    s.around('body', 7, lambda k, f, u: gold)
    # the tail starts at the hips
    s.fill('body', m_scales(*tail), v0=8)
    s.fill('body', m_scales(*tail), faces=('bottom',))
    s.fill('leg', m_scales(*tail))
    s.fill('leg', m_scales(*tail), faces=('top',))
    # the tail darkens toward the fin, then fans out pale at the feet
    for v in range(6, 10):
        s.around('leg', v, lambda k, f, u, v=v: mix(hexc(s.get('leg', f, u, v)), hexc(tail[1]), 0.25 + 0.08 * (v - 6)))
    s.around('leg', 10, lambda k, f, u: fin[1])
    s.around('leg', 11, lambda k, f, u: fin[0] if k % 2 else fin[1])
    s.fill('leg', m_noise(fin[0], fin[1]), faces=('bottom',))
    # fins on the forearms, gold bangles, webbed fingers
    for v in range(5, 9):
        for face in ('left', 'right'):
            s.set('arm', face, 1 if face == 'left' else 2, v, fin[1])
            s.set('arm', face, 2 if face == 'left' else 1, v, fin[0] if v % 2 else fin[1])
    s.around('arm', 9, lambda k, f, u: gold)
    s.around('arm', 11, lambda k, f, u: skin[1])
    if mark:   # a thrall carries the queen's glowing sigil on its chest
        for (u, v) in ((3, 4), (4, 4), (2, 5), (5, 5), (3, 6), (4, 6)):
            s.set('body', 'front', u, v, mark)
    if chains:
        s.around('arm', 10, lambda k, f, u: '#6F7584' if k % 2 else '#4A4E57')
        s.around('leg', 8, lambda k, f, u: '#6F7584' if k % 2 else '#4A4E57')
    s.light()
    return s.im


def siren():
    return _siren(113, ('#8FBFC9', '#79A3AD', '#AFD8DE', '#6E95A0'),
                  ('#8C4FB0', '#5E2E80', '#C98AE6'), ('#2E7F8C', '#1B5662', '#5FC1C9'),
                  ('#C9B8F0', '#9F8BD6'), '#F2C14E')


def siren_thrall():
    return _siren(127, ('#7A8C8F', '#5F6F72', '#94A6A8', '#4E5C5E'),
                  ('#4E3A5E', '#33243F', '#6E5482'), ('#3A5559', '#243A3D', '#577A7E'),
                  ('#8F86A8', '#6E6688'), '#8A7A55', mark='#C77DFF', chains=True)


def bellringer():
    """The drowned bell-ringer: a heavy hooded robe, a rope girdle hung with little bronze bells,
    a chain slung over one shoulder and iron manacles on pale drowned hands."""
    s = Skin(139)
    robe = m_fabric('#2B2433', '#1C1724', '#3A3145', fold=2)
    s.fill('body', robe)
    s.fill('arm', robe)
    s.fill('arm', robe, faces=('top',))
    s.fill('leg', robe)
    # chain from the left shoulder to the right hip, front and back
    for v in range(0, 9):
        u = int(v * 0.85)
        s.set('body', 'front', u, v, '#8A909C' if v % 2 else '#4A4E57')
        s.set('body', 'back', 7 - u, v, '#8A909C' if v % 2 else '#4A4E57')
    # rope girdle with bronze bells
    s.around('body', 8, lambda k, f, u: '#A8834B' if k % 2 else '#6E522B')
    for u, col in ((1, '#E0A93A'), (6, '#E0A93A')):
        s.set('body', 'front', u, 9, col)
        s.set('body', 'front', u, 10, '#9A6A12')
    for v in range(9, 12):
        s.set('body', 'front', 4, v, '#A8834B' if v % 2 else '#6E522B')
    # wide sleeves, then iron manacles and pale hands
    s.around('arm', 7, lambda k, f, u: '#1C1724')
    s.around('arm', 8, lambda k, f, u: '#4A4E57')
    s.around('arm', 9, lambda k, f, u: '#8A909C' if k % 3 == 0 else '#4A4E57')
    s.fill('arm', m_skin('#7FA59A', '#668A80', '#94BAAE', '#4E6E64'), v0=10)
    s.fill('arm', m_noise('#668A80'), faces=('bottom',))
    # the robe hangs to the ankles, ragged at the hem, bare dark feet below
    s.around('leg', 9, lambda k, f, u: '#1C1724' if k % 2 else None)
    s.fill('leg', m_noise('#1A1A1F', '#222228'), v0=10)
    s.fill('leg', m_noise('#141418'), faces=('bottom',))
    s.around('leg', 10, lambda k, f, u: '#2B2433' if k % 3 == 0 else None)
    s.barnacles('body', 4, faces=('back', 'right', 'top'), v0=0, v1=7, shell='#9C958A')
    s.barnacles('leg', 3, faces=('front', 'back'), v0=2, v1=8, shell='#9C958A')
    s.drips('arm', 2, '#3A3145', '#5EF2E0', faces=('front',), max_len=4)
    s.light()
    return s.im


def siren_queen():
    """The Siren Queen: a deep violet gown with a gold-laced corset and pearls, gauzy sleeves,
    and a shimmering teal-to-violet tail with a wide pale fin."""
    s = Skin(151)
    skin = m_skin('#A9C9D6', '#8FB0BE', '#C4E0EA', '#7E9CAA')
    gown = m_fabric('#3A1F5C', '#26133F', '#55307F', fold=2)
    gold, gold_d, pearl = '#F2C14E', '#9A6A12', '#F4F1FF'
    s.fill('body', skin, v0=0, v1=2)
    s.fill('body', skin, faces=('top',))
    s.fill('body', gown, v0=3)
    s.fill('body', gown, faces=('bottom',))
    # pearl collar with a violet drop, gold lacing down the corset
    s.around('body', 2, lambda k, f, u: pearl if k % 2 == 0 else '#D9D2F0')
    s.set('body', 'front', 3, 3, '#C77DFF')
    s.set('body', 'front', 4, 3, '#C77DFF')
    for v in range(4, 9):
        s.set('body', 'front', 3 if v % 2 else 4, v, gold)
        s.set('body', 'front', 4 if v % 2 else 3, v, gold_d)
        s.set('body', 'front', 1, v, '#26133F')
        s.set('body', 'front', 6, v, '#26133F')
    s.around('body', 9, lambda k, f, u: gold)
    s.around('body', 10, lambda k, f, u: '#55307F' if k % 2 else '#3A1F5C')
    # bare shoulders, gauzy sleeves from the elbow, gold bangles
    s.fill('arm', skin)
    s.fill('arm', skin, faces=('top', 'bottom'))
    s.fill('arm', m_noise('#7E5BAE', '#9A7AC8', '#6A4A98'), v0=5, v1=9)
    s.around('arm', 5, lambda k, f, u: gold_d)
    s.around('arm', 9, lambda k, f, u: gold)
    s.around('arm', 4, lambda k, f, u: pearl if k % 3 == 0 else None)
    # the tail: teal at the hips shading to violet, then a wide pale fin at the feet
    s.fill('leg', m_scales('#2E8C9A', '#1B5662', '#7FE3E8'), v0=0, v1=4)
    s.fill('leg', m_scales('#4E5FB0', '#2E3570', '#8FA0E8'), v0=5, v1=7)
    s.fill('leg', m_scales('#6A3E9A', '#3A1F5C', '#B080E0'), v0=8, v1=9)
    s.fill('leg', m_scales('#2E8C9A', '#1B5662', '#7FE3E8'), faces=('top',))
    s.around('leg', 10, lambda k, f, u: '#E6DDFF')
    s.around('leg', 11, lambda k, f, u: '#C9B8F0' if k % 2 else '#F4F1FF')
    s.fill('leg', m_noise('#C9B8F0', '#E6DDFF'), faces=('bottom',))
    s.around('leg', 4, lambda k, f, u: pearl if k % 4 == 0 else None)
    s.light(grad=0.18)
    return s.im


def storm_rider():
    """A drowned lancer of the storm: blue-black plate with gold edging, a glowing yellow bolt on the
    chest, a sea-cloak torn into strips down the back, and steel greaves crusted with barnacles."""
    s = Skin(171)
    plate = m_plates('#22335A', '#141F3A', '#3A5590', rows=3)
    cloth = m_fabric('#1A2746', '#111A30', '#2A3F6E', fold=2)
    gold, gold_d, bolt, bolt_d = '#F2C14E', '#9A6A12', '#FFE14D', '#FFB21F'
    s.fill('body', plate)
    s.fill('arm', plate)
    s.fill('arm', plate, faces=('top',))
    s.fill('leg', m_metal('#2A3550', '#18203A', '#5A6E9A'))
    # gold collar and belt
    s.around('body', 0, lambda k, f, u: gold if k % 2 else gold_d)
    s.around('body', 8, lambda k, f, u: gold_d if k % 3 else gold)
    # the lightning bolt sigil down the chest (it glows)
    for u, v in ((5, 1), (4, 2), (3, 3), (4, 4), (5, 4), (4, 5), (3, 6), (2, 7)):
        s.set('body', 'front', u, v, bolt)
    for u, v in ((5, 2), (4, 3), (3, 5), (2, 6)):
        s.set('body', 'front', u, v, bolt_d)
    # a torn sea-cloak down the back, ragged at the hem
    s.fill('body', cloth, faces=('back',), v0=1)
    for u in range(8):
        if u % 2:
            s.set('body', 'back', u, 11, '#0B111F')
    s.fill('leg', cloth, faces=('back',), v0=0, v1=4)
    # pauldrons with gold rims, gauntlets with sparks
    s.around('arm', 0, lambda k, f, u: gold)
    s.around('arm', 3, lambda k, f, u: gold_d)
    s.fill('arm', m_metal('#3A4A70', '#1E2A48', '#7A92C8'), v0=8)
    for v in (9, 10):
        s.set('arm', 'front', 1, v, '#BFE6FF')
    # greaves: gold knee caps, barnacles, dark boots
    s.around('leg', 5, lambda k, f, u: gold if f == 'front' else gold_d)
    s.fill('leg', m_noise('#0E1424', '#161E33'), v0=10)
    s.barnacles('leg', 4, faces=('front', 'left', 'right'), v0=6, v1=9, shell='#9CA7B8', dark='#2A3040', hi='#D6DCE6')
    s.barnacles('body', 3, faces=('right', 'top'), v0=0, v1=6, shell='#9CA7B8', dark='#2A3040', hi='#D6DCE6')
    s.drips('arm', 2, '#3A5590', '#7FE3E8', faces=('front',), max_len=4)
    s.light(rim=0.76)
    return s.im


def poseidon():
    """The sea god: sea-green skin, a white toga sash over one shoulder with a gold clasp, a gold belt,
    a fish-scale kilt that shimmers aqua, gold bracers and greaves, and sea-glass jewels that glow."""
    s = Skin(181)
    skin = m_noise('#6FA8A0', '#5A938C')
    toga = m_fabric('#EAF6F6', '#C8E2E4', '#FFFFFF', fold=2)
    scales = m_plates('#2FB8A8', '#1A6B8A', '#5FF2E0', rows=4)
    gold, gold_d, glass = '#F2C14E', '#9A6A12', '#5FF2E0'
    s.fill('body', skin)
    s.fill('arm', skin)
    s.fill('arm', skin, faces=('top',))
    s.fill('leg', skin)
    # a toga draped from the left shoulder down across the chest to the right hip
    for v in range(12):
        for u in range(8):
            if u >= 7 - v // 2 - 2 and u <= 7 - v // 2 + 2:
                s.set('body', 'front', u, v, toga(u, v, 'front', 8, 12, s.rnd))
    s.fill('body', toga, faces=('back',), v0=0, v1=8)
    s.fill('body', toga, faces=('top',))
    s.fill('body', toga, faces=('left',))
    # gold belt with a sea-glass buckle
    s.around('body', 8, lambda k, f, u: gold if k % 3 else gold_d)
    s.around('body', 9, lambda k, f, u: gold_d)
    for u in (3, 4):
        s.set('body', 'front', u, 8, glass)
        s.set('body', 'front', u, 9, glass)
    # gold shoulder clasp with a jewel
    s.set('body', 'front', 6, 0, gold)
    s.set('body', 'front', 7, 0, gold_d)
    s.set('body', 'front', 6, 1, glass)
    # a fish-scale kilt over the thighs and the lower torso
    s.fill('body', scales, faces=SIDES, v0=10)
    s.fill('leg', scales, faces=SIDES, v0=0, v1=5)
    s.around('leg', 5, lambda k, f, u: gold_d if k % 2 else gold)
    # gold bracers and greaves
    s.around('arm', 7, lambda k, f, u: gold)
    s.fill('arm', m_metal('#C08A2E', '#7A5410', '#FFE9A8'), faces=SIDES, v0=8, v1=11)
    s.around('arm', 11, lambda k, f, u: gold_d)
    s.set('arm', 'front', 1, 9, glass)
    s.fill('leg', m_metal('#C08A2E', '#7A5410', '#FFE9A8'), faces=SIDES, v0=8)
    s.fill('leg', m_noise('#7A5410', '#5A3A0E'), faces=('bottom',))
    s.around('leg', 8, lambda k, f, u: gold)
    s.set('leg', 'front', 1, 10, glass)
    s.drips('arm', 2, '#5A938C', '#BFF6EE', faces=('front',), max_len=3)
    s.light(rim=0.8)
    return s.im


def wave_warden():
    """v0.6 Wave Warden: deep-blue plate crusted with barnacles, a white foam mantle over the shoulders,
    a glowing sea-light rune down the chest and kelp hanging from the belt and greaves."""
    s = Skin(181)
    plate = m_plates('#0B2F5C', '#071E3D', '#1C5DA0', rows=3)
    s.fill('body', plate)
    s.fill('arm', plate)
    s.fill('arm', plate, faces=('top',))
    s.fill('leg', m_metal('#12447E', '#0B2F5C', '#5EA8E0'))
    foam, foam_d, sea, sea_d, kelp = '#F0FFFF', '#BFEFF8', '#5EF2E0', '#2FC8F0', '#2C6658'
    # foam mantle: shoulders and collar
    s.around('body', 0, lambda k, f, u: foam if (k + u) % 3 else foam_d)
    s.around('body', 1, lambda k, f, u: foam_d if k % 2 else foam)
    s.around('arm', 0, lambda k, f, u: foam)
    s.around('arm', 1, lambda k, f, u: foam_d if k % 2 else foam)
    # the rune: a wave glyph down the chest (it glows)
    for u, v in ((2, 3), (3, 2), (4, 2), (5, 3), (5, 4), (4, 5), (3, 5), (3, 6), (4, 7), (5, 7)):
        s.set('body', 'front', u, v, sea)
    for u, v in ((2, 4), (4, 3), (4, 6)):
        s.set('body', 'front', u, v, sea_d)
    # silver belt with kelp strands, kelp on the greaves
    s.around('body', 9, lambda k, f, u: '#AEB6C4' if k % 3 else '#6F7584')
    s.drips('body', 4, kelp, '#4C9A33', faces=('front', 'back'), max_len=3)
    s.drips('leg', 3, kelp, '#4C9A33', faces=('front', 'left', 'right'), max_len=5)
    s.barnacles('arm', 3, faces=('front', 'left', 'right'), v0=2, v1=7)
    s.barnacles('body', 3, faces=('back', 'right'), v0=2, v1=8)
    # gauntlets lit with sea-light, dark boots
    s.fill('arm', m_metal('#16508E', '#0B2F5C', '#7FD8F0'), v0=8)
    for v in (9, 10):
        s.set('arm', 'front', 1, v, sea)
    s.fill('leg', m_noise('#06142A', '#0B1E3A'), v0=10)
    s.light(rim=0.8)
    return s.im


def tide_sovereign():
    """v0.8 Tide Sovereign: white-gold plate over the Warden's build, a gold-trimmed royal mantle of foam and sea-glass,
    a glowing crowned-wave sigil on the chest and gold greaves with sea-glass studs."""
    s = Skin(191)
    plate = m_plates('#DCE8EE', '#AFC2CE', '#FFFFFF', rows=3)
    s.fill('body', plate)
    s.fill('arm', plate)
    s.fill('arm', plate, faces=('top',))
    s.fill('leg', m_metal('#C8D6E0', '#9AB0BE', '#FFFFFF'))
    gold, gold_d, glass, glass_d, foam = '#F2C14E', '#9A6A12', '#5FF2E0', '#2FB8A8', '#F0FFFF'
    # the royal mantle: foam over the shoulders with a gold hem
    s.around('body', 0, lambda k, f, u: foam if (k + u) % 3 else '#D8F8FF')
    s.around('body', 1, lambda k, f, u: gold if k % 2 else gold_d)
    s.around('arm', 0, lambda k, f, u: foam)
    s.around('arm', 1, lambda k, f, u: gold)
    # the sigil: a crown over a wave, in glowing sea-glass
    for u, v in ((2, 3), (4, 3), (6, 3), (2, 4), (3, 4), (4, 4), (5, 4), (6, 4)):
        s.set('body', 'front', min(u, 7), v, gold)
    for u, v in ((1, 6), (2, 5), (3, 6), (4, 7), (5, 6), (6, 5), (7, 6)):
        s.set('body', 'front', u, v, glass)
    for u, v in ((2, 6), (5, 7)):
        s.set('body', 'front', u, v, glass_d)
    # a gold belt with a sea-glass clasp, and a sea-glass sash down the back
    s.around('body', 9, lambda k, f, u: gold if k % 3 else gold_d)
    s.set('body', 'front', 3, 9, glass)
    s.set('body', 'front', 4, 9, glass)
    for v in range(2, 9):
        s.set('body', 'back', 3, v, glass_d)
        s.set('body', 'back', 4, v, glass)
    # gold gauntlets and greaves, each with a glowing stud
    s.fill('arm', m_metal('#C08A2E', '#7A5410', '#FFE9A8'), v0=8)
    s.set('arm', 'front', 1, 9, glass)
    s.set('arm', 'front', 2, 9, glass)
    s.fill('leg', m_metal('#C08A2E', '#7A5410', '#FFE9A8'), v0=7)
    s.around('leg', 7, lambda k, f, u: gold_d)
    s.set('leg', 'front', 1, 9, glass)
    s.fill('leg', m_noise('#3A2404', '#5A3A0E'), faces=('bottom',))
    s.drips('body', 3, '#BFEFF8', foam, faces=('back',), max_len=3)
    s.light(rim=0.9)
    return s.im


SKINS = {
    'sea_walker': sea_walker, 'ink_spitter': ink_spitter, 'drowned_diver': drowned_diver,
    'barnacle_brute': barnacle_brute, 'reef_knight': reef_knight, 'boarding_pirate': boarding_pirate,
    'brinebeard': brinebeard,
    'deep_lurker': deep_lurker, 'siren': siren, 'siren_thrall': siren_thrall, 'bellringer': bellringer,
    'siren_queen': siren_queen, 'storm_rider': storm_rider, 'poseidon': poseidon,
    'wave_warden': wave_warden, 'tide_sovereign': tide_sovereign,
}


def build_skins():
    return {name: fn() for name, fn in SKINS.items()}


# ---------------------------------------------------------------- preview (for checking the art, not shipped)
def preview(skin, head_quads=(), size=360, yaw=210, pitch=12, arms_forward=True, scale=None):
    """Render the skin on a humanoid (zombie pose) to an image."""
    import preview as P
    W, H = skin.size
    px = skin.load()
    quads = []

    def cuboid(fr, to, part, rot=None):
        # map our faces onto model directions (the model faces -z = front, like a mob facing north)
        mp = {'north': 'front', 'south': 'back', 'east': 'left', 'west': 'right', 'up': 'top', 'down': 'bottom'}
        for mface, sface in mp.items():
            fx, fy, fw, fh = face_rect(part, sface)
            cs = [P.rot_point(c, rot) for c in P.face_corners(fr, to, mface)]
            for j in range(fh):
                for i in range(fw):
                    ii = i
                    jj = j if sface != 'bottom' else fh - 1 - j
                    col = px[fx + ii, fy + jj]
                    if col[3] == 0:
                        continue
                    a, b = i / fw, (i + 1) / fw
                    c, d = j / fh, (j + 1) / fh
                    top = lambda t: P.lerp(cs[0], cs[1], t)
                    bot = lambda t: P.lerp(cs[3], cs[2], t)
                    pts = [P.lerp(top(a), bot(a), c), P.lerp(top(b), bot(b), c),
                           P.lerp(top(b), bot(b), d), P.lerp(top(a), bot(a), d)]
                    quads.append((pts, col, P.SHADE[mface]))

    k = 1.0  # armour inflation
    cuboid((4 - k, 12 - k, 6 - k), (12 + k, 24 + k, 10 + k), 'body')
    arm_rot = {'origin': [0, 22, 8], 'x': 90} if arms_forward else None
    if arm_rot:
        cuboid((0 - k, 12 - k, 6 - k), (4 + k, 24 + k, 10 + k), 'arm', dict(arm_rot, origin=[2, 22, 8]))
        cuboid((12 - k, 12 - k, 6 - k), (16 + k, 24 + k, 10 + k), 'arm', dict(arm_rot, origin=[14, 22, 8]))
    else:
        cuboid((0 - k, 12 - k, 6 - k), (4 + k, 24 + k, 10 + k), 'arm')
        cuboid((12 - k, 12 - k, 6 - k), (16 + k, 24 + k, 10 + k), 'arm')
    cuboid((4 - k, 0 - k, 6 - k), (8 + k, 12 + k, 10 + k), 'leg')
    cuboid((8 - k, 0 - k, 6 - k), (12 + k, 12 + k, 10 + k), 'leg')
    for q in head_quads:
        quads.append(q)
    return P.render({'elements': []}, Image.new('RGBA', (16, 16)), extra_quads=quads, yaw=yaw, pitch=pitch,
                    size=size, scale=scale or size / 44, center=(8, 16, 8))


def head_quads(model, atlas):
    """Quads of a head item model (BoxModel head: 1.6 model units per head pixel) placed on the preview head."""
    import preview as P
    S = atlas.size[0]
    ap = atlas.load()
    quads = []

    def tr(p):
        return (8 + (p[0] - 8) / 1.6, 28 + (p[1] - 8) / 1.6, 8 + (p[2] - 8) / 1.6)

    for el in model['elements']:
        rot = el.get('rotation')
        for face, fd in el['faces'].items():
            u0, v0, u1, v1 = [c * S / 16 for c in fd['uv']]
            cs = [tr(P.rot_point(c, rot)) for c in P.face_corners(el['from'], el['to'], face)]
            nu = max(1, int(round(abs(u1 - u0))))
            nv = max(1, int(round(abs(v1 - v0))))
            for j in range(nv):
                for i in range(nu):
                    col = ap[min(S - 1, int(u0) + i), min(S - 1, int(v0) + j)]
                    if col[3] == 0:
                        continue
                    a, b = i / nu, (i + 1) / nu
                    c, d = j / nv, (j + 1) / nv
                    top = lambda t: P.lerp(cs[0], cs[1], t)
                    bot = lambda t: P.lerp(cs[3], cs[2], t)
                    pts = [P.lerp(top(a), bot(a), c), P.lerp(top(b), bot(b), c),
                           P.lerp(top(b), bot(b), d), P.lerp(top(a), bot(a), d)]
                    quads.append((pts, col, P.SHADE[face]))
    return quads
