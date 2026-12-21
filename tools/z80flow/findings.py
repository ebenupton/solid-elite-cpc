"""findings -- mechanical savings (and cross-segment correctness hazards), ranked by NOPs per iteration.

Every finding is a claim about all modelled paths (analysis.py's assumptions); each still goes
through the gate.  Savings: NOPs per execution x executions per main-loop iteration (the profile),
and bytes.  Categories:

  xseg_store / xseg_load / xseg_ptr / xseg_jump   CORRECTNESS: code running in one segment (or in fixed
                  RAM, with any segment paged) that stores to / loads from / takes the address of /
                  jumps to a label living in a DIFFERENT segment's &C000-&FFFF (the access lands in
                  whatever segment is paged in, not the label's)
  dead_store      a store whose bytes are rewritten before any read on every path (to the next main
                  loop iteration, where the gate's compared regions are live)
  dead_insn       an instruction whose every result (registers, flags) is dead
  noop            an instruction that leaves every live register/flag it defines as it was (SCF with
                  C=1, LD A,n with A=n, OR A when the flags already say so ...)
  redundant_load  LD r,x where r already holds x (known constant, or equal to the memory byte)
  known_store     a store of the value the byte already holds
  const_load      LD r,(nn)/LD rr,(nn)/LD r,(IX+d) of a byte that is a known constant: the immediate form
  branch_never    a conditional jump/call/return never taken: remove it
  branch_always   info: always taken (RET cc always -> RET saves 1 NOP)
  jp_jr           JP cc,nn -> JR cc,e in range: 1 NOP per not-taken execution and 1 byte (JP nn -> JR e:
                  1 byte, same time)
  tail_call       CALL x / RET -> JP x (5 NOPs per execution; the thunks F_/G<k>_ allow it too)
  ld0_xor         LD A,0 -> XOR A with every flag dead (1 NOP, 1 byte)
  cp0_or          CP 0 -> OR A with N, P/V, H dead (1 NOP, 1 byte)
"""
import re, json
import dom, z80, model
from dom import TOP
from analysis import rstr, RALL, SLOTALL
from forward import pair_range, edge_ok
import annotate

RB = z80.RB
FLB = z80.FL


def find(an, F):
    P = an.P
    out = []

    def cnt(i):
        return F.per_iter(i) if F is not None and F.ok else 0.0

    def add(cat, i, save, bytes_, detail, **kw):
        c = cnt(i)
        d = dict(cat=cat, line=i.line, addr=f'&{i.addr:04X}', space=i.space, origin=model.origin_str(i),
                 text=i.text, per_iter=round(c, 3), save_nop=save, nops_iter=round(c * save, 2),
                 bytes=bytes_, detail=detail,
                 evidence=f'{annotate.live_str(an, i)}; before: {annotate.state_str(an, an.fin.get(i.key), i)}')
        d.update(kw)
        out.append(d)

    # ---------------------------------------------------------------- cross-segment hazards
    idre = re.compile(r'[A-Za-z_]\w*')
    zfw_ok = [0]
    for i in P.order:
        if i.origin and i.origin[0] == 'thunk':
            continue
        words = idre.findall(i.text.split(None, 1)[1] if ' ' in i.text else '')
        seglabs = [(w, P.labels[w]) for w in words if w in P.labels and P.labels[w][0] >= 0 and model.segwin(P.labels[w][1])]
        if not seglabs:
            continue
        for w, key in seglabs:
            if key[0] == i.space:
                continue
            where = 'fixed-RAM code (any segment paged)' if i.space < 0 else f'segment {i.space} code'
            mo = z80.mem_ops(i)
            direct = [x for x in mo if x[1][1] is None]
            if direct:
                for rw, o, wd in direct:
                    cat = 'xseg_store' if rw == 'w' else 'xseg_load'
                    add(cat, i, 0, 0, f'{where} {"writes" if rw == "w" else "reads"} {w} which lives in segment '
                        f'{key[0]}', severity='correctness')
            elif i.mn in ('JP', 'JR', 'DJNZ', 'CALL') and i.tgt is not None:
                if i.space >= 0 or True:
                    if i.space < 0 and P.ins[i.key].origin and P.ins[i.key].origin[0] == 'rt':
                        continue           # rt.asm maps the segment itself (zirqcall is a thunk)
                    add('xseg_jump', i, 0, 0, f'{where} jumps/calls {w} in segment {key[0]} directly', severity='correctness')
            elif i.mn == 'LD' and any(isinstance(o, tuple) and o[0] == 'nn' for o in i.ops) and _zfw_site(an, i):
                j = _zfw_site(an, i)
                st = an.fin.get(j.key)
                v = st.mem.get(an.zfws) if st is not None and an.zfws is not None else None
                if v is not None and dom.single(v) and ((v[0] >> 3) & 7) == key[0]:
                    zfw_ok[0] += 1
                else:
                    add('xseg_zfw', i, 0, 0, f'{where}: zfw store to {w} (segment {key[0]}) with zfws '
                        f'{dom.fmt(v) if v is not None else "unknown"}', severity='correctness')
            elif i.mn == 'LD' and any(isinstance(o, tuple) and o[0] == 'nn' for o in i.ops):
                if key in P.ins and P.cover.get(key, (None, 1))[1] == 0 and i.space >= 0:
                    # a code address: an escaping routine pointer (should be a thunk F_)
                    add('xseg_ptr', i, 0, 0, f'{where} loads the address of code {w} in segment {key[0]} '
                        f'(a call through it runs whatever segment {key[0]}\'s address holds in the caller\'s segment)',
                        severity='correctness')
                else:
                    add('xseg_ptr', i, 0, 0, f'{where} takes the address of {w} (segment {key[0]}): accesses through '
                        f'it land in the paged segment', severity='correctness')
    an.zfw_verified = zfw_ok[0]
    # ---------------------------------------------------------------- per instruction
    for i in P.order:
        k = i.key
        st = an.fin.get(k)
        if st is None or i.smc_opc:
            continue
        lo = an.live_out.get(k, 0)
        mn, ops = i.mn, i.ops
        use, dfn = z80.effects(i)
        r, w, wm, side = an.mem_rw(i)
        ctl = mn in ('JP', 'JR', 'DJNZ', 'CALL', 'RET', 'RETI', 'RETN', 'RST', 'PUSH', 'POP', 'EX', 'EXX', 'HALT')
        # -- dead stores
        if w and wm and not side and not (lo & wm) and not ctl and not (dfn & lo & RALL):
            add('dead_store', i, i.cost, i.n, 'the bytes it writes are rewritten before any read on every path')
            continue
        # -- dead instructions
        if not side and not ctl and not w and dfn and not (lo & dfn) and k not in an.call:
            add('dead_insn', i, i.cost, i.n, f'its results ({rstr(dfn)}) are all dead')
            continue
        # -- redundant loads
        if mn == 'LD' and isinstance(ops[0], str) and ops[0] in annotate.SHOW8 + annotate.OTHER8 and not i.smc_op:
            d, s = ops
            cur = st.r[d]
            same = False
            if isinstance(s, tuple) and s[0] == 'n':
                same = dom.single(cur) and cur[0] == s[1]
            elif isinstance(s, str) and s in st.r:
                same = d == s or (dom.single(cur) and cur == st.r[s]) or (st.eq.get(d) is not None and st.eq.get(d) == st.eq.get(s))
            elif isinstance(s, tuple) and s[0] == 'm':
                v, key = an.fwd.read(st, i, s)
                same = (key is not None and st.eq.get(d) == key) or (dom.single(cur) and dom.single(v) and cur == v)
                if not same and dom.single(v) and mn == 'LD' and (s[1] is None or s[1] in ('IX', 'IY')):
                    newc = 3 if s[1] is None else (3 if d in ('IXH', 'IXL', 'IYH', 'IYL') else 2)
                    sv = i.cost - (2 if d == 'A' or s[1] in ('IX', 'IY') else 2)
                    if s[1] is None and d == 'A':
                        add('const_load', i, 2, 1, f'{model.kname(P, key) if key else "the byte"} always holds '
                            f'${v[0]:02X} here: LD A,{v[0]}')
                    elif s[1] in ('IX', 'IY'):
                        add('const_load', i, i.cost - 2, i.n - 2, f'the byte always holds ${v[0]:02X} here: LD {d},{v[0]}')
            if same:
                add('redundant_load', i, i.cost, i.n, f'{d} already holds this value')
                continue
        if mn == 'LD' and isinstance(ops[0], str) and ops[0] in ('BC', 'DE', 'HL', 'IX', 'IY') and not i.smc_op:
            d, s = ops
            h, l = z80.PAIRS[d]
            if isinstance(s, tuple) and s[0] == 'nn':
                if dom.single(st.r[h]) and dom.single(st.r[l]) and st.r[h][0] * 256 + st.r[l][0] == s[1]:
                    add('redundant_load', i, i.cost, i.n, f'{d} already holds &{s[1]:04X}')
                    continue
                if dom.single(st.r[h]) and st.r[h][0] == s[1] >> 8 and d in ('HL', 'DE', 'BC'):
                    add('redundant_load', i, i.cost - 2, 1, f'{h} already holds ${s[1] >> 8:02X}: LD {l},{s[1] & 255}',
                        partial=True)
                elif dom.single(st.r[l]) and st.r[l][0] == s[1] & 255 and d in ('HL', 'DE', 'BC'):
                    add('redundant_load', i, i.cost - 2, 1, f'{l} already holds ${s[1] & 255:02X}: LD {h},{s[1] >> 8}',
                        partial=True)
            elif isinstance(s, tuple) and s[0] == 'm' and s[1] is None:
                v0, _ = an.fwd.read(st, i, s, 0); v1, _ = an.fwd.read(st, i, s, 1)
                if dom.single(v0) and dom.single(v1):
                    add('const_load', i, i.cost - 3 - (1 if d in ('IX', 'IY') else 0), 0 if d == 'HL' else 1,
                        f'the word always holds &{v1[0] * 256 + v0[0]:04X} here: LD {d},nn')
        # -- known stores
        if mn == 'LD' and isinstance(ops[0], tuple) and ops[0][0] == 'm' and not side:
            d, s = ops
            if isinstance(s, str) and s in st.r:
                v, key = an.fwd.read(st, i, d)
                if key is not None and (st.eq.get(s) == key or (dom.single(v) and v == st.r[s])):
                    add('known_store', i, i.cost, i.n, f'{model.kname(P, key)} already holds {s}\'s value')
                    continue
        # -- no-ops (every live def unchanged)
        if not side and not ctl and not w and dfn and k not in an.call:
            n = an.fwd.transfer(st.clone(), i)
            ok = True
            for nm in z80.REGNAMES:
                b = RB[nm]
                if not (dfn & lo & b):
                    continue
                if nm in st.r:
                    if not (dom.single(st.r[nm]) and st.r[nm] == n.r[nm]):
                        ok = False; break
                elif nm in st.f:
                    if st.f[nm] is None or st.f[nm] != n.f[nm]:
                        if nm in ('fS', 'fZ') and st.zsrc is not None and n.zsrc == st.zsrc and \
                                mn in ('OR', 'AND') and ops[-1] == 'A' and st.zsrc == 'A':
                            continue
                        ok = False; break
                else:
                    ok = False; break
            if ok:
                add('noop', i, i.cost, i.n, 'every live register/flag it defines already has the value it gives')
                continue
        # -- branches
        if (i.cc or mn == 'DJNZ') and mn in ('JR', 'JP', 'RET', 'CALL', 'DJNZ'):
            note = annotate.branch_note(an, st, i)
            if note == ' never':
                add('branch_never', i, i.cost, i.n, 'never taken (flags known): remove it')
                continue
            if note == ' always':
                sv = 1 if mn == 'RET' else 0
                add('branch_always', i, sv, 0, 'always taken (flags known)' + ('; RET cc -> RET' if mn == 'RET' else
                                                                              '; its fall-through is dead'))
        # -- JP -> JR
        if mn == 'JP' and i.tgt is not None and not i.smc_op and (i.cc in (None, 'NZ', 'Z', 'NC', 'C')):
            t = an.resolve(i, i.tgt)
            if t is not None and t[0] == i.space and k not in an.tail:
                disp = i.tgt - (i.addr + 2)
                if -126 <= disp <= 125:
                    nt = None
                    if i.cc:
                        nxt = (i.space, i.addr + i.n)
                        preds = an.pred.get(nxt, [])
                        if nxt in P.ins and len(preds) == 1 and nxt not in an.entries:
                            nt = F.per_iter(P.ins[nxt]) if F is not None and F.ok else 0
                        else:
                            nt = cnt(i) * 0.5
                        sv = nt / cnt(i) if cnt(i) else 0
                        add('jp_jr', i, round(sv, 3), 1, f'JR {i.cc},{disp:+d}: 1 NOP on each not-taken execution '
                            f'(~{nt:.2f}/iter{" est." if len(preds) != 1 else ""}), 1 byte')
                    else:
                        add('jp_jr', i, 0, 1, f'JR {disp:+d}: same time, 1 byte')
        # -- tail calls
        if mn == 'CALL' and not i.cc and k in an.call:
            nxt = (i.space, i.addr + i.n)
            j = P.ins.get(nxt)
            e = an.callee_eff(k)
            if j is not None and j.mn == 'RET' and not j.cc and an.call[k][1] != an.zdrop and e is not None and not e.get('bad'):
                others = len(an.pred.get(nxt, [])) > 1 or nxt in an.entries
                add('tail_call', i, 5, 0 if others else 1, f'CALL / RET -> JP (5 NOPs a call'
                    + ('' if others else '; the RET has no other entry: 1 byte') + ')')
        # -- LD A,0 -> XOR A ; CP 0 -> OR A
        if mn == 'LD' and ops[0] == 'A' and isinstance(ops[1], tuple) and ops[1] == ('n', 0) and not i.smc_op:
            if not (lo & FLB):
                add('ld0_xor', i, 1, 1, 'every flag is dead: XOR A')
        if mn == 'CP' and ops[-1] == ('n', 0) and not i.smc_op:
            if not (lo & (RB['fN'] | RB['fPV'] | RB['fH'])):
                add('cp0_or', i, 1, 1, 'N, P/V, H dead: OR A')
    return out


def _zfw_site(an, i):
    """the CALL zfw that stores through the pointer this LD HL,x sets up (link.py's cross-segment store)"""
    P = an.P
    for d in range(1, 4):
        j = P.order[i.idx + d] if i.idx + d < len(P.order) else None
        if j is None:
            return None
        if j.mn == 'CALL' and an.resolve(j, j.tgt) == an.zfw:
            return j
        if j.mn not in ('LD', 'PUSH', 'POP'):
            return None
    return None


def write(an, F, path_md, path_json):
    fs = find(an, F)
    corr = [f for f in fs if f.get('severity') == 'correctness']
    rest = [f for f in fs if f.get('severity') != 'correctness']
    rest.sort(key=lambda f: (-f['nops_iter'], -f['bytes']))
    json.dump(dict(correctness=corr, findings=rest), open(path_json, 'w'), indent=1)
    L = ['# z80flow findings', '',
         'Generated by tools/z80flow (see its README).  Each finding holds on every modelled path; each still',
         'needs the gate.  `nops/it` = NOPs saved per main-loop iteration (profile); bytes = size saved.', '']
    L.append(f'## Correctness: cross-segment accesses ({len(corr)})')
    L.append('')
    L.append('Code in one segment (or in fixed RAM, with any segment paged) naming a label that lives in another')
    L.append('segment\'s &C000-&FFFF: the access goes to whatever segment is paged in at the time.')
    L.append(f'({getattr(an, "zfw_verified", 0)} cross-segment stores through zfw checked: the segment in zfws is the '
             f'label\'s.  Not covered: pointers computed at run time, and labels a future layout could separate.)')
    L.append('')
    for f in corr:
        L.append(f'- **{f["cat"]}** line {f["line"]} `{f["text"]}` ({f["origin"]}): {f["detail"]}')
    L.append('')
    import collections
    tot = collections.defaultdict(lambda: [0, 0.0, 0])
    for f in rest:
        t = tot[f['cat']]; t[0] += 1; t[1] += f['nops_iter']; t[2] += f['bytes']
    L.append('## Totals by category (upper bounds: findings overlap)')
    L.append('')
    L.append('| category | n | NOPs/iter | bytes |')
    L.append('|---|---|---|---|')
    for c, (n, s, b) in sorted(tot.items(), key=lambda x: -x[1][1]):
        L.append(f'| {c} | {n} | {s:.1f} | {b} |')
    L.append('')
    L.append('## Findings, by NOPs/iteration saved (then bytes)')
    L.append('')
    L.append('| # | category | nops/it | bytes | x/it | line | addr | instruction | origin | why |')
    L.append('|---|---|---|---|---|---|---|---|---|---|')
    for n, f in enumerate(rest, 1):
        L.append(f'| {n} | {f["cat"]} | {f["nops_iter"]} | {f["bytes"]} | {f["per_iter"]} | {f["line"]} | '
                 f'{f["space"]}:{f["addr"]} | `{f["text"]}` | {f["origin"]} | {f["detail"]} |')
    L.append('')
    L.append('## Evidence (first 300)')
    L.append('')
    for n, f in enumerate(rest[:300], 1):
        L.append(f'{n}. line {f["line"]} `{f["text"]}` [{f["cat"]}]: {f["evidence"]}')
    open(path_md, 'w').write('\n'.join(L) + '\n')
    return corr, rest
