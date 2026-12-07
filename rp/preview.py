"""Software preview of block/item models (textured quads, painter's algorithm)."""
import json
import math
import sys
from PIL import Image, ImageDraw

SHADE = {'up': 1.0, 'down': 0.5, 'north': 0.8, 'south': 0.8, 'east': 0.6, 'west': 0.6}


def rot_point(p, rot):
    if not rot:
        return p
    o = rot['origin']
    x, y, z = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    for axis in ('x', 'y', 'z'):
        if axis in rot:
            a = math.radians(rot[axis])
            c, s = math.cos(a), math.sin(a)
            if axis == 'x':
                y, z = y * c - z * s, y * s + z * c
            elif axis == 'y':
                x, z = x * c + z * s, -x * s + z * c
            else:
                x, y = x * c - y * s, x * s + y * c
    return (x + o[0], y + o[1], z + o[2])


def face_corners(fr, to, face):
    x1, y1, z1 = fr
    x2, y2, z2 = to
    # corners in texture order: (u0,v0) top-left, (u1,v0) top-right, (u1,v1) bottom-right, (u0,v1) bottom-left
    return {
        'north': [(x2, y2, z1), (x1, y2, z1), (x1, y1, z1), (x2, y1, z1)],
        'south': [(x1, y2, z2), (x2, y2, z2), (x2, y1, z2), (x1, y1, z2)],
        'west': [(x1, y2, z1), (x1, y2, z2), (x1, y1, z2), (x1, y1, z1)],
        'east': [(x2, y2, z2), (x2, y2, z1), (x2, y1, z1), (x2, y1, z2)],
        'up': [(x1, y2, z1), (x2, y2, z1), (x2, y2, z2), (x1, y2, z2)],
        'down': [(x1, y1, z2), (x2, y1, z2), (x2, y1, z1), (x1, y1, z1)],
    }[face]


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def render(model, tex, extra_quads=(), yaw=225, pitch=30, size=320, scale=None, center=(8, 8, 8)):
    W, H = tex.size
    tp = tex.load()
    quads = []
    cy_, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def proj(p):
        x, y, z = p[0] - center[0], p[1] - center[1], p[2] - center[2]
        x, z = x * cy_ + z * sy_, -x * sy_ + z * cy_
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    for el in model['elements']:
        rot = el.get('rotation')
        for face, fd in el['faces'].items():
            u0, v0, u1, v1 = [c * W / 16 for c in fd['uv']]
            cs = [rot_point(c, rot) for c in face_corners(el['from'], el['to'], face)]
            nu = max(1, int(round(abs(u1 - u0))))
            nv = max(1, int(round(abs(v1 - v0))))
            for j in range(nv):
                for i in range(nu):
                    tx = int(min(u0, u1) + i) if u1 >= u0 else int(u0 - 1 - i)
                    ty = int(min(v0, v1) + j) if v1 >= v0 else int(v0 - 1 - j)
                    col = tp[min(W - 1, max(0, tx)), min(H - 1, max(0, ty))]
                    if col[3] == 0:
                        continue
                    a, b = i / nu, (i + 1) / nu
                    c, d = j / nv, (j + 1) / nv
                    top = lambda t: lerp(cs[0], cs[1], t)
                    bot = lambda t: lerp(cs[3], cs[2], t)
                    pts = [lerp(top(a), bot(a), c), lerp(top(b), bot(b), c), lerp(top(b), bot(b), d), lerp(top(a), bot(a), d)]
                    quads.append((pts, col, SHADE[face] if not el.get('light_emission') else 1.0))
    for pts, col, sh in extra_quads:
        quads.append((pts, col, sh))
    pr = []
    for pts, col, sh in quads:
        pp = [proj(p) for p in pts]
        depth = sum(p[2] for p in pp) / 4
        pr.append((depth, pp, col, sh))
    pr.sort(key=lambda q: -q[0])
    img = Image.new('RGBA', (size, size), (58, 58, 70, 255))
    dr = ImageDraw.Draw(img)
    s = scale or size / 40
    for depth, pp, col, sh in pr:
        poly = [(size / 2 + p[0] * s, size / 2 - p[1] * s) for p in pp]
        c = (int(col[0] * sh), int(col[1] * sh), int(col[2] * sh), 255)
        dr.polygon(poly, fill=c, outline=c)
    return img


def head_proxy(skin=(70, 130, 60, 255)):
    """Zombie head (8 head-px cube) in model units for headgear previews, plus a body."""
    q = []
    lo, hi = 8 - 6.4, 8 + 6.4
    for face in ('north', 'south', 'east', 'west', 'up', 'down'):
        cs = face_corners((lo, lo, lo), (hi, hi, hi), face)
        q.append((cs, skin, SHADE[face]))
    # eyes
    for ex in (8 - 4.8, 8 + 1.6):
        cs = [(ex + 3.2, 8.0, lo - 0.01), (ex, 8.0, lo - 0.01), (ex, 6.4, lo - 0.01), (ex + 3.2, 6.4, lo - 0.01)]
        q.append((cs, (20, 30, 20, 255), 0.8))
    blo, bhi = (8 - 6.4, lo - 19.2, 8 - 3.2), (8 + 6.4, lo, 8 + 3.2)
    for face in ('north', 'south', 'east', 'west'):
        q.append((face_corners(blo, bhi, face), (40, 110, 130, 255), SHADE[face]))
    return q


if __name__ == '__main__':
    pass
