"""The Fisher's Almanac (dialog pages), the Bestiary and the menu trigger. Also Sea Chest loot."""
from core import NS, js, t, snbt
from items import ITEMS, CALLINGS, PEARLS
from sys_items import stack
from sys_creatures import C, book, item, vitem
from sys_bosses import BOSSES

BACK = {'label': t('← Back', 'gold'), 'width': 120,
        'action': {'type': 'minecraft:show_dialog', 'dialog': 'ip:almanac/main'}}


def txt(*lines):
    """Lines of (text, color[, bold]) tuples or plain strings joined with newlines."""
    out = []
    for i, ln in enumerate(lines):
        nl = '\n' if i < len(lines) - 1 else ''
        if isinstance(ln, str):
            out.append({'text': ln + nl, 'color': 'gray'})
        else:
            parts = list(ln)
            for j, p in enumerate(parts):
                d = {'text': p[0] + (nl if j == len(parts) - 1 else ''), 'color': p[1]}
                if len(p) > 2 and p[2]:
                    d['bold'] = True
                out.append(d)
    return {'text': '', 'extra': out}


def msg(content, width=320):
    return {'type': 'minecraft:plain_message', 'width': width, 'contents': content}


def item_body(iid, desc):
    return {'type': 'minecraft:item', 'item': stack(iid), 'show_tooltip': True, 'show_decorations': False,
            'description': {'contents': t(desc, 'gray'), 'width': 280}}


def page(dp, name, title, body):
    dp.json(f'data/{NS}/dialog/almanac/{name}.json', {
        'type': 'minecraft:notice', 'title': t(title, 'dark_aqua', bold=True), 'body': body, 'action': BACK})


MAIN_BUTTONS = [
    ('Getting Started', 'start', 'aqua'), ('The Tide', 'tide', 'aqua'),
    ('The Struggle', 'struggle', 'aqua'), ('Conches', 'conches', 'aqua'),
    ('Shoreline Gear', 'gear1', 'green'), ('Reef Gear', 'gear2', 'blue'),
    ('Abyss Gear', 'gear3', 'dark_purple'), ('Tempest Gear', 'gear4', 'gold'),
    ('Endgame Weapons', 'endgame', 'light_purple'), ('Altar of Poseidon', 'altar', 'aqua'),
    ('Poseidon Gear', 'gear5', 'aqua'), ('Rod Weapons & Movement', 'weapons', 'red'),
    ('Equipment Slots', 'equipment', 'yellow'),
    ('Stats & Enchants', 'stats', 'light_purple'), ('Sea Chests', 'chests', 'gold'),
    ('Callings of the Sea', 'callings', 'light_purple'), ('Bosses', 'bosses', 'red'),
    ('Drops for Other Skills', 'other', 'green'), ('Tidal Waves & Pearls', 'tidal', 'dark_aqua'),
]


def build(dp):
    actions = []
    for label, pid, col in MAIN_BUTTONS:
        actions.append({'label': t(label, col), 'width': 150,
                        'action': {'type': 'minecraft:show_dialog', 'dialog': f'ip:almanac/{pid}'}})
    actions += [
        {'label': t('Bestiary', 'dark_green', bold=True), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 7'}},
        {'label': t('My Equipment', 'gold', bold=True), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 1'}},
        {'label': t('My Stats', 'gold', bold=True), 'width': 150, 'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 6'}},
        {'label': t('Bite Alert: Loud / Quiet / Off', 'yellow'), 'width': 150,
         'tooltip': t('Switches the !!! title and sound you get when a fish bites.', 'gray'),
         'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 8'}},
    ]
    dp.json(f'data/{NS}/dialog/almanac/main.json', {
        'type': 'minecraft:multi_action',
        'title': t("Fisher's Almanac", 'gold', bold=True),
        'body': [msg(txt('Everything you need to know about fishing here.',
                         'Pick a page. Your own stats, equipment and the Bestiary are at the bottom.'))],
        'columns': 2, 'actions': actions,
        'exit_action': {'label': t('Close'), 'width': 150}})

    page(dp, 'start', 'Getting Started', [msg(txt(
        (('1. ', 'gold'), ('Craft ', 'gray'), ('Enchanted Raw Cod', 'green'), (' from 9 raw cod.', 'gray')),
        (('2. ', 'gold'), ('Craft a ', 'gray'), ('Driftwood Rod', 'green'), (': 3 Enchanted Raw Cod and 2 string,', 'gray')),
        '    shaped like a fishing rod.',
        (('3. ', 'gold'), ('Fish in any water. Hold the rod to see your ', 'gray'), ('Tide', 'aqua'), (' meter.', 'gray')),
        (('4. ', 'gold'), ('Sea creatures', 'aqua'), (' bite more often as the Tide rises. Kill them', 'gray')),
        '    for materials, enchanted books and movement items.',
        (('5. ', 'gold'), ('1 in 5 sea creature catches', 'gold', True), (' is a boss of your rod tier:', 'gray')),
        (('    ', 'gray'), ('Brinebeard', 'red'), (' (Driftwood Rod), ', 'gray'), ('The Coral Matriarch', 'red'), (' (Coral Rod)', 'gray')),
        (('    and more. ', 'gray'), ('Full Tide', 'gold', True), (' brings a ', 'gray'), ('Tidal Wave', 'dark_aqua', True), ('.', 'gray')),
        (('6. ', 'gold'), ("Brinebeard's Hooks", 'blue'), (' craft the ', 'gray'), ('Coral Rod', 'blue'), (', which opens the Reef.', 'gray')),
        (('    The ', 'gray'), ('Living Coral Heart', 'dark_purple'), (' crafts the ', 'gray'), ('Abyssal Rod', 'dark_purple'), (', which opens the Abyss.', 'gray')),
        '',
        (('Custom gear never breaks. Vanilla rods still work, but they', 'dark_gray'),),
        (('do not build Tide or catch sea creatures.', 'dark_gray'),),
    ))])
    page(dp, 'tide', 'The Tide', [msg(txt(
        (('Every catch', 'aqua'), (' with a custom rod raises your Tide (+40 Driftwood,', 'gray')),
        '  +34 Coral, +30 Abyssal, +26 Stormcaller Rod, then +Tide Gain %).',
        (('Catch Streak:', 'aqua'), (' each catch within 30s of the last adds +5 more (up to +25).', 'gray')),
        (('Killing sea creatures', 'aqua'), (' raises it more: +60 Shoreline, +75 Reef,', 'gray')),
        '  +90 Abyss, +105 Tempest, +180 rare creatures, +22 per Brine Squid.',
        (('Tide Tonic:', 'aqua'), (' drink for +150 Tide (one a minute).', 'gray')),
        (('Tide Gain:', 'aqua'), (' rods, Shell Necklace, Kelp Cloak, Tide Pearls, Deep Pull.', 'gray')),
        '',
        (('Low', 'gray'), (' 0  →  ', 'dark_gray'), ('Rising', 'aqua'), (' 250  →  ', 'dark_gray'), ('High', 'blue'),
         (' 500  →  ', 'dark_gray'), ('Surging', 'dark_aqua'), (' 750  →  ', 'dark_gray'), ('FULL', 'gold', True), (' 1000', 'dark_gray')),
        'Each stage adds +2% Sea Creature Chance and makes rare creatures,',
        'trophy fish and great chests more likely.',
        '',
        (('Full Tide:', 'gold', True), (' your next catch brings a Tidal Wave (30 sea creatures,', 'gray')),
        '  the Wave Warden, then a Tideborn boss). It uses up the Tide.',
        (('Bosses:', 'red', True), (' 1 in 5 sea creature catches is one of your rod’s two', 'gray')),
        '  bosses (now and then one from the tier below), with a Struggle first.',
        (('Low tide:', 'gray', True), (' after 90 seconds without catching or killing, your', 'gray')),
        '  Tide drains 3 per second (Kelp Cloak: 1, Pearl of the Abyss: never).',
        '  Full Tide never drains.',
    ))])
    page(dp, 'struggle', 'The Struggle', [msg(txt(
        (('Rare creatures, trophy fish and bosses fight back.', 'aqua'),),
        'A tension bar appears above your hotbar:',
        (('  Hold SNEAK', 'yellow', True), (' to reel in (tension goes up).', 'gray')),
        (('  Let go', 'yellow', True), (' to give line (tension goes down).', 'gray')),
        'Keep the marker inside the green zone. The zone thrashes around,',
        'so follow it. The lower bar fills while you are in the zone.',
        '',
        (('Too much tension', 'red'), (' (marker hits the right end): the line snaps.', 'gray')),
        (('No tension', 'gold'), (' for 1.5 seconds: it slips off. 40 second limit.', 'gray')),
        '',
        (('Win:', 'green', True), (' rare creatures come up at 75% health, trophy fish', 'gray')),
        '  give bonus treasure and +100 Tide, bosses start at 80% health.',
        (('Lose:', 'red', True), (' rare catches get away (-50 Tide). A boss still comes,', 'gray')),
        '  but at full health.',
        (('Struggle Zone', 'green'), (' makes the green zone wider (Coral Rod +15%,', 'gray')),
        "  Abyssal Rod +25%, Angler's Pendant +25%, Siren's Pendant +40%).",
    ))])
    page(dp, 'conches', 'Conches', [
        msg(txt('Blow a conch to change the sea for the whole server for 5 minutes.',
                'Only one conch rules at a time: the newest one wins.',
                'Each conch has a 10 minute cooldown.')),
        item_body('calm_conch', '4 Enchanted Raw Cod around a Nautilus Shell. Clear skies, +20% Tide Gain and +5% Treasure Chance.'),
        item_body('moon_conch', '4 Enchanted Ink Sacs around a Nautilus Shell. Midnight, +5% Sea Creature Chance, rare creatures twice as often, and Abyss creatures bite more.'),
        item_body('storm_conch', "2 Brinebeard's Hooks and 2 Reef Scales around a Nautilus Shell. A thunderstorm, and the Tide fills twice as fast."),
    ])
    page(dp, 'gear1', 'Shoreline Gear (Tier 1)', [
        msg(txt('Made from Enchanted Raw Cod (9 raw cod) and Tangled Kelp',
                '(Sea Walkers, Brine Squids, Ink Spitters).')),
        item_body('driftwood_rod', '3 Enchanted Raw Cod + 2 String, like a fishing rod. Catches Shoreline creatures. Bosses: Brinebeard or Old Mossback.'),
        item_body('shoreline_chestplate', 'Shoreline Armor: Enchanted Raw Cod in the usual armor shapes. Full set: Water Breathing, swim 30% faster.'),
        item_body('kelp_whip', '3 Enchanted Raw Cod (diagonal) + 3 Tangled Kelp down the right side.'),
        item_body('driftwood_trident', '3 Enchanted Raw Cod across the top, 2 Tangled Kelp down the middle. Throws tridents. A plain Trident is 3 Diamonds over 3 Iron Ingots, plus 1 Iron Ingot below.'),
        item_body('shell_necklace', '4 String around a Nautilus Shell (string top, sides; shell bottom).'),
        item_body('kelp_cloak', '7 Tangled Kelp around 1 Enchanted Raw Cod (open top middle).'),
        item_body('rope_belt', '5 String around 1 Enchanted Raw Cod (two rows).'),
        item_body('coral_bracelet', '4 live corals or coral fans around 1 Enchanted Raw Cod.'),
        item_body('mossback_belt', 'Tangled Kelp, Mossback Shell, Tangled Kelp over Enchanted Raw Cod, Mossback Shell, Enchanted Raw Cod. Shells: Old Mossback.'),
    ])
    page(dp, 'gear2', 'Reef Gear (Tier 2)', [
        msg(txt("Made from Enchanted Raw Salmon (9 raw salmon), Brinebeard's Hooks,",
                'Reef Scales (Reef creatures) and the Living Coral Heart (Coral Matriarch).')),
        item_body('coral_rod', "3 Enchanted Raw Salmon + 1 Brinebeard's Hook + 1 String. Catches Reef creatures. Bosses: The Coral Matriarch or the Venomfin."),
        item_body('reef_chestplate', 'Reef Armor: Enchanted Raw Salmon and Reef Scales, one Living Coral Heart per piece. Full set: Conduit Power.'),
        item_body('brine_cannon', "Enchanted Raw Cod on top; Brinebeard's Hook, Enchanted Raw Cod, Brinebeard's Hook across the middle; Tangled Kelp below."),
        item_body('bubble_wand', "Enchanted Prismarine Shard top-right, Brinebeard's Hook in the middle, Enchanted Raw Salmon bottom-left."),
        item_body('coral_polespear', 'Living Coral Heart top-right; Reef Scale, Enchanted Raw Salmon, Reef Scale across the middle; Enchanted Raw Salmon bottom-left.'),
        item_body('angler_pendant', '3 String + 1 Enchanted Prismarine Shard + 1 Reef Scale.'),
        item_body('reef_cloak', '7 Reef Scales around 1 Enchanted Raw Salmon.'),
        item_body('anchor_belt', '3 Iron Ingots over 2 Reef Scales and 1 Enchanted Raw Salmon.'),
        item_body('ink_bracelet', '2 Enchanted Ink Sacs, 2 Reef Scales, 1 Enchanted Prismarine Shard.'),
        item_body('venom_necklace', 'String, Reef Scale, String on top; a Reef Scale each side; a Venom Spine below. Spines: The Venomfin.'),
    ])
    page(dp, 'gear3', 'Abyss Gear (Tier 3)', [
        msg(txt('Made from Enchanted Prismarine Shards, the Living Coral Heart,',
                "and the Siren Queen's Siren Scales and Siren's Voice.")),
        item_body('abyssal_rod', '3 Enchanted Prismarine Shards + 1 Living Coral Heart + 1 String. Catches Abyss creatures, and what it pulls up drops more. Bosses: The Siren Queen or Gloomjaw.'),
        item_body('abyssal_chestplate', 'Abyssal Armor: Enchanted Prismarine Shards and Siren Scales (10 scales for the set). +2 hearts. Full set: Night Vision, Darkness and Blindness wear off.'),
        item_body('siren_chord', "2 Enchanted Prismarine Shards + 1 Siren's Voice + 2 Siren Scales, like a rod."),
        item_body('abyssal_geyser', 'Not crafted: Deep Lurkers and Drowned Bellringers drop it.'),
        item_body('anchor_mace', "Glow Gland, Block of Iron, Glow Gland across the top; Siren's Voice in the middle; Enchanted Ink Sac below."),
        item_body('siren_horn', "1 Siren's Voice over 2 Enchanted Prismarine Shards and a Nautilus Shell."),
        item_body('siren_pendant', '4 String around 1 Siren Scale, 1 Enchanted Prismarine Shard below.'),
        item_body('abyssal_cloak', '4 Enchanted Prismarine Shards, 3 Siren Scales and 1 Enchanted Ink Sac.'),
        item_body('glow_gland', 'Not crafted: Abyss creatures drop it. Offhand: Night Vision.'),
        item_body('gloom_cloak', '4 Enchanted Prismarine Shards, 2 Gloom Lures, 1 Enchanted Ink Sac, 1 Siren Scale. Lures: Gloomjaw.'),
    ])
    page(dp, 'gear4', 'Tempest Gear (Tier 4)', [
        msg(txt("The Stormcaller Rod is made from the Siren Queen's drops. The rest",
                'needs Storm Cores (Tempest creatures) and the Leviathan\'s drops.')),
        item_body('stormcaller_rod', "2 Enchanted Prismarine Shards + 1 Siren's Voice + 1 Siren Scale + 1 String. Catches Tempest creatures. During a Storm Conch: +20% more Sea Creature Chance. Bosses: The Leviathan or Thunderhide."),
        item_body('tempest_chestplate', 'Tempest Armor: Leviathan Scales and Storm Cores (21 scales, 6 cores for the set). +3 hearts. Full set: lightning from Tempest creatures and the Leviathan cannot hurt you, and what you fish up is struck for 15% of its health.'),
        item_body('stormlash', '2 Storm Cores + 2 Enchanted Prismarine Shards + 1 Siren Scale, like a rod. Chain Lightning: 11 blocks, 12 damage, jumps to 4 more mobs.'),
        item_body('leviathan_pendant', '3 Storm Cores around 1 Leviathan Scale, 1 Siren\'s Voice below. +8% Sea Creature Chance, +50% Struggle Zone.'),
        item_body('storm_belt', '3 Storm Cores over 2 Leviathan Scales and 1 Iron Ingot. +5% Treasure, +8% Sea Ward, +50% Knockback Resistance.'),
        item_body('storm_core', 'Dropped by Thunder Squids, Storm Riders, Tempest Eels and the Maelstrom Kraken.'),
        item_body('manta_bracelet', '4 Storm Cores around 1 Manta Wing and 1 Phantom Membrane (two rows). Wings: Thunderhide.'),
    ])
    page(dp, 'endgame', 'Endgame Weapons', [
        msg(txt('Two weapons cut from the Leviathan. Both hit everything, but their',
                'abilities only do part of their damage to bosses, so no boss melts.')),
        item_body('undertow', "Leviathan Fang over 1 Storm Core over 1 Siren's Voice (a polespear). Rip Current (RIGHT CLICK): ride 8 blocks forward, stopping at walls; a wave hits every mob within 5 blocks for 15 (bosses take a quarter), heals 2 hearts and gives 2 hearts of Absorption (heal once per 2s). 0.6s cooldown."),
        item_body('squall_trident', '3 across the top: Trident Shard, Storm Core, Trident Shard; then 2 Leviathan Scales down the middle. Squall Volley (HOLD RIGHT CLICK): twin homing tridents, 10 a second, 8 damage each (bosses take half). They bend toward the nearest mob.'),
        item_body('leviathan_fang', 'The Leviathan drops one about 1 time in 4.'),
        item_body('trident_shard', 'The Leviathan always drops one (sometimes two); the Maelstrom Kraken rarely.'),
    ])
    page(dp, 'altar', 'The Altar of Poseidon', [
        msg(txt((('Build it yourself, in water:', 'aqua', True),),
                (('1. ', 'yellow'), ('A 5x5 floor of ', 'gray'), ('Dark Prismarine', 'dark_aqua'), ('.', 'gray')),
                (('2. ', 'yellow'), ('One ', 'gray'), ('Prismarine', 'aqua'), (' block on the middle, a ', 'gray'), ('Conduit', 'aqua'), (' on top.', 'gray')),
                (('3. ', 'yellow'), ('A ', 'gray'), ('Sea Lantern', 'white'), (' pillar 3 blocks tall on each corner of the floor.', 'gray')),
                (('4. ', 'yellow'), ('The Conduit must be underwater (or out in the rain).', 'gray')),
                (('5. ', 'yellow'), ('Throw a ', 'gray'), ('Trident Offering', 'gold'), (' (press Q) at the Conduit.', 'gray')),
                '',
                (('Poseidon rises with 1000 HP, takes half of every hit, and has three phases:', 'gray'),),
                (('Lord of the Sea: ', 'gold', True), ('Trident Volley (leave the lines), Tidal Ring', 'gray')),
                '  (get out of the ring; he is Spent after it), Trident Rain.',
                (('Call of the Deep', 'gold', True), (' (66%): he raises the servants of each fallen', 'gray')),
                '  boss in turn. A tide shield blocks most damage until they are all down.',
                (('Wrath', 'gold', True), (' (33%): Wrath of Heaven (lightning under everyone)', 'gray')),
                '  and Maelstrom (he drags you in; run out of the ring). His hits Drench you.',
                '',
                (('The altar rests for 10 minutes after each summon.', 'dark_gray'),))),
        item_body('trident_offering', '1 Trident Shard on top, Leviathan Scale, Trident, Leviathan Scale in the middle, 1 Leviathan Scale below.'),
    ])
    page(dp, 'gear5', 'Poseidon Gear', [
        msg(txt("Crafted from Poseidon's Crest and Tidal Essence. Only Poseidon drops them.")),
        item_body('poseidon_rod', "3 Tidal Essence and 1 Poseidon's Crest like a rod, with String. Fastest bites, +25% Sea Creature Chance, and Full Tide gives you Strength II for 10 seconds."),
        item_body('poseidon_chestplate', "Poseidon Armor: Tidal Essence with a Crest in each piece (19 essence, 5 crests). +10% Sea Creature Chance a piece, +8 hearts in all. Tidebound (full set): in water or rain, Strength I, Regeneration I and Dolphin's Grace, and a catch that gets away never costs Tide."),
        item_body('crown_of_poseidon', 'A rare drop from Poseidon. Conduit Power everywhere. Counts as the Poseidon Helmet for Tidebound.'),
        item_body('twin_tides', "Two Anchor Maces in the top corners; Tidal Essence, Poseidon's Crest, Tidal Essence below."),
        item_body('poseidon_trident', "Crest on top, Tidal Essence + Trident + Tidal Essence, Tidal Essence below. Wrath of the Sea (RIGHT CLICK): 3 spectral tridents that call lightning where they hit. Tidal Wave (SNEAK + RIGHT CLICK): a 14 block wave that hits, knocks back and Drenches every mob. Bosses take a third."),
    ])
    page(dp, 'weapons', 'Rod Weapons & Movement', [
        msg(txt((('RIGHT CLICK', 'yellow', True), (' fires a lash that hits every mob in a line.', 'gray')),
                (('LEFT CLICK', 'yellow', True), (' is a long reach strike that pierces the line.', 'gray')),
                'Lashes deal extra damage to sea creatures with Sea Slayer and',
                'Tidebreaker. Rod Weapon Cooldown makes lashes recharge faster.')),
        item_body('kelp_whip', 'Kelp Lash: 8 blocks, 7 damage, slows.'),
        item_body('brine_cannon', 'Pressure Jet: 10 blocks, 10 damage, Drenches (+20% rod weapon damage, -4 armor) and blows mobs back.'),
        item_body('coral_polespear', 'Coral Thrust: 6 blocks, 13 damage, chains to 3 more mobs. Left click reaches 7 blocks.'),
        item_body('abyssal_geyser', 'Geyser Blast: 14 blocks, 21 damage to every mob in the line, then an ink cloud that slows and weakens.'),
        item_body('siren_chord', 'Sound Wave: a cone 8 blocks ahead, 9 damage to all, knockback, heals you per mob hit.'),
        item_body('siren_horn', 'Pulls mobs within 8 blocks together and stuns them for 2s. 20s cooldown.'),
        item_body('dolphin_fin', 'Offhand. Tap sneak while swimming to dash.'),
        item_body('bubble_charm', 'Offhand. Jump again in mid-air near water.'),
        item_body('riptide_feather', 'Hold right click to launch. Uses one feather.'),
    ])
    page(dp, 'equipment', 'Equipment Slots', [
        msg(txt('You have 4 extra slots: Necklace, Cloak, Belt and Bracelet.',
                (('Right click', 'yellow', True), (' a piece to wear it. If the slot was full, the old piece', 'gray')),
                'comes back to you. Open My Equipment from the main page to see',
                'what you wear and take pieces off. Their stats add to your armor.')),
        item_body('shell_necklace', 'Necklace, early: +3% Sea Creature Chance, +10% Tide Gain.'),
        item_body('angler_pendant', "Necklace, mid: +5% Sea Creature Chance, +25% Struggle Zone."),
        item_body('siren_pendant', "Necklace, Abyss: +6% Sea Creature Chance, +40% Struggle Zone."),
        item_body('kelp_cloak', 'Cloak, early: +10% Tide Gain, Tide drains only 1 per second.'),
        item_body('reef_cloak', 'Cloak, mid: +10% Sea Ward, Night Vision underwater.'),
        item_body('abyssal_cloak', 'Cloak, Abyss: +12% Sea Ward, Night Vision everywhere, no Darkness.'),
        item_body('rope_belt', 'Belt, early: +3% Treasure Chance.'),
        item_body('anchor_belt', 'Belt, mid: +4% Treasure Chance, +50% Knockback Resistance.'),
        item_body('coral_bracelet', 'Bracelet, early: +5% Sea Ward.'),
        item_body('ink_bracelet', 'Bracelet, mid: rod weapon cooldowns 15% shorter.'),
        item_body('mossback_belt', 'Belt, early: +8% Sea Ward, +5% Tide Gain, +50% Knockback Resistance.'),
        item_body('venom_necklace', 'Necklace, Reef: +5% Sea Creature Chance; sea creatures that hit you are poisoned.'),
        item_body('gloom_cloak', 'Cloak, Abyss: +10% Sea Ward, +3% Sea Creature Chance; nearby sea creatures glow.'),
        item_body('manta_bracelet', 'Bracelet, Tempest: 10% shorter cooldowns, +6% Sea Ward; sneak in the air to glide.'),
    ])
    page(dp, 'stats', 'Stats & Enchants', [msg(txt(
        (('Sea Creature Chance', 'dark_aqua'), (': chance a catch is a sea creature (max 60%).', 'gray')),
        (('Tide Gain', 'aqua'), (': more Tide from catches and kills.', 'gray')),
        (('Treasure Chance', 'gold'), (': chance to fish up a Sea Chest (2% base).', 'gray')),
        (('Sea Ward', 'blue'), (': take less damage from sea creatures and bosses (max 80%).', 'gray')),
        (('Sea Slayer', 'red'), (': more damage near sea creatures, and lashes hit them harder.', 'gray')),
        (('Struggle Zone', 'green'), (': a wider green zone in the Struggle.', 'gray')),
        (('Rod Weapon Cooldown', 'light_purple'), (': lashes recharge faster (max 50%).', 'gray')),
        '',
        (('Fishing books', 'gold', True), (' (from sea creatures, chests and bosses):', 'gray')),
        "  Angler's Call I-V: +1% Sea Creature Chance per level (rods)",
        '  Deep Pull I-III: +8% Tide Gain per level (rods)',
        '  Sunken Riches I-III: +1% Treasure Chance per level (rods)',
        '  Tidebreaker I-V: +1.5 damage to sea creatures per level (weapons, rod weapons)',
        '  Brine Skin I-IV: blocks damage from sea creatures (armor)',
        '  Current I-III: faster swimming (boots)',
        (('Chest-only books', 'gold', True), (' (Sea Chests and Tidal Caches):', 'gray')),
        '  Treasure Sense I-III: +2% Treasure Chance per level (helmet)',
        '  Chest Magnet I-II: better chests when you fish one up (chestplate)',
        '  Bountiful I-II: 15% per level for a sea creature to drop everything twice (weapons)',
        '  Seastride I-II: faster swimming and longer breath (leggings)',
        'Apply them with an anvil, like any enchanted book.',
    ))])
    page(dp, 'chests', 'Sea Chests', [
        msg(txt('Sometimes a catch is a chest instead of a fish (2% + Treasure Chance).',
                'A higher Tide makes better chests more likely. Right click to open.')),
        item_body('sea_chest', 'Materials, enchanted materials, Sea Salt, books, and rarely an early weapon.'),
        item_body('great_sea_chest', 'Better books, equipment, movement items, sometimes a weapon or a Calling of the Sea.'),
        item_body('will_of_ocean', 'Always a Calling of the Sea, a chance at a chest-only item, and a 30% chance at a weapon.'),
        item_body('tidal_cache', 'From the Wave Warden: Booster Pearls, chest-only books, top materials.'),
        item_body('tidewalker_boots', 'Chest-only: sneak to walk on water.'),
        item_body('pearl_abyss', 'Chest-only: your Tide never drains.'),
        item_body('mermaid_comb', 'Chest-only: lashes heal you.'),
        item_body('kraken_ink', 'Chest-only: a cloud that blinds and Drenches mobs.'),
    ])
    page(dp, 'tidal', 'Tidal Waves & Pearls', [
        msg(txt((('Tidal Wave', 'dark_aqua', True), (': your catch at Full Tide (and rarely, about 1 in 150,', 'gray')),
                'at Tide stage 3). The whole server is warned. Three waves of your',
                "rod tier's sea creatures (8, 10, then 12 with the Wave Warden), then a",
                (('Tideborn', 'gold', True), (" boss: your tier's boss with half again its health,", 'gray')),
                (('hitting harder. It drops a ', 'gray'), ('Tideborn Pearl', 'gold', True), ('. Win for a ', 'gray'), ('Tidal Cache', 'dark_aqua', True), ('.', 'gray')),
                'If nobody stays near, the wave recedes.',
                (('Cleared boss tiers', 'aqua', True), (' make your waves better: tier 1 +15% wave chance,', 'gray')),
                '  tier 2 +1 Cache roll, tier 3 double creature loot, tier 4 +15% and',
                '  +1 roll, Poseidon: the Tide Sovereign replaces the Warden.',
                (('Wave Warden: ', 'aqua', True), ('back off from its small ring; when the wide ring of foam', 'gray')),
                'rolls out, the safe spot (green) is right next to it.',
                '',
                (('Booster Pearls', 'light_purple', True), (': set up to 3 into one item.', 'gray')),
                'Hold the pearl in your main hand and the gear in your off hand, then',
                'right click. They stay in the item for good.')),
    ] + [item_body(f'boost_{k}', v[3] + (' (weapons, rods, tools)' if v[4] else ' (any gear)'))
         for k, v in PEARLS.items()])
    page(dp, 'callings', 'Callings of the Sea', [
        msg(txt('Permanent buffs. Up to 5 of each. You keep them when you die.',
                'Found in Great Sea Chests (sometimes), Will of the Ocean chests (always),',
                'rare creatures and bosses (rarely). My Stats shows yours.'))] + [
        item_body(f'calling_{cid}', ' '.join(d)) for cid, _, d in CALLINGS] + [
        item_body('heart_of_deep', 'Eat for +1 permanent heart, up to 5. Rare boss and creature drop.')])
    page(dp, 'bosses', 'Bosses', [msg(txt(
        (('1 in 5 sea creature catches is a boss: win (or lose) the Struggle', 'gray'),),
        (('and it comes up. Bosses hit hard: bring armour with Sea Ward.', 'gray'),),
        (('Every attack is shown first: ', 'gray'), ('red circles', 'red'), (' on the ground fill up', 'gray')),
        (('until they hit, ', 'gray'), ('red lines', 'red'), (' show charges and cannon shots.', 'gray')),
        'The attack name appears on screen. Step out before the fill is full.',
        (('Openings:', 'gold', True), (' after some attacks a boss is stuck for a few seconds and', 'gray')),
        '  takes double damage. Hit it then!',
        'Everyone who hits the boss gets their own loot.',
        '',
        (('Brinebeard', 'red', True), (' (Driftwood Rod, 250 HP): Anchor Drop, Cannon Volley,', 'gray')),
        '  and below half health, Boarding Party. Drops 2-4 Brinebeard’s Hooks.',
        (('The Coral Matriarch', 'red', True), (' (Coral Rod, 450 HP): Coral Spikes, Reef Barrage,', 'gray')),
        '  and below 60%: Coral Wall (traps you, then she is exhausted) and her Guard.',
        '  Drops the Living Coral Heart.',
        (('The Siren Queen', 'red', True), (' (Abyssal Rod, 600 HP) floats over the water:', 'gray')),
        "  Siren's Song (HOLD SNEAK or be dragged in; she is Breathless after),",
        '  Crystal Volley, Tidal Shriek, and below half health her Chorus of',
        "  Siren Thralls. Drops Siren Scales and the Siren's Voice.",
        (('The Leviathan', 'red', True), (' (Stormcaller Rod, 1000 HP), a sea serpent. Hit its body', 'gray')),
        '  anywhere. Tidal Beam (leave the long line), Abyssal Roar (leave the ring',
        '  under it), Breach (it comes up under you; it is stunned after) and below',
        '  half health, Storm Call (lightning rings under everyone). Touching the',
        '  body hurts. Drops Leviathan Scales, and rarely a Fang or Trident Shard.',
        (('Poseidon', 'red', True), (' (Altar of Poseidon, 1000 HP, half damage), the last boss. See the', 'gray')),
        '  Altar page. Bring friends or a full Tempest set.',
        '',
        (('If everyone leaves for a minute, the boss swims away.', 'dark_gray'),),
    ))])
    page(dp, 'other', 'Drops for Other Skills', [
        item_body('sea_salt', 'Eat for Haste I for 5 minutes: mine faster.'),
        item_body('kelp_essence', 'Use on a crop: grows every crop in a 3x3.'),
        item_body('tide_tonic', '3 Tangled Kelp, Enchanted Raw Cod and a Glass Bottle (makes 2). Drink: +150 Tide, one a minute.'),
        item_body('prismarine_core', 'Pickaxe in main hand, core in offhand, hold right click: +15% Mining Speed.'),
        item_body('shark_tooth', 'Sword or axe in main hand, tooth in offhand, hold right click: +2 damage.'),
        item_body('heart_of_deep', '+1 permanent heart (up to 5).'),
        item_body('glow_gland', 'Hold in your offhand for Night Vision: caves and deep water.'),
    ])

    # ---------------------------------------------------------------- Bestiary
    for cid, c in C.items():
        if not c['bestiary']:
            continue
        lo = c['lore']
        dp.json(f'data/{NS}/dialog/bestiary/{cid}.json', {
            'type': 'minecraft:notice', 'title': t(c['name'], 'gold' if c['rare'] else 'aqua', bold=True),
            'body': [msg(txt((('Health: ', 'gray'), (f'{c["hp"]}❤', 'red')),
                             (('Found: ', 'gray'), (lo['where'], 'aqua')),
                             (('Drops: ', 'gray'), (lo['drops'], 'green')),
                             (('Tip: ', 'gray'), (lo['tip'], 'yellow'))))],
            'action': {'label': t('← Bestiary', 'gold'), 'width': 120,
                       'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 7'}}})
        dp.adv(f'bestiary/{cid}', {'criteria': {'k': {'trigger': 'minecraft:player_killed_entity', 'conditions': {
            'entity': {'type': 'minecraft:entity_properties', 'entity': 'this',
                       'predicate': {'minecraft:entity_tags': {'any_of': [f'ip.c_{cid}']}}}}}}})
    boss_tips = {'brinebeard': ('1 in 5 sea creature catches with a Driftwood Rod', "2-4 Brinebeard's Hooks, Enchanted Raw Cod, chests, books",
                                'Dodge Anchor Drop, then hit him while his anchor is stuck.'),
                 'matriarch': ('1 in 5 sea creature catches with a Coral Rod', 'Living Coral Heart, Reef Scales, books, Callings (rare)',
                               'Stay out of the spike circles. After the Coral Wall falls she is exhausted.'),
                 'siren_queen': ('1 in 5 sea creature catches with an Abyssal Rod', "Siren Scales, Siren's Voice, Enchanted Prismarine, books",
                                 'Hold sneak while she sings, then hit her hard while she is Breathless.'),
                 'leviathan': ('1 in 5 sea creature catches with a Stormcaller Rod', 'Leviathan Scales, Storm Cores, Leviathan Fang and Trident Shard (rare), books',
                               'Its whole body can be hit. After a Breach it lies stunned: double damage.'),
                 'poseidon': ('A Trident Offering at the Altar of Poseidon', "Poseidon's Crest, Tidal Essence, Crown of Poseidon (rare), books, chests",
                              'Kill the servants to break his tide shield. Hit him hard while he is Spent.')}
    for bid, b in BOSSES.items():
        w, d, tip = b['tip'] if 'tip' in b else boss_tips[bid]
        dp.json(f'data/{NS}/dialog/bestiary/{bid}.json', {
            'type': 'minecraft:notice', 'title': t(b['name'], 'red', bold=True),
            'body': [msg(txt((('Health: ', 'gray'), (f'{b["hp"]}❤', 'red')),
                             (('Summoned by: ', 'gray'), (w, 'aqua')),
                             (('Drops: ', 'gray'), (d, 'green')),
                             (('Tip: ', 'gray'), (tip, 'yellow'))))],
            'action': {'label': t('← Bestiary', 'gold'), 'width': 120,
                       'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 7'}}})
        dp.adv(f'bestiary/{bid}', {'criteria': {'k': {'trigger': 'minecraft:impossible'}}})

    entries = [(cid, c['name'], c['rare']) for cid, c in C.items() if c['bestiary']] + \
              [(bid, b['name'], 'boss') for bid, b in BOSSES.items()]
    base = {'type': 'minecraft:multi_action', 'title': t('Bestiary', 'dark_green', bold=True),
            'body': [msg(txt('Kill a sea creature to unlock its page.'))],
            'columns': 2, 'actions': [],
            'exit_action': {'label': t('← Almanac', 'gold'), 'width': 150,
                            'action': {'type': 'minecraft:show_dialog', 'dialog': 'ip:almanac/main'}}}
    best = [f'data modify storage ip:tmp dlg set value {snbt(base)}']
    for eid, name, kind in entries:
        col = 'red' if kind == 'boss' else ('gold' if kind else 'aqua')
        unlocked = {'label': t(name, col), 'width': 150,
                    'action': {'type': 'minecraft:show_dialog', 'dialog': f'ip:bestiary/{eid}'}}
        locked = {'label': t('???', 'dark_gray'), 'width': 150, 'tooltip': t('Not discovered yet', 'gray'),
                  'action': {'type': 'minecraft:run_command', 'command': '/trigger ip.menu set 7'}}
        best.append(f'execute if entity @s[advancements={{ip:bestiary/{eid}=true}}] run data modify storage ip:tmp dlg.actions append value {snbt(unlocked)}')
        best.append(f'execute unless entity @s[advancements={{ip:bestiary/{eid}=true}}] run data modify storage ip:tmp dlg.actions append value {snbt(locked)}')
    best.append('function ip:menu/show with storage ip:tmp')
    dp.fn('guide/bestiary', best)

    # ---------------------------------------------------------------- opening and the menu trigger
    dp.fn('guide/open', [
        'scoreboard players add @s ip.opens 1',
        'dialog show @s ip:almanac/main',
        'playsound minecraft:item.book.page_turn player @s ~ ~ ~ 1 1',
    ])
    dp.fn('menu/dispatch', [
        'scoreboard players operation #m ip.t = @s ip.menu',
        'scoreboard players set @s ip.menu 0',
        'scoreboard players enable @s ip.menu',
        'execute if score #m ip.t matches 1 run return run function ip:menu/equipment',
        'execute if score #m ip.t matches 2 run return run function ip:eq/unequip_neck',
        'execute if score #m ip.t matches 3 run return run function ip:eq/unequip_cloak',
        'execute if score #m ip.t matches 4 run return run function ip:eq/unequip_belt',
        'execute if score #m ip.t matches 5 run return run function ip:eq/unequip_brace',
        'execute if score #m ip.t matches 6 run return run function ip:menu/stats',
        'execute if score #m ip.t matches 7 run return run function ip:guide/bestiary',
        'execute if score #m ip.t matches 8 run return run function ip:menu/alert_cycle',
        'execute if score #m ip.t matches 10 run return run function ip:guide/open',
    ])
    dp.fn('menu/alert_cycle', [
        'scoreboard players add @s ip.alert 1',
        'execute if score @s ip.alert matches 3.. run scoreboard players set @s ip.alert 0',
        f'execute if score @s ip.alert matches 0 run tellraw @s {js([t("Bite alert: ", "aqua"), t("LOUD", "green", bold=True), t(" (!!! title, sound and marker)", "gray")])}',
        f'execute if score @s ip.alert matches 1 run tellraw @s {js([t("Bite alert: ", "aqua"), t("QUIET", "yellow", bold=True), t(" (sound and marker, no title)", "gray")])}',
        f'execute if score @s ip.alert matches 2 run tellraw @s {js([t("Bite alert: ", "aqua"), t("OFF", "red", bold=True), t(" (only the !!! marker over the bobber)", "gray")])}',
        'playsound minecraft:ui.button.click player @s ~ ~ ~ 0.6 1.2',
    ])
    chest_loot(dp)


# ====================================================================== Sea Chest loot
def chest_loot(dp):
    def p(entries, rolls=1, chance=None):
        d = {'rolls': rolls, 'entries': entries}
        if chance is not None:
            d['condition'] = {'type': 'minecraft:random_chance', 'chance': chance}
        return d

    def w(e, weight):
        e = dict(e)
        e['weight'] = weight
        return e

    def vbook(ench, lvl, weight):
        return {'type': 'minecraft:item', 'name': 'minecraft:enchanted_book', 'weight': weight, 'modifier': {
            'type': 'minecraft:set_components', 'components': {'minecraft:stored_enchantments': {f'minecraft:{ench}': lvl}}}}

    calling = {'type': 'minecraft:loot_table', 'value': 'ip:chests/calling'}
    dp.loot('chests/calling', {'type': 'minecraft:chest', 'pools': [
        p([item(f'calling_{cid}') for cid, _, _ in CALLINGS])]})
    dp.loot('chests/sea_chest', {'type': 'minecraft:chest', 'pools': [
        p([w(item('ench_cod'), 10), w(item('ench_salmon'), 6), w(item('tangled_kelp', (2, 4)), 10),
           w(item('reef_scale', (1, 2)), 5), w(item('sea_salt', (2, 4)), 10), w(item('kelp_essence', (1, 2)), 6),
           w(vitem('prismarine_shard', (3, 6)), 6), w(vitem('ink_sac', (3, 6)), 6), w(vitem('nautilus_shell'), 3),
           w(vitem('gold_ingot', (2, 4)), 4), book('anglers_call', 1, 2), book('deep_pull', 1, 2),
           book('sunken_riches', 1, 2), book('tidebreaker', 1, 2), vbook('luck_of_the_sea', 2, 2), vbook('lure', 2, 2),
           book('treasure_sense', 1, 2), book('seastride', 1, 1), book('bountiful', 1, 1)],
          rolls={'type': 'minecraft:uniform', 'min': 2, 'max': 3}),
        # v0.7.2 (playtest: weapons never showed up in chests): a rare early weapon
        p([item('kelp_whip'), item('driftwood_trident')], chance=0.05)]})
    dp.loot('chests/great_sea_chest', {'type': 'minecraft:chest', 'pools': [
        p([w(item('ench_cod', (2, 3)), 6), w(item('ench_salmon', (1, 2)), 6), w(item('ench_prismarine'), 5),
           w(item('ench_ink'), 5), w(item('reef_scale', (2, 4)), 8), book('anglers_call', 2, 3), book('anglers_call', 3, 1),
           book('deep_pull', 2, 3), book('sunken_riches', 2, 3), book('tidebreaker', 2, 2), book('tidebreaker', 3, 1),
           book('brine_skin', 2, 2), book('current', 2, 2), w(item('shell_necklace'), 1), w(item('kelp_cloak'), 1),
           w(item('rope_belt'), 1), w(item('coral_bracelet'), 1), w(item('dolphin_fin'), 2), w(item('bubble_charm'), 2),
           w(item('riptide_feather', 2), 2), w(item('prismarine_core'), 4), w(item('shark_tooth'), 3),
           w(vitem('diamond', (1, 3)), 3), w(item('heart_of_deep'), 1), vbook('luck_of_the_sea', 3, 2), vbook('lure', 3, 2),
           w(item('glow_gland'), 2), w(vitem('glow_ink_sac', (3, 6)), 3),
           book('treasure_sense', 2, 2), book('chest_magnet', 1, 2), book('bountiful', 1, 2), book('seastride', 1, 2),
           book('seastride', 2, 1), book('treasure_sense', 1, 1)],
          rolls=3),
        p([calling], chance=0.08),
        p([item('brine_cannon'), item('bubble_wand'), item('coral_polespear'), item('kelp_whip'), item('driftwood_trident')],
          chance=0.12),
        p([item('will_of_ocean')], chance=0.02)]})
    dp.loot('chests/will_of_ocean', {'type': 'minecraft:chest', 'pools': [
        p([calling]),
        p([item('tidewalker_boots'), item('pearl_abyss'), item('mermaid_comb'), item('kraken_ink', 2)], chance=0.35),
        p([item('abyssal_geyser'), item('siren_chord'), item('anchor_mace'), item('coral_polespear'), item('bubble_wand')], chance=0.3),
        p([w(book('anglers_call', 4), 3), w(book('anglers_call', 5), 1), w(book('tidebreaker', 4), 3), w(book('tidebreaker', 5), 1),
           w(book('brine_skin', 4), 2), w(book('deep_pull', 3), 3), w(book('sunken_riches', 3), 3), w(book('current', 3), 2),
           w(item('heart_of_deep'), 3), w(item('ench_salmon', (3, 4)), 4), w(item('ench_prismarine', (2, 3)), 3),
           w(item('great_sea_chest'), 3), w(vitem('diamond', (3, 6)), 3), w(vitem('netherite_scrap'), 1),
           w(book('treasure_sense', 3), 2), w(book('chest_magnet', 2), 2), w(book('bountiful', 2), 2), w(book('seastride', 2), 2)],
          rolls=2)]})
