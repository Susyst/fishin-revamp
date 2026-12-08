"""v0.7.3 HD item art: 32x32 sprites painted from smooth primitives (domes, tubes, faceted plates),
lit from the top left and quantised onto hand-picked colour ramps, so curves stay fluid but every pixel
still reads as pixel art. Mood reference only (LunarVeil): rich hue-shifted ramps, coloured outlines,
glowing accents with a soft halo.

A sprite is a list of parts drawn in order (later parts on top). Each part has a signed height field
(>= 0 inside); the top-most part at a pixel decides its colour."""
import colorsys
import math
from PIL import Image

N = 32
SS = 4          # coverage samples per axis
LIGHT = (-0.55, -0.72, 0.6)
_ln = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _ln for c in LIGHT)


def hexc(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def ramp(*hexes):
    return [hexc(h) for h in hexes]


def _hls(c):
    return colorsys.rgb_to_hls(c[0] / 255, c[1] / 255, c[2] / 255)


def _rgb(h, l, s, a=255):
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return (round(r * 255), round(g * 255), round(b * 255), a)


def shift_ramp(base, n=7, dark=0.10, light=0.93, hue_dark=0.70, hue_light=0.14, sat=None):
    """A hue-shifted ramp around one colour: shadows lean toward violet-blue, lights toward warm gold."""
    h, l, s = _hls(hexc(base))
    s = s if sat is None else sat
    out = []
    for i in range(n):
        t = i / (n - 1)
        ll = dark + (light - dark) * t
        # pull the hue toward the shadow/light hue at the ends (shortest way round)
        tgt = hue_dark if t < 0.5 else hue_light
        k = abs(t - 0.5) * 2 * 0.22
        d = ((tgt - h + 0.5) % 1.0) - 0.5
        ss = s * (0.85 + 0.3 * (1 - abs(t - 0.55) * 1.6))
        out.append(_rgb(h + d * k, ll, min(1.0, ss)))
    return out


# ------------------------------------------------------------------ parts
class Part:
    emissive = False
    ramp = None
    bias = 0.0          # shifts this part's tones lighter (+) or darker (-)

    def height(self, x, y):
        raise NotImplementedError


class Dome(Part):
    """An ellipse that bulges toward the viewer (hz = how round)."""

    def __init__(self, cx, cy, rx, ry, rmp, ang=0.0, hz=1.0, **kw):
        self.cx, self.cy, self.rx, self.ry, self.ramp, self.hz = cx, cy, rx, ry, rmp, hz
        self.ca, self.sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        self.__dict__.update(kw)

    def height(self, x, y):
        dx, dy = x - self.cx, y - self.cy
        u = (dx * self.ca + dy * self.sa) / self.rx
        v = (-dx * self.sa + dy * self.ca) / self.ry
        d = 1 - u * u - v * v
        return math.sqrt(d) * self.hz if d >= 0 else d


def _bez(p0, p1, p2, t):
    a = (1 - t) ** 2
    b = 2 * (1 - t) * t
    c = t * t
    return (a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1])


class Tube(Part):
    """A rounded stroke along points (or a quadratic bezier), radius r0 -> r1 along its length."""

    def __init__(self, pts, r0, r1=None, rmp=None, curve=False, steps=24, flat=1.0, **kw):
        if curve:
            p0, p1, p2 = pts
            pts = [_bez(p0, p1, p2, i / steps) for i in range(steps + 1)]
        self.pts = pts
        n = len(pts)
        r1 = r0 if r1 is None else r1
        self.rs = [r0 + (r1 - r0) * (i / max(1, n - 1)) for i in range(n)]
        self.ramp = rmp
        self.flat = flat
        self.__dict__.update(kw)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        m = max(r0, r1) + 1
        self.box = (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)

    def height(self, x, y):
        b = self.box
        if x < b[0] or x > b[2] or y < b[1] or y > b[3]:
            return -1.0
        best = -9.0
        for i in range(len(self.pts) - 1):
            (ax, ay), (bx, by) = self.pts[i], self.pts[i + 1]
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy or 1e-9
            t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / L2))
            px, py = ax + vx * t, ay + vy * t
            r = self.rs[i] + (self.rs[i + 1] - self.rs[i]) * t
            d = math.hypot(x - px, y - py) / r
            hh = 1 - d * d
            hh = math.sqrt(hh) * self.flat if hh >= 0 else hh
            if hh > best:
                best = hh
        return best


class Plate(Part):
    """A flat polygon with a bevelled rim (bevel in pixels): reads as metal plate, cloth or stone."""

    def __init__(self, poly, rmp, bevel=1.6, tilt=(0.0, 0.0), **kw):
        self.poly, self.ramp, self.bevel, self.tilt = poly, rmp, bevel, tilt
        self.__dict__.update(kw)
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        self.box = (min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1)

    def _inside(self, x, y):
        c = False
        p = self.poly
        j = len(p) - 1
        for i in range(len(p)):
            (xi, yi), (xj, yj) = p[i], p[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
                c = not c
            j = i
        return c

    def _edge(self, x, y):
        best = 1e9
        p = self.poly
        for i in range(len(p)):
            (ax, ay), (bx, by) = p[i], p[(i + 1) % len(p)]
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy or 1e-9
            t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / L2))
            best = min(best, math.hypot(x - ax - vx * t, y - ay - vy * t))
        return best

    def height(self, x, y):
        b = self.box
        if x < b[0] or x > b[2] or y < b[1] or y > b[3]:
            return -1.0
        d = self._edge(x, y)
        if not self._inside(x, y):
            return -d
        e = min(1.0, d / self.bevel)
        return 0.55 * math.sin(e * math.pi / 2) + 0.45 + self.tilt[0] * (x - 16) / 16 + self.tilt[1] * (y - 16) / 16


class Gem(Dome):
    """A cut gem: a dome quantised into facets, with a sharp glint."""

    def __init__(self, cx, cy, r, rmp, facets=6, **kw):
        super().__init__(cx, cy, r, r, rmp, **kw)
        self.facets = facets

    def height(self, x, y):
        hh = super().height(x, y)
        if hh < 0:
            return hh
        a = math.atan2(y - self.cy, x - self.cx)
        k = (a / (2 * math.pi) * self.facets) % 1.0
        return hh * (0.82 + 0.18 * abs(k - 0.5) * 2) + (0.25 if hh > 0.8 else 0)


# ------------------------------------------------------------------ rendering
def _top(parts, x, y):
    for p in reversed(parts):
        hh = p.height(x, y)
        if hh >= 0:
            return p, hh
    return None, -1


# v0.8.2: K = 2 draws every 32-unit design as a crisp 16x16 sprite (vanilla scale, Furfsky-like)
K = 2
R = N // K


def render(parts, glow_halo=False, outline=True):
    im = Image.new('RGBA', (R, R), (0, 0, 0, 0))
    px = im.load()
    owner = [[None] * R for _ in range(R)]
    for y in range(R):
        for x in range(R):
            cov = 0
            counts = {}
            for i in range(SS):
                for j in range(SS):
                    q = _top(parts, (x + (i + 0.5) / SS) * K, (y + (j + 0.5) / SS) * K)[0]
                    if q is not None:
                        cov += 1
                        counts[id(q)] = (counts.get(id(q), (0, q))[0] + 1, q)
            # thin parts (lines, prongs) must survive at 16x16: a third of the pixel is enough
            if cov * 3 < SS * SS:
                continue
            cx, cy = (x + 0.5) * K, (y + 0.5) * K
            p, h0 = _top(parts, cx, cy)
            if p is None:
                # the centre fell outside: the part that covers most of the pixel
                p = max(counts.values(), key=lambda v: v[0])[1]
            owner[y][x] = p
            rmp = p.ramp
            if p.emissive:
                h = max(0.0, p.height(cx, cy))
                idx = len(rmp) - 3 + min(2, int(h * 3))
                px[x, y] = rmp[max(0, min(len(rmp) - 1, idx))]
                continue
            e = 0.3 * K
            hx1, hx0 = max(p.height(cx + e, cy), 0), max(p.height(cx - e, cy), 0)
            hy1, hy0 = max(p.height(cx, cy + e), 0), max(p.height(cx, cy - e), 0)
            nx, ny, nz = -(hx1 - hx0) / (2 * e) * 2.2, -(hy1 - hy0) / (2 * e) * 2.2, 1.0
            nn = math.sqrt(nx * nx + ny * ny + nz * nz)
            it = max(0.0, (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / nn)
            it = 0.18 + 0.82 * it + p.bias
            # specular glint
            spec = it > 0.97
            n = len(rmp)
            idx = n - 1 if spec else max(1, min(n - 2, int(it * (n - 1) + 0.15)))
            px[x, y] = rmp[idx]
    if outline:
        _outline(im, owner)
    if glow_halo:
        _halo(im, owner)
    return im


def _outline(im, owner):
    """Coloured outline: the darkest tone of the part it wraps. Where two parts meet, the lower one
    gets a darker seam so shapes stay readable."""
    N = im.size[0]
    px = im.load()
    src = im.copy().load()
    add = {}
    for y in range(N):
        for x in range(N):
            if owner[y][x] is not None:
                p = owner[y][x]
                # seams between different parts (draw on the part underneath)
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < N and 0 <= yy < N and owner[yy][xx] is not None and owner[yy][xx] is not p:
                        q = owner[yy][xx]
                        if not p.emissive and getattr(p, 'z', 0) < getattr(q, 'z', 0) + 1 and _rank(p, owner) < _rank(q, owner):
                            px[x, y] = p.ramp[1]
                continue
            near = None
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < N and 0 <= yy < N and owner[yy][xx] is not None:
                    near = owner[yy][xx]
                    break
            if near is not None and not near.emissive:
                add[(x, y)] = near.ramp[0]
    for (x, y), c in add.items():
        px[x, y] = c
        owner[y][x] = 'outline'


_ORDER = {}


def _rank(p, owner):
    return _ORDER.get(id(p), 0)


def _halo(im, owner):
    """Emissive parts bleed a soft glow into the empty pixels around them."""
    N = im.size[0]
    px = im.load()
    for y in range(N):
        for x in range(N):
            if px[x, y][3] != 0:
                continue
            best = 0
            col = None
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < N and 0 <= yy < N:
                        o = owner[yy][xx]
                        if o is not None and o != 'outline' and o.emissive:
                            w = 3 - max(abs(dx), abs(dy))
                            if w > best:
                                best, col = w, o.ramp[-2]
            if col:
                px[x, y] = (col[0], col[1], col[2], 46 * best)


def sprite(parts, **kw):
    for i, p in enumerate(parts):
        _ORDER[id(p)] = i
    return render(parts, **kw)


def sparkle(im, x, y, col=(255, 255, 255, 255), big=False):
    N = im.size[0]
    x, y, big = int(x * N / 32), int(y * N / 32), False
    px = im.load()
    pts = [(x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
    if big:
        pts += [(x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)]
    for i, (a, b) in enumerate(pts):
        if 0 <= a < N and 0 <= b < N:
            c = col if i == 0 else (col[0], col[1], col[2], 170 if px[a, b][3] == 0 else 255)
            if px[a, b][3] == 0 or i == 0:
                px[a, b] = c
    return im
