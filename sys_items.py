"""Item loot tables, recipes, enchantments, instruments and tags."""
from core import NS, snbt, js, t
from items import ITEMS, INGREDIENT_IDS, EQUIPMENT_IDS, MISC_BASE

NO_LOOT = {'sea_book'}


def item_loot(dp):
    for iid, it in ITEMS.items():
        if iid in NO_LOOT:
            continue
        dp.loot(f'items/{iid}', {'pools': [{'rolls': 1, 'entries': [{
            'type': 'minecraft:item', 'name': it.base,
            'modifier': {'type': 'minecraft:set_components', 'components': it.components()}}]}]})


def stack(iid, count=1):
    it = ITEMS[iid]
    return {'id': it.base, 'count': count, 'components': it.components()}


def item_tables(dp):
    """Storage copies of item stacks: used to show equipment in the My Equipment menu."""
    table = {}
    for iid in EQUIPMENT_IDS:
        table[iid] = stack(iid)
    table['none'] = {'id': 'minecraft:gray_stained_glass_pane', 'count': 1,
                     'components': {'minecraft:item_name': t('Empty slot', 'gray')}}
    dp.fn('setup/item_tables', [f'data modify storage ip:data items set value {snbt(table)}'])


def ing(iid):
    return ITEMS[iid].base


def shaped(dp, name, pattern, key, result_id, count=1, category='equipment'):
    k = {}
    for ch, v in key.items():
        k[ch] = ing(v) if v in ITEMS else v
    res = result_id if isinstance(result_id, dict) else (stack(result_id, count) if result_id in ITEMS else result_id)
    dp.recipe(name, {'type': 'minecraft:crafting_shaped', 'category': category, 'pattern': pattern,
                     'key': k, 'result': res})


def recipes(dp, almanac_stack):
    # enchanted materials
    shaped(dp, 'ench_cod', ['CCC', 'CCC', 'CCC'], {'C': 'minecraft:cod'}, 'ench_cod', category='misc')
    shaped(dp, 'ench_salmon', ['CCC', 'CCC', 'CCC'], {'C': 'minecraft:salmon'}, 'ench_salmon', category='misc')
    shaped(dp, 'ench_prismarine', ['SSS', 'SCS', 'SSS'],
           {'S': 'minecraft:prismarine_shard', 'C': 'minecraft:prismarine_crystals'}, 'ench_prismarine', category='misc')
    shaped(dp, 'ench_ink', ['III', 'III', 'III'], {'I': 'minecraft:ink_sac'}, 'ench_ink', category='misc')
    # rods
    shaped(dp, 'driftwood_rod', ['  E', ' ES', 'E S'], {'E': 'ench_cod', 'S': 'minecraft:string'}, 'driftwood_rod')
    shaped(dp, 'coral_rod', ['  E', ' EH', 'E S'], {'E': 'ench_salmon', 'S': 'minecraft:string', 'H': 'brine_hook'}, 'coral_rod')
    # rod weapons
    shaped(dp, 'kelp_whip', ['  K', ' EK', 'E K'], {'E': 'ench_cod', 'K': 'tangled_kelp'}, 'kelp_whip')
    shaped(dp, 'brine_cannon', [' E ', 'HEH', ' K '], {'E': 'ench_cod', 'K': 'tangled_kelp', 'H': 'brine_hook'}, 'brine_cannon')
    shaped(dp, 'bubble_wand', ['  P', ' H ', 'S  '], {'P': 'ench_prismarine', 'H': 'brine_hook', 'S': 'ench_salmon'}, 'bubble_wand')
    shaped(dp, 'driftwood_trident', ['EEE', ' K ', ' K '], {'E': 'ench_cod', 'K': 'tangled_kelp'}, 'driftwood_trident')
    # a plain vanilla Trident: 3 diamonds and 4 iron
    shaped(dp, 'trident', ['DDD', 'III', ' I '], {'D': 'minecraft:diamond', 'I': 'minecraft:iron_ingot'},
           {'id': 'minecraft:trident', 'count': 1})
    shaped(dp, 'coral_polespear', ['  C', 'RSR', 'S  '], {'S': 'ench_salmon', 'R': 'reef_scale', 'C': 'coral_heart'}, 'coral_polespear')
    # shoreline armor
    E = {'E': 'ench_cod'}
    shaped(dp, 'shoreline_helmet', ['EEE', 'E E'], E, 'shoreline_helmet')
    shaped(dp, 'shoreline_chestplate', ['E E', 'EEE', 'EEE'], E, 'shoreline_chestplate')
    shaped(dp, 'shoreline_leggings', ['EEE', 'E E', 'E E'], E, 'shoreline_leggings')
    shaped(dp, 'shoreline_boots', ['E E', 'E E'], E, 'shoreline_boots')
    # reef armor (each piece needs one Living Coral Heart)
    R = {'S': 'ench_salmon', 'C': 'coral_heart', 'R': 'reef_scale'}
    shaped(dp, 'reef_helmet', ['SCS', 'R R'], R, 'reef_helmet')
    shaped(dp, 'reef_chestplate', ['S S', 'RCR', 'SSS'], R, 'reef_chestplate')
    shaped(dp, 'reef_leggings', ['SCS', 'R R', 'S S'], R, 'reef_leggings')
    shaped(dp, 'reef_boots', ['R R', 'SCS'], R, 'reef_boots')
    # equipment
    shaped(dp, 'shell_necklace', [' S ', 'S S', ' N '], {'S': 'minecraft:string', 'N': 'minecraft:nautilus_shell'}, 'shell_necklace')
    shaped(dp, 'kelp_cloak', ['K K', 'KEK', 'KKK'], {'K': 'tangled_kelp', 'E': 'ench_cod'}, 'kelp_cloak')
    shaped(dp, 'tide_tonic', [' K ', 'KCK', ' B '], {'K': 'tangled_kelp', 'C': 'ench_cod', 'B': 'minecraft:glass_bottle'}, 'tide_tonic', count=2, category='misc')
    shaped(dp, 'rope_belt', ['SSS', 'SES'], {'S': 'minecraft:string', 'E': 'ench_cod'}, 'rope_belt')
    shaped(dp, 'coral_bracelet', [' C ', 'CEC', ' C '], {'C': '#ip:live_coral', 'E': 'ench_cod'}, 'coral_bracelet')
    shaped(dp, 'angler_pendant', [' S ', 'SPS', ' R '], {'S': 'minecraft:string', 'P': 'ench_prismarine', 'R': 'reef_scale'}, 'angler_pendant')
    shaped(dp, 'reef_cloak', ['R R', 'RSR', 'RRR'], {'R': 'reef_scale', 'S': 'ench_salmon'}, 'reef_cloak')
    shaped(dp, 'anchor_belt', ['III', 'RSR'], {'I': 'minecraft:iron_ingot', 'R': 'reef_scale', 'S': 'ench_salmon'}, 'anchor_belt')
    shaped(dp, 'ink_bracelet', [' I ', 'RPR', ' I '], {'I': 'ench_ink', 'R': 'reef_scale', 'P': 'ench_prismarine'}, 'ink_bracelet')
    # conches
    shaped(dp, 'calm_conch', [' E ', 'ENE', ' E '], {'E': 'ench_cod', 'N': 'minecraft:nautilus_shell'}, 'calm_conch')
    shaped(dp, 'moon_conch', [' I ', 'INI', ' I '], {'I': 'ench_ink', 'N': 'minecraft:nautilus_shell'}, 'moon_conch')
    shaped(dp, 'storm_conch', [' H ', 'RNR', ' H '], {'H': 'brine_hook', 'R': 'reef_scale', 'N': 'minecraft:nautilus_shell'}, 'storm_conch')
    # ---- Abyss
    shaped(dp, 'abyssal_rod', ['  P', ' PH', 'P S'], {'P': 'ench_prismarine', 'S': 'minecraft:string', 'H': 'coral_heart'}, 'abyssal_rod')
    A = {'P': 'ench_prismarine', 'S': 'siren_scale'}
    shaped(dp, 'abyssal_helmet', ['SPS', 'P P'], A, 'abyssal_helmet')
    shaped(dp, 'abyssal_chestplate', ['P P', 'SPS', 'PSP'], A, 'abyssal_chestplate')
    shaped(dp, 'abyssal_leggings', ['PSP', 'S S', 'P P'], A, 'abyssal_leggings')
    shaped(dp, 'abyssal_boots', ['S S', 'P P'], A, 'abyssal_boots')
    shaped(dp, 'anchor_mace', ['GIG', ' V ', ' S '], {'G': 'glow_gland', 'I': 'minecraft:iron_block', 'V': 'siren_voice', 'S': 'ench_ink'}, 'anchor_mace')
    shaped(dp, 'siren_chord', ['  P', ' VS', 'P S'], {'P': 'ench_prismarine', 'V': 'siren_voice', 'S': 'siren_scale'}, 'siren_chord')
    shaped(dp, 'siren_horn', [' V ', 'PNP'], {'V': 'siren_voice', 'P': 'ench_prismarine', 'N': 'minecraft:nautilus_shell'}, 'siren_horn')
    shaped(dp, 'siren_pendant', [' T ', 'TST', ' P '], {'T': 'minecraft:string', 'S': 'siren_scale', 'P': 'ench_prismarine'}, 'siren_pendant')
    shaped(dp, 'abyssal_cloak', ['P P', 'SIS', 'PSP'], {'P': 'ench_prismarine', 'S': 'siren_scale', 'I': 'ench_ink'}, 'abyssal_cloak')
    # ---- Tempest (the rod is gated by the Siren Queen, the rest by Tempest creatures and the Leviathan)
    shaped(dp, 'stormcaller_rod', ['  P', ' VS', 'P T'], {'P': 'ench_prismarine', 'V': 'siren_voice', 'S': 'siren_scale',
                                                         'T': 'minecraft:string'}, 'stormcaller_rod')
    T = {'L': 'leviathan_scale', 'C': 'storm_core'}
    shaped(dp, 'tempest_helmet', ['LCL', 'L L'], T, 'tempest_helmet')
    shaped(dp, 'tempest_chestplate', ['L L', 'LCL', 'LLL'], T, 'tempest_chestplate')
    shaped(dp, 'tempest_leggings', ['LCL', 'L L', 'L L'], T, 'tempest_leggings')
    shaped(dp, 'tempest_boots', ['L L', 'C C'], T, 'tempest_boots')
    shaped(dp, 'stormlash', ['  C', ' PC', 'P S'], {'C': 'storm_core', 'P': 'ench_prismarine', 'S': 'siren_scale'}, 'stormlash')
    shaped(dp, 'leviathan_pendant', [' C ', 'CLC', ' V '], {'C': 'storm_core', 'L': 'leviathan_scale', 'V': 'siren_voice'}, 'leviathan_pendant')
    shaped(dp, 'storm_belt', ['CCC', 'LIL'], {'C': 'storm_core', 'L': 'leviathan_scale', 'I': 'minecraft:iron_ingot'}, 'storm_belt')
    shaped(dp, 'mossback_belt', ['KSK', 'CSC'], {'K': 'tangled_kelp', 'S': 'mossback_shell', 'C': 'ench_cod'}, 'mossback_belt')
    shaped(dp, 'venom_necklace', ['SRS', 'R R', ' V '], {'S': 'minecraft:string', 'R': 'reef_scale', 'V': 'venom_spine'}, 'venom_necklace')
    shaped(dp, 'gloom_cloak', ['P P', 'LIL', 'PSP'], {'P': 'ench_prismarine', 'L': 'gloom_lure', 'I': 'ench_ink', 'S': 'siren_scale'}, 'gloom_cloak')
    shaped(dp, 'manta_bracelet', ['CWC', 'CMC'], {'C': 'storm_core', 'W': 'manta_wing', 'M': 'minecraft:phantom_membrane'}, 'manta_bracelet')
    shaped(dp, 'undertow', [' F ', ' C ', ' V '], {'F': 'leviathan_fang', 'C': 'storm_core', 'V': 'siren_voice'}, 'undertow')
    shaped(dp, 'squall_trident', ['SCS', ' L ', ' L '], {'S': 'trident_shard', 'C': 'storm_core', 'L': 'leviathan_scale'}, 'squall_trident')
    # ---- Poseidon: the offering is made from Leviathan drops; his gear from his own Crest and Tidal Essence
    shaped(dp, 'trident_offering', [' S ', 'LTL', ' L '], {'S': 'trident_shard', 'L': 'leviathan_scale', 'T': 'minecraft:trident'}, 'trident_offering')
    shaped(dp, 'poseidon_rod', ['  E', ' EC', 'E S'], {'E': 'tidal_essence', 'C': 'poseidon_crest', 'S': 'minecraft:string'}, 'poseidon_rod')
    # v0.8: Poseidon's Rod rewound with his own tide
    if 'mythcaller_rod' in ITEMS:
        shaped(dp, 'mythcaller_rod', ['E E', 'PRP', 'PCP'], {'E': 'tidal_essence', 'P': 'ench_prismarine', 'R': 'poseidon_rod',
                                                         'C': 'poseidon_crest'}, 'mythcaller_rod')
    PZ = {'E': 'tidal_essence', 'C': 'poseidon_crest'}
    shaped(dp, 'poseidon_helmet', ['ECE', 'E E'], PZ, 'poseidon_helmet')
    shaped(dp, 'poseidon_chestplate', ['E E', 'ECE', 'EEE'], PZ, 'poseidon_chestplate')
    shaped(dp, 'poseidon_leggings', ['ECE', 'E E', 'E E'], PZ, 'poseidon_leggings')
    shaped(dp, 'poseidon_boots', ['E E', 'C C'], PZ, 'poseidon_boots')
    shaped(dp, 'twin_tides', ['A A', 'ECE'], {'A': 'anchor_mace', 'E': 'tidal_essence', 'C': 'poseidon_crest'}, 'twin_tides')
    shaped(dp, 'poseidon_trident', [' C ', 'ETE', ' E '], {'C': 'poseidon_crest', 'E': 'tidal_essence', 'T': 'minecraft:trident'}, 'poseidon_trident')
    # almanac
    dp.recipe('almanac', {'type': 'minecraft:crafting_shapeless', 'category': 'misc',
                          'ingredients': ['minecraft:book', 'minecraft:cod'], 'result': almanac_stack})


def tags(dp):
    dp.tag('item', 'live_coral', ['minecraft:tube_coral', 'minecraft:brain_coral', 'minecraft:bubble_coral',
                                  'minecraft:fire_coral', 'minecraft:horn_coral', 'minecraft:tube_coral_fan',
                                  'minecraft:brain_coral_fan', 'minecraft:bubble_coral_fan', 'minecraft:fire_coral_fan',
                                  'minecraft:horn_coral_fan'])
    dp.tag('item', 'enchantable/sea_weapon', ['#minecraft:enchantable/weapon', 'minecraft:trident',
                                              'minecraft:carrot_on_a_stick'])
    dp.tag('item', 'pickaxes_ok', ['#minecraft:pickaxes'])
    dp.tag('item', 'blades_ok', ['#minecraft:swords', '#minecraft:axes'])
    # built-in enchantments are tagged as curses so a grindstone cannot strip them
    dp.json('data/minecraft/tags/enchantment/curse.json', {'replace': False, 'values': [
        f'{NS}:quick_bite', f'{NS}:coral_spikes', f'{NS}:tidewalking', f'{NS}:fin_dash',
        f'{NS}:bubble_jump', f'{NS}:riptide_burst', f'{NS}:coral_venom', f'{NS}:ink_mark']})


def lin(base, per=None):
    return {'type': 'minecraft:linear', 'base': base, 'per_level_above_first': base if per is None else per}


def has_tag(entity, tag):
    return {'type': 'minecraft:entity_properties', 'entity': entity,
            'predicate': {'minecraft:entity_tags': {'any_of': [tag]}}}


def enchantments(dp):
    def ench(name, desc, items, max_level, slots, effects=None, weight=2, anvil=2, cost=(10, 8), exclusive=None):
        d = {'description': desc, 'supported_items': items, 'weight': weight, 'max_level': max_level,
             'min_cost': {'base': cost[0], 'per_level_above_first': cost[1]},
             'max_cost': {'base': cost[0] + 50, 'per_level_above_first': cost[1]},
             'anvil_cost': anvil, 'slots': slots}
        if effects:
            d['effects'] = effects
        if exclusive:
            d['exclusive_set'] = exclusive
        dp.json(f'data/{NS}/enchantment/{name}.json', d)

    fishing = '#minecraft:enchantable/fishing'
    ench('anglers_call', {'text': "Angler's Call"}, fishing, 5, ['mainhand'])
    ench('deep_pull', {'text': 'Deep Pull'}, fishing, 3, ['mainhand'])
    ench('sunken_riches', {'text': 'Sunken Riches'}, fishing, 3, ['mainhand'])
    ench('tidebreaker', {'text': 'Tidebreaker'}, f'#{NS}:enchantable/sea_weapon', 5, ['mainhand'], {
        'minecraft:damage': [{'effect': {'type': 'minecraft:add', 'value': lin(1.5)},
                              'requirements': has_tag('this', 'ip.sea')}]})
    ench('brine_skin', {'text': 'Brine Skin'}, '#minecraft:enchantable/armor', 4, ['armor'], {
        'minecraft:damage_protection': [{'effect': {'type': 'minecraft:add', 'value': lin(1.0)},
                                         'requirements': has_tag('attacker', 'ip.sea')}]})
    ench('current', {'text': 'Current'}, '#minecraft:enchantable/foot_armor', 3, ['feet'], {
        'minecraft:attributes': [{'attribute': 'minecraft:water_movement_efficiency', 'id': f'{NS}:enchantment.current',
                                  'amount': lin(0.12), 'operation': 'add_value'}]})
    # ---- v0.6: found only in Sea Chests and Tidal Caches (never on the enchanting table)
    ench('treasure_sense', {'text': 'Treasure Sense'}, '#minecraft:enchantable/head_armor', 3, ['head'], weight=1)
    ench('chest_magnet', {'text': 'Chest Magnet'}, '#minecraft:enchantable/chest_armor', 2, ['chest'], weight=1)
    ench('bountiful', {'text': 'Bountiful'}, f'#{NS}:enchantable/sea_weapon', 2, ['mainhand'], weight=1)
    ench('seastride', {'text': 'Seastride'}, '#minecraft:enchantable/leg_armor', 2, ['legs'], {
        'minecraft:attributes': [
            {'attribute': 'minecraft:water_movement_efficiency', 'id': f'{NS}:enchantment.seastride',
             'amount': lin(0.15), 'operation': 'add_value'},
            {'attribute': 'minecraft:oxygen_bonus', 'id': f'{NS}:enchantment.seastride_air',
             'amount': lin(1.0), 'operation': 'add_value'}]}, weight=1)
    # ---- built-in (curse-tagged so the grindstone keeps them; colored so they do not look like curses)
    ench('quick_bite', {'text': 'Quick Bite', 'color': 'aqua'}, fishing, 2, ['mainhand'], {
        'minecraft:fishing_time_reduction': [{'effect': {'type': 'minecraft:add', 'value': lin(3.0, 2.0)}}]},
        weight=1)
    ench('coral_spikes', {'text': 'Coral Spikes', 'color': 'light_purple'}, '#minecraft:enchantable/armor', 1, ['armor'], {
        'minecraft:post_attack': [{
            'enchanted': 'victim', 'affected': 'attacker',
            'requirements': {'type': 'minecraft:random_chance', 'chance': 0.15},
            'effect': {'type': 'minecraft:all_of', 'effects': [
                {'type': 'minecraft:damage_entity', 'damage_type': 'minecraft:thorns', 'min_damage': 1.0, 'max_damage': 3.0},
                {'type': 'minecraft:spawn_particles', 'particle': {'type': 'minecraft:dust', 'color': [1.0, 0.4, 0.6], 'scale': 1.0},
                 'horizontal_position': {'type': 'in_bounding_box'}, 'vertical_position': {'type': 'in_bounding_box'},
                 'horizontal_velocity': {'base': 0.0}, 'vertical_velocity': {'base': 0.1}}]}}]},
        weight=1)
    ench('coral_venom', {'text': 'Coral Venom', 'color': 'light_purple'}, 'minecraft:carrot_on_a_stick', 1, ['mainhand'], {
        'minecraft:post_attack': [{
            'enchanted': 'attacker', 'affected': 'victim',
            'effect': {'type': 'minecraft:apply_mob_effect', 'to_apply': 'minecraft:poison',
                       'min_duration': 3.0, 'max_duration': 3.0, 'min_amplifier': 0.0, 'max_amplifier': 0.0}}]},
        weight=1)
    ench('ink_mark', {'text': 'Ink Mark', 'color': 'dark_purple'}, 'minecraft:carrot_on_a_stick', 1, ['mainhand'], {
        'minecraft:post_attack': [{
            'enchanted': 'attacker', 'affected': 'victim',
            'effect': {'type': 'minecraft:apply_mob_effect', 'to_apply': 'minecraft:glowing',
                       'min_duration': 6.0, 'max_duration': 6.0, 'min_amplifier': 0.0, 'max_amplifier': 0.0}}]},
        weight=1)
    sneaking_on_ground = {'type': 'minecraft:all_of', 'terms': [
        {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:flags': {'is_on_ground': True, 'is_sneaking': True}}},
        {'type': 'minecraft:inverted', 'term': {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': {'minecraft:vehicle': {}}}}]}
    ench('tidewalking', {'text': 'Tidewalking', 'color': 'aqua'}, '#minecraft:enchantable/foot_armor', 1, ['feet'], {
        'minecraft:location_changed': [{
            'requirements': sneaking_on_ground,
            'effect': {'type': 'minecraft:replace_disk',
                       'block_state': {'id': 'minecraft:frosted_ice', 'properties': {'age': '0'}},
                       'height': 1.0, 'offset': [0, -1, 0], 'radius': 2.0,
                       'predicate': {'type': 'minecraft:all_of', 'predicates': [
                           {'type': 'minecraft:matching_block_tag', 'offset': [0, 1, 0], 'tag': 'minecraft:air'},
                           {'type': 'minecraft:matching_blocks', 'blocks': 'minecraft:water'},
                           {'type': 'minecraft:matching_fluids', 'fluids': 'minecraft:water'},
                           {'type': 'minecraft:unobstructed'}]},
                       'trigger_game_event': 'minecraft:block_place'}}]}, weight=1)

    def impulse_ench(name, desc, slots, tag, direction, scale, magnitude, sound):
        ench(name, desc, MISC_BASE, 1, slots, {
            'minecraft:tick': [{
                'requirements': has_tag('this', tag),
                'effect': {'type': 'minecraft:all_of', 'effects': [
                    {'type': 'minecraft:apply_impulse', 'direction': direction, 'coordinate_scale': scale,
                     'magnitude': magnitude},
                    {'type': 'minecraft:play_sound', 'sound': sound, 'volume': 1.0, 'pitch': 1.0}]}}]}, weight=1)

    impulse_ench('fin_dash', {'text': 'Fin Dash', 'color': 'aqua'}, ['offhand'], 'ip.imp_dash',
                 [0.0, 0.0, 1.0], [1.0, 1.0, 1.0], 1.25, 'minecraft:entity.dolphin.swim')
    impulse_ench('bubble_jump', {'text': 'Bubble Jump', 'color': 'aqua'}, ['offhand'], 'ip.imp_jump',
                 [0.0, 1.0, 0.0], [0.35, 1.0, 0.35], 0.95, 'minecraft:block.bubble_column.upwards_inside')
    impulse_ench('riptide_burst', {'text': 'Riptide Burst', 'color': 'aqua'}, ['hand'], 'ip.imp_launch',
                 [0.0, 0.0, 1.0], [1.0, 1.0, 1.0], 2.1, 'minecraft:item.trident.riptide_3')


def unplace(dp):
    """Boss drops on placeable bases: placing one takes it straight back."""
    from items import PLACEABLE_BASES
    for iid, base in PLACEABLE_BASES.items():
        dp.adv(f'gear/unplace_{iid}', {'criteria': {'p': {'trigger': 'minecraft:placed_block', 'conditions': {
            'location': {'type': 'minecraft:match_tool',
                         'predicate': {'predicates': {'minecraft:custom_data': {'ip': {'id': iid}}}}}}}},
            'rewards': {'function': f'ip:gear/unplace_{iid}'}})
        dp.fn(f'gear/unplace_{iid}', [
            f'advancement revoke @s only ip:gear/unplace_{iid}',
            f'execute unless entity @s[gamemode=creative] run loot give @s loot ip:items/{iid}',
            'scoreboard players set #steps ip.t 40',
            f'execute anchored eyes positioned ^ ^ ^ run function ip:gear/unplace_ray_{iid}',
            'playsound minecraft:entity.item.pickup player @s ~ ~ ~ 0.6 1.2',
        ])
        wet = base in ('minecraft:petrified_oak_slab', 'minecraft:barrier', 'minecraft:light')
        dp.fn(f'gear/unplace_ray_{iid}', [
            'scoreboard players remove #steps ip.t 1',
        ] + ([f'execute if block ~ ~ ~ {base}[waterlogged=true] run return run setblock ~ ~ ~ minecraft:water'] if wet else []) + [
            f'execute if block ~ ~ ~ {base} run return run setblock ~ ~ ~ minecraft:air',
            'execute if score #steps ip.t matches ..0 run return 0',
            f'execute positioned ^ ^ ^0.2 run function ip:gear/unplace_ray_{iid}',
        ])


def instruments(dp):
    for cid, name, sound in [('calm', 'Calm Seas', 'ip:conch.calm'), ('moon', 'Moonrise', 'ip:conch.moon'),
                             ('storm', 'Tempest Call', 'ip:conch.storm')]:
        dp.json(f'data/{NS}/instrument/{cid}_conch.json', {
            'sound_event': {'sound_id': sound, 'range': 160.0},
            'range': 160.0, 'use_duration': 3.0,
            'description': {'text': name, 'color': 'aqua'}})
    dp.json(f'data/{NS}/instrument/siren_horn.json', {
        'sound_event': {'sound_id': 'minecraft:entity.allay.ambient_with_item', 'range': 48.0},
        'range': 48.0, 'use_duration': 1.0,
        'description': {'text': 'Lullaby', 'color': 'light_purple'}})


def admin(dp):
    """Operator test helpers: /function ip:admin/..."""
    gear_kinds = ('FISHING ROD', 'ROD WEAPON', 'SWORD', 'TRIDENT', 'HELMET', 'CHESTPLATE', 'LEGGINGS', 'BOOTS', 'NECKLACE',
                  'CLOAK', 'BELT', 'BRACELET', 'CONCH', 'MOVEMENT', 'THROWABLE')
    mat_kinds = ('MATERIAL', 'BOSS DROP', 'FOOD', 'CONSUMABLE', 'UPGRADE', 'TROPHY', 'CALLING OF THE SEA', 'TREASURE', 'SUMMON', 'BOOSTER PEARL')
    # ~100 items don't fit in an inventory: fill a row of chests in front of you (27 per chest, one gap between)
    for name, kinds, dist in (('give_gear', gear_kinds, 3), ('give_materials', mat_kinds, 5)):
        ids = [i for i, it in ITEMS.items() if it.kind in kinds and i not in NO_LOOT]
        cmds = []
        for c in range(0, len(ids), 27):
            k = c // 27
            at = f'execute at @s rotated ~ 0 positioned ^{-2 * k} ^ ^{dist} align xyz run'
            cmds += [f'{at} setblock ~ ~ ~ minecraft:chest',
                     f'{at} data remove block ~ ~ ~ Items']
            cmds += [f'{at} loot insert ~ ~ ~ loot {NS}:items/{i}' for i in ids[c:c + 27]]
        n = (len(ids) + 26) // 27
        cmds.append(f'tellraw @s {js([t("[Item Progression] ", "dark_aqua"), t(f"{len(ids)} items placed in {n} chests in front of you.", "aqua")])}')
        dp.fn(f'admin/{name}', cmds)
    # builds a finished Altar of Poseidon (underwater) in front of you, for testing
    from sys_poseidon import ALTAR
    dp.fn('admin/build_altar', [
        'execute positioned ^ ^ ^5 align xyz run fill ~-3 ~-1 ~-3 ~3 ~4 ~3 minecraft:water',
        'execute positioned ^ ^ ^5 align xyz run fill ~-3 ~-2 ~-3 ~3 ~-2 ~3 minecraft:stone',
    ] + [f'execute positioned ^ ^ ^5 align xyz run setblock ~{dx} ~{dy + 1} ~{dz} {blk}' for dx, dy, dz, blk in ALTAR] + [
        'execute positioned ^ ^ ^5 align xyz run setblock ~ ~1 ~ minecraft:conduit[waterlogged=true]',
        f'tellraw @s {js([t("[Item Progression] ", "dark_aqua"), t("Altar built. Throw a Trident Offering at the Conduit.", "aqua")])}',
    ])
    dp.fn('admin/tide_full', [
        'scoreboard players set @s ip.tide 1000',
        f'tellraw @s {js([t("[Item Progression] ", "dark_aqua"), t("Your Tide is full. Your next catch with a custom rod brings a Tidal Wave.", "aqua")])}',
    ])


def build(dp, almanac_stack):
    admin(dp)
    item_loot(dp)
    item_tables(dp)
    recipes(dp, almanac_stack)
    unplace(dp)
    tags(dp)
    enchantments(dp)
    instruments(dp)
