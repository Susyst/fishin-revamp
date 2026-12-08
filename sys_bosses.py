"""Fishing bosses: Brinebeard (Shoreline) and the Coral Matriarch (Reef).

Rules for every boss: each attack is announced on screen and telegraphed on the ground first,
phases change at set health and show on the boss bar, big attacks leave an Opening (double damage),
and everyone who hit the boss gets their own loot.
"""
import sys_vfx as V
from core import js, t, MYTHIC_SEA
from sys_base import OBJECTIVES
from sys_fx import payload, projectile, life, summon_display, DISPLAY_ITEM, IDENT, PROJ_PAL
from sys_creatures import BOSS_EVERYDAY, summon_cmd, prop, dyed, NO_DROPS, pool, item, book, vitem, skin, INVISIBLE
import sys_leviathan
import sys_poseidon

OBJECTIVES.update({'ip.trans': 'dummy', 'ip.brg': 'dummy', 'ip.spw': 'dummy', 'ip.bslot': 'dummy', 'ip.phase': 'dummy', 'ip.maxhp': 'dummy', 'ip.spin': 'dummy'})
SLOTS = 8

payload(3, 'ip:boss/brinebeard/anchor_slam')
payload(4, 'ip:boss/matriarch/spike_hit')
payload(6, 'ip:boss/brinebeard/cannon_fire')
projectile(2, 'ip:cannonball', 0.9, 1.4, 20, 'minecraft:large_smoke', 'ip:boss/brinebeard/cannon_hit')
projectile(3, 'ip:coral_shard', 0.6, 1.0, 40, 'minecraft:dust{color:[1.0,0.45,0.55],scale:1.2}', 'ip:boss/matriarch/shard_hit')
life(1, 'ip:boss/brinebeard/anchor_fx')
life(2, 'ip:boss/matriarch/spike_fx')
life(3, 'ip:boss/matriarch/wall_fx')
life(4, 'ip:boss/matriarch/wall_core')
payload(12, 'ip:boss/siren_queen/crystal_fire')
payload(13, 'ip:boss/siren_queen/geyser')
projectile(4, 'ip:siren_crystal', 0.75, 1.2, 30, 'minecraft:end_rod', 'ip:boss/siren_queen/crystal_hit')
life(5, 'ip:boss/siren_queen/geyser_fx')

# rod tier each fished boss belongs to (Poseidon is summoned, not fished)
TIER_OF = {'brinebeard': 1, 'matriarch': 2, 'siren_queen': 3, 'leviathan': 4}
# v0.7: higher rods can also pull up the bosses of the tier just below
MIXED_ROLL = True
# bosses that float or fly on their own tick, never by mob AI
FLOATERS = {'siren_queen', 'leviathan', 'poseidon'}

BOSSES = {
    'brinebeard': dict(name='Brinebeard', title='Captain of the Drowned Fleet', hp=250, color='blue',
                       phases=["Captain's Wrath", 'All Hands on Deck!'], phase2=50),
    'matriarch': dict(name='The Coral Matriarch', title='Mother of the Reef', hp=450, color='green',
                      phases=['Bloom', 'Reef Wall'], phase2=60),
    'siren_queen': dict(name='The Siren Queen', title='Voice of the Abyss', hp=600, color='purple',
                        phases=['Song of the Deep', 'Chorus of the Abyss'], phase2=50),
    'leviathan': dict(name='The Leviathan', title='Serpent of the Endless Storm', hp=1000, color='yellow',
                      phases=['The Deep Coil', 'Eye of the Storm'], phase2=50),
    'poseidon': dict(name='Poseidon', title='Lord of the Seven Seas', hp=1000, color='white',
                     phases=['Lord of the Sea', 'Call of the Deep', 'Wrath'], phase2=66),
}



# v0.4.3 bullet hell: on top of its own attacks, every boss keeps throwing fans of bolts at the
# three nearest players (a charge sparkle and chime half a second before each fan) and keeps calling adds.
# boss: (kind, model, speed, trail, damage x10, fan interval per phase, ring from phase, crew, add cap, palette)
PRESS = {
    'brinebeard': (5, 'ip:cannonball', 0.7, 'minecraft:flame', 25, (44, 32, 32), 9, ['boarding_pirate', 'boarding_pirate'], 4, 'blood'),
    'matriarch': (6, 'ip:coral_shard', 0.65, 'minecraft:dust{color:[1.0,0.45,0.55],scale:1.2}', 30, (40, 30, 30), 1, ['coral_guard', 'coral_guard'], 4, 'reef'),
    'siren_queen': (7, 'ip:siren_crystal', 0.75, 'minecraft:end_rod', 35, (36, 26, 26), 1, ['siren_thrall', 'siren_thrall'], 5, 'abyss'),
    'leviathan': (8, 'ip:siren_crystal', 0.85, 'minecraft:electric_spark', 40, (32, 24, 24), 1, ['tempest_eel', 'tempest_eel'], 5, 'tempest'),
    'poseidon': (9, 'ip:poseidon_bolt', 0.9, 'minecraft:dust{color:[1.0,0.85,0.3],scale:1.3}', 45, (30, 22, 16), 2, ['siren_thrall', 'tempest_eel', 'boarding_pirate'], 6, 'divine'),
}
for _b, _p in PRESS.items():
    projectile(_p[0], _p[1], _p[2], 1.0, 40, _p[3], f'ip:boss/press/hit_{_b}')
    PROJ_PAL[_p[0]] = _p[9]


def as_minion(cmd):
    """Tag a creature summon as a boss minion (once)."""
    return cmd if '"ip.minion"' in cmd else cmd.replace('"ip.new"', '"ip.new","ip.minion"')

def announce(who, what, color='gold'):
    sub = js([t(who, 'red'), t(' uses ', 'gray'), t(what, color, bold=True)])
    return ['title @a[distance=..40] times 0 30 10', f'title @a[distance=..40] subtitle {sub}',
            'title @a[distance=..40] title ""', 'function ip:vfx/boss_charge']


def shout(text_json):
    return ['title @a[distance=..40] times 0 40 10', f'title @a[distance=..40] subtitle {js(text_json)}',
            'title @a[distance=..40] title ""']


def bar_name(bid, phase):
    b = BOSSES[bid]
    return [t(b['name'], 'red', bold=True), t('  •  ', 'dark_gray'), t(b['phases'][phase], 'gold')]


LANTERN = ('{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:boss_lantern",'
           '"minecraft:death_protection":{death_effects:[]}}}')


def build(dp):
    pressure(dp)
    cinema(dp)
    common(dp)
    brinebeard(dp)
    matriarch(dp)
    siren_queen(dp)
    sys_leviathan.build(dp)
    sys_poseidon.build(dp)
    import sys_bosses2          # imported by build.py first, so its bosses are registered everywhere
    sys_bosses2.build(dp)
    loot(dp)


# ====================================================================== shared boss logic
def pressure(dp):
    dp.fn('boss/press/tick', ['execute if score @s ip.trans matches 1.. run return 0'] + [f'execute if entity @s[tag=ip.b_{b}] run return run function ip:boss/press/{b}' for b in PRESS])
    dp.fn('boss/press/charge', [
        'playsound minecraft:block.beacon.activate hostile @a[distance=..40] ~ ~ ~ 0.7 1.9',
        'particle minecraft:end_rod ~ ~1.6 ~ 0.7 0.7 0.7 0.06 14 force @a[distance=..48]',
        'particle minecraft:electric_spark ~ ~1.6 ~ 0.5 0.5 0.5 0.1 8 force @a[distance=..48]',
    ])
    spots = ['^ ^ ^-4', '^4 ^ ^', '^-4 ^ ^']
    for b, (k, model, speed, trail, dmg, iv, ring, crew, cap, pal) in PRESS.items():
        F = f'ip:boss/press/{b}'
        body = ['scoreboard players add @s ip.brg 1', 'scoreboard players add @s ip.spw 1']
        for ph, n in enumerate(iv):
            sel = str(ph) if ph < 2 else '2..'
            body += [f'execute if score @s ip.phase matches {sel} if score @s ip.brg matches {n - 10} run function ip:boss/press/charge',
                     f'execute if score @s ip.phase matches {sel} if score @s ip.brg matches {n}.. run function {F}_fire']
        body += [f'execute if score @s ip.phase matches 0 if score @s ip.spw matches 360.. run function {F}_adds',
                 f'execute if score @s ip.phase matches 1.. if score @s ip.spw matches 240.. run function {F}_adds']
        dp.fn(f'boss/press/{b}', body)
        aim = 'positioned ~ ~1.4 ~ as @a[distance=..30,gamemode=!spectator,gamemode=!creative,sort=nearest,limit=3]'
        dp.fn(f'boss/press/{b}_fire', [
            'scoreboard players set @s ip.brg 0',
            'scoreboard players operation #u ip.t = @s ip.uid',
            'playsound minecraft:item.trident.throw hostile @a[distance=..40] ~ ~ ~ 1.2 0.7',
            f'execute if score @s ip.phase matches 0 {aim} run function {F}_fan3',
            f'execute if score @s ip.phase matches 1.. {aim} run function {F}_fan5',
            'execute store result score #r ip.t run random value 0..1',
            f'execute if score @s ip.phase matches {ring}.. if score #r ip.t matches 1 positioned ~ ~1.4 ~ run function {F}_ring',
        ])
        dp.fn(f'{F[3:]}_fan3', [f'execute facing entity @s eyes rotated ~{a} ~ run function ip:fx/proj_spawn_{k}' for a in (-14, 0, 14)])
        dp.fn(f'{F[3:]}_fan5', [f'execute facing entity @s eyes rotated ~{a} ~ run function ip:fx/proj_spawn_{k}' for a in (-22, -11, 0, 11, 22)])
        dp.fn(f'{F[3:]}_ring', [f'execute rotated {a} 0 run function ip:fx/proj_spawn_{k}' for a in range(0, 360, 30)])
        dp.fn(f'boss/press/hit_{b}', [f'execute as @a[distance=..2,gamemode=!spectator,gamemode=!creative] run function {F}_player'])
        dp.fn(f'boss/press/{b}_player', [f'scoreboard players set #base ip.t {dmg}', 'function ip:util/sea_hit'])
        adds = ['scoreboard players set @s ip.spw 0']
        if b == 'poseidon':
            adds.append('execute if entity @s[tag=ip.guard] run return 0')
        adds += [
            'scoreboard players operation #u ip.t = @s ip.uid',
            'scoreboard players set #n ip.t 0',
            'execute as @e[tag=ip.minion,distance=..64] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
            f'execute if score #n ip.t matches {cap}.. run return 0',
            f'title @a[distance=..40] actionbar {js([t("⚠ ", "red"), t("More enemies rise from the water!", "red")])}',
            'playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..40] ~ ~ ~ 0.6 1.6',
        ]
        for i, cid in enumerate(crew):
            adds.append(f'execute at @p[distance=..40,gamemode=!spectator,gamemode=!creative] rotated ~ 0 positioned {spots[i]} run function ip:boss/press/add_{cid}')
        dp.fn(f'boss/press/{b}_adds', adds)
    for cid in {c for p in PRESS.values() for c in p[7]}:
        dp.fn(f'boss/press/add_{cid}', [
            'execute unless block ~ ~ ~ #ip:passable run return 0',
            'execute unless block ~ ~1 ~ #ip:passable run return 0',
            as_minion(summon_cmd(cid)),
            'execute as @e[tag=ip.new] at @s run function ip:creature/setup',
            'scoreboard players operation @e[tag=ip.just] ip.owner = #u ip.t',
            'effect give @e[tag=ip.just] minecraft:glowing 3 0 true',
            'tag @e[tag=ip.just] remove ip.just',
            'particle minecraft:bubble_column_up ~ ~ ~ 0.4 0.2 0.4 0.05 20 force @a[distance=..48]',
            'particle minecraft:splash ~ ~0.5 ~ 0.4 0.3 0.4 0.1 24 force @a[distance=..48]',
            'playsound minecraft:entity.drowned.ambient_water hostile @a ~ ~ ~ 1 0.8',
        ])



# v0.5 choreography: bosses speak at key moments, phase changes are staged (charge, freeze, burst),
# and every hook and summon gets a cinematic entrance. Lines are original.
LINES = {
    'brinebeard': dict(intro="Ye hooked the wrong fish, landlubber!", phase1="All hands! Drag 'em down to the locker!",
                       low="I've weathered worse storms than ye...", defeat="The sea... always takes her due...",
                       taunts=["Yer line's tangled, sailor!", "Ha! Ye fight like a barnacle!", "Every wave here answers to me!"],
                       voice=('minecraft:entity.vindicator.celebrate', 0.7)),
    'matriarch': dict(intro="You trespass on a reef older than your kind.", phase1="Rise, my children. Smother the intruder.",
                      low="Coral regrows. Do you?", defeat="Bleached... at last...",
                      taunts=["Every reef remembers a wound.", "Be still. Become part of the reef.", "My guards never sleep."],
                      voice=('minecraft:entity.elder_guardian.ambient', 1.2)),
    'siren_queen': dict(intro="Come closer, little fisher. Listen...", phase1="Enough whispers. HEAR ME SING!",
                        low="No... my song cannot end like this!", defeat="The silence... is so loud...",
                        taunts=["Your heart beats in time with my song.", "So many sailors... you are just one more.", "Why struggle? The water is so warm."],
                        voice=('minecraft:entity.allay.ambient_without_item', 0.6)),
    'leviathan': dict(intro="THE DEEP HAS NOTICED YOU.", phase1="THE STORM IS MY BREATH.",
                      low="I HAVE SWALLOWED FLEETS. I WILL NOT FALL TO A ROD.", defeat="THE DEPTHS... GROW... QUIET...",
                      taunts=["YOU ARE SMALL. YOU ARE SLOW.", "EVERY TIDE BRINGS ME CLOSER.", "SWIM. IT CHANGES NOTHING."],
                      voice=('minecraft:entity.warden.roar', 0.6)),
    'poseidon': dict(intro="Mortal. You dare call upon the sea itself?", phase1="Servants of the deep, ANSWER YOUR KING!",
                     phase2="Then witness the wrath of the ocean!", low="Impossible... a mortal holds back the tide?",
                     defeat="Well fought... the sea is yours... for now.",
                     taunts=["Every drop of water bends to my will.", "Kneel, and the tide may spare you.", "Your trident is a toy beside mine."],
                     voice=('minecraft:entity.evoker.prepare_summon', 0.6)),
}


def converge(particle, n, speed, r, y, phase=0.0):
    """Particles on a ring flying inward (count 0: the delta is the direction)."""
    import math
    out = []
    for i in range(n):
        an = 2 * math.pi * i / n + phase
        cx, sz = math.cos(an), math.sin(an)
        out.append(f'particle {particle} ~{r * cx:.2f} ~{y} ~{r * sz:.2f} {-cx:.3f} 0 {-sz:.3f} {speed} 0 force @a[distance=..48]')
    return out


def hexcol(c):
    return '#%06X' % c


def cinema(dp):
    chimes = {36: 0.6, 32: 0.7, 28: 0.8, 24: 0.95, 20: 1.1, 16: 1.3, 12: 1.6}
    for bid, L in LINES.items():
        pal = V.BOSS_PAL[bid]
        c = V.PAL[pal]
        name = V.grad(BOSSES[bid]['name'], c['core'], c['main'], bold=True)
        snd, pitch = L['voice']
        def say(text, key):
            dp.fn(f'boss/say/{bid}/{key}', [
                f'tellraw @a[distance=..64] {js([name, t(": ", "gray"), t(text, hexcol(c["main"]), italic=True)])}',
                f'playsound {snd} hostile @a[distance=..64] ~ ~ ~ 1.2 {pitch}',
            ] + V.glow(pal, 9, 'main', 1.5))
        for key in ('intro', 'phase1', 'phase2', 'low', 'defeat'):
            if key in L:
                say(L[key], key)
        for i, line in enumerate(L['taunts']):
            say(line, f'taunt{i}')
        dp.fn(f'boss/say/{bid}/taunt', ['execute store result score #r ip.t run random value 0..2'] +
              [f'execute if score #r ip.t matches {i} run function ip:boss/say/{bid}/taunt{i}' for i in range(3)])
        conv = V.glow(pal, 8, 'core', 1.2)   # v0.7.1: rays of light are drawn in; no loose sparks
        for i in range(6):
            conv.append(f'execute rotated {i * 60 + 15} 0 positioned ^ ^1.2 ^3.4 rotated ~180 8 run function ip:boss/cine/{bid}_ray')
        dp.fn(f'boss/cine/{bid}_ray', V.glow(pal, 70, 'main', orient=True))
        dp.fn(f'boss/cine/{bid}_converge', conv)
        burst = [f'execute positioned ~ ~1.5 ~ run function ip:vfx/big/{pal}', f'function ip:vfx/shock/{pal}',
                 f'function ip:vfx/pillar/{pal}'] + V.glow(pal, 3, 'main', 1.5) + V.glow(pal, 4, 'core', 1.5) + [
                 'playsound minecraft:entity.generic.explode hostile @a[distance=..64] ~ ~ ~ 1.5 0.7',
                 'playsound minecraft:item.trident.thunder hostile @a[distance=..64] ~ ~ ~ 1.2 1.0',
                 'playsound minecraft:block.end_portal.spawn hostile @a[distance=..64] ~ ~ ~ 0.8 1.4']
        dp.fn(f'boss/cine/{bid}_burst', burst)
        # summon: darkness falls, a beam and a spiral, everything is drawn in, then it bursts out
        dp.fn(f'boss/cine/{bid}_intro', [
            'execute if score @s ip.age matches 1 run effect give @a[distance=..48] minecraft:darkness 3 0 true',
            'execute if score @s ip.age matches 1 run playsound minecraft:block.end_portal.spawn hostile @a[distance=..64] ~ ~ ~ 1 0.7',
            f'execute if score @s ip.age matches 1 run function ip:vfx/pillar/{pal}',
            f'execute if score @s ip.age matches 2 run function ip:vfx/helix/{pal}',
            f'execute if score @s ip.age matches 24 run function ip:vfx/helix/{pal}',
            f'execute if score @s ip.age matches 3..42 if score #t5 ip.var matches 0 run function ip:boss/cine/{bid}_converge',
            f'execute if score @s ip.age matches 20 run function ip:boss/say/{bid}/intro',
            f'execute if score @s ip.age matches 30 run function ip:vfx/charge/{pal}',
            f'execute if score @s ip.age matches 46 run function ip:boss/cine/{bid}_burst',
        ])
        # phase change: 40 ticks of charge-up and rising chimes, a frozen beat, then the burst
        tr = [f'execute if score @s ip.trans matches 39 run function ip:vfx/charge/{pal}',
              'execute if score @s ip.trans matches 39 run playsound minecraft:block.beacon.deactivate hostile @a[distance=..64] ~ ~ ~ 1.5 0.5',
              f'execute if score @s ip.trans matches 28 run function ip:vfx/charge/{pal}',
              f'execute if score @s ip.trans matches 18 run function ip:vfx/charge/{pal}',
              f'execute if score @s ip.trans matches 12..38 if score #t5 ip.var matches 0 run function ip:boss/cine/{bid}_converge']
        tr += [f'execute if score @s ip.trans matches {k} run playsound minecraft:block.note_block.chime hostile @a[distance=..64] ~ ~ ~ 1.2 {v}' for k, v in chimes.items()]
        tr += [f'execute if score @s ip.trans matches 10 positioned ~ ~1.5 ~ run ' + x for x in V.glow(pal, 4, 'core')[:1]] + [
            'execute if score @s ip.trans matches 10 run scoreboard players set @e[type=minecraft:item_display,tag=ip.gnew] ip.vk 4',
            'execute if score @s ip.trans matches 10 run scoreboard players set @e[type=minecraft:item_display,tag=ip.gnew] ip.va 0',
            'execute if score @s ip.trans matches 10 run tag @e[type=minecraft:item_display,tag=ip.gnew] remove ip.gnew',
            'execute if score @s ip.trans matches 10 run playsound minecraft:block.amethyst_block.resonate hostile @a[distance=..64] ~ ~ ~ 2 0.5',
            f'execute if score @s ip.trans matches 8 run function ip:boss/cine/{bid}_burst',
            f'execute if score @s ip.trans matches 8 run function ip:vfx/shock/{pal}',
        ]
        dp.fn(f'boss/cine/{bid}_trans', tr)
        dp.fn(f'boss/cine/{bid}_low', [f'function ip:boss/say/{bid}/low', f'execute positioned ~ ~1.5 ~ run function ip:vfx/big/{pal}',
                                       f'function ip:vfx/shock/{pal}'] + V.glow(pal, 2, 'main', 1.5) +
             ['playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..64] ~ ~ ~ 1 0.8'])
    dp.fn('boss/trans_start', [
        'scoreboard players set @s ip.trans 40',
        'effect give @s minecraft:resistance 3 4 true',
        'effect give @a[distance=..40] minecraft:darkness 2 0 true',
    ] + [f'execute if entity @s[tag=ip.b_{b}] if score @s ip.phase matches {n} run function ip:boss/say/{b}/phase{n}'
         for b, L in LINES.items() for n in (1, 2) if f'phase{n}' in L])
    dp.fn('boss/trans_tick', ['scoreboard players remove @s ip.trans 1'] +
          [f'execute if entity @s[tag=ip.b_{b}] run return run function ip:boss/cine/{b}_trans' for b in LINES])
    dp.fn('boss/talk', [
        # a line every 20 seconds, and a cry at 20% health
        'scoreboard players operation #q ip.t = @s ip.age',
        'scoreboard players operation #q ip.t %= #400 ip.var',
    ] + [f'execute if score #q ip.t matches 200 if entity @s[tag=ip.b_{b}] run function ip:boss/say/{b}/taunt' for b in LINES] + [
        'execute if entity @s[tag=ip.saidlow] run return 0',
        'scoreboard players operation #m ip.t = @s ip.maxhp',
        'scoreboard players operation #m ip.t *= #2 ip.var',
        'execute if score @s ip.hp > #m ip.t run return 0',
        'tag @s add ip.saidlow',
    ] + [f'execute if entity @s[tag=ip.b_{b}] run function ip:boss/cine/{b}_low' for b in LINES])
    dp.fn('boss/say_defeat', [f'execute if entity @s[tag=ip.b_{b}] run function ip:boss/say/{b}/defeat' for b in LINES])
    # the moment a boss takes the bait: a beam from the water, a blinding bloom and a shockwave
    hooked = []
    for b in TIER_OF:
        pal = V.BOSS_PAL[b]
        dp.fn(f'boss/cine/hooked_{b}', [f'function ip:vfx/pillar/{pal}', f'function ip:vfx/shock/{pal}',
                                       f'execute positioned ~ ~1 ~ run function ip:vfx/big/{pal}'] +
              V.glow(pal, 3, 'main', 1) + V.glow(pal, 6, 'core'))
        dp.fn(f'boss/cine/bite_{b}', [f'function ip:boss/cine/hooked_{b}', 'function ip:boss/cine/hooked', f'function ip:boss/{b}/spawn'])
    dp.fn('boss/cine/hooked', [
        'playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..64] ~ ~ ~ 1.5 0.6',
        'playsound minecraft:block.end_portal.spawn hostile @a[distance=..64] ~ ~ ~ 1 1.4',
        'playsound minecraft:entity.generic.splash hostile @a[distance=..64] ~ ~ ~ 2 0.5',
        f'title @a[distance=..48] actionbar {js([t("⚠ ", "red"), t("Something enormous took the bait!", "gold", bold=True), t(" ⚠", "red")])}',
    ])


def common(dp):
    # boss bars are pre-made slots, so their ids can stay literal
    load = []
    for n in range(1, SLOTS + 1):
        load += [f'bossbar add ip:boss{n} ""', f'bossbar set ip:boss{n} visible false']
    dp.fn('setup/bossbars', load)

    # #hrod = rod tier, #won = 1 if the Struggle was won, players tagged ip.me = the angler. Runs at the hook.
    # v0.7: each rod tier has two bosses (equally likely). Higher rods sometimes pull up a boss from the tier
    # just below (each own boss 3 times as likely as each lower one); a lower rod never meets a higher boss.
    by_tier = {}
    for bid, tier in TIER_OF.items():
        by_tier.setdefault(tier, []).append(bid)
    # v0.8: a Mythbound angler with the Mythcaller Rod, hooked in an ocean: a Mythic boss (in the Mythic Sea)
    sft = ['execute if score #hrod ip.t matches 6.. if biome ~ ~ ~ #minecraft:is_ocean '
           'if entity @a[tag=ip.me,advancements={ip:bestiary/poseidon=true}] if function ip:mythic/call run return 1'] if MYTHIC_SEA else []
    for tier in sorted(by_tier):
        sel = '..1' if tier == 1 else (str(tier) if tier < max(by_tier) else f'{tier}..')
        own = by_tier[tier]
        order = [o for o in own for _ in range(3)]
        if MIXED_ROLL and tier - 1 in by_tier:
            order += by_tier[tier - 1]
        roll = [f'execute store result score #r ip.t run random value 0..{len(order) - 1}',
                # tests and operators can force the rod's own bosses (1 = the first, 2 = the second)
                'execute if score #bossfix ip.var matches 1 run scoreboard players set #r ip.t 0',
                f'execute if score #bossfix ip.var matches 2 run scoreboard players set #r ip.t {3 if len(own) > 1 else 0}']
        roll += [f'execute if score #r ip.t matches {i} run return run function ip:boss/cine/bite_{bid}' for i, bid in enumerate(order)]
        roll.append(f'function ip:boss/cine/bite_{own[0]}')
        dp.fn(f'boss/roll_t{tier}', roll)
        sft.append(f'execute if score #hrod ip.t matches {sel} run return run function ip:boss/roll_t{tier}')
    sft.append(f'function ip:boss/roll_t{min(by_tier)}')
    dp.fn('boss/spawn_for_tier', sft)
    dp.fn('boss/setup', [
        'tag @s remove ip.new',
        'function ip:util/new_uid',
        'scoreboard players operation @s ip.owner = #me ip.t',
        'scoreboard players set @s ip.phase 0',
        'scoreboard players set @s ip.cd1 50',
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'scoreboard players set @s ip.age 0',
        'scoreboard players set @s ip.alone 0',
        'scoreboard players set @s ip.swap 0',
        'tag @s add ip.intro',
        'data modify entity @s NoAI set value 1b',
        'data modify entity @s Invulnerable set value 1b',
        # won the Struggle: the boss starts at 80% health
        'execute if score #won ip.t matches 1 store result score #h ip.t run attribute @s minecraft:max_health get 80',
        'execute if score #won ip.t matches 1 store result entity @s Health float 0.01 run scoreboard players get #h ip.t',
        'execute store result score @s ip.hp run data get entity @s Health 10',
        'execute store result score @s ip.maxhp run attribute @s minecraft:max_health get 1',
        # the angler always counts as a participant
        'scoreboard players operation @a[tag=ip.me] ip.bossuid = @s ip.uid',
        # free boss bar slot (lowest)
        'scoreboard players set #slot ip.t 0',
    ] + [f'execute unless entity @e[tag=ip.boss,scores={{ip.bslot={n}}}] run scoreboard players set #slot ip.t {n}'
         for n in range(SLOTS, 0, -1)] + [
        'scoreboard players operation @s ip.bslot = #slot ip.t',
        'execute if score @s ip.bslot matches 1.. run function ip:boss/bar_init',
        'particle minecraft:splash ~ ~1 ~ 1.5 0.5 1.5 0.2 150 force @a[distance=..64]',
        'particle minecraft:bubble_column_up ~ ~ ~ 1 0.5 1 0.1 80 force @a[distance=..64]',
        'function ip:vfx/boss_spawn',
        'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 1.5 0.7',
        'playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 2 0.5',
    ])
    dp.fn('boss/bar_init', [
        'execute store result storage ip:tmp bb.n int 1 run scoreboard players get @s ip.bslot',
        'execute store result storage ip:tmp bb.max int 1 run scoreboard players get @s ip.maxhp',
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run data modify storage ip:tmp bb.color set value "{b["color"]}"'
         for bid, b in BOSSES.items()] + [
        'function ip:boss/bar_init_m with storage ip:tmp bb',
        'function ip:boss/bar_name',
    ])
    dp.fn('boss/bar_init_m', [
        '$bossbar set ip:boss$(n) max $(max)',
        '$bossbar set ip:boss$(n) color $(color)',
        '$bossbar set ip:boss$(n) style notched_10',
        '$bossbar set ip:boss$(n) visible true',
        '$bossbar set ip:boss$(n) players @a[distance=..48]',
    ])
    names = ['execute store result storage ip:tmp bb.n int 1 run scoreboard players get @s ip.bslot']
    for bid, b in BOSSES.items():
        for ph in range(len(b['phases'])):
            names.append(f'execute if entity @s[tag=ip.b_{bid}] if score @s ip.phase matches {ph} run data modify storage ip:tmp bb.name set value {js(bar_name(bid, ph))}')
    names.append('execute if score @s ip.bslot matches 1.. run function ip:boss/bar_name_m with storage ip:tmp bb')
    dp.fn('boss/bar_name', names)
    dp.fn('boss/bar_name_m', ['$bossbar set ip:boss$(n) name $(name)'])
    dp.fn('boss/bar_update', [
        'execute store result storage ip:tmp bb.n int 1 run scoreboard players get @s ip.bslot',
        'function ip:boss/bar_update_m with storage ip:tmp bb',
    ])
    dp.fn('boss/bar_update_m', [
        '$execute store result bossbar ip:boss$(n) value run data get entity @s Health',
        '$bossbar set ip:boss$(n) players @a[distance=..48]',
    ])
    dp.fn('boss/bars_cleanup', [
        f'execute unless entity @e[tag=ip.boss,scores={{ip.bslot={n}}}] run bossbar set ip:boss{n} visible false'
        for n in range(1, SLOTS + 1)])

    # ---------------------------------------------------------------- effects in each boss's colours
    for fx, what in (('boss_spawn', ['pillar', 'shock', 'big']), ('boss_charge', ['charge']), ('boss_big', ['big', 'shock']),
                     ('boss_burst', ['burst']), ('boss_phase2', ['big', 'shock', 'charge', 'helix'])):
        lines = []
        for bid in BOSSES:
            pal = V.BOSS_PAL[bid]
            for w in what:
                at = 'positioned ~ ~1.4 ~ ' if w in ('big', 'burst') and fx != 'boss_burst' else ''
                lines.append(f'execute if entity @s[tag=ip.b_{bid}] {at}run function ip:vfx/{w}/{pal}')
        dp.fn(f'vfx/{fx}', lines)

    # ---------------------------------------------------------------- per tick
    dp.fn('boss/tick', [
        'execute if entity @s[tag=ip.dying] run return run function ip:boss/dying',
        # the lantern in the offhand is a death protection: when it is used up, the boss is beaten
        'execute unless items entity @s weapon.offhand * run return run function ip:boss/die',
        'scoreboard players add @s ip.age 1',
        'execute if entity @s[tag=ip.intro] run return run function ip:boss/intro',
        # v0.4.2: attacks come about 60% sooner
        'execute if score #t5 ip.var matches 0..2 if score @s ip.cd1 matches 2.. run scoreboard players remove @s ip.cd1 1',
        'function ip:boss/hp_track',
        'execute if score @s ip.trans matches 1.. run function ip:boss/trans_tick',
        'function ip:boss/press/tick',
        'function ip:boss/talk',
        'execute if score #t5 ip.var matches 0 run function ip:creature/ward',
        'execute if score #t10 ip.var matches 0 if score @s ip.bslot matches 1.. run function ip:boss/bar_update',
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run return run function ip:boss/{bid}/tick' for bid in BOSSES])
    dp.fn('boss/intro', [
        'execute if score @s ip.age matches 1 run function ip:boss/intro_title',
        'execute if entity @s[tag=ip.b_leviathan] run function ip:boss/leviathan/intro_tick',
        'execute if entity @s[tag=ip.b_poseidon] run function ip:boss/poseidon/intro_tick',
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run function ip:boss/{bid}/intro_tick' for bid, b in BOSSES.items() if b.get('own_intro')] + [
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run function ip:boss/cine/{bid}_intro' for bid in BOSSES] + [
        'particle minecraft:bubble_column_up ~ ~ ~ 0.8 0.3 0.8 0.05 10 force @a[distance=..64]',
        'execute if score @s ip.age matches 12 run function ip:vfx/boss_charge',
        'execute if score @s ip.age matches 32 run function ip:vfx/boss_charge',
        'execute if score @s ip.age matches 50.. run function ip:boss/intro_end',
    ])
    titles = []
    for bid, b in BOSSES.items():
        titles += [f'execute if entity @s[tag=ip.b_{bid}] run title @a[distance=..48] subtitle {js(t(b["title"], "gray", italic=True))}',
                   f'execute if entity @s[tag=ip.b_{bid}] run title @a[distance=..48] title {js(V.grad(b["name"].upper(), V.PAL[V.BOSS_PAL[bid]]["core"], V.PAL[V.BOSS_PAL[bid]]["main"], bold=True))}']
    dp.fn('boss/intro_title', ['title @a[distance=..48] times 10 50 15'] + titles)
    dp.fn('boss/intro_end', [
        'function ip:vfx/boss_big',
        'tag @s remove ip.intro',
        'data modify entity @s NoAI set value 0b',
        'data modify entity @s Invulnerable set value 0b',
        'execute store result score @s ip.hp run data get entity @s Health 10',
        # Brinebeard is hauled onto land toward the angler
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @a if score @s ip.pid = #o ip.t run tag @s add ip.me',
        'execute if entity @s[tag=ip.b_brinebeard] if entity @a[tag=ip.me] run function ip:util/fling',
        'execute if entity @s[tag=ip.b_mossback] if entity @a[tag=ip.me] run function ip:util/fling',
        # the Siren Queen floats: she moves by her own tick, never by mob AI
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run data modify entity @s NoAI set value 1b' for bid in sorted(FLOATERS)] + [
        'tag @a[tag=ip.me] remove ip.me',
    ])
    # Opening: damage taken while tagged ip.open is doubled
    dp.fn('boss/hp_track', [
        'execute store result score #h ip.t run data get entity @s Health 10',
        'execute if entity @s[tag=ip.open] if score #h ip.t < @s ip.hp run function ip:boss/double_dmg',
        'execute if entity @s[tag=ip.b_poseidon] if score #h ip.t < @s ip.hp run function ip:boss/poseidon/guard_dmg',
        # v0.8 Mythic bosses keep half of every hit, like Poseidon
        'execute if entity @s[tag=ip.mythic] if score #h ip.t < @s ip.hp run function ip:boss/mythic_guard',
        'scoreboard players operation @s ip.hp = #h ip.t',
        'execute if score @s ip.phase matches 0 run function ip:boss/phase_check',
    ])
    dp.fn('boss/mythic_guard', [
        'scoreboard players operation #lost ip.t = @s ip.hp',
        'scoreboard players operation #lost ip.t -= #h ip.t',
        'scoreboard players operation #h ip.t = @s ip.hp',
        'scoreboard players operation #lost ip.t /= #2 ip.var',
        'execute if score #lost ip.t matches ..0 run scoreboard players set #lost ip.t 1',
        'scoreboard players operation #h ip.t -= #lost ip.t',
        'execute store result entity @s Health float 0.1 run scoreboard players get #h ip.t',
    ])
    dp.fn('boss/double_dmg', [
        'scoreboard players operation #lost ip.t = @s ip.hp',
        'scoreboard players operation #lost ip.t -= #h ip.t',
        'scoreboard players operation #h ip.t -= #lost ip.t',
        'execute if score #h ip.t matches ..9 run scoreboard players set #h ip.t 10',
        'execute store result entity @s Health float 0.1 run scoreboard players get #h ip.t',
        'particle minecraft:enchanted_hit ~ ~1.5 ~ 0.5 0.6 0.5 0.4 25 force @a[distance=..32]',
        'execute positioned ~ ~1.5 ~ run function ip:vfx/burst/gold',
        'playsound minecraft:entity.player.attack.crit hostile @a ~ ~ ~ 1 0.7',
    ])
    pc = []
    for bid, b in BOSSES.items():
        lim = b['hp'] * b['phase2'] // 10   # health x10 at the phase line
        pc.append(f'execute if entity @s[tag=ip.b_{bid}] if score @s ip.hp matches ..{lim} run function ip:vfx/boss_phase2')
        pc.append(f'execute if entity @s[tag=ip.b_{bid}] if score @s ip.hp matches ..{lim} run function ip:boss/{bid}/phase2')
    dp.fn('boss/phase_check', pc)

    # ---------------------------------------------------------------- death
    dp.fn('boss/die', [
        'tag @s add ip.dying',
        'execute at @s run function ip:boss/say_defeat',
        'scoreboard players set @s ip.cd3 0',
        'data modify entity @s NoAI set value 1b',
        'data modify entity @s Invulnerable set value 1b',
        'tag @s remove ip.open',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:boss/cleanup',
        'title @a[distance=..48] times 5 50 15',
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run title @a[distance=..48] subtitle {js(t(b["name"] + " has been defeated!", "gold"))}'
         for bid, b in BOSSES.items()] + [
        f'title @a[distance=..48] title {js(V.grad("VICTORY", 0xFFF3B0, 0xFFA21F, bold=True))}',
        'function ip:vfx/boss_big',
        'playsound minecraft:ui.toast.challenge_complete hostile @a[distance=..64] ~ ~ ~ 1 1',
        'playsound minecraft:entity.elder_guardian.death hostile @a ~ ~ ~ 1.5 0.8',
    ])
    # removes the boss's attacks, minions and walls; #u = boss uid
    dp.fn('boss/cleanup', [
        'execute as @e[tag=ip.fx] if score @s ip.owner = #u ip.t run kill @s',
        'execute as @e[tag=ip.minion] if score @s ip.owner = #u ip.t run function ip:creature/silent_kill',
        'execute if score @s ip.bslot matches 1.. run function ip:boss/bar_hide',
    ])
    dp.fn('boss/bar_hide', [
        'execute store result storage ip:tmp bb.n int 1 run scoreboard players get @s ip.bslot',
        'function ip:boss/bar_hide_m with storage ip:tmp bb',
        'scoreboard players set @s ip.bslot 0',
    ])
    dp.fn('boss/bar_hide_m', ['$bossbar set ip:boss$(n) visible false', '$bossbar set ip:boss$(n) players'])
    dp.fn('boss/dying', [
        'scoreboard players add @s ip.cd3 1',
        'particle minecraft:poof ~ ~1 ~ 0.6 0.8 0.6 0.05 6 force @a[distance=..48]',
        'execute if entity @s[tag=ip.b_brinebeard] run particle minecraft:large_smoke ~ ~1.5 ~ 0.4 0.6 0.4 0.02 4 force @a[distance=..48]',
        'execute if entity @s[tag=ip.b_matriarch] run particle minecraft:dust{color:[1.0,0.45,0.55],scale:2.0} ~ ~1.5 ~ 1 1 1 0 8 force @a[distance=..48]',
        'execute if entity @s[tag=ip.b_siren_queen] run particle minecraft:note ~ ~2.5 ~ 0.8 0.5 0.8 1 2 force @a[distance=..48]',
        'execute if entity @s[tag=ip.b_leviathan] run function ip:boss/leviathan/dying_tick',
        'execute if entity @s[tag=ip.b_poseidon] run particle minecraft:splash ~ ~3 ~ 1.5 2 1.5 0.3 30 force @a[distance=..48]',
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run function ip:boss/{bid}/dying_tick' for bid, b in BOSSES.items() if b.get('own_dying')] + [
        'execute if score @s ip.cd3 matches 6 positioned ~0.7 ~1.6 ~0.2 run function ip:vfx/boss_burst',
        'execute if score @s ip.cd3 matches 14 positioned ~-0.6 ~2.1 ~-0.4 run function ip:vfx/boss_burst',
        'execute if score @s ip.cd3 matches 22 positioned ~0.2 ~1.0 ~-0.7 run function ip:vfx/boss_burst',
        'execute if score @s ip.cd3 matches 30 positioned ~-0.3 ~2.4 ~0.6 run function ip:vfx/boss_burst',
        'execute if score @s ip.cd3 matches 10 run playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 1 0.8',
        'execute if score @s ip.cd3 matches 25 run playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 1 0.6',
        'tp @s ~ ~-0.02 ~',
        'execute if score @s ip.cd3 matches 40.. run function ip:boss/finish',
    ])
    finish = ['scoreboard players operation #u ip.t = @s ip.uid',
              'particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1 force @a[distance=..64]',
              'particle minecraft:totem_of_undying ~ ~1 ~ 1 1 1 0.5 120 force @a[distance=..64]',
              'function ip:vfx/boss_spawn', 'function ip:vfx/helix/gold']
    for bid in BOSSES:
        finish.append(f'execute if entity @s[tag=ip.b_{bid}] as @a[distance=..64] if score @s ip.bossuid = #u ip.t run function ip:boss/{bid}/reward')
    finish += (['execute if entity @s[tag=ip.mythic] run function ip:mythic/boss_done'] if MYTHIC_SEA else []) + [
               'execute if entity @s[tag=ip.b_leviathan] run function ip:boss/leviathan/remove',
               'execute if entity @s[tag=ip.b_poseidon] run function ip:boss/poseidon/remove',
               ] + [f'execute if entity @s[tag=ip.b_{bid}] run function ip:boss/{bid}/remove' for bid, b in BOSSES.items() if b.get('own_remove')] + [
               'execute on passengers run kill @s', 'function ip:creature/silent_kill']
    dp.fn('boss/finish', finish)
    for bid, b in BOSSES.items():
        dp.fn(f'boss/{bid}/reward', [
            f'loot give @s loot ip:bosses/{bid}',
            'xp add @s 80 points',
            f'advancement grant @s only ip:bestiary/{bid}',
            'scoreboard players reset @s ip.bossuid',
            f'tellraw @s {js([t("✦ ", "gold"), t("You helped defeat ", "gray"), t(b["name"], "red"), t(" and got your own loot!", "gray")])}',
        ])
    # participation: any hit counts (rod weapon lashes too)
    dp.adv('boss/hurt', {
        'criteria': {'h': {'trigger': 'minecraft:player_hurt_entity', 'conditions': {
            'entity': {'type': 'minecraft:entity_properties', 'entity': 'this',
                       'predicate': {'minecraft:entity_tags': {'any_of': ['ip.boss']}}}}}},
        'rewards': {'function': 'ip:boss/on_hurt'}})
    dp.fn('boss/on_hurt', [
        'advancement revoke @s only ip:boss/hurt',
        'scoreboard players operation @s ip.bossuid = @e[tag=ip.boss,sort=nearest,limit=1,distance=..64] ip.uid',
    ])
    # once per second: despawn if everyone left, keep zombies from turning into drowned
    dp.fn('boss/tick_slow', [
        'execute if entity @s[type=minecraft:zombie] run data modify entity @s InWaterTime set value 0',
        'execute if entity @a[distance=..64,gamemode=!spectator] run return run scoreboard players set @s ip.alone 0',
        'scoreboard players add @s ip.alone 1',
        'execute if score @s ip.alone matches 60.. run function ip:boss/leave',
    ])
    dp.fn('boss/leave', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players operation #o ip.t = @s ip.owner',
        'function ip:boss/cleanup',
        # give the angler their Full Tide back
        'execute as @a if score @s ip.pid = #o ip.t run function ip:boss/refund',
    ] + (['execute if entity @s[tag=ip.mythic] run function ip:mythic/boss_left'] if MYTHIC_SEA else []) + [
        'execute if entity @s[tag=ip.b_leviathan] run function ip:boss/leviathan/remove',
        'execute if entity @s[tag=ip.b_poseidon] run function ip:boss/poseidon/remove',
    ] + [f'execute if entity @s[tag=ip.b_{bid}] run function ip:boss/{bid}/remove' for bid, b in BOSSES.items() if b.get('own_remove')] + [
        'execute on passengers run kill @s',
        'function ip:creature/silent_kill',
    ])
    dp.fn('boss/refund', [
        'scoreboard players set @s ip.tide 1000',
        f'tellraw @s {js([t("⚓ ", "dark_aqua"), t("Your boss swam away while you were gone. Your Full Tide is back.", "aqua")])}',
    ])
    # zombies sink in water: keep bosses and sea creatures swimming up toward the surface
    dp.fn('boss/swim', [
        'execute if block ~ ~1.6 ~ minecraft:water run data modify entity @s Motion[1] set value 0.08',
        # wading against a dock or a bank: heave himself up onto it instead of pacing in the water
        'execute if block ~ ~ ~ minecraft:water unless entity @s[nbt={NoAI:1b}] rotated ~ 0 positioned ^ ^ ^0.9 unless block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run return run data modify entity @s Motion[1] set value 0.5',
        'execute if block ~ ~ ~ minecraft:water unless entity @s[nbt={NoAI:1b}] rotated ~ 0 positioned ^ ^ ^0.9 unless block ~ ~1 ~ #ip:passable if block ~ ~2 ~ #ip:passable run data modify entity @s Motion[1] set value 0.5',
    ])


# ====================================================================== Brinebeard
def brinebeard(dp):
    B = 'ip:boss/brinebeard'
    eq = ('equipment:{head:' + prop('brinebeard_face') + ',chest:' + skin('brinebeard', 'chest') +
          ',feet:' + skin('brinebeard', 'feet') +
          ',mainhand:' + prop('anchor') + ',offhand:' + LANTERN + '},' + NO_DROPS + ',' + INVISIBLE.rstrip(','))
    attrs = ('attributes:[{id:"minecraft:max_health",base:250.0d},{id:"minecraft:attack_damage",base:7.0d},'
             '{id:"minecraft:movement_speed",base:0.24d},{id:"minecraft:scale",base:1.8d},'
             '{id:"minecraft:knockback_resistance",base:0.7d},{id:"minecraft:armor",base:10.0d},'
             '{id:"minecraft:follow_range",base:40.0d},{id:"minecraft:spawn_reinforcements",base:0.0d},'
             '{id:"minecraft:step_height",base:1.0d}]')
    dp.fn('boss/brinebeard/spawn', [
        'summon minecraft:zombie ~ ~ ~ {Tags:["ip.sea","ip.boss","ip.b_brinebeard","ip.new"],'
        'CustomName:{text:"Brinebeard",color:"red",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
        'CanPickUpLoot:0b,CanBreakDoors:0b,Health:250.0f,' + attrs + ',' + eq + ',DeathLootTable:"minecraft:empty"}',
        'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
    ])
    dp.fn('boss/brinebeard/tick', [
        'function ip:boss/swim',
        'execute if score @s ip.cd2 matches 1.. run return run function ip:boss/brinebeard/attack',
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        'execute unless entity @a[distance=..28,gamemode=!spectator,gamemode=!creative] run return run scoreboard players set @s ip.cd1 20',
        'function ip:boss/brinebeard/pick',
    ])
    dp.fn('boss/brinebeard/pick', [
        'scoreboard players set @s ip.cd3 0',
        'scoreboard players set #force ip.t 0',
        'execute if entity @s[tag=ip.force3] run scoreboard players set #force ip.t 1',
        'tag @s remove ip.force3',
        'execute if score #force ip.t matches 1 run return run scoreboard players set @s ip.cd2 3',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score @s ip.phase matches 0 if score #r ip.t matches 0..49 run return run scoreboard players set @s ip.cd2 1',
        'execute if score @s ip.phase matches 0 run return run scoreboard players set @s ip.cd2 2',
        'execute if score #r ip.t matches 0..34 run return run scoreboard players set @s ip.cd2 1',
        'execute if score #r ip.t matches 35..69 run return run scoreboard players set @s ip.cd2 2',
        # Boarding Party, unless 4 pirates are already up
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players set #n ip.t 0',
        'execute as @e[tag=ip.c_boarding_pirate,distance=..48] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
        'execute if score #n ip.t matches 4.. run return run scoreboard players set @s ip.cd2 1',
        'scoreboard players set @s ip.cd2 3',
    ])
    dp.fn('boss/brinebeard/attack', [
        'scoreboard players add @s ip.cd3 1',
        'execute if score @s ip.cd2 matches 1 run return run function ip:boss/brinebeard/anchor',
        'execute if score @s ip.cd2 matches 2 run return run function ip:boss/brinebeard/cannon',
        'execute if score @s ip.cd2 matches 3 run return run function ip:boss/brinebeard/boarding',
        'function ip:boss/brinebeard/attack_end',
    ])
    dp.fn('boss/brinebeard/attack_end', [
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.open',
        'scoreboard players set @s ip.cd1 80',
        'execute if score @s ip.phase matches 1 run scoreboard players set @s ip.cd1 55',
    ])
    # ---- Anchor Drop
    dp.fn('boss/brinebeard/anchor', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/brinebeard/anchor_start',
        'execute if score @s ip.cd3 matches 31 run function ip:boss/brinebeard/anchor_stuck',
        'execute if score @s ip.cd3 matches 31..90 run particle minecraft:crit ~ ~2.6 ~ 0.4 0.3 0.4 0.1 3 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 91.. run function ip:boss/brinebeard/anchor_end',
    ])
    dp.fn('boss/brinebeard/anchor_start', announce('Brinebeard', 'Anchor Drop!') + [
        'data modify entity @s NoAI set value 1b',
        'item replace entity @s weapon.mainhand with minecraft:air',
        'playsound minecraft:item.trident.throw hostile @a ~ ~ ~ 1.5 0.5',
        'playsound minecraft:block.chain.break hostile @a ~ ~ ~ 1.5 0.6',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @r[distance=..24,gamemode=!spectator,gamemode=!creative] at @s run function ip:boss/brinebeard/anchor_target',
    ])
    dp.fn('boss/brinebeard/anchor_target', [
        'function ip:fx/circle {s:5.0,s100:500,d:30,p:3}',
        summon_display('ip:anchor', ['ip.fx_life'], '2.6f,2.6f,2.6f', 8.0, ',teleport_duration:5'),
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.k 1',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.age 0',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.owner = #u ip.t',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
    ])
    dp.fn('boss/brinebeard/anchor_fx', [
        'execute if score @s ip.age matches 1..24 run particle minecraft:falling_water ~ ~ ~ 0.4 0.3 0.4 0 3 force @a[distance=..48]',
        'execute if score @s ip.age matches 25 run tp @s ~ ~-6.9 ~',
        'execute if score @s ip.age matches 25 run playsound minecraft:entity.generic.big_fall hostile @a ~ ~ ~ 1 0.6',
        'execute if score @s ip.age matches 95.. run particle minecraft:poof ~ ~0.5 ~ 0.4 0.4 0.4 0.02 10 force @a[distance=..48]',
        'execute if score @s ip.age matches 95.. run kill @s',
    ])
    dp.fn('boss/brinebeard/anchor_slam', [
        'scoreboard players set #base ip.t 110',
        'function ip:util/hit_radius {r:2.6}',
        'execute as @a[distance=..2.6,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:explosion ~ ~0.5 ~ 0.8 0.2 0.8 0 4 force @a[distance=..48]',
        'particle minecraft:cloud ~ ~0.2 ~ 1.2 0.1 1.2 0.1 30 force @a[distance=..48]',
        'playsound minecraft:block.anvil.land hostile @a ~ ~ ~ 1.2 0.5',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.8 1.2',
    ])
    dp.fn('boss/brinebeard/anchor_stuck', shout([t('His anchor is stuck! ', 'gold', bold=True), t('Hit him now for double damage.', 'yellow')]) + [
        'tag @s add ip.open',
        'playsound minecraft:entity.zombie.attack_iron_door hostile @a ~ ~ ~ 1 0.6',
    ])
    dp.fn('boss/brinebeard/anchor_end', [
        'item replace entity @s weapon.mainhand with minecraft:music_disc_far[minecraft:item_model="ip:anchor"]',
        'function ip:boss/brinebeard/attack_end',
    ])
    # ---- Cannon Volley
    dp.fn('boss/brinebeard/cannon', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/brinebeard/cannon_aim',
        'execute if score @s ip.cd3 matches 2..24 run particle minecraft:smoke ~ ~2.2 ~ 0.3 0.2 0.3 0.01 2 force @a[distance=..48]',
        'execute if score @s ip.phase matches 1 if score @s ip.cd3 matches 40 run function ip:boss/brinebeard/cannon_aim2',
        'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 40.. run function ip:boss/brinebeard/attack_end',
        'execute if score @s ip.cd3 matches 70.. run function ip:boss/brinebeard/attack_end',
    ])
    aim = [
        'data modify entity @s NoAI set value 1b',
        'tag @p[distance=..30,gamemode=!spectator,gamemode=!creative] add ip.tgt',
        'execute unless entity @a[tag=ip.tgt] run return 0',
        'rotate @s facing entity @p[tag=ip.tgt] feet',
        'data modify entity @s Rotation[1] set value 0.0f',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute facing entity @p[tag=ip.tgt] feet rotated ~ 0 run function ip:fx/line {w:1.6,l:16.0,h:8.0,l100:1600,d:24,p:6}',
        'execute facing entity @p[tag=ip.tgt] feet rotated ~-22 0 run function ip:fx/line {w:1.6,l:16.0,h:8.0,l100:1600,d:24,p:6}',
        'execute facing entity @p[tag=ip.tgt] feet rotated ~22 0 run function ip:fx/line {w:1.6,l:16.0,h:8.0,l100:1600,d:24,p:6}',
        'tag @a[tag=ip.tgt] remove ip.tgt',
        'playsound minecraft:block.iron_door.close hostile @a ~ ~ ~ 1 0.6',
        'playsound minecraft:item.flintandsteel.use hostile @a ~ ~ ~ 1 0.8',
    ]
    dp.fn('boss/brinebeard/cannon_aim', announce('Brinebeard', 'Cannon Volley!') + aim)
    dp.fn('boss/brinebeard/cannon_aim2', aim)
    dp.fn('boss/brinebeard/cannon_fire', [
        'execute positioned ~ ~1.1 ~ rotated as @s run function ip:fx/proj_spawn_2',
        'particle minecraft:large_smoke ~ ~1 ~ 0.3 0.3 0.3 0.02 8 force @a[distance=..48]',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.9 1.5',
    ])
    dp.fn('boss/brinebeard/cannon_hit', [
        'execute positioned ~-0.7 ~-0.7 ~-0.7 as @a[dx=0.4,dy=0.4,dz=0.4,gamemode=!spectator,gamemode=!creative] run function ip:boss/brinebeard/cannon_player',
        'particle minecraft:explosion ~ ~ ~ 0.3 0.3 0.3 0 2 force @a[distance=..48]',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.8 1.1',
    ])
    dp.fn('boss/brinebeard/cannon_player', [
        'scoreboard players set #base ip.t 90',
        'function ip:util/sea_hit',
    ])
    # ---- Boarding Party (phase 2)
    dirs = [0, 90, 180, 270]
    dp.fn('boss/brinebeard/boarding', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/brinebeard/boarding_start',
        'execute if score @s ip.cd3 matches 22 run function ip:boss/brinebeard/boarding_spawn',
        'execute if score @s ip.cd3 matches 32.. run function ip:boss/brinebeard/attack_end',
    ])
    dp.fn('boss/brinebeard/boarding_start', announce('Brinebeard', 'Boarding Party!') + [
        'data modify entity @s NoAI set value 1b',
        'playsound minecraft:event.raid.horn hostile @a[distance=..64] ~ ~ ~ 2 1.2',
        'scoreboard players operation #u ip.t = @s ip.uid',
    ] + [f'execute rotated {d} 0 positioned ^ ^ ^3.5 run function ip:fx/circle {{s:1.8,s100:180,d:20,p:0}}' for d in dirs])
    dp.fn('boss/brinebeard/boarding_spawn', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players operation #me ip.t = @s ip.owner',
    ] + [f'execute rotated {d} 0 positioned ^ ^ ^3.5 run function ip:boss/brinebeard/pirate' for d in dirs] + [
        'playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 1.5 0.9',
    ])
    dp.fn('boss/brinebeard/pirate', [
        'execute if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run ' + as_minion(summon_cmd('boarding_pirate')),
        'execute as @e[tag=ip.new] run function ip:creature/setup',
        'scoreboard players operation @e[tag=ip.just] ip.owner = #u ip.t',
        'tag @e[tag=ip.just] remove ip.just',
        'particle minecraft:splash ~ ~0.5 ~ 0.3 0.3 0.3 0.1 20 force @a[distance=..48]',
    ])
    dp.fn('boss/brinebeard/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout([t('Brinebeard: ', 'red', bold=True), t('"All hands on deck!"', 'gold')]) + [
        'playsound minecraft:entity.ravager.roar hostile @a[distance=..64] ~ ~ ~ 1.5 0.8',
        # he calls his first boarding party right away
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 10',
        'tag @s add ip.force3',
    ])


# ====================================================================== The Coral Matriarch
def matriarch(dp):
    attrs = ('attributes:[{id:"minecraft:max_health",base:450.0d},{id:"minecraft:attack_damage",base:6.0d},'
             '{id:"minecraft:scale",base:2.9d},{id:"minecraft:knockback_resistance",base:1.0d},'
             '{id:"minecraft:armor",base:6.0d},{id:"minecraft:follow_range",base:40.0d}]')
    eq = 'equipment:{offhand:' + LANTERN + '},drop_chances:{offhand:0.0f}'
    crown = summon_display('ip:matriarch_crown', ['ip.boss_part'], '3.0f,3.0f,3.0f', 0.0)
    dp.fn('boss/matriarch/spawn', [
        'summon minecraft:guardian ~ ~-1 ~ {Tags:["ip.sea","ip.boss","ip.b_matriarch","ip.new"],'
        'CustomName:{text:"The Coral Matriarch",color:"red",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
        'Health:450.0f,' + attrs + ',' + eq + ',DeathLootTable:"minecraft:empty"}',
        'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
        'execute as @e[tag=ip.b_matriarch,tag=ip.intro,sort=nearest,limit=1] at @s run function ip:boss/matriarch/dress',
    ])
    dp.fn('boss/matriarch/dress', [
        crown.replace('"ip.fx",', ''),
        'ride @e[type=minecraft:item_display,tag=ip.new,limit=1] mount @s',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
    ])
    dp.fn('boss/matriarch/tick', [
        # v0.7: she no longer drifts off across the water; past 12 blocks she swims back toward the angler
        'execute unless entity @a[distance=..12,gamemode=!spectator,gamemode=!creative] if entity @a[distance=..48,gamemode=!spectator,gamemode=!creative] facing entity @p[gamemode=!spectator,gamemode=!creative] feet positioned ^ ^ ^0.3 if block ~ ~ ~ minecraft:water if block ~ ~1 ~ #ip:passable run tp @s ~ ~ ~',
        'execute if score @s ip.cd2 matches 1.. run return run function ip:boss/matriarch/attack',
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        'execute unless entity @a[distance=..28,gamemode=!spectator,gamemode=!creative] run return run scoreboard players set @s ip.cd1 20',
        'function ip:boss/matriarch/pick',
    ])
    dp.fn('boss/matriarch/pick', [
        'scoreboard players set @s ip.cd3 0',
        'scoreboard players set #force ip.t 0',
        'execute if entity @s[tag=ip.force3] run scoreboard players set #force ip.t 1',
        'tag @s remove ip.force3',
        'execute if score #force ip.t matches 1 run return run scoreboard players set @s ip.cd2 4',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score @s ip.phase matches 0 if score #r ip.t matches 0..49 run return run scoreboard players set @s ip.cd2 1',
        'execute if score @s ip.phase matches 0 run return run scoreboard players set @s ip.cd2 2',
        'execute if score #r ip.t matches 0..29 run return run scoreboard players set @s ip.cd2 1',
        'execute if score #r ip.t matches 30..59 run return run scoreboard players set @s ip.cd2 2',
        # Coral Wall only if none is up
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players set #n ip.t 0',
        'execute as @e[type=minecraft:marker,tag=ip.wallc] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
        'execute if score #r ip.t matches 60..84 if score #n ip.t matches 0 run return run scoreboard players set @s ip.cd2 3',
        'scoreboard players set #n ip.t 0',
        'execute as @e[tag=ip.c_coral_guard,distance=..48] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
        'execute if score #n ip.t matches ..2 run return run scoreboard players set @s ip.cd2 4',
        'scoreboard players set @s ip.cd2 1',
    ])
    dp.fn('boss/matriarch/attack', [
        'scoreboard players add @s ip.cd3 1',
        'execute if score @s ip.cd2 matches 1 run return run function ip:boss/matriarch/spikes',
        'execute if score @s ip.cd2 matches 2 run return run function ip:boss/matriarch/barrage',
        'execute if score @s ip.cd2 matches 3 run return run function ip:boss/matriarch/wall',
        'execute if score @s ip.cd2 matches 4 run return run function ip:boss/matriarch/guard',
        'execute if score @s ip.cd2 matches 9 run return run function ip:boss/matriarch/exhausted',
        'function ip:boss/matriarch/attack_end',
    ])
    dp.fn('boss/matriarch/attack_end', [
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.open',
        'scoreboard players set @s ip.cd1 70',
        'execute if score @s ip.phase matches 1 run scoreboard players set @s ip.cd1 50',
    ])
    # ---- Coral Spikes: a circle under every nearby player
    dp.fn('boss/matriarch/spikes', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/matriarch/spikes_start',
        'execute if score @s ip.cd3 matches 32.. run function ip:boss/matriarch/attack_end',
    ])
    dp.fn('boss/matriarch/spikes_start', announce('The Coral Matriarch', 'Coral Spikes!') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @a[distance=..24,gamemode=!spectator,gamemode=!creative] at @s run function ip:fx/circle {s:4.2,s100:420,d:26,p:4}',
        'playsound minecraft:block.amethyst_cluster.break hostile @a ~ ~ ~ 1.5 0.6',
    ])
    dp.fn('boss/matriarch/spike_hit', [
        'scoreboard players set #base ip.t 70',
        'function ip:util/hit_radius {r:2.1}',
        'execute as @a[distance=..2.1,gamemode=!spectator,gamemode=!creative] run effect give @s minecraft:poison 3 0',
        summon_display('ip:coral_spike', ['ip.fx_life'], '0.01f,0.01f,0.01f', 0.0),
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.k 2',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new] ip.age 0',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new] ip.owner = #u ip.t',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
        'playsound minecraft:block.pointed_dripstone.break hostile @a ~ ~ ~ 1.2 0.7',
        'particle minecraft:dust{color:[1.0,0.45,0.55],scale:1.5} ~ ~0.5 ~ 0.8 0.5 0.8 0 30 force @a[distance=..48]',
    ])
    dp.fn('boss/matriarch/spike_fx', [
        'execute if score @s ip.age matches 1 run data merge entity @s {start_interpolation:0,interpolation_duration:3,transformation:{scale:[1.8f,2.4f,1.8f]}}',
        'execute if score @s ip.age matches 22 run data merge entity @s {start_interpolation:0,interpolation_duration:6,transformation:{scale:[0.01f,0.01f,0.01f]}}',
        'execute if score @s ip.age matches 29.. run kill @s',
    ])
    # ---- Reef Barrage: she glows for a second, then fires 3 coral shards at every nearby player
    dp.fn('boss/matriarch/barrage', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/matriarch/barrage_start',
        'execute if score @s ip.cd3 matches 2..20 run particle minecraft:dust{color:[1.0,0.45,0.55],scale:1.8} ~ ~2 ~ 1.2 1 1.2 0 6 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 21 run function ip:boss/matriarch/barrage_fire',
        'execute if score @s ip.cd3 matches 30.. run function ip:boss/matriarch/attack_end',
    ])
    dp.fn('boss/matriarch/barrage_start', announce('The Coral Matriarch', 'Reef Barrage!') + [
        'effect give @s minecraft:glowing 2 0 true',
        'playsound minecraft:block.beacon.power_select hostile @a ~ ~ ~ 1.5 1.6',
    ])
    dp.fn('boss/matriarch/barrage_fire', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute positioned ~ ~2 ~ as @a[distance=..24,gamemode=!spectator,gamemode=!creative] run function ip:boss/matriarch/barrage_at',
        'playsound minecraft:entity.guardian.attack hostile @a ~ ~ ~ 1.5 1.4',
    ])
    dp.fn('boss/matriarch/barrage_at', [
        'execute facing entity @s eyes run function ip:fx/proj_spawn_3',
        'execute facing entity @s eyes rotated ~8 ~ run function ip:fx/proj_spawn_3',
        'execute facing entity @s eyes rotated ~-8 ~ run function ip:fx/proj_spawn_3',
    ])
    dp.fn('boss/matriarch/shard_hit', [
        'execute positioned ~-0.6 ~-0.6 ~-0.6 as @a[dx=0.2,dy=0.2,dz=0.2,gamemode=!spectator,gamemode=!creative] run function ip:boss/matriarch/shard_player',
        'particle minecraft:dust{color:[1.0,0.45,0.55],scale:1.2} ~ ~ ~ 0.2 0.2 0.2 0 10 force @a[distance=..48]',
        'playsound minecraft:block.coral_block.break hostile @a ~ ~ ~ 1 1.2',
    ])
    dp.fn('boss/matriarch/shard_player', [
        'scoreboard players set #base ip.t 50',
        'function ip:util/sea_hit',
        'effect give @s minecraft:poison 2 0',
    ])
    # ---- Coral Wall (phase 2): traps one player for 9 seconds, then she is Exhausted
    dp.fn('boss/matriarch/wall', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/matriarch/wall_start',
        'execute if score @s ip.cd3 matches 30.. run function ip:boss/matriarch/attack_end',
    ])
    dp.fn('boss/matriarch/wall_start', announce('The Coral Matriarch', 'Coral Wall!') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @r[distance=..22,gamemode=!spectator,gamemode=!creative] at @s run function ip:boss/matriarch/wall_build',
        'playsound minecraft:block.coral_block.place hostile @a ~ ~ ~ 2 0.5',
        'playsound minecraft:block.beacon.activate hostile @a ~ ~ ~ 1 0.6',
    ])
    blocks = ['fire_coral_block', 'brain_coral_block', 'tube_coral_block', 'horn_coral_block', 'bubble_coral_block']
    wall = [
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.fx","ip.fx_life","ip.wallc","ip.new"]}',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.new] ip.k 4',
    ]
    for i in range(16):
        ang = i * 22.5
        b = blocks[i % len(blocks)]
        wall.append(
            f'execute rotated {ang} 0 positioned ^ ^ ^5 run summon minecraft:block_display ~ ~ ~ '
            f'{{Tags:["ip.fx","ip.fx_life","ip.new"],block_state:"minecraft:{b}",Rotation:[{ang}f,0f],'
            f'brightness:{{sky:15,block:12}},transformation:{{translation:[-1.1f,-3.4f,-0.35f],'
            f'left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],scale:[2.2f,3.2f,0.7f]}}}}')
    wall += [
        'scoreboard players set @e[type=minecraft:block_display,tag=ip.new] ip.k 3',
        'scoreboard players set @e[tag=ip.new] ip.age 0',
        'scoreboard players operation @e[tag=ip.new] ip.owner = #u ip.t',
        'tag @e[tag=ip.new] remove ip.new',
    ]
    dp.fn('boss/matriarch/wall_build', wall)
    dp.fn('boss/matriarch/wall_fx', [
        'execute if score @s ip.age matches 1 run data merge entity @s {start_interpolation:0,interpolation_duration:25,transformation:{translation:[-1.1f,0f,-0.35f]}}',
        'execute if score @s ip.age matches 2..26 run particle minecraft:block_crumble{block_state:"minecraft:sand"} ~ ~0.2 ~ 0.6 0.1 0.6 0 2 force @a[distance=..48]',
        'execute if score @s ip.age matches 200 run data merge entity @s {start_interpolation:0,interpolation_duration:15,transformation:{translation:[-1.1f,-3.4f,-0.35f]}}',
        'execute if score @s ip.age matches 216.. run kill @s',
    ])
    dp.fn('boss/matriarch/wall_core', [
        # players touching the wall from inside are pushed back in and hurt; from outside, pushed out
        'execute if score @s ip.age matches 20..199 as @a[distance=4.1..5.0,gamemode=!spectator,gamemode=!creative] run function ip:boss/matriarch/wall_in',
        'execute if score @s ip.age matches 20..199 as @a[distance=5.01..6.0,gamemode=!spectator,gamemode=!creative] run function ip:boss/matriarch/wall_out',
        'execute if score @s ip.age matches 205.. run function ip:boss/matriarch/wall_done',
    ])
    dp.fn('boss/matriarch/wall_in', [
        'execute at @s facing entity @e[type=minecraft:marker,tag=ip.wallc,sort=nearest,limit=1] feet rotated ~ 0 run tp @s ^ ^ ^0.7',
        'execute if score #t10 ip.var matches 0 run function ip:boss/matriarch/wall_hurt',
    ])
    dp.fn('boss/matriarch/wall_out', [
        'execute at @s facing entity @e[type=minecraft:marker,tag=ip.wallc,sort=nearest,limit=1] feet rotated ~ 0 run tp @s ^ ^ ^-0.7',
        'execute if score #t10 ip.var matches 0 run function ip:boss/matriarch/wall_hurt',
    ])
    dp.fn('boss/matriarch/wall_hurt', [
        'scoreboard players set #base ip.t 30',
        'function ip:util/sea_hit',
        'playsound minecraft:block.sweet_berry_bush.break hostile @a ~ ~ ~ 1 0.8',
    ])
    dp.fn('boss/matriarch/wall_done', [
        'scoreboard players operation #u ip.t = @s ip.owner',
        'execute as @e[tag=ip.b_matriarch] if score @s ip.uid = #u ip.t run function ip:boss/matriarch/exhaust_start',
        'kill @s',
    ])
    dp.fn('boss/matriarch/exhaust_start', [
        'scoreboard players set @s ip.cd2 9',
        'scoreboard players set @s ip.cd3 0',
    ])
    dp.fn('boss/matriarch/exhausted', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/matriarch/exhausted_start',
        'execute if score @s ip.cd3 matches 2..60 run particle minecraft:crit ~ ~2.5 ~ 1 0.5 1 0.1 4 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 61.. run function ip:boss/matriarch/attack_end',
    ])
    dp.fn('boss/matriarch/exhausted_start', shout([t('The Matriarch is exhausted! ', 'gold', bold=True), t('Double damage for 3 seconds.', 'yellow')]) + [
        'data modify entity @s NoAI set value 1b',
        'tag @s add ip.open',
        'playsound minecraft:entity.elder_guardian.hurt hostile @a ~ ~ ~ 1.5 0.6',
    ])
    # ---- Call the Guard
    dp.fn('boss/matriarch/guard', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/matriarch/guard_start',
        'execute if score @s ip.cd3 matches 22 run function ip:boss/matriarch/guard_spawn',
        'execute if score @s ip.cd3 matches 30.. run function ip:boss/matriarch/attack_end',
    ])
    dp.fn('boss/matriarch/guard_start', announce('The Coral Matriarch', 'Call the Guard!') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute rotated 45 0 positioned ^ ^ ^3 run function ip:fx/circle {s:2.0,s100:200,d:20,p:0}',
        'execute rotated 225 0 positioned ^ ^ ^3 run function ip:fx/circle {s:2.0,s100:200,d:20,p:0}',
        'playsound minecraft:entity.elder_guardian.ambient hostile @a ~ ~ ~ 1.5 1',
    ])
    dp.fn('boss/matriarch/guard_spawn', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players operation #me ip.t = @s ip.owner',
        'execute rotated 45 0 positioned ^ ^ ^3 run function ip:boss/matriarch/guard_one',
        'execute rotated 225 0 positioned ^ ^ ^3 run function ip:boss/matriarch/guard_one',
    ])
    dp.fn('boss/matriarch/guard_one', [
        'execute if block ~ ~ ~ #ip:passable run ' + as_minion(summon_cmd('coral_guard')),
        'execute as @e[tag=ip.new] run function ip:creature/setup',
        'scoreboard players operation @e[tag=ip.just] ip.owner = #u ip.t',
        'tag @e[tag=ip.just] remove ip.just',
        'particle minecraft:bubble_column_up ~ ~ ~ 0.4 0.4 0.4 0.1 20 force @a[distance=..48]',
    ])
    dp.fn('boss/matriarch/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout([t('The Coral Matriarch ', 'red', bold=True), t('raises the reef!', 'gold')]) + [
        'playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..64] ~ ~ ~ 1.5 0.6',
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 10',
        'tag @s add ip.force3',
    ])


# ====================================================================== The Siren Queen
SPIN = ['[0f,0f,0f,1f]', '[0f,0.7071f,0f,0.7071f]', '[0f,1f,0f,0f]', '[0f,0.7071f,0f,-0.7071f]']


def siren_queen(dp):
    B = 'ip:boss/siren_queen'
    eq = ('equipment:{head:' + prop('siren_queen_face') + ',chest:' + skin('siren_queen', 'chest') +
          ',feet:' + skin('siren_queen', 'feet') + ',mainhand:' + prop('siren_scepter') + ',offhand:' + LANTERN + '},' +
          NO_DROPS + ',' + INVISIBLE.rstrip(','))
    attrs = ('attributes:[{id:"minecraft:max_health",base:600.0d},{id:"minecraft:attack_damage",base:6.0d},'
             '{id:"minecraft:scale",base:2.0d},{id:"minecraft:knockback_resistance",base:1.0d},'
             '{id:"minecraft:armor",base:8.0d},{id:"minecraft:follow_range",base:40.0d},'
             '{id:"minecraft:spawn_reinforcements",base:0.0d}]')
    ring = summon_display('ip:siren_crystals', ['ip.boss_part', 'ip.sq_ring'], '2.0f,2.0f,2.0f', 0.0,
                          ',teleport_duration:2').replace('translation:[0f,0f,0f]', 'translation:[0f,-2.4f,0f]')
    dp.fn(f'boss/siren_queen/spawn', [
        'summon minecraft:zombie ~ ~1 ~ {Tags:["ip.sea","ip.boss","ip.b_siren_queen","ip.singer","ip.new"],'
        'CustomName:{text:"The Siren Queen",color:"red",bold:true},CustomNameVisible:1b,PersistenceRequired:1b,'
        'NoGravity:1b,Silent:1b,CanPickUpLoot:0b,CanBreakDoors:0b,Health:600.0f,' + attrs + ',' + eq +
        ',DeathLootTable:"minecraft:empty"}',
        'execute as @e[tag=ip.new,tag=ip.boss] at @s run function ip:boss/setup',
        f'execute as @e[tag=ip.b_siren_queen,tag=ip.intro,sort=nearest,limit=1] at @s run function {B}/dress',
    ])
    dp.fn('boss/siren_queen/dress', [
        ring.replace('"ip.fx",', ''),
        'ride @e[type=minecraft:item_display,tag=ip.new,limit=1] mount @s',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
        'scoreboard players set @s ip.spin 0',
        'scoreboard players set @s ip.anim 0',
    ])
    dp.fn('boss/siren_queen/tick', [
        'function ip:boss/siren_queen/spin',
        'function ip:boss/siren_queen/hover',
        'execute if score @s ip.cd2 matches 1.. run return run function ip:boss/siren_queen/attack',
        'function ip:boss/siren_queen/drift',
        'scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 1.. run return 0',
        'execute unless entity @a[distance=..28,gamemode=!spectator,gamemode=!creative] run return run scoreboard players set @s ip.cd1 20',
        'function ip:boss/siren_queen/pick',
    ])
    # her crystal ring turns a quarter every second (twice as fast in phase 2)
    spin = ['scoreboard players add @s ip.spin 1',
            'execute if score @s ip.phase matches 1 run scoreboard players add @s ip.spin 1',
            'execute if score @s ip.spin matches ..19 run return 0',
            'scoreboard players set @s ip.spin 0',
            'scoreboard players add @s ip.anim 1',
            'execute if score @s ip.anim matches 4.. run scoreboard players set @s ip.anim 0']
    for i, q in enumerate(SPIN):
        spin.append(f'execute if score @s ip.anim matches {i} on passengers if entity @s[tag=ip.sq_ring] run '
                    f'data merge entity @s {{start_interpolation:0,interpolation_duration:20,transformation:{{left_rotation:{q}}}}}')
    dp.fn('boss/siren_queen/spin', spin)
    # float 1.5 to 2.5 blocks over whatever is below (water or land) and bob a little
    dp.fn('boss/siren_queen/hover', [
        'execute unless block ~ ~-1.4 ~ #ip:hover_air run return run tp @s ~ ~0.06 ~',
        'execute if block ~ ~-2.4 ~ #ip:hover_air run tp @s ~ ~-0.05 ~',
        'execute if score #t5 ip.var matches 0 run particle minecraft:dripping_water ~ ~0.2 ~ 0.4 0.1 0.4 0 2 force @a[distance=..48]',
    ])
    # glide after the nearest player, keeping 6 to 9 blocks away; always face them
    dp.fn('boss/siren_queen/drift', [
        'execute unless entity @p[distance=..40,gamemode=!spectator,gamemode=!creative] run return 0',
        'execute facing entity @p[gamemode=!spectator,gamemode=!creative] feet run rotate @s ~ 0',
        'execute if entity @p[distance=..9,gamemode=!spectator,gamemode=!creative] unless entity @p[distance=..5.5,gamemode=!spectator,gamemode=!creative] run return 0',
        'execute if entity @p[distance=..5.5,gamemode=!spectator,gamemode=!creative] rotated as @s positioned ^ ^ ^-0.09 if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run return run tp @s ~ ~ ~',
        'execute rotated as @s positioned ^ ^ ^0.14 if block ~ ~ ~ #ip:passable if block ~ ~2 ~ #ip:passable run tp @s ~ ~ ~',
    ])
    dp.fn('boss/siren_queen/pick', [
        'scoreboard players set @s ip.cd3 0',
        'scoreboard players set #force ip.t 0',
        'execute if entity @s[tag=ip.force3] run scoreboard players set #force ip.t 1',
        'tag @s remove ip.force3',
        'execute if score #force ip.t matches 1 run return run scoreboard players set @s ip.cd2 4',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score #r ip.t matches 0..34 run return run scoreboard players set @s ip.cd2 1',
        'execute if score #r ip.t matches 35..64 run return run scoreboard players set @s ip.cd2 2',
        'execute if score @s ip.phase matches 0 run return run scoreboard players set @s ip.cd2 3',
        'execute if score #r ip.t matches 65..84 run return run scoreboard players set @s ip.cd2 3',
        # Chorus: call thralls unless 3 are up
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players set #n ip.t 0',
        'execute as @e[tag=ip.c_siren_thrall,distance=..48] if score @s ip.owner = #u ip.t run scoreboard players add #n ip.t 1',
        'execute if score #n ip.t matches 3.. run return run scoreboard players set @s ip.cd2 1',
        'scoreboard players set @s ip.cd2 4',
    ])
    dp.fn('boss/siren_queen/attack', [
        'scoreboard players add @s ip.cd3 1',
        'execute if score @s ip.cd2 matches 1 run return run function ip:boss/siren_queen/song',
        'execute if score @s ip.cd2 matches 2 run return run function ip:boss/siren_queen/volley',
        'execute if score @s ip.cd2 matches 3 run return run function ip:boss/siren_queen/shriek',
        'execute if score @s ip.cd2 matches 4 run return run function ip:boss/siren_queen/chorus',
        'function ip:boss/siren_queen/attack_end',
    ])
    dp.fn('boss/siren_queen/attack_end', [
        'scoreboard players set @s ip.cd2 0',
        'scoreboard players set @s ip.cd3 0',
        'tag @s remove ip.open',
        'scoreboard players set @s ip.cd1 60',
        'execute if score @s ip.phase matches 1 run scoreboard players set @s ip.cd1 42',
    ])
    # ---- Siren's Song: everyone near her must hold sneak, or be dragged in. She is Breathless after.
    dp.fn('boss/siren_queen/song', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/siren_queen/song_start',
        'execute if score @s ip.cd3 matches 2..40 run function ip:boss/siren_queen/song_fx',
        'execute if score @s ip.cd3 matches 41 run function ip:boss/siren_queen/song_land',
        'execute if score @s ip.cd3 matches 42..101 run particle minecraft:crit ~ ~2.6 ~ 0.6 0.4 0.6 0.1 3 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 102.. run function ip:boss/siren_queen/attack_end',
    ])
    dp.fn('boss/siren_queen/song_start', announce('The Siren Queen', "Siren's Song!", 'light_purple') + [
        'execute as @a[distance=..22,gamemode=!spectator,gamemode=!creative] run function ip:boss/siren_queen/song_mark',
        'playsound minecraft:entity.allay.ambient_without_item hostile @a ~ ~ ~ 2 0.5',
        'playsound minecraft:block.note_block.chime hostile @a ~ ~ ~ 2 0.6',
    ])
    dp.fn('boss/siren_queen/song_mark', [
        'tag @s add ip.sung',
        f'title @s actionbar {js([t("♪ ", "light_purple"), t("HOLD SNEAK", "yellow", bold=True), t(" to resist the Siren Queen's song!", "light_purple"), t(" ♪", "light_purple")])}',
    ])
    dp.fn('boss/siren_queen/song_fx', [
        'particle minecraft:note ~ ~3 ~ 1.5 0.8 1.5 1 4 force @a[distance=..48]',
        'particle minecraft:enchant ~ ~1.5 ~ 3 1 3 1 20 force @a[distance=..48]',
        'execute if score @s ip.cd3 matches 10 run playsound minecraft:block.note_block.chime hostile @a ~ ~ ~ 2 0.8',
        'execute if score @s ip.cd3 matches 20 run playsound minecraft:block.note_block.chime hostile @a ~ ~ ~ 2 1.0',
        'execute if score @s ip.cd3 matches 30 run playsound minecraft:block.note_block.chime hostile @a ~ ~ ~ 2 1.2',
        'execute if score @s ip.cd3 matches 20 as @a[tag=ip.sung] run function ip:boss/siren_queen/song_mark',
    ])
    dp.fn('boss/siren_queen/song_land', [
        'execute as @a[tag=ip.sung,distance=..26] at @s unless predicate ip:sneak_key run function ip:boss/siren_queen/song_pull',
        'execute as @a[tag=ip.sung,distance=..26] at @s if predicate ip:sneak_key run function ip:creature/ab/song_resist',
        'tag @a[tag=ip.sung] remove ip.sung',
        'tag @s add ip.open',
        'playsound minecraft:entity.allay.death hostile @a ~ ~ ~ 2 0.5',
    ] + shout([t('The Queen is Breathless! ', 'gold', bold=True), t('Double damage for 3 seconds.', 'yellow')]))
    dp.fn('boss/siren_queen/song_pull', [
        'tag @s add ip.pulled',
        'scoreboard players set @s ip.pull 14',
        'effect give @s minecraft:slowness 3 1',
        'effect give @s minecraft:nausea 4 0',
        'scoreboard players set #base ip.t 40',
        'function ip:util/sea_hit',
        f'title @s actionbar {js([t("♪ ", "light_purple"), t("The song drags you to her!", "light_purple")])}',
    ])
    # ---- Crystal Volley: a red line to each player (up to 4), then a crystal flies down it
    dp.fn('boss/siren_queen/volley', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/siren_queen/volley_aim',
        'execute if score @s ip.cd3 matches 2..24 run particle minecraft:end_rod ~ ~1.5 ~ 1 0.6 1 0.02 3 force @a[distance=..48]',
        'execute if score @s ip.phase matches 1 if score @s ip.cd3 matches 36 run function ip:boss/siren_queen/volley_aim2',
        'execute if score @s ip.phase matches 0 if score @s ip.cd3 matches 40.. run function ip:boss/siren_queen/attack_end',
        'execute if score @s ip.cd3 matches 70.. run function ip:boss/siren_queen/attack_end',
    ])
    volley = [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute positioned ~ ~-1 ~ as @a[distance=..26,gamemode=!spectator,gamemode=!creative,sort=nearest,limit=4] run function ip:boss/siren_queen/volley_line',
        'playsound minecraft:block.amethyst_block.resonate hostile @a ~ ~ ~ 2 0.8',
    ]
    dp.fn('boss/siren_queen/volley_aim', announce('The Siren Queen', 'Crystal Volley!', 'aqua') + volley)
    dp.fn('boss/siren_queen/volley_aim2', volley)
    # runs as a player, positioned below the queen
    dp.fn('boss/siren_queen/volley_line', [
        'execute facing entity @s feet rotated ~ 0 run function ip:fx/line {w:1.4,l:20.0,h:10.0,l100:2000,d:24,p:12}',
    ])
    dp.fn('boss/siren_queen/crystal_fire', [
        'execute positioned ~ ~1.2 ~ rotated as @s run function ip:fx/proj_spawn_4',
        'playsound minecraft:block.amethyst_block.break hostile @a ~ ~ ~ 1.2 1.4',
    ])
    dp.fn('boss/siren_queen/crystal_hit', [
        'execute positioned ~-0.7 ~-0.7 ~-0.7 as @a[dx=0.4,dy=0.4,dz=0.4,gamemode=!spectator,gamemode=!creative] run function ip:boss/siren_queen/crystal_player',
        'particle minecraft:end_rod ~ ~ ~ 0.3 0.3 0.3 0.1 12 force @a[distance=..48]',
        'playsound minecraft:block.amethyst_cluster.break hostile @a ~ ~ ~ 1 1.2',
    ])
    dp.fn('boss/siren_queen/crystal_player', [
        'scoreboard players set #base ip.t 85',
        'function ip:util/sea_hit',
        'effect give @s minecraft:slowness 2 0',
    ])
    # ---- Tidal Shriek: a circle under everyone, then a geyser
    dp.fn('boss/siren_queen/shriek', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/siren_queen/shriek_start',
        'execute if score @s ip.cd3 matches 36.. run function ip:boss/siren_queen/attack_end',
    ])
    dp.fn('boss/siren_queen/shriek_start', announce('The Siren Queen', 'Tidal Shriek!', 'aqua') + [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @a[distance=..26,gamemode=!spectator,gamemode=!creative] at @s run function ip:fx/circle {s:4.6,s100:460,d:26,p:13}',
        'playsound minecraft:entity.ghast.scream hostile @a ~ ~ ~ 1.2 1.6',
    ])
    dp.fn('boss/siren_queen/geyser', [
        'scoreboard players set #base ip.t 80',
        'function ip:util/hit_radius {r:2.3}',
        'execute as @a[distance=..2.3,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.fx","ip.fx_life","ip.new"]}',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.new] ip.k 5',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.new] ip.age 0',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.new] ip.owner = #u ip.t',
        'tag @e[type=minecraft:marker,tag=ip.new] remove ip.new',
        'playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 1.5 0.6',
        'playsound minecraft:block.bubble_column.upwards_inside hostile @a ~ ~ ~ 2 0.8',
    ])
    dp.fn('boss/siren_queen/geyser_fx', [
        'particle minecraft:splash ~ ~1 ~ 0.6 1.5 0.6 0.2 40 force @a[distance=..48]',
        'particle minecraft:bubble_column_up ~ ~0.5 ~ 0.5 1.5 0.5 0.3 25 force @a[distance=..48]',
        'particle minecraft:cloud ~ ~2.5 ~ 0.5 0.3 0.5 0.05 4 force @a[distance=..48]',
        'execute if score @s ip.age matches 12.. run kill @s',
    ])
    # ---- Chorus of the Abyss (phase 2): three Siren Thralls rise around her
    dp.fn('boss/siren_queen/chorus', [
        'execute if score @s ip.cd3 matches 1 run function ip:boss/siren_queen/chorus_start',
        'execute if score @s ip.cd3 matches 22 run function ip:boss/siren_queen/chorus_spawn',
        'execute if score @s ip.cd3 matches 32.. run function ip:boss/siren_queen/attack_end',
    ])
    dirs = [0, 120, 240]
    dp.fn('boss/siren_queen/chorus_start', announce('The Siren Queen', 'Chorus of the Abyss!', 'light_purple') + [
        'playsound minecraft:entity.allay.ambient_with_item hostile @a[distance=..64] ~ ~ ~ 2 0.5',
        'scoreboard players operation #u ip.t = @s ip.uid',
    ] + [f'execute rotated {d} 0 positioned ^ ^-1 ^4 run function ip:fx/circle {{s:1.8,s100:180,d:20,p:0}}' for d in dirs])
    dp.fn('boss/siren_queen/chorus_spawn', [
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players operation #me ip.t = @s ip.owner',
    ] + [f'execute rotated {d} 0 positioned ^ ^-1 ^4 run function ip:boss/siren_queen/thrall' for d in dirs])
    dp.fn('boss/siren_queen/thrall', [
        'execute if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run ' + as_minion(summon_cmd('siren_thrall')),
        'execute as @e[tag=ip.new] run function ip:creature/setup',
        'scoreboard players operation @e[tag=ip.just] ip.owner = #u ip.t',
        'tag @e[tag=ip.just] remove ip.just',
        'particle minecraft:note ~ ~1.5 ~ 0.4 0.4 0.4 1 6 force @a[distance=..48]',
        'particle minecraft:splash ~ ~0.5 ~ 0.4 0.3 0.4 0.1 20 force @a[distance=..48]',
    ])
    dp.fn('boss/siren_queen/phase2', [
        'scoreboard players set @s ip.phase 1',
        'execute at @s run function ip:boss/trans_start',
        'function ip:boss/bar_name',
    ] + shout([t('The Siren Queen: ', 'red', bold=True), t('"Sing with me, children of the deep!"', 'light_purple')]) + [
        'playsound minecraft:entity.allay.ambient_with_item hostile @a[distance=..64] ~ ~ ~ 2 0.4',
        'execute if score @s ip.cd2 matches 0 run scoreboard players set @s ip.cd1 10',
        'tag @s add ip.force3',
    ])


# ====================================================================== loot
def loot(dp):
    def chest_pool(entries, chance=None, rolls=1):
        p = {'rolls': rolls, 'entries': entries}
        if chance is not None:
            p['condition'] = {'type': 'minecraft:random_chance', 'chance': chance}
        return p
    calling = {'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}
    sys_leviathan.loot(dp, chest_pool, item, book, calling)
    import sys_bosses2
    sys_bosses2.loot(dp, chest_pool, item, book, calling)
    sys_poseidon.loot(dp, chest_pool, item, book, calling)
    dp.loot('bosses/brinebeard', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['brinebeard'] + [
        chest_pool([item('brine_hook', (2, 4))]),
        chest_pool([item('ench_cod', (2, 4))]),
        chest_pool([item('sea_chest', weight=6), item('great_sea_chest', weight=2)], 0.6),
        chest_pool([book('anglers_call', 3, 3), book('tidebreaker', 3, 3), book('brine_skin', 3, 2), book('deep_pull', 2, 2)], 0.4),
        chest_pool([item('shark_tooth')], 0.2),
        chest_pool([item('heart_of_deep')], 0.05),
        chest_pool([calling], 0.04),
    ]})
    dp.loot('bosses/matriarch', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['matriarch'] + [
        chest_pool([item('coral_heart')]),
        chest_pool([item('coral_heart')], 0.35),
        chest_pool([item('reef_scale', (4, 7))]),
        chest_pool([item('ench_salmon', (2, 3))]),
        chest_pool([item('great_sea_chest')], 0.3),
        chest_pool([book('anglers_call', 4, 3), book('tidebreaker', 4, 3), book('brine_skin', 4, 2),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('anglers_call', 5, 1)], 0.45),
        chest_pool([item('prismarine_core', (1, 2))], 0.4),
        chest_pool([item('heart_of_deep')], 0.1),
        chest_pool([calling], 0.08),
        chest_pool([item('will_of_ocean')], 0.03),
    ]})
    dp.loot('bosses/siren_queen', {'type': 'minecraft:chest', 'pools': BOSS_EVERYDAY['siren_queen'] + [
        chest_pool([item('siren_scale', (3, 5))]),
        chest_pool([item('siren_voice')]),
        chest_pool([item('siren_voice')], 0.3),
        chest_pool([item('ench_prismarine', (2, 4))]),
        chest_pool([item('glow_gland')], 0.4),
        chest_pool([item('great_sea_chest')], 0.4),
        chest_pool([book('anglers_call', 5, 3), book('tidebreaker', 5, 3), book('brine_skin', 4, 3),
                    book('sunken_riches', 3, 2), book('current', 3, 2), book('deep_pull', 3, 2)], 0.6),
        chest_pool([item('heart_of_deep')], 0.12),
        chest_pool([calling], 0.1),
        chest_pool([item('will_of_ocean')], 0.04),
    ]})
