"""Visual effects: layered, glowing particle work.

Every effect is built from a palette (core = the bright centre, main = the signature colour,
deep = the soft outer halo, acc = an accent), layered the same way so the whole pack shares one
look:  a bright colour-shifting core, a big soft halo behind it, coloured spell sparks, and white
glowing sparks flung outward in a ring.  Bigger moments add a coloured flash, an expanding
shockwave ring on the ground, a rising double helix, or streaks of light pulled into a point.

One-shot effects are plain functions (vfx/burst/<pal>, vfx/big/<pal>, vfx/pillar/<pal>,
vfx/charge/<pal>).  Animated ones summon a marker tagged ip.vfx that runs for a few ticks
(vfx/shock/<pal>, vfx/helix/<pal>) and floating text labels (vfx/label/<key>) rise and fade.
They never carry the ip.fx tag, so boss and test cleanups that look for attacks ignore them.
"""
import math
from core import js, t
from sys_base import OBJECTIVES

OBJECTIVES.update({'ip.vk': 'dummy', 'ip.va': 'dummy', 'ip.vp': 'dummy'})

F = ' force @a[distance=..48]'

PAL = {
    'shore': dict(core=0xE8FBFF, main=0x5FD6C9, deep=0x1E8A7A, acc=0xC9F7EC),
    'kelp': dict(core=0xF2FFD0, main=0x7CC24A, deep=0x24561B, acc=0xB6F07A),
    'brine': dict(core=0xFFFFFF, main=0x8FD0FF, deep=0x2E5A86, acc=0xDDF3FF),
    'reef': dict(core=0xFFE8EE, main=0xFF6F91, deep=0xB8324F, acc=0xFFD36B),
    'abyss': dict(core=0xF4E2FF, main=0xB26BFF, deep=0x4A1F8C, acc=0x5EF2E0),
    'ink': dict(core=0xE6D2FF, main=0x8A4EE0, deep=0x1E0F3A, acc=0x5EF2E0),
    'chord': dict(core=0xFFFFFF, main=0xE0C4FF, deep=0x7A56B0, acc=0x8FF2F5),
    'gold': dict(core=0xFFFBE0, main=0xFFC83D, deep=0xB8780B, acc=0xFFFFFF),
    'tempest': dict(core=0xFFFFFF, main=0x7FB2FF, deep=0x2A3F9E, acc=0xFFE14D),
    'heal': dict(core=0xF0FFF4, main=0x6CF2A0, deep=0x1F8A4E, acc=0xFFFFFF),
    'blood': dict(core=0xFFE0D8, main=0xFF4A3D, deep=0x8A1010, acc=0xFFB347),
    # catch rarities
    'common': dict(core=0xFFFFFF, main=0xD8E4EE, deep=0x7A8C9C, acc=0xFFFFFF),
    'uncommon': dict(core=0xF0FFF0, main=0x6CF26C, deep=0x1F8A2E, acc=0xFFFFFF),
    'rare': dict(core=0xF0F4FF, main=0x6A8CFF, deep=0x2A3AB8, acc=0x8FF2F5),
    'epic': dict(core=0xFAEBFF, main=0xC46BFF, deep=0x6A1F9E, acc=0xFF8FE0),
    'legendary': dict(core=0xFFFBE0, main=0xFFB52E, deep=0xB8600B, acc=0xFFFFFF),
    # Poseidon: sea-glass aqua with gold
    'divine': dict(core=0xFFFFFF, main=0x5FF2E0, deep=0x1A6B8A, acc=0xFFD54A),
    # v0.6 Tidal Wave: deep blue water with white foam
    'tidal': dict(core=0xF4FFFF, main=0x2FC8F0, deep=0x0B3F9A, acc=0xB8FFF4),
    # v0.7 bosses: moss green with amber, venom magenta with lime, gloom teal-black with a lure glow, storm-violet manta
    'moss': dict(core=0xF4FFE0, main=0x9BD84A, deep=0x2F5A1E, acc=0xFFC65A),
    'venom': dict(core=0xFFE8FA, main=0xFF4FB8, deep=0x7A1050, acc=0xC8FF4A),
    'gloom': dict(core=0xE8FFF8, main=0x3FF2C0, deep=0x08262A, acc=0xFFF27A),
    'manta': dict(core=0xFFFFFF, main=0x9C8CFF, deep=0x241A6B, acc=0x7FF2FF),
}
PAL_ID = {name: i + 1 for i, name in enumerate(PAL)}
TIER_PAL = {'t1': 'shore', 't1s': 'shore', 't2': 'reef', 't3': 'abyss', 't4': 'tempest',
            'rare': 'epic', 'minion': 'blood'}
BOSS_PAL = {'brinebeard': 'gold', 'matriarch': 'reef', 'siren_queen': 'abyss', 'leviathan': 'tempest', 'poseidon': 'divine'}

LABELS = {}          # key -> text component (filled by other modules through label())


# ---------------------------------------------------------------- particle strings
def rgb(c):
    return '[%.2f,%.2f,%.2f]' % (((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255)


def rgba(c, a=1.0):
    return '[%.2f,%.2f,%.2f,%.2f]' % (((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255, a)


def dust(c, s):
    return f'minecraft:dust{{color:{rgb(c)},scale:{s}}}'


def dct(a, b, s):
    return f'minecraft:dust_color_transition{{from_color:{rgb(a)},to_color:{rgb(b)},scale:{s}}}'


def flash(c, a=1.0):
    return f'minecraft:flash{{color:{rgba(c, a)}}}'


def spell(c, power=1.0):
    return f'minecraft:instant_effect{{color:{rgb(c)},power:{power}}}'


def p(particle, dx=0.0, dy=0.0, dz=0.0, speed=0, n=1, at='~ ~ ~'):
    return f'particle {particle} {at} {dx} {dy} {dz} {speed} {n}{F}'


def _f(v):
    s = f'{v:.2f}'.rstrip('0').rstrip('.')
    return '' if s in ('0', '-0') else s


def vel_ring(particle, n, speed, r=0.2, y=0.0, up=0.0, phase=0.0):
    """Particles flung outward from a ring (count 0 = the delta is the velocity)."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + phase
        c, s = math.cos(a), math.sin(a)
        out.append(f'particle {particle} ~{_f(r * c)} ~{_f(y)} ~{_f(r * s)} {c:.3f} {up} {s:.3f} {speed} 0{F}')
    return out


def ring(particle, n, r, y=0.0, phase=0.0):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + phase
        out.append(f'particle {particle} ~{_f(r * math.cos(a))} ~{_f(y)} ~{_f(r * math.sin(a))} 0 0 0 0 1{F}')
    return out


# ---------------------------------------------------------------- gradient text
def grad(text, c1, c2, bold=None, italic=None):
    """A text component list that fades from c1 to c2 across the characters."""
    out = []
    chars = list(text)
    n = max(1, len([ch for ch in chars if ch != ' ']) - 1)
    k = 0
    for ch in chars:
        f = k / n
        col = tuple(int(round(((c1 >> s) & 255) * (1 - f) + ((c2 >> s) & 255) * f)) for s in (16, 8, 0))
        d = {'text': ch, 'color': '#%02X%02X%02X' % col}
        if bold is not None:
            d['bold'] = bold
        if italic is not None:
            d['italic'] = italic
        out.append(d)
        if ch != ' ':
            k += 1
    return out


def label(key, component):
    """Register a floating label; spawn it with 'function ip:vfx/label/<key>' (rises from here)."""
    LABELS[key] = component
    return f'function ip:vfx/label/{key}'


# ---------------------------------------------------------------- one-shot layers
def burst_lines(pal, size=1.0, y=0.0):
    """Small impact: colour-shifting core, soft halo, spell sparks, a ring of white sparks."""
    c = PAL[pal]
    at = f'~ ~{_f(y)} ~' if y else '~ ~ ~'
    return [
        p(dct(c['core'], c['main'], round(1.3 * size, 2)), 0.12 * size, 0.12 * size, 0.12 * size, 0, 3, at),
        p(spell(c['main'], 0.6), 0.15 * size, 0.15 * size, 0.15 * size, 0, 2, at),
    ] + vel_ring('minecraft:end_rod', 4, round(0.10 * size, 3), r=0.15, y=y) + glow(pal, 1, 'main', y) + glow(pal, 8, 'core', y) \
        + radial(pal, 70, 4, -25, 'main', y, phase=20)


def big_lines(pal, size=1.0, y=0.0):
    """Big impact: a coloured flash, a thick glowing cloud, spell sparks and two spark rings."""
    c = PAL[pal]
    at = f'~ ~{_f(y)} ~' if y else '~ ~ ~'
    lines = [
        p(flash(c['main']), 0, 0, 0, 0, 1, at),
        p(dct(c['core'], c['main'], round(1.8 * size, 2)), 0.35 * size, 0.35 * size, 0.35 * size, 0, 6, at),
        p(spell(c['main'], 1.4), 0.45 * size, 0.45 * size, 0.45 * size, 0, 5, at),
    ]
    lines += vel_ring('minecraft:end_rod', 8, round(0.28 * size, 3), r=0.3, y=y)
    if pal == 'tempest':
        lines.append(p('minecraft:electric_spark', 0.6 * size, 0.6 * size, 0.6 * size, 0.4, 8, at))
    lines += glow(pal, 2, 'main', y) + glow(pal, 8, 'core', y) + glow(pal, 4, 'core', y) + glow(pal, 9, 'main', y)
    lines += radial(pal, 70, 8, -12, 'main', y) + radial(pal, 70, 4, -55, 'core', y, phase=45)
    return lines


def pillar_lines(pal, h=4.0):
    """A column of light: sparks shot straight up from a ring, a glowing column, a flash at the base."""
    c = PAL[pal]
    lines = [p(flash(c['main']), 0, 0.5, 0, 0, 1),
             p(dct(c['core'], c['main'], 1.6), 0.35, h / 2, 0.35, 0, 12, f'~ ~{_f(h / 2)} ~'),
             p(spell(c['main'], 1.2), 0.5, 1.0, 0.5, 0, 6, '~ ~1 ~')]
    for i in range(0, 12, 2):
        a = 2 * math.pi * i / 12
        lines.append(f'particle minecraft:end_rod ~{_f(0.9 * math.cos(a))} ~0.2 ~{_f(0.9 * math.sin(a))} 0 1 0 {0.35 + 0.1 * (i % 3)} 0{F}')
    lines += glow(pal, 6, 'main') + glow(pal, 2, 'core', 0.4) + glow(pal, 5, 'main', 0.1) + glow(pal, 69, 'core', 0.12)
    lines += radial(pal, 70, 6, -70, 'main', 0.2)
    return lines


# ---------------------------------------------------------------- glow sprites: soft additive-looking blooms
# preset: model, full scale, grow / hold / fade ticks, billboard, end rotation, full translation,
# start scale / translation (default: a speck at the centre), scale it fades to (default: nothing)
def G(model, sc, g, h, f, bb='center', rot=None, tr=None, start_sc='0.01f,0.01f,0.01f', start_tr='0f,0f,0f', end_sc='0f,0f,0f'):
    return dict(model=model, sc=sc, g=g, h=h, f=f, bb=bb, rot=rot, tr=tr, start_sc=start_sc, start_tr=start_tr, end_sc=end_sc)


GLOW = {
    1: G('fx_glow_soft', '2.2f,2.2f,2.2f', 2, 1, 7),                 # flare
    2: G('fx_glow_soft', '4.6f,4.6f,4.6f', 2, 2, 11),                # bloom
    3: G('fx_glow_soft', '9f,9f,9f', 3, 4, 16),                      # huge bloom
    4: G('fx_glow_star', '3.4f,3.4f,3.4f', 2, 2, 8, rot='0f,0f,0.38f,0.92f'),   # spinning star glint
    5: G('fx_glow_ring_flat', '11f,1f,11f', 9, 0, 5, bb='fixed'),    # ground ring wave
    6: G('fx_glow_soft', '1.5f,10f,1.5f', 3, 6, 10, bb='vertical', tr='0f,5f,0f'),   # beam of light
    7: G('fx_glow_soft', '3.6f,3.6f,3.6f', 18, 0, 3),                # slow charge, then pops
    8: G('fx_glow_soft', '1.2f,1.2f,1.2f', 1, 1, 5),                 # hot core
    9: G('fx_glow_ring', '5f,5f,5f', 4, 0, 6),                       # halo ring facing you
    # flowing ribbons: a soft streak laid along the direction it is spawned facing, that thins away
    60: G('fx_streak', '0.42f,0.42f,2.4f', 0, 1, 6, bb='fixed', tr='0f,0f,-1.2f', start_sc='0.42f,0.42f,2.4f', start_tr='0f,0f,-1.2f', end_sc='0f,0f,2.4f'),
    61: G('fx_streak', '0.6f,0.6f,2.3f', 0, 1, 8, bb='fixed', tr='0f,0f,-1.15f', start_sc='0.6f,0.6f,2.3f', start_tr='0f,0f,-1.15f', end_sc='0f,0f,2.3f'),
    62: G('fx_streak', '0.38f,0.38f,1.4f', 0, 0, 6, bb='fixed', start_sc='0.38f,0.38f,1.4f', end_sc='0f,0f,1.4f'),
    63: G('fx_streak', '1.4f,1.4f,4f', 0, 2, 10, bb='fixed', tr='0f,0f,-2f', start_sc='1.4f,1.4f,4f', start_tr='0f,0f,-2f', end_sc='0f,0f,4f'),
    64: G('fx_streak', '0.55f,0.55f,1.6f', 0, 1, 7, bb='fixed', tr='0f,0f,-0.8f', start_sc='0.55f,0.55f,1.6f', start_tr='0f,0f,-0.8f', end_sc='0f,0f,1.6f'),
}


def streak_preset(k, length, width, grow=2, hold=1, fade=6):
    """A ribbon shot out from the spawn point along its facing, `length` blocks long (lashes, beams)."""
    L, w = length, width
    GLOW[k] = G('fx_streak', f'{w}f,{w}f,{L}f', grow, hold, fade, bb='fixed', tr=f'0f,0f,{L / 2}f',
                start_sc=f'{w}f,{w}f,0.1f', start_tr='0f,0f,0.05f', end_sc=f'0f,0f,{L}f')


# v0.6 smoothing pass: rays of light instead of loose sparks
GLOW[69] = G('fx_glow_ring_flat', '6f,1f,6f', 5, 0, 6, bb='fixed')            # fast inner ring
streak_preset(70, 2.4, 0.45, grow=3, hold=1, fade=6)                        # burst ray
GLOW[71] = G('fx_glow_soft', '0.9f,0.9f,0.9f', 1, 1, 7)                     # trailing mote (helix, auras)
streak_preset(72, 26.0, 1.5, grow=1, hold=3, fade=9)                        # boss laser, outer
streak_preset(73, 26.0, 0.55, grow=1, hold=4, fade=6)                       # boss laser, core
streak_preset(74, 24.0, 1.0, grow=2, hold=2, fade=8)                        # boss beam
streak_preset(75, 3.6, 0.5, grow=6, hold=0, fade=6)                         # shockwave ground ray
GLOW[76] = G('fx_streak', '1.0f,1.0f,3.6f', 0, 1, 8, bb='fixed', tr='0f,0f,-1.8f', start_sc='1.0f,1.0f,3.6f',
             start_tr='0f,0f,-1.8f', end_sc='0f,0f,3.6f')                   # wake of light off a big body


def radial(pal, k, n, pitch=0.0, tone='main', y=0.0, phase=0.0):
    """n ribbons (preset k) fanned out evenly around the point, tilted by pitch (negative = upward)."""
    out = []
    for i in range(n):
        yaw = round(phase + 360.0 * i / n, 1)
        lines = glow(pal, k, tone, y, orient=True)
        out.append(f'execute rotated {yaw} {pitch} run ' + lines[0])
        out.append(f'execute rotated {yaw} {pitch} run ' + lines[1])
        out += lines[2:]
    return out


def glow(pal, k, tone='main', y=0.0, at=None, orient=False, prefix=''):
    """Summon a glow sprite (preset k) tinted with a palette tone; animated by vfx/glow_tick.
    orient: turn it to the current execution rotation (for ribbons). prefix: an execute chain for the summon."""
    g = GLOW[k]
    col = PAL[pal][tone] if isinstance(tone, str) else tone
    pos = at or (f'~ ~{_f(y)} ~' if y else '~ ~ ~')
    out = [f'{prefix}summon minecraft:item_display {pos} {{Tags:["ip.glow","ip.gnew"],billboard:"{g["bb"]}",item_display:"none",'
           f'brightness:{{sky:15,block:15}},view_range:2f,teleport_duration:0,item:{{id:"minecraft:music_disc_far",count:1,components:{{'
           f'"minecraft:item_model":"ip:{g["model"]}","minecraft:custom_model_data":{{colors:[{col}]}}}}}},'
           f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[{g["start_tr"]}],scale:[{g["start_sc"]}]}}}}']
    if orient:
        out.append('execute as @e[type=minecraft:item_display,tag=ip.gnew] positioned as @s run tp @s ~ ~ ~ ~ ~')
    return out + [f'scoreboard players set @e[type=minecraft:item_display,tag=ip.gnew] ip.vk {k}',
                  'scoreboard players set @e[type=minecraft:item_display,tag=ip.gnew] ip.va 0',
                  'tag @e[type=minecraft:item_display,tag=ip.gnew] remove ip.gnew']


def glow_fns(dp):
    dp.fn('vfx/glow_tick', ['scoreboard players add @s ip.va 1'] +
          [f'execute if score @s ip.vk matches {k} run return run function ip:vfx/glow_k{k}' for k in GLOW] + ['kill @s'])
    for k, gp in GLOW.items():
        g, h, f = gp['g'], gp['h'], gp['f']
        full = f'scale:[{gp["sc"]}]' + (f',left_rotation:[{gp["rot"]}]' if gp['rot'] else '') + (f',translation:[{gp["tr"]}]' if gp['tr'] else '')
        dp.fn(f'vfx/glow_k{k}', [
            f'execute if score @s ip.va matches 1 run data merge entity @s {{start_interpolation:0,interpolation_duration:{g},transformation:{{{full}}}}}',
            f'execute if score @s ip.va matches {1 + g + h} run data merge entity @s {{start_interpolation:0,interpolation_duration:{f},transformation:{{scale:[{gp["end_sc"]}]}}}}',
            f'execute if score @s ip.va matches {2 + g + h + f}.. run kill @s',
        ])


# ---------------------------------------------------------------- datapack functions
def build(dp):
    # one-shot effects, one function per palette
    for pal, c in PAL.items():
        dp.fn(f'vfx/burst/{pal}', burst_lines(pal))
        dp.fn(f'vfx/big/{pal}', big_lines(pal))
        dp.fn(f'vfx/pillar/{pal}', pillar_lines(pal))
        # animated: an expanding ground shockwave and a rising double helix
        dp.fn(f'vfx/shock/{pal}', vel_ring('minecraft:end_rod', 8, 0.32, r=0.4, y=0.2) + glow(pal, 5, 'main', 0.15)
              + glow(pal, 69, 'core', 0.16) + glow(pal, 1, 'core', 0.3) + radial(pal, 75, 8, 0, 'main', 0.18, phase=11))
        dp.fn(f'vfx/helix/{pal}', [
            'summon minecraft:marker ~ ~0.1 ~ {Tags:["ip.vfx","ip.vnew"]}',
            f'scoreboard players set @e[type=minecraft:marker,tag=ip.vnew] ip.vp {PAL_ID[pal]}',
            'scoreboard players set @e[type=minecraft:marker,tag=ip.vnew] ip.vk 2',
            'scoreboard players set @e[type=minecraft:marker,tag=ip.vnew] ip.va 0',
            'tag @e[type=minecraft:marker,tag=ip.vnew] remove ip.vnew',
        ])
        # shockwave rings: radius grows each tick, the colour cools from core to deep
        for k in range(1, 8):
            r = 0.5 + 0.6 * k
            n = 10 + 4 * k
            col = dct(c['core'] if k < 4 else c['main'], c['main'] if k < 4 else c['deep'], round(1.5 - 0.08 * k, 2))
            lines = ring(col, n, r, phase=0.2 * k)
            if k in (2, 5):
                lines += ring(spell(c['main'], 0.4), n // 2, r)
            dp.fn(f'vfx/shock_ring/{pal}_{k}', lines)
        dp.fn(f'vfx/shock_emit/{pal}', [f'execute if score @s ip.va matches {k} run return run function ip:vfx/shock_ring/{pal}_{k}'
                                         for k in range(1, 8)])
        dp.fn(f'vfx/helix_emit/{pal}',
              glow(pal, 71, 'main', at='^0.85 ^ ^', prefix='execute rotated as @s run ')
              + glow(pal, 71, 'core', at='^-0.85 ^ ^', prefix='execute rotated as @s run ')
              + [f'execute if score #t5 ip.var matches 0 rotated as @s run particle {spell(c["acc"], 0.5)} ^ ^ ^ 0.2 0.1 0.2 0 1{F}'])
        # streaks of light pulled into the caster (a charge-up); runs as an entity
        dp.fn(f'vfx/charge/{pal}', [
            'execute store result score #vy ip.t run data get entity @s Pos[1] 100',
            'scoreboard players add #vy ip.t 130',
            'execute store result storage ip:vfx c.y double 0.01 run scoreboard players get #vy ip.t',
            'data modify storage ip:vfx c.x set from entity @s Pos[0]',
            'data modify storage ip:vfx c.z set from entity @s Pos[2]',
            f'function ip:vfx/charge_m/{pal} with storage ip:vfx c',
            f'particle {spell(c["main"], 1.0)} ~ ~1.3 ~ 0.6 0.6 0.6 0 10{F}',
        ] + glow(pal, 7, 'main', 1.3) + glow(pal, 8, 'core', 1.3))
        pts = []
        for i in range(16):
            # points spread over a sphere (golden spiral), radius 3.2, centred 1.3 up
            yy = 1 - 2 * (i + 0.5) / 16
            rr = math.sqrt(1 - yy * yy)
            a = i * 2.39996
            x, y, z = 3.2 * rr * math.cos(a), 1.3 + 3.2 * yy, 3.2 * rr * math.sin(a)
            col = c['main'] if i % 3 else c['core']
            pts.append(f'$particle minecraft:trail{{target:[$(x)d,$(y)d,$(z)d],color:{col},duration:{12 + i % 5}}} '
                       f'~{_f(x)} ~{_f(y)} ~{_f(z)} 0 0 0 0 1{F}')
        dp.fn(f'vfx/charge_m/{pal}', pts)

    # ---- fake lightning: a jagged bolt from the sky, a flash and a ring of sparks (no fire, no real bolt)
    import random as _r
    for v in range(3):
        rnd = _r.Random(900 + v)
        x = z = 0.0
        pts = []
        y = 14.0
        while y > 0:
            pts.append((x, y, z))
            x += rnd.uniform(-0.45, 0.45)
            z += rnd.uniform(-0.45, 0.45)
            x *= 0.85
            z *= 0.85
            y -= 0.5
        pts.append((0.0, 0.1, 0.0))
        lines = []
        for i, (x, y, z) in enumerate(pts):
            at = f'~{_f(x)} ~{_f(y)} ~{_f(z)}'
            lines.append(f'particle {dct(0xFFFFFF, 0xA8C8FF, 1.5)} {at} 0.02 0.02 0.02 0 2{F}')
            if i % 3 == 0:
                lines.append(f'particle minecraft:electric_spark {at} 0.1 0.1 0.1 0.05 2{F}')
            if i % 4 == 1:
                lines.append(f'particle {dust(0x7FB2FF, 2.4)} {at} 0.05 0.05 0.05 0 1{F}')
        dp.fn(f'vfx/bolt_{v}', lines)
    dp.fn('vfx/bolt', [
        'execute store result score #bv ip.t run random value 0..2',
    ] + [f'execute if score #bv ip.t matches {v} run function ip:vfx/bolt_{v}' for v in range(3)] + [
        p(flash(0xCFE0FF), 0, 0.5, 0, 0, 1),
        p('minecraft:electric_spark', 1.2, 0.3, 1.2, 0.5, 40, '~ ~0.4 ~'),
        p(dust(0xFFFFFF, 2.0), 0.6, 0.2, 0.6, 0, 10, '~ ~0.2 ~'),
        'function ip:vfx/shock/tempest',
        'playsound minecraft:entity.lightning_bolt.thunder weather @a[distance=..64] ~ ~ ~ 0.7 1.3',
        'playsound minecraft:entity.lightning_bolt.impact hostile @a ~ ~ ~ 1 1.1',
    ])

    # ---- animated effects: ip.vk 1 = shockwave, 2 = helix, 3 = label
    glow_fns(dp)
    dp.fn('vfx/tick', [
        'scoreboard players add @s ip.va 1',
        'execute if score @s ip.vk matches 1 run return run function ip:vfx/shock_tick',
        'execute if score @s ip.vk matches 2 run return run function ip:vfx/helix_tick',
        'execute if score @s ip.vk matches 3 run return run function ip:vfx/label_tick',
        'kill @s',
    ])
    dp.fn('vfx/shock_tick', ['execute if score @s ip.va matches 8.. run return run kill @s'] + [
        f'execute if score @s ip.vp matches {i} run return run function ip:vfx/shock_emit/{pal}' for pal, i in PAL_ID.items()])
    dp.fn('vfx/helix_tick', [
        'execute if score @s ip.va matches 26.. run return run kill @s',
        'tp @s ~ ~0.09 ~ ~28 0',
    ] + [f'execute if score @s ip.vp matches {i} at @s run return run function ip:vfx/helix_emit/{pal}'
         for pal, i in PAL_ID.items()])
    # labels: pop in, settle, rise slowly, fade out
    dp.fn('vfx/label_tick', [
        'execute if score @s ip.va matches 2 run data merge entity @s {start_interpolation:0,interpolation_duration:4,'
        'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.35f,1.35f,1.35f]}}',
        'execute if score @s ip.va matches 6 run data merge entity @s {start_interpolation:0,interpolation_duration:5,'
        'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.0f,1.0f,1.0f]}}',
        'tp @s ~ ~0.018 ~',
        'execute if score @s ip.va matches 40 run data merge entity @s {start_interpolation:0,interpolation_duration:10,text_opacity:20}',
        'execute if score @s ip.va matches 50.. run kill @s',
    ])
    for key, comp in LABELS.items():
        dp.fn(f'vfx/label/{key}', [
            'summon minecraft:text_display ~ ~1.4 ~ {Tags:["ip.vfx","ip.vnew"],billboard:"center",background:0,'
            'shadow:1b,brightness:{sky:15,block:15},teleport_duration:2,'
            f'text:{js(comp)},'
            'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.2f,0.2f,0.2f]}}',
            'scoreboard players set @e[type=minecraft:text_display,tag=ip.vnew] ip.vk 3',
            'scoreboard players set @e[type=minecraft:text_display,tag=ip.vnew] ip.va 0',
            'tag @e[type=minecraft:text_display,tag=ip.vnew] remove ip.vnew',
        ])
