"""Pull the screenshots out of a shots job log (client_shots.py prints them as base64).

    python3 tools/fetch_shots.py <job log file> <outdir>
"""
import base64
import os
import re
import sys


def main(log, outdir):
    os.makedirs(outdir, exist_ok=True)
    name, buf, n = None, [], 0
    for raw in open(log, errors='replace'):
        ln = re.sub(r'^\S+Z ', '', raw.rstrip('\n'))
        if ln.startswith('@@SHOT '):
            name, buf = ln.split()[1], []
        elif ln == '@@END' and name:
            with open(os.path.join(outdir, name), 'wb') as f:
                f.write(base64.b64decode(''.join(buf)))
            n += 1
            name = None
        elif name and ln.startswith('@@'):
            buf.append(ln[2:])
    print(n, 'shots ->', outdir)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
