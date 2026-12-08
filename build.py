"""Build Item Progression v0.3: python3 build.py <outdir>  -> <outdir>/datapack/, <outdir>/resourcepack/"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import DataPack, Pack
import items
import sys_items
import sys_base
import sys_fx
import sys_fishing
import sys_creatures
import sys_bosses
import sys_bosses2
import sys_gear
import sys_weapons
import sys_guide
import sys_vfx
import sys_tidal
from core import MYTHIC_SEA
if MYTHIC_SEA:
    import sys_hringorm    # registers the Mythic boss before the boss framework is built
    import sys_mythic2     # Kerys and Timingila
import sys_mythic

from sys_base import PACK_VERSION as VERSION   # one place: sys_base.PACK_VERSION


def build_datapack():
    dp = DataPack()
    dp.json('pack.mcmeta', {'pack': {
        'description': [{'text': 'Item Progression ', 'color': 'gold'},
                        {'text': f'v{VERSION} - Fishing: Shore to Storm', 'color': 'aqua'}],
        'min_format': 121, 'max_format': 121}})
    sys_items.build(dp, sys_items.stack('almanac'))
    sys_fishing.build(dp)
    sys_creatures.build(dp)
    sys_bosses.build(dp)
    sys_gear.build(dp)
    sys_weapons.build(dp)
    sys_guide.build(dp)
    sys_tidal.build(dp)
    if MYTHIC_SEA:
        sys_hringorm.build(dp)
        sys_mythic2.build(dp)
    sys_mythic.build(dp)
    sys_vfx.build(dp)        # after every module has registered its labels
    sys_fx.build(dp)
    sys_base.build(dp)       # last: writes every objective registered by the other modules
    return dp


def write(pack, root):
    if os.path.exists(root):
        shutil.rmtree(root)
    for path, content in pack.files.items():
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        mode = 'wb' if isinstance(content, bytes) else 'w'
        with open(full, mode, **({} if mode == 'wb' else {'encoding': 'utf-8'})) as f:
            f.write(content)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ipbuild'
    dp = build_datapack()
    write(dp, os.path.join(out, 'datapack'))
    print('datapack files:', len(dp.files))
    import rp

    class _P:
        pass
    r = _P()
    r.files = rp.build_resourcepack()
    write(r, os.path.join(out, 'resourcepack'))
    print('resourcepack files:', len(r.files))
