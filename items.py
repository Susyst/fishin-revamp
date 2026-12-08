import re
"""Every custom item in v0.3: base item, name, rarity, lore, stats and components."""
from core import (t, line, BLANK, COL, RARITY_LABEL, VANILLA_RARITY, NS, roman, MYTHIC_SEA)

MISC_BASE = 'minecraft:music_disc_far'   # non-ingredient items (no recipes use music discs)

STAT_INFO = {
    'scc': ('Sea Creature Chance', '%', 'dark_aqua'),
    'tg': ('Tide Gain', '%', 'aqua'),
    'trc': ('Treasure Chance', '%', 'gold'),
    'sw': ('Sea Ward', '%', 'blue'),
    'ss': ('Sea Slayer', '%', 'red'),
    'sz': ('Struggle Zone', '%', 'green'),
    'cdr': ('Rod Weapon Cooldown', '%', 'light_purple'),
}

ITEMS = {}


def stat_line(key, val):
    name, unit, colr = STAT_INFO[key]
    sign = '-' if key == 'cdr' else '+'
    return line((f'{name}: ', 'gray'), (f'{sign}{val}{unit}', colr))


class Item:
    def __init__(self, id, base, name, rarity, kind, desc=(), stats=None, ability=None,
                 stack=64, glint=None, comps=None, data=None, model='flat', extra_lore=(),
                 lore_stats_extra=()):
        self.id = id
        self.base = base
        self.name = name
        self.rarity = rarity
        self.kind = kind
        self.desc = list(desc)
        self.stats = stats or {}
        self.ability = ability or []
        self.stack = stack
        self.glint = glint
        self.comps = comps or {}
        self.data = data or {}
        self.model = model
        self.extra_lore = list(extra_lore)
        self.lore_stats_extra = list(lore_stats_extra)
        ITEMS[id] = self

    def lore(self):
        out = []
        for ln in self.lore_stats_extra:
            out.append(ln)
        for k in ['scc', 'tg', 'trc', 'sw', 'ss', 'sz', 'cdr']:
            if self.stats.get(k):
                out.append(stat_line(k, self.stats[k]))
        if out:
            out.append(BLANK)
        for d in self.desc:
            out.append(d if isinstance(d, dict) else line((d, 'gray')))
        if self.desc:
            out.append(BLANK)
        for ab in self.ability:
            out.extend(ab)
            out.append(BLANK)
        for e in self.extra_lore:
            out.append(e)
        if self.extra_lore:
            out.append(BLANK)
        out.append(line((f'{RARITY_LABEL[self.rarity]} {self.kind}', COL[self.rarity], True)))
        return out

    def components(self):
        c = {
            'minecraft:item_name': t(self.name, COL[self.rarity]),
            'minecraft:lore': self.lore(),
            'minecraft:rarity': VANILLA_RARITY[self.rarity],
            'minecraft:item_model': f'{NS}:{self.id}',
            'minecraft:custom_data': {NS: dict({'id': self.id}, **self.data)},
        }
        if self.stats:
            c['minecraft:custom_data'][NS]['st'] = dict(self.stats)
        if self.stack != 64 or self.base in ('minecraft:debug_stick',) or self.base == MISC_BASE:
            c['minecraft:max_stack_size'] = self.stack
        if self.base == MISC_BASE:
            c['!minecraft:jukebox_playable'] = {}
        if self.glint is not None:
            c['minecraft:enchantment_glint_override'] = self.glint
        c.update(self.comps)
        # our gear carries hidden custom enchantments; the vanilla purple shimmer would wash out
        # the custom textures (a driftwood rod looked violet in game), so it only shimmers on request
        if 'minecraft:enchantments' in c and 'minecraft:enchantment_glint_override' not in c:
            c['minecraft:enchantment_glint_override'] = False
        return c


def ability(title, trigger, *lines):
    head = line((f'Ability: {title} ', 'gold'), (trigger, 'yellow', True))
    return [head] + [line((x, 'gray')) for x in lines]


def bonus(title, *lines):
    head = line((f'Full Set Bonus: {title}', 'gold'))
    return [head] + [line((x, 'gray')) for x in lines]


# Hide vanilla attribute lines (stats are listed in our own lore) and the unbreakable line.
HIDE_GEAR = {'minecraft:tooltip_display': {'hidden_components': [
    'minecraft:attribute_modifiers', 'minecraft:unbreakable', 'minecraft:dyed_color']}}


def attr(attribute, amount, op, slot, name=None):
    return {'type': f'minecraft:{attribute}', 'id': f'{NS}:{name or attribute}_{slot}',
            'amount': amount, 'operation': op, 'slot': slot}


# =============================================================== materials
# Ingredient bases are survival-unobtainable and cannot be placed or used in survival,
# so crafting recipes can match them by item id without any validation.
MAT_DESC = 'Used to craft fishing gear.'
Item('ench_cod', 'minecraft:command_block', 'Enchanted Raw Cod', 'uncommon', 'MATERIAL',
     desc=['Nine raw cod pressed into one.', 'Shoreline gear is made from it.'], glint=True)
Item('ench_salmon', 'minecraft:chain_command_block', 'Enchanted Raw Salmon', 'uncommon', 'MATERIAL',
     desc=['Nine raw salmon pressed into one.', 'Reef gear is made from it.'], glint=True)
Item('ench_prismarine', 'minecraft:repeating_command_block', 'Enchanted Prismarine Shard', 'uncommon', 'MATERIAL',
     desc=['Eight shards bound to a crystal.', 'Used in Reef equipment.'], glint=True)
Item('ench_ink', 'minecraft:structure_block', 'Enchanted Ink Sac', 'uncommon', 'MATERIAL',
     desc=['Nine ink sacs, thick as tar.', 'Used in conches and bracelets.'], glint=True)
Item('tangled_kelp', 'minecraft:test_instance_block', 'Tangled Kelp', 'common', 'MATERIAL',
     desc=['Kelp torn from a Sea Walker.', MAT_DESC])
Item('reef_scale', 'minecraft:debug_stick', 'Reef Scale', 'uncommon', 'MATERIAL',
     desc=['A hard scale from the Reef.', MAT_DESC], glint=False)
Item('brine_hook', 'minecraft:jigsaw', "Brinebeard's Hook", 'rare', 'BOSS DROP',
     desc=['The rusted hook of the captain.', 'Crafts the Coral Rod, the Brine', 'Flail and the Storm Conch.'])
Item('coral_heart', 'minecraft:test_block', 'Living Coral Heart', 'epic', 'BOSS DROP',
     desc=['It still beats, slowly.', 'Crafts Reef Armor and the', 'Coral Lash.'], glint=True)

# Later boss drops sit on blocks that never generate and can't be obtained in survival. They could be
# placed, so ip:gear/unplace takes a placed one back at once (see sys_items.unplace).
Item('siren_scale', 'minecraft:petrified_oak_slab', 'Siren Scale', 'epic', 'BOSS DROP',
     desc=['It shimmers like a song you', 'almost remember. Crafts Abyssal', 'Armor and Abyss equipment.'], glint=False)
Item('siren_voice', 'minecraft:structure_void', "Siren's Voice", 'legendary', 'BOSS DROP',
     desc=['A note that never stopped', 'ringing. Crafts the Siren\'s Chord', 'and the Siren\'s Horn.'], glint=True)

# Tempest (tier 4)
Item('storm_core', 'minecraft:barrier', 'Storm Core', 'epic', 'MATERIAL',
     desc=['A knot of lightning that never', 'grounds. Tempest creatures drop it.', 'Crafts Tempest gear.'], glint=False)
Item('leviathan_scale', 'minecraft:light', 'Leviathan Scale', 'legendary', 'BOSS DROP',
     desc=['Each one is the size of a shield', 'and still smells of the storm.', 'Crafts Tempest Armor.'], glint=False)
Item('leviathan_fang', 'minecraft:infested_cobblestone', 'Leviathan Fang', 'legendary', 'BOSS DROP',
     desc=['Rare from the Leviathan. The', 'blade of Undertow is cut from it.'], glint=True)
Item('trident_shard', 'minecraft:infested_stone', 'Trident Shard', 'legendary', 'BOSS DROP',
     desc=['A piece of a god\'s trident, lost', 'in the Leviathan\'s belly. Crafts', 'the Squall Trident.'], glint=True)

# v0.7: drops of the second boss in each tier
Item('mossback_shell', 'minecraft:infested_stone_bricks', 'Mossback Shell', 'rare', 'BOSS DROP',
     desc=['A plate of Old Mossback\'s shell,', 'still green with moss. Crafts the', 'Mossback Belt.'], glint=False)
Item('venom_spine', 'minecraft:reinforced_deepslate', 'Venom Spine', 'epic', 'BOSS DROP',
     desc=['It still stings if you hold it', 'wrong. Crafts the Venomfin Necklace.'], glint=True)
Item('gloom_lure', 'minecraft:infested_cracked_stone_bricks', 'Gloom Lure', 'epic', 'BOSS DROP',
     desc=['Gloomjaw\'s lantern. It glows when', 'you are not looking at it.', 'Crafts the Gloom Cloak.'], glint=True)
Item('manta_wing', 'minecraft:infested_deepslate', 'Manta Wing', 'legendary', 'BOSS DROP',
     desc=['A wingtip from Thunderhide.', 'It crackles when it moves.', 'Crafts the Manta Wing Bracelet.'], glint=True)

# Poseidon (endgame)
Item('poseidon_crest', 'minecraft:infested_mossy_stone_bricks', "Poseidon's Crest", 'mythic', 'BOSS DROP',
     desc=['The seal of the sea god, struck', 'in sunken gold. Only Poseidon', 'drops it. Crafts his gear.'], glint=True)
Item('tidal_essence', 'minecraft:infested_chiseled_stone_bricks', 'Tidal Essence', 'mythic', 'BOSS DROP',
     desc=['The whole tide, held still in a', 'drop. Only Poseidon drops it.', 'Crafts his gear.'], glint=False)
# v0.8 Mythic Waters materials (each on its own unobtainable block, so recipes tell them apart)
Item('relic_shard', 'minecraft:budding_amethyst', 'Relic Shard', 'mythic', 'MATERIAL',
     desc=['A piece of a tablet older than', 'Poseidon, carved with every', 'sea\'s name. From the Tide', 'Sovereign and Mythic bosses.'], glint=False)
if MYTHIC_SEA:
    Item('hringorm_scale', 'minecraft:bedrock', 'Hringorm Rune-Scale', 'mythic', 'BOSS DROP',
         desc=['A scale as wide as a shield,', 'its rune still burning cold.', 'Only Hringorm drops it.'], glint=False)
    Item('kerys_beak', 'minecraft:spawner', 'Kerys Ink-Beak', 'mythic', 'BOSS DROP',
         desc=['Black and hooked, still wet', 'with ink. Only Kerys drops it.'], glint=False)
    Item('timingila_tusk', 'minecraft:trial_spawner', 'Gilded Tusk', 'mythic', 'BOSS DROP',
         desc=['A tusk sheathed in temple gold.', 'Only Timingila drops it.'], glint=False)
    # the three parts of Lord of the Sea, one from each Mythic (1 in 3 per kill)
    Item('kerys_hilt', 'minecraft:vault', 'Hilt of Kerys', 'mythic', 'SWORD PART',
         desc=['Wrapped in her arms\' hide.', 'One of three parts of', 'Lord of the Sea.'], glint=True)
    Item('timingila_blade', 'minecraft:end_portal_frame', 'Blade of Timingila', 'mythic', 'SWORD PART',
         desc=['Cut from the whale-king\'s jaw.', 'One of three parts of', 'Lord of the Sea.'], glint=True)
    Item('hringorm_coil', 'minecraft:frogspawn', 'Coilstone of Hringorm', 'mythic', 'SWORD PART',
         desc=['A rune-stone that hums like', 'the world-serpent. One of three', 'parts of Lord of the Sea.'], glint=True)
Item('trident_offering', MISC_BASE, 'Trident Offering', 'legendary', 'SUMMON', stack=1,
     desc=['Throw it into the Conduit of a', 'finished Altar of Poseidon to', 'call him up. The Almanac shows', 'how to build the altar.'],
     glint=True)

INGREDIENT_IDS = ['ench_cod', 'ench_salmon', 'ench_prismarine', 'ench_ink', 'tangled_kelp',
                  'reef_scale', 'brine_hook', 'coral_heart', 'siren_scale', 'siren_voice',
                  'storm_core', 'leviathan_scale', 'leviathan_fang', 'trident_shard', 'poseidon_crest', 'tidal_essence',
                  'mossback_shell', 'venom_spine', 'gloom_lure', 'manta_wing', 'relic_shard'] + (['hringorm_scale', 'kerys_beak', 'timingila_tusk', 'kerys_hilt', 'timingila_blade',
                                                     'hringorm_coil'] if MYTHIC_SEA else [])
# ingredient bases that are blocks a player could place
PLACEABLE_BASES = {'siren_scale': 'minecraft:petrified_oak_slab', 'siren_voice': 'minecraft:structure_void',
                   'storm_core': 'minecraft:barrier', 'leviathan_scale': 'minecraft:light',
                   'leviathan_fang': 'minecraft:infested_cobblestone', 'trident_shard': 'minecraft:infested_stone',
                   'poseidon_crest': 'minecraft:infested_mossy_stone_bricks', 'tidal_essence': 'minecraft:infested_chiseled_stone_bricks',
                   'mossback_shell': 'minecraft:infested_stone_bricks', 'venom_spine': 'minecraft:reinforced_deepslate',
                   'gloom_lure': 'minecraft:infested_cracked_stone_bricks', 'manta_wing': 'minecraft:infested_deepslate',
                   'relic_shard': 'minecraft:budding_amethyst'}
if MYTHIC_SEA:
    PLACEABLE_BASES.update({'hringorm_scale': 'minecraft:bedrock', 'kerys_beak': 'minecraft:spawner',
                            'timingila_tusk': 'minecraft:trial_spawner', 'kerys_hilt': 'minecraft:vault',
                            'timingila_blade': 'minecraft:end_portal_frame', 'hringorm_coil': 'minecraft:frogspawn'})

# =============================================================== consumables and drops
Item('sea_salt', MISC_BASE, 'Sea Salt', 'common', 'FOOD',
     desc=['Eat it for Haste I for 5 minutes.', 'Handy when you go mining.'],
     comps={'minecraft:food': {'nutrition': 2, 'saturation': 1.0, 'can_always_eat': True},
            'minecraft:consumable': {'consume_seconds': 0.8, 'animation': 'eat',
                                     'sound': 'minecraft:entity.generic.eat',
                                     'on_consume_effects': [{'type': 'minecraft:apply_effects', 'effects': [
                                         {'id': 'minecraft:haste', 'amplifier': 0, 'duration': 6000,
                                          'show_particles': False, 'show_icon': True}]}]}})
Item('kelp_essence', 'minecraft:bone_meal', 'Kelp Essence', 'uncommon', 'CONSUMABLE',
     desc=['Use it on a crop to fully grow', 'every crop in a 3x3 around it.'])
# v0.6.1: a drink that tops up your Tide (60s cooldown)
Item('tide_tonic', MISC_BASE, 'Tide Tonic', 'rare', 'CONSUMABLE', stack=16,
     desc=['Drink it for +150 Tide at once.', 'One every 60 seconds.'],
     comps={'minecraft:consumable': {'consume_seconds': 1.2, 'animation': 'drink',
                                     'sound': 'minecraft:entity.generic.drink'},
            'minecraft:use_cooldown': {'seconds': 60.0, 'cooldown_group': 'ip:tide_tonic'}})
Item('prismarine_core', MISC_BASE, 'Prismarine Core', 'rare', 'UPGRADE', stack=16,
     desc=['Hold a pickaxe in your main hand', 'and this in your offhand, then', 'right click: the pickaxe gets', '+15% Mining Speed (once per pickaxe).'],
     comps={'minecraft:consumable': {'consume_seconds': 1.0, 'animation': 'brush', 'has_consume_particles': False,
                                     'sound': 'minecraft:block.amethyst_block.resonate'}})
Item('shark_tooth', MISC_BASE, 'Shark Tooth', 'rare', 'UPGRADE', stack=16,
     desc=['Hold a sword or axe in your main', 'hand and this in your offhand, then', 'right click: the weapon gets', '+2 Attack Damage (once per weapon).'],
     comps={'minecraft:consumable': {'consume_seconds': 1.0, 'animation': 'brush', 'has_consume_particles': False,
                                     'sound': 'minecraft:block.grindstone.use'}})
Item('heart_of_deep', MISC_BASE, 'Heart of the Deep', 'epic', 'CONSUMABLE', stack=16, glint=True,
     desc=['Eat it to gain +1 permanent', 'heart (up to 5). Kerys drops', 'one every time she falls.'],
     comps={'minecraft:consumable': {'consume_seconds': 1.6, 'animation': 'eat',
                                     'sound': 'minecraft:entity.generic.eat'}})
# v0.8.1: the other two Mythic consumables (5 each, for good)
Item('swallowed_sun', MISC_BASE, 'Swallowed Sun', 'epic', 'CONSUMABLE', stack=16, glint=True,
     desc=['Drink it for +4% Attack Speed', 'and +10% Mining Speed for good', '(up to 5). Timingila drops one', 'every time it falls.'],
     comps={'minecraft:consumable': {'consume_seconds': 1.6, 'animation': 'drink',
                                     'sound': 'minecraft:entity.generic.drink'}})
Item('coil_rune', MISC_BASE, 'Rune of the Coil', 'epic', 'CONSUMABLE', stack=16, glint=True,
     desc=['Break it for +2 Armor for good', '(up to 5). Hringorm drops one', 'every time it falls.'],
     comps={'minecraft:consumable': {'consume_seconds': 1.6, 'animation': 'brush', 'has_consume_particles': False,
                                     'sound': 'minecraft:block.amethyst_block.break'}})
Item('trophy_fish', MISC_BASE, 'Trophy Fish', 'rare', 'TROPHY', stack=16,
     desc=['A fish that fought you and lost.', 'Eat it for Regeneration II.'],
     comps={'minecraft:food': {'nutrition': 8, 'saturation': 12.0},
            'minecraft:consumable': {'consume_seconds': 1.6, 'animation': 'eat',
                                     'on_consume_effects': [{'type': 'minecraft:apply_effects', 'effects': [
                                         {'id': 'minecraft:regeneration', 'amplifier': 1, 'duration': 200}]}]}})

Item('glow_gland', MISC_BASE, 'Glow Gland', 'rare', 'CHARM', stack=1,
     desc=['Still warm, still glowing.'],
     ability=[ability('Lantern', 'OFFHAND', 'Hold it in your offhand for', 'Night Vision. Handy in caves', 'and deep water.')])

CALLINGS = [
    # id, name, color, desc, cap
    ('vitality', 'Calling of Vitality', ['Permanently gain +1 heart.']),
    ('hunt', 'Calling of the Hunt', ['Permanently gain +2% Sea', 'Creature Chance.']),
    ('shell', 'Calling of the Shell', ['Permanently gain +3% Sea Ward.']),
    ('current', 'Calling of the Current', ['Permanently gain +5% swim speed', 'and +5% Tide Gain.']),
    ('fortune', 'Calling of Fortune', ['Permanently gain +3% Treasure', 'Chance.']),
]
for cid, cname, cdesc in CALLINGS:
    Item(f'calling_{cid}', MISC_BASE, cname, 'epic', 'CALLING OF THE SEA', stack=16, glint=True,
         desc=cdesc + ['Up to 5 of each kind. Callings', 'stay with you after you die.'],
         comps={'minecraft:consumable': {'consume_seconds': 1.2, 'animation': 'toot_horn',
                                         'has_consume_particles': False,
                                         'sound': 'minecraft:block.conduit.activate'}})

CHESTS = [('sea_chest', 'Sea Chest', 'uncommon', 'Fishing materials, enchanted', 'materials and books.'),
          ('great_sea_chest', 'Great Sea Chest', 'rare', 'Custom fishing enchants, movement', 'items and sometimes a weapon.'),
          ('will_of_ocean', 'Abyssal Coffer', 'legendary', 'Top books, chest-only items and', 'often a Tempest weapon.'),
          ('tidal_cache', 'Tidal Cache', 'epic', 'Top materials, books and the', 'spoils of a Tidal Wave.')]
for cid, cname, crar, d1, d2 in CHESTS:
    Item(cid, MISC_BASE, cname, crar, 'TREASURE', stack=16, model='chest',
         desc=['Right click to open.', 'Contains: ' + d1, d2],
         comps={'minecraft:consumable': {'consume_seconds': 0.5, 'animation': 'none',
                                         'has_consume_particles': False,
                                         'sound': 'minecraft:block.chest.locked'}})

# =============================================================== booster pearls (v0.6)
# id: name, rarity, colour, what one pearl adds, weapons only?
PEARLS = {
    # v0.7.1: only from Tideborn bosses (the end of a Tidal Wave); v0.8: the only pearl left
    'tideborn': ('Tideborn Pearl', 'legendary', '#FFE08A', '+1 Heart, +4% Sea Ward, +8% Tide Gain', False),
}
PEARL_DROPS = []
for pid, (pname, prar, pcol, peff, pweap) in PEARLS.items():
    Item(f'boost_{pid}', MISC_BASE, pname, prar, 'BOOSTER PEARL', stack=16, glint=True,
         desc=[{'text': peff, 'color': pcol, 'italic': False},
               'Set into ' + ('a weapon, rod or tool.' if pweap else 'any weapon, rod, tool or armor.'),
               'Hold the pearl in your main hand and the', 'gear in your off hand, then right click.',
               'Up to 3 pearls in one item.'],
         comps={'minecraft:consumable': {'consume_seconds': 0.0, 'animation': 'none',
                                         'has_consume_particles': False,
                                         'sound': 'minecraft:block.amethyst_block.resonate'}})

# =============================================================== rods
ROD_COMMON = {'minecraft:unbreakable': {}, 'minecraft:enchantable': {'value': 10}}
Item('driftwood_rod', 'minecraft:fishing_rod', 'Driftwood Rod', 'uncommon', 'FISHING ROD', stack=1, model='rod',
     stats={'scc': 5}, data={'rod': '1'},
     desc=['Sea-worn wood that the Shoreline', 'answers to. Catches build your Tide.'],
     extra_lore=[line(('Sea creatures: ', 'gray'), ('Shoreline', 'aqua')),
                 line(('Bosses (1 in 5 creatures): ', 'gray'), ('Brinebeard or Old Mossback', 'red'))],
     comps=dict(ROD_COMMON, **{'minecraft:enchantments': {'ip:quick_bite': 1}}, **HIDE_GEAR))
Item('coral_rod', 'minecraft:fishing_rod', 'Coral Rod', 'rare', 'FISHING ROD', stack=1, model='rod',
     stats={'scc': 10, 'tg': 25, 'sz': 15}, data={'rod': '2'},
     desc=['Living coral wound around a hook.', 'The Reef wakes up when it bites.'],
     extra_lore=[line(('Sea creatures: ', 'gray'), ('Shoreline, Reef', 'aqua')),
                 line(('Bosses (1 in 5 creatures): ', 'gray'), ('The Coral Matriarch or the Venomfin', 'red'))],
     comps=dict(ROD_COMMON, **{'minecraft:enchantments': {'ip:quick_bite': 2}}, **HIDE_GEAR))

Item('abyssal_rod', 'minecraft:fishing_rod', 'Abyssal Rod', 'epic', 'FISHING ROD', stack=1, model='rod',
     stats={'scc': 15, 'tg': 25, 'sz': 25}, data={'rod': '3'},
     desc=['A spine from the deep, strung', 'with glowing line. What it pulls', 'up drops more.'],
     extra_lore=[line(('Sea creatures: ', 'gray'), ('Shoreline, Reef, Abyss', 'aqua')),
                 line(('Bosses (1 in 5 creatures): ', 'gray'), ('The Siren Queen or Gloomjaw', 'red'))],
     comps=dict(ROD_COMMON, **{'minecraft:enchantments': {'ip:quick_bite': 3}}, **HIDE_GEAR))

Item('stormcaller_rod', 'minecraft:fishing_rod', 'Stormcaller Rod', 'legendary', 'FISHING ROD', stack=1, model='rod',
     stats={'scc': 20, 'tg': 30, 'sz': 30}, data={'rod': '4'},
     desc=['A lightning rod with a hook.', 'During a Storm Conch it doubles', 'your Sea Creature Chance.'],
     extra_lore=[line(('Sea creatures: ', 'gray'), ('All seas, Tempest', 'aqua')),
                 line(('Bosses (1 in 5 creatures): ', 'gray'), ('The Leviathan or Thunderhide', 'red'))],
     comps=dict(ROD_COMMON, **{'minecraft:enchantments': {'ip:quick_bite': 4}}, **HIDE_GEAR))

Item('poseidon_rod', 'minecraft:fishing_rod', "Poseidon's Rod", 'mythic', 'FISHING ROD', stack=1, model='rod',
     stats={'scc': 25, 'tg': 40, 'sz': 40}, data={'rod': '5'},
     desc=['The sea god\'s own line. The', 'fastest bites there are, and', 'Full Tide gives you Strength II', 'for 10 seconds.'],
     extra_lore=[line(('Sea creatures: ', 'gray'), ('All seas, Tempest', 'aqua')),
                 line(('Bosses (1 in 5 creatures): ', 'gray'), ('The Leviathan or Thunderhide', 'red'))],
     comps=dict(ROD_COMMON, **{'minecraft:enchantments': {'ip:quick_bite': 5}}, **HIDE_GEAR))

# v0.8 tier 6: only a Mythbound angler (one who has beaten Poseidon) calls up the Mythic bosses, and only in the ocean
if MYTHIC_SEA:
    Item('mythcaller_rod', 'minecraft:fishing_rod', 'Mythcaller Rod', 'mythic', 'FISHING ROD', stack=1, model='rod',
         stats={'scc': 30, 'tg': 50, 'sz': 50}, data={'rod': '6'},
         desc=['Poseidon\'s own line, rewound', 'with the tide he left behind.', 'Full Tide gives you Strength II', 'for 10 seconds.'],
         extra_lore=[line(('Sea creatures: ', 'gray'), ('All seas, Tempest', 'aqua')),
                     line(('Bosses (1 in 5 creatures): ', 'gray'), ('a Mythic boss', 'light_purple')),
                     line(('  (Mythbound anglers; otherwise tier 4)', 'dark_gray'))],
         comps=dict(ROD_COMMON, **{'minecraft:enchantments': {'ip:quick_bite': 5}}, **HIDE_GEAR))

# =============================================================== rod weapons
def rod_weapon(id, name, rarity, dmg, speed, reach, lash_name, lash_lines, left_lines, data, desc, extra_ench=None,
               kind='ROD WEAPON', pierce=True):
    dmg = round(dmg * 1.5)                      # v0.4.2: weapons hit half again as hard
    speed = round(speed + 1.2, 1)               # v0.5: every fishing weapon swings fast
    lash_lines = [re.sub(r'for (\d+)', lambda m: f'for {round(int(m.group(1)) * 1.5)}', l) for l in lash_lines]
    comps = {
        'minecraft:unbreakable': {},
        'minecraft:attribute_modifiers': [
            attr('attack_damage', float(dmg - 1), 'add_value', 'mainhand', 'rodweapon_damage'),
            attr('attack_speed', float(speed - 4.0), 'add_value', 'mainhand', 'rodweapon_speed'),
        ],
        'minecraft:enchantable': {'value': 10},
    }
    if pierce:
        comps['minecraft:attack_range'] = {'max_reach': reach, 'min_reach': 0.0, 'hitbox_margin': 0.4}
        comps['minecraft:piercing_weapon'] = {'deals_knockback': True, 'dismounts': False,
                                              'sound': 'minecraft:entity.player.attack.sweep',
                                              'hit_sound': 'minecraft:item.trident.hit'}
    if extra_ench:
        comps['minecraft:enchantments'] = dict(extra_ench)
    comps.update(HIDE_GEAR)
    lore_top = [line(('Damage: ', 'gray'), (f'+{dmg}', 'red')),
                line(('Attack Speed: ', 'gray'), (f'{speed}', 'yellow'))]
    abil = [ability(lash_name, 'RIGHT CLICK', *lash_lines)]
    if pierce:
        lore_top.append(line(('Reach: ', 'gray'), (f'{reach} blocks', 'yellow')))
        abil.append(ability('Pierce', 'LEFT CLICK', *left_lines))
    Item(id, 'minecraft:carrot_on_a_stick', name, rarity, kind, stack=1, model='rodweapon',
         data=dict({'rw': '1'}, **data), desc=desc, lore_stats_extra=lore_top, ability=abil, comps=comps)


# v0.8: one polespear per tier (right click: a thrust that pierces the line; left click: long reach)
rod_weapon('barnacle_pike', 'Barnacle Pike', 'uncommon', 5, 1.3, 5.5, 'Barnacle Thrust',
           ['Thrusts 6 blocks ahead, hitting', 'every mob in the line for 6 damage', 'and slowing them. 0.6s cooldown.'],
           ['Strikes up to 5.5 blocks away', 'and pierces every mob in the line.'],
           {'lash': 'kelp'}, ['Crusted with the captain\'s barnacles.'], kind='POLESPEAR')
rod_weapon('coral_polespear', 'Coral Polespear', 'rare', 8, 1.3, 6.0, 'Coral Thrust',
           ['Thrusts 6 blocks ahead for 9', 'damage. The first mob hit chains', 'to up to 3 nearby mobs for 6 each.', '0.7s cooldown.'],
           ['Strikes up to 6 blocks away,', 'pierces the line and poisons.'],
           {'lash': 'coral'}, ['It grows a little after every fight.'], extra_ench={'ip:coral_venom': 1}, kind='POLESPEAR')
rod_weapon('abyssal_pike', 'Abyssal Pike', 'epic', 10, 1.2, 6.5, 'Gloom Thrust',
           ['Thrusts 8 blocks ahead for 13', 'damage to every mob in the line.', 'Where it ends, an ink cloud slows', 'and weakens mobs. 0.9s cooldown.'],
           ['Strikes up to 6.5 blocks away', 'and pierces every mob in the line.'],
           {'lash': 'ink'}, ['It drinks the light around it.'], extra_ench={'ip:ink_mark': 1}, kind='POLESPEAR')
rod_weapon('undertow', 'Undertow', 'legendary', 12, 1.3, 7.0, 'Rip Current',
           ['Thrusts 8 blocks ahead for 17', 'damage. Lightning jumps from the', 'first mob hit to 4 more for 10', 'each. 0.8s cooldown.'],
           ['Strikes up to 7 blocks away and', 'pierces every mob in the line.'],
           {'lash': 'storm'}, ['Cut from a Leviathan Fang.', 'It always knows where the', 'water wants to go.'], kind='POLESPEAR')
rod_weapon('sovereign_pike', 'Sovereign Pike', 'mythic', 15, 1.3, 7.5, 'Crest Breaker',
           ['Thrusts 9 blocks ahead for 24', 'damage. Hit mobs are Drenched', '(take 20% more fishing weapon', 'damage, -4 armor) and thrown back.', '0.9s cooldown.'],
           ['Strikes up to 7.5 blocks away', 'and pierces every mob in the line.'],
           {'lash': 'brine'}, ["Poseidon's second weapon, the", 'one he never needed.'], kind='POLESPEAR')


# =============================================================== endgame weapons (Leviathan drops)
def endgame_weapon(id, name, dmg, speed, abil, data, desc, reach=None, model='rodweapon', rarity='mythic', kind=None):
    dmg = round(dmg * 1.5)
    speed = round(speed + 1.2, 1)
    comps = {
        'minecraft:unbreakable': {},
        'minecraft:attribute_modifiers': [
            attr('attack_damage', float(dmg - 1), 'add_value', 'mainhand', 'endgame_damage'),
            attr('attack_speed', float(speed - 4.0), 'add_value', 'mainhand', 'endgame_speed'),
        ],
        'minecraft:enchantable': {'value': 15},
        'minecraft:enchantment_glint_override': False,
    }
    if reach:
        comps['minecraft:attack_range'] = {'max_reach': reach, 'min_reach': 0.0, 'hitbox_margin': 0.3}
    comps.update(HIDE_GEAR)
    top = [line(('Damage: ', 'gray'), (f'+{dmg}', 'red')), line(('Attack Speed: ', 'gray'), (f'{speed}', 'yellow'))]
    Item(id, 'minecraft:carrot_on_a_stick', name, rarity, kind or 'TRIDENT',
         stack=1, model=model, data=dict({'ew': data['ew']}), desc=desc, lore_stats_extra=top,
         ability=abil if isinstance(abil[0], list) else [abil], comps=comps)


endgame_weapon('driftwood_trident', 'Driftwood Trident', 4, 1.4,
               ability('Driftwood Toss', 'RIGHT CLICK', 'A heavy straight throw for 6', 'damage. It goes through the first', 'mob, knocks it back and hits one', 'more. About 2 a second.', 'Bosses take half.'),
               {'ew': 'drift'}, ['Whittled from a washed-up mast.'], rarity='uncommon')
endgame_weapon('reefspine_trident', 'Reefspine Trident', 6, 1.5,
               ability('Coral Splinter', 'RIGHT CLICK', 'A coral trident that bends toward', 'the nearest mob for 9 damage.', 'Splinters jump to the 2 nearest', 'other mobs for half. About 3 a', 'second. Bosses take half.'),
               {'ew': 'reef'}, ['Grown, not forged.'], rarity='rare')
endgame_weapon('gloomtide_trident', 'Gloomtide Trident', 8, 1.6,
               ability('Ink Burst', 'RIGHT CLICK', 'A slow dark trident that bursts', 'into ink where it lands: 13', 'damage to everything within 3', 'blocks, and slows them. About 2 a', 'second. Bosses take half.'),
               {'ew': 'gloom'}, ['Its tines never quite reflect', 'anything.'], rarity='epic')
endgame_weapon('squall_trident', 'Squall Trident', 7, 1.8,
               ability('Squall Volley', 'RIGHT CLICK', 'Throws twin spectral tridents that', 'curve into the nearest mob ahead', 'for 8 damage each. Hold right click', 'to throw 10 a second. Bosses only', 'take half.'),
               {'ew': 'squall'}, ['Forged from the Trident Shards.', 'Each throw comes back as rain.'])
endgame_weapon('poseidon_trident', 'Trident of Poseidon', 16, 1.4,
               [ability('Wrath of the Sea', 'RIGHT CLICK', 'Hurls three spectral tridents.', 'Each calls down lightning on the', 'first mob it hits: 21 damage, and', '12 to everything within 3 blocks.', '0.6s cooldown.'),
                ability('Tidal Wave', 'SNEAK + RIGHT CLICK', 'Sends a wave 14 blocks forward.', 'It hits every mob for 30, knocks', 'them back and Drenches them.', '20 second cooldown.', 'Bosses take half of both.')],
               {'ew': 'poseidon'}, ['Poseidon\'s own trident, mended', 'with his Crest.'])
if MYTHIC_SEA:
    endgame_weapon('lord_of_the_sea', 'Lord of the Sea', 9, 0.6,
                   ability('Will of the Sea', 'RIGHT CLICK', 'Blink 10 blocks forward; a wave', 'breaks behind you. Everything', 'within 6 blocks of where you land', 'takes 10 damage. Tide Shield: 2', 'hearts of Absorption and', 'Resistance I for 5s, then heals', '2 hearts. Up to 4 casts a second.'),
                   {'ew': 'blink'}, ['Forged from all three Mythics:', 'the hilt of Kerys, the blade of', 'Timingila, the coil of Hringorm.'],
                   kind='SWORD')

# =============================================================== armor
ARMOR_SLOTS = [('helmet', 'head', 'Helmet', 'HELMET'), ('chestplate', 'chest', 'Chestplate', 'CHESTPLATE'),
               ('leggings', 'legs', 'Leggings', 'LEGGINGS'), ('boots', 'feet', 'Boots', 'BOOTS')]
BASES = {'helmet': 'minecraft:leather_helmet', 'chestplate': 'minecraft:leather_chestplate',
         'leggings': 'minecraft:leather_leggings', 'boots': 'minecraft:leather_boots'}


def armor_set(setid, setname, rarity, armor, toughness, stats_by_piece, set_bonus, desc, enchants=None,
              health=None):
    for i, (piece, slot, pname, kind) in enumerate(ARMOR_SLOTS):
        st = {k: v[i] for k, v in stats_by_piece.items() if v[i]}
        if st.get('sw'):
            st['sw'] = max(1, round(st['sw'] / 2))   # v0.8: Sea Ward now mostly comes from equipment sets
        mods = [attr('armor', float(armor[i]), 'add_value', slot, f'{setid}_armor')]
        if toughness:
            mods.append(attr('armor_toughness', float(toughness), 'add_value', slot, f'{setid}_toughness'))
        top = [line(('Armor: ', 'gray'), (f'+{armor[i]}', 'green'))]
        if toughness:
            top.append(line(('Toughness: ', 'gray'), (f'+{toughness}', 'green')))
        if health and health[i]:
            mods.append(attr('max_health', float(health[i]), 'add_value', slot, f'{setid}_health'))
            top.append(line(('Health: ', 'gray'), (f'+{health[i]}', 'red')))
        comps = {
            'minecraft:unbreakable': {},
            'minecraft:attribute_modifiers': mods,
            'minecraft:equippable': {'slot': slot, 'asset_id': f'{NS}:{setid}',
                                     'equip_sound': 'minecraft:item.armor.equip_turtle'},
            'minecraft:enchantable': {'value': 12},
        }
        if enchants:
            comps['minecraft:enchantments'] = dict(enchants)
        comps.update(HIDE_GEAR)
        Item(f'{setid}_{piece}', BASES[piece], f'{setname} {pname}', rarity, kind, stack=1,
             stats=st, data={'set': setid}, lore_stats_extra=top, desc=desc,
             ability=[set_bonus], comps=comps, model='armor')


armor_set('shoreline', 'Shoreline', 'uncommon', [2, 4, 3, 1], 0,
          {'scc': [2, 2, 2, 2], 'sw': [3, 5, 4, 3], 'ss': [2, 3, 3, 2]},
          bonus('Tidewalker', 'Water Breathing, and you swim', '30% faster.'),
          ['Woven from enchanted cod scales.'])
armor_set('reef', 'Reef', 'rare', [3, 6, 5, 2], 1,
          {'scc': [4, 4, 4, 4], 'sw': [5, 8, 7, 5], 'ss': [4, 6, 6, 4]},
          bonus('Heart of the Reef', 'Conduit Power while you wear', 'the full set.'),
          ['Grown, not forged. Attackers', 'get pricked by Coral Spikes.'],
          enchants={'ip:coral_spikes': 1}, health=[0, 2, 0, 0])

armor_set('abyssal', 'Abyssal', 'epic', [3, 7, 6, 3], 2,
          {'scc': [6, 6, 6, 6], 'sw': [8, 11, 10, 6], 'ss': [7, 9, 8, 6]},
          bonus('Eyes of the Deep', 'Night Vision, and Darkness and', 'Blindness wear off at once.'),
          ['Siren scales over a frame of', 'deep prismarine.'], health=[0, 2, 2, 0])

armor_set('tempest', 'Tempest', 'legendary', [3, 8, 6, 3], 3,
          {'scc': [8, 8, 8, 8], 'sw': [10, 14, 12, 9], 'ss': [9, 12, 11, 8]},
          bonus('Eye of the Storm', 'Lightning from Tempest creatures', 'and the Leviathan cannot hurt you.', 'Sea creatures you fish up are', 'struck for 15% of their health.'),
          ['Leviathan scales riveted with', 'storm-core wire.'], health=[0, 2, 2, 2])

armor_set('poseidon', 'Poseidon', 'mythic', [4, 9, 7, 4], 4,
          {'scc': [10, 10, 10, 10], 'sw': [12, 16, 14, 10], 'ss': [11, 14, 13, 10]},
          bonus('Tidebound', 'In water or rain: Strength I,', 'Regeneration I and Dolphin\'s Grace.', 'Your Tide never goes back out', 'when a catch gets away.', 'The Crown of Poseidon counts as', 'the helmet.'),
          ['Scales of the sea god\'s own', 'guard, sealed with his Crest.'], health=[2, 2, 2, 2])

if MYTHIC_SEA:
    armor_set('mythbound', 'Mythbound', 'mythic', [5, 10, 8, 5], 5,
              {'scc': [12, 12, 12, 12], 'sw': [14, 18, 16, 12], 'ss': [14, 18, 16, 12]},
              bonus('Three Seas', 'Sea creatures and bosses deal', '15% less damage to you, and you', 'regenerate in water.'),
              ['Ink-beak, gilded tusk and rune', 'scale, bound by Poseidon\'s', 'own tide.'], health=[2, 4, 2, 2])

Item('crown_of_poseidon', BASES['helmet'], 'Crown of Poseidon', 'mythic', 'HELMET', stack=1,
     stats={'scc': 12, 'sw': 14, 'ss': 13}, data={'set': 'poseidon', 'piece': 'helmet'},
     lore_stats_extra=[line(('Armor: ', 'gray'), ('+4', 'green')), line(('Toughness: ', 'gray'), ('+4', 'green')),
                       line(('Health: ', 'gray'), ('+4', 'red'))],
     desc=['A rare drop from Poseidon.'],
     ability=[ability('Lord of the Deep', 'WORN', 'Conduit Power everywhere.', 'Counts as a Poseidon Helmet', 'for the Tidebound set bonus.')],
     comps=dict({'minecraft:unbreakable': {},
                 'minecraft:attribute_modifiers': [
                     attr('armor', 4.0, 'add_value', 'head', 'crown_armor'),
                     attr('armor_toughness', 4.0, 'add_value', 'head', 'crown_toughness'),
                     attr('max_health', 4.0, 'add_value', 'head', 'crown_health')],
                 'minecraft:equippable': {'slot': 'head', 'asset_id': f'{NS}:poseidon_crown',
                                          'equip_sound': 'minecraft:item.armor.equip_gold'},
                 'minecraft:enchantable': {'value': 15}}, **HIDE_GEAR), model='armor')

Item('tidewalker_boots', 'minecraft:leather_boots', 'Tidewalker Boots', 'legendary', 'BOOTS', stack=1,
     stats={'sw': 4}, data={'set': 'tidewalker'},
     lore_stats_extra=[line(('Armor: ', 'gray'), ('+2', 'green'))],
     desc=['Only found in an Abyssal Coffer.'],
     ability=[ability('Tidewalk', 'SNEAK', 'Sneak to walk on water.', 'You also swim like a dolphin.')],
     comps=dict({'minecraft:unbreakable': {},
                 'minecraft:attribute_modifiers': [
                     attr('armor', 2.0, 'add_value', 'feet', 'tidewalker_armor'),
                     attr('water_movement_efficiency', 0.6, 'add_value', 'feet', 'tidewalker_swim'),
                     attr('oxygen_bonus', 2.0, 'add_value', 'feet', 'tidewalker_air')],
                 'minecraft:equippable': {'slot': 'feet', 'asset_id': f'{NS}:tidewalker',
                                          'equip_sound': 'minecraft:item.armor.equip_turtle'},
                 'minecraft:enchantments': {'ip:tidewalking': 1},
                 'minecraft:enchantable': {'value': 12}}, **HIDE_GEAR), model='armor')

# =============================================================== equipment (4 extra slots)
EQ_SLOTS = {'neck': 'NECKLACE', 'cloak': 'CLOAK', 'belt': 'BELT', 'brace': 'BRACELET'}
EQ_SLOT_NAMES = {'neck': 'Necklace', 'cloak': 'Cloak', 'belt': 'Belt', 'brace': 'Bracelet'}


# v0.7.1 (playtest: "make equipment better and different"): every piece also carries its own vanilla
# attribute bonus, so each one plays differently, not just a bigger number
EQ_ATTR = {   # key: (attribute, operation, lore label, colour, how the value reads)
    'hp': ('minecraft:max_health', 'add_value', 'Health', 'red', lambda v: f'+{v // 2}❤' if v % 2 == 0 else f'+{v / 2}❤'),
    'dmg': ('minecraft:attack_damage', 'add_value', 'Damage', 'red', lambda v: f'+{v:g}'),
    'armor': ('minecraft:armor', 'add_value', 'Armor', 'green', lambda v: f'+{v:g}'),
    'tough': ('minecraft:armor_toughness', 'add_value', 'Armor Toughness', 'green', lambda v: f'+{v:g}'),
    'speed': ('minecraft:movement_speed', 'add_multiplied_base', 'Speed', 'white', lambda v: f'+{round(v * 100)}%'),
    'aspd': ('minecraft:attack_speed', 'add_multiplied_base', 'Attack Speed', 'yellow', lambda v: f'+{round(v * 100)}%'),
}
EQ_ATTRS_OF = {}


def equipment(id, name, rarity, slot, stats=None, desc=(), effect_lines=(), flags=None, attrs=None):
    d = {'eq': slot}
    if flags:
        d.update(flags)
    ab = []
    if effect_lines:
        ab = [[line(('Effect: ', 'gold'))] + [line((x, 'gray')) for x in effect_lines]]
    EQ_ATTRS_OF[id] = dict(attrs or {})
    top = [line((f'{EQ_ATTR[k][2]}: ', 'gray'), (EQ_ATTR[k][4](v), EQ_ATTR[k][3])) for k, v in (attrs or {}).items()]
    Item(id, MISC_BASE, name, rarity, EQ_SLOTS[slot], stack=1, stats=stats or {}, data=d,
         desc=list(desc) + ['Right click to equip it in your', f'{EQ_SLOT_NAMES[slot]} slot.'],
         ability=ab, lore_stats_extra=top,
         comps={'minecraft:consumable': {'consume_seconds': 0.0, 'animation': 'none',
                                         'has_consume_particles': False,
                                         'sound': 'minecraft:item.armor.equip_chain'}})


# v0.8: equipment is combat gear in sets, one set per tier. Pieces give only Sea Ward and Sea Slayer;
# wearing all 4 of a set adds its set bonus (see sys_gear: stats/eqset_*)
OLD_EQUIPMENT = ['shell_necklace', 'kelp_cloak', 'rope_belt', 'coral_bracelet', 'mossback_belt', 'angler_pendant',
                 'reef_cloak', 'anchor_belt', 'ink_bracelet', 'venom_necklace', 'siren_pendant', 'abyssal_cloak',
                 'gloom_cloak', 'leviathan_pendant', 'storm_belt', 'manta_bracelet', 'pearl_abyss', 'mermaid_comb']
EQ_SETS = [  # set id, name, rarity, (sw, ss) per piece, piece names, set bonus lines, flavour
    ('tidepool', 'Tidepool', 'uncommon', (3, 5), ('Tidepool Charm', 'Tidepool Shawl', 'Tidepool Sash', 'Tidepool Band'),
     ['When you get hit: harmful effects', 'wash off and you get 4 seconds of', 'Absorption. 10 second cooldown.'], 'Rinsed in every tide.'),
    ('reefguard', 'Reefguard', 'rare', (5, 8), ('Reefguard Pendant', 'Reefguard Mantle', 'Reefguard Girdle', 'Reefguard Cuff'),
     ['Sea creatures that hit you take', '4 damage. In water, +10% Sea Ward.'], 'Coral that bites back.'),
    ('gloomtide', 'Gloomtide', 'epic', (7, 11), ('Gloomtide Locket', 'Gloomtide Veil', 'Gloomtide Cord', 'Gloomtide Bangle'),
     ['Every 5th hit you land bursts into', 'ink: sea creatures around it are', 'slowed and weakened.'], 'Stitched in the dark.'),
    ('stormwrack', 'Stormwrack', 'legendary', (9, 14), ('Stormwrack Torc', 'Stormwrack Cape', 'Stormwrack Belt', 'Stormwrack Bracer'),
     ['Your hits on sea creatures have a', '1 in 5 chance to call lightning', 'down on them for 8 damage.'], 'It hums before thunder.'),
    ('sovereign', 'Sovereign', 'mythic', (11, 18), ('Sovereign Chain', 'Sovereign Mantle', 'Sovereign Girdle', 'Sovereign Bracer'),
     ['Above half health: +20% Sea Slayer.', 'Below half health: +20% Sea Ward.'], "Fit for the sea's own king."),
]
for _n, (_sid, _sname, _rar, (_sw, _ss), _names, _bonus, _flav) in enumerate(EQ_SETS, start=1):
    for _slot, _pname in zip(('neck', 'cloak', 'belt', 'brace'), _names):
        equipment(f'{_sid}_{_slot}', _pname, _rar, _slot, {'sw': _sw, 'ss': _ss}, [_flav],
                  [f'{_sname} set (all 4):'] + _bonus, {'set': str(_n)})

EQUIPMENT_IDS = [i for i, it in ITEMS.items() if 'eq' in it.data]

# =============================================================== conches
CONCH_INFO = {
    'calm': ('Calm Conch', 'rare', 'Calm Seas', ['Clears the weather for everyone for', '5 minutes. While it lasts: +20% Tide', 'Gain and +5% Treasure Chance.']),
    'moon': ('Moon Conch', 'rare', 'Moonrise', ['Turns it to midnight for everyone.', 'For 5 minutes: +5% Sea Creature', 'Chance and rare creatures twice', 'as often.']),
    'storm': ('Storm Conch', 'epic', 'Tempest Call', ['Calls a thunderstorm for 5 minutes.', 'While it lasts, the Tide fills', 'twice as fast.']),
}
for cid, (cname, crar, inst, lines_) in CONCH_INFO.items():
    Item(f'{cid}_conch', 'minecraft:goat_horn', cname, crar, 'CONCH', stack=1, data={'conch': cid},
         desc=['Only one conch can rule the sea', 'at a time.'],
         ability=[ability(inst, 'RIGHT CLICK', *lines_, '10 minute cooldown.')],
         comps={'minecraft:instrument': f'{NS}:{cid}_conch',
                'minecraft:use_cooldown': {'seconds': 600.0, 'cooldown_group': f'{NS}:{cid}_conch'},
                'minecraft:tooltip_display': {'hidden_components': ['minecraft:instrument']}})

Item('siren_horn', 'minecraft:goat_horn', "Siren's Horn", 'epic', 'HORN', stack=1, data={'horn': 'siren'},
     desc=['Made from the Siren\'s Voice.'],
     ability=[ability('Lullaby', 'RIGHT CLICK', 'Mobs within 8 blocks are pulled', 'together in front of you and', 'stunned for 2 seconds.', '20 second cooldown.')],
     comps={'minecraft:instrument': f'{NS}:siren_horn',
            'minecraft:use_cooldown': {'seconds': 20.0, 'cooldown_group': f'{NS}:siren_horn'},
            'minecraft:tooltip_display': {'hidden_components': ['minecraft:instrument']}})

# =============================================================== movement items
Item('dolphin_fin', MISC_BASE, 'Dolphin Fin', 'rare', 'MOVEMENT', stack=1, glint=False,
     ability=[ability('Fin Dash', 'SNEAK', 'Hold in your offhand. While', 'swimming, tap sneak to dash', 'forward. 3s cooldown.')],
     comps={'minecraft:enchantments': {'ip:fin_dash': 1},
            'minecraft:tooltip_display': {'hidden_components': ['minecraft:enchantments']}})
Item('bubble_charm', MISC_BASE, 'Bubble Charm', 'rare', 'MOVEMENT', stack=1, glint=False,
     ability=[ability('Bubble Jump', 'JUMP', 'Hold in your offhand. Press jump', 'in mid-air while in or near water', 'to jump again.')],
     comps={'minecraft:enchantments': {'ip:bubble_jump': 1},
            'minecraft:tooltip_display': {'hidden_components': ['minecraft:enchantments']}})
Item('riptide_feather', MISC_BASE, 'Riptide Feather', 'rare', 'MOVEMENT', stack=16, glint=False,
     ability=[ability('Riptide Burst', 'HOLD RIGHT CLICK', 'Launches you the way you look,', 'like Riptide, even without rain.', 'Uses up one feather.')],
     comps={'minecraft:enchantments': {'ip:riptide_burst': 1},
            'minecraft:tooltip_display': {'hidden_components': ['minecraft:enchantments']},
            'minecraft:consumable': {'consume_seconds': 3600.0, 'animation': 'trident',
                                     'has_consume_particles': False,
                                     'sound': 'minecraft:intentionally_empty'}})
Item('kraken_ink', 'minecraft:lingering_potion', 'Kraken Ink Bottle', 'legendary', 'THROWABLE', stack=16,
     desc=['Only found in an Abyssal Coffer.'],
     ability=[ability('Ink Cloud', 'RIGHT CLICK', 'Throw it to cover an area in ink.', 'Mobs inside are blinded, slowed,', 'weakened and Drenched for 6s.')],
     comps={'minecraft:potion_contents': {'custom_color': 1315880, 'custom_effects': [
         {'id': 'minecraft:blindness', 'amplifier': 0, 'duration': 120},
         {'id': 'minecraft:slowness', 'amplifier': 2, 'duration': 120},
         {'id': 'minecraft:weakness', 'amplifier': 1, 'duration': 120}]},
         'minecraft:tooltip_display': {'hidden_components': ['minecraft:potion_contents']}})

# =============================================================== the Fisher's Almanac (right click opens it)
Item('almanac', 'minecraft:carrot_on_a_stick', "Fisher's Almanac", 'special', 'GUIDE', stack=1, model='flat',
     data={'book': '1'}, glint=False,
     desc=['Everything about fishing in this', 'world: the Tide, the Struggle,', 'Conches, recipes and a Bestiary.'],
     ability=[ability('Read', 'RIGHT CLICK', 'Opens the Almanac.')],
     extra_lore=[line(('Lost it? Craft a book with a raw cod,', 'dark_gray')),
                 line(('or type /trigger ip.menu set 10', 'dark_gray'))],
     comps=dict({'minecraft:unbreakable': {}}, **HIDE_GEAR))

# =============================================================== guide book model only
Item('sea_book', 'minecraft:enchanted_book', 'Sea Enchantment', 'rare', 'BOOK', model='flat')

# =============================================================== props (never given to players)
PROPS = ['brinebeard_hat', 'anchor', 'cannonball', 'pirate_bandana', 'sea_walker_hood', 'ink_hood',
         'diver_helmet', 'barnacle_crown', 'boss_lantern']

# =============================================================== v0.8: cut (old copies turn into Relic Shards, see weapon/retire)
CUT = ['calling_vitality', 'calling_hunt', 'calling_shell', 'calling_current', 'calling_fortune',
       'trident_offering']
for _c in CUT:
    ITEMS.pop(_c)
