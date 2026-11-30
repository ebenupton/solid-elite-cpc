#!/usr/bin/env python3
"""Code coverage of the regression (tools/regress.sh), on both machines.

  coverage.py add-cpc PROFCNT [TAG]   OR a cpce/cpca PROFCNT file (8 x 64K uint32 opcode-fetch counts, index
                                      segment << 16 | pc) into the CPC union; prints how many Z80 instructions it adds
  coverage.py add-bbc PCTRACE [TAG]   OR a replay_bbc.mjs PCTRACE file (18 x 64K bytes, map << 16 | pc) into the BBC
                                      union; prints how many 6502 instructions it adds
  coverage.py gain-cpc FILE | gain-bbc FILE   (as add, without adding)
  coverage.py report                  write build/regress/coverage.md (and coverage.json)

The unions live in build/regress/cov/ (cpc.bin, bbc.bin: a byte per point). The CPC union belongs to one build
(build/out/elite.sym's hash, cov/cpc.build): a new build starts a new CPC union (the old one is kept as
cpc.<hash>.bin). ELITE_ROOT picks the tree, ELITE_SHARED the reference (listing).

Mapping. CPC: every Z80 instruction of the build (tools/z80flow/model.py: elite.lst + images, and each instruction's
origin): compiled from a 6502 instruction (x6z: map:addr), hand-written override text (tools/ovr.d: the 6502 range
it replaces), platform code (src/rt.asm, RTX blocks) or link thunks. A Z80 instruction is covered when the CPU
fetched its opcode. Compiled and override code are put under the 6502 routine of their 6502 address.
BBC: every 6502 instruction of the listing (build/listing.txt), in its map (M main RAM, B4 bank 4, B7c/B7 bank 7,
B5d/B5 bank 5, A ANDY, B6 bank 6, HZ HAZEL), covered when the replay's CPU started an instruction there.
Routines are the source's "Name:" headers (with their Category), else the nearest label.
"""
import sys, os, re, json, hashlib, collections, struct, time
ROOT = os.environ.get('ELITE_ROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..')) + '/'
SHARED = os.environ.get('ELITE_SHARED', '/Users/ebenupton/elite_cpc_up/')
COV = ROOT + 'build/regress/cov/'
ZROOT = os.environ.get('Z80ROOT') or ROOT     # the build the CPC profiles belong to (tools/regress.sh: a frozen copy)
if not ZROOT.endswith('/'): ZROOT += '/'
NCPC = 8 * 65536
NBBC = 18 * 65536
BBCMAP = {'M': 0, 'WS': 0, 'B4': 4, 'B7c': 7, 'B7': 7, 'B5d': 5, 'B5': 5, 'A': 16, 'B6': 6, 'HZ': 17}


def build_id():
    return hashlib.sha1(open(ZROOT + 'build/out/elite.sym', 'rb').read()).hexdigest()[:12]


def rd(path, n):
    try:
        b = bytearray(open(path, 'rb').read())
        return b if len(b) == n else bytearray(n)
    except OSError:
        return bytearray(n)


def cpc_flags(path):
    raw = open(path, 'rb').read()
    n = len(raw) // 4
    a = struct.unpack(f'<{n}I', raw)
    return bytearray(1 if x else 0 for x in a)


def cpc_union():
    os.makedirs(COV, exist_ok=True)
    bid = build_id()
    try:
        old = open(COV + 'cpc.build').read().strip()
    except OSError:
        old = None
    if old != bid:
        if old and os.path.exists(COV + 'cpc.bin'):
            os.replace(COV + 'cpc.bin', COV + f'cpc.{old}.bin')
        open(COV + 'cpc.build', 'w').write(bid + '\n')
        open(COV + 'cpc.bin', 'wb').write(bytes(NCPC))
    return rd(COV + 'cpc.bin', NCPC)


# ---------------------------------------------------------------- the 6502 listing: instructions and routines
_six = None


def six():
    """[(map, addr, routine, category, label)] for every 6502 instruction of the listing, and (map, addr) -> index"""
    global _six
    if _six:
        return _six
    sys.path.insert(0, ROOT + 'tools')
    import importlib.util
    spec = importlib.util.spec_from_file_location('m6502', ROOT + 'tools/model.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    lines = open(m.LST, errors='replace').read().split('\n')
    secs = m.sections(lines)
    out = []
    si = 0
    # the routine of an instruction: the last "Name:" header of its own source file (the Elite sources have them; a
    # macro's lines come from another file and keep the routine of the code around them), else, in the files
    # without them (the gfx-*.asm renderer), the last label that looks like a routine's (a capital or an underscore:
    # R_LINE, f_lines, rl_gen; not t0 or fln1)
    hdr = {}; cats = {}; lab = None; rlab = None; f = None; macro = 0
    for i, l in enumerate(lines):
        while si + 1 < len(secs) and secs[si + 1][0] <= i:
            si += 1
        mp = secs[si][1]
        if l.startswith('Macro '):
            macro += 1; continue
        if l.startswith('End macro'):
            macro = max(0, macro - 1); continue
        if l.startswith('@@'):
            h, _, t = l.partition('|')
            if not macro:
                f = h[3:].partition(':')[0]
            mm = re.match(r'\\\s+Name: (.*)', t)
            if mm and not macro:
                hdr[f] = mm[1].strip(); cats[f] = ''
            mm = re.match(r'\\\s+Category: (.*)', t)
            if mm and not macro:
                cats[f] = mm[1].strip()
            continue
        if l.startswith('.'):
            nm = l[1:].strip().split(' ')[0]
            if not re.match(r'^(CODE|LOAD)', nm):
                lab = nm
                if re.match(r'^[A-Z]', nm) or '_' in nm:
                    rlab = nm
            continue
        mm = m.insre.match(l)
        if not mm or not mm[3] or mp not in BBCMAP:
            continue
        name = hdr.get(f) or rlab or lab or '?'
        out.append((mp, int(mm[1], 16), name, cats.get(f, '') if f in hdr else ('renderer: ' + f.split('/')[-1] if f else ''), lab or ''))
    idx = {}
    for k, it in enumerate(out):
        idx.setdefault((it[0], it[1]), k)
    sys.path.pop(0)
    _six = (out, idx)
    return _six


def bbc_points():
    out, _ = six()
    return [BBCMAP[mp] * 65536 + a for mp, a, *_ in out]


# ---------------------------------------------------------------- the Z80 build
_z = None


def z80():
    """[(index into the PROFCNT array, origin class, 6502 map, 6502 addr or None, platform tag)]"""
    global _z
    if _z:
        return _z
    sys.path.insert(0, ROOT + 'tools/z80flow')
    import model as zm
    P = zm.load(ZROOT, quiet=True)
    out = []
    for i in P.order:
        sp = i.space
        ix = (sp << 16 | i.addr) if (sp is not None and sp >= 0 and i.addr >= 0xC000) else i.addr
        o = i.origin or ('?',)
        if o[0] == 'x':
            out.append((ix, 'compiled', o[1], o[2], None))
        elif o[0] == 'ovr':
            out.append((ix, 'override', o[3], o[4], o[1]))
        elif o[0] == 'rtx':
            out.append((ix, 'platform', None, None, 'ovr.d/' + o[1]))
        elif o[0] == 'rt':
            out.append((ix, 'platform', None, None, 'src/rt.asm'))
        elif o[0] == 'thunk':
            out.append((ix, 'thunk', None, None, 'thunk ' + str(o[1])))
        else:
            out.append((ix, '?', None, None, '?'))
    sys.path.pop(0)
    _z = out
    return out


def gain(kind, path):
    if kind == 'cpc':
        u = cpc_union(); f = cpc_flags(path); pts = [z[0] for z in z80()]
    else:
        u = rd(COV + 'bbc.bin', NBBC); f = rd(path, NBBC); pts = bbc_points()
    new = sum(1 for p in set(pts) if f[p] and not u[p])
    return u, f, new


def add(kind, path, tag=''):
    u, f, new = gain(kind, path)
    for k in range(len(u)):
        if f[k]:
            u[k] = 1
    os.makedirs(COV, exist_ok=True)
    tmp = COV + kind + '.bin.tmp'
    open(tmp, 'wb').write(u)
    os.replace(tmp, COV + kind + '.bin')
    with open(COV + 'adds.log', 'a') as lg:
        lg.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")}\t{kind}\t{tag}\t{path}\t{new}\n')
    return new


# ---------------------------------------------------------------- report
FEATURE = [  # (regex on routine name or category, feature)
    (r'Save and load|^SVE|^LOD|^CATS|^DELT|^wfile|^GTDRV|^DOSCLI|^DOSNMI|^MT26|^ZERO|^JAMESON|^CHECK', 'disc menu: save, load, catalogue, delete'),
    (r'^ESCAPE|escape pod', 'escape pod'),
    (r'^BOMB|energy bomb|^cntr', 'energy bomb'),
    (r'^ECM|^ECBLB', 'ECM'),
    (r'missile|^ABORT|^SFRMIS|^FRMIS|^MSBAR|^ANGRY', 'missiles'),
    (r'^Ghy|^ghy|galactic', 'galactic hyperdrive'),
    (r'^MJP|witchspace|^WSCAN', 'witchspace (mis-jump)'),
    (r'^TT18|^TT110|^hyp|^TTX|^LAUN|^HFS|^HALL', 'hyperspace and launch'),
    (r'^DOKEY|Keyboard|^DKS|^RDKEY|^TT217|^DKJ|^FILLKL|^LINSCN', 'keyboard and joystick'),
    (r'^DOCKIT|^DOCK|docking computer|^DKCMP', 'docking and the docking computer'),
    (r'Mission|^BRIEF|^DEBRIEF|^PAUSE|^BRP|^BRIS|^TBRIEF|^PAS1|^MSG|^MESS', 'missions (Constrictor, Thargoid plans)'),
    (r'^TT167|^TT219|^TT208|^TT210|^TT213|^TT16|Market', 'market: buy, sell, inventory'),
    (r'^EQSHP|^eq|^dn|^qv|Equipment', 'equipment screen'),
    (r'^TT22|^TT23|^TT14|^TT15|^TT126|^TT103|^TT105|^TT111|Charts', 'charts'),
    (r'^TT25|^TT24|^TT27|^TT70|^TT73|^TT146|^TT162|^PDESC|Universe', 'data on system, descriptions'),
    (r'^STATUS|^plf|Status', 'status screen'),
    (r'^SUN|^SUNSC|Sun|^SCOOP|fuel scoop', 'the sun and fuel scooping'),
    (r'^PLANET|^PL\d|Planet|^CIRCLE|^WPLS', 'planets'),
    (r'^Thargoid|^THRG|^TACTICS|Tactics', 'ship tactics'),
    (r'^DEATH|^GAMOV|death', 'death and the title'),
    (r'^TITLE|^TT170|^BR1|^QU5|^BAY|Start and end', 'title, new game, start'),
    (r'^LOOK|^SIGHT|^PLUT|^PU1|View', 'views (front, rear, left, right)'),
    (r'Drawing ships|^LL9|^LL\d', 'ship drawing'),
    (r'Sound|^NOISE|^SOINT|^SOUL', 'sound'),
    (r'Text|^TT26|^CHPR|^TT27|^qw|^cpl|^cmn', 'text'),
    (r'Dashboard|^DIALS|^DIL|^SCAN', 'dashboard and scanner'),
]


def feature_of(name, cat):
    for rx, f in FEATURE:
        if re.search(rx, name) or (cat and re.search(rx, cat)):
            return f
    return cat or 'other'


def ranges(addrs):
    addrs = sorted(addrs)
    out = []
    for a in addrs:
        if out and a - out[-1][1] <= 3:
            out[-1][1] = a
        else:
            out.append([a, a])
    return ', '.join(f'{x:04X}' if x == y else f'{x:04X}-{y:04X}' for x, y in out)


def report():
    out, idx = six()
    ub = rd(COV + 'bbc.bin', NBBC)
    uc = cpc_union()
    Z = z80()
    adds = []
    try:
        adds = [l.rstrip('\n').split('\t') for l in open(COV + 'adds.log')]
    except OSError:
        pass
    nb_s = len({a[2] for a in adds if a[1] == 'bbc'})
    nc_s = len({a[2] for a in adds if a[1] == 'cpc'})
    # BBC by routine
    R = collections.OrderedDict()
    for k, (mp, a, nm, cat, lab) in enumerate(out):
        key = (mp, nm)
        r = R.setdefault(key, {'map': mp, 'name': nm, 'cat': cat, 'n': 0, 'c': 0, 'unc': [], 'z': [0, 0, 0, 0]})
        r['n'] += 1
        if ub[BBCMAP[mp] * 65536 + a]:
            r['c'] += 1
        else:
            r['unc'].append(a)
    # CPC under the routines; platform apart
    rkey = {(mp, a): (mp, nm) for (mp, a, nm, cat, lab) in out}
    import bisect
    bymap = collections.defaultdict(list)
    for (mp, a) in sorted(rkey):
        bymap[mp].append(a)
    plat = collections.defaultdict(lambda: [0, 0])
    cls = collections.defaultdict(lambda: [0, 0])
    zmap = collections.defaultdict(lambda: [0, 0, 0, 0])
    unmapped = [0, 0]
    for ix, c, mp, a, tag in Z:
        cov = uc[ix] if ix < NCPC else 0
        cls[c][0] += 1; cls[c][1] += cov
        if c in ('compiled', 'override'):
            key = rkey.get((mp, a))
            if key is None:   # (an override's start or a compiled address between listing items: nearest before)
                lst = bymap.get(mp, [])
                j = bisect.bisect_right(lst, a) - 1
                key = rkey[(mp, lst[j])] if j >= 0 else None
            o = 0 if c == 'compiled' else 2
            zmap[mp][o] += 1; zmap[mp][o + 1] += cov
            if key in R:
                R[key]['z'][o] += 1; R[key]['z'][o + 1] += cov
            else:
                unmapped[0] += 1; unmapped[1] += cov
        else:
            plat[tag][0] += 1; plat[tag][1] += cov
    pct = lambda c, n: f'{100.0 * c / n:.1f}%' if n else '-'
    tb = sum(r['n'] for r in R.values()); cb = sum(r['c'] for r in R.values())
    tz = sum(v[0] for v in cls.values()); cz = sum(v[1] for v in cls.values())
    L = []
    L.append('# Coverage of the Commander Claude regression\n')
    L.append(f'Updated {time.strftime("%Y-%m-%d %H:%M:%S")} by tools/coverage.py (tools/regress.sh runs it after each session). '
             f'CPC build {build_id()}; BBC reference: {SHARED}build/listing.txt.\n')
    L.append(f'Inputs: {nc_s} CPC profiles and {nb_s} BBC traces (build/regress/cov/adds.log), the gate included where listed there. '
             'The BBC traces start at TT170 (the game\'s entry), so the loader and the renderer\'s one-off set-up (BEGIN, SETINTS, '
             'F_INIT, R_INIT) are never covered; the CPC union restarts with each build (cov/cpc.build).\n')
    L.append('## Totals\n')
    L.append('| | covered | total | % |\n|---|---:|---:|---:|')
    L.append(f'| BBC 6502 instructions (reference) | {cb} | {tb} | {pct(cb, tb)} |')
    L.append(f'| CPC Z80 instructions (port) | {cz} | {tz} | {pct(cz, tz)} |')
    for c in ('compiled', 'override', 'platform', 'thunk', '?'):
        if c in cls:
            L.append(f'| CPC: {c} | {cls[c][1]} | {cls[c][0]} | {pct(cls[c][1], cls[c][0])} |')
    L.append('')
    L.append('## By map\n')
    L.append('| map | BBC 6502 covered/total | CPC compiled Z80 covered/total | CPC override Z80 covered/total |\n|---|---|---|---|')
    for mp in ['M', 'WS', 'B4', 'B7c', 'B7', 'B5d', 'B5', 'A', 'B6', 'HZ']:
        rs = [r for r in R.values() if r['map'] == mp]
        if not rs and mp not in zmap:
            continue
        n = sum(r['n'] for r in rs); c = sum(r['c'] for r in rs); z = zmap[mp]
        L.append(f'| {mp} | {c}/{n} {pct(c, n)} | {z[1]}/{z[0]} {pct(z[1], z[0])} | {z[3]}/{z[2]} {pct(z[3], z[2])} |')
    L.append('')
    L.append('Platform code (CPC only):\n')
    L.append('| part | covered/total |\n|---|---|')
    for t, (n, c) in sorted(plat.items(), key=lambda kv: -kv[1][0]):
        L.append(f'| {t} | {c}/{n} {pct(c, n)} |')
    L.append('')
    # features behind the biggest uncovered areas
    feat = collections.defaultdict(lambda: [0, 0, []])
    for r in R.values():
        f = feature_of(r['name'], r['cat'])
        feat[f][0] += r['n']; feat[f][1] += r['c']
        if r['n'] - r['c']:
            feat[f][2].append((r['n'] - r['c'], r['name']))
    L.append('## Uncovered code by feature (BBC 6502 instructions)\n')
    L.append('| feature | uncovered | covered/total | largest uncovered routines |\n|---|---:|---|---|')
    for f, (n, c, lst) in sorted(feat.items(), key=lambda kv: -(kv[1][0] - kv[1][1])):
        if n - c == 0:
            continue
        lst.sort(reverse=True)
        L.append(f'| {f} | {n - c} | {c}/{n} {pct(c, n)} | ' + ', '.join(f'{nm} ({u})' for u, nm in lst[:6]) + ' |')
    L.append('')
    L.append('## Largest uncovered routines\n')
    L.append('| map | routine | category | uncovered 6502 | CPC Z80 uncovered (compiled+override) |\n|---|---|---|---:|---:|')
    big = sorted(R.values(), key=lambda r: -(r['n'] - r['c']))[:60]
    for r in big:
        if r['n'] == r['c']:
            break
        z = r['z']
        L.append(f'| {r["map"]} | {r["name"]} | {r["cat"]} | {r["n"] - r["c"]} | {(z[0] - z[1]) + (z[2] - z[3])} |')
    L.append('')
    L.append('## Every routine\n')
    L.append('BBC: 6502 instructions covered/total and the uncovered addresses (ranges of instruction starts). '
             'CPC: Z80 instructions covered/total, compiled (x6z) and hand-written override, under the 6502 routine.\n')
    for mp in ['M', 'WS', 'B4', 'B7c', 'B7', 'B5d', 'B5', 'A', 'B6', 'HZ']:
        rs = [r for r in R.values() if r['map'] == mp]
        if not rs:
            continue
        L.append(f'### Map {mp}\n')
        L.append('| routine | category | BBC | CPC compiled | CPC override | uncovered (BBC) |\n|---|---|---|---|---|---|')
        for r in rs:
            z = r['z']
            L.append(f'| {r["name"]} | {r["cat"]} | {r["c"]}/{r["n"]} | {z[1]}/{z[0]} | {z[3]}/{z[2]} | {ranges(r["unc"]) if r["c"] else "all"} |')
        L.append('')
    os.makedirs(ROOT + 'build/regress', exist_ok=True)
    open(ROOT + 'build/regress/coverage.md.tmp', 'w').write('\n'.join(L) + '\n')
    os.replace(ROOT + 'build/regress/coverage.md.tmp', ROOT + 'build/regress/coverage.md')
    J = {'bbc': [cb, tb], 'cpc': [cz, tz], 'cpc_class': dict(cls), 'features': {f: [v[1], v[0]] for f, v in feat.items()},
         'uncovered_routines': [[r['map'], r['name'], r['cat'], r['n'] - r['c']] for r in big if r['n'] > r['c']]}
    json.dump(J, open(ROOT + 'build/regress/coverage.json', 'w'), indent=0)
    print(f'BBC {cb}/{tb} {pct(cb, tb)}  CPC {cz}/{tz} {pct(cz, tz)}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    if a[0] in ('add-cpc', 'add-bbc'):
        print(add(a[0][4:], a[1], a[2] if len(a) > 2 else ''))
    elif a[0] in ('gain-cpc', 'gain-bbc'):
        print(gain(a[0][5:], a[1])[2])
    elif a[0] == 'report':
        report()
    else:
        print(__doc__); sys.exit(1)
