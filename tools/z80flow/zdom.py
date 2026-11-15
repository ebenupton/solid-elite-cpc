"""zdom -- the Z80's 8-bit operations on dom's abstract bytes, flags 0 / 1 / None.

Every operation is exact when its operands are small sets (it enumerates the concrete Z80
semantics of z80.py) and falls back to dom's interval / known-bits arithmetic otherwise
(sound over-approximation: H and parity-PV become unknown).  `python3 zdom.py` checks every
operation against the concrete semantics on random abstract operands.
"""
import dom
from dom import C as K, TOP, vset, from_set, single
import z80

ENUM = 512


def _enum(f, avs, cin):
    """f(*concrete, c) -> (result or None, flags); enumerate if small"""
    ss = [vset(a) for a in avs]
    if any(s is None for s in ss):
        return None
    cs = [cin] if cin in (0, 1) else [0, 1]
    n = len(cs)
    for s in ss:
        n *= len(s)
    if n > ENUM:
        return None
    res = set(); fl = {}
    def rec(k, vals):
        if k == len(ss):
            for c in cs:
                r, ff = f(*vals, c)
                if r is not None:
                    res.add(r)
                for kk, v in ff.items():
                    if kk not in fl:
                        fl[kk] = v
                    elif fl[kk] != v:
                        fl[kk] = None
            return
        for v in ss[k]:
            rec(k + 1, vals + [v])
    rec(0, [])
    return (from_set(res) if res else None), fl


def _zs(r, fl):
    fl['fS'] = dom.neg_of(r); fl['fZ'] = dom.zero_of(r)
    return fl


def alu(op, a, b, c):
    """-> (result (None for CP), flags)"""
    if a is None or b is None:
        return None, {f: None for f in z80.FLAGS}
    e = _enum(lambda x, y, cc: z80.c_alu(op, x, y, cc), [a, b], c if op in ('ADC', 'SBC') else 0)
    if e is not None:
        r, fl = e
        return (None if op == 'CP' else r), fl
    if op in ('ADD', 'ADC'):
        r, co, ov = dom.add(a, b, c if op == 'ADC' else 0)
        fl = dict(fC=co, fPV=ov, fN=0, fH=None)
    elif op in ('SUB', 'SBC', 'CP'):
        cz = c if op == 'SBC' else 0
        r, co, ov = dom.sub(a, b, None if cz is None else 1 - cz)
        fl = dict(fC=None if co is None else 1 - co, fPV=ov, fN=1, fH=None)
        if op == 'CP':
            cf, z, n, d = dom.cmp(a, b)
            fl['fC'] = None if cf is None else 1 - cf
            fl['fZ'] = z; fl['fS'] = n
            return None, fl
    else:
        r = {'AND': dom.land, 'OR': dom.lor, 'XOR': dom.leor}[op](a, b)
        fl = dict(fC=0, fN=0, fH=1 if op == 'AND' else 0, fPV=None)
    if r is None:
        r = TOP
    return r, _zs(r, fl)


def incdec(op, a):
    e = _enum(lambda x, cc: z80.c_incdec(op, x), [a], 0)
    if e is not None:
        return e
    if op == 'INC':
        r, co, ov = dom.add(a, K(1), 0)
        fl = dict(fN=0, fH=None, fPV=ov)
    else:
        r, co, ov = dom.sub(a, K(1), 1)
        fl = dict(fN=1, fH=None, fPV=ov)
    return r, _zs(r, fl)


def rot(op, a, c):
    """RLC RRC RL RR SLA SRA SLL SRL and RLCA RRCA RLA RRA -> (result, flags)"""
    short = op in ('RLCA', 'RRCA', 'RLA', 'RRA')
    e = _enum(lambda x, cc: z80.c_rot_flags(op, x, cc), [a], c if op in ('RL', 'RR', 'RLA', 'RRA') else 0)
    if e is not None:
        return e
    base = op[:-1] if short else op
    if base in ('RLC', 'RL', 'SLA', 'SLL'):
        cin = {'RLC': dom.bit_of(a, 7), 'RL': c, 'SLA': 0, 'SLL': 1}[base]
        r, co = dom.asl(a, cin)
    else:
        cin = {'RRC': dom.bit_of(a, 0), 'RR': c, 'SRL': 0, 'SRA': dom.bit_of(a, 7)}[base]
        r, co = dom.lsr(a, cin)
    if r is None:
        r = TOP
    fl = dict(fC=co, fH=0, fN=0)
    if not short:
        fl['fPV'] = None
        _zs(r, fl)
    return r, fl


def bit(k, a):
    b = dom.bit_of(a, k)
    z = None if b is None else 1 - b
    return dict(fZ=z, fPV=z, fH=1, fN=0, fS=(0 if k != 7 else (None if z is None else 1 - z)))


def setres(op, k, a):
    m = 1 << k
    if op == 'SET':
        return dom.lor(a, K(m))
    return dom.land(a, K(0xFF ^ m))


def cpl(a):
    return dom.lnot(a)


def neg(a):
    r, fl = alu('SUB', K(0), a, 0)
    return r, fl


def add16(op, hl, rr, c):
    """pairs as (hi, lo) abstract bytes -> ((hi, lo), flags)"""
    (h1, l1), (h2, l2) = hl, rr
    cin = c if op != 'ADD' else 0
    if op == 'SBC':
        lo, fl_lo = alu('SBC', l1, l2, cin)
        hi, fl = alu('SBC', h1, h2, fl_lo.get('fC'))
    else:
        lo, fl_lo = alu('ADC', l1, l2, cin)
        hi, fl = alu('ADC', h1, h2, fl_lo.get('fC'))
    if op == 'ADD':
        return (hi, lo), dict(fC=fl['fC'], fH=fl['fH'], fN=0)
    z = 1 if (fl_lo['fZ'] == 1 and fl['fZ'] == 1) else (0 if (fl_lo['fZ'] == 0 or fl['fZ'] == 0) else None)
    return (hi, lo), dict(fC=fl['fC'], fH=fl['fH'], fN=1 if op == 'SBC' else 0, fS=fl['fS'], fZ=z,
                          fPV=fl['fPV'])


def inc16(pair, d):
    h, l = pair
    if d > 0:
        lo, _, _ = dom.add(l, K(1), 0)
        cz = None if not dom.single(l) else (1 if l[0] == 0xFF else 0)
        if not dom.contains(l, 0xFF):
            cz = 0
        hi, _, _ = dom.add(h, K(0), cz)
    else:
        lo, _, _ = dom.sub(l, K(1), 1)
        bz = None if not dom.single(l) else (1 if l[0] == 0 else 0)
        if not dom.contains(l, 0):
            bz = 0
        hi, _, _ = dom.sub(h, K(0), None if bz is None else 1 - bz)
    return (hi or TOP, lo or TOP)


# ------------------------------------------------------------------ self test
if __name__ == '__main__':
    import random
    random.seed(7)

    def rand_av():
        k = random.random()
        if k < 0.35:
            return from_set(set(random.sample(range(256), random.randint(1, 6))))
        lo = random.randint(0, 255)
        hi = random.randint(lo, min(255, lo + random.choice([0, 1, 3, 15, 80, 255])))
        km = random.choice([0, 0, 0x0F, 0xF0, 0x01, 0x80, random.randint(0, 255)])
        v = random.randint(lo, hi)
        return dom.norm(lo, hi, km, v & km)

    def conc(a, lim=24):
        vs = [v for v in range(256) if dom.contains(a, v)]
        if len(vs) > lim:
            vs = random.sample(vs, lim) + [vs[0], vs[-1]]
        return vs

    bad = 0; checks = 0

    def chk(r, fl, cr, cf, what):
        global bad, checks
        checks += 1
        if cr is not None and r is not None and not dom.contains(r, cr):
            bad += 1; print('BAD value', what, dom.fmt(r), cr)
        for k, v in cf.items():
            if fl.get(k) is not None and fl[k] != v:
                bad += 1; print('BAD flag', what, k, fl[k], v); break

    for it in range(int(__import__("os").environ.get("ZDOM_N", "800"))):
        a, b = rand_av(), rand_av()
        if a is None or b is None:
            continue
        for op in z80.ALU:
            for c in (0, 1, None):
                r, fl = alu(op, a, b, c)
                for x in conc(a, 16):
                    for y in conc(b, 16):
                        for cc in ([c] if c is not None else [0, 1]):
                            cr, cf = z80.c_alu(op, x, y, cc if op in ('ADC', 'SBC') else 0)
                            chk(r, fl, cr, cf, (op, dom.fmt(a), dom.fmt(b), c, x, y))
        for op in ('INC', 'DEC'):
            r, fl = incdec(op, a)
            for x in conc(a):
                cr, cf = z80.c_incdec(op, x); chk(r, fl, cr, cf, (op, x))
        for op in ('RLC', 'RRC', 'RL', 'RR', 'SLA', 'SRA', 'SLL', 'SRL', 'RLCA', 'RRCA', 'RLA', 'RRA'):
            for c in (0, 1, None):
                r, fl = rot(op, a, c)
                for x in conc(a):
                    for cc in ([c] if c is not None else [0, 1]):
                        cr, cf = z80.c_rot_flags(op, x, cc); chk(r, fl, cr, cf, (op, x, cc))
        for k in range(8):
            fl = bit(k, a)
            for x in conc(a):
                chk(None, fl, None, z80.c_bit(k, x), ('BIT', k, x))
            for op in ('SET', 'RES'):
                r = setres(op, k, a)
                for x in conc(a):
                    chk(r, {}, x | (1 << k) if op == 'SET' else x & ~(1 << k), {}, (op, k, x))
        r, fl = neg(a)
        for x in conc(a):
            cr, cf = z80.c_neg(x); chk(r, fl, cr, cf, ('NEG', x))
        r = cpl(a)
        for x in conc(a):
            chk(r, {}, x ^ 0xFF, {}, ('CPL', x))
        # 16-bit
        h1, l1, h2, l2 = a, b, rand_av(), rand_av()
        if h2 is None or l2 is None:
            continue
        for op in ('ADD', 'ADC', 'SBC'):
            for c in (0, 1, None):
                (rh, rl), fl = add16(op, (h1, l1), (h2, l2), c)
                for _ in range(40):
                    x = random.choice(conc(h1)) * 256 + random.choice(conc(l1))
                    y = random.choice(conc(h2)) * 256 + random.choice(conc(l2))
                    cc = c if c is not None else random.randint(0, 1)
                    cr, cf = z80.c_add16(op, x, y, cc if op != 'ADD' else 0)
                    checks += 1
                    if not (dom.contains(rh, cr >> 8) and dom.contains(rl, cr & 255)):
                        bad += 1; print('BAD16', op, x, y, cc)
                    for k, v in cf.items():
                        if fl.get(k) is not None and fl[k] != v:
                            bad += 1; print('BAD16 flag', op, k, x, y, cc); break
        for d in (1, -1):
            rh, rl = inc16((h1, l1), d)
            for _ in range(30):
                x = random.choice(conc(h1)) * 256 + random.choice(conc(l1))
                y = (x + d) & 0xFFFF
                checks += 1
                if not (dom.contains(rh, y >> 8) and dom.contains(rl, y & 255)):
                    bad += 1; print('BADinc16', d, x)
    print(f'zdom self-test: {checks} checks, bad {bad}')
