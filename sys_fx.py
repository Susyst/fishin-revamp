"""Readable attack warnings (ground circles and lines), projectiles and short-lived effects.

Warnings are flat item_display quads drawn on the ground: a static outline plus a fill that grows
until the attack lands, so players can read exactly when to move.  When the fill is full, its
payload runs at the fill's position (as the fill entity), with #u = the attacker's uid.
"""
from core import NS
from sys_base import OBJECTIVES

OBJECTIVES.update({'ip.swap': 'dummy', 'ip.k': 'dummy'})

DISPLAY_ITEM = 'id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"%s"}'
IDENT = 'translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f]'

# payload ids -> functions (filled in by creature/boss modules)
PAYLOADS = {}
# projectile kinds: id -> dict(speed, box, life, model, trail, hit_fn)
PROJECTILES = {}
# scripted effect kinds: id -> function
LIFE = {}
# the glow burst each attack lands with (palettes from sys_vfx)
PAYLOAD_PAL = {1: 'shore', 2: 'reef', 3: 'gold', 4: 'reef', 10: 'ink', 11: 'gold', 13: 'brine',
               14: 'tempest', 16: 'tempest', 17: 'brine', 23: 'gold', 24: 'divine', 25: 'gold', 26: 'tempest', 27: 'divine'}
PROJ_PAL = {1: 'ink', 2: 'blood', 3: 'reef', 4: 'abyss'}


def payload(pid, fn):
    PAYLOADS[pid] = fn


def projectile(kid, model, speed, box, life, trail, hit_fn):
    PROJECTILES[kid] = dict(model=model, speed=speed, box=box, life=life, trail=trail, hit=hit_fn)


def life(kid, fn):
    LIFE[kid] = fn


def summon_display(model, extra_tags, scale, y=0.0, extra=''):
    tags = ','.join(f'"{x}"' for x in ['ip.fx', 'ip.new'] + extra_tags)
    return (f'summon minecraft:item_display ~ ~{y} ~ {{Tags:[{tags}],item:{{{DISPLAY_ITEM % model}}},'
            f'item_display:"none",brightness:{{sky:15,block:15}},'
            f'transformation:{{{IDENT},scale:[{scale}]}}{extra}}}')


def line_display(model, extra_tags, scale, forward, y):
    """A ground quad that starts at the caster and reaches forward. The model is centred, so it is
    pushed forward by half its length with a translation (works whatever way the item faces)."""
    tags = ','.join(f'"{x}"' for x in ['ip.fx', 'ip.new'] + extra_tags)
    return (f'summon minecraft:item_display ~ ~{y} ~ {{Tags:[{tags}],item:{{{DISPLAY_ITEM % model}}},'
            f'item_display:"none",brightness:{{sky:15,block:15}},'
            f'transformation:{{translation:[0f,0f,{forward}],left_rotation:[0f,0f,0f,1f],'
            f'right_rotation:[0f,0f,0f,1f],scale:[{scale}]}}}}')


def build(dp):
    dp.tag('block', 'hover_air', ['minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:short_grass',
                                  'minecraft:tall_grass', 'minecraft:light'])
    dp.tag('block', 'passable', ['#minecraft:replaceable', 'minecraft:kelp', 'minecraft:kelp_plant',
                                 '#minecraft:corals', 'minecraft:sugar_cane', 'minecraft:lily_pad'])

    # ---------------------------------------------------------------- circle warning
    # macro: s = diameter (float), s100 = diameter*100 (int), d = ticks, p = payload id. Caller sets #u ip.t.
    dp.fn('fx/circle', [
        '$' + summon_display('ip:warn_ring', ['ip.fx_warn', 'ip.fx_circle'], '$(s)f,1f,$(s)f', 0.06),
        summon_display('ip:warn_fill', ['ip.fx_warn', 'ip.fx_circle', 'ip.fx_fill'], '0.02f,1f,0.02f', 0.07),
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.owner = #u ip.t',
        '$scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.cd1 $(d)',
        '$scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.anim $(p)',
        '$scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.hp $(s100)',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.age 0',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
    ])
    # macro: w = width, l = length (float), h = length/2, l100 = length*100, d, p. Runs with the attack's facing as rotation.
    dp.fn('fx/line', [
        '$' + line_display('ip:warn_line', ['ip.fx_warn', 'ip.fx_line'], '$(w)f,1f,$(l)f', '$(h)f', 0.06),
        '$' + line_display('ip:warn_line_fill', ['ip.fx_warn', 'ip.fx_line', 'ip.fx_fill'], '$(w)f,1f,0.02f', '0.01f', 0.07),
        'execute as @e[type=minecraft:item_display,tag=ip.new] positioned as @s run tp @s ~ ~ ~ facing ^ ^ ^1',
        'execute as @e[type=minecraft:item_display,tag=ip.new] run data modify entity @s Rotation[1] set value 0.0f',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.owner = #u ip.t',
        '$scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.cd1 $(d)',
        '$scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.anim $(p)',
        '$scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.hp $(l100)',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.age 0',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
    ])
    dp.fn('fx/warn_tick', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.age matches 1 if entity @s[tag=ip.fx_fill] run function ip:fx/grow',
        'execute if score @s ip.age >= @s ip.cd1 run function ip:fx/warn_end',
    ])
    dp.fn('fx/grow', [
        'execute if entity @s[tag=ip.fx_circle] store result entity @s transformation.scale[0] float 0.01 run scoreboard players get @s ip.hp',
        'execute if entity @s[tag=ip.fx_circle] store result entity @s transformation.scale[2] float 0.01 run scoreboard players get @s ip.hp',
        'execute if entity @s[tag=ip.fx_line] store result entity @s transformation.scale[2] float 0.01 run scoreboard players get @s ip.hp',
        'execute if entity @s[tag=ip.fx_line] store result entity @s transformation.translation[2] float 0.005 run scoreboard players get @s ip.hp',
        'scoreboard players operation #dur ip.t = @s ip.cd1',
        'scoreboard players remove #dur ip.t 1',
        'execute store result entity @s interpolation_duration int 1 run scoreboard players get #dur ip.t',
        'data modify entity @s start_interpolation set value 0',
    ])
    dp.fn('fx/warn_end', [
        'execute if entity @s[tag=ip.fx_fill] unless score @s ip.anim matches 0 run function ip:fx/payload',
        'kill @s',
    ])

    # ---------------------------------------------------------------- projectiles
    # macro: k = kind. Runs at the launch point, rotated toward the aim. Caller sets #u ip.t.
    for kid, p in PROJECTILES.items():
        dp.fn(f'fx/proj_spawn_{kid}', [
            summon_display(p['model'], ['ip.fx_proj'], '1f,1f,1f', 0.0, ',teleport_duration:1'),
            'execute as @e[type=minecraft:item_display,tag=ip.new] positioned as @s run tp @s ~ ~ ~ facing ^ ^ ^1',
            'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.owner = #u ip.t',
            f'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.anim {kid}',
            f'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.cd1 {p["life"]}',
            'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
        ])
    lines = [
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches ..0 run return run kill @s',
        'scoreboard players operation #q3 ip.t = @s ip.cd1',
        'scoreboard players operation #q3 ip.t %= #3 ip.var',
    ]
    for kid, p in PROJECTILES.items():
        half = p['box'] / 2
        lines += [
            f'execute if score @s ip.anim matches {kid} positioned ~-{half} ~-{half} ~-{half} if entity @a[dx={p["box"] - 1},dy={p["box"] - 1},dz={p["box"] - 1},gamemode=!spectator,gamemode=!creative] run return run function ip:fx/proj_hit',
            f'execute if score @s ip.anim matches {kid} unless block ^ ^ ^{p["speed"]} #ip:passable run return run function ip:fx/proj_hit',
            f'execute if score @s ip.anim matches {kid} run tp @s ^ ^ ^{p["speed"]}',
            f'execute if score @s ip.anim matches {kid} if score #q3 ip.t matches 0 at @s run function ip:fx/proj_trail_{kid}',
        ]
    dp.fn('fx/proj_tick', lines)
    import sys_vfx as V
    for kid in PROJECTILES:
        dp.fn(f'fx/proj_trail_{kid}', V.glow(PROJ_PAL.get(kid, 'brine'), 61, 'main', orient=True))
    hit = ['scoreboard players operation #u ip.t = @s ip.owner', 'function ip:fx/find_attacker']
    for kid, p in PROJECTILES.items():
        hit.append(f'execute if score @s ip.anim matches {kid} run function {p["hit"]}')
        if kid in PROJ_PAL:
            hit.append(f'execute if score @s ip.anim matches {kid} run function ip:vfx/burst/{PROJ_PAL[kid]}')
    hit += ['tag @e[tag=ip.atkm] remove ip.atkm', 'kill @s']
    dp.fn('fx/proj_hit', hit)

    # ---------------------------------------------------------------- payload dispatch
    body = ['scoreboard players operation #u ip.t = @s ip.owner', 'function ip:fx/find_attacker']
    for pid, fn in sorted(PAYLOADS.items()):
        body.append(f'execute if score @s ip.anim matches {pid} run function {fn}')
        if pid in PAYLOAD_PAL:
            body.append(f'execute if score @s ip.anim matches {pid} run function ip:vfx/shock/{PAYLOAD_PAL[pid]}')
            body.append(f'execute if score @s ip.anim matches {pid} positioned ~ ~0.4 ~ run function ip:vfx/burst/{PAYLOAD_PAL[pid]}')
    body.append('tag @e[tag=ip.atkm] remove ip.atkm')
    dp.fn('fx/payload', body)
    dp.fn('fx/find_attacker', [
        'execute as @e[tag=ip.sea] if score @s ip.uid = #u ip.t run tag @s add ip.atkm',
    ])

    # ---------------------------------------------------------------- scripted short-lived effects
    lf = ['scoreboard players add @s ip.age 1']
    for kid, fn in sorted(LIFE.items()):
        lf.append(f'execute if score @s ip.k matches {kid} run return run function {fn}')
    lf.append('kill @s')
    dp.fn('fx/life_tick', lf)

    # ---------------------------------------------------------------- dispatcher
    dp.fn('fx/tick', [
        'execute if entity @s[tag=ip.fx_warn] run return run function ip:fx/warn_tick',
        'execute if entity @s[tag=ip.fx_proj] run return run function ip:fx/proj_tick',
        'execute if entity @s[tag=ip.fx_life] run return run function ip:fx/life_tick',
        'execute if entity @s[tag=ip.fx_chest] run return run function ip:chest/fx_tick',
        # anything else tagged ip.fx is a one-tick helper
        'kill @s',
    ])

    # ---------------------------------------------------------------- hit helpers
    # Run as a victim player: #base ip.t = damage x10 before Sea Ward; attacker tagged ip.atkm (optional).
    dp.fn('util/sea_hit', [
        'scoreboard players operation #d ip.t = #base ip.t',
        # v0.4.2: anything hitting you in a boss fight hits twice as hard; v0.7.1: three times; v0.8: five times
        'execute if entity @e[tag=ip.boss,distance=..48] run scoreboard players operation #d ip.t *= #5 ip.var',
        # v0.7.1: a Tideborn boss (end of a Tidal Wave) hits a third harder again
        'execute if entity @e[tag=ip.tideborn,distance=..48] run scoreboard players operation #d ip.t *= #4 ip.var',
        'execute if entity @e[tag=ip.tideborn,distance=..48] run scoreboard players operation #d ip.t /= #3 ip.var',
        'scoreboard players set #w ip.t 100',
        'scoreboard players operation #w ip.t -= @s ip.sw',
        # v0.8: Sea Ward blocks at most 60%
        'execute if score #w ip.t matches ..40 run scoreboard players set #w ip.t 40',
        'scoreboard players operation #d ip.t *= #w ip.t',
        'scoreboard players operation #d ip.t /= #100 ip.var',
        # v0.8.1: Mythbound armour (Three Seas) takes 15% less
        'execute if entity @s[tag=ip.set_mythbound] run scoreboard players operation #d ip.t *= #85 ip.var',
        'execute if entity @s[tag=ip.set_mythbound] run scoreboard players operation #d ip.t /= #100 ip.var',
        'execute if score #d ip.t matches ..4 run scoreboard players set #d ip.t 5',
        'execute store result storage ip:tmp dmg.amt float 0.1 run scoreboard players get #d ip.t',
        'execute if entity @e[tag=ip.atkm,limit=1] run return run function ip:util/dmg_by_mob with storage ip:tmp dmg',
        'function ip:util/dmg_generic with storage ip:tmp dmg',
    ])
    # macro r = radius: hit every player within r of here for #base
    dp.fn('util/hit_radius', [
        '$execute as @a[distance=..$(r),gamemode=!spectator,gamemode=!creative] run function ip:util/sea_hit',
    ])
    # upward knock for players: a short levitation pulse
    dp.fn('util/knock_up', [
        'effect give @s minecraft:levitation 1 6 true',
        'tag @s add ip.knocked',
        'scoreboard players set @s ip.k 6',
    ])
