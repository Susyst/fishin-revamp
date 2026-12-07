"""Poseidon (final fishing boss), summoned at the Altar of Poseidon that players build themselves.

The altar: a 5x5 floor of Dark Prismarine, one Prismarine block in the middle with a Conduit on top,
and a Sea Lantern pillar 3 blocks tall on each corner. The Conduit has to be underwater (or out in the
rain). Throw a Trident Offering at the Conduit and Poseidon rises from it.

Poseidon is an invisible, scaled-up zombie that wears his body (skin layers, a crowned head, a giant
trident) and floats over the altar by his own tick, never by mob AI. Three phases:
  0 Lord of the Sea    Trident Volley, Tidal Ring, Trident Rain
  1 Call of the Deep   (66%) also calls the fallen bosses' servants, one boss at a time; while any of
                       them stand, a tide shield takes three quarters of the damage he would take
  2 Wrath              (33%) Wrath of Heaven (lightning on everyone), Maelstrom (pulls everyone in);
                       his hits Drench you
"""
import sys_vfx as V
from core import js, t
from sys_base import OBJECTIVES
from sys_fx import payload
from sys_creatures import BOSS_EVERYDAY, prop, skin, summon_cmd, NO_DROPS, INVISIBLE

OBJECTIVES.update({'ip.wave': 'dummy'})

payload(23, 'ip:boss/poseidon/volley_hit')
payload(24, 'ip:boss/poseidon/ring_hit')
payload(25, 'ip:boss/poseidon/rain_hit')
payload(26, 'ip:boss/poseidon/wrath_hit')
payload(27, 'ip:boss/poseidon/whirl_hit')

B = 'ip:boss/poseidon'
HP = 1000              # max_health is capped at 1024; he takes a third of all damage instead (3000 effective)
ALTAR_CD = 12000      # ticks between summons, server-wide (10 minutes)
NAME = 'Poseidon'
TGT = '@a[distance=..32,gamemode=!spectator,gamemode=!creative]'

LANTERN = ('{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:boss_lantern",'
           '"minecraft:death_protection":{death_effects:[]}}}')

# the altar, relative to the Conduit block (corner-aligned): (dx, dy, dz, block)
ALTAR = [(x, -2, z, 'minecraft:dark_prismarine') for x in range(-2, 3) for z in range(-2, 3)]
ALTAR += [(0, -1, 0, 'minecraft:prismarine')]
ALTAR += [(x, y, z, 'minecraft:sea_lantern') for x in (-2, 2) for z in (-2, 2) for y in (-1, 0, 1)]

# servants for Call of the Deep: (creature, how many) per fallen boss
ECHOES = [('Brinebeard', 'gold', [('boarding_pirate', 3)]),
          ('The Coral Matriarch', 'light_purple', [('coral_guard', 2)]),
          ('The Siren Queen', 'dark_purple', [('siren_thrall', 3)]),
          ('The Leviathan', 'yellow', [('storm_rider', 1), ('tempest_eel', 2)])]


def announce_lines(what, color):
    sub = js([t(NAME, 'red'), t(' uses ', 'gray'), t(what, color, bold=True)])
    return ['title @a[distance=..48] times 0 30 10', f'title @a[distance=..48] subtitle {sub}',
            'title @a[distance=..48] title ""', 'function ip:vfx/boss_charge']


def shout_lines(text_json):
    return ['title @a[distance=..48] times 0 40 10', f'title @a[distance=..48] subtitle {js(text_json)}',
            'title @a[distance=..48] title ""']


def build(dp):
    altar(dp)
    boss(dp)


# ====================================================================== the altar
def altar(dp):
    # an offering item near a Conduit (it floats, so look under it and around it)
    look = []
    for dy in range(0, -6, -1):
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            look.append(f'execute positioned ~{dx} ~{dy} ~{dz} align xyz if block ~ ~ ~ minecraft:conduit run return run function ip:altar/check')
    dp.fn('altar/try', look + [
        'execute if score @s ip.age matches 1 run return 0',
        'scoreboard players set @s ip.age 1',
    ])
    # runs at the Conduit block's corner, as the offering item
    chk = []
    for dx, dy, dz, blk in ALTAR:
        chk.append(f'execute unless block ~{dx} ~{dy} ~{dz} {blk} run return run function ip:altar/incomplete')
    chk += [
        'execute unless block ~ ~ ~ minecraft:conduit[waterlogged=true] positioned ~0.5 ~1 ~0.5 unless predicate ip:in_rain run return run function ip:altar/dry',
        'execute if score #altar_cd ip.var matches 1.. run return run function ip:altar/resting',
        'execute positioned ~0.5 ~ ~0.5 run function ip:altar/summon',
    ]
    dp.fn('altar/check', chk)
    for fn, msg in (('incomplete', 'The altar is not finished. The Almanac shows how to build it.'),
                    ('dry', 'The Conduit must be underwater, or out in the rain.')):
        dp.fn(f'altar/{fn}', [
            'execute if score @s ip.age matches 1 run return 0',
            'scoreboard players set @s ip.age 1',
            f'tellraw @a[distance=..12] {js([t("🔱 ", "aqua"), t(msg, "gray")])}',
            'execute positioned ~0.5 ~0.5 ~0.5 run particle minecraft:smoke ~ ~ ~ 0.3 0.3 0.3 0.02 12 force @a[distance=..32]',
        ])
    dp.fn('altar/resting', [
        'execute if score @s ip.age matches 1 run return 0',
        'scoreboard players set @s ip.age 1',
        'scoreboard players operation #s ip.t = #altar_cd ip.var',
        'scoreboard players operation #s ip.t /= #20 ip.var',
        f'tellraw @a[distance=..12] {js([t("🔱 ", "aqua"), t("The sea is still. Poseidon can be called again in ", "gray"), {"score": {"name": "#s", "objective": "ip.t"}, "color": "yellow"}, t(" seconds.", "gray")])}',
    ])
    # runs at the centre of the Conduit block, as the offering item
    dp.fn('altar/summon', [
        'scoreboard players set #altar_cd ip.var %d' % ALTAR_CD,
        'scoreboard players set #me ip.t 0',
        'scoreboard players set #won ip.t 0',
        'execute on origin run tag @s add ip.me',
        'execute unless entity @a[tag=ip.me] run tag @p[distance=..12] add ip.me',
        'execute as @a[tag=ip.me,limit=1] run scoreboard players operation #me ip.t = @s ip.pid',
        'kill @s',
        'weather thunder 600',
        'function ip:vfx/pillar/divine',
        'function ip:vfx/shock/divine',
        'execute positioned ~ ~1 ~ run function ip:vfx/big/divine',
    ] + [f'execute positioned ~{x} ~2 ~{z} run function ip:vfx/pillar/gold' for x in (-2, 2) for z in (-2, 2)] + [
        'playsound minecraft:block.conduit.activate hostile @a ~ ~ ~ 3 0.5',
        'playsound minecraft:item.trident.thunder hostile @a ~ ~ ~ 3 0.6',
        f'tellraw @a {js([t("🔱 ", "aqua"), t("The sea goes quiet... ", "gray", italic=True), t("POSEIDON", "aqua", bold=True), t(" rises.", "gray", italic=True)])}',
        f'execute positioned ~ ~1 ~ run function {B}/spawn',
        'tag @a[tag=ip.me] remove ip.me',
    ])
    dp.fn('altar/tick', [
        'execute if score #altar_cd ip.var matches 1.. run scoreboard players remove #altar_cd ip.var 10',
    ])


# ====================================================================== Poseidon
def boss(dp):
    eq = ('equipment:{head:' + prop('poseidon_face') + ',chest:' + skin('poseidon', 'chest') +
          ',feet:' + skin('poseidon', 'feet') + ',mainhand:' + prop('poseidon_spear') + ',offhand:' + LANTERN + '},' +
          NO_DROPS + ',' + INVISIBLE.rstrip(','))
    attrs = ('attributes:[{id:"minecraft:max_health",base:%d.0d},{id:"minecraft:attack_damage",base:10.0d},'
             '{id:"minecraft:scale",base:3.0d},{id:"minecraft:knockback_resistance",base:1.0d},'
             '{id:"minecraft:armor",base:12.0d},{id:"minecraft:follow_range",base:40.0d},'
             '{id:"minecraft:spawn_reinforcements",base:0.0d}]' % HP)
    dp.fn(f'boss/poseidon/spawn', [
        'summon minecraft:zombie ~ ~ ~ {Tags:["ip.sea","ip.boss","ip.b_poseidon","ip.new"],'
        'CustomName:{text:"Poseidon",color:"red",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
        'NoGravity:1b,Silent:1b,CanPickUpLoot:0b,CanBreakDoors:0b,Health:%d.0f,' % HP + attrs + ',' + eq +
        ',DeathLootTable:"minecraft:empty"}',
        'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
        f'execute as @e[tag=ip.b_poseidon,tag=ip.intro,sort=nearest,limit=1] at @s run function {B}/home',
    ])
    # the altar point he keeps to
    dp.fn('boss/poseidon/home', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.palt","ip.new"]}',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.palt,tag=ip.new] ip.owner = #u ip.t',
        'tag @e[type=minecraft:marker,tag=ip.palt,tag=ip.new] remove ip.new',
        'scoreboard players set @s ip.wave 0',
    ])
    dp.fn('boss/poseidon/intro_tick', [
        'tp @s ~ ~0.06 ~',
        'particle minecraft:bubble_column_up ~ ~ ~ 1.2 0.3 1.2 0.2 30 force @a[distance=..64]',
        'execute if score @s ip.age matches 1 run playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 3 0.5',
        'execute if score @s ip.age matches 40 run playsound minecraft:item.trident.thunder hostile @a ~ ~ ~ 3 0.8',
        'execute if score @s ip.age matches 40 run function ip:vfx/bolt',
    ])
    dp.fn('boss/poseidon/tick', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        f'function {B}/hover',
        f'function {B}/aura',
        f'execute if score @s ip.phase matches 1 if score @s ip.hp matches ..{HP * 10 * 33 // 100} run function {B}/phase3',
        f'execute if score #t10 ip.var matches 0 run function {B}/guard_check',
        f'execute if score @s ip.cd2 matches 1.. run return run function {B}/attack',
        f'function {B}/drift',
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        f'execute unless entity {TGT} run return run scoreboard players set @s ip.cd1 20',
        f'function {B}/pick',
    ])
    # float 2 to 3 blocks over what is below
    dp.fn('boss/poseidon/hover', [
        'execute unless block ~ ~-2 ~ #ip:hover_air run return run tp @s ~ ~0.06 ~',
        'execute if block ~ ~-3 ~ #ip:hover_air run tp @s ~ ~-0.05 ~',
    ])
    # a ring of water around him, gold sparks in phase 3
    # v0.6: two ribbons of sea-light orbit him (aqua low, gold high) and trail behind as he moves
    aura = ['scoreboard players operation #pa ip.t = #tick ip.var', 'scoreboard players operation #pa ip.t %= #16 ip.var',
            'execute if score #t10 ip.var matches 0 run particle minecraft:dripping_water ~ ~2 ~ 1.2 1.5 1.2 0 3 force @a[distance=..48]',
            'execute if score @s ip.phase matches 2 if score #t10 ip.var matches 5 run particle minecraft:electric_spark ~ ~4 ~ 1.2 1.6 1.2 0.2 4 force @a[distance=..48]',
            'execute if entity @s[tag=ip.guard] if score #t10 ip.var matches 0 run function ip:boss/poseidon/aura_guard']
    for i in range(8):
        aura.append(f'execute if score #pa ip.t matches {2 * i} run function ip:boss/poseidon/aura_o{i}')
        dp.fn(f'boss/poseidon/aura_o{i}', [
            f'execute rotated {45 * i} 0 positioned ^ ^1.3 ^2.1 rotated ~-90 -10 run function ip:boss/poseidon/aura_rib',
            f'execute rotated {45 * i + 180} 0 positioned ^ ^3.0 ^1.7 rotated ~-90 10 run function ip:boss/poseidon/aura_rib2',
        ])
    dp.fn('boss/poseidon/aura', aura)
    dp.fn('boss/poseidon/aura_rib', V.glow('divine', 62, 'main', orient=True))
    dp.fn('boss/poseidon/aura_rib2', V.glow('divine', 62, 'acc', orient=True))
    dp.fn('boss/poseidon/aura_guard', V.glow('divine', 9, 'main', 2.4) + V.glow('divine', 2, 'core', 2.4))
    # v0.5: he circles the nearest player at 7 to 11 blocks, closes in fast and backs off fast,
    # never further than 14 from the altar. ip.spin flips his circling direction every few seconds.
    dp.fn('boss/poseidon/drift', [
        'execute as @e[type=minecraft:marker,tag=ip.palt] if score @s ip.owner = #u ip.t run tag @s add ip.pcur',
        'execute unless entity @e[type=minecraft:marker,tag=ip.pcur,distance=..14] facing entity @e[type=minecraft:marker,tag=ip.pcur,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.3 run tp @s ~ ~ ~ ~ 0',
        'tag @e[tag=ip.pcur] remove ip.pcur',
        f'execute unless entity {TGT} run return 0',
        'execute store result score #r ip.t run random value 0..79',
        'execute if score #r ip.t matches 0 run scoreboard players add @s ip.spin 1',
        'execute if score @s ip.spin matches 2.. run scoreboard players set @s ip.spin 0',
        f'execute facing entity @p[gamemode=!spectator,gamemode=!creative] feet run rotate @s ~ 0',
        'execute if entity @p[distance=..7,gamemode=!spectator,gamemode=!creative] rotated as @s positioned ^ ^ ^-0.25 if block ~ ~ ~ #ip:passable if block ~ ~3 ~ #ip:passable run return run tp @s ~ ~ ~',
        'execute unless entity @p[distance=..11,gamemode=!spectator,gamemode=!creative] rotated as @s positioned ^ ^ ^0.32 if block ~ ~ ~ #ip:passable if block ~ ~3 ~ #ip:passable run return run tp @s ~ ~ ~',
        'execute if score @s ip.spin matches 0 rotated as @s positioned ^0.28 ^ ^ if block ~ ~ ~ #ip:passable if block ~ ~3 ~ #ip:passable run return run tp @s ~ ~ ~',
        'execute if score @s ip.spin matches 1 rotated as @s positioned ^-0.28 ^ ^ if block ~ ~ ~ #ip:passable if block ~ ~3 ~ #ip:passable run return run tp @s ~ ~ ~',
        f'execute if score #t5 ip.var matches 0 run particle {V.dct(0xFFFFFF, 0x5FF2E0, 1.3)} ~ ~0.3 ~ 0.6 0.1 0.6 0 4 force @a[distance=..48]',
    ])

    # ---- Riptide Surge: a line flashes toward the nearest player, then he tears down it
    dp.fn('boss/poseidon/surge', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/surge_aim',
        f'execute if score @s ip.cd3 matches 13..19 run function {B}/surge_step',
        f'execute if score @s ip.cd3 matches 20.. run function {B}/attack_end',
    ])
    dp.fn('boss/poseidon/surge_aim', announce_lines('Riptide Surge!', 'aqua') + [
        'execute facing entity @p[gamemode=!spectator,gamemode=!creative] feet run rotate @s ~ 0',
        'execute rotated as @s positioned ^ ^ ^7 run function ip:fx/line {w:2.4,l:14.0,h:7.0,l100:1400,d:12,p:0}',
        'playsound minecraft:item.trident.riptide_3 hostile @a[distance=..48] ~ ~ ~ 2 0.7',
        'tag @a remove ip.surged',
    ])
    dp.fn('boss/poseidon/surge_step', [
        'execute rotated as @s positioned ^ ^ ^2 if block ~ ~ ~ #ip:passable if block ~ ~3 ~ #ip:passable run tp @s ~ ~ ~',
        f'execute at @s run function {B}/surge_trail',
        f'particle {V.dct(0xFFFFFF, 0x5FF2E0, 1.8)} ~ ~1 ~ 0.6 0.8 0.6 0 14 force @a[distance=..48]',
        'particle minecraft:splash ~ ~0.5 ~ 0.8 0.4 0.8 0.2 20 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 13 run function ip:vfx/burst/divine',
        f'execute positioned ~ ~1 ~ as @a[distance=..2.8,tag=!ip.surged,gamemode=!spectator,gamemode=!creative] run function {B}/surge_hit',
    ])
    dp.fn('boss/poseidon/surge_trail', V.glow('divine', 63, 'main', y=1.2, orient=True) + V.glow('gold', 60, 'core', y=1.2, orient=True))
    dp.fn('boss/poseidon/surge_hit', [
        'tag @s add ip.surged',
        'scoreboard players set #base ip.t 70',
        f'function {B}/hit_player',
        f'function {B}/drench',
        'effect give @s minecraft:levitation 1 2 true',
        'playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 1.5 0.8',
    ])

    # ---------------------------------------------------------------- attack choice
    dp.fn('boss/poseidon/pick', [
        'scoreboard players set @s ip.cd3 0',
        'execute store result score #r ip.t run random value 0..99',
        # Call of the Deep: as soon as phase 2 starts, then whenever the last servants are down
        'execute if score @s ip.phase matches 1.. unless entity @s[tag=ip.guard] if score @s ip.wave matches ..3 if score #r ip.t matches 0..39 run return run scoreboard players set @s ip.cd2 4',
        'execute if score @s ip.phase matches 2 if score #r ip.t matches 40..59 run return run scoreboard players set @s ip.cd2 5',
        'execute if score @s ip.phase matches 2 if score #r ip.t matches 60..79 run return run scoreboard players set @s ip.cd2 6',
        'execute if score #r ip.t matches 0..27 run return run scoreboard players set @s ip.cd2 1',
        'execute if score #r ip.t matches 28..51 run return run scoreboard players set @s ip.cd2 2',
        'execute if score #r ip.t matches 52..75 run return run scoreboard players set @s ip.cd2 7',
        'scoreboard players set @s ip.cd2 3',
    ])
    dp.fn('boss/poseidon/attack', [
        'scoreboard players add @s ip.cd3 1',
        f'execute if score @s ip.cd2 matches 1 run return run function {B}/volley',
        f'execute if score @s ip.cd2 matches 2 run return run function {B}/ring',
        f'execute if score @s ip.cd2 matches 3 run return run function {B}/rain',
        f'execute if score @s ip.cd2 matches 4 run return run function {B}/call',
        f'execute if score @s ip.cd2 matches 5 run return run function {B}/wrath',
        f'execute if score @s ip.cd2 matches 6 run return run function {B}/whirl',
        f'execute if score @s ip.cd2 matches 7 run return run function {B}/surge',
        f'function {B}/attack_end',
    ])
    dp.fn('boss/poseidon/attack_end', [
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'tag @s remove ip.open',
        'scoreboard players set @s ip.cd1 30',
        'execute if score @s ip.phase matches 1 run scoreboard players set @s ip.cd1 24',
        'execute if score @s ip.phase matches 2 run scoreboard players set @s ip.cd1 18',
    ])
    gold = V.PAL['gold']

    # ---- Trident Volley: a line through every player (up to 4); golden tridents tear down them
    line = 'function ip:fx/line {w:1.6,l:22.0,h:11.0,l100:2200,d:26,p:23}'
    volley = [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @a[distance=..30,gamemode=!spectator,gamemode=!creative,sort=nearest,limit=4] run tag @s add ip.pvt',
        f'execute as @a[tag=ip.pvt] at @s facing entity @e[tag=ip.b_poseidon,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^11 rotated ~180 0 run {line}',
        'tag @a[tag=ip.pvt] remove ip.pvt',
        'playsound minecraft:item.trident.return hostile @a ~ ~ ~ 2 0.6',
    ]
    dp.fn('boss/poseidon/volley', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/poseidon/volley_aim',
        'execute if score @s ip.cd3 matches 2..26 run particle minecraft:electric_spark ~ ~5 ~ 0.6 0.6 0.6 0.1 3 force @a[distance=..48]',
        'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 34 run function ip:boss/poseidon/volley_aim2',
        'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 40.. run function ip:boss/poseidon/attack_end',
        'execute if score @s ip.cd3 matches 66.. run function ip:boss/poseidon/attack_end',
    ])
    dp.fn('boss/poseidon/volley_aim', announce_lines('Trident Volley!', 'gold') + volley)
    dp.fn('boss/poseidon/volley_aim2', volley)
    # runs as the filled line, facing along it: a golden trident flies its length
    dp.fn('boss/poseidon/volley_hit', [
        'scoreboard players set #steps ip.t 44',
        'scoreboard players set #base ip.t 110',
        f'function {B}/volley_ray',
        'tag @a[tag=ip.lzap] remove ip.lzap',
        'playsound minecraft:item.trident.throw hostile @a ~ ~ ~ 2 0.7',
    ])
    dp.fn('boss/poseidon/volley_ray', [
        'scoreboard players remove #steps ip.t 1',
        f'particle {V.dct(gold["core"], gold["main"], 1.5)} ~ ~0.9 ~ 0.12 0.12 0.12 0 2 force @a[distance=..64]',
        'execute if score #steps ip.t matches ..30 run particle minecraft:bubble ~ ~0.9 ~ 0.2 0.2 0.2 0.02 1 force @a[distance=..64]',
        f'execute positioned ~ ~0.9 ~ as @a[distance=..1.4,gamemode=!spectator,gamemode=!creative,tag=!ip.lzap] run function {B}/hit_player',
        f'execute if score #steps ip.t matches 1.. positioned ^ ^ ^0.5 run function {B}/volley_ray',
    ])
    # every Poseidon hit: Sea Ward applies; in Wrath it also Drenches you
    dp.fn('boss/poseidon/hit_player', [
        'tag @s add ip.lzap',
        'function ip:util/sea_hit',
        'execute if entity @e[tag=ip.b_poseidon,scores={ip.phase=2},distance=..48] run function ip:boss/poseidon/drench',
    ])
    dp.fn('boss/poseidon/drench', [
        'effect give @s minecraft:slowness 3 1',
        'effect give @s minecraft:mining_fatigue 3 1',
        'particle minecraft:falling_water ~ ~1.6 ~ 0.3 0.4 0.3 0 12 force @a[distance=..32]',
        f'title @s actionbar {js([t("💧 ", "aqua"), t("Drenched! ", "aqua", bold=True), t("You are slowed.", "gray")])}',
    ])

    # ---- Tidal Ring: the ring around him fills; everyone inside is hurt and thrown back. He is Spent after.
    dp.fn('boss/poseidon/ring', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/poseidon/ring_start',
        'execute if score @s ip.cd3 matches 2..34 run particle minecraft:splash ~ ~0.5 ~ 3 0.2 3 0.3 20 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 36 run function ip:boss/poseidon/ring_spent',
        'execute if score @s ip.cd3 matches 37..96 run particle minecraft:crit ~ ~5.4 ~ 0.6 0.3 0.6 0.1 3 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 96.. run function ip:boss/poseidon/attack_end',
    ])
    dp.fn('boss/poseidon/ring_start', announce_lines('Tidal Ring!', 'aqua') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute positioned ~ ~-2 ~ run function ip:fx/circle {s:10.0,s100:1000,d:34,p:24}',
        'playsound minecraft:ambient.underwater.enter hostile @a ~ ~ ~ 2 0.5',
        'playsound minecraft:block.conduit.ambient hostile @a ~ ~ ~ 3 0.6',
    ])
    dp.fn('boss/poseidon/ring_hit', [
        'scoreboard players set #base ip.t 120',
        f'execute as {TGT.replace("..32", "..10")} at @s run function {B}/ring_player',
        'function ip:vfx/shock/divine',
        'particle minecraft:splash ~ ~0.5 ~ 5 0.5 5 0.5 200 force @a[distance=..48]',
        'playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 3 0.5',
    ])
    dp.fn('boss/poseidon/ring_player', [
        f'function {B}/hit_player',
        'function ip:util/knock_up',
        # thrown outward, away from him
        'execute facing entity @e[tag=ip.b_poseidon,sort=nearest,limit=1] feet rotated ~180 0 positioned ^ ^ ^2.5 if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run tp @s ~ ~ ~',
    ])
    dp.fn('boss/poseidon/ring_spent', [
        'tag @s add ip.open',
        'playsound minecraft:entity.player.breath hostile @a ~ ~ ~ 2 0.4',
    ] + shout_lines([t('Poseidon is Spent! ', 'gold', bold=True), t('Double damage for 3 seconds.', 'yellow')]))

    # ---- Trident Rain: three waves of circles under every player
    dp.fn('boss/poseidon/rain', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/poseidon/rain_start',
        'execute if score @s ip.cd3 matches 16 run function ip:boss/poseidon/rain_wave',
        'execute if score @s ip.cd3 matches 32 run function ip:boss/poseidon/rain_wave',
        'execute if score @s ip.cd3 matches 60.. run function ip:boss/poseidon/attack_end',
    ])
    rain = ['scoreboard players operation #u ip.t = @s ip.uid',
            f'execute as {TGT} at @s run function ip:fx/circle {{s:3.5,s100:350,d:22,p:25}}']
    dp.fn('boss/poseidon/rain_start', announce_lines('Trident Rain!', 'yellow') + rain + [
        'playsound minecraft:item.trident.riptide_3 hostile @a ~ ~ ~ 2 0.6'])
    dp.fn('boss/poseidon/rain_wave', rain)
    dp.fn('boss/poseidon/rain_hit', [
        'scoreboard players set #base ip.t 90',
        f'execute positioned ~ ~0.5 ~ as {TGT.replace("..32", "..3.5")} run function {B}/hit_player',
        'tag @a[tag=ip.lzap] remove ip.lzap',
        f'particle {V.dct(gold["core"], gold["main"], 1.4)} ~ ~3 ~ 0.1 3 0.1 0 30 force @a[distance=..48]',
        'particle minecraft:splash ~ ~0.3 ~ 1 0.2 1 0.3 40 force @a[distance=..48]',
        'playsound minecraft:item.trident.hit_ground hostile @a ~ ~ ~ 1.5 0.7',
    ])

    # ---- Call of the Deep: the next fallen boss's servants rise; a tide shield holds while they stand
    call = ['execute if score @s ip.cd3 matches 1 run function ip:boss/poseidon/call_start',
            'execute if score @s ip.cd3 matches 2..30 run particle minecraft:bubble_column_up ~ ~ ~ 3 0.5 3 0.2 20 force @a[distance=..48]',
            'execute if score @s ip.cd3 matches 30 run function ip:boss/poseidon/call_rise',
            'execute if score @s ip.cd3 matches 50.. run function ip:boss/poseidon/attack_end']
    dp.fn('boss/poseidon/call', call)
    dp.fn('boss/poseidon/call_start', announce_lines('Call of the Deep!', 'dark_aqua') + [
        'playsound minecraft:event.raid.horn hostile @a[distance=..64] ~ ~ ~ 3 0.8',
    ])
    rise = ['scoreboard players operation #u ip.t = @s ip.uid', 'scoreboard players set #me ip.t 0']
    for k, (boss_name, col, crew) in enumerate(ECHOES):
        rise.append(f'execute if score @s ip.wave matches {k} run function {B}/echo_{k}')
        lines = shout_lines([t('The servants of ', 'gray'), t(boss_name, col, bold=True), t(' rise!', 'gray')])
        spots = ['~3 ~-2 ~', '~-3 ~-2 ~', '~ ~-2 ~3']
        for cid, n in crew:
            for i in range(n):
                sp = spots.pop(0)
                cmd = summon_cmd(cid)
                if '"ip.minion"' not in cmd:
                    cmd = cmd.replace('"ip.new"', '"ip.new","ip.minion"')
                lines += [f'execute positioned {sp} run {cmd}',
                          'execute as @e[tag=ip.new] at @s run function ip:creature/setup',
                          'execute as @e[tag=ip.just] run function ip:boss/poseidon/echo_mark',
                          'tag @e[tag=ip.just] remove ip.just']
        dp.fn(f'boss/poseidon/echo_{k}', lines)
    rise += ['scoreboard players add @s ip.wave 1', 'tag @s add ip.guard',
             'function ip:vfx/shock/divine', 'playsound minecraft:block.beacon.power_select hostile @a ~ ~ ~ 2 0.6']
    dp.fn('boss/poseidon/call_rise', rise)
    dp.fn('boss/poseidon/echo_mark', [
        'tag @s add ip.minion',
        'scoreboard players operation @s ip.owner = #u ip.t',
        'effect give @s minecraft:glowing 4 0 true',
    ])
    # the shield drops when the last servant falls
    dp.fn('boss/poseidon/guard_check', [
        'execute unless entity @s[tag=ip.guard] run return 0',
        'scoreboard players set #n ip.t 0',
        'execute as @e[tag=ip.minion,distance=..64] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
        'execute if score #n ip.t matches 1.. run return 0',
        'tag @s remove ip.guard',
        'function ip:vfx/big/divine',
        'playsound minecraft:block.beacon.deactivate hostile @a ~ ~ ~ 2 0.8',
    ] + shout_lines([t("Poseidon's tide shield breaks! ", 'aqua', bold=True), t('Hit him!', 'yellow')]))

    # ---- Wrath of Heaven: a circle under every player, then lightning
    dp.fn('boss/poseidon/wrath', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/poseidon/wrath_start',
        'execute if score @s ip.cd3 matches 50.. run function ip:boss/poseidon/attack_end',
    ])
    dp.fn('boss/poseidon/wrath_start', announce_lines('Wrath of Heaven!', 'yellow') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        f'execute as {TGT} at @s run function ip:fx/circle {{s:4.0,s100:400,d:26,p:26}}',
        'execute as @r[distance=..32,gamemode=!spectator,gamemode=!creative] at @s positioned ~4 ~ ~3 run function ip:fx/circle {s:4.0,s100:400,d:30,p:26}',
        'playsound minecraft:item.trident.thunder hostile @a ~ ~ ~ 2 1.2',
    ])
    dp.fn('boss/poseidon/wrath_hit', [
        'function ip:vfx/bolt',
        'scoreboard players set #base ip.t 130',
        f'execute positioned ~ ~0.5 ~ as {TGT.replace("..32", "..4")} run function {B}/hit_player',
        'tag @a[tag=ip.lzap] remove ip.lzap',
    ])

    # ---- Maelstrom: everyone within 16 is dragged toward him while the ring fills; then it crashes in
    dp.fn('boss/poseidon/whirl', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/poseidon/whirl_start',
        'execute if score @s ip.cd3 matches 2..40 run function ip:boss/poseidon/whirl_pull',
        'execute if score @s ip.cd3 matches 44 run function ip:boss/poseidon/ring_spent',
        'execute if score @s ip.cd3 matches 100.. run function ip:boss/poseidon/attack_end',
    ])
    dp.fn('boss/poseidon/whirl_start', announce_lines('Maelstrom!', 'dark_aqua') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute positioned ~ ~-2 ~ run function ip:fx/circle {s:5.0,s100:500,d:42,p:27}',
        'playsound minecraft:block.bubble_column.whirlpool_inside hostile @a ~ ~ ~ 2 0.6',
        'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 2 0.5',
    ])
    dp.fn('boss/poseidon/whirl_pull', [
        'execute positioned ~ ~-2 ~ run particle minecraft:bubble_column_up ^ ^ ^6 0.3 0.3 0.3 0.1 6 force @a[distance=..48]',
        f'execute positioned ~ ~-2 ~ run particle {V.dct(0xFFFFFF, 0x5FF2E0, 1.2)} ~ ~0.3 ~ 6 0.2 6 0 12 force @a[distance=..48]',
        'execute as @a[distance=5.5..16,gamemode=!spectator,gamemode=!creative] at @s facing entity @e[tag=ip.b_poseidon,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.22 if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run tp @s ~ ~ ~',
    ])
    dp.fn('boss/poseidon/whirl_hit', [
        'scoreboard players set #base ip.t 170',
        f'execute positioned ~ ~0.5 ~ as {TGT.replace("..32", "..5")} run function {B}/hit_player',
        'tag @a[tag=ip.lzap] remove ip.lzap',
        'function ip:vfx/shock/divine',
        'particle minecraft:splash ~ ~0.5 ~ 2.5 0.5 2.5 0.4 120 force @a[distance=..48]',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 1.5 0.6',
    ])

    # ---------------------------------------------------------------- phases
    dp.fn('boss/poseidon/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout_lines([t('Poseidon: ', 'red', bold=True), t('"Rise, all you the sea has taken!"', 'aqua', italic=True)]) + [
        'playsound minecraft:event.raid.horn hostile @a[distance=..64] ~ ~ ~ 3 0.6',
        # call the first servants right away
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 10',
    ])
    dp.fn('boss/poseidon/phase3', [
        'scoreboard players set @s ip.phase 2',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
        'function ip:vfx/boss_phase2',
        'function ip:vfx/bolt',
        'weather thunder 600',
    ] + shout_lines([t('Poseidon: ', 'red', bold=True), t('"Then drown in my wrath!"', 'yellow', italic=True)]) + [
        'playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..64] ~ ~ ~ 3 0.7',
        'playsound minecraft:item.trident.thunder hostile @a[distance=..64] ~ ~ ~ 3 0.5',
    ])
    # every hit: he keeps only half of it (divine), an eighth while the tide shield is up (from boss/hp_track)
    dp.fn('boss/poseidon/guard_dmg', [
        'scoreboard players operation #lost ip.t = @s ip.hp',
        'scoreboard players operation #lost ip.t -= #h ip.t',
        'scoreboard players operation #h ip.t = @s ip.hp',
        'execute unless entity @s[tag=ip.guard] run scoreboard players operation #lost ip.t /= #2 ip.var',
        'execute if entity @s[tag=ip.guard] run scoreboard players operation #lost ip.t /= #8 ip.var',
        'execute if score #lost ip.t matches ..0 run scoreboard players set #lost ip.t 1',
        'scoreboard players operation #h ip.t -= #lost ip.t',
        'execute store result entity @s Health float 0.1 run scoreboard players get #h ip.t',
        'execute unless entity @s[tag=ip.guard] run return 0',
        f'particle {V.dct(0xFFFFFF, 0x5FF2E0, 1.6)} ~ ~2.5 ~ 1 1.5 1 0 12 force @a[distance=..32]',
        'playsound minecraft:block.amethyst_block.hit hostile @a ~ ~ ~ 1 0.6',
    ])
    # #u = uid: the altar marker goes with him
    dp.fn('boss/poseidon/remove', [
        'execute as @e[type=minecraft:marker,tag=ip.palt] if score @s ip.owner = #u ip.t run kill @s',
        'weather clear 6000',
    ])
    dp.fn('boss/poseidon/orphan', [
        'scoreboard players operation #u ip.t = @s ip.owner',
        'execute unless entity @e[tag=ip.b_poseidon] run kill @s',
    ])


def loot(dp, chest_pool, item, book, calling):
    dp.loot('bosses/poseidon', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['poseidon'] + [
        chest_pool([item('poseidon_crest', (2, 3))]),
        chest_pool([item('tidal_essence', (3, 5))]),
        chest_pool([item('crown_of_poseidon')], 0.08),
        chest_pool([item('leviathan_scale', (2, 4))]),
        chest_pool([item('will_of_ocean')], 0.25),
        chest_pool([item('great_sea_chest')], 0.75),
        chest_pool([book('anglers_call', 5, 3), book('tidebreaker', 5, 3), book('brine_skin', 4, 3),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('deep_pull', 3, 2)]),
        chest_pool([item('heart_of_deep')], 0.3),
        chest_pool([calling], 0.25),
    ]})
