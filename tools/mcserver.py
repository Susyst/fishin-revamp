"""Shared helpers for running a real Minecraft server in tests: set up a run folder, start the
server, talk to its console, and scan the log for anything that means part of the pack failed."""
import os
import queue
import re
import shutil
import subprocess
import threading
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BASE_PROPS = {
    'online-mode': 'false',
    'level-seed': '1',
    'level-type': 'minecraft\\:flat',
    'generate-structures': 'false',
    'spawn-protection': '0',
    'max-tick-time': '-1',
    'pause-when-empty-seconds': '0',
    'view-distance': '4',
    'simulation-distance': '4',
    'sync-chunk-writes': 'false',
    'enable-command-block': 'true',
    'function-permission-level': '2',
    'spawn-monsters': 'false',
    'spawn-animals': 'false',
}

# log lines that mean part of the pack didn't load or a test failed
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


def prepare(run, out, extra_packs=(), props=None):
    """Fresh run folder with the datapack zipped in, plus extra pack folders from <out>
    (a name, or a (folder in out, name in the world) pair)."""
    if os.path.exists(run):
        shutil.rmtree(run)
    os.makedirs(os.path.join(run, 'world', 'datapacks'))
    zip_dir(os.path.join(out, 'datapack'), os.path.join(run, 'world', 'datapacks', 'ItemProgression.zip'))
    names = []
    for pk in extra_packs:
        src, name = pk if isinstance(pk, tuple) else (pk, pk)
        shutil.copytree(os.path.join(out, src), os.path.join(run, 'world', 'datapacks', name))
        names.append(name)
    with open(os.path.join(run, 'eula.txt'), 'w') as f:
        f.write('eula=true\n')
    pr = dict(BASE_PROPS)
    pr['initial-enabled-packs'] = ','.join(['vanilla', 'file/ItemProgression.zip'] + [f'file/{n}' for n in names])
    pr.update(props or {})
    with open(os.path.join(run, 'server.properties'), 'w') as f:
        f.write(''.join(f'{k}={v}\n' for k, v in pr.items()))


class Server:
    def __init__(self, run, jar, mem='3G', echo=True):
        self.p = subprocess.Popen(['java', '-Xms1G', f'-Xmx{mem}', '-jar', jar, 'nogui'], cwd=run,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, bufsize=1, encoding='utf-8', errors='replace')
        self.lines = []
        self.q = queue.Queue()
        self.echo = echo
        self.n = 0
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.p.stdout:
            line = line.rstrip('\n')
            self.lines.append(line)
            self.q.put(line)
            if self.echo:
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
        if self.echo:
            print('>>>', cmd, flush=True)
        self.p.stdin.write(cmd + '\n')
        self.p.stdin.flush()

    def start(self, timeout=900):
        m = self.wait_for(r'Done \(|Failed to load datapacks|Exception in server tick loop|Crash report', timeout)
        return bool(m and 'Done (' in m.string)

    # ------------------------------------------------------------ console queries
    def score(self, holder, obj, timeout=15):
        """Read a score through the console; None if unset."""
        self.send(f'scoreboard players get {holder} {obj}')
        h, o = re.escape(holder), re.escape(obj)
        m = self.wait_for(rf'{h} has (-?\d+) \[{o}\]|Can\'t get value of {o} for {h}', timeout)
        if not m or m.group(1) is None:
            return None
        return int(m.group(1))

    def query(self, cond, timeout=15):
        """True if 'execute <cond>' passes right now."""
        self.n += 1
        k = f'#q{self.n}'
        self.send(f'scoreboard players set {k} pt.q 0')
        self.send(f'execute {cond} run scoreboard players set {k} pt.q 1')
        return self.score(k, 'pt.q', timeout) == 1

    def count(self, cond_store, timeout=15):
        """Result of 'execute store result score .. run <cmd>'."""
        self.n += 1
        k = f'#q{self.n}'
        self.send(f'scoreboard players set {k} pt.q -999')
        self.send(f'execute store result score {k} pt.q run {cond_store}')
        return self.score(k, 'pt.q', timeout)

    def wait_until(self, cond, timeout, every=0.5):
        end = time.time() + timeout
        while time.time() < end:
            if self.query(cond):
                return True
            time.sleep(every)
        return False

    def stop(self):
        try:
            self.send('stop')
            self.p.wait(timeout=120)
        except Exception:
            self.p.kill()


def problems_in(lines):
    out = []
    for i, line in enumerate(lines):
        if any(n.search(line) for n in NOISE):
            continue
        if any(b.search(line) for b in BAD):
            ctx = ' | '.join(x.strip() for x in lines[i + 1:i + 3] if x.startswith(('\t', ' ', 'java', 'Caused')))
            out.append(line.strip() + (f'  >> {ctx}' if ctx else ''))
    for e in lines:
        if '/ERROR]' in e and not any(n.search(e) for n in NOISE):
            if e.strip() not in [p.split('  >> ')[0] for p in out]:
                out.append(e.strip())
    return out
