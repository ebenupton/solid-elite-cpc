#!/usr/bin/env python3
"""farcheck.py: static check of the linked build for code that only works while a call is near.

    python3 tools/farcheck.py [-v]        the far sites of this link (ELITE_ROOT = the tree; build/out; ~90 s)
    python3 tools/farcheck.py --all       also every near hand-written @C/@J, as if a layout made it far
    python3 tools/farcheck.py --why LABEL REG...   where routine LABEL reads REG before writing it

A call or jump that the link makes far goes through a thunk (link.py / link_tail.py / src/zfar.asm):

    kind  site form                                   entry: callee sees     return: caller sees
    G     CALL/JP G<s>_t, LD HL,t : CALL/JP zc<s>_<k>  HL = t, B' C' changed  B' C' changed (zret<s>); HL, A, F,
          or kzt<s>_<k> (shared tails kzg..)                                  BC, DE, AF' = the callee's
    D     CALL/JP zd<s>_t (row-31 direct thunk)        B' C' changed          B' C' changed
    F     CALL F_t (global thunk, fixed code; LOW/HIGH HL = t, A' F' B' C'    HL, A' F', B' C' changed
          of a routine address; ztt170)                changed, one more stack word
    X     LD HL,t : JP zfN<k> (@JX)                   HL = t, B' C' changed  (no frame)

A, F (the flags), BC and DE pass both ways unchanged through every thunk, so flags are never the problem;
HL, the shadow AF' and BC' are.  Using tools/z80flow's liveness (registers, the six flags, A' F' B'..L'),
callee summaries (what a routine reads before writing, what it always defines) and its CFG, with the
far-call sites above modelled as calls to their targets, farcheck reports:

  ENTRY  a far site whose callee reads HL, A'/F' or B'/C' (by kind) before writing it: the caller's value
         is lost (HL = the target address);
  AFTER  a far CALL whose caller reads, after the return, HL (F; for G: unless the callee always sets HL),
         A'/F' (F) or B'/C' (all kinds) that the thunk changed: a value kept across the call, or one the
         callee returns there through the global thunk;
  TAIL   the same for a far tail jump (JP thunk): what the routine's own callers read after it returns;
  XSEG   a direct load/store/jump/address-of naming a label in another segment's &C000-&FFFF (the pair
         sites' LD HL,t and the row-31 thunks excluded: they map the segment);
  UNK    (-v) far sites whose callee has no summary (stack games, unresolved exits): their ENTRY check
         walks the paths from the entry instead, up to what it cannot see.
Code the analysis cannot see into is taken to follow the port's convention (HL and the shadow set dead).

A finding names the site (elite.asm line, the routine it is in, its origin in tools/ovr.d) and the callee.
Each needs a look: the liveness is conservative (a path the code never takes still counts).  The check is
for this layout; other layouts make other sites far: run it after any change to the partition (link.py
prints the far-call sites it made) and before merging.  A clean result means: for every call that is far
in this build, nothing kept or passed in HL/AF'/BC' across it.  --all makes the check (nearly) layout-proof:
near @C sites carry link.py's ;@Cn comment, near @J sites their zj<n> label; a site no split point separates
from its target (same piece) is skipped.  The rule (HACKING.md): never keep or pass a value in HL, AF' or BC'
across @C/@J (nor assume H = 0 from the caller), never return one in HL from a routine reached by @C.
"""
import sys, os, re, collections
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'z80flow'))
import model, analysis, z80
from z80 import RB, rbits
from analysis import SLOTALL, rstr

HL = rbits('HL')
AFS = rbits("AF'")
BCS = rbits("B'", "C'")
ENTRY = {'G': HL | BCS, 'D': BCS, 'F': HL | AFS | BCS, 'X': HL | BCS}
CONVFREE = HL | AFS | rbits("B'", "C'", "D'", "E'", "H'", "L'")
EXIT_ALWAYS = {'G': BCS, 'D': BCS, 'F': HL | AFS | BCS, 'X': BCS}
ALLSITES = '--all' in sys.argv
_THK = re.compile(r'^(zd\d+_|zc\d+_\d+|kzt\d+_\d+|kzg\d+_\d+_\d+|zfN\d+|zret\d+|G\d+_|F_|zfarS\d+|zjphl$)')


class FarAnalysis(analysis.Analysis):
    """z80flow's analysis with every far-call form of the current link modelled as a call to its target"""

    def _thunks(self):
        super()._thunks()
        P = self.P
        self.far = {}            # site key -> (kind, target key, target name, is_jump)
        self.pair_lines = set()  # LD HL,t lines of pair sites (not an address taken)
        self.thunk_body = set()  # instruction keys inside the row-31 / pair thunks
        self.hypo = set()        # --all: near @C/@J sites checked as if far
        prev = None
        for i in P.order:
            m = re.match(r'^(CALL|JP)\s+(?:(\w+)\s*,\s*)?(\w+)$', i.text)
            if m and i.mn in ('CALL', 'JP'):
                cc, tn = m[2], m[3]
                kind = t = None
                md = re.match(r'^zd\d+_(\w+)$', tn)
                if md:
                    kind, t = 'D', md[1]
                elif re.match(r'^(zc\d+_\d+|kzt\d+_\d+|zfN\d+)$', tn) and prev is not None \
                        and prev.line == i.line - 1 and re.match(r'^LD HL,(\w+)$', prev.text):
                    kind, t = ('X' if tn.startswith('zfN') else 'G'), re.match(r'^LD HL,(\w+)$', prev.text)[1]
                    self.pair_lines.add(prev.line)
                elif re.match(r'^G\d+_', tn) or tn.startswith('F_'):
                    kind, t = ('F' if tn.startswith('F_') else 'G'), re.sub(r'^(G\d+_|F_)', '', tn)
                if kind and t in P.labels and P.labels[t] in P.ins:
                    self.far[i.key] = (kind, P.labels[t], t, i.mn == 'JP')
            # --all: every hand-written @C (link.py's ;@Cn line before a near one) and @J (its zj<n> label) as if
            # this layout had made it far (kind G: HL = the target, B' C' changed)
            if ALLSITES and i.key not in self.far:
                m = re.match(r'^(CALL|JP|JR)\s+(?:(\w+)\s*,\s*)?(\w+)$', i.text)
                near_c = i.mn == 'CALL' and i.line >= 2 and P.asm[i.line - 2].strip() == ';@Cn'
                near_j = i.mn in ('JP', 'JR') and any(re.fullmatch(r'zj\d+', l) for l in i.labels)
                if m and (near_c or near_j) and m[3] in P.labels and P.labels[m[3]] in P.ins \
                        and P.labels[m[3]][0] >= 0 and i.space >= 0 and self._splittable(i, P.ins[P.labels[m[3]]]):
                    self.far[i.key] = ('G', P.labels[m[3]], m[3], i.mn != 'CALL')
                    self.hypo.add(i.key)
            prev = i
        # thunk bodies: from a thunk label to its RET / JP
        inb = False
        for i in P.order:
            if any(_THK.match(l) for l in i.labels):
                inb = True
            if inb:
                self.thunk_body.add(i.key)
                if i.mn in ('RET', 'JP') and not i.cc:
                    inb = False
        # the analysis's own thunk map (F_/G_ labels -> target): kinds come from self.far instead
        self.notes.append(f'farcheck: {len(self.far)} far sites modelled')

    def _splittable(self, i, j):
        """can link.py put a split point between site i and target j (both in segment code)?  A piece ends after
        RET, an unconditional JP or an unconditional @J (a zj<n> JP/JR) followed by a label: if no such
        instruction lies between them in one block, they share a piece and the jump is never far."""
        P = self.P
        if i.space != j.space or P.space_of_line(i.line)[1] != P.space_of_line(j.line)[1]:
            return True
        a, b = sorted((i.idx, j.idx))
        for x in range(a, b):
            k = P.order[x]
            if k is i:
                continue
            if (k.mn == 'RET' and not k.cc) or (k.mn == 'JP' and not k.cc) or \
                    (k.mn == 'JR' and not k.cc and any(re.fullmatch(r'zj\d+', l) for l in k.labels)):
                if P.order[x + 1].labels:
                    return True
        return False

    def _cfg(self):
        super()._cfg()
        P = self.P
        for k, (kind, t, tn, jp) in self.far.items():
            i = P.ins[k]
            nxt = (i.space, (i.addr + i.n) & 0xFFFF)
            self.unk.pop(k, None)
            self.call[k] = (kind, t)
            if jp:
                self.tail[k] = (kind, t)
                self.ret.add(k)
                self.succ[k] = [(nxt, ('cc', i.cc, False))] if i.cc and nxt in P.ins else []
            else:
                self.tail.pop(k, None)
                self.succ[k] = [(nxt, ('cc', i.cc, False) if i.cc else None)] if nxt in P.ins else []
        # rt.asm zixc/zicol take an inline byte after the CALL (A = it, stored at &10/&11; HL kept): the call
        # returns past the byte
        self.inl = {}
        for nm, addr in (('zixc', 0x10), ('zicol', 0x11)):
            t = P.labels.get(nm)
            if t is None:
                continue
            for i in P.order:
                if i.mn == 'CALL' and not i.cc and re.match(rf'^CALL\s+{nm}$', i.text):
                    nxt = (i.space, (i.addr + i.n + 1) & 0xFFFF)
                    if nxt in P.ins:
                        self.unk.pop(i.key, None)
                        self.call[i.key] = ('inl', t)
                        self.inl[i.key] = addr
                        self.succ[i.key] = [(nxt, None)]
        for k in self.thunk_body:
            if k in self.call and k not in self.far:
                self.call[k] = ('bad', None)
            if k in self.tail and k not in self.far:
                del self.tail[k]
        self.pred = collections.defaultdict(list)
        for k, S in self.succ.items():
            for (t, e) in S:
                self.pred[t].append((k, e))

    def _address_taken(self):
        P = self.P
        saved = {}
        for n in self.pair_lines:          # hide the pair sites' LD HL,t (modelled as part of the call)
            saved[n] = P.asm[n - 1]; P.asm[n - 1] = ''
        try:
            return super()._address_taken()
        finally:
            for n, s in saved.items():
                P.asm[n - 1] = s

    # What z80flow cannot see into (a callee with stack games or an unresolved exit, a return into an unknown
    # context) it takes to read everything, which would put HL and the shadow set in every caller's summary.
    # farcheck takes such code to follow the port's convention instead (HACKING.md: HL scratch, never live between
    # 6502 instructions; AF', BC' free): everything else live, not HL, AF', BC', DE', HL'.  The sites whose own
    # callee is unknown are listed as UNK (-v).
    def _summaries(self):
        a = self.ALL
        self.ALL = a & ~CONVFREE
        try:
            super()._summaries()
        finally:
            self.ALL = a

    def _liveness(self):
        a = self.ALL
        self.ALL = a & ~CONVFREE
        try:
            super()._liveness()
        finally:
            self.ALL = a

    def xfer(self, i, out, summ=False):
        # x6z's PHA is LD H,A : PUSH HL (the 6502 stack byte is H; L is whatever it was): where z80flow has no
        # stack model for the routine, a PUSH HL would make L live, so every caller of a routine that pushes A
        # would seem to pass L.  Take PUSH HL to read H only there.
        lin = super().xfer(i, out, summ)
        if i.mn == 'PUSH' and i.ops and i.ops[0] == 'HL' and self.height.get(i.key) is None and not (out & RB['L']):
            lin &= ~RB['L']
        return lin

    def thunk_eff(self, kind):
        clob = ENTRY.get(kind, ENTRY['F']) | EXIT_ALWAYS.get(kind, EXIT_ALWAYS['F'])
        mr = self.mb(self.zcfg) | self.mb(self.zxs)
        mw = self.mb(self.zcfg)
        return clob, mr, mw

    def callee_eff(self, k):
        c = self.call.get(k)
        if c is None:
            return None
        kind, t = c
        if t is None or kind == 'bad':
            return self.BAD
        if kind == 'inl':
            m = self.mb(self.inl[k])
            return dict(use=0, mustdef=RB['A'], maydef=RB['A'], mr=0, mw=m, mwm=m, bad=False)
        s = self.S.get(t)
        if s is None:
            return self.BAD
        if kind in ENTRY and not s['bad']:
            clob, mr, mw = self.thunk_eff(kind)
            # entry clobbers hide the callee's reads from the caller; exit clobbers are defined after
            md = s['mustdef'] | EXIT_ALWAYS[kind]
            if kind == 'G' or kind == 'X':
                md |= HL & ~s['maydef']          # HL passes an HL-preserving callee as the target address
            return dict(use=s['use'] & ~ENTRY[kind], mustdef=md, maydef=s['maydef'] | clob,
                        mr=s['mr'] | mr, mw=s['mw'] | mw, mwm=s['mwm'] | mw, bad=False)
        return s


def where(P, i):
    lab = model.nearest_label(P, i)
    lab = f'{lab[0]}+{lab[1]}' if isinstance(lab, tuple) else lab
    return f'line {i.line} [{lab}] `{i.text}` ({model.origin_str(i)})'


def main():
    verbose = '-v' in sys.argv
    P = model.load(quiet=True)
    an = FarAnalysis(P, quiet=True)
    if '--why' in sys.argv:
        a = sys.argv[sys.argv.index('--why') + 1:]
        for ln in why(an, P.labels[a[0]], rbits(*a[1:]))[:60]:
            print(ln)
        return 0
    out = collections.defaultdict(list)
    unk = []
    for k, (kind, t, tn, jp) in sorted(an.far.items(), key=lambda x: P.ins[x[0]].line):
        i = P.ins[k]
        tag = ' near now' if k in an.hypo else ''
        if k in an.thunk_body:
            continue
        s = an.S.get(t)
        if s is None or s['bad']:
            # no summary (stack games, an unresolved exit somewhere in it): walk the paths from the entry instead,
            # up to whatever it cannot see (taken to follow the convention)
            unk.append(f'{where(P, i)} -> {tn} ({kind}{tag}): {an.sum_why.get(t) or "no summary"} (entry walked)')
            rd = why(an, t, ENTRY[kind], unknown_stop=True)
            if rd:
                out['ENTRY'].append(f'{where(P, i)} -> {tn} ({kind}{tag}): the callee reads on entry: ' + '; '.join(x.strip() for x in rd[:3]))
            s = dict(mustdef=0)
        else:
            bad = s['use'] & ENTRY[kind]
            if bad:
                out['ENTRY'].append(f'{where(P, i)} -> {tn} ({kind}{tag}): the callee reads {rstr(bad)} on entry')
        ex = EXIT_ALWAYS[kind]
        if kind in ('G', 'X'):
            ex |= HL & ~s['mustdef']
        if jp:
            rl = 0
            for e in an.ctx.get(k, ()):
                rl |= an.retlive.get(e, an.ALL & ~SLOTALL & ~CONVFREE)
            if not an.ctx.get(k):
                rl = an.ALL & ~SLOTALL & ~CONVFREE
            lv, cat = rl, 'TAIL'
        else:
            lv, cat = an.live_out.get(k, 0), 'AFTER'
        bad = lv & ex
        if bad:
            out[cat].append(f'{where(P, i)} -> {tn} ({kind}{tag}): {rstr(bad)} read after the return')
    # cross-segment direct references
    idre = re.compile(r'[A-Za-z_]\w*')
    for i in P.order:
        if i.key in an.thunk_body or i.line in an.pair_lines or i.key in an.far:
            continue
        if i.origin and i.origin[0] in ('rt', 'thunk'):
            continue
        nx = P.line_ins.get(i.line + 1)
        if nx is not None and re.match(r'^CALL\s+(zw\d+_\d+|zfw)$', nx.text):
            continue                        # LD HL,label : CALL zw<s>_<k> (a cross-segment code store: maps k)
        words = idre.findall(i.text.split(None, 1)[1] if ' ' in i.text else '')
        for w in words:
            key = P.labels.get(w)
            if key is None or key[0] < 0 or key[1] < 0xC000 or key[0] == i.space:
                continue
            out['XSEG'].append(f'{where(P, i)}: names {w} in segment {key[0]} from '
                               f'{"fixed code" if i.space < 0 else "segment %d" % i.space}')
    n = sum(len(v) for v in out.values())
    print(f'farcheck: {len(an.far)} far sites{" (" + str(len(an.hypo)) + " of them near @C/@J checked as if far: --all)" if an.hypo else ""} ({collections.Counter(v[0] for v in an.far.values())}); '
          f'{n} findings; {len(unk)} sites unchecked (callee without a summary)')
    for cat in ('ENTRY', 'AFTER', 'TAIL', 'XSEG'):
        if out[cat]:
            print(f'\n## {cat} ({len(out[cat])})')
            for s in out[cat]:
                print('- ' + s)
    if verbose and unk:
        print(f'\n## UNK ({len(unk)})')
        for s in unk:
            print('- ' + s)
    return 1 if n else 0


def why(an, t, bits, depth=0, seen=None, unknown_stop=False):
    """where routine t first reads one of bits (on a path from its entry that does not define it first)"""
    P = an.P
    seen = set() if seen is None else seen
    res = []
    st = [(t, bits)]; vis = set()
    while st:
        k, b = st.pop()
        if (k, b) in vis or not b:
            continue
        vis.add((k, b))
        i = P.ins[k]
        c = an.call.get(k)
        if c is not None:
            e = an.callee_eff(k)
            if e['use'] & b:
                nm = model.name_of(P, *c[1]) if c[1] else '?'
                res.append(f'{"  " * depth}line {i.line} `{i.text}` calls ({c[0]}) {nm} reading {rstr(e["use"] & b)}')
                if c[1] is not None and c[1] not in seen and depth < 8:
                    seen.add(c[1]); res += why(an, c[1], e['use'] & b, depth + 1, seen, unknown_stop)
                continue
            if k in an.tail:
                continue
            b &= ~e['mustdef']
        else:
            if i.mn == 'EXX':
                b = analysis.swap_bits(b, analysis.EXXP)
            elif i.mn == 'EX' and i.ops == ['AF', "AF'"]:
                b = analysis.swap_bits(b, analysis.EXAF)
            else:
                u, d = z80.effects(i)
                if i.mn == 'PUSH' and i.ops and i.ops[0] == 'HL':
                    u &= ~RB['L']               # x6z's PHA: LD H,A : PUSH HL (the 6502 byte is H)
                if u & b:
                    res.append(f'{"  " * depth}line {i.line} `{i.text}` reads {rstr(u & b)}')
                    continue
                b &= ~d
            if k in an.unk:
                if not unknown_stop:
                    res.append(f'{"  " * depth}line {i.line} `{i.text}`: unresolved ({an.unk[k]})')
                continue
        for (s2, _) in an.succ.get(k, ()):
            st.append((s2, b))
    return res


if __name__ == '__main__':
    sys.exit(main())
