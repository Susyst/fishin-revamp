"""Run the pack on a real Minecraft 26.3 server and report every problem.

    python3 tools/server_test.py <outdir>

Needs: <outdir>/datapack and <outdir>/testpack (tools/make_tests.py), vendor/server/server.jar
(tools/fetch_vanilla.py server) and a matching Java on PATH.

Fails (exit 1) when:
  * the server can't start with the pack (registry / world load errors)
  * any function, advancement, recipe, tag or other file of the pack fails to load
  * any in-game test prints [TEST] FAIL, or the tests don't finish
The full log is left in run/logs/latest.log.
"""
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, 'run')
JAR = os.path.join(ROOT, 'vendor', 'server', 'server.jar')

PROPS = {
    'online-mode': 'false',
    'level-seed': '1',
    'level-type': 'minecraft\\:flat',
    'generate-structures': 'false',
    'spawn-protection': '0',
    'max-tick-time': '-1',
    'view-distance': '3',
    'simulation-distance': '3',
    'sync-chunk-writes': 'false',
    'initial-enabled-packs': 'vanilla,file/ItemProgression.zip,file/iptest',
    'enable-command-block': 'true',
    'function-permission-level': '2',
}

# log lines that mean part of the pack didn't load
BAD = [
    re.compile(r'Failed to load function', re.I),
    re.compile(r'Couldn\'t (load|parse|read)', re.I),
    re.compile(r'Parsing error', re.I),
    re.compile(r'Failed to (parse|load)', re.I),
    re.compile(r'Unknown (function|loot table|predicate|item modifier|advancement|recipe)', re.I),
    re.compile(r'missing references', re.I),
    re.compile(r'Registry loading errors', re.I),
    re.compile(r'Error(s)? (in|while) ', re.I),
    re.compile(r'\[TEST\] FAIL'),
]
NOISE = [re.compile(p) for p in (r'Ambiguity between arguments', r'Can\'t keep up', r'Failed to fetch',
                                    r'Missing data pack', r'session lock', r'No key layers')]


def zip_dir(src, dst):
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        for r, _, fs in os.walk(src):
            for f in fs:
                p = os.path.join(r, f)
                z.write(p, os.path.relpath(p, src))


def prepare(out):
    if os.path.exists(RUN):
        shutil.rmtree(RUN)
    os.makedirs(os.path.join(RUN, 'world', 'datapacks'))
    zip_dir(os.path.join(out, 'datapack'), os.path.join(RUN, 'world', 'datapacks', 'ItemProgression.zip'))
    shutil.copytree(os.path.join(out, 'testpack'), os.path.join(RUN, 'world', 'datapacks', 'iptest'))
    with open(os.path.join(RUN, 'eula.txt'), 'w') as f:
        f.write('eula=true\n')
    with open(os.path.join(RUN, 'server.properties'), 'w') as f:
        f.write(''.join(f'{k}={v}\n' for k, v in PROPS.items()))


class Server:
    def __init__(self):
        self.p = subprocess.Popen(['java', '-Xms1G', '-Xmx3G', '-jar', JAR, 'nogui'], cwd=RUN,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, bufsize=1, encoding='utf-8', errors='replace')
        self.lines = []
        self.q = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stdout:
            line = line.rstrip('\n')
            self.lines.append(line)
            self.q.put(line)
            print(line, flush=True)
        self.q.put(None)

    def wait_for(self, pattern, timeout):
        rx = re.compile(pattern)
        end = time.time() + timeout
        while time.time() < end:
            try:
                line = self.q.get(timeout=1)
            except queue.Empty:
                continue
            if line is None:
                return None
            m = rx.search(line)
            if m:
                return m
        return None

    def send(self, cmd):
        print('>>>', cmd, flush=True)
        self.p.stdin.write(cmd + '\n')
        self.p.stdin.flush()

    def stop(self):
        try:
            self.send('stop')
            self.p.wait(timeout=120)
        except Exception:
            self.p.kill()


def main(out):
    prepare(out)
    srv = Server()
    problems = []
    started = srv.wait_for(r'Done \(|Failed to load datapacks|Exception in server tick loop|Crash report', 900)
    if not started or 'Done (' not in started.string:
        problems.append('server did not start: ' + (started.string if started else 'timeout or exit'))
        srv.stop()
    else:
        srv.send('datapack list enabled')
        srv.send('function iptest:start')
        done = srv.wait_for(r'\[TEST\] DONE (\d+) (\d+)', 1500)
        if not done:
            problems.append('in-game tests did not finish')
        else:
            print(f'\nin-game tests: {done.group(1)} passed, {done.group(2)} failed')
        srv.stop()
    enabled = [l for l in srv.lines if 'enabled data pack' in l.lower() or 'data packs enabled' in l.lower()]
    log = srv.lines
    if not any('file/ItemProgression.zip' in l for l in log if 'enabled' in l.lower()):
        problems.append('ItemProgression.zip was not listed as enabled')
    for i, line in enumerate(log):
        if any(n.search(line) for n in NOISE):
            continue
        if any(b.search(line) for b in BAD):
            ctx = ' | '.join(x.strip() for x in log[i + 1:i + 3] if x.startswith(('\t', ' ', 'java', 'Caused')))
            problems.append(line.strip() + (f'  >> {ctx}' if ctx else ''))
    errors = [l for l in log if '/ERROR]' in l and not any(n.search(l) for n in NOISE)]
    for e in errors:
        if e.strip() not in [p.split('  >> ')[0] for p in problems]:
            problems.append(e.strip())
    print('\n==================== SUMMARY ====================')
    print('\n'.join(enabled) or '(no enabled-pack line found)')
    if problems:
        print(f'{len(problems)} problem(s):')
        for p in problems:
            print('  -', p)
        sys.exit(1)
    print('no problems')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out'))
