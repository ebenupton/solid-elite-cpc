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
  PTR    a call or jump that passes, in a register, the high byte of a label in &C000-&FFFF (segment code or
         data: an immediate LD rr,label / LD r,HIGH label, or derived from one) to code that dereferences it after
         a far site (the site itself, or one inside the callee: czosc pushed E C, @C'd, popped, @C'd DOSCLI), the
         label not in that far target's segment (--all: not named by the target itself): another segment's bytes
         are read (DOSCLI's OSCLI block, NOTES.md "Warm flight code for size");
  UNK    (-v) far sites whose callee has no summary (stack games, unresolved exits): their ENTRY check
         walks the paths from the entry instead, up to what it cannot see.
Code the analysis cannot see into is taken to follow the port's convention (HL and the shadow set dead).

A finding names the site (elite.asm line, the routine it is in, its origin in tools/ovr.d) and the callee.
Each needs a look: the liveness is conservative (a path the code never takes still counts).  The check is
for this layout; other layouts make other sites far: run it after any change to the partition (link.py
prints the far-call sites it made) and before merging.  A clean result means: for every call that is far
in this build, nothing kept or passed in HL/AF'/BC' across it.  --all makes the check (nearly) layout-proof:
near @C sites carry link.py's ;@Cn comment, near @J sites their zj<n> label; a site no split point separates
from its target (same piece), or into the runtime or thunks, is skipped; sites between code in fixed RAM now are
included (other layouts put other units there).  The rule (HACKING.md): never keep or pass a value in HL, AF' or BC'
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
            # this layout had made it far (kind G: HL = the target, B' C' changed); also those between code in fixed
            # RAM now (link.py picks the fixed code units per layout), not into the runtime or the thunks
            if ALLSITES and i.key not in self.far:
                m = re.match(r'^(CALL|JP|JR)\s+(?:(\w+)\s*,\s*)?(\w+)$', i.text)
                near_c = i.mn == 'CALL' and i.line >= 2 and P.asm[i.line - 2].strip() == ';@Cn'
                near_j = i.mn in ('JP', 'JR') and any(re.fullmatch(r'zj\d+', l) for l in i.labels)
                j = P.ins.get(P.labels.get(m[3])) if m else None
                if (near_c or near_j) and j is not None and not (j.origin and j.origin[0] in ('rt', 'thunk')) \
                        and self._splittable(i, j):
                    self.far[i.key] = ('G', j.key, m[3], i.mn != 'CALL')
                    self.hypo.add(i.key)
            prev = i
        # thunk bodies: from a thunk label to its RET / JP / JR (a G thunk ends LD HL,t : JR kzg<s>_<k>_<n>, its
        # shared tail: without the JR the body ran on into the routine the link put after the last thunk, whose
        # calls then counted as unknown)
        inb = False
        for i in P.order:
            if any(_THK.match(l) for l in i.labels):
                inb = True
            if inb:
                self.thunk_body.add(i.key)
                if i.mn in ('RET', 'JP', 'JR') and not i.cc:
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


# ---------------------------------------------------------------- PTR: segment addresses passed in registers
# A far site maps the target's segment over the caller's, so an address in &C000-&FFFF that the caller hands over in
# a register (its own segment's data or code, named by a label) means other bytes to the callee.  DOSCLI read its
# OSCLI command through E C = the address of a parameter block in czosc's callers' segment; in a layout that put
# DOSCLI in another segment it read that segment's bytes.  Two taint analyses over the CFG, per register byte:
#   caller  the (label, hi/lo) of the immediate label addresses a byte was loaded from or derived from (LD rr,label,
#           LD r,HIGH/LOW label; then LD r,r', ALU, INC/ADD rr.., EX, EXX, PUSH/POP within the routine; a call
#           keeps what its callee does not change);
#   callee  the entry registers a byte derives from; those that reach the high byte of an address the routine
#           dereferences ((rr), (IX+d), LDIR/CPIR/OTIR.., RLD, JP (HL)), itself or in what it calls or jumps to,
#           are the routine's pointer inputs.
# A far site is reported when a register carrying the high byte of such a label is a pointer input of its target
# and the label is not with the target: in another segment than the target in this layout; under --all (layout-
# proof) unless the target names the label itself (then link.py puts the data with it, or XSEG reports it).
# HL at G/X/F sites is the thunk's (the target address).  Labels below &C000 (fixed RAM) are never reported.
T8 = ['A', 'B', 'C', 'D', 'E', 'H', 'L', 'IXH', 'IXL', 'IYH', 'IYL', "A'", "B'", "C'", "D'", "E'", "H'", "L'"]
PR = {'BC': ('B', 'C'), 'DE': ('D', 'E'), 'HL': ('H', 'L'), 'IX': ('IXH', 'IXL'), 'IY': ('IYH', 'IYL'),
      'AF': ('A', None), "AF'": ("A'", None)}
EMPTY = frozenset()
_MEMIMPL = {m: ('HL', 'DE') for m in ('LDI', 'LDD', 'LDIR', 'LDDR')}
_MEMIMPL.update({m: ('HL',) for m in ('CPI', 'CPD', 'CPIR', 'CPDR', 'INI', 'IND', 'INIR', 'INDR', 'OUTI', 'OUTD',
                                      'OTIR', 'OTDR', 'RLD', 'RRD')})
_IDRE = re.compile(r'[A-Za-z_]\w*')


class TState:
    __slots__ = ('r', 'stk')

    def __init__(s, r=None, stk=()):
        s.r = r if r is not None else {}
        s.stk = stk                     # tuple of (hi taint, lo taint) pushed in this routine, top last; None = unknown

    def get(s, n):
        return s.r.get(n, EMPTY)

    def copy(s):
        return TState(dict(s.r), s.stk)

    def join(s, o):
        """s |= o; True if s changed"""
        ch = False
        for n, v in o.r.items():
            w = s.r.get(n, EMPTY)
            if not v <= w:
                s.r[n] = w | v; ch = True
        if s.stk != o.stk:
            if s.stk is not None and o.stk is not None:
                m = min(len(s.stk), len(o.stk))     # aligned at the top (what a routine entered by JP pushes)
                ns = tuple((a | c, b | d) for (a, b), (c, d) in zip(s.stk[len(s.stk) - m:], o.stk[len(o.stk) - m:]))
            else:
                ns = None
            if ns != s.stk:
                s.stk = ns; ch = True
        return ch


def _addr_regs(i):
    """the register pairs i dereferences"""
    return [o[1] for o in i.ops if isinstance(o, tuple) and o[0] == 'm' and o[1] not in (None, 'SP')] + \
        list(_MEMIMPL.get(i.mn, ()))


def t_step(i, st, src=None):
    """the taint after instruction i (not a call or return).  src(i): {reg: taint} an immediate defines, or None"""
    mn = i.mn
    s = st.copy()
    r = s.r
    if mn == 'EX':
        a, b = i.ops
        if a == 'DE' and b == 'HL':
            r['D'], r['H'], r['E'], r['L'] = st.get('H'), st.get('D'), st.get('L'), st.get('E')
        elif a == 'AF':
            r['A'], r["A'"] = st.get("A'"), st.get('A')
        elif isinstance(a, tuple):                 # EX (SP),HL/IX/IY
            h, l = PR[b]
            if s.stk:
                th, tl = s.stk[-1]
                s.stk = s.stk[:-1] + ((st.get(h), st.get(l)),)
                r[h], r[l] = th, tl
            else:
                r[h] = r[l] = EMPTY
        return s
    if mn == 'EXX':
        for x in 'BCDEHL':
            r[x], r[x + "'"] = st.get(x + "'"), st.get(x)
        return s
    if mn == 'PUSH':
        h, l = PR[i.ops[0]]
        if s.stk is not None:
            s.stk = (s.stk + ((st.get(h), st.get(l) if l else EMPTY),))[-8:]
        return s
    if mn == 'POP':
        h, l = PR[i.ops[0]]
        th = tl = EMPTY
        if s.stk:
            th, tl = s.stk[-1]; s.stk = s.stk[:-1]
        r[h] = th
        if l:
            r[l] = tl
        return s
    if mn in _MEMIMPL:
        return s                                   # LDIR, CPI, OTIR, RLD..: each pair steps from its own value
    use, dfn = z80.effects(i)
    defs = [n for n in T8 if dfn & RB[n]]
    if not defs:
        return s
    imm = src(i) if src else None
    if imm is not None:
        for n in defs:
            r[n] = imm.get(n, EMPTY)
        return s
    v = EMPTY
    if not any(rw == 'r' for rw, _, _ in z80.mem_ops(i)):
        for n in T8:
            if use & RB[n]:
                v = v | st.get(n)
    elif mn != 'LD':                               # ALU/shift on (HL): the result derives from A, not the address
        for n in defs:
            if use & RB[n]:
                v = v | st.get(n)
    for n in defs:
        r[n] = v
    return s


class PtrCheck:
    """inputs(t): {entry register: contexts} for the registers of routine t whose value reaches the high byte of an
    address dereferenced while another segment is mapped: a context is (far site, its target) of the far hop (in t
    or in what it calls) after which the dereference happens.  A dereference in t's own mapping counts only once a
    far site maps another segment over it (at t's callers)."""

    def __init__(self, an):
        self.an = an
        self.P = an.P
        self.memo = {}
        self.busy = set()

    def through(self, k):
        """(contexts by callee register as seen from the site k, registers the call may change)"""
        an = self.an
        c = an.call.get(k)
        e = an.callee_eff(k)
        md = e['maydef'] if e else z80.RALL
        if c is None or c[1] is None or c[0] in ('bad', 'inl'):
            return {}, md
        kind, t = c
        own, ctx, names = self.inputs(t)
        far = k in an.far or kind in ('G', 'X', 'F', 'D')
        out = {}
        for n, cs in ctx.items():
            out[n] = set(cs)
        if far:
            for n in own:
                out.setdefault(n, set()).add((k, t))
            if kind in ('G', 'X', 'F') or k in an.far and an.far[k][0] in ('G', 'X', 'F'):
                out.pop('H', None); out.pop('L', None)     # HL = the target address at a pair / global thunk
        return {n: v for n, v in out.items() if v}, md

    def inputs(self, t):
        """(entry registers reaching an address in t's own mapping, {entry register: far contexts}, labels named)"""
        if t in self.memo:
            return self.memo[t]
        if t in self.busy:
            return set(), {}, set()
        self.busy.add(t)
        an, P = self.an, self.P
        st = {t: TState({n: frozenset([n]) for n in T8}, ())}
        work = [t]
        own = set(); ctx = collections.defaultdict(set); names = set()
        while work:
            k = work.pop()
            i = P.ins[k]
            s = st[k]
            names.update(_IDRE.findall(i.text.split(None, 1)[1]) if ' ' in i.text else ())
            for rr in _addr_regs(i):
                own |= s.get(PR[rr][0])
            if k in an.call:
                cx, md = self.through(k)
                for n, cs in cx.items():
                    for r0 in s.get(n):
                        ctx[r0] |= cs
                if an.call[k][1] is not None and an.call[k][1] in self.memo:
                    names |= self.memo[an.call[k][1]][2]
                out = s.copy()
                for n in T8:
                    if md & RB[n]:
                        out.r[n] = EMPTY
            elif k in an.ret or k in an.unk:
                out = s
            else:
                out = t_step(i, s)
            for x, _ in an.succ.get(k, ()):
                if x not in st:
                    st[x] = out.copy(); work.append(x)
                elif st[x].join(out):
                    work.append(x)
        self.busy.discard(t)
        self.memo[t] = (own, dict(ctx), names)
        return self.memo[t]

    def src(self, i):
        """caller analysis: the label taint an immediate load defines (None: not an immediate load)"""
        if i.mn != 'LD' or len(i.ops) != 2 or not isinstance(i.ops[0], str):
            return None
        d, sv = i.ops
        if not (isinstance(sv, tuple) and sv[0] in ('n', 'nn')):
            return None
        if i.line in self.an.pair_lines:
            return {}                            # a pair site's LD HL,t: the thunk's
        expr = i.text.split(',', 1)[1] if ',' in i.text else ''
        labs = [w for w in _IDRE.findall(expr) if w in self.P.labels and self.P.labels[w][0] >= 0
                and model.segwin(self.P.labels[w][1])]
        if not labs:
            return {}
        tag = lambda part: frozenset((w, part) for w in labs)
        u = expr.upper().replace(' ', '')
        if sv[0] == 'nn':
            if d not in PR or not model.segwin(sv[1]):
                return {}
            h, l = PR[d]
            return {h: tag('hi'), l: tag('lo')}
        if 'HIGH' in u or '>>8' in u or '/256' in u:
            return {d: tag('hi')} if sv[1] >= 0xC0 else {}
        if 'LOW' in u or '&255' in u or '&0XFF' in u:
            return {d: tag('lo')}
        return {}

    def caller_states(self):
        """the label taint before every instruction"""
        an, P = self.an, self.P
        # seeded at the entries (no predecessor, or called) with nothing pushed; the rest is reached from them (an
        # empty stack seeded everywhere would cut the pushes short at every join)
        tgt = {c[1] for c in an.call.values() if c[1] is not None}
        work = [i.key for i in P.order if not an.pred.get(i.key) or i.key in tgt]
        st = {k: TState({}, ()) for k in work}
        while work:
            k = work.pop()
            i = P.ins[k]
            s = st[k]
            if k in an.call:
                e = an.callee_eff(k)
                md = e['maydef'] if e else z80.RALL
                out = s.copy()
                for n in T8:
                    if md & RB[n]:
                        out.r[n] = EMPTY
            elif k in an.ret or k in an.unk:
                out = s
            else:
                out = t_step(i, s, self.src)
            for x, _ in an.succ.get(k, ()):
                if x not in st:
                    st[x] = out.copy(); work.append(x)
                elif st[x].join(out):
                    work.append(x)
        return st

    def ok(self, lab, t2):
        """is label lab visible where far target t2 runs?  (this layout: the same segment; --all: t2 names it)"""
        return lab in self.inputs(t2)[2] if ALLSITES else self.P.labels[lab][0] == t2[0]

    def check(self):
        an, P = self.an, self.P
        st = self.caller_states()
        out = []
        for i in P.order:
            k = i.key
            s = st.get(k)
            if k not in an.call or k in an.thunk_body or s is None or not s.r:
                continue
            his = {n: [lab for lab, part in v if part == 'hi'] for n, v in s.r.items()}
            if not any(his.values()):
                continue
            cx, _ = self.through(k)
            hits = []
            for n in sorted(cx, key=T8.index):
                for lab in sorted(his.get(n, ())):
                    for (fk, t2) in sorted(cx[n]):
                        if self.ok(lab, t2):
                            continue
                        fi = P.ins[fk]
                        hop = '' if fk == k else f' through line {fi.line} `{fi.text}`'
                        hits.append(f'{n} = HIGH {lab} (segment {P.labels[lab][0]}), dereferenced in '
                                    f'{model.name_of(P, *t2)} (segment {t2[0]}{", near now" if fk in an.hypo else ""}){hop}')
            if hits:
                c = an.call[k]
                out.append(f'{where(P, i)} -> {model.name_of(P, *c[1])}: ' + '; '.join(dict.fromkeys(hits)))
        return out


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
            if key is None or key[0] < 0 or not model.segwin(key[1]) or key[0] == i.space:
                continue
            out['XSEG'].append(f'{where(P, i)}: names {w} in segment {key[0]} from '
                               f'{"fixed code" if i.space < 0 else "segment %d" % i.space}')
    out['PTR'] = PtrCheck(an).check()
    n = sum(len(v) for v in out.values())
    print(f'farcheck: {len(an.far)} far sites{" (" + str(len(an.hypo)) + " of them near @C/@J checked as if far: --all)" if an.hypo else ""} ({collections.Counter(v[0] for v in an.far.values())}); '
          f'{n} findings; {len(unk)} sites unchecked (callee without a summary)')
    for cat in ('ENTRY', 'AFTER', 'TAIL', 'XSEG', 'PTR'):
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
