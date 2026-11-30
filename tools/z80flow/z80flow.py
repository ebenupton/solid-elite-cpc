#!/usr/bin/env python3
"""z80flow -- static analysis of the linked Z80 build: model, CFG + liveness, forward values, annotations,
findings and grind windows.  See README.md.

    python3 tools/z80flow/z80flow.py [all|annotate|findings|windows|summary] [--out DIR] [--windows DIR]

Reads build/out (./gate.sh or tools/link.py makes it) and the profile build/profcnt.bin + build/prof.bin
(tools/z80flow/profile.sh makes it).  Writes build/z80flow/{elite.ann.asm, findings.md, findings.json,
summary.md} and build/windows/.
"""
import sys, os, time, argparse, collections
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model, analysis, prof, annotate, findings, windows


def summary(an, F, path, extra):
    P = an.P
    L = ['# z80flow summary', '']
    L.append(f'{len(P.order)} instructions ({collections.Counter((i.origin or ("?",))[0] for i in P.order)}), '
             f'{P.nseg} segments, memory universe {len(an.U)} bytes')
    if F and F.ok:
        L.append(f'profile: {F.iters} main-loop iterations; flight {F.flight}')
    L += ['', '## Model notes', ''] + [f'- {n}' for n in an.notes]
    if an.hints_used:
        L.append(f'- ASSUMED pointer ranges (config.POINTER_HINTS): {sorted(an.hints_used)}')
    unreached = [i for i in P.order if i.key not in an.fin]
    L.append(f'- {len(unreached)} instructions no forward state reaches '
             f'({sum(1 for i in unreached if F and F.ok and F.count[i.key])} of them executed in the profile: '
             f'reached only through unresolved jumps)')
    L += ['', '## Unresolved exits (everything live there)', '']
    for k, why in sorted(an.unk.items(), key=lambda x: P.ins[x[0]].line):
        i = P.ins[k]
        L.append(f'- line {i.line} `{i.text}` ({model.origin_str(i)}): {why}')
    L += ['', '## Callees without a summary (read and clobber everything)', '']
    for t, why in sorted(an.sum_why.items(), key=lambda x: P.ins[x[0]].line):
        if why:
            L.append(f'- {",".join(P.ins[t].labels) or P.ins[t].line}: {why}')
    L += ['', '## Self-modified instructions', '']
    for i in P.order:
        if i.smc_op or i.smc_opc:
            L.append(f'- line {i.line} `{i.text}` {"opcode" if i.smc_opc else "operand"}: {getattr(i, "smc_why", "")}')
    L += extra
    open(path, 'w').write('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', nargs='?', default='all')
    ap.add_argument('--out', default=None)
    ap.add_argument('--windows', default=None)
    a = ap.parse_args()
    root = model.ROOT
    out = a.out or root + 'build/z80flow'
    wdir = a.windows or root + 'build/windows'
    os.makedirs(out, exist_ok=True)
    t = time.time()
    P = model.load()
    an = analysis.Analysis(P)
    F = prof.Prof(P)
    print(f'analysis {time.time() - t:.0f}s', file=sys.stderr)
    extra = []
    if a.what in ('all', 'annotate'):
        annotate.write(an, F, os.path.join(out, 'elite.ann.asm'))
        print('wrote', os.path.join(out, 'elite.ann.asm'), file=sys.stderr)
    if a.what in ('all', 'findings'):
        corr, rest = findings.write(an, F, os.path.join(out, 'findings.md'), os.path.join(out, 'findings.json'))
        print(f'findings: {len(corr)} cross-segment, {len(rest)} savings ->', os.path.join(out, 'findings.md'), file=sys.stderr)
    if a.what in ('all', 'windows'):
        idx, cov = windows.write(an, F, wdir)
        print(f'windows: {len(idx)} briefs, {cov} instructions covered ->', wdir, file=sys.stderr)
        extra += ['', f'## Windows', '', f'{len(idx)} windows, {cov}/{len(P.order)} instructions covered']
    # hot code classification check
    if F and F.ok:
        hot = sorted(P.order, key=lambda i: -F.nops_iter(i))[:200]
        unk = [i for i in hot if i.origin is None or i.origin[0] == '?']
        extra += ['', '## Hot-code origin check', '',
                  f'top-200 instructions by NOPs/iter: {len(unk)} without an origin; origins: '
                  f'{dict(collections.Counter(i.origin[0] for i in hot if i.origin))}']
    summary(an, F, os.path.join(out, 'summary.md'), extra)
    print(f'done {time.time() - t:.0f}s', file=sys.stderr)


if __name__ == '__main__':
    main()
