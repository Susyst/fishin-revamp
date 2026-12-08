"""Rod weapons: right click fires a particle lash that hits every mob along its line."""
import math
import sys_vfx as V
from core import js, t, sel
from sys_base import OBJECTIVES
from sys_fx import life

# blink / heal / squall cooldowns, squall alternation, damage a mob has banked from tridents and whose it is
OBJECTIVES.update({'ip.bcd': 'dummy', 'ip.hcd': 'dummy', 'ip.qcd': 'dummy', 'ip.qn': 'dummy',
                   'ip.qpend': 'dummy', 'ip.qown': 'dummy', 'ip.pcd': 'dummy', 'ip.wcd': 'dummy', 'ip.wvid': 'dummy'})

life(9, 'ip:weapon/crest_tick')   # Lord of the Sea's following wave

# id: (lash type number, damage x10, range in half-blocks, cooldown ticks, dust color, accent particle)
LASHES = {
    'barnacle_pike': (1, 60, 12, 12, '[0.30,0.78,0.30]', 'minecraft:happy_villager'),
    'sovereign_pike': (2, 240, 18, 18, '[0.85,0.95,1.0]', 'minecraft:splash'),
    'coral_polespear': (3, 90, 12, 14, '[1.0,0.45,0.60]', 'minecraft:wax_on'),
    'abyssal_pike': (4, 130, 16, 18, '[0.12,0.08,0.22]', 'minecraft:squid_ink'),
    'undertow': (6, 170, 16, 16, '[0.55,0.75,1.0]', 'minecraft:electric_spark'),
}
LASH_PAL = {1: 'kelp', 2: 'brine', 3: 'reef', 4: 'ink', 6: 'tempest'}
# each lash is drawn as one flowing ribbon of light (plus a hot core), not a string of particles
for _w, (_lt, _d, _rng, _cd, _c, _a) in LASHES.items():
    V.streak_preset(40 + _lt, _rng / 2, 0.6 if _lt in (2, 4) else 0.5)
    V.streak_preset(50 + _lt, _rng / 2, 0.2, hold=2)
SOUNDS = {1: ('minecraft:entity.fishing_bobber.throw', '0.6'), 2: ('minecraft:entity.player.splash.high_speed', '1.4'),
          3: ('minecraft:block.amethyst_block.hit', '0.8'), 4: ('minecraft:entity.glow_squid.squirt', '0.7'),
          6: ('minecraft:entity.lightning_bolt.impact', '1.7')}


def build(dp):
    use = [
        'scoreboard players set @s ip.rodu 0',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{book:"1"}}] run return run function ip:guide/open',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{book:"1"}}] unless items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rw:"1"}}] run return run function ip:guide/open',
        # the endgame weapons
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"squall"}}] run return run function ip:weapon/squall',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"drift"}}] run return run function ip:weapon/drift',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"reef"}}] run return run function ip:weapon/reef',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"gloom"}}] run return run function ip:weapon/gloom',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"poseidon"}}] run return run function ip:weapon/poseidon',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"blink"}}] run return run function ip:weapon/blink',
        'execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rw:"1"}}] run return 0',
        'execute if score @s ip.lcd matches 1.. run return run playsound minecraft:block.note_block.hat player @s ~ ~ ~ 0.5 0.5',
        'tag @s add ip.atk',
        'scoreboard players set #hits ip.t 0',
        # Tidebreaker level on the weapon (extra damage to sea creatures)
        'scoreboard players set #tb ip.t 0',
    ] + [f'execute if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"ip:tidebreaker",levels:{n}}}]] run scoreboard players set #tb ip.t {n}' for n in range(1, 6)] + [
        'scoreboard players operation #ss ip.t = @s ip.ss',
    ]
    for wid, (lt, dmg, rng, cdt, col, acc) in LASHES.items():
        use.append(f'execute if items entity @s weapon.mainhand {sel(wid)} run function ip:weapon/lash_{wid}')
    use += [
        # Mermaid's Comb: heal 2 hearts when a lash hits (3s cooldown)
        'execute if score #hits ip.t matches 1.. if score @s ip.e_comb matches 1.. unless score @s ip.combcd matches 1.. run function ip:weapon/comb_heal',
        'tag @s remove ip.atk',
        'tag @e[tag=ip.lashed] remove ip.lashed',
    ]
    dp.fn('weapon/use', use)
    dp.fn('weapon/comb_heal', [
        'effect give @s minecraft:instant_health 1 0 true',
        'scoreboard players set @s ip.combcd 60',
        'particle minecraft:heart ~ ~2 ~ 0.3 0.2 0.3 0 3 force @a[distance=..32]',
    ])
    for wid, (lt, dmg, rng, cdt, col, acc) in LASHES.items():
        snd, pitch = SOUNDS[lt]
        dp.fn(f'weapon/lash_{wid}', [
            f'scoreboard players set #lt ip.t {lt}',
            f'scoreboard players set #ld ip.t {dmg}',
            f'scoreboard players set #range ip.t {rng}',
            'execute anchored eyes positioned ^ ^-0.15 ^0.6 run function ip:weapon/ray',
        ] + V.glow(LASH_PAL[lt], 40 + lt, 'main', orient=True, prefix='execute anchored eyes positioned ^ ^-0.15 ^0.6 run ')
          + V.glow(LASH_PAL[lt], 50 + lt, 'core', orient=True, prefix='execute anchored eyes positioned ^ ^-0.15 ^0.6 run ') + [
            # cooldown, shortened by Rod Weapon Cooldown
            f'scoreboard players set @s ip.lcd {cdt}',
            'scoreboard players set #c ip.t 100',
            'scoreboard players operation #c ip.t -= @s ip.cdr',
            'scoreboard players operation @s ip.lcd *= #c ip.t',
            'scoreboard players operation @s ip.lcd /= #100 ip.var',
            f'playsound {snd} player @a ~ ~ ~ 1 {pitch}',
        ] + (['playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.5 1.7',
              'playsound minecraft:block.bubble_column.upwards_inside player @a ~ ~ ~ 1 1.2',
              'execute anchored eyes positioned ^ ^-0.2 ^1 run particle minecraft:cloud ~ ~ ~ 0.15 0.15 0.15 0.08 10 force @a[distance=..48]',
              'execute anchored eyes positioned ^ ^-0.2 ^1 run particle minecraft:bubble_pop ~ ~ ~ 0.2 0.2 0.2 0.1 12 force @a[distance=..48]']
             if wid in ('sovereign_pike', 'abyssal_pike') else
             ['playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 0.8 1.4']))
    ray = ['scoreboard players remove #range ip.t 1']
    for wid, (lt, dmg, rng, cdt, col, acc) in LASHES.items():
        # v0.7.1: the lash itself is the ribbon of light; only a sparse accent of its element rides along
        ray.append(f'execute if score #lt ip.t matches {lt} if score #glint ip.t matches 0 if score #range ip.t matches ..20 run particle {acc} ^ ^ ^0.25 0.02 0.02 0.02 0 1 force @a[distance=..48]')
    ray.append('scoreboard players operation #glint ip.t = #range ip.t')
    ray.append('scoreboard players operation #glint ip.t %= #3 ip.var')
    ray += [
        'execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#ip:mob,dx=0,dy=0,dz=0,tag=!ip.lashed] at @s run function ip:weapon/hit',
        'execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=minecraft:interaction,tag=ip.lhit,dx=0,dy=0,dz=0] run function ip:boss/leviathan/lash_body',
        'execute unless block ~ ~ ~ #ip:passable run return run function ip:weapon/tip',
        'execute if score #range ip.t matches ..0 run return run function ip:weapon/tip',
        'execute positioned ^ ^ ^0.5 run function ip:weapon/ray',
    ]
    dp.fn('weapon/ray', ray)
    tip = []
    for lt, pal in LASH_PAL.items():
        tip.append(f'execute if score #lt ip.t matches {lt} run function ip:vfx/burst/{pal}')
    tip += ['particle minecraft:crit ~ ~ ~ 0.1 0.1 0.1 0.2 3 force @a[distance=..48]',
            'execute if score #lt ip.t matches 2 run particle minecraft:splash ~ ~ ~ 0.3 0.3 0.3 0.2 15 force @a[distance=..48]',
            'execute if score #lt ip.t matches 4 run function ip:weapon/ink_burst']
    dp.fn('weapon/tip', tip)
    # runs as the victim, at the victim
    dp.fn('weapon/hit', [
        'tag @s add ip.lashed',
        'scoreboard players add #hits ip.t 1',
        'scoreboard players operation #d ip.t = #ld ip.t',
        'function ip:weapon/apply',
        'execute if score #lt ip.t matches 1 run effect give @s minecraft:slowness 3 1',
        'execute if score #lt ip.t matches 2 run function ip:weapon/brine_hit',
        'execute if score #lt ip.t matches 3 if score #hits ip.t matches 1 run function ip:weapon/coral_chain',
        'execute if score #lt ip.t matches 6 if score #hits ip.t matches 1 run function ip:weapon/storm_chain',
        'particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 3 force @a[distance=..32]',
    ] + [f'execute if score #lt ip.t matches {lt} positioned ~ ~1 ~ run function ip:vfx/burst/{pal}' for lt, pal in LASH_PAL.items()])
    # #d = damage x10 before bonuses; deals it from the player tagged ip.atk
    dp.fn('weapon/apply', [
        # v0.4.2: every fishing weapon hits half again as hard
        'scoreboard players operation #d ip.t *= #3 ip.var',
        'scoreboard players operation #d ip.t /= #2 ip.var',
        'execute if entity @s[tag=ip.sea] run function ip:weapon/sea_bonus',
        'execute unless entity @s[tag=ip.sea] run function ip:weapon/land_malus',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t *= #6 ip.var',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t /= #5 ip.var',
        'execute store result storage ip:tmp dmg.amt float 0.1 run scoreboard players get #d ip.t',
        'function ip:util/dmg_by_player with storage ip:tmp dmg',
    ])
    # v0.8: fishing weapons are made for the sea: 40% on land mobs, 2.5x on sea creatures (bosses keep their
    # usual damage, so fights stay long)
    dp.fn('weapon/land_malus', [
        'scoreboard players operation #d ip.t *= #2 ip.var',
        'scoreboard players operation #d ip.t /= #5 ip.var',
    ])
    dp.fn('weapon/sea_bonus', [
        'execute unless entity @s[tag=ip.boss] run scoreboard players operation #d ip.t *= #5 ip.var',
        'execute unless entity @s[tag=ip.boss] run scoreboard players operation #d ip.t /= #2 ip.var',
        'scoreboard players set #m ip.t 100',
        'scoreboard players operation #m ip.t += #ss ip.t',
        'scoreboard players operation #d ip.t *= #m ip.t',
        'scoreboard players operation #d ip.t /= #100 ip.var',
        'scoreboard players operation #tbd ip.t = #tb ip.t',
        'scoreboard players operation #tbd ip.t *= #15 ip.var',
        'scoreboard players operation #d ip.t += #tbd ip.t',
    ])
    dp.fn('weapon/brine_hit', [
        'function ip:gear/drench',
        'scoreboard players set @s ip.drench 160',
        'execute unless entity @s[tag=ip.boss] run function ip:weapon/push',
        'particle minecraft:falling_water ~ ~1.5 ~ 0.3 0.3 0.3 0 10 force @a[distance=..32]',
    ])
    dp.fn('weapon/yank', [
        'execute store result score #x ip.t run data get entity @s Pos[0] 100',
        'execute store result score #z ip.t run data get entity @s Pos[2] 100',
        'execute as @p[tag=ip.atk] store result score #px ip.t run data get entity @s Pos[0] 100',
        'execute as @p[tag=ip.atk] store result score #pz ip.t run data get entity @s Pos[2] 100',
        'scoreboard players operation #px ip.t -= #x ip.t',
        'scoreboard players operation #pz ip.t -= #z ip.t',
        'execute store result entity @s Motion[0] double 0.0009 run scoreboard players get #px ip.t',
        'execute store result entity @s Motion[2] double 0.0009 run scoreboard players get #pz ip.t',
        'data modify entity @s Motion[1] set value 0.3d',
    ])
    # Ink Flay: an ink cloud where the lash ends (slows and weakens mobs inside, not players)
    dp.fn('weapon/ink_burst', [
        'particle minecraft:squid_ink ~ ~ ~ 1.2 0.6 1.2 0.02 40 force @a[distance=..48]',
        f'particle {V.dust(0x1E0F3A, 3.0)} ~ ~ ~ 1.1 0.5 1.1 0 14 force @a[distance=..48]',
        f'particle {V.spell(0x8A4EE0, 1.0)} ~ ~ ~ 1.0 0.5 1.0 0 14 force @a[distance=..48]',
        'particle minecraft:glow ~ ~ ~ 1 0.5 1 0.05 10 force @a[distance=..48]',
        'playsound minecraft:entity.glow_squid.squirt player @a ~ ~ ~ 1 0.6',
        'execute as @e[type=#ip:mob,distance=..2.8] run function ip:weapon/ink_mob',
    ])
    dp.fn('weapon/ink_mob', [
        'effect give @s minecraft:slowness 4 1',
        'effect give @s minecraft:weakness 4 0',
    ])
    # Siren's Chord: a cone of sound 8 blocks ahead
    dp.fn('weapon/chord', [
        'scoreboard players set @s ip.lcd 20',
        'scoreboard players set #c ip.t 100',
        'scoreboard players operation #c ip.t -= @s ip.cdr',
        'scoreboard players operation @s ip.lcd *= #c ip.t',
        'scoreboard players operation @s ip.lcd /= #100 ip.var',
        'scoreboard players set #ld ip.t 90',
        'scoreboard players set #lt ip.t 5',
        'execute anchored eyes positioned ^ ^-0.2 ^1 run function ip:weapon/chord_ring {r:0.6,d:1}',
        'execute anchored eyes positioned ^ ^-0.2 ^3 run function ip:weapon/chord_ring {r:1.4,d:3}',
        'execute anchored eyes positioned ^ ^-0.2 ^5 run function ip:weapon/chord_ring {r:2.2,d:5}',
        'execute anchored eyes positioned ^ ^-0.2 ^7 run function ip:weapon/chord_ring {r:3.0,d:7}',
        'execute if score #hits ip.t matches 1.. run function ip:weapon/chord_heal',
        'playsound minecraft:block.note_block.chime player @a ~ ~ ~ 1 0.6',
        'playsound minecraft:block.amethyst_block.resonate player @a ~ ~ ~ 1 1.4',
        'playsound minecraft:entity.allay.ambient_without_item player @a ~ ~ ~ 0.8 0.8',
    ])
    dp.fn('weapon/chord_ring', [
        '$particle minecraft:note ~ ~ ~ $(r) 0.3 $(r) 1 6 force @a[distance=..48]',
        f'$particle {V.dct(0xFFFFFF, 0xE0C4FF, 1.3)} ~ ~ ~ $(r) 0.35 $(r) 0 12 force @a[distance=..48]',
        f'$particle {V.spell(0x8FF2F5, 0.6)} ~ ~ ~ $(r) 0.3 $(r) 0 6 force @a[distance=..48]',
        '$particle minecraft:end_rod ~ ~ ~ $(r) 0.2 $(r) 0.02 3 force @a[distance=..48]',
        '$execute as @e[type=#ip:mob,distance=..$(r),tag=!ip.lashed] at @s run function ip:weapon/chord_hit',
    ])
    dp.fn('weapon/chord_hit', [
        'tag @s add ip.lashed',
        'scoreboard players add #hits ip.t 1',
        'scoreboard players operation #d ip.t = #ld ip.t',
        'function ip:weapon/apply',
        'execute unless entity @s[tag=ip.boss] run function ip:weapon/push',
        'particle minecraft:note ~ ~1.5 ~ 0.2 0.2 0.2 1 2 force @a[distance=..32]',
        'execute positioned ~ ~1 ~ run function ip:vfx/burst/chord',
    ])
    dp.fn('weapon/push', [
        'execute store result score #x ip.t run data get entity @s Pos[0] 100',
        'execute store result score #z ip.t run data get entity @s Pos[2] 100',
        'execute as @p[tag=ip.atk] store result score #px ip.t run data get entity @s Pos[0] 100',
        'execute as @p[tag=ip.atk] store result score #pz ip.t run data get entity @s Pos[2] 100',
        'scoreboard players operation #x ip.t -= #px ip.t',
        'scoreboard players operation #z ip.t -= #pz ip.t',
        'execute store result entity @s Motion[0] double 0.0012 run scoreboard players get #x ip.t',
        'execute store result entity @s Motion[2] double 0.0012 run scoreboard players get #z ip.t',
        'data modify entity @s Motion[1] set value 0.25d',
    ])
    dp.fn('weapon/chord_heal', [
        'scoreboard players operation #heal ip.t = #hits ip.t',
        'execute if score #heal ip.t matches 5.. run scoreboard players set #heal ip.t 4',
        'execute if score #heal ip.t matches 1.. run effect give @s minecraft:regeneration 2 3 true',
        'execute if score #heal ip.t matches 3.. run effect give @s minecraft:instant_health 1 0 true',
        'particle minecraft:heart ~ ~2 ~ 0.3 0.2 0.3 0 2 force @a[distance=..32]',
        'function ip:vfx/helix/heal',
    ])
    dp.fn('weapon/coral_chain', [
        'execute as @e[type=#ip:drenchable,distance=..5,tag=!ip.lashed,sort=nearest,limit=3] run function ip:weapon/chain_hit',
    ])
    # runs as the chained mob, positioned at the first mob
    dp.fn('weapon/chain_hit', [
        'scoreboard players set #steps ip.t 14',
        'execute positioned ~ ~1 ~ facing entity @s eyes run function ip:weapon/chain_line',
        'tag @s add ip.lashed',
        'scoreboard players set #d ip.t 60',
        'execute at @s run function ip:weapon/apply',
        'effect give @s minecraft:poison 3 0',
    ])
    dp.fn('weapon/chain_line', [
        'scoreboard players remove #steps ip.t 1',
        f'particle {V.dct(0xFFE8EE, 0xFF6F91, 1.0)} ~ ~ ~ 0 0 0 0 1 force @a[distance=..48]',
        'particle minecraft:electric_spark ~ ~ ~ 0 0 0 0 1 force @a[distance=..48]',
        'execute if score #steps ip.t matches ..0 run return 0',
        'execute if entity @s[distance=..1.4] run return 0',
        'execute positioned ^ ^ ^0.4 run function ip:weapon/chain_line',
    ])

    # ---------------------------------------------------------------- Stormlash: Chain Lightning
    dp.fn('weapon/storm_chain', [
        'execute as @e[type=#ip:drenchable,distance=..6,tag=!ip.lashed,sort=nearest,limit=4] run function ip:weapon/storm_hop',
        'playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 0.6 1.9',
    ])
    dp.fn('weapon/storm_hop', [
        'scoreboard players set #steps ip.t 16',
        'execute positioned ~ ~1 ~ facing entity @s eyes run function ip:weapon/storm_line',
        'tag @s add ip.lashed',
        'scoreboard players set #d ip.t 70',
        'execute at @s run function ip:weapon/apply',
        'execute at @s positioned ~ ~1 ~ run function ip:vfx/burst/tempest',
    ])
    dp.fn('weapon/storm_line', [
        'scoreboard players remove #steps ip.t 1',
        f'particle {V.dct(0xFFFFFF, 0x7FB2FF, 1.0)} ~ ~ ~ 0.05 0.05 0.05 0 1 force @a[distance=..48]',
        'particle minecraft:electric_spark ~ ~ ~ 0.08 0.08 0.08 0 1 force @a[distance=..48]',
        'execute if score #steps ip.t matches ..0 run return 0',
        'execute if entity @s[distance=..1.4] run return 0',
        'execute positioned ^0.06 ^0.04 ^0.4 run function ip:weapon/storm_line',
    ])

    endgame(dp)


def endgame(dp):
    """Undertow (blink sword) and the Squall Trident (homing rapid fire). Both are capped on bosses."""
    brine = V.PAL['brine']
    # ---------------------------------------------------------------- Lord of the Sea: Will of the Sea (v0.8.1)
    dp.fn('weapon/blink', [
        'execute if score @s ip.bcd matches 1.. run return 0',
        # v0.8.2: works like a Hyperion: about 4 casts a second
        'scoreboard players set @s ip.bcd 4',
        'playsound minecraft:item.trident.riptide_2 player @a ~ ~ ~ 0.8 1.5',
        # walk the look direction from the eyes in half blocks; stop before anything the body won't fit through
        'scoreboard players set #steps ip.t 20',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.bfrom"]}',
        'execute anchored eyes positioned ^ ^ ^ run function ip:weapon/blink_ray',
        # safety net: if any part of the body ended up in a block, go back where you started
        'execute at @s unless function ip:weapon/blink_clear run tp @s @e[type=minecraft:marker,tag=ip.bfrom,limit=1,sort=nearest]',
        'kill @e[type=minecraft:marker,tag=ip.bfrom]',
        'execute at @s run function ip:weapon/blink_land',
    ])
    dp.fn('weapon/blink_clear', ['execute unless block ~-0.31 ~0.05 ~-0.31 #ip:passable run return fail', 'execute unless block ~-0.31 ~0.05 ~0.31 #ip:passable run return fail', 'execute unless block ~0.31 ~0.05 ~-0.31 #ip:passable run return fail', 'execute unless block ~0.31 ~0.05 ~0.31 #ip:passable run return fail', 'execute unless block ~-0.31 ~0.9 ~-0.31 #ip:passable run return fail', 'execute unless block ~-0.31 ~0.9 ~0.31 #ip:passable run return fail', 'execute unless block ~0.31 ~0.9 ~-0.31 #ip:passable run return fail', 'execute unless block ~0.31 ~0.9 ~0.31 #ip:passable run return fail', 'execute unless block ~-0.31 ~1.75 ~-0.31 #ip:passable run return fail', 'execute unless block ~-0.31 ~1.75 ~0.31 #ip:passable run return fail', 'execute unless block ~0.31 ~1.75 ~-0.31 #ip:passable run return fail', 'execute unless block ~0.31 ~1.75 ~0.31 #ip:passable run return fail', 'return 1'])
    dp.fn('weapon/blink_next', [
        'execute positioned ^ ^ ^0.5 unless block ~ ~ ~ #ip:passable run return fail',
        'execute positioned ^ ^ ^0.5 unless block ~ ~-0.8 ~ #ip:passable run return fail',
        'execute positioned ^ ^ ^0.5 unless block ~ ~-1.55 ~ #ip:passable run return fail',
        'execute positioned ^ ^ ^0.5 positioned ~ ~-1.6 ~ unless function ip:weapon/blink_clear run return fail',
        'return 1',
    ])
    # v0.8.2: the wave follows you. Every half block of the path leaves a crest that breaks a moment later,
    # from where you started toward where you land, so the water seems to chase you. Nothing at the landing spot.
    dp.fn('weapon/blink_ray', [
        'scoreboard players operation #wv ip.t = #steps ip.t',
        'scoreboard players operation #wv ip.t %= #2 ip.var',
        'execute if score #wv ip.t matches 0 positioned ~ ~-1.5 ~ run function ip:weapon/wave_crest',
        'scoreboard players remove #steps ip.t 1',
        'execute if score #steps ip.t matches ..0 run return run tp @s ~ ~-1.6 ~',
        # stop HERE (not at the blocked step) when the next half block won't fit the body
        'execute unless function ip:weapon/blink_next run return run tp @s ~ ~-1.6 ~',
        'execute positioned ^ ^ ^0.5 run function ip:weapon/blink_ray',
    ])
    # the wave where you land; runs as the player
    dp.fn('weapon/blink_land', [
        'tag @s add ip.atk',
        'scoreboard players set #hits ip.t 0',
        'scoreboard players set #tb ip.t 0',
    ] + [f'execute if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"ip:tidebreaker",levels:{n}}}]] run scoreboard players set #tb ip.t {n}' for n in range(1, 6)] + [
        'scoreboard players operation #ss ip.t = @s ip.ss',
        'execute as @e[type=#ip:mob,distance=..6,tag=!ip.lashed] at @s run function ip:weapon/blink_hit',
        'execute as @e[type=minecraft:interaction,tag=ip.lhit,distance=..6] run function ip:boss/leviathan/blink_body',
        'tag @e[tag=ip.lashed] remove ip.lashed',
        'tag @s remove ip.atk',
        'execute unless score @s ip.hcd matches 1.. run function ip:weapon/blink_heal',
        # the implosion: one burst where you land (no wave there; the wave stays on the path)
        'execute if score #hits ip.t matches 1.. run particle minecraft:explosion ~ ~1 ~ 0.6 0.4 0.6 0 2 force @a[distance=..48]',
        'execute if score #hits ip.t matches 1.. run playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.45 1.4',
        'playsound minecraft:entity.player.splash.high_speed player @a ~ ~ ~ 1 0.8',
    ])
    # one crest of the following wave: waits its turn (ip.cd1 ticks), rises, then breaks into foam
    dp.fn('weapon/wave_crest', [
        'summon minecraft:item_display ~ ~ ~ {Tags:["ip.fx","ip.fx_life","ip.new"]}',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.k 9',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.age 0',
        'execute store result score @e[type=minecraft:item_display,tag=ip.new] ip.cd1 run scoreboard players get #steps ip.t',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.cd1 *= #-1 ip.var',
        'scoreboard players add @e[type=minecraft:item_display,tag=ip.new] ip.cd1 22',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.cd1 /= #2 ip.var',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
    ])
    dp.fn('weapon/crest_tick', [
        'scoreboard players operation #wa ip.t = @s ip.age',
        'scoreboard players operation #wa ip.t -= @s ip.cd1',
        'execute if score #wa ip.t matches ..-1 run return 0',
        # rising crest: a curl of sea water
        f'execute if score #wa ip.t matches 0..1 run particle {V.dct(brine["main"], brine["core"], 1.4)} ~ ~0.6 ~ 0.35 0.25 0.35 0 6 force @a[distance=..48]',
        'execute if score #wa ip.t matches 0 run particle minecraft:bubble_column_up ~ ~0.3 ~ 0.3 0.1 0.3 0.05 4 force @a[distance=..48]',
        # it breaks: spray falls back and foam is left on the water
        'execute if score #wa ip.t matches 2 run particle minecraft:splash ~ ~0.9 ~ 0.4 0.2 0.4 0.25 14 force @a[distance=..48]',
        'execute if score #wa ip.t matches 2 run particle minecraft:falling_water ~ ~1 ~ 0.4 0.1 0.4 0 4 force @a[distance=..48]',
        f'execute if score #wa ip.t matches 3..5 run particle {V.dct(0xFFFFFF, 0xCFEFF2, 0.9)} ~ ~0.15 ~ 0.45 0.05 0.45 0 3 force @a[distance=..48]',
        'execute if score #wa ip.t matches 2 if predicate ip:chance_quarter run playsound minecraft:entity.generic.splash player @a[distance=..32] ~ ~ ~ 0.35 1.4',
        'execute if score #wa ip.t matches 6.. run kill @s',
    ])
    dp.fn('weapon/blink_hit', [
        'tag @s add ip.lashed',
        'scoreboard players add #hits ip.t 1',
        # 10 damage to everything where you land (sea creatures 2.5x, land mobs 40%, as for every fishing weapon)
        'scoreboard players set #d ip.t 67',     # weapon/apply adds half again: 10
        'function ip:weapon/apply',
        'particle minecraft:damage_indicator ~ ~1 ~ 0.3 0.3 0.3 0.1 3 force @a[distance=..48]',
    ])
    dp.fn('weapon/blink_heal', [
        # the shield: 2 hearts of Absorption and Resistance I for 5 seconds; when it ends, you heal
        # (ip.hcd counts it down; sys_base heals at 1)
        'scoreboard players set @s ip.hcd 100',
        'effect give @s minecraft:absorption 5 0 true',
        'effect give @s minecraft:resistance 5 0 true',
        'playsound minecraft:item.armor.equip_netherite player @s ~ ~ ~ 0.6 1.4',
    ])

    # ---------------------------------------------------------------- Squall Trident: Squall Volley
    dp.fn('weapon/squall', [
        'execute if score @s ip.qcd matches 1.. run return 0',
        'scoreboard players set @s ip.qcd 3',
        'scoreboard players operation #o ip.t = @s ip.pid',
        # v0.4.3: twin tridents every throw, one from each side
        'execute anchored eyes positioned ^-0.45 ^-0.25 ^0.9 rotated ~-9 ~-5 run function ip:weapon/squall_spawn',
        'execute anchored eyes positioned ^0.45 ^-0.25 ^0.9 rotated ~9 ~-5 run function ip:weapon/squall_spawn',
        'playsound minecraft:item.trident.throw player @a ~ ~ ~ 0.7 1.5',
        'playsound minecraft:entity.player.splash player @a ~ ~ ~ 0.25 1.8',
    ])
    # early tridents: one throw at a time, slower, weaker; the Coralspine bends gently toward mobs
    dp.fn('weapon/drift', [
        'execute if score @s ip.qcd matches 1.. run return 0',
        'scoreboard players set @s ip.qcd 9',
        'scoreboard players operation #o ip.t = @s ip.pid',
        'scoreboard players set #qd ip.t 40',
        'scoreboard players set #qh ip.t 0',
        'execute anchored eyes positioned ^0.35 ^-0.2 ^0.9 rotated ~ ~-3 run function ip:weapon/bolt_spawn',
        'playsound minecraft:item.trident.throw player @a ~ ~ ~ 0.6 1.2',
    ])
    dp.fn('weapon/reef', [
        'execute if score @s ip.qcd matches 1.. run return 0',
        'scoreboard players set @s ip.qcd 7',
        'scoreboard players operation #o ip.t = @s ip.pid',
        'scoreboard players set #qd ip.t 60',
        'scoreboard players set #qh ip.t 1',
        'execute anchored eyes positioned ^0.35 ^-0.2 ^0.9 rotated ~ ~-3 run function ip:weapon/bolt_spawn',
        'playsound minecraft:item.trident.throw player @a ~ ~ ~ 0.6 1.3',
    ])
    dp.fn('weapon/gloom', [
        'execute if score @s ip.qcd matches 1.. run return 0',
        'scoreboard players set @s ip.qcd 9',
        'scoreboard players operation #o ip.t = @s ip.pid',
        'scoreboard players set #qd ip.t 90',
        'scoreboard players set #qh ip.t 3',
        'execute anchored eyes positioned ^0.35 ^-0.2 ^0.9 rotated ~ ~-3 run function ip:weapon/bolt_spawn',
        'playsound minecraft:item.trident.throw player @a ~ ~ ~ 0.6 0.9',
    ])
    dp.fn('weapon/bubble', [
        'execute if score @s ip.qcd matches 1.. run return 0',
        'scoreboard players set @s ip.qcd 7',
        'scoreboard players operation #o ip.t = @s ip.pid',
        'scoreboard players set #qd ip.t 60',
        'scoreboard players set #qh ip.t 2',
        'execute anchored eyes positioned ^0.3 ^-0.25 ^1 run function ip:weapon/orb_spawn',
        'playsound minecraft:entity.player.swim player @a ~ ~ ~ 0.6 1.8',
        'playsound minecraft:block.bubble_column.whirlpool_inside player @a ~ ~ ~ 0.5 1.6',
    ])
    dp.fn('weapon/orb_spawn', [
        'summon minecraft:item_display ~ ~ ~ {Tags:["ip.qb","ip.orb","ip.new"],item_display:"none",teleport_duration:1,'
        'brightness:{sky:15,block:15},item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"minecraft:heart_of_the_sea"}},'
        'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.55f,0.55f,0.55f]}}',
        'execute as @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] run tp @s ~ ~ ~ ~ ~',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.owner = #o ip.t',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.age 0',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.cd1 = #qd ip.t',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.cd2 = #qh ip.t',
        'tag @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] remove ip.new',
    ])
    dp.fn('weapon/squall_spawn', [
        'scoreboard players set #qd ip.t 55',
        'scoreboard players set #qh ip.t 2',
        'function ip:weapon/bolt_spawn',
    ])
    dp.fn('weapon/bolt_spawn', [
        'summon minecraft:item_display ~ ~ ~ {Tags:["ip.qb","ip.new"],item_display:"none",teleport_duration:1,'
        'brightness:{sky:15,block:15},item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:squall_bolt"}},'
        # the model points to -z, which a display shows backward: turn it to point where it flies
        'transformation:{left_rotation:[0f,1f,0f,0f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1f,1f,1f]}}',
        'execute as @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] run tp @s ~ ~ ~ ~ ~',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.owner = #o ip.t',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.age 0',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.cd1 = #qd ip.t',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] ip.cd2 = #qh ip.t',
        'tag @e[type=minecraft:item_display,tag=ip.new,tag=ip.qb] remove ip.new',
    ])
    dp.fn('weapon/squall_tick', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.age matches 24.. run return run function ip:weapon/squall_fizzle',
        # after a short throw it bends toward the nearest mob (about 25 degrees a tick)
        'execute if score @s ip.cd2 matches 1 if score @s ip.age matches 3.. positioned ^ ^ ^2.5 if entity @e[type=#ip:drenchable,distance=..12] facing entity @n[type=#ip:drenchable,distance=..12] eyes positioned ^ ^ ^0.4 run rotate @s facing ~ ~ ~',
        'execute if score @s ip.cd2 matches 2 if score @s ip.age matches 2.. positioned ^ ^ ^1 if entity @e[type=#ip:drenchable,distance=..14] facing entity @n[type=#ip:drenchable,distance=..14] eyes positioned ^ ^ ^0.5 run rotate @s facing ~ ~ ~',
        'execute positioned ~-0.5 ~-0.5 ~-0.5 if entity @e[type=#ip:mob,dx=0,dy=0,dz=0,tag=!ip.qhitd] at @s run return run function ip:weapon/squall_hit',
        'execute positioned ~-0.5 ~-0.5 ~-0.5 if entity @e[type=minecraft:interaction,tag=ip.lhit,dx=0,dy=0,dz=0] at @s run return run function ip:weapon/squall_hit_body',
        'execute rotated as @s unless block ^ ^ ^0.6 #ip:passable run return run function ip:weapon/squall_fizzle',
        'execute if score @s ip.cd2 matches 3 rotated as @s run return run tp @s ^ ^ ^0.8',
        'execute unless entity @s[tag=ip.orb] rotated as @s run tp @s ^ ^ ^1.1',
        'execute if entity @s[tag=ip.orb] rotated as @s run tp @s ^ ^ ^0.75',
        'execute if entity @s[tag=ip.orb] run particle minecraft:bubble_pop ~ ~ ~ 0.12 0.12 0.12 0.01 2 force @a[distance=..48]',
        'scoreboard players operation #q ip.t = @s ip.age',
        'scoreboard players operation #q ip.t %= #2 ip.var',
        'execute if score #q ip.t matches 0 if entity @s[tag=ip.orb] at @s run function ip:weapon/trail_orb',
        'execute if score #q ip.t matches 0 unless entity @s[tag=ip.orb] if score @s ip.cd2 matches 2 at @s run function ip:weapon/trail_squall',
        'execute if score #q ip.t matches 0 unless entity @s[tag=ip.orb] unless score @s ip.cd2 matches 2 at @s run function ip:weapon/trail_drift',
        'execute if score @s ip.age matches 2.. run particle minecraft:bubble ~ ~ ~ 0.05 0.05 0.05 0 1 force @a[distance=..48]',
    ])
    dp.fn('weapon/trail_squall', V.glow('brine', 60, 'main', orient=True))
    dp.fn('weapon/trail_drift', V.glow('kelp', 60, 'main', orient=True))
    dp.fn('weapon/trail_orb', V.glow('shore', 64, 'main', orient=True))
    dp.fn('weapon/squall_fizzle', [
        'execute if score @s ip.cd2 matches 3 run function ip:weapon/squall_owner',
        'execute if score @s ip.cd2 matches 3 run scoreboard players operation #qd ip.t = @s ip.cd1',
        'execute if score @s ip.cd2 matches 3 run return run function ip:weapon/gloom_burst',
        'execute if score @s ip.cd2 matches 0 run tag @e[tag=ip.qhitd,distance=..40] remove ip.qhitd',
        'particle minecraft:splash ~ ~ ~ 0.2 0.2 0.2 0.1 8 force @a[distance=..48]',
        'kill @s',
    ])
    # v0.8.2: every trident hits its own way
    #   Driftwood (mode 0): a heavy throw that goes through the first mob and knocks it back
    #   Reefspine (mode 1): bends in, and a coral splinter jumps to the 2 nearest other mobs for half
    #   Gloomtide (mode 3): a slow throw that bursts into ink: everything within 3 is hit and slowed
    #   Squall    (mode 2): rapid twin homing tridents
    dp.fn('weapon/squall_hit', [
        'function ip:weapon/squall_owner',
        'scoreboard players operation #qd ip.t = @s ip.cd1',
        'execute if score @s ip.cd2 matches 3 run return run function ip:weapon/gloom_burst',
        'execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#ip:mob,dx=0,dy=0,dz=0,tag=!ip.qhitd,sort=nearest,limit=1] at @s run function ip:weapon/squall_bank',
        'execute if score @s ip.cd2 matches 0 run return run function ip:weapon/drift_through',
        'execute if score @s ip.cd2 matches 1 positioned ~-0.5 ~-0.5 ~-0.5 run tag @e[type=#ip:mob,dx=0,dy=0,dz=0,sort=nearest,limit=1] add ip.qhitd',
        'execute if score @s ip.cd2 matches 1 run scoreboard players operation #qd ip.t /= #2 ip.var',
        'execute if score @s ip.cd2 matches 1 as @e[type=#ip:drenchable,distance=..5,tag=!ip.qhitd,sort=nearest,limit=2] at @s run function ip:weapon/reef_splinter',
        'execute if score @s ip.cd2 matches 1 run tag @e[tag=ip.qhitd,distance=..8] remove ip.qhitd',
        'function ip:weapon/squall_pop',
    ])
    dp.fn('weapon/drift_through', [
        'execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#ip:mob,dx=0,dy=0,dz=0,tag=!ip.qhitd,sort=nearest,limit=1] run tag @s add ip.qhitd',
        'execute rotated as @s as @e[tag=ip.qhitd,distance=..2,tag=!ip.boss] at @s run tp @s ^ ^ ^0.6',
        'particle minecraft:crit ~ ~ ~ 0.2 0.2 0.2 0.2 6 force @a[distance=..48]',
        'playsound minecraft:item.trident.hit player @a ~ ~ ~ 0.6 0.9',
        'scoreboard players add @s ip.anim 1',
        'execute if score @s ip.anim matches 2.. run function ip:weapon/squall_fizzle',
    ])
    dp.fn('weapon/reef_splinter', [
        'function ip:weapon/squall_bank',
        f'particle {V.dct(V.PAL["reef"]["main"], V.PAL["reef"]["core"], 0.9)} ~ ~1 ~ 0.3 0.4 0.3 0 6 force @a[distance=..48]',
    ])
    dp.fn('weapon/gloom_burst', [
        'execute as @e[type=#ip:mob,distance=..3] at @s run function ip:weapon/squall_bank',
        'effect give @e[type=#ip:mob,distance=..3,tag=!ip.boss] minecraft:slowness 3 1',
        'particle minecraft:squid_ink ~ ~ ~ 1.2 0.6 1.2 0.05 40 force @a[distance=..48]',
        'playsound minecraft:entity.glow_squid.squirt player @a ~ ~ ~ 1 0.7',
        'kill @s',
    ])
    dp.fn('weapon/squall_hit_body', [
        'function ip:weapon/squall_owner',
        'execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=minecraft:interaction,tag=ip.lhit,dx=0,dy=0,dz=0,limit=1] run function ip:boss/leviathan/squall_body',
        'function ip:weapon/squall_pop',
    ])
    dp.fn('weapon/squall_owner', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'scoreboard players set #ss ip.t 0',
        'scoreboard players set #tb ip.t 0',
        'execute as @a if score @s ip.pid = #o ip.t run scoreboard players operation #ss ip.t = @s ip.ss',
    ])
    dp.fn('weapon/squall_pop', [
        'execute positioned ~ ~ ~ run function ip:vfx/burst/brine',
        'playsound minecraft:item.trident.hit player @a ~ ~ ~ 0.6 1.4',
        'kill @s',
    ])
    # A mob can only take a full hit every 10 ticks, so trident damage is banked on the mob and lands
    # in one hit as soon as it can be hurt again: rapid fire keeps its full damage. Runs as the mob.
    dp.fn('weapon/squall_bank', [
        'scoreboard players operation #d ip.t = #qd ip.t',
        'execute if score #d ip.t matches ..0 run scoreboard players set #d ip.t 55',
        'execute if entity @s[tag=ip.boss] run scoreboard players operation #d ip.t /= #2 ip.var',
        'execute if entity @s[tag=ip.sea] run function ip:weapon/sea_bonus',
        'execute unless entity @s[tag=ip.sea] run function ip:weapon/land_malus',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t *= #6 ip.var',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t /= #5 ip.var',
        'scoreboard players operation @s ip.qpend += #d ip.t',
        'scoreboard players operation @s ip.qown = #o ip.t',
        'tag @s add ip.qpend',
        'particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 1 force @a[distance=..32]',
    ])
    dp.fn('weapon/squall_flush', [
        'execute unless data entity @s {HurtTime:0s} run return 0',
        'scoreboard players operation #o ip.t = @s ip.qown',
        'execute as @a if score @s ip.pid = #o ip.t run tag @s add ip.atk',
        'scoreboard players operation @s ip.qpend *= #3 ip.var',
        'scoreboard players operation @s ip.qpend /= #2 ip.var',
        'execute store result storage ip:tmp dmg.amt float 0.1 run scoreboard players get @s ip.qpend',
        'scoreboard players set @s ip.qpend 0',
        'tag @s remove ip.qpend',
        'execute if entity @a[tag=ip.atk] run function ip:util/dmg_by_player with storage ip:tmp dmg',
        'execute unless entity @a[tag=ip.atk] run function ip:util/dmg_generic with storage ip:tmp dmg',
        'tag @a[tag=ip.atk] remove ip.atk',
    ])


    # ---------------------------------------------------------------- retired weapons turn into their replacements
    RETIRE = {'brine_flail': 'coral_polespear', 'coral_lash': 'coral_polespear', 'ink_flay': 'abyssal_pike',
              'coral_trident': 'reefspine_trident',
              # v0.8: the trimmed roster (one trident and one polespear per tier); cut items become Relic Shards
              'kelp_whip': 'barnacle_pike', 'brine_cannon': 'coral_polespear', 'bubble_wand': 'reefspine_trident',
              'abyssal_geyser': 'abyssal_pike', 'siren_chord': 'abyssal_pike', 'anchor_mace': 'gloomtide_trident',
              'stormlash': 'undertow', 'twin_tides': 'sovereign_pike'}
    for _cut in ('calling_vitality', 'calling_hunt', 'calling_shell', 'calling_current', 'calling_fortune',
                 'boost_sharp', 'boost_swift', 'boost_vital', 'boost_guard', 'boost_tide', 'boost_lucky',
                 'trident_offering'):
        RETIRE[_cut] = 'relic_shard'
    dp.fn('weapon/retire', [f'function ip:weapon/retire_check {{old:"{a}",new:"{b}"}}' for a, b in RETIRE.items()] + [
        # the old Undertow (the blink sword) becomes the new Undertow polespear; the blink lives on in Lord of the Sea
        'execute if items entity @s container.* *[minecraft:custom_data~{ip:{id:"undertow"}},!minecraft:custom_data~{ip:{rw:"1"}}] run function ip:weapon/retire_undertow'])
    dp.fn('weapon/retire_undertow', [
        'clear @s *[minecraft:custom_data~{ip:{id:"undertow"}},!minecraft:custom_data~{ip:{rw:"1"}}] 1',
        'loot give @s loot ip:items/undertow',
        f'tellraw @s {js([t("⚓ ", "aqua"), t("Your old weapon was reforged into its new form.", "gray")])}',
    ])
    dp.fn('weapon/retire_check', [
        '$execute if items entity @s container.* *[minecraft:custom_data~{ip:{id:"$(old)"}}] run function ip:weapon/retire_one {old:"$(old)",new:"$(new)"}',
    ])
    dp.fn('weapon/retire_one', [
        '$clear @s *[minecraft:custom_data~{ip:{id:"$(old)"}}] 1',
        '$loot give @s loot ip:items/$(new)',
        f'tellraw @s {js([t("⚓ ", "aqua"), t("Your old weapon was reforged into its new form.", "gray")])}',
        'playsound minecraft:block.smithing_table.use player @s ~ ~ ~ 0.8 1.2',
    ])

    # ---------------------------------------------------------------- Trident of Poseidon
    gold = V.PAL['gold']
    storm = V.PAL['tempest']
    dp.fn('weapon/poseidon', [
        'execute if predicate ip:sneak_key run return run function ip:weapon/wave',
        'execute if score @s ip.pcd matches 1.. run return run playsound minecraft:block.note_block.hat player @s ~ ~ ~ 0.4 0.6',
        'scoreboard players set @s ip.pcd 12',
        'scoreboard players operation #o ip.t = @s ip.pid',
        'execute anchored eyes positioned ^ ^-0.2 ^0.9 rotated ~-11 ~ run function ip:weapon/pbolt_spawn',
        'execute anchored eyes positioned ^ ^-0.2 ^0.9 rotated ~ ~ run function ip:weapon/pbolt_spawn',
        'execute anchored eyes positioned ^ ^-0.2 ^0.9 rotated ~11 ~ run function ip:weapon/pbolt_spawn',
        'playsound minecraft:item.trident.throw player @a ~ ~ ~ 1 0.8',
        'playsound minecraft:item.trident.riptide_1 player @a ~ ~ ~ 0.6 1.4',
    ])
    dp.fn('weapon/pbolt_spawn', [
        'summon minecraft:item_display ~ ~ ~ {Tags:["ip.pb","ip.new"],item_display:"none",teleport_duration:1,'
        'brightness:{sky:15,block:15},item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:poseidon_bolt"}},'
        'transformation:{left_rotation:[0f,1f,0f,0f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.3f,1.3f,1.3f]}}',
        'execute as @e[type=minecraft:item_display,tag=ip.new,tag=ip.pb] run tp @s ~ ~ ~ ~ ~',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,tag=ip.pb] ip.owner = #o ip.t',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new,tag=ip.pb] ip.age 0',
        'tag @e[type=minecraft:item_display,tag=ip.new,tag=ip.pb] remove ip.new',
    ])
    dp.fn('weapon/pbolt_tick', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.age matches 20.. run return run function ip:weapon/squall_fizzle',
        'execute positioned ~-0.6 ~-0.6 ~-0.6 if entity @e[type=#ip:mob,dx=0.2,dy=0.2,dz=0.2] at @s run return run function ip:weapon/pbolt_hit',
        'execute positioned ~-0.6 ~-0.6 ~-0.6 if entity @e[type=minecraft:interaction,tag=ip.lhit,dx=0.2,dy=0.2,dz=0.2] at @s run return run function ip:weapon/pbolt_hit',
        'execute rotated as @s unless block ^ ^ ^0.7 #ip:passable run return run function ip:weapon/pbolt_hit',
        'execute rotated as @s run tp @s ^ ^ ^1.3',
        f'particle {V.dct(gold["core"], gold["main"], 0.8)} ~ ~ ~ 0 0 0 0 1 force @a[distance=..48]',
    ])
    # lightning where it lands: 14 to the mob it hit, 8 to everything within 3 (bosses take a third)
    dp.fn('weapon/pbolt_hit', [
        'function ip:weapon/squall_owner',
        'tag @e[type=#ip:mob,distance=..1.6,sort=nearest,limit=1] add ip.pfirst',
        'execute as @e[type=#ip:mob,distance=..3] at @s run function ip:weapon/pbolt_bank',
        # v0.8.5: a bolt that lands on a boss's body box strikes the boss (once, even if it was near the hitbox too)
        'execute positioned ~-0.8 ~-0.8 ~-0.8 as @e[type=minecraft:interaction,tag=ip.lhit,dx=0.6,dy=0.6,dz=0.6,limit=1] run function ip:weapon/pbolt_part',
        'tag @e[tag=ip.pfirst] remove ip.pfirst',
        'tag @e[tag=ip.pbhit] remove ip.pbhit',
        'function ip:weapon/pbolt_fx',
        'kill @s',
    ])
    # v0.8.2: a clean strike: the bolt itself and a few sparks (no shock ring, no flash cloud)
    dp.fn('weapon/pbolt_fx', [
        'execute store result score #bv ip.t run random value 0..2',
    ] + [f'execute if score #bv ip.t matches {v} run function ip:vfx/bolt_{v}' for v in range(3)] + [
        'particle minecraft:electric_spark ~ ~0.4 ~ 0.5 0.2 0.5 0.3 5 force @a[distance=..48]',
        'playsound minecraft:entity.lightning_bolt.impact hostile @a ~ ~ ~ 0.8 1.2',
    ])
    dp.fn('weapon/pbolt_part', [
        'scoreboard players operation #lo ip.t = @s ip.owner',
        'execute as @e[tag=ip.boss,tag=!ip.pbhit] if score @s ip.uid = #lo ip.t run tag @s add ip.pfirst',
        'execute as @e[tag=ip.boss,tag=!ip.pbhit] if score @s ip.uid = #lo ip.t at @s run function ip:weapon/pbolt_bank',
    ])
    dp.fn('weapon/pbolt_bank', [
        'tag @s add ip.pbhit',
        'scoreboard players set #d ip.t 80',
        'execute if entity @s[tag=ip.pfirst] run scoreboard players set #d ip.t 140',
        'execute if entity @s[tag=ip.boss] run scoreboard players operation #d ip.t /= #2 ip.var',
        'function ip:weapon/bank',
    ])
    # bank #d (x10) on the mob for owner #o; flushed by squall_flush when it can be hurt again
    dp.fn('weapon/bank', [
        'execute if entity @s[tag=ip.sea] run function ip:weapon/sea_bonus',
        'execute unless entity @s[tag=ip.sea] run function ip:weapon/land_malus',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t *= #6 ip.var',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t /= #5 ip.var',
        'scoreboard players operation @s ip.qpend += #d ip.t',
        'scoreboard players operation @s ip.qown = #o ip.t',
        'tag @s add ip.qpend',
        'particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 2 force @a[distance=..32]',
    ])
    # ---- Tidal Wave: a wall of water rolls 14 blocks forward, once per mob
    dp.fn('weapon/wave', [
        'execute if score @s ip.wcd matches 1.. run return run function ip:weapon/wave_wait',
        'scoreboard players set @s ip.wcd 400',
        'scoreboard players operation #o ip.t = @s ip.pid',
        'execute rotated ~ 0 positioned ^ ^ ^1 run summon minecraft:marker ~ ~ ~ {Tags:["ip.wave","ip.new"]}',
        'execute rotated ~ 0 positioned ^ ^ ^1 as @e[type=minecraft:marker,tag=ip.wave,tag=ip.new] run tp @s ~ ~ ~ ~ ~',
        'execute as @e[type=minecraft:marker,tag=ip.wave,tag=ip.new] run function ip:weapon/wave_init',
        'function ip:vfx/shock/brine',
        'playsound minecraft:entity.player.splash.high_speed player @a ~ ~ ~ 1.5 0.6',
        'playsound minecraft:item.trident.riptide_3 player @a ~ ~ ~ 1 0.7',
    ])
    dp.fn('weapon/wave_init', [
        'tag @s remove ip.new',
        'function ip:util/new_uid',
        'scoreboard players operation @s ip.owner = #o ip.t',
        'scoreboard players set @s ip.age 0',
    ])
    dp.fn('weapon/wave_wait', [
        'scoreboard players operation #s ip.t = @s ip.wcd',
        'scoreboard players operation #s ip.t /= #20 ip.var',
        'scoreboard players add #s ip.t 1',
        f'title @s actionbar {js([t("Tidal Wave", "aqua"), t(" is still gathering: ", "gray"), {"score": {"name": "#s", "objective": "ip.t"}, "color": "yellow"}, t("s", "yellow")])}',
    ])
    brine = V.PAL['brine']
    dp.fn('weapon/wave_tick', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.age matches 21.. run return run kill @s',
        'execute rotated as @s run tp @s ^ ^ ^0.7',
        # the wall: 5 wide, 2 high, foam on the crest
        'execute rotated as @s run particle minecraft:splash ^ ^0.4 ^ 1.6 0.3 0.1 0.2 30 force @a[distance=..48]',
        f'execute rotated as @s run particle {V.dct(brine["core"], brine["main"], 1.6)} ^ ^0.8 ^ 1.6 0.5 0.1 0 14 force @a[distance=..48]',
        f'execute rotated as @s run particle {V.dust(brine["deep"], 2.2)} ^ ^0.5 ^ 1.6 0.4 0.1 0 10 force @a[distance=..48]',
        'execute rotated as @s run particle minecraft:bubble_pop ^ ^1.6 ^ 1.6 0.1 0.1 0.05 10 force @a[distance=..48]',
        'function ip:weapon/squall_owner',
        'scoreboard players operation #wv ip.t = @s ip.uid',
        'tag @s add ip.wcur',
        'execute as @e[type=#ip:mob,distance=..2.8] unless score @s ip.wvid = #wv ip.t at @s run function ip:weapon/wave_hit',
        'tag @s remove ip.wcur',
    ])
    dp.fn('weapon/wave_hit', [
        'scoreboard players operation @s ip.wvid = #wv ip.t',
        'scoreboard players set #d ip.t 200',
        'execute if entity @s[tag=ip.boss] run scoreboard players set #d ip.t 100',
        'function ip:weapon/bank',
        'function ip:gear/drench',
        'scoreboard players set @s ip.drench 160',
        # knocked back with the wave (bosses stand their ground)
        'execute unless entity @s[tag=ip.boss] rotated as @e[type=minecraft:marker,tag=ip.wcur,limit=1] positioned ^ ^ ^1.6 if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run tp @s ~ ~ ~',
        'particle minecraft:splash ~ ~1 ~ 0.4 0.5 0.4 0.2 20 force @a[distance=..32]',
    ])
