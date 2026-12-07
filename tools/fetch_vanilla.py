"""Download the vanilla 26.3 files the build, the checkers and the server test need.

    python3 tools/fetch_vanilla.py [reports] [textures] [server]

reports  -> vendor/vanilla/{commands_data,registries_data}.json  (misode/mcmeta 26.3-summary)
textures -> vendor/vtex/...   (assets/minecraft/textures from the official 26.3 client jar)
server   -> vendor/server/server.jar and vendor/server/java_version.txt (official 26.3 server jar)

With no arguments it fetches all three. Mojang's hosts must be reachable (they are on GitHub Actions).
"""
import io
import json
import os
import shutil
import sys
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


if __name__ == '__main__':
    what = set(sys.argv[1:]) or {'reports', 'textures', 'server'}
    if 'reports' in what:
        reports()
    if what & {'textures', 'server'}:
        vj = version_json()
        if 'textures' in what:
            textures(vj)
        if 'server' in what:
            server(vj)
