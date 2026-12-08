"""Validate a built datapack (and resource pack) against Minecraft 26.3 data.

Checks every command line against the 26.3 command tree (with macro lines filled with sample
values), parses all SNBT, validates text components, checks every referenced id (functions, loot
tables, advancements, predicates, item modifiers, dialogs, items, blocks, entities, effects,
attributes, enchantments, particles, sounds, objectives), and checks JSON resources for unknown
types and known 26.3 format rules.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snbt import parse_value, parse_full, SnbtError, Str, Num  # noqa: E402
import snbt  # noqa: E402

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 26.3 reports (commands_data.json, registries_data.json); see tools/fetch_vanilla.py
VAN = os.environ.get('IP_VANILLA') or (os.path.join(_ROOT, 'vendor', 'vanilla') if os.path.isdir(os.path.join(_ROOT, 'vendor', 'vanilla')) else '/tmp/vanilla')
REG = json.load(open(f'{VAN}/registries_data.json'))
TREE = json.load(open(f'{VAN}/commands_data.json'))


def reg(name):
    return set(REG[name])


ITEMS = reg('item')
BLOCKS = reg('block')
ENTITIES = reg('entity_type')
EFFECTS = reg('mob_effect')
ATTRS = reg('attribute')
PARTICLES = reg('particle_type')
SOUNDS = reg('sound_event')
ENCH_V = reg('enchantment')
COMPONENTS = reg('data_component_type')
VLOOT = reg('loot_table')
VADV = reg('advancement')
VTAGS = {k[4:]: set(v) for k, v in REG.items() if k.startswith('tag/')}

COLORS = {'black', 'dark_blue', 'dark_green', 'dark_aqua', 'dark_red', 'dark_purple', 'gold', 'gray', 'dark_gray',
          'blue', 'green', 'aqua', 'red', 'light_purple', 'yellow', 'white'}
TEXT_KEYS = {'text', 'translate', 'with', 'fallback', 'score', 'selector', 'separator', 'keybind', 'nbt', 'source',
             'block', 'entity', 'storage', 'interpret', 'type', 'extra', 'color', 'bold', 'italic', 'underlined',
             'strikethrough', 'obfuscated', 'font', 'insertion', 'click_event', 'hover_event', 'shadow_color',
             'object', 'sprite', 'atlas', 'player', 'hat'}
SLOT_RE = re.compile(r'^(weapon(\.(mainhand|offhand))?|armor\.(head|chest|legs|feet|body|\*)|container\.(\d+|\*)|'
                     r'hotbar\.(\d|\*)|inventory\.(\d+|\*)|enderchest\.(\d+|\*)|horse\.(saddle|chest|\d+|\*)|'
                     r'villager\.(\d|\*)|player\.(cursor|crafting\.\d|\*)|saddle|contents|weapon\.\*|armor\.\*)$')


class PErr(Exception):
    def __init__(self, msg, pos):
        super().__init__(msg)
        self.pos = pos


class Ctx:
    def __init__(self, v, where):
        self.v = v
        self.where = where


class Validator:
    def __init__(self, files, rp_files=None):
        self.files = files
        self.rp = rp_files or {}
        self.errors = []
        self.warnings = []
        self.refs = []          # (kind, id, where)
        self.objectives_used = set()
        self.ns_functions = {self._id_of(p, 'function', '.mcfunction') for p in files if p.endswith('.mcfunction')}
        self.ns = {}
        for kind, ext in [('loot_table', '.json'), ('advancement', '.json'), ('predicate', '.json'),
                          ('item_modifier', '.json'), ('dialog', '.json'), ('recipe', '.json'),
                          ('enchantment', '.json'), ('instrument', '.json'), ('damage_type', '.json')]:
            self.ns[kind] = {self._id_of(p, kind, ext) for p in files if f'/{kind}/' in p and p.endswith(ext)}
        self.ns_tags = {}
        for p in files:
            m = re.match(r'data/([^/]+)/tags/([^/]+)/(.+)\.json$', p)
            if m:
                self.ns_tags.setdefault(m.group(2), set()).add(f'{m.group(1)}:{m.group(3)}')
        self.objectives = set()
        self.sound_events_rp = set()
        if 'assets/ip/sounds.json' in self.rp:
            self.sound_events_rp = {f'ip:{k}' for k in json.loads(self.rp['assets/ip/sounds.json'])}
        self.item_models = set()
        for p in self.rp:
            m = re.match(r'assets/([^/]+)/items/(.+)\.json$', p)
            if m:
                self.item_models.add(f'{m.group(1)}:{m.group(2)}')

    @staticmethod
    def _id_of(path, kind, ext):
        m = re.match(rf'data/([^/]+)/{kind}/(.+){re.escape(ext)}$', path)
        return f'{m.group(1)}:{m.group(2)}' if m else None

    def err(self, where, msg):
        self.errors.append(f'{where}: {msg}')

    def warn(self, where, msg):
        self.warnings.append(f'{where}: {msg}')

    def ref(self, kind, rid, where):
        self.refs.append((kind, rid, where))

    # ================================================================ ids
    @staticmethod
    def norm(rid):
        rid = str(rid)
        return rid if ':' in rid else 'minecraft:' + rid

    def has_tag(self, kind, rid):
        rid = self.norm(rid)
        ns, path = rid.split(':', 1)
        if ns == 'minecraft' and path in VTAGS.get(kind, set()):
            return True
        return rid in self.ns_tags.get(kind, set())

    def check_id(self, kind, rid, where):
        if rid is None:
            return
        rid = str(rid)
        if rid.startswith('#'):
            k = {'item': 'item', 'block': 'block', 'entity_type': 'entity_type', 'enchantment': 'enchantment',
                 'function': 'function', 'damage_type': 'damage_type', 'fluid': 'fluid', 'instrument': 'instrument'}.get(kind)
            if k and not self.has_tag(k, rid[1:]):
                self.err(where, f'unknown {kind} tag {rid}')
            return
        r = self.norm(rid)
        ns, path = r.split(':', 1)
        if not re.match(r'^[a-z0-9_.\-]+$', ns) or not re.match(r'^[a-z0-9_.\-/]+$', path):
            self.err(where, f'bad resource location {rid!r}')
            return
        ok = True
        if kind == 'item':
            ok = ns == 'minecraft' and path in ITEMS
        elif kind == 'block':
            ok = ns == 'minecraft' and path in BLOCKS
        elif kind == 'entity_type':
            ok = ns == 'minecraft' and path in ENTITIES
        elif kind == 'mob_effect':
            ok = ns == 'minecraft' and path in EFFECTS
        elif kind == 'attribute':
            ok = ns == 'minecraft' and path in ATTRS
        elif kind == 'particle':
            ok = ns == 'minecraft' and path in PARTICLES
        elif kind == 'sound':
            ok = (ns == 'minecraft' and path in SOUNDS) or r in self.sound_events_rp
        elif kind == 'enchantment':
            ok = (ns == 'minecraft' and path in ENCH_V) or r in self.ns['enchantment']
        elif kind == 'component':
            ok = ns == 'minecraft' and path in COMPONENTS
        elif kind == 'function':
            ok = r in self.ns_functions
        elif kind == 'loot_table':
            ok = (ns == 'minecraft' and (path in VLOOT or path == 'empty')) or r in self.ns['loot_table']
        elif kind == 'advancement':
            ok = (ns == 'minecraft' and path in VADV) or r in self.ns['advancement']
        elif kind in ('predicate', 'item_modifier', 'dialog', 'recipe', 'instrument', 'damage_type'):
            van = {'predicate': 'predicate', 'dialog': 'dialog', 'recipe': 'recipe', 'instrument': 'instrument',
                   'damage_type': 'damage_type'}.get(kind)
            ok = r in self.ns[kind] or (ns == 'minecraft' and van and path in REG.get(van, ()))
        elif kind == 'item_model':
            ok = r in self.item_models or (ns == 'minecraft' and path in ITEMS) or not self.rp
        elif kind in REG:
            ok = ns == 'minecraft' and path in REG[kind]
        if not ok:
            self.err(where, f'unknown {kind} {rid}')

    # ================================================================ text components
    def check_text(self, v, where, depth=0):
        if isinstance(v, (str, int, float, bool)) and not isinstance(v, dict):
            return
        if isinstance(v, list):
            if not v:
                self.err(where, 'empty text component list')
            for x in v:
                self.check_text(x, where, depth + 1)
            return
        if not isinstance(v, dict):
            self.err(where, f'bad text component {v!r}')
            return
        for k in v:
            if k not in TEXT_KEYS:
                self.err(where, f'unknown text component key {k!r}')
        if 'color' in v:
            c = str(v['color'])
            if c not in COLORS and not re.match(r'^#[0-9a-fA-F]{6}$', c):
                self.err(where, f'bad color {c}')
        for b in ('bold', 'italic', 'underlined', 'strikethrough', 'obfuscated'):
            if b in v and not isinstance(v[b], bool) and v[b] not in (0, 1):
                self.err(where, f'{b} must be boolean')
        if not any(k in v for k in ('text', 'translate', 'score', 'selector', 'keybind', 'nbt', 'object', 'sprite', 'player')):
            if 'extra' not in v:
                self.err(where, f'text component without content {v}')
        if 'extra' in v:
            if not isinstance(v['extra'], list):
                self.err(where, 'extra must be a list')
            else:
                for x in v['extra']:
                    self.check_text(x, where, depth + 1)
        if 'score' in v:
            sc = v['score']
            if not isinstance(sc, dict) or 'name' not in sc or 'objective' not in sc:
                self.err(where, 'score component needs name and objective')
            else:
                self.objectives_used.add((str(sc['objective']), where))
        if 'click_event' in v:
            ce = v['click_event']
            if not isinstance(ce, dict) or 'action' not in ce:
                self.err(where, 'click_event needs action')
            elif ce['action'] == 'run_command' and 'command' not in ce:
                self.err(where, 'run_command click_event needs command')
        if 'hover_event' in v:
            he = v['hover_event']
            if not isinstance(he, dict) or 'action' not in he:
                self.err(where, 'hover_event needs action')
            elif he['action'] == 'show_text' and 'value' not in he:
                self.err(where, 'show_text hover_event needs value')
        if 'shadow_color' in v and not isinstance(v['shadow_color'], (int, list)):
            self.err(where, 'shadow_color must be an int')

    # ================================================================ item stacks / components
    def check_components(self, comps, where):
        if not isinstance(comps, dict):
            self.err(where, 'components must be a map')
            return
        for k, val in comps.items():
            key = k[1:] if k.startswith('!') else k
            self.check_id('component', key, where)
            n = self.norm(key)
            if n in ('minecraft:item_name', 'minecraft:custom_name'):
                self.check_text(val, where + f' {n}')
            elif n == 'minecraft:lore':
                if not isinstance(val, list):
                    self.err(where, 'lore must be a list')
                else:
                    for x in val:
                        self.check_text(x, where + ' lore')
            elif n == 'minecraft:item_model':
                self.check_id('item_model', val, where)
            elif n == 'minecraft:enchantments' or n == 'minecraft:stored_enchantments':
                if not isinstance(val, dict) or 'levels' in val:
                    self.err(where, f'{n} must be a plain id->level map in 26.3')
                else:
                    for e in val:
                        self.check_id('enchantment', e, where)
            elif n == 'minecraft:attribute_modifiers':
                if not isinstance(val, list):
                    self.err(where, 'attribute_modifiers must be a list in 26.3')
                else:
                    for m in val:
                        if set(m) - {'type', 'id', 'amount', 'operation', 'slot', 'display'}:
                            self.err(where, f'bad attribute modifier keys {set(m)}')
                        self.check_id('attribute', m.get('type'), where)
                        if m.get('operation') not in ('add_value', 'add_multiplied_base', 'add_multiplied_total'):
                            self.err(where, f'bad modifier operation {m.get("operation")}')
            elif n == 'minecraft:tooltip_display':
                for h in val.get('hidden_components', []):
                    self.check_id('component', h, where)
            elif n == 'minecraft:consumable':
                if set(val) - {'consume_seconds', 'animation', 'sound', 'has_consume_particles', 'on_consume_effects'}:
                    self.err(where, f'bad consumable keys {set(val)}')
                if 'sound' in val:
                    self.check_id('sound', val['sound'] if isinstance(val['sound'], str) else val['sound'].get('sound_id'), where)
                for e in val.get('on_consume_effects', []):
                    self.check_id('consume_effect_type', e.get('type'), where)
                    for ef in e.get('effects', []):
                        self.check_id('mob_effect', ef.get('id'), where)
                if val.get('animation') not in (None, 'none', 'eat', 'drink', 'block', 'bow', 'trident', 'spear',
                                                'crossbow', 'spyglass', 'toot_horn', 'brush', 'bundle'):
                    self.err(where, f'bad consume animation {val.get("animation")}')
            elif n == 'minecraft:equippable':
                if set(val) - {'slot', 'equip_sound', 'asset_id', 'camera_overlay', 'allowed_entities', 'dispensable',
                               'swappable', 'damage_on_hurt', 'equip_on_interact', 'can_be_sheared', 'shearing_sound'}:
                    self.err(where, f'bad equippable keys {set(val)}')
                if 'equip_sound' in val:
                    self.check_id('sound', val['equip_sound'], where)
            elif n == 'minecraft:instrument':
                if isinstance(val, str):
                    self.check_id('instrument', val, where)
            elif n == 'minecraft:use_cooldown':
                if set(val) - {'seconds', 'cooldown_group'}:
                    self.err(where, 'bad use_cooldown keys')
            elif n == 'minecraft:food':
                if set(val) - {'nutrition', 'saturation', 'can_always_eat'}:
                    self.err(where, 'bad food keys')
            elif n == 'minecraft:piercing_weapon':
                for s in ('sound', 'hit_sound'):
                    if s in val:
                        self.check_id('sound', val[s], where)
            elif n == 'minecraft:potion_contents':
                if isinstance(val, dict):
                    for ef in val.get('custom_effects', []):
                        self.check_id('mob_effect', ef.get('id'), where)
            elif n == 'minecraft:death_protection':
                if set(val) - {'death_effects'}:
                    self.err(where, 'bad death_protection keys')

    def check_stack(self, st, where):
        if not isinstance(st, dict):
            if isinstance(st, str):
                self.check_id('item', st, where)
                return
            self.err(where, f'bad item stack {st!r}')
            return
        if set(st) - {'id', 'count', 'components'}:
            self.err(where, f'bad item stack keys {set(st)}')
        self.check_id('item', st.get('id'), where)
        if 'components' in st:
            self.check_components(st['components'], where)

    # ================================================================ commands
    def check_function_file(self, path, text):
        name = self._id_of(path, 'function', '.mcfunction')
        lines = text.split('\n')
        is_macro_fn = any(ln.startswith('$') for ln in lines)
        for n, ln in enumerate(lines, 1):
            if not ln.strip() or ln.startswith('#'):
                continue
            where = f'{name}:{n}'
            if ln.startswith('$'):
                body = ln[1:]
                if '$(' not in body:
                    self.err(where, 'macro line without $(...)')
                body = self.fill_macro(name, body, where)
                if body is None:
                    continue
            else:
                body = ln
                if '$(' in body:
                    self.err(where, 'macro variable in a non-macro line')
            self.check_command(body, where)

    MACRO_SAMPLES = {
        'n': '1', 'f': '0', 'pid': '7', 'amt': '2.5', 'r': '3.0', 's': '5.0', 's100': '500', 'd': '20', 'p': '1', 'k': '1',
        'v': '0.25', 'w': '1.5', 'l': '12.0', 'l100': '1200', 'slot': 'neck', 'new': 'tidepool_neck',
        'old': 'tidepool_belt', 'h': '20', 'max': '250', 'color': 'blue', 'model': 'ip:sea_chest', 'c': 'green',
        'neck': 'tidepool_neck', 'cloak': 'tidepool_cloak', 'belt': 'tidepool_belt', 'brace': 'none',
        'zs': '10', 'zw': '26', 'mk': '50', 'pp': '30', 'tide': '500', 'scc': '10', 'tg': '25', 'trc': '5',
        'sw': '20', 'ss': '12', 'sz': '15', 'cdr': '0', 'c_vit': '1', 'c_hunt': '0', 'c_shell': '0', 'c_cur': '0',
        'c_fort': '0', 'hotd': '2', 'msun': '1', 'mcoil': '0', 'g': '', 'a': '', 'z': '', 'b': '', 'm': '',
        'yaw': '90.0', 'x': '{"text":""}',
    }
    MACRO_OVERRIDES = {
        ('ip:hud/tide_show', 's'): '{text:"High Tide",color:"blue"}',
        ('ip:hud/tide_show', 'x'): '[{"text":"  +","color":"green","bold":true},{"score":{"name":"@s","objective":"ip.tgl"},"color":"green","bold":true}]',
        ('ip:boss/bar_name_m', 'name'): '[{text:"Brinebeard",color:"red",bold:1b},{text:" - ",color:"gray"}]',
        ('ip:menu/show', 'dlg'): '{type:"minecraft:notice",title:"x"}',
        ('ip:hud/struggle_show', 'c'): 'green',
        ('ip:hud/tide_pick', 's'): '3',
        ('ip:hud/tide_pick', 'n'): '25',
    }

    def fill_macro(self, fn, body, where):
        def rep(m):
            k = m.group(1)
            if (fn, k) in self.MACRO_OVERRIDES:
                return self.MACRO_OVERRIDES[(fn, k)]
            if fn.startswith('ip:vfx/charge_m/') and k in ('x', 'y', 'z'):
                return '12.5'          # coordinates copied from an entity's Pos (a double)
            if fn == 'ip:boss/leviathan/seg_tp':
                return {'x': '12.5', 'y': '64.25', 'z': '-3.5', 'r': '91.5', 'p': '-12.0'}.get(k, 'X')
            if fn in ('ip:boss/hringorm/seg_tp', 'ip:mythic/return_m'):
                return {'x': '12.5', 'y': '64.25', 'z': '-3.5', 'r': '91.5', 'p': '-12.0'}.get(k, 'X')
            if fn.startswith(('ip:boss/leviathan/', 'ip:boss/hringorm/')) and k == 'u':
                return '42'            # the boss uid, from a score
            if k in self.MACRO_SAMPLES:
                return self.MACRO_SAMPLES[k]
            self.err(where, f'no sample value for macro $({k})')
            return 'X'
        return re.sub(r'\$\(([A-Za-z0-9_]+)\)', rep, body)

    def check_command(self, line, where):
        if line != line.strip():
            self.err(where, 'leading/trailing whitespace')
            line = line.strip()
        best = [None]

        def note(e):
            if best[0] is None or e.pos >= best[0].pos:
                best[0] = e
        ok = self.walk(TREE['children'], line, 0, where, note)
        if not ok:
            e = best[0]
            if e is None:
                self.err(where, f'cannot parse: {line}')
            else:
                self.err(where, f'{e} at col {e.pos}: ...{line[max(0, e.pos - 30):e.pos]}<HERE>{line[e.pos:e.pos + 30]}')

    def walk(self, children, s, i, where, note, root=None):
        """Try to parse s[i:] as one of children. Returns True when a full parse succeeds."""
        for name, node in sorted(children.items(), key=lambda kv: kv[1]['type'] != 'literal'):
            if node['type'] == 'literal':
                end = i + len(name)
                if s[i:end] == name and (end == len(s) or s[end] == ' '):
                    if self.after(node, name, s, end, where, note):
                        return True
                else:
                    note(PErr(f'expected one of {sorted(children)[:12]}', i))
            else:
                saved_refs = len(self.refs)
                saved_errs = len(self.errors)
                try:
                    end = self.parse_arg(node, s, i, where, name)
                except PErr as e:
                    note(e)
                    del self.refs[saved_refs:]
                    del self.errors[saved_errs:]
                    continue
                if self.after(node, name, s, end, where, note):
                    return True
                del self.refs[saved_refs:]
                del self.errors[saved_errs:]
        return False

    def after(self, node, name, s, end, where, note):
        if end == len(s):
            if node.get('executable'):
                return True
            note(PErr('incomplete command', end))
            return False
        if s[end] != ' ':
            note(PErr('expected space', end))
            return False
        nxt = end + 1
        if 'redirect' in node:
            target = TREE['children']
            for p in node['redirect']:
                target = target[p]['children'] if p in target else target
            return self.walk(target, s, nxt, where, note)
        if node['type'] == 'literal' and name == 'run' and 'children' not in node:
            return self.walk(TREE['children'], s, nxt, where, note)
        if 'children' in node:
            return self.walk(node['children'], s, nxt, where, note)
        note(PErr('too many arguments', end))
        return False

    # ---------------------------------------------------------------- argument parsers
    @staticmethod
    def read_until_space(s, i):
        j = s.find(' ', i)
        return (s[i:], len(s)) if j < 0 else (s[i:j], j)

    def read_balanced(self, s, i):
        """Read a token that may contain brackets/braces/quotes, ending at a top-level space."""
        depth = 0
        j = i
        q = None
        while j < len(s):
            c = s[j]
            if q:
                if c == '\\':
                    j += 2
                    continue
                if c == q:
                    q = None
            elif c in '"\'':
                q = c
            elif c in '[{(':
                depth += 1
            elif c in ']})':
                depth -= 1
            elif c == ' ' and depth == 0:
                break
            j += 1
        return s[i:j], j

    def parse_snbt_at(self, s, i, where, what='nbt'):
        try:
            v, j = parse_value(s, i)
        except SnbtError as e:
            raise PErr(f'bad SNBT ({what}): {e}', e.pos)
        return v, j

    def parse_arg(self, node, s, i, where, name=''):
        p = node['parser']
        props = node.get('properties', {})
        if i >= len(s):
            raise PErr('expected argument', i)
        if p == 'brigadier:bool':
            tok, j = self.read_until_space(s, i)
            if tok not in ('true', 'false'):
                raise PErr('expected bool', i)
            return j
        if p in ('brigadier:integer', 'brigadier:float', 'brigadier:double'):
            tok, j = self.read_until_space(s, i)
            try:
                v = int(tok) if p == 'brigadier:integer' else float(tok)
            except ValueError:
                raise PErr(f'expected number, got {tok!r}', i)
            if 'min' in props and v < props['min']:
                raise PErr(f'{v} below min {props["min"]}', i)
            if 'max' in props and v > props['max']:
                raise PErr(f'{v} above max {props["max"]}', i)
            return j
        if p == 'brigadier:string':
            t = props.get('type')
            if t == 'greedy':
                return len(s)
            if t == 'phrase' and s[i] in '"\'':
                try:
                    from snbt import read_quoted
                    _, j = read_quoted(s, i)
                    return j
                except SnbtError as e:
                    raise PErr(str(e), e.pos)
            tok, j = self.read_until_space(s, i)
            if not re.match(r'^[0-9A-Za-z_\-.+]+$', tok):
                raise PErr(f'bad word {tok!r}', i)
            return j
        if p == 'minecraft:entity':
            return self.parse_entity(s, i, where, props)
        if p == 'minecraft:score_holder':
            if s[i] == '@':
                return self.parse_entity(s, i, where, {'amount': props.get('amount'), 'type': 'entities'})
            tok, j = self.read_until_space(s, i)
            return j
        if p == 'minecraft:game_profile':
            if s[i] == '@':
                return self.parse_entity(s, i, where, {'amount': 'multiple', 'type': 'players'})
            tok, j = self.read_until_space(s, i)
            return j
        if p in ('minecraft:vec3', 'minecraft:vec2', 'minecraft:block_pos', 'minecraft:rotation', 'minecraft:column_pos'):
            n = 3 if p in ('minecraft:vec3', 'minecraft:block_pos') else 2
            j = i
            kinds = []
            for k in range(n):
                tok, j2 = self.read_until_space(s, j)
                if not re.match(r'^([~^]?[+-]?(\d+\.?\d*|\.\d+)?|[~^])$', tok) or tok == '':
                    raise PErr(f'bad coordinate {tok!r}', j)
                if p in ('minecraft:rotation',) and tok.startswith('^'):
                    raise PErr('local coordinates not allowed here', j)
                if p == 'minecraft:block_pos' and not tok.startswith(('~', '^')) and '.' in tok:
                    raise PErr('block position must be whole numbers', j)
                kinds.append(tok.startswith('^'))
                j = j2
                if k < n - 1:
                    if j >= len(s) or s[j] != ' ':
                        raise PErr('expected more coordinates', j)
                    j += 1
            if any(kinds) and not all(kinds):
                raise PErr('cannot mix local and world coordinates', i)
            return j
        if p in ('minecraft:nbt_compound_tag', 'minecraft:nbt_tag'):
            v, j = self.parse_snbt_at(s, i, where)
            if p == 'minecraft:nbt_compound_tag' and not isinstance(v, dict):
                raise PErr('expected compound', i)
            self.scan_nbt(v, where)
            return j
        if p == 'minecraft:component':
            v, j = self.parse_snbt_at(s, i, where, 'text component')
            self.check_text(v, where)
            return j
        if p == 'minecraft:style':
            v, j = self.parse_snbt_at(s, i, where, 'style')
            return j
        if p == 'minecraft:nbt_path':
            tok, j = self.read_balanced(s, i)
            if not tok or tok.startswith('.') or '..' in tok:
                raise PErr(f'bad nbt path {tok!r}', i)
            for m in re.finditer(r'[\[{]', tok):
                pass
            return j
        if p in ('minecraft:resource_location', 'minecraft:function', 'minecraft:dialog', 'minecraft:loot_table',
                 'minecraft:loot_modifier', 'minecraft:loot_predicate'):
            if p != 'minecraft:resource_location' and s[i] in '{[':
                v, j = self.parse_snbt_at(s, i, where, p)
                if p == 'minecraft:dialog':
                    self.check_dialog(v, where)
                return j
            tok, j = self.read_until_space(s, i)
            tag = tok.startswith('#')
            body = tok[1:] if tag else tok
            if not re.match(r'^([a-z0-9_.\-]+:)?[a-z0-9_.\-/]+$', body):
                raise PErr(f'bad resource location {tok!r}', i)
            kind = {'minecraft:function': 'function', 'minecraft:dialog': 'dialog', 'minecraft:loot_table': 'loot_table',
                    'minecraft:loot_modifier': 'item_modifier', 'minecraft:loot_predicate': 'predicate'}.get(p)
            if kind:
                self.ref(kind, tok, where)
            elif name == 'sound':
                self.ref('sound', tok, where)
            else:
                self.ref('resource_location', tok, where)
            return j
        if p in ('minecraft:resource', 'minecraft:resource_key', 'minecraft:resource_or_tag', 'minecraft:resource_or_tag_key',
                 'minecraft:resource_selector'):
            tok, j = self.read_until_space(s, i)
            regn = props.get('registry', '').replace('minecraft:', '')
            kind = {'mob_effect': 'mob_effect', 'attribute': 'attribute', 'enchantment': 'enchantment',
                    'entity_type': 'entity_type', 'advancement': 'advancement', 'recipe': 'recipe',
                    'damage_type': 'damage_type'}.get(regn)
            if kind:
                self.ref(kind, tok, where)
            return j
        if p == 'minecraft:item_stack':
            return self.parse_item(s, i, where, predicate=False)
        if p == 'minecraft:item_predicate':
            return self.parse_item(s, i, where, predicate=True)
        if p in ('minecraft:block_state', 'minecraft:block_predicate'):
            return self.parse_block(s, i, where, predicate=p.endswith('predicate'))
        if p == 'minecraft:particle':
            j = i
            while j < len(s) and re.match(r'[a-z0-9_:./\-]', s[j]):
                j += 1
            pid = s[i:j]
            self.ref('particle', pid, where)
            if j < len(s) and s[j] == '{':
                v, j = self.parse_snbt_at(s, j, where, 'particle options')
                pn = self.norm(pid)
                if pn in ('minecraft:dust',):
                    if set(v) != {'color', 'scale'}:
                        raise PErr('dust needs color and scale', i)
                if pn in ('minecraft:block', 'minecraft:block_crumble', 'minecraft:block_marker', 'minecraft:falling_dust'):
                    bs = v.get('block_state')
                    if isinstance(bs, dict):
                        if 'Name' in bs:
                            raise PErr('26.3 block states use a string or {id,properties}, not Name', i)
                        self.ref('block', bs.get('id'), where)
                    elif isinstance(bs, str):
                        self.ref('block', bs, where)
                    else:
                        raise PErr('block particle needs block_state', i)
            else:
                pn = self.norm(pid)
                if pn in ('minecraft:dust', 'minecraft:block', 'minecraft:item', 'minecraft:dust_color_transition',
                          'minecraft:block_crumble', 'minecraft:entity_effect', 'minecraft:trail', 'minecraft:vibration'):
                    raise PErr(f'particle {pid} needs options', j)
            return j
        if p == 'minecraft:objective':
            tok, j = self.read_until_space(s, i)
            if not s.startswith('scoreboard objectives remove '):   # removing old objectives is fine
                self.objectives_used.add((tok, where))
            return j
        if p == 'minecraft:objective_criteria':
            tok, j = self.read_until_space(s, i)
            return j
        if p == 'minecraft:operation':
            tok, j = self.read_until_space(s, i)
            if tok not in ('=', '+=', '-=', '*=', '/=', '%=', '<', '>', '><'):
                raise PErr(f'bad operation {tok}', i)
            return j
        if p in ('minecraft:int_range', 'minecraft:float_range'):
            tok, j = self.read_until_space(s, i)
            if not re.match(r'^(-?\d+(\.\d+)?)?(\.\.)?(-?\d+(\.\d+)?)?$', tok) or tok in ('', '..'):
                raise PErr(f'bad range {tok}', i)
            if p == 'minecraft:int_range' and re.search(r'\d\.\d', tok):
                raise PErr('int range with decimals', i)
            return j
        if p == 'minecraft:time':
            tok, j = self.read_until_space(s, i)
            if not re.match(r'^\d+(\.\d+)?[dst]?$', tok):
                raise PErr(f'bad time {tok}', i)
            return j
        if p == 'minecraft:entity_anchor':
            tok, j = self.read_until_space(s, i)
            if tok not in ('feet', 'eyes'):
                raise PErr('bad anchor', i)
            return j
        if p == 'minecraft:swizzle':
            tok, j = self.read_until_space(s, i)
            if not re.match(r'^[xyz]{1,3}$', tok) or len(set(tok)) != len(tok):
                raise PErr('bad swizzle', i)
            return j
        if p == 'minecraft:gamemode':
            tok, j = self.read_until_space(s, i)
            if tok not in ('survival', 'creative', 'adventure', 'spectator'):
                raise PErr('bad gamemode', i)
            return j
        if p in ('minecraft:item_slot', 'minecraft:slot_source'):
            tok, j = self.read_until_space(s, i)
            if not SLOT_RE.match(tok):
                raise PErr(f'bad slot {tok}', i)
            return j
        if p == 'minecraft:message':
            return len(s)
        if p == 'minecraft:hex_color':
            tok, j = self.read_until_space(s, i)
            if not re.match(r'^[0-9a-fA-F]{6}$', tok):
                raise PErr('bad hex color', i)
            return j
        if p in ('minecraft:team', 'minecraft:heightmap', 'minecraft:scoreboard_slot', 'minecraft:team_color',
                 'minecraft:uuid', 'minecraft:template_mirror', 'minecraft:template_rotation', 'minecraft:dimension',
                 'minecraft:feature', 'minecraft:swing_animation', 'minecraft:context_float_provider',
                 'minecraft:context_int_provider'):
            if s[i] in '{[':
                v, j = self.parse_snbt_at(s, i, where)
                return j
            tok, j = self.read_until_space(s, i)
            return j
        raise PErr(f'unsupported parser {p}', i)

    # ---------------------------------------------------------------- selectors
    SEL_KEYS = {'x', 'y', 'z', 'dx', 'dy', 'dz', 'distance', 'scores', 'tag', 'team', 'limit', 'sort', 'level',
                'gamemode', 'name', 'x_rotation', 'y_rotation', 'type', 'nbt', 'advancements', 'predicate'}

    def parse_entity(self, s, i, where, props):
        if s[i] != '@':
            tok, j = self.read_until_space(s, i)
            if not re.match(r'^[A-Za-z0-9_]{1,16}$', tok) and not re.match(r'^[0-9a-f\-]{36}$', tok):
                raise PErr(f'bad player name {tok!r}', i)
            return j
        if i + 1 >= len(s) or s[i + 1] not in 'aeprsn':
            raise PErr('bad selector', i)
        kind = s[i + 1]
        j = i + 2
        opts = {}
        if j < len(s) and s[j] == '[':
            tok, k = self.read_balanced(s, j)
            # read_balanced stops at a space outside brackets; the selector ends at its closing ]
            depth = 0
            q = None
            k = j
            while k < len(s):
                c = s[k]
                if q:
                    if c == '\\':
                        k += 2
                        continue
                    if c == q:
                        q = None
                elif c in '"\'':
                    q = c
                elif c in '[{':
                    depth += 1
                elif c in ']}':
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            if k >= len(s):
                raise PErr('unterminated selector', j)
            inner = s[j + 1:k]
            opts = self.parse_sel_opts(inner, j + 1, where)
            j = k + 1
        if j < len(s) and s[j] != ' ':
            raise PErr('junk after selector', j)
        limit = None
        for key, val in opts:
            if key == 'limit':
                limit = int(val)
        single = kind in 'sprn' or limit == 1
        if props.get('amount') == 'single' and not single:
            raise PErr('selector must be limited to one entity', i)
        if props.get('type') == 'players' and kind == 'e':
            types = [v for k2, v in opts if k2 == 'type']
            if not any(t.lstrip('!') in ('player', 'minecraft:player') and not t.startswith('!') for t in types):
                raise PErr('only players allowed here', i)
        return j

    def split_top(self, inner, sep=','):
        parts, depth, q, cur = [], 0, None, ''
        i = 0
        while i < len(inner):
            c = inner[i]
            if q:
                cur += c
                if c == '\\' and i + 1 < len(inner):
                    cur += inner[i + 1]
                    i += 2
                    continue
                if c == q:
                    q = None
            elif c in '"\'':
                q = c
                cur += c
            elif c in '[{(':
                depth += 1
                cur += c
            elif c in ']})':
                depth -= 1
                cur += c
            elif c in sep and depth == 0:
                parts.append(cur)
                cur = ''
            else:
                cur += c
            i += 1
        if cur.strip() or parts:
            parts.append(cur)
        return parts

    def parse_sel_opts(self, inner, pos, where):
        out = []
        if not inner.strip():
            return out
        for part in self.split_top(inner):
            if '=' not in part:
                raise PErr(f'bad selector option {part!r}', pos)
            k, v = part.split('=', 1)
            k = k.strip()
            v = v.strip()
            if k not in self.SEL_KEYS:
                raise PErr(f'unknown selector option {k}', pos)
            neg = v.startswith('!')
            vv = v[1:] if neg else v
            if k == 'type':
                if vv.startswith('#'):
                    self.ref('entity_type', vv, where)
                else:
                    self.ref('entity_type', vv, where)
            elif k == 'tag':
                if vv and not re.match(r'^[A-Za-z0-9_.\-+]+$', vv):
                    raise PErr(f'bad tag {vv}', pos)
            elif k in ('distance', 'level', 'x_rotation', 'y_rotation'):
                if not re.match(r'^(-?\d*\.?\d+)?(\.\.)?(-?\d*\.?\d+)?$', vv) or vv in ('', '..'):
                    raise PErr(f'bad range {vv}', pos)
            elif k in ('x', 'y', 'z', 'dx', 'dy', 'dz'):
                try:
                    float(vv)
                except ValueError:
                    raise PErr(f'bad number {vv}', pos)
            elif k == 'limit':
                if not vv.isdigit() or int(vv) < 1:
                    raise PErr('bad limit', pos)
            elif k == 'sort':
                if vv not in ('nearest', 'furthest', 'random', 'arbitrary'):
                    raise PErr('bad sort', pos)
            elif k == 'gamemode':
                if vv not in ('survival', 'creative', 'adventure', 'spectator'):
                    raise PErr('bad gamemode', pos)
            elif k == 'scores':
                if not (vv.startswith('{') and vv.endswith('}')):
                    raise PErr('bad scores', pos)
                for sc in self.split_top(vv[1:-1]):
                    if '=' not in sc:
                        raise PErr('bad scores entry', pos)
                    o, r = sc.split('=', 1)
                    self.objectives_used.add((o.strip(), where))
            elif k == 'advancements':
                if not (vv.startswith('{') and vv.endswith('}')):
                    raise PErr('bad advancements', pos)
                for ad in self.split_top(vv[1:-1]):
                    a, b = ad.split('=', 1)
                    self.ref('advancement', a.strip(), where)
                    if b.strip() not in ('true', 'false') and not b.strip().startswith('{'):
                        raise PErr('bad advancement value', pos)
            elif k == 'predicate':
                self.ref('predicate', vv, where)
            elif k == 'nbt':
                try:
                    parse_full(vv)
                except SnbtError as e:
                    raise PErr(f'bad nbt in selector: {e}', pos)
            out.append((k, v))
        return out

    # ---------------------------------------------------------------- items and blocks
    def parse_item(self, s, i, where, predicate):
        j = i
        if predicate and s[j] == '*':
            j += 1
            iid = '*'
        else:
            if s[j] == '#':
                if not predicate:
                    raise PErr('tags not allowed in item stacks', i)
                j += 1
            k = j
            while k < len(s) and re.match(r'[a-z0-9_:./\-]', s[k]):
                k += 1
            iid = s[i:k]
            if not iid or iid == '#':
                raise PErr('expected item', i)
            self.ref('item', iid, where)
            j = k
        if j < len(s) and s[j] == '[':
            tok, k = self.read_balanced(s, j)
            # find the matching ]
            depth, q, k = 0, None, j
            while k < len(s):
                c = s[k]
                if q:
                    if c == '\\':
                        k += 2
                        continue
                    if c == q:
                        q = None
                elif c in '"\'':
                    q = c
                elif c in '[{':
                    depth += 1
                elif c in ']}':
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            inner = s[j + 1:k]
            for part in self.split_top(inner, ',|' if predicate else ','):
                part = part.strip()
                if not part:
                    raise PErr('empty component entry', j)
                m = re.match(r'^(!?)([a-z0-9_:./\-]+)\s*(=|~)?(.*)$', part, re.S)
                if not m:
                    raise PErr(f'bad component entry {part[:30]!r}', j)
                neg, key, op, val = m.groups()
                if not predicate and op == '~':
                    raise PErr('~ only in predicates', j)
                if op:
                    try:
                        v = parse_full(val.strip())
                    except SnbtError as e:
                        raise PErr(f'bad component value for {key}: {e}', j)
                    if op == '=':
                        self.check_id('component', key, where)
                        self.check_components({key: v}, where)
                    else:
                        self.check_id('data_component_predicate_type', key, where)
                        if self.norm(key) == 'minecraft:enchantments':
                            if not isinstance(v, list):
                                raise PErr('enchantments predicate must be a list', j)
                            for e in v:
                                if set(e) - {'enchantments', 'levels'}:
                                    raise PErr('bad enchantments predicate keys', j)
                                self.ref('enchantment', e.get('enchantments'), where)
                elif not neg and not predicate:
                    raise PErr(f'component {key} without value', j)
                elif predicate and not op:
                    self.check_id('component', key, where)
            j = k + 1
        if j < len(s) and s[j] != ' ':
            raise PErr('junk after item', j)
        return j

    def parse_block(self, s, i, where, predicate):
        j = i
        tag = s[j] == '#'
        if tag:
            if not predicate:
                raise PErr('tags not allowed', i)
            j += 1
        k = j
        while k < len(s) and re.match(r'[a-z0-9_:./\-]', s[k]):
            k += 1
        bid = s[j:k]
        if tag:
            self.ref('block_tag', bid, where)
        else:
            self.ref('block', bid, where)
        j = k
        if j < len(s) and s[j] == '[':
            k = s.find(']', j)
            if k < 0:
                raise PErr('unterminated block state', j)
            for part in s[j + 1:k].split(','):
                if part and '=' not in part:
                    raise PErr('bad block property', j)
            j = k + 1
        if j < len(s) and s[j] == '{':
            v, j = self.parse_snbt_at(s, j, where)
        if j < len(s) and s[j] != ' ':
            raise PErr('junk after block', j)
        return j

    # ---------------------------------------------------------------- nbt scans (summon data etc.)
    def scan_nbt(self, v, where):
        """Look into entity/item NBT for ids that must exist and for removed fields."""
        if isinstance(v, dict):
            for k, x in v.items():
                if k in ('Team',):
                    self.err(where, 'Team NBT was removed in 26.3; use /team join')
                if k in ('HandItems', 'ArmorItems', 'HandDropChances', 'ArmorDropChances', 'ActiveEffects',
                         'Attributes', 'Particle', 'Potion', 'Effects', 'Motion_'):
                    self.err(where, f'old NBT field {k}')
                if k == 'id' and isinstance(x, str) and isinstance(v.get('count'), int):
                    self.check_id('item', x, where)
                if k == 'components' and isinstance(x, dict) and 'id' in v:
                    self.check_components(x, where)
                if k == 'attributes' and isinstance(x, list):
                    for a in x:
                        if isinstance(a, dict) and 'id' in a:
                            self.check_id('attribute', a['id'], where)
                if k == 'CustomName':
                    self.check_text(x, where + ' CustomName')
                if k == 'text' and 'billboard' in v:
                    self.check_text(x, where)
                if k == 'block_state' and isinstance(x, dict):
                    if 'Name' in x:
                        self.err(where, '26.3 block_state uses a string or {id,properties}, not Name')
                    self.check_id('block', x.get('id'), where)
                if k == 'block_state' and isinstance(x, str):
                    self.check_id('block', x, where)
                if k == 'DeathLootTable' and isinstance(x, str):
                    self.ref('loot_table', x, where)
                if k in ('active_effects', 'custom_effects') and isinstance(x, list):
                    for ef in x:
                        if isinstance(ef, dict):
                            self.check_id('mob_effect', ef.get('id'), where)
                self.scan_nbt(x, where)
        elif isinstance(v, list):
            for x in v:
                self.scan_nbt(x, where)

    # ---------------------------------------------------------------- dialogs
    def check_dialog(self, d, where):
        if isinstance(d, str):
            self.ref('dialog', d, where)
            return
        if not isinstance(d, dict):
            self.err(where, 'dialog must be a compound')
            return
        self.check_id('dialog_type', d.get('type'), where)
        allowed = {'type', 'title', 'external_title', 'body', 'inputs', 'can_close_with_escape', 'after_action', 'pause'}
        t = self.norm(d.get('type', ''))
        allowed |= {'minecraft:notice': {'action'}, 'minecraft:confirmation': {'yes', 'no'},
                    'minecraft:multi_action': {'actions', 'exit_action', 'columns'},
                    'minecraft:dialog_list': {'dialogs', 'exit_action', 'columns', 'button_width'},
                    'minecraft:server_links': {'exit_action', 'columns', 'button_width'}}.get(t, set())
        for k in d:
            if k not in allowed:
                self.err(where, f'unknown dialog key {k}')
        if 'title' not in d:
            self.err(where, 'dialog needs a title')
        else:
            self.check_text(d['title'], where)
        bodies = d.get('body', [])
        if isinstance(bodies, dict):
            bodies = [bodies]
        for b in bodies:
            self.check_id('dialog_body_type', b.get('type'), where)
            bt = self.norm(b.get('type', ''))
            if bt == 'minecraft:plain_message':
                if set(b) - {'type', 'contents', 'width'}:
                    self.err(where, f'bad plain_message keys {set(b)}')
                self.check_text(b.get('contents'), where)
            elif bt == 'minecraft:item':
                if set(b) - {'type', 'item', 'description', 'show_decorations', 'show_tooltip', 'width', 'height'}:
                    self.err(where, f'bad item body keys {set(b)}')
                if 'item' in b:
                    self.check_stack(b['item'], where)
                desc = b.get('description')
                if isinstance(desc, dict) and 'contents' in desc:
                    if set(desc) - {'contents', 'width'}:
                        self.err(where, 'bad item body description')
                    self.check_text(desc['contents'], where)
                elif desc is not None:
                    self.check_text(desc, where)
        buttons = []
        if t == 'minecraft:multi_action':
            if not d.get('actions'):
                self.err(where, 'multi_action needs at least one action')
            buttons += d.get('actions', [])
        for k in ('action', 'exit_action', 'yes', 'no'):
            if k in d:
                buttons.append(d[k])
        for btn in buttons:
            if set(btn) - {'label', 'tooltip', 'width', 'action'}:
                self.err(where, f'bad button keys {set(btn)}')
            self.check_text(btn.get('label'), where)
            if 'width' in btn and not 1 <= btn['width'] <= 1024:
                self.err(where, 'button width out of range')
            a = btn.get('action')
            if a:
                self.check_id('dialog_action_type', a.get('type'), where)
                at = self.norm(a.get('type', ''))
                if at == 'minecraft:run_command':
                    if set(a) != {'type', 'command'}:
                        self.err(where, 'run_command action needs exactly command')
                    else:
                        self.check_command(a['command'].lstrip('/'), where + ' (dialog button)')
                elif at == 'minecraft:show_dialog':
                    self.check_dialog(a.get('dialog'), where)

    # ================================================================ JSON resources
    def check_condition(self, c, where):
        if isinstance(c, str):
            self.ref('predicate', c, where)
            return
        if isinstance(c, list):
            self.err(where, 'conditions must be a single object in 26.3 (use all_of)')
            for x in c:
                self.check_condition(x, where)
            return
        if not isinstance(c, dict):
            self.err(where, f'bad condition {c!r}')
            return
        if 'condition' in c and 'type' not in c:
            self.err(where, 'condition uses "condition" instead of "type"')
            return
        t = c.get('type')
        self.check_id('loot_condition_type', t, where)
        t = self.norm(t or '')
        if t in ('minecraft:all_of', 'minecraft:any_of'):
            for x in c.get('terms', []):
                self.check_condition(x, where)
        elif t == 'minecraft:inverted':
            self.check_condition(c.get('term'), where)
        elif t == 'minecraft:entity_properties':
            if c.get('entity') not in ('this', 'attacker', 'direct_attacker', 'attacking_player', 'killer',
                                       'direct_killer', 'killer_player', 'interacting_entity', 'target_entity'):
                self.err(where, f'bad entity target {c.get("entity")}')
            self.check_entity_pred(c.get('predicate'), where)
        elif t == 'minecraft:entity_scores':
            for o in c.get('scores', {}):
                self.objectives_used.add((o, where))
        elif t == 'minecraft:match_tool':
            self.check_item_pred(c.get('predicate'), where)
        elif t == 'minecraft:location_check':
            pass

    def check_entity_pred(self, p, where):
        if p is None:
            return
        if not isinstance(p, dict):
            self.err(where, 'entity predicate must be an object')
            return
        for k, v in p.items():
            if not k.startswith('minecraft:') and k not in ('type', 'flags', 'equipment', 'nbt'):
                self.err(where, f'entity predicate key {k} must be namespaced in 26.3')
            kk = k.replace('minecraft:', '')
            if kk not in REG['entity_sub_predicate_type']:
                self.err(where, f'unknown entity predicate key {k}')
            if kk == 'entity_type':
                self.check_id('entity_type', v, where)
            if kk == 'flags':
                for f in v:
                    if f not in ('is_on_fire', 'is_sneaking', 'is_sprinting', 'is_swimming', 'is_baby', 'is_on_ground',
                                 'is_flying', 'is_in_water', 'is_fall_flying'):
                        self.err(where, f'unknown flag {f}')
            if kk == 'type_specific/player':
                for f in v:
                    if f not in ('input', 'gamemode', 'level', 'stats', 'recipes', 'advancements', 'looking_at', 'food'):
                        self.err(where, f'unknown player predicate key {f}')
            if kk == 'entity_tags':
                if not isinstance(v, dict) or set(v) - {'any_of', 'all_of', 'none_of'}:
                    self.err(where, 'entity_tags needs any_of/all_of/none_of')

    def check_item_pred(self, p, where):
        if p is None:
            return
        if set(p) - {'items', 'count', 'components', 'predicates'}:
            self.err(where, f'bad item predicate keys {set(p)}')
        for k in p.get('predicates', {}):
            self.check_id('data_component_predicate_type', k, where)
        if 'items' in p:
            it = p['items']
            for x in (it if isinstance(it, list) else [it]):
                self.check_id('item', x, where)

    def check_number(self, n, where):
        if isinstance(n, (int, float)):
            return
        if not isinstance(n, dict):
            self.err(where, f'bad number provider {n!r}')
            return
        t = self.norm(n.get('type', ''))
        if t.split(':')[1] not in REG['context_int_provider_type'] and t.split(':')[1] not in REG['context_float_provider_type']:
            self.err(where, f'unknown number provider type {t}')
        if t == 'minecraft:uniform':
            self.check_number(n.get('min'), where)
            self.check_number(n.get('max'), where)

    def check_loot_function(self, f, where):
        if isinstance(f, list):
            for x in f:
                self.check_loot_function(x, where)
            return
        if 'function' in f:
            self.err(where, 'loot function uses "function" instead of "type"')
        self.check_id('loot_function_type', f.get('type'), where)
        if 'conditions' in f:
            self.err(where, 'loot function uses "conditions" (26.3: "condition")')
        if 'condition' in f:
            self.check_condition(f['condition'], where)
        t = self.norm(f.get('type', ''))
        if t == 'minecraft:sequence':
            self.check_loot_function(f.get('functions', []), where)
        if t == 'minecraft:set_components':
            self.check_components(f.get('components', {}), where)
        if t == 'minecraft:set_count':
            self.check_number(f.get('count'), where)
        if t == 'minecraft:set_lore':
            for x in f.get('lore', []):
                self.check_text(x, where)
        if t == 'minecraft:set_attributes':
            for m in f.get('modifiers', []):
                self.check_id('attribute', m.get('attribute'), where)
        if t == 'minecraft:set_custom_data':
            try:
                parse_full(f['tag']) if isinstance(f['tag'], str) else None
            except SnbtError as e:
                self.err(where, f'bad set_custom_data tag: {e}')

    def check_entry(self, e, where):
        if 'functions' in e:
            self.err(where, 'entry uses "functions" (26.3: "modifier")')
        if 'conditions' in e:
            self.err(where, 'entry uses "conditions" (26.3: "condition")')
        self.check_id('loot_pool_entry_type', e.get('type'), where)
        t = self.norm(e.get('type', ''))
        if t == 'minecraft:item':
            self.check_id('item', e.get('name'), where)
        if t == 'minecraft:loot_table':
            if 'name' in e:
                self.err(where, 'loot_table entry uses "name" (26.3: "value")')
            if isinstance(e.get('value'), str):
                self.ref('loot_table', e['value'], where)
        for c in e.get('children', []):
            self.check_entry(c, where)
        if 'condition' in e:
            self.check_condition(e['condition'], where)
        if 'modifier' in e:
            self.check_loot_function(e['modifier'], where)

    def check_loot_table(self, lt, where):
        if 'functions' in lt:
            self.err(where, 'table uses "functions"')
        if 'type' in lt:
            self.check_id('context_key_set', lt['type'], where)
        for p in lt.get('pools', []):
            if 'conditions' in p or 'functions' in p:
                self.err(where, 'pool uses old "conditions"/"functions"')
            self.check_number(p.get('rolls'), where)
            for e in p.get('entries', []):
                self.check_entry(e, where)
            if 'condition' in p:
                self.check_condition(p['condition'], where)
            if 'modifier' in p:
                self.check_loot_function(p['modifier'], where)
        if 'modifier' in lt:
            self.check_loot_function(lt['modifier'], where)

    def check_advancement(self, a, where):
        for name, crit in a.get('criteria', {}).items():
            self.check_id('trigger_type', crit.get('trigger'), where)
            cond = crit.get('conditions', {})
            for k in ('player', 'entity'):
                if k in cond:
                    if isinstance(cond[k], list):
                        self.err(where, f'{k} must be a single condition in 26.3')
                    else:
                        self.check_condition(cond[k], where)
            if 'location' in cond:
                self.check_condition(cond['location'], where)
            if 'item' in cond:
                self.check_item_pred(cond['item'], where)
        fn = a.get('rewards', {}).get('function')
        if fn:
            self.ref('function', fn, where)
            fn_n = self.norm(fn)
            body = self.files.get('data/' + fn_n.replace(':', '/function/', 1) + '.mcfunction', '')
            if 'advancement revoke' not in body and 'impossible' not in json.dumps(a):
                self.warn(where, f'reward function {fn} does not revoke (fires once only)')

    def check_recipe(self, r, where):
        self.check_id('recipe_serializer', r.get('type'), where)
        for v in r.get('key', {}).values():
            for x in (v if isinstance(v, list) else [v]):
                self.check_id('item', x, where)
        for x in r.get('ingredients', []):
            self.check_id('item', x, where)
        self.check_stack(r.get('result'), where)
        pat = r.get('pattern')
        if pat:
            w = len(pat[0])
            if any(len(row) != w for row in pat):
                self.err(where, 'pattern rows differ in width')
            used = set(''.join(pat)) - {' '}
            if used != set(r.get('key', {})):
                self.err(where, f'pattern/key mismatch {used} vs {set(r.get("key", {}))}')

    def check_enchantment(self, e, where):
        self.check_text(e.get('description'), where)
        si = e.get('supported_items')
        for x in (si if isinstance(si, list) else [si]):
            self.check_id('item', x, where)
        for comp, effs in e.get('effects', {}).items():
            self.check_id('enchantment_effect_component_type', comp, where)
            for ef in (effs if isinstance(effs, list) else [effs]):
                if not isinstance(ef, dict):
                    continue
                if 'requirements' in ef:
                    self.check_condition(ef['requirements'], where)
                inner = ef.get('effect', ef)
                self.check_ench_effect(comp, inner, where)

    def check_ench_effect(self, comp, eff, where):
        if not isinstance(eff, dict) or 'type' not in eff:
            return
        t = self.norm(eff['type'])
        c = self.norm(comp)
        if c in ('minecraft:damage', 'minecraft:damage_protection', 'minecraft:fishing_time_reduction'):
            self.check_id('enchantment_value_effect_type', t, where)
        elif c == 'minecraft:location_changed':
            self.check_id('enchantment_location_based_effect_type', t, where)
        else:
            self.check_id('enchantment_entity_effect_type', t, where)
        if t == 'minecraft:all_of':
            for x in eff.get('effects', []):
                self.check_ench_effect(comp, x, where)
        if t == 'minecraft:play_sound':
            self.check_id('sound', eff.get('sound'), where)
        if t == 'minecraft:apply_mob_effect':
            self.check_id('mob_effect', eff.get('to_apply'), where)
        if t == 'minecraft:spawn_particles':
            self.check_id('particle', eff.get('particle', {}).get('type'), where)
        if t == 'minecraft:replace_disk':
            bs = eff.get('block_state', {})
            if 'Name' in bs:
                self.err(where, 'block_state provider uses old Name')

    # ================================================================ run
    def check_custom_data_predicates(self):
        items = _item_custom_data(self.files)
        for path, content in self.files.items():
            if not path.endswith('.mcfunction'):
                continue
            for m in re.finditer(r'custom_data[~=]', content):
                b = _balanced(content, m.end())
                if not b:
                    continue
                if '$(' in b:
                    continue
                try:
                    pred = snbt.parse_full(b)
                except Exception as e:
                    self.err(path, f'bad custom_data predicate {b}: {e}')
                    continue
                nums = list(_num_leaves(pred))
                if nums:
                    self.err(path, f'custom_data predicate {b} compares numbers ({", ".join(nums)}); '
                                   'item JSON numbers load as the narrowest NBT type, so use string values')
                if not any(_partial(pred, it) for it in items):
                    self.err(path, f'custom_data predicate {b} matches no item this pack creates')
        # JSON item predicates (advancements, predicates, enchantments): {"predicates": {"minecraft:custom_data": ...}}
        def walk(o, path):
            if isinstance(o, dict):
                pr = o.get('predicates')
                if isinstance(pr, dict) and 'minecraft:custom_data' in pr:
                    cd = pr['minecraft:custom_data']
                    if isinstance(cd, str):
                        cd = snbt.parse_full(cd)
                    if not any(_partial(cd, it) for it in items):
                        self.err(path, f'custom_data item predicate {cd} matches no item this pack creates')
                for v in o.values():
                    walk(v, path)
            elif isinstance(o, list):
                for x in o:
                    walk(x, path)
        for path, content in self.files.items():
            if path.endswith('.json') and ('/advancement/' in path or '/predicate/' in path or '/enchantment/' in path):
                walk(json.loads(content), path)

    def run(self):
        for path, content in sorted(self.files.items()):
            if path.endswith('.mcfunction'):
                self.check_function_file(path, content)
            elif path.endswith('.json'):
                try:
                    obj = json.loads(content)
                except Exception as e:
                    self.err(path, f'bad JSON: {e}')
                    continue
                if '/tags/' in path:
                    kind = path.split('/tags/')[1].split('/')[0]
                    for tv in obj.get('values', []):
                        vv = tv if isinstance(tv, str) else tv.get('id')
                        k = {'item': 'item', 'block': 'block', 'entity_type': 'entity_type', 'function': 'function',
                             'enchantment': 'enchantment'}.get(kind)
                        if k:
                            self.check_id(k, vv, path)
                elif '/loot_table/' in path:
                    self.check_loot_table(obj, path)
                elif '/advancement/' in path:
                    self.check_advancement(obj, path)
                elif '/recipe/' in path:
                    self.check_recipe(obj, path)
                elif '/enchantment/' in path:
                    self.check_enchantment(obj, path)
                elif '/predicate/' in path:
                    self.check_condition(obj, path)
                elif '/item_modifier/' in path:
                    if not isinstance(obj, dict):
                        self.err(path, 'item_modifier root must be a single object in 26.3 (use minecraft:sequence)')
                    self.check_loot_function(obj, path)
                elif '/dialog/' in path:
                    self.check_dialog(obj, path)
                elif '/instrument/' in path:
                    se = obj.get('sound_event')
                    if isinstance(se, str):
                        self.check_id('sound', se, path)
                    elif self.rp:
                        self.check_id('sound', se.get('sound_id'), path)
                    self.check_text(obj.get('description'), path)
        # references
        for kind, rid, where in self.refs:
            if rid is None:
                continue
            if kind == 'block_tag':
                if not self.has_tag('block', rid):
                    self.err(where, f'unknown block tag #{rid}')
                continue
            if kind == 'resource_location':
                continue
            if kind == 'item' and rid == '*':
                continue
            if kind == 'entity_type' and rid.startswith('#'):
                if not self.has_tag('entity_type', rid[1:]):
                    self.err(where, f'unknown entity tag {rid}')
                continue
            if kind == 'item' and rid.startswith('#'):
                if not self.has_tag('item', rid[1:]):
                    self.err(where, f'unknown item tag {rid}')
                continue
            if kind == 'function' and rid.startswith('#'):
                if not self.has_tag('function', rid[1:]):
                    self.err(where, f'unknown function tag {rid}')
                continue
            self.check_id(kind, rid, where)
        for obj, where in self.objectives_used:
            if obj not in self.objectives and obj != '*':
                self.err(where, f'objective {obj} is never created')
        self.check_custom_data_predicates()
        # unused functions (not referenced anywhere): warn
        called = {self.norm(r) for k, r, _ in self.refs if k == 'function'}
        for fn in self.ns_functions:
            # the effects library has a function per palette; not every palette is used everywhere
            if fn not in called and fn not in ('ip:load', 'ip:tick') and not fn.startswith('ip:vfx/'):
                self.warn(fn, 'function is never called')
        return self.errors, self.warnings


def _balanced(s, i):
    """Return the {...} starting at s[i] (respecting quotes)."""
    depth, q = 0, None
    for j in range(i, len(s)):
        c = s[j]
        if q:
            if c == '\\':
                continue
            if c == q:
                q = None
        elif c in '"\'':
            q = c
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return s[i:j + 1]
    return None


def _item_custom_data(files):
    """Every custom_data an item can carry: loot table / recipe components and set_custom_data tags.
    JSON numbers become the narrowest NBT number (1 -> byte) when loaded, so commands must not
    compare them with plain ints; we keep values as python values and mark numbers."""
    found = []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == 'minecraft:custom_data' and isinstance(v, dict):
                    found.append(v)
                elif k == 'minecraft:custom_data' and isinstance(v, str):
                    try:
                        found.append(snbt.parse_full(v))
                    except Exception:
                        pass
                if k == 'type' and v in ('minecraft:set_custom_data', 'set_custom_data'):
                    tag = o.get('tag')
                    if isinstance(tag, dict):
                        found.append(tag)
                    elif isinstance(tag, str):
                        try:
                            found.append(snbt.parse_full(tag))
                        except Exception:
                            pass
                walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    for path, content in files.items():
        if path.endswith('.json') and ('/loot_table/' in path or '/recipe/' in path or '/item_modifier/' in path):
            try:
                walk(json.loads(content))
            except Exception:
                pass
        if path.endswith('.mcfunction'):
            for m in re.finditer(r'"minecraft:custom_data":', content):
                b = _balanced(content, content.find('{', m.end()))
                if b:
                    try:
                        found.append(snbt.parse_full(b))
                    except Exception:
                        pass
    return found


def _partial(expected, actual):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        return all(k in actual and _partial(v, actual[k]) for k, v in expected.items())
    if isinstance(expected, str) or isinstance(actual, str):
        return isinstance(expected, str) and isinstance(actual, str) and str(expected) == str(actual)
    return expected == actual


def _num_leaves(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _num_leaves(v, f'{path}.{k}' if path else k)
    elif isinstance(o, list):
        for x in o:
            yield from _num_leaves(x, path)
    elif not isinstance(o, str):
        yield path


def load_dir(root):
    files = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, root).replace(os.sep, '/')
            if f.endswith(('.json', '.mcfunction', '.mcmeta')):
                files[rel] = open(full, encoding='utf-8').read()
            else:
                files[rel] = open(full, 'rb').read()
    return files


if __name__ == '__main__':
    root = sys.argv[1]
    files = load_dir(os.path.join(root, 'datapack'))
    rpf = load_dir(os.path.join(root, 'resourcepack')) if os.path.isdir(os.path.join(root, 'resourcepack')) else {}
    v = Validator(files, rpf)
    import importlib
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    objs = set()
    for pth, c in files.items():
        if pth.endswith('.mcfunction'):
            objs |= set(re.findall(r'scoreboard objectives add (\S+)', c))
    v.objectives = objs
    errs, warns = v.run()
    for w in warns:
        print('WARN', w)
    for e in errs:
        print('ERR ', e)
    print(f'{len(errs)} errors, {len(warns)} warnings')
    sys.exit(1 if errs else 0)
