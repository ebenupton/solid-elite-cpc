#!/usr/bin/env python3
"""costcheck -- the static NOP table (z80.py) against the measured cost of every executed instruction.

For an instruction without a taken/not-taken variant the measured average must equal the static
cost (up to interrupt acknowledge cycles landing on it); a conditional one must lie between its
two costs.  Prints the mismatching forms, worst first.
"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model, prof


def main():
    P = model.load(quiet=True)
    F = prof.Prof(P)
    if not F.ok:
        print('no profile: run tools/z80flow/profile.sh'); return
    form = collections.defaultdict(lambda: [0, 0, 0.0, set()])   # form -> [n, count, ticks]
    for i in P.order:
        c = F.count[i.key]
        if c < 50:
            continue
        m = F.measured(i)
        lo, hi = i.cost, (i.cost_t if i.cost_t is not None else i.cost)
        lo, hi = min(lo, hi), max(lo, hi)
        f = form[(i.dis().split()[0], _shape(i), lo, hi)]
        f[0] += 1; f[1] += c; f[2] += F.ticks[i.key] / 4
        if not (lo - 0.5 <= m <= hi + 0.5):
            f[3].add((round(m, 2), i.line, i.text))
    bad = 0; tot = 0
    for (mn, shape, lo, hi), (n, c, t, out) in sorted(form.items(), key=lambda x: -x[1][1]):
        avg = t / c
        tot += 1
        flag = '' if lo - 0.5 <= avg <= hi + 0.5 else '   <-- MISMATCH'
        if flag:
            bad += 1
        if flag or '-v' in sys.argv:
            print(f'{mn:5s} {shape:14s} static {lo}..{hi}  measured avg {avg:6.3f} over {c} execs ({n} sites){flag}')
            for o in sorted(out)[:3]:
                print('      ', o)
    print(f'{tot} instruction forms checked, {bad} outside their static cost (+-0.5 NOP: the CPC wait states'
          f' of an instruction partly land on the next fetch, so single instructions measure 0.25-0.5 low/high)')
    # totals: the static table summed over straight-line instructions + measured conditionals = all ticks
    st = 0.0; ms = 0.0
    for i in P.order:
        c = F.count[i.key]
        if not c:
            continue
        t = F.ticks[i.key] / 4
        ms += t
        st += t if (i.cost_t is not None) else c * i.cost
    print(f'whole-run NOPs: measured {ms:.0f}, static table (conditionals measured) {st:.0f}: ratio {st / ms:.5f}'
          f'; all profile ticks / 4 = {F.total_ticks / 4:.0f}')


def _shape(i):
    out = []
    for o in i.ops:
        if isinstance(o, str):
            out.append('r' if len(o) == 1 or o in ('IXH', 'IXL', 'IYH', 'IYL') else 'rr' if o != "AF'" else "AF'")
        elif o[0] == 'm':
            out.append('(nn)' if o[1] is None else f'({o[1]})' if o[1] in ('HL', 'BC', 'DE', 'SP') else '(ix+d)')
        else:
            out.append(o[0])
    if i.cc:
        out.insert(0, 'cc')
    return ','.join(out)


if __name__ == '__main__':
    main()
