"""v0.7.3 HD item sprites (32x32), painted with rp/hd.py. Anything drawn here replaces the 16x16 sprite of the
same name from items_art; the rest keep their old art until they get their turn."""
import math
from hd import ramp, shift_ramp, Dome, Tube, Plate, Gem, sprite, sparkle, N

H = {}

# ------------------------------------------------------------------ palettes (dark -> light, hue-shifted)
GOLD = ramp('#2B1606', '#5E3410', '#9A5F1C', '#D39A33', '#F4CC62', '#FFEDA6', '#FFFBE6')
WGOLD = ramp('#3A2A12', '#6E5426', '#A88A48', '#D8BE78', '#F2E0A8', '#FFF6D8', '#FFFFFF')
SILVER = ramp('#141826', '#2C3447', '#4F5B73', '#7F8CA6', '#B4C0D6', '#E2EAF5', '#FFFFFF')
IRON = ramp('#0E1018', '#22262F', '#3A404C', '#5A6270', '#848D9C', '#B6BECB', '#E6ECF4')
CORD = ramp('#1B1208', '#3A2612', '#62401E', '#8C6230', '#B88C4C', '#DDB878', '#F3DCAA')
LEATHER = ramp('#160B08', '#33180F', '#53291A', '#7A4128', '#A2603A', '#C98A58', '#EDBB8A')
DRIFT = ramp('#1E140C', '#3C2A1A', '#5E4630', '#86694A', '#AE9170', '#D3BC9B', '#EEE0C8')
LINE = ramp('#1C2A33', '#3A5260', '#6F8E9C', '#A9C6D2', '#D8ECF2', '#F4FCFF', '#FFFFFF')
SHELL = ramp('#3A1420', '#6E2A36', '#A8504E', '#D9876A', '#F2B78E', '#FFE0C2', '#FFF6EA')
PEARL = ramp('#2A2440', '#4D4573', '#7C74A8', '#AFA9D6', '#DCD8F5', '#F4F2FF', '#FFFFFF')
BLACKPEARL = ramp('#06040E', '#120C26', '#22184A', '#3A2C72', '#5E4EA6', '#9C8EDE', '#E6DEFF')
VIOLET = ramp('#14062A', '#2E0F5A', '#52208F', '#7E3CC8', '#B072F0', '#DDB4FF', '#F8EEFF')
ABYSS = ramp('#05030E', '#0F0A24', '#1C1442', '#2C2066', '#43348E', '#6A5CC0', '#A89CF0')
CYAN = ramp('#022A30', '#05505A', '#0A8A96', '#16C2CC', '#5CF0EE', '#BFFFFA', '#FFFFFF')
CORAL = ramp('#2E0712', '#5C1024', '#93203E', '#C8405E', '#EE6E86', '#FFAEBE', '#FFE6EC')
SEAGLASS = ramp('#062A2E', '#0E4F55', '#18808A', '#2DB4B8', '#6FE6DC', '#C2FFF4', '#FFFFFF')
SEAFOAM = ramp('#0C2420', '#18443C', '#286A5C', '#3E9480', '#68C2A6', '#A8E8CE', '#E6FFF4')
STORM = ramp('#080E22', '#121E44', '#1F3470', '#2F54A8', '#5288E0', '#9CC6FF', '#E6F2FF')
ZAP = ramp('#3A2A00', '#7A5A00', '#C49400', '#FFD13A', '#FFE98A', '#FFF8D0', '#FFFFFF')
KELP = ramp('#06180C', '#0E2E16', '#1A4A22', '#2C6E30', '#4C9640', '#86C25E', '#C8EE9C')
MOSS = ramp('#0E140A', '#1E2C12', '#33481C', '#4E6A28', '#729438', '#A2BE58', '#D6E8A0')
VENOM = ramp('#1E0418', '#420A36', '#72125A', '#A82884', '#DA54B0', '#FF9CDA', '#FFE2F6')
INK = ramp('#04020A', '#0C0618', '#1A0E30', '#2C1A4C', '#46306E', '#6E549C', '#A890D0')
AQUA = ramp('#03222A', '#08424E', '#12707C', '#22A2AC', '#52D2D2', '#A6F4EC', '#F0FFFC')
LURE = ramp('#1E2A02', '#3E5404', '#6E8E0A', '#A6CC1E', '#D8F25A', '#F6FFB0', '#FFFFFF')
NAVY = ramp('#04060E', '#0A1020', '#141E3A', '#1F2E58', '#30467E', '#4C68A8', '#7E9CD6')
SAND = ramp('#2A2010', '#4E3E22', '#7A6438', '#A88E58', '#CDB680', '#EADAAE', '#FFF6DE')
BONE = ramp('#26221C', '#4A4438', '#746C5A', '#A29884', '#C9C0AA', '#E8E2D2', '#FFFFFF')
MANTA = ramp('#04080E', '#0C1624', '#18283E', '#263E5C', '#3A5A80', '#6488AE', '#A4C4E2')


def chain(rmp, sag=19, top=3, r=0.8, lx=5, rx=27, beads=False):
    """Two strands from the top corners that meet over the pendant."""
    L = Tube([(lx, top), (lx + 4, sag - 6), (15.5, sag)], r, r, rmp, curve=True)
    R = Tube([(rx, top), (rx - 4, sag - 6), (16.5, sag)], r, r, rmp, curve=True)
    out = [L, R]
    if beads:
        for t in (0.25, 0.5, 0.75):
            for (a, b, c) in (((lx, top), (lx + 4, sag - 6), (15.5, sag)), ((rx, top), (rx - 4, sag - 6), (16.5, sag))):
                x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0]
                y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1]
                out.append(Dome(x, y, 1.3, 1.3, rmp, bias=0.05))
    return out


# ================================================================== necklaces
def necklaces():
    # Shell Necklace: a nautilus on a knotted cord: a pale shell with a coiled ridge and a dark mouth
    p = chain(CORD, 15)
    p.append(Dome(16.5, 23, 6.8, 6.2, SHELL, hz=0.8, bias=0.08))
    spiral = []
    for i in range(40):
        a = 4.4 - i * 0.16
        d = 6.0 * (1 - i / 46)
        spiral.append((16.5 + math.cos(a) * d, 23 + math.sin(a) * d * 0.9))
    p.append(Tube(spiral, 1.0, 0.5, ramp('#3A1420', '#6E2A36', '#8E3C40', '#B05A50', '#CC7A64', '#E89C80', '#F8C4A8')))
    p.append(Dome(11.5, 25.5, 2.2, 3.2, ramp('#1E0A10', '#341420', '#4E2030', '#6A3040', '#844450', '#9C5C60', '#B87878')))
    p.append(Dome(16, 15.5, 1.7, 1.4, CORD, bias=0.1))
    H['shell_necklace'] = sparkle(sprite(p), 20, 19)

    # Angler's Pendant: a glowing lure bulb on a gold hook
    p = chain(GOLD, 15, r=0.7)
    p.append(Tube([(16, 15), (16, 22), (19, 26)], 0.9, 0.7, GOLD, curve=True))
    p.append(Tube([(19, 26), (21.5, 24.5), (20.5, 21.5)], 0.7, 0.45, SILVER, curve=True))
    p.append(Dome(13, 24, 4.0, 4.0, LURE, emissive=True))
    p.append(Dome(13, 24, 1.4, 1.4, ramp(*['#FFFFFF'] * 7), emissive=True))
    H['angler_pendant'] = sparkle(sprite(p), 9, 19, big=False)

    # Siren's Pendant: a violet gem in a silver kite setting
    p = chain(SILVER, 15)
    p.append(Plate([(16, 13), (22.5, 20), (16, 31), (9.5, 20)], SILVER, bevel=1.3))
    p.append(Gem(16, 21, 4.0, VIOLET, facets=8))
    p.append(Dome(16, 20.5, 1.3, 1.3, VIOLET, emissive=True))
    H['siren_pendant'] = sparkle(sprite(p), 22, 16)

    # Pearl of the Abyss: a black pearl caged in dark silver, a cyan glint inside
    p = chain(IRON, 13)
    p.append(Dome(16, 22, 6.6, 6.6, BLACKPEARL))
    for a in (-60, 0, 60, 180):
        x = 16 + 6.6 * math.sin(math.radians(a))
        p.append(Tube([(16, 14.5), (x, 22), (16, 29)], 0.6, 0.6, IRON, curve=True))
    p.append(Dome(14, 20, 1.6, 1.6, CYAN, emissive=True))
    H['pearl_abyss'] = sparkle(sprite(p), 12, 18, (190, 255, 250, 255))

    # Venomfin Necklace: a ring of venom spines
    p = chain(CORD, 15)
    for k in range(9):
        a = math.radians(-90 + k * 40)
        x0, y0 = 16 + 3.5 * math.cos(a), 22 + 3.5 * math.sin(a)
        x1, y1 = 16 + 8.5 * math.cos(a), 22 + 8.5 * math.sin(a)
        p.append(Tube([(x0, y0), (x1, y1)], 1.3, 0.25, VENOM))
    p.append(Dome(16, 22, 4.2, 4.2, VENOM, bias=-0.05))
    p.append(Gem(16, 22, 2.2, VIOLET))
    H['venom_necklace'] = sprite(p)

    # Leviathan Pendant: a great teal scale in gold, on a storm-core chain
    p = chain(STORM, 12, beads=True)
    scale = [(16, 12), (24, 16), (23, 25), (16, 31), (9, 25), (8, 16)]
    p.append(Plate(scale, GOLD, bevel=1.0))
    p.append(Plate([(16, 14), (22, 17.5), (21, 24.5), (16, 29), (11, 24.5), (10, 17.5)], AQUA, bevel=2.4))
    p.append(Tube([(16, 15), (16, 27)], 0.6, 0.6, AQUA, bias=0.15))
    p.append(Dome(16, 15.5, 1.4, 1.4, ZAP, emissive=True))
    H['leviathan_pendant'] = sparkle(sprite(p), 22, 14)


# ================================================================== cloaks
def cloak(body_rmp, hem_rmp, clasp, folds=4, glow_hem=False, pattern=None):
    shape = [(9, 5), (23, 5), (26, 12), (28, 28), (22, 25), (19, 29), (16, 26), (13, 29), (10, 25), (4, 28), (6, 12)]
    p = [Plate(shape, body_rmp, bevel=3.2)]
    xs = [10, 14, 18, 22][:folds]
    for x0 in xs:
        p.append(Tube([(x0, 8), (x0 + 1.5, 16), (x0 - 0.5, 25)], 1.1, 0.7, body_rmp, curve=True, bias=0.08))
    if pattern:
        p += pattern
    hem = Tube([(4.5, 27.5), (10, 25), (13, 28.5), (16, 25.5), (19, 28.5), (22, 25), (27.5, 27.5)], 0.9, 0.9, hem_rmp,
               emissive=glow_hem)
    p.append(hem)
    p.append(Tube([(8, 6), (16, 9.5), (24, 6)], 1.4, 1.4, clasp[0], curve=True))
    p.append(Gem(16, 9.5, 2.0, clasp[1]))
    return p


def cloaks():
    H['kelp_cloak'] = sprite(cloak(KELP, KELP, (CORD, SEAGLASS)))
    scales = [Dome(x, y, 1.9, 1.5, CORAL, bias=0.12) for (x, y) in
              ((11, 14), (16, 14), (21, 14), (13.5, 18), (18.5, 18), (11, 22), (16, 22), (21, 22))]
    H['reef_cloak'] = sprite(cloak(CORAL, GOLD, (GOLD, SEAGLASS), folds=0, pattern=scales))
    runes = [Tube([(12, 13), (12, 19)], 0.5, 0.5, CYAN, emissive=True), Tube([(20, 13), (20, 19)], 0.5, 0.5, CYAN, emissive=True)]
    H['abyssal_cloak'] = sprite(cloak(ABYSS, CYAN, (IRON, CYAN), glow_hem=True, pattern=runes))
    lanterns = [Dome(x, 26.5, 1.4, 1.4, LURE, emissive=True) for x in (8, 16, 24)]
    H['gloom_cloak'] = sprite(cloak(INK, IRON, (IRON, LURE), pattern=lanterns))


# ================================================================== belts
def belt_band(rmp, sag=3.0):
    return [Tube([(3, 15), (16, 15 + sag), (29, 15)], 3.2, 3.2, rmp, curve=True, flat=0.7)]


def belts():
    # Rope Belt: a braided rope with a sailor's knot
    p = []
    for k in range(2):
        off = 1.4 if k else -1.4
        p.append(Tube([(3, 15 + off), (16, 18 + off), (29, 15 + off)], 1.7, 1.7, CORD, curve=True, bias=0.04 * k))
    p.append(Dome(16, 18, 3.4, 3.0, CORD, bias=0.1))
    p.append(Tube([(15, 20), (13, 25), (14, 28)], 1.2, 0.9, CORD, curve=True))
    p.append(Tube([(17, 20), (19, 25), (18.5, 28)], 1.2, 0.9, CORD, curve=True))
    H['rope_belt'] = sprite(p)

    # Anchor Belt: leather with an iron anchor buckle
    p = belt_band(LEATHER)
    p.append(Plate([(11, 11), (21, 11), (21, 23), (11, 23)], IRON, bevel=1.2))
    p.append(Tube([(16, 12.5), (16, 21)], 0.9, 0.9, SILVER))
    p.append(Tube([(12.5, 18), (16, 21.8), (19.5, 18)], 0.8, 0.8, SILVER, curve=True))
    p.append(Dome(16, 13, 1.2, 1.2, SILVER))
    H['anchor_belt'] = sprite(p)

    # Storm Belt: navy with a gold lightning buckle
    p = belt_band(NAVY)
    p.append(Plate([(10, 10), (22, 10), (22, 24), (10, 24)], GOLD, bevel=1.4))
    p.append(Plate([(12, 12), (20, 12), (20, 22), (12, 22)], STORM, bevel=1.0))
    p.append(Tube([(17.5, 12.5), (14.5, 17), (17.5, 17), (14.5, 21.5)], 0.8, 0.6, ZAP, emissive=True))
    H['storm_belt'] = sprite(p)

    # Mossback Belt: mossy shell plates
    p = belt_band(LEATHER)
    for x in (6, 11, 21, 26):
        p.append(Dome(x, 15.5 + (0.6 if x in (11, 21) else 0), 2.6, 2.3, MOSS, bias=0.05))
    p.append(Plate([(16, 9), (22, 13), (21, 21), (16, 24), (11, 21), (10, 13)], MOSS, bevel=2.0))
    p.append(Plate([(16, 12), (19, 14), (18.5, 19), (16, 21), (13.5, 19), (13, 14)], SAND, bevel=1.0))
    H['mossback_belt'] = sprite(p)


# ================================================================== bracelets
def ring_of(rmp, n, r=8.0, size=2.4, cx=16, cy=16, sq=0.55, bias_alt=0.06):
    out = []
    for k in range(n):
        a = math.radians(k * 360 / n + 90)
        out.append(Dome(cx + r * math.cos(a), cy + r * math.sin(a) * sq, size, size, rmp,
                        bias=bias_alt if k % 2 else 0.0))
    return out


def bracelets():
    # Coral Bracelet: coral beads with a sea-glass bead in front
    back = [d for d in ring_of(CORAL, 12) if d.cy < 16]
    front = [d for d in ring_of(CORAL, 12) if d.cy >= 16]
    p = back + front + [Gem(16, 20.4, 2.8, SEAGLASS)]
    H['coral_bracelet'] = sprite(p)

    # Ink Bracelet: a dark band with glossy ink drops
    p = [Tube([(16 + 9 * math.cos(math.radians(a)), 16 + 5 * math.sin(math.radians(a))) for a in range(0, 361, 15)],
              2.2, 2.2, INK)]
    for a in (60, 120, 90):
        x, y = 16 + 9 * math.cos(math.radians(a)), 16 + 5 * math.sin(math.radians(a))
        p.append(Dome(x, y + 2.6, 1.8, 2.6, VIOLET, bias=0.06))
    H['ink_bracelet'] = sparkle(sprite(p), 13, 22, (230, 200, 255, 255))

    # Mermaid's Comb: a gold comb with a pearl
    p = [Plate([(5, 10), (27, 10), (27, 16), (5, 16)], GOLD, bevel=1.4)]
    for x in range(6, 27, 3):
        p.append(Tube([(x + 0.5, 15), (x + 0.5, 26)], 0.9, 0.6, GOLD))
    p.append(Tube([(5, 10.5), (16, 6), (27, 10.5)], 1.3, 1.3, GOLD, curve=True))
    p.append(Dome(16, 9, 3.0, 3.0, PEARL))
    H['mermaid_comb'] = sparkle(sprite(p), 15, 7)

    # Manta Wing Bracelet: a silver band with a manta charm
    p = [Tube([(16 + 9 * math.cos(math.radians(a)), 13 + 4.5 * math.sin(math.radians(a))) for a in range(0, 361, 15)],
              1.2, 1.2, SILVER)]
    p.append(Plate([(16, 15), (27, 20), (20, 22), (16, 29), (12, 22), (5, 20)], MANTA, bevel=2.0))
    p.append(Tube([(16, 18), (16, 29.5)], 0.6, 0.3, MANTA, bias=0.15))
    p.append(Dome(13.5, 19.5, 0.8, 0.8, AQUA, emissive=True))
    p.append(Dome(18.5, 19.5, 0.8, 0.8, AQUA, emissive=True))
    H['manta_bracelet'] = sprite(p)


# ================================================================== rods
ROD = {   # blank, grip, accent, tip()
    'driftwood_rod': (DRIFT, CORD, SILVER),
    'coral_rod': (CORAL, LEATHER, GOLD),
    'abyssal_rod': (ABYSS, INK, CYAN),
    'stormcaller_rod': (NAVY, LEATHER, GOLD),
    'poseidon_rod': (WGOLD, AQUA, GOLD),
    'mythcaller_rod': (VIOLET, ABYSS, WGOLD),
}


def rod_parts(name, cast):
    blank, grip, acc = ROD[name]
    bend = (17.5, 13.5) if cast else (16, 15)
    tip = (27.5, 4.5)
    p = [Tube([(5, 28), bend, tip], 1.6, 0.7, blank, curve=True),
         Tube([(4, 29), (9, 24)], 2.0, 1.9, grip, flat=0.8),
         Dome(10, 22.4, 2.6, 2.6, acc),
         Dome(10, 22.4, 1.0, 1.0, SILVER if acc is not SILVER else GOLD, bias=0.1)]
    for t in (0.42, 0.66, 0.86):
        x = (1 - t) ** 2 * 5 + 2 * (1 - t) * t * bend[0] + t * t * tip[0]
        y = (1 - t) ** 2 * 28 + 2 * (1 - t) * t * bend[1] + t * t * tip[1]
        p.append(Dome(x + 0.7, y + 0.7, 0.85, 0.85, acc))
    # tier ornament at the tip
    if name == 'coral_rod':
        p += [Tube([(26.5, 5.5), (25, 2), (23.5, 1.5)], 0.7, 0.4, CORAL, curve=True, bias=0.1),
              Tube([(27.5, 4.5), (30, 2.5)], 0.6, 0.35, CORAL, bias=0.1)]
    elif name == 'abyssal_rod':
        p += [Dome(28, 4, 1.9, 1.9, CYAN, emissive=True)]
    elif name == 'stormcaller_rod':
        p += [Tube([(26, 6.5), (29, 3.5), (27, 3.5), (30, 0.8)], 0.7, 0.5, ZAP, emissive=True)]
    elif name == 'poseidon_rod':
        for dx, dy in ((-2.2, -0.6), (0, -2.4), (2.0, 0.4)):
            p.append(Tube([(27.5, 4.5), (27.5 + dx, 4.5 + dy)], 0.55, 0.35, GOLD))
        p.append(Gem(26.4, 5.6, 1.4, AQUA))
    elif name == 'mythcaller_rod':
        p += [Dome(28, 4, 2.0, 2.0, VIOLET, emissive=True), Tube([(24, 8), (31, 1)], 0.4, 0.4, WGOLD)]
    if not cast:
        p += [Tube([tip, (29.5, 12), (26.5, 21)], 0.4, 0.4, LINE, curve=True),
              Dome(26.3, 22.8, 1.7, 1.7, CORAL if name != 'coral_rod' else SEAFOAM),
              Tube([(24.8, 22.6), (27.8, 22.6)], 0.5, 0.5, BONE)]
    return p


def rods():
    for name in ROD:
        for cast in (False, True):
            H[name + ('_cast' if cast else '')] = sprite(rod_parts(name, cast))


# ================================================================== armour
ARMOUR_SETS = {   # main, trim, gem, glow?
    'shoreline': (SEAFOAM, SAND, SHELL, False),
    'reef': (CORAL, GOLD, SEAGLASS, False),
    'abyssal': (ABYSS, IRON, CYAN, True),
    'tempest': (NAVY, GOLD, ZAP, True),
    'poseidon': (WGOLD, AQUA, AQUA, False),
    'mythbound': (VIOLET, GOLD, AQUA, False),
}


def helmet(m, tr, gem, glow):
    p = [Plate([(6, 18), (7, 9), (11, 5), (21, 5), (25, 9), (26, 18), (26, 25), (21, 25), (21, 18), (11, 18), (11, 25), (6, 25)],
               m, bevel=2.6),
         Tube([(6.5, 17.5), (16, 15.5), (25.5, 17.5)], 1.2, 1.2, tr, curve=True),
         Tube([(16, 5.5), (16, 15)], 1.0, 1.0, tr),
         Gem(16, 11, 1.9, gem, emissive=glow)]
    return p


def chestplate(m, tr, gem, glow):
    body = [(7, 6), (12, 4), (16, 7), (20, 4), (25, 6), (29, 12), (26, 15), (24, 13), (24, 27), (16, 29), (8, 27), (8, 13), (6, 15), (3, 12)]
    p = [Plate(body, m, bevel=2.4),
         Plate([(12, 4), (16, 9), (20, 4), (20.5, 6.5), (16, 11.5), (11.5, 6.5)], tr, bevel=0.8),
         Tube([(10, 18), (16, 20), (22, 18)], 0.9, 0.9, tr, curve=True),
         Tube([(16, 12), (16, 27.5)], 0.7, 0.7, m, bias=0.12),
         Gem(16, 14.5, 2.2, gem, emissive=glow)]
    return p


def leggings(m, tr, gem, glow):
    p = [Plate([(7, 4), (25, 4), (26, 28), (19, 28), (17, 13), (15, 13), (13, 28), (6, 28)], m, bevel=2.2),
         Plate([(7, 4), (25, 4), (25, 8), (7, 8)], tr, bevel=0.9),
         Gem(16, 6, 1.6, gem, emissive=glow),
         Tube([(10, 14), (10, 26)], 0.6, 0.6, m, bias=0.12), Tube([(22, 14), (22, 26)], 0.6, 0.6, m, bias=0.12)]
    return p


def boots(m, tr, gem, glow):
    # a mirrored pair: shafts up, toes turned out
    L = [(7, 8), (14, 8), (14, 27), (2.5, 27), (2.5, 23), (7, 20.5)]
    R = [(32 - x, y) for x, y in L]
    p = [Plate(L, m, bevel=2.0), Plate(R, m, bevel=2.0),
         Tube([(3, 25.5), (13.5, 25.5)], 1.0, 1.0, tr), Tube([(18.5, 25.5), (29, 25.5)], 1.0, 1.0, tr),
         Tube([(7.5, 9.2), (13.5, 9.2)], 1.0, 1.0, tr), Tube([(18.5, 9.2), (24.5, 9.2)], 1.0, 1.0, tr),
         Gem(10.5, 15.5, 1.4, gem, emissive=glow), Gem(21.5, 15.5, 1.4, gem, emissive=glow)]
    return p


def armour():
    for s, (m, tr, gem, glow) in ARMOUR_SETS.items():
        for piece, fn in (('helmet', helmet), ('chestplate', chestplate), ('leggings', leggings), ('boots', boots)):
            H[f'{s}_{piece}'] = sprite(fn(m, tr, gem, glow))
    # Tidewalker Boots: sea-glass boots with foam wings
    p = boots(SEAGLASS, SILVER, AQUA, False)
    p += [Tube([(3, 12), (0.8, 8.5), (2.5, 6)], 0.9, 0.4, SEAFOAM, curve=True, bias=0.15),
          Tube([(27, 12), (31, 8.5), (29.5, 6)], 0.9, 0.4, SEAFOAM, curve=True, bias=0.15)]
    H['tidewalker_boots'] = sprite(p)
    # Crown of Poseidon: five white-gold points with sea-glass
    p = [Plate([(4, 26), (4, 14), (8, 19), (10, 8), (13, 17), (16, 4), (19, 17), (22, 8), (24, 19), (28, 14), (28, 26)],
               WGOLD, bevel=1.6),
         Tube([(4.5, 23), (28, 23)], 1.6, 1.6, GOLD)]
    for x, y in ((10, 9.5), (16, 5.5), (22, 9.5)):
        p.append(Gem(x, y, 1.6, AQUA))
    for x in (8, 13, 19, 24):
        p.append(Gem(x, 23, 1.3, SEAGLASS))
    H['crown_of_poseidon'] = sparkle(sprite(p), 16, 2)


# ================================================================== weapons
def diag(t, a=(4, 28), b=(28, 4)):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def trident(shaft, head, gem, prong_glow=False, barbs=True):
    p = [Tube([(3.5, 28.5), (21, 11)], 1.1, 1.0, shaft),
         Tube([(3, 29), (7.5, 24.5)], 1.6, 1.6, LEATHER, flat=0.8),
         Plate([(19, 9.5), (24, 8), (22.5, 13), (17.5, 14.5)], head, bevel=0.9)]
    for (dx, dy) in ((-6.2, -1.5), (0, 0), (1.5, 6.2)):
        x0, y0 = 21.5 + dx * 0.25, 11.5 + dy * 0.25
        p.append(Tube([(x0, y0), (x0 + 6.5 + dx * 0.3, y0 - 6.5 + dy * 0.3)], 1.0, 0.3, head, emissive=prong_glow))
    if barbs:
        p.append(Tube([(25.5, 2.8), (26.8, 4.8)], 0.5, 0.4, head))
    p.append(Gem(21, 11, 1.6, gem))
    return p


def weapons():
    # Kelp Whip: a braided kelp lash on a driftwood handle
    p = [Tube([(4, 28), (9, 23)], 1.7, 1.6, DRIFT, flat=0.8), Tube([(3.5, 28.5), (5.5, 26.5)], 1.9, 1.9, CORD),
         Tube([(9, 23), (22, 22), (26, 10)], 1.3, 0.5, KELP, curve=True),
         Tube([(26, 10), (24, 5), (28.5, 3)], 0.6, 0.3, KELP, curve=True, bias=0.1)]
    for t in (0.3, 0.55, 0.8):
        x = (1 - t) ** 2 * 9 + 2 * (1 - t) * t * 22 + t * t * 26
        y = (1 - t) ** 2 * 23 + 2 * (1 - t) * t * 22 + t * t * 10
        p.append(Dome(x + 1, y, 1.2, 0.8, KELP, bias=0.12, ang=40))
    H['kelp_whip'] = sprite(p)

    # Stormlash: a navy grip trailing a crackling chain of light
    p = [Tube([(4, 28), (9.5, 22.5)], 1.8, 1.7, NAVY, flat=0.8), Dome(10, 22, 2.2, 2.2, GOLD),
         Tube([(10, 22), (20, 22), (24, 13), (19, 9), (27, 4)], 0.8, 0.5, ZAP, emissive=True)]
    H['stormlash'] = sparkle(sprite(p), 27, 4)

    # Siren's Chord: a silver lyre on a handle, strung with violet light
    p = [Tube([(4, 28), (11, 21)], 1.7, 1.6, SILVER, flat=0.8),
         Tube([(11, 21), (9, 11), (15, 6)], 1.2, 0.8, SILVER, curve=True),
         Tube([(11, 21), (21, 23), (26, 17)], 1.2, 0.8, SILVER, curve=True),
         Tube([(15, 6), (26, 17)], 1.0, 1.0, SILVER),
         Tube([(12, 10), (22, 20)], 0.45, 0.45, VIOLET, emissive=True),
         Tube([(13.5, 15), (17.5, 19)], 0.45, 0.45, VIOLET, emissive=True),
         Gem(11, 21, 2.0, VIOLET)]
    H['siren_chord'] = sprite(p)

    # Brine Cannon: a brass hand cannon with a water tank
    p = [Tube([(6, 22), (24, 12)], 3.2, 2.7, GOLD, flat=0.8),
         Tube([(24, 12), (27.5, 10)], 3.4, 3.4, IRON, flat=0.7),
         Dome(13, 13, 3.4, 3.0, AQUA, emissive=False, bias=0.06),
         Tube([(9, 22), (6.5, 28)], 1.6, 1.4, LEATHER),
         Dome(28.2, 9.6, 1.6, 1.6, AQUA, emissive=True)]
    H['brine_cannon'] = sprite(p)

    # Abyssal Geyser: a dark coral horn cannon glowing cyan
    p = [Tube([(5, 25), (17, 17), (27, 8)], 2.2, 4.0, ABYSS, curve=True),
         Tube([(8, 23), (6, 29)], 1.5, 1.3, INK),
         Dome(27.2, 7.8, 2.6, 2.6, CYAN, emissive=True),
         Tube([(10, 21), (22, 13)], 0.5, 0.5, CYAN, emissive=True)]
    H['abyssal_geyser'] = sprite(p)

    # Coral Polespear: a long coral spear with a gold-bound head
    p = [Tube([diag(0.0), diag(0.72)], 1.0, 0.9, CORAL),
         Tube([diag(0.0), diag(0.12)], 1.5, 1.5, LEATHER, flat=0.8),
         Plate([diag(0.68), (24.8, 9.5), (29.5, 2.5), (22.5, 7.2)], CORAL, bevel=1.0, bias=0.1),
         Tube([(20.5, 11.5), (22.5, 9.5)], 1.4, 1.4, GOLD), Gem(21.5, 10.5, 1.2, SEAGLASS)]
    H['coral_polespear'] = sprite(p)

    # Undertow: a sea-glass polespear with a curling wave blade
    p = [Tube([diag(0.0), diag(0.7)], 1.0, 0.9, NAVY),
         Tube([diag(0.0), diag(0.12)], 1.5, 1.5, LEATHER, flat=0.8),
         Tube([(20, 12), (28, 9), (29, 2)], 1.8, 0.4, SEAGLASS, curve=True),
         Tube([(20, 12), (23, 4), (29, 2)], 1.2, 0.3, AQUA, curve=True, bias=0.1),
         Gem(20, 12, 1.6, AQUA, emissive=True)]
    H['undertow'] = sprite(p)

    H['driftwood_trident'] = sprite(trident(DRIFT, BONE, SEAFOAM))
    H['coral_trident'] = sprite(trident(CORAL, GOLD, SEAGLASS))
    H['squall_trident'] = sparkle(sprite(trident(NAVY, SILVER, ZAP, prong_glow=False)), 28, 3)
    H['poseidon_trident'] = sparkle(sprite(trident(WGOLD, GOLD, AQUA)), 29, 2, big=True)

    # Bubble Wand: a coral-pink wand with a big glassy bubble
    p = [Tube([(5, 27), (17, 15)], 1.0, 0.8, CORAL), Tube([(4.5, 27.5), (8, 24)], 1.4, 1.4, GOLD),
         Dome(21.5, 10.5, 6.2, 6.2, ramp('#0E2E44', '#1C5070', '#3A80A6', '#6AB4D6', '#A8E0F2', '#E2F8FF', '#FFFFFF'), hz=0.6),
         Dome(19.5, 8.5, 1.8, 1.4, ramp(*['#FFFFFF'] * 7), emissive=True),
         Dome(26, 4, 1.5, 1.5, AQUA, bias=0.15)]
    H['bubble_wand'] = sprite(p)

    # Anchor Mace: an iron anchor on a short haft
    def anchor(cx, cy, s, rmp):
        return [Tube([(cx, cy - 7 * s), (cx, cy + 6 * s)], 1.3 * s, 1.3 * s, rmp),
                Tube([(cx - 6 * s, cy + 1 * s), (cx, cy + 7 * s), (cx + 6 * s, cy + 1 * s)], 1.2 * s, 1.2 * s, rmp, curve=True),
                Tube([(cx - 3.5 * s, cy - 4 * s), (cx + 3.5 * s, cy - 4 * s)], 1.0 * s, 1.0 * s, rmp),
                Dome(cx, cy - 8.2 * s, 1.8 * s, 1.8 * s, rmp, bias=0.05),
                Tube([(cx - 6.5 * s, cy + 0.2 * s), (cx - 5.2 * s, cy - 1.6 * s)], 0.9 * s, 0.5 * s, rmp),
                Tube([(cx + 6.5 * s, cy + 0.2 * s), (cx + 5.2 * s, cy - 1.6 * s)], 0.9 * s, 0.5 * s, rmp)]
    p = [Tube([(4, 28), (12, 20)], 1.3, 1.2, DRIFT), Tube([(3.5, 28.5), (7, 25)], 1.6, 1.6, CORD)] + anchor(19, 12.5, 1.3, SILVER)
    p.append(Tube([(10, 6), (8, 11), (13, 14)], 0.5, 0.5, KELP, curve=True))
    H['anchor_mace'] = sprite(p)
    # Twin Tides: two white-gold anchors crossed
    p = anchor(10.5, 13.5, 1.1, WGOLD) + anchor(21.5, 18.5, 1.1, AQUA)
    H['twin_tides'] = sparkle(sprite(p), 26, 5)

    # retired weapons keep a picture for old copies
    p = [Tube([(4, 28), (9.5, 22.5)], 1.7, 1.6, GOLD, flat=0.8),
         Tube([(10, 22), (20, 21), (26, 10)], 0.7, 0.5, IRON, curve=True), Dome(26, 9, 3.2, 3.2, IRON)]
    H['brine_flail'] = sprite(p)
    p = [Tube([(4, 28), (9.5, 22.5)], 1.7, 1.6, LEATHER, flat=0.8), Tube([(10, 22), (21, 22), (26, 8)], 1.0, 0.5, CORAL, curve=True)]
    H['coral_lash'] = sprite(p)
    p = [Tube([(4, 28), (9.5, 22.5)], 1.7, 1.6, INK, flat=0.8), Tube([(10, 22), (21, 22), (26, 8)], 1.0, 0.5, VIOLET, curve=True),
         Dome(26, 8, 1.4, 1.4, CYAN, emissive=True)]
    H['ink_flay'] = sprite(p)


# ================================================================== materials and boss drops
def scale_plate(rmp, rim, cx=16, cy=16, w=10, h=12):
    out = [Plate([(cx, cy - h), (cx + w, cy - h * 0.45), (cx + w * 0.85, cy + h * 0.55), (cx, cy + h), (cx - w * 0.85, cy + h * 0.55),
                  (cx - w, cy - h * 0.45)], rim, bevel=1.0)]
    out.append(Plate([(cx, cy - h + 2), (cx + w - 2, cy - h * 0.45 + 0.8), (cx + w * 0.85 - 1.8, cy + h * 0.55 - 0.6),
                      (cx, cy + h - 2.2), (cx - w * 0.85 + 1.8, cy + h * 0.55 - 0.6), (cx - w + 2, cy - h * 0.45 + 0.8)], rmp, bevel=3.0))
    out.append(Tube([(cx, cy - h + 3), (cx, cy + h - 3)], 0.6, 0.6, rmp, bias=0.15))
    return out


def pearl_item(rmp, glyph_parts, claw=SILVER):
    p = [Dome(16, 16.5, 10, 10, rmp, hz=1.0)]
    p += glyph_parts
    for (x, y) in ((7, 8), (25, 8), (7, 25), (25, 25)):
        p.append(Tube([(x, y), (16 + (x - 16) * 0.72, 16.5 + (y - 16.5) * 0.72)], 1.4, 0.9, claw))
    return p


def materials():
    # Brinebeard's Hook: a rusty iron hook on a rope
    p = [Tube([(16, 3), (16, 9)], 1.1, 1.1, CORD), Dome(16, 9.5, 2.0, 1.6, IRON),
         Tube([(16, 10), (16, 21), (14, 27), (9, 27), (7, 23), (8, 20)], 1.8, 1.0,
              ramp('#1A0E0A', '#3A1E14', '#5E3424', '#844C34', '#A8684A', '#C88E6E', '#E6BCA0')),
         Tube([(8, 20), (6, 22.5)], 0.9, 0.3, IRON)]
    H['brine_hook'] = sprite(p)

    # Living Coral Heart: a beating coral heart with branches
    p = [Dome(12, 15, 6.2, 6.0, CORAL), Dome(20, 15, 6.2, 6.0, CORAL),
         Plate([(6.5, 17), (25.5, 17), (16, 29)], CORAL, bevel=5.0),
         Tube([(11, 9), (9, 4), (6, 3)], 1.1, 0.5, CORAL, curve=True, bias=0.1),
         Tube([(21, 9), (23, 3)], 1.1, 0.5, CORAL, bias=0.1), Tube([(22.5, 5), (26, 4)], 0.7, 0.4, CORAL, bias=0.1),
         Dome(13, 13, 1.8, 1.4, ramp(*['#FFF0F4'] * 7), emissive=True)]
    H['coral_heart'] = sprite(p)

    H['siren_scale'] = sparkle(sprite(scale_plate(VIOLET, SILVER, w=9, h=11)), 21, 9)
    H['leviathan_scale'] = sparkle(sprite(scale_plate(AQUA, NAVY)), 22, 8)
    H['reef_scale'] = sprite(scale_plate(CORAL, GOLD, w=8, h=10))

    # Siren's Voice: a violet crystal humming with light
    p = [Plate([(16, 3), (22, 10), (20, 26), (16, 30), (12, 26), (10, 10)], VIOLET, bevel=1.5),
         Plate([(16, 6), (19, 11), (16, 24), (13, 11)], VIOLET, bevel=1.0, bias=0.15),
         Dome(16, 14, 2.0, 3.0, VIOLET, emissive=True)]
    for a in (0, 1):
        p.append(Tube([(6 + a * 20, 12), (4 + a * 24, 16), (6 + a * 20, 20)], 0.5, 0.5, VIOLET, curve=True, emissive=True))
    H['siren_voice'] = sprite(p)

    # Leviathan Fang: a long curved ivory fang
    p = [Tube([(9, 4), (22, 10), (24, 28)], 3.6, 0.5, BONE, curve=True), Tube([(7, 3.5), (12, 5.5)], 3.0, 3.0, ramp(
        '#2A1A10', '#4A2E1E', '#6E4A32', '#946A4C', '#B88E6E', '#D8B496', '#F0D8C0'))]
    H['leviathan_fang'] = sprite(p)
    H['shark_tooth'] = sprite([Plate([(7, 6), (25, 6), (17, 29), (15, 29)], BONE, bevel=3.4),
                               Tube([(7, 6), (25, 6)], 1.4, 1.4, ramp('#2A2420', '#4A4038', '#6E6254', '#948674', '#B8AA96', '#D8CCBA', '#F2EADE'))])

    # Storm Core: a sphere of storm cloud with a bolt inside, in silver clasps
    p = [Dome(16, 16, 11, 11, STORM), Tube([(13, 6.5), (18.5, 13.5), (13, 16), (19.5, 25.5)], 1.3, 0.9, ZAP, emissive=True)]
    for a in (45, 135, 225, 315):
        p.append(Dome(16 + 10.5 * math.cos(math.radians(a)), 16 + 10.5 * math.sin(math.radians(a)), 2.3, 2.3, SILVER))
    H['storm_core'] = sparkle(sprite(p), 10, 9)

    # Trident Shard: a broken gold prong with a glowing edge
    p = [Plate([(11, 29), (13, 14), (16, 3), (19, 14), (21, 29), (18, 25), (16, 30), (14, 25)], GOLD, bevel=2.0),
         Tube([(16, 6), (16, 26)], 0.6, 0.6, AQUA, emissive=True)]
    H['trident_shard'] = sprite(p)

    # Poseidon's Crest: a white-gold shield with a trident
    p = [Plate([(5, 5), (27, 5), (27, 16), (16, 30), (5, 16)], WGOLD, bevel=1.6),
         Plate([(7.5, 7.5), (24.5, 7.5), (24.5, 15.5), (16, 27), (7.5, 15.5)], AQUA, bevel=2.6),
         Tube([(16, 9), (16, 24)], 0.9, 0.9, WGOLD)]
    for dx in (-4, 0, 4):
        p.append(Tube([(16 + dx * 0.4, 14), (16 + dx, 9)], 0.7, 0.4, WGOLD))
    p.append(Tube([(12, 14), (20, 14)], 0.8, 0.8, WGOLD))
    H['poseidon_crest'] = sparkle(sprite(p), 25, 4)

    # Tidal Essence: a glowing drop of the tide in a glass teardrop
    p = [Dome(16, 19.5, 8.5, 8.5, ramp('#0A2A3A', '#14506A', '#2A8098', '#56B6C8', '#9CE2EA', '#DFFAFC', '#FFFFFF'), hz=0.5),
         Plate([(16, 3), (23, 14), (9, 14)], ramp('#0A2A3A', '#14506A', '#2A8098', '#56B6C8', '#9CE2EA', '#DFFAFC', '#FFFFFF'), bevel=4),
         Dome(16, 20.5, 5.0, 5.0, AQUA, emissive=True),
         Tube([(12, 21), (16, 18), (20, 21)], 0.7, 0.7, ramp(*['#FFFFFF'] * 7), curve=True, emissive=True)]
    H['tidal_essence'] = sprite(p)

    # Mossback Shell: a domed turtle shell with moss
    p = [Dome(16, 17, 12.5, 10, MOSS, hz=0.9)]
    for (x, y) in ((16, 12), (10, 16), (22, 16), (13, 21.5), (19, 21.5), (16, 16.5)):
        p.append(Plate([(x, y - 3), (x + 3, y - 1), (x + 2.4, y + 2.2), (x - 2.4, y + 2.2), (x - 3, y - 1)], SAND, bevel=1.2))
    for (x, y) in ((8, 11), (24, 12), (12, 25)):
        p.append(Dome(x, y, 2.0, 1.5, KELP, bias=0.12))
    H['mossback_shell'] = sprite(p)

    # Venom Spine: a barbed pink spine
    p = [Tube([(5, 28), (26, 5)], 1.8, 0.4, VENOM)]
    for t in (0.3, 0.5, 0.7):
        x, y = 5 + 21 * t, 28 - 23 * t
        p.append(Tube([(x, y), (x + 3.5, y + 1.5)], 0.8, 0.2, VENOM, bias=0.1))
    p.append(Dome(6, 27, 2.6, 2.6, VIOLET))
    H['venom_spine'] = sprite(p)

    # Gloom Lure: a glowing lure bulb on a dark stalk
    p = [Tube([(8, 29), (7, 12), (18, 8)], 1.5, 0.8, INK, curve=True),
         Dome(21, 12, 6.0, 6.0, LURE, emissive=True), Dome(21, 12, 2.4, 2.4, ramp(*['#FFFFFF'] * 7), emissive=True)]
    H['gloom_lure'] = sprite(p)

    # Manta Wing: a broad dark wing with a pale edge
    p = [Plate([(3, 22), (14, 8), (29, 4), (24, 14), (27, 24), (16, 22), (8, 28)], MANTA, bevel=2.6),
         Tube([(4, 22), (14, 9), (28, 5)], 0.8, 0.6, ramp('#2A3A4A', '#46607A', '#6E8EAA', '#9CB8D2', '#C8DCEE', '#E8F2FA', '#FFFFFF'), curve=True)]
    H['manta_wing'] = sprite(p)

    # Relic Shard: a gold-rimmed broken tablet with a sea-glass rune
    p = [Plate([(6, 6), (24, 4), (27, 13), (22, 17), (25, 27), (8, 28), (5, 18)], WGOLD, bevel=1.2),
         Plate([(8.5, 8), (22.5, 6.5), (24.5, 13), (19.5, 17), (22, 25), (10, 26), (7.5, 18)], SAND, bevel=2.0),
         Tube([(12, 10), (16, 14), (12, 18), (16, 22)], 0.7, 0.7, SEAGLASS, emissive=True),
         Tube([(16, 14), (20, 11)], 0.7, 0.7, SEAGLASS, emissive=True)]
    H['relic_shard'] = sprite(p)

    # Prismarine Core: a prismarine block with a glowing heart
    p = [Plate([(6, 6), (26, 6), (26, 26), (6, 26)], SEAFOAM, bevel=3.2),
         Plate([(10, 10), (22, 10), (22, 22), (10, 22)], SEAGLASS, bevel=1.4),
         Dome(16, 16, 3.6, 3.6, CYAN, emissive=True)]
    H['prismarine_core'] = sprite(p)

    # Glow Gland: a glowing cyan sac
    p = [Dome(16, 17, 9, 10, CYAN, emissive=False, hz=0.8), Dome(16, 18, 5, 6, CYAN, emissive=True),
         Tube([(16, 7), (16, 3), (13, 2)], 1.0, 0.6, INK, curve=True)]
    H['glow_gland'] = sprite(p)

    # Tide Tonic: a round bottle of glowing tide
    glass = ramp('#0E2230', '#1E3E54', '#3A6A84', '#6A9CB4', '#A6CEDE', '#E0F4FA', '#FFFFFF')
    p = [Dome(16, 20, 9, 9, glass, hz=0.5), Tube([(16, 5), (16, 11)], 2.6, 2.6, glass), Tube([(16, 3.5), (16, 5)], 3.0, 3.0, CORD),
         Dome(16, 21.5, 7, 6.5, AQUA, emissive=True)]
    H['tide_tonic'] = sparkle(sprite(p), 12, 16)

    # Kraken Ink: a stoppered flask of black-violet ink
    p = [Dome(16, 20, 9, 9, INK, hz=0.7), Tube([(16, 5), (16, 11)], 2.4, 2.4, INK), Tube([(16, 3.5), (16, 5)], 3.0, 3.0, CORD),
         Dome(13, 17, 2.0, 2.8, VIOLET, emissive=True)]
    H['kraken_ink'] = sprite(p)

    # pearls: a lustrous pearl in four claws, each with its own glowing glyph
    glyph = lambda pts, rmp: [Tube(pts, 0.8, 0.8, rmp, emissive=True)]
    PEARLS = {
        'sharp': (CORAL, glyph([(16, 10), (16, 22)], ZAP) + glyph([(12, 18), (16, 22), (20, 18)], ZAP)),
        'swift': (GOLD, glyph([(19, 9), (14, 16), (19, 16), (13, 24)], ramp(*['#FFFFFF'] * 7))),
        'vital': (VENOM, [Dome(13.5, 14.5, 2.6, 2.6, ramp(*['#FFE6F2'] * 7), emissive=True),
                          Dome(18.5, 14.5, 2.6, 2.6, ramp(*['#FFE6F2'] * 7), emissive=True),
                          Plate([(11, 15.5), (21, 15.5), (16, 22)], ramp(*['#FFE6F2'] * 7), emissive=True)]),
        'guard': (STORM, [Plate([(12, 10), (20, 10), (20, 16), (16, 22), (12, 16)], ramp(*['#E6F2FF'] * 7), emissive=True)]),
        'tide': (AQUA, glyph([(10, 18), (13, 14), (16, 18), (19, 14), (22, 18)], ramp(*['#FFFFFF'] * 7))),
        'lucky': (KELP, glyph([(16, 10), (16, 22)], LURE) + glyph([(10, 16), (22, 16)], LURE)),
        'tideborn': (WGOLD, glyph([(10, 19), (13, 14), (16, 19), (19, 14), (22, 19)], AQUA) + [Gem(16, 11, 1.8, AQUA)]),
    }
    for k, (rmp, gl) in PEARLS.items():
        H['boost_' + k] = sparkle(sprite(pearl_item(rmp, gl, GOLD if k == 'tideborn' else SILVER)), 11, 10)


# ================================================================== v0.8: the trimmed weapon roster and equipment sets
def pike(shaft, head, gem, trim, blade='leaf', extra=()):
    """A polespear on the diagonal: wrapped grip, long shaft, a bound collar and a blade."""
    p = [Tube([diag(0.0), diag(0.7)], 1.0, 0.9, shaft),
         Tube([diag(0.0), diag(0.13)], 1.6, 1.6, LEATHER, flat=0.8),
         Tube([diag(0.13), diag(0.15)], 1.7, 1.7, trim)]
    if blade == 'leaf':
        p.append(Plate([diag(0.66), (25.5, 9.8), (29.6, 2.4), (22.2, 6.5)], head, bevel=1.1, bias=0.08))
    elif blade == 'hook':
        p += [Plate([diag(0.66), (25, 9.5), (29.6, 2.4), (22.5, 7)], head, bevel=1.0, bias=0.08),
              Tube([(22.6, 9.4), (19.5, 4.8), (21.5, 3.2)], 1.0, 0.4, head, curve=True)]
    elif blade == 'crest':
        p += [Plate([diag(0.64), (26.5, 11.5), (29.8, 2.2), (20.5, 5.5)], head, bevel=1.3, bias=0.1),
              Tube([(18.5, 13.5), (15.5, 7.5), (19, 4)], 1.1, 0.4, head, curve=True),
              Tube([(18.5, 13.5), (24.5, 16.5), (28, 13)], 1.1, 0.4, head, curve=True)]
    p.append(Tube([(20.6, 11.6), (22.6, 9.6)], 1.5, 1.5, trim))
    p.append(Gem(21.6, 10.6, 1.3, gem))
    p += list(extra)
    return p


def v08_weapons():
    barn = [Dome(x, y, 1.1, 1.0, SAND, bias=0.1) for (x, y) in ((11.5, 20.5), (14, 18.6), (12.8, 17.2), (16.6, 15.8))]
    H['barnacle_pike'] = sprite(pike(DRIFT, BONE, SEAFOAM, IRON, 'hook', barn))
    H['abyssal_pike'] = sprite(pike(ABYSS, INK, CYAN, IRON, 'hook'))
    H['sovereign_pike'] = sparkle(sprite(pike(WGOLD, GOLD, AQUA, AQUA, 'crest')), 29, 2)
    H['reefspine_trident'] = sprite(trident(CORAL, GOLD, VENOM))
    H['gloomtide_trident'] = sprite(trident(INK, IRON, LURE))


# set id: body, trim, gem, motif
SETS = {'tidepool': (SEAFOAM, SAND, SEAGLASS, 'shell'), 'reefguard': (CORAL, GOLD, SEAGLASS, 'coral'),
        'gloomtide': (INK, IRON, LURE, 'lure'), 'stormwrack': (STORM, GOLD, ZAP, 'bolt'),
        'sovereign': (WGOLD, GOLD, AQUA, 'crown')}


def motif(kind, cx, cy, s, body, trim, gem):
    if kind == 'shell':
        return [Dome(cx, cy, 2.6 * s, 2.3 * s, SHELL, hz=0.8, bias=0.08), Tube([(cx - 1.6 * s, cy + 1.2 * s), (cx, cy - 1.8 * s), (cx + 1.6 * s, cy + 1.2 * s)], 0.4 * s, 0.4 * s, SHELL, curve=True, bias=-0.1)]
    if kind == 'coral':
        return [Tube([(cx, cy + 2.4 * s), (cx, cy - 1 * s), (cx - 2 * s, cy - 2.6 * s)], 0.8 * s, 0.4 * s, CORAL),
                Tube([(cx, cy), (cx + 2.2 * s, cy - 2.2 * s)], 0.7 * s, 0.35 * s, CORAL)]
    if kind == 'lure':
        return [Tube([(cx - 2 * s, cy - 2.6 * s), (cx, cy - 1 * s)], 0.4 * s, 0.4 * s, IRON), Dome(cx, cy, 1.7 * s, 1.7 * s, LURE, emissive=True)]
    if kind == 'bolt':
        return [Tube([(cx + 1 * s, cy - 2.8 * s), (cx - 1 * s, cy), (cx + 1 * s, cy), (cx - 1 * s, cy + 2.8 * s)], 0.6 * s, 0.4 * s, ZAP)]
    return [Plate([(cx - 2.6 * s, cy + 1.6 * s), (cx - 2.6 * s, cy - 1.4 * s), (cx - 1.3 * s, cy), (cx, cy - 2.4 * s),
                   (cx + 1.3 * s, cy), (cx + 2.6 * s, cy - 1.4 * s), (cx + 2.6 * s, cy + 1.6 * s)], GOLD, bevel=0.8),
            Gem(cx, cy + 0.4 * s, 0.9 * s, AQUA)]


def v08_sets():
    for sid, (body, trim, gem, kind) in SETS.items():
        # necklace: a framed medallion on a chain
        p = chain(trim, 14, r=0.75)
        p.append(Dome(16, 22, 6.4, 6.4, trim, bias=0.04))
        p.append(Dome(16, 22, 5.0, 5.0, body, bias=-0.03))
        p += motif(kind, 16, 22, 1.4, body, trim, gem)
        H[f'{sid}_neck'] = sparkle(sprite(p), 21, 18, big=False)
        # cloak: the set's cloth, trim hem and gem clasp, its motif on the back
        H[f'{sid}_cloak'] = sprite(cloak(body, trim, (trim, gem), folds=3, pattern=motif(kind, 16, 18, 1.5, body, trim, gem)))
        # belt: a band of the cloth with a framed buckle
        p = belt_band(body)
        p.append(Plate([(10.5, 10), (21.5, 10), (21.5, 24), (10.5, 24)], trim, bevel=1.4))
        p.append(Plate([(12.5, 12), (19.5, 12), (19.5, 22), (12.5, 22)], body, bevel=1.0))
        p += motif(kind, 16, 17, 1.2, body, trim, gem)
        H[f'{sid}_belt'] = sprite(p)
        # bracelet: a band seen at an angle, studs of trim and the motif up front
        ring = [(16 + 9 * math.cos(math.radians(a)), 15 + 5 * math.sin(math.radians(a))) for a in range(0, 361, 15)]
        p = [Tube(ring, 2.0, 2.0, body)]
        for a in (30, 150, 210, 330):
            p.append(Dome(16 + 9 * math.cos(math.radians(a)), 15 + 5 * math.sin(math.radians(a)), 1.4, 1.4, trim, bias=0.06))
        p.append(Dome(16, 20.5, 3.6, 3.4, trim, bias=0.05))
        p += motif(kind, 16, 20.5, 1.0, body, trim, gem)
        H[f'{sid}_brace'] = sprite(p)


FROST = ramp('#0E2228', '#1E3E46', '#3A6670', '#6A98A0', '#A6CED2', '#DCF2F2', '#FFFFFF')
SQUID = ramp('#1E0610', '#420E22', '#6E1A38', '#9A2C50', '#C8506E', '#EE8CA2', '#FFD6DE')
RUNEG = ramp('#062A1A', '#0E5034', '#1A8A58', '#2EC27E', '#6EF2A8', '#C2FFDC', '#FFFFFF')
RUBY = ramp('#2A0408', '#5A0A12', '#8E1420', '#C82434', '#F2505A', '#FF9CA0', '#FFE6E8')


def v081():
    """v0.8.1 Mythic drops, gifts, Lord of the Sea."""
    # Hringorm Rune-Scale: a broad frosted scale with a green rune cut in it
    p = [Plate([(16, 3), (27, 9), (26, 21), (16, 29), (6, 21), (5, 9)], NAVY, bevel=2.4),
         Plate([(16, 6), (24, 10.5), (23.5, 20), (16, 26), (8.5, 20), (8, 10.5)], FROST, bevel=2.0),
         Tube([(13, 10), (16, 13), (13, 16), (16, 19), (19, 22)], 0.7, 0.7, RUNEG, emissive=True),
         Tube([(16, 13), (19, 10)], 0.7, 0.7, RUNEG, emissive=True)]
    H['hringorm_scale'] = sprite(p)
    # Kerys Ink-Beak: a hooked black beak dripping ink
    p = [Plate([(9, 8), (22, 5), (27, 13), (21, 14), (15, 22), (10, 18)], BLACKPEARL, bevel=2.2),
         Plate([(12, 19), (19, 17), (21, 26), (14, 27)], BLACKPEARL, bevel=1.8),
         Dome(23, 20, 1.4, 2.0, SQUID), Dome(25, 25, 1.0, 1.4, SQUID)]
    H['kerys_beak'] = sprite(p)
    # Gilded Tusk: a curved ivory tusk with gold bands and a ruby
    p = [Tube([(6, 27), (13, 12), (27, 4)], 2.6, 0.6, BONE, curve=True)]
    for (x, y) in ((9.5, 22.5), (13.5, 17)):
        p.append(Tube([(x - 2.2, y - 2.2), (x + 2.2, y + 2.2)], 1.3, 1.3, GOLD))
    p.append(Gem(11.5, 19.8, 1.4, RUBY))
    H['timingila_tusk'] = sprite(p)
    # Hilt of Kerys: a crimson-wrapped grip and a squid-arm guard
    p = [Tube([(9, 25), (19, 15)], 1.8, 1.8, SQUID, flat=0.7),
         Dome(8, 26, 2.4, 2.4, GOLD),
         Tube([(14, 22), (19, 25), (23, 23)], 1.2, 0.5, SQUID, curve=True),
         Tube([(17, 13), (22, 18)], 1.6, 1.6, GOLD), Tube([(16, 18), (12, 13), (14, 9)], 1.2, 0.5, SQUID, curve=True)]
    H['kerys_hilt'] = sprite(p)
    # Blade of Timingila: a broad gold-backed blade like a jaw
    p = [Plate([(4, 28), (20, 9), (28, 3), (25, 12), (8, 29)], WGOLD, bevel=1.4, bias=0.06),
         Plate([(7, 27), (21, 11), (26, 6), (23, 12), (9, 27.5)], SILVER, bevel=0.9)]
    for k in range(4):
        x, y = 9 + 4 * k, 23 - 4.4 * k
        p.append(Tube([(x, y), (x + 1.2, y + 1.6)], 0.5, 0.2, BONE))
    H['timingila_blade'] = sprite(p)
    # Coilstone of Hringorm: a ring-shaped stone, a serpent biting its tail
    ring = [(16 + 9 * math.cos(math.radians(a)), 16 + 9 * math.sin(math.radians(a))) for a in range(20, 361, 15)]
    p = [Tube(ring, 2.6, 2.6, FROST), Dome(24.5, 12.5, 2.4, 2.0, NAVY), Dome(25.4, 12, 0.6, 0.6, RUNEG, emissive=True),
         Gem(16, 16, 2.6, RUNEG)]
    H['hringorm_coil'] = sprite(p)
    # Swallowed Sun: a golden flask with a small sun inside
    p = [Plate([(10, 13), (22, 13), (26, 22), (22, 28), (10, 28), (6, 22)], SEAGLASS, bevel=2.4),
         Plate([(13, 5), (19, 5), (19, 13), (13, 13)], SEAGLASS, bevel=1.2),
         Tube([(12, 5), (20, 5)], 1.4, 1.4, GOLD),
         Dome(16, 21, 4.4, 4.4, ZAP, emissive=True), Dome(16, 21, 1.8, 1.8, ramp(*['#FFFFFF'] * 7), emissive=True)]
    H['swallowed_sun'] = sparkle(sprite(p), 24, 9, big=False)
    # Rune of the Coil: a frosted rune tablet
    p = [Plate([(9, 4), (23, 4), (25, 28), (7, 28)], FROST, bevel=2.2),
         Tube([(16, 8), (16, 24)], 0.8, 0.8, RUNEG, emissive=True),
         Tube([(16, 12), (21, 8)], 0.8, 0.8, RUNEG, emissive=True),
         Tube([(16, 17), (11, 13)], 0.8, 0.8, RUNEG, emissive=True),
         Tube([(16, 21), (21, 25)], 0.8, 0.8, RUNEG, emissive=True)]
    H['coil_rune'] = sprite(p)
    # Lord of the Sea: a long blade of sea-glass and white gold, a crimson grip, a green rune in the guard
    p = [Plate([diag(0.32), (25.8, 3.6), (28.6, 3.4), (28.4, 6.2), diag(0.35)], SEAGLASS, bevel=1.0),
         Plate([diag(0.33), (27.2, 3.4), (28.5, 3.5), diag(0.335)], ramp(*['#FFFFFF'] * 7), bevel=0.3),
         Tube([diag(0.0), diag(0.2)], 1.5, 1.5, SQUID, flat=0.8),
         Dome(*diag(0.0), 2.0, 2.0, GOLD),
         Tube([(6.5, 17.5), (14.5, 25.5)], 1.6, 1.6, WGOLD),
         Gem(*diag(0.27), 1.8, RUNEG)]
    H['lord_of_the_sea'] = sparkle(sprite(p), 27, 4)


def build():
    v081()
    v08_weapons()
    v08_sets()
    necklaces()
    cloaks()
    belts()
    bracelets()
    rods()
    armour()
    weapons()
    materials()
    return H
