#!/usr/bin/env python3
"""query -- explain the analysis at one instruction.

    python3 tools/z80flow/query.py LINE [REG ...]      LINE = elite.asm line (or a label)

Prints the instruction's annotation, its entries (routines whose body holds it), and for each REG
(A B C ... fZ fC ... or a memory label) the first READS reachable from it on every path, following
returns back into the callers (a path stops where the register is written).  A register with no
reachable read is dead there; one read through an unresolved exit or unknown callee says so.
"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model, analysis, prof, annotate, z80
from z80 import RB


def explain(an, key, bit, limit=4000):
    P = an.P
    seen = set()
    out = []
    wl = collections.deque([(s, 0) for (s, _) in an.succ.get(key, [])])
    if key in an.ret:
        wl.extend(_returns(an, key))
    steps = 0
    while wl and steps < limit:
        steps += 1
        k, d = wl.popleft()
        if k in seen:
            continue
        seen.add(k)
        i = P.ins[k]
        if k in an.unk:
            out.append((i.line, i.text, f'unresolved exit ({an.unk[k]}): everything live')); continue
        if k in an.call:
            e = an.callee_eff(k)
            if e['use'] & bit or e['mr'] & bit:
                out.append((i.line, i.text, 'the callee reads it' + (' (UNKNOWN callee)' if e.get('bad') else ''))); continue
            if (e['mustdef'] | e['mwm']) & bit and not i.cc:
                continue
        else:
            lin = an.xfer(i, 0)
            if lin & bit:
                out.append((i.line, i.text, 'reads it')); continue
            u, dfn = z80.effects(i)
            r, w, wm, side = an.mem_rw(i)
            if (dfn | wm) & bit and i.mn not in ('PUSH', 'POP', 'EX', 'EXX'):
                continue
            if i.mn in ('EX', 'EXX'):
                out.append((i.line, i.text, 'swapped here (follow the other register)')); continue
        for (s, _) in an.succ.get(k, []):
            wl.append((s, d + 1))
        if k in an.ret:
            wl.extend(_returns(an, k))
    return out, steps


def _returns(an, k):
    res = []
    cx = an.ctx.get(k) or ()
    for e in cx:
        kinds = an.entries.get(e, [])
        if set(kinds) - {'call'}:
            res.append((None, 0))
        for c in an.call_sites.get(e, []):
            for (s, _) in an.succ.get(c, []):
                res.append((s, 0))
    return [r for r in res if r[0] is not None] + ([] if all(r[0] is not None for r in res) else [])


def main():
    P = model.load(quiet=True)
    an = analysis.Analysis(P, quiet=True)
    F = prof.Prof(P)
    arg = sys.argv[1]
    if arg.isdigit():
        i = P.line_ins[int(arg)]
    else:
        i = P.ins[P.labels[arg]]
    print(i.line, i.text)
    print('  ', annotate.annotation(an, F, i))
    print('   entries:', [(','.join(P.ins[e].labels) or P.ins[e].line, an.entries.get(e)) for e in an.ctx.get(i.key, [])][:8])
    for r in sys.argv[2:]:
        if r in RB:
            bit = RB[r]
        else:
            key = P.labels[r]
            bit = an.mb(model.mkey(key[0], key[1]))
        out, steps = explain(an, i.key, bit)
        print(f'  {r}: {"live" if an.live_out[i.key] & bit else "dead"} after; first reads ({steps} steps):')
        for l, t, why in out[:20]:
            print(f'     line {l} {t}: {why}')


if __name__ == '__main__':
    main()
