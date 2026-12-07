"""Rod weapons: right click fires a particle lash that hits every mob along its line."""
import sys_vfx as V
from core import js, t, sel

# id: (lash type number, damage x10, range in half-blocks, cooldown ticks, dust color, accent particle)
LASHES = {
    'kelp_whip': (1, 50, 16, 20, '[0.30,0.78,0.30]', 'minecraft:happy_villager'),
    'brine_flail': (2, 70, 20, 30, '[0.85,0.95,1.0]', 'minecraft:splash'),
    'coral_lash': (3, 90, 20, 24, '[1.0,0.45,0.60]', 'minecraft:wax_on'),
    'ink_flay': (4, 100, 20, 26, '[0.12,0.08,0.22]', 'minecraft:squid_ink'),
}
LASH_PAL = {1: 'kelp', 2: 'brine', 3: 'reef', 4: 'ink'}
SOUNDS = {1: ('minecraft:entity.fishing_bobber.throw', '0.6'), 2: ('minecraft:entity.player.splash.high_speed', '1.4'),
          3: ('minecraft:block.amethyst_block.hit', '0.8'), 4: ('minecraft:entity.glow_squid.squirt', '0.7')}


def build(dp):
    use = [
        'scoreboard players set @s ip.rodu 0',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{book:"1"}}] run return run function ip:guide/open',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{book:"1"}}] unless items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rw:"1"}}] run return run function ip:guide/open',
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
    use.append(f'execute if items entity @s weapon.mainhand {sel("siren_chord")} run function ip:weapon/chord')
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
            # cooldown, shortened by Rod Weapon Cooldown
            f'scoreboard players set @s ip.lcd {cdt}',
            'scoreboard players set #c ip.t 100',
            'scoreboard players operation #c ip.t -= @s ip.cdr',
            'scoreboard players operation @s ip.lcd *= #c ip.t',
            'scoreboard players operation @s ip.lcd /= #100 ip.var',
            f'playsound {snd} player @a ~ ~ ~ 1 {pitch}',
            'playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 0.8 1.4',
        ])
    ray = ['scoreboard players remove #range ip.t 1']
    for wid, (lt, dmg, rng, cdt, col, acc) in LASHES.items():
        c = V.PAL[LASH_PAL[lt]]
        # a bright core that cools to the lash colour, a soft halo, and a glint every third step
        ray.append(f'execute if score #lt ip.t matches {lt} run particle {V.dct(c["core"], c["main"], 1.15)} ~ ~ ~ 0.02 0.02 0.02 0 2 force @a[distance=..48]')
        ray.append(f'execute if score #lt ip.t matches {lt} run particle {V.dust(c["deep"], 1.9)} ~ ~ ~ 0.05 0.05 0.05 0 1 force @a[distance=..48]')
        ray.append(f'execute if score #lt ip.t matches {lt} if score #range ip.t matches ..20 run particle {acc} ^ ^ ^0.25 0.02 0.02 0.02 0 1 force @a[distance=..48]')
    ray.append('scoreboard players operation #glint ip.t = #range ip.t')
    ray.append('scoreboard players operation #glint ip.t %= #3 ip.var')
    ray.append('execute if score #glint ip.t matches 0 run particle minecraft:end_rod ~ ~ ~ 0.02 0.02 0.02 0.01 1 force @a[distance=..48]')
    ray += [
        'execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#ip:drenchable,dx=0,dy=0,dz=0,tag=!ip.lashed] at @s run function ip:weapon/hit',
        'execute unless block ~ ~ ~ #ip:passable run return run function ip:weapon/tip',
        'execute if score #range ip.t matches ..0 run return run function ip:weapon/tip',
        'execute positioned ^ ^ ^0.5 run function ip:weapon/ray',
    ]
    dp.fn('weapon/ray', ray)
    tip = []
    for wid, (lt, dmg, rng, cdt, col, acc) in LASHES.items():
        tip.append(f'execute if score #lt ip.t matches {lt} run particle minecraft:dust{{color:{col},scale:1.6}} ~ ~ ~ 0.2 0.2 0.2 0 10 force @a[distance=..48]')
    for lt, pal in LASH_PAL.items():
        tip.append(f'execute if score #lt ip.t matches {lt} run function ip:vfx/burst/{pal}')
    tip += ['particle minecraft:crit ~ ~ ~ 0.1 0.1 0.1 0.2 6 force @a[distance=..48]',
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
        'particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 3 force @a[distance=..32]',
    ] + [f'execute if score #lt ip.t matches {lt} positioned ~ ~1 ~ run function ip:vfx/burst/{pal}' for lt, pal in LASH_PAL.items()])
    # #d = damage x10 before bonuses; deals it from the player tagged ip.atk
    dp.fn('weapon/apply', [
        'execute if entity @s[tag=ip.sea] run function ip:weapon/sea_bonus',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t *= #6 ip.var',
        'execute if entity @s[tag=ip.drenched] run scoreboard players operation #d ip.t /= #5 ip.var',
        'execute store result storage ip:tmp dmg.amt float 0.1 run scoreboard players get #d ip.t',
        'function ip:util/dmg_by_player with storage ip:tmp dmg',
    ])
    dp.fn('weapon/sea_bonus', [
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
        'execute unless entity @s[tag=ip.boss] run function ip:weapon/yank',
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
        'execute as @e[type=#ip:drenchable,distance=..2.8] run function ip:weapon/ink_mob',
    ])
    dp.fn('weapon/ink_mob', [
        'effect give @s minecraft:slowness 4 1',
        'effect give @s minecraft:weakness 4 0',
    ])
    # Siren's Chord: a cone of sound 8 blocks ahead
    dp.fn('weapon/chord', [
        'scoreboard players set @s ip.lcd 32',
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
        '$execute as @e[type=#ip:drenchable,distance=..$(r),tag=!ip.lashed] at @s run function ip:weapon/chord_hit',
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
