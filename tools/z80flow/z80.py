"""z80 -- decoder, CPC timings (whole NOPs), concrete semantics, register/flag effects.

An instruction decodes to an Ins:
    mn      mnemonic ('LD', 'ADD', 'JR', ...)
    ops     operands, each one of
              'A' 'B' .. 'L' 'IXH' 'IXL' 'IYH' 'IYL'      8-bit registers
              'BC' 'DE' 'HL' 'SP' 'AF' 'IX' 'IY' "AF'"     16-bit registers
              ('n', v) ('nn', v)                           immediates
              ('m', base, disp)                            memory: base None = absolute (disp = address),
                                                           else 'HL' 'BC' 'DE' 'IX' 'IY' 'SP' (+disp)
              ('p', n) port n, ('pc',) port (C), ('b', k) bit number, cond strings in .cc
    cc      condition ('NZ' 'Z' 'NC' 'C' 'PO' 'PE' 'P' 'M') or None
    tgt     JP/JR/DJNZ/CALL/RST target address (None for JP (HL) etc.)
    n       length; opnd: offsets of the operand (immediate/displacement/address) bytes
    cost    NOPs (not taken / no repeat); cost_t NOPs when taken / repeating
"""

R8 = ['B', 'C', 'D', 'E', 'H', 'L', None, 'A']
RP = ['BC', 'DE', 'HL', 'SP']
RP2 = ['BC', 'DE', 'HL', 'AF']
CC = ['NZ', 'Z', 'NC', 'C', 'PO', 'PE', 'P', 'M']
ALU = ['ADD', 'ADC', 'SUB', 'SBC', 'AND', 'XOR', 'OR', 'CP']
ROT = ['RLC', 'RRC', 'RL', 'RR', 'SLA', 'SRA', 'SLL', 'SRL']
FLAGS = ['fS', 'fZ', 'fH', 'fPV', 'fN', 'fC']
CCFLAG = {'NZ': ('fZ', 0), 'Z': ('fZ', 1), 'NC': ('fC', 0), 'C': ('fC', 1),
          'PO': ('fPV', 0), 'PE': ('fPV', 1), 'P': ('fS', 0), 'M': ('fS', 1)}
PAIRS = {'BC': ('B', 'C'), 'DE': ('D', 'E'), 'HL': ('H', 'L'), 'IX': ('IXH', 'IXL'),
         'IY': ('IYH', 'IYL'), 'AF': ('A', None), 'SP': (None, None)}


class Ins:
    # (attributes set by decode and by model.py / analysis.py)

    def __init__(s):
        s.ops = []; s.cc = None; s.tgt = None; s.opnd = set(); s.cost = 1; s.cost_t = None
        s.pfx = None; s.smc_op = False; s.smc_opc = False; s.labels = []

    def dis(s):
        def f(o):
            if isinstance(o, str):
                return o
            if o[0] == 'n':
                return f'&{o[1]:02X}'
            if o[0] == 'nn':
                return f'&{o[1]:04X}'
            if o[0] == 'm':
                if o[1] is None:
                    return f'(&{o[2]:04X})'
                if o[1] in ('IX', 'IY'):
                    return f'({o[1]}{o[2]:+d})'
                return f'({o[1]})'
            if o[0] == 'p':
                return f'(&{o[1]:02X})'
            if o[0] == 'pc':
                return '(C)'
            if o[0] == 'b':
                return str(o[1])
            return str(o)
        a = [s.cc] if s.cc else []
        if s.mn in ('JP', 'JR', 'DJNZ', 'CALL', 'RST') and s.tgt is not None:
            a.append(f'&{s.tgt:04X}')
        else:
            a += [f(o) for o in s.ops]
        return s.mn + (' ' + ','.join(a) if a else '')


def s8(v):
    return v - 256 if v > 127 else v


def decode(mem, pc):
    """mem: callable addr -> byte.  Returns an Ins (mn '?' for an undecodable byte)."""
    i = Ins(); i.addr = pc
    p = pc
    b = mem(p); p += 1
    idx = None
    if b in (0xDD, 0xFD):
        idx = 'IX' if b == 0xDD else 'IY'
        i.pfx = idx
        b = mem(p); p += 1
        if b in (0xDD, 0xFD, 0xED):
            i.mn = 'NOP*'; i.n = 1; i.cost = 1; i.bytes = [mem(pc)]
            return i

    def imm8():
        nonlocal p
        v = mem(p); i.opnd.add(p - pc); p += 1
        return v

    def imm16():
        nonlocal p
        v = mem(p) | (mem(p + 1) << 8); i.opnd.add(p - pc); i.opnd.add(p + 1 - pc); p += 2
        return v

    disp_cache = []

    def r8(k, hl_ok=True):
        """register k of R8, with the index prefix: H/L -> IXH/IXL, (HL) -> (IX+d)"""
        nonlocal p
        if k == 6:
            if idx:
                if not disp_cache:
                    d = s8(mem(p)); i.opnd.add(p - pc); p += 1; disp_cache.append(d)
                return ('m', idx, disp_cache[0])
            return ('m', 'HL', 0)
        r = R8[k]
        if idx and hl_ok and r in ('H', 'L'):
            return idx + r
        return r

    def rp(k, tab=RP):
        r = tab[k]
        if idx and r == 'HL':
            return idx
        return r

    x, y, z = b >> 6, (b >> 3) & 7, b & 7
    q, pp = y & 1, y >> 1
    X = 1 if idx else 0           # extra NOP for an index prefix
    if b == 0xCB:
        if idx:
            d = s8(mem(p)); i.opnd.add(p - pc); p += 1
            b2 = mem(p); p += 1
            x, y, z = b2 >> 6, (b2 >> 3) & 7, b2 & 7
            m = ('m', idx, d)
            if x == 0:
                i.mn = ROT[y]; i.ops = [m] + ([R8[z]] if z != 6 else []); i.cost = 7
            elif x == 1:
                i.mn = 'BIT'; i.ops = [('b', y), m]; i.cost = 6
            else:
                i.mn = 'RES' if x == 2 else 'SET'; i.ops = [('b', y), m] + ([R8[z]] if z != 6 else []); i.cost = 7
        else:
            b2 = mem(p); p += 1
            x, y, z = b2 >> 6, (b2 >> 3) & 7, b2 & 7
            r = R8[z] if z != 6 else ('m', 'HL', 0)
            if x == 0:
                i.mn = ROT[y]; i.ops = [r]; i.cost = 4 if z == 6 else 2
            elif x == 1:
                i.mn = 'BIT'; i.ops = [('b', y), r]; i.cost = 3 if z == 6 else 2
            else:
                i.mn = 'RES' if x == 2 else 'SET'; i.ops = [('b', y), r]; i.cost = 4 if z == 6 else 2
    elif b == 0xED and not idx:
        b2 = mem(p); p += 1
        x, y, z = b2 >> 6, (b2 >> 3) & 7, b2 & 7
        q, pp = y & 1, y >> 1
        if x == 1:
            if z == 0:
                i.mn = 'IN'; i.ops = ([R8[y]] if y != 6 else []) + [('pc',)]; i.cost = 4
            elif z == 1:
                i.mn = 'OUT'; i.ops = [('pc',), R8[y] if y != 6 else ('n', 0)]; i.cost = 4
            elif z == 2:
                i.mn = 'SBC' if q == 0 else 'ADC'; i.ops = ['HL', RP[pp]]; i.cost = 4
            elif z == 3:
                a = imm16()
                if q == 0:
                    i.mn = 'LD'; i.ops = [('m', None, a), RP[pp]]
                else:
                    i.mn = 'LD'; i.ops = [RP[pp], ('m', None, a)]
                i.cost = 6
            elif z == 4:
                i.mn = 'NEG'; i.cost = 2
            elif z == 5:
                i.mn = 'RETI' if y == 1 else 'RETN'; i.cost = 4
            elif z == 6:
                i.mn = 'IM'; i.ops = [('n', [0, 0, 1, 2, 0, 0, 1, 2][y])]; i.cost = 2
            else:
                i.mn = ['LD', 'LD', 'LD', 'LD', 'RRD', 'RLD', 'NOP*', 'NOP*'][y]
                i.ops = [['I', 'A'], ['R', 'A'], ['A', 'I'], ['A', 'R'], [], [], [], []][y]
                i.cost = 5 if y in (4, 5) else 3 if y < 4 else 2
        elif x == 2 and z <= 3 and y >= 4:
            i.mn = [['LDI', 'CPI', 'INI', 'OUTI'], ['LDD', 'CPD', 'IND', 'OUTD'],
                    ['LDIR', 'CPIR', 'INIR', 'OTIR'], ['LDDR', 'CPDR', 'INDR', 'OTDR']][y - 4][z]
            i.cost = 4 if z == 1 else 5
            if y >= 6:
                i.cost_t = 6
        else:
            i.mn = 'NOP*'; i.cost = 2
    elif x == 0:
        if z == 0:
            if y == 0:
                i.mn = 'NOP'; i.cost = 1
            elif y == 1:
                i.mn = 'EX'; i.ops = ['AF', "AF'"]; i.cost = 1
            else:
                d = s8(imm8())
                i.tgt = (p + d) & 0xFFFF
                if y == 2:
                    i.mn = 'DJNZ'; i.cost = 3; i.cost_t = 4
                elif y == 3:
                    i.mn = 'JR'; i.cost = 3
                else:
                    i.mn = 'JR'; i.cc = CC[y - 4]; i.cost = 2; i.cost_t = 3
        elif z == 1:
            if q == 0:
                i.mn = 'LD'; i.ops = [rp(pp), ('nn', imm16())]; i.cost = 3 + X
            else:
                i.mn = 'ADD'; i.ops = [rp(2), rp(pp)]; i.cost = 3 + X
        elif z == 2:
            if pp == 2:
                a = imm16()
                i.mn = 'LD'; i.ops = [('m', None, a), rp(2)] if q == 0 else [rp(2), ('m', None, a)]
                i.cost = 5 + X
            else:
                if pp == 3:
                    m = ('m', None, imm16()); i.cost = 4
                else:
                    m = ('m', RP[pp], 0); i.cost = 2
                i.mn = 'LD'; i.ops = [m, 'A'] if q == 0 else ['A', m]
        elif z == 3:
            i.mn = 'INC' if q == 0 else 'DEC'; i.ops = [rp(pp)]; i.cost = 2 + X
        elif z in (4, 5):
            r = r8(y)
            i.mn = 'INC' if z == 4 else 'DEC'; i.ops = [r]
            i.cost = (6 if idx else 3) if isinstance(r, tuple) else 1 + X
        elif z == 6:
            r = r8(y)
            i.mn = 'LD'; i.ops = [r, ('n', imm8())]
            i.cost = (6 if idx else 3) if isinstance(r, tuple) else 2 + X
        else:
            i.mn = ['RLCA', 'RRCA', 'RLA', 'RRA', 'DAA', 'CPL', 'SCF', 'CCF'][y]; i.cost = 1
    elif x == 1:
        if y == 6 and z == 6:
            i.mn = 'HALT'; i.cost = 1
        else:
            # with (IX+d) the other operand is a plain H/L
            mem_op = (y == 6 or z == 6)
            d_ = r8(y, hl_ok=not mem_op); s_ = r8(z, hl_ok=not mem_op)
            i.mn = 'LD'; i.ops = [d_, s_]
            if mem_op:
                i.cost = 5 if idx else 2
            else:
                i.cost = 1 + X
    elif x == 2:
        r = r8(z)
        i.mn = ALU[y]; i.ops = ['A', r] if y in (0, 1, 3) else [r]
        i.cost = (5 if idx else 2) if isinstance(r, tuple) else 1 + X
    else:
        if z == 0:
            i.mn = 'RET'; i.cc = CC[y]; i.cost = 2; i.cost_t = 4
        elif z == 1:
            if q == 0:
                i.mn = 'POP'; i.ops = [rp(pp, RP2)]; i.cost = 3 + X
            else:
                if pp == 0:
                    i.mn = 'RET'; i.cost = 3
                elif pp == 1:
                    i.mn = 'EXX'; i.cost = 1
                elif pp == 2:
                    i.mn = 'JP'; i.ops = [('m', idx or 'HL', 0)]; i.cost = 1 + X
                else:
                    i.mn = 'LD'; i.ops = ['SP', idx or 'HL']; i.cost = 2 + X
        elif z == 2:
            i.mn = 'JP'; i.cc = CC[y]; i.tgt = imm16(); i.cost = 3; i.cost_t = 3
        elif z == 3:
            if y == 0:
                i.mn = 'JP'; i.tgt = imm16(); i.cost = 3
            elif y == 2:
                i.mn = 'OUT'; i.ops = [('p', imm8()), 'A']; i.cost = 3
            elif y == 3:
                i.mn = 'IN'; i.ops = ['A', ('p', imm8())]; i.cost = 3
            elif y == 4:
                i.mn = 'EX'; i.ops = [('m', 'SP', 0), idx or 'HL']; i.cost = 7 if idx else 6
            elif y == 5:
                i.mn = 'EX'; i.ops = ['DE', 'HL']; i.cost = 1
            elif y == 6:
                i.mn = 'DI'; i.cost = 1
            else:
                i.mn = 'EI'; i.cost = 1
        elif z == 4:
            i.mn = 'CALL'; i.cc = CC[y]; i.tgt = imm16(); i.cost = 3; i.cost_t = 5
        elif z == 5:
            if q == 0:
                i.mn = 'PUSH'; i.ops = [rp(pp, RP2)]; i.cost = 4 + X
            else:
                i.mn = 'CALL'; i.tgt = imm16(); i.cost = 5
        elif z == 6:
            i.mn = ALU[y]; v = imm8()
            i.ops = ['A', ('n', v)] if y in (0, 1, 3) else [('n', v)]; i.cost = 2
        else:
            i.mn = 'RST'; i.tgt = y * 8; i.cost = 4
    i.n = p - pc
    i.bytes = [mem(pc + k) for k in range(i.n)]
    return i


# ------------------------------------------------------------------ effects
# register bit numbering for the liveness bitsets
REGNAMES = ['A', 'B', 'C', 'D', 'E', 'H', 'L', 'IXH', 'IXL', 'IYH', 'IYL',
            'fS', 'fZ', 'fH', 'fPV', 'fN', 'fC',
            "A'", "fS'", "fZ'", "fH'", "fPV'", "fN'", "fC'", "B'", "C'", "D'", "E'", "H'", "L'", 'SP']
RB = {n: 1 << k for k, n in enumerate(REGNAMES)}
NREG = len(REGNAMES)
RALL = (1 << NREG) - 1
FL = sum(RB[f] for f in FLAGS)
FLS = sum(RB[f + "'"] for f in FLAGS)
MAIN8 = ['A', 'B', 'C', 'D', 'E', 'H', 'L']


def rbits(*names):
    m = 0
    for n in names:
        if n is None:
            continue
        if n in RB:
            m |= RB[n]
        elif n == 'F':
            m |= FL
        elif n in PAIRS:
            h, l = PAIRS[n]
            if n == 'AF':
                m |= RB['A'] | FL
            elif n == 'SP':
                m |= RB['SP']
            else:
                m |= RB[h] | RB[l]
        elif n == "AF'":
            m |= RB["A'"] | FLS
    return m


def swap_bits(m, pairs):
    """permute bits: pairs of (name list a, name list b) swapped"""
    out = m
    for a, b in pairs:
        ma, mb = rbits(*a), rbits(*b)
        out &= ~(ma | mb)
        # shift each bit individually
        for x, y in zip(a, b):
            bx, by = rbits(x), rbits(y)
            if m & bx:
                out |= by
            if m & by:
                out |= bx
    return out


EXAF = [(['A'] + FLAGS, ["A'"] + [f + "'" for f in FLAGS])]
EXXP = [(['B', 'C', 'D', 'E', 'H', 'L'], ["B'", "C'", "D'", "E'", "H'", "L'"])]
EXDE = [(['D', 'E'], ['H', 'L'])]

ALLF = FLAGS
F_SZHPNC = FLAGS
F_HNC = ['fH', 'fN', 'fC']
F_SZHPN = ['fS', 'fZ', 'fH', 'fPV', 'fN']


def opregs(o):
    """registers an operand names as a value (8 or 16 bit), or that its address uses"""
    if isinstance(o, str):
        return rbits(o) if o not in ('I', 'R') else 0, 0
    if o[0] == 'm':
        if o[1] is None:
            return 0, 0
        return 0, rbits(o[1])
    return 0, 0


def mem_ops(i):
    """[(rw, operand, width)] memory accesses (not the stack's PUSH/POP/CALL/RET)"""
    out = []
    mn, ops = i.mn, i.ops
    if mn in ('JP',):
        return out
    for k, o in enumerate(ops):
        if isinstance(o, tuple) and o[0] == 'm' and o[1] != 'SP':
            w = 1
            if mn == 'LD' and any(isinstance(x, str) and len(x) == 2 and x in PAIRS for x in ops):
                w = 2
            if mn == 'LD':
                out.append(('w' if k == 0 else 'r', o, w))
            elif mn in ('INC', 'DEC', 'RLC', 'RRC', 'RL', 'RR', 'SLA', 'SRA', 'SLL', 'SRL', 'RES', 'SET'):
                out.append(('r', o, 1)); out.append(('w', o, 1))
            else:
                out.append(('r', o, 1))
    if mn in ('RRD', 'RLD'):
        out += [('r', ('m', 'HL', 0), 1), ('w', ('m', 'HL', 0), 1)]
    return out


def effects(i):
    """(use, def) register/flag bits of i's own operation (memory and stack separately; CALL/RET's
    control effects are the analysis's).  def is must-define."""
    mn, ops = i.mn, i.ops
    use = dfn = 0
    for o in ops:
        if isinstance(o, tuple) and o[0] == 'm' and o[1] not in (None, 'SP'):
            use |= rbits(o[1])
    if i.cc:
        use |= RB[CCFLAG[i.cc][0]]

    def U(*n):
        nonlocal use
        use |= rbits(*n)

    def D(*n):
        nonlocal dfn
        dfn |= rbits(*n)

    r = lambda o: o if isinstance(o, str) else None
    if mn == 'LD':
        d, s = ops
        if isinstance(s, str):
            U(s)
        if isinstance(d, str):
            D(d)
        if d == 'A' and s in ('I', 'R'):
            D('fS', 'fZ', 'fH', 'fPV', 'fN')
    elif mn in ('ADD', 'ADC', 'SUB', 'SBC', 'AND', 'XOR', 'OR', 'CP'):
        if len(ops) == 2 and ops[0] in ('HL', 'IX', 'IY'):
            U(ops[0], ops[1]); D(ops[0])
            if mn == 'ADD':
                D('fH', 'fN', 'fC')
            else:
                U('fC'); D(*FLAGS)
        else:
            s = ops[-1]
            same = s == 'A'
            if mn in ('XOR', 'SUB') and same:
                D('A', *FLAGS)
            elif mn == 'CP' and same:
                D(*FLAGS)
            elif mn == 'SBC' and same:
                U('fC'); D('A', *FLAGS)
            else:
                U('A')
                if isinstance(s, str):
                    U(s)
                if mn in ('ADC', 'SBC'):
                    U('fC')
                if mn != 'CP':
                    D('A')
                D(*FLAGS)
    elif mn in ('INC', 'DEC'):
        o = ops[0]
        if isinstance(o, str) and o in PAIRS or o in ('SP',):
            U(o); D(o)
        else:
            if isinstance(o, str):
                U(o); D(o)
            D('fS', 'fZ', 'fH', 'fPV', 'fN')
    elif mn in ('RLCA', 'RRCA'):
        U('A'); D('A', 'fH', 'fN', 'fC')
    elif mn in ('RLA', 'RRA'):
        U('A', 'fC'); D('A', 'fH', 'fN', 'fC')
    elif mn in ROT:
        o = ops[0]
        if isinstance(o, str):
            U(o); D(o)
        if len(ops) > 1:
            D(ops[1])
        if mn in ('RL', 'RR'):
            U('fC')
        D(*FLAGS)
    elif mn == 'BIT':
        o = ops[1]
        if isinstance(o, str):
            U(o)
        D('fS', 'fZ', 'fH', 'fPV', 'fN')
    elif mn in ('SET', 'RES'):
        o = ops[1]
        if isinstance(o, str):
            U(o); D(o)
        if len(ops) > 2:
            D(ops[2])
    elif mn == 'DAA':
        U('A', 'fC', 'fH', 'fN'); D('A', *FLAGS)
    elif mn == 'CPL':
        U('A'); D('A', 'fH', 'fN')
    elif mn == 'NEG':
        U('A'); D('A', *FLAGS)
    elif mn == 'SCF':
        D('fH', 'fN', 'fC')
    elif mn == 'CCF':
        U('fC'); D('fH', 'fN', 'fC')
    elif mn == 'PUSH':
        U(ops[0]); U('SP'); D('SP')
    elif mn == 'POP':
        D(ops[0]); U('SP'); D('SP')
    elif mn == 'EX':
        if ops[0] == ('m', 'SP', 0):
            U(ops[1], 'SP'); D(ops[1])
        # register swaps are permutations: the analysis applies them
    elif mn == 'DJNZ':
        U('B'); D('B')
    elif mn in ('JP',) and ops:
        U(ops[0][1])
    elif mn in ('CALL', 'RST'):
        U('SP')
    elif mn in ('RET', 'RETI', 'RETN'):
        U('SP')
    elif mn == 'IN':
        if ops[-1] == ('pc',):
            U('B')                       # the CPC decodes the port's high byte only
            if len(ops) == 2:
                D(ops[0])
            D('fS', 'fZ', 'fH', 'fPV', 'fN')
        else:
            U('A'); D('A')
    elif mn == 'OUT':
        if ops[0] == ('pc',):
            U('B')
            if isinstance(ops[1], str):
                U(ops[1])
        else:
            U('A')
    elif mn in ('LDI', 'LDD', 'LDIR', 'LDDR'):
        U('HL', 'DE', 'BC'); D('HL', 'DE', 'BC', 'fH', 'fPV', 'fN')
    elif mn in ('CPI', 'CPD', 'CPIR', 'CPDR'):
        U('HL', 'BC', 'A'); D('HL', 'BC', 'fS', 'fZ', 'fH', 'fPV', 'fN')
    elif mn in ('INI', 'IND', 'INIR', 'INDR', 'OUTI', 'OUTD', 'OTIR', 'OTDR'):
        U('HL', 'B'); D('HL', 'B', *FLAGS)
        if mn.startswith('IN'):
            pass
    elif mn in ('RRD', 'RLD'):
        U('A', 'HL'); D('A', 'fS', 'fZ', 'fH', 'fPV', 'fN')
    return use, dfn


def is_branch(i):
    return i.mn in ('JP', 'JR', 'DJNZ')


# ------------------------------------------------------------------ concrete semantics (for the tests)
def parity(v):
    return 1 - (bin(v & 0xFF).count('1') & 1)


def c_alu(op, a, b, c):
    """8-bit ALU op on a, b with carry c -> (result or None for CP, flags dict)"""
    f = {}
    if op in ('ADD', 'ADC'):
        cc = c if op == 'ADC' else 0
        s = a + b + cc
        r = s & 0xFF
        f['fC'] = s >> 8
        f['fH'] = ((a & 15) + (b & 15) + cc) >> 4
        f['fPV'] = 1 if (s8(a) + s8(b) + cc) not in range(-128, 128) else 0
        f['fN'] = 0
    elif op in ('SUB', 'SBC', 'CP'):
        cc = c if op == 'SBC' else 0
        s = a - b - cc
        r = s & 0xFF
        f['fC'] = 1 if s < 0 else 0
        f['fH'] = 1 if (a & 15) - (b & 15) - cc < 0 else 0
        f['fPV'] = 1 if (s8(a) - s8(b) - cc) not in range(-128, 128) else 0
        f['fN'] = 1
    else:
        r = {'AND': a & b, 'XOR': a ^ b, 'OR': a | b}[op]
        f['fC'] = 0; f['fN'] = 0; f['fH'] = 1 if op == 'AND' else 0
        f['fPV'] = parity(r)
    f['fS'] = r >> 7; f['fZ'] = 1 if r == 0 else 0
    return (None if op == 'CP' else r), f


def c_incdec(op, a):
    if op == 'INC':
        r = (a + 1) & 0xFF
        f = dict(fH=1 if (a & 15) == 15 else 0, fPV=1 if a == 0x7F else 0, fN=0)
    else:
        r = (a - 1) & 0xFF
        f = dict(fH=1 if (a & 15) == 0 else 0, fPV=1 if a == 0x80 else 0, fN=1)
    f['fS'] = r >> 7; f['fZ'] = 1 if r == 0 else 0
    return r, f


def c_rot(op, a, c):
    """CB rotates/shifts and the A forms -> (result, carry out)"""
    if op in ('RLC', 'RLCA'):
        co = a >> 7; r = ((a << 1) | co) & 0xFF
    elif op in ('RRC', 'RRCA'):
        co = a & 1; r = (a >> 1) | (co << 7)
    elif op in ('RL', 'RLA'):
        co = a >> 7; r = ((a << 1) | c) & 0xFF
    elif op in ('RR', 'RRA'):
        co = a & 1; r = (a >> 1) | (c << 7)
    elif op == 'SLA':
        co = a >> 7; r = (a << 1) & 0xFF
    elif op == 'SLL':
        co = a >> 7; r = ((a << 1) | 1) & 0xFF
    elif op == 'SRA':
        co = a & 1; r = (a >> 1) | (a & 0x80)
    else:
        co = a & 1; r = a >> 1
    return r, co


def c_rot_flags(op, a, c):
    r, co = c_rot(op, a, c)
    if op.endswith('A') and op in ('RLCA', 'RRCA', 'RLA', 'RRA'):
        return r, dict(fC=co, fH=0, fN=0)
    return r, dict(fC=co, fH=0, fN=0, fS=r >> 7, fZ=1 if r == 0 else 0, fPV=parity(r))


def c_bit(k, v):
    z = 0 if (v >> k) & 1 else 1
    return dict(fZ=z, fH=1, fN=0, fPV=z, fS=1 if (k == 7 and not z) else 0)


def c_neg(a):
    return c_alu('SUB', 0, a, 0)


def c_add16(op, hl, rr, c):
    if op == 'ADD':
        s = hl + rr
        return s & 0xFFFF, dict(fC=s >> 16, fH=((hl & 0xFFF) + (rr & 0xFFF)) >> 12, fN=0)
    if op == 'ADC':
        s = hl + rr + c
        r = s & 0xFFFF
        sv = (hl - 65536 if hl > 32767 else hl) + (rr - 65536 if rr > 32767 else rr) + c
        return r, dict(fC=s >> 16, fH=((hl & 0xFFF) + (rr & 0xFFF) + c) >> 12, fN=0, fS=r >> 15,
                       fZ=1 if r == 0 else 0, fPV=0 if -32768 <= sv <= 32767 else 1)
    s = hl - rr - c
    r = s & 0xFFFF
    sv = (hl - 65536 if hl > 32767 else hl) - (rr - 65536 if rr > 32767 else rr) - c
    return r, dict(fC=1 if s < 0 else 0, fH=1 if (hl & 0xFFF) - (rr & 0xFFF) - c < 0 else 0, fN=1,
                   fS=r >> 15, fZ=1 if r == 0 else 0, fPV=0 if -32768 <= sv <= 32767 else 1)
