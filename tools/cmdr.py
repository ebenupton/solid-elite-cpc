#!/usr/bin/env python3
"""Commander files for agent sessions that start from a saved commander (tools/regress.sh LOAD=...).

  cmdr.py make OUT.bin [PRESET] [field=value ...]   a 256-byte commander file (as wfile saves it: NT%+1 bytes of
                                                    the commander block from TP on, then zeros), checksums made
  cmdr.py disc DIR NAME=FILE ...                    DIR/disc.dsk: a CPC data disc holding those commanders where
                                                    the port's disc code (tools/ovr.d/11_disc.py) keeps them, and
                                                    DIR/bbcdisc.ssd: the BBC game disc with E.NAME files added
                                                    (replay_bbc.mjs boots it when it is there)
  cmdr.py extract DISK.dsk OUTDIR                   the commanders a CPC session saved (cpca DISCOUT=): NAME.bin each
  cmdr.py show FILE                                 the fields of a commander file

The port's saves are byte-identical to the BBC's (the same 256 bytes, from commbuf), so the same file loads on both.
Fields (file offsets from TP, the commander block of the listing): see FIELDS. Presets: see PRESETS.
Checksum (CHECK in the cold pass): A = X = NT%-3; for X down to 1: A = A + f[X-1] + C; A ^= f[X]; then CHK = A,
CHK2 = A EOR &A9 (SVE).
"""
import sys, os, re
ROOT = os.environ.get('ELITE_ROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..')) + '/'
SHARED = os.environ.get('ELITE_SHARED', '/Users/ebenupton/elite_cpc_up/')
LST = SHARED + 'build/listing.txt'
CAND_DISC = SHARED + 'solid-elite-bbc-master/5-compiled-game-discs/elite-master-sng47.ssd'


def listing():
    lab, const, mem = {}, {}, {}
    insre = re.compile(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} ?)+?)\s*(?:\s([A-Z]{3})\b\s*(.*))?$')
    for l in open(LST, errors='replace'):
        if l.startswith('@='):
            _, n, v = l.split(' ', 2); const.setdefault(n, int(v)); continue
        if l.startswith('.'):
            p = l[1:].split()
            if len(p) == 2 and p[0] not in lab:
                lab[p[0]] = int(p[1], 16)
            continue
        m = insre.match(l)
        if m and not m[3]:
            a = int(m[1], 16)
            for i, b in enumerate(bytes.fromhex(m[2].replace(' ', ''))):
                mem.setdefault(a + i, b)
    return lab, const, mem


LAB, CONST, MEM = listing()
NT = CONST['NT%']
TP = LAB['TP']
FIELDS = {}   # name -> (offset, length)
for n, ln in [('TP', 1), ('QQ0', 1), ('QQ1', 1), ('QQ21', 6), ('CASH', 4), ('QQ14', 1), ('COK', 1), ('GCNT', 1), ('LASER', 4),
              ('CRGO', 1), ('QQ20', 17), ('ECM', 1), ('BST', 1), ('BOMB', 1), ('ENGY', 1), ('DKCMP', 1), ('GHYP', 1),
              ('ESCP', 1), ('TRIBBLE', 2), ('TALLYL', 1), ('NOMSL', 1), ('FIST', 1), ('AVL', 17), ('QQ26', 1), ('TALLY', 2), ('SVC', 1)]:
    FIELDS[n] = (LAB[n] - TP, ln)
O_CHK2 = LAB['CHK2'] - (LAB['NA%'] + 8)
O_CHK = LAB['CHK'] - (LAB['NA%'] + 8)


def jameson():
    base = LAB['NA2%'] + 8           # (the default commander, from the BBC's RAM at the game's entry)
    ram = open(SHARED + 'ref/gate/init.main', 'rb').read()
    f = bytearray(256)
    f[0:NT + 1] = ram[base:base + NT + 1]
    return f


def checksum(f):
    x = NT - 3; a = x; c = 0
    while x:
        s = a + f[x - 1] + c
        c = s >> 8; a = s & 255
        a ^= f[x]
        x -= 1
    f[O_CHK] = a; f[O_CHK2] = a ^ 0xA9
    return f


def setf(f, name, v):
    o, n = FIELDS[name]
    if name in ('CASH',):                       # big-endian, tenths of a credit
        f[o:o + 4] = int(v).to_bytes(4, 'big')
    elif name in ('TALLY', 'TRIBBLE'):          # little-endian: kills (x 256 in TALLY+1 terms: TALLY(1 0)), Trumbles
        f[o:o + 2] = int(v).to_bytes(2, 'little')
    elif isinstance(v, (list, bytes, bytearray)):
        f[o:o + n] = bytes(v)
    else:
        f[o] = int(v) & 255


def rol(b, n):
    for _ in range(n):
        b = ((b << 1) | (b >> 7)) & 255
    return b


def galaxy(f, g):
    """galaxy g (0-7): GCNT and the seeds as g galactic jumps leave them (each seed byte rotated left once a jump)"""
    o, _ = FIELDS['QQ21']
    seeds = list(jameson()[o:o + 6])
    f[o:o + 6] = bytes(rol(b, g) for b in seeds)
    setf(f, 'GCNT', g)


ALL_EQ = dict(ECM=255, BST=255, BOMB=127, ENGY=1, DKCMP=255, GHYP=255, ESCP=255, NOMSL=4, CRGO=37,
              LASER=[0x8F, 0x8F, 0x8F, 0x8F])
PRESETS = {
    'jameson': {},
    'rich': dict(CASH=500000, **ALL_EQ),                                  # every piece of equipment, 50,000 Cr
    'equipped': dict(CASH=20000, ECM=255, BST=255, BOMB=127, ENGY=1, DKCMP=255, GHYP=255, ESCP=255, NOMSL=4, CRGO=37,
                     LASER=[0x97, 0x00, 0x00, 0x00]),
    'constrictor': dict(CASH=20000, TALLY=300, ECM=255, ESCP=255, NOMSL=4, CRGO=37, LASER=[0x8F, 0, 0, 0]),   # mission 1 offered
    'thargoid': dict(CASH=30000, TALLY=1400, TP=0x02, GALAXY=2, ECM=255, ESCP=255, NOMSL=4, CRGO=37, ENGY=1,
                     BOMB=127, LASER=[0x8F, 0, 0, 0]),                                                       # mission 2 offered
    'fugitive': dict(CASH=10000, FIST=90, TALLY=60, ECM=255, NOMSL=4, LASER=[0x8F, 0, 0, 0]),                 # police after us
    'offender': dict(CASH=5000, FIST=40, TALLY=20, LASER=[0x8F, 0, 0, 0]),
    'm1run': dict(CASH=20000, TALLY=300, TP=0x01, ECM=255, ESCP=255, NOMSL=4, CRGO=37, LASER=[0x8F, 0, 0, 0]),  # hunting the Constrictor
    'm1debrief': dict(CASH=20000, TALLY=400, TP=0x03, ECM=255, NOMSL=4, LASER=[0x8F, 0, 0, 0]),             # debriefed at next dock
    'brief3': dict(CASH=30000, TALLY=1400, TP=0x06, GALAXY=2, QQ0=215, QQ1=84, ECM=255, NOMSL=4, ENGY=1,
                   LASER=[0x97, 0, 0, 0]),                                                                   # the plans, at Ceerdi
    'm2debrief': dict(CASH=30000, TALLY=1500, TP=0x0A, GALAXY=2, QQ0=63, QQ1=72, ECM=255, NOMSL=4, ENGY=1,
                      LASER=[0x97, 0, 0, 0]),                                                                # plans delivered, Birera
    'deadly': dict(CASH=100000, TALLY=2600, TP=0x0A, **ALL_EQ),                                               # both missions done
    'poor': dict(CASH=10, QQ14=10),                                                                          # low fuel, no cash
    'scoop': dict(CASH=3000, BST=255, QQ14=5, LASER=[0x8F, 0, 0, 0]),                                          # must scoop fuel
    'trumbles': dict(CASH=5000, TRIBBLE=300, CRGO=37, ECM=255, LASER=[0x8F, 0, 0, 0],                    # (the Master never
                     QQ20=[4, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),                            # sells them: a save can hold them)
    'cargo': dict(CASH=2000, CRGO=37, QQ20=[10, 2, 3, 0, 0, 0, 1, 4, 0, 0, 2, 0, 0, 0, 0, 0, 0]),               # holds goods
    # (coverage candidates, 1 December: what the uncovered-code synthesis listed)
    'teorge': dict(CASH=8000, GALAXY=0, QQ0=45, QQ1=46, ECM=255, NOMSL=4, LASER=[0x8F, 0, 0, 0]),         # PDESC/DETOK3 on F6 docked
    'xeer': dict(CASH=20000, TALLY=300, TP=0x01, QQ0=141, QQ1=116, ECM=255, NOMSL=4, LASER=[0x8F, 0, 0, 0]),  # PDESC's mission branch
    'm1there': dict(CASH=20000, TALLY=300, TP=0x01, GALAXY=1, QQ0=144, QQ1=33, ECM=255, ESCP=255, NOMSL=4, ENGY=1,
                    CRGO=37, LASER=[0x97, 0, 0, 0]),                                     # the Constrictor's system: THERE, YESCON
    'richbare': dict(CASH=900000),                                                       # cash, no kit: MEQUIP buys all of it
    'military': dict(CASH=20000, ECM=255, NOMSL=4, LASER=[0x97, 0x97, 0, 0]),             # military lasers: STATUS's line
    'smuggler': dict(CASH=3000, CRGO=37, ECM=255, LASER=[0x8F, 0, 0, 0],
                     QQ20=[0, 0, 0, 12, 0, 0, 9, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0]),         # slaves, narcotics, firearms held
    'miner': dict(CASH=4000, BST=255, ECM=255, CRGO=37, LASER=[0x32, 0, 0, 0x8F]),        # front mining laser, fuel scoops
    'scooper': dict(CASH=3000, BST=255, ECM=255, CRGO=37, LASER=[0x97, 0, 0, 0]),         # scoops, an empty hold, military laser
    'tally255': dict(CASH=20000, TALLYL=0xFF, TALLY=0xFF, ECM=255, NOMSL=4, LASER=[0x97, 0, 0, 0]),   # a kill away from a carry
    'tribble1': dict(CASH=5000, TRIBBLE=1, ECM=255, LASER=[0x8F, 0, 0, 0]),
    'tribbles': dict(CASH=5000, TRIBBLE=20000, ECM=255, LASER=[0x8F, 0, 0, 0]),
    'badchk2': dict(CASH=8000, ECM=255, NOMSL=4, LASER=[0x8F, 0, 0, 0], BADCHK2=1),       # CHK2 wrong: COK bit 7 (CHK right)
    'notcmdr': dict(CASH=8000, TP=0x80),                                                 # first byte >= &80: ILLEGAL (ELT2F)
}
for g in range(1, 8):
    PRESETS[f'gal{g}'] = dict(CASH=8000, GALAXY=g, ECM=255, NOMSL=4, LASER=[0x8F, 0, 0, 0], GHYP=255)


def make(preset='jameson', **kv):
    f = jameson()
    p = dict(PRESETS[preset]); p.update(kv)
    if 'GALAXY' in p:
        galaxy(f, int(p.pop('GALAXY')))
    bad = p.pop('BADCHK2', 0)
    for k, v in p.items():
        setf(f, k, v)
    f = checksum(f)
    if bad:
        f[O_CHK2] ^= 0x55
    return f


def show(f):
    for n, (o, ln) in FIELDS.items():
        v = f[o:o + ln]
        print(f'{n:7} {v.hex() if ln > 1 else v[0]}')
    c = checksum(bytearray(f))
    print('CHK', f[O_CHK], 'ok' if c[O_CHK] == f[O_CHK] and c[O_CHK2] == f[O_CHK2] else 'BAD')


# ---------------------------------------------------------------- discs
def cpc_disc(path, cmdrs):
    """a blank data disc (tools/mkdsk.py) with the port's commander directory (track 39 sector &C1: 32 x 16 bytes,
    &AA then the 15-byte name 'E.NAME' padded with spaces) and entry n's 256 bytes at track 38-n/9, sector &C1+n%9"""
    sys.path.insert(0, ROOT + 'tools')
    import mkdsk
    logical = mkdsk.build([])
    d = bytearray(b'\xE5' * 512)
    for n, (name, data) in enumerate(cmdrs):
        e = bytes([0xAA]) + ('E.' + name).ljust(15).encode()[:15]
        d[16 * n:16 * n + 16] = e
        s = logical[(38 - n // 9) * 9 + n % 9]
        s[0:256] = data[:256]
    logical[39 * 9][:] = d
    open(path, 'wb').write(mkdsk.dsk(logical))


def cpc_extract(path):
    """[(name, 256 bytes)] from a CPC data disc"""
    sys.path.insert(0, ROOT + 'tools')
    import mkdsk
    img = open(path, 'rb').read()
    tsize = 256 + mkdsk.SECTORS * mkdsk.SSIZE

    def sector(t, sid):
        base = 256 + t * tsize
        k = mkdsk.INTERLEAVE.index(sid) if img[base + 24 + 2] == mkdsk.INTERLEAVE[0] else sid - 0xC1
        # (the track header lists the sectors in their physical order: find ours)
        for j in range(mkdsk.SECTORS):
            if img[base + 24 + 8 * j + 2] == sid:
                k = j; break
        o = base + 256 + k * mkdsk.SSIZE
        return img[o:o + mkdsk.SSIZE]
    d = sector(39, 0xC1)
    out = []
    for n in range(32):
        e = d[16 * n:16 * n + 16]
        if e[0] != 0xAA:
            continue
        name = e[1:].decode('latin1').strip()
        if name.startswith('E.'):
            name = name[2:]
        out.append((name, sector(38 - n // 9, 0xC1 + n % 9)[:256]))
    return out


def bbc_disc(path, cmdrs, base=CAND_DISC):
    d = bytearray(open(base, 'rb').read())
    n = d[256 + 5] // 8
    assert n + len(cmdrs) <= 31, 'catalogue full'
    end = 2
    for i in range(n):
        e = d[256 + 8 + 8 * i:256 + 16 + 8 * i]
        ln = e[4] | e[5] << 8 | ((e[6] >> 4) & 3) << 16
        st = e[7] | (e[6] & 3) << 8
        end = max(end, st + (ln + 255) // 256)
    for name, data in cmdrs:
        st = end; end += 1
        if len(d) < end * 256:
            d += bytes(end * 256 - len(d))
        d[st * 256:st * 256 + 256] = data[:256]
        # the new file has the highest start sector: first in the catalogue
        d[8 + 8:8 + 8 * (n + 1)] = d[8:8 + 8 * n]
        d[256 + 16:256 + 8 + 8 * (n + 1)] = d[256 + 8:256 + 8 + 8 * n]
        d[8:16] = name[:7].ljust(7).encode() + b'E'
        load, exe, ln = 0x087E, 0, 256
        d[256 + 8:256 + 16] = bytes([load & 255, load >> 8, exe & 255, exe >> 8, ln & 255, ln >> 8,
                                     (st >> 8) & 3 | ((ln >> 16) & 3) << 4, st & 255])
        n += 1
        d[256 + 5] = n * 8
    open(path, 'wb').write(d)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    if a[0] == 'make':
        preset = a[2] if len(a) > 2 and '=' not in a[2] else 'jameson'
        kv = {}
        for x in a[2:]:
            if '=' in x:
                k, v = x.split('=', 1)
                kv[k] = [int(t, 0) for t in v.split(',')] if ',' in v else int(v, 0)
        open(a[1], 'wb').write(make(preset, **kv))
    elif a[0] == 'disc':
        cm = []
        for x in a[2:]:
            nm, fn = x.split('=', 1)
            cm.append((nm.upper(), open(fn, 'rb').read()))
        cpc_disc(a[1] + '/disc.dsk', cm)
        bbc_disc(a[1] + '/bbcdisc.ssd', cm)
    elif a[0] == 'extract':
        os.makedirs(a[2], exist_ok=True)
        for nm, data in cpc_extract(a[1]):
            open(f'{a[2]}/{nm}.bin', 'wb').write(data)
            print(nm)
    elif a[0] == 'show':
        show(open(a[1], 'rb').read())
    else:
        print(__doc__); sys.exit(1)
