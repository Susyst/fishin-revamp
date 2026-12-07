"""Pixel-art helpers: hex colours, ASCII sprites, outlines, gradient-map recolours of vanilla art."""
import colorsys
from PIL import Image

import os as _os
_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
# vanilla textures (assets/minecraft/textures of the 26.3 client jar); see tools/fetch_vanilla.py
VTEX = _os.environ.get('IP_VTEX') or (_os.path.join(_ROOT, 'vendor', 'vtex') if _os.path.isdir(_os.path.join(_ROOT, 'vendor', 'vtex')) else '/tmp/vtex')


def C(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def ramp(*hexes):
    return [C(h) for h in hexes]


def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


def ascii_sprite(rows, pal, w=None, h=None, outline=None, outline_diag=False):
    """rows: strings; '.' or ' ' = transparent; other chars looked up in pal (hex or RGBA)."""
    h = h or len(rows)
    w = w or max(len(r) for r in rows)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in '. ':
                continue
            col = pal[ch]
            px[x, y] = C(col) if isinstance(col, str) else col
    if outline:
        im = add_outline(im, C(outline) if isinstance(outline, str) else outline, outline_diag)
    return im


def add_outline(im, col, diag=False):
    im = im.copy()
    src = im.load()
    w, h = im.size
    adds = []
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diag:
        nb += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            for dx, dy in nb:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 0 and src[nx, ny] != col:
                    adds.append((x, y))
                    break
    for x, y in adds:
        src[x, y] = col
    return im


def vanilla(path, size=16):
    im = Image.open(f'{VTEX}/{path}.png').convert('RGBA')
    if path.startswith('item/') or path.startswith('block/'):
        im = im.crop((0, 0, size, size))
    return im


def gmap(im, rmp, mask=None, gamma=1.0, keep=None):
    """Gradient-map opaque pixels onto ramp (dark->light) by normalised luminance.
    mask(p) -> bool limits which pixels change; keep = set of RGBA to leave alone."""
    im = im.copy()
    px = im.load()
    w, h = im.size
    pts = [(x, y) for y in range(h) for x in range(w) if px[x, y][3] and (mask is None or mask(px[x, y]))
           and not (keep and px[x, y][:3] in keep)]
    if not pts:
        return im
    ls = [lum(px[x, y]) for x, y in pts]
    lo, hi = min(ls), max(ls)
    for (x, y), L in zip(pts, ls):
        t = 0.0 if hi == lo else (L - lo) / (hi - lo)
        t = t ** gamma
        i = min(len(rmp) - 1, int(round(t * (len(rmp) - 1))))
        c = rmp[i]
        px[x, y] = (c[0], c[1], c[2], px[x, y][3])
    return im


def hue_mask(hmin, hmax, smin=0.15, vmin=0.0):
    def f(p):
        hh, s, v = colorsys.rgb_to_hsv(p[0] / 255, p[1] / 255, p[2] / 255)
        hh *= 360
        inside = hmin <= hh <= hmax if hmin <= hmax else (hh >= hmin or hh <= hmax)
        return inside and s >= smin and v >= vmin
    return f


def put(im, pts, col):
    """Set pixels; pts is a list of (x, y)."""
    px = im.load()
    c = C(col) if isinstance(col, str) else col
    for x, y in pts:
        px[x, y] = c
    return im


def overlay(base, top, at=(0, 0)):
    out = base.copy()
    out.alpha_composite(top, at)
    return out


def flip_h(im):
    return im.transpose(Image.FLIP_LEFT_RIGHT)


def solid(w, h, col):
    return Image.new('RGBA', (w, h), C(col) if isinstance(col, str) else col)


def sheet(images, path, scale=8, cols=8, bg=(58, 58, 70, 255)):
    """Contact sheet for review."""
    items = list(images.items())
    cw = max(im.size[0] for _, im in items) * scale + scale
    ch = max(im.size[1] for _, im in items) * scale + scale
    rows = (len(items) + cols - 1) // cols
    out = Image.new('RGBA', (cols * cw, rows * ch), bg)
    for i, (_, im) in enumerate(items):
        big = im.resize((im.size[0] * scale, im.size[1] * scale), Image.NEAREST)
        out.alpha_composite(big, ((i % cols) * cw, (i // cols) * ch))
    out.save(path)


# ---------------------------------------------------------------- procedural shaded shapes
import math


class Shape:
    """Ellipsoid blob: centre, radii (px), rotation (deg), height scale."""
    def __init__(self, cx, cy, rx, ry, ang=0.0, hz=1.0, tag=None):
        self.cx, self.cy, self.rx, self.ry, self.ang, self.hz, self.tag = cx, cy, rx, ry, ang, hz, tag
        a = math.radians(ang)
        self.ca, self.sa = math.cos(a), math.sin(a)

    def local(self, x, y):
        dx, dy = x - self.cx, y - self.cy
        u = (dx * self.ca + dy * self.sa) / self.rx
        v = (-dx * self.sa + dy * self.ca) / self.ry
        return u, v

    def height(self, x, y):
        u, v = self.local(x, y)
        d = u * u + v * v
        if d >= 1:
            return -1.0
        return self.hz * math.sqrt(1 - d) * min(self.rx, self.ry)


def shaded(w, h, shapes, rmp, light=(-0.55, -0.7, 0.55), ambient=0.1, spec=0.93, outline=None,
           band=None, ss=3):
    """Render union of shapes with lambert shading quantised to ramp. band(x, y, shape) -> intensity delta."""
    L = light
    n = math.sqrt(sum(c * c for c in L))
    L = tuple(c / n for c in L)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = im.load()

    def H(x, y):
        best, bs = -1.0, None
        for s in shapes:
            hh = s.height(x, y)
            if hh > best:
                best, bs = hh, s
        return best, bs

    for y in range(h):
        for x in range(w):
            # coverage by supersampling
            cov = 0
            for i in range(ss):
                for j in range(ss):
                    if H(x + (i + 0.5) / ss, y + (j + 0.5) / ss)[0] >= 0:
                        cov += 1
            if cov * 2 < ss * ss:
                continue
            cxp, cyp = x + 0.5, y + 0.5
            h0, s = H(cxp, cyp)
            if s is None:
                continue
            e = 0.35
            hx1 = max(H(cxp + e, cyp)[0], 0)
            hx0 = max(H(cxp - e, cyp)[0], 0)
            hy1 = max(H(cxp, cyp + e)[0], 0)
            hy0 = max(H(cxp, cyp - e)[0], 0)
            nx, ny, nz = -(hx1 - hx0) / (2 * e), -(hy1 - hy0) / (2 * e), 1.0
            nn = math.sqrt(nx * nx + ny * ny + nz * nz)
            nx, ny, nz = nx / nn, ny / nn, nz / nn
            it = max(0.0, nx * L[0] + ny * L[1] + nz * L[2])
            it = ambient + (1 - ambient) * it
            if band:
                it += band(cxp, cyp, s)
            it = max(0.0, min(1.0, it))
            if it >= spec:
                c = rmp[-1]
            else:
                i = min(len(rmp) - 2, int(it / spec * (len(rmp) - 1)))
                c = rmp[i]
            px[x, y] = c
    if outline:
        im = add_outline(im, C(outline) if isinstance(outline, str) else outline)
    return im
