"""v0.8.1: the other two Mythic bosses, fought in the Mythic Sea like Hringorm.

  Kerys, the Many-Armed (Greek)     a giant squid that rules a drowned temple under white sea cliffs, after the
                                    six-headed horror of the strait. Tentacle Sweep, Ink Night, Drag Under;
                                    at half health "Six Heads": more arms, two waves of ink.
  Timingila, the Whale-King (after  a whale-kraken in temple gold, the fish so vast it swallows whales. Swallow,
  the Timingila of Hindu tales)     Golden Rings, Whirlpool; at half health the sun goes dark.

Both are display bodies riding an invisible hitbox (the v0.7 boss pattern), floating on the water.
Every attack is marked on the water first; the big ones leave an Opening.
"""
import sys_vfx as V
import sys_mythic as M
from core import js, t
from sys_fx import payload, projectile, PROJ_PAL, PAYLOAD_PAL
from sys_creatures import BOSS_EVERYDAY, _ev, _v
from sys_bosses import BOSSES, LINES, PRESS, FLOATERS, announce, shout
from sys_bosses2 import (PARTS, BODY, HURT, GS, P, spawn_fns, zombie_summon, attrs, common_tick, base_fns, phase2_fn,
                         opening, model, hover_fns, aim_nearest)

HP = 1000
BOSSES.update({
    'kerys': dict(name='Kerys', title='The Many-Armed', hp=HP, color='light_purple',
                  phases=['The Strait', 'Six Heads'], phase2=50,
                  tip=('Boss catches with the Mythcaller Rod (Mythbound), anywhere',
                       'Heart of the Deep, Kerys Ink-Beaks, Hilt of Kerys (1 in 3)',
                       'Stand between the red lanes of her Sweep. Leave the ink circles. Hit her when she drags.')),
    'timingila': dict(name='Timingila', title='The Whale-King', hp=HP, color='gold',
                      phases=['The Golden Wheel', 'The Swallowed Sun'], phase2=50,
                      tip=('Boss catches with the Mythcaller Rod (Mythbound), anywhere',
                           'Swallowed Sun, Gilded Tusks, Blade of Timingila (1 in 3)',
                           'Dodge the Swallow, then strike its open maw. Stand between the Golden Rings.')),
})
FLOATERS.update({'kerys', 'timingila'})
V.BOSS_PAL.update({'kerys': 'venom', 'timingila': 'gold'})
BODY.update({'kerys': ('kerys_body', 3.2, -1.2), 'timingila': ('timingila_body', 3.6, -1.6)})
# v0.8.5: the whale's head reaches ~5 blocks ahead of its hitbox and its tail ~5 behind; the squid's arms reach
# ~3 ahead. Boxes cover what the player sees (positions are from the body model, at the water line).
PARTS.update({'timingila': [(3.3, 0, -3.5, 3.8, 3.6), (-3.4, 0, -3.5, 3.6, 3.4)],
              'kerys': [(2.2, 0, -3.0, 3.0, 3.4)]})
HURT.update({'kerys': ('minecraft:entity.squid.hurt', 0.4), 'timingila': ('minecraft:entity.ravager.hurt', 0.5)})
LINES.update({
    'kerys': dict(intro='Little boats. Little bones. The strait has room for both.',
                  phase1='Six heads, six hungers. Did you think I had only one?',
                  low='The strait... was always... mine...', defeat='Let the cliffs... keep my name...',
                  taunts=['Every sailor chose: me, or the whirlpool. You chose me.', 'My arms remember every ship.',
                          'Swim faster, little one.'],
                  voice=('minecraft:entity.squid.ambient', 0.4)),
    'timingila': dict(intro='I HAVE SWALLOWED WHALES. I HAVE SWALLOWED KINGS. COME CLOSER.',
                      phase1='THE SUN ITSELF WILL FIT IN MY MOUTH.',
                      low='THE WHEEL... TURNS... WITHOUT ME...', defeat='EVEN THE GREATEST FISH... RETURNS TO THE SEA...',
                      taunts=['THE GOLD ON MY BROW WAS A TEMPLE ONCE.', 'YOU ARE A CRUMB IN THE SEA.', 'TURN, WHEEL. TURN.'],
                      voice=('minecraft:entity.ravager.roar', 0.4)),
})
PRESS.update({
    'kerys': (26, 'ip:kerys_ink', 0.8, 'minecraft:squid_ink', 40, (30, 22, 16), 1, ['siren_thrall', 'deep_lurker'], 5, 'venom'),
    'timingila': (27, 'ip:gold_disc', 0.85, 'minecraft:wax_on', 45, (30, 22, 16), 2, ['angler', 'tempest_eel'], 5, 'gold'),
})
for _b in ('kerys', 'timingila'):
    _p = PRESS[_b]
    projectile(_p[0], _p[1], _p[2], 1.0, 40, _p[3], f'ip:boss/press/hit_{_b}')
    PROJ_PAL[_p[0]] = _p[9]
PAYS = {45: ('kerys/lash', 'venom'), 46: ('kerys/ink_hit', 'ink'), 47: ('kerys/drag_hit', 'venom'),
        48: ('timingila/swallow_hit', 'gold'), 49: ('timingila/ring_hit', 'gold'), 50: ('timingila/whirl_hit', 'gold')}
for _pid, (_fn, _pal) in PAYS.items():
    payload(_pid, f'ip:boss/{_fn}')
    PAYLOAD_PAL[_pid] = _pal
BOSS_EVERYDAY.update({
    'kerys': [_ev([_v('diamond', (3, 6))], 1.0), _ev([_v('experience_bottle', (8, 14))], 1.0),
              _ev([_v('glow_ink_sac', (8, 16))], 1.0), _ev([_v('heart_of_the_sea')], 0.5),
              _ev([_v('enchanted_golden_apple')], 0.08)],
    'timingila': [_ev([_v('diamond', (3, 6))], 1.0), _ev([_v('experience_bottle', (8, 14))], 1.0),
                  _ev([_v('gold_block', (2, 5))], 1.0), _ev([_v('heart_of_the_sea')], 0.5),
                  _ev([_v('enchanted_golden_apple')], 0.08)],
})
M.register('kerys', 'cliffs', (0, 0, -16))
M.register('timingila', 'rings', (0, 0, -18))

MYTH_TAGS = ['ip.mythic', 'ip.mnewb']


def build(dp):
    kerys(dp)
    timingila(dp)
    loot(dp)


def hit_line(B, name, reach, width):
    """A payload that hits everyone along the warning line it was drawn on (runs as the line's fill)."""
    return [f'execute rotated as @s positioned ^ ^ ^{d} as @a[distance=..{width},tag=!ip.beamd,{GS}] run function {B}/{name}_player'
            for d in range(1, reach, 2)] + ['tag @a[tag=ip.beamd] remove ip.beamd']


# ====================================================================== Kerys
def kerys(dp):
    bid, B = 'kerys', 'ip:boss/kerys'
    spawn_fns(dp, bid, zombie_summon(bid, HP, attrs(HP, 10, 3.0, speed=0.001, armor=14), y=0,
                                     extra='NoGravity:1b,', tags=MYTH_TAGS))
    hover_fns(dp, bid, 0.3, 1.2, 9, 14, 0.12)
    base_fns(dp, bid, ['sweep', 'ink', 'drag'], [(1, 40), (2, 35), (3, 25)], [(1, 40), (2, 35), (3, 25)],
             (50, 30), pre=common_tick(bid, bob=0.12) + [f'function {B}/hover'], move=[f'function {B}/drift'],
             end_extra=[model('kerys_body')], rng=40)
    # ---- Tentacle Sweep: red lanes fan out toward the nearest angler, then the arms slam down along them
    dp.fn(f'boss/{bid}/sweep', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/sweep_start',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 22 run function {B}/sweep_lanes2',
        f'execute if score @s ip.cd3 matches 26 run function {B}/sweep_slam',
        f'execute if score @s ip.cd3 matches 46 run function {B}/sweep_slam',
        f'execute if score @s ip.cd3 matches 60.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/sweep_start', announce('Kerys', 'Tentacle Sweep!', 'light_purple') + aim_nearest() + [
        model('kerys_spread'), 'scoreboard players operation #u ip.t = @s ip.uid'] +
        [f'execute rotated ~{a} 0 run function ip:fx/line {{w:3.0,l:26.0,h:13.0,l100:2600,d:26,p:45}}' for a in (-40, -15, 15, 40)] +
        ['playsound minecraft:entity.squid.squirt hostile @a[distance=..48] ~ ~ ~ 2 0.5'])
    dp.fn(f'boss/{bid}/sweep_lanes2', ['scoreboard players operation #u ip.t = @s ip.uid'] + aim_nearest() +
          [f'execute rotated ~{a} 0 run function ip:fx/line {{w:3.0,l:26.0,h:13.0,l100:2600,d:24,p:45}}' for a in (-55, -27, 0, 27, 55)])
    dp.fn(f'boss/{bid}/sweep_slam', ['playsound minecraft:entity.generic.splash hostile @a[distance=..48] ~ ~ ~ 2 0.5',
                                     'playsound minecraft:entity.ravager.attack hostile @a[distance=..48] ~ ~ ~ 1.5 0.6'])
    dp.fn(f'boss/{bid}/lash', hit_line(B, 'lash', 26, 1.8) + [
        'execute rotated as @s positioned ^ ^ ^8 run particle minecraft:splash ~ ~0.3 ~ 1 0.2 6 0.3 60 force @a[distance=..48]'])
    dp.fn(f'boss/{bid}/lash_player', ['tag @s add ip.beamd', 'scoreboard players set #base ip.t 120',
                                      'function ip:util/sea_hit', 'function ip:util/knock_up'])
    # ---- Ink Night: the light goes; ink circles bloom under everyone
    dp.fn(f'boss/{bid}/ink', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/ink_start',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 30 run function {B}/ink_mark',
        f'execute if score @s ip.cd3 matches 2..40 run particle minecraft:squid_ink ~ ~1.5 ~ 2 1 2 0.05 6 force @a[distance=..48]',
        f'execute if score @s ip.cd3 matches 70.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/ink_start', announce('Kerys', 'Ink Night!', 'dark_purple') + [
        f'effect give @a[distance=..40,tag=!ip.dark_immune,{GS}] minecraft:darkness 5 0 true',
        'playsound minecraft:entity.glow_squid.squirt hostile @a[distance=..48] ~ ~ ~ 2 0.5',
        f'function {B}/ink_mark'])
    dp.fn(f'boss/{bid}/ink_mark', ['scoreboard players operation #u ip.t = @s ip.uid',
                                   f'execute at @a[distance=..40,{GS}] run function ip:fx/circle {{s:4.5,s100:450,d:28,p:46}}'])
    dp.fn(f'boss/{bid}/ink_hit', ['scoreboard players set #base ip.t 100', 'function ip:util/hit_radius {r:4.5}',
                                  f'effect give @a[distance=..4.5,tag=!ip.dark_immune,{GS}] minecraft:blindness 2 0',
                                  'particle minecraft:squid_ink ~ ~0.5 ~ 2 0.4 2 0.05 50 force @a[distance=..48]'])
    # ---- Drag Under: an arm wraps round one angler's spot; still there when it closes, they are dragged in.
    # Either way she is left stretched out and open.
    dp.fn(f'boss/{bid}/drag', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/drag_start',
        f'execute if score @s ip.cd3 matches 32 run function {B}/drag_open',
        f'execute if score @s ip.cd3 matches 92.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/drag_start', announce('Kerys', 'Drag Under!', 'light_purple') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        f'execute at @r[distance=..40,{GS}] run function ip:fx/circle {{s:3.5,s100:350,d:30,p:47}}',
        f'execute if score @s ip.phase matches 1.. at @r[distance=..40,{GS}] run function ip:fx/circle {{s:3.5,s100:350,d:30,p:47}}',
        'playsound minecraft:entity.squid.ambient hostile @a[distance=..48] ~ ~ ~ 2 0.4'])
    dp.fn(f'boss/{bid}/drag_hit', [
        'scoreboard players set #base ip.t 90', 'function ip:util/hit_radius {r:3.5}',
        f'tag @a[distance=..3.5,{GS}] add ip.pulled', f'scoreboard players set @a[distance=..3.5,{GS}] ip.pull 20',
        f'effect give @a[distance=..3.5,{GS}] minecraft:slowness 3 2',
        'particle minecraft:splash ~ ~0.5 ~ 1.5 0.5 1.5 0.2 50 force @a[distance=..48]'])
    dp.fn(f'boss/{bid}/drag_open', [model('kerys_spread')] + opening(bid, 'is stretched out!', '3'))
    phase2_fn(dp, bid, 'Six heads, six hungers!', 'light_purple', 'minecraft:entity.elder_guardian.curse')


# ====================================================================== Timingila
def timingila(dp):
    bid, B = 'timingila', 'ip:boss/timingila'
    spawn_fns(dp, bid, zombie_summon(bid, HP, attrs(HP, 12, 3.4, speed=0.001, armor=16), y=0,
                                     extra='NoGravity:1b,', tags=MYTH_TAGS))
    hover_fns(dp, bid, 0.2, 1.0, 10, 16, 0.10)
    base_fns(dp, bid, ['swallow', 'rings', 'whirl'], [(1, 35), (2, 40), (3, 25)], [(1, 35), (2, 35), (3, 30)],
             (55, 35), pre=common_tick(bid, bob=0.1) + [f'function {B}/hover', f'function {B}/sun'],
             move=[f'function {B}/drift'], end_extra=[model('timingila_body')], rng=40)
    # phase 2 "The Swallowed Sun": every 12 seconds the light is swallowed for a moment
    dp.fn(f'boss/{bid}/sun', [
        'execute if score @s ip.phase matches 0 run return 0',
        'scoreboard players operation #q ip.t = @s ip.age', 'scoreboard players operation #q ip.t %= #240 ip.var',
        'execute unless score #q ip.t matches 0 run return 0',
        f'effect give @a[distance=..40,tag=!ip.dark_immune,{GS}] minecraft:darkness 3 0 true',
        f'title @a[distance=..40] actionbar {js([t("☀ ", "gold"), t("The sun slides down its throat...", "yellow", italic=True)])}',
        'playsound minecraft:block.beacon.deactivate hostile @a[distance=..48] ~ ~ ~ 1.5 0.5',
    ])
    # ---- Swallow: a wide circle under one angler; when it fills, the Whale-King bursts up through it
    dp.fn(f'boss/{bid}/swallow', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/sw_start',
        f'execute if score @s ip.cd3 matches 2..35 at @a[tag=ip.tgtsw,limit=1] run particle minecraft:bubble_column_up ~ ~0.1 ~ 2.5 0 2.5 0.05 6 force @a[distance=..48]',
        f'execute if score @s ip.cd3 matches 36 run function {B}/sw_burst',
        f'execute if score @s ip.cd3 matches 96.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/sw_start', announce('Timingila', 'Swallow!', 'gold') + [
        'tag @a[tag=ip.tgtsw] remove ip.tgtsw', f'tag @r[distance=..40,{GS}] add ip.tgtsw',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute at @a[tag=ip.tgtsw,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["ip.swspot"]}',
        'execute at @a[tag=ip.tgtsw,limit=1] run function ip:fx/circle {s:5.0,s100:500,d:35,p:48}',
        f'title @a[tag=ip.tgtsw] actionbar {js([t("☀ ", "gold"), t("The water opens beneath you... ", "yellow"), t("RUN!", "gold", bold=True)])}',
        'playsound minecraft:entity.elder_guardian.ambient hostile @a[distance=..48] ~ ~ ~ 2 0.5'])
    dp.fn(f'boss/{bid}/sw_burst', [
        'tp @s @e[type=minecraft:marker,tag=ip.swspot,limit=1]', 'kill @e[type=minecraft:marker,tag=ip.swspot]',
        'tag @a[tag=ip.tgtsw] remove ip.tgtsw', model('timingila_maw'),
        'execute at @s run particle minecraft:splash ~ ~1 ~ 3 1 3 0.4 120 force @a[distance=..48]',
        'playsound minecraft:entity.generic.splash hostile @a[distance=..48] ~ ~ ~ 2 0.4',
        'playsound minecraft:entity.ravager.roar hostile @a[distance=..48] ~ ~ ~ 1.5 0.6',
    ] + opening(bid, '\'s maw is open!', '3'))
    dp.fn(f'boss/{bid}/swallow_hit', ['scoreboard players set #base ip.t 150', 'function ip:util/hit_radius {r:5.0}',
                                      f'execute as @a[distance=..5,{GS}] run function ip:util/knock_up'])
    # ---- Golden Rings: three rings roll outward from it; only the gaps between them are safe
    dp.fn(f'boss/{bid}/rings', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/rings_start',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 40 run function {B}/rings_mark',
        f'execute if score @s ip.cd3 matches 100.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/rings_start', announce('Timingila', 'Golden Rings!', 'gold') + [f'function {B}/rings_mark'])
    dp.fn(f'boss/{bid}/rings_mark', ['scoreboard players operation #u ip.t = @s ip.uid',
                                     'function ip:fx/circle {s:6.0,s100:600,d:24,p:49}',
                                     'function ip:fx/circle {s:12.0,s100:1200,d:36,p:49}',
                                     'function ip:fx/circle {s:18.0,s100:1800,d:48,p:49}',
                                     'playsound minecraft:block.bell.use hostile @a[distance=..48] ~ ~ ~ 2 0.5'])
    # each ring hits only the band just inside its edge (3 blocks wide)
    ring = ['scoreboard players set #base ip.t 110']
    for r in (6, 12, 18):
        ring.append(f'execute if score @s ip.hp matches {r * 100} as @a[distance=..{r},{GS}] unless entity @s[distance=..{r - 3}] run function ip:util/sea_hit')
        ring.append(f'execute if score @s ip.hp matches {r * 100} run particle minecraft:wax_on ~ ~0.4 ~ {r * 0.6} 0.1 {r * 0.6} 0 {r * 6} force @a[distance=..48]')
    dp.fn(f'boss/{bid}/ring_hit', ring + ['playsound minecraft:block.bell.resonate hostile @a[distance=..48] ~ ~ ~ 1.5 0.8'])
    # ---- Whirlpool: it drags everyone in while a red circle fills round it; get out before it closes
    dp.fn(f'boss/{bid}/whirl', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/wh_start',
        f'execute if score @s ip.cd3 matches 2..50 run function {B}/wh_pull',
        f'execute if score @s ip.cd3 matches 52 run function {B}/wh_tired',
        f'execute if score @s ip.cd3 matches 100.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/wh_start', announce('Timingila', 'Whirlpool!', 'gold') + [
        'scoreboard players operation #u ip.t = @s ip.uid', 'function ip:fx/circle {s:8.0,s100:800,d:50,p:50}',
        'playsound minecraft:block.bubble_column.whirlpool_inside hostile @a[distance=..48] ~ ~ ~ 2 0.5'])
    dp.fn(f'boss/{bid}/wh_pull', [
        f'execute as @a[distance=3..24,{GS}] at @s facing entity @e[tag=ip.b_timingila,limit=1,sort=nearest] feet run tp @s ^ ^ ^0.16',
        'particle minecraft:bubble_column_up ~ ~0.2 ~ 6 0.1 6 0.05 10 force @a[distance=..48]'])
    dp.fn(f'boss/{bid}/whirl_hit', ['scoreboard players set #base ip.t 160', 'function ip:util/hit_radius {r:8.0}',
                                    'particle minecraft:splash ~ ~0.5 ~ 4 0.5 4 0.3 120 force @a[distance=..48]'])
    dp.fn(f'boss/{bid}/wh_tired', opening(bid, 'is spent!', '2.5'))
    phase2_fn(dp, bid, 'The sun itself will fit in my mouth!', 'gold', 'minecraft:entity.ravager.roar')


# ====================================================================== loot
def loot(dp):
    from sys_creatures import item

    def pool(entries, chance=None):
        p = {'rolls': 1, 'entries': entries}
        if chance is not None:
            p['condition'] = {'type': 'minecraft:random_chance', 'chance': chance}
        return p
    for bid, gift, mat, part, extra in (('kerys', 'heart_of_deep', 'kerys_beak', 'kerys_hilt', item('ench_ink', (3, 6))),
                                        ('timingila', 'swallowed_sun', 'timingila_tusk', 'timingila_blade', item('ench_prismarine', (3, 6)))):
        dp.loot(f'bosses/{bid}', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY[bid] + [
            pool([item(gift)]),
            pool([item(mat, (3, 5))]),
            pool([item(part)], 1 / 3),
            pool([item('tidal_essence')], 0.5),
            pool([extra]),
        ]})
