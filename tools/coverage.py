#!/usr/bin/env python3
"""Code coverage of the regression (tools/regress.sh), on both machines.

  coverage.py add-cpc PROFCNT [TAG]   OR a cpce/cpca PROFCNT file (8 x 64K uint32 opcode-fetch counts, index
                                      segment << 16 | pc) into the CPC union; prints how many Z80 instructions it adds
  coverage.py add-bbc PCTRACE [TAG]   OR a replay_bbc.mjs PCTRACE file (18 x 64K bytes, map << 16 | pc) into the BBC
                                      union; prints how many 6502 instructions it adds
  coverage.py gain-cpc FILE | gain-bbc FILE   (as add, without adding)
  coverage.py report                  write build/regress/coverage.md (and coverage.json)
  coverage.py reseed [SESSION ...]    replay kept sessions on this build (cpca REPLAY with PROFCNT) and add the CPC
                                      profiles of those still in step to the union, as rp:<session>. Default: every
                                      sessions/cov session, then sessions/regress ones newest first (RESEED_ITERS=n:
                                      while their iterations total at most n; 0, the default, all). JOBS=4 replays at
                                      once. Each session once a build (cov/reseed.log; FORCE=1 again).

The unions live in build/regress/cov/ (cpc.bin, bbc.bin: a byte per point; REGRESS_DIR=dir for another regression
directory). The CPC union belongs to one build (build/out/elite.sym's hash, cov/cpc.build): a new build starts a new
CPC union (the old one is kept as cpc.<hash>.bin, with its cpc.<hash>.sources), and tools/regress.sh reseeds it from
the kept sessions. cov/cpc.sources lists what fed the current union (time, tag, profile, new); cov/reseed.log every
replay (time, build, session, ok|desync|error, iterations, new, detail, wall s). A replay is in step when the build
reads exactly the session's events (cpca REPLAY stops at the first that differs); one that is not (a desync: the
build behaves differently, so the events drive it somewhere the session never went) is logged and not counted.
CPCA and CPCAOUT (or Z80ROOT) pick the cpca and build replayed on (regress.sh: its frozen copy).
ELITE_ROOT picks the tree, ELITE_SHARED the reference (listing, sessions).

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
RG = os.environ.get('REGRESS_DIR') or ROOT + 'build/regress'   # the regression's directory (tools/regress.sh sets it)
if not RG.endswith('/'): RG += '/'
COV = RG + 'cov/'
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
        if old and os.path.exists(COV + 'cpc.sources'):
            os.replace(COV + 'cpc.sources', COV + f'cpc.{old}.sources')
        open(COV + 'cpc.build', 'w').write(bid + '\n')
        open(COV + 'cpc.bin', 'wb').write(bytes(NCPC))
        open(COV + 'cpc.sources', 'w').close()
    return rd(COV + 'cpc.bin', NCPC)


def cpc_sources():
    """[(time, tag, path, new)]: what fed the current build's CPC union (cov/cpc.sources). A union begun before
    cpc.sources existed gets it from adds.log: the CPC adds from the build's gate profile on."""
    cpc_union()
    if not os.path.exists(COV + 'cpc.sources'):
        bid = open(COV + 'cpc.build').read().strip()
        rows = []
        try:
            for l in open(COV + 'adds.log'):
                a = l.rstrip('\n').split('\t')
                if len(a) < 5 or a[1] != 'cpc':
                    continue
                if a[2] == f'gate-{bid}':
                    rows = []
                rows.append((a[0], a[2], a[3], a[4]))
        except OSError:
            pass
        if not any(r[1] == f'gate-{bid}' for r in rows):
            rows = []
        with open(COV + 'cpc.sources', 'w') as f:
            for r in rows:
                f.write('\t'.join(r) + '\n')
    return [tuple(l.rstrip('\n').split('\t')) for l in open(COV + 'cpc.sources') if l.strip()]


class Lock:
    """cov/lock: one writer of the unions at a time (regress.sh's adds and a reseed by hand may overlap)"""
    def __enter__(self):
        import fcntl
        os.makedirs(COV, exist_ok=True)
        self.f = open(COV + 'lock', 'w'); fcntl.flock(self.f, fcntl.LOCK_EX); return self

    def __exit__(self, *a):
        self.f.close()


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
    with Lock():
        if kind == 'cpc':
            cpc_sources()     # (made from adds.log first, for a union begun before cpc.sources)
        u, f, new = gain(kind, path)
        for k in range(len(u)):
            if f[k]:
                u[k] = 1
        tmp = COV + kind + '.bin.tmp'
        open(tmp, 'wb').write(u)
        os.replace(tmp, COV + kind + '.bin')
        t = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(COV + 'adds.log', 'a') as lg:
            lg.write(f'{t}\t{kind}\t{tag}\t{path}\t{new}\n')
        if kind == 'cpc':
            with open(COV + 'cpc.sources', 'a') as lg:
                lg.write(f'{t}\t{tag}\t{path}\t{new}\n')
    return new


# ---------------------------------------------------------------- reseed: kept sessions replayed on this build
SESS = SHARED + 'sessions/'


def _events(d):
    """a session's events (lines, comments and all), from events.txt or events.txt.gz; None if it has none"""
    import gzip
    if os.path.exists(d + '/events.txt'):
        return open(d + '/events.txt').read().split('\n')
    if os.path.exists(d + '/events.txt.gz'):
        return gzip.open(d + '/events.txt.gz', 'rt').read().split('\n')
    return None


def reseed_list():
    """the sessions a reseed may replay: every sessions/cov one, then sessions/regress ones (finished: result and
    build files; regress.sh writes build once session.sh is done),
    newest first (regress_pick aims the recent ones at what is uncovered; ordering by the gain each added when it ran
    would favour whichever ran first after a union restarted)"""
    out = []
    for base in ('cov', 'regress'):
        try:
            ns = sorted(os.listdir(SESS + base), reverse=base == 'regress')
        except OSError:
            continue
        for n in ns:
            d = SESS + base + '/' + n
            if os.path.isdir(d) and os.path.exists(d + '/result') and (base == 'cov' or os.path.exists(d + '/build')) and (
                    os.path.exists(d + '/events.txt') or os.path.exists(d + '/events.txt.gz')):
                out.append(base + '/' + n)
    return out


def replay_one(name, work):
    """replay SESS/name's events on the build (cpca REPLAY with PROFCNT; CPCA and CPCAOUT pick a frozen one) in work/.
    Returns (status, iterations, detail, profile or None). ok: the build read the session's events exactly (every K, D,
    J and M in order, the same DKS5 keys and joystick channels; cpca stops at the first that does not match) and ran all
    the iterations; else desync (not counted). Where the session kept its BBC replay's screen hashes (bbc.screens) the
    replay's are compared with them too (detail: screens ok, or the first that differs)."""
    import subprocess, shutil
    d = SESS + name
    ev = _events(d)
    want = [l for l in ev if l and not l.startswith('#')]
    iters = sum(1 for l in want if l.startswith('M '))
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    open(work + '/in.txt', 'w').write('\n'.join(ev))
    if os.path.exists(d + '/disc.dsk'):
        shutil.copy(d + '/disc.dsk', work + '/disc.dsk')
    else:
        subprocess.run(['python3', ROOT + 'tools/mkdsk.py', work + '/disc.dsk'], stdout=subprocess.DEVNULL, check=True)
    env = dict(os.environ, ELITE_ROOT=ROOT, REPLAY=work + '/in.txt', AGENT=str(iters), AOUT=work,
               MAXS=str(int(iters * 0.25) + 2000), DISK=work + '/disc.dsk', PROFCNT=work + '/cpc.prof')
    for k in ('PROF', 'LIVE', 'POISON', 'TRACE', 'WLOG', 'DISCOUT', 'SHOT', 'TAIL'):
        env.pop(k, None)
    cpca = os.environ.get('CPCA') or ZROOT + 'emu/cpca'
    out = os.environ.get('CPCAOUT') or ZROOT + 'build/out/'
    with open(work + '/replay.log', 'w') as lg:
        subprocess.run([cpca, out], cwd=ROOT + 'emu', env=env, stdout=lg, stderr=subprocess.STDOUT)
    log = open(work + '/replay.log', errors='replace').read()
    try:
        got = [l for l in open(work + '/events.txt').read().split('\n') if l and not l.startswith('#')]
    except OSError:
        got = []
    m = re.search(r'^end: iter (\d+)', log, re.M)
    bad = re.search(r'^(REPLAY: .*|STOP .*|WILD.*|NOPS.*|ROW31WRITE.*|HOLEWRITE.*|CODEWRITE.*|ZXLHI.*)$', log, re.M)
    if got != want or not m or int(m[1]) != iters or bad:
        k = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
        it = sum(1 for l in want[:k] if l.startswith('M '))
        if bad:
            why = bad[1][:80]
        elif got == want[:len(got)]:
            why = f'{len(got)} of {len(want)} events'
        else:
            why = f'event {k}: got {got[k] if k < len(got) else "-"}, want {want[k] if k < len(want) else "-"}'
        return 'desync', iters, f'iter {it}: {why}', None
    detail = '-'
    if os.path.exists(d + '/bbc.screens'):
        sa = open(work + '/screens.txt').read().split('\n'); sb = open(d + '/bbc.screens').read().split('\n')
        k = next((i for i in range(min(len(sa), len(sb), iters)) if sa[i].split()[1:3] != sb[i].split()[1:3]), None)
        detail = 'screens as the BBC' if k is None else f'screen differs from the BBC at iter {k}'
    return 'ok', iters, detail, work + '/cpc.prof'


def reseed(names=None, budget=0, jobs=4, force=False):
    """replay kept sessions on this build and add the CPC profiles of those still in step to the union (tag rp:NAME).
    Skips sessions already replayed on this build (cov/reseed.log) and the driver's own sessions run on it (their
    profiles are in the union already). Every replay goes in cov/reseed.log:
        time  build  session  ok|desync|error  iterations  new  detail  wall_s"""
    import concurrent.futures, shutil
    cpc_sources()
    bid = build_id()
    done = {}
    try:
        for l in open(COV + 'reseed.log'):
            a = l.rstrip('\n').split('\t')
            if len(a) > 3 and a[1] == bid:
                done[a[2]] = a[4] if len(a) > 4 else "0"
    except OSError:
        pass
    srcs = {r[1] for r in cpc_sources()}
    todo = []
    used = sum(int(it) for n, it in done.items() if n.startswith('regress/') and it.isdigit())
    for n in (names or reseed_list()):
        n = n.rstrip('/')
        if n.startswith(SESS):
            n = n[len(SESS):]
        if not force and n in done:
            continue
        if not force and n.split('/')[-1] in srcs:      # the driver ran it on this build
            try:
                if open(SESS + n + '/build').read().strip() == bid:
                    continue
            except OSError:
                pass
        if budget and not names and n.startswith('regress/'):    # (the budget: regress sessions' iterations a build)
            it = sum(1 for l in _events(SESS + n) if l.startswith('M '))
            if used + it > budget:
                continue
            used += it
        todo.append(n)
    if not todo:
        print(f'reseed: nothing to replay on build {bid}')
        return 0
    os.makedirs(COV + 'rp', exist_ok=True)
    t0 = time.time()
    tot = 0

    def job(n):
        w = COV + 'rp/' + n.replace('/', '_')
        t = time.time()
        try:
            r = replay_one(n, w)
        except Exception as e:     # (a missing file, a bad disc...): logged, not counted
            r = ('error', 0, str(e)[:100], None)
        return n, w, r, time.time() - t

    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        for n, w, (st, it, det, prof), dt in ex.map(job, todo):
            new = add('cpc', prof, 'rp:' + n) if st == 'ok' else 0
            tot += new
            if st == 'ok':
                shutil.rmtree(w, ignore_errors=True)     # (a desync's replay stays in cov/rp/ for a look)
            with Lock(), open(COV + 'reseed.log', 'a') as lg:
                lg.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")}\t{bid}\t{n}\t{st}\t{it}\t{new}\t{det}\t{dt:.0f}\n')
            print(f'{n}\t{st}\t{it} it\t+{new}\t{det}\t{dt:.0f} s', flush=True)
    print(f'reseed: {len(todo)} sessions on build {bid}, {tot} new Z80 instructions, {time.time() - t0:.0f} s')
    return tot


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
    srcs = cpc_sources()
    bid = build_id()
    rlog = []
    try:
        rlog = [l.rstrip('\n').split('\t') for l in open(COV + 'reseed.log')]
        rlog = [a for a in rlog if len(a) >= 8 and a[1] == bid]
    except OSError:
        pass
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
    L.append(f'Inputs: {len(srcs)} CPC profiles on this build (cov/cpc.sources, listed below) and {nb_s} BBC traces '
             '(cov/adds.log), the gate included where listed there. '
             'The BBC traces start at TT170 (the game\'s entry), so the loader and the renderer\'s one-off set-up (BEGIN, SETINTS, '
             'F_INIT, R_INIT) are never covered. The CPC union belongs to one build (cov/cpc.build): on a new build it starts '
             'from the gate, and tools/regress.sh replays the kept sessions on it (coverage.py reseed: rp: below).\n')
    L.append('## Totals\n')
    L.append('| | covered | total | % |\n|---|---:|---:|---:|')
    L.append(f'| BBC 6502 instructions (reference) | {cb} | {tb} | {pct(cb, tb)} |')
    L.append(f'| CPC Z80 instructions (port) | {cz} | {tz} | {pct(cz, tz)} |')
    for c in ('compiled', 'override', 'platform', 'thunk', '?'):
        if c in cls:
            L.append(f'| CPC: {c} | {cls[c][1]} | {cls[c][0]} | {pct(cls[c][1], cls[c][0])} |')
    L.append('')
    L.append('## What fed the CPC union\n')
    rp = [s for s in srcs if s[1].startswith('rp:')]
    gate = [s for s in srcs if s[1].startswith('gate')]
    own = [s for s in srcs if not s[1].startswith('rp:') and not s[1].startswith('gate')]
    nz = lambda lst: sum(int(s[3]) for s in lst if s[3].isdigit())
    L.append(f'Build {bid}: the gate ({nz(gate)} instructions), {len(own)} sessions run on this build ({nz(own)} more), '
             f'{len(rp)} kept sessions replayed on it ({nz(rp)} more). New = instructions not yet in the union when it was added.\n')
    if own:
        L.append('Sessions run on this build: ' + ', '.join(f'{s[1]} (+{s[3]})' for s in own) + '\n')
    if rp:
        det = {a[2]: a[6] for a in rlog if a[3] == 'ok'}
        L.append('| replayed session | new | check |\n|---|---:|---|')
        for s in rp:
            L.append(f'| {s[1][3:]} | {s[3]} | {det.get(s[1][3:], "")} |')
        L.append('')
    skip = [a for a in rlog if a[3] != 'ok']
    if skip:
        L.append('Replays not counted (out of step with this build: the session\'s events no longer match what the game reads):\n')
        L.append('| session | iterations | where |\n|---|---:|---|')
        for a in skip:
            L.append(f'| {a[2]} | {a[4]} | {a[3]}: {a[6]} |')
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
    os.makedirs(RG, exist_ok=True)
    open(RG + 'coverage.md.tmp', 'w').write('\n'.join(L) + '\n')
    os.replace(RG + 'coverage.md.tmp', RG + 'coverage.md')
    J = {'bbc': [cb, tb], 'cpc': [cz, tz], 'cpc_class': dict(cls), 'features': {f: [v[1], v[0]] for f, v in feat.items()},
         'uncovered_routines': [[r['map'], r['name'], r['cat'], r['n'] - r['c']] for r in big if r['n'] > r['c']]}
    json.dump(J, open(RG + 'coverage.json', 'w'), indent=0)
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
    elif a[0] == 'reseed':
        reseed(a[1:] or None, budget=int(os.environ.get('RESEED_ITERS', '0')), jobs=int(os.environ.get('JOBS', '4')),
               force=os.environ.get('FORCE') == '1')
    else:
        print(__doc__); sys.exit(1)
