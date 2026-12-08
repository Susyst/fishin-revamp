"""Write out/botpack: helpers for the bot-player tests (tools/player_test.py).

Carpet's fake players press keys server-side, so the vanilla `input` predicate (which reads the
client's key packets) never sees them. The bot pack overrides ip:sneak_key / ip:jump_key so they
ALSO accept a pt.sneak / pt.jump tag, which the test sets to "hold" a key. Everything else the bots
do (casting, reeling, right clicks, attacks) goes through the real game code.

It also records what happened each tick so the Python side can check it afterwards:
  #bite pt        ticks a !!! bite marker existed       #warn pt   ticks a boss warning circle existed
  #wake pt        ticks the yellow bite wake existed
  #phase2 pt      1 once any boss reached phase 2       #minmy pt  lowest bobber Y speed x1000 in water
  <bot> pt.maxy   highest Y x100                        <bot> pt.minhp  lowest health x10
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def write(base, path, data):
    p = os.path.join(base, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, indent=1)


def key(input_key, tag):
    return {'type': 'minecraft:any_of', 'terms': [
        {'type': 'minecraft:entity_properties', 'entity': 'this',
         'predicate': {'minecraft:type_specific/player': {'input': {input_key: True}}}},
        {'type': 'minecraft:entity_properties', 'entity': 'this',
         'predicate': {'minecraft:nbt': '{Tags:["%s"]}' % tag}},
    ]}


def main(out):
    base = os.path.join(out, 'botpack')
    with open(os.path.join(out, 'datapack', 'pack.mcmeta')) as f:
        meta = json.load(f)
    meta['pack']['description'] = 'Item Progression bot-player test helpers'
    write(base, 'pack.mcmeta', meta)
    write(base, 'data/ip/predicate/sneak_key.json', key('sneak', 'pt.sneak'))
    write(base, 'data/ip/predicate/jump_key.json', key('jump', 'pt.jump'))
    write(base, 'data/minecraft/tags/function/load.json', {'values': ['ipbot:load']})
    write(base, 'data/minecraft/tags/function/tick.json', {'values': ['ipbot:tick']})
    write(base, 'data/ipbot/function/load.mcfunction', '\n'.join([
        'scoreboard objectives add pt dummy',
        'scoreboard objectives add pt.q dummy',
        'scoreboard objectives add pt.y dummy',
        'scoreboard objectives add pt.maxy dummy',
        'scoreboard objectives add pt.hp dummy',
        'scoreboard objectives add pt.minhp dummy',
        'scoreboard objectives add pt.my dummy',
        'scoreboard objectives add pt.deaths deathCount',
    ]) + '\n')
    write(base, 'data/ipbot/function/tick.mcfunction', '\n'.join([
        'execute if entity @e[type=minecraft:text_display,tag=ip.bite] run scoreboard players add #bite pt 1',
        'execute if entity @e[type=minecraft:item_display,tag=ip.worb] run scoreboard players add #wake pt 1',
        'execute if entity @e[type=minecraft:fishing_bobber,tag=ip.held] run scoreboard players add #held pt 1',
        'execute if entity @e[type=minecraft:marker,tag=ip.wake] run scoreboard players add #wmk pt 1',
        'execute if entity @e[tag=ip.fx_warn] run scoreboard players add #warn pt 1',
        'execute if entity @e[tag=ip.boss,scores={ip.phase=1..}] run scoreboard players set #phase2 pt 1',
        'execute as @e[type=minecraft:fishing_bobber,tag=ip.hk] at @s if block ~ ~ ~ minecraft:water run function ipbot:bobber',
        'execute as @a[tag=pt.bot] at @s run function ipbot:bot',
        'execute if entity @a[tag=ip.imp_jump] run scoreboard players add #imp pt 1',
        'execute if entity @a[tag=ip.imp_launch] run scoreboard players add #imp pt 1',
        'execute if entity @a[tag=ip.imp_dash] run scoreboard players add #imp pt 1',
    ]) + '\n')
    write(base, 'data/ipbot/function/bobber.mcfunction', '\n'.join([
        'execute store result score @s pt.my run data get entity @s Motion[1] 1000',
        'execute if score @s ip.bst matches 1.. if score @s pt.my < #minmy pt run scoreboard players operation #minmy pt = @s pt.my',
    ]) + '\n')
    write(base, 'data/ipbot/function/bot.mcfunction', '\n'.join([
        # Struggle autopilot: reel while the tension is under the middle of the green zone
        'execute if entity @s[tag=pt.auto] unless score @s ip.sg matches 1.. run tag @s remove pt.sneak',
        'execute if entity @s[tag=pt.auto] if score @s ip.sg matches 1.. if score @s ip.sgt < @s ip.sgz run tag @s add pt.sneak',
        'execute if entity @s[tag=pt.auto] if score @s ip.sg matches 1.. if score @s ip.sgt >= @s ip.sgz run tag @s remove pt.sneak',
        # peak height and lowest health
        'execute store result score @s pt.y run data get entity @s Pos[1] 100',
        'execute if score @s pt.y > @s pt.maxy run scoreboard players operation @s pt.maxy = @s pt.y',
        'execute store result score @s pt.hp run data get entity @s Health 10',
        'execute if score @s pt.hp < @s pt.minhp run scoreboard players operation @s pt.minhp = @s pt.hp',
        # fight mode: face the nearest sea creature or boss (both carry ip.sea) and walk up to it
        'execute if entity @s[tag=pt.chase] if entity @e[tag=ip.sea,distance=..40] run function ipbot:chase',
    ]) + '\n')
    write(base, 'data/ipbot/function/chase.mcfunction', '\n'.join([
        # aim from the eyes (from the feet it looks over a boss standing lower, and every swing misses)
        'execute anchored eyes facing entity @e[tag=ip.sea,sort=nearest,limit=1] eyes run tp @s ~ ~ ~ ~ ~',
        # walk level (gravity takes it down into water or off a ledge); step up one block when something is in the way
        'execute if entity @s[tag=!pt.dry] unless entity @e[tag=ip.sea,distance=..2.6] facing entity @e[tag=ip.sea,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.3 if block ~ ~ ~ #ipbot:open if block ~ ~1 ~ #ipbot:open run return run tp @s ~ ~ ~',
        'execute if entity @s[tag=!pt.dry] unless entity @e[tag=ip.sea,distance=..2.6] facing entity @e[tag=ip.sea,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.3 if block ~ ~1 ~ #ipbot:open if block ~ ~2 ~ #ipbot:open run tp @s ~ ~1 ~',
        # dry mode: walk toward it but never into water (stay at whip range on the shore)
        'execute if entity @s[tag=pt.dry] unless entity @e[tag=ip.sea,distance=..7] facing entity @e[tag=ip.sea,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.3 if block ~ ~ ~ minecraft:air if block ~ ~-1 ~ #ipbot:ground run tp @s ~ ~ ~',
    ]) + '\n')
    write(base, 'data/ipbot/tags/block/ground.json', {'values': ['minecraft:stone', 'minecraft:grass_block', 'minecraft:dirt']})
    write(base, 'data/ipbot/tags/block/open.json', {'values': ['minecraft:air', 'minecraft:water', 'minecraft:short_grass',
                                                               'minecraft:cave_air', 'minecraft:bubble_column']})
    print('botpack ->', base)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out'))
