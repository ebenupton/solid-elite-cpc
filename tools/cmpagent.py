#!/usr/bin/env python3
"""compare a cpca agent session with its BBC replay: cmpagent.py DIR
LIVE=file (env): liveness masks of the BBC replay (tools/livemask.mjs session): bytes dead at an iteration are skipped
Prints the first state difference and the first screen difference (and, with ALL=1, every differing iteration),
then IDENTICAL or the counts. The verdict line (last) is IDENTICAL... or DIFFERS..."""
import sys, json, os
D = sys.argv[1]
R = os.environ.get('ELITE_SHARED', '/Users/ebenupton/elite_cpc_up/') + 'ref/gate/'
reg = json.load(open(R + 'regions.json')); ex = set(json.load(open(R + 'excl.json')))
n = sum(r[1] for r in reg)
offs = []
for a, l, nm in reg:
    for i in range(l): offs.append((a + i, nm, i))
keep = [k for k, (a, nm, i) in enumerate(offs) if a not in ex]
a = open(D + '/snaps.bin', 'rb').read(); b = open(D + '/bbc.snaps', 'rb').read()
it = min(len(a), len(b)) // n
print('iters cpc', len(a) // n, 'bbc', len(b) // n)
LM = os.environ.get('LIVE') or None
lm = open(LM, 'rb').read() if LM else b''
ST = (n + 7) // 8
ALL = os.environ.get('ALL')
# TAILSKIP=n: no state compare in the last n iterations (a byte the BBC replay never touches again before it stops
# is live in the masks, though it may be dead: the end of a session is not where it would next be written)
TAILSKIP = int(os.environ.get('TAILSKIP', '0'))


def dead(i, k):
    b = i * ST + (k >> 3)
    return b < len(lm) and lm[b] >> (k & 7) & 1


if LM: print('live mode:', LM, len(lm) // ST, 'iterations')
sa = open(D + '/screens.txt').read().split('\n'); sb = open(D + '/bbc.screens').read().split('\n')
nst = nsc = 0; fst = fsc = None
for i in range(it):
    x = a[i * n:(i + 1) * n]; y = b[i * n:(i + 1) * n]
    if x != y and i < it - TAILSKIP:
        d = [k for k in keep if x[k] != y[k] and not dead(i, k) and not (offs[k][0] in (0xBE,) or (0x400 <= offs[k][0] < 0x5BC and (offs[k][0] - 0x400) % 37 == 34 and x[k] == 0x0A and y[k] == 0x10))]
        if d:
            nst += 1
            msg = f'STATE differs at iter {i} {len(d)} ' + str([(hex(offs[k][0]), offs[k][1], hex(x[k]), hex(y[k])) for k in d[:10]])
            if fst is None: fst = msg; print(msg)
            elif ALL: print(msg)
    if sa[i].split()[1:3] != sb[i].split()[1:3]:
        nsc += 1
        msg = f'SCREEN differs at iter {i} {sa[i]} | {sb[i]}'
        if fsc is None: fsc = msg; print(msg)
        elif ALL: print(msg)
if not nst and not nsc: print('IDENTICAL through', it, 'iterations (state + both framebuffers)')
else: print(f'DIFFERS: state at {nst} iterations, screen at {nsc}, of {it}')
