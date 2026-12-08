"""Core helpers for the Item Progression v0.3 generator (Minecraft Java 26.3, pack format 121)."""
import json
import re

# v0.8 Mythic Waters (Mythcaller Rod, the Mythic Sea dimension, the Mythic bosses): off until it is finished
MYTHIC_SEA = False
NS = 'ip'


class Float(float):
    pass


class Double(float):
    pass


class Byte(int):
    pass


class Short(int):
    pass


class Raw(str):
    """Pre-formatted SNBT (inserted as is)."""


_SAFE_KEY = re.compile(r'^[A-Za-z0-9_\-.+]+$')


def _snbt_str(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def snbt(v):
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, Byte):
        return f'{int(v)}b'
    if isinstance(v, Short):
        return f'{int(v)}s'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, Float):
        return f'{float(v)}f'
    if isinstance(v, Double):
        return f'{float(v)}d'
    if isinstance(v, float):
        return f'{v}d'
    if isinstance(v, str):
        return _snbt_str(v)
    if isinstance(v, dict):
        parts = []
        for k, x in v.items():
            key = k if _SAFE_KEY.match(k) else _snbt_str(k)
            parts.append(f'{key}:{snbt(x)}')
        return '{' + ','.join(parts) + '}'
    if isinstance(v, (list, tuple)):
        return '[' + ','.join(snbt(x) for x in v) + ']'
    raise TypeError(f'cannot snbt {type(v)}: {v!r}')


def js(v):
    """Compact JSON (also valid SNBT) for text components in commands."""
    return json.dumps(v, separators=(',', ':'), ensure_ascii=False)


COL = {'common': 'white', 'uncommon': 'green', 'rare': 'blue', 'epic': 'dark_purple',
       'legendary': 'gold', 'mythic': '#FF5FD2', 'special': 'light_purple'}
RARITY_LABEL = {'common': 'COMMON', 'uncommon': 'UNCOMMON', 'rare': 'RARE', 'epic': 'EPIC',
                'legendary': 'LEGENDARY', 'mythic': 'MYTHIC', 'special': 'SPECIAL'}
VANILLA_RARITY = {'common': 'common', 'uncommon': 'uncommon', 'rare': 'rare', 'epic': 'epic',
                  'legendary': 'epic', 'mythic': 'epic', 'special': 'epic'}


def t(text, color=None, bold=None, italic=False, **kw):
    d = {'text': text}
    if color:
        d['color'] = color
    if bold is not None:
        d['bold'] = bold
    if italic is not None:
        d['italic'] = italic
    d.update(kw)
    return d


def line(*parts):
    """A lore line. Each part is a str (gray), a dict, or (text, color[, bold])."""
    extra = []
    for p in parts:
        if isinstance(p, str):
            extra.append({'text': p, 'color': 'gray'})
        elif isinstance(p, dict):
            extra.append(p)
        else:
            d = {'text': p[0], 'color': p[1]}
            if len(p) > 2 and p[2]:
                d['bold'] = True
            extra.append(d)
    return {'text': '', 'italic': False, 'color': 'gray', 'extra': extra}


BLANK = {'text': '', 'italic': False}


class Pack:
    def __init__(self):
        self.files = {}

    def add(self, path, content):
        if path in self.files:
            raise ValueError(f'duplicate file {path}')
        self.files[path] = content

    def json(self, path, obj):
        self.add(path, json.dumps(obj, indent=1, ensure_ascii=False) + '\n')


class DataPack(Pack):
    def fn(self, name, body):
        if isinstance(body, str):
            lines = body.split('\n')
        else:
            lines = []
            for b in body:
                lines.extend(b.split('\n'))
        out = [ln.strip() for ln in lines if ln.strip()]
        self.add(f'data/{NS}/function/{name}.mcfunction', '\n'.join(out) + '\n')
        return f'{NS}:{name}'

    def adv(self, name, obj):
        self.json(f'data/{NS}/advancement/{name}.json', obj)
        return f'{NS}:{name}'

    def loot(self, name, obj):
        self.json(f'data/{NS}/loot_table/{name}.json', obj)
        return f'{NS}:{name}'

    def recipe(self, name, obj):
        self.json(f'data/{NS}/recipe/{name}.json', obj)

    def modifier(self, name, obj):
        # 26.3: an item_modifier file must be ONE loot function object; chain several with sequence
        if isinstance(obj, list):
            obj = obj[0] if len(obj) == 1 else {'type': 'minecraft:sequence', 'functions': obj}
        self.json(f'data/{NS}/item_modifier/{name}.json', obj)
        return f'{NS}:{name}'

    def predicate(self, name, obj):
        self.json(f'data/{NS}/predicate/{name}.json', obj)
        return f'{NS}:{name}'

    def tag(self, kind, name, values, ns=NS):
        self.json(f'data/{ns}/tags/{kind}/{name}.json', {'values': values})


def tags_pred(*tags):
    return {'minecraft:entity_tags': {'any_of': list(tags)}}


def cd(**kw):
    return {'minecraft:custom_data': {NS: kw}}


def this_is(pred, entity='this'):
    return {'type': 'minecraft:entity_properties', 'entity': entity, 'predicate': pred}


def score_cond(entity, obj, lo=None, hi=None):
    if lo is not None and hi is not None and lo == hi:
        rng = lo
    else:
        rng = {}
        if lo is not None:
            rng['min'] = lo
        if hi is not None:
            rng['max'] = hi
    return {'type': 'minecraft:entity_scores', 'entity': entity, 'scores': {obj: rng}}


def sel(id_):
    """Item predicate for commands: *[minecraft:custom_data~{ip:{id:"x"}}]"""
    return f'*[minecraft:custom_data~{{{NS}:{{id:"{id_}"}}}}]'


def sel_kv(key, val):
    v = f'"{val}"' if isinstance(val, str) else str(val)
    return f'*[minecraft:custom_data~{{{NS}:{{{key}:{v}}}}}]'


def roman(n):
    return ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'][n]
