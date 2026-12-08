"""Load, tick, scoreboards, player setup and shared utilities."""
import json
from core import NS, js, t, MYTHIC_SEA

PACK_VERSION = '0.8.4'
RP_KEY = 'ip.rp.v' + PACK_VERSION.replace('.', '_')

OBJECTIVES = {
    'ip.var': 'dummy', 'ip.t': 'dummy', 'ip.pid': 'dummy', 'ip.uid': 'dummy', 'ip.owner': 'dummy',
    'ip.rodu': 'minecraft.used:minecraft.carrot_on_a_stick',
    'ip.hornu': 'minecraft.used:minecraft.goat_horn',
    'ip.leave': 'minecraft.custom:minecraft.leave_game',
    'ip.menu': 'trigger',
    # computed stats
    'ip.scc': 'dummy', 'ip.tg': 'dummy', 'ip.trc': 'dummy', 'ip.sw': 'dummy', 'ip.ss': 'dummy',
    'ip.sz': 'dummy', 'ip.cdr': 'dummy', 'ip.cmag': 'dummy', 'ip.rodt': 'dummy',
    # equipment contributions
    'ip.e_scc': 'dummy', 'ip.e_tg': 'dummy', 'ip.e_venom': 'dummy', 'ip.e_glow': 'dummy', 'ip.e_glide': 'dummy', 'ip.e_grace': 'dummy', 'ip.e_conduit': 'dummy', 'ip.e_trc': 'dummy', 'ip.e_sw': 'dummy', 'ip.e_sz': 'dummy', 'ip.e_cdr': 'dummy',
    'ip.e_ss': 'dummy', 'ip.e_s1': 'dummy', 'ip.e_s2': 'dummy', 'ip.e_s3': 'dummy', 'ip.e_s4': 'dummy', 'ip.e_s5': 'dummy',
    'ip.tpcd': 'dummy', 'ip.gtn': 'dummy', 'ip.e_slow': 'dummy', 'ip.e_nodrain': 'dummy', 'ip.e_nv': 'dummy', 'ip.e_kb': 'dummy', 'ip.e_comb': 'dummy', 'ip.e_abyss': 'dummy',
    # tide
    'ip.tide': 'dummy', 'ip.idle': 'dummy', 'ip.streak': 'dummy', 'ip.hud': 'dummy', 'ip.tgl': 'dummy', 'ip.tgs': 'dummy',
    # callings
    'ip.c_vit': 'dummy', 'ip.c_hunt': 'dummy', 'ip.c_shell': 'dummy', 'ip.c_cur': 'dummy',
    'ip.c_fort': 'dummy', 'ip.hotd': 'dummy', 'ip.msun': 'dummy', 'ip.mcoil': 'dummy', 'ip.sunap': 'dummy', 'ip.coilap': 'dummy', 'ip.vitap': 'dummy', 'ip.curap': 'dummy',
    # cooldowns
    'ip.lcd': 'dummy', 'ip.combcd': 'dummy', 'ip.fincd': 'dummy', 'ip.ripcd': 'dummy', 'ip.bubble': 'dummy',
    'ip.cc_calm': 'dummy', 'ip.cc_moon': 'dummy', 'ip.cc_storm': 'dummy',
    # struggle
    'ip.sg': 'dummy', 'ip.sgt': 'dummy', 'ip.sgz': 'dummy', 'ip.sgv': 'dummy', 'ip.sgp': 'dummy',
    'ip.sgtime': 'dummy', 'ip.sgw': 'dummy', 'ip.sglow': 'dummy', 'ip.sgtier': 'dummy',
    # hooks
    'ip.out': 'dummy', 'ip.r1': 'dummy', 'ip.r2': 'dummy', 'ip.r3': 'dummy', 'ip.hrod': 'dummy',
    # bite alert: bobber settle counter, player setting (0 loud, 1 quiet, 2 off)
    'ip.bst': 'dummy', 'ip.alert': 'dummy', 'ip.opens': 'dummy', 'ip.shcd': 'dummy', 'ip.pull': 'dummy',
    # mobs / bosses / effects
    'ip.age': 'dummy', 'ip.hp': 'dummy', 'ip.cd1': 'dummy', 'ip.cd2': 'dummy', 'ip.cd3': 'dummy',
    'ip.cd4': 'dummy', 'ip.stun': 'dummy', 'ip.busy': 'dummy', 'ip.alone': 'dummy', 'ip.tier': 'dummy',
    'ip.bossuid': 'dummy', 'ip.anim': 'dummy',
}

CONSTS = [2, 3, 4, 5, 6, 8, 10, 12, 15, 16, 18, 20, 25, 40, 50, 60, 80, 85, 100, 150, 400, 1000, -1]


def build(dp):
    lines = []
    for obj, crit in OBJECTIVES.items():
        lines.append(f'scoreboard objectives add {obj} {crit}')
    for c in CONSTS:
        lines.append(f'scoreboard players set #{c} ip.var {c}')
    lines += [
        'execute unless score #ver ip.var matches 3.. run function ip:setup/first_load',
        'scoreboard players set #ver ip.var 3',
        'function ip:setup/hud_tables',
        'function ip:setup/item_tables',
        'function ip:setup/bossbars',
        'function ip:setup/conch_bar',
        'schedule function ip:tick_slow 20t replace',
        # every pack recipe shows in the recipe book from the start (also for players online during a /reload)
        'execute as @a run function ip:player/recipes',
        # v0.7.1: equipment attribute bonuses apply to everyone online after an update
        'execute as @a[tag=ip.init] run function ip:eq/recalc',
    ] + (['function ip:mythic/load'] if MYTHIC_SEA else []) + [   # v0.8: is the Mythic Sea loaded? (needs a restart)
    ]
    dp.fn('load', lines)
    recs = sorted(p.split('/')[-1][:-5] for p in dp.files if p.startswith('data/ip/recipe/'))
    dp.fn('player/recipes', [f'recipe give @s ip:{r}' for r in recs])
    dp.fn('setup/first_load', [
        'scoreboard players set #pid ip.var 0',
        'scoreboard players set #uid ip.var 0',
        'scoreboard players set #conch ip.var 0',
        'scoreboard players set #conch_t ip.var 0',
        # leftovers from v0.2 (enchanting-table version)
        *[f'scoreboard objectives remove {o}' for o in
          ('ip', 'ip.pick', 'ip.bow', 'ip.life', 'ip.cd_melon', 'ip.cd_reaper', 'ip.cd_void', 'ip.cd_hit')],
        f'tellraw @a {js([t("[Item Progression] ", "dark_aqua"), t("v0.4 Fishing loaded. Read your Fisher’s Almanac to start.", "aqua")])}',
    ])
    dp.json('data/minecraft/tags/function/load.json', {'values': [f'{NS}:load']})
    dp.json('data/minecraft/tags/function/tick.json', {'values': [f'{NS}:tick']})
    dp.json(f'data/{NS}/damage_type/sea_strike.json', {'message_id': 'mob', 'scaling': 'when_caused_by_living_non_player',
                                                       'exhaustion': 0.1})
    dp.json('data/minecraft/tags/damage_type/bypasses_armor.json', {'replace': False, 'values': [f'{NS}:sea_strike']})

    dp.fn('tick', [
        'scoreboard players add #tick ip.var 1',
        'scoreboard players operation #t10 ip.var = #tick ip.var',
        'scoreboard players operation #t10 ip.var %= #10 ip.var',
        'scoreboard players operation #t5 ip.var = #tick ip.var',
        'scoreboard players operation #t5 ip.var %= #5 ip.var',
        'execute as @a[tag=!ip.init] run function ip:player/init',
    ] + ([  # v0.8 Mythic Sea trips and arenas
        'execute as @e[type=minecraft:marker,tag=ip.mtrip] at @s run function ip:mythic/trip_tick',
        'execute as @e[type=minecraft:marker,tag=ip.marena] at @s run function ip:mythic/arena_tick',
    ] if MYTHIC_SEA else []) + [
        'execute as @a at @s run function ip:player/tick',
        'execute as @e[type=minecraft:fishing_bobber,tag=!ip.hk] run function ip:fish/hook_init',
        'execute as @e[type=minecraft:fishing_bobber,tag=ip.hk] at @s run function ip:fish/hook_tick',
        'execute as @e[type=minecraft:marker,tag=ip.hkm] run function ip:fish/cur_marker_age',
        'execute as @e[type=minecraft:marker,tag=ip.wake] at @s run function ip:fish/cur_wake_age',
        'execute as @e[type=minecraft:text_display,tag=ip.bite] at @s run function ip:fish/bite_tick',
        'execute if score #t5 ip.var matches 0 as @e[tag=ip.sc] at @s run function ip:creature/tick',
        'execute as @e[tag=ip.boss] at @s run function ip:boss/tick',
        'execute as @e[tag=ip.fx] at @s run function ip:fx/tick',
        'execute as @e[tag=ip.vfx] at @s run function ip:vfx/tick',
        'execute as @e[type=minecraft:item_display,tag=ip.glow] run function ip:vfx/glow_tick',
        # Squall Trident bolts, and trident damage banked on mobs
        'execute as @e[type=minecraft:item_display,tag=ip.qb] at @s run function ip:weapon/squall_tick',
        # v0.8: the maces are gone; clear any left orbiting
        'kill @e[type=minecraft:item_display,tag=ip.mace]',
        'execute as @e[type=minecraft:item_display,tag=ip.pb] at @s run function ip:weapon/pbolt_tick',
        'execute as @e[type=minecraft:marker,tag=ip.wave] at @s run function ip:weapon/wave_tick',
        # v0.6 Tidal Waves
        'execute as @e[type=minecraft:marker,tag=ip.tidal] at @s run function ip:tidal/tick',
        'execute if score #t10 ip.var matches 0 if score #wave ip.var matches 1.. run function ip:tidal/watch',
        'execute as @e[tag=ip.qpend] run function ip:weapon/squall_flush',
        # the Leviathan's body
        'execute as @e[type=minecraft:interaction,tag=ip.lhit] if data entity @s attack run function ip:boss/leviathan/body_hit',
        # v0.8.5: a right click on a boss's body box would swallow the click; pass it on to the held weapon
        'execute as @e[type=minecraft:interaction,tag=ip.lhit] if data entity @s interaction run function ip:boss/part_use',
        'execute as @e[type=minecraft:area_effect_cloud,tag=!ip.aecseen] run function ip:gear/kraken_check',
        'execute if score #t5 ip.var matches 0 as @e[type=minecraft:area_effect_cloud,tag=ip.kraken] at @s run function ip:gear/kraken_tick',
        'execute if score #t5 ip.var matches 0 as @e[tag=ip.drenched] at @s run function ip:gear/drench_tick',
        'execute as @e[tag=ip.act] at @s run function ip:creature/act',
        # display bodies turn with the creature that carries them; orphans (after a death) vanish
        'execute as @e[tag=ip.has_part] run function ip:creature/part_sync',
        'execute as @e[type=minecraft:item_display,tag=ip.part] if predicate ip:part_loose at @s run function ip:creature/part_drop',
    ])
    dp.fn('creature/part_sync', [
        'data modify storage ip:tmp rot set from entity @s Rotation',
        'execute on passengers if entity @s[tag=ip.part] run data modify entity @s Rotation set from storage ip:tmp rot',
    ])
    dp.fn('creature/part_drop', [
        'particle minecraft:poof ~ ~0.3 ~ 0.3 0.3 0.3 0.02 8',
        'kill @s',
    ])
    dp.predicate('chance_quarter', {'type': 'minecraft:random_chance', 'chance': 0.25})
    dp.predicate('no_vehicle', {'type': 'minecraft:inverted', 'term': {
        'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:vehicle': {}}}})
    # a body part whose creature died (it rides the corpse until it is removed) or is gone
    dp.predicate('part_loose', {'type': 'minecraft:any_of', 'terms': [
        {'type': 'minecraft:inverted', 'term': {
            'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:vehicle': {}}}},
        {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {
            'minecraft:vehicle': {'minecraft:nbt': '{Health:0.0f}'}}}]})
    # once per second
    dp.fn('tick_slow', [
        'schedule function ip:tick_slow 20t replace',
        'execute as @a at @s run function ip:player/tick_slow',
        'execute as @e[type=minecraft:item_display,tag=ip.wglow] at @s run function ip:fish/wglow_check',
        'function ip:conch/tick_slow',
        'function ip:boss/bars_cleanup',
        'execute as @e[tag=ip.sc,tag=!ip.boss] at @s run function ip:creature/tick_slow',
        'execute as @e[tag=ip.boss] at @s run function ip:boss/tick_slow',
        'execute as @e[tag=ip.lpart] run function ip:boss/leviathan/orphan',
        'execute as @e[tag=ip.hpart] run function ip:boss/leviathan/orphan',
        'execute as @e[type=minecraft:interaction,tag=ip.bpart] run function ip:boss/leviathan/orphan',
        'execute as @e[type=minecraft:marker,tag=ip.palt] run function ip:boss/poseidon/orphan',
    ] + (['function ip:mythic/slow'] if MYTHIC_SEA else []))

    # ------------------------------------------------------------ player
    dp.fn('player/init', [
        'tag @s add ip.init',
        'function ip:player/recipes',
        'scoreboard players add #pid ip.var 1',
        'scoreboard players operation @s ip.pid = #pid ip.var',
        'scoreboard players set @s ip.tide 0',
        'scoreboard players set @s ip.idle 0',
        # cooldowns start at zero (an unset score fails "matches 0" checks)
        *[f'scoreboard players set @s {o} 0' for o in ('ip.lcd', 'ip.combcd', 'ip.fincd', 'ip.ripcd', 'ip.riph', 'ip.bubble',
                                                       'ip.cc_calm', 'ip.cc_moon', 'ip.cc_storm', 'ip.sg', 'ip.alert',
                                                       'ip.shcd', 'ip.pull')],
        'function ip:eq/init_storage',
        'function ip:eq/recalc',
        'loot give @s loot ip:items/almanac',
        f'tellraw @s {js([t("⚓ ", "dark_aqua"), t("Welcome! You got the ", "aqua"), t("Fisher’s Almanac", "gold"), t(". It explains everything in this pack.", "aqua")])}',
        'scoreboard players enable @s ip.menu',
        'function ip:player/rp_check',
    ])
    # The resource pack answers this key; without the current pack the client shows the fallback warning.
    dp.fn('player/rp_check', [
        # the fallback carries its own red (legacy colour code); the pack's answer stays dark gray
        'tellraw @s ' + json.dumps({'translate': RP_KEY, 'color': 'dark_gray', 'fallback':
            '\u00a7c⚠ Item Progression: your resource pack is missing or older than v' + PACK_VERSION +
            '. Install the v' + PACK_VERSION + ' resource pack, or new mobs and items show as purple-black cubes.'},
            ensure_ascii=False),
    ])
    dp.fn('player/tick', [
        'execute if score @s ip.deaths matches 1.. run function ip:player/died',
    ] + (['execute if score #t10 ip.var matches 0 if entity @s[tag=ip.mback] run function ip:mythic/back_check'] if MYTHIC_SEA else []) + [
        'execute if score @s ip.menu matches 1.. run function ip:menu/dispatch',
        # right click with a rod weapon (carrot on a stick base)
        'execute if score @s ip.rodu matches 1.. run function ip:weapon/use',
        'execute if score #t10 ip.var matches 0 run function ip:weapon/retire',
        # reeling in a bite the pack timed (fishing rod use)
        'execute if score @s ip.hbite matches 1.. run function ip:fish/cur_reel',
        'execute if score @s ip.hbite matches 1.. run scoreboard players remove @s ip.hbite 1',
        'scoreboard players set @s ip.vcatch 0',
        # conch use
        'execute if score @s ip.hornu matches 1.. run function ip:conch/used',
        # cooldowns
        'execute if score @s ip.lcd matches 1.. run scoreboard players remove @s ip.lcd 1',
        'execute if score @s ip.combcd matches 1.. run scoreboard players remove @s ip.combcd 1',
        'execute if score @s ip.fincd matches 1.. run scoreboard players remove @s ip.fincd 1',
        'execute if score @s ip.ripcd matches 1.. run scoreboard players remove @s ip.ripcd 1',
        'execute if score @s ip.bcd matches 1.. run scoreboard players remove @s ip.bcd 1',
        'execute if score @s ip.hcd matches 1 if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{ew:"blink"}}] run effect give @s minecraft:instant_health 1 0 true',
        'execute if score @s ip.hcd matches 1.. run scoreboard players remove @s ip.hcd 1',
        'execute if score @s ip.qcd matches 1.. run scoreboard players remove @s ip.qcd 1',
        'execute if score @s ip.pcd matches 1.. run scoreboard players remove @s ip.pcd 1',
        'execute if score @s ip.wcd matches 1.. run scoreboard players remove @s ip.wcd 1',
        'execute if score @s ip.lbc matches 1.. run scoreboard players remove @s ip.lbc 1',
        # one-tick impulse tags from last tick
        'tag @s remove ip.imp_dash',
        'tag @s remove ip.imp_jump',
        'tag @s remove ip.imp_launch',
        'tag @s remove ip.busy',
        # struggle
        'execute if score @s ip.sg matches 1.. run function ip:struggle/tick',
        # short knock-up from boss slams
        'execute if entity @s[tag=ip.knocked] run function ip:util/knock_tick',
        # Siren Song drag
        'execute if entity @s[tag=ip.pulled] at @s run function ip:creature/ab/pull_tick',
        # Siren's Horn cooldown
        'execute if score @s ip.shcd matches 1.. run scoreboard players remove @s ip.shcd 1',
        # Glow Gland in the offhand
        'execute if score #t10 ip.var matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{id:"glow_gland"}}] run effect give @s minecraft:night_vision 15 0 true',
        # movement items
        'execute if items entity @s weapon.offhand ' + '*[minecraft:custom_data~{ip:{id:"dolphin_fin"}}] run function ip:gear/fin_tick',
        'execute if items entity @s weapon.offhand ' + '*[minecraft:custom_data~{ip:{id:"bubble_charm"}}] run function ip:gear/bubble_tick',
        'function ip:gear/riptide_tick',
        'execute if score @s ip.e_glide matches 1.. if predicate ip:sneak_key if predicate ip:airborne run effect give @s minecraft:slow_falling 1 0 true',
        # every 10 ticks: stats, set bonuses, sea slayer, HUD
        'execute if score #t10 ip.var matches 0 run function ip:stats/calc',
        'execute unless score @s ip.sg matches 1.. if score #t10 ip.var matches 0 run function ip:hud/tide_maybe',
        # remember input state for edge detection
        'tag @s remove ip.was_sneak',
        'execute if predicate ip:sneak_key run tag @s add ip.was_sneak',
        'tag @s remove ip.was_jump',
        'execute if predicate ip:jump_key run tag @s add ip.was_jump',
    ])
    dp.fn('player/tick_slow', [
        'scoreboard players enable @s ip.menu',
        'function ip:tide/drain',
        'execute if entity @s[tag=!ip.m08] if score @s ip.pid matches 1.. run function ip:player/migrate08',
        'function ip:gear/callings_apply',
        'execute if score @s ip.cc_calm matches 1.. run scoreboard players remove @s ip.cc_calm 1',
        'execute if score @s ip.cc_moon matches 1.. run scoreboard players remove @s ip.cc_moon 1',
        'execute if score @s ip.cc_storm matches 1.. run scoreboard players remove @s ip.cc_storm 1',
        'execute if score @s ip.hud matches 1.. run scoreboard players remove @s ip.hud 1',
        # rejoin: cancel a struggle that was running when they left
        'execute if score @s ip.leave matches 1.. run function ip:player/rejoin',
        'function ip:mythic/player_slow',
    ])
    dp.fn('player/rejoin', [
        'scoreboard players set @s ip.leave 0',
        'function ip:player/rp_check',
        'function ip:player/recipes',
        'function ip:eq/recalc',
        'execute if score @s ip.sg matches 1.. run function ip:struggle/cancel',
    ] + (['execute if dimension ip:mythic_sea run function ip:mythic/rejoin'] if MYTHIC_SEA else []))

    # ------------------------------------------------------------ input predicates
    dp.predicate('sneak_key', {'type': 'minecraft:entity_properties', 'entity': 'this',
                               'predicate': {'minecraft:type_specific/player': {'input': {'sneak': True}}}})
    dp.predicate('jump_key', {'type': 'minecraft:entity_properties', 'entity': 'this',
                              'predicate': {'minecraft:type_specific/player': {'input': {'jump': True}}}})
    dp.predicate('on_ground', {'type': 'minecraft:entity_properties', 'entity': 'this',
                               'predicate': {'minecraft:flags': {'is_on_ground': True}}})
    dp.predicate('in_water', {'type': 'minecraft:entity_properties', 'entity': 'this',
                              'predicate': {'minecraft:flags': {'is_in_water': True}}})
    dp.predicate('swimming', {'type': 'minecraft:entity_properties', 'entity': 'this',
                              'predicate': {'minecraft:flags': {'is_swimming': True}}})

    # ------------------------------------------------------------ utilities
    # Deal damage from a player: run as the victim, attacker tagged ip.atk. Needs storage ip:tmp dmg.amt
    dp.fn('util/dmg_by_player', [
        '$damage @s $(amt) minecraft:player_attack by @p[tag=ip.atk,limit=1]',
    ])
    # Deal damage from a mob: run as the victim, attacker tagged ip.atkm
    dp.fn('util/dmg_by_mob', [
        # v0.8: sea creature and boss strikes go through armour (Sea Ward is what protects you)
        '$damage @s $(amt) ip:sea_strike by @e[tag=ip.atkm,limit=1]',
    ])
    dp.fn('util/dmg_generic', [
        '$damage @s $(amt) minecraft:magic',
    ])
    # Fling the executing entity toward the player tagged ip.me (like a fished item)
    dp.fn('util/fling', [
        'execute store result score #x ip.t run data get entity @s Pos[0] 100',
        'execute store result score #y ip.t run data get entity @s Pos[1] 100',
        'execute store result score #z ip.t run data get entity @s Pos[2] 100',
        'execute as @p[tag=ip.me] store result score #px ip.t run data get entity @s Pos[0] 100',
        'execute as @p[tag=ip.me] store result score #py ip.t run data get entity @s Pos[1] 100',
        'execute as @p[tag=ip.me] store result score #pz ip.t run data get entity @s Pos[2] 100',
        'scoreboard players operation #px ip.t -= #x ip.t',
        'scoreboard players operation #py ip.t -= #y ip.t',
        'scoreboard players operation #pz ip.t -= #z ip.t',
        # horizontal speed ~0.12 per block (mobs have more drag than items), capped so long casts
        # don't launch them past the player; vertical: dy*0.1 + 0.5, capped at 0.9
        'execute if score #px ip.t matches 2001.. run scoreboard players set #px ip.t 2000',
        'execute if score #px ip.t matches ..-2001 run scoreboard players set #px ip.t -2000',
        'execute if score #pz ip.t matches 2001.. run scoreboard players set #pz ip.t 2000',
        'execute if score #pz ip.t matches ..-2001 run scoreboard players set #pz ip.t -2000',
        'execute store result entity @s Motion[0] double 0.0012 run scoreboard players get #px ip.t',
        'scoreboard players add #py ip.t 500',
        'execute if score #py ip.t matches 901.. run scoreboard players set #py ip.t 900',
        'execute if score #py ip.t matches ..299 run scoreboard players set #py ip.t 300',
        'execute store result entity @s Motion[1] double 0.001 run scoreboard players get #py ip.t',
        'execute store result entity @s Motion[2] double 0.0012 run scoreboard players get #pz ip.t',
    ])
    dp.fn('util/knock_tick', [
        'scoreboard players remove @s ip.k 1',
        'execute if score @s ip.k matches ..0 run effect clear @s minecraft:levitation',
        'execute if score @s ip.k matches ..0 run tag @s remove ip.knocked',
    ])
    # new unique id for the executing entity
    dp.fn('util/new_uid', [
        'scoreboard players add #uid ip.var 1',
        'scoreboard players operation @s ip.uid = #uid ip.var',
    ])
