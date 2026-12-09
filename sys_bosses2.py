"""v0.7: a second boss for every rod tier.

  Old Mossback (Shoreline)  - an ancient turtle with an island on its back. Shell Spin, Shell Quake,
                              Snapping Jaws; at half health Shell Fortress and hatchlings.
  The Venomfin (Reef)       - a lionfish crowned with poison spines. Needle Bloom, Venom Bloom,
                              Dart Dash; at half health Spine Storm.
  Gloomjaw (Abyss)          - an anglerfish with a hypnotic lure. Hypnotic Lure, Ambush,
                              Abyssal Pressure; at half health the lights go out.
  Thunderhide (Tempest)     - a storm manta that flies over the fight. Bombing Run, Sky Dive,
                              Static Rain; at half health Thunder Star.

Each body is a display model riding an invisible mob (the mob is the hitbox). Same rules as the other
bosses: every attack is announced and telegraphed, big attacks leave an Opening (double damage).
Registered at import (build.py imports this before sys_bosses.build), so the shared boss code in
sys_bosses (bars, phases, speech, cinematics, loot, bestiary) picks these bosses up.
"""
import sys_vfx as V
from core import js, t
from sys_base import OBJECTIVES
from sys_fx import payload, projectile, life, PROJ_PAL, PAYLOAD_PAL
from sys_creatures import BOSS_EVERYDAY, NO_DROPS, INVISIBLE, prop, _ev, _v
from sys_bosses import (BOSSES, LINES, PRESS, TIER_OF, FLOATERS, LANTERN, SPIN, announce, shout, as_minion)
from sys_creatures import summon_cmd

OBJECTIVES.update({'ip.bob': 'dummy'})

GS = 'gamemode=!spectator,gamemode=!creative'
P = f'@p[distance=..40,{GS}]'
LANTERN_H = LANTERN.replace('ip:boss_lantern', 'ip:hidden')

# ---------------------------------------------------------------- registration
BOSSES.update({
    'mossback': dict(name='Old Mossback', title='The Island That Walks', hp=320, color='green',
                     phases=['Slow and Steady', 'The Island Wakes'], phase2=50,
                     tip=('1 in 5 sea creature catches with a Driftwood Rod', 'Mossback Shell, Enchanted Raw Cod, Tangled Kelp, chests, books',
                          'Sidestep the Shell Spin: he is dizzy after it. Wait out his Shell Fortress, then strike.')),
    'venomfin': dict(name='The Venomfin', title='Crown of a Hundred Spines', hp=520, color='pink',
                     phases=['Needle Bloom', 'Red Tide'], phase2=50,
                     tip=('1 in 5 sea creature catches with a Coral Rod', 'Venom Spine, Reef Scales, Enchanted Raw Salmon, books',
                          'The glowing rays show where the spines will fly: stand between them. It is winded after a Dart Dash.')),
    'gloomjaw': dict(name='Gloomjaw', title='The Lantern in the Dark', hp=720, color='blue',
                     phases=['The Lure', 'Lights Out'], phase2=50,
                     tip=('1 in 5 sea creature catches with an Abyssal Rod', 'Gloom Lure, Siren Scales, Enchanted Ink, Glow Gland, books',
                          'Look away from the lure when it flares. Step out of the dark ring when it vanishes.')),
    'thunderhide': dict(name='Thunderhide', title='The Storm That Swims the Sky', hp=900, color='purple',
                        phases=['Overcast', 'Eye of the Storm'], phase2=50,
                        tip=('1 in 5 sea creature catches with a Stormcaller Rod', 'Manta Wing, Storm Cores, Leviathan Scale (rare), books',
                             'Use tridents while it flies. After a Sky Dive it is grounded: hit it with everything.')),
})
TIER_OF.update({'mossback': 1, 'venomfin': 2, 'gloomjaw': 3, 'thunderhide': 4})
FLOATERS.update({'venomfin', 'gloomjaw', 'thunderhide'})
V.BOSS_PAL.update({'mossback': 'moss', 'venomfin': 'venom', 'gloomjaw': 'gloom', 'thunderhide': 'manta'})

LINES.update({
    'mossback': dict(intro="Hrrm... another little fisher, tugging at an old shell.",
                     phase1="Wake, island! Wake, children of the shell!",
                     low="I have outlived kings... I will outlive you.", defeat="At last... a long... long... sleep...",
                     taunts=["Slow and steady, little one.", "My shell has turned a thousand blades.", "The tide always comes back to me."],
                     voice=('minecraft:entity.turtle.ambient_land', 0.5)),
    'venomfin': dict(intro="Touch me, and you will feel it for days.", phase1="Let the reef bloom red!",
                     low="My crown... you broke my crown of spines!", defeat="The poison... fades...",
                     taunts=["Every spine is a promise.", "Pretty, aren't I? Deadly, too.", "Your blood runs slower already."],
                     voice=('minecraft:entity.puffer_fish.blow_up', 0.6)),
    'gloomjaw': dict(intro="Follow the light, little fish...", phase1="In the dark, I am the only light!",
                     low="The light... flickers...", defeat="Dark... at last... truly dark...",
                     taunts=["Look at the light. Just once.", "Down here, nobody hears you.", "I swallow what I lure."],
                     voice=('minecraft:entity.guardian.ambient', 0.5)),
    'thunderhide': dict(intro="THE SKY BELONGS TO THE SEA NOW.", phase1="FEEL THE STORM IN MY WINGS!",
                        low="MY WINGS STILL HOLD THE THUNDER.", defeat="THE STORM... PASSES...",
                        taunts=["NOTHING ESCAPES MY SHADOW.", "LOOK UP, LITTLE ONE.", "EVERY BOLT HAS YOUR NAME."],
                        voice=('minecraft:entity.phantom.ambient', 0.5)),
})

# pressure layer: (kind, model, speed, trail, damage x10, fan interval per phase, ring from phase, crew, add cap, palette)
PRESS.update({
    'mossback': (20, 'ip:moss_stone', 0.6, 'minecraft:dust{color:[0.6,0.85,0.29],scale:1.2}', 25, (46, 34, 34), 9,
                 ['mossback_hatchling', 'mossback_hatchling'], 4, 'moss'),
    'venomfin': (21, 'ip:venom_needle', 0.7, 'minecraft:dust{color:[1.0,0.31,0.72],scale:1.1}', 30, (42, 32, 30), 1,
                 ['puffer_bomb', 'reef_stalker'], 4, 'venom'),
    'gloomjaw': (22, 'ip:gloom_orb', 0.75, 'minecraft:glow', 35, (36, 26, 26), 1, ['angler', 'deep_lurker'], 4, 'gloom'),
    'thunderhide': (23, 'ip:storm_orb', 0.85, 'minecraft:electric_spark', 40, (32, 24, 24), 1,
                    ['tempest_eel', 'thunder_squid'], 5, 'manta'),
})
for _b in ('mossback', 'venomfin', 'gloomjaw', 'thunderhide'):
    _p = PRESS[_b]
    projectile(_p[0], _p[1], _p[2], 1.0, 40, _p[3], f'ip:boss/press/hit_{_b}')
    PROJ_PAL[_p[0]] = _p[9]

# the Venomfin's own spines (rings and spirals)
projectile(24, 'ip:venom_needle', 0.5, 1.0, 50, 'minecraft:dust{color:[0.78,1.0,0.29],scale:0.9}', 'ip:boss/venomfin/spine_hit')
PROJ_PAL[24] = 'venom'
life(6, 'ip:boss/venomfin/cloud_fx')

PAYS = {30: ('mossback/quake_hit', 'moss'), 31: ('mossback/quake_ring', 'moss'), 32: ('mossback/snap_hit', 'moss'),
        33: ('venomfin/venom_pool', 'venom'), 34: ('gloomjaw/snap_hit', 'gloom'), 35: ('gloomjaw/beam', 'gloom'),
        36: ('thunderhide/lane', 'manta'), 37: ('thunderhide/crash_hit', 'manta'), 38: ('thunderhide/bolt', 'manta')}
for _pid, (_fn, _pal) in PAYS.items():
    payload(_pid, f'ip:boss/{_fn}')
    PAYLOAD_PAL[_pid] = _pal

BOSS_EVERYDAY.update({
    'mossback': [_ev([_v('emerald', (2, 5))], 1.0), _ev([_v('turtle_scute', (1, 3))], 1.0),
                 _ev([_v('moss_block', (4, 8)), _v('azalea', (1, 2)), _v('golden_apple', 1, 1)], 0.6)],
    'venomfin': [_ev([_v('lapis_lazuli', (6, 12))], 1.0), _ev([_v('prismarine_shard', (4, 8))], 1.0),
                 _ev([_v('spider_eye', (2, 4))], 0.6), _ev([_v('diamond', (1, 2))], 0.35)],
    'gloomjaw': [_ev([_v('experience_bottle', (4, 8))], 1.0), _ev([_v('glow_ink_sac', (3, 6))], 1.0),
                 _ev([_v('diamond', (1, 2))], 0.5), _ev([_v('glow_berries', (4, 8))], 0.5)],
    'thunderhide': [_ev([_v('diamond', (2, 4))], 1.0), _ev([_v('experience_bottle', (6, 10))], 1.0),
                    _ev([_v('phantom_membrane', (2, 4))], 1.0), _ev([_v('heart_of_the_sea')], 0.4),
                    _ev([_v('enchanted_golden_apple')], 0.05)],
})

# body models: (model, display scale, translation y). The models face -z, so a fixed display turns them around.
# Zombie riders sit at 2.0125 x scale, the ghast's at 4.0625.
BODY = {'mossback': ('mossback_body', 2.4, -2.825), 'venomfin': ('venomfin_body', 2.6, -2.32),
        'gloomjaw': ('gloomjaw_body', 3.0, -1.87), 'thunderhide': ('thunderhide_body', 3.6, -2.06)}
HURT = {'mossback': ('minecraft:entity.turtle.hurt', 0.5), 'venomfin': ('minecraft:entity.puffer_fish.sting', 0.7),
        'gloomjaw': ('minecraft:entity.guardian.hurt', 0.5), 'thunderhide': ('minecraft:entity.phantom.hurt', 0.5)}


def rider(bid):
    # no turn: a rider's -z front already faces the way its hitbox looks (screenshots, v0.7.0)
    model, s, ty = BODY[bid]
    return ('summon minecraft:item_display ~ ~ ~ {Tags:["ip.boss_part","ip.part","ip.bnew"],item_display:"fixed",'
            'teleport_duration:2,brightness:{sky:15,block:12},view_range:4.0f,'
            'item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:%s"}},'
            'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],'
            'translation:[0f,%sf,0f],scale:[%sf,%sf,%sf]}}' % (model, ty, s, s, s))


def model(name):
    return f'execute on passengers run data modify entity @s item.components."minecraft:item_model" set value "ip:{name}"'


def scale_to(bid, k, ticks):
    s = round(BODY[bid][1] * k, 3)
    return (f'execute on passengers run data merge entity @s {{start_interpolation:0,interpolation_duration:{ticks},'
            f'transformation:{{scale:[{s}f,{s}f,{s}f]}}}}')


def zombie_summon(bid, hp, attrs, y=0, extra='', tags=()):
    tg = ''.join(f',"{x}"' for x in tags)
    return (f'summon minecraft:zombie ~ ~{y} ~ {{Tags:["ip.sea","ip.boss","ip.b_{bid}","ip.new"{tg}],'
            f'CustomName:{{text:"{BOSSES[bid]["name"]}",color:"red",bold:true}},CustomNameVisible:1b,PersistenceRequired:1b,'
            f'Silent:1b,CanPickUpLoot:0b,CanBreakDoors:0b,Health:{hp}.0f,{attrs},'
            f'equipment:{{head:{prop("hidden")},offhand:{LANTERN_H}}},{NO_DROPS},{INVISIBLE}{extra}'
            f'DeathLootTable:"minecraft:empty"}}')


def attrs(hp, dmg, scale, speed=None, armor=8.0):
    a = [('max_health', hp), ('attack_damage', dmg), ('scale', scale), ('knockback_resistance', 1.0), ('armor', armor),
         ('follow_range', 40.0), ('spawn_reinforcements', 0.0), ('step_height', 1.0)]
    if speed:
        a.append(('movement_speed', speed))
    return 'attributes:[' + ','.join('{id:"minecraft:%s",base:%sd}' % (k, float(v)) for k, v in a) + ']'


# v0.8.5: extra hitboxes for bodies much bigger than the invisible mob that carries them (the whale is ~10
# blocks long on a 2-block-wide hitbox). Interaction boxes placed along the body, relative to the body model
# (the display riding the mob): (forward, side, up, width, height). They forward hits to the boss like the
# Leviathan's segments: melee (body_hit), lashes, thrown tridents, bolts and the Lord of the Sea's blink.
PARTS = {
    # v0.8.5 sweep: the tier 1-4 bodies are 4-11 blocks across on hitboxes 1-4 blocks wide
    'mossback': [(1.4, 0, -4.0, 4.0, 3.7), (-1.3, 0, -4.0, 3.4, 3.7)],
    'venomfin': [(0.65, 0, -3.7, 4.4, 4.1)],
    'gloomjaw': [(1.9, 0, -3.6, 3.6, 4.4), (-0.8, 0, -3.6, 3.0, 4.4)],
    'thunderhide': [(3.0, 0, -3.0, 2.8, 2.0), (-3.6, 0, -3.0, 3.6, 2.0), (0, 3.7, -3.0, 3.4, 2.0), (0, -3.7, -3.0, 3.4, 2.0)],
}


def part_summons(bid):
    out = []
    for k, (fwd, side, up, w, h) in enumerate(PARTS.get(bid, ())):
        out += [f'summon minecraft:interaction ~ ~ ~ {{width:{w}f,height:{h}f,response:1b,'
                f'Tags:["ip.lhit","ip.bpart","ip.bpart_{bid}","ip.bpk{k}","ip.bpnew"]}}',
                'scoreboard players operation @e[type=minecraft:interaction,tag=ip.bpnew] ip.owner = @s ip.uid',
                'tag @e[type=minecraft:interaction,tag=ip.bpnew] remove ip.bpnew']
    return out


def part_ticks(bid):
    if bid not in PARTS:
        return []
    out = ['scoreboard players operation #bo ip.t = @s ip.uid']
    for k, (fwd, side, up, w, h) in enumerate(PARTS[bid]):
        out.append(f'execute on passengers if entity @s[type=minecraft:item_display,tag=ip.boss_part] at @s rotated ~ 0 '
                   f'positioned ^{side} ^ ^{fwd} positioned ~ ~{up} ~ as @e[type=minecraft:interaction,tag=ip.bpk{k},tag=ip.bpart_{bid},distance=..16] '
                   f'if score @s ip.owner = #bo ip.t run tp @s ~ ~ ~')
    return out


def spawn_fns(dp, bid, summon):
    dp.fn(f'boss/{bid}/spawn', [summon, 'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
                                f'execute as @e[tag=ip.b_{bid},tag=ip.intro,sort=nearest,limit=1] at @s run function ip:boss/{bid}/dress'])
    dp.fn(f'boss/{bid}/dress', [rider(bid), 'ride @e[type=minecraft:item_display,tag=ip.bnew,limit=1] mount @s',
                                'tag @e[type=minecraft:item_display,tag=ip.bnew] remove ip.bnew',
                                'scoreboard players set @s ip.anim 0', 'scoreboard players set @s ip.bob 0'] + part_summons(bid))


def common_tick(bid, bob=0.0):
    """Turn the body with the hitbox, a hurt sound, and a slow bob for swimmers and fliers."""
    snd, pitch = HURT[bid]
    # copy the yaw: in 26.3 a relative "rotate @s ~" is relative to the passenger itself, so it never turned
    out = ['data modify storage ip:tmp yaw set from entity @s Rotation[0]',
           'execute on passengers run data modify entity @s Rotation[0] set from storage ip:tmp yaw',
           f'execute if entity @s[nbt={{HurtTime:10s}}] run playsound {snd} hostile @a[distance=..40] ~ ~ ~ 1.4 {pitch}'] + part_ticks(bid)
    if bob:
        ty = BODY[bid][2]
        out += ['scoreboard players add @s ip.bob 1',
                f'execute if score @s ip.bob matches 1 on passengers run data merge entity @s {{start_interpolation:0,interpolation_duration:24,transformation:{{translation:[0f,{round(ty + bob, 3)}f,0f]}}}}',
                f'execute if score @s ip.bob matches 25 on passengers run data merge entity @s {{start_interpolation:0,interpolation_duration:24,transformation:{{translation:[0f,{round(ty - bob, 3)}f,0f]}}}}',
                'execute if score @s ip.bob matches 48.. run scoreboard players set @s ip.bob 0']
    return out


def base_fns(dp, bid, attacks, table0, table1, cds, move=(), pre=(), force=None, end_extra=(), rng=28):
    B = f'ip:boss/{bid}'
    dp.fn(f'boss/{bid}/tick', list(pre) + [
        f'execute if score @s ip.cd2 matches 1.. run return run function {B}/attack'] + list(move) + [
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        f'execute unless entity @a[distance=..{rng},{GS}] run return run scoreboard players set @s ip.cd1 20',
        f'function {B}/pick'])
    pick = ['scoreboard players set @s ip.cd3 0', 'scoreboard players set #force ip.t 0',
            'execute if entity @s[tag=ip.force3] run scoreboard players set #force ip.t 1', 'tag @s remove ip.force3']
    if force:
        pick.append(f'execute if score #force ip.t matches 1 run return run scoreboard players set @s ip.cd2 {force}')
    pick.append('execute store result score #r ip.t run random value 0..99')
    for ph, table in (('0', table0), ('1..', table1)):
        lo = 0
        for n, pct in table:
            pick.append(f'execute if score @s ip.phase matches {ph} if score #r ip.t matches {lo}..{lo + pct - 1} '
                        f'run return run scoreboard players set @s ip.cd2 {n}')
            lo += pct
    pick.append(f'scoreboard players set @s ip.cd2 {table0[0][0]}')
    dp.fn(f'boss/{bid}/pick', pick)
    dp.fn(f'boss/{bid}/attack', ['scoreboard players add @s ip.cd3 1'] +
          [f'execute if score @s ip.cd2 matches {i} run return run function {B}/{a}' for i, a in enumerate(attacks, 1)] +
          [f'function {B}/attack_end'])
    dp.fn(f'boss/{bid}/attack_end', ['scoreboard players set @s ip.cd2 0', 'scoreboard players set @s ip.cd3 0',
                                     'tag @s remove ip.open', f'scoreboard players set @s ip.cd1 {cds[0]}',
                                     f'execute if score @s ip.phase matches 1.. run scoreboard players set @s ip.cd1 {cds[1]}',
                                     'tag @a[tag=ip.spun] remove ip.spun'] + list(end_extra))


def phase2_fn(dp, bid, quote, color, sound):
    dp.fn(f'boss/{bid}/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout([t(BOSSES[bid]['name'] + ': ', 'red', bold=True), t(f'"{quote}"', color)]) + [
        f'playsound {sound} hostile @a[distance=..64] ~ ~ ~ 1.5 0.7',
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 10',
        'tag @s add ip.force3',
    ])


def opening(bid, what, secs):
    return ['tag @s add ip.open'] + shout([t(f'{BOSSES[bid]["name"]} {what} ', 'gold', bold=True),
                                          t(f'Double damage for {secs} seconds.', 'yellow')])


def aim_nearest():
    return [f'rotate @s facing entity {P} feet', 'data modify entity @s Rotation[1] set value 0.0f']


def hover_fns(dp, bid, lo, hi, near, far, speed):
    dp.fn(f'boss/{bid}/hover', [
        f'execute unless block ~ ~-{lo} ~ #ip:hover_air run return run tp @s ~ ~0.06 ~',
        f'execute if block ~ ~-{hi} ~ #ip:hover_air run tp @s ~ ~-0.05 ~',
    ])
    dp.fn(f'boss/{bid}/drift', [
        f'execute unless entity {P} run return 0',
        f'execute facing entity {P} feet run rotate @s ~ 0',
        f'execute if entity @p[distance=..{far},{GS}] unless entity @p[distance=..{near},{GS}] run return 0',
        f'execute if entity @p[distance=..{near},{GS}] rotated as @s positioned ^ ^ ^-{round(speed * 0.7, 3)} if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run return run tp @s ~ ~ ~',
        f'execute rotated as @s positioned ^ ^ ^{speed} if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run tp @s ~ ~ ~',
    ])


def spin_steps(every=2):
    """Turn the body a quarter turn every few ticks (cd3 parity), interpolated."""
    out = ['scoreboard players operation #q ip.t = @s ip.cd3', f'scoreboard players operation #q ip.t %= #{every} ip.var',
           'execute unless score #q ip.t matches 0 run return 0',
           'scoreboard players add @s ip.anim 1', 'execute if score @s ip.anim matches 4.. run scoreboard players set @s ip.anim 0']
    for i, q in enumerate(SPIN):
        out.append(f'execute if score @s ip.anim matches {i} on passengers run data merge entity @s '
                   f'{{start_interpolation:0,interpolation_duration:{every},transformation:{{left_rotation:{q}}}}}')
    return out


UNSPIN = ('execute on passengers run data merge entity @s {start_interpolation:0,interpolation_duration:4,'
          'transformation:{left_rotation:[0f,0f,0f,1f]}}')


def build(dp):
    mossback(dp)
    venomfin(dp)
    gloomjaw(dp)
    thunderhide(dp)


# ====================================================================== Old Mossback (Shoreline)
def mossback(dp):
    bid, B = 'mossback', 'ip:boss/mossback'
    spawn_fns(dp, bid, zombie_summon(bid, 320, attrs(320, 8, 2.0, speed=0.2, armor=12)))
    base_fns(dp, bid, ['spin', 'quake', 'snap', 'fortress'], [(1, 35), (2, 35), (3, 30)],
             [(1, 30), (2, 25), (3, 25), (4, 20)], (70, 50), force=4,
             pre=common_tick(bid) + ['function ip:boss/swim'],
             end_extra=['data modify entity @s NoAI set value 0b', model('mossback_body'), UNSPIN])
    dp.fn(f'boss/{bid}/withdraw', [model('mossback_shell'),
                                   'playsound minecraft:entity.turtle.egg_crack hostile @a[distance=..40] ~ ~ ~ 1.2 0.5',
                                   'playsound minecraft:block.piston.contract hostile @a[distance=..40] ~ ~ ~ 1 0.5'])
    dp.fn(f'boss/{bid}/emerge', [model('mossback_body'), UNSPIN,
                                 'playsound minecraft:block.piston.extend hostile @a[distance=..40] ~ ~ ~ 1 0.5'])
    # ---- Shell Spin: he hides, aims a wide lane at you, and spins down it. Dizzy after.
    dp.fn(f'boss/{bid}/spin', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/spin_first',
        f'execute if score @s ip.cd3 matches 2..20 run function {B}/spin_wind',
        f'execute if score @s ip.cd3 matches 21..44 run function {B}/spin_move',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 45 run function {B}/dizzy',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 45 run function {B}/spin_aim',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 46..57 run function {B}/spin_wind',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 58..81 run function {B}/spin_move',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 82 run function {B}/dizzy',
        'execute if entity @s[tag=ip.open] run particle minecraft:crit ~ ~4.2 ~ 0.7 0.15 0.7 0.1 2 force @a[distance=..48]',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 95.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 132.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/spin_first', announce('Old Mossback', 'Shell Spin!', 'green') + [f'function {B}/spin_aim'])
    dp.fn(f'boss/{bid}/spin_aim', ['data modify entity @s NoAI set value 1b', f'function {B}/withdraw'] + aim_nearest() + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'tag @a[tag=ip.spun] remove ip.spun',
        'execute rotated as @s positioned ~ ~0.05 ~ run function ip:fx/line {w:3.4,l:20.0,h:10.0,l100:2000,d:20,p:0}',
        'playsound minecraft:block.grindstone.use hostile @a[distance=..40] ~ ~ ~ 1 0.5',
    ])
    dp.fn(f'boss/{bid}/spin_wind', spin_steps(3) + [
        'particle minecraft:spore_blossom_air ~ ~1 ~ 1.2 0.6 1.2 0 4 force @a[distance=..48]'])
    dp.fn(f'boss/{bid}/spin_move', spin_steps(2) + [
        'execute rotated as @s positioned ^ ^ ^0.85 if block ~ ~0.5 ~ #ip:passable if block ~ ~1.5 ~ #ip:passable run tp @s ~ ~ ~',
        'execute rotated as @s positioned ^ ^ ^0.85 unless block ~ ~0.5 ~ #ip:passable if block ~ ~1.5 ~ #ip:passable if block ~ ~2.5 ~ #ip:passable run tp @s ~ ~1 ~',
        'execute at @s if block ~ ~-0.2 ~ #ip:hover_air run tp @s ~ ~-0.5 ~',
        f'execute at @s as @a[distance=..2.8,tag=!ip.spun,{GS}] run function {B}/spin_hit',
        'particle minecraft:composter ~ ~0.4 ~ 1.2 0.2 1.2 0 6 force @a[distance=..48]',
        'particle minecraft:cloud ~ ~0.2 ~ 0.8 0.1 0.8 0.02 2 force @a[distance=..48]',
        'execute if score #q ip.t matches 0 run playsound minecraft:block.grindstone.use hostile @a[distance=..40] ~ ~ ~ 0.5 0.7',
    ] + V.glow('moss', 76, 'main', 0.5, orient=True))
    dp.fn(f'boss/{bid}/spin_hit', ['tag @s add ip.spun', 'scoreboard players set #base ip.t 90', 'function ip:util/sea_hit',
                                   'function ip:util/knock_up',
                                   'playsound minecraft:entity.player.attack.knockback hostile @a ~ ~ ~ 1 0.6'])
    dp.fn(f'boss/{bid}/dizzy', [f'function {B}/emerge', 'tag @a[tag=ip.spun] remove ip.spun',
                                'playsound minecraft:entity.turtle.hurt hostile @a[distance=..40] ~ ~ ~ 1.5 0.4']
          + opening(bid, 'is dizzy!', '2.5'))
    # ---- Shell Quake: a ring around him and a circle under everyone, then the ground heaves
    dp.fn(f'boss/{bid}/quake', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/quake_start',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 14 run function {B}/quake_more',
        'execute if score @s ip.cd3 matches 2..27 run particle minecraft:falling_spore_blossom ~ ~3 ~ 2 0.5 2 0 3 force @a[distance=..48]',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 42.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 52.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/quake_start', announce('Old Mossback', 'Shell Quake!', 'green') + [
        'data modify entity @s NoAI set value 1b',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:fx/circle {s:10.0,s100:1000,d:28,p:31}',
        f'execute as @a[distance=..24,{GS}] at @s run function ip:fx/circle {{s:5.0,s100:500,d:28,p:30}}',
        'function ip:vfx/charge/moss',
        'playsound minecraft:entity.ravager.roar hostile @a[distance=..48] ~ ~ ~ 1.2 0.6',
    ])
    dp.fn(f'boss/{bid}/quake_more', ['scoreboard players operation #u ip.t = @s ip.uid',
                                     f'execute as @a[distance=..24,{GS}] at @s run function ip:fx/circle {{s:5.0,s100:500,d:24,p:30}}',
                                     'playsound minecraft:block.rooted_dirt.break hostile @a[distance=..40] ~ ~ ~ 1.5 0.5'])
    dp.fn(f'boss/{bid}/quake_hit', [
        'scoreboard players set #base ip.t 80', 'function ip:util/hit_radius {r:2.5}',
        f'execute as @a[distance=..2.5,{GS}] run function ip:util/knock_up',
        'particle minecraft:spore_blossom_air ~ ~0.3 ~ 1.2 0.2 1.2 0 30 force @a[distance=..48]',
        'particle minecraft:cloud ~ ~0.2 ~ 1 0.1 1 0.08 14 force @a[distance=..48]',
        'playsound minecraft:block.rooted_dirt.break hostile @a ~ ~ ~ 1.5 0.5',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.6 0.7',
    ])
    dp.fn(f'boss/{bid}/quake_ring', [
        'scoreboard players set #base ip.t 70', 'function ip:util/hit_radius {r:5.0}',
        f'execute as @a[distance=..5,{GS}] run function ip:util/knock_up',
        'function ip:vfx/shock/moss', 'playsound minecraft:entity.ravager.stunned hostile @a ~ ~ ~ 1.2 0.5',
    ])
    # ---- Snapping Jaws: a circle in front of him, then the bite (three in a row in phase 2)
    dp.fn(f'boss/{bid}/snap', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/snap_first',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 22 run function {B}/snap_aim',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 43 run function {B}/snap_aim',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 30.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 66.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/snap_first', announce('Old Mossback', 'Snapping Jaws!', 'green') + [f'function {B}/snap_aim'])
    dp.fn(f'boss/{bid}/snap_aim', ['data modify entity @s NoAI set value 1b'] + aim_nearest() + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute rotated as @s positioned ^ ^ ^3.4 run function ip:fx/circle {s:5.0,s100:500,d:16,p:32}',
        'playsound minecraft:entity.turtle.ambient_land hostile @a[distance=..40] ~ ~ ~ 1.5 0.4',
    ])
    dp.fn(f'boss/{bid}/snap_hit', [
        'scoreboard players set #base ip.t 120', 'function ip:util/hit_radius {r:2.6}',
        f'effect give @a[distance=..2.6,{GS}] minecraft:slowness 2 1',
        'particle minecraft:sweep_attack ~ ~1 ~ 0.6 0.3 0.6 0 4 force @a[distance=..48]',
        'playsound minecraft:entity.evoker_fangs.attack hostile @a ~ ~ ~ 1.2 0.6',
        'playsound minecraft:block.stone.break hostile @a ~ ~ ~ 1 0.6',
    ])
    # ---- Shell Fortress (phase 2): he hides, hatchlings pour out, the shell pulses. Then he is exposed.
    dirs = [0, 120, 240]
    dp.fn(f'boss/{bid}/fortress', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/fortress_start',
        f'execute if score @s ip.cd3 matches 22 run function {B}/fortress_spawn',
        f'execute if score @s ip.cd3 matches 10 run function {B}/fortress_pulse',
        f'execute if score @s ip.cd3 matches 40 run function {B}/fortress_pulse',
        f'execute if score @s ip.cd3 matches 70 run function {B}/fortress_pulse',
        'execute if score @s ip.cd3 matches 2..99 run particle minecraft:composter ~ ~2 ~ 1.4 0.8 1.4 0 3 force @a[distance=..48]',
        f'execute if score @s ip.cd3 matches 100 run function {B}/fortress_open',
        f'execute if score @s ip.cd3 matches 150.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/fortress_start', announce('Old Mossback', 'Shell Fortress!', 'green') + [
        'data modify entity @s NoAI set value 1b', f'function {B}/withdraw',
        'effect give @s minecraft:resistance 5 4 true',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'playsound minecraft:block.beacon.activate hostile @a[distance=..40] ~ ~ ~ 1 0.6',
    ] + [f'execute rotated {d} 0 positioned ^ ^ ^3.5 run function ip:fx/circle {{s:1.8,s100:180,d:20,p:0}}' for d in dirs])
    dp.fn(f'boss/{bid}/fortress_spawn', [
        'scoreboard players operation #u ip.t = @s ip.uid', 'scoreboard players operation #me ip.t = @s ip.owner',
        'scoreboard players set #n ip.t 0',
        'execute as @e[tag=ip.c_mossback_hatchling,distance=..48] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
        'execute if score #n ip.t matches 4.. run return 0',
    ] + [f'execute rotated {d} 0 positioned ^ ^ ^3.5 run function {B}/hatchling' for d in dirs] + [
        'playsound minecraft:entity.turtle.egg_hatch hostile @a[distance=..40] ~ ~ ~ 1.5 0.8'])
    dp.fn(f'boss/{bid}/hatchling', [
        'execute if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run ' + as_minion(summon_cmd('mossback_hatchling')),
        'execute as @e[tag=ip.new] run function ip:creature/setup',
        'scoreboard players operation @e[tag=ip.just] ip.owner = #u ip.t',
        'tag @e[tag=ip.just] remove ip.just',
        'particle minecraft:composter ~ ~0.5 ~ 0.3 0.3 0.3 0 12 force @a[distance=..48]',
    ])
    dp.fn(f'boss/{bid}/fortress_pulse', ['scoreboard players operation #u ip.t = @s ip.uid',
                                         'function ip:fx/circle {s:9.0,s100:900,d:20,p:31}'])
    dp.fn(f'boss/{bid}/fortress_open', [f'function {B}/emerge', 'effect clear @s minecraft:resistance',
                                        'function ip:vfx/burst/moss'] + opening(bid, 'is out of his shell!', '2.5'))
    phase2_fn(dp, bid, 'Wake, island!', 'green', 'minecraft:entity.ravager.roar')


# ====================================================================== The Venomfin (Reef)
VOLLEYS = {0: [18, 34, 50], 1: [18, 32, 46, 60]}
RING_N = {0: 10, 1: 14}


def venomfin(dp):
    bid, B = 'venomfin', 'ip:boss/venomfin'
    spawn_fns(dp, bid, zombie_summon(bid, 520, attrs(520, 6, 1.6), y=1, extra='NoGravity:1b,'))
    hover_fns(dp, bid, 0.4, 1.2, 5, 9, 0.15)
    base_fns(dp, bid, ['bloom', 'venom', 'dash', 'storm'], [(1, 40), (2, 30), (3, 30)],
             [(1, 30), (2, 20), (3, 25), (4, 25)], (60, 42), force=4,
             pre=common_tick(bid, bob=0.12) + [f'function {B}/hover'], move=[f'function {B}/drift'],
             end_extra=[scale_to(bid, 1.0, 6)])
    # ---- Needle Bloom: glowing rays show where each ring of spines will fly, then it fires
    body = [f'execute if score @s ip.cd3 matches 1 run function {B}/bloom_start']
    for ph, vs in VOLLEYS.items():
        sel = '0' if ph == 0 else '1..'
        for i, v in enumerate(vs):
            body += [f'execute if score @s ip.phase matches {sel} if score @s ip.cd3 matches {v - 12} run function {B}/bloom_tele_{RING_N[ph]}_{i % 2}',
                     f'execute if score @s ip.phase matches {sel} if score @s ip.cd3 matches {v} run function {B}/bloom_fire_{RING_N[ph]}_{i % 2}']
    body += [f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 64.. run function {B}/attack_end',
             f'execute if score @s ip.cd3 matches 74.. run function {B}/attack_end']
    dp.fn(f'boss/{bid}/bloom', body)
    dp.fn(f'boss/{bid}/bloom_start', announce('The Venomfin', 'Needle Bloom!', 'light_purple') + [
        scale_to(bid, 1.2, 10), 'playsound minecraft:entity.puffer_fish.blow_up hostile @a[distance=..40] ~ ~ ~ 1.5 0.6'])
    for n in RING_N.values():
        for j in (0, 1):
            ph = round(j * 180.0 / n, 1)
            dp.fn(f'boss/{bid}/bloom_tele_{n}_{j}', V.radial('venom', 70, n, 0, 'main', 0.9, phase=ph) + [
                'playsound minecraft:block.note_block.chime hostile @a[distance=..40] ~ ~ ~ 1 1.6'])
            dp.fn(f'boss/{bid}/bloom_fire_{n}_{j}', ['scoreboard players operation #u ip.t = @s ip.uid'] +
                  [f'execute rotated {round(ph + 360.0 * i / n, 1)} 0 positioned ~ ~0.9 ~ run function ip:fx/proj_spawn_24' for i in range(n)] +
                  ['playsound minecraft:entity.puffer_fish.sting hostile @a[distance=..40] ~ ~ ~ 1.5 0.8',
                   'playsound minecraft:item.trident.throw hostile @a[distance=..40] ~ ~ ~ 1 1.4'])
    dp.fn(f'boss/{bid}/spine_hit', [
        f'execute positioned ~-0.6 ~-0.9 ~-0.6 as @a[dx=0.2,dy=0.8,dz=0.2,{GS}] run function {B}/spine_player',
        'particle minecraft:dust{color:[1.0,0.31,0.72],scale:1.2} ~ ~ ~ 0.2 0.2 0.2 0 6 force @a[distance=..48]',
    ])
    dp.fn(f'boss/{bid}/spine_player', ['scoreboard players set #base ip.t 60', 'function ip:util/sea_hit',
                                       'effect give @s minecraft:poison 3 1'])
    # ---- Venom Bloom: a circle under everyone, then a poison cloud that lingers
    dp.fn(f'boss/{bid}/venom', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/venom_start',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 14 run function {B}/venom_more',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 34.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 44.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/venom_start', announce('The Venomfin', 'Venom Bloom!', 'light_purple') + [f'function {B}/venom_more'])
    dp.fn(f'boss/{bid}/venom_more', ['scoreboard players operation #u ip.t = @s ip.uid',
                                     f'execute as @a[distance=..24,{GS}] at @s run function ip:fx/circle {{s:4.4,s100:440,d:26,p:33}}',
                                     'playsound minecraft:entity.puffer_fish.blow_out hostile @a[distance=..40] ~ ~ ~ 1.5 0.6'])
    dp.fn(f'boss/{bid}/venom_pool', [
        'scoreboard players set #base ip.t 50', 'function ip:util/hit_radius {r:2.2}',
        f'effect give @a[distance=..2.2,{GS}] minecraft:poison 3 1',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.fx","ip.fx_life","ip.new"]}',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.new] ip.k 6',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.new] ip.age 0',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.new] ip.owner = #u ip.t',
        'tag @e[type=minecraft:marker,tag=ip.new] remove ip.new',
        'playsound minecraft:block.bubble_column.whirlpool_inside hostile @a ~ ~ ~ 1 1.4',
    ] + V.glow('venom', 2, 'deep', 0.15))
    dp.fn(f'boss/{bid}/cloud_fx', [
        'particle minecraft:dust{color:[1.0,0.31,0.72],scale:1.6} ~ ~0.4 ~ 1.1 0.3 1.1 0 4 force @a[distance=..48]',
        'particle minecraft:dust{color:[0.78,1.0,0.29],scale:1.0} ~ ~0.6 ~ 0.9 0.4 0.9 0 2 force @a[distance=..48]',
        f'execute if score #t10 ip.var matches 0 as @a[distance=..2.2,{GS}] run function {B}/cloud_player',
        'execute if score @s ip.age matches 20 run ' + V.glow('venom', 1, 'main', 0.2)[0],
        'execute if score @s ip.age matches 80.. run kill @s',
    ])
    dp.fn(f'boss/{bid}/cloud_player', ['scoreboard players set #base ip.t 25', 'function ip:util/sea_hit',
                                       'effect give @s minecraft:poison 2 0'])
    # ---- Dart Dash: a lane, a dash down it, a ring of spines at the end. Winded after.
    dp.fn(f'boss/{bid}/dash', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/dash_first',
        f'execute if score @s ip.cd3 matches 19..30 run function {B}/dash_move',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 31 run function {B}/dash_burst',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 31 run function {B}/dash_aim',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 46..57 run function {B}/dash_move',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 58 run function {B}/dash_burst',
        'execute if entity @s[tag=ip.open] run particle minecraft:crit ~ ~2.2 ~ 0.6 0.2 0.6 0.1 2 force @a[distance=..48]',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 80.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 105.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/dash_first', announce('The Venomfin', 'Dart Dash!', 'light_purple') + [f'function {B}/dash_aim'])
    dp.fn(f'boss/{bid}/dash_aim', aim_nearest() + [
        'scoreboard players operation #u ip.t = @s ip.uid', 'tag @a[tag=ip.spun] remove ip.spun', scale_to(bid, 1.15, 8),
        'execute rotated as @s positioned ~ ~-0.4 ~ run function ip:fx/line {w:2.6,l:17.0,h:8.5,l100:1700,d:14,p:0}',
        'playsound minecraft:entity.puffer_fish.blow_up hostile @a[distance=..40] ~ ~ ~ 1.2 1.2',
    ])
    dp.fn(f'boss/{bid}/dash_move', [
        'execute rotated as @s positioned ^ ^ ^1.4 if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run tp @s ~ ~ ~',
        f'execute at @s as @a[distance=..2.4,tag=!ip.spun,{GS}] run function {B}/dash_hit',
        'particle minecraft:bubble ~ ~0.8 ~ 0.4 0.3 0.4 0.05 6 force @a[distance=..48]',
    ] + V.glow('venom', 76, 'main', 0.8, orient=True))
    dp.fn(f'boss/{bid}/dash_hit', ['tag @s add ip.spun', 'scoreboard players set #base ip.t 100', 'function ip:util/sea_hit',
                                   'effect give @s minecraft:poison 3 1',
                                   'playsound minecraft:entity.puffer_fish.sting hostile @a ~ ~ ~ 1.2 0.6'])
    dp.fn(f'boss/{bid}/dash_burst', ['scoreboard players operation #u ip.t = @s ip.uid', 'tag @a[tag=ip.spun] remove ip.spun'] +
          [f'execute rotated {a} 0 positioned ~ ~0.9 ~ run function ip:fx/proj_spawn_24' for a in range(0, 360, 30)] +
          ['function ip:vfx/shock/venom', scale_to(bid, 0.9, 10),
           'playsound minecraft:entity.puffer_fish.blow_out hostile @a[distance=..40] ~ ~ ~ 1.5 0.5'] +
          opening(bid, 'is winded!', '2.5'))
    # ---- Spine Storm (phase 2): a three-armed spiral of spines for three seconds. Out of spines after.
    dp.fn(f'boss/{bid}/storm', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/storm_start',
        f'execute if score @s ip.cd3 matches 20..80 run function {B}/storm_fire',
        f'execute if score @s ip.cd3 matches 81 run function {B}/storm_tired',
        f'execute if score @s ip.cd3 matches 125.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/storm_start', announce('The Venomfin', 'Spine Storm!', 'light_purple') + [
        scale_to(bid, 1.25, 16), 'function ip:vfx/charge/venom',
        'playsound minecraft:block.beacon.activate hostile @a[distance=..40] ~ ~ ~ 1 1.4'])
    fire = ['scoreboard players operation #u ip.t = @s ip.uid']
    for T in range(20, 81, 3):
        for k in range(3):
            fire.append(f'execute if score @s ip.cd3 matches {T} rotated {((T - 20) * 7 + k * 120) % 360} 0 positioned ~ ~0.9 ~ run function ip:fx/proj_spawn_24')
    fire.append('execute if score @s ip.cd3 matches 20..80 if score #t5 ip.var matches 0 run playsound minecraft:entity.puffer_fish.sting hostile @a[distance=..40] ~ ~ ~ 0.8 1.4')
    dp.fn(f'boss/{bid}/storm_fire', fire)
    dp.fn(f'boss/{bid}/storm_tired', [scale_to(bid, 0.9, 12)] + opening(bid, 'is out of spines!', '2'))
    phase2_fn(dp, bid, 'Let the reef bloom red!', 'light_purple', 'minecraft:entity.puffer_fish.blow_up')


# ====================================================================== Gloomjaw (Abyss)
LURE = '^ ^3.4 ^3.3'          # where the lure hangs, from its feet


def gloomjaw(dp):
    bid, B = 'gloomjaw', 'ip:boss/gloomjaw'
    spawn_fns(dp, bid, zombie_summon(bid, 720, attrs(720, 7, 1.8, armor=10), y=1, extra='NoGravity:1b,', tags=['ip.singer']))
    hover_fns(dp, bid, 1.4, 2.4, 6, 10, 0.13)
    base_fns(dp, bid, ['lure', 'ambush', 'pressure'], [(1, 35), (2, 35), (3, 30)], [(1, 35), (2, 35), (3, 30)],
             (60, 40), pre=common_tick(bid, bob=0.15) + [f'function {B}/hover', f'function {B}/lights'],
             move=[f'function {B}/drift'],
             end_extra=[model('gloomjaw_body'), 'data modify entity @s Invulnerable set value 0b', 'tag @a[tag=ip.gjtgt] remove ip.gjtgt'])
    dp.fn(f'boss/{bid}/lure_glow', V.glow('gloom', 71, 'acc', at=LURE, prefix='execute rotated as @s run ') +
          [f'execute rotated as @s positioned {LURE} run particle minecraft:glow ~ ~ ~ 0.15 0.15 0.15 0 1 force @a[distance=..48]'])
    # phase 2 "Lights Out": every 10 seconds the dark closes in
    dp.fn(f'boss/{bid}/lights', [
        f'execute if score #t5 ip.var matches 0 run function {B}/lure_glow',
        'execute if score @s ip.phase matches 0 run return 0',
        'scoreboard players operation #q ip.t = @s ip.age', 'scoreboard players operation #q ip.t %= #200 ip.var',
        'execute unless score #q ip.t matches 0 run return 0',
        f'effect give @a[distance=..32,tag=!ip.dark_immune,{GS}] minecraft:darkness 4 0 true',
        f'title @a[distance=..32] actionbar {js([t("☾ ", "dark_aqua"), t("The lights go out...", "aqua", italic=True)])}',
        'playsound minecraft:entity.warden.heartbeat hostile @a[distance=..40] ~ ~ ~ 1.5 0.6',
    ])
    # ---- Hypnotic Lure: the lure flares. Anyone still looking at it when it flashes is dragged in.
    dp.fn(f'boss/{bid}/lure', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/lure_start',
        f'execute if score @s ip.cd3 matches 2..40 run function {B}/lure_fx',
        f'execute if score @s ip.cd3 matches 41 run function {B}/lure_flash',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 42 run function {B}/dim',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 50 run function {B}/lure_warn',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 51..70 run function {B}/lure_fx',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 71 run function {B}/lure_flash',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 72 run function {B}/dim',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 102.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 132.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/lure_start', announce('Gloomjaw', 'Hypnotic Lure!', 'aqua') + [
        f'effect give @a[distance=..28,tag=!ip.dark_immune,{GS}] minecraft:darkness 6 0 true', f'function {B}/lure_warn'])
    dp.fn(f'boss/{bid}/lure_warn', [
        f'tag @a[distance=..28,{GS}] add ip.lured',
        f'title @a[tag=ip.lured] actionbar {js([t("☀ ", "yellow"), t("LOOK AWAY", "gold", bold=True), t(" from the lure!", "yellow"), t(" ☀", "yellow")])}',
        'playsound minecraft:block.beacon.power_select hostile @a[distance=..40] ~ ~ ~ 1.5 1.6',
    ])
    dp.fn(f'boss/{bid}/lure_fx', [
        'scoreboard players operation #q ip.t = @s ip.cd3', 'scoreboard players operation #q ip.t %= #5 ip.var',
        'execute if score #q ip.t matches 0 run ' + V.glow('gloom', 1, 'acc', at=LURE, prefix='execute rotated as @s run ')[0],
        'execute if score #q ip.t matches 0 run scoreboard players set @e[type=minecraft:item_display,tag=ip.gnew] ip.vk 1',
        'execute if score #q ip.t matches 0 run scoreboard players set @e[type=minecraft:item_display,tag=ip.gnew] ip.va 0',
        'execute if score #q ip.t matches 0 run tag @e[type=minecraft:item_display,tag=ip.gnew] remove ip.gnew',
        f'execute rotated as @s positioned {LURE} run particle minecraft:end_rod ~ ~ ~ 0.3 0.3 0.3 0.02 2 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 12 run playsound minecraft:block.note_block.chime hostile @a[distance=..40] ~ ~ ~ 1.5 0.8',
        'execute if score @s ip.cd3 matches 24 run playsound minecraft:block.note_block.chime hostile @a[distance=..40] ~ ~ ~ 1.5 1.1',
        'execute if score @s ip.cd3 matches 36 run playsound minecraft:block.note_block.chime hostile @a[distance=..40] ~ ~ ~ 1.5 1.5',
        'execute if score @s ip.cd3 matches 62 run playsound minecraft:block.note_block.chime hostile @a[distance=..40] ~ ~ ~ 1.5 1.1',
        'execute if score @s ip.cd3 matches 68 run playsound minecraft:block.note_block.chime hostile @a[distance=..40] ~ ~ ~ 1.5 1.5',
    ])
    # the look check aims at a point between its body and the lure; a cone of about 25 degrees
    dp.fn(f'boss/{bid}/lure_flash', [
        'execute rotated as @s positioned ^ ^2.6 ^1.5 run summon minecraft:marker ~ ~ ~ {Tags:["ip.gjflash"]}',
        f'execute as @a[tag=ip.lured,distance=..32] at @s anchored eyes run function {B}/lure_look',
        'kill @e[type=minecraft:marker,tag=ip.gjflash]',
        'tag @a[tag=ip.lured] remove ip.lured',
        f'execute rotated as @s positioned {LURE} run function ip:vfx/big/gloom',
        'playsound minecraft:entity.firework_rocket.blast hostile @a[distance=..40] ~ ~ ~ 1.5 0.8',
    ] + V.glow('gloom', 3, 'acc', at=LURE, prefix='execute rotated as @s run '))
    look = [f'execute positioned ^ ^ ^{d} if entity @e[type=minecraft:marker,tag=ip.gjflash,distance=..{round(2.6 + 0.1 * d, 1)}] '
            f'run return run function {B}/lure_caught' for d in range(3, 28, 3)]
    dp.fn(f'boss/{bid}/lure_look', look + [f'title @s actionbar {js([t("You looked away in time.", "green")])}'])
    dp.fn(f'boss/{bid}/lure_caught', [
        'tag @s add ip.pulled', 'scoreboard players set @s ip.pull 22',
        'scoreboard players set #base ip.t 90', 'function ip:util/sea_hit',
        'effect give @s minecraft:nausea 5 0', 'effect give @s minecraft:slowness 3 1',
        f'title @s actionbar {js([t("☀ ", "yellow"), t("The lure drags you in!", "gold")])}',
    ])
    dp.fn(f'boss/{bid}/dim', [model('gloomjaw_dim'),
                              'playsound minecraft:block.beacon.deactivate hostile @a[distance=..40] ~ ~ ~ 1.5 0.7']
          + opening(bid, '\'s lure is dark!', '3'))
    # ---- Ambush: it vanishes, a dark ring finds someone, it bursts out behind them and bites
    dp.fn(f'boss/{bid}/ambush', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/amb_first',
        f'execute if score @s ip.cd3 matches 6 run function {B}/amb_mark',
        f'execute if score @s ip.cd3 matches 2..21 run function {B}/amb_shadow',
        f'execute if score @s ip.cd3 matches 22 run function {B}/amb_appear',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 57 run function {B}/amb_hide',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 62 run function {B}/amb_mark',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 58..77 run function {B}/amb_shadow',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 78 run function {B}/amb_appear',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 57.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 112.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/amb_first', announce('Gloomjaw', 'Ambush!', 'aqua') + [f'function {B}/amb_hide'])
    dp.fn(f'boss/{bid}/amb_hide', [
        'tag @s remove ip.open', 'data modify entity @s Invulnerable set value 1b', model('hidden'),
        'particle minecraft:squid_ink ~ ~1.8 ~ 1 1 1 0.08 60 force @a[distance=..48]',
        'playsound minecraft:entity.glow_squid.squirt hostile @a[distance=..40] ~ ~ ~ 1.5 0.5',
        'tag @a[tag=ip.gjtgt] remove ip.gjtgt',
        f'tag @r[distance=..26,{GS}] add ip.gjtgt',
    ] + V.glow('gloom', 2, 'deep', 1.8))
    dp.fn(f'boss/{bid}/amb_mark', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute at @a[tag=ip.gjtgt,limit=1] run function ip:fx/circle {s:5.2,s100:520,d:20,p:34}',
        f'title @a[tag=ip.gjtgt] actionbar {js([t("☾ ", "dark_aqua"), t("Something circles beneath you... ", "aqua"), t("MOVE!", "gold", bold=True)])}',
        'execute at @a[tag=ip.gjtgt,limit=1] run playsound minecraft:entity.warden.heartbeat hostile @a[distance=..24] ~ ~ ~ 1.5 1.2',
    ])
    dp.fn(f'boss/{bid}/amb_shadow', [
        'execute at @a[tag=ip.gjtgt,limit=1] run particle minecraft:squid_ink ~ ~0.1 ~ 1.4 0 1.4 0.01 4 force @a[distance=..48]'])
    dp.fn(f'boss/{bid}/amb_appear', [
        'execute at @a[tag=ip.gjtgt,limit=1] rotated ~ 0 positioned ^ ^1.4 ^-3.5 if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run tp @s ~ ~ ~',
        f'execute at @s run rotate @s facing entity @a[tag=ip.gjtgt,limit=1] feet',
        'data modify entity @s Rotation[1] set value 0.0f',
        model('gloomjaw_body'), 'data modify entity @s Invulnerable set value 0b',
        'tag @a[tag=ip.gjtgt] remove ip.gjtgt',
        'execute at @s positioned ~ ~1.8 ~ run function ip:vfx/big/gloom',
        'execute at @s run particle minecraft:squid_ink ~ ~1.8 ~ 1 1 1 0.1 40 force @a[distance=..48]',
        'playsound minecraft:entity.guardian.attack hostile @a[distance=..40] ~ ~ ~ 1.5 0.5',
        'playsound minecraft:entity.ravager.roar hostile @a[distance=..40] ~ ~ ~ 1 1.3',
    ] + opening(bid, 'is exposed!', '1.5'))
    dp.fn(f'boss/{bid}/snap_hit', [
        'scoreboard players set #base ip.t 140', 'function ip:util/hit_radius {r:2.6}',
        f'effect give @a[distance=..2.6,{GS}] minecraft:blindness 2 0',
        'particle minecraft:sweep_attack ~ ~1 ~ 0.8 0.4 0.8 0 5 force @a[distance=..48]',
        'playsound minecraft:entity.evoker_fangs.attack hostile @a ~ ~ ~ 1.5 0.5',
    ])
    # ---- Abyssal Pressure: crushing beams along a cross, then along an X
    dp.fn(f'boss/{bid}/pressure', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/pr_start',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 30 run function {B}/pr_x',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 16 run function {B}/pr_x',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 31 run function {B}/pr_plus',
        f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 64.. run function {B}/attack_end',
        f'execute if score @s ip.cd3 matches 66.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/pr_start', announce('Gloomjaw', 'Abyssal Pressure!', 'dark_aqua') + [f'function {B}/pr_plus'])
    for name, off in (('pr_plus', 0), ('pr_x', 45)):
        dp.fn(f'boss/{bid}/{name}', ['scoreboard players operation #u ip.t = @s ip.uid'] +
              [f'execute rotated as @s rotated ~{a + off} 0 positioned ~ ~-1.8 ~ run function ip:fx/line {{w:2.8,l:22.0,h:11.0,l100:2200,d:28,p:35}}'
               for a in (0, 90, 180, 270)] +
              ['playsound minecraft:block.conduit.ambient.short hostile @a[distance=..40] ~ ~ ~ 2 0.5',
               'playsound minecraft:entity.warden.heartbeat hostile @a[distance=..40] ~ ~ ~ 1 0.5'])
    beam = ['execute rotated as @s run ' + x for x in V.glow('gloom', 72, 'main', 0.4, orient=True)[:2]] + \
        V.glow('gloom', 72, 'main', 0.4, orient=True)[2:]
    beam += ['execute rotated as @s run ' + x for x in V.glow('gloom', 73, 'core', 0.4, orient=True)[:2]] + \
        V.glow('gloom', 73, 'core', 0.4, orient=True)[2:]
    beam += [f'execute rotated as @s positioned ^ ^ ^{d} as @a[distance=..1.7,tag=!ip.beamd,{GS}] run function {B}/beam_player'
             for d in range(1, 23, 2)]
    beam += ['tag @a[tag=ip.beamd] remove ip.beamd',
             'playsound minecraft:block.conduit.deactivate hostile @a ~ ~ ~ 1 0.7']
    dp.fn(f'boss/{bid}/beam', beam)
    dp.fn(f'boss/{bid}/beam_player', ['tag @s add ip.beamd', 'scoreboard players set #base ip.t 100',
                                      'function ip:util/sea_hit', 'effect give @s minecraft:slowness 2 0'])
    phase2_fn(dp, bid, 'In the dark, I am the only light!', 'aqua', 'minecraft:entity.warden.roar')


# ====================================================================== Thunderhide (Tempest)
def thunderhide(dp):
    bid, B = 'thunderhide', 'ip:boss/thunderhide'
    a = ('attributes:[{id:"minecraft:max_health",base:900.0d},{id:"minecraft:armor",base:8.0d},'
         '{id:"minecraft:knockback_resistance",base:1.0d},{id:"minecraft:follow_range",base:1.0d}]')
    summon = ('summon minecraft:ghast ~ ~3 ~ {Tags:["ip.sea","ip.boss","ip.b_thunderhide","ip.new"],'
              'CustomName:{text:"Thunderhide",color:"red",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
              'Silent:1b,NoGravity:1b,NoAI:1b,Health:900.0f,' + a + ',equipment:{offhand:' + LANTERN_H + '},' + NO_DROPS + ','
              'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b},'
              '{id:"minecraft:water_breathing",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b}],'
              'DeathLootTable:"minecraft:empty"}')
    spawn_fns(dp, bid, summon)
    base_fns(dp, bid, ['bomb', 'dive', 'rain', 'star'], [(1, 35), (2, 30), (3, 35)],
             [(1, 30), (2, 25), (3, 25), (4, 20)], (56, 38), force=4, rng=40,
             pre=common_tick(bid, bob=0.25) + [f'execute if score #t5 ip.var matches 0 run function {B}/sparks'],
             move=[f'function {B}/fly'],
             end_extra=['kill @e[type=minecraft:marker,tag=ip.tgme]'])
    dp.fn(f'boss/{bid}/sparks', [
        'execute rotated as @s positioned ^5 ^2 ^ run particle minecraft:electric_spark ~ ~ ~ 0.3 0.2 0.3 0.1 3 force @a[distance=..64]',
        'execute rotated as @s positioned ^-5 ^2 ^ run particle minecraft:electric_spark ~ ~ ~ 0.3 0.2 0.3 0.1 3 force @a[distance=..64]',
    ])
    # it keeps about 5 blocks above the nearest player and banks around them: swings out when close, in when far
    height = [
        f'execute unless entity @p[distance=..56,{GS}] run return 0',
        'execute store result score #by ip.t run data get entity @s Pos[1] 10',
        f'execute store result score #py ip.t run data get entity @p[distance=..56,{GS}] Pos[1] 10',
        'scoreboard players add #py ip.t 50',
        'scoreboard players operation #by ip.t -= #py ip.t',
        'execute if score #by ip.t matches ..-8 run tp @s ~ ~0.15 ~',
        'execute if score #by ip.t matches 8.. if block ~ ~-1 ~ #ip:hover_air run tp @s ~ ~-0.12 ~',
        'execute unless block ~ ~-0.6 ~ #ip:hover_air run tp @s ~ ~0.2 ~',
    ]
    dp.fn(f'boss/{bid}/height', height)
    dp.fn(f'boss/{bid}/fly', [
        'execute if entity @s[tag=ip.still] run return 0',   # held in place (tests and admin)
        f'function {B}/height',
        f'execute unless entity @p[distance=..56,{GS}] run return 0',
        f'execute if entity @p[distance=..10,{GS}] facing entity @p[{GS}] feet rotated ~105 0 run rotate @s ~ 0',
        f'execute unless entity @p[distance=..10,{GS}] if entity @p[distance=..17,{GS}] facing entity @p[{GS}] feet rotated ~80 0 run rotate @s ~ 0',
        f'execute unless entity @p[distance=..17,{GS}] facing entity @p[{GS}] feet rotated ~35 0 run rotate @s ~ 0',
        'execute rotated as @s positioned ^ ^ ^0.4 run tp @s ~ ~ ~',
        'execute rotated as @s positioned ^ ^1.5 ^3 unless block ~ ~ ~ #ip:hover_air run tp @s ~ ~0.35 ~',
    ])
    # ---- Bombing Run: lanes along its flight path, it swoops over them, then lightning falls along each one
    dp.fn(f'boss/{bid}/bomb', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/bomb_start',
        f'execute if score @s ip.cd3 matches 2..36 run function {B}/swoop',
        f'execute if score @s ip.cd3 matches 37.. run function {B}/fly',
        f'execute if score @s ip.cd3 matches 50.. run function {B}/attack_end',
    ])
    lanes = {0: (-5, 0, 5), 1: (-10, -5, 0, 5, 10)}
    st = announce('Thunderhide', 'Bombing Run!', 'yellow') + [
        f'tag {P.replace("@p[", "@p[")} add ip.thtgt',
        'execute if entity @a[tag=ip.thtgt] run rotate @s facing entity @a[tag=ip.thtgt,limit=1] feet',
        'data modify entity @s Rotation[1] set value 0.0f',
        'scoreboard players operation #u ip.t = @s ip.uid']
    for ph, xs in lanes.items():
        sel = '0' if ph == 0 else '1..'
        st += [f'execute if score @s ip.phase matches {sel} at @a[tag=ip.thtgt,limit=1] rotated as @s positioned ^{x} ^ ^-12 '
               f'run function ip:fx/line {{w:2.6,l:24.0,h:12.0,l100:2400,d:36,p:36}}' for x in xs]
    st += ['tag @a[tag=ip.thtgt] remove ip.thtgt',
           'playsound minecraft:entity.phantom.swoop hostile @a[distance=..64] ~ ~ ~ 2 0.5']
    dp.fn(f'boss/{bid}/bomb_start', st)
    dp.fn(f'boss/{bid}/swoop', [f'function {B}/height', 'execute rotated as @s positioned ^ ^ ^0.8 run tp @s ~ ~ ~',
                                'execute rotated as @s positioned ^ ^1.5 ^3 unless block ~ ~ ~ #ip:hover_air run tp @s ~ ~0.35 ~']
          + V.glow('manta', 76, 'main', 1.8, orient=True))
    lane = []
    for d in (0, 6, 12, 18, 24):
        g = V.glow('manta', 74, 'core', orient=True)
        lane += [f'execute rotated as @s positioned ^ ^ ^{d} rotated ~ -90 run ' + g[0],
                 f'execute rotated as @s positioned ^ ^ ^{d} rotated ~ -90 run ' + g[1]] + g[2:]
        lane.append(f'execute rotated as @s positioned ^ ^ ^{d} run particle minecraft:electric_spark ~ ~1 ~ 0.4 1.2 0.4 0.15 14 force @a[distance=..64]')
    lane += [f'execute rotated as @s positioned ^ ^ ^{d} as @a[distance=..1.6,tag=!ip.beamd,{GS}] run function {B}/lane_player'
             for d in range(0, 25, 2)]
    lane += ['tag @a[tag=ip.beamd] remove ip.beamd',
             'playsound minecraft:entity.lightning_bolt.thunder hostile @a[distance=..64] ~ ~ ~ 0.6 1.4',
             'playsound minecraft:entity.lightning_bolt.impact hostile @a[distance=..40] ~ ~ ~ 1 1']
    dp.fn(f'boss/{bid}/lane', lane)
    dp.fn(f'boss/{bid}/lane_player', ['tag @s add ip.beamd', 'scoreboard players set #base ip.t 110',
                                      'function ip:util/sea_hit', 'effect give @s minecraft:slowness 2 1'])
    # ---- Sky Dive: it marks a spot, climbs above it, and crashes down. Grounded after.
    mine = ['scoreboard players operation #u ip.t = @s ip.uid',
            'execute as @e[type=minecraft:marker,tag=ip.tgoal] if score @s ip.owner = #u ip.t run tag @s add ip.tgme']
    dp.fn(f'boss/{bid}/dive', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/dive_start',
        f'execute if score @s ip.cd3 matches 2..30 run function {B}/dive_rise',
        f'execute if score @s ip.cd3 matches 31 run function ip:vfx/charge/manta',
        f'execute if score @s ip.cd3 matches 31..44 run particle minecraft:electric_spark ~ ~ ~ 1.5 0.5 1.5 0.2 6 force @a[distance=..64]',
        f'execute if score @s ip.cd3 matches 45 run function {B}/dive_crash',
        f'execute if score @s ip.phase matches 1.. if score @s ip.cd3 matches 55 run function {B}/dive_ring',
        f'execute if score @s ip.cd3 matches 46..105 run particle minecraft:electric_spark ~ ~1 ~ 2 0.5 2 0.1 4 force @a[distance=..64]',
        f'execute if score @s ip.cd3 matches 106.. run function {B}/attack_end',
    ])
    dp.fn(f'boss/{bid}/dive_start', announce('Thunderhide', 'Sky Dive!', 'yellow') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        f'tag @r[distance=..40,{GS}] add ip.thtgt',
        'execute at @a[tag=ip.thtgt,limit=1] run summon minecraft:marker ~ ~ ~ {Tags:["ip.fx","ip.tgoal","ip.new"]}',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.new] ip.owner = #u ip.t',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.new] ip.age 0',
        'tag @e[type=minecraft:marker,tag=ip.new] remove ip.new',
        'execute at @a[tag=ip.thtgt,limit=1] run function ip:fx/circle {s:10.0,s100:1000,d:44,p:37}',
        'tag @a[tag=ip.thtgt] remove ip.thtgt',
        'playsound minecraft:entity.phantom.swoop hostile @a[distance=..64] ~ ~ ~ 2 0.6',
    ])
    dp.fn(f'boss/{bid}/dive_rise', mine + [
        'execute if block ~ ~5 ~ #ip:hover_air run tp @s ~ ~0.25 ~',
        'execute at @e[type=minecraft:marker,tag=ip.tgme,limit=1] positioned ~-1 ~ ~-1 if entity @s[dx=1,dy=60,dz=1] run return run tag @e[tag=ip.tgme] remove ip.tgme',
        'execute facing entity @e[type=minecraft:marker,tag=ip.tgme,limit=1] feet run rotate @s ~ 0',
        'execute facing entity @e[type=minecraft:marker,tag=ip.tgme,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.5 run tp @s ~ ~ ~',
        'tag @e[tag=ip.tgme] remove ip.tgme',
    ])
    dp.fn(f'boss/{bid}/dive_crash', mine + [
        'execute at @e[type=minecraft:marker,tag=ip.tgme,limit=1] run tp @s ~ ~ ~',
        'kill @e[type=minecraft:marker,tag=ip.tgme]',
        'execute at @s run function ip:vfx/shock/manta', 'execute at @s run function ip:vfx/pillar/manta',
        'execute at @s positioned ~ ~1.5 ~ run function ip:vfx/big/manta',
        f'execute at @s run function {B}/dive_ring',
        'playsound minecraft:entity.generic.explode hostile @a[distance=..64] ~ ~ ~ 1.5 0.6',
        'playsound minecraft:entity.lightning_bolt.thunder hostile @a[distance=..64] ~ ~ ~ 1 0.8',
    ] + opening(bid, 'is grounded!', '3'))
    dp.fn(f'boss/{bid}/dive_ring', ['scoreboard players operation #u ip.t = @s ip.uid'] +
          [f'execute rotated {a} 0 positioned ~ ~1 ~ run function ip:fx/proj_spawn_23' for a in range(0, 360, 30)] +
          ['playsound minecraft:item.trident.thunder hostile @a[distance=..64] ~ ~ ~ 1 1.2'])
    dp.fn(f'boss/{bid}/crash_hit', [
        'scoreboard players set #base ip.t 150', 'function ip:util/hit_radius {r:5.0}',
        f'execute as @a[distance=..5,{GS}] run function ip:util/knock_up',
    ])
    # ---- Static Rain: circles under everyone, again and again, each one a bolt
    drops = {0: (4, 18, 32, 46, 60), 1: (4, 14, 24, 34, 44, 54, 64)}
    rain = [f'execute if score @s ip.cd3 matches 1 run function {B}/rain_start']
    for ph, ts in drops.items():
        sel = '0' if ph == 0 else '1..'
        rain += [f'execute if score @s ip.phase matches {sel} if score @s ip.cd3 matches {x} run function {B}/rain_drop_{i % 2}'
                 for i, x in enumerate(ts)]
    rain += [f'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 82.. run function {B}/attack_end',
             f'execute if score @s ip.cd3 matches 86.. run function {B}/attack_end']
    dp.fn(f'boss/{bid}/rain', rain)
    dp.fn(f'boss/{bid}/rain_start', announce('Thunderhide', 'Static Rain!', 'aqua') +
          ['playsound minecraft:weather.rain.above hostile @a[distance=..64] ~ ~ ~ 2 0.6'])
    for j, offs in enumerate(((3, 2), (-3, -2))):
        dp.fn(f'boss/{bid}/rain_drop_{j}', [
            'scoreboard players operation #u ip.t = @s ip.uid',
            f'execute as @a[distance=..40,{GS}] at @s run function ip:fx/circle {{s:3.8,s100:380,d:20,p:38}}',
            f'execute at @r[distance=..40,{GS}] positioned ~{offs[0]} ~ ~{offs[1]} run function ip:fx/circle {{s:3.8,s100:380,d:20,p:38}}',
            'playsound minecraft:block.beacon.power_select hostile @a[distance=..64] ~ ~ ~ 0.8 1.8',
        ])
    bolt = []
    g = V.glow('manta', 74, 'core', orient=True)
    bolt += ['execute rotated ~ -90 run ' + g[0], 'execute rotated ~ -90 run ' + g[1]] + g[2:]
    bolt += V.glow('manta', 2, 'main', 0.3) + [
        'particle minecraft:electric_spark ~ ~1.5 ~ 0.3 1.5 0.3 0.2 16 force @a[distance=..64]',
        'scoreboard players set #base ip.t 90', 'function ip:util/hit_radius {r:2.0}',
        f'effect give @a[distance=..2,{GS}] minecraft:slowness 1 1',
        'playsound minecraft:entity.lightning_bolt.thunder hostile @a[distance=..48] ~ ~ ~ 0.4 1.6',
        'playsound minecraft:entity.lightning_bolt.impact hostile @a[distance=..32] ~ ~ ~ 0.8 1.2',
    ]
    dp.fn(f'boss/{bid}/bolt', bolt)
    # ---- Thunder Star (phase 2): eight lanes out from beneath it, then eight more between them
    dp.fn(f'boss/{bid}/star', [
        f'execute if score @s ip.cd3 matches 1 run function {B}/star_start',
        f'execute if score @s ip.cd3 matches 20 run function {B}/star_b',
        f'execute if score @s ip.cd3 matches 60.. run function {B}/attack_end',
    ])
    for name, off in (('star_a', 0), ('star_b', 22.5)):
        dp.fn(f'boss/{bid}/{name}', ['scoreboard players operation #u ip.t = @s ip.uid'] +
              [f'execute rotated as @s rotated ~{a + off} 0 positioned over motion_blocking_no_leaves run function ip:fx/line {{w:2.4,l:22.0,h:11.0,l100:2200,d:30,p:36}}'
               for a in range(0, 360, 45)] +
              ['playsound minecraft:block.beacon.power_select hostile @a[distance=..64] ~ ~ ~ 1.2 1.2'])
    dp.fn(f'boss/{bid}/star_start', announce('Thunderhide', 'Thunder Star!', 'yellow') + [
        'function ip:vfx/charge/manta', f'function {B}/star_a'])
    phase2_fn(dp, bid, 'Feel the storm in my wings!', 'yellow', 'minecraft:entity.phantom.death')


# ====================================================================== loot
def loot(dp, chest_pool, item, book, calling):
    dp.loot('bosses/mossback', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['mossback'] + [
        chest_pool([item('mossback_shell')]),
        chest_pool([item('mossback_shell')], 0.35),
        chest_pool([item('ench_cod', (2, 4))]),
        chest_pool([item('tangled_kelp', (3, 6))]),
        chest_pool([book('anglers_call', 3, 3), book('tidebreaker', 3, 3), book('brine_skin', 3, 2), book('deep_pull', 2, 2)], 0.45),
        chest_pool([item('tide_tonic', (1, 2))], 0.5),
    ]})
    dp.loot('bosses/venomfin', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['venomfin'] + [
        chest_pool([item('venom_spine')]),
        chest_pool([item('venom_spine')], 0.35),
        chest_pool([item('reef_scale', (4, 7))]),
        chest_pool([item('ench_salmon', (2, 3))]),
        chest_pool([book('anglers_call', 4, 3), book('tidebreaker', 4, 3), book('brine_skin', 4, 2),
                    book('sunken_riches', 3, 2), book('current', 3, 2)], 0.45),
        chest_pool([item('prismarine_core', (1, 2))], 0.4),
    ]})
    dp.loot('bosses/gloomjaw', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['gloomjaw'] + [
        chest_pool([item('gloom_lure')]),
        chest_pool([item('gloom_lure')], 0.3),
        chest_pool([item('siren_scale', (2, 4))]),
        chest_pool([item('ench_ink', (2, 4))]),
        chest_pool([item('glow_gland')], 0.5),
        chest_pool([book('anglers_call', 5, 3), book('tidebreaker', 5, 3), book('brine_skin', 4, 3),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('deep_pull', 3, 2)], 0.6),
    ]})
    dp.loot('bosses/thunderhide', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['thunderhide'] + [
        chest_pool([item('manta_wing')]),
        chest_pool([item('manta_wing')], 0.35),
        chest_pool([item('storm_core', (3, 5))]),
        chest_pool([item('leviathan_scale')], 0.4),
        chest_pool([book('anglers_call', 5, 3), book('tidebreaker', 5, 3), book('brine_skin', 4, 3),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('deep_pull', 3, 2)], 0.7),
        chest_pool([item('trident_shard')], 0.08),
    ]})
