"""windows -- every instruction of the build cut into overlapping windows, one self-contained brief each.

A REGION is a run of consecutive instructions (in the linked source's order, in one output block) with
one origin: one override (tools/ovr.d file + O() range), compiled 6502 code of one map, the runtime
(src/rt.asm), RTX platform code, or the link_tail.py thunks.  Each region is cut into windows of 64
instructions at a stride of 32 (the last one ends at the region's end), so every instruction is in
one or two windows.  Windows are ranked by the NOPs per main-loop iteration spent in them (profile);
cold windows (never executed in the gate's run) rank last by size: their payoff is bytes.

build/windows/NNNN.md   one brief per window (rank order)
build/windows/index.md  the ranked table; index.json the same
"""
import os, json, collections, re
import model, z80
from analysis import rstr, RALL, SLOTALL
import annotate

WIN, STRIDE = 64, 32

RULES = """\
## Rules (read before proposing)

* Z80 at 4 MHz on a CPC: every instruction costs whole NOPs (1 NOP = 1 us); the costs below are the
  CPC's (tools/z80flow/z80.py, checked against the emulator).  Conditional jumps: taken/not-taken.
* Conventions at every 6502-instruction boundary (labels L<map>_<addr>): A=A, X=C with B=0, Y=E with
  D=0, HL scratch; Z80 carry = 6502 carry at labels/joins/calls; S,Z = N,Z when live.  Native code may
  use anything inside but B and D MUST be 0 on return.  IX, IY, BC', DE', HL' are free; interrupts
  save AF' and BC'; far calls (CALL F_x / G<k>_x thunks) clobber HL, AF', B' (HACKING.md).
* An interrupt may run between any two instructions: it saves and restores every register; the memory
  it reads/writes is listed in the summary.  Do not move stores across code that the interrupt reads.
* Keep every ENTRY POINT below working: same address label, and code entered there must accept the
  live-in shown for it.  At every EXIT, everything in its live-out must hold the same value as before
  (registers, flags, stack slots stkN, memory).  Memory not in a live set may differ only if it is
  provably dead; stores to screen (&4000-&7FFF) and to code (SMC) are never dead.
* SMC: an instruction marked SMC-op has its operand patched at run time (the listed value is not what
  runs); SMC-opc has its opcode patched.  Keep patched instructions, their labels (O<map>_<addr>, x+1)
  and their operand positions exactly as they are, and keep stores that patch other code.
* Notation of the `;|` annotations (state BEFORE the instruction): `$xx` one value, `lo..hi`, `{a,b}`,
  `%bits`, `?` anything; `≡name` the register equals that memory byte; `SZHVNC=` the flags (0/1/?);
  `in:`/`out:` live registers/flags/stack slots; `dead` a store nobody reads; `never`/`always` a
  conditional decided by known flags; `x<n>` executions per main-loop iteration, `<c>n` the cost in NOPs,
  `=<t>` NOPs per iteration.
* Return each proposal as {original lines copied verbatim from the ORIGIN source file named below,
  replacement}, the NOPs/iter and bytes saved, and an argument citing the annotations for every fact
  it relies on.  Few, solid proposals; every change goes through ./gate.sh.
"""


def regions(P):
    out = []
    cur = None
    for i in P.order:
        r = (model.region_of(i), P.space_of_line(i.line)[1])
        if cur is None or cur[0] != r:
            cur = [r, []]
            out.append(cur)
        cur[1].append(i)
    return out


def cut(insns):
    n = len(insns)
    if n <= WIN:
        return [(0, n)]
    starts = list(range(0, n - WIN + 1, STRIDE))
    if starts[-1] + WIN < n:
        starts.append(n - WIN)
    return [(s, s + WIN) for s in starts]


def origin_block(P, insns):
    """the origin description and the source excerpt to edit"""
    i0 = insns[0]
    o = i0.origin
    if o is None:
        return 'unknown origin', ''
    if o[0] in ('ovr', 'rtx'):
        fn = o[1]
        ls = [i.oline for i in insns if i.oline]
        path = P.root + 'tools/ovr.d/' + fn
        if not os.path.exists(path):
            path = P.root + 'tools/' + fn
        lines = open(path).read().split('\n') if os.path.exists(path) else []
        if o[0] == 'ovr':
            head = (f'override **tools/ovr.d/{fn}**, O(\'{o[3]}\', 0x{o[4]:04X}, 0x{o[5]:04X}) called at line {o[2]} '
                    f'(replaces 6502 {o[3]}:{o[4]:04X}-{o[5]:04X})')
        else:
            head = f'RTX platform block of **tools/ovr.d/{fn}** (appended at line {o[2]})'
        if ls and lines:
            a, b = min(ls), max(ls)
            head += f'; matched source lines {a}-{b}'
            ex = '\n'.join(f'{k:5d}  {lines[k - 1]}' for k in range(max(1, a - 2), min(len(lines), b + 2) + 1))
            return head, f'```\n{ex}\n```'
        return head + ' (source lines not matched: the text is generated; search the file)', ''
    if o[0] == 'x':
        six = model.six502()
        mp = o[1]
        addrs = sorted({i.origin[2] for i in insns if i.origin and i.origin[0] == 'x'})
        head = f'compiled 6502 (tools/x6z.py) **{mp}:{addrs[0]:04X}-{addrs[-1]:04X}**: change it with an override O(\'{mp}\', start, end, text) in tools/ovr.d'
        L = []
        last = None
        for a in addrs:
            s = six.get((mp, a))
            if s is None:
                continue
            f, ln, txt, ins = s
            L.append(f'{mp}:{a:04X}  {ins:16s} ; {f.split("/")[-1]}:{ln}  {txt[:70]}')
        return head, ('```\n' + '\n'.join(L) + '\n```') if L else ''
    if o[0] == 'rt':
        ls = [i.origin[1] for i in insns]
        rt = open(P.root + 'src/rt.asm').read().split('\n')
        a, b = min(ls), max(ls)
        ex = '\n'.join(f'{k:5d}  {rt[k - 1]}' for k in range(a, b + 1))
        return f'runtime **src/rt.asm** lines {a}-{b}', f'```\n{ex}\n```'
    return f'far-call thunks generated by tools/link_tail.py ({o[1]})', ''


def busy_waits(an, insns):
    """instructions of a polling loop on a byte the interrupt writes (a short backward loop whose test reads
    it): their time is waiting, not work"""
    P = an.P
    out = set()
    for n, i in enumerate(insns):
        rd = [o for rw, o, w in z80.mem_ops(i) if rw == 'r' and o[1] is None]
        if not rd or not (an.isr_w & an.mb(model.mkey(i.space, rd[0][2]) or 0)):
            continue
        for j in insns[n + 1:n + 4]:
            if j.mn in ('JR', 'JP', 'DJNZ') and j.cc and j.tgt is not None and j.tgt <= i.addr and i.addr - j.tgt < 16:
                for x in insns:
                    if j.tgt <= x.addr <= j.addr:
                        out.add(x.key)
    return out


def brief(an, F, wid, rank, insns, reg, nops, nbytes):
    P = an.P
    bw = busy_waits(an, insns)
    keys = {i.key for i in insns}
    first, last = insns[0], insns[-1]
    hot = nops > 0
    L = [f'# Window {rank:04d}: {model.origin_str(first)}', '']
    L.append(f'- space: {"fixed RAM" if first.space < 0 else "segment " + str(first.space)} '
             f'&{first.addr:04X}-&{(last.addr + last.n - 1) & 0xFFFF:04X}, elite.asm lines {first.line}-{last.line}, '
             f'{len(insns)} instructions, **{nbytes} bytes**')
    L.append(f'- time: **{nops:.1f} NOPs per main-loop iteration** (of {F.flight[1] if F and F.flight else "?"} total)' if F and F.ok else '- time: no profile')
    if hot:
        L.append('- objective: **minimise NOPs/iteration**; secondary: bytes (never trade time for size here)')
    else:
        L.append('- objective: **cold code (never executed in the gate run): minimise bytes** without slowing any '
                 'path; the build must fit a stock 128K machine')
    if bw:
        wn = sum(F.nops_iter(i) for i in insns if i.key in bw) if F and F.ok else 0
        L.append(f'- **busy wait**: {len(bw)} instructions poll a byte the interrupt writes ({wn:.1f} NOPs/iter of '
                 f'waiting, not work: shortening it gains nothing unless the wait itself goes)')
    head, ex = origin_block(P, insns)
    L += ['', '## Origin', '', head, '']
    if ex:
        L += [ex, '']
    # entry points
    ent = []
    for i in insns:
        k = i.key
        why = []
        if k in an.entries:
            why.append('/'.join(an.entries[k]))
        outside = [p for (p, e) in an.pred.get(k, []) if p not in keys]
        if outside:
            why.append('from ' + ', '.join(f'line {P.ins[p].line}' for p in outside[:6]) + ('...' if len(outside) > 6 else ''))
        if k != first.key and i.labels and not why and any(not l.startswith('L') for l in i.labels):
            pass
        if why or k == first.key:
            ent.append(f'- line {i.line} `{",".join(i.labels) or "(no label)"}` {i.text}: {"; ".join(why) or "window start"}; '
                       f'live-in: {rstr(an.live_in.get(k, 0) & (RALL | SLOTALL))}')
    L += ['## Entry points (must be preserved)', ''] + ent + ['']
    # exits
    ex_ = []
    for i in insns:
        k = i.key
        for (s, e) in an.succ.get(k, []):
            if s not in keys:
                ex_.append(f'- line {i.line} `{i.text}` -> line {P.ins[s].line} ({",".join(P.ins[s].labels) or "fall-through"}): '
                           f'live: {rstr(an.live_in.get(s, 0) & (RALL | SLOTALL))}{_memlive(an, an.live_in.get(s, 0))}')
        if k in an.call:
            kind, t = an.call[k]
            e = an.callee_eff(k)
            tn = ','.join(P.ins[t].labels) if t in P.ins else '?'
            ex_.append(f'- line {i.line} `{i.text}`: call {kind} {tn}: callee reads {rstr(e["use"] & RALL)}, '
                       f'may change {rstr(e["maydef"])}{" (UNKNOWN callee: everything)" if e.get("bad") else ""}')
        if k in an.ret and k not in an.tail:
            ex_.append(f'- line {i.line} `{i.text}`: return; live: {rstr(an.live_out.get(k, 0) & RALL)}')
        if k in an.unk:
            ex_.append(f'- line {i.line} `{i.text}`: unresolved exit ({an.unk[k]}): everything live')
    L += ['## Exits', ''] + (ex_ or ['- (none: falls through only inside)']) + ['']
    # SMC
    smc = []
    for i in insns:
        if i.smc_op or i.smc_opc:
            smc.append(f'- line {i.line} `{i.text}`: {"opcode" if i.smc_opc else "operand"} patched ({getattr(i, "smc_why", "?")})')
        for rw, o, w in z80.mem_ops(i):
            if rw != 'w':
                continue
            if o[1] is None:
                rng = (o[2], o[2])
            else:
                acc = an.ptr_res.get(i.key) or []
                rng = None
                for a in acc:
                    if a[0] == 'w' and a[1]:
                        rng = a[1]
            if rng and rng[0] == rng[1]:
                tk = an.resolve(i, rng[0])
                c = P.cover.get(tk) if tk else None
                if c:
                    smc.append(f'- line {i.line} `{i.text}` patches line {c[0].line} `{c[0].text}` (byte {c[1]})')
    L += ['## Self-modifying code', ''] + (smc or ['- none in or targeting this window']) + ['']
    # annotated listing
    L += ['## Code (annotated)', '', '```']
    for i in insns:
        for lab in i.labels:
            L.append(f'{lab}:')
        L.append(f'{i.line:6d} {i.addr:04X}  {i.text:32s} {annotate.annotation(an, F, i)}' + (' WAIT' if i.key in bw else ''))
    L += ['```', '']
    # interrupt
    L += ['## Interrupt', '', f'memory the interrupt reads (live everywhere): '
          + ', '.join(model.kname(P, k) for k in an.mem_names(an.isr_r)) + '; writes (never known): '
          + ', '.join(model.kname(P, k) for k in an.mem_names(an.isr_w)), '']
    L.append(RULES)
    return '\n'.join(L) + '\n'


def _memlive(an, m):
    names = an.mem_names(m & an.MALL)
    if not names:
        return ''
    if len(names) > 12:
        return f' + {len(names)} memory bytes'
    return ' + mem ' + ' '.join(model.kname(an.P, k) for k in names)


def write(an, F, outdir):
    P = an.P
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        if re.fullmatch(r'\d{4}\.md', f):
            os.remove(os.path.join(outdir, f))
    W = []
    for reg, insns in regions(P):
        for a, b in cut(insns):
            ws = insns[a:b]
            nops = sum(F.nops_iter(i) for i in ws) if F and F.ok else 0.0
            bw = busy_waits(an, ws)
            wait = sum(F.nops_iter(i) for i in ws if i.key in bw) if F and F.ok else 0.0
            W.append((nops - wait, sum(i.n for i in ws), reg, ws, wait))
    W.sort(key=lambda w: (-w[0], -w[1]))
    idx = []
    covered = set()
    for rank, (nops, nb, reg, ws, wait) in enumerate(W, 1):
        open(os.path.join(outdir, f'{rank:04d}.md'), 'w').write(brief(an, F, rank, rank, ws, reg, nops, nb))
        covered.update(i.key for i in ws)
        idx.append(dict(rank=rank, nops_iter=round(nops, 2), wait=round(wait, 1), bytes=nb, n=len(ws), origin=model.origin_str(ws[0]),
                        space=ws[0].space, start=f'&{ws[0].addr:04X}', end=f'&{ws[-1].addr:04X}',
                        lines=f'{ws[0].line}-{ws[-1].line}', file=f'{rank:04d}.md'))
    json.dump(idx, open(os.path.join(outdir, 'index.json'), 'w'), indent=0)
    tot = sum(w[0] for w in W)
    L = ['# z80flow windows', '',
         f'{len(W)} windows of up to {WIN} instructions (stride {STRIDE}) over all {len(P.order)} instructions '
         f'({len(covered)} covered); ranked by NOPs per main-loop iteration (each instruction counts in up to two '
         f'windows: the column sums to about twice the total); busy-wait loops (polling a byte the interrupt writes) '
         f'are left out of the ranking (column wait).  Cold windows rank last, by bytes.', '',
         '| rank | NOPs/iter | wait | bytes | insns | space | addresses | asm lines | origin |', '|---|---|---|---|---|---|---|---|---|']
    for d in idx:
        L.append(f'| [{d["rank"]:04d}]({d["file"]}) | {d["nops_iter"]} | {d["wait"] or ""} | {d["bytes"]} | {d["n"]} | {d["space"]} | '
                 f'{d["start"]}-{d["end"]} | {d["lines"]} | {d["origin"]} |')
    open(os.path.join(outdir, 'index.md'), 'w').write('\n'.join(L) + '\n')
    return idx, len(covered)
