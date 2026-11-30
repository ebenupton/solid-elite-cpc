#!/usr/bin/env python3
"""livestats.py MASK [TOP]: statistics of a liveness mask file (tools/livemask.mjs): dead compared bytes per iteration,
and the BBC symbols (3-assembled-output/symbols.txt of the build the listing comes from) whose bytes are most often
dead at a main-loop snapshot (excl.json bytes left out: they are never compared). A symbol's percentage is over all
its bytes and all iterations; K% ship slots are grouped by field (#0-#36), the ship line heap below &0800 as one."""
import sys, re, json
M = sys.argv[1]; TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 30
G = '/Users/ebenupton/elite_cpc/ref/gate/'
reg = json.load(open(G + 'regions.json')); ex = set(json.load(open(G + 'excl.json')))
N = sum(r[1] for r in reg); ST = (N + 7) // 8
addrs = [a + i for a, l, nm in reg for i in range(l)]
sy = {}
for m in re.finditer(r"'([^']+)':(\d+)L?", open('/Users/ebenupton/elite_cpc/solid-elite-bbc-master/3-assembled-output/symbols.txt').read()):
    sy.setdefault(int(m.group(2)), m.group(1))
names = sorted((a, n) for a, n in sy.items() if a < 0x4000 and not n.startswith(('CODE', 'LOAD')))
def name(a):
    if 0x400 <= a < 0x400 + 12 * 37: return 'K%%+n*37+%d' % ((a - 0x400) % 37)
    if 0x400 + 12 * 37 <= a < 0x800: return 'K% line heap'
    best = None
    for b, n in names:
        if b <= a: best = (b, n)
        else: break
    return best[1] if best else hex(a)
lm = open(M, 'rb').read(); it = len(lm) // ST
cnt = [0] * N; per = []
for i in range(it):
    row = lm[i * ST:(i + 1) * ST]; d = 0
    for o in range(N):
        if row[o >> 3] >> (o & 7) & 1 and addrs[o] not in ex: cnt[o] += 1; d += 1
    per.append(d)
cmp = sum(1 for a in addrs if a not in ex)
print('%s: %d iterations, %d compared bytes (of %d); dead per iteration: mean %.1f (%.1f%%), min %d, max %d' %
      (M, it, cmp, N, sum(per) / it, 100 * sum(per) / it / cmp, min(per), max(per)))
by = {}
for o in range(N):
    a = addrs[o]
    if a in ex: continue
    k = name(a); s = by.setdefault(k, [0, 0, a]); s[0] += cnt[o]; s[1] += it
rows = sorted(by.items(), key=lambda kv: (-kv[1][0] / kv[1][1], kv[1][2]))
print('top %d symbols by dead share (bytes x iterations); symbol @addr bytes dead%%:' % TOP)
for k, (d, t, a) in rows[:TOP]:
    print('  %-16s &%04X %4d  %5.1f%%' % (k, a, t // it, 100 * d / t))
if len(sys.argv) > 3:
    print('per byte, top %d:' % TOP)
    for o in sorted(range(N), key=lambda o: -cnt[o])[:TOP]:
        a = addrs[o]; b = [x for x in names if x[0] <= a][-1] if a >= 0 else None
        print('  &%04X %-16s %5.1f%%' % (a, '%s+%d' % (b[1], a - b[0]) if b else hex(a), 100 * cnt[o] / it))
