"""Tiny box-model builder: boxes with painted materials -> Minecraft model JSON + packed texture."""
import math
import random
from PIL import Image
from art import C

FACES = ['north', 'south', 'east', 'west', 'up', 'down']


def face_size(fr, to, face):
    dx, dy, dz = (abs(to[i] - fr[i]) for i in range(3))
    return {'north': (dx, dy), 'south': (dx, dy), 'east': (dz, dy), 'west': (dz, dy),
            'up': (dx, dz), 'down': (dx, dz)}[face]


# ---------------------------------------------------------------- materials (painters)
class Mat:
    """A painter: paint(w, h, face, rnd) -> Image."""
    def __init__(self, fn):
        self.fn = fn

    def paint(self, w, h, face, rnd):
        return self.fn(w, h, face, rnd)


def _img(w, h):
    return Image.new('RGBA', (max(1, w), max(1, h)), (0, 0, 0, 0))


def noise(cols, weights=None):
    cs = [C(c) if isinstance(c, str) else c for c in cols]

    def f(w, h, face, rnd):
        im = _img(w, h)
        px = im.load()
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                px[x, y] = rnd.choices(cs, weights)[0]
        return im
    return Mat(f)


def solid(col):
    c = C(col) if isinstance(col, str) else col

    def f(w, h, face, rnd):
        return Image.new('RGBA', (max(1, w), max(1, h)), c)
    return Mat(f)


def wood(dark, mid, light, line, plank=3):
    def f(w, h, face, rnd):
        im = _img(w, h)
        px = im.load()
        W, H = im.size
        vertical = face in ('up', 'down')
        for y in range(H):
            for x in range(W):
                k = (x if False else y) if not vertical else x
                if k % plank == plank - 1:
                    c = line
                else:
                    c = rnd.choices([dark, mid, light], [2, 5, 2])[0]
                px[x, y] = C(c)
        return im
    return Mat(f)


def metal(dark, mid, light, rivet=None):
    def f(w, h, face, rnd):
        im = _img(w, h)
        px = im.load()
        W, H = im.size
        for y in range(H):
            for x in range(W):
                c = light if y == 0 else (dark if y == H - 1 and H > 2 else mid)
                px[x, y] = C(c)
        if rivet and W >= 3:
            for x in (0, W - 1):
                if H >= 3:
                    px[x, H // 2] = C(rivet)
        return im
    return Mat(f)


def spots(base, spot, every=3, alt=None):
    def f(w, h, face, rnd):
        im = _img(w, h)
        px = im.load()
        W, H = im.size
        for y in range(H):
            for x in range(W):
                c = base[rnd.randrange(len(base))]
                if (x + 2 * y) % every == 0 and (y % 2 == 0) and rnd.random() < 0.8:
                    c = spot
                px[x, y] = C(c)
        return im
    return Mat(f)


def streaks(cols):
    """Vertical streaks (kelp, beard, seaweed)."""
    def f(w, h, face, rnd):
        im = _img(w, h)
        px = im.load()
        W, H = im.size
        colx = [rnd.randrange(len(cols)) for _ in range(W)]
        for y in range(H):
            for x in range(W):
                k = colx[x] if face not in ('up', 'down') else rnd.randrange(len(cols))
                if rnd.random() < 0.15:
                    k = min(len(cols) - 1, k + 1)
                px[x, y] = C(cols[k])
        return im
    return Mat(f)


def painted(rows, pal, fallback):
    """A fixed little picture for one face (falls back to another material if sizes differ)."""
    def f(w, h, face, rnd):
        if (len(rows[0]), len(rows)) == (w, h):
            im = _img(w, h)
            px = im.load()
            for y, r in enumerate(rows):
                for x, ch in enumerate(r):
                    px[x, y] = C(pal[ch]) if isinstance(pal[ch], str) else pal[ch]
            return im
        return fallback.paint(w, h, face, rnd)
    return Mat(f)


def ring_tex(size, thick, col, inner=None):
    """Circle outline (warning ring) on a square texture."""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    px = im.load()
    r = size / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + 0.5 - r, y + 0.5 - r)
            if r - thick <= d <= r - 0.5:
                px[x, y] = col
            elif inner and d < r - thick:
                px[x, y] = inner
    return im


# ---------------------------------------------------------------- model
class Box:
    def __init__(self, fr, to, mat, faces=None, rot=None, light=None, skip=()):
        self.fr, self.to, self.mat = list(fr), list(to), mat
        self.faces = faces or {}          # face -> Mat override
        self.rot = rot                     # (axis, angle, origin)
        self.light = light
        self.skip = set(skip)


class BoxModel:
    def __init__(self, name, boxes, scale=1.0, offset=(0, 0, 0), ppu=1, display=None, tex_size=64, seed=1,
                 ambientocclusion=False, gui_light=None):
        self.name, self.boxes, self.scale, self.offset, self.ppu = name, boxes, scale, offset, ppu
        self.display = display or {}
        self.tex_size = tex_size
        self.seed = seed
        self.ao = ambientocclusion
        self.gui_light = gui_light

    def to_model(self, x):
        return [round(self.offset[i] + x[i] * self.scale, 4) for i in range(3)]

    def build(self, texture_id):
        while True:
            try:
                return self._build(texture_id)
            except OverflowError:
                self.tex_size *= 2

    def _build(self, texture_id):
        rnd = random.Random(self.seed)
        S = self.tex_size
        atlas = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        cx, cy, rowh = 0, 0, 0
        elements = []
        for b in self.boxes:
            el = {'from': self.to_model(b.fr), 'to': self.to_model(b.to), 'faces': {}}
            for i in range(3):
                lo, hi = min(el['from'][i], el['to'][i]), max(el['from'][i], el['to'][i])
                el['from'][i], el['to'][i] = lo, hi
            for face in FACES:
                if face in b.skip:
                    continue
                fw, fh = face_size(b.fr, b.to, face)
                w = max(1, int(math.ceil(fw * self.ppu - 1e-6)))
                h = max(1, int(math.ceil(fh * self.ppu - 1e-6)))
                if cx + w > S:
                    cx, cy, rowh = 0, cy + rowh, 0
                if cy + h > S:
                    raise OverflowError(self.name)
                mat = b.faces.get(face, b.mat)
                img = mat.paint(w, h, face, rnd)
                atlas.alpha_composite(img.crop((0, 0, w, h)), (cx, cy))
                k = 16 / S
                el['faces'][face] = {'uv': [round(cx * k, 4), round(cy * k, 4), round((cx + w) * k, 4),
                                            round((cy + h) * k, 4)], 'texture': '#t'}
                cx += w
                rowh = max(rowh, h)
            if b.rot:
                axis, ang, origin = b.rot
                el['rotation'] = {'origin': self.to_model(origin), axis: ang}
            if b.light:
                el['light_emission'] = b.light
            elements.append(el)
        model = {'textures': {'t': texture_id, 'particle': texture_id}, 'elements': elements}
        if not self.ao:
            model['ambientocclusion'] = False
        if self.gui_light:
            model['gui_light'] = self.gui_light
        if self.display:
            model['display'] = self.display
        return model, atlas
