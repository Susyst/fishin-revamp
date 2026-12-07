"""Resource-pack checks: every model/texture/font/equipment reference resolves."""
import io
import json
import os
import re
import sys
from PIL import Image

VANILLA_MODELS = {'minecraft:item/generated', 'minecraft:item/handheld', 'minecraft:item/handheld_rod',
                  'minecraft:item/tooting_goat_horn', 'minecraft:item/lantern', 'builtin/generated'}


def main(root):
    rp = os.path.join(root, 'resourcepack')
    dp = os.path.join(root, 'datapack')
    files = {}
    for d, _, fs in os.walk(rp):
        for f in fs:
            full = os.path.join(d, f)
            files[os.path.relpath(full, rp).replace(os.sep, '/')] = open(full, 'rb').read()
    errs = []

    def has(kind, rid):
        ns, path = rid.split(':', 1) if ':' in rid else ('minecraft', rid)
        if kind == 'model':
            return f'assets/{ns}/models/{path}.json' in files or f'{ns}:{path}' in VANILLA_MODELS
        if kind == 'texture':
            return f'assets/{ns}/textures/{path}.png' in files or ns == 'minecraft'
        return False

    for p, b in files.items():
        if p.endswith('.json') or p.endswith('.mcmeta'):
            try:
                obj = json.loads(b)
            except Exception as e:
                errs.append(f'{p}: bad json {e}')
                continue
        if p.endswith('.png'):
            try:
                Image.open(io.BytesIO(b)).verify()
            except Exception as e:
                errs.append(f'{p}: bad png {e}')
            continue
        if re.match(r'assets/[^/]+/items/', p):
            def walk(m):
                if isinstance(m, dict):
                    if m.get('type') == 'minecraft:model' and not has('model', m['model']):
                        errs.append(f'{p}: missing model {m["model"]}')
                    for v in m.values():
                        walk(v)
                elif isinstance(m, list):
                    for v in m:
                        walk(v)
            walk(obj)
        if re.match(r'assets/[^/]+/models/', p):
            if 'parent' in obj and not has('model', obj['parent']):
                errs.append(f'{p}: missing parent {obj["parent"]}')
            for k, v in obj.get('textures', {}).items():
                if isinstance(v, str) and not v.startswith('#') and not has('texture', v):
                    errs.append(f'{p}: missing texture {v}')
            for el in obj.get('elements', []):
                for i in range(3):
                    if not (-16 <= el['from'][i] <= 32 and -16 <= el['to'][i] <= 32):
                        errs.append(f'{p}: element out of range {el["from"]} {el["to"]}')
                    if el['from'][i] > el['to'][i]:
                        errs.append(f'{p}: from > to')
                if 'shade' in el:
                    errs.append(f'{p}: "shade" was removed in 26.3')
                for f, fd in el['faces'].items():
                    if fd['texture'].lstrip('#') not in obj.get('textures', {}):
                        errs.append(f'{p}: face uses undefined texture {fd["texture"]}')
            for ctx, tr in obj.get('display', {}).items():
                for v in tr.get('translation', []):
                    if not -80 <= v <= 80:
                        errs.append(f'{p}: translation out of range')
                for v in tr.get('scale', []):
                    if not -4 <= v <= 4:
                        errs.append(f'{p}: scale out of range')
        if re.match(r'assets/[^/]+/equipment/', p):
            for layer, ls in obj['layers'].items():
                for l in ls:
                    ns, tex = l['texture'].split(':')
                    if f'assets/{ns}/textures/entity/equipment/{layer}/{tex}.png' not in files:
                        errs.append(f'{p}: missing equipment texture {layer}/{tex}')
        if re.match(r'assets/[^/]+/font/', p):
            for pr in obj['providers']:
                if pr['type'] == 'bitmap':
                    ns, fp = pr['file'].split(':')
                    tp = f'assets/{ns}/textures/{fp}'
                    if tp not in files:
                        errs.append(f'{p}: missing font texture {tp}')
                        continue
                    im = Image.open(io.BytesIO(files[tp]))
                    rows = pr['chars']
                    ncol = len(rows[0])
                    if any(len(r) != ncol for r in rows):
                        errs.append(f'{p}: uneven char rows')
                    if im.size[0] % ncol or im.size[1] % len(rows):
                        errs.append(f'{p}: {tp} size {im.size} not divisible by grid {ncol}x{len(rows)}')
                    if pr.get('ascent', 0) > pr.get('height', 8):
                        errs.append(f'{p}: ascent > height')
    meta = json.loads(files['pack.mcmeta'])['pack']
    if meta.get('min_format') != 97:
        errs.append('pack.mcmeta min_format')
    # datapack references
    dpt = ''
    for d, _, fs in os.walk(dp):
        for f in fs:
            if f.endswith(('.json', '.mcfunction')):
                dpt += open(os.path.join(d, f), encoding='utf-8').read()
    for aid in set(re.findall(r'asset_id"?\s*:\s*"([a-z0-9_:]+)"', dpt)):
        ns, n = aid.split(':')
        if f'assets/{ns}/equipment/{n}.json' not in files:
            errs.append(f'missing equipment asset {aid}')
    font = json.loads(files['assets/ip/font/hud.json'])
    chars = set()
    for pr in font['providers']:
        if pr['type'] == 'bitmap':
            for r in pr['chars']:
                chars |= set(r)
        elif pr['type'] == 'space':
            chars |= set(pr['advances'])
        elif pr['type'] == 'reference':
            if pr['id'] != 'minecraft:include/default':
                errs.append(f'unexpected font reference {pr["id"]}')
        else:
            errs.append(f'unknown font provider {pr["type"]}')
    used = set(c for c in dpt if 0xE000 <= ord(c) <= 0xF8FF)
    for c in used - chars:
        errs.append(f'private-use char U+{ord(c):04X} used in the datapack but not in ip:hud')
    for e in errs:
        print('ERR ', e)
    print(f'{len(errs)} resource pack errors, {len(files)} files')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main(sys.argv[1])
