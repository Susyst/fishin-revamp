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


# ---------------------------------------------------------------- Kerys: white sea cliffs and a drowned temple
CLIFF_ROCKS = [(round(20 * math.cos(math.radians(a))), round(20 * math.sin(math.radians(a)))) for a in range(30, 360, 72)]


def cliffs():
    v = Vox()

    def marble(x, z):
        n = _h(x, z, 31)
        return 'minecraft:calcite' if n < 0.55 else ('minecraft:diorite' if n < 0.85 else 'minecraft:smooth_quartz')
    # the temple floor: worn quartz tiles over sandstone, with a ring of broken columns
    disk(v, 0, 0, 8.5, WATER_TOP, [lambda x, z: 'minecraft:chiseled_quartz_block' if x == 0 and z == 0 else
                                   ('minecraft:quartz_bricks' if (x + z) % 2 == 0 else 'minecraft:smooth_quartz'),
                                   'minecraft:smooth_sandstone', 'minecraft:sandstone'], rough=0.4, seed=40)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        x, z = round(7 * math.cos(a)), round(7 * math.sin(a))
        h = 1 + int(_h(i, 41) * 5)
        for y in range(0, h):
            v.set(x, y, z, 'minecraft:quartz_pillar')
        if h >= 4:
            v.set(x, h, z, 'minecraft:chiseled_quartz_block')
    # rocks to fight from, each a little different
    for k, (x, z) in enumerate(CLIFF_ROCKS):
        disk(v, x, z, 3.4, WATER_TOP, [marble, 'minecraft:calcite', 'minecraft:stone'], rough=0.8, seed=50 + k)
        v.set(x, 0, z, 'minecraft:sea_lantern' if k % 2 else 'minecraft:calcite')
    # the cliffs: pale limestone walls, grass on top, a few waterfalls of glow lichen-green moss
    base = Vox()
    for x in range(-45, 46):
        for z in range(-45, 46):
            r = math.hypot(x, z)
            if r < 35 or r > 44:
                continue
            base.column(x, z, SEABED + 1, WATER_TOP - 2, 'minecraft:stone')
            cx, cz = x - x % 2 + 1, z - z % 2 + 1
            rc = math.hypot(cx, cz)
            a = math.atan2(cz, cx)
            peak = 12 + 14 * smooth_noise(a, 11, 42) + 5 * smooth_noise(a, 37, 43)
            rise = max(0.0, min(1.0, (rc - 35) / 3.5))
            h = int(round(peak * rise))
            h = h - h % 2
            if h <= -1:
                continue
            band = 'minecraft:calcite' if _h(x // 3, z // 3, 44) < 0.6 else 'minecraft:diorite'
            v.column(x, z, WATER_TOP - 1, h - 1, band)
            v.set(x, h, z, 'minecraft:moss_block' if smooth_noise(a, 7, 45) > 0.45 else 'minecraft:grass_block')
    v.extra = base
    return v


# ---------------------------------------------------------------- Timingila: rings of gold on a dark sea
def rings():
    v = Vox()
    # a lotus dais in the middle: gold over dark prismarine
    disk(v, 0, 0, 6.5, WATER_TOP, [lambda x, z: 'minecraft:gold_block' if math.hypot(x, z) < 2.2 else
                                   ('minecraft:cut_sandstone' if math.hypot(x, z) < 5 else 'minecraft:dark_prismarine'),
                                   'minecraft:dark_prismarine', 'minecraft:dark_prismarine'], seed=60)
    for i in range(8):
        a = math.radians(45 * i)
        x, z = round(5.6 * math.cos(a)), round(5.6 * math.sin(a))
        v.set(x, 0, z, 'minecraft:sea_lantern' if i % 2 else 'minecraft:gold_block')
    # two walkable rings, broken in places so the water shows through
    for R, gap_seed in ((14, 61), (24, 62)):
        for x in range(-R - 2, R + 3):
            for z in range(-R - 2, R + 3):
                d = math.hypot(x, z)
                if abs(d - R) > 1.1:
                    continue
                a = math.atan2(z, x)
                if smooth_noise(a, 12, gap_seed) < 0.18:
                    continue
                v.set(x, WATER_TOP, z, 'minecraft:gold_block' if abs(d - R) < 0.45 else 'minecraft:smooth_sandstone')
                v.set(x, WATER_TOP - 1, z, 'minecraft:dark_prismarine')
    # spokes of the wheel: narrow bridges from the dais to the inner ring
    for i in range(4):
        a = math.radians(45 + 90 * i)
        for k in range(6, 14):
            x, z = round(k * math.cos(a)), round(k * math.sin(a))
            v.set(x, WATER_TOP, z, 'minecraft:cut_sandstone')
    # the far shore: gilded dark cliffs with gold veins
    base = Vox()
    for x in range(-45, 46):
        for z in range(-45, 46):
            r = math.hypot(x, z)
            if r < 36 or r > 44:
                continue
            base.column(x, z, SEABED + 1, WATER_TOP - 2, 'minecraft:blackstone')
            cx, cz = x - x % 2 + 1, z - z % 2 + 1
            rc = math.hypot(cx, cz)
            a = math.atan2(cz, cx)
            peak = 8 + 10 * smooth_noise(a, 9, 63)
            rise = max(0.0, min(1.0, (rc - 36) / 4.0))
            h = int(round(peak * rise))
            h = h - h % 2
            if h <= -1:
                continue
            vein = _h(x, z, 64) < 0.06
            v.column(x, z, WATER_TOP - 1, h - 1, 'minecraft:gilded_blackstone' if vein else 'minecraft:polished_blackstone')
            v.set(x, h, z, 'minecraft:gold_block' if smooth_noise(a, 24, 65) > 0.8 else 'minecraft:polished_blackstone_bricks')
    v.extra = base
    return v


ARENAS = {'fjord': fjord, 'cliffs': cliffs, 'rings': rings}
# where players land (relative), facing north toward where the boss rises
SPAWN = {'fjord': (0.5, 0.0, 3.5), 'cliffs': (0.5, 0.0, 3.5), 'rings': (0.5, 0.0, 3.5)}
