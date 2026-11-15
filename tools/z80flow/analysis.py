"""analysis -- CFG, entries, SMC, the interrupt, stack slots, callee summaries, liveness (Z80).

Liveness domain: one Python int per program point:
    bits 0..30          the registers and flags of z80.REGNAMES (A B C D E H L IXH IXL IYH IYL,
                        fS fZ fH fPV fN fC, the shadow set A' F'(6 flags) B'..L', SP)
    bits 31..31+2*NSLOT stack slots: the bytes pushed in the current routine (lo, hi per slot),
                        numbered by the stack height at the PUSH relative to the routine's entry
    bits above          one per memory byte in the UNIVERSE: every byte named by an absolute operand,
                        reached through a pointer the forward pass resolves to one value, read or
                        written by the interrupt, or compared at the main loop (regions.txt)

Soundness rules (unknown means everything live, nothing known):
  * unresolved exits (JP (HL) whose HL the forward pass does not know, a JP/CALL whose operand is
    patched, an opcode patched (SMC), a fall-through into data, HALT) make everything live;
  * RET: the registers, flags and memory any caller of any entry whose body holds the RET reads
    after its CALL (memory flows through returns: a store is dead only if every path overwrites it
    before reading it, across returns, up to the next main-loop iteration, where the compared
    regions are live).  Entries reached other than by a resolved CALL return with everything live;
  * CALL: the callee's summary, computed from its own code; far calls through the thunks
    (F_*, G<k>_*) are calls to their targets plus the thunk's own effects (link_tail.py, rt.asm):
    HL, A', F' and B' clobbered (zfarS: HL = zcfg on return), zcfg written, zcfg/zxs read;
  * a callee with stack games (unbalanced PUSH/POP, LD SP/INC SP/DEC SP/ADD HL,SP, zdrop, an
    unresolved exit, RETI/RETN) reads and clobbers everything;
  * the interrupt (the zirq chain in rt.asm and the game code it calls) may run between any two
    instructions: memory it reads is live everywhere, memory it writes is never known.  Its registers
    are checked to be saved and restored (see notes);
  * stores into code mark the patched instruction (operand: the operand is unknown; opcode: a barrier).
"""
import collections, re, sys
import z80
from z80 import RB, RALL, NREG, FL, rbits, swap_bits, EXAF, EXXP, EXDE
import model, config

NSLOT = 48
SLOT0 = NREG
SLOTALL = ((1 << (2 * NSLOT)) - 1) << SLOT0
MEM0 = NREG + 2 * NSLOT
STACK_LO, STACK_HI = 0x3D00, 0x3DFF        # SP lives in &3D00-&3DFF (zstack = &3E00)
SCREEN_LO, SCREEN_HI = 0x4000, 0x7FFF


def slotbits(s):
    """(lo, hi) bits of slot s"""
    return 1 << (SLOT0 + 2 * s), 1 << (SLOT0 + 2 * s + 1)


def rstr(m):
    """register/flag bits as text"""
    out = []
    for r in ['A', 'B', 'C', 'D', 'E', 'H', 'L', 'IXH', 'IXL', 'IYH', 'IYL']:
        if m & RB[r]:
            out.append(r)
    for p, (h, l) in (('BC', 'BC'), ('DE', 'DE'), ('HL', 'HL'), ('IX', ('IXH', 'IXL')), ('IY', ('IYH', 'IYL'))):
        pass
    fl = ''.join(n for n, f in (('S', 'fS'), ('Z', 'fZ'), ('H', 'fH'), ('V', 'fPV'), ('N', 'fN'), ('C', 'fC')) if m & RB[f])
    if fl:
        out.append('f' + fl)
    sh = [r for r in ["A'", "B'", "C'", "D'", "E'", "H'", "L'"] if m & RB[r]]
    sfl = ''.join(n for n, f in (('S', "fS'"), ('Z', "fZ'"), ('H', "fH'"), ('V', "fPV'"), ('N', "fN'"), ('C', "fC'")) if m & RB[f])
    out += sh
    if sfl:
        out.append("f'" + sfl)
    if m & RB['SP']:
        out.append('SP')
    sl = (m & SLOTALL) >> SLOT0
    if sl == (1 << (2 * NSLOT)) - 1:
        out.append('stk*')
    elif sl:
        ss = []
        for s in range(NSLOT):
            b = (sl >> (2 * s)) & 3
            if b:
                ss.append(f'{s}' + ('' if b == 3 else ('l' if b == 1 else 'h')))
        out.append('stk' + ','.join(ss))
    return ' '.join(out) or '-'


class Analysis:
    def __init__(self, P, quiet=False):
        self.P = P
        self.notes = []
        self.quiet = quiet
        self.T = {}               # thunk entry key -> (kind, target key)
        self.xseg_ctl = set()
        self.hints_used = set()     # (key, target) jumps/calls into another segment's code
        self._thunks()
        self._smc_syntactic()
        self.jp_resolved = {}     # key of JP (HL)/CALL zjphl/CALL zfarS -> target key
        self.ptr_res = {}         # key -> list of (rw, (lo, hi) or None, width) from the forward pass
        self.smc_dyn = set()
        self.jtargets = {}        # patched JP/JR key -> [target keys] (from the values its patches store)
        n0 = len(self.notes)
        self.rounds = 0
        for rnd in range(5):
            del self.notes[n0:]
            self.rounds = rnd + 1
            self._cfg()
            self._entries()
            self._heights()
            self._universe()
            self._isr()
            self._summaries()
            self._isr_regs()
            from forward import run_forward
            self.fin = run_forward(self)
            ch = self._learn()
            if not ch:
                break
        else:
            self.notes.append('the CFG/forward rounds did not settle in 5 rounds (the last forward pass is used)')
        self.notes.append(f'{self.rounds} rounds of CFG + forward (each resolving more patched jumps, pointers, SMC); '
                          f'{len(self.jtargets)} patched jumps resolved to target sets, {len(self.jp_resolved)} indirect '
                          f'jumps/calls resolved')
        n1 = len(self.notes)
        self._summaries()
        del self.notes[n1:]
        self._liveness()

    def hint_range(self, i, reg):
        """config.POINTER_HINTS: an assumed range for a pair the forward pass cannot bound"""
        o = i.origin
        if not o or o[0] != 'ovr':
            return None
        for (mp, a), r, lab, lo, hi in config.POINTER_HINTS:
            if (o[3], o[4]) == (mp, a) and r == reg and lab in self.P.symval:
                v = self.P.symval[lab]
                self.hints_used.add((mp, a, r, lab))
                return (v + lo, v + hi)
        return None

    def log(self, *a):
        if not self.quiet:
            print(*a, file=sys.stderr)

    # ------------------------------------------------------------ thunks
    def _thunks(self):
        P = self.P
        for name, key in P.labels.items():
            m = re.match(r'^(F_|G(\d+)_)(\w+)$', name)
            if not m or key not in P.ins:
                continue
            t = P.labels.get(m[3])
            if t is None or t not in P.ins:
                continue
            self.T[key] = ('F' if m[1] == 'F_' else 'G', t)
        self.zfw = P.labels.get('zfw')
        self.zdrop = P.labels.get('zdrop')
        self.zjphl = P.labels.get('zjphl')
        self.zfarS = {P.labels[n]: int(n[5:]) for n in P.labels if re.fullmatch(r'zfarS\d+', n)}
        self.zcfg = P.symval.get('zcfg'); self.zxs = P.symval.get('zxs'); self.zfws = P.symval.get('zfws')
        self.notes.append(f'{len(self.T)} far-call thunks modelled as calls to their targets')

    def resolve(self, i, a):
        """key of the code at address a as seen from instruction i (None: ambiguous / not code).
        A &C000+ target named by a label in the source text resolves to that label's segment
        (fixed code such as zirqcall maps it first); a segment's code otherwise sees its own."""
        if a >= 0xC000:
            m = re.search(r'([A-Za-z_]\w*)\s*$', i.text)
            if m and i.mn in ('JP', 'JR', 'DJNZ', 'CALL', 'RST'):
                key = self.P.labels.get(m[1])
                if key is not None and key[1] == a and key[0] >= 0:
                    if i.space >= 0 and key[0] != i.space:
                        self.xseg_ctl.add((i.key, key))
                    return key
            if i.space < 0:
                return None
            return (i.space, a)
        return (-1, a)

    # ------------------------------------------------------------ SMC (syntactic part)
    def _mark(self, key, why, storer=None, part=0):
        c = self.P.cover.get(key)
        if c is None:
            return False
        j, off = c
        if storer is not None:
            rec = (storer, off, part)
            L = self.patches.setdefault(j.key, [])
            if rec not in L:
                L.append(rec)
        elif off in j.opnd:
            self.patches.setdefault(j.key, []).append((None, off, 0))
        if off in j.opnd:
            if not j.smc_op:
                j.smc_op = True; j.smc_why = why; return True
        else:
            if not j.smc_opc:
                j.smc_opc = True; j.smc_why = why; return True
        return False

    def _smc_syntactic(self):
        P = self.P
        n = 0
        self.cross = []          # cross-segment accesses (correctness report)
        self.patches = {}        # patched instruction key -> [(storer key or None (unknown), byte offset, part)]
        for i in P.order:
            for rw, o, w in z80.mem_ops(i):
                if o[1] is not None:
                    continue
                a = o[2]
                for k in range(w):
                    aa = (a + k) & 0xFFFF
                    if rw == 'w':
                        if aa >= 0xC000 and i.space < 0:
                            for s in range(P.nseg):
                                n += self._mark((s, aa), f'store at {i.line} (fixed code)', i.key, k)
                        else:
                            n += self._mark((i.space if aa >= 0xC000 else -1, aa), f'store at line {i.line}', i.key, k)
            # pointer immediates naming the inside of an instruction (a label+k or an O<map> slot)
            if i.mn == 'LD' and len(i.ops) == 2 and isinstance(i.ops[1], tuple) and i.ops[1][0] == 'nn':
                key = self._text_target(i)
                if key and key in P.cover and P.cover[key][1] > 0:
                    n += self._mark(key, f'pointer at line {i.line}')
        self.notes.append(f'SMC (syntactic): {n} instructions marked')

    def _text_target(self, i):
        """the code key an immediate's source text names (label or label+k), space-aware"""
        P = self.P
        t = i.text
        m = re.search(r',\s*\(?\s*([A-Za-z_]\w*)\s*(?:\+\s*(\d+))?\s*\)?\s*$', t)
        if not m:
            return None
        key = P.labels.get(m[1])
        if key is None:
            return None
        return (key[0], (key[1] + int(m[2] or 0)) & 0xFFFF)

    # ------------------------------------------------------------ CFG
    def _cfg(self):
        P = self.P
        self.succ = {}          # key -> [(key, edge)]  edge None | ('cc', cond, taken) | ('djnz', taken)
        self.unk = {}           # key -> why (unresolved exit: everything live)
        self.call = {}          # key -> ('near'|'F'|'G'|'bad', target key or None)
        self.ret = set()        # RET keys (uncond and cond)
        self.tail = {}          # key of JP to a thunk -> (kind, target)  (call + return)
        self.pred = collections.defaultdict(list)
        for i in P.order:
            k = i.key
            S = []
            nxt = (i.space, (i.addr + i.n) & 0xFFFF)
            has_next = nxt in P.ins
            mn = i.mn
            if i.smc_opc:
                self.unk[k] = 'opcode patched (SMC)'
            elif mn in ('RET', 'RETI', 'RETN'):
                self.ret.add(k)
                if i.cc:
                    if has_next:
                        S.append((nxt, ('cc', i.cc, False)))
                    else:
                        self.unk[k] = 'falls into data'
                if mn != 'RET':
                    self.unk[k] = mn
            elif mn == 'HALT':
                self.unk[k] = 'HALT'
            elif mn in ('JP', 'JR', 'DJNZ'):
                if i.tgt is None:                       # JP (HL)/(IX)/(IY)
                    t = self.jp_resolved.get(k)
                    if t is not None and t in P.ins:
                        S.append((t, None))
                    else:
                        self.unk[k] = 'JP (' + i.ops[0][1] + ') unresolved'
                elif i.smc_op:
                    ts = self.jtargets.get(k)
                    if ts is None:
                        self.unk[k] = 'jump target patched (SMC)'
                    else:
                        for t in ts:
                            S.append((t, ('smc', i.cc, True) if i.cc else ('smc', None, True)))
                        if i.cc or mn == 'DJNZ':
                            if has_next:
                                S.append((nxt, ('cc', i.cc, False) if i.cc else ('djnz', False)))
                            else:
                                self.unk[k] = 'falls into data'
                else:
                    t = self.resolve(i, i.tgt)
                    if t in self.T:
                        self.tail[k] = self.T[t]
                        self.call[k] = (self.T[t][0], self.T[t][1])
                        if i.cc:
                            S.append((nxt, ('cc', i.cc, False)))
                        self.ret.add(k)
                    elif t is None or t not in P.ins:
                        self.unk[k] = f'jump to &{i.tgt:04X}: not code'
                    else:
                        if mn == 'DJNZ':
                            S.append((t, ('djnz', True)))
                        else:
                            S.append((t, ('cc', i.cc, True) if i.cc else None))
                    if i.cc or mn == 'DJNZ':
                        if not has_next:
                            self.unk[k] = 'falls into data'
                        elif k not in self.tail:
                            S.append((nxt, ('djnz', False) if mn == 'DJNZ' else ('cc', i.cc, False)))
            elif mn in ('CALL', 'RST'):
                if i.smc_op:
                    self.call[k] = ('bad', None)
                else:
                    t = self.resolve(i, i.tgt)
                    if t in self.T:
                        self.call[k] = self.T[t]
                    elif t == self.zjphl or t in self.zfarS:
                        r = self.jp_resolved.get(k)
                        self.call[k] = (('near' if t == self.zjphl else 'F'), r) if r in P.ins else ('bad', None)
                    elif t is None or t not in P.ins:
                        self.call[k] = ('bad', None)
                    else:
                        self.call[k] = ('near', t)
                if has_next:
                    S.append((nxt, ('cc', i.cc, False) if i.cc else None))
                else:
                    self.unk[k] = 'falls into data after CALL'
            else:
                if has_next:
                    S.append((nxt, None))
                else:
                    self.unk[k] = 'falls into data'
            self.succ[k] = S
            for (t, e) in S:
                self.pred[t].append((k, e))

    # ------------------------------------------------------------ entries
    def _entries(self):
        P = self.P
        self.call_sites = collections.defaultdict(list)     # callee key -> [caller key]
        for k, (kind, t) in self.call.items():
            if t is not None:
                self.call_sites[t].append(k)
        if not hasattr(self, 'taken'):
            self.taken_refs = collections.defaultdict(list)
            self.taken = self._address_taken()
        self.entries = {}
        start = P.labels.get('zstart')
        for i in P.order:
            k = i.key
            kinds = []
            if k in self.call_sites:
                kinds.append('call')
            if k in self.taken:
                kinds.append('taken')
            if k == start:
                kinds.append('start')
            if not self.pred.get(k) and k not in self.call_sites and k not in self.taken:
                kinds.append('orphan')
            if kinds:
                self.entries[k] = kinds
        for k in getattr(self, 'isr_roots', []):
            self.entries.setdefault(k, []).append('isr')
        # bodies and contexts
        self.bodies = {e: self.body(e) for e in self.entries}
        self.ctx = collections.defaultdict(set)
        for e, b in self.bodies.items():
            for k in b:
                self.ctx[k].add(e)

    def body(self, e):
        seen = {e}; st = [e]
        while st:
            k = st.pop()
            for (t, _) in self.succ.get(k, ()):
                if t not in seen:
                    seen.add(t); st.append(t)
        return seen

    def _address_taken(self):
        """labels at instructions referenced other than as a direct CALL/JP/JR/DJNZ target
        (thunk lines excluded: they are modelled), and the targets of address-taken thunks"""
        P = self.P
        code_labels = {}
        for name, key in P.labels.items():
            if key in P.ins:
                code_labels[name] = key
        taken = {}
        idre = re.compile(r'[A-Za-z_][\w]*')
        thunk_lines = set()
        for i in P.order:
            if i.origin and i.origin[0] == 'thunk':
                thunk_lines.add(i.line)
        for n, src in enumerate(P.asm, 1):
            if n in thunk_lines:
                continue
            lab, s = model.stmt_of(src)
            if not s:
                continue
            if re.match(r'^(CALL|JP|JR|DJNZ)\s+((NZ|Z|NC|C|PO|PE|P|M)\s*,\s*)?[A-Za-z_]\w*\s*$', s, re.I):
                continue
            if s.upper().startswith('EQU'):
                if lab:
                    for w in idre.findall(s[3:]):
                        if w in code_labels:
                            taken[code_labels[w]] = f'{lab} EQU (line {n})'
                continue
            for w in idre.findall(s):
                if w in code_labels:
                    key = code_labels[w]
                    if key in self.T:
                        taken[self.T[key][1]] = f'thunk {w} address taken at line {n}'
                        self.taken_refs[self.T[key][1]].append(None)
                    taken.setdefault(key, f'referenced at line {n}: {s[:40]}')
                    self.taken_refs[key].append(n)
        # EQU aliases used as direct targets (ztt170 EQU F_...) are resolved numerically
        return taken

    # ------------------------------------------------------------ stack heights (slot liveness)
    def _heights(self):
        P = self.P
        parent = {}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for k in self.succ:
            parent[k] = k
        for k, S in self.succ.items():
            for (t, _) in S:
                a, b = find(k), find(t)
                if a != b:
                    parent[a] = b
        comp = collections.defaultdict(list)
        for k in self.succ:
            comp[find(k)].append(k)
        self.height = {}
        self.dirty = set()        # keys in components with no consistent stack model
        self.dirty_why = {}
        self.comp_of = {}
        for root, ks in comp.items():
            ks_set = set(ks)
            h = {}
            why = None
            start = ks[0]
            h[start] = 0
            st = [start]
            adj = collections.defaultdict(list)
            for k in ks:
                d = self._delta(P.ins[k])
                if d is None:
                    why = why or f'SP games at line {P.ins[k].line}'
                    d = 0
                for (t, _) in self.succ[k]:
                    adj[k].append((t, d)); adj[t].append((k, -d))
            while st and why is None:
                k = st.pop()
                for (t, d) in adj[k]:
                    if t not in h:
                        h[t] = h[k] + d; st.append(t)
                    elif h[t] != h[k] + d:
                        why = f'inconsistent stack height at line {P.ins[t].line}'
                        break
            if why is None:
                base = min(h.values())
                for e in ks:
                    kinds = self.entries.get(e)
                    if not kinds or not ({'call', 'isr', 'start'} & set(kinds)):
                        continue
                    for k in self.bodies.get(e, ()):
                        i = P.ins[k]
                        if k in self.ret and k not in self.tail and h[k] != h[e]:
                            why = f'RET at line {i.line} not at the height of entry line {P.ins[e].line}'; break
                        if i.mn == 'POP' and h[k] <= h[e]:
                            why = f'POP below the entry height at line {i.line}'; break
                    if why:
                        break
                for k in ks:
                    i = P.ins[k]
                    if h[k] - base >= NSLOT:
                        why = why or 'stack deeper than NSLOT'
                    if i.mn == 'CALL' and self.call.get(k, (0, 0))[1] == self.zdrop:
                        why = why or 'zdrop'
            for k in ks:
                self.comp_of[k] = root
            if why is not None:
                self.dirty_why[root] = why
                self.dirty.update(ks)
                for k in ks:
                    self.height[k] = None
            else:
                for k in ks:
                    self.height[k] = h[k] - base
        nd = len({self.comp_of[k] for k in self.dirty})
        self.notes.append(f'stack slots: {len(comp)} flow components, {nd} without a consistent stack model '
                          f'(PUSH/POP there treated as plain use/def)')

    def _delta(self, i):
        mn = i.mn
        if mn == 'PUSH':
            return 1
        if mn == 'POP':
            return -1
        if mn == 'LD' and i.ops and i.ops[0] == 'SP':
            return None
        if mn in ('INC', 'DEC') and i.ops == ['SP']:
            return None
        if mn == 'ADD' and len(i.ops) == 2 and i.ops[1] == 'SP':
            return None
        if mn in ('ADC', 'SBC') and len(i.ops) == 2 and i.ops[1] == 'SP':
            return None
        return 0

    # ------------------------------------------------------------ memory universe
    def _universe(self):
        P = self.P
        U = set()

        def ok(a):
            return not (STACK_LO <= a <= STACK_HI or SCREEN_LO <= a <= SCREEN_HI)
        for i in P.order:
            for rw, o, w in z80.mem_ops(i):
                if o[1] is None and not i.smc_op:
                    for k in range(w):
                        a = (o[2] + k) & 0xFFFF
                        if not ok(a):
                            continue
                        if a >= 0xC000:
                            if i.space >= 0:
                                key = model.mkey(i.space, a)
                                if (i.space, a) not in P.cover:
                                    U.add(key)
                            else:
                                for s in range(P.nseg):
                                    if (s, a) not in P.cover:
                                        U.add(model.mkey(s, a))
                        elif (-1, a) not in P.cover:
                            U.add(a)
        for k, acc in self.ptr_res.items():
            i = P.ins[k]
            for rw, rng, w in acc:
                if rng and rng[0] == rng[1]:
                    for kk in range(w):
                        a = (rng[0] + kk) & 0xFFFF
                        if ok(a) and (i.space if a >= 0xC000 else -1, a) not in P.cover:
                            key = model.mkey(i.space, a)
                            if key is not None:
                                U.add(key)
        for a in self.region_keys():
            U.add(a)
        U |= getattr(self, 'isr_keys', set())
        self.U = sorted(U)
        self.ubit = {a: 1 << (MEM0 + k) for k, a in enumerate(self.U)}
        self.MALL = ((1 << len(self.U)) - 1) << MEM0
        self.ALL = self.MALL | RALL | SLOTALL
        self.REG = RALL
        self._rng = {}
        self.regions_bits = 0
        for a in self.region_keys():
            self.regions_bits |= self.ubit.get(a, 0)

    def region_keys(self):
        """memory keys of the bytes the gate compares at each main-loop iteration"""
        out = []
        for (nm, b, n, z) in self.P.regions:
            for k in range(n):
                if (b + k) not in self.P.excl:
                    out.append(z + k)
        return out

    def mb(self, key):
        return self.ubit.get(key, 0)

    def mrange(self, space, lo, hi):
        """universe bits of addresses lo..hi seen from space"""
        if hi - lo > 4096:
            return self.MALL
        k = (space, lo, hi)
        r = self._rng.get(k)
        if r is None:
            r = 0
            for a in range(lo, hi + 1):
                a &= 0xFFFF
                if a >= 0xC000 and space < 0:
                    for s in range(self.P.nseg):
                        r |= self.ubit.get(model.mkey(s, a), 0)
                else:
                    r |= self.ubit.get(model.mkey(space, a), 0)
            self._rng[k] = r
        return r

    def mem_names(self, m):
        out = []
        m >>= MEM0
        k = 0
        while m:
            if m & 1:
                out.append(self.U[k])
            m >>= 1; k += 1
        return out

    # ------------------------------------------------------------ memory access of one instruction
    def mem_rw(self, i):
        """(may-read bits, may-write bits, must-write bits, side effect?)"""
        P = self.P
        r = w = wm = 0
        side = False
        acc = self.ptr_res.get(i.key)
        ops = z80.mem_ops(i)
        for n_, (rw, o, wd) in enumerate(ops):
            if o[1] is None:
                if i.smc_op:
                    bits = self.MALL; must = False; side = True
                    lo = hi = None
                else:
                    lo = o[2]; hi = (o[2] + wd - 1) & 0xFFFF
                    bits = self.mrange(i.space, lo, hi); must = True
                    if i.space < 0 and lo >= 0xC000:
                        must = False
            else:
                rng = None
                if acc is not None and n_ < len(acc):
                    rng = acc[n_][1]
                if rng is None:
                    bits = self.MALL; must = False; lo = hi = None
                else:
                    lo, hi = rng[0], rng[1] + wd - 1
                    bits = self.mrange(i.space, lo, hi)
                    must = lo == rng[1] and not (i.space < 0 and lo >= 0xC000)
            if rw == 'r':
                r |= bits
            else:
                w |= bits
                if must:
                    wm |= bits
                if lo is None or any(STACK_LO <= a <= STACK_HI or SCREEN_LO <= a <= SCREEN_HI or
                                     (i.space if a >= 0xC000 else -1, a) in P.cover
                                     for a in (range(lo, hi + 1) if hi - lo < 64 else [lo, hi])):
                    side = True
                if lo is not None and hi - lo >= 64:
                    side = True
        mn = i.mn
        if mn in ('LDI', 'LDD', 'LDIR', 'LDDR'):
            r |= self.MALL; w |= self.MALL; side = True
        if mn in ('CPI', 'CPD', 'CPIR', 'CPDR'):
            r |= self.MALL
        if mn in ('INI', 'IND', 'INIR', 'INDR'):
            w |= self.MALL; side = True
        if mn in ('OUTI', 'OUTD', 'OTIR', 'OTDR'):
            r |= self.MALL; side = True
        if mn in ('IN', 'OUT', 'DI', 'EI', 'IM', 'HALT') or (mn == 'LD' and ('I' in i.ops or 'R' in i.ops)):
            side = True
        return r, w, wm, side

    # ------------------------------------------------------------ the interrupt
    def _isr(self):
        P = self.P
        names = ['zirq', 'kzirqc', 'kz2n2', 'kz2n3', 'kz2n4', 'zirq1', 'zirq5']
        roots = [P.labels[n] for n in names if n in P.labels and P.labels[n] in P.ins]
        self.isr_roots = roots
        for k in roots:
            self.entries.setdefault(k, [])
            if 'isr' not in self.entries[k]:
                self.entries[k].append('isr')
            if k not in self.bodies:
                self.bodies[k] = self.body(k)
                for kk in self.bodies[k]:
                    self.ctx[kk].add(k)
        seen = set(); st = list(roots); unknown = False
        while st:
            k = st.pop()
            if k in seen:
                continue
            seen.add(k)
            if k in self.unk and P.ins[k].mn not in ('RETI', 'RETN') and k != P.labels.get('zirq'):
                unknown = True
            for (t, _) in self.succ.get(k, ()):
                st.append(t)
            c = self.call.get(k)
            if c:
                if c[1] is None:
                    unknown = True
                else:
                    st.append(c[1])
        self.isr_code = seen
        # zirq's JP is patched (zirqj) among the handlers: they are all roots
        r = w = 0
        keys = set()
        for k in seen:
            i = P.ins[k]
            rr, ww, _, _ = self.mem_rw(i)
            r |= rr; w |= ww
            for rw, o, wd in z80.mem_ops(i):
                if o[1] is None:
                    for kk in range(wd):
                        a = (o[2] + kk) & 0xFFFF
                        key = model.mkey(i.space, a)
                        if key is not None and not (STACK_LO <= a <= STACK_HI):
                            keys.add(key)
        self.isr_keys = keys
        if unknown:
            self.notes.append('interrupt: an unresolved exit or call: taken to read and write all memory')
            r = w = self.MALL
        self.isr_r, self.isr_w = r, w
        self.isr_clob = getattr(self, 'isr_clob', 0)

    def _isr_regs(self):
        """registers an interrupt may leave changed (identity analysis of each handler to its RET)"""
        clob = 0
        bad = []
        for k in self.isr_roots:
            if k == self.P.labels.get('zirq'):
                continue
            c = self.identity(k, self.body(k))
            if c is None:
                bad.append(self.P.ins[k].labels[0] if self.P.ins[k].labels else hex(k[1]))
            else:
                clob |= c
        self.isr_clob = clob & ~(RB['SP'])
        self.notes.append('interrupt handlers leave changed: ' + (rstr(self.isr_clob) if self.isr_clob else 'no register')
                          + ('' if not bad else f' (no stack model for {bad}: assumed preserved)'))

    # ------------------------------------------------------------ callee summaries
    def _summaries(self):
        P = self.P
        targets = [t for t in self.call_sites]
        S = {}
        why = {}
        for t in targets:
            b = self.bodies.get(t) or self.body(t)
            self.bodies[t] = b
            w = None
            for k in b:
                i = P.ins[k]
                if k in self.unk:
                    w = f'unresolved exit at line {i.line} ({self.unk[k]})'; break
                c = self.call.get(k)
                if c and c[1] == self.zdrop:
                    w = 'drops its return address (zdrop)'; break
            if w is None:
                w = self._stack_check(t, b)
            why[t] = w
        self.sum_why = why
        BAD = dict(use=self.ALL & ~SLOTALL, mustdef=0, maydef=RALL, mr=self.MALL, mw=self.MALL, mwm=0, bad=True)
        self.BAD = BAD
        for t in targets:
            S[t] = dict(BAD) if why[t] else dict(use=0, mustdef=RALL, maydef=0, mr=0, mw=0, mwm=self.MALL, bad=False)
        self.S = S
        for rnd in range(40):
            changed = False
            for t in targets:
                if why[t]:
                    continue
                new = self._summarise(t)
                if new != S[t]:
                    S[t] = new; changed = True
            if not changed:
                break
        else:
            self.notes.append('summaries did not converge')
        nb = sum(1 for t in targets if why[t])
        self.notes.append(f'{len(targets)} call targets: {len(targets) - nb} summarised, {nb} unknown')

    def _stack_check(self, t, b):
        """None if entry t's body keeps a consistent stack (balanced at every RET, never below the entry)"""
        P = self.P
        h = {t: 0}
        st = [t]
        while st:
            k = st.pop()
            i = P.ins[k]
            d = self._delta(i)
            if d is None:
                return f'stack games (SP changed at line {i.line})'
            if i.mn == 'POP' and h[k] <= 0:
                return f'stack games (POP below the entry at line {i.line})'
            if k in self.ret and k not in self.tail and h[k] != 0:
                return f'stack games (RET with {h[k]} words pushed at line {i.line})'
            for (s2, _) in self.succ.get(k, ()):
                if s2 not in h:
                    h[s2] = h[k] + d; st.append(s2)
                elif h[s2] != h[k] + d:
                    return f'stack games (inconsistent stack height at line {P.ins[s2].line})'
        return None

    def thunk_eff(self, kind):
        """the far-call thunk's own effect: (clobbered regs, mem read, mem written)"""
        clob = rbits('HL', "AF'", "B'")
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
        s = self.S.get(t)
        if s is None:
            return self.BAD
        if kind in ('F', 'G') and not s['bad']:
            clob, mr, mw = self.thunk_eff(kind)
            return dict(use=s['use'] & ~clob, mustdef=s['mustdef'] | clob, maydef=s['maydef'] | clob,
                        mr=s['mr'] | mr, mw=s['mw'] | mw, mwm=s['mwm'] | mw, bad=False)
        return s

    def xfer(self, i, out, summ=False):
        """live-in of i from live-out (RET/unknown exits are the caller's business)"""
        k = i.key
        if k in self.unk and not (i.mn in ('RET',) and i.cc):
            return self.ALL
        c = self.call.get(k)
        if c is not None:
            e = self.callee_eff(k)
            lin = e['use'] | (out & ~(e['mustdef'] | e['mwm'])) | e['mr']
            if i.cc:
                lin |= out | RB[z80.CCFLAG[i.cc][0]]
            return lin | self.isr_r
        mn = i.mn
        if mn == 'EX' and i.ops in (['AF', "AF'"],):
            return swap_bits(out, EXAF) | self.isr_r
        if mn == 'EXX':
            return swap_bits(out, EXXP) | self.isr_r
        if mn == 'EX' and i.ops == ['DE', 'HL']:
            return swap_bits(out, EXDE) | self.isr_r
        h = self.height.get(k)
        if mn in ('PUSH', 'POP') or (mn == 'EX' and i.ops[0] == ('m', 'SP', 0)):
            rr = i.ops[0] if mn != 'EX' else i.ops[1]
            if rr == 'AF':
                hb, lbits = RB['A'], FL
            else:
                hn, ln = z80.PAIRS[rr]
                hb, lbits = RB[hn], RB[ln]
            if h is None:
                if mn == 'PUSH':
                    return out | hb | lbits | RB['SP'] | self.isr_r
                if mn == 'POP':
                    return (out & ~(hb | lbits)) | RB['SP'] | self.isr_r
                return out | hb | lbits | RB['SP'] | self.isr_r
            if mn == 'PUSH':
                sl, sh = slotbits(h)
                lin = out & ~(sl | sh)
                if out & sh:
                    lin |= hb
                if out & sl:
                    lin |= lbits
                return lin | RB['SP'] | self.isr_r
            if mn == 'POP':
                sl, sh = slotbits(h - 1)
                lin = out & ~(hb | lbits)
                if out & hb:
                    lin |= sh
                if out & lbits:
                    lin |= sl
                return lin | RB['SP'] | self.isr_r
            sl, sh = slotbits(h - 1)          # EX (SP),rr: swap the pair with the top slot
            lin = out & ~(hb | lbits | sl | sh)
            if out & hb:
                lin |= sh
            if out & lbits:
                lin |= sl
            if out & sh:
                lin |= hb
            if out & sl:
                lin |= lbits
            return lin | RB['SP'] | self.isr_r
        use, dfn = z80.effects(i)
        r, w, wm, side = self.mem_rw(i)
        lin = (out & ~(dfn | wm)) | use | r | self.isr_r
        if mn == 'DJNZ':
            lin |= RB['B']
        return lin

    def identity(self, t, body=None):
        """registers NOT preserved from entry t to its returns (value identity tracked through
        EX/EXX/PUSH/POP; a call clobbers its callee's may-define set).  None if the body has no
        consistent stack model."""
        P = self.P
        b = body if body is not None else self.bodies[t]
        names = z80.REGNAMES[:-1]
        init = {n: n for n in names}
        IN = {t: (init, ())}
        wl = [t]
        clob = 0
        steps = 0
        while wl:
            steps += 1
            if steps > 200000:
                return None
            k = wl.pop()
            i = P.ins[k]
            regs, stk = IN[k]
            regs = dict(regs); stk = list(stk)
            mn = i.mn
            ret_here = False
            if k in self.call:
                e = self.callee_eff(k)
                if e is None or e.get('bad'):
                    return None
                for n in names:
                    if e['maydef'] & RB[n]:
                        regs[n] = None
                if k in self.tail:
                    ret_here = True
            elif mn == 'EX' and i.ops == ['AF', "AF'"]:
                for a, b2 in zip(['A'] + z80.FLAGS, ["A'"] + [f + "'" for f in z80.FLAGS]):
                    regs[a], regs[b2] = regs[b2], regs[a]
            elif mn == 'EXX':
                for a in 'BCDEHL':
                    regs[a], regs[a + "'"] = regs[a + "'"], regs[a]
            elif mn == 'EX' and i.ops == ['DE', 'HL']:
                regs['D'], regs['H'] = regs['H'], regs['D']; regs['E'], regs['L'] = regs['L'], regs['E']
            elif mn == 'PUSH':
                p = i.ops[0]
                if p == 'AF':
                    stk.append(tuple([regs['A']] + [regs[f] for f in z80.FLAGS]))
                else:
                    h, l = z80.PAIRS[p]
                    stk.append((regs[h], regs[l]))
            elif mn == 'POP':
                p = i.ops[0]
                if not stk:
                    return None
                v = stk.pop()
                if p == 'AF':
                    regs['A'] = v[0]
                    if len(v) == 7:
                        for f, x in zip(z80.FLAGS, v[1:]):
                            regs[f] = x
                    else:                       # a pair pushed, popped as AF: F = its low byte
                        for f in z80.FLAGS:
                            regs[f] = f if v[1] == 'Fpack' else None
                else:
                    h, l = z80.PAIRS[p]
                    if len(v) == 2:
                        regs[h], regs[l] = v
                    else:                       # AF pushed, popped into a pair
                        regs[h] = v[0]
                        regs[l] = 'Fpack' if all(x == f for x, f in zip(v[1:], z80.FLAGS)) else None
            elif mn == 'EX' and i.ops and i.ops[0] == ('m', 'SP', 0):
                if not stk:
                    return None
                h, l = z80.PAIRS[i.ops[1]]
                v = stk.pop()
                stk.append((regs[h], regs[l]))
                regs[h], regs[l] = (v if len(v) == 2 else (None, None))
            elif mn == 'LD' and len(i.ops) == 2 and isinstance(i.ops[0], str) and isinstance(i.ops[1], str) \
                    and i.ops[0] in RB and i.ops[1] in RB:
                regs[i.ops[0]] = regs[i.ops[1]]          # a copy keeps the value's identity
            else:
                u, d = z80.effects(i)
                if mn == 'DJNZ':
                    d |= RB['B']
                for n in names:
                    if d & RB[n]:
                        regs[n] = None
            if k in self.ret and k not in self.tail:
                ret_here = True
            if ret_here:
                if stk:
                    return None
                for n in names:
                    if regs[n] != n:
                        clob |= RB[n]
            for (s2, _) in self.succ.get(k, ()):
                if s2 not in b:
                    continue
                old = IN.get(s2)
                if old is None:
                    IN[s2] = (regs, tuple(stk)); wl.append(s2)
                else:
                    o_r, o_s = old
                    if len(o_s) != len(stk):
                        return None
                    nr = {n: (o_r[n] if o_r[n] == regs[n] else None) for n in names}
                    ns = tuple(x if x == y else tuple(None for _ in x) for x, y in zip(o_s, stk))
                    if nr != o_r or ns != o_s:
                        IN[s2] = (nr, ns); wl.append(s2)
        return clob

    def _summarise(self, t):
        P = self.P
        b = self.bodies[t]
        order = sorted(b, key=lambda k: -P.ins[k].idx)
        live = {k: 0 for k in b}
        maydef = 0; mr = 0; mw = 0
        for k in b:
            i = P.ins[k]
            if k in self.call:
                e = self.callee_eff(k)
                maydef |= e['maydef']; mr |= e['mr']; mw |= e['mw']
                if k in self.tail:
                    pass
            else:
                u, d = z80.effects(i)
                maydef |= d
                if i.mn == 'EXX':
                    maydef |= rbits('BC', 'DE', 'HL', "B'", "C'", "D'", "E'", "H'", "L'")
                if i.mn == 'EX':
                    maydef |= rbits(*[x for x in i.ops if isinstance(x, str)]) | (rbits("AF'", 'AF') if "AF'" in i.ops else 0)
                rr, ww, _, _ = self.mem_rw(i)
                mr |= rr; mw |= ww
        changed = True
        while changed:
            changed = False
            for k in order:
                i = P.ins[k]
                out = 0
                for (s, _) in self.succ[k]:
                    out |= live.get(s, 0)
                new = self.xfer(i, out, True)
                if new != live[k]:
                    live[k] = new; changed = True
        # must-def / must-write forward (intersection)
        MASK = RALL | self.MALL
        md = {k: MASK for k in b}
        md[t] = 0
        preds = collections.defaultdict(list)
        for k in b:
            for (s, _) in self.succ[k]:
                preds[s].append(k)
        fwd = sorted(b, key=lambda k: P.ins[k].idx)
        changed = True
        while changed:
            changed = False
            for k in fwd:
                if k == t:
                    continue
                inn = MASK
                for p in preds.get(k, ()):
                    inn &= self._md_out(P.ins[p], md[p])
                if inn != md[k]:
                    md[k] = inn; changed = True
        res = MASK
        any_ret = False
        for k in b:
            if k in self.ret:
                any_ret = True
                res &= self._md_out(P.ins[k], md[k]) if k in self.tail else md[k]
        if not any_ret:
            res = MASK
        clob = self.identity(t)
        if clob is not None:
            maydef = clob
            res &= ~(RALL & ~clob)             # preserved registers pass through the call
        return dict(use=live[t] & (RALL | self.MALL), mustdef=res & RALL & maydef, maydef=maydef & RALL, mr=mr, mw=mw,
                    mwm=res & self.MALL, bad=False)

    def _md_out(self, i, inn):
        k = i.key
        if k in self.call:
            e = self.callee_eff(k)
            if i.cc:
                return inn
            return inn | e['mustdef'] | e['mwm']
        use, d = z80.effects(i)
        r, w, wm, side = self.mem_rw(i)
        if i.mn in ('EX', 'EXX'):
            # a swap defines nothing new (values move); keep conservative
            m = rbits(*[x for x in i.ops if isinstance(x, str)]) if i.mn == 'EX' else rbits('BC', 'DE', 'HL', "B'", "C'", "D'", "E'", "H'", "L'")
            if i.ops and i.ops[0] == ('m', 'SP', 0):
                m = 0
            return inn & ~m if False else inn
        return inn | d | wm

    # ------------------------------------------------------------ learn from the forward pass
    def _learn(self):
        """record resolved pointers/jumps; find stores into code through pointers"""
        P = self.P
        from forward import pair_range
        ch = False
        new_ptr = {}
        for i in P.order:
            st = self.fin.get(i.key)
            if st is None:
                continue
            acc = []
            for rw, o, w in z80.mem_ops(i):
                if o[1] is None:
                    acc.append((rw, (o[2], o[2]), w))
                else:
                    rng = pair_range(st, o[1]) or self.hint_range(i, o[1])
                    if rng is not None:
                        lo, hi = rng
                        lo += o[2]; hi += o[2]
                        if hi - lo > 4096 or lo < 0 or hi > 0xFFFF:
                            rng = None
                        else:
                            rng = (lo, hi)
                    acc.append((rw, rng, w))
                    if rw == 'w' and rng is not None and rng[0] == rng[1]:
                        a = rng[0]
                        key = self.resolve(i, a)
                        if key is not None and key in P.cover:
                            if self._mark(key, f'pointer store at line {i.line}', i.key, 0):
                                ch = True
            new_ptr[i.key] = acc
            # indirect jumps and calls through zjphl / zfarS<k>
            if (i.mn == 'JP' and i.tgt is None) or (i.mn == 'CALL' and self.resolve(i, i.tgt) in (set(self.zfarS) | {self.zjphl})):
                reg = i.ops[0][1] if i.mn == 'JP' else 'HL'
                rng = pair_range(st, reg)
                if rng and rng[0] == rng[1]:
                    a = rng[0]
                    if i.mn == 'CALL' and self.resolve(i, i.tgt) in self.zfarS:
                        key = (self.zfarS[self.resolve(i, i.tgt)], a) if a >= 0xC000 else (-1, a)
                    else:
                        key = self.resolve(i, a)
                    if key in P.ins and self.jp_resolved.get(i.key) != key:
                        self.jp_resolved[i.key] = key; ch = True
            if i.mn == 'CALL' and self.zfw is not None and self.resolve(i, i.tgt) == self.zfw:
                rng = pair_range(st, 'HL')
                seg = st.mem.get(self.zfws) if self.zfws is not None else None
                if rng and rng[0] == rng[1] and seg is not None and seg[0] == seg[1]:
                    key = (((seg[0] >> 3) & 7), rng[0]) if rng[0] >= 0xC000 else (-1, rng[0])
                    if self._mark(key, f'zfw store at line {i.line}'):
                        ch = True
        for k, recs in self.patches.items():
            j = P.ins[k]
            if not (j.mn in ('JP', 'JR', 'DJNZ') and j.tgt is not None and j.smc_op and not j.smc_opc):
                continue
            ts = self._patched_targets(j, recs)
            old = self.jtargets.get(k)
            if ts != old:
                if ts is None:
                    self.jtargets.pop(k, None)
                else:
                    self.jtargets[k] = ts
                ch = True
        if new_ptr != self.ptr_res:
            self.ptr_res = new_ptr
            ch = True if not hasattr(self, '_ptr_rounds') else ch
            self._ptr_rounds = getattr(self, '_ptr_rounds', 0) + 1
            if self._ptr_rounds <= 2:
                ch = True
        return ch

    def _internal(self, e):
        """an address-taken label all of whose references are instructions of its own flow component,
        itself inside the body of a CALL-entered routine"""
        P = self.P
        refs = self.taken_refs.get(e, [])
        if not refs or None in refs:
            return False
        ce = self.comp_of.get(e)
        for n in refs:
            j = P.line_ins.get(n)
            if j is None or self.comp_of.get(j.key) != ce:
                return False
        return any(('call' in self.entries.get(x, ())) for x in self.ctx.get(e, ()) if x != e)

    def _patched_targets(self, j, recs):
        """the targets a patched JP/JR can have: each operand byte is its listed value or any value a patch
        stores there (from the forward state at the storer); None if some patch's value is unknown"""
        P = self.P
        import dom
        vals = {}
        for off in sorted(j.opnd):
            vals[off] = {j.bytes[off]}
        for (sk, off, part) in recs:
            if sk is None or off not in vals:
                return None
            st = self.fin.get(sk)
            if st is None:
                continue                    # the storer never runs
            si = P.ins[sk]
            src = si.ops[1] if si.mn == 'LD' and len(si.ops) == 2 else None
            v = None
            if isinstance(src, str) and src in st.r:
                v = st.r[src]
            elif isinstance(src, str) and src in z80.PAIRS and src not in ('AF', 'SP'):
                h, l = z80.PAIRS[src]
                v = st.r[l] if part == 0 else st.r[h]
            elif isinstance(src, tuple) and src[0] == 'n':
                v = dom.C(src[1])
            vs = dom.values(v) if v is not None else None
            if vs is None:
                return None
            vals[off] |= set(vs)
        offs = sorted(vals)
        out = set()
        if j.mn in ('JR', 'DJNZ'):
            for v in vals[offs[0]]:
                out.add((j.addr + 2 + (v - 256 if v > 127 else v)) & 0xFFFF)
        else:
            if len(vals[offs[0]]) * len(vals[offs[1]]) > 256:
                return None
            for lo in vals[offs[0]]:
                for hi in vals[offs[1]]:
                    out.add(lo | hi << 8)
        keys = []
        for a in sorted(out):
            t = self.resolve(j, a) if a < 0xC000 or j.space >= 0 else None
            if t is None or t not in P.ins:
                return None
            keys.append(t)
        return keys

    # ------------------------------------------------------------ global liveness
    def _liveness(self):
        P = self.P
        retlive = {}
        drops = set()
        for e, b in self.bodies.items():
            if any(self.call.get(k, (0, 0))[1] == self.zdrop for k in b if k in self.call):
                drops.add(e)
        self.internal = set()
        for e, kinds in self.entries.items():
            if kinds == ['taken'] and self._internal(e):
                self.internal.add(e)
        for e, kinds in self.entries.items():
            if e in self.internal:
                retlive[e] = 0          # its RETs return for the routine that holds it (ctx has that routine)
            elif 'taken' in kinds or 'orphan' in kinds or 'isr' in kinds or 'start' in kinds or e in drops:
                retlive[e] = self.ALL & ~SLOTALL
            else:
                retlive[e] = 0
        self.notes.append(f'{len(self.internal)} address-taken labels are internal (referenced only from their own '
                          f'routine, e.g. patched jump targets, and inside a called routine\'s body): they return for it')
        self.retlive = retlive
        mloop = None
        if 'MLOOP' in P.hooks:
            sg, a = P.hooks['MLOOP']
            mloop = (sg if a >= 0xC000 else -1, a)
        self.mloop = mloop
        dks5 = None
        if 'DKS5' in P.hooks:
            sg, a = P.hooks['DKS5']
            dks5 = (sg if a >= 0xC000 else -1, a)
        order = sorted(P.ins, key=lambda k: -P.ins[k].idx)
        live_in = {k: 0 for k in P.ins}
        live_out = {k: 0 for k in P.ins}
        NOCTX = self.ALL & ~SLOTALL
        for rnd in range(60):
            changed = True
            while changed:
                changed = False
                for k in order:
                    i = P.ins[k]
                    if k in self.unk and not (k in self.ret and i.cc and i.mn == 'RET'):
                        out = self.ALL
                    else:
                        out = 0
                        for (s, _) in self.succ[k]:
                            out |= live_in[s]
                        if k in self.ret:
                            cx = self.ctx.get(k)
                            if not cx:
                                out |= NOCTX
                            else:
                                for e in cx:
                                    out |= retlive.get(e, NOCTX)
                            if k in self.tail:
                                pass
                    live_out[k] = out
                    if k in self.tail:
                        # JP to a thunk: a call whose return is this routine's return
                        e = self.callee_eff(k)
                        rl = 0
                        for e2 in self.ctx.get(k, ()):
                            rl |= retlive.get(e2, NOCTX)
                        if not self.ctx.get(k):
                            rl = NOCTX
                        new = e['use'] | (rl & ~(e['mustdef'] | e['mwm'])) | e['mr'] | self.isr_r
                        if i.cc:
                            new |= out | RB[z80.CCFLAG[i.cc][0]]
                    else:
                        new = self.xfer(i, out)
                    if k == mloop:
                        new |= self.regions_bits
                    if k == dks5:
                        new |= RB['A']
                    if new != live_in[k]:
                        live_in[k] = new; changed = True
            ch = False
            for e, sites in self.call_sites.items():
                if retlive.get(e) == NOCTX:
                    continue
                r = retlive.get(e, 0)
                for j in sites:
                    if j in self.tail:
                        for e2 in self.ctx.get(j, ()):
                            r |= retlive.get(e2, NOCTX)
                        if not self.ctx.get(j):
                            r |= NOCTX
                    else:
                        r |= live_out[j] & ~SLOTALL
                if r != retlive.get(e):
                    retlive[e] = r; ch = True
            if not ch:
                break
        else:
            self.notes.append('liveness did not converge')
        self.live_in, self.live_out = live_in, live_out
