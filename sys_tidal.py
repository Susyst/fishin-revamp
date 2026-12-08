"""v0.6: Tidal Waves (a rare catch that sends three waves and a Wave Warden) and booster pearls."""
import math

import sys_vfx as V
from core import js, t
from sys_base import OBJECTIVES
from sys_fx import payload, PAYLOAD_PAL
from sys_creatures import summon_cmd
from items import PEARLS, PEARL_DROPS

OBJECTIVES.update({'ip.tph': 'dummy'})

# ---------------------------------------------------------------- glow presets for the wave
# 66: a soft green ring that marks where it is safe to stand; 67: a column of water light shooting up
V.GLOW[66] = V.G('fx_glow_ring_flat', '7f,1f,7f', 4, 20, 6, bb='fixed')
V.streak_preset(67, 5.5, 1.5, grow=4, hold=3, fade=10)
V.streak_preset(68, 3.2, 0.9, grow=3, hold=2, fade=8)

payload(28, 'ip:tidal/pay_slam')
payload(29, 'ip:tidal/pay_ring')
payload(39, 'ip:tidal/pay_crown')
PAYLOAD_PAL[28] = 'tidal'
PAYLOAD_PAL[29] = 'tidal'
PAYLOAD_PAL[39] = 'gold'

# the rod-tier creatures a wave is made of (three kinds per tier)
WAVE_MOBS = {1: ['sea_walker', 'ink_spitter', 'brine_squid'],
             2: ['reef_stalker', 'drowned_diver', 'puffer_bomb'],
             3: ['deep_lurker', 'siren', 'angler'],
             4: ['thunder_squid', 'storm_rider', 'tempest_eel']}
WAVE_SIZE = {1: 8, 2: 10, 3: 12}   # v0.7.1: 30 creatures in all (playtest: 3 was too few)
SLAM = {1: 70, 2: 95, 3: 125, 4: 160}
RING = {1: 55, 2: 75, 3: 100, 4: 130}

OWNER = '@a[tag=ip.wown,limit=1]'


def title_all(dist, title, sub):
    return [f'title @a[distance=..{dist}] times 5 50 15',
            f'title @a[distance=..{dist}] subtitle {js(sub)}',
            f'title @a[distance=..{dist}] title {js(title)}']


def wave(dp):
    pc = V.PAL['tidal']
    head = V.grad('🌊 TIDAL WAVE', 0xF4FFFF, 0x2FC8F0, bold=True)
    # ---- start: run as the player, positioned at the bobber; #hrod = rod tier
    dp.fn('tidal/start', [
        'execute if entity @e[type=minecraft:marker,tag=ip.tidal] run return fail',
        'scoreboard players set #wave ip.var 1',
        # v0.7.1: a Full Tide is spent on the wave
        'execute if score @s ip.tide matches 1000.. run scoreboard players set @s ip.tide 0',
        'scoreboard players operation #me ip.t = @s ip.pid',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.tidal","ip.tnew"]}',
        'scoreboard players operation #wt ip.t = #hrod ip.t',
        'execute if score #wt ip.t matches ..0 run scoreboard players set #wt ip.t 1',
        'execute if score #wt ip.t matches 5.. run scoreboard players set #wt ip.t 4',
        # v0.8: the boss tiers this angler has cleared make the wave stronger
        'function ip:mythic/cleared',
        'execute as @e[type=minecraft:marker,tag=ip.tnew] run function ip:tidal/init',
        'function ip:tidal/buff_msg',
        f'tellraw @a {js(head + [t(" is rising around ", "gray"), {"selector": "@s", "color": "aqua"}, t("! 30 sea creatures, the Wave Warden, then a Tideborn boss are coming.", "gray")])}',
        'execute as @a at @s run playsound minecraft:entity.elder_guardian.curse hostile @s ~ ~ ~ 0.6 0.6',
        *title_all(64, head, [t('Hold your ground: 3 waves, the Warden, then a Tideborn boss', 'aqua')]),
        'playsound minecraft:item.trident.thunder hostile @a ~ ~ ~ 1.4 0.6',
        'playsound minecraft:ambient.underwater.enter hostile @a ~ ~ ~ 1.5 0.5',
        'function ip:vfx/pillar/tidal',
        'function ip:vfx/shock/tidal',
        'function ip:vfx/big/tidal',
        'return 1',
    ])
    dp.fn('tidal/init', [
        'tag @s remove ip.tnew',
        'scoreboard players operation @s ip.owner = #me ip.t',
        'scoreboard players operation @s ip.tier = #wt ip.t',
        'scoreboard players set @s ip.age 0',
        'scoreboard players set @s ip.tph 0',
        'scoreboard players set @s ip.cd1 60',
        'scoreboard players set @s ip.alone 0',
    ] + [f'execute if score #c{n} ip.t matches 1 run tag @s add ip.wc{n}' for n in range(1, 7)])
    # tells the angler what their cleared tiers add (run as the angler)
    parts = {1: '+15% wave chance', 2: '+1 Cache roll', 3: 'double wave loot', 4: '+15% chance, +1 Cache roll',
             5: 'the Tide Sovereign', 6: 'Mythic Waves'}
    bm = ['execute unless score #c1 ip.t matches 1 unless score #c2 ip.t matches 1 unless score #c3 ip.t matches 1 '
          'unless score #c4 ip.t matches 1 unless score #c5 ip.t matches 1 run return 0',
          f'tellraw @s {js([t("🌊 ", "aqua"), t("Your cleared boss tiers strengthen this wave:", "gray")])}']
    bm += [f'execute if score #c{n} ip.t matches 1 run tellraw @s {js([t("  ✦ ", "dark_aqua"), t(f"Tier {n}: ", "gray"), t(w, "aqua")])}'
           for n, w in parts.items()]
    dp.fn('tidal/buff_msg', bm)

    # ---- every tick, as the wave marker, at it
    dp.fn('tidal/tick', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.tph matches 0 run function ip:tidal/rise_fx',
        'execute if score #t10 ip.var matches 0 run function ip:tidal/churn',
        # countdown to the next wave
        'execute if score @s ip.cd1 matches 1.. run scoreboard players remove @s ip.cd1 1',
        'execute if score @s ip.cd1 matches 0 run function ip:tidal/next',
        # waiting for a wave to be cleared
        'execute if score #t5 ip.var matches 0 if score @s ip.cd1 matches -1 run function ip:tidal/check',
        # gives up after 12 minutes of waves, or when nobody has been near it for 15 seconds
        'execute if score @s ip.age matches 14400.. if score @s ip.tph matches ..3 run return run function ip:tidal/recede',
        'execute if score #t10 ip.var matches 0 unless entity @a[distance=..48,gamemode=!spectator] run scoreboard players add @s ip.alone 1',
        'execute if score #t10 ip.var matches 0 if entity @a[distance=..48,gamemode=!spectator] run scoreboard players set @s ip.alone 0',
        'execute if score @s ip.alone matches 30.. run function ip:tidal/recede',
    ])
    # the wave rising: columns of water light around the spot, a little wider every burst
    rise = ['execute if score @s ip.age matches 1 run function ip:tidal/crest',
            'execute if score @s ip.age matches 25 run function ip:tidal/crest',
            'execute if score @s ip.age matches 50 run function ip:tidal/crest',
            'execute if score @s ip.age matches 12 run playsound minecraft:block.bubble_column.upwards_inside hostile @a ~ ~ ~ 2 0.6',
            'execute if score @s ip.age matches 36 run playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 2 0.5']
    for i, age in enumerate(range(4, 60, 6)):
        r = 2.0 + i * 0.6
        a = i * 0.9
        rise.append(f'execute if score @s ip.age matches {age} positioned ~{V._f(r * math.cos(a))} ~ ~{V._f(r * math.sin(a))} '
                    f'rotated ~ -90 run function ip:tidal/column')
        rise.append(f'execute if score @s ip.age matches {age} positioned ~{V._f(-r * math.cos(a))} ~ ~{V._f(-r * math.sin(a))} '
                    f'rotated ~ -90 run function ip:tidal/column')
    dp.fn('tidal/rise_fx', rise)
    dp.fn('tidal/column', V.glow('tidal', 67, 'main', orient=True) + V.glow('tidal', 68, 'acc', orient=True) + [
        'particle minecraft:splash ~ ~0.4 ~ 0.4 0.3 0.4 0.2 30 force @a[distance=..64]',
        'particle minecraft:bubble_column_up ~ ~0.2 ~ 0.4 0.2 0.4 0.1 12 force @a[distance=..64]',
        f'particle {V.dct(pc["core"], pc["main"], 1.6)} ~ ~1.5 ~ 0.3 1.2 0.3 0 10 force @a[distance=..64]',
    ])
    crest = V.glow('tidal', 5, 'main', 0.1) + V.glow('tidal', 3, 'deep', 0.8) + V.glow('tidal', 9, 'acc', 1.5)
    for i in range(12):
        a = 2 * math.pi * i / 12
        crest.append(f'particle minecraft:splash ~{V._f(6 * math.cos(a))} ~0.3 ~{V._f(6 * math.sin(a))} 0.5 0.2 0.5 0.3 20 force @a[distance=..64]')
    dp.fn('tidal/crest', crest + ['playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 2 0.6'])
    churn = []
    for i in range(8):
        a = 2 * math.pi * i / 8
        churn.append(f'particle minecraft:bubble_column_up ~{V._f(5.5 * math.cos(a))} ~0.2 ~{V._f(5.5 * math.sin(a))} 0.6 0.1 0.6 0.05 4 force @a[distance=..48]')
    churn += ['particle minecraft:splash ~ ~0.3 ~ 4 0.2 4 0.1 30 force @a[distance=..48]',
              f'particle {V.dust(pc["main"], 1.6)} ~ ~0.4 ~ 4 0.3 4 0 12 force @a[distance=..48]']
    dp.fn('tidal/churn', churn)

    # ---- the next wave (or the Warden, or the end)
    dp.fn('tidal/next', [
        'scoreboard players set @s ip.cd1 -1',
        'scoreboard players add @s ip.tph 1',
        # the owner is tagged so the creatures leap at them
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @a if score @s ip.pid = #o ip.t run tag @s add ip.wown',
        f'tag {OWNER} add ip.me',
        'scoreboard players operation #me ip.t = @s ip.owner',
        'scoreboard players operation #hrod ip.t = @s ip.tier',
        'execute if score @s ip.tph matches 1..3 run function ip:tidal/spawn_wave',
        # v0.7.1: the Warden rides in with the last wave, and the Tide's champion comes after it
        'execute if score @s ip.tph matches 3 run function ip:tidal/spawn_warden',
        'execute if score @s ip.tph matches 4 run function ip:tidal/spawn_boss',
        'function ip:creature/clear_just',
        'tag @a remove ip.me',
        'tag @a remove ip.wown',
    ])
    sw = []
    for w, n in WAVE_SIZE.items():
        sw.append(f'execute if score @s ip.tph matches {w} run scoreboard players set #wc ip.t {n}')
        sub = [t(f'Wave {w} of 3', 'aqua', bold=True)]
        sw += [f'execute if score @s ip.tph matches {w} run ' + c for c in title_all(48, [t('🌊', 'aqua')], sub)]
    sw += ['function ip:tidal/spawn_loop',
           'function ip:tidal/crest',
           'playsound minecraft:entity.elder_guardian.ambient hostile @a ~ ~ ~ 1.5 0.7']
    dp.fn('tidal/spawn_wave', sw)
    dp.fn('tidal/spawn_loop', [
        'execute store result entity @s Rotation[0] float 1 run random value 0..359',
        'execute store result score #sr ip.t run random value 0..2',
        'execute store result score #sd ip.t run random value 0..2',
        'execute if score #sd ip.t matches 0 rotated as @s rotated ~ 0 positioned ^ ^ ^3.5 run function ip:tidal/spawn_one',
        'execute if score #sd ip.t matches 1 rotated as @s rotated ~ 0 positioned ^ ^ ^5 run function ip:tidal/spawn_one',
        'execute if score #sd ip.t matches 2 rotated as @s rotated ~ 0 positioned ^ ^ ^6.5 run function ip:tidal/spawn_one',
        'scoreboard players remove #wc ip.t 1',
        'execute if score #wc ip.t matches 1.. run function ip:tidal/spawn_loop',
    ])
    one = []
    for tier, mobs in WAVE_MOBS.items():
        for i, cid in enumerate(mobs):
            one.append(f'execute if score #hrod ip.t matches {tier} if score #sr ip.t matches {i} run {summon_cmd(cid)}')
    one += ['tag @e[tag=ip.new] add ip.wmob',
            # v0.8 tier 3 cleared: wave creatures drop their loot twice
            'execute if entity @s[tag=ip.wc3] as @e[tag=ip.new] run function ip:tidal/x2_loot',
            'execute as @e[tag=ip.new] run function ip:creature/setup',
            'execute rotated ~ -90 run function ip:tidal/column']
    dp.fn('tidal/spawn_one', one)
    x2 = []
    for cid in sorted({c for ms in WAVE_MOBS.values() for c in ms}):
        x2.append(f'execute if entity @s[tag=ip.c_{cid}] run return run data modify entity @s DeathLootTable set value "ip:creatures/x2/{cid}"')
        dp.loot(f'creatures/x2/{cid}', {'type': 'minecraft:entity', 'pools': [
            {'rolls': 2, 'entries': [{'type': 'minecraft:loot_table', 'value': f'ip:creatures/{cid}'}]}]})
    dp.fn('tidal/x2_loot', x2)
    # v0.8 tier 5 cleared (Poseidon): the Tide Sovereign comes instead of the Warden
    warden = [f'execute unless entity @s[tag=ip.wc5] if score #hrod ip.t matches {n} run {summon_cmd(f"wave_warden_{n}")}' for n in range(1, 5)]
    warden += [f'execute if entity @s[tag=ip.wc5] if score #hrod ip.t matches {n} run {summon_cmd(f"tide_sovereign_{n}")}' for n in range(1, 5)]
    wname = V.grad('★ WAVE WARDEN ★', 0xF4FFFF, 0x2FC8F0, bold=True)
    warden += ['tag @e[tag=ip.new] add ip.wmob',
               'execute as @e[tag=ip.new] run function ip:creature/setup',
               *title_all(64, wname, [t('The last wave brings its keeper', 'aqua')]),
               'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 2 0.5',
               'playsound minecraft:entity.warden.emerge hostile @a ~ ~ ~ 1.4 1.2',
               'function ip:vfx/pillar/tidal', 'function ip:vfx/shock/tidal', 'function ip:tidal/crest',
               'execute rotated ~ -90 run function ip:tidal/column',
               'execute unless entity @s[tag=ip.wc5] run function ip:vfx/label/tidal_warden',
               'execute if entity @s[tag=ip.wc5] run function ip:vfx/label/tidal_sovereign',
               'execute if entity @s[tag=ip.wc5] run function ip:vfx/pillar/gold']
    V.label('tidal_warden', wname)
    dp.fn('tidal/spawn_warden', warden)
    sname = V.grad('♛ TIDE SOVEREIGN ♛', 0xFFF6C8, 0x2FC8F0, bold=True)
    V.label('tidal_sovereign', sname)
    # every 5 ticks while a wave is out: is it cleared?
    dp.fn('tidal/check', [
        'execute if entity @e[tag=ip.wmob] run return 0',
        'execute if entity @e[tag=ip.wboss] run return 0',
        # the Tideborn boss was beaten (boss/finish sets phase 5), or it swam off
        'execute if score @s ip.tph matches 5.. run return run function ip:tidal/victory',
        'execute if score @s ip.tph matches 4 run return run function ip:tidal/recede',
        'scoreboard players set @s ip.cd1 60',
        f'execute if score @s ip.tph matches 3 run tellraw @a[distance=..64] {js([t("🌊 ", "aqua"), t("The sea goes still... ", "gray"), t("something huge is rising with the tide.", "gold")])}',
        'execute if score @s ip.tph matches 3 run return run playsound minecraft:entity.elder_guardian.curse hostile @a[distance=..64] ~ ~ ~ 1.4 0.5',
        f'tellraw @a[distance=..64] {js([t("🌊 ", "aqua"), t("The wave breaks... ", "gray"), t("the next one is coming.", "aqua")])}',
        'playsound minecraft:block.beacon.power_select hostile @a[distance=..64] ~ ~ ~ 1 1.4',
        'function ip:vfx/shock/tidal',
    ])
    dp.fn('tidal/victory', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @a if score @s ip.pid = #o ip.t run tag @s add ip.wown',
        f'tellraw @a {js([t("🌊 ", "aqua"), {"selector": "@a[tag=ip.wown]", "color": "aqua"}, t(" broke the Tidal Wave!", "gray")])}',
        f'execute as @a[tag=ip.wown] at @s run function ip:tidal/reward',
        # v0.8 tiers 2 and 4 cleared: an extra roll of Tidal Cache loot each
        'execute if entity @s[tag=ip.wc2] as @a[tag=ip.wown] run loot give @s loot ip:chests/tidal_cache',
        'execute if entity @s[tag=ip.wc4] as @a[tag=ip.wown] run loot give @s loot ip:chests/tidal_cache',
        'tag @a remove ip.wown',
        'playsound minecraft:ui.toast.challenge_complete hostile @a[distance=..64] ~ ~ ~ 1 1',
        'function ip:vfx/pillar/tidal', 'function ip:vfx/big/tidal', 'function ip:tidal/crest',
        'function ip:tidal/end',
    ])
    dp.fn('tidal/reward', [
        'experience add @s 60 points',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score #r ip.t matches ..34 run loot give @s loot ip:chests/tidal_pearl',
        'scoreboard players add @s ip.tide 50',
    ])
    dp.fn('tidal/recede', [
        f'tellraw @a[distance=..96] {js([t("🌊 ", "aqua"), t("The Tidal Wave receded into the sea.", "gray")])}',
        'execute as @e[tag=ip.wmob] run function ip:creature/silent_kill',
        'execute as @e[tag=ip.wboss] at @s run function ip:boss/leave',
        'playsound minecraft:ambient.underwater.exit hostile @a[distance=..64] ~ ~ ~ 1.4 0.6',
        'function ip:tidal/end',
    ])
    # ---- v0.7.1: the end of the wave is the rod tier's boss, risen with the tide (stronger, drops a Tideborn Pearl)
    tname = V.grad('✦ TIDEBORN ✦', 0xFFF6C8, 0x2FC8F0, bold=True)
    dp.fn('tidal/spawn_boss', [
        'scoreboard players set #tb ip.t 1',
        'scoreboard players set #won ip.t 0',
        'function ip:boss/spawn_for_tier',
        'scoreboard players set #tb ip.t 0',
        *title_all(64, tname, [t('The Tidal Wave brings its champion', 'aqua')]),
    ])
    # as the boss, in boss/setup: half again its health, and its attacks hit a third harder (util/sea_hit)
    dp.fn('tidal/tideborn', [
        'tag @s add ip.tideborn',
        'tag @s add ip.wboss',
        'attribute @s minecraft:max_health modifier add ip:tideborn 0.5 add_multiplied_total',
        'execute store result entity @s Health float 1 run attribute @s minecraft:max_health get',
    ])
    # as each player who fought it, when it dies
    dp.fn('tidal/tideborn_reward', [
        'loot give @s loot ip:items/boost_tideborn',
        f'tellraw @s {js([t("✦ ", "gold"), t("The Tideborn boss left a ", "gray"), t("Tideborn Pearl", "gold", bold=True), t("!", "gray")])}',
        'playsound minecraft:ui.toast.challenge_complete player @s ~ ~ ~ 0.8 1.3',
    ])
    dp.fn('tidal/tideborn_won', ['execute as @e[type=minecraft:marker,tag=ip.tidal] run scoreboard players set @s ip.tph 5'])
    dp.fn('tidal/end', ['scoreboard players set #wave ip.var 0', 'kill @s'])
    # a lost wave marker (killed some other way) must not block waves forever
    dp.fn('tidal/watch', ['execute unless entity @e[type=minecraft:marker,tag=ip.tidal] run scoreboard players set #wave ip.var 0'])

    # ---- the Tidal Cache opening (as the chest display)
    dp.fn('tidal/cache_pop', [
        'function ip:vfx/pillar/tidal', 'function ip:vfx/big/tidal', 'function ip:vfx/shock/tidal',
        'particle minecraft:splash ~ ~0.3 ~ 0.6 0.4 0.6 0.4 80 force @a[distance=..48]',
        'playsound minecraft:entity.player.splash.high_speed player @a ~ ~ ~ 1 0.8',
        'playsound minecraft:ui.toast.challenge_complete player @a ~ ~ ~ 0.7 1.3',
        f'execute as @a if score @s ip.pid = #o ip.t run tellraw @a {js([t("🌊 ", "aqua"), {"selector": "@s", "color": "aqua"}, t(" opened a ", "gray"), t("Tidal Cache", "dark_aqua", bold=True), t("!", "gray")])}',
    ])

    # ---- the Wave Warden (every 5 ticks, as it): alternates a close slam and a wide ring of foam
    dp.fn('tidal/warden_ab', [
        'scoreboard players add @s ip.cd1 1',
        f'particle {V.dust(pc["main"], 1.4)} ~ ~1.6 ~ 0.6 0.8 0.6 0 4 force @a[distance=..32]',
        'particle minecraft:dripping_water ~ ~2 ~ 0.6 0.6 0.6 0 4 force @a[distance=..32]',
        'execute if score @s ip.cd1 matches ..14 run return 0',
        'execute unless entity @a[distance=..14,gamemode=!spectator,gamemode=!creative] run return 0',
        'scoreboard players set @s ip.cd1 0',
        'scoreboard players operation #u ip.t = @s ip.uid',
        # v0.8 the Tide Sovereign: every third attack is Crown Surge
        'execute if entity @s[tag=ip.sovereign] run scoreboard players add @s ip.cd2 1',
        'execute if entity @s[tag=ip.sovereign] if score @s ip.cd2 matches 3.. run return run function ip:tidal/crown_surge',
        'execute if entity @s[tag=ip.walt] run return run function ip:tidal/warden_ring',
        'function ip:tidal/warden_slam',
    ])
    dp.fn('tidal/warden_slam', [
        'tag @s add ip.walt',
        'function ip:fx/circle {s:9.0,s100:900,d:24,p:28}',
        'playsound minecraft:entity.ravager.roar hostile @a ~ ~ ~ 1 1.4',
        'playsound minecraft:block.beacon.activate hostile @a ~ ~ ~ 1 0.7',
        'function ip:vfx/charge/tidal',
    ])
    dp.fn('tidal/warden_ring', [
        'tag @s remove ip.walt',
        'function ip:fx/circle {s:18.0,s100:1800,d:30,p:29}',
        # where it is safe: right up close
        *V.glow('heal', 66, 'main', 0.12),
        f'tellraw @a[distance=..20] {js([t("Wave Warden: ", "dark_aqua", bold=True), t("Drown in the undertow!", "aqua")])}',
        'playsound minecraft:entity.elder_guardian.ambient hostile @a ~ ~ ~ 1.4 0.8',
        'function ip:vfx/charge/tidal',
    ])
    # gold rings under every player near it fill; when they do, a column of crowned water bursts up
    dp.fn('tidal/crown_surge', [
        'scoreboard players set @s ip.cd2 0',
        'execute as @a[distance=..18,gamemode=!spectator,gamemode=!creative,limit=4,sort=nearest] at @s run function ip:fx/circle {s:5.0,s100:500,d:28,p:39}',
        f'tellraw @a[distance=..20] {js([t("Tide Sovereign: ", "gold", bold=True), t("Kneel beneath the crown of the sea!", "aqua")])}',
        'playsound minecraft:block.beacon.power_select hostile @a ~ ~ ~ 1.4 0.6',
        'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 1 1.2',
        'function ip:vfx/charge/gold',
    ])
    dp.fn('tidal/pay_crown', [
        'scoreboard players set #base ip.t 90',
        'execute if entity @e[tag=ip.atkm,tag=ip.c_tide_sovereign_2] run scoreboard players set #base ip.t 120',
        'execute if entity @e[tag=ip.atkm,tag=ip.c_tide_sovereign_3] run scoreboard players set #base ip.t 150',
        'execute if entity @e[tag=ip.atkm,tag=ip.c_tide_sovereign_4] run scoreboard players set #base ip.t 190',
        'function ip:util/hit_radius {r:2.6}',
        'execute as @a[distance=..2.6,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'execute rotated ~ -90 run function ip:tidal/column',
        'function ip:vfx/pillar/gold',
        'playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 1.6 0.7',
        'playsound minecraft:block.bell.resonate hostile @a ~ ~ ~ 0.8 1.4',
    ])
    slam = ['scoreboard players set #base ip.t 70']
    ring = ['scoreboard players set #base ip.t 55']
    for n in range(2, 5):
        slam.append(f'execute if entity @e[tag=ip.atkm,tag=ip.c_wave_warden_{n}] run scoreboard players set #base ip.t {SLAM[n]}')
        ring.append(f'execute if entity @e[tag=ip.atkm,tag=ip.c_wave_warden_{n}] run scoreboard players set #base ip.t {RING[n]}')
    dp.fn('tidal/pay_slam', slam + [
        'function ip:util/hit_radius {r:4.5}',
        'execute as @a[distance=..4.5,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:splash ~ ~0.4 ~ 2 0.3 2 0.4 120 force @a[distance=..48]',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 1 1.4',
    ])
    dp.fn('tidal/pay_ring', ring + [
        'execute as @a[distance=3.5..9,gamemode=!spectator,gamemode=!creative] run function ip:util/sea_hit',
        'execute as @a[distance=3.5..9,gamemode=!spectator,gamemode=!creative] run effect give @s minecraft:slowness 3 2',
        'function ip:tidal/foam_ring',
        'playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 2 0.5',
    ])
    foam = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        foam.append(f'particle minecraft:splash ~{V._f(6.5 * math.cos(a))} ~0.3 ~{V._f(6.5 * math.sin(a))} 1 0.3 1 0.3 16 force @a[distance=..48]')
    dp.fn('tidal/foam_ring', foam + V.glow('tidal', 5, 'acc', 0.15))

    # ---- operator test helper: a Tidal Wave 6 blocks in front of you (rod tier from your held rod, else 1)
    dp.fn('admin/tidal_wave', [
        'scoreboard players set #rt ip.t 0',
        'function ip:fish/rodtier',
        'scoreboard players operation #hrod ip.t = #rt ip.t',
        'execute positioned ^ ^ ^6 run function ip:tidal/start',
    ])


# ---------------------------------------------------------------- booster pearls
ATTR = {'sharp': ('minecraft:attack_damage', 2.0), 'swift': ('minecraft:attack_speed', 0.3), 'vital': ('minecraft:max_health', 2.0),
        'tideborn': ('minecraft:max_health', 2.0)}
STAT_MAIN = {'sharp': [('ss', 4)], 'swift': [('cdr', 3)], 'guard': [('sw', 3)], 'tide': [('scc', 2), ('tg', 8)], 'lucky': [('trc', 1)],
             'tideborn': [('sw', 4), ('tg', 8)]}
STAT_ARMOR = {'guard': [('sw', 3)], 'tide': [('scc', 2), ('tg', 8)], 'lucky': [('trc', 1)], 'tideborn': [('sw', 4), ('tg', 8)]}
SLOTS = {'off': 'weapon.offhand', 'main': 'weapon.mainhand'}


def cd(slot, nbt):
    return f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{{nbt}}}}}]'


def boosters(dp):
    for k, (name, rar, col, eff, weapons_only) in PEARLS.items():
        for n in range(1, 4):
            for h in ('hand', 'armor'):
                if weapons_only and h == 'armor':
                    continue
                fns = [{'type': 'minecraft:set_custom_data', 'tag': f'{{ip:{{bst:"1",bn:"{n}",bp{n}:"{k}"}}}}'}]
                if k in ATTR:
                    attr, amt = ATTR[k]
                    fns.append({'type': 'minecraft:set_attributes', 'replace': False, 'modifiers': [
                        {'attribute': attr, 'id': f'ip:boost_{n}', 'amount': amt, 'operation': 'add_value',
                         'slot': 'mainhand' if h == 'hand' else 'armor'}]})
                fns.append({'type': 'minecraft:set_lore', 'mode': 'append', 'lore': [
                    {'text': f'◆ {name}: {eff}', 'color': col, 'italic': False}]})
                dp.modifier(f'boost/{k}_{n}_{h}', fns)
        dp.adv(f'boost/use_{k}', {
            'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
                'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': f'boost_{k}'}}}}}}},
            'rewards': {'function': f'ip:boost/use_{k}'}})
        # the pearl was in one hand, so the gear is in the other one
        dp.fn(f'boost/use_{k}', [
            f'advancement revoke @s only ip:boost/use_{k}',
            f'execute if items entity @s weapon.offhand *[minecraft:max_damage] run return run function ip:boost/{k}_off',
            f'execute if items entity @s weapon.mainhand *[minecraft:max_damage] run return run function ip:boost/{k}_main',
            f'loot give @s loot ip:items/boost_{k}',
            f'tellraw @s {js([t("◆ ", "aqua"), t("Hold the pearl in your main hand and a weapon, rod, tool or armor piece in your off hand.", "gray")])}',
        ])
        for hk, slot in SLOTS.items():
            body = [
                'scoreboard players set #bn ip.t 1',
                cd(slot, 'bn:"1"') + ' run scoreboard players set #bn ip.t 2',
                cd(slot, 'bn:"2"') + ' run scoreboard players set #bn ip.t 3',
                cd(slot, 'bn:"3"') + f' run return run function ip:boost/full_{k}',
                'scoreboard players set #arm ip.t 0',
                f'execute if items entity @s {slot} *[minecraft:equippable] run scoreboard players set #arm ip.t 1',
            ]
            if weapons_only:
                body.append(f'execute if score #arm ip.t matches 1 run return run function ip:boost/no_armor_{k}')
            for n in range(1, 4):
                body.append(f'execute if score #bn ip.t matches {n} if score #arm ip.t matches 0 run item modify entity @s {slot} ip:boost/{k}_{n}_hand')
                if not weapons_only:
                    body.append(f'execute if score #bn ip.t matches {n} if score #arm ip.t matches 1 run item modify entity @s {slot} ip:boost/{k}_{n}_armor')
            dp.fn(f'boost/{k}_{hk}', body + ['function ip:boost/fx'])
        dp.fn(f'boost/full_{k}', [
            f'loot give @s loot ip:items/boost_{k}',
            f'tellraw @s {js([t("◆ ", "red"), t("That item already holds 3 pearls.", "gray")])}',
            'playsound minecraft:block.note_block.bass player @s ~ ~ ~ 1 0.6',
        ])
        if weapons_only:
            dp.fn(f'boost/no_armor_{k}', [
                f'loot give @s loot ip:items/boost_{k}',
                f'tellraw @s {js([t("◆ ", "red"), t("This pearl only sets into weapons, rods and tools.", "gray")])}',
                'playsound minecraft:block.note_block.bass player @s ~ ~ ~ 1 0.6',
            ])
    dp.fn('boost/fx', [
        f'tellraw @s {js([t("◆ ", "aqua"), t("The pearl sets into your gear ", "gray"), t("(", "dark_gray"), {"score": {"name": "#bn", "objective": "ip.t"}, "color": "aqua"}, t("/3)", "dark_gray")])}',
        'playsound minecraft:block.amethyst_block.chime player @a ~ ~ ~ 1 0.8',
        'playsound minecraft:block.smithing_table.use player @a ~ ~ ~ 0.8 1.4',
        'playsound minecraft:block.amethyst_block.resonate player @a ~ ~ ~ 1 1.2',
        'execute anchored eyes positioned ^ ^-0.3 ^0.8 run function ip:vfx/burst/tidal',
    ])
    # stats from pearls (called by stats/calc, as the player): main hand (not armour held in it) and the 4 armour slots
    st = ['execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{bst:"1"}}] '
          'unless items entity @s weapon.mainhand *[minecraft:equippable] run function ip:boost/st_main']
    main = []
    for n in range(1, 4):
        for k, sv in STAT_MAIN.items():
            for stat, v in sv:
                main.append(cd('weapon.mainhand', f'bp{n}:"{k}"') + f' run scoreboard players add @s ip.{stat} {v}')
    dp.fn('boost/st_main', main)
    for part in ('head', 'chest', 'legs', 'feet'):
        slot = f'armor.{part}'
        st.append(cd(slot, 'bst:"1"') + f' run function ip:boost/st_{part}')
        body = []
        for n in range(1, 4):
            for k, sv in STAT_ARMOR.items():
                for stat, v in sv:
                    body.append(cd(slot, f'bp{n}:"{k}"') + f' run scoreboard players add @s ip.{stat} {v}')
        dp.fn(f'boost/st_{part}', body)
    dp.fn('boost/stats', st)


def build(dp):
    wave(dp)
    boosters(dp)
    cache_loot(dp)


def cache_loot(dp):
    from sys_creatures import item, vitem, book

    def p(entries, rolls=1, chance=None):
        d = {'rolls': rolls, 'entries': entries}
        if chance is not None:
            d['condition'] = {'type': 'minecraft:random_chance', 'chance': chance}
        return d

    def w(e, weight):
        e = dict(e)
        e['weight'] = weight
        return e

    pearls = [w(item(f'boost_{k}'), 2 if PEARLS[k][1] == 'epic' else 3) for k in PEARL_DROPS]
    dp.loot('chests/tidal_pearl', {'type': 'minecraft:chest', 'pools': [p(pearls)]})
    dp.loot('chests/tidal_cache', {'type': 'minecraft:chest', 'pools': [
        p(pearls, rolls={'type': 'minecraft:uniform', 'min': 1, 'max': 2}),
        p([w(book('treasure_sense', 2), 3), w(book('treasure_sense', 3), 1), w(book('chest_magnet', 1), 3),
           w(book('chest_magnet', 2), 1), w(book('bountiful', 1), 3), w(book('bountiful', 2), 1),
           w(book('seastride', 1), 3), w(book('seastride', 2), 2), w(book('anglers_call', 5), 1),
           w(book('tidebreaker', 5), 1), w(book('sunken_riches', 3), 2)], rolls=2),
        p([w(item('heart_of_deep'), 3), w(item('ench_prismarine', (1, 3)), 4), w(item('ench_ink', (1, 3)), 4),
           w(item('prismarine_core'), 3), w(item('glow_gland', (1, 2)), 3), w(item('storm_core'), 1),
           w(vitem('diamond', (2, 5)), 3), w(vitem('heart_of_the_sea'), 1), w(item('great_sea_chest'), 2)], rolls=2),
        p([{'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}], chance=0.15),
        p([item('will_of_ocean')], chance=0.05)]})
