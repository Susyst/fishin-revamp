"""Builds the Item Progression resource pack (26.3, pack format 97.1)."""
from sys_base import PACK_VERSION, RP_KEY
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rp'))
from PIL import Image  # noqa: E402
import art  # noqa: E402
from art import C  # noqa: E402
import items_art  # noqa: E402
import props  # noqa: E402
from boxes import Box, BoxModel, solid, ring_tex  # noqa: E402

FLAT_HANDHELD_ROD = {'kelp_whip', 'brine_flail', 'coral_lash', 'ink_flay', 'siren_chord', 'stormlash'}
HANDHELD = {'undertow', 'lord_of_the_sea', 'squall_trident', 'poseidon_trident', 'barnacle_pike', 'abyssal_pike', 'sovereign_pike',
            'reefspine_trident', 'gloomtide_trident', 'coral_polespear', 'driftwood_trident'}
RODS = {'driftwood_rod', 'coral_rod', 'abyssal_rod', 'stormcaller_rod', 'poseidon_rod', 'mythcaller_rod'}
CONCHES = {'calm_conch', 'moon_conch', 'storm_conch', 'siren_horn'}
ARMOR_SETS = ['shoreline', 'reef', 'tidewalker', 'abyssal', 'tempest', 'poseidon', 'poseidon_crown', 'mythbound']


class RP:
    def __init__(self):
        self.files = {}        # path -> bytes

    def json(self, path, obj):
        self.files[path] = json.dumps(obj, indent=1, ensure_ascii=False).encode('utf-8')

    def png(self, path, im):
        b = io.BytesIO()
        im.save(b, 'PNG', optimize=True)
        self.files[path] = b.getvalue()


def item_def(model, cast=None, tooting=None):
    if cast:
        return {'model': {'type': 'minecraft:condition', 'property': 'minecraft:fishing_rod/cast',
                          'on_false': {'type': 'minecraft:model', 'model': model},
                          'on_true': {'type': 'minecraft:model', 'model': cast}}}
    if tooting:
        return {'model': {'type': 'minecraft:condition', 'property': 'minecraft:using_item',
                          'on_false': {'type': 'minecraft:model', 'model': model},
                          'on_true': {'type': 'minecraft:model', 'model': tooting}}}
    return {'model': {'type': 'minecraft:model', 'model': model}}


# ====================================================================== HUD font
def hud_font(rp):
    import sys_fishing as F
    providers = []
    # ---- spaces
    adv = {}
    for k, ch in F.SPACE_POS.items():
        adv[ch] = k
    for k, ch in F.SPACE_NEG.items():
        adv[ch] = -k
    providers.append({'type': 'space', 'advances': adv})

    # ---- Tide meter: 51 glyphs, 82x9 each
    W, H = 82, 9
    sheet = Image.new('RGBA', (W, H * 51), (0, 0, 0, 0))
    emblem = art.ascii_sprite([
        '.........',
        '....ww...',
        '...wbbw..',
        '..wb..bw.',
        '.wb.ww.b.',
        'wb.wbbw..',
        'b.wb..bww',
        '.wb....bb',
        '.........'], {'w': '#E8FBFF', 'b': '#3FA6D8'})
    for lvl in range(51):
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        g.alpha_composite(emblem, (0, 0))
        px = g.load()
        x0, x1 = 10, 81
        for x in range(x0, x1 + 1):
            for y in range(H):
                edge = x in (x0, x1) or y in (0, H - 1)
                px[x, y] = C('#0B1A2E') if edge else C('#0B1A2E', 170)
        for t in (0.25, 0.5, 0.75):
            tx = x0 + 1 + int(round(t * 70))
            for y in (1, H - 2):
                px[tx, y] = C('#2B4566')
        fill = int(round(lvl / 50 * 70))
        if lvl >= 50:
            cols = ('#8A5A00', '#F2C14E', '#FFE9A3')
        elif lvl >= 38:
            cols = ('#0B5E66', '#19B5B0', '#7FF0E6')
        elif lvl >= 25:
            cols = ('#163E8C', '#3A6FE0', '#9CC0FF')
        elif lvl >= 13:
            cols = ('#11667A', '#36B5D6', '#A6EBFF')
        else:
            cols = ('#2E4A5C', '#5A7A8C', '#A9C4D2')
        for i in range(fill):
            x = x0 + 1 + i
            for y in range(1, H - 1):
                c = cols[1]
                if y == 1:
                    c = cols[2]
                elif y == H - 2:
                    c = cols[0]
                elif y == 3 and math.sin((i + lvl * 1.7) * 0.55) > 0.6:
                    c = cols[2]
                px[x, y] = C(c)
        if 0 < fill < 70:
            fx = x0 + fill
            for y in range(1, H - 1):
                px[fx, y] = C('#FFFFFF', 230 if y < 4 else 140)
        sheet.alpha_composite(g, (0, lvl * H))
    rp.png('assets/ip/textures/font/tide.png', sheet)
    providers.append({'type': 'bitmap', 'file': 'ip:font/tide.png', 'ascent': 8, 'height': H,
                      'chars': [chr(F.TIDE_GLYPH0 + i) for i in range(51)]})

    # ---- Struggle: tension row (cell 20 tall, frame rows 2..10) and progress row (cell 8 tall)
    CH = 20
    frame = Image.new('RGBA', (104, CH), (0, 0, 0, 0))
    px = frame.load()
    for x in range(104):
        for y in range(2, 11):
            edge = x in (0, 103) or y in (2, 10)
            px[x, y] = C('#0B1A2E') if edge else C('#13263F', 190)
    for t in (0.25, 0.5, 0.75):                   # ticks
        px[2 + int(t * 100), 3] = C('#2B4566')
        px[2 + int(t * 100), 9] = C('#2B4566')
    for x in range(2, 102):                       # danger ends
        if x < 2 + 12:
            px[x, 9] = C('#C9A227', 200)
        if x > 101 - 15:
            px[x, 9] = C('#C93A3A', 200)
    rp.png('assets/ip/textures/font/struggle_frame.png', frame)
    providers.append({'type': 'bitmap', 'file': 'ip:font/struggle_frame.png', 'ascent': 19, 'height': CH,
                      'chars': [F.SG_FRAME]})
    mark = Image.new('RGBA', (3, CH), (0, 0, 0, 0))
    mp = mark.load()
    for y in range(0, 13):
        for x in range(3):
            if (y in (0, 12)) and x != 1:
                continue
            mp[x, y] = (255, 255, 255, 255)
    rp.png('assets/ip/textures/font/struggle_mark.png', mark)
    providers.append({'type': 'bitmap', 'file': 'ip:font/struggle_mark.png', 'ascent': 19, 'height': CH,
                      'chars': [F.SG_MARK]})
    sizes = [1, 2, 4, 8, 16, 32, 64]
    zone = Image.new('RGBA', (64 * 7, CH), (0, 0, 0, 0))
    zp = zone.load()
    for i, n in enumerate(sizes):
        for x in range(n):
            for y in range(3, 10):
                c = C('#5BE07F', 210) if y == 3 else (C('#1E8A44', 210) if y == 9 else C('#3FCF6A', 190))
                zp[i * 64 + x, y] = c
    rp.png('assets/ip/textures/font/struggle_zone.png', zone)
    providers.append({'type': 'bitmap', 'file': 'ip:font/struggle_zone.png', 'ascent': 19, 'height': CH,
                      'chars': [''.join(F.SG_ZONE[n] for n in sizes)]})
    PH = 8
    pframe = Image.new('RGBA', (104, PH), (0, 0, 0, 0))
    pp = pframe.load()
    for x in range(104):
        for y in range(0, 5):
            edge = x in (0, 103) or y in (0, 4)
            pp[x, y] = C('#0B1A2E') if edge else C('#13263F', 190)
    rp.png('assets/ip/textures/font/struggle_pframe.png', pframe)
    providers.append({'type': 'bitmap', 'file': 'ip:font/struggle_pframe.png', 'ascent': 6, 'height': PH,
                      'chars': [F.SG_PFRAME]})
    pfill = Image.new('RGBA', (64 * 7, PH), (0, 0, 0, 0))
    fp = pfill.load()
    for i, n in enumerate(sizes):
        for x in range(n):
            for y in range(1, 4):
                fp[i * 64 + x, y] = C('#B8F7FF') if y == 1 else (C('#1F8FB0') if y == 3 else C('#4FD2F0'))
    rp.png('assets/ip/textures/font/struggle_fill.png', pfill)
    providers.append({'type': 'bitmap', 'file': 'ip:font/struggle_fill.png', 'ascent': 6, 'height': PH,
                      'chars': [''.join(F.SG_FILL[n] for n in sizes)]})
    # anything else written in this font falls back to the normal letters instead of boxes
    providers.append({'type': 'reference', 'id': 'minecraft:include/default'})
    rp.json('assets/ip/font/hud.json', {'providers': providers})


# ====================================================================== boss bars
def boss_bars(rp):
    def bar(fn):
        im = Image.new('RGBA', (182, 5), (0, 0, 0, 0))
        px = im.load()
        for x in range(182):
            for y in range(5):
                c = fn(x, y)
                if c:
                    px[x, y] = C(c) if isinstance(c, str) else c
        return im

    def ocean_bg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#06101E'
        return '#0D2238' if (x + y * 3) % 9 else '#12304D'

    def ocean_fg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#06101E'
        wave = math.sin(x * 0.35) > 0.55
        if y == 1:
            return '#E8FBFF' if wave else '#7FD3FF'
        if y == 2:
            return '#3FA6E8'
        return '#1E62B8'

    def reef_bg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#071A14'
        return '#0E2E24' if (x * 7 + y) % 11 else '#16402F'

    def reef_fg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#071A14'
        if (x * 5 + y * 3) % 13 == 0:
            return '#FF8FA3'
        if y == 1:
            return '#9CF2C4'
        if y == 2:
            return '#3FCF8E'
        return '#1E8A5E'
    base = 'assets/minecraft/textures/gui/sprites/boss_bar/'
    rp.png(base + 'blue_background.png', bar(ocean_bg))
    rp.png(base + 'blue_progress.png', bar(ocean_fg))
    rp.png(base + 'green_background.png', bar(reef_bg))
    rp.png(base + 'green_progress.png', bar(reef_fg))

    def abyss_bg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#0A0414'
        return '#160A2A' if (x * 3 + y * 5) % 13 else '#22113D'

    def abyss_fg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#0A0414'
        if (x * 7 + y * 11) % 23 == 0:
            return '#7FE3E8'
        if y == 1:
            return '#E0B3FF' if math.sin(x * 0.21) > 0.3 else '#B878D8'
        if y == 2:
            return '#9A5AD0'
        return '#5E2E8C'
    rp.png(base + 'purple_background.png', bar(abyss_bg))
    rp.png(base + 'purple_progress.png', bar(abyss_fg))

    # yellow: the Leviathan (storm gold over a night-blue sky; the Calm Conch shares it)
    def storm_bg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#05081A'
        return '#0C1634' if (x * 5 + y * 7) % 17 else '#16244A'

    def storm_fg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#05081A'
        # a zigzag bolt of white running through the gold
        if y == 1 + (x // 3) % 3 and (x // 9) % 4 == 0:
            return '#FFFFFF'
        if y == 1:
            return '#FFF3A8'
        if y == 2:
            return '#FFD43B'
        return '#E09A12'
    rp.png(base + 'yellow_background.png', bar(storm_bg))
    rp.png(base + 'yellow_progress.png', bar(storm_fg))

    # white: Poseidon (sea-glass and gold)
    def divine_bg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#04161A'
        return '#0A2A30' if (x * 3 + y * 7) % 19 else '#123A40'

    def divine_fg(x, y):
        if y in (0, 4) or x in (0, 181):
            return '#04161A'
        if (x * 7 + y * 5) % 29 == 0:
            return '#FFFFFF'
        if y == 1:
            return '#FFE29A' if math.sin(x * 0.27) > 0.4 else '#C8FFF6'
        if y == 2:
            return '#5FF2E0'
        return '#1E8A8E'
    rp.png(base + 'white_background.png', bar(divine_bg))
    rp.png(base + 'white_progress.png', bar(divine_fg))


# ====================================================================== warning quads
def warn_models(rp):
    red = (255, 70, 40, 235)
    fill = (255, 60, 30, 110)
    ring = ring_tex(64, 3, red, inner=(255, 80, 50, 28))
    rp.png('assets/ip/textures/item/fx/warn_ring.png', ring)
    disc = ring_tex(64, 64, fill)
    rp.png('assets/ip/textures/item/fx/warn_fill.png', disc)
    line = Image.new('RGBA', (16, 16), (255, 80, 50, 28))
    lp = line.load()
    for i in range(16):
        for j in (0, 15):
            lp[i, j] = red
            lp[j, i] = red
    rp.png('assets/ip/textures/item/fx/warn_line.png', line)
    rp.png('assets/ip/textures/item/fx/warn_line_fill.png', Image.new('RGBA', (16, 16), fill))
    for name in ('warn_ring', 'warn_fill', 'warn_line', 'warn_line_fill'):
        tex = f'ip:item/fx/{name}'
        rp.json(f'assets/ip/models/item/fx/{name}.json', {
            'textures': {'t': tex, 'particle': tex},
            'elements': [{'from': [0, 8, 0], 'to': [16, 8, 16], 'light_emission': 15, 'faces': {
                'up': {'uv': [0, 0, 16, 16], 'texture': '#t'},
                'down': {'uv': [0, 16, 16, 0], 'texture': '#t'}}}],
            'display': {'gui': {'rotation': [90, 0, 0], 'translation': [0, 0, 0], 'scale': [0.8, 0.8, 0.8]}}})
        rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/fx/{name}'))


# ====================================================================== glow sprites (white, tinted per palette in game)
def glow_models(rp):
    import math as _m
    N = 64

    def tex(fn):
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        px = im.load()
        for y in range(N):
            for x in range(N):
                dx, dy = (x + 0.5 - N / 2) / (N / 2), (y + 0.5 - N / 2) / (N / 2)
                a = max(0.0, min(1.0, fn(dx, dy, _m.hypot(dx, dy))))
                px[x, y] = (255, 255, 255, int(a * 255))
        return im
    soft = lambda dx, dy, r: (max(0.0, 1 - r) ** 2.2) * 0.95 + (0.05 if r < 0.12 else 0)
    ring = lambda dx, dy, r: _m.exp(-((r - 0.8) / 0.08) ** 2) + 0.12 * max(0.0, 1 - r) ** 2
    star = lambda dx, dy, r: (max(_m.exp(-(dy / 0.05) ** 2) * max(0.0, 1 - abs(dx)) ** 1.6,
                                  _m.exp(-(dx / 0.05) ** 2) * max(0.0, 1 - abs(dy)) ** 1.6)
                              + 0.8 * max(0.0, 1 - r * 2.2) ** 2)
    faces_v = {'north': {'uv': [16, 0, 0, 16], 'texture': '#t', 'tintindex': 0},
               'south': {'uv': [0, 0, 16, 16], 'texture': '#t', 'tintindex': 0}}
    faces_h = {'up': {'uv': [0, 0, 16, 16], 'texture': '#t', 'tintindex': 0},
               'down': {'uv': [0, 16, 16, 0], 'texture': '#t', 'tintindex': 0}}
    # a ribbon: two crossed planes along z, soft across, tapered at both ends
    def streak_tex(transpose):
        im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        px = im.load()
        for j in range(32):
            for i in range(32):
                u, v = (i + 0.5) / 32, (j + 0.5) / 32
                if transpose:
                    u, v = v, u
                taper = min(1.0, u / 0.18, (1 - u) / 0.18)
                a = (0.75 * _m.exp(-((v - 0.5) / 0.2) ** 2) + 0.5 * _m.exp(-((v - 0.5) / 0.06) ** 2)) * taper
                px[i, j] = (255, 255, 255, int(max(0.0, min(1.0, a)) * 255))
        return im
    # v0.8 (playtest: "don't like this glowy line"): ribbons are painted water, not neon. A crest of foam on
    # the leading edge, a darker trough behind it and broken stripes along the swing; lit by the world, not glowing.
    def water_tex(transpose):
        im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        px = im.load()
        for j in range(32):
            for i in range(32):
                u, v = (i + 0.5) / 32, (j + 0.5) / 32
                if transpose:
                    u, v = v, u
                taper = min(1.0, u / 0.25, (1 - u) / 0.12)
                d = abs(v - 0.5)
                body = d < 0.30 * taper
                if not body:
                    continue
                # shade: foam crest at the top edge, a trough under it, a soft body
                edge = (0.5 - v) / (0.30 * taper + 1e-6)
                lum = 0.62 + 0.18 * _m.sin(u * 22 + v * 9)
                if edge > 0.62:
                    lum = 1.0
                elif edge > 0.35:
                    lum = 0.42
                elif edge < -0.75:
                    lum = 0.5
                stripe = int(u * 32 + v * 10) % 7 == 0 and 0.2 < u < 0.92
                if stripe and edge < 0.6:
                    lum = min(1.0, lum + 0.3)
                lum = round(lum * 6) / 6
                a = 0.92 if d < 0.24 * taper else 0.55
                c = int(255 * lum)
                px[i, j] = (c, c, c, int(a * 255))
        return im
    rp.png('assets/ip/textures/item/fx/fx_streak.png', water_tex(False))
    rp.png('assets/ip/textures/item/fx/fx_streak_t.png', water_tex(True))
    rp.png('assets/ip/textures/item/fx/fx_bolt.png', streak_tex(False))
    rp.png('assets/ip/textures/item/fx/fx_bolt_t.png', streak_tex(True))
    for nm, lit in (('fx_streak', False), ('fx_bolt', True)):
        el = lambda d: dict(d, light_emission=15) if lit else d
        rp.json(f'assets/ip/models/item/fx/{nm}.json', {
            'textures': {'t': f'ip:item/fx/{nm}', 'v': f'ip:item/fx/{nm}_t', 'particle': f'ip:item/fx/{nm}'},
            'elements': [
                el({'from': [8, 0, 0], 'to': [8, 16, 16], 'faces': {
                    'east': {'uv': [0, 0, 16, 16], 'texture': '#t', 'tintindex': 0},
                    'west': {'uv': [16, 0, 0, 16], 'texture': '#t', 'tintindex': 0}}}),
                el({'from': [0, 8, 0], 'to': [16, 8, 16], 'faces': {
                    'up': {'uv': [0, 0, 16, 16], 'texture': '#v', 'tintindex': 0},
                    'down': {'uv': [0, 16, 16, 0], 'texture': '#v', 'tintindex': 0}}})]})
        rp.json(f'assets/ip/items/{nm}.json', {'model': {
            'type': 'minecraft:model', 'model': f'ip:item/fx/{nm}',
            'tints': [{'type': 'minecraft:custom_model_data', 'index': 0, 'default': 16777215}]}})
    for name, fn, flat in (('fx_glow_soft', soft, False), ('fx_glow_ring', ring, False), ('fx_glow_star', star, False),
                           ('fx_glow_ring_flat', ring, True)):
        tname = name.replace('_flat', '')
        if not flat:
            rp.png(f'assets/ip/textures/item/fx/{tname}.png', tex(fn))
        t = f'ip:item/fx/{tname}'
        el = ({'from': [0, 8, 0], 'to': [16, 8, 16], 'light_emission': 15, 'faces': faces_h} if flat else
              {'from': [0, 0, 8], 'to': [16, 16, 8], 'light_emission': 15, 'faces': faces_v})
        rp.json(f'assets/ip/models/item/fx/{name}.json', {'textures': {'t': t, 'particle': t}, 'elements': [el]})
        rp.json(f'assets/ip/items/{name}.json', {'model': {
            'type': 'minecraft:model', 'model': f'ip:item/fx/{name}',
            'tints': [{'type': 'minecraft:custom_model_data', 'index': 0, 'default': 16777215}]}})


# ====================================================================== sounds
def sounds(rp):
    rp.json('assets/ip/sounds.json', {
        'conch.calm': {'sounds': [{'name': 'minecraft:item/goat_horn/call6', 'pitch': 1.15, 'volume': 1.0,
                                   'attenuation_distance': 160}], 'subtitle': 'subtitles.item.goat_horn.play'},
        'conch.moon': {'sounds': [{'name': 'minecraft:item/goat_horn/call7', 'pitch': 0.9, 'volume': 1.0,
                                   'attenuation_distance': 160}], 'subtitle': 'subtitles.item.goat_horn.play'},
        'conch.storm': {'sounds': [{'name': 'minecraft:item/goat_horn/call3', 'pitch': 0.7, 'volume': 1.0,
                                    'attenuation_distance': 160}], 'subtitle': 'subtitles.item.goat_horn.play'},
    })


# ====================================================================== items
def items(rp):
    T = items_art.build()
    # v0.8.8: the v0.7.2 set the user picked (lunar-styled items_art sprites), calmed down: no glow halo,
    # less saturation, no near-white glints. The 32-unit renders only fill items v0.7.2 never drew.
    import lunar
    T = {n: (lunar.stylize_item(im) if im.size[0] <= 32 and im.size[1] <= 32 else im) for n, im in T.items()}
    import items_hd
    import items as _it
    T.update({n: im for n, im in items_hd.build().items() if n not in T and (n in _it.ITEMS or (n.endswith('_cast') and n[:-5] in _it.ITEMS))})
    import items_fs
    fs = items_fs.build()
    T.update({n: fs[n] for n in ('sea_chest', 'great_sea_chest', 'tidal_cache', 'will_of_ocean') if n in fs and n not in T})
    T = {n: items_fs.calm(im, halo=True) for n, im in T.items()}
    for name, im in T.items():
        rp.png(f'assets/ip/textures/item/{name}.png', im)
    for name in T:
        if name.endswith('_cast'):
            continue
        tex = f'ip:item/{name}'
        if name in FLAT_HANDHELD_ROD:
            rp.json(f'assets/ip/models/item/{name}.json', {'parent': 'minecraft:item/handheld_rod', 'textures': {'layer0': tex}})
            rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/{name}'))
        elif name in HANDHELD:
            rp.json(f'assets/ip/models/item/{name}.json', {'parent': 'minecraft:item/handheld', 'textures': {'layer0': tex}})
            rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/{name}'))
        elif name in RODS:
            rp.json(f'assets/ip/models/item/{name}.json', {'parent': 'minecraft:item/handheld_rod', 'textures': {'layer0': tex}})
            rp.json(f'assets/ip/models/item/{name}_cast.json', {'parent': 'minecraft:item/handheld_rod',
                                                               'textures': {'layer0': tex + '_cast'}})
            rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/{name}', cast=f'ip:item/{name}_cast'))
        elif name in CONCHES:
            rp.json(f'assets/ip/models/item/{name}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': tex}})
            rp.json(f'assets/ip/models/item/{name}_tooting.json', {'parent': 'minecraft:item/tooting_goat_horn',
                                                                  'textures': {'layer0': tex}})
            rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/{name}', tooting=f'ip:item/{name}_tooting'))
        else:
            rp.json(f'assets/ip/models/item/{name}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': tex}})
            rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/{name}'))
    # v0.7.1: the recipe book shows ingredients as bare base items. Each material sits on its own op-only base
    # (command blocks, jigsaw, infested blocks...), so dress that base as the material it stands for.
    import items as _items
    bases = {}
    for it in _items.ITEMS.values():
        bases.setdefault(it.base, []).append(it.id)
    op_only = {'command_block', 'chain_command_block', 'repeating_command_block', 'structure_block', 'structure_void',
               'test_block', 'test_instance_block', 'debug_stick', 'jigsaw', 'barrier', 'light', 'petrified_oak_slab',
               'reinforced_deepslate', 'budding_amethyst', 'bedrock', 'spawner', 'end_portal_frame', 'trial_spawner',
               'vault', 'frogspawn'}
    for base, ids in sorted(bases.items()):
        short = base.split(':')[1]
        if len(ids) == 1 and ids[0] in T and (short in op_only or short.startswith('infested_')):
            rp.json(f'assets/minecraft/items/{short}.json', item_def(f'ip:item/{ids[0]}'))
    # armor worn layers + equipment assets
    for (layer, setname), im in items_art.LAYERS.items():
        rp.png(f'assets/ip/textures/entity/equipment/{layer}/{setname}.png', im)
    # creature skins: worn as a full custom 'armour' skin by invisible zombies
    import mobs
    import lunar
    for name, im in mobs.build_skins().items():
        im = lunar.stylize_skin(im)
        rp.png(f'assets/ip/textures/entity/equipment/humanoid/mob_{name}.png', im)
        rp.json(f'assets/ip/equipment/mob_{name}.json', {'layers': {'humanoid': [{'texture': f'ip:mob_{name}'}]}})
    for setname in ARMOR_SETS:
        layers = {}
        for layer in ('humanoid', 'humanoid_leggings'):
            if (layer, setname) in items_art.LAYERS:
                layers[layer] = [{'texture': f'ip:{setname}'}]
        rp.json(f'assets/ip/equipment/{setname}.json', {'layers': layers})
    return T


def box_models(rp):
    allm = {}
    allm.update(props.build_props())
    allm['anchor'] = props.anchor()
    allm.update(props.chests())
    allm.update(props.fx_models())
    allm.update(props.creature_bodies())
    allm.update(props.siren_props())
    allm.update(props.tempest_props())
    allm.update(props.poseidon_props())
    import props2
    allm.update(props2.build())
    import props3
    allm.update(props3.build())
    for name, bm in allm.items():
        sub = 'prop' if name not in ('sea_chest', 'great_sea_chest', 'will_of_ocean', 'tidal_cache') else 'chest'
        tex = f'ip:item/{sub}/{name}'
        model, atlas = bm.build(tex)
        rp.png(f'assets/ip/textures/item/{sub}/{name}.png', atlas)
        rp.json(f'assets/ip/models/item/{sub}/{name}.json', model)
        rp.json(f'assets/ip/items/{name}.json', item_def(f'ip:item/{sub}/{name}'))
    rp.json('assets/ip/items/boss_lantern.json', item_def('minecraft:item/lantern'))
    # v0.7: draws nothing (helmets that keep display-bodied bosses from burning, hidden lanterns)
    rp.json('assets/ip/items/hidden.json', {'model': {'type': 'minecraft:empty'}})
    return allm


def pack_icon(rp, T):
    im = Image.new('RGBA', (128, 128), (0, 0, 0, 255))
    px = im.load()
    for y in range(128):
        for x in range(128):
            t = y / 127
            px[x, y] = (int(8 + 10 * t), int(30 + 60 * t), int(60 + 90 * t), 255)
    big = T['storm_conch'].resize((112, 112), Image.NEAREST)
    im.alpha_composite(big, (8, 8))
    rp.png('pack.png', im)


def build_resourcepack():
    rp = RP()
    rp.json('pack.mcmeta', {'pack': {
        'description': [{'text': 'Item Progression ', 'color': 'aqua'}, {'text': f'v{PACK_VERSION} textures', 'color': 'gray'}],
        'min_format': 97, 'max_format': [97, 1]}})
    # answers the datapack's join check (sys_base.player/rp_check)
    rp.json('assets/ip/lang/en_us.json', {RP_KEY: f'✔ Item Progression textures v{PACK_VERSION}'})
    T = items(rp)
    box_models(rp)
    warn_models(rp)
    glow_models(rp)
    hud_font(rp)
    boss_bars(rp)
    sounds(rp)
    pack_icon(rp, T)
    return rp.files


if __name__ == '__main__':
    files = build_resourcepack()
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/iprp'
    for p, b in files.items():
        full = os.path.join(out, p)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'wb').write(b)
    print(len(files), 'files')
