"""The Leviathan (tier 4 boss): a sea serpent made of display segments that follow the head's path.

The head is an invisible, silent, NoAI ghast (a big square hitbox) that the pack moves itself every tick.
Each time it moves, its position and rotation are pushed onto a path history (storage ip:lev b<uid>),
and every body segment is placed at an older point of that path, so the body follows the head exactly.
Every body segment carries an interaction entity: hitting the body hurts the head (melee, lashes,
Undertow and the Squall Trident all count).
"""
import sys_vfx as V
from core import js, t
from sys_base import OBJECTIVES
from sys_fx import payload
from sys_creatures import BOSS_EVERYDAY, NO_DROPS

OBJECTIVES.update({'ip.lbc': 'dummy'})

payload(19, 'ip:boss/leviathan/laser')
payload(20, 'ip:boss/leviathan/roar_hit')
payload(21, 'ip:boss/leviathan/breach_hit')
payload(22, 'ip:boss/leviathan/storm_hit')

B = 'ip:boss/leviathan'
STEP = 0.4            # blocks per tick, always; segment spacing depends on it
HIST = 76             # path points kept
SIZE = 1.5            # v0.6: a far bigger serpent
# (model, scale): head first, tail last
SEGS = [('leviathan_head', 1.6 * SIZE)] + [
    ('leviathan_fin' if k % 2 == 0 else 'leviathan_body', round(s * SIZE, 3)) for k, s in enumerate(
        [1.35, 1.35, 1.3, 1.25, 1.2, 1.15, 1.1, 1.0, 0.95, 0.9, 0.85, 0.78], start=1)] + [('leviathan_tail', 0.8 * SIZE)]


def seg_index():
    """Path index for each segment: neighbours sit about their size apart."""
    idx = [0]
    for k in range(1, len(SEGS)):
        prev, cur = SEGS[k - 1][1], SEGS[k][1]
        gap = 2.2 * SIZE if k == 1 else 1.05 * (prev + cur) / 2      # the head is long
        idx.append(idx[-1] + max(2, round(gap / STEP)))
    assert idx[-1] < HIST - 1, idx
    return idx


IDX = seg_index()
HP = 1000


def summon_head():
    attrs = ('attributes:[{id:"minecraft:max_health",base:%d.0d},{id:"minecraft:scale",base:0.9d},'
             '{id:"minecraft:armor",base:10.0d},{id:"minecraft:knockback_resistance",base:1.0d},'
             '{id:"minecraft:follow_range",base:1.0d}]' % HP)
    lantern = ('{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:boss_lantern",'
               '"minecraft:death_protection":{death_effects:[]}}}')
    return ('summon minecraft:ghast ~ ~-1.2 ~ {Tags:["ip.sea","ip.boss","ip.b_leviathan","ip.new"],'
            'CustomName:{text:"The Leviathan",color:"red",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
            'Silent:1b,NoGravity:1b,NoAI:1b,Health:%d.0f,%s,' % (HP, attrs) +
            'equipment:{offhand:' + lantern + '},' + NO_DROPS + ','
            'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b},'
            '{id:"minecraft:water_breathing",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b}],'
            'DeathLootTable:"minecraft:empty"}')


def seg_summon(k):
    model, s = SEGS[k]
    tags = '"ip.lpart","ip.ls","ip.ls%d","ip.lnew"' % k
    rider = ''
    if k > 0:
        w = round(1.25 * s, 2)
        rider = (',Passengers:[{id:"minecraft:interaction",width:%sf,height:%sf,response:1b,'
                 'Tags:["ip.lhit","ip.lpart","ip.lnew"]}]' % (w, w))
    return ('summon minecraft:item_display ~ ~ ~ {Tags:[%s],item_display:"fixed",teleport_duration:2,'
            'brightness:{sky:15,block:11},view_range:3.0f,'
            'item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:%s"}},'
            # the models face -z; a fixed item display shows that side backward, so turn them around
            'transformation:{left_rotation:[0f,1f,0f,0f],right_rotation:[0f,0f,0f,1f],'
            'translation:[0f,%sf,0f],scale:[%sf,%sf,%sf]}%s}' % (tags, model, round(0.62 * s, 3), s, s, s, rider))


def build(dp):
    fill_hist = ['$data modify storage ip:lev b$(u) set value []'] + \
                ['$data modify storage ip:lev b$(u) append from storage ip:tmp e'] * HIST
    dp.fn(f'boss/leviathan/hist_fill', fill_hist)

    # ---------------------------------------------------------------- spawning
    dp.fn('boss/leviathan/spawn', [
        summon_head(),
        'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
        f'execute as @e[tag=ip.b_leviathan,tag=ip.intro,sort=nearest,limit=1] at @s run function {B}/build_body',
    ])
    body = ['scoreboard players operation #u ip.t = @s ip.uid',
            'tp @s ~ ~ ~ ~ -90',
            'scoreboard players set @s ip.cd4 0']
    for k in range(len(SEGS)):
        body += [seg_summon(k),
                 f'scoreboard players set @e[tag=ip.lnew] ip.k {k}',
                 'scoreboard players operation @e[tag=ip.lnew] ip.owner = #u ip.t',
                 'tag @e[tag=ip.lnew] remove ip.lnew']
    body += [
        # the orbit point it circles the angler around
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.lpart","ip.lgoal","ip.lnew"]}',
        # where it rose: with nobody near, it circles here instead of losing its way
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.lpart","ip.lhome","ip.lnew"]}',
        'scoreboard players operation @e[tag=ip.lnew] ip.owner = #u ip.t',
        'tag @e[tag=ip.lnew] remove ip.lnew',
        # the whole body starts coiled at the head, under the water, and unfolds as it rises
        f'function {B}/point',
        f'function {B}/hist_fill with storage ip:tmp lv',
        f'function {B}/place with storage ip:tmp lv',
    ]
    dp.fn('boss/leviathan/build_body', body)

    # ---------------------------------------------------------------- the path
    # the current head point -> ip:tmp e, uid -> ip:tmp lv.u
    dp.fn('boss/leviathan/point', [
        'execute store result storage ip:tmp e.x double 0.001 run data get entity @s Pos[0] 1000',
        'execute store result score #ly ip.t run data get entity @s Pos[1] 1000',
        'scoreboard players add #ly ip.t 500',
        'execute store result storage ip:tmp e.y double 0.001 run scoreboard players get #ly ip.t',
        'execute store result storage ip:tmp e.z double 0.001 run data get entity @s Pos[2] 1000',
        'data modify storage ip:tmp e.r set from entity @s Rotation[0]',
        'data modify storage ip:tmp e.p set from entity @s Rotation[1]',
        'execute store result storage ip:tmp lv.u int 1 run scoreboard players get @s ip.uid',
    ])
    dp.fn('boss/leviathan/chain', [
        'tag @s remove ip.lmoved',
        f'function {B}/point',
        f'function {B}/push with storage ip:tmp lv',
        f'function {B}/place with storage ip:tmp lv',
    ])
    dp.fn('boss/leviathan/push', [
        '$data modify storage ip:lev b$(u) prepend from storage ip:tmp e',
        f'$data remove storage ip:lev b$(u)[{HIST}]',
    ])
    place = ['$data modify storage ip:lev w set from storage ip:lev b$(u)',
             '$tag @e[type=minecraft:item_display,tag=ip.ls,scores={ip.owner=$(u)}] add ip.lo']
    for k, i in enumerate(IDX):
        place.append(f'execute as @e[type=minecraft:item_display,tag=ip.lo,tag=ip.ls{k},limit=1] run function {B}/seg_tp with storage ip:lev w[{i}]')
    place.append('tag @e[tag=ip.lo] remove ip.lo')
    dp.fn('boss/leviathan/place', place)
    dp.fn('boss/leviathan/seg_tp', ['$tp @s $(x) $(y) $(z) $(r) $(p)'])

    # ---------------------------------------------------------------- movement (always STEP blocks)
    dp.fn('boss/leviathan/step', [
        # blocked ahead: climb
        'execute positioned ~ ~1.2 ~ rotated as @s unless block ^ ^ ^1.8 #ip:passable run rotate @s ~ -50',
        'execute positioned ~ ~1.2 ~ rotated as @s unless block ^ ^ ^1.8 #ip:passable run return run function ip:boss/leviathan/unstick',
        f'execute rotated as @s run tp @s ^ ^ ^{STEP}',
        'tag @s add ip.lmoved',
    ])
    dp.fn('boss/leviathan/unstick', [
        f'execute if block ~ ~2.6 ~ #ip:passable run return run function {B}/climb',
        'rotate @s ~90 0',
    ])
    dp.fn('boss/leviathan/climb', [f'tp @s ~ ~{STEP} ~', 'tag @s add ip.lmoved'])
    # steer gently toward the orbit point, then move
    dp.fn('boss/leviathan/swim', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @e[type=minecraft:marker,tag=ip.lgoal] if score @s ip.owner = #u ip.t run tag @s add ip.lcur',
        'execute as @e[type=minecraft:marker,tag=ip.lhome] if score @s ip.owner = #u ip.t run tag @s add ip.lcurh',
        'execute if score @s ip.phase matches 0 at @p[distance=..48,gamemode=!spectator,gamemode=!creative] as @e[type=minecraft:marker,tag=ip.lcur] rotated as @s positioned ^ ^ ^12 run tp @s ~ ~4.5 ~ ~5 0',
        'execute if score @s ip.phase matches 1 at @p[distance=..48,gamemode=!spectator,gamemode=!creative] as @e[type=minecraft:marker,tag=ip.lcur] rotated as @s positioned ^ ^ ^10 run tp @s ~ ~4 ~ ~6 0',
        'execute unless entity @p[distance=..48,gamemode=!spectator,gamemode=!creative] at @e[type=minecraft:marker,tag=ip.lcurh,limit=1] as @e[type=minecraft:marker,tag=ip.lcur] rotated as @s positioned ^ ^ ^13 run tp @s ~ ~2 ~ ~4 0',
        # the small sideways offset keeps it turning even when the point is straight behind it
        'execute positioned ~ ~1.2 ~ rotated as @s positioned ^0.04 ^ ^1 facing entity @e[type=minecraft:marker,tag=ip.lcur,limit=1] feet positioned ^ ^ ^0.17 positioned ~ ~-1.2 ~ run rotate @s facing ~ ~ ~',
        'tag @e[tag=ip.lcur] remove ip.lcur',
        'tag @e[tag=ip.lcurh] remove ip.lcurh',
        f'function {B}/step',
    ])

    # ---------------------------------------------------------------- per tick (from ip:boss/tick)
    dp.fn('boss/leviathan/intro_tick', [
        # rises straight out of the water, then starts to circle
        f'execute if score @s ip.age matches ..20 run function {B}/climb',
        f'execute if score @s ip.age matches 21.. run function {B}/swim',
        'execute if score @s ip.age matches 1 run particle minecraft:bubble_column_up ~ ~ ~ 1.5 0.5 1.5 0.2 120 force @a[distance=..64]',
        'execute if score @s ip.age matches ..20 run particle minecraft:splash ~ ~1 ~ 1.2 0.4 1.2 0.2 25 force @a[distance=..64]',
        'execute if score @s ip.age matches 10 run playsound minecraft:entity.elder_guardian.ambient hostile @a ~ ~ ~ 3 0.5',
        'execute if score @s ip.age matches 30 run playsound minecraft:entity.ender_dragon.growl hostile @a ~ ~ ~ 2 1.4',
        f'execute if entity @s[tag=ip.lmoved] run function {B}/chain',
    ])
    dp.fn('boss/leviathan/tick', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        f'execute if score @s ip.cd2 matches 1.. run function {B}/attack',
        f'execute if score @s ip.cd2 matches 0 run function {B}/cruise',
        f'execute if entity @s[tag=ip.lmoved] run function {B}/chain',
        f'execute if score #t5 ip.var matches 0 run function {B}/contact_check',
        f'execute if score #t5 ip.var matches 2 run function {B}/ambient',
    ])
    dp.fn('boss/leviathan/cruise', [
        f'function {B}/swim',
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        'execute unless entity @a[distance=..34,gamemode=!spectator,gamemode=!creative] run return run scoreboard players set @s ip.cd1 20',
        f'function {B}/pick',
    ])
    dp.fn('boss/leviathan/ambient', [
        'execute if score @s ip.phase matches 1 positioned ~ ~1.2 ~ run particle minecraft:electric_spark ~ ~ ~ 1.4 0.8 1.4 0.2 3 force @a[distance=..48]',
        # ribbons of storm-light stream off its body as it swims
        f'execute as @e[type=minecraft:item_display,tag=ip.ls] if score @s ip.owner = #u ip.t if predicate ip:chance_50 at @s positioned ~ ~{round(0.62 * SIZE, 2)} ~ rotated as @s run function {B}/rib',
        f'execute as @e[type=minecraft:item_display,tag=ip.ls] if score @s ip.owner = #u ip.t if predicate ip:chance_15 at @s run particle minecraft:falling_water ~ ~0.8 ~ 0.6 0.4 0.6 0 1 force @a[distance=..48]',
    ])
    dp.fn('boss/leviathan/rib', V.glow('tempest', 76, 'main', orient=True))
    dp.predicate('chance_50', {'type': 'minecraft:random_chance', 'chance': 0.5})
    dp.predicate('chance_15', {'type': 'minecraft:random_chance', 'chance': 0.15})
    # touching the body hurts (once per 0.8s each)
    dp.fn('boss/leviathan/contact_check', [
        'tag @s add ip.atkm',
        'execute as @e[type=minecraft:item_display,tag=ip.ls] if score @s ip.owner = #u ip.t at @s positioned ~ ~1.0 ~ as @a[distance=..2.6,gamemode=!spectator,gamemode=!creative] unless score @s ip.lbc matches 1.. run function ip:boss/leviathan/contact',
        'tag @s remove ip.atkm',
    ])
    dp.fn('boss/leviathan/contact', [
        'scoreboard players set @s ip.lbc 16',
        'scoreboard players set #base ip.t 70',
        'function ip:util/sea_hit',
        'playsound minecraft:entity.guardian.attack hostile @a ~ ~ ~ 0.8 0.6',
        'particle minecraft:electric_spark ~ ~1 ~ 0.3 0.5 0.3 0.1 10 force @a[distance=..32]',
    ])

    # ---------------------------------------------------------------- attacks
    dp.fn('boss/leviathan/pick', [
        'scoreboard players set @s ip.cd3 0',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score @s ip.phase matches 0 if score #r ip.t matches 0..39 run return run scoreboard players set @s ip.cd2 1',
        'execute if score @s ip.phase matches 0 if score #r ip.t matches 40..69 run return run scoreboard players set @s ip.cd2 2',
        'execute if score @s ip.phase matches 0 run return run scoreboard players set @s ip.cd2 3',
        'execute if score #r ip.t matches 0..29 run return run scoreboard players set @s ip.cd2 1',
        'execute if score #r ip.t matches 30..49 run return run scoreboard players set @s ip.cd2 2',
        'execute if score #r ip.t matches 50..74 run return run scoreboard players set @s ip.cd2 3',
        'scoreboard players set @s ip.cd2 4',
    ])
    dp.fn('boss/leviathan/attack', [
        'scoreboard players add @s ip.cd3 1',
        f'execute if score @s ip.cd2 matches 1 run return run function {B}/beam',
        f'execute if score @s ip.cd2 matches 2 run return run function {B}/roar',
        f'execute if score @s ip.cd2 matches 3 run return run function {B}/breach',
        f'execute if score @s ip.cd2 matches 4 run return run function {B}/storm',
        f'function {B}/attack_end',
    ])
    dp.fn('boss/leviathan/attack_end', [
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'tag @s remove ip.open',
        'scoreboard players set @s ip.cd1 70',
        'execute if score @s ip.phase matches 1 run scoreboard players set @s ip.cd1 48',
    ])
    tgt = '@p[distance=..34,gamemode=!spectator,gamemode=!creative]'

    # ---- Tidal Beam: it rears and stares down a player; a long line (three in phase 2) fills, then a beam sweeps it
    dp.fn('boss/leviathan/beam', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/beam_aim',
        f'execute if score @s ip.cd3 matches 2..30 if entity {tgt} run rotate @s facing entity {tgt} eyes',
        'execute if score @s ip.cd3 matches 2..30 positioned ~ ~1.2 ~ rotated as @s run particle minecraft:electric_spark ^ ^ ^1.6 0.3 0.3 0.3 0.1 6 force @a[distance=..48]',
        f'execute if score @s ip.cd3 matches 2..30 positioned ~ ~1.2 ~ rotated as @s run particle {V.dct(0xFFFFFF, 0x7FB2FF, 1.4)} ^ ^ ^1.6 0.2 0.2 0.2 0 4 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 14 run function ip:vfx/charge/tempest',
        f'execute if score @s ip.cd3 matches 31 positioned ~ ~1.2 ~ rotated as @s run function {B}/beam_fx',
        f'execute if score @s ip.cd3 matches 50.. run function {B}/attack_end',
    ])
    line = 'function ip:fx/line {w:2.4,l:26.0,h:13.0,l100:2600,d:30,p:19}'
    dp.fn('boss/leviathan/beam_aim', [
        f'execute unless entity {tgt} run return run function {B}/attack_end',
    ] + announce_lines('Tidal Beam!', 'aqua') + [
        f'tag {tgt} add ip.lvt',
        # the line runs through the player, from the Leviathan's side
        f'execute at @a[tag=ip.lvt,limit=1] facing entity @s feet rotated ~ 0 positioned ^ ^ ^13 rotated ~180 0 run {line}',
        f'execute if score @s ip.phase matches 1 at @a[tag=ip.lvt,limit=1] facing entity @s feet rotated ~28 0 positioned ^ ^ ^13 rotated ~180 0 run {line}',
        f'execute if score @s ip.phase matches 1 at @a[tag=ip.lvt,limit=1] facing entity @s feet rotated ~-28 0 positioned ^ ^ ^13 rotated ~180 0 run {line}',
        'tag @a[tag=ip.lvt] remove ip.lvt',
        'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 2 0.6',
        'playsound minecraft:block.beacon.activate hostile @a ~ ~ ~ 2 0.5',
    ])
    # a visible beam from the mouth (decoration; the line does the damage)
    dp.fn('boss/leviathan/beam_fx', [
        'scoreboard players set #steps ip.t 40',
        *V.glow('tempest', 74, 'main', orient=True), *V.glow('tempest', 73, 'core', orient=True),
        *V.glow('tempest', 2, 'core'),
        f'function {B}/beam_ray',
        'playsound minecraft:entity.warden.sonic_boom hostile @a ~ ~ ~ 1.5 1.3',
        'playsound minecraft:entity.lightning_bolt.impact hostile @a ~ ~ ~ 1.5 1.2',
    ])
    dp.fn('boss/leviathan/beam_ray', [
        'scoreboard players remove #steps ip.t 1',
        'execute if predicate ip:chance_15 run particle minecraft:electric_spark ~ ~ ~ 0.15 0.15 0.15 0.05 1 force @a[distance=..64]',
        'execute if score #steps ip.t matches 1.. unless block ~ ~ ~ #minecraft:replaceable run return 0',
        f'execute if score #steps ip.t matches 1.. positioned ^ ^ ^0.6 run function {B}/beam_ray',
    ])
    # payload: as the line's fill at its start, facing along it
    dp.fn('boss/leviathan/laser', [
        'scoreboard players set #steps ip.t 52',
        'scoreboard players set #base ip.t 160',
        f'execute positioned ~ ~0.9 ~ run function {B}/laser_beam',
        f'function {B}/laser_ray',
        'tag @a[tag=ip.lzap] remove ip.lzap',
    ])
    dp.fn('boss/leviathan/laser_beam', V.glow('tempest', 72, 'main', orient=True) + V.glow('tempest', 73, 'core', orient=True)
          + V.glow('tempest', 3, 'main') + V.glow('tempest', 4, 'core'))
    dp.fn('boss/leviathan/laser_ray', [
        'scoreboard players remove #steps ip.t 1',
        'execute if score #steps ip.t matches 0..52 if predicate ip:chance_15 run particle minecraft:electric_spark ~ ~0.9 ~ 0.3 0.3 0.3 0.05 1 force @a[distance=..64]',
        'execute positioned ~ ~0.9 ~ as @a[distance=..1.6,gamemode=!spectator,gamemode=!creative,tag=!ip.lzap] run function ip:boss/leviathan/laser_player',
        f'execute if score #steps ip.t matches 1.. positioned ^ ^ ^0.5 run function {B}/laser_ray',
    ])
    dp.fn('boss/leviathan/laser_player', [
        'tag @s add ip.lzap',
        'function ip:util/sea_hit',
        'effect give @s minecraft:slowness 2 1',
    ])

    # ---- Abyssal Roar: rears up; the ring under it fills; everyone inside is hurt, thrown and fatigued
    dp.fn('boss/leviathan/roar', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/roar_start',
        'execute if score @s ip.cd3 matches 2..32 run rotate @s ~3 -40',
        'execute if score @s ip.cd3 matches 2..32 positioned ~ ~1.2 ~ run particle minecraft:sculk_soul ~ ~ ~ 1 0.6 1 0.02 2 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 33 run playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..64] ~ ~ ~ 3 0.6',
        'execute if score @s ip.cd3 matches 33 positioned ~ ~1.2 ~ run function ip:vfx/big/tempest',
        f'execute if score @s ip.cd3 matches 45.. run function {B}/attack_end',
    ])
    dp.fn('boss/leviathan/roar_start', announce_lines('Abyssal Roar!', 'dark_aqua') + [
        'execute positioned over motion_blocking run function ip:fx/circle {s:15.0,s100:1500,d:32,p:20}',
        'playsound minecraft:entity.warden.roar hostile @a[distance=..64] ~ ~ ~ 2 0.6',
    ])
    dp.fn('boss/leviathan/roar_hit', [
        'scoreboard players set #base ip.t 120',
        'function ip:util/hit_radius {r:7.5}',
        'execute as @a[distance=..7.5,gamemode=!spectator,gamemode=!creative] run function ip:boss/leviathan/roar_player',
        'particle minecraft:sonic_boom ~ ~1 ~ 2 0.4 2 0 6 force @a[distance=..64]',
        'function ip:vfx/shock/tempest',
    ])
    dp.fn('boss/leviathan/roar_player', [
        'effect give @s minecraft:mining_fatigue 8 1',
        'effect give @s minecraft:slowness 2 1',
        'function ip:util/knock_up',
    ])

    # ---- Breach: dives, comes up under a player inside a ring, then lies stunned on the surface (Opening)
    dp.fn('boss/leviathan/breach', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/breach_start',
        f'execute if score @s ip.cd3 matches 2..21 run function {B}/dive',
        f'execute if score @s ip.cd3 matches 22 run function {B}/breach_hide',
        'execute if score @s ip.cd3 matches 23..45 run particle minecraft:bubble_column_up ~ ~2 ~ 0.6 0.4 0.6 0.1 6 force @a[distance=..48]',
        f'execute if score @s ip.cd3 matches 47..58 run function {B}/climb',
        f'execute if score @s ip.cd3 matches 59..66 run function {B}/breach_arc',
        f'execute if score @s ip.cd3 matches 67 run function {B}/breach_open',
        'execute if score @s ip.cd3 matches 68..110 positioned ~ ~1.6 ~ run particle minecraft:crit ~ ~ ~ 0.8 0.3 0.8 0.1 4 force @a[distance=..48]',
        f'execute if score @s ip.cd3 matches 110.. run function {B}/attack_end',
    ])
    dp.fn('boss/leviathan/breach_start', [
        f'execute unless entity {tgt} run return run function {B}/attack_end',
    ] + announce_lines('Breach!', 'aqua') + [
        'execute as @r[distance=..34,gamemode=!spectator,gamemode=!creative] at @s positioned over motion_blocking run function ip:fx/circle {s:8.0,s100:800,d:46,p:21}',
        'playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 2 0.5',
        'rotate @s ~ 55',
    ])
    dp.fn('boss/leviathan/dive', [
        'rotate @s ~ 55',
        f'execute positioned ~ ~1.2 ~ rotated as @s if block ^ ^ ^1.8 #ip:passable run function {B}/dive_step',
        'particle minecraft:splash ~ ~1.5 ~ 0.6 0.3 0.6 0.1 6 force @a[distance=..48]',
    ])
    dp.fn('boss/leviathan/dive_step', [f'execute rotated as @s run tp @s ^ ^ ^{STEP}', 'tag @s add ip.lmoved'])
    # vanish under the ring (the whole body gathers under it), facing up
    dp.fn('boss/leviathan/breach_hide', [
        'execute as @e[type=minecraft:item_display,tag=ip.fx_fill] if score @s ip.owner = #u ip.t if score @s ip.anim matches 21 run tag @s add ip.lbr',
        f'execute unless entity @e[tag=ip.lbr] run return run function {B}/attack_end',
        f'execute at @e[tag=ip.lbr,limit=1] run function {B}/breach_spot',
        'tag @e[tag=ip.lbr] remove ip.lbr',
        f'function {B}/point',
        f'function {B}/hist_fill with storage ip:tmp lv',
        f'function {B}/place with storage ip:tmp lv',
    ])
    dp.fn('boss/leviathan/breach_spot', [
        'execute positioned ~ ~-5.5 ~ if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run return run tp @s ~ ~ ~ ~ -90',
        'execute positioned ~ ~-3.5 ~ if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run return run tp @s ~ ~ ~ ~ -90',
        'tp @s ~ ~-1.5 ~ ~ -90',
    ])
    dp.fn('boss/leviathan/breach_arc', [
        'rotate @s ~ ~22',
        f'function {B}/step',
    ])
    dp.fn('boss/leviathan/breach_hit', [
        'scoreboard players set #base ip.t 180',
        'function ip:util/hit_radius {r:4.2}',
        'execute as @a[distance=..4.2,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:splash ~ ~1 ~ 1.5 1.5 1.5 0.4 200 force @a[distance=..64]',
        'particle minecraft:bubble_column_up ~ ~0.5 ~ 1.5 0.5 1.5 0.3 120 force @a[distance=..64]',
        'function ip:vfx/pillar/brine',
        'function ip:vfx/shock/brine',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 1.5 0.6',
        'playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 2 0.4',
    ])
    dp.fn('boss/leviathan/breach_open', [
        'tag @s add ip.open',
    ] + shout_lines([t('The Leviathan is stunned! ', 'gold', bold=True), t('Hit it now for double damage.', 'yellow')]) + [
        'playsound minecraft:entity.zombie.attack_iron_door hostile @a ~ ~ ~ 1 0.5',
        'particle minecraft:splash ~ ~1 ~ 1.5 0.5 1.5 0.3 80 force @a[distance=..48]',
    ])

    # ---- Storm Call (phase 2): lightning rings under every player, then a second wave where they ran
    dp.fn('boss/leviathan/storm', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/storm_start',
        f'execute if score @s ip.cd3 matches 1..20 run function {B}/climb',
        f'execute if score @s ip.cd3 matches 18 run function {B}/storm_wave',
        'execute if score @s ip.cd3 matches 1..40 positioned ~ ~1.2 ~ run particle minecraft:electric_spark ~ ~ ~ 1.5 1 1.5 0.3 10 force @a[distance=..64]',
        f'execute if score @s ip.cd3 matches 60.. run function {B}/attack_end',
    ])
    dp.fn('boss/leviathan/storm_start', announce_lines('Storm Call!', 'yellow') + [
        f'function {B}/storm_wave',
        'execute as @a[distance=..34,gamemode=!spectator,gamemode=!creative,limit=4] at @s rotated ~70 0 positioned ^ ^ ^4 positioned over motion_blocking run function ip:fx/circle {s:5.0,s100:500,d:34,p:22}',
        'execute as @a[distance=..34,gamemode=!spectator,gamemode=!creative,limit=4] at @s rotated ~-110 0 positioned ^ ^ ^5 positioned over motion_blocking run function ip:fx/circle {s:5.0,s100:500,d:34,p:22}',
        'playsound minecraft:item.trident.thunder hostile @a[distance=..64] ~ ~ ~ 2 0.8',
    ])
    dp.fn('boss/leviathan/storm_wave', [
        'execute as @a[distance=..34,gamemode=!spectator,gamemode=!creative,limit=4] at @s positioned over motion_blocking run function ip:fx/circle {s:5.0,s100:500,d:30,p:22}',
    ])
    dp.fn('boss/leviathan/storm_hit', [
        'function ip:vfx/bolt',
        'scoreboard players set #base ip.t 140',
        'execute as @a[distance=..2.6,gamemode=!spectator,gamemode=!creative,tag=!ip.set_tempest] run function ip:util/sea_hit',
        'execute as @a[distance=..2.6,gamemode=!spectator,gamemode=!creative,tag=ip.set_tempest] run function ip:creature/hit/storm_drink',
    ])

    # ---- phase 2
    dp.fn('boss/leviathan/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout_lines([t('The Leviathan: ', 'red', bold=True), t('the storm answers!', 'yellow')]) + [
        'playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..64] ~ ~ ~ 3 0.5',
        'playsound minecraft:item.trident.thunder hostile @a[distance=..64] ~ ~ ~ 2 0.6',
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 12',
    ])

    # ---------------------------------------------------------------- the body takes hits for the head
    # a melee hit on a body segment: the attacker's attack damage goes to the head
    dp.fn('boss/leviathan/body_hit', [
        'scoreboard players operation #lo ip.t = @s ip.owner',
        'execute on attacker run tag @s add ip.atk',
        'data remove entity @s attack',
        'execute unless entity @a[tag=ip.atk] run return 0',
        'execute as @a[tag=ip.atk,limit=1] store result score #d ip.t run attribute @s minecraft:attack_damage get 10',
        'execute as @a[tag=ip.atk,limit=1] run scoreboard players operation #ss ip.t = @s ip.ss',
        'scoreboard players set #tb ip.t 0',
        'execute at @s run particle minecraft:crit ~ ~0.7 ~ 0.3 0.3 0.3 0.2 8 force @a[distance=..32]',
        'execute as @e[tag=ip.b_leviathan] if score @s ip.uid = #lo ip.t at @s run function ip:weapon/apply',
        'tag @a[tag=ip.atk] remove ip.atk',
    ])
    dp.fn('boss/leviathan/lash_body', [
        'scoreboard players operation #lo ip.t = @s ip.owner',
        'execute as @e[tag=ip.b_leviathan,tag=!ip.lashed] if score @s ip.uid = #lo ip.t at @s run function ip:weapon/hit',
    ])
    dp.fn('boss/leviathan/blink_body', [
        'scoreboard players operation #lo ip.t = @s ip.owner',
        'execute as @e[tag=ip.b_leviathan,tag=!ip.lashed] if score @s ip.uid = #lo ip.t at @s run function ip:weapon/blink_hit',
    ])
    dp.fn('boss/leviathan/squall_body', [
        'scoreboard players operation #lo ip.t = @s ip.owner',
        'execute as @e[tag=ip.b_leviathan] if score @s ip.uid = #lo ip.t at @s run function ip:weapon/squall_bank',
    ])

    # ---------------------------------------------------------------- death and cleanup
    n = len(SEGS)
    dp.fn('boss/leviathan/dying_tick', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        # the body bursts apart from the tail to the head
        'scoreboard players operation #kk ip.t = @s ip.cd3',
        f'scoreboard players set #nseg ip.t {n}',
        'scoreboard players operation #kk ip.t *= #nseg ip.t',
        'scoreboard players operation #kk ip.t /= #40 ip.var',
        'scoreboard players operation #kk ip.t *= #-1 ip.var',
        f'scoreboard players add #kk ip.t {n}',
        f'execute as @e[type=minecraft:item_display,tag=ip.ls] if score @s ip.owner = #u ip.t if score @s ip.k >= #kk ip.t at @s run function {B}/seg_pop',
    ])
    dp.fn('boss/leviathan/seg_pop', [
        'execute positioned ~ ~0.7 ~ run function ip:vfx/burst/tempest',
        'particle minecraft:splash ~ ~0.7 ~ 0.5 0.5 0.5 0.2 20 force @a[distance=..48]',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.5 1.4',
        'execute on passengers run kill @s',
        'kill @s',
    ])
    # #u = uid; removes every part, the orbit point and the path
    dp.fn('boss/leviathan/remove', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @e[tag=ip.lpart] if score @s ip.owner = #u ip.t run kill @s',
        'execute store result storage ip:tmp lv.u int 1 run scoreboard players get @s ip.uid',
        f'function {B}/forget with storage ip:tmp lv',
    ])
    dp.fn('boss/leviathan/forget', ['$data remove storage ip:lev b$(u)'])
    # parts whose head is gone (a crash, /kill): once a second
    dp.fn('boss/leviathan/orphan', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'scoreboard players set #f ip.t 0',
        'execute as @e[tag=ip.b_leviathan] if score @s ip.uid = #o ip.t run scoreboard players set #f ip.t 1',
        'execute if score #f ip.t matches 0 run kill @s',
    ])


def announce_lines(what, color):
    sub = js([t('The Leviathan', 'red'), t(' uses ', 'gray'), t(what, color, bold=True)])
    return ['title @a[distance=..48] times 0 30 10', f'title @a[distance=..48] subtitle {sub}',
            'title @a[distance=..48] title ""', 'function ip:vfx/boss_charge']


def shout_lines(text_json):
    return ['title @a[distance=..48] times 0 40 10', f'title @a[distance=..48] subtitle {js(text_json)}',
            'title @a[distance=..48] title ""']


def loot(dp, chest_pool, item, book, calling):
    dp.loot('bosses/leviathan', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['leviathan'] + [
        chest_pool([item('leviathan_scale', (4, 7))]),
        chest_pool([item('storm_core', (1, 2))]),
        chest_pool([item('leviathan_fang')], 0.25),
        chest_pool([item('trident_shard')]),
        chest_pool([item('trident_shard')], 0.35),
        chest_pool([item('ench_prismarine', (2, 4))]),
        chest_pool([item('great_sea_chest')], 0.5),
        chest_pool([book('anglers_call', 5, 3), book('tidebreaker', 5, 3), book('brine_skin', 4, 3),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('deep_pull', 3, 2)], 0.7),
        chest_pool([item('heart_of_deep')], 0.15),
        chest_pool([calling], 0.12),
        chest_pool([item('will_of_ocean')], 0.05),
    ]})
