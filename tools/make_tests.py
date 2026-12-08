"""Generate the in-game test datapack (namespace iptest) from a built pack.

    python3 tools/make_tests.py <outdir>      -> <outdir>/testpack/

The tests run on a real 26.3 server (tools/server_test.py). They print one line per check:
    [TEST] PASS <name>   /   [TEST] FAIL <name>
and finish with  [TEST] DONE <passed> <failed>.

What is covered without a player:
  * every custom item: its loot table gives an item carrying ip:{id:"<id>"}
  * every custom_data check the pack's functions use, against each item that should match it
    (this is what broke v0.3.1: numbers in item JSON load as bytes, so {rod:1} never matched)
  * rod tier detection, fishing outcome logic (creature / chest / boss / Tidal Wave at Full Tide)
  * every sea creature spawn function, and that the creature survives a few seconds of ticking
  * both bosses: spawn, boss bar, crown/hat parts, death flow cleanup
  * Tide gain, conch blow/end, the fx warning circle -> payload chain
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import snbt  # noqa: E402
from validate import _balanced, _item_custom_data, _partial, load_dir  # noqa: E402

TNS = 'iptest'
X, Y, Z = 0, 101, 0           # test area: on a stone platform high above the flat world
STAND = f'@e[type=minecraft:armor_stand,tag=t_as,limit=1]'


class T:
    def __init__(self):
        self.files = {}
        self.steps = []          # list of function names run one after another, 5 ticks apart

    def fn(self, name, lines):
        self.files[f'data/{TNS}/function/{name}.mcfunction'] = '\n'.join(lines) + '\n'

    def step(self, name, lines, wait=5):
        self.fn(name, lines)
        self.steps.append((name, wait))


def check(name, cond):
    """cond is an execute sub-command chain like 'if entity @e[...]'."""
    safe = name.replace('\\', '/').replace('"', "'")
    neg = ('unless ' + cond[3:]) if cond.startswith('if ') else ('if ' + cond[7:])
    return [f'execute {cond} run function {TNS}:pass {{n:"{safe}"}}',
            f'execute {neg} run function {TNS}:fail {{n:"{safe}"}}']


def check_score(name, holder, obj, rng):
    # on a failure, also print the value it had
    safe = name.replace('\\', '/').replace('"', "'")
    return check(name, f'if score {holder} {obj} matches {rng}') + [
        f'execute unless score {holder} {obj} matches {rng} store result storage iptest:r v int 1 run scoreboard players get {holder} {obj}',
        f'execute unless score {holder} {obj} matches {rng} run data modify storage iptest:r n set value "{safe}"',
        f'execute unless score {holder} {obj} matches {rng} run function {TNS}:info with storage iptest:r']


def info(name, holder, obj):
    """Print a score in the log without passing or failing anything."""
    return [f'execute store result storage iptest:r v int 1 run scoreboard players get {holder} {obj}',
            f'data modify storage iptest:r n set value "{name}"',
            f'function {TNS}:info with storage iptest:r']


def give_stand(item_id):
    return [f'item replace entity {STAND} weapon.mainhand with minecraft:air',
            f'loot replace entity {STAND} weapon.mainhand loot ip:items/{item_id}']


def build(outdir):
    pack = load_dir(os.path.join(outdir, 'datapack'))
    t = T()
    items = sorted(p.split('/')[-1][:-5] for p in pack if p.startswith('data/ip/loot_table/items/'))
    creatures = sorted(p.split('/')[-1][:-11] for p in pack if p.startswith('data/ip/function/creature/spawn/'))

    # ---------------------------------------------------------------- harness
    t.fn('pass', ['scoreboard players add #pass iptest 1', '$say [TEST] PASS $(n)'])
    t.fn('fail', ['scoreboard players add #fail iptest 1', '$say [TEST] FAIL $(n)'])
    t.fn('info', ['$say [TEST] INFO $(n) was $(v)'])
    t.fn('start', [
        'scoreboard objectives add iptest dummy',
        'scoreboard players set #pass iptest 0',
        'scoreboard players set #fail iptest 0',
        'gamerule send_command_feedback false',
        f'forceload add {X - 48} {Z - 48} {X + 48} {Z + 48}',
        f'fill {X - 20} {Y - 1} {Z - 20} {X + 20} {Y - 1} {Z + 20} minecraft:stone',
        f'fill {X - 20} {Y} {Z - 20} {X + 20} {Y + 12} {Z + 20} minecraft:air',
        # a water pool next to the platform for creatures and bosses
        f'fill {X + 6} {Y - 4} {Z - 6} {X + 18} {Y - 1} {Z + 6} minecraft:water',
        'say [TEST] START',
        f'schedule function {TNS}:step_0 40t',
    ])

    # ---------------------------------------------------------------- 1. setup sanity
    t.step('s_load', [
        *check_score('load ran (#ver set)', '#ver', 'ip.var', '3..'),
        *check('item table storage exists', 'if data storage ip:data items.none'),
        *check('hud tables exist', 'if data storage ip:hud tide[50]'),
        *check('conch bossbar exists', 'if function iptest:has_conch_bar'),
        f'summon minecraft:armor_stand {X} {Y} {Z} {{Tags:["t_as"],NoGravity:1b,Invisible:1b,Marker:1b}}',
    ])
    t.fn('has_conch_bar', ['execute store result score #v iptest run bossbar get ip:conch max', 'return run execute if score #v iptest matches 300'])

    # ---------------------------------------------------------------- 2. every item's loot table
    for i, iid in enumerate(items):
        t.step(f'item/{iid}', give_stand(iid) + check(f'item {iid} has id tag',
               f'if items entity {STAND} weapon.mainhand *[minecraft:custom_data~{{ip:{{id:"{iid}"}}}}]'), wait=1)

    # ---------------------------------------------------------------- 3. every custom_data check the pack uses
    item_data = {}
    for iid in items:
        found = _item_custom_data({k: v for k, v in pack.items() if k == f'data/ip/loot_table/items/{iid}.json'})
        item_data[iid] = found
    preds = set()
    for path, content in pack.items():
        if path.endswith('.mcfunction') and path.startswith('data/ip/'):
            for m in re.finditer(r'custom_data~', content):
                b = _balanced(content, m.end())
                if b and '$(' not in b:
                    preds.add(b)
    n = 0
    for b in sorted(preds):
        pred = snbt.parse_full(b)
        targets = [iid for iid, cds in item_data.items() if any(_partial(pred, cd) for cd in cds)]
        if not targets and ('core' in b or 'tooth' in b):
            continue        # set by an item modifier on a vanilla tool; tested in the upgrade step
        if not targets and re.search(r'\b(bn|bst|bp[123]):', b):
            continue        # set by a booster pearl's item modifier; tested in the pearl step
        if not targets:
            t.step(f'pred/{n}', [f'say [TEST] FAIL predicate {b} matches no item'], wait=1)
            n += 1
            continue
        for iid in targets:
            t.step(f'pred/{n}', give_stand(iid) + check(f'check {b} matches {iid}',
                   f'if items entity {STAND} weapon.mainhand *[minecraft:custom_data~{b}]'), wait=1)
            n += 1

    # ---------------------------------------------------------------- 4. upgrades applied by item modifiers
    t.step('upgrades', [
        f'item replace entity {STAND} weapon.mainhand with minecraft:iron_pickaxe',
        f'item modify entity {STAND} weapon.mainhand ip:upgrade/core',
        *check('prismarine core marks the pickaxe', f'if items entity {STAND} weapon.mainhand *[minecraft:custom_data~{{ip:{{core:"1"}}}}]'),
        f'item replace entity {STAND} weapon.mainhand with minecraft:iron_sword',
        f'item modify entity {STAND} weapon.mainhand ip:upgrade/tooth',
        *check('shark tooth marks the sword', f'if items entity {STAND} weapon.mainhand *[minecraft:custom_data~{{ip:{{tooth:"1"}}}}]'),
        f'item replace entity {STAND} weapon.mainhand with minecraft:iron_sword',
        f'item modify entity {STAND} weapon.mainhand ip:take_one',
        *check('take_one empties a single item', f'unless items entity {STAND} weapon.mainhand *'),
    ])

    # ---------------------------------------------------------------- 5. rod tier detection
    for iid, tier in (('driftwood_rod', 1), ('coral_rod', 2), ('abyssal_rod', 3), ('stormcaller_rod', 4)):
        t.step(f'rodtier_{tier}', give_stand(iid) + [
            'scoreboard players set #rt ip.t 0',
            f'execute as {STAND} run function ip:fish/rodtier',
            *check_score(f'rodtier sees {iid} as tier {tier}', '#rt', 'ip.t', str(tier)),
        ], wait=1)
    t.step('rodtier_vanilla', [
        f'item replace entity {STAND} weapon.mainhand with minecraft:fishing_rod',
        'scoreboard players set #rt ip.t 0',
        f'execute as {STAND} run function ip:fish/rodtier',
        *check_score('vanilla rod is tier 0', '#rt', 'ip.t', '0'),
    ], wait=1)

    # ---------------------------------------------------------------- 6. fishing outcome logic
    mk = f'@e[type=minecraft:marker,tag=t_mk,limit=1]'
    t.fn('mk_new', ['kill @e[type=minecraft:marker,tag=t_mk]',
                    f'summon minecraft:marker {X} {Y} {Z} {{Tags:["t_mk"]}}'])

    def decide(name, tide, scc, trc, r1, r2, r3, expect, nb=0):
        return [f'function {TNS}:mk_new', 'scoreboard players set #sg ip.t 0', f'scoreboard players set #nb ip.t {nb}', 'scoreboard players set #wv ip.t 993',
                f'scoreboard players set #tide ip.t {tide}', f'scoreboard players set #scc ip.t {scc}',
                f'scoreboard players set #trc ip.t {trc}', 'scoreboard players set #conch ip.var 0',
                f'scoreboard players set {mk} ip.r1 {r1}', f'scoreboard players set {mk} ip.r2 {r2}',
                f'scoreboard players set {mk} ip.r3 {r3}',
                f'execute as {mk} run function ip:fish/decide',
                *check(f'decide: {name}', f'if score {mk} ip.out matches {expect}')]
    t.step('decide', [
        'scoreboard players set #wave ip.var 0',
        *decide('full tide gives a Tidal Wave (v0.7.1)', 1000, 0, 0, 999, 999, 999, '8'),
        *decide('a low second roll on a sea creature gives the boss (1 in 5)', 0, 10, 0, 0, 0, 999, '3'),
        *decide('no boss catch while a boss or wave is near', 0, 10, 0, 0, 0, 999, '1..2', nb=1),
        'scoreboard players set #wave ip.var 1',
        *decide('full tide while a wave is out gives a normal catch', 1000, 0, 0, 999, 999, 999, '0'),
        'scoreboard players set #wave ip.var 0',
        *decide('high roll gives a normal fish', 0, 0, 0, 999, 999, 999, '0'),
        *decide('low roll gives a sea creature', 0, 10, 0, 0, 999, 999, '1..2'),
        *decide('rare roll gives a rare creature', 0, 10, 0, 0, 999, 0, '2'),
        *decide('treasure roll gives a chest', 0, 0, 0, 999, 0, 999, '5..7'),
        *decide('lucky treasure roll gives Will of the Ocean', 0, 0, 0, 999, 0, 0, '7'),
        *decide('trophy roll gives a trophy fish', 0, 0, 0, 999, 999, 0, '4'),
        'scoreboard players set #wave ip.var 0',
        *decide('top roll at Tide stage 3 gives a Tidal Wave', 800, 0, 0, 999, 999, 999, '8'),
        'scoreboard players set #wave ip.var 1',
        *decide('no second Tidal Wave while one is out', 800, 0, 0, 999, 999, 999, '0'),
        'scoreboard players set #wave ip.var 0',
    ])

    # ---------------------------------------------------------------- 7. sea creatures
    for cid in creatures:
        t.step(f'cr/{cid}_a', [
            'kill @e[tag=ip.sc]',
            'scoreboard players set #me ip.t 0', 'scoreboard players set #hrod ip.t 2',
            f'execute positioned {X + 12} {Y - 1} {Z} run function ip:creature/spawn/{cid}',
            'function ip:creature/clear_just',
            *check(f'creature {cid} spawned', 'if entity @e[tag=ip.sc]'),
        ], wait=60)
        t.step(f'cr/{cid}_b', [
            *check(f'creature {cid} still alive after 3s of ticking', 'if entity @e[tag=ip.sc]'),
            *check(f'creature {cid} has its custom name', 'if data entity @e[tag=ip.sc,limit=1] CustomName'),
            *check(f'creature {cid}: invisible bodies still show a model', f'unless entity @e[tag=ip.sc,predicate={TNS}:bare]'),
            *check(f'creature {cid}: display bodies stay mounted', f'unless entity @e[type=minecraft:item_display,tag=ip.part,predicate=ip:no_vehicle]'),
            'execute as @e[tag=ip.sc] run function ip:creature/silent_kill',
        ], wait=8)
        t.step(f'cr/{cid}_c', [*check(f'creature {cid} cleaned up', 'unless entity @e[tag=ip.sc]'),
                               *check(f'creature {cid}: no display bodies left behind', 'unless entity @e[type=minecraft:item_display,tag=ip.part]')], wait=1)

    # ---------------------------------------------------------------- 8. bosses
    V07 = {'1b': 'ip.b_mossback', '2b': 'ip.b_venomfin', '3b': 'ip.b_gloomjaw', '4b': 'ip.b_thunderhide'}
    for tier, tag in ((1, 'ip.b_brinebeard'), (2, 'ip.b_matriarch'), (3, 'ip.b_siren_queen'), (4, 'ip.b_leviathan'),
                      *V07.items()):
        t.step(f'boss{tier}_a', [
            'kill @e[tag=ip.sc]', 'scoreboard players set #me ip.t 0', 'scoreboard players set #won ip.t 1',
            f'scoreboard players set #hrod ip.t {str(tier)[0]}',
            f'execute positioned {X + 12} {Y - 1} {Z} run function ip:boss/cine/bite_{tag[5:]}',
            *check(f'boss tier {tier} spawned', f'if entity @e[tag={tag}]'),
            *check(f'boss tier {tier} has a bar slot', f'if entity @e[tag={tag},scores={{ip.bslot=1..}}]'),
            *check(f'boss tier {tier} starts at 80% health after a won Struggle',
                   f'if entity @e[tag={tag},scores={{ip.hp=1..}}]'),
        ], wait=80)
        if tier == 4:
            t.step('boss4_m', [
                'execute store result score #n iptest if entity @e[type=minecraft:item_display,tag=ip.ls]',
                *check_score('leviathan has 14 body segments', '#n', 'iptest', '14'),
                'execute store result score #n iptest if entity @e[type=minecraft:interaction,tag=ip.lhit]',
                *check_score('leviathan body has 13 hitboxes', '#n', 'iptest', '13'),
                'scoreboard players set #n iptest 0',
                'execute as @e[type=minecraft:interaction,tag=ip.lhit] on vehicle if entity @s[type=minecraft:item_display,tag=ip.ls] run scoreboard players add #n iptest 1',
                *check_score('leviathan hitboxes ride their segments', '#n', 'iptest', '13'),
                *check('leviathan has its orbit point', 'if entity @e[type=minecraft:marker,tag=ip.lgoal]'),
                'execute as @e[tag=ip.b_leviathan,limit=1] store result score #lx iptest run data get entity @s Pos[0] 10',
                'execute as @e[tag=ip.b_leviathan,limit=1] store result score #lz iptest run data get entity @s Pos[2] 10',
            ], wait=7)
            t.step('boss4_n', [
                'execute as @e[tag=ip.b_leviathan,limit=1] store result score #lx2 iptest run data get entity @s Pos[0] 10',
                'execute as @e[tag=ip.b_leviathan,limit=1] store result score #lz2 iptest run data get entity @s Pos[2] 10',
                'scoreboard players operation #lx2 iptest -= #lx iptest', 'scoreboard players operation #lz2 iptest -= #lz iptest',
                'scoreboard players operation #lx2 iptest *= #lx2 iptest', 'scoreboard players operation #lz2 iptest *= #lz2 iptest',
                'scoreboard players operation #lx2 iptest += #lz2 iptest',
                # 7 ticks at 0.4 blocks a tick, even on its tightest turn: over 1.5 blocks (x10, squared = 225)
                *check_score('leviathan swims around after its intro', '#lx2', 'iptest', '225..'),
                'scoreboard players set #n iptest 0',
                'execute as @e[type=minecraft:item_display,tag=ip.ls] at @s if entity @e[tag=ip.b_leviathan,distance=..30] run scoreboard players add #n iptest 1',
                *check_score('leviathan body follows the head', '#n', 'iptest', '14'),
            ], wait=1)
        if tier in V07:
            # v0.7 bosses: the body model turns with the hitbox (turn the hitbox around, the body must follow)
            t.step(f'boss{tier}_y', [f'execute as @e[tag={tag}] at @s run rotate @s ~180 0'], wait=2)
            t.step(f'boss{tier}_y2', [
                f'execute store result score #a iptest run data get entity @e[tag={tag},limit=1] Rotation[0]',
                f'execute as @e[tag={tag}] on passengers if entity @s[type=minecraft:item_display,tag=ip.boss_part] store result score #b iptest run data get entity @s Rotation[0]',
                'scoreboard players operation #a iptest -= #b iptest',
                'execute if score #a iptest matches 181.. run scoreboard players remove #a iptest 360',
                'execute if score #a iptest matches ..-181 run scoreboard players add #a iptest 360',
                *check_score(f'boss {tag[5:]}: its body model turns with it', '#a', 'iptest', '-45..45'),
            ], wait=1)
            # then every attack runs (phase 2 versions)
            t.step(f'boss{tier}_r', [
                'scoreboard players set #n iptest 0',
                f'execute as @e[tag={tag}] on passengers if entity @s[type=minecraft:item_display,tag=ip.boss_part] run scoreboard players add #n iptest 1',
                *check_score(f'boss {tag[5:]}: its body model rides it', '#n', 'iptest', '1'),
                f'scoreboard players set @e[tag={tag}] ip.phase 1',
            ], wait=1)
            for n in range(1, 5 if tag != 'ip.b_gloomjaw' else 4):
                t.step(f'boss{tier}_atk{n}', [
                    f'execute as @e[tag={tag}] run function ip:boss/{tag[5:]}/attack_end',
                    f'scoreboard players set @e[tag={tag}] ip.cd2 {n}', f'scoreboard players set @e[tag={tag}] ip.cd3 0',
                    f'scoreboard players set @e[tag={tag}] ip.cd1 999',
                ], wait=70)
                t.step(f'boss{tier}_atk{n}_ok', [
                    *check(f'boss {tag[5:]}: alive after attack {n}', f'if entity @e[tag={tag}]'),
                ], wait=1)
            t.step(f'boss{tier}_rz', [f'execute as @e[tag={tag}] run function ip:boss/{tag[5:]}/attack_end',
                                      f'execute as @e[tag={tag}] run data modify entity @s Invulnerable set value 0b'], wait=1)
        t.step(f'boss{tier}_b', [
            *check(f'boss tier {tier} finished its intro', f'if entity @e[tag={tag},tag=!ip.intro]'),
            *check(f'boss tier {tier} still alive after intro', f'if entity @e[tag={tag}]'),
            # the boss dies when its death-protection lantern is gone
            f'item replace entity @e[tag={tag}] weapon.offhand with minecraft:air',
        ], wait=80)
        t.step(f'boss{tier}_c', [
            *([*check('leviathan body pieces all removed', 'unless entity @e[tag=ip.lpart]'),
               *check('leviathan hitboxes all removed', 'unless entity @e[type=minecraft:interaction,tag=ip.lhit]')] if tier == 4 else []),
            *check(f'boss tier {tier} death flow removed it', f'unless entity @e[tag={tag}]'),
            *check(f'boss tier {tier} left no parts behind', 'unless entity @e[tag=ip.boss_part]'),
            *check(f'boss tier {tier} left no minions behind', 'unless entity @e[tag=ip.minion]'),
        ], wait=5)

    # ---------------------------------------------------------------- 9. fx: warning circle -> payload
    t.step('fx_a', [
        'scoreboard players set #u ip.t -5',
        f'execute positioned {X} {Y} {Z} run function ip:fx/circle {{s:2.0,s100:200,d:10,p:0}}',
        *check('warning circle spawned', 'if entity @e[tag=ip.fx_warn]'),
    ], wait=40)
    t.step('fx_b', [*check('warning circle cleaned up after it fired', 'unless entity @e[tag=ip.fx_warn]')], wait=1)

    # ---------------------------------------------------------------- 9b. visual effects library
    t.step('vfx_a', [
        f'execute as {STAND} at @s run function ip:vfx/charge/abyss',
        f'execute at {STAND} run function ip:vfx/shock/reef',
        f'execute at {STAND} run function ip:vfx/helix/gold',
        f'execute at {STAND} run function ip:vfx/big/tempest',
        f'execute at {STAND} run function ip:vfx/pillar/legendary',
        f'execute at {STAND} run function ip:vfx/label/chest3',
        *check('vfx: shockwave rays of light spawned', 'if entity @e[type=minecraft:item_display,tag=ip.glow,scores={ip.vk=75}]'),
        *check('vfx: helix marker spawned', 'if entity @e[type=minecraft:marker,tag=ip.vfx,scores={ip.vk=2}]'),
        *check('vfx: label spawned', 'if entity @e[type=minecraft:text_display,tag=ip.vfx,scores={ip.vk=3}]'),
    ], wait=4)
    t.step('vfx_b', [
        *check('vfx: helix rises', 'if entity @e[type=minecraft:marker,tag=ip.vfx,scores={ip.vk=2,ip.va=4..}]'),
        *check('vfx: shockwave rays fade out by themselves', 'unless entity @e[type=minecraft:item_display,tag=ip.glow,scores={ip.vk=75,ip.va=20..}]'),
    ], wait=60)
    t.step('vfx_c', [*check('vfx: every effect cleaned itself up', 'unless entity @e[tag=ip.vfx]'),
                     *check('vfx: every glow sprite cleaned itself up', 'unless entity @e[tag=ip.glow]')], wait=1)

    # ---------------------------------------------------------------- 9c. Squall Trident bolts: homing + banked damage
    husk = '@e[type=minecraft:husk,tag=t_q,limit=1]'
    bolt = f'execute positioned {X - 8} {Y + 1} {Z - 8} rotated 0 0 run function ip:weapon/squall_spawn'
    t.step('squall_a', [
        'kill @e[type=minecraft:husk,tag=t_q]', 'scoreboard players set #o ip.t -7',
        # two blocks off the line of fire: only a homing bolt can reach it
        f'summon minecraft:husk {X - 6} {Y} {Z - 1} {{Tags:["t_q"],NoAI:1b,Silent:1b,PersistenceRequired:1b,Health:100f,'
        'attributes:[{id:"minecraft:max_health",base:100d}]}',
        bolt, *check('squall bolt spawned', 'if entity @e[type=minecraft:item_display,tag=ip.qb]'),
    ], wait=2)
    # where the first bolt is after 2 ticks (it flies 1.1 blocks a tick from z -8)
    t.step('squall_a2', [
        'execute store result score #qz iptest run data get entity @e[type=minecraft:item_display,tag=ip.qb,limit=1] Pos[2] 10',
        *check_score('squall bolt flies forward', '#qz', 'iptest', '-70..-30'),
    ], wait=1)
    # trace the first bolt tick by tick (position, facing, what it can see)
    qb = '@e[type=minecraft:item_display,tag=ip.qb,limit=1]'
    for k in range(8):
        t.step(f'squall_tr{k}', [
            f'execute store result score #tx iptest run data get entity {qb} Pos[0] 10',
            f'execute store result score #ty iptest run data get entity {qb} Pos[1] 10',
            f'execute store result score #tz iptest run data get entity {qb} Pos[2] 10',
            f'execute store result score #tyaw iptest run data get entity {qb} Rotation[0] 10',
            f'execute store result score #tpit iptest run data get entity {qb} Rotation[1] 10',
            f'execute store result score #tage iptest run scoreboard players get {qb} ip.age',
            f'execute as {qb} at @s store result score #tn iptest if entity @e[type=#ip:drenchable,distance=..14]',
            f'execute as {qb} at @s positioned ~-0.5 ~-0.5 ~-0.5 store result score #tin iptest if entity @e[type=#ip:drenchable,dx=0,dy=0,dz=0]',
            f'execute store result score #tq iptest if entity {qb}',
            *[l for n, h in (('x', '#tx'), ('y', '#ty'), ('z', '#tz'), ('yaw', '#tyaw'), ('pitch', '#tpit'), ('age', '#tage'),
                             ('mobs in 14', '#tn'), ('mob in box', '#tin'), ('bolts', '#tq'))
              for l in info(f'squall trace {k} {n}', h, 'iptest')],
        ], wait=1)
    t.step('squall_b', [bolt], wait=3)
    t.step('squall_c', [bolt], wait=6)
    t.step('squall_c2', [
        'execute store result score #qn iptest if entity @e[type=minecraft:item_display,tag=ip.qb]',
        'execute store result score #qp iptest run scoreboard players get @e[type=minecraft:husk,tag=t_q,limit=1] ip.qpend',
        'execute store result score #h iptest run data get entity @e[type=minecraft:husk,tag=t_q,limit=1] Health',
        *check_score('squall: the first bolt has hit by now', '#h', 'iptest', '..95'),
        *info('squall bolts in flight', '#qn', 'iptest'),
        *info('squall banked damage', '#qp', 'iptest'),
    ], wait=24)
    t.step('squall_d', [
        'execute store result score #h iptest run data get entity @e[type=minecraft:husk,tag=t_q,limit=1] Health',
        # three 7-damage bolts inside one 10-tick hurt window still deal all 21 damage
        *check_score('squall bolts home in and every bolt counts', '#h', 'iptest', '74..76'),
        *check('squall bolts are gone after hitting', 'unless entity @e[type=minecraft:item_display,tag=ip.qb]'),
        *check('squall banked damage was all dealt', 'unless entity @e[tag=ip.qpend]'),
        'kill @e[type=minecraft:husk,tag=t_q]',
    ], wait=1)

    # ---------------------------------------------------------------- 10. conch
    t.step('conch_a', ['function ip:conch/blow_calm',
                       *check_score('calm conch sets the sea state', '#conch', 'ip.var', '1'),
                       *check_score('calm conch timer set', '#conch_t', 'ip.var', '300')], wait=1)
    t.step('conch_b', ['scoreboard players set #conch_t ip.var 1'], wait=30)
    t.step('conch_c', [*check_score('conch ends when the timer runs out', '#conch', 'ip.var', '0')], wait=1)

    # ---------------------------------------------------------------- 10b. v0.6 Tidal Wave
    tw = '@e[type=minecraft:marker,tag=ip.tidal,limit=1]'
    t.step('tw_a', [
        'kill @e[type=minecraft:marker,tag=ip.tidal]', 'kill @e[tag=ip.sc]',
        'scoreboard players set #wave ip.var 0', 'scoreboard players set #hrod ip.t 2',
        f'execute as {STAND} positioned {X + 12} {Y - 1} {Z} run function ip:tidal/start',
        *check('tidal wave: the wave marker is placed', f'if entity {tw}'),
        *check_score('tidal wave: one wave at a time', '#wave', 'ip.var', '1'),
        *check_score('tidal wave: rod tier 2 wave', tw, 'ip.tier', '2'),
    ], wait=70)
    t.step('tw_b', [
        *check_score('tidal wave: the first wave came up', tw, 'ip.tph', '1'),
        'execute store result score #twn ip.t if entity @e[tag=ip.wmob]',
        *check_score('tidal wave: wave 1 has 8 creatures (v0.7.1)', '#twn', 'ip.t', '8'),
        *check('tidal wave: wave 1 creatures are reef tier', 'if entity @e[tag=ip.wmob,tag=ip.t2]'),
        'execute as @e[tag=ip.wmob] run function ip:creature/silent_kill',
    ], wait=10)
    t.step('tw_c', [
        *check_score('tidal wave: a cleared wave starts the countdown to the next', tw, 'ip.cd1', '1..60'),
        f'scoreboard players set {tw} ip.tph 2', f'scoreboard players set {tw} ip.cd1 1',
    ], wait=5)
    t.step('tw_d', [
        *check('tidal wave: the Wave Warden rides in with wave 3', 'if entity @e[tag=ip.warden,tag=ip.c_wave_warden_2]'),
        'execute store result score #twn ip.t if entity @e[tag=ip.wmob]',
        *check_score('tidal wave: wave 3 has 12 creatures and the Warden', '#twn', 'ip.t', '13'),
        'execute as @e[tag=ip.wmob] run function ip:creature/silent_kill',
    ], wait=10)
    t.step('tw_e', [
        *check(f'tidal wave: the wave waits for its Tideborn boss', f'if entity {tw}'),
        *check_score('tidal wave: countdown to the Tideborn boss', tw, 'ip.cd1', '1..60'),
        f'scoreboard players set {tw} ip.cd1 1',
    ], wait=5)
    t.step('tw_f', [
        *check('tidal wave: a Tideborn boss of the rod tier rises', 'if entity @e[tag=ip.boss,tag=ip.tideborn,tag=ip.wboss]'),
        'execute store result score #tbh ip.t run attribute @e[tag=ip.wboss,limit=1] minecraft:max_health get',
        *check_score('tidal wave: the Tideborn boss has half again its health', '#tbh', 'ip.t', '370..'),
        'execute as @e[tag=ip.wboss] run item replace entity @s weapon.offhand with minecraft:air',
    ], wait=80)
    t.step('tw_g', [
        *check('tidal wave: beating the Tideborn boss ends the wave', f'unless entity {tw}'),
        *check_score('tidal wave: a new wave can come', '#wave', 'ip.var', '0'),
        *check('tidal wave: the Tideborn boss is gone', 'unless entity @e[tag=ip.boss]'),
    ], wait=1)
    # booster pearls: the pearl in one hand sets into the gear in the other
    def pearl(k):
        return f'execute as {STAND} run function ip:boost/use_{k}'
    t.step('pearl_a', [
        f'item replace entity {STAND} weapon.mainhand with minecraft:air',
        f'item replace entity {STAND} weapon.offhand with minecraft:diamond_sword',
        pearl('sharp'),
        *check('pearl: Sharp sets into a sword', f'if items entity {STAND} weapon.offhand *[minecraft:custom_data~{{ip:{{bp1:"sharp",bn:"1"}}}}]'),
        pearl('vital'), pearl('guard'), pearl('tide'),
        *check('pearl: three pearls fit', f'if items entity {STAND} weapon.offhand *[minecraft:custom_data~{{ip:{{bp2:"vital",bp3:"guard",bn:"3"}}}}]'),
        *check('pearl: a fourth is refused', f'unless items entity {STAND} weapon.offhand *[minecraft:custom_data~{{ip:{{bp3:"tide"}}}}]'),
        f'item replace entity {STAND} weapon.offhand with minecraft:leather_helmet',
        pearl('sharp'),
        *check('pearl: Sharp does not set into armor', f'unless items entity {STAND} weapon.offhand *[minecraft:custom_data~{{ip:{{bst:"1"}}}}]'),
        pearl('guard'),
        *check('pearl: Guard sets into armor', f'if items entity {STAND} weapon.offhand *[minecraft:custom_data~{{ip:{{bp1:"guard"}}}}]'),
        f'item replace entity {STAND} weapon.offhand with minecraft:stick',
        pearl('vital'),
        *check('pearl: non-gear is refused', f'unless items entity {STAND} weapon.offhand *[minecraft:custom_data~{{ip:{{bst:"1"}}}}]'),
        f'item replace entity {STAND} weapon.offhand with minecraft:air',
    ], wait=1)

    # ---------------------------------------------------------------- 11. Poseidon: the altar, then his fight
    AX, AY, AZ = X - 14, Y + 1, Z + 14          # the Conduit block
    pos = '@e[tag=ip.b_poseidon,limit=1]'
    t.fn('offer', [f'loot spawn {AX + 0.5} {AY + 1.5} {AZ + 0.5} loot ip:items/trident_offering',
                   'execute as @e[type=minecraft:item,tag=!t_off] if items entity @s contents *[minecraft:custom_data~{ip:{id:"trident_offering"}}] run tag @s add t_off',
                   # hold it over the Conduit (water spilling off a waterlogged Conduit would carry it away)
                   'data merge entity @e[type=minecraft:item,tag=t_off,limit=1,sort=nearest] {NoGravity:1b,Motion:[0.0d,0.0d,0.0d]}'])
    offer = f'function {TNS}:offer'
    offering = '@e[type=minecraft:item,tag=t_off]'
    pillars = [f'fill {AX + x} {AY - 1} {AZ + z} {AX + x} {AY + 1} {AZ + z} minecraft:sea_lantern'
               for x in (-2, 2) for z in (-2, 2)]
    t.step('pos_a', [
        'weather clear', 'kill @e[tag=ip.b_poseidon]', f'kill {offering}', 'scoreboard players set #altar_cd ip.var 0',
        f'fill {AX - 2} {AY - 2} {AZ - 2} {AX + 2} {AY - 2} {AZ + 2} minecraft:dark_prismarine',
        f'setblock {AX} {AY - 1} {AZ} minecraft:prismarine',
        f'setblock {AX} {AY} {AZ} minecraft:conduit[waterlogged=false]',
        *pillars[:3],                                   # one pillar short
        offer,
    ], wait=25)
    t.step('pos_b', [
        *check('poseidon: an unfinished altar does nothing', 'unless entity @e[tag=ip.b_poseidon]'),
        *check('poseidon: the offering is not used up on an unfinished altar', f'if entity {offering}'),
        pillars[3],
    ], wait=25)
    t.step('pos_c', [
        *check('poseidon: a dry Conduit does nothing', 'unless entity @e[tag=ip.b_poseidon]'),
        f'setblock {AX} {AY} {AZ} minecraft:conduit[waterlogged=true]',
        f'kill {offering}', offer,
    ], wait=25)
    t.step('pos_d', [
        *check('poseidon rises from a finished, underwater altar', 'if entity @e[tag=ip.b_poseidon]'),
        *check('poseidon: the offering is used up', f'unless entity {offering}'),
        *check('poseidon has a bar slot', f'if entity @e[tag=ip.b_poseidon,scores={{ip.bslot=1..}}]'),
        *check('poseidon has his altar point', 'if entity @e[type=minecraft:marker,tag=ip.palt]'),
        *check_score('poseidon: the altar starts resting', '#altar_cd', 'ip.var', '1..'),
        offer,
    ], wait=25)
    t.step('pos_e', [
        'execute store result score #n iptest if entity @e[tag=ip.b_poseidon]',
        *check_score('poseidon: a resting altar does not call a second one', '#n', 'iptest', '1'),
        f'kill {offering}',
    ], wait=40)
    t.step('pos_f', [
        *check('poseidon finished his intro', 'if entity @e[tag=ip.b_poseidon,tag=!ip.intro]'),
        *check('poseidon is moved by his own tick, not mob AI', f'if entity @e[tag=ip.b_poseidon,nbt={{NoAI:1b}}]'),
        f'data modify entity {pos} Health set value 630f',
        # a direct health set is not a hit: move his damage tracker too
        f'scoreboard players set {pos} ip.hp 6300',
    ], wait=3)
    t.step('pos_g', [
        *check('poseidon enters Call of the Deep at 66%', 'if entity @e[tag=ip.b_poseidon,scores={ip.phase=1}]'),
        f'execute as {pos} at @s run function ip:boss/poseidon/call_rise',
        'execute store result score #n iptest if entity @e[tag=ip.minion]',
        *check_score('poseidon: Call of the Deep raises Brinebeard\'s crew', '#n', 'iptest', '3'),
        *check('poseidon: the tide shield is up while they stand', 'if entity @e[tag=ip.b_poseidon,tag=ip.guard]'),
        'execute store result score #np iptest if entity @e[tag=ip.b_poseidon]',
        *info('poseidons alive', '#np', 'iptest'),
        f'execute store result score #h0 iptest run data get entity {pos} Health',
        f'execute store result score #hp0 iptest run scoreboard players get {pos} ip.hp',
        *info('poseidon health before the shield test', '#h0', 'iptest'),
        *info('poseidon tracked hp x10 before', '#hp0', 'iptest'),
        # the phase change makes him untouchable for 3s: skip that for the test
        f'effect clear {pos} minecraft:resistance',
        f'damage {pos} 40 minecraft:magic',
        f'execute store result score #h1 iptest run data get entity {pos} Health',
        *info('poseidon health right after 40 damage', '#h1', 'iptest'),
    ], wait=3)
    t.step('pos_h', [
        f'execute store result score #h iptest run data get entity {pos} Health',
        # 40 damage costs him half; through the shield, an eighth (5)
        *check_score('poseidon: shield and divinity leave an eighth of the damage', '#h', 'iptest', '625..627'),
        'kill @e[tag=ip.minion]',
    ], wait=22)
    t.step('pos_i', [
        *check('poseidon: the shield breaks when the last servant falls', 'unless entity @e[tag=ip.b_poseidon,tag=ip.guard]'),
        *check('poseidon: the next call raises the next crew', 'if entity @e[tag=ip.b_poseidon,scores={ip.wave=1}]'),
        f'data modify entity {pos} Health set value 300f',
        # a direct health set is not a hit: move his damage tracker too
        f'scoreboard players set {pos} ip.hp 3000',
    ], wait=3)
    t.step('pos_j', [
        *check('poseidon enters Wrath at 33%', 'if entity @e[tag=ip.b_poseidon,scores={ip.phase=2}]'),
        f'item replace entity {pos} weapon.offhand with minecraft:air',
    ], wait=80)
    t.step('pos_k', [
        *check('poseidon death flow removed him', 'unless entity @e[tag=ip.b_poseidon]'),
        *check('poseidon took his altar point with him', 'unless entity @e[type=minecraft:marker,tag=ip.palt]'),
        *check('poseidon left no servants behind', 'unless entity @e[tag=ip.minion]'),
        *check('poseidon left no parts behind', 'unless entity @e[tag=ip.boss_part]'),
        f'fill {AX - 3} {AY - 1} {AZ - 3} {AX + 3} {AY + 3} {AZ + 3} minecraft:air',
        f'fill {AX - 3} {AY - 2} {AZ - 3} {AX + 3} {AY - 2} {AZ + 3} minecraft:stone',
        'kill @e[type=minecraft:item]', 'weather clear', 'scoreboard players set #altar_cd ip.var 0',
    ], wait=1)

    # ---------------------------------------------------------------- chain the steps
    for k, (name, wait) in enumerate(t.steps):
        nxt = f'schedule function {TNS}:step_{k + 1} {max(1, wait)}t' if k + 1 < len(t.steps) else f'schedule function {TNS}:finish 5t'
        t.fn(f'step_{k}', [f'function {TNS}:{name}', nxt])
    t.fn('finish', ['kill @e[type=minecraft:armor_stand,tag=t_as]', 'kill @e[type=minecraft:marker,tag=t_mk]',
                    f'function {TNS}:report'])
    t.fn('report', ['execute store result storage iptest:r p int 1 run scoreboard players get #pass iptest',
                    'execute store result storage iptest:r f int 1 run scoreboard players get #fail iptest',
                    f'function {TNS}:report_m with storage iptest:r'])
    t.fn('report_m', ['$say [TEST] DONE $(p) $(f)'])

    # an invisible creature with nothing on its head and no display passenger would be invisible in game
    t.files[f'data/{TNS}/predicate/bare.json'] = json.dumps({'type': 'minecraft:all_of', 'terms': [
        {'type': 'minecraft:entity_properties', 'entity': 'this',
         'predicate': {'minecraft:effects': {'minecraft:invisibility': {}}}},
        {'type': 'minecraft:inverted', 'term': {'type': 'minecraft:entity_properties', 'entity': 'this',
                                                'predicate': {'minecraft:equipment': {'head': {}}}}},
        {'type': 'minecraft:inverted', 'term': {'type': 'minecraft:entity_properties', 'entity': 'this',
                                                'predicate': {'minecraft:passenger': {}}}},
    ]}, indent=1)
    t.files['pack.mcmeta'] = json.dumps({'pack': {'description': 'Item Progression test harness',
                                                  'min_format': 121, 'max_format': 121}}, indent=1)
    root = os.path.join(outdir, 'testpack')
    if os.path.exists(root):
        shutil.rmtree(root)
    for path, content in t.files.items():
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as f:
            f.write(content)
    print(f'testpack: {len(t.steps)} steps, {len(t.files)} files -> {root}')


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'out')
