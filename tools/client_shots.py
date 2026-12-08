"""In-game screenshots from a real 26.3 client (software rendering under Xvfb).

    python3 tools/client_shots.py <outdir>

Starts the server with the datapack, starts the official client with the resource pack, joins,
and stages scenes through the server console: every sea creature and boss up close, the Tide HUD,
the Struggle bar, the bite alert, the item icons, armour on stands and the Almanac. PNGs go to
shots/. Needs vendor/client (tools/fetch_vanilla.py client), vendor/server, Xvfb, xdotool and
ImageMagick's `import`.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcserver import ROOT, Server, prepare, zip_dir  # noqa: E402
sys.path.insert(0, ROOT)
from sys_creatures import summon_cmd  # noqa: E402

RUN = os.path.join(ROOT, 'run-shots')
GAME = os.path.join(ROOT, 'run-client')
SHOTS = os.path.join(ROOT, 'shots')
CL = os.path.join(ROOT, 'vendor', 'client')
DISPLAY = ':99'
NAME = 'Shot'
W, H = 1280, 720


def client_cmd():
    vj = json.load(open(os.path.join(CL, 'version.json')))
    cp = []
    for r, _, fs in os.walk(os.path.join(CL, 'libraries')):
        cp += [os.path.join(r, f) for f in fs if f.endswith('.jar')]
    cp.append(os.path.join(CL, 'client.jar'))
    natives = os.path.join(GAME, 'natives')
    os.makedirs(natives, exist_ok=True)
    return ['java', '-Xmx2G', f'-Djava.library.path={natives}', f'-Dorg.lwjgl.system.SharedLibraryExtractPath={natives}',
            '-cp', os.pathsep.join(cp), vj['mainClass'],
            '--username', NAME, '--version', vj['id'], '--gameDir', GAME,
            '--assetsDir', os.path.join(CL, 'assets'), '--assetIndex', vj['assetIndex']['id'],
            '--uuid', str(uuid.uuid3(uuid.NAMESPACE_OID, NAME)), '--accessToken', '0', '--clientId', '0',
            '--xuid', '0', '--userType', 'msa', '--versionType', 'release',
            '--width', str(W), '--height', str(H), '--quickPlayMultiplayer', 'localhost:25565']


def setup_game(out):
    if os.path.exists(GAME):
        shutil.rmtree(GAME)
    os.makedirs(os.path.join(GAME, 'resourcepacks'))
    zip_dir(os.path.join(out, 'resourcepack'), os.path.join(GAME, 'resourcepacks', 'ip.zip'))
    with open(os.path.join(GAME, 'options.txt'), 'w') as f:
        f.write('\n'.join([
            'resourcePacks:["vanilla","file/ip.zip"]', 'incompatibleResourcePacks:[]',
            'onboardAccessibility:false', 'skipMultiplayerWarning:true', 'joinedFirstServer:true',
            'tutorialStep:none', 'renderDistance:5', 'simulationDistance:5', 'guiScale:2', 'fov:0.0',
            'narrator:0', 'pauseOnLostFocus:false', 'maxFps:30', 'enableVsync:false', 'graphicsMode:1',
            'particles:0', 'entityShadows:true', 'hideServerAddress:true', 'telemetryOptInExtra:false',
            'soundCategory_master:0.0', 'chatVisibility:0',
        ]) + '\n')


class Shots:
    def __init__(self, srv):
        self.s = srv
        self.n = 0
        os.makedirs(SHOTS, exist_ok=True)

    def cmd(self, *cs):
        for c in cs:
            self.s.send(c)

    def snap(self, name, wait=4.0):
        # nothing despawns for want of a (non-spectator) player while we film it
        self.cmd('scoreboard players set @e[tag=ip.sea] ip.alone 0')
        time.sleep(wait)
        self.n += 1
        path = os.path.join(SHOTS, f'{self.n:02d}_{name}.png')
        r = subprocess.run(['import', '-display', DISPLAY, '-window', 'root', path], capture_output=True, text=True)
        print('shot', path, r.returncode, r.stderr.strip()[:200], flush=True)

    def focus(self):
        env = dict(os.environ, DISPLAY=DISPLAY)
        subprocess.run(['xdotool', 'mousemove', str(W // 2), str(H // 2)], env=env)
        subprocess.run(['xdotool', 'search', '--name', 'Minecraft', 'windowfocus'], env=env, capture_output=True)

    def key(self, k):
        self.focus()
        subprocess.run(['xdotool', 'key', k], env=dict(os.environ, DISPLAY=DISPLAY))
        time.sleep(0.4)

    def cam(self, x, y, z, yaw, pitch):
        self.cmd(f'tp {NAME} {x} {y} {z} {yaw} {pitch}')

    # ---------------------------------------------------------------- scenes
    def stage(self):
        self.cmd('gamerule advance_time false', 'gamerule advance_weather false', 'gamerule spawn_mobs false',
                 'time set 6000', 'weather clear', 'difficulty peaceful', 'difficulty easy',
                 'forceload add -32 -32 64 64',
                 'fill -20 -61 -10 56 -61 40 minecraft:smooth_stone',
                 'fill -20 -60 -10 56 -50 40 minecraft:air',
                 'fill 0 -63 20 46 -61 34 minecraft:water',
                 'kill @e[type=minecraft:slime]',
                 f'gamemode spectator {NAME}', f'effect give {NAME} minecraft:night_vision infinite 0 true')

    def creatures(self):
        from sys_creatures import C
        cids = list(C)
        spots = {}
        nl = nw = 0
        for cid in cids:
            water = C[cid]['mob'] in ('guardian', 'pufferfish')
            if water:
                spots[cid] = (nw * 4, -61, 24)
                nw += 1
            else:
                spots[cid] = (nl * 3, -60, 6)
                nl += 1
            x, y, z = spots[cid]
            self.cmd(f'execute positioned {x}.5 {y} {z}.5 run {summon_cmd(cid)}',
                     'execute as @e[tag=ip.new] run function ip:creature/setup',
                     'tag @e[tag=ip.just] remove ip.just',
                     f'execute as @e[tag=ip.c_{cid}] run data merge entity @s {{NoAI:1b,Rotation:[180f,0f]}}')
        time.sleep(2)
        self.key('F1')
        self.cam(10, -57.5, -4, 0, 18)
        self.snap('lineup_land')
        self.cam(31, -57.5, -4, 0, 18)
        self.snap('lineup_land_2')
        self.cam(8, -57.5, 14, 0, 22)
        self.snap('lineup_water')
        for cid in cids:
            x, y, z = spots[cid]
            # front three-quarter, then the other side
            self.cam(x - 1.0, y + 1.5, z - 2.6, -20, 14)
            self.snap(f'creature_{cid}_front', wait=3)
            self.cam(x + 2.4, y + 1.3, z + 1.8, 125, 10)
            self.snap(f'creature_{cid}_back', wait=3)
        self.cmd('execute as @e[tag=ip.sc] run function ip:creature/silent_kill')
        self.key('F1')

    def bosses(self):
        self.cmd('scoreboard players set #me ip.t 0', 'scoreboard players set #won ip.t 1',
                 'scoreboard players set #hrod ip.t 1', 'execute positioned 4 -60 10 run function ip:boss/cine/bite_brinebeard')
        self.cam(4, -58, 4.5, 0, 8)
        self.snap('boss_brinebeard_intro', wait=2)
        self.key('F1')
        self.cam(2.5, -58.2, 6, -25, 8)
        self.snap('boss_brinebeard_close', wait=1)
        self.cmd('execute as @e[tag=ip.boss] run function ip:creature/silent_kill', 'scoreboard players set #hrod ip.t 2',
                 'execute positioned 15 -62 27 run function ip:boss/cine/bite_matriarch')
        self.cam(15, -58.5, 20, 0, 18)
        self.snap('boss_matriarch', wait=3)
        self.cmd('execute as @e[tag=ip.boss] run function ip:creature/silent_kill', 'scoreboard players set #hrod ip.t 3',
                 'execute positioned 15 -61 27 run function ip:boss/cine/bite_siren_queen')
        self.cam(15, -58.5, 19.5, 0, 8)
        self.snap('boss_siren_queen_spawn', wait=0.4)
        self.snap('boss_siren_queen', wait=4)
        self.cmd('execute as @e[tag=ip.boss] run function ip:creature/silent_kill', 'kill @e[tag=ip.fx]',
                 'kill @e[tag=ip.boss_part]', 'kill @e[type=minecraft:slime]')
        self.leviathan()
        self.poseidon()
        self.v07()
        self.key('F1')

    def v07(self):
        # v0.7 bosses: emergence, two close looks with the world frozen, then two attacks from the shore
        bosses = (('mossback', 1, (4, -60, 12), (4, -60, 3), 8, ((1, 'spin'), (2, 'quake'))),
                  ('venomfin', 2, (15, -62, 27), (15, -60, 13), 8, ((1, 'bloom'), (2, 'venom'))),
                  ('gloomjaw', 3, (15, -62, 27), (15, -60, 13), 8, ((3, 'pressure'), (2, 'ambush'))),
                  ('thunderhide', 4, (15, -62, 27), (15, -60, 10), -12, ((1, 'bomb'), (3, 'rain'))),
                  ('kerys', 6, (15, -62, 30), (15, -60, 12), 4, ((1, 'sweep'), (2, 'ink'))),
                  ('timingila', 6, (15, -62, 30), (15, -60, 12), 4, ((1, 'swallow'), (2, 'rings'))))
        for bid, tier, (bx, by, bz), (px, py, pz), pitch, atks in bosses:
            b = f'@e[tag=ip.b_{bid},limit=1]'
            self.cmd('scoreboard players set #me ip.t 0', 'scoreboard players set #won ip.t 1',
                     f'scoreboard players set #hrod ip.t {tier}',
                     f'execute positioned {bx} {by} {bz} run function ip:boss/' + (f'{bid}/spawn' if tier == 6 else f'cine/bite_{bid}'))
            self.cam(px + 0.5, py + 2, pz - 3, 0, pitch + 4)
            self.snap(f'boss_{bid}_emerge', wait=1.2)
            self.snap(f'boss_{bid}', wait=3.5)
            self.cmd('tick freeze')
            time.sleep(0.5)
            for name, rel in (('front', '^1.5 ^2 ^7'), ('side', '^7 ^1.5 ^0')):
                self.cmd(f'execute at {b} rotated as {b} run tp {NAME} {rel} facing entity {b} eyes')
                self.snap(f'boss_{bid}_{name}', wait=1.5)
            self.cmd('tick unfreeze')
            time.sleep(0.5)
            self.key('F1')
            self.cmd(f'gamemode survival {NAME}', f'effect give {NAME} minecraft:resistance infinite 4 true',
                     f'attribute {NAME} minecraft:knockback_resistance base set 1')
            for k, atk in atks:
                self.cmd(f'tp {NAME} {px + 0.5} {py} {pz + 0.5} 0 {pitch}',
                         f'execute as {b} run function ip:boss/{bid}/attack_end',
                         f'scoreboard players set {b} ip.cd3 0', f'scoreboard players set {b} ip.cd2 {k}',
                         f'scoreboard players set {b} ip.cd1 999')
                self.snap(f'boss_{bid}_{atk}', wait=1.2)
                self.cmd(f'tp {NAME} {px + 0.5} {py} {pz + 0.5} 0 {pitch}')
                self.snap(f'boss_{bid}_{atk}_2', wait=1.4)
                time.sleep(2)
            self.cmd(f'attribute {NAME} minecraft:knockback_resistance base set 0',
                     f'gamemode spectator {NAME}', f'effect clear {NAME}',
                     f'effect give {NAME} minecraft:night_vision infinite 0 true')
            self.key('F1')
            self.cmd(f'execute as {b} run function ip:creature/silent_kill', 'kill @e[tag=ip.fx]',
                     'kill @e[tag=ip.boss_part]', 'execute as @e[tag=ip.sc] run function ip:creature/silent_kill')
            time.sleep(0.5)

    def leviathan(self):
        head = '@e[tag=ip.b_leviathan,limit=1]'
        self.cmd('scoreboard players set #hrod ip.t 4', 'execute positioned 15 -62 27 run function ip:boss/cine/bite_leviathan')
        self.cam(15, -55, 12, 0, 22)
        self.snap('boss_leviathan_rise', wait=1.2)
        self.snap('boss_leviathan_swim', wait=3.5)
        self.snap('boss_leviathan_swim_2', wait=1.5)
        # freeze the world to look at the serpent up close: front, side, along the body, and from above
        self.cmd('tick freeze')
        time.sleep(0.5)
        for name, rel in (('front', '^2.5 ^1.8 ^5.5'), ('side', '^6 ^1.5 ^-1'), ('behind', '^-3 ^3 ^-9'), ('other_side', '^-6 ^1 ^-3')):
            self.cmd(f'execute at {head} rotated as {head} run tp {NAME} {rel} facing entity {head} eyes')
            self.snap(f'boss_leviathan_{name}', wait=1.5)
        self.cmd(f'execute at {head} run tp {NAME} ~ ~18 ~ 0 89')
        self.snap('boss_leviathan_top', wait=1.5)
        self.cmd('tick unfreeze')
        time.sleep(0.5)
        # phase two, and one of each attack
        self.cmd(f'execute as {head} run data merge entity @s {{Health:400f}}')
        self.cam(15, -54, 10, 0, 22)
        self.snap('boss_leviathan_phase2', wait=2.5)
        # its attacks need a (non-spectator) target: stand on the shore, unhurtable, and watch each one
        self.key('F1')
        self.cmd(f'gamemode survival {NAME}', f'effect give {NAME} minecraft:resistance infinite 4 true',
                 f'attribute {NAME} minecraft:knockback_resistance base set 1')
        for k, atk in ((1, 'beam'), (2, 'roar'), (3, 'breach'), (4, 'storm')):
            self.cmd(f'tp {NAME} 15 -60 12 0 12', f'scoreboard players set {head} ip.cd3 0', f'scoreboard players set {head} ip.cd2 {k}')
            self.snap(f'boss_leviathan_{atk}', wait=1.3)
            self.cmd(f'tp {NAME} 15 -60 12 0 12')
            self.snap(f'boss_leviathan_{atk}_2', wait=1.3)
            time.sleep(2.5)
        self.cmd(f'attribute {NAME} minecraft:knockback_resistance base set 0')
        self.cmd(f'gamemode spectator {NAME}', f'effect clear {NAME} minecraft:resistance')
        self.key('F1')
        self.cmd(f'execute as {head} run function ip:creature/silent_kill', 'kill @e[tag=ip.fx]', 'kill @e[tag=ip.lpart]')

    def poseidon(self):
        ax, ay, az = 36, -59, -4       # the Conduit
        boss = '@e[tag=ip.b_poseidon,limit=1]'
        self.cmd(f'fill {ax - 2} {ay - 2} {az - 2} {ax + 2} {ay - 2} {az + 2} minecraft:dark_prismarine',
                 f'setblock {ax} {ay - 1} {az} minecraft:prismarine',
                 f'setblock {ax} {ay} {az} minecraft:conduit[waterlogged=true]',
                 *[f'fill {ax + x} {ay - 1} {az + z} {ax + x} {ay + 1} {az + z} minecraft:sea_lantern' for x in (-2, 2) for z in (-2, 2)],
                 'scoreboard players set #altar_cd ip.var 0')
        self.cam(ax + 0.5, ay + 3, az - 10, 0, 14)
        self.snap('poseidon_altar', wait=1.5)
        self.cmd(f'execute positioned {ax + 0.5} {ay + 1} {az + 0.5} run function ip:boss/poseidon/spawn')
        self.snap('poseidon_rise', wait=1.0)
        self.snap('poseidon_rise_2', wait=1.2)
        self.snap('poseidon', wait=2.5)
        self.cmd('tick freeze')
        time.sleep(0.5)
        for name, rel in (('front', '^ ^4.5 ^6'), ('side', '^6 ^3.5 ^1'), ('back', '^-2 ^5 ^-7'), ('below', '^1 ^0.5 ^5')):
            self.cmd(f'execute at {boss} rotated as {boss} run tp {NAME} {rel} facing entity {boss} eyes')
            self.snap(f'poseidon_{name}', wait=1.5)
        self.cmd('tick unfreeze')
        time.sleep(0.5)
        # his attacks, watched from in front of the altar (survival, unhurtable)
        self.key('F1')
        self.cmd(f'gamemode survival {NAME}', f'effect give {NAME} minecraft:resistance infinite 4 true',
                 f'attribute {NAME} minecraft:knockback_resistance base set 1')
        spot = f'tp {NAME} {ax + 0.5} {ay - 1} {az - 9} 0 -8'
        for k, atk in ((1, 'volley'), (2, 'ring'), (3, 'rain'), (4, 'call')):
            self.cmd(spot, f'scoreboard players set {boss} ip.cd3 0', f'scoreboard players set {boss} ip.cd2 {k}')
            self.snap(f'poseidon_{atk}', wait=1.2)
            self.cmd(spot)
            self.snap(f'poseidon_{atk}_2', wait=1.3)
            time.sleep(2.0)
        self.cmd('kill @e[tag=ip.minion]', f'tag {boss} remove ip.guard', f'execute as {boss} run data merge entity @s {{Health:900f}}')
        self.cmd(spot)
        self.snap('poseidon_wrath_phase', wait=1.5)
        for k, atk in ((5, 'wrath'), (6, 'whirl')):
            self.cmd(spot, f'scoreboard players set {boss} ip.cd3 0', f'scoreboard players set {boss} ip.cd2 {k}')
            self.snap(f'poseidon_{atk}', wait=1.0)
            self.cmd(spot)
            self.snap(f'poseidon_{atk}_2', wait=1.4)
            time.sleep(2.5)
        self.cmd(f'attribute {NAME} minecraft:knockback_resistance base set 0')
        self.cmd(f'gamemode spectator {NAME}', f'effect clear {NAME} minecraft:resistance')
        self.key('F1')
        self.cmd(f'execute as {boss} run function ip:creature/silent_kill', 'kill @e[tag=ip.fx]', 'kill @e[tag=ip.minion]',
                 'kill @e[type=minecraft:marker,tag=ip.palt]',
                 f'fill {ax - 3} {ay - 1} {az - 3} {ax + 3} {ay + 4} {az + 3} minecraft:air',
                 f'fill {ax - 3} {ay - 2} {az - 3} {ax + 3} {ay - 2} {az + 3} minecraft:smooth_stone',
                 'kill @e[type=minecraft:item]', 'weather clear')

    def vfx(self):
        # the effects library, frozen mid-air: bursts, a shockwave, a helix, a label, a pillar, then lashes
        self.key('F1')
        self.cam(10, -59, 4, 0, 10)
        self.cmd('execute positioned 10 -59 10 run function ip:vfx/big/abyss',
                 'execute positioned 10 -60 10 run function ip:vfx/shock/reef',
                 'execute positioned 7 -60 10 run function ip:vfx/helix/gold',
                 'execute positioned 13 -60 10 run function ip:vfx/label/chest3',
                 'execute positioned 13 -59 10 run function ip:vfx/big/legendary')
        self.snap('vfx_bursts', wait=0.35)
        self.snap('vfx_bursts_later', wait=0.5)
        self.cmd('execute positioned 10 -60 12 run function ip:vfx/pillar/tempest',
                 'execute positioned 10 -60 12 run function ip:vfx/shock/tempest')
        self.snap('vfx_pillar', wait=0.3)
        self.cmd(f'gamemode survival {NAME}', f'tp {NAME} 10 -60 4 0 0')
        for wid in ('barnacle_pike', 'sovereign_pike', 'coral_polespear', 'abyssal_pike'):
            self.cmd(f'execute as {NAME} at @s run function ip:weapon/lash_{wid}')
            self.snap(f'vfx_lash_{wid}', wait=0.25)
            time.sleep(1.0)
        self.cmd(f'execute as {NAME} at @s run function ip:weapon/lash_undertow')
        self.snap('vfx_lash_undertow', wait=0.25)
        self.cmd('execute positioned 10 -60 12 run function ip:vfx/bolt')
        self.snap('vfx_bolt', wait=0.2)
        # endgame weapons: a Squall volley, then a Rip Current blink seen from behind
        self.cmd(f'loot replace entity {NAME} weapon.mainhand loot ip:items/squall_trident',
                 'summon minecraft:husk 12 -60 14 {Tags:["shot.dummy"],NoAI:1b,Silent:1b,Health:500f,attributes:[{id:"minecraft:max_health",base:500d}]}')
        for _ in range(4):
            self.cmd(f'scoreboard players set {NAME} ip.qcd 0', f'execute as {NAME} at @s run function ip:weapon/squall')
            time.sleep(0.15)
        self.snap('vfx_squall', wait=0.1)
        self.snap('vfx_squall_hit', wait=0.4)
        self.cmd('kill @e[tag=shot.dummy]', f'loot replace entity {NAME} weapon.mainhand loot ip:items/undertow',
                 f'tp {NAME} 10 -60 4 0 0', f'scoreboard players set {NAME} ip.bcd 0',
                 f'execute as {NAME} at @s run function ip:weapon/blink')
        self.snap('vfx_blink', wait=0.2)
        self.cmd(f'gamemode spectator {NAME}')
        self.key('F1')

    def hud(self):
        self.cmd(f'gamemode survival {NAME}', f'clear {NAME}', f'loot replace entity {NAME} weapon.mainhand loot ip:items/driftwood_rod',
                 f'scoreboard players set {NAME} ip.tide 620')
        self.cam(10, -60, 14, 0, 10)
        self.snap('hud_tide', wait=3)
        self.cmd(f'scoreboard players set {NAME} ip.tgl 25', f'scoreboard players set {NAME} ip.tgs 3',
                 f'scoreboard players set {NAME} ip.tide 1000')
        self.snap('hud_full_tide', wait=1.5)
        # Struggle
        self.cmd('scoreboard players set #out ip.t 2', 'scoreboard players set #hrod ip.t 1',
                 f'execute as {NAME} positioned 10 -61 24 run function ip:struggle/start',
                 f'scoreboard players set {NAME} ip.sgp 450')
        self.snap('hud_struggle', wait=1.5)
        self.cmd(f'execute as {NAME} run function ip:struggle/cancel')
        # bite alert, as a bobber would show it (a sea creature colours it aqua)
        self.cmd('summon minecraft:marker 10 -60.1 20 {Tags:["shot.bob"]}',
                 'scoreboard players set @e[tag=shot.bob] ip.out 1', 'scoreboard players set @e[tag=shot.bob] ip.hrod 1',
                 'execute as @e[tag=shot.bob] at @s run function ip:fish/bite',
                 'scoreboard players set #bo ip.t 1', f'execute as {NAME} at @s run function ip:fish/bite_owner')
        self.snap('bite_alert', wait=0.6)
        self.cmd('kill @e[tag=shot.bob]')

    def items(self):
        from items import ITEMS
        ids = list(ITEMS)
        self.cmd(f'clear {NAME}', f'gamemode survival {NAME}')
        for iid in ids[:36]:
            self.cmd(f'loot give {NAME} loot ip:items/{iid}')
        self.key('e')
        self.snap('items_1', wait=2)
        self.key('Escape')
        self.cmd(f'clear {NAME}')
        for iid in ids[36:72]:
            self.cmd(f'loot give {NAME} loot ip:items/{iid}')
        self.key('e')
        self.snap('items_2', wait=2)
        self.key('Escape')
        self.cmd(f'clear {NAME}')
        for iid in ids[72:108]:
            self.cmd(f'loot give {NAME} loot ip:items/{iid}')
        self.key('e')
        self.snap('items_3', wait=2)
        self.key('Escape')
        self.cmd(f'clear {NAME}')
        # endgame in hand, first person
        for iid in ('stormcaller_rod', 'undertow', 'squall_trident', 'poseidon_rod', 'poseidon_trident'):
            self.cmd(f'loot replace entity {NAME} weapon.mainhand loot ip:items/{iid}', f'tp {NAME} 10 -60 4 0 10')
            self.snap(f'held_{iid}', wait=1.2)
        self.cmd(f'clear {NAME}')

    def armour(self):
        self.cmd('kill @e[type=minecraft:armor_stand]')
        for i, st in enumerate(('shoreline', 'reef', 'abyssal', 'tempest', 'poseidon')):
            x = 6 + i * 2
            # summon centres whole coordinates on the block, so the stand stands at x.5 z.5
            self.cmd(f'summon minecraft:armor_stand {x}.5 -60 6.5 {{Tags:["shot","shot{i}"],Rotation:[180f,0f],ShowArms:1b}}')
            for part, slot in (('helmet', 'armor.head'), ('chestplate', 'armor.chest'), ('leggings', 'armor.legs'), ('boots', 'armor.feet')):
                self.cmd(f'loot replace entity @e[type=minecraft:armor_stand,tag=shot{i},limit=1] {slot} loot ip:items/{st}_{part}')
        self.cmd(f'gamemode spectator {NAME}')
        self.key('F1')
        self.cam(10.5, -58.6, 1.2, 0, 15)
        self.snap('armour_sets', wait=3)
        # the Crown of Poseidon in place of the helmet
        self.cmd('loot replace entity @e[type=minecraft:armor_stand,tag=shot4,limit=1] armor.head loot ip:items/crown_of_poseidon')
        self.cam(14.5, -58.4, 3.6, 0, 12)
        self.snap('armour_poseidon_crown', wait=2)
        self.key('F1')
        self.cmd('kill @e[type=minecraft:armor_stand]')

    def almanac(self):
        self.cmd(f'gamemode survival {NAME}', f'dialog show {NAME} ip:almanac/main')
        self.snap('almanac_main', wait=2)
        self.cmd(f'dialog show {NAME} ip:almanac/tide')
        self.snap('almanac_tide', wait=1.5)
        self.cmd(f'execute as {NAME} run function ip:guide/bestiary')
        self.snap('almanac_bestiary', wait=1.5)
        self.cmd(f'execute as {NAME} run function ip:menu/stats')
        self.snap('almanac_stats', wait=1.5)
        self.key('Escape')


def main(out):
    prepare(RUN, out, props={'view-distance': '5', 'simulation-distance': '5', 'difficulty': 'easy',
                             'white-list': 'false', 'enforce-whitelist': 'false', 'pause-when-empty-seconds': '0'})
    setup_game(out)
    if os.path.exists(SHOTS):
        shutil.rmtree(SHOTS)
    xvfb = subprocess.Popen(['Xvfb', DISPLAY, '-screen', '0', f'{W}x{H}x24', '-nolisten', 'tcp'])
    time.sleep(2)
    srv = Server(RUN, os.path.join(ROOT, 'vendor', 'server', 'server.jar'))
    ok = srv.start()
    env = dict(os.environ, DISPLAY=DISPLAY, LIBGL_ALWAYS_SOFTWARE='1', MESA_GL_VERSION_OVERRIDE='4.5',
               __GLX_VENDOR_LIBRARY_NAME='mesa')
    log = open(os.path.join(ROOT, 'client.log'), 'w')
    cl = subprocess.Popen(client_cmd(), env=env, stdout=log, stderr=subprocess.STDOUT, cwd=GAME)
    try:
        if not ok:
            print('server did not start')
            return 1
        joined = srv.wait_for(rf'{NAME} joined the game|{NAME}\[.*logged in', 420)
        if not joined:
            print('client did not join; client.log ends with:')
            log.flush()
            print(''.join(open(os.path.join(ROOT, 'client.log'), errors='replace').readlines()[-60:]))
            sh = Shots(srv)
            sh.snap('no_join', wait=0)
            return 1
        sh = Shots(srv)
        time.sleep(8)
        sh.stage()
        time.sleep(6)
        for scene in (sh.creatures, sh.bosses, sh.vfx, sh.hud, sh.items, sh.armour, sh.almanac):
            try:
                scene()
            except Exception as e:  # keep the other scenes
                print('scene failed', scene.__name__, e, flush=True)
        return 0
    finally:
        cl.terminate()
        srv.stop()
        xvfb.terminate()
        dump()


def dump():
    """Print every shot into the job log as base64 JPEG (artifact downloads are not always reachable)."""
    import base64
    if not os.path.isdir(SHOTS):
        return
    for f in sorted(os.listdir(SHOTS)):
        if not f.endswith('.png'):
            continue
        jpg = os.path.join(SHOTS, f[:-4] + '.jpg')
        subprocess.run(['convert', os.path.join(SHOTS, f), '-quality', '85', jpg])
        if not os.path.exists(jpg):
            continue
        b = base64.b64encode(open(jpg, 'rb').read()).decode()
        print(f'@@SHOT {f[:-4]}.jpg {len(b)}')
        for i in range(0, len(b), 3000):
            print('@@' + b[i:i + 3000])
        print('@@END', flush=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out')))
