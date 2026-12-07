"""Rod weapons: right click fires a particle lash that hits every mob along its line."""
from core import js, t, sel

# id: (lash type number, damage x10, range in half-blocks, cooldown ticks, dust color, accent particle)
LASHES = {
    'kelp_whip': (1, 50, 16, 20, '[0.30,0.78,0.30]', 'minecraft:happy_villager'),
    'brine_flail': (2, 70, 20, 30, '[0.85,0.95,1.0]', 'minecraft:splash'),
    'coral_lash': (3, 90, 20, 24, '[1.0,0.45,0.60]', 'minecraft:wax_on'),
}
SOUNDS = {1: ('minecraft:entity.fishing_bobber.throw', '0.6'), 2: ('minecraft:entity.player.splash.high_speed', '1.4'),
          3: ('minecraft:block.amethyst_block.hit', '0.8')}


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
        ray.append(f'execute if score #lt ip.t matches {lt} run particle minecraft:dust{{color:{col},scale:1.1}} ~ ~ ~ 0.03 0.03 0.03 0 3 force @a[distance=..48]')
        ray.append(f'execute if score #lt ip.t matches {lt} if score #range ip.t matches ..20 run particle {acc} ^ ^ ^0.25 0.02 0.02 0.02 0 1 force @a[distance=..48]')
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
    tip += ['particle minecraft:crit ~ ~ ~ 0.1 0.1 0.1 0.2 6 force @a[distance=..48]',
            'execute if score #lt ip.t matches 2 run particle minecraft:splash ~ ~ ~ 0.3 0.3 0.3 0.2 15 force @a[distance=..48]']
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
    ])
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
        'particle minecraft:dust{color:[1.0,0.45,0.60],scale:0.9} ~ ~ ~ 0 0 0 0 1 force @a[distance=..48]',
        'particle minecraft:electric_spark ~ ~ ~ 0 0 0 0 1 force @a[distance=..48]',
        'execute if score #steps ip.t matches ..0 run return 0',
        'execute if entity @s[distance=..1.4] run return 0',
        'execute positioned ^ ^ ^0.4 run function ip:weapon/chain_line',
    ])
