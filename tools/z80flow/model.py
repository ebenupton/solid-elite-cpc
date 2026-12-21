"""model -- the linked Z80 build as a program: instructions, data, labels, images, origins.

Reads build/out/: elite.asm (the source sjasmplus assembled), elite.lst (its listing: the
address of every source line), elite.sym, the output images (rt.bin, im.bin, xt.bin,
fix<n>.bin: fixed RAM; seg<k>.bin: segment k, paged in at &C000), regions.txt, hooks.txt.

Address spaces: -1 = fixed RAM (everything below &C000, and the rt/im/xt/fix images), k = segment k
at &C000-&FFFF.  An instruction's key is (space, addr).  A memory byte's key: the address below &C000;
(k+1)<<16 | addr for &C000+ in segment k (seen from code in segment k).

A source line is an instruction when its statement (after an optional `label:`) starts with a Z80
mnemonic; the bytes are decoded from the image (and checked against the listing's).  Every other
line (DB/DW/DS/EQU/ASSERT...) is data.

ORIGIN of each instruction:
    ('ovr', file, line, map, start, end, top)  hand-written override text from tools/ovr.d/<file>
                                               (`; @ovr` markers emitted by link.py); line = the
                                               O() call; .oline = the matched source line
    ('x', map, addr)                           compiled from the 6502 instruction map:addr (x6z)
    ('rtx', file, line)                        platform code (RTX blocks of tools/ovr.d)
    ('rt', line)                               src/rt.asm line
    ('thunk', kind)                            far-call thunks made by link_tail.py
"""
import os, re, bisect, collections, sys
import z80

ROOT = os.environ.get('ELITE_ROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')) + '/'
SHARED = __import__('os').environ.get('ELITE_SHARED', '/Users/ebenupton/elite_cpc_up/')

MNEMONICS = set('''LD PUSH POP EX EXX LDI LDIR LDD LDDR CPI CPIR CPD CPDR ADD ADC SUB SBC AND OR XOR CP INC
DEC DAA CPL NEG CCF SCF NOP HALT DI EI IM RLCA RLA RRCA RRA RLC RL RRC RR SLA SRA SLL SL1 SRL RLD RRD BIT SET
RES JP JR DJNZ CALL RET RETI RETN RST IN INI INIR IND INDR OUT OUTI OTIR OUTD OTDR'''.split())
MAPS = 'M|B4|B7c|B7|B5d|B5|A|B6|HZ'
LRE = re.compile(r'^L(' + MAPS + r')_([0-9A-F]{4})$')


# The paged windows (docs/BANKING.md): the 512K layout pages segment k at &C000; the stock 6128 layout (build/out/
# stock.txt) has segments 0-2 = banks 4-6 at &4000 and segment 3 = bank 7 at &C000 (the screens at &4000 beside bank 7,
# bank 3 at &C000 beside banks 4-6).  segwin(a): a is in a paged window; inseg(sp, a): a is segment sp's own code/data
# there; skey(sp, a): the space an address names for code in space sp.
STOCK = False


def segbase(sp):
    return (0x4000 if sp < 3 else 0xC000) if STOCK else 0xC000


def segwin(a):
    return (0x4000 <= a < 0x8000 or a >= 0xC000) if STOCK else a >= 0xC000


B7XR = []      # (lo, hi): segment 3's code that the link put in fixed RAM (link.py _b7x, build/out/b7xr.txt)


def inseg(sp, a):
    if sp == 3 and any(lo <= a < hi for lo, hi in B7XR):
        return True
    return sp is not None and sp >= 0 and segbase(sp) <= a < segbase(sp) + 0x4000


def skey(sp, a):
    return (sp if inseg(sp, a) else -1, a)


def zfws_seg(v):
    """the segment a zfws value names (rt.asm zfw)"""
    return (3 if v == 0 else v - 0xC4) if STOCK else (v >> 3) & 7


def mkey(space, addr):
    if not segwin(addr):
        return addr
    if space is None or space < 0:
        return None            # a paged window from fixed code: whichever segment is paged
    if inseg(space, addr):
        return ((space + 1) << 16) | addr
    return addr                # (stock: the screen bank beside the segment)


def kaddr(k):
    return k & 0xFFFF


def kname(P, k):
    a = k & 0xFFFF
    sp = (k >> 16) - 1 if k > 0xFFFF else -1
    n = P.name_of(sp, a)
    return n if n else f'&{a:04X}'


class Program:
    pass


def stmt_of(src):
    """(label, statement) of a source line, comments removed"""
    s = src.split(';')[0].rstrip()
    lab = None
    m = re.match(r'^([A-Za-z_.][\w.]*):\s*(.*)$', s)
    if m:
        lab, s = m[1], m[2]
    elif s and not s[0].isspace():
        m = re.match(r'^([A-Za-z_.][\w.]*)\s+(EQU|equ)\b', s)
        if m:
            return m[1], s[len(m[1]):].strip()
    return lab, s.strip()


def load(root=ROOT, quiet=False):
    out = root + 'build/out/'
    P = Program()
    P.root = root; P.out = out
    P.asm = open(out + 'elite.asm', errors='replace').read().split('\n')
    # ---- symbols
    P.symval = {}
    for ln in open(out + 'elite.sym'):
        m = re.match(r'(\S+): EQU 0x([0-9A-Fa-f]+)', ln)
        if m:
            P.symval[m[1]] = int(m[2], 16) & 0xFFFF
    # ---- blocks (OUTPUT/ORG) and images
    P.img = {-1: bytearray(65536)}
    blocks = []                           # (asm line, space, file)
    for n, l in enumerate(P.asm, 1):
        m = re.match(r'\s*OUTPUT "(?:.*/)?(\w+)\.bin"', l)
        if m:
            f = m[1]
            sp = int(f[3:]) if f.startswith('seg') else 3 if f.startswith('bx') else -1   # (bx<n>: segment 3's, in fixed RAM)
            blocks.append((n, sp, f))
    P.blocks = blocks
    P.nseg = 1 + max(b[1] for b in blocks)
    for k in range(P.nseg):
        P.img[k] = bytearray(65536)
    global STOCK, B7XR
    STOCK = os.path.exists(out + 'stock.txt')
    B7XR = [tuple(int(x, 16) for x in l.split()) for l in open(out + 'b7xr.txt')] if os.path.exists(out + 'b7xr.txt') else []
    load_at = {}
    for l in open(out + 'loadmap.txt'):
        p = l.split()
        if len(p) == 3:
            f, bank, off = p[0][:-4], int(p[1]), int(p[2])
            load_at[f] = segbase(int(f[3:])) if f.startswith('seg') else (0x8000 if bank == 2 else 0x4000 if bank in (1, 3) else 0) + off   # (banks 1/3: the screens at &4000, row-31 thunks)
    for (n, sp, f) in blocks:
        data = open(out + f + '.bin', 'rb').read()
        org = load_at[f]
        P.img[sp][org:org + len(data)] = data
        if f.startswith('bx'):
            P.img[-1][org:org + len(data)] = data       # (fixed RAM: what segment 3 sees there too)
    for k in range(P.nseg):              # segments see the fixed RAM outside their window
        b_ = segbase(k)
        P.img[k][0:b_] = P.img[-1][0:b_]
        P.img[k][b_ + 0x4000:0x10000] = P.img[-1][b_ + 0x4000:0x10000]
    blk_lines = [b[0] for b in blocks]

    def space_of_line(n):
        i = bisect.bisect_right(blk_lines, n) - 1
        return blocks[i][1] if i >= 0 else -1, blocks[i][2] if i >= 0 else 'rt'
    P.space_of_line = space_of_line
    # ---- listing: address of every source line
    addr_of = {}
    lbytes = {}
    lre = re.compile(r'^\s*(\d+)[+~]*\s+([0-9A-F]{4})(?: ((?:[0-9A-F]{2} ?)+?)(?:\.\.\.)?)?\s*(?:\s.*)?$')
    for l in open(out + 'elite.lst', errors='replace'):
        m = re.match(r'^\s*(\d+)[+~]*\s+([0-9A-F]{4})', l)
        if not m:
            continue
        n = int(m[1])
        if n in addr_of:
            continue
        addr_of[n] = int(m[2], 16)
        bf = l[11:23].strip().replace('...', '')
        lbytes[n] = bytes.fromhex(bf.replace(' ', '')) if re.fullmatch(r'[0-9A-F ]*', bf) else b''
    P.addr_of = addr_of
    # ---- rt.asm offset
    rt = open(root + 'src/rt.asm').read().split('\n')
    rt0 = None
    for n in range(1, 40):
        if P.asm[n - 1] == rt[0] and P.asm[n] == rt[1]:
            rt0 = n; break
    P.rt_lines = (rt0, rt0 + len(rt) - 1) if rt0 else (0, -1)
    # ---- walk
    P.ins = {}
    P.order = []
    P.labels = {}            # name -> (space, addr)
    P.lab_at = collections.defaultdict(list)
    P.data_lines = []        # (space, addr, line) of data statements
    P.line_ins = {}          # asm line -> Ins
    origin = None
    pend = []
    bad = 0
    cur_block = None
    for n, src in enumerate(P.asm, 1):
        sp, bf = space_of_line(n)
        if cur_block != bf:
            cur_block = bf; origin = None
        a = addr_of.get(n)
        st = src.strip()
        if st.startswith('; @ovr '):
            m = re.match(r'; @ovr (\S+):(\d+) (\w+):([0-9A-F]{4})-([0-9A-F]{4}) top (\S+):(\d+)', st)
            origin = ('ovr', m[1], int(m[2]), m[3], int(m[4], 16), int(m[5], 16), (m[6], int(m[7])))
            continue
        if st.startswith('; @x '):
            m = re.match(r'; @x (\w+):([0-9A-F]{4})', st)
            origin = ('x', m[1], int(m[2], 16))
            continue
        if st.startswith('; @rtx '):
            m = re.match(r'; @rtx (\S+):(\d+)', st)
            origin = ('rtx', m[1], int(m[2]))
            continue
        if P.rt_lines[0] <= n <= P.rt_lines[1]:
            origin = ('rt', n - P.rt_lines[0] + 1)
        elif bf in ('im', 'xt'):
            origin = ('thunk', 'zirq')
        lab, s = stmt_of(src)
        if lab and a is not None:
            if s.upper().startswith('EQU'):
                v = P.symval.get(lab)
                if v is not None:
                    P.labels[lab] = skey(sp, v)
                    P.lab_at[skey(sp, v)].append(lab)
                continue
            key = skey(sp, a)
            P.labels[lab] = key
            P.lab_at[key].append(lab)
            m = LRE.match(lab)
            if m and not (P.rt_lines[0] <= n <= P.rt_lines[1]):
                nxt = P.asm[n].strip() if n < len(P.asm) else ''
                if not nxt.startswith('; @ovr'):
                    origin = ('x', m[1], int(m[2], 16))
            elif re.match(r'^(F_|G\d+_|zret\d|zfN\d|zfarS\d|zirqcall)', lab):
                origin = ('thunk', 'G' if lab[0] == 'G' else re.match(r'[A-Za-z]+', lab)[0])
            elif not (P.rt_lines[0] <= n <= P.rt_lines[1]) and bf == 'rt':
                origin = ('thunk', 'rtvars')
        if not s or a is None:
            continue
        op = s.split()[0].upper()
        if op not in MNEMONICS:
            if op not in ('ORG', 'OUTPUT', 'ASSERT', 'IF', 'ENDIF', 'ELSE', 'DEVICE', 'END'):
                P.data_lines.append((sp, a, n))
            continue
        space = sp if inseg(sp, a) else -1
        img = P.img[sp if sp >= 0 else -1]
        ins = z80.decode(lambda x: img[x & 0xFFFF], a)
        lb = lbytes.get(n, b'')
        if lb and bytes(ins.bytes[:len(lb)]) != lb[:ins.n]:
            bad += 1
            if not quiet:
                print('decode mismatch', n, src.strip(), lb.hex(), bytes(ins.bytes).hex(), file=sys.stderr)
        ins.key = (space, a); ins.space = space; ins.seg = sp
        ins.text = src.split(';')[0].strip() if not lab else s
        ins.line = n
        ins.origin = origin
        ins.labels = list(P.lab_at.get((space, a), []))
        if ins.key in P.ins:
            bad += 1
        P.ins[ins.key] = ins
        P.order.append(ins)
        P.line_ins[n] = ins
    for k, i in enumerate(P.order):
        i.idx = k
    P.decode_mismatch = bad
    # code byte cover: (space, addr) -> (ins, offset)
    P.cover = {}
    for i in P.order:
        for o in range(i.n):
            P.cover[(i.space, (i.addr + o) & 0xFFFF)] = (i, o)
    # ---- regions / hooks
    P.regions = []
    for l in open(out + 'regions.txt'):
        p = l.split()
        if len(p) == 4:
            P.regions.append((p[0], int(p[1], 16), int(p[2], 16), int(p[3], 16)))
    import json
    try:
        P.excl = set(json.load(open(SHARED + 'ref/gate/excl.json')))
    except OSError:
        P.excl = set()
    P.hooks = {}
    for l in open(out + 'hooks.txt'):
        p = l.split()
        if len(p) == 3:
            P.hooks[p[0]] = (int(p[2]), int(p[1], 16))
    P.oline_cache = {}
    _ovr_lines(P)
    if not quiet:
        print(f'model: {len(P.order)} instructions, {len(P.data_lines)} data statements, '
              f'{P.nseg} segments, decode mismatches {bad}', file=sys.stderr)
    return P


def name_of(P, space, a):
    ns = P.lab_at.get(skey(space, a))
    if ns:
        return ns[0]
    return None


Program.name_of = name_of


def nearest_label(P, i):
    """the last label at or before instruction i (same block)"""
    for k in range(i.idx, max(-1, i.idx - 400), -1):
        j = P.order[k]
        if j.labels:
            return j.labels[0], i.addr - j.addr
    return None, 0


Program.nearest_label = nearest_label


# ------------------------------------------------------------------ override source lines
def _ovr_lines(P):
    """match each override instruction to a line of its tools/ovr.d file (best effort):
    sets i.oline (None when no line matched)."""
    files = {}
    groups = collections.OrderedDict()
    for i in P.order:
        i_ol = None
        o = i.origin
        if o and o[0] in ('ovr', 'rtx'):
            groups.setdefault((o[0], o[1], o[2]) + ((o[3], o[4]) if o[0] == 'ovr' else ()), []).append(i)
        i.oline = None
    for g, L in groups.items():
        fn = g[1]
        if fn not in files:
            path = P.root + 'tools/ovr.d/' + fn
            if not os.path.exists(path):
                path = P.root + 'tools/' + fn
            try:
                lines = open(path).read().split('\n')
            except OSError:
                lines = []
            pats = []
            for l in lines:
                t = l.split(';')[0].strip()
                if not t:
                    pats.append(None); continue
                parts = re.split(r'\{[^{}]*\}', t)
                rx = '.*?'.join(re.escape(p) for p in parts)
                try:
                    pats.append(re.compile('^' + rx + '$', re.I))
                except re.error:
                    pats.append(None)
            files[fn] = (lines, pats)
        lines, pats = files[fn]
        if not lines:
            continue
        texts = [i.text.strip() for i in L]
        call = g[2]
        idx = files.setdefault(fn + '#idx', _index(lines, pats))

        def cands(t):
            """file line indices (0-based) whose text (or f-string pattern) matches t"""
            c = list(idx[0].get(_norm(t), ()))
            for k, p in idx[1]:
                if p.match(t):
                    c.append(k)
            return c
        cache = {}

        def cand(n):
            t = texts[n]
            if t not in cache:
                cache[t] = sorted(cands(t))
            return cache[t]
        res = [None] * len(L)
        pos = None
        for n in range(len(L)):
            cs = cand(n)
            if not cs:
                continue
            if pos is not None:
                near = [c for c in cs if pos < c <= pos + 30]
                if near:
                    res[n] = pos = near[0]
                    continue
            # re-anchor: the occurrence best supported by the next instructions, nearest the last match
            # (or the O() call)
            best = None
            for c in cs[:200]:
                sup = 0; q = c
                for m in range(n + 1, min(len(L), n + 4)):
                    nx = [x for x in cand(m) if q < x <= q + 6]
                    if nx:
                        sup += 1; q = nx[0]
                ref = pos if pos is not None else call - 1
                sc = (sup, -abs(c - ref))
                if best is None or sc > best[0]:
                    best = (sc, c)
            if best is not None and (best[0][0] >= 1 or len(cs) == 1 or n == len(L) - 1):
                res[n] = pos = best[1]
        last = None
        for i, r in zip(L, res):
            if r is not None:
                last = r + 1
            i.oline = last


def _norm(t):
    return re.sub(r'\s+', ' ', t.strip()).upper()


def _index(lines, pats):
    exact = collections.defaultdict(list)
    fpat = []
    for k, l in enumerate(lines):
        t = l.split(';')[0].strip()
        if not t:
            continue
        if '{' in t and pats[k] is not None:
            fpat.append((k, pats[k]))
        exact[_norm(t)].append(k)
    return exact, fpat


def origin_str(i):
    o = i.origin
    if o is None:
        return '?'
    if o[0] == 'ovr':
        return f'ovr.d/{o[1]}:{i.oline or o[2]} ({o[3]}:{o[4]:04X}-{o[5]:04X}, O() at line {o[2]})'
    if o[0] == 'x':
        return f'x6z {o[1]}:{o[2]:04X}'
    if o[0] == 'rtx':
        return f'ovr.d/{o[1]}:{i.oline or o[2]} (RTX)'
    if o[0] == 'rt':
        return f'src/rt.asm:{o[1]}'
    if o[0] == 'thunk':
        return f'link_tail.py thunk ({o[1]})'
    return str(o)


def region_of(i):
    """the origin region an instruction belongs to (windows never cross these)"""
    o = i.origin
    if o is None:
        return ('?', i.space)
    if o[0] == 'ovr':
        return ('ovr', o[1], o[3], o[4], i.space)
    if o[0] == 'x':
        return ('x', o[1], i.space)
    if o[0] == 'rtx':
        return ('rtx', o[1], o[2], i.space)
    if o[0] == 'rt':
        return ('rt',)
    return ('thunk', o[1], i.space)


_six = None


def six502():
    """(map, addr) -> (file, line, text) of the 6502 source (tools/model.py's listing parse)"""
    global _six
    if _six is None:
        _six = {}
        try:
            import importlib.util
            sys.path.insert(0, ROOT + 'tools')
            spec = importlib.util.spec_from_file_location('elite_model6502', ROOT + 'tools/model.py')
            m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            Q = m.load()
            for it in Q.items:
                if it.kind == 'I':
                    _six[(it.map, it.addr)] = (it.file, it.srcline, (it.text or '').strip(), f'{it.op} {it.arg}'.strip())
        except Exception as e:
            print('6502 listing unavailable:', e, file=sys.stderr)
        finally:
            if sys.path[0] == ROOT + 'tools':
                sys.path.pop(0)
    return _six


if __name__ == '__main__':
    P = load()
    c = collections.Counter((i.origin or ('?',))[0] for i in P.order)
    print(c)
    print('unknown-origin instructions:', sum(1 for i in P.order if i.origin is None))
    for i in P.order[:5]:
        print(hex(i.addr), i.dis(), '|', i.text, origin_str(i))
    print(sum(1 for i in P.order if i.mn == 'NOP*'), 'undecodable')
