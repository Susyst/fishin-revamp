"""Hringorm, the Coil Beneath (v0.8 Mythic boss): a world-circling sea serpent of about 60 segments, after the
Norse serpent that rings the world. It lives in the icy fjord arena of the Mythic Sea.

It moves like the Leviathan: an invisible, NoAI ghast head the pack moves itself, a path history in storage
(ip:hr b<uid>) and display segments placed along that path, each carrying an interaction that passes hits to the head.
Unlike the Leviathan it circles the arena's centre (its home marker), rising and sinking so its back breaks the water
in humps.

Attacks (every one is marked on the water first):
  The Coil     it races round the arena and the ring of its body tightens; everything inside the red circle is
               crushed when it closes. Cross the body where a green lane marks a low point (it ducks under there).
  Rune Venom   rune circles under the players (and around the arena) fill, then poison the water for seconds.
  Breach       it dives, then bursts up under a marked rune and lies stunned on the surface (an Opening).
  Phase 3      the tail bites the head: a faster, tighter ring that spins in to the centre, with venom outside.
"""
import math

import sys_vfx as V
import sys_mythic as M
from core import js, t
from sys_bosses import BOSSES, LINES, PRESS, FLOATERS
from sys_fx import payload, projectile, life, PROJ_PAL, PAYLOAD_PAL
from sys_creatures import BOSS_EVERYDAY, NO_DROPS, _ev, _v
from sys_base import OBJECTIVES, CONSTS

OBJECTIVES.update({'ip.cd5': 'dummy'})
for _c in (9,):
    if _c not in CONSTS:
        CONSTS.append(_c)

B = 'ip:boss/hringorm'
STEP = 0.5
HP = 1000
NSEG = 58
SEGS = [('hringorm_head', 3.4)]
for _k in range(1, NSEG + 1):
    _s = round(2.4 - 1.25 * (_k / NSEG) ** 1.25, 3)
    SEGS.append(('hringorm_fin' if _k % 3 == 1 else 'hringorm_body', _s))
SEGS.append(('hringorm_tail', 1.25))
RISE = (0, -6, -18)          # where it surfaces, relative to the arena centre


def seg_index():
    idx = [0]
    for k in range(1, len(SEGS)):
        prev, cur = SEGS[k - 1][1], SEGS[k][1]
        gap = 1.35 * prev if k == 1 else 1.0 * (prev + cur) / 2
        idx.append(idx[-1] + max(2, round(gap / STEP)))
    return idx


IDX = seg_index()
HIST = IDX[-1] + 4

BOSSES['hringorm'] = dict(
    name='Hringorm', title='The Coil Beneath', hp=HP, color='blue',
    phases=['The Cold Deep', 'Rune Tide', 'The Tail Bites the Head'], phase2=60,
    own_intro=True, own_dying=True, own_remove=True,
    tip=('Full Tide in the ocean with the Mythcaller Rod (Mythbound)', 'Hringorm Rune-Scales, Relic Shards, Tidal Essence, chests',
         'In the Coil, cross its body at the green lane before the red circle fills. Hit it hard after a Breach.'))
FLOATERS.add('hringorm')
V.BOSS_PAL['hringorm'] = 'rune'
LINES['hringorm'] = dict(
    intro='SO. THE LITTLE ONES HAVE FOUND THE EDGE OF THE WORLD.',
    phase1='THE RUNES REMEMBER. LET THE WATER REMEMBER POISON.',
    phase2='THE TAIL. THE HEAD. THE CIRCLE CLOSES.',
    low='EVEN THE RING OF THE WORLD... CAN BREAK...',
    defeat='THE RING... IS BROKEN... THE SEA... IS... OPEN...',
    taunts=['I HAVE HELD THE WORLD TOGETHER. WHAT HAVE YOU HELD?', 'EVERY TIDE IS ONE OF MY BREATHS.',
            'YOU ARE INSIDE THE RING NOW.'],
    voice=('minecraft:entity.elder_guardian.ambient', 0.4))
PRESS['hringorm'] = (25, 'ip:rune_shard', 0.85, 'minecraft:end_rod', 45, (30, 22, 16), 1,
                     ['tempest_eel', 'angler'], 5, 'rune')
projectile(25, 'ip:rune_shard', 0.85, 1.0, 40, 'minecraft:end_rod', 'ip:boss/press/hit_hringorm')
PROJ_PAL[25] = 'rune'
payload(41, f'{B}/coil_crush')
payload(42, f'{B}/rune_pool')
payload(43, f'{B}/breach_hit')
payload(44, f'{B}/ring_crush')
PAYLOAD_PAL.update({41: 'rune', 42: 'runevenom', 43: 'rune', 44: 'rune'})
life(7, f'{B}/pool_tick')
BOSS_EVERYDAY['hringorm'] = [_ev([_v('diamond', (3, 6))], 1.0), _ev([_v('experience_bottle', (8, 14))], 1.0),
                             _ev([_v('blue_ice', (8, 16))], 1.0), _ev([_v('heart_of_the_sea')], 0.5),
                             _ev([_v('enchanted_golden_apple')], 0.08)]
M.register('hringorm', 'fjord', RISE)

# glow presets: the green lane over its low point, the rune circle's pulse
V.streak_preset(85, 19.0, 2.2, grow=3, hold=4, fade=6)
V.GLOW[86] = V.G('fx_glow_ring_flat', '7.4f,1f,7.4f', 4, 2, 8, bb='fixed', start_sc='5f,1f,5f')
V.GLOW[87] = V.G('fx_glow_soft', '1.6f,1.6f,1.6f', 2, 1, 7)


def summon_head():
    attrs = ('attributes:[{id:"minecraft:max_health",base:%d.0d},{id:"minecraft:scale",base:1.1d},'
             '{id:"minecraft:armor",base:14.0d},{id:"minecraft:knockback_resistance",base:1.0d},'
             '{id:"minecraft:follow_range",base:1.0d}]' % HP)
    lantern = ('{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:boss_lantern",'
               '"minecraft:death_protection":{death_effects:[]}}}')
    return ('summon minecraft:ghast ~ ~ ~ {Tags:["ip.sea","ip.boss","ip.b_hringorm","ip.mythic","ip.new","ip.mnewb"],'
            'CustomName:{text:"Hringorm",color:"aqua",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
            'Silent:1b,NoGravity:1b,NoAI:1b,Health:%d.0f,%s,' % (HP, attrs) +
            'equipment:{offhand:' + lantern + '},' + NO_DROPS + ','
            'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b},'
            '{id:"minecraft:water_breathing",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b}],'
            'DeathLootTable:"minecraft:empty"}')


def seg_summon(k):
    model, s = SEGS[k]
    tags = '"ip.hpart","ip.hs","ip.hs%d","ip.hnew"' % k
    rider = ''
    if k > 0:
        w = round(1.25 * s, 2)
        rider = (',Passengers:[{id:"minecraft:interaction",width:%sf,height:%sf,response:1b,'
                 'Tags:["ip.lhit","ip.hpart","ip.hnew"]}]' % (w, w))
    return ('summon minecraft:item_display ~ ~ ~ {Tags:[%s],item_display:"fixed",teleport_duration:2,'
            'brightness:{sky:15,block:11},view_range:4.0f,'
            'item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:%s"}},'
            'transformation:{left_rotation:[0f,1f,0f,0f],right_rotation:[0f,0f,0f,1f],'
            'translation:[0f,%sf,0f],scale:[%sf,%sf,%sf]}%s}' % (tags, model, round(0.62 * s, 3), s, s, s, rider))


def announce(what, color):
    sub = js([t('Hringorm', 'aqua'), t(' uses ', 'gray'), t(what, color, bold=True)])
    return ['title @a[distance=..64] times 0 30 10', f'title @a[distance=..64] subtitle {sub}',
            'title @a[distance=..64] title ""', 'function ip:vfx/boss_charge']


def shout(text_json):
    return ['title @a[distance=..64] times 0 40 10', f'title @a[distance=..64] subtitle {js(text_json)}',
            'title @a[distance=..64] title ""']


HOME = f'@e[type=minecraft:marker,tag=ip.hhome,distance=..96,limit=1,sort=nearest]'
TGT = '@a[distance=..64,gamemode=!spectator,gamemode=!creative]'
RADII = list(range(8, 27))


def build(dp):
    dp.fn(f'{B[3:]}/hist_fill', ['$data modify storage ip:hr b$(u) set value []'] +
          ['$data modify storage ip:hr b$(u) append from storage ip:tmp e'] * HIST)

    # ---------------------------------------------------------------- spawning (at the rise point, under water)
    dp.fn(f'{B[3:]}/spawn', [
        summon_head(),
        # the arena centre it circles (from the rise point back to the centre)
        f'summon minecraft:marker ~{-RISE[0]} ~{-RISE[1]} ~{-RISE[2]} {{Tags:["ip.hpart","ip.hhome","ip.hnew"]}}',
        'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
        f'execute as @e[tag=ip.b_hringorm,tag=ip.intro,sort=nearest,limit=1] at @s run function {B}/build_body',
    ])
    body = ['scoreboard players operation #u ip.t = @s ip.uid',
            'scoreboard players operation @e[tag=ip.hnew] ip.owner = #u ip.t',
            'tag @e[tag=ip.hnew] remove ip.hnew',
            'tp @s ~ ~ ~ ~ -90',
            'scoreboard players set @s ip.cd4 14']
    for k in range(len(SEGS)):
        body += [seg_summon(k),
                 f'scoreboard players set @e[tag=ip.hnew] ip.k {k}',
                 'scoreboard players operation @e[tag=ip.hnew] ip.owner = #u ip.t',
                 'tag @e[tag=ip.hnew] remove ip.hnew']
    body += [
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.hpart","ip.hgoal","ip.hnew"]}',
        'scoreboard players operation @e[tag=ip.hnew] ip.owner = #u ip.t',
        'tag @e[tag=ip.hnew] remove ip.hnew',
        # the whole body starts gathered at the head, under the water, and pours out as it rises
        f'function {B}/point',
        f'function {B}/hist_fill with storage ip:tmp lv',
        f'function {B}/place with storage ip:tmp lv',
    ]
    dp.fn(f'{B[3:]}/build_body', body)

    # ---------------------------------------------------------------- the path
    dp.fn(f'{B[3:]}/point', [
        'execute store result storage ip:tmp e.x double 0.001 run data get entity @s Pos[0] 1000',
        'execute store result score #ly ip.t run data get entity @s Pos[1] 1000',
        'scoreboard players add #ly ip.t 700',
        'execute store result storage ip:tmp e.y double 0.001 run scoreboard players get #ly ip.t',
        'execute store result storage ip:tmp e.z double 0.001 run data get entity @s Pos[2] 1000',
        'data modify storage ip:tmp e.r set from entity @s Rotation[0]',
        'data modify storage ip:tmp e.p set from entity @s Rotation[1]',
        'execute store result storage ip:tmp lv.u int 1 run scoreboard players get @s ip.uid',
    ])
    dp.fn(f'{B[3:]}/push', [
        '$data modify storage ip:hr b$(u) prepend from storage ip:tmp e',
        f'$data remove storage ip:hr b$(u)[{HIST}]',
    ])
    place = ['$data modify storage ip:hr w set from storage ip:hr b$(u)',
             '$tag @e[type=minecraft:item_display,tag=ip.hs,distance=..160,scores={ip.owner=$(u)}] add ip.ho']
    for k, i in enumerate(IDX):
        place.append(f'execute as @e[type=minecraft:item_display,tag=ip.ho,tag=ip.hs{k},distance=..160,limit=1] '
                     f'run function {B}/seg_tp with storage ip:hr w[{i}]')
    place.append('tag @e[tag=ip.ho] remove ip.ho')
    dp.fn(f'{B[3:]}/place', place)
    dp.fn(f'{B[3:]}/seg_tp', ['$tp @s $(x) $(y) $(z) $(r) $(p)'])

    # ---------------------------------------------------------------- moving (always STEP blocks a step)
    dp.fn(f'{B[3:]}/step', [
        'execute positioned ~ ~1.2 ~ rotated as @s unless block ^ ^ ^2.2 #ip:passable run rotate @s ~ -50',
        'execute positioned ~ ~1.2 ~ rotated as @s unless block ^ ^ ^2.2 #ip:passable run return run function ip:boss/hringorm/unstick',
        f'execute rotated as @s run tp @s ^ ^ ^{STEP}',
        f'function {B}/record',
    ])
    dp.fn(f'{B[3:]}/record', ['tag @s add ip.hmoved', f'function {B}/point', f'function {B}/push with storage ip:tmp lv'])
    dp.fn(f'{B[3:]}/unstick', [
        f'execute if block ~ ~3.4 ~ #ip:passable run return run function {B}/climb',
        'rotate @s ~90 0',
    ])
    dp.fn(f'{B[3:]}/climb', [f'tp @s ~ ~{STEP} ~', f'function {B}/record'])
    # the goal it steers at: a point on a circle round its home, R blocks out, a little ahead of it
    for r in RADII:
        dp.fn(f'{B[3:]}/goal_r{r}', [f'execute at {HOME} facing entity @s feet rotated ~32 0 positioned ^ ^ ^{r} '
                                     f'as @e[type=minecraft:marker,tag=ip.hcur] run tp @s ~ ~ ~'])
    goal = ['scoreboard players operation #u ip.t = @s ip.uid',
            'execute as @e[type=minecraft:marker,tag=ip.hgoal,distance=..160] if score @s ip.owner = #u ip.t run tag @s add ip.hcur']
    goal += [f'execute if score @s ip.cd4 matches {r} run function {B}/goal_r{r}' for r in RADII]
    # rising and sinking: its back breaks the water in humps (#hy: 0..3)
    for q, dy in enumerate((-3.5, -0.5, 1.5, -0.5)):
        goal.append(f'execute if score #hy ip.t matches {q} as @e[type=minecraft:marker,tag=ip.hcur] at @s run tp @s ~ ~{dy} ~')
    goal += [
        # turn at most ~11 degrees a tick toward the goal
        'execute positioned ~ ~1.2 ~ rotated as @s positioned ^0.04 ^ ^1 facing entity @e[type=minecraft:marker,tag=ip.hcur,limit=1] feet '
        'positioned ^ ^ ^0.2 positioned ~ ~-1.2 ~ run rotate @s facing ~ ~ ~',
        'tag @e[tag=ip.hcur] remove ip.hcur',
    ]
    dp.fn(f'{B[3:]}/steer', goal)
    dp.fn(f'{B[3:]}/swim', [
        'scoreboard players operation #hy ip.t = @s ip.age',
        'scoreboard players operation #hy ip.t /= #25 ip.var',
        'scoreboard players operation #hy ip.t %= #4 ip.var',
        f'function {B}/steer',
        f'function {B}/step',
    ])
    # two steps a tick: the coil and the ring race round (the goal stays at the surface)
    dp.fn(f'{B[3:]}/race', [
        'scoreboard players set #hy ip.t 1',
        f'function {B}/steer',
        f'function {B}/step',
        f'function {B}/step',
    ])

    # ---------------------------------------------------------------- per tick (from ip:boss/tick)
    dp.fn(f'{B[3:]}/intro_tick', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        f'execute if score @s ip.age matches ..24 run function {B}/climb',
        f'execute if score @s ip.age matches 25.. run function {B}/swim',
        'execute if score @s ip.age matches 1 run particle minecraft:bubble_column_up ~ ~ ~ 2.5 0.5 2.5 0.2 200 force @a[distance=..96]',
        'execute if score @s ip.age matches ..24 run particle minecraft:splash ~ ~2 ~ 2 0.4 2 0.3 30 force @a[distance=..96]',
        'execute if score @s ip.age matches 6 run playsound minecraft:entity.elder_guardian.ambient hostile @a[distance=..96] ~ ~ ~ 3 0.4',
        'execute if score @s ip.age matches 26 run playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..96] ~ ~ ~ 3 0.5',
        'execute if score @s ip.age matches 26 positioned ~ ~2 ~ run function ip:vfx/big/rune',
        f'execute if entity @s[tag=ip.hmoved] run function {B}/settle',
    ])
    dp.fn(f'{B[3:]}/settle', ['tag @s remove ip.hmoved', f'function {B}/point', f'function {B}/place with storage ip:tmp lv'])
    dp.fn(f'{B[3:]}/tick', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        # phase 3 at a quarter of its health
        f'execute if score @s ip.phase matches 1 if score @s ip.hp matches ..2500 run function {B}/phase3',
        f'execute if score @s ip.cd2 matches 1.. run function {B}/attack',
        f'execute if score @s ip.cd2 matches 0 run function {B}/cruise',
        f'execute if entity @s[tag=ip.hmoved] run function {B}/settle',
        f'execute if entity @s[tag=ip.hlane] run function {B}/dip',
        f'execute if score #t5 ip.var matches 0 run function {B}/contact_check',
        f'execute if score #t5 ip.var matches 2 run function {B}/ambient',
    ])
    dp.fn(f'{B[3:]}/cruise', [
        'scoreboard players set @s ip.cd4 14',
        f'function {B}/swim',
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        f'execute unless entity {TGT} run return run scoreboard players set @s ip.cd1 20',
        f'function {B}/pick',
    ])
    dp.fn(f'{B[3:]}/ambient', [
        # cold rune-light streams off its back as it swims
        f'execute as @e[type=minecraft:item_display,tag=ip.hs,distance=..160] if score @s ip.owner = #u ip.t if predicate ip:chance_15 at @s positioned ~ ~1.2 ~ rotated as @s run function {B}/rib',
        f'execute as @e[type=minecraft:item_display,tag=ip.hs,distance=..160] if score @s ip.owner = #u ip.t if predicate ip:chance_15 at @s run particle minecraft:falling_water ~ ~1.2 ~ 0.8 0.4 0.8 0 2 force @a[distance=..64]',
        'execute if score @s ip.phase matches 2 positioned ~ ~2 ~ run particle minecraft:snowflake ~ ~ ~ 2 1 2 0.05 6 force @a[distance=..64]',
    ])
    dp.fn(f'{B[3:]}/rib', V.glow('rune', 76, 'main', orient=True))
    # touching the body hurts (once per 0.8s); a segment ducked under the low point does not
    dp.fn(f'{B[3:]}/contact_check', [
        'tag @s add ip.atkm',
        f'execute as @e[type=minecraft:item_display,tag=ip.hs,tag=!ip.hdip,distance=..160] if score @s ip.owner = #u ip.t at @s positioned ~ ~1.3 ~ '
        'as @a[distance=..2.5,gamemode=!spectator,gamemode=!creative] unless score @s ip.lbc matches 1.. run function ip:boss/hringorm/contact',
        'tag @s remove ip.atkm',
    ])
    dp.fn(f'{B[3:]}/contact', [
        'scoreboard players set @s ip.lbc 16',
        'scoreboard players set #base ip.t 85',
        'function ip:util/sea_hit',
        'effect give @s minecraft:slowness 1 1',
        'playsound minecraft:entity.guardian.attack hostile @a ~ ~ ~ 0.8 0.5',
        'particle minecraft:snowflake ~ ~1 ~ 0.3 0.5 0.3 0.05 12 force @a[distance=..32]',
    ])

    # ---------------------------------------------------------------- attacks
    dp.fn(f'{B[3:]}/pick', [
        'scoreboard players set @s ip.cd3 0',
        'execute if entity @s[tag=ip.hring] run tag @s remove ip.hring',
        'execute if score @s ip.phase matches 2 if score @s ip.cd5 matches 1.. run return run function ip:boss/hringorm/pick_ring',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score @s ip.phase matches 2 if score #r ip.t matches 0..39 run return run scoreboard players set @s ip.cd2 4',
        'execute if score @s ip.phase matches 2 if score #r ip.t matches 40..69 run return run scoreboard players set @s ip.cd2 2',
        'execute if score @s ip.phase matches 2 run return run scoreboard players set @s ip.cd2 3',
        'execute if score #r ip.t matches 0..34 run return run scoreboard players set @s ip.cd2 1',
        'execute if score #r ip.t matches 35..69 run return run scoreboard players set @s ip.cd2 2',
        'scoreboard players set @s ip.cd2 3',
    ])
    dp.fn(f'{B[3:]}/pick_ring', ['scoreboard players set @s ip.cd5 0', 'scoreboard players set @s ip.cd2 4'])
    dp.fn(f'{B[3:]}/attack', [
        'scoreboard players add @s ip.cd3 1',
        f'execute if score @s ip.cd2 matches 1 run return run function {B}/coil',
        f'execute if score @s ip.cd2 matches 2 run return run function {B}/venom',
        f'execute if score @s ip.cd2 matches 3 run return run function {B}/breach',
        f'execute if score @s ip.cd2 matches 4 run return run function {B}/ring',
        f'function {B}/attack_end',
    ])
    dp.fn(f'{B[3:]}/attack_end', [
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'tag @s remove ip.open',
        'tag @s remove ip.hlane',
        'tag @e[tag=ip.hdip] remove ip.hdip',
        f'execute as @e[type=minecraft:marker,tag=ip.hlow,distance=..160] if score @s ip.owner = #u ip.t run kill @s',
        'scoreboard players set @s ip.cd1 64',
        'execute if score @s ip.phase matches 1 run scoreboard players set @s ip.cd1 46',
        'execute if score @s ip.phase matches 2 run scoreboard players set @s ip.cd1 34',
    ])

    # ---- The Coil: radius 26 -> 12 over six seconds, then the red circle (radius 11) is crushed
    dp.fn(f'{B[3:]}/coil', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/coil_start',
        f'execute if score @s ip.cd3 matches 1..140 run function {B}/race',
        'execute if score @s ip.cd3 matches 10..136 if score @s ip.cd4 matches 13.. run function ip:boss/hringorm/tighten',
        f'execute if score @s ip.cd3 matches 1..136 if score #t10 ip.var matches 0 run function {B}/lane_fx',
        f'execute if score @s ip.cd3 matches 150.. run function {B}/attack_end',
    ])
    dp.fn(f'{B[3:]}/tighten', [
        'scoreboard players operation #q ip.t = @s ip.cd3',
        'scoreboard players operation #q ip.t %= #9 ip.var',
        'execute if score #q ip.t matches 0 run scoreboard players remove @s ip.cd4 1',
    ])
    dp.fn(f'{B[3:]}/coil_start', announce('The Coil!', 'aqua') + [
        'scoreboard players set @s ip.cd4 26',
        f'execute at {HOME} run function ip:fx/circle {{s:22.0,s100:2200,d:135,p:41}}',
        f'execute at {HOME} run function {B}/lane',
        'tag @s add ip.hlane',
        f'tellraw @a[distance=..64] {js([t("⚠ ", "red"), t("Get out of the red circle: cross Hringorm where the ", "gray"), t("green lane", "green", bold=True), t(" marks its low point!", "gray")])}',
        'playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..96] ~ ~ ~ 3 0.4',
        'playsound minecraft:block.beacon.activate hostile @a[distance=..96] ~ ~ ~ 2 0.5',
    ])
    # the low point: five markers along a line out from the centre, in a random direction
    lane = ['summon minecraft:marker ~ ~ ~ {Tags:["ip.hpart","ip.hlow0","ip.hnew"]}',
            'execute as @e[type=minecraft:marker,tag=ip.hlow0,tag=ip.hnew] store result entity @s Rotation[0] float 1 run random value 0..359']
    for r in (9, 13, 17, 21, 25):
        lane.append(f'execute as @e[type=minecraft:marker,tag=ip.hlow0,tag=ip.hnew] at @s rotated as @s positioned ^ ^ ^{r} '
                    'run summon minecraft:marker ~ ~ ~ {Tags:["ip.hpart","ip.hlow","ip.hnew"]}')
    lane += ['scoreboard players operation @e[tag=ip.hnew] ip.owner = #u ip.t',
             'tag @e[tag=ip.hlow0] add ip.hlow',
             'tag @e[tag=ip.hnew] remove ip.hnew']
    dp.fn(f'{B[3:]}/lane', lane)
    # the lane glows green from the centre out (redrawn twice a second)
    dp.fn(f'{B[3:]}/lane_fx', [
        f'execute as @e[type=minecraft:marker,tag=ip.hlow0,distance=..160] if score @s ip.owner = #u ip.t at @s rotated as @s '
        f'positioned ^ ^0.15 ^7 rotated ~ 0 run function {B}/lane_glow',
    ])
    dp.fn(f'{B[3:]}/lane_glow', V.glow('heal', 85, 'main', orient=True))
    # body segments near the lane duck under the water
    dp.fn(f'{B[3:]}/dip', [
        'tag @e[tag=ip.hdip] remove ip.hdip',
        f'execute as @e[type=minecraft:marker,tag=ip.hlow,distance=..160] if score @s ip.owner = #u ip.t at @s '
        f'as @e[type=minecraft:item_display,tag=ip.hs,distance=..3.6] if score @s ip.owner = #u ip.t run function {B}/dip_seg',
    ])
    dp.fn(f'{B[3:]}/dip_seg', ['tag @s add ip.hdip', 'execute at @s run tp @s ~ ~-2.8 ~'])
    crush = ['scoreboard players set #base ip.t 260',
             'playsound minecraft:entity.generic.explode hostile @a[distance=..96] ~ ~ ~ 2 0.5',
             'playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..96] ~ ~ ~ 2 0.7',
             'particle minecraft:splash ~ ~0.5 ~ 6 0.5 6 0.5 300 force @a[distance=..96]',
             'function ip:vfx/big/rune', 'function ip:vfx/pillar/rune']
    dp.fn(f'{B[3:]}/coil_crush', crush + [
        'execute as @a[distance=..11,gamemode=!spectator,gamemode=!creative] run function ip:boss/hringorm/crushed'])
    dp.fn(f'{B[3:]}/ring_crush', crush + [
        'execute as @a[distance=..8,gamemode=!spectator,gamemode=!creative] run function ip:boss/hringorm/crushed'])
    dp.fn(f'{B[3:]}/crushed', ['function ip:util/sea_hit', 'function ip:util/knock_up', 'effect give @s minecraft:slowness 3 2'])

    # ---- Rune Venom: rune circles under players and around the arena fill, then poison the water
    spots = []
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        r = 12 if i % 2 else 18
        spots.append(f'execute if predicate ip:chance_50 positioned ~{V._f(r * math.cos(a))} ~ ~{V._f(r * math.sin(a))} run function {B}/rune_mark')
    dp.fn(f'{B[3:]}/venom_spots', spots)
    dp.fn(f'{B[3:]}/venom', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/venom_start',
        f'execute if score @s ip.cd3 matches 1.. run function {B}/swim',
        f'execute if score @s ip.cd3 matches 18 if score @s ip.phase matches 1.. run function {B}/venom_wave',
        f'execute if score @s ip.cd3 matches 70.. run function {B}/attack_end',
    ])
    dp.fn(f'{B[3:]}/venom_start', announce('Rune Venom!', 'green') + [
        f'execute as {TGT} at @s run function {B}/rune_mark',
        f'execute at {HOME} run function {B}/venom_spots',
        'playsound minecraft:block.respawn_anchor.charge hostile @a[distance=..96] ~ ~ ~ 2 0.6',
        'playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..96] ~ ~ ~ 1.5 0.8',
    ])
    # phase 2+: a second set, where they ran to
    dp.fn(f'{B[3:]}/venom_wave', [f'execute as {TGT} at @s run function {B}/rune_mark',
                                  f'execute at {HOME} run function {B}/venom_spots'])
    dp.fn(f'{B[3:]}/rune_mark', ['function ip:fx/circle {s:7.0,s100:700,d:34,p:42}'] + V.glow('rune', 86, 'main', 0.1))
    # payload: a rune pool that poisons the water for six seconds
    dp.fn(f'{B[3:]}/rune_pool', [
        'summon minecraft:item_display ~ ~0.08 ~ {Tags:["ip.fx","ip.fx_life","ip.new"],item_display:"fixed",'
        'brightness:{sky:15,block:15},view_range:3f,item:{id:"minecraft:music_disc_far",count:1,'
        'components:{"minecraft:item_model":"ip:rune_circle"}},transformation:{left_rotation:[0f,0f,0f,1f],'
        'right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.5f,0.5f,0.5f]}}',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.k 7',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.age 0',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.owner = #u ip.t',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
        'playsound minecraft:block.respawn_anchor.deplete hostile @a[distance=..48] ~ ~ ~ 1.2 0.7',
        'particle minecraft:bubble_column_up ~ ~0.2 ~ 1.6 0.2 1.6 0.1 30 force @a[distance=..48]',
    ])
    dp.fn(f'{B[3:]}/pool_tick', [
        'execute if score @s ip.age matches 1 run data merge entity @s {start_interpolation:0,interpolation_duration:6,transformation:{scale:[7f,7f,7f]}}',
        'scoreboard players operation #q ip.t = @s ip.age',
        'scoreboard players operation #q ip.t %= #10 ip.var',
        'execute if score #q ip.t matches 0 as @a[distance=..3.6,gamemode=!spectator,gamemode=!creative] run function ip:boss/hringorm/pool_hurt',
        'execute if score #q ip.t matches 0 run particle minecraft:bubble ~ ~0.2 ~ 1.6 0.1 1.6 0.02 10 force @a[distance=..48]',
        f'execute if score #q ip.t matches 5 run particle {V.dust(0x7DFF8A, 1.4)} ~ ~0.25 ~ 1.8 0.05 1.8 0 6 force @a[distance=..48]',
        'execute if score @s ip.age matches 20 run function ip:boss/hringorm/pool_pulse',
        'execute if score @s ip.age matches 60 run function ip:boss/hringorm/pool_pulse',
        'execute if score @s ip.age matches 100 run function ip:boss/hringorm/pool_pulse',
        'execute if score @s ip.age matches 120 run data merge entity @s {start_interpolation:0,interpolation_duration:10,transformation:{scale:[0.1f,0.1f,0.1f]}}',
        'execute if score @s ip.age matches 131.. run kill @s',
    ])
    dp.fn(f'{B[3:]}/pool_pulse', V.glow('runevenom', 86, 'main', 0.1) + V.glow('runevenom', 87, 'core', 0.4))
    dp.fn(f'{B[3:]}/pool_hurt', [
        'scoreboard players set #base ip.t 30',
        'function ip:util/sea_hit',
        'effect give @s minecraft:poison 3 1',
    ])

    # ---- Breach: dives, comes up under a marked rune, lies stunned on the surface (an Opening)
    dp.fn(f'{B[3:]}/breach', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/breach_start',
        f'execute if score @s ip.cd3 matches 2..21 run function {B}/dive',
        f'execute if score @s ip.cd3 matches 22 run function {B}/breach_hide',
        'execute if score @s ip.cd3 matches 23..48 run particle minecraft:bubble_column_up ~ ~3 ~ 1 0.4 1 0.1 8 force @a[distance=..64]',
        f'execute if score @s ip.cd3 matches 49..62 run function {B}/rise',
        f'execute if score @s ip.cd3 matches 63..71 run function {B}/breach_arc',
        f'execute if score @s ip.cd3 matches 72 run function {B}/breach_open',
        f'execute if score @s ip.cd3 matches 72..95 if block ~ ~0.8 ~ #ip:hover_air run function {B}/fall',
        'execute if score @s ip.cd3 matches 73..125 positioned ~ ~2 ~ run particle minecraft:crit ~ ~ ~ 1.2 0.4 1.2 0.1 4 force @a[distance=..64]',
        f'execute if score @s ip.cd3 matches 125.. run function {B}/attack_end',
    ])
    dp.fn(f'{B[3:]}/breach_start', [
        f'execute unless entity {TGT} run return run function {B}/attack_end',
    ] + announce('Breach!', 'aqua') + [
        f'execute as @r[distance=..64,gamemode=!spectator,gamemode=!creative] at @s run function ip:fx/circle {{s:9.0,s100:900,d:50,p:43}}',
        'playsound minecraft:entity.player.splash.high_speed hostile @a[distance=..96] ~ ~ ~ 2 0.4',
        'rotate @s ~ 55',
    ])
    dp.fn(f'{B[3:]}/dive', [
        'rotate @s ~ 55',
        f'execute positioned ~ ~1.2 ~ rotated as @s if block ^ ^ ^2.2 #ip:passable run function {B}/dive_step',
        'particle minecraft:splash ~ ~2 ~ 1 0.3 1 0.1 8 force @a[distance=..64]',
    ])
    dp.fn(f'{B[3:]}/dive_step', [f'execute rotated as @s run tp @s ^ ^ ^{STEP * 2}', f'function {B}/record'])
    dp.fn(f'{B[3:]}/breach_hide', [
        'execute as @e[type=minecraft:item_display,tag=ip.fx_fill] if score @s ip.owner = #u ip.t if score @s ip.anim matches 43 run tag @s add ip.hbr',
        f'execute unless entity @e[tag=ip.hbr] run return run function {B}/attack_end',
        f'execute at @e[tag=ip.hbr,limit=1] run tp @s ~ ~-7 ~ ~ -90',
        'tag @e[tag=ip.hbr] remove ip.hbr',
        f'function {B}/point',
        f'function {B}/hist_fill with storage ip:tmp lv',
        f'function {B}/place with storage ip:tmp lv',
    ])
    dp.fn(f'{B[3:]}/rise', ['rotate @s ~ -90', f'function {B}/climb', f'function {B}/climb'])
    dp.fn(f'{B[3:]}/breach_arc', ['rotate @s ~ ~20', f'execute rotated as @s run tp @s ^ ^ ^{STEP * 2}', f'function {B}/record'])
    dp.fn(f'{B[3:]}/fall', [f'tp @s ~ ~-{STEP} ~', f'function {B}/record'])
    dp.fn(f'{B[3:]}/breach_hit', [
        'scoreboard players set #base ip.t 200',
        'function ip:util/hit_radius {r:4.5}',
        'execute as @a[distance=..4.5,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:splash ~ ~1 ~ 2 1.5 2 0.4 240 force @a[distance=..96]',
        'particle minecraft:bubble_column_up ~ ~0.5 ~ 2 0.5 2 0.3 140 force @a[distance=..96]',
        'function ip:vfx/pillar/rune',
        'playsound minecraft:entity.generic.explode hostile @a[distance=..96] ~ ~ ~ 1.6 0.5',
        'playsound minecraft:entity.player.splash.high_speed hostile @a[distance=..96] ~ ~ ~ 2 0.4',
    ])
    dp.fn(f'{B[3:]}/breach_open', [
        'tag @s add ip.open',
        # it falls flat onto the water
        'rotate @s ~ 0',
    ] + shout([t('Hringorm is stunned! ', 'gold', bold=True), t('Hit it now for double damage.', 'yellow')]) + [
        'playsound minecraft:entity.zombie.attack_iron_door hostile @a[distance=..64] ~ ~ ~ 1 0.4',
        'particle minecraft:splash ~ ~1 ~ 2.5 0.5 2.5 0.3 120 force @a[distance=..64]',
    ])

    # ---- phase 3: the tail bites the head (radius 22 -> 9, the centre is crushed, venom on the outside)
    dp.fn(f'{B[3:]}/ring', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/ring_start',
        f'execute if score @s ip.cd3 matches 1..150 run function {B}/race',
        'execute if score @s ip.cd3 matches 10..140 if score @s ip.cd4 matches 10.. run function ip:boss/hringorm/tighten_ring',
        f'execute if score @s ip.cd3 matches 1..140 if score #t10 ip.var matches 0 run function {B}/lane_fx',
        f'execute if score @s ip.cd3 matches 50 at {HOME} run function {B}/venom_spots',
        f'execute if score @s ip.cd3 matches 165.. run function {B}/attack_end',
    ])
    dp.fn(f'{B[3:]}/tighten_ring', [
        'scoreboard players operation #q ip.t = @s ip.cd3',
        'scoreboard players operation #q ip.t %= #10 ip.var',
        'execute if score #q ip.t matches 0 run scoreboard players remove @s ip.cd4 1',
    ])
    dp.fn(f'{B[3:]}/ring_start', announce('The Tail Bites the Head!', 'aqua') + [
        'scoreboard players set @s ip.cd4 22',
        f'execute at {HOME} run function ip:fx/circle {{s:16.0,s100:1600,d:145,p:44}}',
        f'execute at {HOME} run function {B}/lane',
        'tag @s add ip.hlane',
        'playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..96] ~ ~ ~ 3 0.35',
        'playsound minecraft:entity.wither.spawn hostile @a[distance=..96] ~ ~ ~ 1 1.4',
    ])

    # ---------------------------------------------------------------- phases
    dp.fn(f'{B[3:]}/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout([t('Hringorm: ', 'aqua', bold=True), t('the runes wake in the water!', 'green')]) + [
        'playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..96] ~ ~ ~ 3 0.5',
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 12',
    ])
    dp.fn(f'{B[3:]}/phase3', [
        'scoreboard players set @s ip.phase 2',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
        # the first thing it does in phase 3 is close the ring
        'scoreboard players set @s ip.cd5 1',
    ] + shout([t('Hringorm: ', 'aqua', bold=True), t('the tail finds the head. The circle closes!', 'red')]) + [
        'playsound minecraft:entity.wither.spawn hostile @a[distance=..96] ~ ~ ~ 1 0.6',
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 20',
    ])

    # ---------------------------------------------------------------- death and cleanup
    n = len(SEGS)
    dp.fn(f'{B[3:]}/dying_tick', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players operation #kk ip.t = @s ip.cd3',
        f'scoreboard players set #nseg ip.t {n}',
        'scoreboard players operation #kk ip.t *= #nseg ip.t',
        'scoreboard players operation #kk ip.t /= #40 ip.var',
        'scoreboard players operation #kk ip.t *= #-1 ip.var',
        f'scoreboard players add #kk ip.t {n}',
        f'execute as @e[type=minecraft:item_display,tag=ip.hs,distance=..160] if score @s ip.owner = #u ip.t if score @s ip.k >= #kk ip.t at @s run function {B}/seg_pop',
    ])
    dp.fn(f'{B[3:]}/seg_pop', [
        'execute if predicate ip:chance_50 positioned ~ ~1 ~ run function ip:vfx/burst/rune',
        'particle minecraft:splash ~ ~1 ~ 0.8 0.5 0.8 0.2 16 force @a[distance=..64]',
        'execute if predicate ip:chance_15 run playsound minecraft:entity.generic.explode hostile @a[distance=..64] ~ ~ ~ 0.5 1.2',
        'execute on passengers run kill @s',
        'kill @s',
    ])
    dp.fn(f'{B[3:]}/remove', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @e[tag=ip.hpart] if score @s ip.owner = #u ip.t run kill @s',
        'execute store result storage ip:tmp lv.u int 1 run scoreboard players get @s ip.uid',
        f'function {B}/forget with storage ip:tmp lv',
    ])
    dp.fn(f'{B[3:]}/forget', ['$data remove storage ip:hr b$(u)'])
    loot(dp)


def loot(dp):
    from sys_creatures import item, book

    def chest_pool(entries, chance=None, rolls=1):
        p = {'rolls': rolls, 'entries': entries}
        if chance is not None:
            p['condition'] = {'type': 'minecraft:random_chance', 'chance': chance}
        return p
    calling = {'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}
    dp.loot('bosses/hringorm', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['hringorm'] + [
        chest_pool([item('hringorm_scale', (3, 5))]),
        chest_pool([item('relic_shard', (1, 2))]),
        chest_pool([item('tidal_essence')], 0.5),
        chest_pool([item('ench_prismarine', (3, 6))]),
        chest_pool([item('storm_core', (2, 3))]),
        chest_pool([item('will_of_ocean')], 0.15),
        chest_pool([item('great_sea_chest')], 0.6),
        chest_pool([book('anglers_call', 5, 3), book('tidebreaker', 5, 3), book('brine_skin', 4, 3),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('deep_pull', 3, 2)], 0.8),
        chest_pool([calling], 0.2),
    ]})
