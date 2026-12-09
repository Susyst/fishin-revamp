"""Bot-player tests: a real 26.3 server (Fabric + Carpet) where fake players actually play the pack.

    python3 tools/player_test.py <outdir>

Needs <outdir>/datapack, <outdir>/botpack (tools/make_botpack.py), vendor/fabric (tools/fetch_vanilla.py
fabric) and vendor/server/server.jar. Bots cast real fishing rods and wait for real bites, reel in,
fight the Struggle, swing rod weapons, use feathers, conches, chests, equipment and Callings, and
fight both bosses to the death. Each check prints [PT] PASS/FAIL; any FAIL or any error in the
server log fails the run (exit 1).
"""
import os
import random
import shutil
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcserver import ROOT, Server, prepare, problems_in  # noqa: E402

RUN = os.path.join(ROOT, 'run-bots')
FABRIC = os.path.join(ROOT, 'vendor', 'fabric')

# arena: a 3-deep pool east of a stone dock, on the superflat ground (surface y = -60)
DOCK_X, Y, Z = 200.5, -60, 200.5
POOL = (204, -63, 192, 222, -61, 208)
WATER_AIM = '212 -61 200'
BOTS = ['Angler', 'Second', 'Third', 'Fourth']


def has(iid, who='Angler'):
    return f'if items entity {who} container.* *[minecraft:custom_data~{{ip:{{id:"{iid}"}}}}]'


class Tests:
    def __init__(self, srv):
        self.s = srv
        self.passed = []
        self.failed = []

    # ------------------------------------------------------------ basics
    def check(self, name, ok, detail=''):
        (self.passed if ok else self.failed).append(name)
        line = f'[PT] {"PASS" if ok else "FAIL"} {name}' + (f'  ({detail})' if detail else '')
        print(line, flush=True)
        self.s.send(f'say {line[:200]}')
        return ok

    def cmd(self, *cs):
        for c in cs:
            self.s.send(c)

    def wait(self, ticks):
        time.sleep(ticks / 20)

    def q(self, cond):
        return self.s.query(cond)

    def until(self, cond, seconds):
        return self.s.wait_until(cond, seconds)

    def score(self, who, obj):
        return self.s.score(who, obj)

    def count(self, iid, who='Angler'):
        return self.s.count(f'clear {who} *[minecraft:custom_data~{{ip:{{id:"{iid}"}}}}] 0') or 0

    def give(self, iid, who='Angler', slot='weapon.mainhand', n=None):
        self.cmd(f'loot replace entity {who} {slot} loot ip:items/{iid}')
        if n:
            self.cmd(f'item modify entity {who} {slot} {{"type":"minecraft:set_count","count":{n}}}')

    def clean_world(self):
        self.cmd('kill @e[type=minecraft:fishing_bobber]',
                 'execute as @e[tag=ip.boss] run function ip:creature/silent_kill',
                 'execute as @e[tag=ip.sc] run function ip:creature/silent_kill',
                 'kill @e[tag=ip.fx]', 'kill @e[type=minecraft:marker,tag=ip.sgm]',
                 'kill @e[type=minecraft:item]', 'kill @e[type=minecraft:experience_orb]',
                 'kill @e[type=minecraft:husk,tag=pt.dummy]', 'kill @e[type=minecraft:text_display,tag=ip.bite]')

    def reset(self, who='Angler', x=DOCK_X, z=Z):
        self.cmd(f'player {who} stop', f'clear {who}', f'effect clear {who}', f'tag {who} remove pt.dry',
                 f'effect give {who} minecraft:saturation infinite 0 true',
                 f'tag {who} remove pt.auto', f'tag {who} remove pt.sneak', f'tag {who} remove pt.chase',
                 f'tag {who} remove pt.jump',
                 f'tp {who} {x} {Y} {z} -90 0', f'player {who} hotbar 1',
                 f'scoreboard players set {who} ip.tide 0', f'scoreboard players set {who} pt.minhp 99999',
                 f'scoreboard players set {who} pt.maxy -999999', f'scoreboard players set {who} ip.lcd 0')
        self.cmd(f'execute as {who} if score @s ip.sg matches 1.. run function ip:struggle/cancel')
        self.cmd(f'execute as {who} run attribute @s minecraft:max_health base set 20',
                 f'effect give {who} minecraft:instant_health 1 10 true')

    def spawn_bot(self, who, x, z):
        self.cmd(f'player {who} spawn at {x} {Y} {z} facing -90 0 in minecraft:overworld in survival',
                 f'gamemode survival {who}')
        ok = self.until(f'if entity @a[name={who},tag=ip.init]', 30)
        self.cmd(f'tag {who} add pt.bot')
        return ok

    # ------------------------------------------------------------ fishing
    def cast(self, who='Angler', aim=WATER_AIM, r=None):
        """Cast, optionally force the bobber's rolls (r1, r2, r3), and wait for the !!! bite alert."""
        self.cmd('scoreboard players set #bite pt 0', 'scoreboard players set #minmy pt 0', 'scoreboard players set #wake pt 0', 'scoreboard players set #held pt 0', 'scoreboard players set #wmk pt 0',
                 f'player {who} look at {aim}', f'player {who} use once')
        if not self.until(self.owns(who), 8):
            return 'no bobber'
        if r is not None:
            for k, v in zip(('ip.r1', 'ip.r2', 'ip.r3'), r):
                self.cmd(f'execute as @e[type=minecraft:fishing_bobber,tag=ip.hk] at @s on origin if entity @s[name={who}] '
                         f'run scoreboard players set @e[type=minecraft:fishing_bobber,tag=ip.hk,sort=nearest,limit=1] {k} {v}')
        if not self.until('if score #bite pt matches 1..', 75):
            return 'no bite alert in 75s (lowest settled bobber speed %s)' % self.score('#minmy', 'pt')
        return None

    @staticmethod
    def owns(who):
        return f'as @e[type=minecraft:fishing_bobber,tag=ip.hk] on origin if entity @s[name={who}]'

    def reel(self, who='Angler'):
        self.cmd(f'player {who} use once')
        self.wait(10)

    def fish(self, name, rod, r, who='Angler'):
        """Cast with forced rolls and reel in on the bite. Returns True if the bite came."""
        self.give(rod, who)
        self.cmd(f'enchant {who} minecraft:lure 3')
        err = self.cast(who, r=r)
        self.check(f'{name}: bite alert shown', err is None, err or '')
        self.reel(who)
        return err is None

    # ------------------------------------------------------------ scenarios
    def t_setup(self):
        self.check('bot got the Almanac on join', self.q(has('almanac')) or self.q('if items entity Angler container.* *[minecraft:custom_data~{ip:{book:"1"}}]'))
        self.check('bot is initialised', self.q('if entity @a[name=Angler,tag=ip.init]'))

    def t_almanac(self):
        self.reset()
        self.give('almanac')
        before = self.score('Angler', 'ip.opens') or 0
        self.cmd('player Angler use once')
        self.wait(10)
        after = self.score('Angler', 'ip.opens') or 0
        self.check('Almanac opens on right click (main hand)', after == before + 1, f'{before} -> {after}')
        self.cmd('clear Angler')
        self.give('almanac', slot='weapon.offhand')
        self.cmd('player Angler use once')
        self.wait(10)
        after2 = self.score('Angler', 'ip.opens') or 0
        self.check('Almanac opens from the offhand', after2 == after + 1, f'{after} -> {after2}')
        # every menu button runs without error
        for n in (1, 6, 7, 8, 8, 8, 10):
            self.cmd(f'execute as Angler run trigger ip.menu set {n}')
            self.wait(3)
        self.check('menu buttons reset the trigger', (self.score('Angler', 'ip.menu') or 0) == 0)
        self.check('bite alert setting cycles back to loud', (self.score('Angler', 'ip.alert') or 0) == 0)

    def t_lashes(self):
        for wid in ('barnacle_pike', 'coral_polespear', 'abyssal_pike', 'undertow', 'sovereign_pike'):
            self.reset(x=196.5)
            self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]',
                     f'summon minecraft:husk {196.5 + 4} {Y} {Z} {{Tags:["pt.dummy"],NoAI:1b,PersistenceRequired:1b,Health:40f,'
                     'attributes:[{id:"minecraft:max_health",base:40d}]}')
            self.give(wid)
            self.cmd(f'player Angler look at {196.5 + 4} {Y + 1} {Z}')
            self.wait(4)
            self.cmd('player Angler use once')
            self.wait(8)
            hp = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
            self.check(f'{wid}: lash hits a mob 4 blocks away', hp is not None and 0 < hp < 400, f'health x10 = {hp}')
            cd = self.score('Angler', 'ip.lcd') or 0
            self.check(f'{wid}: lash goes on cooldown', cd > 0, f'cooldown {cd}')
            self.cmd('player Angler use once')
            self.wait(4)
            hp2 = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
            self.check(f'{wid}: no second hit during cooldown', hp2 == hp, f'{hp} -> {hp2}')
        # v0.6.1: abilities hit every mob, not only sea creatures (a cow and a skeleton here)
        for mob in ('cow', 'skeleton'):
            self.reset(x=196.5)
            self.cmd(f'kill @e[type=minecraft:{mob},tag=pt.dummy]',
                     f'summon minecraft:{mob} {196.5 + 4} {Y} {Z} {{Tags:["pt.dummy"],NoAI:1b,PersistenceRequired:1b,Health:40f,'
                     'attributes:[{id:"minecraft:max_health",base:40d}]}')
            self.give('barnacle_pike')
            self.cmd(f'player Angler look at {196.5 + 4} {Y + 1} {Z}')
            self.wait(4)
            self.cmd('player Angler use once')
            self.wait(8)
            hp = self.s.count(f'data get entity @e[type=minecraft:{mob},tag=pt.dummy,limit=1] Health 10')
            self.check(f'barnacle_pike: thrust hits a {mob} (not a sea creature, 40% damage)', hp is not None and 0 < hp < 400, f'health x10 = {hp}')
            self.cmd(f'kill @e[type=minecraft:{mob},tag=pt.dummy]')
        # long reach on left click: the attack_range component (Carpet bots can't use it, real clients do)
        for wid in ('barnacle_pike', 'coral_polespear', 'abyssal_pike', 'undertow', 'sovereign_pike'):
            self.reset()
            self.give(wid)
            self.check(f'{wid}: has a long attack reach', self.q('if items entity Angler weapon.mainhand *[minecraft:attack_range]'))
        self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]')

    def t_endgame(self):
        """Undertow blinks forward, hits what is near the landing and heals; the Squall Trident fires homing bolts."""
        x0 = 188.5
        # v0.8: tagged as a sea creature, since fishing weapons only do 40% to anything else
        dummy = lambda x, hp: (f'summon minecraft:husk {x} {Y} {Z} {{Tags:["pt.dummy","ip.sea"],NoAI:1b,Silent:1b,PersistenceRequired:1b,'
                               f'Health:{hp}f,attributes:[{{id:"minecraft:max_health",base:{hp}d}}]}}')
        # ---- v0.8 tridents: the Reefspine and Gloomtide tridents throw homing tridents
        for wid in ('driftwood_trident', 'reefspine_trident', 'gloomtide_trident'):
            self.reset(x=x0)
            self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]', dummy(x0 + 7, 300), 'scoreboard players set Angler ip.qcd 0')
            self.give(wid)
            self.wait(6)
            self.cmd(f'player Angler look at {x0 + 7} {Y + 1} {Z}')
            self.wait(3)
            self.cmd('player Angler use continuous')
            self.wait(20)
            self.cmd('player Angler stop')
            self.wait(25)
            hp = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
            self.check(f'{wid}: thrown tridents bend in and hurt a sea creature', hp is not None and hp < 3000, f'health x10 3000 -> {hp}')
        # ---- retired weapons and the old blink Undertow are reforged
        self.give('barnacle_pike')
        self.cmd('give Angler minecraft:carrot_on_a_stick[minecraft:custom_data={ip:{id:"kelp_whip",rw:"1"}}]',
                 'give Angler minecraft:carrot_on_a_stick[minecraft:custom_data={ip:{id:"calling_hunt"}}]',
                 'give Angler minecraft:carrot_on_a_stick[minecraft:custom_data={ip:{id:"undertow",ew:"blink"}}]')
        self.wait(25)
        self.check('v0.8: a Kelp Whip is reforged into a Barnacle Pike', self.count('barnacle_pike') >= 2 and self.count('kelp_whip') == 0)
        self.check('v0.8: a Calling becomes a Relic Shard', self.count('relic_shard') >= 1 and self.count('calling_hunt') == 0)
        self.check('v0.8: the old blink Undertow becomes the Undertow polespear',
                   self.q('if items entity Angler container.* *[minecraft:custom_data~{ip:{id:"undertow",rw:"1"}}]'))
        # ---- v0.8.1 Lord of the Sea: blink 8 blocks, 10 damage where you land, Resistance I
        self.reset(x=x0)
        self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]', dummy(x0 + 8, 300), 'scoreboard players set Angler ip.bcd 0')
        self.give('lord_of_the_sea')
        self.wait(6)
        self.cmd(f'player Angler look at {x0 + 12} {Y + 1.6} {Z}')
        self.wait(3)
        bx0 = self.s.count('data get entity Angler Pos[0] 10')
        self.cmd('player Angler use once')
        self.wait(4)
        res = self.q('if data entity Angler active_effects[{id:"minecraft:resistance"}]')
        bx = self.s.count('data get entity Angler Pos[0] 10')
        self.check('lord of the sea: blinks forward', bx is not None and bx0 is not None and bx - bx0 >= 50, f'x10 {bx0} -> {bx}')
        self.check('lord of the sea: gives Resistance I', res)
        hp = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
        self.check('lord of the sea: hurts a sea creature where you land', hp is not None and hp < 3000, f'health x10 3000 -> {hp}')
        # ---- Squall Trident: hold right click
        self.reset(x=x0)
        self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]', dummy(x0 + 7, 300))
        self.give('squall_trident')
        self.cmd(f'player Angler look at {x0 + 7} {Y + 1} {Z}')
        self.wait(4)
        self.cmd('player Angler use continuous')
        self.wait(30)
        self.cmd('player Angler stop')
        self.wait(30)
        hp = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
        self.check('squall trident: holding right click fires a stream of bolts that hit', hp is not None and hp <= 3000 - 280,
                   f'health x10 3000 -> {hp}')
        self.check('squall trident: no bolts left flying', not self.q('if entity @e[type=minecraft:item_display,tag=ip.qb]'))
        self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]')
        # ---- Trident of Poseidon: three lightning tridents, then the Tidal Wave on sneak + right click
        self.reset(x=x0)
        self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]', dummy(x0 + 8, 500),
                 'scoreboard players set Angler ip.pcd 0', 'scoreboard players set Angler ip.wcd 0')
        self.give('poseidon_trident')
        self.cmd(f'player Angler look at {x0 + 8} {Y + 1} {Z}')
        self.wait(4)
        self.cmd('player Angler use once')
        self.wait(2)
        self.check('trident of poseidon: throw goes on cooldown', (self.score('Angler', 'ip.pcd') or 0) > 0)
        self.wait(25)
        hp = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
        self.check('trident of poseidon: lightning hits for about 14 (less armour)', hp is not None and hp <= 5000 - 120, f'health x10 5000 -> {hp}')
        self.check('trident of poseidon: no tridents left flying', not self.q('if entity @e[type=minecraft:item_display,tag=ip.pb]'))
        hx = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Pos[0] 10')
        self.cmd('tag Angler add pt.sneak')
        self.wait(2)
        self.cmd('player Angler use once')
        self.wait(3)
        self.cmd('tag Angler remove pt.sneak')
        self.wait(20)
        hp2 = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Health 10')
        hx2 = self.s.count('data get entity @e[type=minecraft:husk,tag=pt.dummy,limit=1] Pos[0] 10')
        self.check('tidal wave: hits for 20', hp is not None and hp2 is not None and hp - hp2 >= 200, f'health x10 {hp} -> {hp2}')
        self.check('tidal wave: knocks mobs back', hx is not None and hx2 is not None and hx2 > hx, f'x x10 {hx} -> {hx2}')
        self.check('tidal wave: goes on a 30 second cooldown', (self.score('Angler', 'ip.wcd') or 0) > 300)
        self.check('tidal wave: the wave ends', not self.q('if entity @e[type=minecraft:marker,tag=ip.wave]'))
        self.cmd('kill @e[type=minecraft:husk,tag=pt.dummy]')

    def t_mythic_hits(self):
        """v0.8.5: every kind of weapon hurts the Mythic bosses, aimed where the player SEES the body
        (the whale's head is ~5 blocks ahead of its hitbox mob)."""
        bx, by = 170.5, Y
        # boss: (front of the body, back of the body or None, middle height below the body model, parts, full weapon sweep)
        reach = {'timingila': (4.2, -4.2, 1.8, 2, True), 'kerys': (2.4, None, 1.8, 1, True),
                 'mossback': (2.8, -1.9, 2.15, 2, False), 'venomfin': (2.4, None, 1.65, 1, False),
                 'gloomjaw': (3.1, -1.8, 1.4, 2, False), 'thunderhide': (3.8, -4.6, 2.05, 4, False)}
        for bid in reach:
            self.clean_world()
            self.reset(x=bx + 9)
            self.cmd('effect give Angler minecraft:resistance infinite 4 true', 'effect give Angler minecraft:regeneration infinite 4 true',
                     'scoreboard players set #me ip.t 0', 'scoreboard players set #won ip.t 0',
                     f'execute positioned {bx} {by} {Z} run function ip:boss/{bid}/spawn')
            q = f'@e[tag=ip.boss,tag=ip.b_{bid},limit=1]'
            ok = self.until(f'if entity @e[tag=ip.b_{bid},tag=!ip.intro]', 12)
            self.check(f'mythic {bid}: spawns and finishes its intro', ok)
            if not ok:
                continue
            nparts = self.s.count(f'execute if entity @e[type=minecraft:interaction,tag=ip.bpart_{bid}]')
            self.check(f'mythic {bid}: has its body hitboxes', (nparts or 0) == reach[bid][3], f'{nparts}')

            def hold():
                # keep it still and quiet: no attacks, no drifting away, facing the bot (+x)
                self.cmd(f'execute as {q} run function ip:boss/{bid}/attack_end', f'scoreboard players set {q} ip.cd1 9999',
                         f'tp {q} {bx} {by + 0.5} {Z} -90 0', f'tag {q} add ip.still', 'kill @e[tag=ip.fx]', 'kill @e[tag=ip.minion]')

            hold()
            self.wait(4)
            ry = self.s.count(f'execute as {q} on passengers if entity @s[type=minecraft:item_display] run data get entity @s Pos[1] 100')
            by_ = self.s.count(f'data get entity {q} Pos[1] 100')
            px = self.s.count(f'execute as @e[type=minecraft:interaction,tag=ip.bpart_{bid},tag=ip.bpk0,limit=1] run data get entity @s Pos[0] 100')
            py = self.s.count(f'execute as @e[type=minecraft:interaction,tag=ip.bpart_{bid},tag=ip.bpk0,limit=1] run data get entity @s Pos[1] 100')
            print(f'[PT] info {bid} hitbox y {by_}, body model y {ry}, front box x {px} y {py} (x100)', flush=True)
            mid = (ry or by_ * 1) / 100 - reach[bid][2]   # the middle of the body the player sees

            def hp():
                return self.s.count(f'data get entity {q} Health 10')

            def trial(name, x, setup, act, look, wait=25, item=None, y=None):
                self.reset(x=x)
                self.cmd('effect give Angler minecraft:resistance infinite 4 true', 'effect give Angler minecraft:regeneration infinite 4 true')
                if y is not None:
                    self.cmd(f'tp Angler {x} {y} {Z} 90 0')
                hold()
                if item:
                    self.give(item)
                for c in setup:
                    self.cmd(c)
                self.wait(8)
                hold()
                self.cmd(f'player Angler look at {look}')
                self.wait(3)
                h0 = hp()
                for c in act:
                    self.cmd(c)
                    self.wait(2)
                self.wait(wait)
                h1 = hp()
                self.check(f'mythic {bid}: {name} hurts it', h0 is not None and h1 is not None and h1 < h0, f'health x10 {h0} -> {h1}')
                self.cmd('player Angler stop')
                self.wait(12)

            fx, tx, _, _, full = reach[bid]
            face = f'{bx + fx} {mid:.2f} {Z}'
            # the bot stands on a pillar at body height so it can reach what it sees
            stand = round(mid - 1.0, 2)
            pyl = max(int(stand) - 1, int(Y))    # the pillar top; never dig into the ground
            stand = pyl + 1
            self.cmd(f'fill {int(bx + fx + 1)} {pyl} {int(Z) - 1} {int(bx + fx + 5)} {pyl} {int(Z) + 1} minecraft:stone')
            trial('melee on the front of its body', bx + fx + 2.2, [], ['player Angler attack once'], face,
                  item='lord_of_the_sea', y=int(stand))
            if tx is not None:
                self.cmd(f'fill {int(bx + tx - 5)} {pyl} {int(Z) - 1} {int(bx + tx - 1)} {pyl} {int(Z) + 1} minecraft:stone')
                self.reset(x=bx + tx - 2.2)
                trial('melee on its tail', bx + tx - 2.2, [], ['player Angler attack once'], f'{bx + tx} {mid:.2f} {Z}',
                      item='lord_of_the_sea', y=int(stand))
            # right-click weapons aimed straight at the body (the body box must not swallow the click)
            for wid in (('driftwood_trident', 'reefspine_trident', 'gloomtide_trident', 'squall_trident') if full else ('driftwood_trident',)):
                trial(f'{wid} thrown at its body from close', bx + fx + 2.2, ['scoreboard players set Angler ip.qcd 0'],
                      ['player Angler use continuous'], face, wait=30, item=wid, y=int(stand))
            if full:
                trial('poseidon trident bolts', bx + fx + 2.2, ['scoreboard players set Angler ip.pcd 0'], ['player Angler use once'],
                      face, wait=30, item='poseidon_trident', y=int(stand))
            for wid in (('barnacle_pike', 'coral_polespear', 'abyssal_pike', 'undertow', 'sovereign_pike') if full else ('barnacle_pike',)):
                trial(f'{wid} thrust at its body', bx + fx + 2.2, ['scoreboard players set Angler ip.lcd 0'], ['player Angler use once'],
                      face, wait=15, item=wid, y=int(stand))
            # the Lord of the Sea: blink at the face from range, on open ground
            self.cmd(f'fill {int(bx + fx + 1)} {pyl} {int(Z) - 1} {int(bx + fx + 5)} {pyl} {int(Z) + 1} minecraft:air')
            trial('lord of the sea blink at its face', bx + fx + 9, ['scoreboard players set Angler ip.bcd 0'], ['player Angler use once'],
                  f'{bx + fx} {by + 1.6} {Z}', wait=15, item='lord_of_the_sea')
            self.cmd(f'execute as {q} run function ip:boss/die')
            self.wait(40)
            self.check(f'mythic {bid}: body hitboxes go with it', not self.q('if entity @e[type=minecraft:interaction,tag=ip.bpart]'))
            self.cmd(f'execute as {q} run function ip:creature/silent_kill', 'effect clear Angler',
                     f'fill {int(bx - 12)} {pyl} {int(Z) - 1} {int(bx + 12)} {pyl} {int(Z) + 1} minecraft:air',
                     'kill @e[type=minecraft:item]')
            self.wait(10)

    def t_mythic_trip(self, n, bid, gift, die=False):
        """v0.8.5 sweep: the whole Mythic trip on a real server: hook it with the Mythcaller Rod, the sea drags
        you to its arena, it rises, you win, you get its gift, the whirlpool sends you home (and, with die=True,
        dying in the Mythic Sea keeps your items and brings you home)."""
        self.reset()
        self.clean_world()
        self.cmd('execute as Angler run function ip:admin/mythbound', f'scoreboard players set #mythfix ip.var {n}',
                 'tag Angler add pt.auto', 'effect give Angler minecraft:resistance infinite 4 true',
                 'effect give Angler minecraft:water_breathing infinite 0 true')
        g0 = self.count(gift)
        if not self.fish(f'mythic {bid}', 'mythcaller_rod', (0, 0, 999)):
            return
        self.until('unless score Angler ip.sg matches 1..', 45)
        ok = self.until('if entity @a[name=Angler,tag=ip.inmyth]', 20)
        self.check(f'mythic trip {bid}: the sea drags the angler to the Mythic Sea', ok)
        if not ok:
            self.cmd('scoreboard players reset #mythfix ip.var')
            return
        self.check(f'mythic trip {bid}: the angler is in the Mythic Sea dimension',
                   self.q('in ip:mythic_sea if entity @a[name=Angler,distance=0..]'))
        ok = self.until(f'if entity @e[tag=ip.boss,tag=ip.b_{bid},tag=!ip.intro]', 25)
        self.check(f'mythic trip {bid}: the boss rises in its arena', ok)
        self.check(f'mythic trip {bid}: keep_inventory is on during the fight', self.q('if score #kiset ip.var matches 1'))
        if die and ok:
            self.give('mythcaller_rod')
            self.cmd('effect clear Angler minecraft:resistance', 'kill Angler')
            self.wait(40)
            if not self.q('if entity @a[name=Angler]'):
                self.spawn_bot('Angler', DOCK_X, Z)
            back = self.until('in minecraft:overworld if entity @a[name=Angler,distance=0..,tag=!ip.inmyth]', 15)
            self.check(f'mythic trip {bid}: dying there brings you home', back)
            self.check(f'mythic trip {bid}: dying there keeps your items', self.count('mythcaller_rod') >= 1)
            self.cmd(f'execute as @e[tag=ip.b_{bid}] run item replace entity @s weapon.offhand with minecraft:air')
            closed = self.until('unless entity @e[type=minecraft:marker,tag=ip.marena]', 30)
            self.check(f'mythic trip {bid}: the arena closes after the fight', closed)
        elif ok:
            # the win: its death protection is used up
            self.cmd(f'execute as @e[tag=ip.b_{bid}] run item replace entity @s weapon.offhand with minecraft:air')
            gone = self.until(f'unless entity @e[tag=ip.b_{bid}]', 20)
            self.check(f'mythic trip {bid}: the boss dies', gone)
            self.wait(40)
            self.check(f'mythic trip {bid}: you get its gift', self.count(gift) > g0, f'{g0} -> {self.count(gift)}')
            home = self.until('in minecraft:overworld if entity @a[name=Angler,distance=0..,tag=!ip.inmyth]', 30)
            self.check(f'mythic trip {bid}: the whirlpool sends you home', home)
            if home:
                x = self.s.count('data get entity Angler Pos[0] 10')
                self.check(f'mythic trip {bid}: home is where you left from', x is not None and abs(x - int(DOCK_X * 10)) <= 30, f'x10 {x}')
        self.wait(20)
        self.check(f'mythic trip {bid}: keep_inventory is back to the server setting', self.q('unless score #kiset ip.var matches 1'))
        self.check(f'mythic trip {bid}: nothing left behind',
                   not self.q('if entity @e[tag=ip.boss]') and not self.q('if entity @e[type=minecraft:interaction,tag=ip.bpart]')
                   and not self.q('if entity @e[tag=ip.boss_part]') and not self.q('if entity @e[tag=ip.mtrip]'))
        self.cmd('scoreboard players reset #mythfix ip.var', 'tag Angler remove pt.auto')
        if not self.q('if entity @a[name=Angler]'):
            self.spawn_bot('Angler', DOCK_X, Z)


    def t_riptide(self):
        self.reset()
        self.give('riptide_feather', n=3)
        self.cmd('player Angler look at 230 -40 200')
        self.wait(4)
        self.cmd('scoreboard players set #imp pt 0', 'player Angler use continuous')
        self.wait(18)
        cd = self.score('Angler', 'ip.ripcd') or 0
        self.wait(12)
        self.cmd('player Angler stop')
        self.wait(20)
        print(f'[PT] info riptide: impulse tag seen on {self.score("#imp", "pt")} ticks', flush=True)
        top = self.score('Angler', 'pt.maxy') or 0
        self.check('Riptide Feather launches you', top >= (Y + 3) * 100, f'peak y = {top / 100}')
        left = self.count('riptide_feather')
        self.check('Riptide Feather uses up one feather', left == 2, f'{left} left')
        self.check('Riptide Feather has a cooldown', cd > 0, f'{cd} ticks')

    def t_bubble(self):
        # Bubble Charm: a second jump in mid-air over water
        self.reset()
        self.give('bubble_charm', slot='weapon.offhand')
        self.wait(6)
        self.cmd('tp Angler 207.5 -58 200.5', 'scoreboard players set Angler pt.maxy -999999')
        self.wait(1)
        self.cmd('scoreboard players set #imp pt 0', 'tag Angler add pt.jump')
        self.wait(3)
        self.cmd('tag Angler remove pt.jump')
        self.wait(20)
        top = self.score('Angler', 'pt.maxy') or -999999
        print(f'[PT] info bubble: impulse tag seen on {self.score("#imp", "pt")} ticks', flush=True)
        self.check('Bubble Charm gives an extra jump over water', top >= -5720, f'peak y = {top / 100} (started at -58)')
        self.reset()

    def t_conches(self):
        for cid in ('calm', 'moon', 'storm'):
            self.reset()
            self.cmd('function ip:conch/end')
            self.give(f'{cid}_conch')
            self.cmd('player Angler use continuous')
            self.wait(30)
            self.cmd('player Angler stop')
            self.wait(4)
            st = self.score('#conch', 'ip.var')
            want = {'calm': 1, 'moon': 2, 'storm': 3}[cid]
            self.check(f'{cid} conch changes the sea for everyone', st == want, f'#conch = {st}')
            cd = self.score('Angler', f'ip.cc_{cid}') or 0
            self.check(f'{cid} conch goes on a 10 minute cooldown', cd >= 590, f'{cd}s')
            self.cmd('function ip:conch/end')

    def t_equipment(self):
        # v0.8: equipment sets (Sea Ward + Sea Slayer per piece, set bonus with all 4)
        self.reset()
        self.cmd('execute as Angler run trigger ip.menu set 2')
        self.wait(4)
        base = self.score('Angler', 'ip.sw') or 0
        self.give('tidepool_neck')
        self.cmd('player Angler use once')
        self.wait(12)
        self.check('Tidepool Charm equips on right click', self.count('tidepool_neck') == 0)
        sw = self.score('Angler', 'ip.sw') or 0
        self.check('Tidepool Charm adds Sea Ward', sw == base + 3, f'{base} -> {sw}')
        for piece in ('cloak', 'belt', 'brace'):
            self.give(f'tidepool_{piece}')
            self.wait(4)
            self.cmd('player Angler use once')
            self.wait(12)
        self.wait(14)
        self.check('all 4 Tidepool pieces turn on the set bonus', self.q('if entity @a[name=Angler,tag=ip.eqs1]'))
        for n in (2, 3, 4, 5):
            self.cmd(f'execute as Angler run trigger ip.menu set {n}')
            self.wait(6)
        self.wait(14)
        self.check('unequip from the menu gives the pieces back', self.count('tidepool_neck') == 1 and self.count('tidepool_brace') == 1)
        sw2 = self.score('Angler', 'ip.sw') or 0
        self.check('unequip removes the stat and the set bonus', sw2 == base and not self.q('if entity @a[name=Angler,tag=ip.eqs1]'), f'{sw} -> {sw2}')
        # armour sets give Sea Ward
        self.reset()
        sw0 = self.score('Angler', 'ip.sw') or 0
        for part, slot in (('helmet', 'armor.head'), ('chestplate', 'armor.chest'), ('leggings', 'armor.legs'), ('boots', 'armor.feet')):
            self.give(f'reef_{part}', slot=slot)
        self.wait(14)
        sw = self.score('Angler', 'ip.sw') or 0
        self.check('Reef armour gives Sea Ward', sw > sw0, f'{sw0} -> {sw}')
        self.cmd('clear Angler')

    def t_callings(self):
        # v0.8: Callings are gone; the Heart of the Deep still gives a permanent heart
        self.reset()
        self.wait(10)   # armour from the last test still counts until its modifiers are gone
        mh0 = self.s.count('attribute Angler minecraft:max_health get 10')
        lv0 = self.score('Angler', 'ip.hotd') or 0
        self.give('heart_of_deep')
        self.cmd('player Angler use continuous')
        self.wait(50)
        self.cmd('player Angler stop')
        self.wait(25)
        mh = self.s.count('attribute Angler minecraft:max_health get 10')
        self.check('Heart of the Deep adds a heart', mh is not None and mh0 is not None and mh >= mh0 + 20, f'{mh0} -> {mh}')
        lv = self.score('Angler', 'ip.hotd') or 0
        self.check('Heart of the Deep counts a level', lv == lv0 + 1, f'{lv0} -> {lv}')
        # v0.8.1: Swallowed Sun (attack and mining speed) and Rune of the Coil (armor)
        for iid, sc, attr, gain in (('swallowed_sun', 'ip.msun', 'attack_speed', 1), ('coil_rune', 'ip.mcoil', 'armor', 15)):
            self.reset()
            self.wait(5)
            a0 = self.s.count(f'attribute Angler minecraft:{attr} get 100')
            l0 = self.score('Angler', sc) or 0
            self.give(iid)
            self.cmd('player Angler use continuous')
            self.wait(50)
            self.cmd('player Angler stop')
            self.wait(25)
            a = self.s.count(f'attribute Angler minecraft:{attr} get 100')
            l = self.score('Angler', sc) or 0
            self.check(f'{iid}: counts a level', l == l0 + 1, f'{l0} -> {l}')
            self.check(f'{iid}: raises {attr}', a is not None and a0 is not None and a >= a0 + gain, f'x100 {a0} -> {a}')

    def t_give_gear(self):
        # the operator test kit: every piece of armour and every equipment set lands in the chests
        # on the land west of the dock (where the weapon tests stand), away from the dock water
        gx, gy = 188.5, Y
        self.reset(x=gx)
        self.cmd('execute as Angler run function ip:admin/give_gear')
        self.wait(10)
        for iid in ('reef_chestplate', 'poseidon_helmet', 'mythbound_boots', 'tidepool_neck', 'sovereign_brace', 'lord_of_the_sea',
                    'barnacle_pike', 'coral_polespear', 'sovereign_pike'):
            ok = False
            for dx in (2, 3, 4):
                for dz in range(-5, 6):
                    if self.q(f'positioned {gx + dx} {int(gy)} {Z + dz} align xyz if items block ~ ~ ~ container.* *[minecraft:custom_data~{{ip:{{id:"{iid}"}}}}]'):
                        ok = True
                        break
                if ok:
                    break
            self.check(f'give_gear: {iid} is in the chests', ok)
        self.cmd(f'fill {int(gx) - 6} {gy - 1} {int(Z) - 6} {int(gx) + 6} {gy + 1} {int(Z) + 6} minecraft:air replace minecraft:chest')

    def t_chests(self):
        for cid in ('sea_chest', 'great_sea_chest', 'will_of_ocean'):
            self.reset()
            self.give(cid)
            self.cmd('player Angler use continuous')
            self.wait(16)
            self.cmd('player Angler stop')
            self.wait(50)
            n = self.s.count('clear Angler * 0')
            self.check(f'{cid}: opening it gives loot', (n or 0) > 0 and self.count(cid) == 0, f'{n} items')

    def t_upgrades(self):
        self.reset()
        self.cmd('item replace entity Angler weapon.mainhand with minecraft:iron_pickaxe')
        self.give('prismarine_core', slot='weapon.offhand')
        self.cmd('player Angler use continuous')
        self.wait(30)
        self.cmd('player Angler stop')
        self.wait(4)
        self.check('Prismarine Core upgrades the pickaxe by right click',
                   self.q('if items entity Angler weapon.mainhand minecraft:iron_pickaxe[minecraft:custom_data~{ip:{core:"1"}}]'))
        self.check('Prismarine Core is used up', self.count('prismarine_core') == 0 and
                   not self.q('if items entity Angler weapon.offhand *[minecraft:custom_data~{ip:{id:"prismarine_core"}}]'))
        self.reset()
        self.cmd('item replace entity Angler weapon.mainhand with minecraft:iron_sword')
        self.give('shark_tooth', slot='weapon.offhand')
        self.cmd('player Angler use continuous')
        self.wait(30)
        self.cmd('player Angler stop')
        self.wait(4)
        self.check('Shark Tooth upgrades the sword by right click',
                   self.q('if items entity Angler weapon.mainhand minecraft:iron_sword[minecraft:custom_data~{ip:{tooth:"1"}}]'))

    def t_fishing(self):
        # a plain catch with a custom rod adds Tide
        self.reset()
        self.clean_world()
        if self.fish('normal catch', 'driftwood_rod', (999, 999, 999)):
            wake = self.score('#wake', 'pt') or 0
            self.check('v0.7.1: the yellow wake swims in for about 3 s before the bite', 40 <= wake <= 70,
                       f"{wake} ticks; held {self.score('#held', 'pt')}, wake marker {self.score('#wmk', 'pt')}")
            tide = self.score('Angler', 'ip.tide') or 0
            self.check('normal catch: Tide goes up by at least 40 (v0.6.1)', tide >= 40, f'tide {tide}')
        # v0.6.1: the Tide Tonic adds 150 Tide
        self.reset()
        self.give('tide_tonic', n=2)
        self.cmd('player Angler use continuous')
        self.wait(34)
        self.cmd('player Angler stop')
        tide = self.score('Angler', 'ip.tide') or 0
        self.check('Tide Tonic: drinking it adds 150 Tide', tide >= 150, f'tide {tide}')
        left = self.count('tide_tonic')
        self.check('Tide Tonic: one used, then it is on cooldown', left == 1, f'{left} left')
        # a vanilla rod also gets the alert
        self.reset()
        self.cmd('item replace entity Angler weapon.mainhand with minecraft:fishing_rod', 'enchant Angler minecraft:lure 3')
        err = self.cast()
        self.check('vanilla rod: bite alert shown', err is None, err or '')
        self.reel()
        self.check('vanilla rod: no Tide', (self.score('Angler', 'ip.tide') or 0) == 0)

        # sea creature
        self.reset()
        self.clean_world()
        if self.fish('sea creature', 'driftwood_rod', (0, 999, 999)):
            ok = self.until('if entity @e[tag=ip.sc,tag=!ip.boss,tag=!ip.minion]', 6)
            self.check('sea creature: one comes out of the water', ok)
            if ok:
                self.cmd('effect give Angler minecraft:resistance infinite 2 true', 'scoreboard players set Angler pt.minhp 99999')
                full = self.s.count('data get entity Angler Health 10') or 200
                self.wait(200)
                hp = self.score('Angler', 'pt.minhp')
                self.check('sea creature: it attacks the angler', hp is not None and hp < full, f'health x10 {full} -> lowest {hp}')
                self.cmd('execute as @e[tag=ip.sc,tag=!ip.boss] run damage @s 1000 minecraft:player_attack by Angler')
                self.wait(10)
                self.check('sea creature: drops loot when killed', self.until('if entity @e[type=minecraft:item]', 4))
        # rare creature through a won Struggle
        self.reset()
        self.clean_world()
        self.cmd('tag Angler add pt.auto')
        if self.fish('rare creature', 'driftwood_rod', (0, 999, 0)):
            sg = self.score('Angler', 'ip.sg')
            self.check('rare creature: the Struggle starts', sg == 2, f'ip.sg = {sg}')
            done = self.until('unless score Angler ip.sg matches 1..', 45)
            self.check('rare creature: autopilot wins the Struggle', done)
            self.check('rare creature: it spawns after the win', self.until('if entity @e[tag=ip.rarec]', 5))
        # losing a Struggle: never reel
        self.reset()
        self.clean_world()
        self.cmd('scoreboard players set Angler ip.tide 400')
        if self.fish('Struggle lost', 'driftwood_rod', (999, 999, 0)):
            self.check('lost Struggle: it starts', (self.score('Angler', 'ip.sg') or 0) == 4)
            done = self.until('unless score Angler ip.sg matches 1..', 45)
            self.check('lost Struggle: the catch slips off', done)
            self.check('lost Struggle: no trophy', self.count('trophy_fish') == 0)
            self.check('lost Struggle: costs Tide', (self.score('Angler', 'ip.tide') or 0) < 400)
        # snapping the line: always reel
        self.reset()
        self.clean_world()
        if self.fish('Struggle snapped', 'driftwood_rod', (999, 999, 0)):
            self.cmd('tag Angler add pt.sneak')
            done = self.until('unless score Angler ip.sg matches 1..', 45)
            self.check('snapped Struggle: the line snaps when you over-reel', done)
            self.cmd('tag Angler remove pt.sneak')
        # trophy fish
        self.reset()
        self.clean_world()
        self.cmd('tag Angler add pt.auto')
        if self.fish('trophy fish', 'driftwood_rod', (999, 999, 0)):
            self.until('unless score Angler ip.sg matches 1..', 45)
            self.check('trophy fish: you get it after the win', self.until(has('trophy_fish'), 5))
        # v0.8: no treasure catches (Sea Chests come from Tidal Waves)
        self.reset()
        self.clean_world()
        if self.fish('low treasure roll', 'driftwood_rod', (999, 0, 999)):
            self.wait(40)
            self.check('v0.8: a low treasure roll no longer fishes up a chest', not self.q('if entity @e[type=minecraft:item,nbt={Item:{components:{"minecraft:custom_data":{ip:{id:"sea_chest"}}}}}]') and self.count('sea_chest') == 0)

    def t_death_cleanup(self):
        self.reset()
        self.clean_world()
        if self.fish('death mid-Struggle', 'driftwood_rod', (999, 999, 0)):
            self.check('death test: Struggle running', (self.score('Angler', 'ip.sg') or 0) >= 1)
            self.cmd('kill Angler')
            self.wait(40)
            gone = not self.q('if entity @a[name=Angler]')
            print(f'[PT] info fake player left on death: {gone}', flush=True)
            if gone:
                self.spawn_bot('Angler', DOCK_X, Z)
            self.wait(40)
            self.check('death test: Struggle cancelled', (self.score('Angler', 'ip.sg') or 0) == 0)
            self.check('death test: no Struggle marker left', not self.q('if entity @e[type=minecraft:marker,tag=ip.sgm]'))

    def t_boss(self, rod, bid, tier, fix=1, strict=True):
        self.reset()
        self.clean_world()
        self.cmd('scoreboard players set #warn pt 0', 'scoreboard players set #phase2 pt 0',
                 'tag Angler add pt.auto', f'scoreboard players set #bossfix ip.var {fix}')
        # v0.7.1: 1 in 5 sea creature catches is a boss (r1 = 0: a creature, r2 = 0: the boss)
        if not self.fish(f'boss {bid}', rod, (0, 0, 999)):
            return
        self.check(f'boss {bid}: a boss catch starts a boss Struggle', (self.score('Angler', 'ip.sg') or 0) == 3)
        self.until('unless score Angler ip.sg matches 1..', 45)
        ok = self.until(f'if entity @e[tag=ip.boss,tag=ip.b_{bid}]', 8)
        self.check(f'boss {bid}: spawns after the Struggle', ok)
        if not ok:
            return
        # fight: strong sword, armour, and the bot walks up and swings every 0.6s
        # each fight uses the rod weapon of its tier, like a player at that point would
        weapon = 'loot replace entity Angler weapon.mainhand loot ip:items/' + {1: 'barnacle_pike', 2: 'coral_polespear', 3: 'abyssal_pike', 4: 'undertow'}[tier]
        self.cmd(weapon,
                 'item replace entity Angler armor.chest with minecraft:diamond_chestplate',
                 'item replace entity Angler armor.legs with minecraft:diamond_leggings',
                 'effect give Angler minecraft:resistance infinite 1 true',
                 'effect give Angler minecraft:regeneration infinite 1 true',
                 'effect give Angler minecraft:water_breathing infinite 0 true',
                 'scoreboard players set Angler pt.minhp 99999')
        full = self.s.count('data get entity Angler Health 10') or 200
        if tier == 2:
            # a guardian in deep water: lash it from the shore, like a player would
            self.cmd('tag Angler add pt.chase', 'tag Angler add pt.dry', 'player Angler use interval 26',
                     'player Angler attack interval 14')
        elif tier >= 3:
            # she hovers (and the Leviathan circles) over the water out of sword reach over the water out of sword reach: lash her from the dock
            self.cmd('tag Angler add pt.chase', 'tag Angler add pt.dry', 'player Angler use interval 22',
                     'player Angler attack interval 14')
        else:
            # he walks up to the shore to fight: close in, lash and swing
            self.cmd('tag Angler add pt.chase', 'player Angler use interval 22', 'player Angler attack interval 12')
        deaths0 = self.score('Angler', 'pt.deaths') or 0
        dead = False
        start = time.time()
        end = start + 360
        while time.time() < end:
            if self.q(f'unless entity @e[tag=ip.boss,tag=ip.b_{bid}]'):
                dead = True
                break
            if int(time.time() - start) % 30 < 2:
                bhp = self.s.count(f'data get entity @e[tag=ip.boss,tag=ip.b_{bid},limit=1] Health')
                ph = self.s.count(f'scoreboard players get @e[tag=ip.boss,tag=ip.b_{bid},limit=1] ip.phase')
                where = []
                for i in range(3):
                    a = self.s.count(f'data get entity Angler Pos[{i}] 10')
                    b = self.s.count(f'data get entity @e[tag=ip.boss,tag=ip.b_{bid},limit=1] Pos[{i}] 10')
                    where.append(None if a is None or b is None else round((b - a) / 10, 1))
                print(f'[PT] info {bid} health {bhp}, phase {ph}, boss offset from bot {where}, t={int(time.time() - start)}s', flush=True)
                bq = f'@e[tag=ip.boss,tag=ip.b_{bid},limit=1]'
                diag = {k: self.s.count(c) for k, c in (
                    ('bot x10', 'data get entity Angler Pos[0] 10'), ('bot y10', 'data get entity Angler Pos[1] 10'),
                    ('bot yaw', 'data get entity Angler Rotation[0]'), ('bot pitch', 'data get entity Angler Rotation[1]'),
                    ('bot on ground', 'data get entity Angler OnGround'),
                    ('sea things within 8', 'execute if entity @e[tag=ip.sea,distance=..8]'),
                    ('boss is nearest sea thing', f'execute as Angler at @s if entity @e[tag=ip.sea,sort=nearest,limit=1,tag=ip.b_{bid}]'),
                    ('boss NoAI', f'data get entity {bq} NoAI'), ('boss Invulnerable', f'data get entity {bq} Invulnerable'),
                    ('boss HurtTime', f'data get entity {bq} HurtTime'), ('boss cd2', f'scoreboard players get {bq} ip.cd2'),
                    ('boss cd3', f'scoreboard players get {bq} ip.cd3'), ('boss intro', f'execute if entity @e[tag=ip.b_{bid},tag=ip.intro]'),
                    ('lash cooldown', 'scoreboard players get Angler ip.lcd'),
                    ('holds weapon', 'execute if items entity Angler weapon.mainhand *[minecraft:custom_data~{ip:{rw:"1"}}]'))}
                print(f'[PT] info {bid} diag {diag}', flush=True)
            if not self.q('if entity @a[name=Angler]'):
                print('[PT] info the bot died in the boss fight, respawning it', flush=True)
                self.spawn_bot('Angler', DOCK_X, Z)
                self.cmd(weapon, 'effect give Angler minecraft:resistance infinite 1 true',
                         'effect give Angler minecraft:regeneration infinite 1 true',
                         'tag Angler add pt.chase', 'player Angler use interval 22', 'player Angler attack interval 12')
            time.sleep(2)
        self.cmd('player Angler stop', 'tag Angler remove pt.chase', 'tag Angler remove pt.dry')
        if strict or dead:
            self.check(f'boss {bid}: the bot beats it within 6 minutes', dead, f'{int(time.time() - start)}s')
            self.check(f'boss {bid}: reached phase 2', (self.score('#phase2', 'pt') or 0) == 1)
        else:
            print(f'[PT] info boss {bid}: the bot did not beat it in 6 minutes (balance note, not a failure)', flush=True)
            self.cmd(f'execute as @e[tag=ip.b_{bid}] run item replace entity @s weapon.offhand with minecraft:air')
            self.wait(60)
        self.check(f'boss {bid}: telegraphs attacks with warning circles', (self.score('#warn', 'pt') or 0) > 0)
        hp = self.score('Angler', 'pt.minhp')
        self.check(f'boss {bid}: it hurts the angler', hp is not None and hp < full, f'health x10 {full} -> lowest {hp}')
        if dead:
            self.wait(20)
            self.check(f'boss {bid}: Bestiary entry unlocked', self.q(f'if entity @a[name=Angler,advancements={{ip:bestiary/{bid}=true}}]'))
            self.check(f'boss {bid}: no attacks or minions left', not self.q('if entity @e[tag=ip.fx]') and not self.q('if entity @e[tag=ip.minion]'))
        deaths = self.score('Angler', 'pt.deaths') or 0
        print(f'[PT] info boss {bid}: bot died {deaths - deaths0} times', flush=True)
        if not self.q('if entity @a[name=Angler]'):
            self.spawn_bot('Angler', DOCK_X, Z)

    def t_crowd(self, minutes=3):
        """Four bots fish non-stop with random outcomes; sea creatures get killed after a while."""
        zs = [Z, Z + 3, Z - 3, Z + 6]
        for b, z in zip(BOTS[1:], zs[1:]):
            self.spawn_bot(b, DOCK_X, z)
        for i, (b, z) in enumerate(zip(BOTS, zs)):
            self.reset(b, z=z)
            self.give('coral_rod' if i % 2 else 'driftwood_rod', b)
            self.cmd(f'enchant {b} minecraft:lure 3', f'tag {b} add pt.auto')
        catches = {b: 0 for b in BOTS}
        end = time.time() + minutes * 60
        while time.time() < end:
            for b, z in zip(BOTS, zs):
                if not self.q(self.owns(b)):
                    if (self.score(b, 'ip.sg') or 0) == 0:
                        self.cmd(f'tp {b} {DOCK_X} {Y} {z} -90 0', f'player {b} look at 212 -61 {z}', f'player {b} use once')
                    continue
                if self.q(f'as @e[type=minecraft:fishing_bobber,tag=ip.hk] at @s '
                          f'if entity @e[type=minecraft:text_display,tag=ip.bite,distance=..3] on origin if entity @s[name={b}]'):
                    self.cmd(f'player {b} use once')
                    catches[b] += 1
            self.cmd('execute as @e[tag=ip.sc,tag=!ip.boss] if score @s ip.age matches 100.. run damage @s 1000 minecraft:player_attack by Angler',
                     # random bosses (1 in 5 creature catches) swim off so the bots keep fishing
                     'execute as @e[tag=ip.boss] at @s run function ip:boss/leave',
                     'kill @e[type=minecraft:item,nbt={Age:1000s}]')
            time.sleep(0.4)
        self.cmd(*[f'player {b} stop' for b in BOTS])
        self.check('crowd: every bot caught something', all(v > 0 for v in catches.values()), str(catches))
        self.cmd('tick query')
        m = self.s.wait_for(r'Average time per tick: ([\d.]+) ?ms', 10)
        if m:
            mspt = float(m.group(1))
            self.check('crowd: server stays under 25 ms per tick', mspt < 25, f'{mspt} ms')
        else:
            print('[PT] info no tick query output', flush=True)
        for b in BOTS[1:]:
            self.cmd(f'player {b} kill')

    def run(self):
        steps = [self.t_setup, self.t_mythic_hits, self.t_almanac, self.t_lashes, self.t_endgame, self.t_riptide, self.t_bubble, self.t_conches,
                 self.t_equipment, self.t_callings, self.t_give_gear, self.t_chests, self.t_upgrades, self.t_fishing, self.t_death_cleanup,
                 lambda: self.t_boss('driftwood_rod', 'brinebeard', 1),
                 lambda: self.t_boss('coral_rod', 'matriarch', 2),
                 lambda: self.t_boss('abyssal_rod', 'siren_queen', 3),
                 lambda: self.t_boss('stormcaller_rod', 'leviathan', 4),
                 lambda: self.t_boss('driftwood_rod', 'mossback', 1, fix=2, strict=False),
                 lambda: self.t_boss('coral_rod', 'venomfin', 2, fix=2, strict=False),
                 lambda: self.t_boss('abyssal_rod', 'gloomjaw', 3, fix=2, strict=False),
                 lambda: self.t_boss('stormcaller_rod', 'thunderhide', 4, fix=2, strict=False),
                 lambda: self.t_mythic_trip(1, 'hringorm', 'coil_rune'),
                 lambda: self.t_mythic_trip(2, 'kerys', 'heart_of_deep', die=True),
                 lambda: self.t_mythic_trip(3, 'timingila', 'swallowed_sun'),
                 self.t_crowd]
        for st in steps:
            name = getattr(st, '__name__', 'boss')
            print(f'\n========== {name} ==========', flush=True)
            try:
                st()
            except Exception as e:  # keep going: one broken step shouldn't hide the rest
                traceback.print_exc()
                self.check(f'{name} crashed', False, repr(e))


def main(out):
    prepare(RUN, out, extra_packs=['botpack'], props={'difficulty': 'normal'})
    shutil.copy(os.path.join(FABRIC, 'fabric-server.jar'), os.path.join(RUN, 'fabric-server.jar'))
    shutil.copy(os.path.join(ROOT, 'vendor', 'server', 'server.jar'), os.path.join(RUN, 'server.jar'))
    shutil.copytree(os.path.join(FABRIC, 'mods'), os.path.join(RUN, 'mods'))
    srv = Server(RUN, os.path.join(RUN, 'fabric-server.jar'), mem='4G')
    tests = Tests(srv)
    problems = []
    if not srv.start(1200):
        problems.append('server did not start')
    else:
        tests.cmd('gamerule spawn_mobs false', 'gamerule advance_time false', 'gamerule advance_weather false',
                  'gamerule immediate_respawn true', 'time set 6000', 'weather clear', 'difficulty normal',
                  'carpet commandPlayer true',
                  'forceload add 160 160 240 240')
        tests.wait(40)
        x1, y1, z1, x2, y2, z2 = POOL
        tests.cmd(f'fill {x1} {y1} {z1} {x2} {y2} {z2} minecraft:water',
                  f'fill 190 -61 {z1} {x1 - 1} -61 {z2} minecraft:stone',
                  f'fill 190 -60 {z1} {x1 - 1} -55 {z2} minecraft:air')
        if not tests.spawn_bot('Angler', DOCK_X, Z):
            problems.append('fake player could not join')
        else:
            random.seed(1)
            tests.run()
        srv.stop()
    problems += problems_in(srv.lines)
    print('\n==================== SUMMARY ====================')
    print(f'{len(tests.passed)} passed, {len(tests.failed)} failed')
    for f in tests.failed:
        print('  FAIL', f)
    if problems:
        print(f'{len(problems)} log problem(s):')
        for p in problems:
            print('  -', p)
    sys.exit(1 if problems or tests.failed else 0)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out'))
