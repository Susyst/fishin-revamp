"""Download the vanilla 26.3 files the build, the checkers and the server test need.

    python3 tools/fetch_vanilla.py [reports] [textures] [server] [fabric]

reports  -> vendor/vanilla/{commands_data,registries_data}.json  (misode/mcmeta 26.3-summary)
textures -> vendor/vtex/...   (assets/minecraft/textures from the official 26.3 client jar)
server   -> vendor/server/server.jar and vendor/server/java_version.txt (official 26.3 server jar)
fabric   -> vendor/fabric/fabric-server.jar and vendor/fabric/mods/carpet.jar (bot-player tests only)
client   -> vendor/client/ (client jar, libraries, asset index) for in-game screenshots

With no arguments it fetches the first three. Mojang's hosts must be reachable (they are on GitHub Actions).
"""
import io
import json
import os
import shutil
import sys
import urllib.parse
import urllib.request
import zipfile

VERSION = '26.3'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(ROOT, 'vendor')
MANIFEST = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
MCMETA = f'https://raw.githubusercontent.com/misode/mcmeta/{VERSION}-summary'


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'fishin-revamp-build'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def version_json():
    manifest = json.loads(get(MANIFEST))
    entry = next(v for v in manifest['versions'] if v['id'] == VERSION)
    return json.loads(get(entry['url']))


def reports():
    out = os.path.join(VENDOR, 'vanilla')
    os.makedirs(out, exist_ok=True)
    for src, dst in (('commands/data.json', 'commands_data.json'), ('registries/data.json', 'registries_data.json')):
        with open(os.path.join(out, dst), 'wb') as f:
            f.write(get(f'{MCMETA}/{src}'))
    print('reports ->', out)


def textures(vj):
    out = os.path.join(VENDOR, 'vtex')
    if os.path.isdir(out):
        shutil.rmtree(out)
    jar = zipfile.ZipFile(io.BytesIO(get(vj['downloads']['client']['url'])))
    prefix = 'assets/minecraft/textures/'
    n = 0
    for name in jar.namelist():
        if name.startswith(prefix) and name.endswith('.png'):
            dst = os.path.join(out, name[len(prefix):])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as f:
                f.write(jar.read(name))
            n += 1
    print('textures ->', out, n, 'files')


def server(vj):
    out = os.path.join(VENDOR, 'server')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'server.jar'), 'wb') as f:
        f.write(get(vj['downloads']['server']['url']))
    with open(os.path.join(out, 'java_version.txt'), 'w') as f:
        f.write(str(vj.get('javaVersion', {}).get('majorVersion', 25)))
    print('server ->', out, 'java', vj.get('javaVersion', {}).get('majorVersion'))


def fabric():
    """Fabric server launcher + Carpet, so tests can spawn fake players (/player) on 26.3."""
    out = os.path.join(VENDOR, 'fabric')
    os.makedirs(os.path.join(out, 'mods'), exist_ok=True)
    loader = json.loads(get(f'https://meta.fabricmc.net/v2/versions/loader/{VERSION}'))[0]['loader']['version']
    installer = next(i['version'] for i in json.loads(get('https://meta.fabricmc.net/v2/versions/installer')) if i.get('stable'))
    with open(os.path.join(out, 'fabric-server.jar'), 'wb') as f:
        f.write(get(f'https://meta.fabricmc.net/v2/versions/loader/{VERSION}/{loader}/{installer}/server/jar'))
    q = urllib.parse.quote(json.dumps([VERSION]))
    vers = json.loads(get(f'https://api.modrinth.com/v2/project/carpet/version?game_versions={q}&loaders=%5B%22fabric%22%5D'))
    if not vers:
        raise SystemExit(f'no Carpet build for {VERSION}')
    jar = next(f for f in vers[0]['files'] if f.get('primary')) if any(f.get('primary') for f in vers[0]['files']) else vers[0]['files'][0]
    with open(os.path.join(out, 'mods', 'carpet.jar'), 'wb') as f:
        f.write(get(jar['url']))
    print('fabric ->', out, 'loader', loader, 'installer', installer, 'carpet', vers[0]['version_number'])


def client(vj):
    """The official client and its Linux libraries (natives included); assets only as far as needed."""
    out = os.path.join(VENDOR, 'client')
    os.makedirs(os.path.join(out, 'libraries'), exist_ok=True)
    with open(os.path.join(out, 'version.json'), 'w') as f:
        json.dump(vj, f)
    with open(os.path.join(out, 'client.jar'), 'wb') as f:
        f.write(get(vj['downloads']['client']['url']))

    def allowed(lib):
        rules = lib.get('rules')
        if not rules:
            return True
        ok = False
        for r in rules:
            if 'os' not in r or r['os'].get('name') == 'linux':
                ok = r['action'] == 'allow'
        return ok
    n = 0
    for lib in vj['libraries']:
        if not allowed(lib):
            continue
        art = lib.get('downloads', {}).get('artifact')
        if not art:
            continue
        dst = os.path.join(out, 'libraries', art['path'])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as f:
            f.write(get(art['url']))
        n += 1
    idx = vj['assetIndex']
    os.makedirs(os.path.join(out, 'assets', 'indexes'), exist_ok=True)
    index = get(idx['url'])
    with open(os.path.join(out, 'assets', 'indexes', idx['id'] + '.json'), 'wb') as f:
        f.write(index)
    # only the objects the game needs to start (no sounds, English only), fetched in parallel
    objs = json.loads(index)['objects']
    want = [o['hash'] for name, o in objs.items()
            if not name.endswith('.ogg') and not (name.startswith('minecraft/lang/') and not name.endswith('en_us.json'))]

    def fetch(h):
        dst = os.path.join(out, 'assets', 'objects', h[:2], h)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as f:
            f.write(get(f'https://resources.download.minecraft.net/{h[:2]}/{h}'))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(fetch, want))
    print('client ->', out, n, 'libraries,', len(want), 'asset objects, index', idx['id'])


if __name__ == '__main__':
    what = set(sys.argv[1:]) or {'reports', 'textures', 'server'}
    if 'fabric' in what:
        fabric()
    if 'reports' in what:
        reports()
    if what & {'textures', 'server', 'client'}:
        vj = version_json()
        if 'client' in what:
            client(vj)
        if 'textures' in what:
            textures(vj)
        if 'server' in what:
            server(vj)
