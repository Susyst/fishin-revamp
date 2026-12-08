"""Sea creatures: spawning from catches, names with health, abilities with readable warnings, drops."""
import sys_vfx as V
from core import NS, js, t, snbt
import sys_fx
from sys_fx import payload, projectile

PROP = 'id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:%s"}'


def prop(model):
    return '{' + PROP % model + '}'


def dyed(item, rgb):
    return '{id:"minecraft:leather_%s",count:1,components:{"minecraft:dyed_color":%d}}' % (item, rgb)


def held(item):
    # held weapon that adds nothing to the mob's damage
    return '{id:"minecraft:%s",count:1,components:{"minecraft:attribute_modifiers":[]}}' % item


NO_DROPS = 'drop_chances:{head:0.0f,chest:0.0f,legs:0.0f,feet:0.0f,mainhand:0.0f,offhand:0.0f}'
INVISIBLE = 'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b,ambient:1b}],'
LEATHER_ARMOR = {'chest': 3, 'legs': 2, 'feet': 1}


def skin(name, slot):
    """A custom skin piece (rp/mobs.py): chest = torso and arms, feet = whole legs."""
    return ('{id:"minecraft:music_disc_far",count:1,components:{"minecraft:equippable":{slot:"%s",asset_id:"ip:mob_%s"},'
            '"minecraft:attribute_modifiers":[],"!minecraft:jukebox_playable":{}}}' % (slot, name))


def skinned(name, equip, head_model=None):
    """Swap dyed leather for the creature's own skin; keeps held items. Returns (equip, armor points kept)."""
    armor = sum(LEATHER_ARMOR.get(k, 0) for k in equip if equip[k].startswith('{id:"minecraft:leather_'))
    out = {k: v for k, v in equip.items() if k not in ('chest', 'legs', 'feet')}
    out['chest'] = skin(name, 'chest')
    out['feet'] = skin(name, 'feet')
    if head_model:
        out['head'] = prop(head_model)
    return out, armor

# id: name, color, mob, hp, dmg, speed, extra attrs, equipment, tier tag, extra nbt, flags
C = {}


SKIN_HEADS = {'sea_walker': 'sea_walker_face', 'barnacle_brute': 'barnacle_brute_face', 'boarding_pirate': 'boarding_pirate_face',
              'deep_lurker': 'lurker_face', 'siren': 'siren_face', 'bellringer': 'bellringer_face',
              'siren_thrall': 'siren_thrall_face', 'storm_rider': 'storm_rider_face'}
SKINNED = {'sea_walker', 'ink_spitter', 'drowned_diver', 'barnacle_brute', 'reef_knight', 'boarding_pirate',
           'deep_lurker', 'siren', 'bellringer', 'siren_thrall', 'storm_rider',
           'wave_warden_1', 'wave_warden_2', 'wave_warden_3', 'wave_warden_4',
           'tide_sovereign_1', 'tide_sovereign_2', 'tide_sovereign_3', 'tide_sovereign_4'}
# creatures that share one skin (the Wave Warden comes in one strength per rod tier)
SKIN_ALIAS = {f'wave_warden_{n}': 'wave_warden' for n in range(1, 5)}
SKIN_HEADS.update({f'wave_warden_{n}': 'wave_warden_face' for n in range(1, 5)})
# v0.8: the Tide Sovereign replaces the Warden once its angler has beaten Poseidon
SKIN_ALIAS.update({f'tide_sovereign_{n}': 'tide_sovereign' for n in range(1, 5)})
SKIN_HEADS.update({f'tide_sovereign_{n}': 'tide_sovereign_face' for n in range(1, 5)})
HEAD_ONLY = {'brine_squid', 'thunder_squid', 'maelstrom_kraken', 'mossback_hatchling'}     # the 3D head model is the whole creature
# guardian-based creatures: an invisible guardian carries a display model that turns with it
BODY = {'reef_stalker': 'reef_stalker_body', 'coral_guard': 'coral_guard_body', 'angler': 'angler_body',
        'tempest_eel': 'tempest_eel_body'}


def body_passenger(model, y=-0.42, scale=1.0):
    return ('Passengers:[{id:"minecraft:item_display",Tags:["ip.part"],item_display:"fixed",teleport_duration:2,'
            'item:{id:"minecraft:music_disc_far",count:1,components:{"minecraft:item_model":"ip:%s"}},'
            'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,%sf,0f],'
            'scale:[%sf,%sf,%sf]}}],' % (model, y, scale, scale, scale))


def creature(cid, name, mob, hp, tier, dmg=None, speed=None, equip=None, scale=None, kb=None,
             extra='', flags=(), rare=False, bestiary=True, lore=None):
    armor = None
    equip = equip or {}
    if cid in SKINNED:
        equip, leather = skinned(SKIN_ALIAS.get(cid, cid), equip, SKIN_HEADS.get(cid))
        armor = 2.0 + leather          # zombie base armour + what the leather gave before
        extra = INVISIBLE + extra
    elif cid in HEAD_ONLY:
        extra = INVISIBLE + extra
    elif cid in BODY:
        extra = INVISIBLE + body_passenger(BODY[cid]) + extra
        flags = set(flags) | {'has_part'}
    # v0.5 made sea creatures 60% tougher; v0.7.1 (playtest: "underwhelming") doubles their health,
    # nearly doubles their damage, and makes them 20% faster and 15% bigger (not the ones with a ridden body model)
    hp = round(hp * 2.0)
    if dmg is not None:
        dmg = round(dmg * 1.9, 1)
    if speed is not None:
        speed = round(speed * 1.2, 3)
    if cid not in BODY:
        scale = round((scale or 1.0) * 1.15, 3)
    C[cid] = dict(name=name, mob=mob, hp=hp, tier=tier, dmg=dmg, speed=speed, equip=equip,
                  scale=scale, kb=kb, extra=extra, flags=set(flags), rare=rare, bestiary=bestiary, lore=lore or {},
                  armor=armor)


creature('sea_walker', 'Sea Walker', 'zombie', 20, 't1', dmg=4, speed=0.23,
         equip={'head': prop('sea_walker_hood'), 'chest': dyed('chestplate', 0x2E6B5E),
                'legs': dyed('leggings', 0x24564C), 'feet': dyed('boots', 0x1C3F38)},
         flags={'melee', 'fling'},
         lore=dict(where='Shoreline (any fishing rod)', drops='Tangled Kelp, Sea Salt, Kelp Essence, books',
                   tip='Slow and simple. A good first kill.'))
creature('brine_squid', 'Brine Squid', 'zombie', 8, 't1s', dmg=2, speed=0.2,
         equip={'head': prop('squid_head')}, extra='IsBaby:1b,', flags={'melee', 'fling'},
         lore=dict(where='Shoreline, in a swarm of 3', drops='Ink Sacs, Tangled Kelp, Bubble Charm (rare)',
                   tip='Fast but fragile. Sweep them.'))
creature('ink_spitter', 'Ink Spitter', 'zombie', 16, 't1', dmg=2, speed=0.19,
         equip={'head': prop('ink_hood'), 'chest': dyed('chestplate', 0x1B1B2F), 'legs': dyed('leggings', 0x15152A)},
         flags={'melee', 'fling'},
         lore=dict(where='Shoreline (any fishing rod)', drops='Ink Sacs, books, Riptide Feather (rare)',
                   tip='Spits ink that blinds you. Strafe when its head drips ink.'))
creature('reef_stalker', 'Reef Stalker', 'guardian', 30, 't2', dmg=4, flags={'melee'},
         lore=dict(where='Reef (Coral Rod), in pairs', drops='Prismarine, Reef Scales, Prismarine Core',
                   tip='Break line of sight to stop its laser.'))
creature('puffer_bomb', 'Puffer Bomb', 'pufferfish', 10, 't2', flags=set(),
         lore=dict(where='Reef (Coral Rod), in pairs', drops='Pufferfish, Reef Scales, books',
                   tip='Kill it before its red circle fills, or step out.'))
creature('drowned_diver', 'Drowned Diver', 'zombie', 32, 't2', dmg=5, speed=0.24,
         equip={'head': prop('diver_helmet'), 'mainhand': held('trident'), 'chest': dyed('chestplate', 0x3A6E8F),
                'legs': dyed('leggings', 0x2F5A75), 'feet': dyed('boots', 0x24475C)},
         flags={'melee', 'fling'},
         lore=dict(where='Reef (Coral Rod)', drops='Reef Scales, Prismarine Core, Heart of the Deep (very rare)',
                   tip='Hits hard. Keep it at whip range.'))
creature('barnacle_brute', 'Barnacle Brute', 'zombie', 70, 'rare', dmg=6, speed=0.2, scale=1.35, kb=0.6,
         equip={'head': prop('barnacle_crown'), 'chest': dyed('chestplate', 0x4D5D53),
                'legs': dyed('leggings', 0x3E4A43), 'feet': dyed('boots', 0x2F3833)},
         flags={'melee', 'fling'}, rare=True,
         lore=dict(where='Rare Shoreline catch (Struggle)', drops='Enchanted Raw Cod, Sea Chests, Shark Teeth, books',
                   tip='When the red circle appears, get out before it fills.'))
creature('reef_knight', 'Reef Knight', 'zombie', 110, 'rare', dmg=7, speed=0.25, scale=1.2, kb=0.4,
         equip={'head': prop('coral_helm'), 'mainhand': held('trident'), 'chest': dyed('chestplate', 0xC9506B),
                'legs': dyed('leggings', 0xA8405A), 'feet': dyed('boots', 0x7A2E42)},
         flags={'melee', 'fling'}, rare=True,
         lore=dict(where='Rare Reef catch (Struggle)', drops='Enchanted Raw Salmon, Great Sea Chests, books',
                   tip='Step out of the red line before it charges. It is open for 2s after.'))
# boss minions (no Tide, small drops)
creature('boarding_pirate', 'Boarding Pirate', 'zombie', 16, 'minion', dmg=3, speed=0.25,
         equip={'head': prop('pirate_bandana'), 'chest': dyed('chestplate', 0x7A1F1F), 'legs': dyed('leggings', 0x3B2A1E)},
         flags={'melee'}, bestiary=False)
creature('coral_guard', 'Coral Guard', 'guardian', 20, 'minion', dmg=3, flags={'melee'}, bestiary=False)
# v0.7 Old Mossback's young: small, quick and snappy
creature('mossback_hatchling', 'Mossback Hatchling', 'zombie', 12, 'minion', dmg=3, speed=0.27,
         equip={'head': prop('hatchling_head')}, extra='IsBaby:1b,', flags={'melee'}, bestiary=False)
# ---- Abyss (Abyssal Rod)
creature('deep_lurker', 'Deep Lurker', 'zombie', 45, 't3', dmg=7, speed=0.25,
         equip={'chest': dyed('chestplate', 0x1A2233), 'legs': dyed('leggings', 0x141A28), 'feet': dyed('boots', 0x0E121C)},
         flags={'melee', 'fling'},
         lore=dict(where='Abyss (Abyssal Rod)', drops='Glow Ink, Enchanted Ink, Glow Gland, Ink Flay (rare)',
                   tip='It sinks out of sight, then strikes where the dark ring is. Step out of it.'))
creature('siren', 'Siren', 'zombie', 35, 't3', dmg=4, speed=0.22,
         equip={'chest': dyed('chestplate', 0x2C6F7A), 'legs': dyed('leggings', 0x23585F)},
         flags={'melee', 'fling', 'singer'},
         lore=dict(where='Abyss (Abyssal Rod)', drops='Prismarine Crystals, Nautilus Shells, books',
                   tip='When she sings, hold sneak or she drags you to her.'))
creature('angler', 'Angler', 'guardian', 32, 't3', dmg=5, flags={'melee'},
         lore=dict(where='Abyss (Abyssal Rod), in pairs', drops='Glow Ink, Glow Gland, Prismarine Core',
                   tip='When its lure flares, look away or be blinded.'))
creature('bellringer', 'Drowned Bellringer', 'zombie', 180, 'rare', dmg=9, speed=0.21, scale=1.45, kb=0.7,
         equip={'chest': dyed('chestplate', 0x39424A), 'legs': dyed('leggings', 0x2C343B), 'feet': dyed('boots', 0x20262B)},
         flags={'melee', 'fling'}, rare=True,
         lore=dict(where='Rare Abyss catch (Struggle)', drops='Enchanted Prismarine, Great Sea Chests, Ink Flay, Glow Glands',
                   tip='When the bell rings, get out of the big circle before it fills.'))
# Siren Queen minions (sing too, weaker)
creature('siren_thrall', 'Siren Thrall', 'zombie', 20, 'minion', dmg=3, speed=0.24,
         equip={'chest': dyed('chestplate', 0x2C6F7A), 'legs': dyed('leggings', 0x23585F)}, flags={'melee', 'singer'},
         bestiary=False)

# ---- Tempest (Stormcaller Rod)
creature('thunder_squid', 'Thunder Squid', 'zombie', 55, 't4', dmg=6, speed=0.24, scale=1.2,
         equip={'head': prop('thunder_squid_head')}, flags={'melee', 'fling'},
         lore=dict(where='Tempest (Stormcaller Rod)', drops='Storm Cores, Ink, Glow Ink, books',
                   tip='When it crackles, a ring grows around it. Step out before it fills.'))
creature('storm_rider', 'Storm Rider', 'zombie', 70, 't4', dmg=8, speed=0.25,
         equip={'mainhand': held('trident'), 'chest': dyed('chestplate', 0x2A3F6E),
                'legs': dyed('leggings', 0x22335A), 'feet': dyed('boots', 0x1A2746)},
         flags={'melee', 'fling'},
         lore=dict(where='Tempest (Stormcaller Rod)', drops='Storm Cores, Prismarine, Nautilus Shells, books',
                   tip='It calls lightning on you: leave the ring under your feet. Tempest Armor ignores it.'))
creature('tempest_eel', 'Tempest Eel', 'guardian', 48, 't4', dmg=6, flags={'melee'},
         lore=dict(where='Tempest (Stormcaller Rod), in pairs', drops='Storm Cores, Glow Ink, Glow Glands',
                   tip='It leaves charged water behind. Stay out of the rings it drops.'))
creature('maelstrom_kraken', 'Maelstrom Kraken', 'zombie', 280, 'rare', dmg=11, speed=0.2, scale=2.0, kb=0.85,
         equip={'head': prop('kraken_head')}, flags={'melee', 'fling'}, rare=True,
         lore=dict(where='Rare Tempest catch (Struggle)', drops='Storm Cores, Great Sea Chests, Stormlash, Trident Shards (rare)',
                   tip='Sidestep the three tentacle lines; run out of the whirlpool ring.'))

# v0.6 Tidal Wave: the elite that rides in on the last wave, one strength per rod tier
WARDEN_HP = {1: 140, 2: 220, 3: 340, 4: 520}
WARDEN_DMG = {1: 7, 2: 9, 3: 12, 4: 15}
for _n in range(1, 5):
    creature(f'wave_warden_{_n}', 'Wave Warden', 'zombie', WARDEN_HP[_n], 'rare', dmg=WARDEN_DMG[_n], speed=0.22,
             scale=1.7, kb=0.9, equip={'mainhand': held('trident')}, flags={'melee', 'fling', 'warden'}, rare=True,
             bestiary=(_n == 1),
             lore=dict(where='The last wave of a Tidal Wave (rare catch at Tide 3+)',
                       drops='A Tidal Cache, Booster Pearls, chest-only books',
                       tip='Back off from the small ring. When the wide ring of foam rolls out, get in close.'))

# v0.8: the Tide Sovereign, the Warden's crowned elder (waves fished by an angler who has beaten Poseidon)
SOV_HP = {1: 210, 2: 330, 3: 480, 4: 620}
SOV_DMG = {1: 9, 2: 12, 3: 15, 4: 18}
for _n in range(1, 5):
    creature(f'tide_sovereign_{_n}', 'Tide Sovereign', 'zombie', SOV_HP[_n], 'rare', dmg=SOV_DMG[_n], speed=0.23,
             scale=1.95, kb=0.95, equip={'mainhand': held('trident')}, flags={'melee', 'fling', 'warden', 'sovereign'},
             rare=True, bestiary=(_n == 1),
             lore=dict(where='The last wave of a Tidal Wave, once you have beaten Poseidon',
                       drops='A Tidal Cache, a Booster Pearl, Relic Shards',
                       tip='Like the Warden, plus Crown Surge: step out of the gold rings under your feet.'))

KILL_TIERS = {'t1': 60, 't1s': 22, 't2': 75, 't3': 90, 't4': 105, 'rare': 180}   # v0.6.1: x1.5
ABYSS = ['deep_lurker', 'siren', 'angler']

# ------------------------------------------------------------------ attacks
payload(1, 'ip:creature/pay/brute_slam')
payload(2, 'ip:creature/pay/puffer_burst')
projectile(1, 'ip:ink_ball', 0.7, 1.0, 22, 'minecraft:squid_ink', 'ip:creature/hit/ink')
payload(10, 'ip:creature/pay/lurker_strike')
payload(11, 'ip:creature/pay/bell_toll')
payload(14, 'ip:creature/pay/static')
payload(15, 'ip:creature/pay/lightning')
payload(16, 'ip:creature/pay/discharge')
payload(17, 'ip:creature/pay/tentacle')
payload(18, 'ip:creature/pay/whirlpool')


def name_json(cid):
    c = C[cid]
    col = 'gold' if c['rare'] else ('gray' if c['tier'] == 'minion' else 'aqua')
    pre = '★ ' if c['rare'] else ''
    return [{'text': pre + c['name'] + ' ', 'color': col}, {'text': '$(h)', 'color': 'red'},
            {'text': f"/{c['hp']}❤", 'color': 'red'}]


def summon_cmd(cid, pos='~ ~ ~'):
    c = C[cid]
    tags = ['ip.sea', 'ip.sc', f'ip.c_{cid}', f'ip.{c["tier"]}', 'ip.new']
    if c['rare']:
        tags.append('ip.rarec')
    for f in sorted(c['flags']):
        tags.append(f'ip.{f}')
    attrs = [('max_health', float(c['hp'])), ('follow_range', 32.0)]
    if c['dmg'] is not None:
        attrs.append(('attack_damage', float(c['dmg'])))
    if c['speed'] is not None:
        attrs.append(('movement_speed', float(c['speed'])))
    if c['scale']:
        attrs.append(('scale', float(c['scale'])))
    if c['kb']:
        attrs.append(('knockback_resistance', float(c['kb'])))
    if c.get('armor') is not None:
        attrs.append(('armor', float(c['armor'])))
    if c['mob'] == 'zombie':
        attrs.append(('spawn_reinforcements', 0.0))
    at = ','.join('{id:"minecraft:%s",base:%sd}' % (a, v) for a, v in attrs)
    eq = ''
    if c['equip']:
        eq = 'equipment:{' + ','.join(f'{k}:{v}' for k, v in c['equip'].items()) + '},' + NO_DROPS + ','
    zombie = 'CanBreakDoors:0b,CanPickUpLoot:0b,' if c['mob'] == 'zombie' else ''
    name = js([{'text': c['name'], 'color': 'aqua'}])
    tg = ','.join(f'"{x}"' for x in tags)
    return (f'summon minecraft:{c["mob"]} {pos} {{Tags:[{tg}],CustomName:{name},CustomNameVisible:1b,'
            f'PersistenceRequired:1b,Health:{float(c["hp"])}f,attributes:[{at}],{eq}{zombie}{c["extra"]}'
            f'DeathLootTable:"ip:creatures/{cid}"}}')


def build(dp):
    # ---------------------------------------------------------------- spawning
    def spawn_fn(fid, cid, positions, msg, rare=False):
        body = [summon_cmd(cid, p) for p in positions]
        body += ['execute if score #hrod ip.t matches 3.. run tag @e[tag=ip.new] add ip.bounty',
                 'execute as @e[tag=ip.new] run function ip:creature/setup',
                 # Tempest Armor: what you fish up comes out struck by lightning
                 'execute if entity @a[tag=ip.me,tag=ip.set_tempest] as @e[tag=ip.just] at @s run function ip:creature/storm_strike']
        if rare:
            body += [
                f'tellraw @a[distance=..64] {js([t("★ ", "gold"), {"selector": "@a[tag=ip.me]", "color": "yellow"}, t(" dragged up a ", "gray"), t(C[cid]["name"], "gold", bold=True), t("!", "gray")])}',
                'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 0.6 1.6',
            ]
        else:
            body += [f'tellraw @a[tag=ip.me] {js([t("⚓ ", "dark_aqua"), t(msg, "aqua")])}']
        body += ['playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 1 0.8',
                 'particle minecraft:splash ~ ~0.5 ~ 0.5 0.3 0.5 0.1 40 force @a[distance=..48]']
        # it breaks the surface in a ring of its tier's light, with its name rising above
        pal = 'epic' if rare else V.TIER_PAL.get(C[cid]['tier'], 'shore')
        pc = V.PAL[pal]
        if rare:
            comp = V.grad('★ ' + C[cid]['name'].upper() + ' ★', 0xFFD36B, 0xFF6FD8, bold=True)
            body += [f'function ip:vfx/pillar/{pal}', f'function ip:vfx/shock/{pal}', f'function ip:vfx/big/{pal}']
        else:
            comp = V.grad(C[cid]['name'], pc['core'], pc['main'], bold=True)
            body += [f'function ip:vfx/shock/{pal}', f'execute positioned ~ ~0.6 ~ run function ip:vfx/burst/{pal}']
        body.append(V.label(f'sc_{fid}', comp))
        dp.fn(f'creature/spawn/{fid}', body)

    spawn_fn('sea_walker', 'sea_walker', ['~ ~ ~'], 'A Sea Walker surfaced!')
    spawn_fn('squid_swarm', 'brine_squid', ['~0.4 ~ ~', '~-0.4 ~ ~0.3', '~ ~ ~-0.4'], 'A Squid Swarm surfaced!')
    spawn_fn('ink_spitter', 'ink_spitter', ['~ ~ ~'], 'An Ink Spitter surfaced!')
    spawn_fn('reef_stalker', 'reef_stalker', ['~0.5 ~-0.5 ~', '~-0.5 ~-0.5 ~'], 'A pair of Reef Stalkers surfaced!')
    spawn_fn('puffer_bomb', 'puffer_bomb', ['~0.4 ~-0.3 ~', '~-0.4 ~-0.3 ~'], 'Two Puffer Bombs surfaced!')
    spawn_fn('drowned_diver', 'drowned_diver', ['~ ~ ~'], 'A Drowned Diver surfaced!')
    spawn_fn('barnacle_brute', 'barnacle_brute', ['~ ~ ~'], '', rare=True)
    spawn_fn('reef_knight', 'reef_knight', ['~ ~ ~'], '', rare=True)
    spawn_fn('deep_lurker', 'deep_lurker', ['~ ~ ~'], 'A Deep Lurker crawled out of the dark!')
    spawn_fn('siren', 'siren', ['~ ~ ~'], 'A Siren rose from the water!')
    spawn_fn('angler', 'angler', ['~0.5 ~-0.5 ~', '~-0.5 ~-0.5 ~'], 'A pair of Anglers surfaced!')
    spawn_fn('bellringer', 'bellringer', ['~ ~ ~'], '', rare=True)
    spawn_fn('thunder_squid', 'thunder_squid', ['~ ~ ~'], 'A Thunder Squid rose, crackling!')
    spawn_fn('storm_rider', 'storm_rider', ['~ ~ ~'], 'A Storm Rider came up with the lightning!')
    spawn_fn('tempest_eel', 'tempest_eel', ['~0.5 ~-0.5 ~', '~-0.5 ~-0.5 ~'], 'A pair of Tempest Eels surfaced!')
    spawn_fn('maelstrom_kraken', 'maelstrom_kraken', ['~ ~ ~'], '', rare=True)

    # runs as the player or the struggle marker, at the hook; #hrod and #me are set, the player is tagged ip.me
    dp.fn('creature/spawn_roll', [
        'execute store result score #r ip.t run random value 0..99',
        'execute if score #hrod ip.t matches 4.. run return run function ip:creature/pool_4',
        'execute if score #hrod ip.t matches 3.. run return run function ip:creature/pool_3',
        'execute if score #hrod ip.t matches 2.. run return run function ip:creature/pool_2',
        'execute if score #r ip.t matches 0..44 run return run function ip:creature/spawn/sea_walker',
        'execute if score #r ip.t matches 45..74 run return run function ip:creature/spawn/squid_swarm',
        'function ip:creature/spawn/ink_spitter',
    ])
    dp.fn('creature/pool_2', [
        'execute if score #r ip.t matches 0..14 run return run function ip:creature/spawn/sea_walker',
        'execute if score #r ip.t matches 15..24 run return run function ip:creature/spawn/squid_swarm',
        'execute if score #r ip.t matches 25..34 run return run function ip:creature/spawn/ink_spitter',
        'execute if score #r ip.t matches 35..59 run return run function ip:creature/spawn/reef_stalker',
        'execute if score #r ip.t matches 60..79 run return run function ip:creature/spawn/puffer_bomb',
        'function ip:creature/spawn/drowned_diver',
    ])
    dp.fn('creature/pool_3', [
        # the Moon Conch brings the Abyss closer
        'execute if score #conch ip.var matches 2 if score #r ip.t matches ..44 run scoreboard players add #r ip.t 45',
        'execute if score #r ip.t matches 0..4 run return run function ip:creature/spawn/sea_walker',
        'execute if score #r ip.t matches 5..9 run return run function ip:creature/spawn/ink_spitter',
        'execute if score #r ip.t matches 10..19 run return run function ip:creature/spawn/reef_stalker',
        'execute if score #r ip.t matches 20..29 run return run function ip:creature/spawn/puffer_bomb',
        'execute if score #r ip.t matches 30..44 run return run function ip:creature/spawn/drowned_diver',
        'execute if score #r ip.t matches 45..64 run return run function ip:creature/spawn/deep_lurker',
        'execute if score #r ip.t matches 65..82 run return run function ip:creature/spawn/siren',
        'function ip:creature/spawn/angler',
    ])
    dp.fn('creature/pool_4', [
        # the Storm Conch drags the Tempest up
        'execute if score #conch ip.var matches 3 if score #r ip.t matches ..39 run scoreboard players add #r ip.t 40',
        'execute if score #r ip.t matches 0..9 run return run function ip:creature/spawn/deep_lurker',
        'execute if score #r ip.t matches 10..19 run return run function ip:creature/spawn/siren',
        'execute if score #r ip.t matches 20..29 run return run function ip:creature/spawn/angler',
        'execute if score #r ip.t matches 30..39 run return run function ip:creature/spawn/drowned_diver',
        'execute if score #r ip.t matches 40..61 run return run function ip:creature/spawn/thunder_squid',
        'execute if score #r ip.t matches 62..81 run return run function ip:creature/spawn/storm_rider',
        'function ip:creature/spawn/tempest_eel',
    ])
    dp.fn('creature/storm_strike', [
        'execute store result storage ip:tmp dmg.amt float 0.15 run attribute @s minecraft:max_health get 1',
        'function ip:util/dmg_generic with storage ip:tmp dmg',
        'function ip:vfx/bolt',
    ])
    dp.fn('creature/spawn_rare', [
        'execute if score #hrod ip.t matches ..1 run function ip:creature/spawn/barnacle_brute',
        'execute store result score #r ip.t run random value 0..99',
        'execute if score #hrod ip.t matches 2 if score #r ip.t matches 0..64 run function ip:creature/spawn/reef_knight',
        'execute if score #hrod ip.t matches 2 if score #r ip.t matches 65.. run function ip:creature/spawn/barnacle_brute',
        'execute if score #hrod ip.t matches 3 if score #r ip.t matches 0..54 run function ip:creature/spawn/bellringer',
        'execute if score #hrod ip.t matches 3 if score #r ip.t matches 55..84 run function ip:creature/spawn/reef_knight',
        'execute if score #hrod ip.t matches 3 if score #r ip.t matches 85.. run function ip:creature/spawn/barnacle_brute',
        'execute if score #hrod ip.t matches 4.. if score #r ip.t matches 0..54 run function ip:creature/spawn/maelstrom_kraken',
        'execute if score #hrod ip.t matches 4.. if score #r ip.t matches 55..84 run function ip:creature/spawn/bellringer',
        'execute if score #hrod ip.t matches 4.. if score #r ip.t matches 85.. run function ip:creature/spawn/reef_knight',
        # won the Struggle: it comes up weakened
        'execute as @e[tag=ip.just] run function ip:creature/weaken',
        'tag @e[tag=ip.just] remove ip.just',
    ])
    dp.fn('creature/setup', [
        'tag @s remove ip.new',
        'tag @s add ip.just',
        'function ip:util/new_uid',
        'scoreboard players operation @s ip.owner = #me ip.t',
        'scoreboard players set @s ip.alone 0',
        'scoreboard players set @s ip.cd1 0',
        'scoreboard players set @s ip.hp -1',
        'scoreboard players set @s ip.swap 0',
        'execute if entity @s[tag=ip.fling] run function ip:util/fling',
        'function ip:creature/rename_now',
    ])
    dp.fn('creature/weaken', [
        'execute store result score #h ip.t run attribute @s minecraft:max_health get 75',
        'execute store result entity @s Health float 0.01 run scoreboard players get #h ip.t',
        'particle minecraft:damage_indicator ~ ~1 ~ 0.3 0.4 0.3 0.1 10 force @a[distance=..32]',
    ])
    # creatures spawned by a plain catch also lose the ip.just tag
    dp.fn('creature/clear_just', ['tag @e[tag=ip.just] remove ip.just'])

    # ---------------------------------------------------------------- names with health
    dp.fn('creature/rename_now', [
        'execute store result score #h ip.t run data get entity @s Health 10',
        'scoreboard players add #h ip.t 9',
        'scoreboard players operation #h ip.t /= #10 ip.var',
        'function ip:creature/rename',
    ])
    rn = ['scoreboard players operation @s ip.hp = #h ip.t',
          'execute store result storage ip:tmp nm.h int 1 run scoreboard players get #h ip.t']
    for cid in C:
        rn.append(f'execute if entity @s[tag=ip.c_{cid}] run return run function ip:creature/name/{cid} with storage ip:tmp nm')
        dp.fn(f'creature/name/{cid}', ['$data modify entity @s CustomName set value ' + js(name_json(cid))])
    dp.fn('creature/rename', rn)

    # ---------------------------------------------------------------- tick (every 5 ticks)
    tick = [
        'execute if entity @s[tag=ip.melee] run function ip:creature/ward',
        'execute store result score #h ip.t run data get entity @s Health 10',
        'scoreboard players add #h ip.t 9',
        'scoreboard players operation #h ip.t /= #10 ip.var',
        'execute unless score #h ip.t = @s ip.hp run function ip:creature/rename',
        'execute if entity @s[tag=ip.c_ink_spitter] run return run function ip:creature/ab/ink_spitter',
        'execute if entity @s[tag=ip.c_barnacle_brute] run return run function ip:creature/ab/brute',
        'execute if entity @s[tag=ip.c_reef_knight] run return run function ip:creature/ab/knight',
        'execute if entity @s[tag=ip.c_puffer_bomb] run return run function ip:creature/ab/puffer',
        'execute if entity @s[tag=ip.c_deep_lurker] run return run function ip:creature/ab/lurker',
        'execute if entity @s[tag=ip.c_siren] run return run function ip:creature/ab/siren',
        'execute if entity @s[tag=ip.c_siren_thrall] run return run function ip:creature/ab/siren',
        'execute if entity @s[tag=ip.c_angler] run return run function ip:creature/ab/angler',
        'execute if entity @s[tag=ip.c_bellringer] run return run function ip:creature/ab/bell',
        'execute if entity @s[tag=ip.c_thunder_squid] run return run function ip:creature/ab/tsquid',
        'execute if entity @s[tag=ip.c_storm_rider] run return run function ip:creature/ab/rider',
        'execute if entity @s[tag=ip.c_tempest_eel] run return run function ip:creature/ab/eel',
        'execute if entity @s[tag=ip.c_maelstrom_kraken] run return run function ip:creature/ab/kraken',
        'execute if entity @s[tag=ip.warden] run return run function ip:tidal/warden_ab',
    ]
    dp.fn('creature/tick', tick)
    # Sea Ward: the creature hits its current target for less
    dp.fn('creature/ward', [
        'scoreboard players set #sw ip.t 0',
        'execute on target run scoreboard players operation #sw ip.t = @s ip.sw',
        'execute if score #sw ip.t matches 81.. run scoreboard players set #sw ip.t 80',
        'execute if score #sw ip.t = @s ip.swap run return 0',
        'scoreboard players operation @s ip.swap = #sw ip.t',
        'attribute @s minecraft:attack_damage modifier remove ip:sea_ward',
        'execute if score #sw ip.t matches ..0 run return 0',
        'execute store result storage ip:tmp w.v double -0.01 run scoreboard players get #sw ip.t',
        'function ip:creature/ward_set with storage ip:tmp w',
    ])
    dp.fn('creature/ward_set', ['$attribute @s minecraft:attack_damage modifier add ip:sea_ward $(v) add_multiplied_total'])
    dp.fn('creature/tick_slow', [
        'execute if entity @s[type=minecraft:zombie] run data modify entity @s InWaterTime set value 0',
        'execute if entity @a[distance=..48,gamemode=!spectator] run return run scoreboard players set @s ip.alone 0',
        'scoreboard players add @s ip.alone 1',
        'execute if score @s ip.alone matches 90.. run function ip:creature/silent_kill',
    ])
    dp.fn('creature/silent_kill', [
        'data modify entity @s DeathLootTable set value "minecraft:empty"',
        'tag @s add ip.silent',
        'kill @s',
    ])
    # per-tick actions (dashes)
    dp.fn('creature/act', [
        'execute if entity @s[tag=ip.c_reef_knight] run return run function ip:creature/act/knight',
        'tag @s remove ip.act',
    ])

    # ---------------------------------------------------------------- Ink Spitter: aimed ink ball
    dp.fn('creature/ab/ink_spitter', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/ink_wind',
        'execute if score @s ip.cd1 matches ..15 run return 0',
        'scoreboard players set #ok ip.t 0',
        'execute on target if entity @s[type=minecraft:player,distance=..14,gamemode=!spectator,gamemode=!creative] run scoreboard players set #ok ip.t 1',
        'execute if score #ok ip.t matches 0 run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'playsound minecraft:entity.squid.squirt hostile @a ~ ~ ~ 1 0.6',
        'particle minecraft:squid_ink ~ ~1.7 ~ 0.2 0.2 0.2 0.02 10 force @a[distance=..32]',
    ])
    dp.fn('creature/ab/ink_wind', [
        'scoreboard players add @s ip.cd2 1',
        'particle minecraft:squid_ink ~ ~1.8 ~ 0.15 0.15 0.15 0.01 4 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches ..2 run return 0',
        'execute on target run tag @s add ip.tgt',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute if entity @e[tag=ip.tgt] anchored eyes positioned ^ ^ ^0.6 facing entity @e[tag=ip.tgt,limit=1] eyes run function ip:fx/proj_spawn_1',
        'tag @e[tag=ip.tgt] remove ip.tgt',
        'playsound minecraft:entity.llama.spit hostile @a ~ ~ ~ 1 0.6',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    dp.fn('creature/hit/ink', [
        'execute positioned ~-0.6 ~-0.6 ~-0.6 as @a[dx=0.2,dy=0.2,dz=0.2,gamemode=!spectator,gamemode=!creative] run function ip:creature/hit/ink_player',
        'particle minecraft:squid_ink ~ ~ ~ 0.3 0.3 0.3 0.05 20 force @a[distance=..32]',
        'playsound minecraft:entity.slime.squish hostile @a ~ ~ ~ 1 0.8',
    ])
    dp.fn('creature/hit/ink_player', [
        'scoreboard players set #base ip.t 30',
        'function ip:util/sea_hit',
        'effect give @s minecraft:blindness 2 0',
        'effect give @s minecraft:slowness 2 0',
    ])

    # ---------------------------------------------------------------- Barnacle Brute: Barnacle Slam
    dp.fn('creature/ab/brute', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/brute_wind',
        'execute if score @s ip.cd1 matches ..23 run return 0',
        'execute unless entity @a[distance=..5,gamemode=!spectator,gamemode=!creative] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:fx/circle {s:6.4,s100:640,d:24,p:1}',
        'playsound minecraft:entity.ravager.roar hostile @a ~ ~ ~ 1 1.4',
    ])
    dp.fn('creature/ab/brute_wind', [
        'scoreboard players add @s ip.cd2 1',
        'execute if score @s ip.cd2 matches ..4 run particle minecraft:falling_water ~ ~2.4 ~ 0.6 0.3 0.6 0 8 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches 5..9 run particle minecraft:crit ~ ~1.5 ~ 0.5 0.5 0.5 0.1 6 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches ..9 run return 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    dp.fn('creature/pay/brute_slam', [
        'scoreboard players set #base ip.t 80',
        'function ip:util/hit_radius {r:3.2}',
        'execute as @a[distance=..3.2,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:explosion ~ ~0.5 ~ 1.2 0.2 1.2 0 5 force @a[distance=..48]',
        'particle minecraft:splash ~ ~0.3 ~ 1.5 0.2 1.5 0.2 60 force @a[distance=..48]',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.7 1.4',
        'playsound minecraft:entity.ravager.attack hostile @a ~ ~ ~ 1 0.7',
    ])

    # ---------------------------------------------------------------- Reef Knight: Tide Charge
    dp.fn('creature/ab/knight', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/knight_wind',
        'execute if score @s ip.cd1 matches ..27 run return 0',
        'execute on target if entity @s[type=minecraft:player,distance=3..14,gamemode=!spectator,gamemode=!creative] run tag @s add ip.tgt',
        'execute unless entity @a[tag=ip.tgt] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'rotate @s facing entity @p[tag=ip.tgt] feet',
        'data modify entity @s Rotation[1] set value 0.0f',
        'tag @a[tag=ip.tgt] remove ip.tgt',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute rotated as @s run function ip:fx/line {w:2.2,l:12.0,h:6.0,l100:1200,d:20,p:0}',
        'playsound minecraft:item.trident.return hostile @a ~ ~ ~ 1 0.6',
        'playsound minecraft:entity.drowned.shoot hostile @a ~ ~ ~ 1 0.7',
    ])
    dp.fn('creature/ab/knight_wind', [
        'scoreboard players add @s ip.cd2 1',
        'execute if score @s ip.cd2 matches ..3 run particle minecraft:bubble_pop ~ ~1 ~ 0.4 0.6 0.4 0.05 8 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches 4 run function ip:creature/ab/knight_go',
        'execute if score @s ip.cd2 matches 7..12 run particle minecraft:crit ~ ~1.6 ~ 0.4 0.4 0.4 0.1 6 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches 13.. run function ip:creature/ab/knight_end',
    ])
    dp.fn('creature/ab/knight_go', [
        'tag @s add ip.act',
        'scoreboard players set @s ip.cd3 10',
        'playsound minecraft:item.trident.riptide_2 hostile @a ~ ~ ~ 1 1',
    ])
    dp.fn('creature/act/knight', [
        'scoreboard players remove @s ip.cd3 1',
        'execute if score @s ip.cd3 matches ..0 run return run tag @s remove ip.act',
        'execute unless block ^ ^0.5 ^1.2 #ip:passable run return run function ip:creature/act/knight_stop',
        'execute unless block ^ ^1.5 ^1.2 #ip:passable run return run function ip:creature/act/knight_stop',
        'tp @s ^ ^ ^1.2',
        'particle minecraft:bubble ~ ~1 ~ 0.3 0.5 0.3 0.05 10 force @a[distance=..48]',
        'particle minecraft:cloud ~ ~0.3 ~ 0.2 0.1 0.2 0.02 3 force @a[distance=..48]',
        'tag @s add ip.atkm',
        'execute as @a[distance=..1.9,tag=!ip.hitc,gamemode=!spectator,gamemode=!creative] run function ip:creature/hit/knight_player',
        'tag @s remove ip.atkm',
    ])
    dp.fn('creature/act/knight_stop', [
        'tag @s remove ip.act',
        'playsound minecraft:item.trident.hit_ground hostile @a ~ ~ ~ 1 0.6',
        'particle minecraft:explosion ~ ~1 ~ 0.3 0.3 0.3 0 1 force @a[distance=..48]',
    ])
    dp.fn('creature/hit/knight_player', [
        'tag @s add ip.hitc',
        'scoreboard players set #base ip.t 90',
        'function ip:util/sea_hit',
        'playsound minecraft:item.trident.hit hostile @a ~ ~ ~ 1 0.8',
    ])
    dp.fn('creature/ab/knight_end', [
        'tag @s remove ip.act',
        'tag @a[tag=ip.hitc] remove ip.hitc',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])

    # ---------------------------------------------------------------- Puffer Bomb: burst
    dp.fn('creature/ab/puffer', [
        'execute if entity @s[tag=ip.wind] run return 0',
        'execute unless entity @a[distance=..3.5,gamemode=!spectator,gamemode=!creative] run return 0',
        'tag @s add ip.wind',
        'data modify entity @s NoAI set value 1b',
        'data modify entity @s PuffState set value 2',
        'effect give @s minecraft:glowing 3 0 true',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:fx/circle {s:6.0,s100:600,d:30,p:2}',
        'playsound minecraft:entity.puffer_fish.blow_up hostile @a ~ ~ ~ 1 0.7',
    ])
    dp.fn('creature/pay/puffer_burst', [
        'scoreboard players set #base ip.t 40',
        'function ip:util/hit_radius {r:3.0}',
        'execute as @a[distance=..3,gamemode=!spectator,gamemode=!creative] run effect give @s minecraft:poison 4 1',
        'summon minecraft:area_effect_cloud ~ ~0.2 ~ {Tags:["ip.aecseen"],Radius:3.0f,Duration:80,RadiusPerTick:-0.02f,WaitTime:0,potion_contents:{custom_color:10079334,custom_effects:[{id:"minecraft:poison",amplifier:0,duration:60}]}}',
        'particle minecraft:item_slime ~ ~0.8 ~ 1 0.5 1 0.1 40 force @a[distance=..48]',
        'playsound minecraft:entity.puffer_fish.death hostile @a ~ ~ ~ 1 0.6',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.5 1.6',
        'execute as @e[tag=ip.atkm,tag=ip.c_puffer_bomb] run function ip:creature/silent_kill',
    ])

    abyss_abilities(dp)

    # ---------------------------------------------------------------- drops
    loot_tables(dp)


def abyss_abilities(dp):
    # Creature ticks run every 5 ticks, so cd1/cd2 count in quarter seconds.
    # ---------------------------------------------------------------- Deep Lurker: Lurk
    # It sinks out of sight (its skin comes off), a dark ring grows under its target, and it
    # bursts up there when the ring fills: step out of the ring.
    look = C['deep_lurker']['equip']
    dp.fn('creature/ab/lurker', [
        'scoreboard players add @s ip.cd1 1',
        # failsafe: never stay sunk (e.g. its ring was cleaned up)
        'execute if entity @s[tag=ip.wind] if score @s ip.cd1 matches 48.. at @s run function ip:creature/ab/lurker_up',
        'execute if entity @s[tag=ip.wind] run return 0',
        'execute if score @s ip.cd1 matches ..27 run return 0',
        'execute on target if entity @s[type=minecraft:player,distance=..12,gamemode=!spectator,gamemode=!creative] run tag @s add ip.tgt',
        'execute unless entity @a[tag=ip.tgt] run return 0',
        'tag @s add ip.wind',
        'data modify entity @s NoAI set value 1b',
        'data modify entity @s Invulnerable set value 1b',
        'item replace entity @s armor.head with minecraft:air',
        'item replace entity @s armor.chest with minecraft:air',
        'item replace entity @s armor.feet with minecraft:air',
        'particle minecraft:squid_ink ~ ~1 ~ 0.3 0.6 0.3 0.05 40 force @a[distance=..32]',
        'particle minecraft:bubble_column_up ~ ~ ~ 0.4 0.2 0.4 0.1 20 force @a[distance=..32]',
        'playsound minecraft:entity.warden.dig hostile @a ~ ~ ~ 0.7 1.6',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute as @p[tag=ip.tgt] at @s run function ip:fx/circle {s:3.6,s100:360,d:26,p:10}',
        'tag @a[tag=ip.tgt] remove ip.tgt',
    ])
    dp.fn('creature/pay/lurker_strike', [
        'execute as @e[tag=ip.atkm,tag=ip.c_deep_lurker] run function ip:creature/ab/lurker_up',
        'scoreboard players set #base ip.t 70',
        'function ip:util/hit_radius {r:1.8}',
        'execute as @a[distance=..1.8,gamemode=!spectator,gamemode=!creative] run function ip:creature/hit/darkness',
        'particle minecraft:squid_ink ~ ~0.5 ~ 0.6 0.6 0.6 0.1 40 force @a[distance=..48]',
        'particle minecraft:splash ~ ~0.3 ~ 0.8 0.2 0.8 0.2 40 force @a[distance=..48]',
        'playsound minecraft:entity.warden.attack_impact hostile @a ~ ~ ~ 1 1.2',
    ])
    dp.fn('creature/ab/lurker_up', [
        'tp @s ~ ~ ~',
        'function ip:creature/ab/lurker_dress',
        'data modify entity @s NoAI set value 0b',
        'data modify entity @s Invulnerable set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    dress = ['data modify entity @s equipment.' + k + ' set value ' + v for k, v in look.items() if k in ('head', 'chest', 'feet')]
    dp.fn('creature/ab/lurker_dress', dress)
    dp.fn('creature/hit/darkness', [
        'execute if entity @s[tag=ip.dark_immune] run return 0',
        'effect give @s minecraft:darkness 4 0',
    ])

    # ---------------------------------------------------------------- Siren: Siren Song
    # She sings for 1.5s (notes rise around her, her target is told to hold sneak); if the target
    # isn't sneaking when the song ends, she drags them 4 blocks toward her.
    dp.fn('creature/ab/siren', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/siren_wind',
        'execute if score @s ip.cd1 matches ..31 run return 0',
        'execute on target if entity @s[type=minecraft:player,distance=3..16,gamemode=!spectator,gamemode=!creative] run tag @s add ip.song',
        'execute unless entity @a[tag=ip.song] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'playsound minecraft:block.note_block.chime hostile @a ~ ~ ~ 1.2 0.7',
        'playsound minecraft:entity.allay.ambient_without_item hostile @a ~ ~ ~ 1.5 0.6',
        'execute as @a[tag=ip.song] run function ip:creature/ab/song_warn',
        'tag @a[tag=ip.song] remove ip.song',
    ])
    dp.fn('creature/ab/song_warn', [
        'tag @s add ip.sung',
        f'title @s actionbar {js([t("♪ ", "light_purple"), t("A Siren sings! ", "aqua", bold=True), t("Hold SNEAK to resist her song", "yellow"), t(" ♪", "light_purple")])}',
        'playsound minecraft:block.note_block.bell hostile @s ~ ~ ~ 0.8 1.4',
    ])
    dp.fn('creature/ab/siren_wind', [
        'scoreboard players add @s ip.cd2 1',
        'particle minecraft:note ~ ~2.3 ~ 0.6 0.4 0.6 1 3 force @a[distance=..32]',
        'particle minecraft:enchant ~ ~1.2 ~ 0.6 0.6 0.6 0.5 10 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches 3 run playsound minecraft:block.note_block.chime hostile @a ~ ~ ~ 1.2 0.9',
        'execute if score @s ip.cd2 matches ..5 run return 0',
        # the song lands: every player she sang to who isn't holding sneak is dragged in
        'execute as @a[tag=ip.sung,distance=..18] at @s unless predicate ip:sneak_key run function ip:creature/ab/song_pull',
        'execute as @a[tag=ip.sung,distance=..18] at @s if predicate ip:sneak_key run function ip:creature/ab/song_resist',
        'tag @a[tag=ip.sung,distance=..18] remove ip.sung',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    # runs as the player, at the player; the singer is the nearest siren that is winding up
    dp.fn('creature/ab/song_pull', [
        'tag @s add ip.pulled',
        'scoreboard players set @s ip.pull 8',
        'effect give @s minecraft:slowness 2 1',
        'playsound minecraft:entity.allay.item_taken hostile @s ~ ~ ~ 1 0.5',
        f'title @s actionbar {js([t("♪ ", "light_purple"), t("The song pulls you in!", "light_purple")])}',
    ])
    # runs every tick as a pulled player (player tick): drift toward the nearest singer
    dp.fn('creature/ab/pull_tick', [
        'scoreboard players remove @s ip.pull 1',
        'execute if score @s ip.pull matches ..0 run return run tag @s remove ip.pulled',
        'execute unless entity @e[tag=ip.singer,distance=2.2..24] run return run tag @s remove ip.pulled',
        'execute facing entity @e[tag=ip.singer,sort=nearest,limit=1] feet rotated ~ 0 positioned ^ ^ ^0.55 if block ~ ~ ~ #ip:passable if block ~ ~1 ~ #ip:passable run tp @s ~ ~ ~',
        'particle minecraft:note ~ ~1.8 ~ 0.3 0.2 0.3 1 1 force @a[distance=..32]',
    ])
    dp.fn('creature/ab/song_resist', [
        'playsound minecraft:entity.player.attack.knockback player @s ~ ~ ~ 0.8 1.2',
        f'title @s actionbar {js([t("You resisted the song.", "green")])}',
    ])

    # ---------------------------------------------------------------- Angler: Lure Flash
    # Its lure flares for 1.5s, then flashes: everyone within 9 blocks who is looking at it is blinded.
    dp.fn('creature/ab/angler', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/angler_wind',
        'execute if score @s ip.cd1 matches ..33 run return 0',
        'execute unless entity @a[distance=..10,gamemode=!spectator,gamemode=!creative] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'effect give @s minecraft:glowing 2 0 true',
        'playsound minecraft:block.beacon.power_select hostile @a ~ ~ ~ 1 1.8',
        f'title @a[distance=..10,gamemode=!spectator] actionbar {js([t("☀ ", "yellow"), t("An Angler's lure flares! ", "gold", bold=True), t("Look away!", "yellow")])}',
    ])
    dp.fn('creature/ab/angler_wind', [
        'scoreboard players add @s ip.cd2 1',
        'particle minecraft:glow ~ ~1 ~ 0.3 0.3 0.3 0.1 8 force @a[distance=..32]',
        'particle minecraft:end_rod ~ ~1.1 ~ 0.1 0.1 0.1 0.04 3 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches ..5 run return 0',
        'tag @s add ip.flash',
        'execute as @a[distance=..9,gamemode=!spectator,gamemode=!creative] at @s anchored eyes run function ip:creature/ab/angler_look',
        'tag @s remove ip.flash',
        'particle minecraft:end_rod ~ ~1 ~ 0.5 0.5 0.5 0.35 60 force @a[distance=..32]',
        'particle minecraft:glow ~ ~1 ~ 1 1 1 0.2 40 force @a[distance=..32]',
        'playsound minecraft:entity.firework_rocket.blast hostile @a ~ ~ ~ 1 1.6',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    # a cone of about 30 degrees around where the player looks
    dp.fn('creature/ab/angler_look', [
        'execute positioned ^ ^ ^2 if entity @e[tag=ip.flash,distance=..1.6] run return run function ip:creature/ab/angler_blind',
        'execute positioned ^ ^ ^4 if entity @e[tag=ip.flash,distance=..2.6] run return run function ip:creature/ab/angler_blind',
        'execute positioned ^ ^ ^6 if entity @e[tag=ip.flash,distance=..3.6] run return run function ip:creature/ab/angler_blind',
        'execute positioned ^ ^ ^8 if entity @e[tag=ip.flash,distance=..4.6] run return run function ip:creature/ab/angler_blind',
    ])
    dp.fn('creature/ab/angler_blind', [
        'scoreboard players set #base ip.t 30',
        'function ip:util/sea_hit',
        'execute unless entity @s[tag=ip.dark_immune] run effect give @s minecraft:blindness 3 0',
        'effect give @s minecraft:slowness 2 1',
        f'title @s actionbar {js([t("The lure blinds you!", "gold")])}',
    ])

    # ---------------------------------------------------------------- Drowned Bellringer: Toll
    dp.fn('creature/ab/bell', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/bell_wind',
        'execute if score @s ip.cd1 matches ..25 run return 0',
        'execute unless entity @a[distance=..6,gamemode=!spectator,gamemode=!creative] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:fx/circle {s:13.0,s100:1300,d:32,p:11}',
        'playsound minecraft:block.bell.use hostile @a ~ ~ ~ 2 0.5',
        'playsound minecraft:block.bell.resonate hostile @a ~ ~ ~ 1.5 0.6',
    ])
    dp.fn('creature/ab/bell_wind', [
        'scoreboard players add @s ip.cd2 1',
        'particle minecraft:sculk_soul ~ ~2.6 ~ 0.6 0.3 0.6 0.02 3 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches 4 run playsound minecraft:block.bell.use hostile @a ~ ~ ~ 2 0.55',
        'execute if score @s ip.cd2 matches ..9 run return 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    dp.fn('creature/pay/bell_toll', [
        'scoreboard players set #base ip.t 90',
        'function ip:util/hit_radius {r:6.5}',
        'execute as @a[distance=..6.5,gamemode=!spectator,gamemode=!creative] run function ip:creature/hit/darkness',
        'execute as @a[distance=..6.5,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:sonic_boom ~ ~1 ~ 0 0 0 0 1 force @a[distance=..48]',
        'particle minecraft:sculk_charge_pop ~ ~0.5 ~ 3 0.3 3 0.05 80 force @a[distance=..48]',
        'playsound minecraft:block.bell.use hostile @a ~ ~ ~ 3 0.4',
        'playsound minecraft:entity.warden.sonic_boom hostile @a ~ ~ ~ 0.6 1.6',
    ])

    tempest_abilities(dp)


def tempest_abilities(dp):
    """Tier 4 creatures. Every attack draws its ring or line first; creature ticks run every 5 ticks."""
    # ---------------------------------------------------------------- Thunder Squid: Static Field
    dp.fn('creature/ab/tsquid', [
        'scoreboard players add @s ip.cd1 1',
        'execute if score #t10 ip.var matches 0 run particle minecraft:electric_spark ~ ~2 ~ 0.4 0.4 0.4 0.05 2 force @a[distance=..32]',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/tsquid_wind',
        'execute if score @s ip.cd1 matches ..21 run return 0',
        'execute unless entity @a[distance=..5.5,gamemode=!spectator,gamemode=!creative] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:fx/circle {s:9.0,s100:900,d:26,p:14}',
        'playsound minecraft:block.beacon.activate hostile @a ~ ~ ~ 1 2',
        'playsound minecraft:entity.guardian.attack hostile @a ~ ~ ~ 0.8 1.8',
        'function ip:vfx/charge/tempest',
    ])
    dp.fn('creature/ab/tsquid_wind', [
        'scoreboard players add @s ip.cd2 1',
        'particle minecraft:electric_spark ~ ~1.8 ~ 0.7 0.6 0.7 0.15 14 force @a[distance=..32]',
        f'particle {V.dct(0xFFFFFF, 0x7FB2FF, 1.2)} ~ ~1.8 ~ 0.6 0.5 0.6 0 6 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches ..5 run return 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    dp.fn('creature/pay/static', [
        'scoreboard players set #base ip.t 80',
        'function ip:util/hit_radius {r:4.6}',
        'execute as @a[distance=..4.6,gamemode=!spectator,gamemode=!creative] run effect give @s minecraft:slowness 2 1',
        'particle minecraft:electric_spark ~ ~0.6 ~ 2.4 0.4 2.4 0.3 90 force @a[distance=..48]',
        'function ip:vfx/shock/tempest',
        'playsound minecraft:entity.lightning_bolt.impact hostile @a ~ ~ ~ 1.2 1.6',
    ])

    # ---------------------------------------------------------------- Storm Rider: Call Lightning
    dp.fn('creature/ab/rider', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/rider_wind',
        'execute if score @s ip.cd1 matches ..27 run return 0',
        'execute on target if entity @s[type=minecraft:player,distance=2..18,gamemode=!spectator,gamemode=!creative] run tag @s add ip.tgt',
        'execute unless entity @a[tag=ip.tgt] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'execute at @a[tag=ip.tgt] run function ip:fx/circle {s:4.8,s100:480,d:28,p:15}',
        f'title @a[tag=ip.tgt] actionbar {js([t("⚡ ", "yellow"), t("A Storm Rider calls lightning on you! ", "aqua", bold=True), t("Move!", "yellow")])}',
        'tag @a[tag=ip.tgt] remove ip.tgt',
        'playsound minecraft:item.trident.thunder hostile @a ~ ~ ~ 0.5 1.8',
    ])
    dp.fn('creature/ab/rider_wind', [
        'scoreboard players add @s ip.cd2 1',
        'particle minecraft:electric_spark ~ ~2.7 ~ 0.2 0.5 0.2 0.1 8 force @a[distance=..32]',
        f'particle {V.dust(0xFFE14D, 1.2)} ~ ~2.9 ~ 0.15 0.3 0.15 0 3 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches ..5 run return 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'scoreboard players set @s ip.cd1 0',
    ])
    # a lightning strike in a small ring; Tempest Armor drinks it
    dp.fn('creature/pay/lightning', [
        'function ip:vfx/bolt',
        'scoreboard players set #base ip.t 100',
        'execute as @a[distance=..2.5,gamemode=!spectator,gamemode=!creative,tag=!ip.set_tempest] run function ip:util/sea_hit',
        'execute as @a[distance=..2.5,gamemode=!spectator,gamemode=!creative,tag=ip.set_tempest] run function ip:creature/hit/storm_drink',
    ])
    dp.fn('creature/hit/storm_drink', [
        f'title @s actionbar {js([t("⚡ ", "yellow"), t("Your Tempest Armor drinks the lightning.", "aqua")])}',
        'effect give @s minecraft:speed 2 1 true',
        'particle minecraft:electric_spark ~ ~1 ~ 0.3 0.6 0.3 0.1 12 force @a[distance=..32]',
    ])

    # ---------------------------------------------------------------- Tempest Eel: Discharge
    dp.fn('creature/ab/eel', [
        'scoreboard players add @s ip.cd1 1',
        'execute if score #t10 ip.var matches 0 run particle minecraft:electric_spark ~ ~0.5 ~ 0.4 0.3 0.4 0.05 2 force @a[distance=..32]',
        'execute if score @s ip.cd1 matches ..23 run return 0',
        'execute unless entity @a[distance=..6,gamemode=!spectator,gamemode=!creative] run return 0',
        'scoreboard players set @s ip.cd1 0',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'function ip:fx/circle {s:7.0,s100:700,d:24,p:16}',
        'playsound minecraft:entity.guardian.attack hostile @a ~ ~ ~ 1 2',
        'particle minecraft:electric_spark ~ ~0.5 ~ 0.6 0.4 0.6 0.2 20 force @a[distance=..32]',
    ])
    dp.fn('creature/pay/discharge', [
        'scoreboard players set #base ip.t 60',
        'function ip:util/hit_radius {r:3.6}',
        'execute as @a[distance=..3.6,gamemode=!spectator,gamemode=!creative] run effect give @s minecraft:slowness 2 2',
        'particle minecraft:electric_spark ~ ~0.4 ~ 1.8 0.3 1.8 0.3 60 force @a[distance=..48]',
        'function ip:vfx/burst/tempest',
        'playsound minecraft:block.respawn_anchor.deplete hostile @a ~ ~ ~ 1 1.6',
    ])

    # ---------------------------------------------------------------- Maelstrom Kraken: Tentacle Slam / Whirlpool
    dp.fn('creature/ab/kraken', [
        'scoreboard players add @s ip.cd1 1',
        'execute if entity @s[tag=ip.wind] run return run function ip:creature/ab/kraken_wind',
        'execute if score @s ip.cd1 matches ..23 run return 0',
        'execute unless entity @a[distance=..12,gamemode=!spectator,gamemode=!creative] run return 0',
        'tag @s add ip.wind',
        'scoreboard players set @s ip.cd2 0',
        'data modify entity @s NoAI set value 1b',
        'scoreboard players add @s ip.cd4 1',
        'scoreboard players operation #u ip.t = @s ip.uid',
        'scoreboard players operation #alt ip.t = @s ip.cd4',
        'scoreboard players operation #alt ip.t %= #2 ip.var',
        'execute if score #alt ip.t matches 1 run function ip:creature/ab/kraken_slam',
        'execute if score #alt ip.t matches 0 run function ip:creature/ab/kraken_whirl',
    ])
    dp.fn('creature/ab/kraken_slam', [
        'tag @p[distance=..12,gamemode=!spectator,gamemode=!creative] add ip.tgt',
        'rotate @s facing entity @p[tag=ip.tgt] feet',
        'execute facing entity @p[tag=ip.tgt] feet rotated ~ 0 run function ip:fx/line {w:2.0,l:13.0,h:6.5,l100:1300,d:26,p:17}',
        'execute facing entity @p[tag=ip.tgt] feet rotated ~-32 0 run function ip:fx/line {w:2.0,l:13.0,h:6.5,l100:1300,d:26,p:17}',
        'execute facing entity @p[tag=ip.tgt] feet rotated ~32 0 run function ip:fx/line {w:2.0,l:13.0,h:6.5,l100:1300,d:26,p:17}',
        'tag @a[tag=ip.tgt] remove ip.tgt',
        f'title @a[distance=..16] actionbar {js([t("✦ ", "gold"), t("The Kraken raises three tentacles!", "gold", bold=True)])}',
        'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 1 1.4',
        'playsound minecraft:entity.ravager.roar hostile @a ~ ~ ~ 0.8 0.7',
    ])
    dp.fn('creature/ab/kraken_whirl', [
        'tag @s add ip.whirl',
        'function ip:fx/circle {s:13.0,s100:1300,d:34,p:18}',
        f'title @a[distance=..16] actionbar {js([t("✦ ", "gold"), t("Whirlpool! ", "aqua", bold=True), t("Get out of the ring!", "yellow")])}',
        'playsound minecraft:block.bubble_column.whirlpool_ambient hostile @a ~ ~ ~ 2 0.6',
        'playsound minecraft:entity.elder_guardian.curse hostile @a ~ ~ ~ 1 1.2',
    ])
    dp.fn('creature/ab/kraken_wind', [
        'scoreboard players add @s ip.cd2 1',
        'execute if entity @s[tag=ip.whirl] run function ip:creature/ab/kraken_swirl',
        'particle minecraft:bubble_pop ~ ~1 ~ 1 0.5 1 0.05 10 force @a[distance=..32]',
        'execute if score @s ip.cd2 matches ..8 run return 0',
        'data modify entity @s NoAI set value 0b',
        'tag @s remove ip.wind',
        'tag @s remove ip.whirl',
        'scoreboard players set @s ip.cd1 0',
    ])
    # v0.7.1: a whirl of light (ring + sweeping rays every 5 ticks) over churning bubbles, not dust rings
    dp.fn('creature/ab/kraken_swirl', V.vel_ring('minecraft:bubble', 12, 0.35, r=5.5, y=0.3) + [
        'execute if score #t5 ip.var matches 0 run function ip:creature/ab/kraken_swirl_glow'] + [
        'particle minecraft:splash ~ ~0.4 ~ 3 0.2 3 0.2 30 force @a[distance=..48]'])
    dp.fn('creature/ab/kraken_swirl_glow', V.glow('tidal', 5, 'main', 0.3) + V.radial('tidal', 75, 6, 0, 'core', 0.35, phase=17))
    # as the line's fill, facing along it: a tentacle comes down the whole line
    dp.fn('creature/pay/tentacle', [
        'scoreboard players set #steps ip.t 26',
        'scoreboard players set #base ip.t 140',
        'function ip:creature/pay/tentacle_ray',
        'tag @a[tag=ip.tent] remove ip.tent',
        'playsound minecraft:entity.generic.explode hostile @a ~ ~ ~ 0.8 0.6',
        'playsound minecraft:entity.player.splash.high_speed hostile @a ~ ~ ~ 1 0.6',
    ])
    dp.fn('creature/pay/tentacle_ray', [
        'scoreboard players remove #steps ip.t 1',
        f'particle {V.dct(0xFFFFFF, 0x5FD6C9, 1.6)} ~ ~0.4 ~ 0.3 0.2 0.3 0 3 force @a[distance=..48]',
        'particle minecraft:splash ~ ~0.3 ~ 0.4 0.1 0.4 0.1 6 force @a[distance=..48]',
        'execute as @a[distance=..1.4,gamemode=!spectator,gamemode=!creative,tag=!ip.tent] run function ip:creature/hit/tentacle',
        'execute if score #steps ip.t matches 1.. positioned ^ ^ ^0.5 run function ip:creature/pay/tentacle_ray',
    ])
    dp.fn('creature/hit/tentacle', [
        'tag @s add ip.tent',
        'function ip:util/sea_hit',
        'function ip:util/knock_up',
    ])
    dp.fn('creature/pay/whirlpool', [
        'scoreboard players set #base ip.t 120',
        'function ip:util/hit_radius {r:6.5}',
        'execute as @a[distance=..6.5,gamemode=!spectator,gamemode=!creative] run function ip:util/knock_up',
        'particle minecraft:splash ~ ~0.5 ~ 3 0.4 3 0.3 120 force @a[distance=..48]',
        'particle minecraft:bubble_column_up ~ ~0.3 ~ 3 0.3 3 0.2 80 force @a[distance=..48]',
        'function ip:vfx/shock/brine',
        'function ip:vfx/big/brine',
        'playsound minecraft:entity.generic.splash hostile @a ~ ~ ~ 2 0.5',
    ])


# ====================================================================== loot
KBP = {'type': 'minecraft:killed_by_player'}


def item(iid, count=None, weight=None, chance=None):
    e = {'type': 'minecraft:loot_table', 'value': f'ip:items/{iid}'}
    if count:
        e['modifier'] = {'type': 'minecraft:set_count', 'count': count if isinstance(count, int) else
                         {'type': 'minecraft:uniform', 'min': count[0], 'max': count[1]}}
    if weight:
        e['weight'] = weight
    return e


def vitem(vid, count=None, weight=None):
    e = {'type': 'minecraft:item', 'name': f'minecraft:{vid}'}
    if count:
        e['modifier'] = {'type': 'minecraft:set_count', 'count': count if isinstance(count, int) else
                         {'type': 'minecraft:uniform', 'min': count[0], 'max': count[1]}}
    if weight:
        e['weight'] = weight
    return e


def book(ench, level, weight=None):
    e = {'type': 'minecraft:item', 'name': 'minecraft:enchanted_book', 'modifier': {
        'type': 'minecraft:set_components', 'components': {
            'minecraft:stored_enchantments': {ench if ':' in ench else f'ip:{ench}': level},
            'minecraft:item_model': 'ip:sea_book', 'minecraft:rarity': 'rare'}}}
    if weight:
        e['weight'] = weight
    return e


def empty(weight):
    return {'type': 'minecraft:empty', 'weight': weight}


def pool(entries, chance=None, rolls=1, player=True):
    p = {'rolls': rolls, 'entries': entries}
    conds = []
    if player:
        conds.append(KBP)
    if chance is not None:
        conds.append({'type': 'minecraft:random_chance', 'chance': chance})
    if len(conds) == 1:
        p['condition'] = conds[0]
    elif conds:
        p['condition'] = {'type': 'minecraft:all_of', 'terms': conds}
    return p


def table(pools):
    return {'type': 'minecraft:entity', 'pools': pools}



# v0.5: everyday drops, so sea creatures and bosses are worth fighting for things you use everywhere
def _ev(entries, chance):
    return {'rolls': 1, 'entries': entries, 'condition': {'type': 'minecraft:random_chance', 'chance': chance}}


def _v(vid, count=None, weight=None):
    e = {'type': 'minecraft:item', 'name': f'minecraft:{vid}'}
    if count:
        e['modifier'] = {'type': 'minecraft:set_count', 'count': count if isinstance(count, int) else
                         {'type': 'minecraft:uniform', 'min': count[0], 'max': count[1]}}
    if weight:
        e['weight'] = weight
    return e


EVERYDAY = {
    't1': [[_v('iron_nugget', (2, 5), 4), _v('bone_meal', (2, 4), 4), _v('string', (1, 3), 3), _v('cod', (1, 2), 3),
            _v('experience_bottle', 1, 2), _v('iron_ingot', 1, 1)], 0.5],
    't2': [[_v('iron_ingot', (1, 2), 5), _v('gold_ingot', (1, 2), 3), _v('lapis_lazuli', (2, 5), 4), _v('sea_pickle', (1, 3), 3),
            _v('glow_ink_sac', (1, 2), 3), _v('experience_bottle', (1, 2), 2), _v('emerald', 1, 2)], 0.5],
    't3': [[_v('gold_ingot', (1, 3), 4), _v('emerald', (1, 2), 4), _v('amethyst_shard', (2, 4), 3), _v('ender_pearl', 1, 2),
            _v('experience_bottle', (2, 3), 3), _v('golden_carrot', (1, 3), 3), _v('diamond', 1, 1)], 0.55],
    't4': [[_v('diamond', 1, 3), _v('emerald', (2, 3), 3), _v('experience_bottle', (2, 4), 3), _v('nautilus_shell', 1, 2),
            _v('redstone', (4, 8), 3), _v('obsidian', (1, 2), 2), _v('golden_apple', 1, 1)], 0.6],
    'minion': [[_v('experience_bottle', 1, 3), _v('iron_nugget', (1, 3), 3), _v('gold_nugget', (1, 3), 2), _v('arrow', (2, 4), 2)], 0.25],
}
RARE_TIER = {'barnacle_brute': 't2', 'reef_knight': 't2', 'bellringer': 't3', 'maelstrom_kraken': 't4',
             'wave_warden_1': 't1', 'wave_warden_2': 't2', 'wave_warden_3': 't3', 'wave_warden_4': 't4',
             'tide_sovereign_1': 't2', 'tide_sovereign_2': 't3', 'tide_sovereign_3': 't4', 'tide_sovereign_4': 't4'}
BOSS_EVERYDAY = {
    'brinebeard': [_ev([_v('emerald', (3, 6))], 1.0), _ev([_v('gold_ingot', (2, 4))], 1.0),
                   _ev([_v('golden_apple', 1, 3), _v('name_tag', 1, 2), _v('saddle', 1, 1), _v('diamond', 1, 2)], 0.5)],
    'matriarch': [_ev([_v('lapis_lazuli', (6, 12))], 1.0), _ev([_v('prismarine_crystals', (4, 8))], 1.0),
                  _ev([_v('wet_sponge', (1, 2))], 0.5), _ev([_v('diamond', (1, 2))], 0.35)],
    'siren_queen': [_ev([_v('experience_bottle', (4, 8))], 1.0), _ev([_v('ender_pearl', (2, 4))], 1.0),
                    _ev([_v('diamond', (1, 2))], 0.5), _ev([_v('golden_apple', (1, 2))], 0.4)],
    'leviathan': [_ev([_v('diamond', (2, 4))], 1.0), _ev([_v('experience_bottle', (6, 10))], 1.0), _ev([_v('nautilus_shell', (2, 4))], 1.0),
                  _ev([_v('heart_of_the_sea')], 0.5), _ev([_v('trident')], 0.25), _ev([_v('enchanted_golden_apple')], 0.05)],
    'poseidon': [_ev([_v('diamond', (4, 8))], 1.0), _ev([_v('experience_bottle', (10, 16))], 1.0), _ev([_v('heart_of_the_sea')], 1.0),
                 _ev([_v('netherite_scrap', (1, 2))], 0.5), _ev([_v('totem_of_undying')], 0.3), _ev([_v('enchanted_golden_apple')], 0.25)],
}


def loot_tables(dp):
    L = {}
    L['sea_walker'] = [pool([item('tangled_kelp', (1, 2))], 0.65), pool([item('sea_salt')], 0.3),
                       pool([empty(176), item('kelp_essence', weight=12), book('anglers_call', 1, 4),
                             book('tidebreaker', 1, 4), book('brine_skin', 1, 2), item('shark_tooth', weight=1),
                             item('dolphin_fin', weight=1)])]
    L['brine_squid'] = [pool([vitem('ink_sac', (1, 2))]), pool([item('tangled_kelp')], 0.25),
                        pool([empty(190), item('kelp_essence', weight=6), item('bubble_charm', weight=2),
                              book('anglers_call', 1, 2)])]
    L['ink_spitter'] = [pool([vitem('ink_sac', (2, 4))]), pool([item('tangled_kelp')], 0.5),
                        pool([empty(85), book('anglers_call', 1, 4), book('deep_pull', 1, 4), book('sunken_riches', 1, 3),
                              item('riptide_feather', weight=2), item('shark_tooth', weight=1), item('bubble_charm', weight=1)])]
    L['reef_stalker'] = [pool([vitem('prismarine_shard', (1, 3))]), pool([item('reef_scale')], 0.35),
                         pool([empty(85), item('prismarine_core', weight=5), book('tidebreaker', 2, 3), book('brine_skin', 2, 3),
                               book('current', 1, 2), item('dolphin_fin', weight=1), item('shark_tooth', weight=1)])]
    L['puffer_bomb'] = [pool([vitem('pufferfish')]), pool([item('reef_scale')], 0.35),
                        pool([empty(85), item('sea_salt', 2, weight=6), book('deep_pull', 2, 3), book('sunken_riches', 2, 3),
                              item('bubble_charm', weight=2), item('riptide_feather', weight=1)])]
    L['drowned_diver'] = [pool([item('reef_scale', (1, 2))], 0.6), pool([vitem('prismarine_crystals', (1, 2))], 0.5),
                          pool([vitem('nautilus_shell')], 0.1),
                          pool([empty(80), item('prismarine_core', weight=6), book('anglers_call', 2, 4), book('current', 2, 3),
                                item('dolphin_fin', weight=2), item('riptide_feather', weight=2), item('shark_tooth', weight=2),
                                item('heart_of_deep', weight=1)])]
    L['barnacle_brute'] = [pool([item('tangled_kelp', (3, 5))]), pool([item('ench_cod', (1, 2))]),
                           pool([item('sea_chest')], 0.25), pool([item('shark_tooth')], 0.2),
                           pool([book('anglers_call', 3), book('tidebreaker', 3), book('brine_skin', 3), book('deep_pull', 2),
                                 book('sunken_riches', 2)]),
                           pool([{'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}], 0.03)]
    L['reef_knight'] = [pool([item('reef_scale', (3, 5))]), pool([item('ench_salmon')]),
                        pool([item('great_sea_chest')], 0.2), pool([item('shark_tooth')], 0.25),
                        pool([item('prismarine_core')], 0.25), pool([item('heart_of_deep')], 0.08),
                        pool([book('anglers_call', 4), book('tidebreaker', 4), book('brine_skin', 4), book('deep_pull', 3),
                              book('sunken_riches', 3), book('current', 3)]),
                        pool([{'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}], 0.05)]
    L['boarding_pirate'] = [pool([item('sea_salt')], 0.3), pool([vitem('gold_nugget', (1, 3))], 0.5)]
    L['coral_guard'] = [pool([vitem('prismarine_shard', (1, 2))], 0.5)]
    L['mossback_hatchling'] = [pool([vitem('turtle_scute')], 0.15), pool([item('tangled_kelp')], 0.3)]
    # ---- Abyss
    L['deep_lurker'] = [pool([vitem('glow_ink_sac', (1, 3))]), pool([item('ench_ink')], 0.2),
                        pool([vitem('prismarine_crystals', (1, 2))], 0.4),
                        pool([empty(150), item('glow_gland', weight=6), item('abyssal_geyser', weight=2), book('anglers_call', 3, 5),
                              book('tidebreaker', 3, 5), book('brine_skin', 3, 4), item('shark_tooth', weight=3),
                              item('heart_of_deep', weight=1)])]
    L['siren'] = [pool([vitem('prismarine_crystals', (1, 3))]), pool([vitem('nautilus_shell')], 0.15),
                  pool([item('ench_prismarine')], 0.12),
                  pool([empty(150), book('deep_pull', 3, 5), book('sunken_riches', 3, 5), book('current', 3, 4),
                        item('glow_gland', weight=4), item('riptide_feather', weight=3), item('bubble_charm', weight=3)])]
    L['angler'] = [pool([vitem('glow_ink_sac', (1, 2))]), pool([vitem('pufferfish')], 0.3),
                   pool([empty(150), item('glow_gland', weight=10), item('prismarine_core', weight=6), book('anglers_call', 3, 4),
                         book('sunken_riches', 3, 3), item('dolphin_fin', weight=2)])]
    L['bellringer'] = [pool([item('ench_prismarine', (1, 2))]), pool([vitem('glow_ink_sac', (3, 6))]),
                       pool([item('great_sea_chest')], 0.25), pool([item('glow_gland')], 0.2), pool([item('abyssal_geyser')], 0.08),
                       pool([item('heart_of_deep')], 0.1), pool([vitem('bell')], 0.1),
                       pool([book('anglers_call', 5), book('tidebreaker', 5), book('brine_skin', 4), book('deep_pull', 3),
                             book('sunken_riches', 3), book('current', 3)]),
                       pool([{'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}], 0.06)]
    L['siren_thrall'] = [pool([vitem('prismarine_crystals')], 0.4)]
    # ---- Tempest
    L['thunder_squid'] = [pool([vitem('ink_sac', (2, 4))]), pool([vitem('glow_ink_sac', (1, 2))], 0.5),
                          pool([item('storm_core')], 0.14),
                          pool([empty(150), book('anglers_call', 4, 5), book('deep_pull', 3, 4), book('current', 3, 3),
                                item('riptide_feather', weight=4), item('dolphin_fin', weight=2), item('heart_of_deep', weight=1)])]
    L['storm_rider'] = [pool([vitem('prismarine_shard', (2, 4))]), pool([item('storm_core')], 0.18),
                        pool([vitem('nautilus_shell')], 0.2),
                        pool([empty(150), book('tidebreaker', 4, 5), book('brine_skin', 4, 4), book('sunken_riches', 3, 3),
                              item('shark_tooth', weight=5), vitem('trident', weight=1), item('heart_of_deep', weight=1)])]
    L['tempest_eel'] = [pool([vitem('glow_ink_sac', (1, 2))]), pool([item('storm_core')], 0.12),
                        pool([vitem('prismarine_crystals', (1, 2))], 0.5),
                        pool([empty(150), item('glow_gland', weight=6), item('prismarine_core', weight=5),
                              book('anglers_call', 4, 4), book('sunken_riches', 3, 3)])]
    L['maelstrom_kraken'] = [pool([item('storm_core', (2, 3))]), pool([item('ench_ink', (1, 2))]),
                             pool([item('great_sea_chest')], 0.3), pool([item('stormlash')], 0.1),
                             pool([item('trident_shard')], 0.06), pool([item('heart_of_deep')], 0.12),
                             pool([book('anglers_call', 5), book('tidebreaker', 5), book('brine_skin', 4), book('deep_pull', 3),
                                   book('sunken_riches', 3), book('current', 3)]),
                             pool([{'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}], 0.08)]
    # the Wave Warden: a Tidal Cache every time, a pearl and the tier's best materials
    from items import PEARL_DROPS
    mats = {1: [item('ench_cod', (1, 2)), item('kelp_essence', (1, 2))],
            2: [item('ench_salmon', (1, 2)), item('reef_scale', (3, 5))],
            3: [item('ench_ink', (1, 2)), item('glow_gland', (1, 2))],
            4: [item('storm_core', (1, 2)), item('ench_prismarine', (1, 2))]}
    for n in range(1, 5):
        L[f'wave_warden_{n}'] = [pool([item('tidal_cache')]), pool([item(f'boost_{k}') for k in PEARL_DROPS], 0.25 + 0.1 * n),
                                 pool(mats[n], rolls=2),
                                 pool([book('treasure_sense', min(3, n)), book('chest_magnet', 1 + n // 3),
                                       book('bountiful', 1 + n // 3), book('seastride', 1 + n // 3)], 0.3 + 0.1 * n)]
        # the Sovereign: the Warden's spoils, a pearl every time, and a Mythic Relic Shard
        L[f'tide_sovereign_{n}'] = [pool([item('tidal_cache')]), pool([item(f'boost_{k}') for k in PEARL_DROPS]),
                                    pool(mats[n], rolls=3), pool([item('relic_shard')], 0.3 + 0.1 * n),
                                    pool([book('treasure_sense', min(3, n + 1)), book('chest_magnet', 1 + (n + 1) // 3),
                                          book('bountiful', 1 + (n + 1) // 3), book('seastride', 2)], 0.5 + 0.1 * n)]
    # caught with the Abyssal Rod (tag ip.bounty): the first drop rolls once more
    bounty = {'type': 'minecraft:entity_properties', 'entity': 'this',
              'predicate': {'minecraft:entity_tags': {'any_of': ['ip.bounty']}}}
    for cid, pools in L.items():
        tier = RARE_TIER.get(cid, C[cid]['tier'].rstrip('s') if C[cid]['tier'] != 'minion' else 'minion')
        if tier in EVERYDAY:
            ents, ch = EVERYDAY[tier]
            pools = pools + [pool(ents, ch)] + ([pool(ents)] if cid in RARE_TIER else [])
        if C[cid]['tier'] != 'minion':
            extra = dict(pools[0])
            extra['condition'] = {'type': 'minecraft:all_of', 'terms': [KBP, bounty]}
            pools = pools + [extra]
            # Bountiful (chest-only sword enchant): 15% per level to drop everything twice
            dp.loot(f'creatures/{cid}_bonus', table(pools))
            pools = pools + [{'rolls': 1, 'condition': {
                'type': 'minecraft:random_chance_with_enchanted_bonus', 'enchantment': 'ip:bountiful',
                'unenchanted_chance': 0.0,
                'enchanted_chance': {'type': 'minecraft:linear', 'base': 0.15, 'per_level_above_first': 0.15}},
                'entries': [{'type': 'minecraft:loot_table', 'value': f'ip:creatures/{cid}_bonus'}]}]
        dp.loot(f'creatures/{cid}', table(pools))
