"""v0.8 Mythic Sea arenas: each is drawn as voxels around (0, 0) and turned into as few fill commands as fit.

y here is relative to the arena's standing level (y 63 in the Mythic Sea): the sea's top water block is
y -1 and its sand floor is y -23.
"""
import math

WATER_TOP = -1
SEABED = -23


def _h(*v):
    """Stable pseudo-random 0..1 from integers."""
    x = 0
    for k in v:
        x = (x * 1103515245 + 12345 + k * 2654435761) & 0xFFFFFFFF
    x ^= x >> 13
    x = (x * 1274126177) & 0xFFFFFFFF
    return (x & 0xFFFF) / 65535.0


def smooth_noise(a, k, seed):
    """1D value noise around a circle: a in radians, k cells per turn."""
    f = a / (2 * math.pi) * k
    i = math.floor(f)
    t = f - i
    t = t * t * (3 - 2 * t)
    return _h(seed, i % k) * (1 - t) + _h(seed, (i + 1) % k) * t


class Vox:
    def __init__(self):
        self.cols = {}          # (x, z) -> {y: block}

    def set(self, x, y, z, block):
        self.cols.setdefault((x, z), {})[y] = block

    def column(self, x, z, y0, y1, block):
        for y in range(y0, y1 + 1):
            self.set(x, y, z, block)

    extra = None

    def fills(self):
        return (self.extra.fills() if self.extra else []) + self._fills()

    def _fills(self):
        """Columns -> vertical runs -> merged along x (same z, same runs, adjacent) -> fill commands."""
        runs = {}
        for (x, z), ys in self.cols.items():
            r = []
            for y in sorted(ys):
                b = ys[y]
                if r and r[-1][1] == y - 1 and r[-1][2] == b:
                    r[-1][1] = y
                else:
                    r.append([y, y, b])
            runs[(x, z)] = tuple(tuple(v) for v in r)
        out = []
        done = set()
        for (x, z) in sorted(runs, key=lambda p: (p[1], p[0])):
            if (x, z) in done:
                continue
            r = runs[(x, z)]
            x2 = x
            while (x2 + 1, z) in runs and (x2 + 1, z) not in done and runs[(x2 + 1, z)] == r:
                x2 += 1
            # grow along z while every column of the strip matches
            z2 = z
            while all((xx, z2 + 1) in runs and (xx, z2 + 1) not in done and runs[(xx, z2 + 1)] == r
                      for xx in range(x, x2 + 1)):
                z2 += 1
            for xx in range(x, x2 + 1):
                for zz in range(z, z2 + 1):
                    done.add((xx, zz))
            for y0, y1, b in r:
                out.append(f'fill ~{x} ~{y0} ~{z} ~{x2} ~{y1} ~{z2} {b}')
        return [c.replace('~0 ', '~ ').replace('~0\n', '~') for c in out]


def disk(v, cx, cz, r, top, layers, rough=0.0, seed=0):
    """A floe: radius r (+- rough), layers = blocks from the top down (callable(x, z) or name)."""
    R = int(r + rough) + 1
    for x in range(cx - R, cx + R + 1):
        for z in range(cz - R, cz + R + 1):
            a = math.atan2(z - cz, x - cx)
            rr = r + (smooth_noise(a, 9, seed) - 0.5) * 2 * rough
            if (x - cx) ** 2 + (z - cz) ** 2 > rr * rr:
                continue
            for i, b in enumerate(layers):
                blk = b(x, z) if callable(b) else b
                v.set(x, top - i, z, blk)


# ---------------------------------------------------------------- Hringorm: an icy fjord
FJORD_FLOES = [(round(21 * math.cos(math.radians(a))), round(21 * math.sin(math.radians(a)))) for a in range(0, 360, 60)]


def fjord():
    v = Vox()

    def snow_ice(x, z):
        n = _h(x, z, 7)
        return 'minecraft:packed_ice' if n < 0.22 else ('minecraft:snow_block' if n < 0.93 else 'minecraft:powder_snow')

    def snow_ice_safe(x, z):
        b = snow_ice(x, z)
        return 'minecraft:snow_block' if b == 'minecraft:powder_snow' else b
    # the central floe: snow over packed ice over blue ice
    disk(v, 0, 0, 8.5, WATER_TOP, [snow_ice_safe, 'minecraft:packed_ice', 'minecraft:blue_ice'], rough=0.9, seed=3)
    # three rune stones on it, each with a cold light set in its face
    for i, a in enumerate((90, 210, 330)):
        x, z = round(5.2 * math.cos(math.radians(a))), round(5.2 * math.sin(math.radians(a)))
        h = 3 + (i == 0)
        for y in range(0, h):
            v.set(x, y, z, 'minecraft:chiseled_deepslate' if y == h - 2 else 'minecraft:polished_deepslate')
        v.set(x, 1, z, 'minecraft:sea_lantern')
        v.set(x, h, z, 'minecraft:snow_block')
    # six floes around it to fight from
    for k, (x, z) in enumerate(FJORD_FLOES):
        disk(v, x, z, 3.6, WATER_TOP, [snow_ice_safe, 'minecraft:packed_ice'], rough=0.7, seed=10 + k)
    # the fjord walls: a ring of cliffs from the sea floor, snow on top, glacier ice in two places.
    # Heights come in 2x2 cells so neighbouring columns merge into fewer fills.
    base = Vox()
    for x in range(-45, 46):
        for z in range(-45, 46):
            r = math.hypot(x, z)
            if r < 35 or r > 44:
                continue
            base.column(x, z, SEABED + 1, WATER_TOP - 2, 'minecraft:deepslate')
            cx, cz = x - x % 2 + 1, z - z % 2 + 1
            rc = math.hypot(cx, cz)
            a = math.atan2(cz, cx)
            peak = 9 + 13 * smooth_noise(a, 14, 21) + 4 * smooth_noise(a, 41, 22)
            rise = max(0.0, min(1.0, (rc - 35) / 4.5))
            h = int(round(peak * rise * rise))
            h = h - h % 2
            if rc > 42.5:
                h = max(h, 2)
            if h <= -1:
                continue
            glacier = smooth_noise(a, 5, 23) > 0.72
            body = 'minecraft:packed_ice' if glacier else ('minecraft:stone' if _h(x // 4, z // 4, 24) < 0.7 else 'minecraft:andesite')
            v.column(x, z, WATER_TOP - 1, h - 1, body)
            v.set(x, h, z, 'minecraft:blue_ice' if glacier else 'minecraft:snow_block')
    v.extra = base
    return v


ARENAS = {'fjord': fjord}
# where players land (relative), facing north toward where the boss rises
SPAWN = {'fjord': (0.5, 0.0, 3.5)}
