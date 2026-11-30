"""annotate -- a copy of the linked source with what the analyses know at every instruction.

Every instruction line of build/out/elite.asm gets a trailing comment

    LD A,(HL)    ;| A=? B=$00 C=0..3 D=$00 E=? H=$4F L=?  SZHVNC=??0?01  HL=&4F00..&4FFF | (HL)=? |
                    in:B C D H L fC out:A B C D fC | x123.4 2n =246.8

the state BEFORE the instruction (forward.py): each 8-bit register's abstract value (dom.fmt: $xx one
value, lo..hi, {a,b} a set, %bits known bits, ? anything), `≡name` when the register equals that
memory byte, other registers (IX/IY halves, the shadow set) only when something is known about them;
the flags as one string over S Z H V(P/V) N C (0, 1 or ?); a pair's 16-bit range when the bytes alone
lose it; `stk:n` the routine's pushes outstanding; the memory operand's address and value; then the
liveness (analysis.py) of registers, flags and stack slots (stkN = slot N, l/h one byte) into and out
of the instruction, `dead` for a store whose bytes nobody reads; then the profile: executions per
main-loop iteration, the static cost in NOPs, NOPs/iteration.  `never`/`always`: a conditional the
known flags decide.  `UNREACHED`: no state reaches it.  `SMC-op`/`SMC-opc`: its operand/opcode is
patched at run time (the value in the listing is not the one that runs).
"""
import dom, z80
from dom import TOP
import model
from analysis import rstr, RALL, SLOTALL
from forward import pair_range, edge_ok

SHOW8 = ['A', 'B', 'C', 'D', 'E', 'H', 'L']
OTHER8 = ['IXH', 'IXL', 'IYH', 'IYL', "A'", "B'", "C'", "D'", "E'", "H'", "L'"]


def vf(P, st, r):
    s = dom.fmt(st.r[r])
    e = st.eq.get(r)
    if e is not None:
        s += '≡' + model.kname(P, e)
    return s


def flags_str(st, shadow=False):
    sfx = "'" if shadow else ''
    out = ''
    for f in z80.FLAGS:
        v = st.f[f + sfx]
        out += '?' if v is None else str(v)
    return out


def state_str(an, st, i=None):
    P = an.P
    if st is None:
        return 'UNREACHED'
    parts = [f'{r}={vf(P, st, r)}' for r in SHOW8]
    for r in OTHER8:
        if st.r[r] != TOP or r in st.eq:
            parts.append(f'{r}={vf(P, st, r)}')
    parts.append('SZHVNC=' + flags_str(st))
    sh = flags_str(st, True)
    if sh != '??????':
        parts.append("SZHVNC'=" + sh)
    for p in ('BC', 'DE', 'HL', 'IX', 'IY'):
        rg = st.p16.get(p)
        if rg and rg[0] != rg[1]:
            parts.append(f'{p}=&{rg[0]:04X}..&{rg[1]:04X}')
        elif rg is None and p in ('IX', 'IY'):
            pass
    if st.stk is not None and st.stk:
        parts.append(f'stk:{len(st.stk)}')
    elif st.stk is None:
        parts.append('stk:?')
    return ' '.join(parts)


def mem_str(an, st, i):
    """the memory operand(s): address (range) and value"""
    P = an.P
    out = []
    if st is None:
        return ''
    for rw, o, w in z80.mem_ops(i):
        if o[1] is None:
            rng = None if i.smc_op else (o[2], o[2])
        else:
            rng = pair_range(st, o[1]) or an.hint_range(i, o[1])
            if rng:
                rng = (rng[0] + o[2], rng[1] + o[2])
        if rng is None:
            out.append(f'({_on(o)})=?' + ('' if rw == 'r' else ' (store anywhere)'))
            continue
        if rng[0] == rng[1]:
            vals = []
            for k in range(w):
                key = model.mkey(i.space, (rng[0] + k) & 0xFFFF)
                v = st.mem.get(key) if key is not None else None
                vals.append(dom.fmt(v) if v is not None else '?')
            nm = model.kname(P, model.mkey(i.space, rng[0]) or rng[0])
            tag = nm if o[1] is None else f'{_on(o)}={nm}'
            out.append(f'{tag}' + ('=' + '/'.join(vals) if rw == 'r' or True else ''))
        else:
            out.append(f'({_on(o)})=&{rng[0]:04X}..&{rng[1]:04X}')
    return ' '.join(out)


def _on(o):
    if o[1] is None:
        return f'&{o[2]:04X}'
    if o[1] in ('IX', 'IY'):
        return f'{o[1]}{o[2]:+d}'
    return o[1]


def branch_note(an, st, i):
    if st is None or not (i.cc or i.mn == 'DJNZ'):
        return ''
    if i.mn == 'DJNZ':
        b = st.r['B']
        nb, _ = __import__('zdom').incdec('DEC', b)
        if dom.single(nb) and nb[0] == 0:
            return ' never'
        if not dom.contains(nb, 0):
            return ' always'
        return ''
    t = edge_ok(st, ('cc', i.cc, True)); n = edge_ok(st, ('cc', i.cc, False))
    if not t:
        return ' never'
    if not n:
        return ' always'
    return ''


def live_str(an, i):
    li = an.live_in.get(i.key, 0); lo = an.live_out.get(i.key, 0)
    if i.key in an.dirty:                    # no stack model here: slots mean nothing
        li &= ~SLOTALL; lo &= ~SLOTALL
    s = f'in:{rstr(li & (RALL | SLOTALL))} out:{rstr(lo & (RALL | SLOTALL))}'
    r, w, wm, side = an.mem_rw(i)
    if w and not side and wm and not (lo & wm):
        s += ' dead'
    return s


def prof_str(F, i):
    if F is None or not F.ok:
        return f'{i.cost}n' + (f'/{i.cost_t}' if i.cost_t is not None else '')
    pi = F.per_iter(i)
    c = f'{i.cost}' + (f'/{i.cost_t}' if i.cost_t is not None else '')
    return f'x{pi:.2f} {c}n ={F.nops_iter(i):.1f}'


def annotation(an, F, i):
    st = an.fin.get(i.key)
    smc = (' SMC-opc' if i.smc_opc else '') + (' SMC-op' if i.smc_op else '')
    unk = f' EXIT?({an.unk[i.key]})' if i.key in an.unk else ''
    m = mem_str(an, st, i)
    return (f';| {state_str(an, st, i)}{branch_note(an, st, i)}{smc}{unk}'
            + (f' | {m}' if m else '') + f' | {live_str(an, i)} | {prof_str(F, i)}')


def write(an, F, path):
    P = an.P
    out = []
    for n, src in enumerate(P.asm, 1):
        i = P.line_ins.get(n)
        if i is None:
            out.append(src)
            continue
        out.append(f'{src.rstrip():40s} {annotation(an, F, i)}')
    open(path, 'w').write('\n'.join(out) + '\n')
