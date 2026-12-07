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
import sys

from mcserver import ROOT, Server, prepare, problems_in

RUN = os.path.join(ROOT, 'run')
JAR = os.path.join(ROOT, 'vendor', 'server', 'server.jar')


def main(out):
    prepare(RUN, out, extra_packs=[('testpack', 'iptest')], props={'view-distance': '3', 'simulation-distance': '3'})
    srv = Server(RUN, JAR)
    problems = []
    if not srv.start():
        problems.append('server did not start')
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
    log = srv.lines
    enabled = [l for l in log if 'enabled data pack' in l.lower() or 'data packs enabled' in l.lower()]
    if not any('file/ItemProgression.zip' in l for l in log if 'enabled' in l.lower()):
        problems.append('ItemProgression.zip was not listed as enabled')
    problems += problems_in(log)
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
