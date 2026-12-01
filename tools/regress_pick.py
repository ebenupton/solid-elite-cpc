#!/usr/bin/env python3
"""regress_pick.py: the next session's configuration for tools/regress.sh, chosen to raise coverage.

Prints one line: ITERS VAR=value ...  (the arguments of tools/session.sh after DIR).

Candidates are (features it aims at, configuration). Each is scored by the uncovered BBC 6502 instructions of the
features it aims at (build/regress/coverage.json, tools/coverage.py), divided by 1 + the times it has run
(build/regress/log.tsv), and by 4 more if its last run added nothing; the pick is random, weighted by score.
Every pick also gets a player mode (and, outside careers, often the MONKEY) (Optimal, Curious, Fair), a SKEW (another career from the same start) and, half
the time, AJIT (other key timings). Careers continue: a CAREER candidate loads the commander the latest passing
session of that career saved (CMDRFROM), so long careers reach the later game a session at a time.
"""
import os, sys, json, random, csv, time
ROOT = os.environ.get('ELITE_ROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..')) + '/'
RG = ROOT + 'build/regress/'
rnd = random.Random(int(time.time() * 1000) ^ os.getpid())

M = 'missions (Constrictor, Thargoid plans)'
CANDS = [
    # (name, features, config)
    ('jameson', ['market: buy, sell, inventory', 'hyperspace and launch', 'charts', 'docking and the docking computer'], ''),
    ('rich', ['energy bomb', 'ECM', 'missiles', 'galactic hyperdrive', 'escape pod', 'docking and the docking computer'], 'CMDR=rich'),
    ('equipped', ['energy bomb', 'ECM', 'missiles', 'escape pod', 'equipment screen'], 'CMDR=equipped'),
    ('constrictor', [M], 'CMDR=constrictor'),
    ('m1run', [M, 'ship tactics'], 'CMDR=m1run'),
    ('m1debrief', [M], 'CMDR=m1debrief'),
    ('thargoid', [M, 'witchspace (mis-jump)'], 'CMDR=thargoid'),
    ('brief3', [M], 'CMDR=brief3'),
    ('m2debrief', [M], 'CMDR=m2debrief'),
    ('fugitive', ['ship tactics', 'status screen'], 'CMDR=fugitive'),
    ('offender', ['ship tactics', 'status screen'], 'CMDR=offender'),
    ('deadly', ['ship tactics', 'witchspace (mis-jump)', 'galactic hyperdrive'], 'CMDR=deadly'),
    ('poor', ['market: buy, sell, inventory', 'the sun and fuel scooping'], 'CMDR=poor'),
    ('scoop', ['the sun and fuel scooping'], 'CMDR=scoop'),
    ('cargo', ['market: buy, sell, inventory'], 'CMDR=cargo'),
    ('nopod', ['death and the title', 'escape pod'], 'CMDR=rich NOPOD=1 SAVE=0'),
    ('keys', ['keyboard and joystick', 'views (front, rear, left, right)'], 'JOYSTICK=0'),
    ('disc', ['disc menu: save, load, catalogue, delete'], 'CMDR=equipped'),
    # (harness behaviours: emu/agent.patch SUNVIEW, DOCKCOMP; cpca's monkey MDISC, MEQUIP, MKEYS (MDOCK, MFLY), which always get a monkey)
    ('sunview', ['renderer: gfx-raster_disc2.asm', 'renderer: gfx-frame.asm', 'planets'], 'SUNVIEW=1 CMDR=gal1'),
    ('discmenu', ['disc menu: save, load, catalogue, delete', 'Utility routines'], 'CMDR=equipped MDISC=1'),
    ('dockcomp', ['docking and the docking computer', 'keyboard and joystick', 'Flight'], 'CMDR=equipped JOYSTICK=0 DOCKCOMP=1 MKEYS=1'),
    ('equip', ['equipment screen'], 'CMDR=rich MEQUIP=1'),
    ('trumbles', ['market: buy, sell, inventory', 'hyperspace and launch'], 'CMDR=trumbles'),
    # (1 December, the uncovered-code synthesis' class A: emu/agent.patch CRASH, SUNSCOOP, STATIONHIDE, MINE, CARGOSCOOP; cpca's
    # DEATHKEY, MFLY, MDOCK, MDISC=6-8; tools/cmdr.py's new presets)
    ('crash', ['death and the title', 'the sun and fuel scooping', 'docking and the docking computer'], 'CMDR=equipped CRASH=all DEATHKEY=1'),
    ('sunscoop', ['the sun and fuel scooping', 'planets'], 'CMDR=scoop SUNSCOOP=1'),
    ('stationhide', ['renderer: gfx-frame.asm', 'planets', 'ship drawing'], 'CMDR=equipped STATIONHIDE=1'),
    ('mine', ['ship tactics', 'ship drawing'], 'CMDR=miner MINE=1'),
    ('cargoscoop', ['market: buy, sell, inventory', 'ship tactics'], 'CMDR=scooper CARGOSCOOP=1'),
    ('mfly', ['charts', 'status screen', 'planets', 'hyperspace and launch', 'energy bomb'], 'CMDR=equipped MFLY=1'),
    ('mdock', ['market: buy, sell, inventory', 'charts', 'hyperspace and launch'], 'CMDR=cargo MDOCK=1'),
    ('discnames', ['disc menu: save, load, catalogue, delete', 'text'], 'CMDR=equipped MDISC=7'),
    ('discdelete', ['disc menu: save, load, catalogue, delete', 'text'], 'CMDR=equipped MDISC=8'),
    ('discjameson', ['disc menu: save, load, catalogue, delete', 'title, new game, start'], 'CMDR=rich MDISC=6'),
    ('mkeys', ['keyboard and joystick', 'charts'], 'JOYSTICK=0 MKEYS=1'),
    ('teorge', ['data on system, descriptions'], 'CMDR=teorge MDOCK=1'),
    ('xeer', [M, 'data on system, descriptions'], 'CMDR=xeer MDOCK=1'),
    ('m1there', [M], 'CMDR=m1there'),
    ('richbare', ['equipment screen', 'docking and the docking computer', 'galactic hyperdrive'], 'CMDR=richbare MEQUIP=1'),
    ('military', ['status screen', 'ship tactics'], 'CMDR=military'),
    ('smuggler', ['ship tactics', 'market: buy, sell, inventory'], 'CMDR=smuggler'),
    ('tally255', ['ship tactics', 'status screen'], 'CMDR=tally255'),
    ('tribble1', ['market: buy, sell, inventory'], 'CMDR=tribble1'),
    ('tribbles', ['market: buy, sell, inventory', 'hyperspace and launch'], 'CMDR=tribbles'),
    ('badchk2', ['disc menu: save, load, catalogue, delete'], 'CMDR=badchk2'),
    ('notcmdr', ['disc menu: save, load, catalogue, delete'], 'CMDR=notcmdr'),
] + [(f'gal{g}', ['planets', 'data on system, descriptions', 'charts', 'galactic hyperdrive'], f'CMDR=gal{g}') for g in range(1, 8)]
CAREERS = ['optimal', 'curious', 'fair']
MODES = {'optimal': '', 'curious': 'CURIOUS=1', 'fair': 'FAIR=1'}


def load_log():
    rows = []
    try:
        for r in csv.reader(open(RG + 'log.tsv'), delimiter='\t'):
            if r and r[0] != 'time':
                rows.append(r)
    except OSError:
        pass
    return rows


def main():
    try:
        J = json.load(open(RG + 'coverage.json'))
        feat = {f: max(0, v[1] - v[0]) for f, v in J['features'].items()}
    except (OSError, ValueError, KeyError):
        feat = {}
    rows = load_log()
    # log columns: time session cand mode config iters result gain_cpc gain_bbc divergence wall
    runs, lastgain = {}, {}
    for r in rows:
        if len(r) < 9:
            continue
        runs[r[2]] = runs.get(r[2], 0) + 1
        try:
            lastgain[r[2]] = int(r[7] or 0) + int(r[8] or 0)
        except ValueError:
            pass
    sc = []
    for name, fs, cfg in CANDS:
        s = sum(feat.get(f, 200) for f in fs) + 50
        s /= 1 + runs.get(name, 0)
        if lastgain.get(name, 1) == 0:
            s /= 4
        sc.append((s, name, cfg))
    # careers: continue the latest passing session of each that saved a commander
    for c in CAREERS:
        last = None
        try:
            last = open(RG + f'career.{c}').read().strip()
        except OSError:
            pass
        if last and os.path.exists(last + '/discout.dsk'):
            s = (sum(feat.values()) / max(1, len(feat))) * 1.5 + 100
            sc.append((s / (1 + 0.05 * runs.get('career-' + c, 0)), 'career-' + c, f'CMDRFROM={last} CAREER={c}'))
        else:
            sc.append((300, 'career-' + c, f'CAREER={c}'))
    tot = sum(s for s, _, _ in sc)
    x = rnd.random() * tot
    for s, name, cfg in sc:
        x -= s
        if x <= 0:
            break
    if name.startswith('career-'):
        mode = name[7:]
        iters = rnd.choice([16000, 20000, 24000])
    else:
        mode = rnd.choice(['optimal', 'optimal', 'curious', 'fair'])
        iters = rnd.choice([8000, 12000, 16000])
    parts = [str(iters), f'CAND={name}', f'MODE={mode}'] + cfg.split() + MODES[mode].split()
    parts.append(f'SKEW={rnd.randrange(0, 4000)}')
    if rnd.random() < 0.5:
        parts.append(f'AJIT={rnd.randrange(1, 1 << 30)}')
    # the monkey (cpca MONKEY): keys the player never presses (views, ECM, the docking computer, pause, the screens
    # it seldom visits, now and then the escape pod); not in careers (they should get somewhere)
    forced = any(t.split('=')[0] in ('MDISC', 'MEQUIP', 'MKEYS', 'MDOCK', 'MFLY') for t in cfg.split())
    if forced or (not name.startswith('career-') and rnd.random() < 0.6):
        parts.append(f'MONKEY={rnd.randrange(1, 1 << 30)}:{rnd.choice([3, 5, 8])}')
    print(' '.join(p for p in parts if p))


if __name__ == '__main__':
    main()
