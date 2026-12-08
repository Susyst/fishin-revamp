"""Player stats, armor set bonuses, the 4 equipment slots, Callings of the Sea, upgrades,
movement items, Kraken Ink and the server-wide Conches."""
import sys_vfx as V
from core import NS, js, t, sel, sel_kv, MYTHIC_SEA
from items import ITEMS, EQUIPMENT_IDS, CALLINGS, EQ_SLOT_NAMES, EQ_ATTR, EQ_ATTRS_OF

EQ_ATTR_USED = {(ITEMS[i].data['eq'], a) for i in EQ_ATTRS_OF for a in EQ_ATTRS_OF[i]}
from sys_base import OBJECTIVES

OBJECTIVES.update({'ip.deaths': 'deathCount', 'ip.ssap': 'dummy', 'ip.riph': 'dummy', 'ip.drench': 'dummy',
                   'ip.atb': 'dummy', 'ip.dp': 'dummy', 'ip.sr': 'dummy'})

STATS = ['scc', 'tg', 'sw', 'ss', 'sz', 'cdr']
ARMOR_SLOT = {'helmet': 'armor.head', 'chestplate': 'armor.chest', 'leggings': 'armor.legs', 'boots': 'armor.feet'}
SLOTS = ['neck', 'cloak', 'belt', 'brace']
CALL_CAP = 5


def add_stats(stats, prefix=''):
    return [f'scoreboard players add @s ip.{prefix}{k} {v}' for k, v in stats.items() if v]


def build(dp):
    stats(dp)
    equipment(dp)
    callings(dp)
    upgrades(dp)
    movement(dp)
    kraken(dp)
    conches(dp)
    deaths(dp)


# ====================================================================== stats
def stats(dp):
    body = [f'scoreboard players set @s ip.{k} 0' for k in STATS] + ['scoreboard players set @s ip.rodt 0']
    # armor in armor slots only
    for iid, it in ITEMS.items():
        if 'set' in it.data and it.stats:
            piece = it.data.get('piece', iid.split('_')[-1])
            slot = ARMOR_SLOT.get(piece, 'armor.feet')
            dp.fn(f'stats/add/{iid}', add_stats(it.stats))
            body.append(f'execute if items entity @s {slot} {sel(iid)} run function ip:stats/add/{iid}')
    # rods: main hand wins, offhand counts if the main hand is not a rod
    for iid, it in ITEMS.items():
        if 'rod' in it.data:
            dp.fn(f'stats/add/{iid}', add_stats(it.stats) + [f'scoreboard players set @s ip.rodt {it.data["rod"]}'])
    body += [
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"1"}}] run function ip:stats/add/driftwood_rod',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"2"}}] run function ip:stats/add/coral_rod',
        'execute if score @s ip.rodt matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"1"}}] run function ip:stats/add/driftwood_rod',
        'execute if score @s ip.rodt matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"2"}}] run function ip:stats/add/coral_rod',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"3"}}] run function ip:stats/add/abyssal_rod',
        'execute if score @s ip.rodt matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"3"}}] run function ip:stats/add/abyssal_rod',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"4"}}] run function ip:stats/add/stormcaller_rod',
        'execute if score @s ip.rodt matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"4"}}] run function ip:stats/add/stormcaller_rod',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"5"}}] run function ip:stats/add/poseidon_rod',
        'execute if score @s ip.rodt matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"5"}}] run function ip:stats/add/poseidon_rod',
    ] + ([
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{rod:"6"}}] run function ip:stats/add/mythcaller_rod',
        'execute if score @s ip.rodt matches 0 if items entity @s weapon.offhand *[minecraft:custom_data~{ip:{rod:"6"}}] run function ip:stats/add/mythcaller_rod',
    ] if MYTHIC_SEA else []) + [
        # the Crown of Poseidon: Conduit Power everywhere
        'execute if items entity @s armor.head *[minecraft:custom_data~{ip:{id:"crown_of_poseidon"}}] run effect give @s minecraft:conduit_power 15 0 true',
        # the Stormcaller doubles its Sea Creature Chance while a Storm Conch rules the sea
        'execute if score @s ip.rodt matches 4 if score #conch ip.var matches 3 run scoreboard players add @s ip.scc 20',
        # rod enchantments (on any fishing rod in the main hand)
        'execute if items entity @s weapon.mainhand minecraft:fishing_rod run function ip:stats/rod_enchants',
        # v0.6: chest-only armour enchants and booster pearls
        'scoreboard players set @s ip.cmag 0',
        'function ip:stats/gear_enchants',
        'function ip:boost/stats',
    ]
    # equipment, callings
    body += [f'scoreboard players operation @s ip.{k} += @s ip.e_{k}' for k in ['scc', 'tg', 'sw', 'ss', 'sz', 'cdr']]
    body += [
        # v0.8 equipment set bonuses
        'function ip:stats/eqsets',
        'execute if score @s ip.cdr matches 51.. run scoreboard players set @s ip.cdr 50',
        'function ip:stats/sets',
        'function ip:stats/slayer',
        # Reef Cloak: night vision underwater
        'execute if score @s ip.e_nv matches 1.. if predicate ip:eyes_in_water run effect give @s minecraft:night_vision 15 0 true',
        # Abyssal Cloak: night vision everywhere, Darkness wears off
        'execute if score @s ip.e_abyss matches 1.. run effect give @s minecraft:night_vision 15 0 true',
        'execute if score @s ip.e_abyss matches 1.. run effect clear @s minecraft:darkness',
        # Darkness from Abyss creatures doesn't take hold on the Abyssal set or cloak
        'tag @s remove ip.dark_immune',
        'execute if entity @s[tag=ip.set_abyssal] run tag @s add ip.dark_immune',
        'execute if score @s ip.e_abyss matches 1.. run tag @s add ip.dark_immune',
        # v0.7.1 Kelp Cloak: Dolphin's Grace while swimming; Reef Cloak: Conduit Power underwater
        'execute if score @s ip.e_grace matches 1.. if predicate ip:eyes_in_water run effect give @s minecraft:dolphins_grace 2 0 true',
        'execute if score @s ip.e_conduit matches 1.. if predicate ip:eyes_in_water run effect give @s minecraft:conduit_power 3 0 true',
        # Gloom Cloak: sea creatures nearby glow (not bosses, whose bodies are display models)
        'execute if score @s ip.e_glow matches 1.. run effect give @e[tag=ip.sea,tag=!ip.boss,distance=..16] minecraft:glowing 1 0 true',
    ]
    dp.fn('stats/calc', body)
    # Venomfin Necklace: whatever sea creature hurt you is poisoned
    dp.adv('gear/venom_back', {'criteria': {'h': {'trigger': 'minecraft:entity_hurt_player'}},
                               'rewards': {'function': 'ip:gear/venom_back'}})
    dp.fn('gear/venom_back', [
        'advancement revoke @s only ip:gear/venom_back',
        'execute unless score @s ip.e_venom matches 1.. run return 0',
        'execute on attacker if entity @s[tag=ip.sea] run function ip:gear/venom_mob',
    ])
    dp.fn('gear/venom_mob', [
        'effect give @s minecraft:poison 3 1',
        'execute positioned ~ ~1 ~ run function ip:vfx/burst/venom',
        'playsound minecraft:entity.puffer_fish.sting player @a ~ ~ ~ 0.8 1.4',
    ])
    # Manta Wing Bracelet: glide while sneaking in the air
    dp.predicate('airborne', {'type': 'minecraft:entity_properties', 'entity': 'this',
                              'predicate': {'flags': {'is_on_ground': False, 'is_flying': False}}})
    dp.predicate('eyes_in_water', {'type': 'minecraft:location_check', 'offsetY': 1.6,
                                   'predicate': {'fluid': {'fluids': '#minecraft:water'}}})
    re = []
    for ench, stat, per in [('anglers_call', 'scc', 1), ('deep_pull', 'tg', 8)]:
        for lvl in range(1, 6):
            if ench != 'anglers_call' and lvl > 3:
                continue
            re.append(f'execute if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"ip:{ench}",levels:{lvl}}}]] run scoreboard players add @s ip.{stat} {per * lvl}')
    dp.fn('stats/rod_enchants', re)
    ge = ['scoreboard players add @s ip.scc 0']   # v0.8: Treasure Sense and Chest Magnet are gone
    dp.fn('stats/gear_enchants', ge)

    # set bonuses
    sets = []
    for setid, effect in [('shoreline', None), ('reef', None), ('abyssal', None), ('tempest', None), ('poseidon', None)] + ([('mythbound', None)] if MYTHIC_SEA else []):
        cond = ' '.join(f'if items entity @s {ARMOR_SLOT[p]} {sel(setid + "_" + p)}' for p in ARMOR_SLOT)
        sets += [f'scoreboard players set #full ip.t 0',
                 f'execute {cond} run scoreboard players set #full ip.t 1']
        if setid == 'poseidon':
            # the Crown counts as the helmet
            cond2 = ' '.join(f'if items entity @s {ARMOR_SLOT[p]} {sel("crown_of_poseidon" if p == "helmet" else setid + "_" + p)}' for p in ARMOR_SLOT)
            sets.append(f'execute {cond2} run scoreboard players set #full ip.t 1')
        sets += [
                 f'execute if score #full ip.t matches 1 run function ip:stats/set_{setid}_on',
                 f'execute if score #full ip.t matches 0 if entity @s[tag=ip.set_{setid}] run function ip:stats/set_{setid}_off']
    dp.fn('stats/sets', sets)
    dp.fn('stats/set_shoreline_on', [
        'effect give @s minecraft:water_breathing 15 0 true',
        'execute if entity @s[tag=ip.set_shoreline] run return 0',
        'tag @s add ip.set_shoreline',
        'attribute @s minecraft:water_movement_efficiency modifier add ip:set_shoreline 0.33 add_value',
    ])
    dp.fn('stats/set_shoreline_off', [
        'tag @s remove ip.set_shoreline',
        'attribute @s minecraft:water_movement_efficiency modifier remove ip:set_shoreline',
    ])
    dp.fn('stats/set_reef_on', [
        'effect give @s minecraft:conduit_power 15 0 true',
        'tag @s add ip.set_reef',
    ])
    dp.fn('stats/set_reef_off', ['tag @s remove ip.set_reef'])
    dp.fn('stats/set_abyssal_on', [
        'effect give @s minecraft:night_vision 15 0 true',
        'effect clear @s minecraft:darkness',
        'effect clear @s minecraft:blindness',
        'tag @s add ip.set_abyssal',
    ])
    dp.fn('stats/set_abyssal_off', ['tag @s remove ip.set_abyssal'])
    dp.fn('stats/set_tempest_on', ['tag @s add ip.set_tempest'])
    dp.fn('stats/set_tempest_off', ['tag @s remove ip.set_tempest'])
    # Tidebound: strength, regeneration and dolphin's grace in water or rain
    dp.fn('stats/set_poseidon_on', [
        'tag @s add ip.set_poseidon',
        'execute unless predicate ip:in_water unless predicate ip:in_rain run return 0',
        'effect give @s minecraft:strength 3 0 true',
        # only when it has run out, so its heal timer is never reset
        'execute unless predicate ip:has_regen run effect give @s minecraft:regeneration 5 0 true',
        'effect give @s minecraft:dolphins_grace 3 0 true',
    ])
    dp.fn('stats/set_poseidon_off', ['tag @s remove ip.set_poseidon'])
    if MYTHIC_SEA:
        # Three Seas: 15% less from sea creatures and bosses (util/sea_hit), regeneration in water
        dp.fn('stats/set_mythbound_on', [
            'tag @s add ip.set_mythbound',
            'execute if predicate ip:in_water unless predicate ip:has_regen run effect give @s minecraft:regeneration 5 0 true',
        ])
        dp.fn('stats/set_mythbound_off', ['tag @s remove ip.set_mythbound'])
    dp.predicate('has_regen', {'type': 'minecraft:entity_properties', 'entity': 'this',
                               'predicate': {'minecraft:effects': {'minecraft:regeneration': {}}}})
    dp.predicate('in_rain', {'type': 'minecraft:all_of', 'terms': [
        {'type': 'minecraft:weather_check', 'raining': True},
        {'type': 'minecraft:location_check', 'predicate': {'can_see_sky': True}}]})

    # Sea Slayer: more melee damage while a sea creature or fishing boss is close
    dp.fn('stats/slayer', [
        'scoreboard players operation #ss ip.t = @s ip.ss',
        'execute unless entity @e[tag=ip.sea,distance=..10] run scoreboard players set #ss ip.t 0',
        'execute if score #ss ip.t = @s ip.ssap run return 0',
        'scoreboard players operation @s ip.ssap = #ss ip.t',
        'attribute @s minecraft:attack_damage modifier remove ip:sea_slayer',
        'execute if score #ss ip.t matches ..0 run return 0',
        'execute store result storage ip:tmp w.v double 0.01 run scoreboard players get #ss ip.t',
        'function ip:stats/slayer_set with storage ip:tmp w',
    ])
    dp.fn('stats/slayer_set', ['$attribute @s minecraft:attack_damage modifier add ip:sea_slayer $(v) add_multiplied_total'])


# ====================================================================== equipment
def equipment(dp):
    dp.fn('eq/pid', [
        'execute store result storage ip:tmp eq.pid int 1 run scoreboard players get @s ip.pid',
    ])
    dp.fn('eq/init_storage', ['function ip:eq/pid', 'function ip:eq/init_m with storage ip:tmp eq'])
    dp.fn('eq/init_m', ['$execute unless data storage ip:eq p$(pid) run data modify storage ip:eq p$(pid) set value {neck:"none",cloak:"none",belt:"none",brace:"none"}'])

    # stats from equipment
    dp.fn('eq/recalc', [
        'scoreboard players set @s ip.e_scc 0', 'scoreboard players set @s ip.e_trc 0',
        'scoreboard players set @s ip.e_sw 0', 'scoreboard players set @s ip.e_sz 0',
        'scoreboard players set @s ip.e_cdr 0', 'scoreboard players set @s ip.e_slow 0',
        'scoreboard players set @s ip.e_nodrain 0', 'scoreboard players set @s ip.e_nv 0',
        'scoreboard players set @s ip.e_kb 0', 'scoreboard players set @s ip.e_comb 0',
        'scoreboard players set @s ip.e_abyss 0', 'scoreboard players set @s ip.e_tg 0',
        'scoreboard players set @s ip.e_venom 0', 'scoreboard players set @s ip.e_glow 0', 'scoreboard players set @s ip.e_glide 0',
        'scoreboard players set @s ip.e_grace 0', 'scoreboard players set @s ip.e_conduit 0', 'scoreboard players set @s ip.e_ss 0',
        *[f'scoreboard players set @s ip.e_s{n} 0' for n in range(1, 6)],
        # v0.7.1: each piece's own attribute bonus (one modifier per slot and attribute)
        *[f'attribute @s {EQ_ATTR[a][0]} modifier remove ip:eq_{sl}_{a}' for sl, a in sorted(EQ_ATTR_USED)],
        'function ip:eq/pid',
        'function ip:eq/recalc_m with storage ip:tmp eq',
        'attribute @s minecraft:knockback_resistance modifier remove ip:anchor_belt',
        'execute if score @s ip.e_kb matches 1.. run attribute @s minecraft:knockback_resistance modifier add ip:anchor_belt 0.5 add_value',
    ])
    dp.fn('eq/recalc_m', [
        '$data modify storage ip:tmp eqs set from storage ip:eq p$(pid)',
        'function ip:eq/recalc_s with storage ip:tmp eqs',
    ])
    dp.fn('eq/recalc_s', [f'$function ip:eq/stat/$({s})' for s in SLOTS])
    dp.fn('eq/stat/none', ['scoreboard players add @s ip.e_scc 0'])
    FLAG = {'slowdrain': 'e_slow', 'nodrain': 'e_nodrain', 'nv': 'e_nv', 'kb': 'e_kb', 'comb': 'e_comb', 'abyss': 'e_abyss',
            'venom': 'e_venom', 'glow': 'e_glow', 'glide': 'e_glide', 'grace': 'e_grace', 'conduit': 'e_conduit'}
    for iid in EQUIPMENT_IDS:
        it = ITEMS[iid]
        body = [f'scoreboard players add @s ip.e_{k} {v}' for k, v in it.stats.items() if v]
        for f, obj in FLAG.items():
            if it.data.get(f):
                body.append(f'scoreboard players set @s ip.{obj} 1')
        if it.data.get('set'):
            body.append(f'scoreboard players add @s ip.e_s{it.data["set"]} 1')
        sl = it.data['eq']
        body += [f'attribute @s {EQ_ATTR[a][0]} modifier add ip:eq_{sl}_{a} {v} {EQ_ATTR[a][1]}' for a, v in EQ_ATTRS_OF[iid].items()]
        dp.fn(f'eq/stat/{iid}', body or ['scoreboard players add @s ip.e_scc 0'])

    eqsets(dp)

    # equip by right click (the item is a 0s consumable)
    for iid in EQUIPMENT_IDS:
        slot = ITEMS[iid].data['eq']
        dp.adv(f'eq/use_{iid}', {
            'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
                'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': iid}}}}}}},
            'rewards': {'function': f'ip:eq/use_{iid}'}})
        dp.fn(f'eq/use_{iid}', [
            f'advancement revoke @s only ip:eq/use_{iid}',
            'function ip:eq/pid',
            f'data modify storage ip:tmp eq.slot set value "{slot}"',
            f'data modify storage ip:tmp eq.new set value "{iid}"',
            'function ip:eq/swap with storage ip:tmp eq',
            'function ip:eq/recalc',
            f'tellraw @s {js([t("⚓ ", "dark_aqua"), t("Equipped ", "gray"), t(ITEMS[iid].name, "aqua"), t(" in your " + EQ_SLOT_NAMES[slot] + " slot.", "gray")])}',
            'playsound minecraft:item.armor.equip_chain player @s ~ ~ ~ 1 1.2',
        ])
    dp.fn('eq/swap', [
        '$data modify storage ip:tmp eq.old set from storage ip:eq p$(pid).$(slot)',
        '$data modify storage ip:eq p$(pid).$(slot) set value "$(new)"',
        'function ip:eq/give_old with storage ip:tmp eq',
    ])
    dp.fn('eq/give_old', [
        '$execute unless data storage ip:tmp eq{old:"none"} run loot give @s loot ip:items/$(old)',
    ])
    # unequip from the menu: slot names by number 2..5
    for n, s in enumerate(SLOTS, start=2):
        dp.fn(f'eq/unequip_{s}', [
            'function ip:eq/pid',
            f'data modify storage ip:tmp eq.slot set value "{s}"',
            'data modify storage ip:tmp eq.new set value "none"',
            'function ip:eq/swap with storage ip:tmp eq',
            'function ip:eq/recalc',
            'playsound minecraft:item.armor.equip_generic player @s ~ ~ ~ 1 0.8',
            'function ip:menu/equipment',
        ])
    # the "My Equipment" dialog
    dp.fn('menu/equipment', [
        'function ip:eq/pid',
        'function ip:menu/equipment_m with storage ip:tmp eq',
    ])
    dlg = {
        'type': 'minecraft:multi_action',
        'title': t('My Equipment', 'dark_aqua', bold=True),
        'body': [{'type': 'minecraft:plain_message', 'width': 300, 'contents': t(
            'Right click an equipment piece to wear it. Hover a piece to read it. Take one off below.', 'gray')}],
        'columns': 2,
        'actions': [
            {'label': t('Take off Necklace', 'yellow'), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 2'}},
            {'label': t('Take off Cloak', 'yellow'), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 3'}},
            {'label': t('Take off Belt', 'yellow'), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 4'}},
            {'label': t('Take off Bracelet', 'yellow'), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 5'}},
            {'label': t('My Stats', 'aqua'), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 6'}},
            {'label': t('Back to the Almanac', 'gold'), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 10'}},
        ],
        'exit_action': {'label': t('Close'), 'width': 150},
    }
    from core import snbt
    lines = [
        f'data modify storage ip:tmp dlg set value {snbt(dlg)}',
        '$data modify storage ip:tmp eqs set from storage ip:eq p$(pid)',
    ]
    out = [lines[0], lines[1]]
    for s in SLOTS:
        out.append('data modify storage ip:tmp dlg.body append value {type:"minecraft:item",show_tooltip:true,show_decorations:false,width:16,height:16,description:{contents:{text:"' + EQ_SLOT_NAMES[s] + '",color:"gray"},width:200}}')
        out.append(f'function ip:menu/eq_item_{s} with storage ip:tmp eqs')
        dp.fn(f'menu/eq_item_{s}', [f'$data modify storage ip:tmp dlg.body[-1].item set from storage ip:data items.$({s})'])
    out.append('function ip:menu/show with storage ip:tmp')
    dp.fn('menu/equipment_m', out)
    dp.fn('menu/show', ['$dialog show @s $(dlg)'])

    # the My Stats dialog
    st_names = [('scc', 'Sea Creature Chance', 'dark_aqua'), ('tg', 'Tide Gain', 'aqua'),
                ('sw', 'Sea Ward', 'blue'), ('ss', 'Sea Slayer', 'red'), ('sz', 'Struggle Zone', 'green'),
                ('cdr', 'Rod Weapon Cooldown', 'light_purple')]
    m = ['function ip:stats/calc']
    for k, _, _ in st_names:
        m.append(f'execute store result storage ip:tmp st.{k} int 1 run scoreboard players get @s ip.{k}')
    for k in ['tide', 'c_vit', 'c_hunt', 'c_shell', 'c_cur', 'c_fort', 'hotd', 'msun', 'mcoil']:
        m.append(f'execute store result storage ip:tmp st.{k} int 1 run scoreboard players get @s ip.{k}')
    m.append('function ip:menu/stats_m with storage ip:tmp st')
    dp.fn('menu/stats', m)
    parts = []
    for k, name, col in st_names:
        sign = '-' if k == 'cdr' else '+'
        parts.append(f'{{"text":"{name}: ","color":"gray"}},{{"text":"{sign}$({k})%\\n","color":"{col}"}}')
    stats_text = '[' + ','.join(parts) + ',{"text":"\\nTide: ","color":"gray"},{"text":"$(tide)/1000\\n","color":"aqua"}]'
    calls_text = ('[{"text":"Mythic Gifts\\n","color":"light_purple","bold":true},'
                  '{"text":"Hearts of the Deep $(hotd)/5\\nSwallowed Suns $(msun)/5\\nRunes of the Coil $(mcoil)/5","color":"gray","bold":false}]')
    dp.fn('menu/stats_m', [
        '$dialog show @s {type:"minecraft:multi_action",title:{text:"My Fishing Stats",color:"dark_aqua",bold:true},'
        'body:[{type:"minecraft:plain_message",width:260,contents:' + stats_text + '},'
        '{type:"minecraft:plain_message",width:260,contents:' + calls_text + '}],'
        'columns:2,actions:[{label:{text:"My Equipment",color:"aqua"},width:150,action:{type:"minecraft:run_command",command:"/trigger ip.menu set 1"}},'
        '{label:{text:"Back to the Almanac",color:"gold"},width:150,action:{type:"minecraft:run_command",command:"/trigger ip.menu set 10"}}],'
        'exit_action:{label:"Close",width:150}}',
    ])


# ====================================================================== Callings of the Sea, Heart of the Deep
def callings(dp):
    # v0.8: Callings are gone. Once per player: take their bonuses back, and swap retired equipment
    # (worn in a slot) for Relic Shards. Old copies in inventories are reforged by weapon/retire.
    from items import OLD_EQUIPMENT
    dp.fn('player/migrate08', [
        'tag @s add ip.m08',
        *[f'scoreboard players set @s ip.{o} 0' for o in ('c_vit', 'c_hunt', 'c_shell', 'c_cur', 'c_fort')],
        'scoreboard players set @s ip.vitap -1',
        'attribute @s minecraft:water_movement_efficiency modifier remove ip:calling_current',
        'function ip:eq/pid',
        'function ip:player/migrate08_eq with storage ip:tmp eq',
        'function ip:eq/recalc',
        'function ip:gear/callings_apply',
    ])
    dp.fn('player/migrate08_eq', [
        f'$execute if data storage ip:eq p$(pid){{{slot}:"{old}"}} run function ip:player/migrate08_slot {{pid:$(pid),slot:"{slot}"}}'
        for old in OLD_EQUIPMENT for slot in ('neck', 'cloak', 'belt', 'brace')])
    dp.fn('player/migrate08_slot', [
        '$data modify storage ip:eq p$(pid).$(slot) set value "none"',
        'loot give @s loot ip:items/relic_shard',
        f'tellraw @s {js([t("⚓ ", "aqua"), t("Your old equipment was melted down into a Relic Shard. Equipment comes in sets now: see the Almanac.", "gray")])}',
    ])
    dp.adv('calling/heart', {
        'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
            'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': 'heart_of_deep'}}}}}}},
        'rewards': {'function': 'ip:calling/heart'}})
    dp.fn('calling/heart', [
        'advancement revoke @s only ip:calling/heart',
        'execute if score @s ip.hotd matches 5.. run return run function ip:calling/heart_full',
        'scoreboard players add @s ip.hotd 1',
        'scoreboard players set @s ip.vitap -1',
        'function ip:gear/callings_apply',
        'playsound minecraft:entity.player.levelup player @s ~ ~ ~ 1 0.7',
        f'tellraw @s [{js(t("❤ ", "red"))},{js(t("+1 permanent heart. ", "red"))},{{"score":{{"name":"@s","objective":"ip.hotd"}},"color":"red"}},{js(t("/5 Hearts of the Deep.", "gray"))}]',
    ])
    dp.fn('calling/heart_full', [
        'loot give @s loot ip:items/heart_of_deep',
        f'tellraw @s {js([t("❤ ", "red"), t("You already have 5 Hearts of the Deep. It was given back.", "gray")])}',
    ])
    # v0.8.1: Swallowed Sun (Timingila) and Rune of the Coil (Hringorm), 5 each
    for iid, sc, name, msg in (('swallowed_sun', 'msun', 'Swallowed Suns', '+4% Attack Speed, +10% Mining Speed. '),
                               ('coil_rune', 'mcoil', 'Runes of the Coil', '+2 Armor. ')):
        dp.adv(f'calling/{sc}', {
            'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
                'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': iid}}}}}}},
            'rewards': {'function': f'ip:calling/{sc}'}})
        dp.fn(f'calling/{sc}', [
            f'advancement revoke @s only ip:calling/{sc}',
            f'execute if score @s ip.{sc} matches 5.. run return run function ip:calling/{sc}_full',
            f'scoreboard players add @s ip.{sc} 1',
            'function ip:gear/callings_apply',
            'playsound minecraft:entity.player.levelup player @s ~ ~ ~ 1 0.7',
            f'tellraw @s [{js(t("✦ ", "gold"))},{js(t(msg, "gold"))},{{"score":{{"name":"@s","objective":"ip.{sc}"}},"color":"gold"}},{js(t(f"/5 {name}.", "gray"))}]',
        ])
        dp.fn(f'calling/{sc}_full', [
            f'loot give @s loot ip:items/{iid}',
            f'tellraw @s {js([t("✦ ", "gold"), t(f"You already have 5 {name}. It was given back.", "gray")])}',
        ])
    # apply attribute modifiers when the levels change (or after death)
    dp.fn('gear/callings_apply', [
        'scoreboard players operation #v ip.t = @s ip.hotd',
        'execute unless score #v ip.t = @s ip.vitap run function ip:gear/vit_apply',
        'execute unless score @s ip.msun = @s ip.sunap run function ip:gear/sun_apply',
        'execute unless score @s ip.mcoil = @s ip.coilap run function ip:gear/coil_apply',
    ])
    dp.fn('gear/sun_apply', [
        'scoreboard players add @s ip.msun 0',
        'scoreboard players operation @s ip.sunap = @s ip.msun',
        'attribute @s minecraft:attack_speed modifier remove ip:swallowed_sun',
        'attribute @s minecraft:block_break_speed modifier remove ip:swallowed_sun',
    ] + [f'execute if score @s ip.msun matches {n} run attribute @s minecraft:attack_speed modifier add ip:swallowed_sun {round(0.04 * n, 2)} add_multiplied_base' for n in range(1, 6)]
      + [f'execute if score @s ip.msun matches {n} run attribute @s minecraft:block_break_speed modifier add ip:swallowed_sun {round(0.1 * n, 2)} add_multiplied_base' for n in range(1, 6)])
    dp.fn('gear/coil_apply', [
        'scoreboard players add @s ip.mcoil 0',
        'scoreboard players operation @s ip.coilap = @s ip.mcoil',
        'attribute @s minecraft:armor modifier remove ip:coil_rune',
    ] + [f'execute if score @s ip.mcoil matches {n} run attribute @s minecraft:armor modifier add ip:coil_rune {2 * n} add_value' for n in range(1, 6)])
    dp.fn('gear/vit_apply', [
        'scoreboard players operation @s ip.vitap = #v ip.t',
        'attribute @s minecraft:max_health modifier remove ip:sea_hearts',
        'execute if score #v ip.t matches ..0 run return 0',
        'scoreboard players operation #v2 ip.t = #v ip.t',
        'scoreboard players operation #v2 ip.t *= #2 ip.var',
        'execute store result storage ip:tmp w.v double 1 run scoreboard players get #v2 ip.t',
        'function ip:gear/vit_set with storage ip:tmp w',
    ])
    dp.fn('gear/vit_set', ['$attribute @s minecraft:max_health modifier add ip:sea_hearts $(v) add_value'])


# ====================================================================== upgrades and consumables
def upgrades(dp):
    # Prismarine Core: pickaxe in the main hand
    dp.adv('upgrade/core', {
        'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
            'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': 'prismarine_core'}}}}}}},
        'rewards': {'function': 'ip:upgrade/core'}})
    dp.fn('upgrade/core', [
        'advancement revoke @s only ip:upgrade/core',
        'execute unless items entity @s weapon.mainhand #minecraft:pickaxes run return run function ip:upgrade/core_fail',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{core:"1"}}] run return run function ip:upgrade/core_fail',
        'item modify entity @s weapon.mainhand ip:upgrade/core',
        'playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 1 0.8',
        'playsound minecraft:block.smithing_table.use player @s ~ ~ ~ 1 1',
        f'tellraw @s {js([t("⚒ ", "aqua"), t("Your pickaxe got ", "gray"), t("+15% Mining Speed", "aqua"), t("!", "gray")])}',
    ])
    dp.fn('upgrade/core_fail', [
        'loot give @s loot ip:items/prismarine_core',
        f'tellraw @s {js([t("⚒ ", "red"), t("Hold a pickaxe that has no Prismarine Core yet in your main hand.", "gray")])}',
    ])
    dp.modifier('upgrade/core', [
        {'type': 'minecraft:set_attributes', 'replace': False, 'modifiers': [
            {'attribute': 'minecraft:block_break_speed', 'id': 'ip:prismarine_core', 'amount': 0.15,
             'operation': 'add_multiplied_base', 'slot': 'mainhand'}]},
        {'type': 'minecraft:set_custom_data', 'tag': '{ip:{core:"1"}}'},
        {'type': 'minecraft:set_lore', 'mode': 'append', 'lore': [
            {'text': 'Prismarine Core: +15% Mining Speed', 'color': 'aqua', 'italic': False}]},
    ])
    # Shark Tooth: sword or axe in the main hand
    dp.adv('upgrade/tooth', {
        'criteria': {'c': {'trigger': 'minecraft:consume_item', 'conditions': {
            'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': 'shark_tooth'}}}}}}},
        'rewards': {'function': 'ip:upgrade/tooth'}})
    dp.fn('upgrade/tooth', [
        'advancement revoke @s only ip:upgrade/tooth',
        'scoreboard players set #ok ip.t 0',
        'execute if items entity @s weapon.mainhand #minecraft:swords run scoreboard players set #ok ip.t 1',
        'execute if items entity @s weapon.mainhand #minecraft:axes run scoreboard players set #ok ip.t 1',
        'execute if score #ok ip.t matches 0 run return run function ip:upgrade/tooth_fail',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{ip:{tooth:"1"}}] run return run function ip:upgrade/tooth_fail',
        'item modify entity @s weapon.mainhand ip:upgrade/tooth',
        'playsound minecraft:block.grindstone.use player @s ~ ~ ~ 1 1.2',
        f'tellraw @s {js([t("⚔ ", "red"), t("Your weapon got ", "gray"), t("+2 Attack Damage", "red"), t("!", "gray")])}',
    ])
    dp.fn('upgrade/tooth_fail', [
        'loot give @s loot ip:items/shark_tooth',
        f'tellraw @s {js([t("⚔ ", "red"), t("Hold a sword or axe that has no Shark Tooth yet in your main hand.", "gray")])}',
    ])
    dp.modifier('upgrade/tooth', [
        {'type': 'minecraft:set_attributes', 'replace': False, 'modifiers': [
            {'attribute': 'minecraft:attack_damage', 'id': 'ip:shark_tooth', 'amount': 2.0,
             'operation': 'add_value', 'slot': 'mainhand'}]},
        {'type': 'minecraft:set_custom_data', 'tag': '{ip:{tooth:"1"}}'},
        {'type': 'minecraft:set_lore', 'mode': 'append', 'lore': [
            {'text': 'Shark Tooth: +2 Attack Damage', 'color': 'red', 'italic': False}]},
    ])
    # Kelp Essence: fully grow the 3x3 of crops around the crop it was used on
    dp.adv('upgrade/kelp', {
        'criteria': {'c': {'trigger': 'minecraft:item_used_on_block', 'conditions': {
            'location': {'type': 'minecraft:match_tool', 'predicate': {
                'predicates': {'minecraft:custom_data': {'ip': {'id': 'kelp_essence'}}}}}}}},
        'rewards': {'function': 'ip:upgrade/kelp'}})
    dp.fn('upgrade/kelp', [
        'advancement revoke @s only ip:upgrade/kelp',
        'scoreboard players set #ray ip.t 0',
        'execute anchored eyes positioned ^ ^ ^ run function ip:upgrade/kelp_ray',
    ])
    dp.fn('upgrade/kelp_ray', [
        'scoreboard players add #ray ip.t 1',
        'execute if score #ray ip.t matches 60.. run return 0',
        'execute if block ~ ~ ~ #ip:growable run return run function ip:upgrade/kelp_grow',
        'execute positioned ^ ^ ^0.1 run function ip:upgrade/kelp_ray',
    ])
    grow = []
    crops = [('wheat', 7), ('carrots', 7), ('potatoes', 7), ('beetroots', 3), ('nether_wart', 3)]
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for c, age in crops:
                grow.append(f'execute positioned ~{dx} ~ ~{dz} if block ~ ~ ~ minecraft:{c} run setblock ~ ~ ~ minecraft:{c}[age={age}]')
    grow += ['particle minecraft:happy_villager ~ ~0.5 ~ 1 0.3 1 0 30 force @a[distance=..32]',
             'particle minecraft:bubble_pop ~ ~0.5 ~ 1 0.3 1 0.05 20 force @a[distance=..32]',
             'playsound minecraft:item.bone_meal.use player @a ~ ~ ~ 1 0.8']
    dp.fn('upgrade/kelp_grow', ['execute align xyz positioned ~0.5 ~ ~0.5 run function ip:upgrade/kelp_grow_at'])
    dp.fn('upgrade/kelp_grow_at', grow)
    dp.tag('block', 'growable', [f'minecraft:{c}' for c, _ in crops])


# ====================================================================== movement items
def movement(dp):
    dp.fn('gear/fin_tick', [
        'execute unless predicate ip:swimming run return 0',
        'execute unless predicate ip:sneak_key run return 0',
        'execute if entity @s[tag=ip.was_sneak] run return 0',
        'execute if score @s ip.fincd matches 1.. run return run playsound minecraft:block.note_block.bass player @s ~ ~ ~ 0.5 0.6',
        'tag @s add ip.imp_dash',
        'scoreboard players set @s ip.fincd 60',
        'particle minecraft:bubble ~ ~0.5 ~ 0.4 0.4 0.4 0.1 30 force @a[distance=..32]',
        'particle minecraft:dolphin ~ ~0.5 ~ 0.4 0.4 0.4 0.1 20 force @a[distance=..32]',
        'execute positioned ~ ~0.6 ~ run function ip:vfx/burst/brine',
    ])
    dp.fn('gear/bubble_tick', [
        'execute if predicate ip:on_ground run return run scoreboard players set @s ip.bubble 1',
        'execute if predicate ip:in_water run scoreboard players set @s ip.bubble 1',
        'execute unless predicate ip:jump_key run return 0',
        'execute if entity @s[tag=ip.was_jump] run return 0',
        'execute if score @s ip.bubble matches ..0 run return 0',
        'scoreboard players set #near ip.t 0',
        'execute if predicate ip:in_water run scoreboard players set #near ip.t 1',
        'execute if block ~ ~-1 ~ minecraft:water run scoreboard players set #near ip.t 1',
        'execute if block ~ ~-2 ~ minecraft:water run scoreboard players set #near ip.t 1',
        'execute if block ~ ~-3 ~ minecraft:water run scoreboard players set #near ip.t 1',
        'execute if score #near ip.t matches 0 run return 0',
        'execute if predicate ip:in_water if block ~ ~1 ~ minecraft:water run return 0',
        'scoreboard players set @s ip.bubble 0',
        'tag @s add ip.imp_jump',
        'particle minecraft:bubble_pop ~ ~ ~ 0.4 0.1 0.4 0.1 30 force @a[distance=..32]',
        'particle minecraft:splash ~ ~ ~ 0.4 0.1 0.4 0.1 30 force @a[distance=..32]',
    ] + V.vel_ring('minecraft:end_rod', 10, 0.14, r=0.3) + [
        f'particle {V.dct(0xFFFFFF, 0x8FD0FF, 1.2)} ~ ~ ~ 0.4 0.05 0.4 0 10 force @a[distance=..32]',
    ])
    # Riptide Feather: hold right click for a moment to launch, uses one feather
    dp.adv('gear/riptide_use', {
        'criteria': {'c': {'trigger': 'minecraft:using_item', 'conditions': {
            'item': {'predicates': {'minecraft:custom_data': {'ip': {'id': 'riptide_feather'}}}}}}},
        'rewards': {'function': 'ip:gear/riptide_hold'}})
    dp.fn('gear/riptide_hold', [
        'advancement revoke @s only ip:gear/riptide_use',
        'tag @s add ip.rip_hold',
        'scoreboard players add @s ip.riph 1',
        'execute if score @s ip.riph matches 1 run playsound minecraft:item.trident.riptide_1 player @s ~ ~ ~ 0.4 1.5',
        'particle minecraft:bubble ~ ~1 ~ 0.3 0.4 0.3 0.05 3 force @a[distance=..32]',
        'execute if score @s ip.riph matches 10.. unless score @s ip.ripcd matches 1.. run function ip:gear/riptide_go',
    ])
    # Runs from an advancement reward, i.e. during the player's own tick, AFTER this tick's enchantment
    # tick effects. The impulse tag is set on the next function tick (riptide_tick) so the enchantment
    # sees it during that tick's player update.
    dp.fn('gear/riptide_go', [
        'tag @s add ip.rip_go',
        'tag @s add ip.rip_take',
        'scoreboard players set @s ip.ripcd 30',
        'scoreboard players set @s ip.riph 0',
        'particle minecraft:splash ~ ~1 ~ 0.4 0.6 0.4 0.2 60 force @a[distance=..32]',
        'particle minecraft:bubble_column_up ~ ~0.5 ~ 0.4 0.4 0.4 0.2 30 force @a[distance=..32]',
        'function ip:vfx/shock/brine',
        'execute positioned ~ ~0.8 ~ run function ip:vfx/big/brine',
    ])
    # called from the player tick (before the impulse fires this tick, the feather is still there;
    # the feather is used up one tick later)
    dp.fn('gear/riptide_tick', [
        'execute if entity @s[tag=ip.rip_go] run tag @s add ip.imp_launch',
        'tag @s remove ip.rip_go',
        'execute if entity @s[tag=ip.rip_take2] run function ip:gear/riptide_take',
        'tag @s remove ip.rip_take2',
        'execute if entity @s[tag=ip.rip_take] run tag @s add ip.rip_take2',
        'tag @s remove ip.rip_take',
        'execute unless entity @s[tag=ip.rip_hold] run scoreboard players set @s ip.riph 0',
        'tag @s remove ip.rip_hold',
    ])
    dp.fn('gear/riptide_take', [
        f'execute if items entity @s weapon.mainhand {sel("riptide_feather")} run return run item modify entity @s weapon.mainhand ip:take_one',
        f'execute if items entity @s weapon.offhand {sel("riptide_feather")} run item modify entity @s weapon.offhand ip:take_one',
    ])
    dp.modifier('take_one', {'type': 'minecraft:set_count', 'count': -1, 'add': True})


# ====================================================================== Kraken Ink and Drenched
def kraken(dp):
    dp.fn('gear/kraken_check', [
        'tag @s add ip.aecseen',
        'execute store result score #c ip.t run data get entity @s potion_contents.custom_color',
        'execute if score #c ip.t matches 1315880 run tag @s add ip.kraken',
    ])
    dp.fn('gear/kraken_tick', [
        'particle minecraft:squid_ink ~ ~0.3 ~ 1.5 0.2 1.5 0.01 6 force @a[distance=..32]',
        'execute as @e[type=#ip:mob,distance=..3.5] run function ip:gear/drench',
    ])
    dp.fn('gear/drench', [
        'execute unless score @s ip.drench matches 1.. run attribute @s minecraft:armor modifier add ip:drenched -4 add_value',
        'scoreboard players set @s ip.drench 120',
        'tag @s add ip.drenched',
    ])
    dp.fn('gear/drench_tick', [
        'scoreboard players remove @s ip.drench 5',
        'particle minecraft:falling_water ~ ~1.2 ~ 0.3 0.4 0.3 0 2 force @a[distance=..24]',
        'execute if score @s ip.drench matches ..0 run function ip:gear/drench_end',
    ])
    dp.fn('gear/drench_end', [
        'attribute @s minecraft:armor modifier remove ip:drenched',
        'tag @s remove ip.drenched',
        'scoreboard players reset @s ip.drench',
    ])
    dp.tag('entity_type', 'drenchable', [f'minecraft:{m}' for m in [
        'zombie', 'husk', 'drowned', 'zombie_villager', 'skeleton', 'stray', 'bogged', 'wither_skeleton',
        'spider', 'cave_spider', 'creeper', 'witch', 'guardian', 'elder_guardian', 'pufferfish', 'slime',
        'magma_cube', 'enderman', 'endermite', 'silverfish', 'pillager', 'vindicator', 'evoker', 'ravager',
        'vex', 'blaze', 'ghast', 'piglin', 'piglin_brute', 'zombified_piglin', 'hoglin', 'zoglin', 'phantom',
        'breeze', 'creaking', 'shulker', 'warden', 'wither',
        # v0.6.1: the rest of the hostile mobs in 26.3
        'giant', 'illusioner', 'parched', 'zombie_horse', 'zombie_nautilus', 'camel_husk', 'ender_dragon']])
    # v0.6.1: fishing weapons hit every mob they touch (homing and chains still pick hostiles first:
    # those use ip:drenchable). Players, villagers, traders, golems, allays and happy ghasts are spared.
    dp.tag('entity_type', 'mob', ['#ip:drenchable'] + [f'minecraft:{m}' for m in [
        'armadillo', 'axolotl', 'bat', 'bee', 'camel', 'cat', 'chicken', 'cod', 'cow', 'dolphin', 'donkey',
        'fox', 'frog', 'glow_squid', 'goat', 'horse', 'llama', 'mooshroom', 'mule', 'nautilus', 'ocelot', 'panda',
        'parrot', 'pig', 'polar_bear', 'rabbit', 'salmon', 'sheep', 'skeleton_horse', 'sniffer', 'squid', 'strider',
        'tadpole', 'trader_llama', 'tropical_fish', 'turtle', 'wolf']])


# ====================================================================== Conches (server-wide)
CONCHES = {
    'calm': (1, 'Calm Conch', 'Calm Seas', 'yellow', '+20% Tide Gain for everyone',
             ['weather clear 300s']),
    'moon': (2, 'Moon Conch', 'Moonrise', 'light_purple', '+5% Sea Creature Chance, rare creatures twice as often',
             ['time set midnight']),
    'storm': (3, 'Storm Conch', 'Tempest Call', 'blue', 'the Tide fills twice as fast for everyone',
              ['weather thunder 300s']),
}


CONCH_PAL = {'calm': 'shore', 'moon': 'chord', 'storm': 'tempest'}


def conches(dp):
    dp.fn('setup/conch_bar', ['bossbar add ip:conch ""', 'bossbar set ip:conch max 300', 'bossbar set ip:conch style notched_10'])
    used = []
    for cid, (n, name, effect, color, desc, cmds) in CONCHES.items():
        used.append(f'execute if items entity @s weapon.mainhand {sel_kv("conch", cid)} run return run function ip:conch/try_{cid}')
    for cid in CONCHES:
        used.append(f'execute if items entity @s weapon.offhand {sel_kv("conch", cid)} run return run function ip:conch/try_{cid}')
    used = [f'execute if items entity @s weapon.mainhand {sel_kv("horn", "siren")} run return run function ip:gear/siren_horn',
            f'execute if items entity @s weapon.offhand {sel_kv("horn", "siren")} run return run function ip:gear/siren_horn'] + used
    dp.fn('conch/used', ['scoreboard players set @s ip.hornu 0'] + used)
    # Siren's Horn: pulls mobs within 8 blocks toward a point in front of you and stuns them for 2s
    dp.fn('gear/siren_horn', [
        'execute if score @s ip.shcd matches 1.. run return run playsound minecraft:block.note_block.bass player @s ~ ~ ~ 0.6 0.6',
        'scoreboard players set @s ip.shcd 400',
        'tag @s add ip.atk',
        'execute positioned ^ ^ ^3 as @e[type=#ip:drenchable,distance=..9,tag=!ip.boss] run function ip:gear/siren_horn_mob',
        'execute positioned ^ ^ ^3 as @e[tag=ip.boss,distance=..9] run effect give @s minecraft:slowness 2 2',
        'tag @s remove ip.atk',
        'particle minecraft:note ^ ^1.5 ^3 2.5 1 2.5 1 30 force @a[distance=..48]',
        'particle minecraft:enchant ^ ^1 ^3 2 1 2 1 60 force @a[distance=..48]',
        'execute positioned ^ ^ ^3 run function ip:vfx/shock/chord',
        'execute positioned ^ ^1.2 ^3 run function ip:vfx/big/chord',
    ])
    # runs as a mob, positioned 3 blocks in front of the player
    dp.fn('gear/siren_horn_mob', [
        'summon minecraft:marker ~ ~ ~ {Tags:["ip.fx","ip.horn_pt"]}',
        'execute store result score #x ip.t run data get entity @s Pos[0] 100',
        'execute store result score #z ip.t run data get entity @s Pos[2] 100',
        'execute as @e[type=minecraft:marker,tag=ip.horn_pt,limit=1,sort=nearest] store result score #px ip.t run data get entity @s Pos[0] 100',
        'execute as @e[type=minecraft:marker,tag=ip.horn_pt,limit=1,sort=nearest] store result score #pz ip.t run data get entity @s Pos[2] 100',
        'kill @e[type=minecraft:marker,tag=ip.horn_pt]',
        'scoreboard players operation #px ip.t -= #x ip.t',
        'scoreboard players operation #pz ip.t -= #z ip.t',
        'execute store result entity @s Motion[0] double 0.0011 run scoreboard players get #px ip.t',
        'execute store result entity @s Motion[2] double 0.0011 run scoreboard players get #pz ip.t',
        'data modify entity @s Motion[1] set value 0.2d',
        'effect give @s minecraft:slowness 2 6',
        'effect give @s minecraft:weakness 2 2',
        'particle minecraft:note ~ ~2 ~ 0.2 0.2 0.2 1 3 force @a[distance=..32]',
    ])
    # The 10 minute cooldown is tracked on the scoreboard too: a goat horn only applies its
    # use_cooldown component when the horn is held for the full use time.
    for cid, (n, name, effect, color, desc, cmds) in CONCHES.items():
        dp.fn(f'conch/try_{cid}', [
            f'execute if score @s ip.cc_{cid} matches 1.. run return run function ip:conch/wait_{cid}',
            f'scoreboard players set @s ip.cc_{cid} 600',
            f'function ip:conch/blow_{cid}',
        ])
        dp.fn(f'conch/wait_{cid}', [
            f'title @s actionbar {js([t(name, "aqua"), t(" is still recharging: ", "gray"), {"score": {"name": "@s", "objective": f"ip.cc_{cid}"}, "color": "yellow"}, t("s", "yellow")])}',
            'playsound minecraft:block.note_block.bass player @s ~ ~ ~ 0.6 0.6',
        ])
    for cid, (n, name, effect, color, desc, cmds) in CONCHES.items():
        dp.fn(f'conch/blow_{cid}', [
            f'scoreboard players set #conch ip.var {n}',
            'scoreboard players set #conch_t ip.var 300',
        ] + cmds + [
            f'bossbar set ip:conch name {js([t(effect, color, bold=True), t("  •  ", "dark_gray"), t(desc, "gray")])}',
            f'bossbar set ip:conch color {"purple" if color == "light_purple" else color}',
            'bossbar set ip:conch value 300',
            'bossbar set ip:conch players @a',
            'bossbar set ip:conch visible true',
            f'tellraw @a {js([t("\U0001F41A ", "aqua"), {"selector": "@s", "color": "yellow"}, t(" blew the ", "gray"), t(name, "aqua"), t("! ", "gray"), t(effect, color, bold=True), t(" for 5 minutes: " + desc + ".", "gray")])}',
            'execute as @a at @s run playsound minecraft:block.conduit.ambient.short master @s ~ ~ ~ 1 0.7',
            f'function ip:vfx/shock/{CONCH_PAL.get(cid, "brine")}',
            f'function ip:vfx/helix/{CONCH_PAL.get(cid, "brine")}',
            f'execute positioned ~ ~1.2 ~ run function ip:vfx/big/{CONCH_PAL.get(cid, "brine")}',
        ])
    dp.fn('conch/tick_slow', [
        'execute if score #conch_t ip.var matches ..0 run return 0',
        'scoreboard players remove #conch_t ip.var 1',
        'execute store result bossbar ip:conch value run scoreboard players get #conch_t ip.var',
        'bossbar set ip:conch players @a',
        'execute if score #conch_t ip.var matches ..0 run function ip:conch/end',
    ])
    dp.fn('conch/end', [
        'scoreboard players set #conch ip.var 0',
        'bossbar set ip:conch visible false',
        f'tellraw @a {js([t("\U0001F41A ", "aqua"), t("The sea grows quiet again.", "gray")])}',
    ])


# ====================================================================== deaths
def deaths(dp):
    dp.fn('player/died', [
        'scoreboard players set @s ip.deaths 0',
        'scoreboard players set @s ip.vitap -1',
        'scoreboard players set @s ip.sunap -1',
        'scoreboard players set @s ip.coilap -1',
        'scoreboard players set @s ip.curap -1',
        'scoreboard players set @s ip.ssap -1',
        # drop set bonuses properly (removes their attribute modifiers too); stats/calc re-adds them
        'execute if entity @s[tag=ip.set_shoreline] run function ip:stats/set_shoreline_off',
        'execute if entity @s[tag=ip.set_reef] run function ip:stats/set_reef_off',
        'execute if entity @s[tag=ip.set_abyssal] run function ip:stats/set_abyssal_off',
        'execute if entity @s[tag=ip.set_tempest] run function ip:stats/set_tempest_off',
        'execute if entity @s[tag=ip.set_mythbound] run function ip:stats/set_mythbound_off',
        'execute if entity @s[tag=ip.set_poseidon] run function ip:stats/set_poseidon_off',
        # v0.8: died in the Mythic Sea (nothing dropped: keep_inventory is on there); sent home after the respawn
    ] + (['execute if entity @s[tag=ip.inmyth] run function ip:mythic/died'] if MYTHIC_SEA else []) + [
        # dying mid-Struggle ends it
        'execute if score @s ip.sg matches 1.. run function ip:struggle/cancel',
        'function ip:eq/recalc',
    ])


# ====================================================================== v0.8 equipment set bonuses
def eqsets(dp):
    dp.fn('stats/eqsets', [
        *[f'tag @s remove ip.eqs{n}' for n in range(1, 6)],
        *[f'execute if score @s ip.e_s{n} matches 4.. run tag @s add ip.eqs{n}' for n in range(1, 6)],
        'execute if score @s ip.tpcd matches 1.. run scoreboard players remove @s ip.tpcd 1',
        # Reefguard: +10% Sea Ward in water
        'execute if entity @s[tag=ip.eqs2] if predicate ip:in_water run scoreboard players add @s ip.sw 10',
        # Sovereign: above half health +20% Sea Slayer, below +20% Sea Ward
        'execute if entity @s[tag=ip.eqs5] run function ip:stats/eqs_sovereign',
    ])
    dp.fn('stats/eqs_sovereign', [
        'execute store result score #h ip.t run data get entity @s Health 20',
        'execute store result score #m ip.t run attribute @s minecraft:max_health get 10',
        'execute if score #h ip.t > #m ip.t run return run scoreboard players add @s ip.ss 20',
        'scoreboard players add @s ip.sw 20',
    ])
    # hurt by anything: Tidepool cleanse, Reefguard thorns
    dp.adv('gear/eqs_hurt', {'criteria': {'h': {'trigger': 'minecraft:entity_hurt_player'}},
                             'rewards': {'function': 'ip:gear/eqs_hurt'}})
    dp.fn('gear/eqs_hurt', [
        'advancement revoke @s only ip:gear/eqs_hurt',
        'execute if entity @s[tag=ip.eqs1] unless score @s ip.tpcd matches 1.. run function ip:gear/eqs_tidepool',
        'execute if entity @s[tag=ip.eqs2] run tag @s add ip.atk',
        'execute if entity @s[tag=ip.eqs2] on attacker if entity @s[tag=ip.sea] run function ip:gear/eqs_thorns',
        'tag @s remove ip.atk',
    ])
    dp.fn('gear/eqs_tidepool', [
        'scoreboard players set @s ip.tpcd 10',
        *[f'effect clear @s minecraft:{e}' for e in ('poison', 'wither', 'slowness', 'weakness', 'mining_fatigue',
                                                     'blindness', 'darkness', 'nausea', 'hunger')],
        'effect give @s minecraft:absorption 4 1 true',
        'particle minecraft:splash ~ ~1 ~ 0.4 0.6 0.4 0.1 25 normal @a[distance=..32]',
        'playsound minecraft:entity.player.splash player @a ~ ~ ~ 0.7 1.4',
    ])
    dp.fn('gear/eqs_thorns', [
        'damage @s 4 minecraft:thorns by @p[tag=ip.atk]',
        'particle minecraft:crit ~ ~1 ~ 0.3 0.4 0.3 0.2 8 normal @a[distance=..32]',
    ])
    # hitting something: Gloomtide ink every 5th hit, Stormwrack lightning
    dp.adv('gear/eqs_hit', {'criteria': {'h': {'trigger': 'minecraft:player_hurt_entity'}},
                            'rewards': {'function': 'ip:gear/eqs_hit'}})
    dp.fn('gear/eqs_hit', [
        'advancement revoke @s only ip:gear/eqs_hit',
        'execute if entity @s[tag=ip.eqs3] run scoreboard players add @s ip.gtn 1',
        'execute if entity @s[tag=ip.eqs3] if score @s ip.gtn matches 5.. run function ip:gear/eqs_gloom',
        'execute if entity @s[tag=ip.eqs4] if predicate ip:chance_fifth run function ip:gear/eqs_storm',
    ])
    dp.predicate('chance_fifth', {'type': 'minecraft:random_chance', 'chance': 0.2})
    dp.fn('gear/eqs_gloom', [
        'scoreboard players set @s ip.gtn 0',
        'execute as @n[tag=ip.sea,distance=..8,nbt={HurtTime:10s}] at @s run function ip:gear/eqs_gloom_at',
    ])
    dp.fn('gear/eqs_gloom_at', [
        'particle minecraft:squid_ink ~ ~1 ~ 1.2 0.6 1.2 0.02 30 normal @a[distance=..48]',
        'playsound minecraft:entity.glow_squid.squirt player @a ~ ~ ~ 0.9 0.6',
        'effect give @e[tag=ip.sea,distance=..4] minecraft:slowness 3 1',
        'effect give @e[tag=ip.sea,distance=..4] minecraft:weakness 3 0',
    ])
    dp.fn('gear/eqs_storm', [
        'tag @s add ip.atk',
        'execute as @n[tag=ip.sea,distance=..8,nbt={HurtTime:10s}] at @s run function ip:gear/eqs_storm_at',
        'tag @s remove ip.atk',
    ])
    dp.fn('gear/eqs_storm_at', [
        'function ip:vfx/bolt',
        'playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 0.8 1.4',
        'damage @s 8 minecraft:lightning_bolt by @p[tag=ip.atk]',
    ])
