"""forward -- abstract interpretation: register/flag/memory values before every instruction.

State before an instruction (St):
    r     8-bit registers A B C D E H L IXH IXL IYH IYL and the shadow set A' B' .. L':
          dom abstract bytes (interval + known bits + small value set; dom.TOP = anything)
    eq    register -> memory key: the register equals that memory byte here
    f     flags fS fZ fH fPV fN fC and the shadow flags: 0, 1 or None
    p16   pair -> (lo, hi): a 16-bit interval for BC DE HL IX IY (when a byte pair would lose it)
    mem   memory key -> abstract byte, for trackable bytes (in the universe, not written by the
          interrupt, not code, stack or screen)
    stk   the values pushed in this routine (list of (hi, lo) pairs; None = unknown)
    zsrc  the register S and Z describe (branches refine it); cmp: the operand of the last CP
Entries reached only by CALL start from the join of their call sites' states (context-
insensitive); every other entry starts from nothing known.  A call gives back the caller's state
for whatever the callee cannot write (its summary), and for what it may write the join of the
callee's states at its RETs.  An edge a known flag makes infeasible is not followed.
"""
import collections
import dom, zdom, z80
from dom import TOP, C as K
import model

R8 = ['A', 'B', 'C', 'D', 'E', 'H', 'L', 'IXH', 'IXL', 'IYH', 'IYL',
      "A'", "B'", "C'", "D'", "E'", "H'", "L'"]
FLG = z80.FLAGS + [f + "'" for f in z80.FLAGS]
PAIR = {'BC': ('B', 'C'), 'DE': ('D', 'E'), 'HL': ('H', 'L'), 'IX': ('IXH', 'IXL'), 'IY': ('IYH', 'IYL'),
        "BC'": ("B'", "C'"), "DE'": ("D'", "E'"), "HL'": ("H'", "L'")}
REGPAIR = {}
for _p, (_h, _l) in PAIR.items():
    REGPAIR[_h] = _p; REGPAIR[_l] = _p


class St:
    __slots__ = ('r', 'eq', 'f', 'p16', 'mem', 'stk', 'zsrc', 'cmp')

    def __init__(s):
        s.r = {k: TOP for k in R8}
        s.eq = {}
        s.f = {k: None for k in FLG}
        s.p16 = {}
        s.mem = {}
        s.stk = []
        s.zsrc = None
        s.cmp = None

    def clone(s):
        t = St.__new__(St)
        t.r = dict(s.r); t.eq = dict(s.eq); t.f = dict(s.f); t.p16 = dict(s.p16)
        t.mem = dict(s.mem); t.stk = None if s.stk is None else list(s.stk)
        t.zsrc = s.zsrc; t.cmp = s.cmp
        return t

    def join(s, o, widen=0):
        ch = False
        for k in R8:
            a, b = s.r[k], o.r[k]
            if a != b:
                n = dom.widen(a, dom.join(a, b)) if widen == 1 else (TOP if widen == 2 else dom.join(a, b))
                if n != a:
                    s.r[k] = n; ch = True
        for k in list(s.eq):
            if o.eq.get(k) != s.eq[k]:
                del s.eq[k]; ch = True
        for k in FLG:
            if s.f[k] is not None and s.f[k] != o.f[k]:
                s.f[k] = None; ch = True
        for k in list(s.p16):
            if k not in o.p16:
                del s.p16[k]; ch = True
            else:
                a, b = s.p16[k], o.p16[k]
                n = (min(a[0], b[0]), max(a[1], b[1]))
                if widen and n != a:
                    del s.p16[k]; ch = True
                elif n != a:
                    s.p16[k] = n; ch = True
        for k in list(s.mem):
            b = o.mem.get(k)
            if b is None:
                del s.mem[k]; ch = True
            elif b != s.mem[k]:
                n = dom.join(s.mem[k], b)
                if widen == 1:
                    n = dom.widen(s.mem[k], n)
                if widen == 2 or n == TOP:
                    del s.mem[k]; ch = True
                elif n != s.mem[k]:
                    s.mem[k] = n; ch = True
        if s.stk is not None:
            if o.stk is None or len(o.stk) != len(s.stk):
                s.stk = None; ch = True
            else:
                for n_, (a, b) in enumerate(zip(s.stk, o.stk)):
                    if a != b:
                        j = tuple(dom.join(x, y) if x != y else x for x, y in zip(a, b)) if not isinstance(a[0], str) else _jaf(a, b)
                        if widen:
                            j = tuple(TOP if not isinstance(x, (str, dict)) else x for x in j) if not isinstance(a[0], str) else ('AF', TOP, {})
                        if j != a:
                            s.stk[n_] = j; ch = True
        if s.zsrc is not None and s.zsrc != o.zsrc:
            s.zsrc = None; ch = True
        if s.cmp is not None and s.cmp != o.cmp:
            s.cmp = None; ch = True
        return ch


def _jaf(a, b):
    if not (isinstance(b[0], str)):
        return ('AF', TOP, {})
    fl = {k: v for k, v in a[2].items() if b[2].get(k) == v}
    return ('AF', dom.join(a[1], b[1]), fl)


def pair_val(st, p):
    h, l = PAIR[p]
    return st.r[h], st.r[l]


def pair_range(st, p):
    """16-bit interval of a pair (None if nothing useful)"""
    if p == 'SP':
        return None
    if p in st.p16:
        return st.p16[p]
    h, l = pair_val(st, p)
    if h is None or l is None:
        return None
    if h == TOP:
        return None
    return (h[0] * 256 + l[0], h[1] * 256 + l[1]) if h[0] == h[1] else (h[0] * 256, h[1] * 256 + 255)


def set_pair(st, p, hv, lv, rng=None):
    h, l = PAIR[p]
    setr(st, h, hv); setr(st, l, lv)
    if rng is not None:
        st.p16[p] = rng
    elif dom.single(hv) and dom.single(lv):
        st.p16[p] = (hv[0] * 256 + lv[0],) * 2


def setr(st, r, v, eq=None):
    st.r[r] = v if v is not None else TOP
    if eq is not None:
        st.eq[r] = eq
    else:
        st.eq.pop(r, None)
    p = REGPAIR.get(r)
    if p:
        st.p16.pop(p, None)
    if st.zsrc == r:
        st.zsrc = None
    if r == 'A':
        st.cmp = None


def setflags(st, fl):
    for k, v in fl.items():
        st.f[k] = v


class Fwd:
    def __init__(s, an):
        s.an = an
        s.P = an.P
        s.trk = {}

    def trackable(s, key):
        if key is None:
            return False
        r = s.trk.get(key)
        if r is None:
            b = s.an.ubit.get(key)
            r = b is not None and not (s.an.isr_w & b)
            s.trk[key] = r
        return r

    def kill_key(s, st, key):
        st.mem.pop(key, None)
        for r in [r for r, e in st.eq.items() if e == key]:
            del st.eq[r]

    def kill_range(s, st, i, lo, hi):
        if hi - lo > 4096:
            s.kill_all(st); return
        for a in range(lo, hi + 1):
            a &= 0xFFFF
            if a >= 0xC000 and i.space < 0:
                for sg in range(s.P.nseg):
                    s.kill_key(st, model.mkey(sg, a))
            else:
                s.kill_key(st, model.mkey(i.space, a))

    def kill_all(s, st):
        st.mem.clear(); st.eq.clear()

    def kill_bits(s, st, bits):
        if bits == s.an.MALL:
            s.kill_all(st); return
        for key in list(st.mem):
            if s.an.ubit.get(key, 0) & bits:
                del st.mem[key]
        for r in [r for r, e in st.eq.items() if s.an.ubit.get(e, 0) & bits]:
            del st.eq[r]

    def addr_of(s, st, i, o):
        """(lo, hi) address range of a memory operand, or None"""
        if o[1] is None:
            if i.smc_op:
                return None
            return (o[2], o[2])
        rng = pair_range(st, o[1]) or s.an.hint_range(i, o[1])
        if rng is None:
            return None
        lo, hi = rng[0] + o[2], rng[1] + o[2]
        if lo < 0 or hi > 0xFFFF:
            return None
        return (lo, hi)

    def read(s, st, i, o, off=0):
        rng = s.addr_of(st, i, o)
        if rng is None or rng[0] != rng[1]:
            return TOP, None
        a = (rng[0] + off) & 0xFFFF
        key = model.mkey(i.space, a)
        if not s.trackable(key):
            return TOP, None
        if key in st.mem:
            return st.mem[key], key
        return TOP, key

    def write(s, st, i, o, v, off=0, src=None):
        rng = s.addr_of(st, i, o)
        if rng is None:
            s.kill_all(st); return
        lo, hi = rng[0] + off, rng[1] + off
        if lo != hi:
            s.kill_range(st, i, lo, hi); return
        a = lo & 0xFFFF
        key = model.mkey(i.space, a)
        if key is None:
            s.kill_range(st, i, a, a); return
        s.kill_key(st, key)
        if s.trackable(key):
            if v is not None and v != TOP:
                st.mem[key] = v
            if src is not None and not dom.single(v if v is not None else TOP):
                st.eq[src] = key

    def opval(s, st, i, o):
        """value of an 8-bit operand -> (av, eq key)"""
        if isinstance(o, str):
            return st.r[o], st.eq.get(o)
        if o[0] == 'n':
            return (TOP if i.smc_op else K(o[1])), None
        if o[0] == 'm':
            return s.read(st, i, o)
        return TOP, None

    def transfer(s, st, i):
        """the state after i (flag provenance cleared wherever i redefines the flags it describes)"""
        mn = i.mn
        sets_cmp = mn == 'CP'
        sets_zsrc = (mn in ('ADD', 'ADC', 'SUB', 'SBC', 'AND', 'XOR', 'OR') and not (len(i.ops) == 2 and i.ops[0] in ('HL', 'IX', 'IY'))) \
            or (mn in ('INC', 'DEC') and not (isinstance(i.ops[0], str) and (i.ops[0] in PAIR or i.ops[0] == 'SP'))) \
            or (mn in z80.ROT and isinstance(i.ops[0], str)) or mn in ('DAA', 'NEG')
        u, dfn = z80.effects(i)
        st = s._transfer(st, i)
        if (dfn & (z80.RB['fC'] | z80.RB['fZ'] | z80.RB['fS'])) and not sets_cmp:
            st.cmp = None
        if (dfn & (z80.RB['fZ'] | z80.RB['fS'])) and not sets_zsrc:
            st.zsrc = None
        return st

    def _transfer(s, st, i):
        mn, ops = i.mn, i.ops
        if mn == 'LD':
            d, src = ops
            if isinstance(d, str) and d in ('SP',):
                st.stk = None; return st
            if d == 'SP' or (isinstance(src, str) and src == 'SP'):
                return st
            if isinstance(d, str) and d in ('I', 'R'):
                return st
            if isinstance(src, str) and src in ('I', 'R'):
                setr(st, 'A', TOP); setflags(st, dict(fS=None, fZ=None, fH=0, fPV=None, fN=0)); return st
            if isinstance(d, str) and d in PAIR:
                if isinstance(src, tuple) and src[0] == 'nn':
                    if i.smc_op:
                        set_pair(st, d, TOP, TOP)
                    else:
                        v = src[1]; set_pair(st, d, K(v >> 8), K(v & 255), (v, v))
                elif isinstance(src, tuple) and src[0] == 'm':
                    lo, el = s.read(st, i, src, 0); hi, eh = s.read(st, i, src, 1)
                    h_, l_ = PAIR[d]
                    setr(st, l_, lo, el); setr(st, h_, hi, eh)
                return st
            if isinstance(d, tuple) and d[0] == 'm' and isinstance(src, str) and src in PAIR:
                h_, l_ = PAIR[src]
                s.write(st, i, d, st.r[l_], 0, l_); s.write(st, i, d, st.r[h_], 1, h_)
                return st
            if isinstance(d, tuple) and src == 'SP':
                s.write(st, i, d, TOP, 0); s.write(st, i, d, TOP, 1)
                return st
            if isinstance(d, str) and src == ('m', None, 0) and False:
                pass
            if isinstance(d, tuple):
                v, e = s.opval(st, i, src)
                s.write(st, i, d, v, 0, src if isinstance(src, str) else None)
                return st
            v, e = s.opval(st, i, src)
            if isinstance(src, str):
                setr(st, d, v, e)
            else:
                setr(st, d, v, e)
            return st
        if mn == 'PUSH':
            p = ops[0]
            if st.stk is not None:
                if p == 'AF':
                    st.stk.append(('AF', st.r['A'], {k: st.f[k] for k in z80.FLAGS}))
                else:
                    st.stk.append(pair_val(st, p))
            return st
        if mn == 'POP':
            p = ops[0]
            top = st.stk.pop() if st.stk else None
            if p == 'AF':
                if top is not None and isinstance(top[0], str):
                    setr(st, 'A', top[1])
                    for k in z80.FLAGS:
                        st.f[k] = top[2].get(k)
                else:
                    setr(st, 'A', TOP)
                    for k in z80.FLAGS:
                        st.f[k] = None
                st.zsrc = None; st.cmp = None
            else:
                if top is not None and not isinstance(top[0], str):
                    set_pair(st, p, top[0], top[1])
                else:
                    set_pair(st, p, TOP, TOP)
            return st
        if mn == 'EX':
            if ops == ['AF', "AF'"]:
                a, a2 = st.r['A'], st.r["A'"]
                setr(st, 'A', a2); setr(st, "A'", a)
                for f in z80.FLAGS:
                    st.f[f], st.f[f + "'"] = st.f[f + "'"], st.f[f]
                st.zsrc = None; st.cmp = None
            elif ops == ['DE', 'HL']:
                d, e, h, l = st.r['D'], st.r['E'], st.r['H'], st.r['L']
                ed, ee, eh, el = st.eq.get('D'), st.eq.get('E'), st.eq.get('H'), st.eq.get('L')
                pd, ph = st.p16.get('DE'), st.p16.get('HL')
                zs = st.zsrc
                setr(st, 'D', h, eh); setr(st, 'E', l, el); setr(st, 'H', d, ed); setr(st, 'L', e, ee)
                if ph:
                    st.p16['DE'] = ph
                if pd:
                    st.p16['HL'] = pd
                st.zsrc = {'D': 'H', 'H': 'D', 'E': 'L', 'L': 'E'}.get(zs, zs)
            else:                                   # EX (SP),HL/IX/IY
                p = ops[1]
                top = st.stk.pop() if st.stk else None
                if st.stk is not None and top is not None:
                    st.stk.append(pair_val(st, p))
                elif st.stk is not None:
                    st.stk = None
                if top is not None and not isinstance(top[0], str):
                    set_pair(st, p, top[0], top[1])
                else:
                    set_pair(st, p, TOP, TOP)
            return st
        if mn == 'EXX':
            for a in ('B', 'C', 'D', 'E', 'H', 'L'):
                x, y = st.r[a], st.r[a + "'"]
                ex, ey = st.eq.get(a), st.eq.get(a + "'")
                setr(st, a, y, ey); setr(st, a + "'", x, ex)
            for p in ('BC', 'DE', 'HL'):
                x, y = st.p16.pop(p, None), st.p16.pop(p + "'", None)
                if y:
                    st.p16[p] = y
                if x:
                    st.p16[p + "'"] = x
            return st
        if mn in z80.ALU and not (len(ops) == 2 and ops[0] in ('HL', 'IX', 'IY')):
            o = ops[-1]
            if o == 'A':
                e = zdom._enum(lambda x, c: z80.c_alu(mn, x, x, c), [st.r['A']], st.f['fC'] if mn in ('ADC', 'SBC') else 0)
                if e is None:
                    if mn in ('XOR', 'SUB'):
                        e = (K(0), dict(fS=0, fZ=1, fH=0, fPV=(1 if mn == 'XOR' else 0), fN=(1 if mn == 'SUB' else 0), fC=0))
                    elif mn == 'CP':
                        e = (None, dict(fS=0, fZ=1, fH=0, fPV=0, fN=1, fC=0))
                    elif mn in ('AND', 'OR'):
                        r = st.r['A']
                        e = (r, dict(fS=dom.neg_of(r), fZ=dom.zero_of(r), fH=1 if mn == 'AND' else 0, fPV=None, fN=0, fC=0))
                    elif mn == 'SBC':
                        c = st.f['fC']
                        e = ((K(0) if c == 0 else K(255) if c == 1 else dom.from_set({0, 255})),
                             dict(fS=None if c is None else c, fZ=None if c is None else 1 - c, fH=None, fPV=0, fN=1, fC=c))
                    else:
                        r, fl = zdom.alu(mn, st.r['A'], st.r['A'], st.f['fC'])
                        e = (r, {k: None for k in fl})
                r, fl = e
                if mn != 'CP':
                    keep = st.eq.get('A') if mn in ('AND', 'OR') else None
                    setr(st, 'A', r, keep)
                setflags(st, fl)
                st.zsrc = 'A' if mn != 'CP' else None
                st.cmp = ('A', st.r['A']) if mn == 'CP' else None
                return st
            v, e = s.opval(st, i, o)
            r, fl = zdom.alu(mn, st.r['A'], v, st.f['fC'])
            if mn != 'CP':
                setr(st, 'A', r)
                st.zsrc = 'A'; st.cmp = None
            else:
                st.zsrc = None; st.cmp = v
            setflags(st, fl)
            return st
        if mn in ('INC', 'DEC'):
            o = ops[0]
            if isinstance(o, str) and (o in PAIR or o == 'SP'):
                if o == 'SP':
                    st.stk = None; return st
                h, l = pair_val(st, o)
                rng = st.p16.get(o)
                nh, nl = zdom.inc16((h, l), 1 if mn == 'INC' else -1)
                d = 1 if mn == 'INC' else -1
                nr = (rng[0] + d, rng[1] + d) if rng and 0 <= rng[0] + d and rng[1] + d <= 0xFFFF else None
                zs = st.zsrc
                set_pair(st, o, nh, nl, nr)
                return st
            v, e = s.opval(st, i, o)
            r, fl = zdom.incdec(mn, v)
            if isinstance(o, str):
                setr(st, o, r); st.zsrc = o
            else:
                s.write(st, i, o, r); st.zsrc = None
            setflags(st, fl); st.cmp = None
            return st
        if mn in ('ADD', 'ADC', 'SBC') and ops[0] in ('HL', 'IX', 'IY'):
            p, q = ops
            a = pair_val(st, p)
            b = pair_val(st, q) if q != 'SP' else (TOP, TOP)
            (h, l), fl = zdom.add16(mn, a, b, st.f['fC'])
            ra, rb = pair_range(st, p), pair_range(st, q) if q != 'SP' else None
            nr = None
            if mn == 'ADD' and ra and rb and ra[1] + rb[1] <= 0xFFFF and p != q:
                nr = (ra[0] + rb[0], ra[1] + rb[1])
            set_pair(st, p, h, l, nr)
            setflags(st, fl)
            if mn != 'ADD':
                st.zsrc = None; st.cmp = None
            return st
        if mn in ('RLCA', 'RRCA', 'RLA', 'RRA'):
            r, fl = zdom.rot(mn, st.r['A'], st.f['fC'])
            setr(st, 'A', r); setflags(st, fl)
            return st
        if mn in z80.ROT:
            o = ops[0]
            v, e = s.opval(st, i, o)
            r, fl = zdom.rot(mn, v, st.f['fC'])
            if isinstance(o, str):
                setr(st, o, r); st.zsrc = o
            else:
                s.write(st, i, o, r); st.zsrc = None
                if len(ops) > 1:
                    setr(st, ops[1], r)
            setflags(st, fl); st.cmp = None
            return st
        if mn == 'BIT':
            v, e = s.opval(st, i, ops[1])
            setflags(st, zdom.bit(ops[0][1], v)); st.zsrc = None; st.cmp = None
            return st
        if mn in ('SET', 'RES'):
            o = ops[1]
            v, e = s.opval(st, i, o)
            r = zdom.setres(mn, ops[0][1], v)
            if isinstance(o, str):
                setr(st, o, r)
            else:
                s.write(st, i, o, r)
                if len(ops) > 2:
                    setr(st, ops[2], r)
            return st
        if mn == 'DAA':
            setr(st, 'A', TOP)
            for k in z80.FLAGS:
                st.f[k] = None
            st.zsrc = 'A'
            return st
        if mn == 'CPL':
            setr(st, 'A', zdom.cpl(st.r['A'])); st.f['fH'] = 1; st.f['fN'] = 1
            return st
        if mn == 'NEG':
            r, fl = zdom.neg(st.r['A']); setr(st, 'A', r); setflags(st, fl); st.zsrc = 'A'
            return st
        if mn == 'SCF':
            st.f['fC'] = 1; st.f['fH'] = 0; st.f['fN'] = 0
            return st
        if mn == 'CCF':
            c = st.f['fC']
            st.f['fC'] = None if c is None else 1 - c; st.f['fH'] = None if c is None else c; st.f['fN'] = 0
            return st
        if mn == 'DJNZ':
            r, _ = zdom.incdec('DEC', st.r['B'])
            setr(st, 'B', r)
            return st
        if mn == 'IN':
            if ops[-1] == ('pc',):
                if len(ops) == 2:
                    setr(st, ops[0], TOP)
                setflags(st, dict(fS=None, fZ=None, fH=0, fPV=None, fN=0)); st.zsrc = None; st.cmp = None
            else:
                setr(st, 'A', TOP)
            return st
        if mn in ('LDI', 'LDD', 'LDIR', 'LDDR', 'CPI', 'CPD', 'CPIR', 'CPDR', 'INI', 'IND', 'INIR', 'INDR',
                  'OUTI', 'OUTD', 'OTIR', 'OTDR'):
            if mn.startswith('LD') or mn.startswith('IN'):
                s.kill_all(st)
            for p in ('HL', 'DE', 'BC'):
                set_pair(st, p, TOP, TOP)
            if mn in ('LDIR', 'LDDR'):
                set_pair(st, 'BC', K(0), K(0))
                setflags(st, dict(fH=0, fPV=0, fN=0))
            else:
                for k in z80.FLAGS:
                    if mn.startswith('LD') and k in ('fS', 'fZ', 'fC'):
                        continue
                    st.f[k] = None
            if mn in ('INI', 'IND', 'INIR', 'INDR', 'OUTI', 'OUTD', 'OTIR', 'OTDR'):
                setr(st, 'B', TOP)
            st.zsrc = None; st.cmp = None
            return st
        if mn in ('RLD', 'RRD'):
            setr(st, 'A', TOP); s.write(st, i, ('m', 'HL', 0), TOP)
            for k in ('fS', 'fZ', 'fPV'):
                st.f[k] = None
            st.f['fH'] = 0; st.f['fN'] = 0; st.zsrc = None
            return st
        # NOP DI EI IM HALT OUT JP JR RET CALL RST: no data effect here
        return st


_CC = z80.CCFLAG


def edge_ok(st, e):
    if e is None:
        return True
    if e[0] == 'smc':                     # a patched jump: taken to any of its targets
        if e[1] is None:
            return True
        fl, v = _CC[e[1]]
        return st.f[fl] is None or st.f[fl] == v
    if e[0] == 'djnz':
        b = st.r['B']                   # B already decremented
        if e[1]:
            return not (dom.single(b) and b[0] == 0)
        return dom.contains(b, 0)
    _, cc, taken = e
    fl, v = _CC[cc]
    want = v if taken else 1 - v
    return st.f[fl] is None or st.f[fl] == want


def refine(st, e):
    if e is None:
        return st
    if e[0] == 'smc':
        return refine(st, ('cc', e[1], True)) if e[1] else st
    if e[0] == 'djnz':
        b = st.r['B']
        st.r['B'] = (dom.refine_ne(b, K(0)) if e[1] else dom.meet(b, K(0))) or b
        return st
    _, cc, taken = e
    fl, v = _CC[cc]
    val = v if taken else 1 - v
    st.f[fl] = val
    if fl == 'fZ':
        if st.zsrc:
            r = st.r[st.zsrc]
            n = dom.refine_zero(r, val)
            if n is not None:
                st.r[st.zsrc] = n
        elif st.cmp is not None and st.cmp[0] != 'A':
            a = st.r['A']
            n = dom.refine_eq(a, st.cmp) if val == 1 else dom.refine_ne(a, st.cmp)
            if n is not None:
                st.r['A'] = n
    if fl == 'fC' and st.cmp is not None and st.cmp[0] != 'A':
        a = st.r['A']
        n = dom.refine_lt(a, st.cmp) if val == 1 else dom.refine_ge(a, st.cmp)
        if n is not None:
            st.r['A'] = n
    if fl == 'fS' and st.zsrc:
        n = dom.refine_neg(st.r[st.zsrc], val)
        if n is not None:
            st.r[st.zsrc] = n
    return st


def run_forward(an):
    P = an.P
    F = Fwd(an)
    an.fwd = F
    IN = {}
    visits = collections.Counter()
    wl = collections.deque()
    inq = set()

    def push(k):
        if k not in inq:
            inq.add(k); wl.append(k)
    hooks = set()
    dks5 = None
    for nm, (sg, a) in P.hooks.items():
        if nm in ('ENTRY', 'XX21', 'SOPR'):
            continue
        k = (sg if a >= 0xC000 else -1, a)
        hooks.add(k)
        if nm == 'DKS5':
            dks5 = k
    callonly = {e for e, kinds in an.entries.items() if kinds == ['call']}
    for e, kinds in an.entries.items():
        if e not in callonly:
            IN[e] = St(); push(e)
    for k in an.ctx:
        pass
    for i in P.order:                       # code no entry reaches (after patched jumps, data...)
        if i.key not in an.ctx and i.key not in IN:
            IN[i.key] = St(); push(i.key)
    ret_state = {}
    callers_of_ret = collections.defaultdict(set)     # RET key -> call keys depending on it
    rets_of = {}

    def callee_rets(t):
        r = rets_of.get(t)
        if r is None:
            r = [k for k in an.bodies.get(t, ()) if k in an.ret and k not in an.tail]
            rets_of[t] = r
        return r

    def post_call(st, k, i):
        kind, t = an.call[k]
        e = an.callee_eff(k)
        if e is None or e.get('bad') or t is None:
            n = St(); n.stk = st.stk
            return n
        n = st.clone()
        md = e['maydef']
        rs = None
        rl = callee_rets(t)
        tails = any(kk in an.tail for kk in an.bodies.get(t, ()))
        for rk in rl:
            callers_of_ret[rk].add(k)
            s2 = IN.get(rk)
            if s2 is None:
                continue
            if rs is None:
                rs = s2.clone()
            else:
                rs.join(s2)
        if tails:
            rs = None                           # returns through a tail call too: what it may define is unknown
        elif rs is None:
            return None                         # no RET reached yet (or never returns): wait
        for r in R8:
            if md & z80.RB[r]:
                setr(n, r, rs.r[r] if rs is not None else TOP)
        for f in FLG:
            if md & z80.RB[f]:
                n.f[f] = rs.f[f] if rs is not None else None
        if md & z80.FL:
            n.zsrc = None; n.cmp = None
        F.kill_bits(n, e['mw'])
        if kind == 'F':
            set_pair(n, 'HL', K(an.zcfg >> 8), K(an.zcfg & 255)) if an.zcfg is not None else set_pair(n, 'HL', TOP, TOP)
        if kind in ('F', 'G'):
            setr(n, "A'", TOP); setr(n, "B'", K(0x7F))
            for f in z80.FLAGS:
                n.f[f + "'"] = None
            if kind == 'G' and not (an.S.get(t, {}).get('maydef', 0) & z80.rbits('HL')):
                set_pair(n, 'HL', K(t[1] >> 8), K(t[1] & 255))
        return n

    def entry_state(st, k):
        kind, t = an.call[k]
        n = st.clone()
        n.stk = []
        if kind in ('F', 'G'):
            set_pair(n, 'HL', K(t[1] >> 8), K(t[1] & 255))
            setr(n, "A'", TOP); setr(n, "B'", K(0x7F))
            for f in z80.FLAGS:
                n.f[f + "'"] = None
        n.zsrc = None; n.cmp = None
        return n

    def merge(t, st):
        if t not in IN:
            IN[t] = st; push(t); return
        visits[t] += 1
        w = 0 if visits[t] < 12 else (1 if visits[t] < 40 else 2)
        if IN[t].join(st, w):
            push(t)
    steps = 0
    while wl:
        steps += 1
        if steps > 3000000:
            an.notes.append('forward: step budget exceeded (NOT a fixpoint)')
            break
        k = wl.popleft(); inq.discard(k)
        i = P.ins[k]
        st = IN[k].clone()
        if k in hooks:
            F.kill_all(st)
            if k == dks5:
                setr(st, 'C', TOP)
        if k in an.unk and not (i.mn == 'RET' and i.cc):
            continue
        if k in an.call:
            kind, t = an.call[k]
            if t is not None and t in callonly:
                merge(t, entry_state(st, k))
            if k in an.tail:
                if i.cc:
                    for (s2, e) in an.succ[k]:
                        if edge_ok(st, e):
                            merge(s2, refine(st.clone(), e))
                continue
            nst = post_call(st, k, i)
            for (s2, e) in an.succ[k]:
                if e is not None:              # CALL cc: not taken -> caller's state; taken -> post
                    if edge_ok(st, ('cc', e[1], False)):
                        merge(s2, refine(st.clone(), ('cc', e[1], False)))
                    if nst is not None and edge_ok(st, ('cc', e[1], True)):
                        merge(s2, nst.clone())
                elif nst is not None:
                    merge(s2, nst)
            continue
        st = F.transfer(st, i)
        if an.isr_clob:
            for r in R8:
                if an.isr_clob & z80.RB[r]:
                    setr(st, r, TOP)
        if k in an.ret:
            for c in callers_of_ret.get(k, ()):
                push(c)
        for (s2, e) in an.succ[k]:
            if not edge_ok(st, e):
                continue
            merge(s2, refine(st.clone(), e) if e is not None else st.clone())
    an.fwd_steps = steps
    return IN


