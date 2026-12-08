"""v0.8 Mythic Waters: the Mythbound mark, the Mythcaller Rod's ocean bosses, the cleared-tier Tidal Wave buffs,
and the Mythic Sea: a datapack dimension where the Mythic fights happen.

The trip: when a Mythbound angler wins a Mythic Struggle in an ocean, a whirlpool opens at the hook (a trip marker),
the angler and everyone within 16 blocks are pulled under, and land in that boss's arena in the Mythic Sea.
Each boss has three arena lanes (far apart), so three fights of the same boss can run at once. The arena marker
runs the fight's frame: it calls the boss up, and when the boss falls a whirlpool takes everyone back to the exact
spot they left from. While any Mythic fight runs, keep_inventory is on, so a death there drops nothing; the player
respawns as normal and is sent back to their spot. The dimension only exists after a server restart; until then
the Mythcaller Rod's Full Tide gives a tier 4 boss and says why.
"""
import math

import arenas
import sys_vfx as V
from core import js, t, MYTHIC_SEA
from sys_base import OBJECTIVES
from sys_bosses import BOSSES

OBJECTIVES.update({'ip.mrx': 'dummy', 'ip.mry': 'dummy', 'ip.mrz': 'dummy', 'ip.mlane': 'dummy', 'ip.mwon': 'dummy',
                   'ip.mst': 'dummy', 'ip.mboss': 'dummy', 'ip.wv': 'dummy'})

DIM = 'ip:mythic_sea'
LANES = 3
SEA_Y = 63            # where you stand on the water's surface
# boss id -> (arena number, arena kind, where it rises relative to the centre)
MYTHIC = {}
# tiers and the bosses that clear them
TIER_BOSSES = {1: ['brinebeard', 'mossback'], 2: ['matriarch', 'venomfin'], 3: ['siren_queen', 'gloomjaw'],
               4: ['leviathan', 'thunderhide'], 5: ['poseidon'], 6: []}


def register(bid, kind, rise):
    MYTHIC[bid] = (len(MYTHIC) + 1, kind, rise)
    TIER_BOSSES[6].append(bid)


def centre(b, lane):
    return 4096 * b, 2048 * lane


def lanes():
    for bid, (b, kind, rise) in MYTHIC.items():
        for lane in range(LANES):
            yield bid, b, lane, 10 * b + lane, kind, rise


# ---------------------------------------------------------------- the dimension
def dimension(dp):
    sky, fog, water_fog = '#3E6FA8', '#7FB8C8', '#0C3A52'
    dp.json('data/ip/dimension_type/mythic_sea.json', {
        'ambient_light': 0.08,
        'attributes': {
            'minecraft:audio/background_music': {'default': {'max_delay': 9000, 'min_delay': 2400,
                                                             'sound': 'minecraft:music.under_water'}},
            'minecraft:gameplay/bed_rule': {'can_set_spawn': 'never', 'can_sleep': 'never',
                                            'error_message': {'text': 'The Mythic Sea never sleeps.'}},
            'minecraft:gameplay/respawn_anchor_works': False,
            # a low, gold evening sun that never sets, with stars already out
            'minecraft:visual/sun_angle': 72.0,
            'minecraft:visual/moon_angle': 252.0,
            'minecraft:visual/star_angle': 30.0,
            'minecraft:visual/star_brightness': 0.35,
            'minecraft:visual/sunrise_sunset_color': '#B0FFC06A',
            'minecraft:visual/sky_color': sky,
            'minecraft:visual/fog_color': fog,
            'minecraft:visual/cloud_color': '#B8DCEFFF',
            'minecraft:visual/cloud_height': 140.0,
            'minecraft:visual/water_fog_color': water_fog,
            'minecraft:visual/ambient_light_color': '#0A1A24',
        },
        'coordinate_scale': 1.0,
        'default_clock': 'minecraft:overworld',
        'has_ceiling': False,
        'has_ender_dragon_fight': False,
        'has_fixed_time': True,
        'has_skylight': True,
        'height': 256,
        'infiniburn': '#minecraft:infiniburn_overworld',
        'logical_height': 256,
        'min_y': 0,
        'monster_spawn_block_light_limit': 0,
        'monster_spawn_light_level': 0,
        'timelines': '#ip:in_mythic_sea',
    })
    dp.json('data/ip/tags/timeline/in_mythic_sea.json', {'values': ['#minecraft:universal']})
    dp.json('data/ip/worldgen/biome/mythic_sea.json', {
        'attributes': {
            'minecraft:gameplay/natural_mob_spawns': {'argument': {'spawn_costs': {}, 'spawns_by_category': {
                k: [] for k in ('ambient', 'axolotls', 'creature', 'misc', 'monster', 'underground_water_creature',
                                'water_ambient', 'water_creature')}}, 'modifier': 'overlay'},
            'minecraft:visual/sky_color': sky,
            'minecraft:visual/fog_color': fog,
            'minecraft:visual/water_fog_color': water_fog,
        },
        'carvers': [],
        'downfall': 0.4,
        'effects': {'water_color': '#2FB8C8'},
        'features': [[] for _ in range(11)],
        'has_precipitation': False,
        'temperature': 0.6,
    })
    # sea floor at y 40, water up to 62 (you stand on y 63), endless in every direction
    dp.json('data/ip/dimension/mythic_sea.json', {
        'type': 'ip:mythic_sea',
        'generator': {'type': 'minecraft:flat', 'settings': {
            'biome': 'ip:mythic_sea', 'features': False, 'lakes': False, 'structure_overrides': [],
            'layers': [{'block': 'minecraft:bedrock', 'height': 1}, {'block': 'minecraft:deepslate', 'height': 30},
                       {'block': 'minecraft:gravel', 'height': 4}, {'block': 'minecraft:sand', 'height': 6},
                       {'block': 'minecraft:water', 'height': 22}]}}})


# ---------------------------------------------------------------- cleared tiers and the Mythbound mark
def cleared(dp):
    lines = [f'scoreboard players set #c{n} ip.t 0' for n in TIER_BOSSES]
    for n, bosses in TIER_BOSSES.items():
        for bid in bosses:
            lines.append(f'execute if entity @s[advancements={{ip:bestiary/{bid}=true}}] run scoreboard players set #c{n} ip.t 1')
    dp.fn('mythic/cleared', lines)
    # once a second per player: the Mythbound tag and the Tidal Wave odds (#wv: the lowest roll out of 1000 that wins)
    dp.fn('mythic/player_slow', [
        'function ip:mythic/cleared',
        'scoreboard players set @s ip.wv 993',
        'execute if score #c1 ip.t matches 1 run scoreboard players remove @s ip.wv 1',
        'execute if score #c4 ip.t matches 1 run scoreboard players remove @s ip.wv 1',
        'execute if score #c5 ip.t matches 1 unless entity @s[tag=ip.mythbound] run function ip:mythic/mark',
    ] + ([  # someone who left the Mythic Sea some other way is no longer in a fight
        'execute if entity @s[tag=ip.inmyth] unless dimension ip:mythic_sea run tag @s remove ip.inmyth',
    ] if MYTHIC_SEA else []))
    dp.fn('mythic/wave_odds', [
        'scoreboard players set #wv ip.t 993',
        'execute if score @s ip.wv matches 1.. run scoreboard players operation #wv ip.t = @s ip.wv',
    ])
    head = V.grad('MYTHBOUND', 0xF4E2FF, 0x5FF2E0, bold=True)
    dp.fn('mythic/mark', [
        'tag @s add ip.mythbound',
        'title @s times 10 70 20',
        f'title @s subtitle {js(t("The Mythcaller Rod now answers you in the ocean.", "aqua"))}',
        f'title @s title {js(head)}',
        f'tellraw @a {js([t("✦ ", "light_purple"), {"selector": "@s", "color": "aqua"}, t(" is now ", "gray"), *head, t(". The Mythic Waters are open to them.", "gray")])}',
        'playsound minecraft:ui.toast.challenge_complete player @s ~ ~ ~ 1 0.8',
        'playsound minecraft:block.end_portal.spawn player @s ~ ~ ~ 0.6 1.6',
        'function ip:vfx/pillar/divine',
        'function ip:vfx/helix/divine',
    ])


# ---------------------------------------------------------------- calling a Mythic boss
def call(dp):
    built = list(MYTHIC)
    # run as the Struggle marker at the hook; @a[tag=ip.me] is the angler; returns 1 if a trip began
    lines = [
        'execute unless score #myth ip.var matches 1 run return run function ip:mythic/no_dim',
        f'execute store result score #mb ip.t run random value 1..{len(built)}',
        # tests and operators can pick one (1 = the first Mythic boss built, and so on)
        f'execute if score #mythfix ip.var matches 1..{len(built)} run scoreboard players operation #mb ip.t = #mythfix ip.var',
        'scoreboard players set #ml ip.t -1',
    ]
    for bid, b, lane, A, kind, rise in lanes():
        lines.append(f'execute if score #mb ip.t matches {b} if score #ml ip.t matches -1 unless score #A{A} ip.var matches 1.. '
                     f'run scoreboard players set #ml ip.t {lane}')
    lines += [
        'execute if score #ml ip.t matches -1 run return run function ip:mythic/full',
        'scoreboard players operation #A ip.t = #mb ip.t',
        'scoreboard players operation #A ip.t *= #10 ip.var',
        'scoreboard players operation #A ip.t += #ml ip.t',
    ]
    lines += [f'execute if score #A ip.t matches {A} run scoreboard players set #A{A} ip.var 1' for *_, A, _k, _r in lanes()]
    lines += [
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.mtrip","ip.mnew"]}',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.mnew] ip.mlane = #A ip.t',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.mnew] ip.owner = @a[tag=ip.me,limit=1] ip.pid',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.mnew] ip.mwon = #won ip.t',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.mnew] ip.age 0',
        'tag @e[type=minecraft:marker,tag=ip.mnew] remove ip.mnew',
        'return 1',
    ]
    dp.fn('mythic/call', lines)
    dp.fn('mythic/no_dim', [
        f'tellraw @a[tag=ip.me] {js([t("🌊 ", "light_purple"), t("Something vast pulls at the line, then lets go. ", "gray"), t("The Mythic Sea opens only after the server restarts once with this pack. ", "light_purple"), t("A tier 4 boss bites instead.", "gray")])}',
        'return fail',
    ])
    dp.fn('mythic/full', [
        f'tellraw @a[tag=ip.me] {js([t("🌊 ", "light_purple"), t("Every arena for that beast is busy right now. A tier 4 boss bites instead.", "gray")])}',
        'return fail',
    ])

    # ---- per arena lane: load its chunks, check them, build it, land players, free it
    for bid, b, lane, A, kind, rise in lanes():
        X, Z = centre(b, lane)
        d = f'mythic/a/{A}'
        dp.fn(f'{d}/load', [f'execute in {DIM} run forceload add {X - 56} {Z - 56} {X + 55} {Z + 55}'])
        dp.fn(f'{d}/unload', [f'execute in {DIM} run forceload remove {X - 56} {Z - 56} {X + 55} {Z + 55}',
                              f'scoreboard players set #A{A} ip.var 0'])
        dp.fn(f'{d}/ready', [f'execute in {DIM} if loaded {X - 48} {SEA_Y} {Z - 48} if loaded {X + 47} {SEA_Y} {Z + 47} '
                             f'if loaded {X - 48} {SEA_Y} {Z + 47} if loaded {X + 47} {SEA_Y} {Z - 48} run return 1',
                             'return fail'])
        dp.fn(f'{d}/open', [
            # the arena is built the first time a lane is used (and again if its design changed)
            f'execute unless score #AB{A} ip.var matches {ARENA_VER} in {DIM} positioned {X} {SEA_Y} {Z} run function ip:mythic/arena/{kind}',
            f'scoreboard players set #AB{A} ip.var {ARENA_VER}',
            f'execute in {DIM} run summon minecraft:marker {X} {SEA_Y} {Z} {{Tags:["ip.marena","ip.mnew"]}}',
        ])
        sx, sy, sz = arenas.SPAWN[kind]
        dp.fn(f'{d}/arrive', [f'execute in {DIM} run tp @s {X + sx} {SEA_Y + sy} {Z + sz} 180 0'])
    for kind, fn in arenas.ARENAS.items():
        cmds = fn().fills()
        for c in cmds:
            p = c.split()
            vol = 1
            for i in range(3):
                vol *= abs(int(p[4 + i][1:] or 0) - int(p[1 + i][1:] or 0)) + 1
            assert vol <= 32768, c
        dp.fn(f'mythic/arena/{kind}', cmds)
    for what in ('load', 'unload', 'ready', 'open', 'arrive'):
        body = [f'execute if score #A ip.t matches {A} run return run function ip:mythic/a/{A}/{what}' for *_, A, _k, _r in lanes()]
        dp.fn(f'mythic/a_{what}', body + ['return fail'])


ARENA_VER = 1


# ---------------------------------------------------------------- the trip there
def trip(dp):
    pal = V.PAL['abyss']
    whirl = V.GLOW
    dp.fn('mythic/trip_tick', [
        'scoreboard players add @s ip.age 1',
        'scoreboard players operation #A ip.t = @s ip.mlane',
        'execute if score @s ip.age matches 1 run function ip:mythic/trip_start',
        'execute if score @s ip.age matches ..70 run function ip:mythic/trip_fx',
        'execute if score @s ip.age matches 70.. run function ip:mythic/trip_go',
    ])
    head = V.grad('THE SEA DRAGS YOU UNDER', 0xF4E2FF, 0x5FF2E0, bold=True)
    dp.fn('mythic/trip_start', [
        'function ip:mythic/a_load',
        'function ip:mythic/keep_on',
        # the angler, wherever they stand, and everyone within 16 blocks who is not already on a trip
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @a if score @s ip.pid = #o ip.t run tag @s add ip.mgo_n',
        'tag @a[distance=..16,gamemode=!spectator,tag=!ip.mgo,tag=!ip.inmyth] add ip.mgo_n',
        'execute as @a[tag=ip.mgo_n] run function ip:mythic/depart',
        'title @a[tag=ip.mgo] times 10 50 10',
        f'title @a[tag=ip.mgo] subtitle {js(t("Hold your breath...", "aqua", italic=True))}',
        f'title @a[tag=ip.mgo] title {js(head)}',
        'playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..48] ~ ~ ~ 1.4 0.5',
        'playsound minecraft:block.end_portal.spawn hostile @a[distance=..48] ~ ~ ~ 1 0.6',
        'function ip:vfx/pillar/abyss',
        'function ip:vfx/shock/abyss',
    ])
    dp.fn('mythic/depart', [
        'tag @s remove ip.mgo_n',
        'tag @s add ip.mgo',
        'scoreboard players operation @s ip.mlane = #A ip.t',
        'execute store result score @s ip.mrx run data get entity @s Pos[0] 10',
        'execute store result score @s ip.mry run data get entity @s Pos[1] 10',
        'execute store result score @s ip.mrz run data get entity @s Pos[2] 10',
        'effect give @s minecraft:slowness 4 3 true',
        'effect give @s minecraft:resistance 5 4 true',
    ])
    # the whirlpool: rings of light shrinking into the hook, ribbons spiralling in, the sea churning
    V.GLOW[82] = V.G('fx_glow_ring_flat', '0.6f,1f,0.6f', 16, 0, 3, bb='fixed', start_sc='12f,1f,12f')
    V.streak_preset(83, 6.0, 0.7, grow=4, hold=2, fade=8)
    fx = ['execute if score @s ip.age matches 1.. if score #t5 ip.var matches 0 run function ip:mythic/whirl_ring']
    for q in range(4):
        fx.append(f'execute if score #t5 ip.var matches {q + 1} run function ip:mythic/whirl_spin{q}')
    fx += [
        'execute if score #t5 ip.var matches 0 run particle minecraft:bubble_column_up ~ ~0.2 ~ 2.5 0.2 2.5 0.15 20 force @a[distance=..48]',
        'execute if score #t5 ip.var matches 2 run particle minecraft:splash ~ ~0.4 ~ 3.5 0.2 3.5 0.3 30 force @a[distance=..48]',
        'execute if score @s ip.age matches 1 run playsound minecraft:block.bubble_column.whirlpool_inside hostile @a[distance=..48] ~ ~ ~ 2 0.5',
        'execute if score @s ip.age matches 25 run playsound minecraft:block.bubble_column.whirlpool_inside hostile @a[distance=..48] ~ ~ ~ 2 0.6',
        'execute if score @s ip.age matches 40 run effect give @a[tag=ip.mgo] minecraft:darkness 4 0 true',
        'execute if score @s ip.age matches 48 run playsound minecraft:ambient.underwater.enter hostile @a[tag=ip.mgo] ~ ~ ~ 1.5 0.7',
        'execute if score @s ip.age matches 55 run effect give @a[tag=ip.mgo] minecraft:blindness 3 0 true',
    ]
    dp.fn('mythic/trip_fx', fx)
    dp.fn('mythic/whirl_ring', V.glow('abyss', 82, 'main', 0.15) + V.glow('abyss', 82, 'acc', 0.18, prefix=''))
    for q in range(4):
        dp.fn(f'mythic/whirl_spin{q}', V.radial('abyss', 83, 5, 4, 'main', 0.3, phase=q * 18.0))
    dp.fn('mythic/trip_go', [
        'execute unless function ip:mythic/a_ready run return run function ip:mythic/trip_wait',
        'function ip:mythic/a_open',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.mnew] ip.mlane = @s ip.mlane',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.mnew] ip.owner = @s ip.owner',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.mnew] ip.mwon = @s ip.mwon',
        # if a player has no spot of their own, they go back to where the whirlpool opened
        'execute store result score @e[type=minecraft:marker,tag=ip.mnew] ip.mrx run data get entity @s Pos[0] 10',
        'execute store result score @e[type=minecraft:marker,tag=ip.mnew] ip.mry run data get entity @s Pos[1] 10',
        'execute store result score @e[type=minecraft:marker,tag=ip.mnew] ip.mrz run data get entity @s Pos[2] 10',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.mnew] ip.age 0',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.mnew] ip.mst 0',
        'tag @e[type=minecraft:marker,tag=ip.mnew] remove ip.mnew',
        'execute as @a[tag=ip.mgo] if score @s ip.mlane = #A ip.t run function ip:mythic/arrive',
        'kill @s',
    ])
    # the arena's chunks are still loading: wait (up to 20 seconds, then give up and give the Full Tide back)
    dp.fn('mythic/trip_wait', [
        'scoreboard players remove @s ip.age 1',
        'scoreboard players add @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 400.. run function ip:mythic/trip_abort',
    ])
    dp.fn('mythic/trip_abort', [
        'function ip:mythic/a_unload',
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @a if score @s ip.pid = #o ip.t run scoreboard players set @s ip.tide 1000',
        f'tellraw @a[tag=ip.mgo] {js([t("🌊 ", "light_purple"), t("The Mythic Sea would not open. Your Full Tide is back.", "gray")])}',
        'execute as @a[tag=ip.mgo] if score @s ip.mlane = #A ip.t run function ip:mythic/forget',
        'kill @s',
    ])
    land = V.grad('THE MYTHIC SEA', 0xF4E2FF, 0x5FF2E0, bold=True)
    dp.fn('mythic/arrive', [
        'ride @s dismount',
        'function ip:mythic/a_arrive',
        'tag @s remove ip.mgo',
        'tag @s add ip.inmyth',
        'effect clear @s minecraft:blindness',
        'effect clear @s minecraft:slowness',
        'effect give @s minecraft:darkness 2 0 true',
        'effect give @s minecraft:resistance 4 4 true',
        'title @s times 10 50 15',
        f'title @s subtitle {js(t("Something stirs under the water...", "aqua", italic=True))}',
        f'title @s title {js(land)}',
        'execute at @s run playsound minecraft:ambient.underwater.exit player @s ~ ~ ~ 1.5 0.6',
        'execute at @s run playsound minecraft:block.conduit.activate player @s ~ ~ ~ 1 0.6',
    ])


# ---------------------------------------------------------------- the arena: calls the boss, watches the fight, sends everyone home
def arena(dp):
    dp.fn('mythic/arena_tick', [
        'scoreboard players add @s ip.age 1',
        'scoreboard players operation #A ip.t = @s ip.mlane',
        'execute if score @s ip.mst matches 0 run function ip:mythic/arena_intro',
        'execute if score @s ip.mst matches 1 if score #t10 ip.var matches 0 run function ip:mythic/arena_watch',
        'execute if score @s ip.mst matches 2 run function ip:mythic/arena_won',
        'execute if score @s ip.mst matches 3.. run function ip:mythic/arena_close',
    ])
    intro = [
        'execute if score @s ip.age matches 1 run playsound minecraft:ambient.underwater.loop.additions.ultra_rare hostile @a[distance=..64] ~ ~ ~ 2 0.5',
        'execute if score @s ip.age matches 30 run function ip:mythic/arena_call',
    ]
    dp.fn('mythic/arena_intro', intro)
    # the boss rises at its own spot; it is told its lane, the angler and whether the Struggle was won
    call = ['scoreboard players set @s ip.mst 1',
            'scoreboard players operation #me ip.t = @s ip.owner',
            'scoreboard players operation #won ip.t = @s ip.mwon',
            'execute as @a if score @s ip.pid = #me ip.t run tag @s add ip.me']
    for bid, (b, kind, rise) in MYTHIC.items():
        rx, ry, rz = rise
        call.append(f'execute if score #A ip.t matches {10 * b}..{10 * b + LANES - 1} positioned ~{rx} ~{ry} ~{rz} '
                    f'run function ip:boss/{bid}/spawn')
    call += ['scoreboard players operation @e[tag=ip.boss,tag=ip.mnewb] ip.mlane = #A ip.t',
             'scoreboard players operation @s ip.mboss = @e[tag=ip.boss,tag=ip.mnewb,limit=1] ip.uid',
             'tag @e[tag=ip.mnewb] remove ip.mnewb',
             'tag @a[tag=ip.me] remove ip.me']
    dp.fn('mythic/arena_call', call)
    # every half second: is the boss still here?
    dp.fn('mythic/arena_watch', [
        'scoreboard players operation #u ip.t = @s ip.mboss',
        'scoreboard players set #f ip.t 0',
        'execute as @e[tag=ip.boss] if score @s ip.uid = #u ip.t run scoreboard players set #f ip.t 1',
        # gone without a word (killed by a command): close
        'execute if score #f ip.t matches 0 run scoreboard players set @s ip.mst 3',
    ])
    home = V.grad('The way home opens', 0xF4E2FF, 0x5FF2E0, bold=True)
    V.GLOW[84] = V.G('fx_glow_ring_flat', '5f,1f,5f', 6, 6, 8, bb='fixed', start_sc='0.5f,1f,0.5f')
    dp.fn('mythic/arena_won', [
        'execute if score @s ip.age matches 30 run function ip:mythic/home_open',
        'execute if score @s ip.age matches 30.. if score #t5 ip.var matches 0 run function ip:mythic/home_fx',
        'execute if score @s ip.age matches 30.. if score #t5 ip.var matches 0 run function ip:mythic/whirl_ring',
        f'execute if score @s ip.age matches 30.. as @a[distance=..2.6,tag=ip.inmyth] if score @s ip.mlane = #A ip.t run function ip:mythic/return',
        'execute if score @s ip.age matches 330.. run scoreboard players set @s ip.mst 3',
    ])
    dp.fn('mythic/home_open', [
        'title @a[distance=..96] times 5 50 15',
        f'title @a[distance=..96] subtitle {js(t("Step into the whirlpool, or wait 15 seconds.", "aqua"))}',
        f'title @a[distance=..96] title {js(home)}',
        'playsound minecraft:block.conduit.activate hostile @a[distance=..96] ~ ~ ~ 2 1.2',
        'playsound minecraft:block.bubble_column.whirlpool_inside hostile @a[distance=..96] ~ ~ ~ 2 0.8',
        'function ip:vfx/pillar/divine',
    ])
    dp.fn('mythic/home_fx', V.glow('divine', 84, 'main', 0.12) + [
        'particle minecraft:bubble_column_up ~ ~0.1 ~ 1.2 0.1 1.2 0.1 10 force @a[distance=..64]',
        'particle minecraft:end_rod ~ ~0.5 ~ 0.8 0.6 0.8 0.02 3 force @a[distance=..64]',
    ])
    dp.fn('mythic/arena_close', [
        # everyone still in this arena goes home (other lanes are thousands of blocks away)
        'execute as @a[distance=..160] run function ip:mythic/return',
        'execute as @e[tag=ip.boss] if score @s ip.mlane = #A ip.t run function ip:boss/leave',
        'function ip:mythic/a_unload',
        'kill @s',
    ])
    # hooks from the boss framework (run as the boss)
    dp.fn('mythic/boss_done', [
        'scoreboard players operation #A ip.t = @s ip.mlane',
        'execute as @e[type=minecraft:marker,tag=ip.marena] if score @s ip.mlane = #A ip.t run function ip:mythic/set_won',
    ])
    dp.fn('mythic/set_won', ['scoreboard players set @s ip.mst 2', 'scoreboard players set @s ip.age 0'])
    dp.fn('mythic/boss_left', [
        'scoreboard players operation #A ip.t = @s ip.mlane',
        'execute as @e[type=minecraft:marker,tag=ip.marena] if score @s ip.mlane = #A ip.t run scoreboard players set @s ip.mst 3',
    ])

    # ---- home: to the exact spot they left from (or where the whirlpool opened)
    dp.fn('mythic/return', [
        'ride @s dismount',
        'scoreboard players operation #A ip.t = @s ip.mlane',
        # no spot of their own (they came some other way): where the whirlpool opened, else the world spawn
        'tag @s add ip.mrt',
        'execute unless score @s ip.mrx = @s ip.mrx as @e[type=minecraft:marker,tag=ip.marena] if score @s ip.mlane = #A ip.t run function ip:mythic/fallback_spot',
        'tag @s remove ip.mrt',
        'execute unless score @s ip.mrx = @s ip.mrx run return run function ip:mythic/return_spawn',
        'execute store result storage ip:tmp mr.x double 0.1 run scoreboard players get @s ip.mrx',
        'execute store result storage ip:tmp mr.y double 0.1 run scoreboard players get @s ip.mry',
        'execute store result storage ip:tmp mr.z double 0.1 run scoreboard players get @s ip.mrz',
        'function ip:mythic/return_m with storage ip:tmp mr',
        'function ip:mythic/forget',
        'effect give @s minecraft:blindness 1 0 true',
        'effect give @s minecraft:resistance 3 4 true',
        'execute at @s run function ip:mythic/arrive_home_fx',
    ])
    dp.fn('mythic/return_m', ['$execute in minecraft:overworld run tp @s $(x) $(y) $(z)'])
    dp.fn('mythic/fallback_spot', [
        'scoreboard players operation @a[tag=ip.mrt,limit=1] ip.mrx = @s ip.mrx',
        'scoreboard players operation @a[tag=ip.mrt,limit=1] ip.mry = @s ip.mry',
        'scoreboard players operation @a[tag=ip.mrt,limit=1] ip.mrz = @s ip.mrz',
    ])
    # nothing to go back to: the world spawn's column, on top
    dp.fn('mythic/return_spawn', [
        'execute in minecraft:overworld run tp @s 0 320 0',
        'execute at @s run spreadplayers ~ ~ 0 1 false @s',
        'function ip:mythic/forget',
    ])
    dp.fn('mythic/forget', ['tag @s remove ip.inmyth', 'tag @s remove ip.mgo', 'tag @s remove ip.mback',
                            'scoreboard players set @s ip.mlane 0',
                            'scoreboard players reset @s ip.mrx', 'scoreboard players reset @s ip.mry',
                            'scoreboard players reset @s ip.mrz'])
    dp.fn('mythic/arrive_home_fx', V.glow('divine', 84, 'main', 0.12) + V.glow('divine', 2, 'core', 0.8) + [
        'particle minecraft:splash ~ ~0.5 ~ 0.8 0.4 0.8 0.3 60 force @a[distance=..32]',
        'particle minecraft:bubble_column_up ~ ~0.2 ~ 0.8 0.2 0.8 0.1 30 force @a[distance=..32]',
        'playsound minecraft:ambient.underwater.exit player @a[distance=..16] ~ ~ ~ 1.4 0.8',
        'playsound minecraft:entity.player.splash.high_speed player @a[distance=..16] ~ ~ ~ 1 0.9',
    ])

    # ---- deaths: keep_inventory is on while any Mythic fight runs, so nothing drops; respawn, then home
    dp.fn('mythic/died', ['tag @s remove ip.inmyth', 'tag @s add ip.mback'])
    dp.fn('mythic/back_check', [
        'execute store result score #hp ip.t run data get entity @s Health 1',
        'execute if score #hp ip.t matches 1.. run function ip:mythic/return',
    ])
    # back online inside the Mythic Sea: stay if the fight is still on, else go home
    dp.fn('mythic/rejoin', [
        'scoreboard players operation #A ip.t = @s ip.mlane',
        'scoreboard players set #f ip.t 0',
        'execute as @e[type=minecraft:marker,tag=ip.marena] if score @s ip.mlane = #A ip.t if score @s ip.mst matches ..1 run scoreboard players set #f ip.t 1',
        'execute if score #f ip.t matches 0 run function ip:mythic/return',
        'execute if score #f ip.t matches 1 run tag @s add ip.inmyth',
    ])
    # keep_inventory: remember the server's own value, turn it on, and put it back when no fight is left
    dp.fn('mythic/keep_on', [
        'execute if score #kiset ip.var matches 1 run return 0',
        'execute store result score #ki ip.var run gamerule keep_inventory',
        'scoreboard players set #kiset ip.var 1',
        'gamerule keep_inventory true',
    ])
    dp.fn('mythic/keep_check', [
        'execute unless score #kiset ip.var matches 1 run return 0',
        'execute if entity @e[type=minecraft:marker,tag=ip.mtrip] run return 0',
        'execute if entity @e[type=minecraft:marker,tag=ip.marena] run return 0',
        'execute if entity @a[tag=ip.inmyth] run return 0',
        'execute if entity @a[tag=ip.mback] run return 0',
        'execute if score #ki ip.var matches 0 run gamerule keep_inventory false',
        'scoreboard players set #kiset ip.var 0',
    ])
    dp.fn('mythic/load', [
        'scoreboard players set #myth ip.var 0',
        f'execute in {DIM} run scoreboard players set #myth ip.var 1',
    ])
    dp.fn('mythic/slow', [
        'function ip:mythic/keep_check',
    ])


# ---------------------------------------------------------------- operator helpers
def admin(dp):
    dp.fn('admin/mythbound', ['advancement grant @s only ip:bestiary/poseidon', 'function ip:mythic/player_slow'])
    # a Mythic fight right here, as if you had just won its Struggle (#mythfix picks the boss: 1 = Hringorm)
    dp.fn('admin/mythic', [
        'tag @s add ip.me',
        'scoreboard players set #won ip.t 0',
        'execute positioned ^ ^ ^3 run function ip:mythic/call',
        'tag @s remove ip.me',
    ])
    dp.fn('admin/mythic_home', ['function ip:mythic/return'])


def build(dp):
    cleared(dp)
    if not MYTHIC_SEA:
        return
    dimension(dp)
    call(dp)
    trip(dp)
    arena(dp)
    admin(dp)
