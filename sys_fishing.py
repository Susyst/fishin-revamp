"""Fishing: hook outcomes, catches, Tide, treasure chests, the Struggle and the HUD."""
import json
import os
import sys_vfx as V
from core import MYTHIC_SEA, NS, js, t, snbt, score_cond
from items import ITEMS

FULL = 1000
STAGES = [(0, 'Low Tide', 'gray'), (250, 'Rising Tide', 'aqua'), (500, 'High Tide', 'blue'),
          (750, 'Surging Tide', 'dark_aqua'), (1000, 'FULL TIDE', 'gold')]


def hook(dp):
    dp.fn('fish/hook_init', [
        'tag @s add ip.hk',
        'scoreboard players set #o ip.t 0',
        'scoreboard players set #rt ip.t 0',
        'execute on origin run scoreboard players operation #o ip.t = @s ip.pid',
        'execute on origin run function ip:fish/rodtier',
        'scoreboard players operation @s ip.owner = #o ip.t',
        'scoreboard players operation @s ip.hrod = #rt ip.t',
        'execute store result score @s ip.r1 run random value 0..999',
        'execute store result score @s ip.r2 run random value 0..999',
        'execute store result score @s ip.r3 run random value 0..999',
        'scoreboard players set @s ip.out 0',
    ])
    # rod tier of the rod that cast this bobber (main hand first, like vanilla)
    dp.fn('fish/rodtier', [
        'execute if items entity @s weapon.mainhand minecraft:fishing_rod run return run function ip:fish/rodtier_main',
        'execute if items entity @s weapon.offhand minecraft:fishing_rod run function ip:fish/rodtier_off',
    ])
    for hand, slot in [('main', 'weapon.mainhand'), ('off', 'weapon.offhand')]:
        dp.fn(f'fish/rodtier_{hand}', [
            f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{rod:"1"}}}}] run scoreboard players set #rt ip.t 1',
            f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{rod:"2"}}}}] run scoreboard players set #rt ip.t 2',
            f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{rod:"3"}}}}] run scoreboard players set #rt ip.t 3',
            f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{rod:"4"}}}}] run scoreboard players set #rt ip.t 4',
            f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{rod:"5"}}}}] run scoreboard players set #rt ip.t 5',
        ] + ([f'execute if items entity @s {slot} *[minecraft:custom_data~{{ip:{{rod:"6"}}}}] run scoreboard players set #rt ip.t 6']
             if MYTHIC_SEA else []))
    dp.fn('fish/hook_tick', [
        'function ip:fish/cur_tick',
        'execute unless entity @s[tag=ip.held] run function ip:fish/bite_watch',
        'execute if score @s ip.hrod matches ..0 run return 0',
        'scoreboard players set #found ip.t 0',
        'execute on origin run function ip:fish/hook_read',
        'execute if score #found ip.t matches 0 run return 0',
        'function ip:fish/decide',
    ])
    bite(dp)
    dp.fn('fish/hook_read', [
        'scoreboard players set #found ip.t 1',
        'scoreboard players operation #scc ip.t = @s ip.scc',
        'scoreboard players operation #trc ip.t = @s ip.trc',
        'scoreboard players operation #cmag ip.t = @s ip.cmag',
        'scoreboard players operation #tide ip.t = @s ip.tide',
        'scoreboard players set #sg ip.t 0',
        'execute if score @s ip.sg matches 1.. run scoreboard players set #sg ip.t 1',
        'function ip:mythic/wave_odds',
        'scoreboard players set #nb ip.t 0',
        'execute if entity @e[tag=ip.boss,distance=..64] run scoreboard players set #nb ip.t 1',
        'execute if entity @e[type=minecraft:marker,tag=ip.tidal,distance=..64] run scoreboard players set #nb ip.t 1',
    ])
    dp.fn('fish/stage', [
        'scoreboard players set #stage ip.t 0',
        'execute if score #tide ip.t matches 250.. run scoreboard players set #stage ip.t 1',
        'execute if score #tide ip.t matches 500.. run scoreboard players set #stage ip.t 2',
        'execute if score #tide ip.t matches 750.. run scoreboard players set #stage ip.t 3',
    ])
    dp.fn('fish/decide', [
        'scoreboard players set @s ip.out 0',
        # a player in the middle of a Struggle only gets normal catches
        'execute if score #sg ip.t matches 1 run return 0',
        'function ip:fish/stage',
        # v0.7.1: Full Tide starts a Tidal Wave (30 creatures, then a Tideborn boss); one wave in the world at a time
        'execute if score #tide ip.t matches 1000.. unless score #wave ip.var matches 1.. run return run scoreboard players set @s ip.out 8',
        # v0.6 Tidal Wave: 0.7% of casts from Tide stage 3 up, one wave in the world at a time
        # v0.8: tiers 1 and 4 cleared each make waves ~15% more likely (#wv = the lowest roll that wins)
        'execute if score #stage ip.t matches 3 unless score #wave ip.var matches 1.. if score @s ip.r2 >= #wv ip.t run return run scoreboard players set @s ip.out 8',
        # sea creature chance in per-mille, capped at 60%
        'scoreboard players operation #c ip.t = #stage ip.t',
        'scoreboard players operation #c ip.t *= #2 ip.var',
        'scoreboard players operation #c ip.t += #scc ip.t',
        'execute if score #conch ip.var matches 2 run scoreboard players add #c ip.t 5',
        'scoreboard players operation #c ip.t *= #10 ip.var',
        'execute if score #c ip.t matches 601.. run scoreboard players set #c ip.t 600',
        'execute if score @s ip.r1 < #c ip.t run return run function ip:fish/decide_creature',
        # (a boss is now 1 in 5 sea creature catches, see decide_creature)
        # treasure chests: 2% base + Treasure Chance (+5% with the Calm Conch)
        'scoreboard players operation #tr ip.t = #trc ip.t',
        'scoreboard players add #tr ip.t 2',
        'execute if score #conch ip.var matches 1 run scoreboard players add #tr ip.t 5',
        'scoreboard players operation #tr ip.t *= #10 ip.var',
        'execute if score #tr ip.t matches 401.. run scoreboard players set #tr ip.t 400',
        'execute if score @s ip.r2 < #tr ip.t run return run function ip:fish/decide_chest',
        # trophy fish (Struggle): 1.2% + 0.4% per Tide stage
        'scoreboard players operation #tp ip.t = #stage ip.t',
        'scoreboard players operation #tp ip.t *= #4 ip.var',
        'scoreboard players add #tp ip.t 12',
        'execute if score @s ip.r3 < #tp ip.t run scoreboard players set @s ip.out 4',
    ])
    dp.fn('fish/decide_creature', [
        'scoreboard players set @s ip.out 1',
        # v0.7.1: 1 in 5 sea creature catches is the rod tier's boss (Struggle first), unless a boss or a
        # Tidal Wave is already up near the angler
        'execute if score @s ip.r2 matches ..199 if score #nb ip.t matches 0 run return run scoreboard players set @s ip.out 3',
        # rare creature (Struggle): 2.5% + 1% per stage, doubled under the Moon Conch
        'scoreboard players operation #rc ip.t = #stage ip.t',
        'scoreboard players operation #rc ip.t *= #10 ip.var',
        'scoreboard players add #rc ip.t 25',
        'execute if score #conch ip.var matches 2 run scoreboard players operation #rc ip.t *= #2 ip.var',
        'execute if score @s ip.r3 < #rc ip.t run scoreboard players set @s ip.out 2',
    ])
    dp.fn('fish/decide_chest', [
        'scoreboard players set @s ip.out 5',
        'scoreboard players operation #gc ip.t = #stage ip.t',
        'scoreboard players operation #gc ip.t *= #50 ip.var',
        'scoreboard players add #gc ip.t 220',
        # Chest Magnet: +8% Great Sea Chest and +1.5% Will of the Ocean odds per level
        'scoreboard players operation #cm ip.t = #cmag ip.t',
        'scoreboard players operation #cm ip.t *= #80 ip.var',
        'scoreboard players operation #gc ip.t += #cm ip.t',
        'execute if score @s ip.r3 < #gc ip.t run scoreboard players set @s ip.out 6',
        'scoreboard players operation #wc ip.t = #stage ip.t',
        'scoreboard players operation #wc ip.t *= #10 ip.var',
        'scoreboard players add #wc ip.t 20',
        'scoreboard players operation #cm ip.t = #cmag ip.t',
        'scoreboard players operation #cm ip.t *= #15 ip.var',
        'scoreboard players operation #wc ip.t += #cm ip.t',
        'execute if score @s ip.r3 < #wc ip.t run scoreboard players set @s ip.out 7',
    ])


# ---- bite alert
# A bite yanks the bobber down by 0.24..0.4 blocks/tick. Settled bobbing stays above -0.1, so a sharp
# dip after the bobber has floated calmly for a few ticks means a fish (or something worse) is on.
BITE_STYLE = {  # ip.out -> colour of the !!! and its title
    0: ('red', None), 1: ('aqua', 'Sea Creature'), 2: ('aqua', 'Sea Creature'), 3: ('dark_red', 'BOSS'),
    4: ('light_purple', 'Trophy'), 5: ('gold', 'Treasure'), 6: ('gold', 'Treasure'), 7: ('gold', 'Treasure'),
    8: ('dark_aqua', 'TIDAL WAVE'),
}
BITE_SCALES = [(0.35, 0), (2.1, 3), (1.6, 3)]


def _tf(scale, y=0.0):
    return (f'{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,{y}f,0f],'
            f'scale:[{scale}f,{scale}f,{scale}f]}}')


def bite(dp):
    dp.fn('fish/bite_watch', [
        'execute unless block ~ ~ ~ minecraft:water run return run scoreboard players set @s ip.bst 0',
        'execute store result score #my ip.t run data get entity @s Motion[1] 1000',
        'execute if score #my ip.t matches -100.. run return run scoreboard players add @s ip.bst 1',
        'execute if score #my ip.t matches ..-150 if score @s ip.bst matches 5.. run return run function ip:fish/bite',
        'execute if score @s ip.bst matches 1.. run scoreboard players set @s ip.bst 0',
    ])
    style = ['scoreboard players operation #bo ip.t = @s ip.out',
             'execute if score @s ip.hrod matches ..0 run scoreboard players set #bo ip.t 0']
    dp.fn('fish/bite', [
        # re-arm only after 45 calm ticks, so one bite gives one alert
        'scoreboard players set @s ip.bst -40',
        *style,
        'kill @e[type=minecraft:text_display,tag=ip.bite,distance=..3]',
        'summon minecraft:text_display ~ ~0.55 ~ {Tags:["ip.bite","ip.new"],billboard:"center",background:0,'
        'shadow:1b,see_through:1b,brightness:{sky:15,block:15},text:{"text":"!!!","color":"red","bold":true},'
        f'transformation:{_tf(BITE_SCALES[0][0])}}}',
        'execute as @e[type=minecraft:text_display,tag=ip.new,tag=ip.bite,distance=..2] run function ip:fish/bite_style',
        'particle minecraft:splash ~ ~0.15 ~ 0.3 0.05 0.3 0 30',
        'particle minecraft:bubble_pop ~ ~0.15 ~ 0.3 0.05 0.3 0.03 12',
    ] + V.glow('shore', 78, 0xFFFFFF, 0.12) + V.radial('shore', 79, 6, -18, 0xFFFFFF, 0.15) + [
        'execute on origin at @s run function ip:fish/bite_owner',
    ])
    st = ['tag @s remove ip.new', 'scoreboard players set @s ip.age 0']
    owner = [
        'execute if score @s ip.alert matches 2 run return 0',
        'playsound minecraft:block.note_block.pling player @s ~ ~ ~ 1 1.5',
        'playsound minecraft:block.note_block.pling player @s ~ ~ ~ 1 2',
        'playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 0.6 1.3',
        'execute if score #bo ip.t matches 3 run playsound minecraft:entity.elder_guardian.curse player @s ~ ~ ~ 0.6 1.4',
        'execute if score @s ip.alert matches 1 run return 0',
        'title @s times 0 12 4',
    ]
    for out, (col, label) in BITE_STYLE.items():
        txt = {'text': '!!!', 'color': col, 'bold': True}
        st.append(f'execute if score #bo ip.t matches {out} run data modify entity @s text set value {snbt(txt)}')
        sub = js(t(label, col)) if label else '""'
        owner.append(f'execute if score #bo ip.t matches {out} run title @s subtitle {sub}')
        owner.append(f'execute if score #bo ip.t matches {out} run title @s title {js(txt)}')
    dp.fn('fish/bite_style', st)
    dp.fn('fish/bite_owner', owner)
    # pop in, settle, then fade; vanishes as soon as the bobber is reeled in
    tick = ['scoreboard players add @s ip.age 1']
    for i, (sc, dur) in enumerate(BITE_SCALES[1:]):
        age = 2 + i * 3
        tick.append(f'execute if score @s ip.age matches {age} run data merge entity @s '
                    f'{{start_interpolation:0,interpolation_duration:{dur},transformation:{_tf(sc, 0.1 * (i + 1))}}}')
    tick += [
        'execute if score @s ip.age matches 22 run data merge entity @s {start_interpolation:0,interpolation_duration:6,text_opacity:40}',
        'execute if score @s ip.age matches 4.. unless entity @e[type=minecraft:fishing_bobber,distance=..2.5] run return run kill @s',
        'execute if score @s ip.age matches 28.. run kill @s',
    ]
    dp.fn('fish/bite_tick', tick)


# ---- currents: the pack times every bite itself
# Vanilla counts its lure and bite timers only while the bobber is inside water, and a datapack can't
# read them. So once a bobber settles on open water the pack pins it a hair above the surface (vanilla's
# timers stop), rolls its own wait, swims a yellow wake in from 6 blocks over the last 3 seconds, and
# bites (red) exactly when the wake arrives. Reeling in during the bite rolls the fishing loot table at
# a marker that followed the bobber, flings the catch to the player and runs the same catch logic.
APPROACH = 60          # ticks the wake takes to swim in (0.1 blocks a tick, like vanilla's)
NIBBLES = (24, 11)     # the bobber twitches twice as the fish closes in (fw values)
BITE_WINDOW = 30       # ticks to reel in after the bite
WAKE = 0xFFD54A        # yellow
WAKE_NEAR = 0xFFF06A   # bright yellow, the last half second (only the bite is red)
BITE_RED = 0xFF3030
OBJ = {'ip.fin': 'dummy', 'ip.wy': 'dummy', 'ip.fw': 'dummy', 'ip.bw': 'dummy', 'ip.fred': 'dummy',
       'ip.hbite': 'dummy', 'ip.vcatch': 'dummy', 'ip.fru': 'minecraft.used:minecraft.fishing_rod'}


def wake_disp(tag, model, bb, tf):
    """A wake light (streak or orb) summoned at the new wake marker, following it smoothly."""
    return ('execute at @e[type=minecraft:marker,tag=ip.wake,tag=ip.new] run summon minecraft:item_display ~ ~0.1 ~ '
            '{Tags:["ip.wglow","' + tag + '","ip.new"],billboard:"' + bb + '",item_display:"none",brightness:{sky:15,block:15},'
            'view_range:1.5f,teleport_duration:2,item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:'
            + model + '","minecraft:custom_model_data":{colors:[' + str(WAKE) + ']}}},transformation:{left_rotation:[0f,0f,0f,1f],'
            'right_rotation:[0f,0f,0f,1f],' + tf + '}}')


def currents(dp):
    from sys_base import OBJECTIVES
    OBJECTIVES.update(OBJ)
    # Lure and Quick Bite shorten the pack's wait exactly as they shorten vanilla's
    red = []
    for hand, slot in (('main', 'weapon.mainhand'), ('off', 'weapon.offhand')):
        lines = []
        for lvl in (1, 2, 3):
            lines.append(f'execute if items entity @s {slot} minecraft:fishing_rod[minecraft:enchantments~[{{enchantments:"minecraft:lure",levels:{lvl}}}]] run scoreboard players add #fred ip.t {100 * lvl}')
        for lvl, ticks in ((1, 60), (2, 100)):
            lines.append(f'execute if items entity @s {slot} minecraft:fishing_rod[minecraft:enchantments~[{{enchantments:"ip:quick_bite",levels:{lvl}}}]] run scoreboard players add #fred ip.t {ticks}')
        dp.fn(f'fish/cur_lure_{hand}', lines)
    dp.fn('fish/cur_lure', [
        'execute if items entity @s weapon.mainhand minecraft:fishing_rod run return run function ip:fish/cur_lure_main',
        'function ip:fish/cur_lure_off',
    ])
    # as the bobber, every tick
    dp.fn('fish/cur_tick', [
        'execute if entity @s[tag=ip.held] run return run function ip:fish/cur_held',
        'execute unless block ~ ~ ~ minecraft:water run return run scoreboard players set @s ip.fin 0',
        'scoreboard players add @s ip.fin 1',
        # settled for 3 ticks, with open air above: take over
        'execute if score @s ip.fin matches 3.. if block ~ ~1 ~ #ip:open_air run function ip:fish/cur_hold',
    ])
    dp.fn('fish/cur_hold', [
        'tag @s add ip.held',
        # pin height: the bottom of the air block over the water, +0.05 (in hundredths)
        'execute store result score @s ip.wy run data get entity @s Pos[1] 100',
        'scoreboard players operation @s ip.wy /= #100 ip.var',
        'scoreboard players add @s ip.wy 1',
        'scoreboard players operation @s ip.wy *= #100 ip.var',
        'scoreboard players add @s ip.wy 5',
        'data merge entity @s {NoGravity:1b,Motion:[0.0d,0.0d,0.0d]}',
        'scoreboard players set #fred ip.t 0',
        'execute on origin run function ip:fish/cur_lure',
        'scoreboard players operation @s ip.fred = #fred ip.t',
        'function ip:fish/cur_roll',
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @e[type=minecraft:marker,tag=ip.hkm] if score @s ip.owner = #o ip.t run kill @s',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.hkm","ip.new"]}',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.hkm,tag=ip.new] ip.owner = #o ip.t',
        'scoreboard players set @e[type=minecraft:marker,tag=ip.hkm,tag=ip.new] ip.age 0',
        'tag @e[type=minecraft:marker,tag=ip.hkm,tag=ip.new] remove ip.new',
    ])
    # a fresh wait: 3 to 15 seconds (v0.5: about twice vanilla's speed), less Lure and Quick Bite, never under 2.5 seconds
    dp.fn('fish/cur_roll', [
        'execute store result score @s ip.fw run random value 60..300',
        'scoreboard players operation @s ip.fw -= @s ip.fred',
        f'execute if score @s ip.fw matches ..{APPROACH + 9} run scoreboard players set @s ip.fw {APPROACH + 10}',
        'scoreboard players set @s ip.bw 0',
    ])
    dp.fn('fish/cur_held', [
        # it drifted off the water (or hooked something): let vanilla have it back
        'execute unless block ~ ~-0.6 ~ minecraft:water run return run function ip:fish/cur_release',
        'execute if score @s ip.bw matches 1.. run return run function ip:fish/cur_biting',
        'scoreboard players operation #y ip.t = @s ip.wy',
        # v0.7.1 build-up: two nibbles (a quick dip and a plop) before the real bite
        *[f'execute if score @s ip.fw matches {n - 1}..{n} run scoreboard players remove #y ip.t 14' for n in NIBBLES],
        *[f'execute if score @s ip.fw matches {n} run playsound minecraft:entity.fishing_bobber.splash neutral @a ~ ~ ~ 0.25 1.7' for n in NIBBLES],
        'execute store result entity @s Pos[1] double 0.01 run scoreboard players get #y ip.t',
        # bobbers keep their gravity whatever NoGravity says: drop the speed it builds up, or it sinks
        'data modify entity @s Motion set value [0.0d,0.0d,0.0d]',
        'scoreboard players remove @s ip.fw 1',
        # a reel-in a moment early still counts
        'execute if score @s ip.fw matches ..6 on origin run scoreboard players set @s ip.hbite 2',
        f'execute if score @s ip.fw matches {APPROACH} run function ip:fish/cur_wake_start',
        f'execute if score @s ip.fw matches 1..{APPROACH - 1} run function ip:fish/cur_wake',
        'execute if score @s ip.fw matches ..0 run function ip:fish/cur_bite',
        'function ip:fish/cur_follow',
    ])
    # the marker that remembers where the bobber is, with its outcome
    dp.fn('fish/cur_follow', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'scoreboard players operation #ho ip.t = @s ip.out',
        'scoreboard players operation #hr ip.t = @s ip.hrod',
        'execute as @e[type=minecraft:marker,tag=ip.hkm] if score @s ip.owner = #o ip.t run function ip:fish/cur_follow_m',
    ])
    dp.fn('fish/cur_follow_m', [
        'tp @s ~ ~ ~',
        'scoreboard players operation @s ip.out = #ho ip.t',
        'scoreboard players operation @s ip.hrod = #hr ip.t',
        'scoreboard players set @s ip.age 0',
    ])
    dp.fn('fish/cur_release', [
        'tag @s remove ip.held',
        'scoreboard players set @s ip.fin 0',
        'scoreboard players set @s ip.bw 0',
        'data merge entity @s {NoGravity:0b}',
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @e[type=minecraft:marker,tag=ip.wake] if score @s ip.owner = #o ip.t run kill @s',
        'function ip:fish/wglow_kill',
    ])
    # v0.7.1: the wake is a ribbon of light gliding in (a display that follows the wake marker), not dust dots
    dp.fn('fish/wglow_kill', ['execute as @e[type=minecraft:item_display,tag=ip.wglow] if score @s ip.owner = #o ip.t run kill @s'])
    dp.fn('fish/wglow_check', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @e[type=minecraft:marker,tag=ip.wake,distance=..3] if score @s ip.owner = #o ip.t run return 1',
        'kill @s',
    ])

    # ---- the wake: starts 4 blocks out in a random direction and swims straight in
    near = f'execute if score @s ip.fw matches ..10'
    far = f'execute if score @s ip.fw matches 11..'
    dp.fn('fish/cur_wake_start', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @e[type=minecraft:marker,tag=ip.wake] if score @s ip.owner = #o ip.t run kill @s',
        'function ip:fish/wglow_kill',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.wake","ip.new"]}',
        'execute as @e[type=minecraft:marker,tag=ip.wake,tag=ip.new] store result entity @s Rotation[0] float 1 run random value 0..359',
        'scoreboard players set #try ip.t 4',
        'execute as @e[type=minecraft:marker,tag=ip.wake,tag=ip.new] at @s run function ip:fish/cur_wake_place',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.wake,tag=ip.new] ip.owner = #o ip.t',
        # the fish: a bright yellow light just under the surface, trailing a ribbon of light (display
        # entities, so the wake shows even with particles turned down)
        wake_disp('ip.wsk', 'fx_streak', 'fixed', 'translation:[0f,0f,-1.2f],scale:[0.5f,0.5f,2.4f]'),
        wake_disp('ip.worb', 'fx_glow_soft', 'center', 'translation:[0f,0f,0f],scale:[0.75f,0.75f,0.75f]'),
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.wglow,tag=ip.new] ip.owner = #o ip.t',
        'tag @e[type=minecraft:item_display,tag=ip.wglow,tag=ip.new] remove ip.new',
        'tag @e[type=minecraft:marker,tag=ip.wake,tag=ip.new] remove ip.new',
        'execute on origin at @s run playsound minecraft:block.bubble_column.upwards_ambient player @s ~ ~ ~ 0.6 1.6',
    ])
    # as the new wake marker, at the bobber: 6 blocks out over open water, turning 90 degrees per try
    dp.fn('fish/cur_wake_place', [
        'scoreboard players remove #try ip.t 1',
        'execute rotated as @s rotated ~ 0 if block ^ ^-0.5 ^6 minecraft:water if block ^ ^0.5 ^6 #ip:open_air run return run tp @s ^ ^ ^6',
        'execute if score #try ip.t matches ..0 rotated as @s rotated ~ 0 run return run tp @s ^ ^ ^3',
        'execute rotated as @s run tp @s ~ ~ ~ ~90 ~',
        'function ip:fish/cur_wake_place',
    ])
    dp.fn('fish/cur_wake', [
        'tag @s add ip.hcur',
        'scoreboard players operation #o ip.t = @s ip.owner',
        'scoreboard players operation #fw ip.t = @s ip.fw',
        'execute as @e[type=minecraft:marker,tag=ip.wake] if score @s ip.owner = #o ip.t at @s facing entity @e[type=minecraft:fishing_bobber,tag=ip.hcur,limit=1] feet rotated ~ 0 run function ip:fish/cur_wake_m',
        'tag @s remove ip.hcur',
        # a soft ripple of light on the bobber, three times as it comes, louder each time
        *[f'execute if score @s ip.fw matches {n} run ' + g for n in (45, 30) for g in V.glow('shore', 77, WAKE, 0.08)],
        *[f'execute if score @s ip.fw matches 15 run ' + g for g in V.glow('shore', 77, WAKE_NEAR, 0.08)],
        *[f'execute if score @s ip.fw matches {n} on origin at @s run playsound minecraft:entity.fish.swim player @s ~ ~ ~ {v} {p}'
          for n, v, p in ((45, 0.35, 1.1), (30, 0.55, 1.25), (15, 0.8, 1.4))],
    ])
    # as the wake marker, facing the bobber: glide the light after it
    dp.fn('fish/cur_wake_m', [
        'tp @s ^ ^ ^0.1',
        'scoreboard players operation #tk ip.t = #fw ip.t',
        'scoreboard players operation #tk ip.t %= #2 ip.var',
        'execute as @e[type=minecraft:item_display,tag=ip.wsk] if score @s ip.owner = #o ip.t run tp @s ^ ^0.1 ^0.1 facing ^ ^0.1 ^2',
        'execute as @e[type=minecraft:item_display,tag=ip.worb] if score @s ip.owner = #o ip.t run tp @s ^ ^0.12 ^0.1',
        f'execute if score #fw ip.t matches 15 as @e[type=minecraft:item_display,tag=ip.wglow] if score @s ip.owner = #o ip.t run data modify entity @s item.components."minecraft:custom_model_data".colors[0] set value {WAKE_NEAR}',
        'execute unless block ~ ~-0.5 ~ minecraft:water run return 0',
        # the wake head: churned water and a few bubbles under the light
        'particle minecraft:fishing ~ ~0.05 ~ 0.05 0 0.05 0.01 2 normal @a[distance=..48]',
        'execute if score #tk ip.t matches 0 run particle minecraft:bubble ~ ~-0.2 ~ 0.1 0.05 0.1 0.02 1 normal @a[distance=..48]',
    ])

    # ---- the bite: red, a dip, and a window to reel in
    dp.fn('fish/cur_bite', [
        f'scoreboard players set @s ip.bw {BITE_WINDOW}',
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute as @e[type=minecraft:marker,tag=ip.wake] if score @s ip.owner = #o ip.t run kill @s',
        'function ip:fish/bite',
        f'particle {V.flash(BITE_RED, 0.8)} ~ ~0.2 ~ 0 0 0 0 1 normal @a[distance=..48]',
        'function ip:fish/wglow_kill',
    ] + V.glow('shore', 2, BITE_RED, 0.2) + V.glow('shore', 78, BITE_RED, 0.1) + V.radial('shore', 79, 8, -10, BITE_RED, 0.12, phase=22) + [
        'playsound minecraft:entity.fishing_bobber.splash neutral @a ~ ~ ~ 0.6 1.0',
    ])
    # while the fish is on: bob under, then hold it low and tugging
    dp.fn('fish/cur_biting', [
        'scoreboard players remove @s ip.bw 1',
        'scoreboard players operation #y ip.t = @s ip.wy',
        f'execute if score @s ip.bw matches {BITE_WINDOW - 3}.. run scoreboard players remove #y ip.t 38',
        'execute store result entity @s Pos[1] double 0.01 run scoreboard players get #y ip.t',
        'data modify entity @s Motion set value [0.0d,0.0d,0.0d]',
        f'execute if score @s ip.bw matches ..{BITE_WINDOW - 4} if score #t5 ip.var matches 0 run particle {V.dust(BITE_RED, 0.8)} ~ ~0.15 ~ 0.12 0.02 0.12 0 3 normal @a[distance=..48]',
        'execute if score #t5 ip.var matches 2 run particle minecraft:splash ~ ~0.1 ~ 0.1 0 0.1 0 4 normal @a[distance=..48]',
        'execute on origin run scoreboard players set @s ip.hbite 2',
        'function ip:fish/cur_follow',
        # it got away: a new wait
        'execute if score @s ip.bw matches 0 run function ip:fish/cur_roll',
    ])

    # ---- reeling in (run as the player, before bobbers tick; the bobber is already gone)
    # (vanilla only counts a rod 'used' when casting, so a reel-in is: the biting bobber is gone and the
    # rod is still in hand; walking away or switching items also removes it, but leaves no rod in hand)
    dp.fn('fish/cur_reel', [
        'scoreboard players operation #me ip.t = @s ip.pid',
        'execute as @e[type=minecraft:fishing_bobber,tag=ip.hk] if score @s ip.owner = #me ip.t run return 0',
        'scoreboard players set @s ip.hbite 0',
        'execute unless items entity @s weapon.mainhand minecraft:fishing_rod unless items entity @s weapon.offhand minecraft:fishing_rod run return 0',
        # vanilla caught it itself this tick (a bobber the pack never held)
        'execute if score @s ip.vcatch matches 1.. run return 0',
        'tag @s add ip.me',
        'execute as @e[type=minecraft:marker,tag=ip.hkm] if score @s ip.owner = #me ip.t run tag @s add ip.myhook',
        'execute as @e[type=minecraft:marker,tag=ip.myhook,limit=1] at @s run function ip:fish/cur_loot',
        'execute at @s run summon minecraft:experience_orb ~ ~0.5 ~ {Value:1s,Tags:["ip.new"]}',
        'execute as @e[type=minecraft:experience_orb,tag=ip.new] store result entity @s Value short 1 run random value 1..6',
        'tag @e[type=minecraft:experience_orb,tag=ip.new] remove ip.new',
        'scoreboard players set #out ip.t -1',
        'execute as @e[type=minecraft:marker,tag=ip.myhook,limit=1] run scoreboard players operation #out ip.t = @s ip.out',
        'execute as @e[type=minecraft:marker,tag=ip.myhook,limit=1] run scoreboard players operation #hrod ip.t = @s ip.hrod',
        'execute unless score #out ip.t matches -1 at @e[type=minecraft:marker,tag=ip.myhook,limit=1] run function ip:fish/on_catch_2',
        'kill @e[type=minecraft:marker,tag=ip.myhook]',
        'tag @s remove ip.me',
    ])
    # as the marker: roll the fishing table (it reads ip.out / ip.hrod from 'this') and fling it in
    dp.fn('fish/cur_loot', [
        'loot spawn ~ ~ ~ fish minecraft:gameplay/fishing ~ ~ ~ minecraft:fishing_rod',
        'execute as @e[type=minecraft:item,distance=..1,nbt={Age:0s}] run function ip:fish/cur_fling',
        'particle minecraft:splash ~ ~0.2 ~ 0.25 0.05 0.25 0.1 14 normal @a[distance=..48]',
    ])
    # vanilla's throw: 0.1 of the distance a tick, plus a lift that grows with the distance
    dp.fn('fish/cur_fling', [
        'execute store result score #x ip.t run data get entity @s Pos[0] 100',
        'execute store result score #y ip.t run data get entity @s Pos[1] 100',
        'execute store result score #z ip.t run data get entity @s Pos[2] 100',
        'execute as @p[tag=ip.me] store result score #px ip.t run data get entity @s Pos[0] 100',
        'execute as @p[tag=ip.me] store result score #py ip.t run data get entity @s Pos[1] 100',
        'execute as @p[tag=ip.me] store result score #pz ip.t run data get entity @s Pos[2] 100',
        'scoreboard players operation #px ip.t -= #x ip.t',
        'scoreboard players operation #py ip.t -= #y ip.t',
        'scoreboard players operation #pz ip.t -= #z ip.t',
        'execute store result entity @s Motion[0] double 0.001 run scoreboard players get #px ip.t',
        'execute store result entity @s Motion[2] double 0.001 run scoreboard players get #pz ip.t',
        # lift: dy*0.1 + 0.08*(distance^0.5), approximated from the horizontal distance
        'scoreboard players operation #d ip.t = #px ip.t',
        'execute if score #d ip.t matches ..-1 run scoreboard players operation #d ip.t *= #-1 ip.var',
        'scoreboard players operation #dz ip.t = #pz ip.t',
        'execute if score #dz ip.t matches ..-1 run scoreboard players operation #dz ip.t *= #-1 ip.var',
        'scoreboard players operation #d ip.t += #dz ip.t',
        'scoreboard players operation #d ip.t /= #10 ip.var',
        'scoreboard players add #d ip.t 150',
        'execute if score #d ip.t matches 351.. run scoreboard players set #d ip.t 350',
        'scoreboard players operation #py ip.t /= #10 ip.var',
        'scoreboard players operation #py ip.t += #d ip.t',
        'execute store result entity @s Motion[1] double 0.001 run scoreboard players get #py ip.t',
    ])
    # markers outlive their bobber by a moment (so a reel-in can still find them), then go
    dp.fn('fish/cur_marker_age', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.age matches 4.. run kill @s',
    ])
    dp.fn('fish/cur_wake_age', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'execute unless entity @e[type=minecraft:fishing_bobber,tag=ip.held,distance=..6] run function ip:fish/wglow_kill',
        'execute unless entity @e[type=minecraft:fishing_bobber,tag=ip.held,distance=..6] run kill @s',
    ])
    dp.tag('block', 'open_air', ['minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'])


def fishing_tables(dp):
    vanilla = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'vanilla_fishing.json')))
    # catches are rolled from a marker where the bobber was (see currents), which is never 'in open water'
    for pool in vanilla['pools']:
        for e in pool['entries']:
            e.pop('conditions', None)
            e.pop('condition', None)
    dp.json(f'data/{NS}/loot_table/fishing/vanilla.json', vanilla)

    def out_is(lo, hi=None):
        return score_cond('this', 'ip.out', lo, hi if hi is not None else lo)

    dp.json('data/minecraft/loot_table/gameplay/fishing.json', {
        'type': 'minecraft:fishing',
        'pools': [
            {'rolls': 1, 'entries': [{'type': 'minecraft:alternatives', 'children': [
                {'type': 'minecraft:empty', 'condition': out_is(1, 4)},
                {'type': 'minecraft:empty', 'condition': out_is(8)},
                {'type': 'minecraft:loot_table', 'value': 'ip:items/sea_chest', 'condition': out_is(5)},
                {'type': 'minecraft:loot_table', 'value': 'ip:items/great_sea_chest', 'condition': out_is(6)},
                {'type': 'minecraft:loot_table', 'value': 'ip:items/will_of_ocean', 'condition': out_is(7)},
                {'type': 'minecraft:loot_table', 'value': 'ip:fishing/vanilla'},
            ]}]},
            {'rolls': 1,
             'condition': {'type': 'minecraft:all_of', 'terms': [out_is(0), score_cond('this', 'ip.hrod', 1, None)]},
             'entries': [
                 {'type': 'minecraft:empty', 'weight': 86},
                 {'type': 'minecraft:loot_table', 'value': 'ip:items/sea_salt', 'weight': 10},
                 {'type': 'minecraft:item', 'name': 'minecraft:nautilus_shell', 'weight': 2},
                 {'type': 'minecraft:item', 'name': 'minecraft:prismarine_shard', 'weight': 2,
                  'modifier': {'type': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': 1, 'max': 3}}},
             ]},
        ],
        'random_sequence': 'minecraft:gameplay/fishing',
    })


def catch(dp):
    dp.adv('fish/catch', {
        'criteria': {'c': {'trigger': 'minecraft:fishing_rod_hooked', 'conditions': {
            'entity': {'type': 'minecraft:entity_properties', 'entity': 'this',
                       'predicate': {'minecraft:entity_type': 'minecraft:fishing_bobber'}}}}},
        'rewards': {'function': 'ip:fish/on_catch'}})
    dp.fn('fish/on_catch', [
        'advancement revoke @s only ip:fish/catch',
        'tag @s add ip.me',
        'scoreboard players operation #me ip.t = @s ip.pid',
        'execute as @e[type=minecraft:fishing_bobber,tag=ip.hk,distance=..96] if score @s ip.owner = #me ip.t run tag @s add ip.myhook',
        'scoreboard players set #out ip.t -1',
        'scoreboard players set #hrod ip.t 0',
        'execute as @e[type=minecraft:fishing_bobber,tag=ip.myhook,limit=1] run scoreboard players operation #out ip.t = @s ip.out',
        'execute as @e[type=minecraft:fishing_bobber,tag=ip.myhook,limit=1] run scoreboard players operation #hrod ip.t = @s ip.hrod',
        'scoreboard players set @s ip.vcatch 1',
        'execute unless score #out ip.t matches -1 at @e[type=minecraft:fishing_bobber,tag=ip.myhook,limit=1] run function ip:fish/on_catch_2',
        'tag @s remove ip.me',
        'tag @e[type=minecraft:fishing_bobber,tag=ip.myhook] remove ip.myhook',
    ])
    # run as the player, positioned where the bobber was; #out and #hrod set
    dp.fn('fish/on_catch_2', [
        'execute if score #hrod ip.t matches ..0 run return 0',
        'function ip:tide/streak',
        'scoreboard players set @s ip.idle 0',
        'scoreboard players set @s ip.hud 8',
        # a Struggle pays its Tide only when it is won (struggle/win)
        'execute unless score #out ip.t matches 2..4 run function ip:tide/gain_catch',
        'execute if score #out ip.t matches 1 run function ip:creature/spawn_roll',
        'function ip:creature/clear_just',
        'execute if score #out ip.t matches 2..4 run function ip:struggle/start',
        'execute if score #out ip.t matches 0 run particle minecraft:end_rod ~ ~0.3 ~ 0.2 0.2 0.2 0.05 5 force @a[distance=..32]',
        'execute if score #out ip.t matches 5 run function ip:fish/fx_chest1',
        'execute if score #out ip.t matches 6 run function ip:fish/fx_chest2',
        'execute if score #out ip.t matches 7 run function ip:fish/fx_chest3',
        'execute if score #out ip.t matches 5 run function ip:fish/msg_chest1',
        'execute if score #out ip.t matches 6 run function ip:fish/msg_chest2',
        'execute if score #out ip.t matches 7 run function ip:fish/msg_chest3',
        'execute if score #out ip.t matches 8 run function ip:tidal/start',
    ])
    dp.fn('fish/fx_chest1', ['function ip:vfx/burst/uncommon',
                             V.label('chest1', V.grad('✦ Sea Chest ✦', 0xE6FFE6, 0x55FF55, bold=True))])
    dp.fn('fish/fx_chest2', ['function ip:vfx/big/rare', 'function ip:vfx/shock/rare',
                             V.label('chest2', V.grad('✦ Great Sea Chest ✦', 0xDDE6FF, 0x5A7CFF, bold=True))])
    dp.fn('fish/fx_chest3', ['function ip:vfx/pillar/legendary', 'function ip:vfx/big/legendary',
                             'function ip:vfx/shock/legendary', 'function ip:vfx/helix/legendary',
                             V.label('chest3', V.grad('✦ WILL OF THE OCEAN ✦', 0xFFF3B0, 0xFF8A1F, bold=True))])
    dp.fn('fish/msg_chest1', [
        f'tellraw @s {js([t("✦ ", "green"), t("You fished up a ", "gray"), t("Sea Chest", "green"), t("!", "gray")])}',
        'playsound minecraft:entity.experience_orb.pickup player @s ~ ~ ~ 0.8 0.8',
    ])
    dp.fn('fish/msg_chest2', [
        f'tellraw @s {js([t("✦ ", "blue"), t("You fished up a ", "gray"), t("Great Sea Chest", "blue", bold=True), t("!", "gray")])}',
        'playsound minecraft:entity.player.levelup player @s ~ ~ ~ 0.7 1.4',
    ])
    dp.fn('fish/msg_chest3', [
        f'tellraw @a {js([t("✦ ", "gold"), {"selector": "@s", "color": "yellow"}, t(" fished up a ", "gray"), t("WILL OF THE OCEAN", "gold", bold=True), t("!", "gray")])}',
        'playsound minecraft:ui.toast.challenge_complete player @a ~ ~ ~ 0.6 1.2',
        f'title @s subtitle {js(V.grad("Will of the Ocean!", 0xFFF3B0, 0xFF8A1F, bold=True))}',
        f'title @s title {js(t(""))}',
    ])


def tide(dp):
    # Tide gain for a catch: base by rod tier, then Tide Gain %, Calm +20%, Storm x2
    dp.fn('tide/gain_catch', [
        # v0.6.1: Tide builds much faster (was 25/18/14/12)
        'scoreboard players set #g ip.t 40',
        'execute if score #hrod ip.t matches 2 run scoreboard players set #g ip.t 34',
        'execute if score #hrod ip.t matches 3 run scoreboard players set #g ip.t 30',
        'execute if score #hrod ip.t matches 4.. run scoreboard players set #g ip.t 26',
        # Catch Streak: each catch within 30 seconds of the last adds +5 more (up to +25)
        'scoreboard players operation #sk ip.t = @s ip.streak',
        'scoreboard players remove #sk ip.t 1',
        'execute if score #sk ip.t matches ..-1 run scoreboard players set #sk ip.t 0',
        'scoreboard players operation #sk ip.t *= #5 ip.var',
        'scoreboard players operation #g ip.t += #sk ip.t',
        'function ip:tide/apply_gain',
    ])
    dp.fn('tide/apply_gain', [
        'scoreboard players operation #tgp ip.t = @s ip.tg',
        'scoreboard players add #tgp ip.t 100',
        'execute if score #conch ip.var matches 1 run scoreboard players add #tgp ip.t 20',
        'scoreboard players operation #g ip.t *= #tgp ip.t',
        'scoreboard players operation #g ip.t /= #100 ip.var',
        'execute if score #conch ip.var matches 3 run scoreboard players operation #g ip.t *= #2 ip.var',
        'scoreboard players set #wasfull ip.t 0',
        'execute if score @s ip.tide matches 1000.. run scoreboard players set #wasfull ip.t 1',
        'scoreboard players operation @s ip.tide += #g ip.t',
        'execute if score @s ip.tide matches 1001.. run scoreboard players set @s ip.tide 1000',
        'scoreboard players set @s ip.hud 8',
        # "+N" pops up next to the meter for a moment
        'scoreboard players operation @s ip.tgl = #g ip.t',
        'scoreboard players set @s ip.tgs 3',
        'execute unless score @s ip.sg matches 1.. run function ip:hud/tide',
        'execute if score #wasfull ip.t matches 0 if score @s ip.tide matches 1000.. run function ip:tide/full',
    ])
    dp.fn('tide/full', [
        'title @s times 5 40 15',
        f'title @s subtitle {js(t("Your next catch brings a Tidal Wave.", "aqua"))}',
        f'title @s title {js(V.grad("FULL TIDE", 0x9FF5FF, 0x2E7BFF, bold=True))}',
        'function ip:vfx/helix/brine',
        'function ip:vfx/shock/brine',
        'playsound minecraft:block.conduit.activate player @s ~ ~ ~ 1 0.8',
        'playsound minecraft:ambient.underwater.loop.additions.ultra_rare player @s ~ ~ ~ 1 1',
        # Poseidon's Rod: Strength II for 10 seconds
        'execute if score @s ip.rodt matches 5.. run effect give @s minecraft:strength 10 1',
    ])
    # kill rewards
    from sys_creatures import KILL_TIERS
    for tier, gain in KILL_TIERS.items():
        dp.adv(f'tide/kill_{tier}', {
            'criteria': {'k': {'trigger': 'minecraft:player_killed_entity', 'conditions': {
                'entity': {'type': 'minecraft:entity_properties', 'entity': 'this',
                           'predicate': {'minecraft:entity_tags': {'all_of': ['ip.sc', f'ip.{tier}']}}}}}},
            'rewards': {'function': f'ip:tide/kill_{tier}'}})
        dp.fn(f'tide/kill_{tier}', [
            f'advancement revoke @s only ip:tide/kill_{tier}',
            'scoreboard players set @s ip.idle 0',
            f'scoreboard players set #g ip.t {gain}',
            'function ip:tide/apply_gain',
        ])
    # Tide Tonic: +150 Tide (the item's own use_cooldown keeps it to one a minute)
    dp.adv('tide/tonic', {'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
        'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': 'tide_tonic'}}}}}}},
        'rewards': {'function': 'ip:tide/tonic'}})
    dp.fn('tide/tonic', [
        'advancement revoke @s only ip:tide/tonic',
        'scoreboard players set @s ip.idle 0',
        'scoreboard players set #g ip.t 150',
        'function ip:tide/apply_gain',
        'particle minecraft:bubble_column_up ~ ~0.5 ~ 0.3 0.4 0.3 0.1 20 force @s',
        'playsound minecraft:block.bubble_column.upwards_inside player @s ~ ~ ~ 1 1.2',
    ])
    # streak: idle = seconds since the last catch or kill (checked before it is reset)
    dp.fn('tide/streak', [
        'execute if score @s ip.idle matches 31.. run scoreboard players set @s ip.streak 0',
        'scoreboard players add @s ip.streak 1',
        'execute if score @s ip.streak matches 7.. run scoreboard players set @s ip.streak 6',
        'execute if score @s ip.streak matches 2.. run function ip:tide/streak_fx',
    ])
    dp.fn('tide/streak_fx', [f'execute if score @s ip.streak matches {n} run playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 0.7 {p}'
                             for n, p in ((2, 0.9), (3, 1.1), (4, 1.3), (5, 1.5), (6, 1.8))] +
          ['particle minecraft:bubble_pop ~ ~0.6 ~ 0.3 0.2 0.3 0.05 8 force @s'])
    # drain once per second after 90s without catching (v0.6.1: was 60s and 4 per second)
    dp.fn('tide/drain', [
        'scoreboard players add @s ip.idle 1',
        'execute if score @s ip.idle matches ..90 run return 0',
        'execute if score @s ip.tide matches 1000.. run return 0',
        'execute if score @s ip.tide matches ..0 run return 0',
        'execute if score @s ip.e_nodrain matches 1.. run return 0',
        'scoreboard players set #dr ip.t 3',
        'execute if score @s ip.e_slow matches 1.. run scoreboard players set #dr ip.t 1',
        'scoreboard players operation @s ip.tide -= #dr ip.t',
        'execute if score @s ip.tide matches ..-1 run scoreboard players set @s ip.tide 0',
    ])


# ------------------------------------------------------------------ HUD font tables
SPACE_POS = {1: '', 2: '', 4: '', 8: '', 16: '', 32: '', 64: '', 128: ''}
SPACE_NEG = {1: '', 2: '', 4: '', 8: '', 16: '', 32: '', 64: '', 128: ''}
TIDE_GLYPH0 = 0xE100          # 51 glyphs: E100..E132
SG_FRAME = ''           # struggle frame 104 px
SG_MARK = ''            # marker 3 px
SG_PFRAME = ''          # progress frame 104 px
SG_ZONE = {1: '', 2: '', 4: '', 8: '', 16: '', 32: '', 64: ''}
SG_FILL = {1: '', 2: '', 4: '', 8: '', 16: '', 32: '', 64: ''}


def move(n):
    """Space characters that move the cursor by n pixels (may be negative)."""
    out = ''
    table = SPACE_POS if n > 0 else SPACE_NEG
    n = abs(n)
    for b in [128, 64, 32, 16, 8, 4, 2, 1]:
        while n >= b:
            out += table[b]
            n -= b
    return out


def segs(n, table):
    """Bitmap segments totalling n px. Each glyph advances width+1, so follow each with -1."""
    out = ''
    for b in [64, 32, 16, 8, 4, 2, 1]:
        while n >= b:
            out += table[b] + SPACE_NEG[1]
            n -= b
    return out


def hud(dp):
    # ---- lookup tables written into storage at load
    tide = [chr(TIDE_GLYPH0 + i) for i in range(51)]
    stages = []
    for lo, name, col in STAGES:
        if lo >= 1000:
            d = V.grad(name, 0xFFF3B0, 0xFF8A1F, bold=True)
        elif lo >= 750:
            d = V.grad(name, 0x9FF5FF, 0x2E9C9C, bold=True)
        elif lo >= 500:
            d = V.grad(name, 0x9FC8FF, 0x4A6CFF)
        else:
            d = {'text': name, 'color': col}
        stages.append(d)
    mv = [move(i) for i in range(0, 101)]          # +i
    bk = [move(-i) for i in range(0, 101)]         # -i
    zone = [segs(i, SG_ZONE) + move(-i) for i in range(0, 101)]
    mk = [move(i - 1) + SG_MARK + move(-(i - 1) - 4) for i in range(0, 101)]
    pf = [segs(i, SG_FILL) + move(-i) for i in range(0, 101)]
    dp.fn('setup/hud_tables', [
        f'data modify storage ip:hud tide set value {snbt(tide)}',
        f'data modify storage ip:hud stage set value {snbt(stages)}',
        f'data modify storage ip:hud mv set value {snbt(mv)}',
        f'data modify storage ip:hud bk set value {snbt(bk)}',
        f'data modify storage ip:hud zone set value {snbt(zone)}',
        f'data modify storage ip:hud mk set value {snbt(mk)}',
        f'data modify storage ip:hud pf set value {snbt(pf)}',
    ])
    # ---- tide meter
    dp.fn('hud/tide_maybe', [
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"1"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"2"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"1"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"2"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"3"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"3"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"4"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"4"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"5"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"5"}}] run return run function ip:hud/tide',
    ] + ([
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"6"}}] run return run function ip:hud/tide',
        'execute if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"6"}}] run return run function ip:hud/tide',
    ] if MYTHIC_SEA else []) + [
        'execute if score @s ip.hud matches 1.. run function ip:hud/tide',
    ])
    dp.fn('hud/tide', [
        'scoreboard players operation #lvl ip.t = @s ip.tide',
        'scoreboard players operation #lvl ip.t /= #20 ip.var',
        'execute if score #lvl ip.t matches 51.. run scoreboard players set #lvl ip.t 50',
        'execute if score #lvl ip.t matches ..-1 run scoreboard players set #lvl ip.t 0',
        'scoreboard players set #st ip.t 0',
        'execute if score @s ip.tide matches 250.. run scoreboard players set #st ip.t 1',
        'execute if score @s ip.tide matches 500.. run scoreboard players set #st ip.t 2',
        'execute if score @s ip.tide matches 750.. run scoreboard players set #st ip.t 3',
        'execute if score @s ip.tide matches 1000.. run scoreboard players set #st ip.t 4',
        'execute store result storage ip:tmp hud.n int 1 run scoreboard players get #lvl ip.t',
        'execute store result storage ip:tmp hud.s int 1 run scoreboard players get #st ip.t',
        'scoreboard players operation #pct ip.t = @s ip.tide',
        'scoreboard players operation #pct ip.t /= #10 ip.var',
        'execute store result storage ip:tmp hudo.p int 1 run scoreboard players get #pct ip.t',
        'data modify storage ip:tmp hudo.x set value \'{"text":""}\'',
        'execute if score @s ip.tgs matches 1.. run data modify storage ip:tmp hudo.x set value '
        '\'[{"text":"  +","color":"green","bold":true},{"score":{"name":"@s","objective":"ip.tgl"},"color":"green","bold":true}]\'',
        'execute if score @s ip.tgs matches 1.. run scoreboard players remove @s ip.tgs 1',
        'function ip:hud/tide_pick with storage ip:tmp hud',
    ])
    dp.fn('hud/tide_pick', [
        '$data modify storage ip:tmp hudo.g set from storage ip:hud tide[$(n)]',
        '$data modify storage ip:tmp hudo.s set from storage ip:hud stage[$(s)]',
        'function ip:hud/tide_show with storage ip:tmp hudo',
    ])
    dp.fn('hud/tide_show', [
        '$title @s actionbar [{"text":""},{"text":"$(g)","font":"ip:hud","color":"white","shadow_color":0},{"text":" "},$(s),'
        '{"text":"  $(p)%","color":"gray"},$(x)]',
    ])
    # ---- struggle bar
    dp.fn('hud/struggle', [
        # zone width px and start px
        'scoreboard players operation #zw ip.t = @s ip.sgw',
        'scoreboard players operation #zw ip.t /= #10 ip.var',
        'scoreboard players operation #zs ip.t = @s ip.sgw',
        'scoreboard players operation #zs ip.t /= #2 ip.var',
        'scoreboard players operation #zs2 ip.t = @s ip.sgz',
        'scoreboard players operation #zs2 ip.t -= #zs ip.t',
        'scoreboard players operation #zs2 ip.t /= #10 ip.var',
        'execute if score #zs2 ip.t matches ..-1 run scoreboard players set #zs2 ip.t 0',
        'scoreboard players operation #zmax ip.t = #zs2 ip.t',
        'scoreboard players operation #zmax ip.t += #zw ip.t',
        'execute if score #zmax ip.t matches 101.. run scoreboard players remove #zs2 ip.t 1',
        'execute if score #zs2 ip.t matches 101.. run scoreboard players set #zs2 ip.t 100',
        'scoreboard players operation #mk ip.t = @s ip.sgt',
        'scoreboard players operation #mk ip.t /= #10 ip.var',
        'execute if score #mk ip.t matches ..-1 run scoreboard players set #mk ip.t 0',
        'execute if score #mk ip.t matches 101.. run scoreboard players set #mk ip.t 100',
        'scoreboard players operation #pp ip.t = @s ip.sgp',
        'scoreboard players operation #pp ip.t /= #10 ip.var',
        'execute if score #pp ip.t matches 101.. run scoreboard players set #pp ip.t 100',
        'execute if score #pp ip.t matches ..-1 run scoreboard players set #pp ip.t 0',
        'execute store result storage ip:tmp sg.zs int 1 run scoreboard players get #zs2 ip.t',
        'execute store result storage ip:tmp sg.zw int 1 run scoreboard players get #zw ip.t',
        'execute store result storage ip:tmp sg.mk int 1 run scoreboard players get #mk ip.t',
        'execute store result storage ip:tmp sg.pp int 1 run scoreboard players get #pp ip.t',
        'data modify storage ip:tmp sgo.c set value "white"',
        'execute if score #inzone ip.t matches 1 run data modify storage ip:tmp sgo.c set value "green"',
        'execute if score @s ip.sgt matches 850.. run data modify storage ip:tmp sgo.c set value "red"',
        'execute if score @s ip.sgt matches ..120 run data modify storage ip:tmp sgo.c set value "gold"',
        'function ip:hud/struggle_pick with storage ip:tmp sg',
    ])
    dp.fn('hud/struggle_pick', [
        '$data modify storage ip:tmp sgo.a set from storage ip:hud mv[$(zs)]',
        '$data modify storage ip:tmp sgo.z set from storage ip:hud zone[$(zw)]',
        '$data modify storage ip:tmp sgo.b set from storage ip:hud bk[$(zs)]',
        '$data modify storage ip:tmp sgo.m set from storage ip:hud mk[$(mk)]',
        '$data modify storage ip:tmp sgo.p set from storage ip:hud pf[$(pp)]',
        'function ip:hud/struggle_show with storage ip:tmp sgo',
    ])
    back103 = move(-103)
    fwd103 = move(103)
    dp.fn('hud/struggle_show', [
        '$title @s actionbar [{"text":""},{"text":"' + SG_FRAME + back103 + '$(a)$(z)$(b)","font":"ip:hud","color":"white","shadow_color":0},'
        '{"text":"$(m)","font":"ip:hud","color":"$(c)","shadow_color":0},'
        '{"text":"' + move(-2) + SG_PFRAME + back103 + '$(p)' + move(-0) + fwd103 + '","font":"ip:hud","color":"white","shadow_color":0}]',
    ])


# ------------------------------------------------------------------ struggle
def struggle(dp):
    dp.fn('struggle/start', [
        # run as the player, positioned at the bobber; #out = 2 rare creature, 3 boss, 4 trophy fish
        'scoreboard players operation @s ip.sg = #out ip.t',
        'scoreboard players operation @s ip.sgtier = #hrod ip.t',
        'scoreboard players set @s ip.sgt 500',
        'scoreboard players set @s ip.sgz 500',
        'scoreboard players set @s ip.sgv 0',
        'scoreboard players set @s ip.sgp 0',
        'scoreboard players set @s ip.sgtime 0',
        'scoreboard players set @s ip.sglow 0',
        # zone width in tension units: 260 (boss 210), +Struggle Zone %
        'scoreboard players set @s ip.sgw 260',
        'execute if score #out ip.t matches 3 run scoreboard players set @s ip.sgw 210',
        'scoreboard players operation #zb ip.t = @s ip.sz',
        'scoreboard players add #zb ip.t 100',
        'scoreboard players operation @s ip.sgw *= #zb ip.t',
        'scoreboard players operation @s ip.sgw /= #100 ip.var',
        'execute if score @s ip.sgw matches 601.. run scoreboard players set @s ip.sgw 600',
        'kill @e[type=minecraft:marker,tag=ip.sgm,distance=..300,predicate=ip:same_owner_marker]',
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.sgm","ip.new"]}',
        'scoreboard players operation @e[type=minecraft:marker,tag=ip.new,limit=1] ip.owner = @s ip.pid',
        'tag @e[type=minecraft:marker,tag=ip.new] remove ip.new',
        'title @s times 2 30 8',
        'execute if score #out ip.t matches 3 run title @s subtitle {"text":"Hold SNEAK to reel. Keep the marker in the green!","color":"yellow"}',
        'execute if score #out ip.t matches 3 run title @s title {"text":"SOMETHING HUGE BITES","color":"red","bold":true}',
        'execute unless score #out ip.t matches 3 run title @s subtitle {"text":"Hold SNEAK to reel. Keep the marker in the green!","color":"yellow"}',
        'execute unless score #out ip.t matches 3 run title @s title {"text":"It\'s a big one!","color":"aqua","bold":true}',
        'playsound minecraft:entity.fishing_bobber.splash player @a ~ ~ ~ 1.5 0.6',
        'playsound minecraft:item.crossbow.loading_middle player @s ~ ~ ~ 1 0.5',
        'particle minecraft:splash ~ ~0.3 ~ 0.6 0.2 0.6 0.1 60 force @a[distance=..48]',
    ])
    dp.predicate('same_owner_marker', {'type': 'minecraft:entity_scores', 'entity': 'this',
                                       'scores': {'ip.owner': {'min': {'type': 'minecraft:score', 'target': {'type': 'minecraft:fixed', 'name': '#me'}, 'score': 'ip.t'},
                                                               'max': {'type': 'minecraft:score', 'target': {'type': 'minecraft:fixed', 'name': '#me'}, 'score': 'ip.t'}}}})
    dp.fn('struggle/tick', [
        'scoreboard players add @s ip.sgtime 1',
        'execute if score @s ip.sgtime matches 800.. run return run function ip:struggle/lose',
        # reel or give line
        'execute if predicate ip:sneak_key run scoreboard players add @s ip.sgt 22',
        'execute unless predicate ip:sneak_key run scoreboard players remove @s ip.sgt 18',
        # the catch thrashes: pick a new pull every 8 ticks
        'scoreboard players operation #m8 ip.t = @s ip.sgtime',
        'scoreboard players set #8 ip.t 8',
        'scoreboard players operation #m8 ip.t %= #8 ip.t',
        'execute if score #m8 ip.t matches 0 run function ip:struggle/thrash',
        'scoreboard players operation @s ip.sgz += @s ip.sgv',
        'scoreboard players operation #hw ip.t = @s ip.sgw',
        'scoreboard players operation #hw ip.t /= #2 ip.var',
        'scoreboard players operation #lo ip.t = #hw ip.t',
        'scoreboard players set #hi ip.t 1000',
        'scoreboard players operation #hi ip.t -= #hw ip.t',
        'execute if score @s ip.sgz < #lo ip.t run function ip:struggle/bounce_lo',
        'execute if score @s ip.sgz > #hi ip.t run function ip:struggle/bounce_hi',
        # in the zone?
        'scoreboard players operation #d ip.t = @s ip.sgt',
        'scoreboard players operation #d ip.t -= @s ip.sgz',
        'execute if score #d ip.t matches ..-1 run scoreboard players operation #d ip.t *= #-1 ip.var',
        'scoreboard players set #inzone ip.t 0',
        'execute if score #d ip.t <= #hw ip.t run scoreboard players set #inzone ip.t 1',
        'execute if score #inzone ip.t matches 1 if score @s ip.sg matches 3 run scoreboard players add @s ip.sgp 7',
        'execute if score #inzone ip.t matches 1 unless score @s ip.sg matches 3 run scoreboard players add @s ip.sgp 9',
        'execute if score #inzone ip.t matches 0 run scoreboard players remove @s ip.sgp 5',
        'execute if score @s ip.sgp matches ..-1 run scoreboard players set @s ip.sgp 0',
        # line slack
        'execute if score @s ip.sgt matches ..0 run scoreboard players add @s ip.sglow 1',
        'execute if score @s ip.sgt matches 1.. run scoreboard players set @s ip.sglow 0',
        'execute if score @s ip.sgt matches ..-1 run scoreboard players set @s ip.sgt 0',
        # feedback
        'execute if score #m8 ip.t matches 0 if predicate ip:sneak_key run playsound minecraft:entity.fishing_bobber.retrieve player @s ~ ~ ~ 0.6 1.3',
        'execute if score #m8 ip.t matches 4 if score @s ip.sgt matches 850.. run playsound minecraft:block.note_block.pling player @s ~ ~ ~ 0.7 2',
        'scoreboard players operation #me2 ip.t = @s ip.pid',
        'execute if score #m8 ip.t matches 0 as @e[type=minecraft:marker,tag=ip.sgm] if score @s ip.owner = #me2 ip.t at @s run particle minecraft:splash ~ ~0.2 ~ 0.4 0.1 0.4 0.1 12 force @a[distance=..48]',
        'function ip:hud/struggle',
        # end conditions
        'execute if score @s ip.sgt matches 1000.. run return run function ip:struggle/snap',
        'execute if score @s ip.sglow matches 30.. run return run function ip:struggle/lose',
        'execute if score @s ip.sgp matches 1000.. run return run function ip:struggle/win',
    ])
    dp.fn('struggle/thrash', [
        'execute store result score #j ip.t run random value -7..7',
        'execute if score @s ip.sg matches 3 store result score #j ip.t run random value -11..11',
        'scoreboard players operation @s ip.sgv += #j ip.t',
        'execute if score @s ip.sgv matches 15.. run scoreboard players set @s ip.sgv 14',
        'execute if score @s ip.sgv matches ..-15 run scoreboard players set @s ip.sgv -14',
        # sudden tug on the line
        'execute store result score #tug ip.t run random value 0..9',
        'execute if score #tug ip.t matches 0 run scoreboard players add @s ip.sgt 90',
    ])
    dp.fn('struggle/bounce_lo', [
        'scoreboard players operation @s ip.sgz = #lo ip.t',
        'execute if score @s ip.sgv matches ..-1 run scoreboard players operation @s ip.sgv *= #-1 ip.var',
    ])
    dp.fn('struggle/bounce_hi', [
        'scoreboard players operation @s ip.sgz = #hi ip.t',
        'execute if score @s ip.sgv matches 1.. run scoreboard players operation @s ip.sgv *= #-1 ip.var',
    ])
    end_common = [
        'scoreboard players operation #me ip.t = @s ip.pid',
        'scoreboard players operation #kind ip.t = @s ip.sg',
        'scoreboard players operation #hrod ip.t = @s ip.sgtier',
        'scoreboard players set @s ip.sg 0',
        'title @s actionbar ""',
        'tag @s add ip.me',
    ]
    end_tail = [
        'kill @e[type=minecraft:marker,tag=ip.sgm,predicate=ip:same_owner_marker]',
        'tag @s remove ip.me',
    ]
    dp.fn('struggle/win', end_common + [
        'title @s times 2 25 8',
        'title @s subtitle {"text":"You won the Struggle!","color":"green"}',
        'title @s title {"text":"LANDED!","color":"green","bold":true}',
        'playsound minecraft:entity.player.levelup player @s ~ ~ ~ 0.8 1.2',
        'scoreboard players set #won ip.t 1',
        'execute unless score #kind ip.t matches 3 run function ip:tide/gain_catch',
        'execute as @e[type=minecraft:marker,tag=ip.sgm,predicate=ip:same_owner_marker,limit=1] at @s run function ip:struggle/result',
    ] + end_tail)
    dp.fn('struggle/snap', end_common + [
        'title @s times 2 25 8',
        'title @s subtitle {"text":"Too much tension!","color":"red"}',
        'title @s title {"text":"THE LINE SNAPPED","color":"red","bold":true}',
        'playsound minecraft:entity.item.break player @s ~ ~ ~ 1 0.8',
        'scoreboard players set #won ip.t 0',
        'execute as @e[type=minecraft:marker,tag=ip.sgm,predicate=ip:same_owner_marker,limit=1] at @s run function ip:struggle/result',
    ] + end_tail)
    dp.fn('struggle/lose', end_common + [
        'title @s times 2 25 8',
        'title @s subtitle {"text":"Not enough tension.","color":"gold"}',
        'title @s title {"text":"IT SLIPPED OFF","color":"gold","bold":true}',
        'playsound minecraft:entity.fishing_bobber.splash player @s ~ ~ ~ 1 0.6',
        'scoreboard players set #won ip.t 0',
        'execute as @e[type=minecraft:marker,tag=ip.sgm,predicate=ip:same_owner_marker,limit=1] at @s run function ip:struggle/result',
    ] + end_tail)
    dp.fn('struggle/cancel', end_common + [
    ] + end_tail)
    # result, executed at the marker (where the catch was hooked); #won, #kind, #hrod set
    dp.fn('struggle/result', [
        'execute if score #kind ip.t matches 4 if score #won ip.t matches 1 run function ip:struggle/trophy',
        'execute if score #kind ip.t matches 2 if score #won ip.t matches 1 run function ip:creature/spawn_rare',
        'execute if score #kind ip.t matches 3 run function ip:boss/spawn_for_tier',
        'execute if score #won ip.t matches 0 unless score #kind ip.t matches 3 run function ip:struggle/escaped',
    ])
    dp.fn('struggle/escaped', [
        # Tidebound (the Poseidon set): the Tide never goes back out
        'execute as @a[tag=ip.me,tag=!ip.set_poseidon] run scoreboard players remove @s ip.tide 50',
        'execute as @a[tag=ip.me] if score @s ip.tide matches ..-1 run scoreboard players set @s ip.tide 0',
        'scoreboard players set @a[tag=ip.me] ip.streak 0',
        'particle minecraft:splash ~ ~0.3 ~ 0.6 0.2 0.6 0.1 40 force @a[distance=..48]',
        'particle minecraft:poof ~ ~0.4 ~ 0.4 0.2 0.4 0.03 12 force @a[distance=..48]',
        V.label('escaped', [t('It got away...', 'gray', italic=True)]),
    ])
    dp.fn('struggle/trophy', [
        'function ip:vfx/big/legendary', 'function ip:vfx/helix/gold', 'function ip:vfx/shock/gold',
        V.label('trophy', V.grad('✦ TROPHY CATCH ✦', 0xFFF3B0, 0xFFA21F, bold=True)),
        'execute as @a[tag=ip.me] run loot give @s loot ip:items/trophy_fish',
        'execute as @a[tag=ip.me] run loot give @s loot ip:fishing/trophy_bonus',
        'execute as @a[tag=ip.me] run scoreboard players set #g ip.t 100',
        'execute as @a[tag=ip.me] run function ip:tide/apply_gain',
        'particle minecraft:totem_of_undying ~ ~0.5 ~ 0.5 0.5 0.5 0.3 40 force @a[distance=..48]',
        f'tellraw @a[tag=ip.me] {js([t("✦ ", "gold"), t("Trophy catch! ", "gold", bold=True), t("+Bonus treasure and +100 Tide.", "gray")])}',
    ])
    dp.loot('fishing/trophy_bonus', {'pools': [{'rolls': 2, 'entries': [
        {'type': 'minecraft:loot_table', 'value': 'minecraft:gameplay/fishing/treasure', 'weight': 3},
        {'type': 'minecraft:loot_table', 'value': 'ip:items/sea_salt', 'weight': 3,
         'modifier': {'type': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': 2, 'max': 4}}},
        {'type': 'minecraft:loot_table', 'value': 'ip:items/ench_cod', 'weight': 2},
        {'type': 'minecraft:loot_table', 'value': 'ip:items/sea_chest', 'weight': 2},
    ]}]})
    # player death ends a struggle
    dp.adv('struggle/died', {'criteria': {'d': {'trigger': 'minecraft:entity_killed_player'}},
                             'rewards': {'function': 'ip:struggle/died'}})
    dp.fn('struggle/died', [
        'advancement revoke @s only ip:struggle/died',
        'execute if score @s ip.sg matches 1.. run function ip:struggle/cancel',
    ])


# ------------------------------------------------------------------ chests
CHEST_TIERS = [('sea_chest', 1), ('great_sea_chest', 2), ('will_of_ocean', 3), ('tidal_cache', 4)]


def chests(dp):
    for cid, tier in CHEST_TIERS:
        dp.adv(f'chest/open_{cid}', {
            'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
                'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': cid}}}}}}},
            'rewards': {'function': f'ip:chest/open_{cid}'}})
        dp.fn(f'chest/open_{cid}', [
            f'advancement revoke @s only ip:chest/open_{cid}',
            f'scoreboard players set #tier ip.t {tier}',
            f'data modify storage ip:tmp chest.model set value "ip:{cid}"',
            'function ip:chest/spawn with storage ip:tmp chest',
        ])
    dp.fn('chest/spawn', [
        '$execute anchored eyes positioned ^ ^-0.3 ^1.7 run summon minecraft:item_display ~ ~ ~ {Tags:["ip.fx","ip.fx_chest","ip.new"],item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"$(model)"}},item_display:"fixed",billboard:"fixed",teleport_duration:2,transformation:{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],scale:[0.9f,0.9f,0.9f]},brightness:{sky:15,block:15}}',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,limit=1] ip.owner = @s ip.pid',
        'scoreboard players operation @e[type=minecraft:item_display,tag=ip.new,limit=1] ip.tier = #tier ip.t',
        'scoreboard players set @e[type=minecraft:item_display,tag=ip.new,limit=1] ip.age 0',
        'tag @e[type=minecraft:item_display,tag=ip.new] remove ip.new',
        'playsound minecraft:block.chest.locked player @a ~ ~ ~ 1 0.7',
    ])
    dp.fn('chest/fx_tick', [
        'scoreboard players add @s ip.age 1',
        'execute if score @s ip.age matches ..24 run tp @s ~ ~0.015 ~ ~24 ~',
        'execute if score @s ip.age matches ..24 run particle minecraft:end_rod ~ ~0.2 ~ 0.3 0.3 0.3 0.02 2 force @a[distance=..32]',
        'execute if score @s ip.tier matches 2.. if score @s ip.age matches ..24 run particle minecraft:glow ~ ~0.2 ~ 0.4 0.4 0.4 0.02 2 force @a[distance=..32]',
        'execute if score @s ip.tier matches 3 if score @s ip.age matches ..24 run particle minecraft:totem_of_undying ~ ~0.2 ~ 0.4 0.4 0.4 0.15 3 force @a[distance=..32]',
        'execute if score @s ip.age matches 1 if score @s ip.tier matches 1 run function ip:vfx/helix/uncommon',
        'execute if score @s ip.age matches 1 if score @s ip.tier matches 2 run function ip:vfx/helix/rare',
        'execute if score @s ip.age matches 1 if score @s ip.tier matches 3 run function ip:vfx/helix/legendary',
        'execute if score @s ip.age matches 12 if score @s ip.tier matches 3 run function ip:vfx/charge/legendary',
        'execute if score @s ip.age matches 1 if score @s ip.tier matches 4 run function ip:vfx/helix/tidal',
        'execute if score @s ip.age matches 12 if score @s ip.tier matches 4 run function ip:vfx/charge/tidal',
        'execute if score @s ip.tier matches 4 if score @s ip.age matches ..24 run particle minecraft:bubble_pop ~ ~0.2 ~ 0.4 0.4 0.4 0.05 3 force @a[distance=..32]',
        'execute if score @s ip.age matches 8 run playsound minecraft:block.note_block.chime player @a ~ ~ ~ 0.6 0.9',
        'execute if score @s ip.age matches 16 run playsound minecraft:block.note_block.chime player @a ~ ~ ~ 0.6 1.2',
        'execute if score @s ip.age matches 24 run playsound minecraft:block.note_block.chime player @a ~ ~ ~ 0.6 1.6',
        'execute if score @s ip.age matches 28 run function ip:chest/pop',
    ])
    dp.fn('chest/pop', [
        'scoreboard players operation #o ip.t = @s ip.owner',
        'playsound minecraft:block.chest.open player @a ~ ~ ~ 1 1',
        'particle minecraft:poof ~ ~0.2 ~ 0.3 0.3 0.3 0.05 20 force @a[distance=..32]',
        'execute if score @s ip.tier matches 1 run function ip:vfx/burst/uncommon',
        'execute if score @s ip.tier matches 2 run function ip:vfx/big/rare',
        'execute if score @s ip.tier matches 3 run function ip:vfx/big/legendary',
        'execute if score @s ip.tier matches 3 run function ip:vfx/shock/legendary',
        'execute if score @s ip.tier matches 1 run particle minecraft:happy_villager ~ ~0.2 ~ 0.5 0.5 0.5 0.1 20 force @a[distance=..32]',
        'execute if score @s ip.tier matches 2 run particle minecraft:firework ~ ~0.2 ~ 0.2 0.2 0.2 0.15 40 force @a[distance=..32]',
        'execute if score @s ip.tier matches 2 run playsound minecraft:entity.player.levelup player @a ~ ~ ~ 0.8 1.3',
        'execute if score @s ip.tier matches 3 run particle minecraft:totem_of_undying ~ ~0.2 ~ 0.3 0.3 0.3 0.6 120 force @a[distance=..48]',
        'execute if score @s ip.tier matches 3 run playsound minecraft:ui.toast.challenge_complete player @a ~ ~ ~ 1 1',
        'scoreboard players set #given ip.t 0',
        'execute as @a if score @s ip.pid = #o ip.t run scoreboard players set #given ip.t 1',
        'execute if score #given ip.t matches 0 if score @s ip.tier matches 1 run loot spawn ~ ~ ~ loot ip:chests/sea_chest',
        'execute if score #given ip.t matches 0 if score @s ip.tier matches 2 run loot spawn ~ ~ ~ loot ip:chests/great_sea_chest',
        'execute if score #given ip.t matches 0 if score @s ip.tier matches 3 run loot spawn ~ ~ ~ loot ip:chests/will_of_ocean',
        'execute if score @s ip.tier matches 1 as @a if score @s ip.pid = #o ip.t run loot give @s loot ip:chests/sea_chest',
        'execute if score @s ip.tier matches 2 as @a if score @s ip.pid = #o ip.t run loot give @s loot ip:chests/great_sea_chest',
        'execute if score @s ip.tier matches 3 as @a if score @s ip.pid = #o ip.t run loot give @s loot ip:chests/will_of_ocean',
        'execute if score #given ip.t matches 0 if score @s ip.tier matches 4 run loot spawn ~ ~ ~ loot ip:chests/tidal_cache',
        'execute if score @s ip.tier matches 4 as @a if score @s ip.pid = #o ip.t run loot give @s loot ip:chests/tidal_cache',
        'execute if score @s ip.tier matches 4 run function ip:tidal/cache_pop',
        'execute if score @s ip.tier matches 3 as @a if score @s ip.pid = #o ip.t run tellraw @a [{"text":"✦ ","color":"gold"},{"selector":"@s","color":"yellow"},{"text":" opened a ","color":"gray"},{"text":"Will of the Ocean","color":"gold","bold":true},{"text":"!","color":"gray"}]',
        'kill @s',
    ])


def build(dp):
    hook(dp)
    currents(dp)
    fishing_tables(dp)
    catch(dp)
    tide(dp)
    hud(dp)
    struggle(dp)
    chests(dp)
