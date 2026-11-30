#!/usr/bin/env python3
"""snapat.py DIR ITER ADDR[:LEN] ...: bytes of the compared state at an iteration of a session, CPC (snaps.bin) and
BBC (bbc.snaps) side by side; ADDR hex or a listing label (NAME:8, CASH:4, TP ...)"""
import sys, os, json, re
SH = os.environ.get('ELITE_SHARED', '/Users/ebenupton/elite_cpc_up/')
reg = json.load(open(SH + 'ref/gate/regions.json'))
n = sum(r[1] for r in reg)
lab = {}
for l in open(SH + 'build/listing.txt', errors='replace'):
    if l.startswith('.'):
        p = l[1:].split()
        if len(p) == 2 and p[0] not in lab:
            lab[p[0]] = int(p[1], 16)


def off(a):
    o = 0
    for b, ln, nm in reg:
        if b <= a < b + ln:
            return o + a - b
        o += ln
    return None


D, it = sys.argv[1], int(sys.argv[2])
A = open(D + '/snaps.bin', 'rb').read()
B = open(D + '/bbc.snaps', 'rb').read() if os.path.exists(D + '/bbc.snaps') else b''
for spec in sys.argv[3:]:
    nm, _, ln = spec.partition(':')
    a = lab[nm] if nm in lab else int(nm, 16)
    ln = int(ln or 1)
    o = off(a)
    if o is None:
        print(spec, 'not in the compared state'); continue
    x = A[it * n + o:it * n + o + ln]
    y = B[it * n + o:it * n + o + ln] if len(B) >= (it + 1) * n else b''
    print(f'{spec:10} &{a:04X} cpc {x.hex()} bbc {y.hex()}' + ('' if x == y else '  DIFF'))
