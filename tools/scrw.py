#!/usr/bin/env python3
"""scrw.py SCRPC... : the screen-access audit (cpce SCRPC=file, per (segment<<16|pc) of the instruction: 1 writes
&4000-&7FFF with bank 1 there, 2 reads it, 4 reads a row-31/dashboard hole, 32 writes with bank 3 there, 64 reads it)
of this tree's build (ELITE_ROOT), summed over the files (the gate, the cov sessions...), by code label: prints
'label flags' (hex), the label being the nearest one at or before the instruction in build/out/elite.lst.

tools/scrw.txt (docs/BANKING.md step 4) is its output over the gate and every sessions/cov session: kzpart pins a piece
holding a label with 1 or 2 (it reads or writes the back buffer, bank 1) to bank 7, the only bank that can sit beside
a screen; one with only 32/64 (bank 3: the dashboard, direct-mode drawing) to banks 4-6, where it reaches bank 3
through &C000.  Labels the link makes (zj<n>, zs_<n>, thunks) are skipped: the label before them counts."""
import sys, os, re, collections
ROOT = os.environ.get('ELITE_ROOT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/')
SKIP = re.compile(r'^(zj\d+|zs_\d+|G\d+_|F_|kz[gt]\d|zd\d+_|zc\d+_|zret\d|zfN\d|zfarS)')
tabs = {}
cur = -1
for l in open(ROOT + 'build/out/elite.lst', errors='replace'):
    m = re.search(r'OUTPUT "(?:.*/)?(\w+)\.bin"', l)
    if m:
        n = m[1]; cur = int(n[3:]) if n.startswith('seg') else -1
        continue
    m = re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+(?:[0-9A-F ]+)?([A-Za-z_][A-Za-z0-9_]*):\s*$', l)
    if m and not SKIP.match(m[2]):
        tabs.setdefault(cur, []).append((int(m[1], 16), m[2]))
for k in tabs: tabs[k].sort()
import bisect
acc = collections.Counter()
for f in sys.argv[1:]:
    b = open(f, 'rb').read()
    for key, v in enumerate(b):
        if not v & 0x63: continue
        seg, pc = key >> 16, key & 0xFFFF
        t = tabs.get(seg if pc >= 0xC000 else -1, [])
        i = bisect.bisect_right(t, (pc, '~')) - 1
        if i >= 0: acc[t[i][1]] |= v & 0x63
for n in sorted(acc): print(n, '%x' % acc[n])
