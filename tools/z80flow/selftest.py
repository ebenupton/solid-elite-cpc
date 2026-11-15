#!/usr/bin/env python3
"""selftest -- checks of the analyses.

    python3 tools/z80flow/selftest.py [TRACE ...]

1. zdom: every abstract Z80 operation against the concrete semantics on random operands (zdom.py).
2. model: every instruction decoded from the images agrees with the listing's bytes; every instruction
   has an origin; the 200 hottest instructions (profile) all have one.
3. hand-checked summaries of runtime routines (src/rt.asm; their contracts are in the comments there).
4. forward soundness against an emulator trace (TRACE files: lines `T pc cCFG aA fF bcBC deDE hlHL spSP`
   from emu/cpce TRACEIT=<iter> TRACEN=<n>): at every traced instruction start the concrete registers
   and flags must lie in the forward state's abstract values, and no traced instruction may be one the
   forward pass calls unreachable unless only unresolved control reaches it.
"""
import sys, os, re, collections, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model, analysis, prof, z80, dom, zdom
from z80 import RB, rbits
from analysis import rstr

FAIL = []


def check(cond, what):
    print(('ok   ' if cond else 'FAIL ') + what)
    if not cond:
        FAIL.append(what)


def zdom_test():
    os.environ.setdefault('ZDOM_N', '150')
    import runpy, io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zdom.py'), run_name='__main__')
    out = buf.getvalue().strip().split('\n')[-1]
    m = re.search(r'(\d+) checks, bad (\d+)', out)
    check(m is not None and m[2] == '0', f'zdom concrete-vs-abstract: {out}')


def summaries(an):
    P = an.P

    def S(name):
        return an.S.get(P.labels[name])

    s = S('zxl')
    # zxl: BBC address in HL -> CPC address in HL; keeps A, F (through AF'), BC, E; D = 0 in and out
    check(s is not None and not s['bad'], 'zxl summarised')
    check(s['maydef'] & rbits('H', 'L') == rbits('H', 'L'), f'zxl may change HL ({rstr(s["maydef"])})')
    check(not (s['maydef'] & rbits('A', 'B', 'C', 'E') or s['maydef'] & z80.FL),
          f'zxl preserves A F B C E ({rstr(s["maydef"])})')
    check(s['maydef'] & rbits("A'") != 0, "zxl clobbers A' (its EX AF,AF')")
    check(s['use'] & rbits('H', 'L') == rbits('H', 'L') and not (s['use'] & rbits('A', 'B', 'C', 'E', 'D')),
          f'zxl reads HL only ({rstr(s["use"] & z80.RALL)})')
    s = S('zbit')
    # zbit: HL -> M: S = bit 7, PV = bit 6, Z = (A&M)==0, C kept, A kept
    check(s is not None and not s['bad'], 'zbit summarised')
    check(not (s['maydef'] & RB['A']), f'zbit keeps A ({rstr(s["maydef"])})')
    check(s['use'] & rbits('A', 'H', 'L', 'fC') == rbits('A', 'H', 'L', 'fC'),
          f'zbit reads A, HL and C ({rstr(s["use"] & z80.RALL)})')
    check(s['maydef'] & rbits('fS', 'fZ', 'fPV') == rbits('fS', 'fZ', 'fPV'), 'zbit defines S Z PV')
    s = S('zacc_tsb')
    check(s is not None and not s['bad'] and not (s['maydef'] & (RB['A'] | z80.FL)),
          f'zacc_tsb keeps A and F (PUSH AF / POP AF) ({rstr(s["maydef"])})')
    s = S('zfw')
    check(s is not None and not s['bad'] and not (s['maydef'] & (rbits('A', 'B', 'C') | z80.FL)),
          f"zfw keeps A F BC, clobbers AF' ({rstr(s['maydef'])})")
    check(s['mw'] == an.MALL, 'zfw may write anywhere (a pointer store)')
    # liveness at a known point: in zxl, after LD D,(HL) the old D is dead; HL live at entry
    k = P.labels['zxl']
    check(an.live_in[k] & rbits('H', 'L') == rbits('H', 'L'), 'HL live into zxl')
    # far-call thunk model
    th = [k for k, (kind, t) in an.T.items() if kind == 'F']
    check(len(th) > 0, f'{len(an.T)} far-call thunks resolved to their targets')
    # interrupts preserve every register
    check(an.isr_clob == 0, f'interrupt handlers preserve all registers ({rstr(an.isr_clob)})')


def model_checks(P, F):
    check(P.decode_mismatch == 0, f'decoded bytes agree with the listing ({P.decode_mismatch} mismatches)')
    no = [i for i in P.order if i.origin is None]
    check(not no, f'every instruction has an origin ({len(no)} without)')
    if F.ok:
        hot = sorted(P.order, key=lambda i: -F.nops_iter(i))[:200]
        check(all(i.origin and i.origin[0] != '?' for i in hot), 'the 200 hottest instructions all have an origin: '
              + str(dict(collections.Counter(i.origin[0] for i in hot))))


FB = {'fS': 0x80, 'fZ': 0x40, 'fH': 0x10, 'fPV': 0x04, 'fN': 0x02, 'fC': 0x01}


def trace_check(an, path, limit=None):
    P = an.P
    n = bad = unreached = skipped = inf = 0
    badk = collections.Counter(); bad_ex = {}
    unr = collections.Counter()
    rx = re.compile(r'T ([0-9a-f]{4}) c([0-9a-f]{2}) a([0-9a-f]{2}) f([0-9a-f]{2}) bc([0-9a-f]{4}) de([0-9a-f]{4}) hl([0-9a-f]{4})')
    for ln in open(path):
        m = rx.match(ln)
        if not m:
            continue
        pc = int(m[1], 16); cfg = int(m[2], 16)
        sp = ((cfg >> 3) & 7) if pc >= 0xC000 else -1
        key = (sp, pc)
        i = P.ins.get(key)
        if i is None:
            skipped += 1               # the second byte of a prefixed instruction, or data
            continue
        n += 1
        if limit and n > limit:
            break
        st = an.fin.get(key)
        if st is None:
            unreached += 1; unr[key] += 1
            continue
        a = int(m[3], 16); f = int(m[4], 16); bc = int(m[5], 16); de = int(m[6], 16); hl = int(m[7], 16)
        vals = dict(A=a, B=bc >> 8, C=bc & 255, D=de >> 8, E=de & 255, H=hl >> 8, L=hl & 255)
        for r, v in vals.items():
            if st.r[r] != dom.TOP:
                inf += 1
            if not dom.contains(st.r[r], v):
                bad += 1; badk[(key, r)] += 1
                bad_ex.setdefault((key, r), (v, dom.fmt(st.r[r])))
        for fl, b in FB.items():
            kv = st.f[fl]
            if kv is not None:
                inf += 1
            if kv is not None and kv != (1 if f & b else 0):
                bad += 1; badk[(key, fl)] += 1
                bad_ex.setdefault((key, fl), (1 if f & b else 0, kv))
    check(bad == 0, f'trace {os.path.basename(path)}: {n} instructions checked, {bad} register/flag values outside '
          f'the forward state ({len(badk)} sites); {inf} of the checked values were narrower than anything')
    for (k, r), c in badk.most_common(12):
        i = P.ins[k]
        print(f'      line {i.line} {i.text} {r}: concrete {bad_ex[(k, r)][0]} vs {bad_ex[(k, r)][1]} ({c}x) '
              f'{model.origin_str(i)}')
    exp = [k for k in unr if not _via_unresolved(an, k)]
    check(not exp, f'trace: {len(unr)} executed instructions have no forward state; {len(exp)} of them are not '
          f'explained by unresolved control')
    for k in exp[:8]:
        print(f'      line {P.ins[k].line} {P.ins[k].text}')


def _via_unresolved(an, k):
    """reachable (backwards, over predecessors) only from code with no state or unresolved exits"""
    P = an.P
    seen = {k}; st = [k]
    while st:
        x = st.pop()
        if x in an.entries and x in an.fin:
            return False
        for (p, e) in an.pred.get(x, []):
            if p in an.fin and p not in an.unk:
                return False
            if p not in seen:
                seen.add(p); st.append(p)
    return True


def xseg_synthetic(an, F):
    """the cross-segment check flags a store from one segment to a label of another (a store's text is
    rewritten in memory to name such a label; nothing is written to disk)"""
    import findings
    P = an.P
    seglab = next((n for n, k in P.labels.items() if k[0] == 1 and k[1] >= 0xC000 and k not in P.ins), None)
    i = next((i for i in P.order if i.space == 0 and i.mn == 'LD' and i.ops[1] == 'A'
              and isinstance(i.ops[0], tuple) and i.ops[0][1] is None), None)
    if seglab is None or i is None:
        check(False, 'xseg synthetic: no candidate'); return
    old_t, old_ops = i.text, i.ops
    i.text = f'LD ({seglab}),A'
    i.ops = [('m', None, P.labels[seglab][1]), 'A']
    try:
        fs = [f for f in findings.find(an, F) if f['cat'] == 'xseg_store' and f['line'] == i.line]
    finally:
        i.text, i.ops = old_t, old_ops
    check(len(fs) == 1, f'cross-segment check flags a segment-0 store to {seglab} (segment 1): {fs[0]["detail"] if fs else "-"}')


def main():
    zdom_test()
    P = model.load(quiet=True)
    an = analysis.Analysis(P, quiet=True)
    F = prof.Prof(P)
    model_checks(P, F)
    summaries(an)
    xseg_synthetic(an, F)
    for t in sys.argv[1:]:
        trace_check(an, t)
    print('\nSELFTEST', 'PASS' if not FAIL else f'FAIL ({len(FAIL)})')


if __name__ == '__main__':
    main()
