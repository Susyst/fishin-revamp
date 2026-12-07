"""Zip a build into release files: python3 tools/package.py <outdir> <distdir>"""
import hashlib
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from build import VERSION  # noqa: E402


def mkzip(src, out):
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, dirs, files in os.walk(src):
            dirs.sort()
            for f in sorted(files):
                p = os.path.join(root, f)
                zi = zipfile.ZipInfo(os.path.relpath(p, src).replace(os.sep, '/'), date_time=(2026, 12, 7, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                with open(p, 'rb') as fh:
                    z.writestr(zi, fh.read())
    with open(out, 'rb') as fh:
        print(os.path.basename(out), os.path.getsize(out), 'sha1', hashlib.sha1(fh.read()).hexdigest())


if __name__ == '__main__':
    out, dist = sys.argv[1], sys.argv[2]
    os.makedirs(dist, exist_ok=True)
    if os.path.isdir(os.path.join(out, 'datapack')):
        mkzip(os.path.join(out, 'datapack'), os.path.join(dist, f'ItemProgression-v{VERSION}.zip'))
    if os.path.isdir(os.path.join(out, 'resourcepack')):
        mkzip(os.path.join(out, 'resourcepack'), os.path.join(dist, f'ItemProgression-v{VERSION}-ResourcePack.zip'))
