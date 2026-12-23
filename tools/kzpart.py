# kzpart.py: profile-weighted partition of code pieces into the paged segments (exec'd by link.py after the
# initial greedy placement). Edges come from tools/callw.txt (tools/zfar.py makes it from a profile).
# Moves pieces between segments to minimise the per-iteration count of cross-segment calls/jumps, keeping each
# segment's code + private data within KZLIM and the data shared between segments (which must sit in fixed
# low RAM) no larger than with the greedy placement.
import collections as _kc, random
_KLRE=re.compile(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ|X)_[0-9A-F]{4})\b')
import math
KZLIM=int(os.environ.get('KZLIM','15600'))
# KZ4=1 (docs/BANKING.md step 4; off by default until bank 7 fits: NOTES.md): the stock 6128's four banks.  Segment k = bank 4+k: 0-2 map at &4000 (C4-C6;
# bank 3, the dashboard/direct-mode buffer, at &C000), 3 is bank 7 at &C000 (C1/C3, beside the back buffer).  Banks 4-6
# keep KZRES46 bytes for the row-31 holes (eight 64-byte blocks: the thunk copies, row 31 block 7's data and the
# configuration byte at &7FFF) and the fragmentation they cause.  Pins (tools/scrw.txt, the screen-access audit): a unit
# that reads or writes bank 1 (the back buffer) goes in bank 7; one that touches bank 3 only, in banks 4-6.  The seed
# is the BBC Master's arrangement by map: M B4 (+ RTX) bank 4, B7c B7 bank 5, B6 bank 6, B5 B5d A bank 7.
# Default (KZ4=0): the 512K layout's free partition (any number of segments, as before).
_KZ4=os.environ.get('KZ4','0')!='0'
# (parity/layout) with KZB7AUTO and the runs' assembled sizes (tools/runsz.txt) the reserves were set again by what a
# link left free (docs/parity/layout.md): KZRES46 150 (was 640: the eight holes are 448 bytes beyond _flim's 64, but
# the assembled sizes already hold the far sites' extra bytes that the thunk estimate counts again, ~230 a bank, and
# the pads before aligned data are filled by the packer), KZB7M 500 for bank 7 and its overflow.
# (parity/layout) tools/kzres.txt ("KZRES46 KZRES7"), written by tools/kzlayout.sh with the layout it chose, gives the
# defaults: the tightest reserves whose layout linked (env overrides)
_KZRESF=[int(x) for x in open(ROOT+'tools/kzres.txt').read().split()] if os.path.exists(ROOT+'tools/kzres.txt') and _KZ4 else None
KZRES46=int(os.environ.get('KZRES46',str(_KZRESF[0]) if _KZRESF else '150' if os.environ.get('KZB7AUTO','1')!='0' and _KZ4 else '640'))
KZRES7=int(os.environ.get('KZRES7',str(_KZRESF[1]) if _KZRESF else '-900'))   # bank 7's reserve: negative because kzpart counts bank 7's private data that link.py then spills into fixed holes (~900 bytes); -900 lets bank 7 take the hot units it should (bankimpl step 7: 13.9 -> 8.9 crossings/iter)
if _KZ4:     # four banks: their whole 16K (the far thunks' estimate is in _flim)
    KZLIM=int(os.environ.get('KZLIM','16200')); SEGLIM=int(os.environ.get('KZSEGLIM','16300'))
# (parity/layout) KZB7AUTO (default 1): the fixed RAM that the fixed data leaves free is bank 7's overflow (link.py's
# _b7xauto moves bank 7 runs there after the partition), so bank 7's limits rise by _B7ROOM = the fixed areas' size
# - the fixed data of the layout being judged - _B7RES (KZFRES, the runtime's growth; KZB7M, default 500, for holes too
# small to use and the estimates; b7x.txt's own runs).  Updated by _b7room() wherever a layout is judged: a move that
# makes data private to a bank 4-6 gives bank 7 that many bytes, one that shares data takes them.  KZRES7 stays the
# (Data that only bank 7's code reads is counted as fixed data, never as bank 7's own: with the overflow the two are one
# pool, and counting it by where it fits made the room depend on itself.)
# estimate's correction.  With it there is no fixed code (KZFCODE defaults to 0: link.py): those leaf units cost
# their bank bytes and the fixed room goes to bank 7, which is the bank that binds.
_B7AUTO=_KZ4 and os.environ.get('KZB7AUTO','1')!='0'
_B7ROOM=0; _FIXTOT=None; _B7RES=0
def _b7room(fx):
    global _B7ROOM
    if _FIXTOT is not None: _B7ROOM=max(0,_FIXTOT-fx-_B7RES)
def _res(s): return (KZRES46 if s<3 else KZRES7-_B7ROOM) if _KZ4 else 0
def _kl(s): return KZLIM-_res(s)       # a segment's code
def _sl(s): return SEGLIM-_res(s)      # its code + private data
def _flim(s): return 16384-64-_res(s)  # its code + data + far thunks
def _kz_uncond(p):
    for l in reversed(p.lines):
        t=l.strip()
        if not t or t.endswith(':') or t.startswith(';'): continue
        if t=='RET' or t=='JP (HL)' or t=='JP (IX)' or t=='JP (IY)': return True
        if t.startswith('@J  ') and len(t.split())==2: return True
        if (t.startswith('JP ') or t.startswith('JR ')) and ',' not in t: return True
        return False
    return False
_kp=[p for p in pieces]
# (parity/layout) tools/runsz.txt (link_tail.py's build/out/runsz.txt of an earlier link, copied by relayout.sh): the
# assembled size of each fall-through run whose text is still the same (hash) replaces the lsize estimate, spread over
# the run's pieces; the others keep the estimate.  KZRUNSZ=0: estimates only.  With it KZRES46 / KZRES7 are physical
# (the row-31 holes; nothing), no longer corrections for the estimate.
_rsz={}
if os.path.exists(ROOT+'tools/runsz.txt') and os.environ.get('KZRUNSZ','1')!='0':
    import hashlib as _hl
    for _ln in open(ROOT+'tools/runsz.txt'):
        _q=_ln.split()
        if len(_q)>=3: _rsz[_q[0]]=(int(_q[1]),_q[2])
    _run=[]; _rn=0; _re0=0; _rm=0
    for _p in _kp+[None]:
        if _p is not None: _run.append(_p)
        if _run and (_p is None or _kz_uncond(_p)):
            _L=[_l for _q in _run for _l in _q.lines]
            _f=next((_l[:-1] for _l in _L if _l.endswith(':')),None)
            _e=sum(_q.size for _q in _run)
            if _f in _rsz and _e>0 and _rsz[_f][1]==_hl.md5(chr(10).join(_L).encode()).hexdigest()[:12]:
                _m=_rsz[_f][0]; _acc=0
                for _q in _run: _q.size0=_q.size; _q.size=_q.size*_m//_e; _acc+=_q.size
                _run[0].size+=_m-_acc; _rn+=1; _re0+=_e; _rm+=_m
            _run=[]
    print('kzpart: assembled sizes for',_rn,'runs:',_re0,'bytes by the estimate,',_rm,'assembled')
# units: runs of pieces that fall through into the next one stay together, in order
_units=[]; _cur=[]
for p in _kp:
    _cur.append(p)
    if p.lines and _kz_uncond(p) or p is _kp[-1]:
        _units.append(_cur); _cur=[]
if _cur: _units.append(_cur)
# plain references between units (hand-written CALL/JP/JR, LD HL,label ...) need the same segment: merge them.
# Only @J/@C sites and LD (O..),A stores are safe across segments (LOW/HIGH/DW of a code label would become
# a thunk address, wrong when the label is a table inside code).
_l2u={}
for ui,u in enumerate(_units):
    for p in u:
        for l in p.lines:
            if l.endswith(':'): _l2u[l[:-1]]=ui
            elif ' EQU ' in l: _l2u[l.split()[0]]=ui
_bpar=list(range(len(_units)))
def _bf(x):
    while _bpar[x]!=x: _bpar[x]=_bpar[_bpar[x]]; x=_bpar[x]
    return x
_IDR=re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# a cross-segment @J becomes JP thunk (which pushes zret<k>): that adds a frame, so it is only safe where the 6502 stack depth is
# 0 at the jump (relative to the routine entry) and the code jumped to never pops below its own level.
_PUSH={'PHA','PHX','PHY','PHP'}; _POP={'PLA','PLX','PLY','PLP'}
_dep=_kc.defaultdict(set)
for e_ in entries:
    seen={}; work=[(e_,0)]
    while work:
        x,d=work.pop()
        if x in seen or x not in succ: continue
        seen[x]=d; _dep[x].add(d)
        it=items[x]; nd=d
        if it.kind=='I':
            if it.op in _PUSH: nd=d+1
            elif it.op in _POP: nd=d-1
        if it.kind=='I' and it.op=='JSR': work.append((x+1,nd)); continue
        for y in succ[x]: work.append((y,nd))
_popc={}; _pbw={}
# pops the static depth walk cannot pair up, though they are balanced at run time: pop -> its push. BPRNT's PLP
# (M:3EA6) runs once, when XX17 reaches 0; the loop back through TT35 then exits at BMI rT10 before it again.
# The pop is ignored only on paths that went through the push.
_KZBAL={('M',0x74B7):('M',0x7414)}
def _pops_below(t0,drops):
    """does code from item t0 (until RTS) pop below its own level? drops: count PLA:PLA return drops too"""
    k=(t0,drops)
    if k in _popc: return _popc[k]
    seen=set(); seenx=set(); work=[(t0,0)]; bad=False
    while work and not bad:
        x,d=work.pop()
        if (x,d) in seen or x not in succ: continue
        seen.add((x,d)); seenx.add(x)
        if len(seen)>20000: bad=True; _pbw[k]='big'; break
        it=items[x]; nd=d
        if it.kind=='I':
            if it.op in _PUSH: nd=d+1
            elif it.op in _POP:
                if d<=0 and (it.map,it.addr) in _KZBAL and at[_KZBAL[(it.map,it.addr)][0]].get(_KZBAL[(it.map,it.addr)][1]) is not None and at[_KZBAL[(it.map,it.addr)][0]][_KZBAL[(it.map,it.addr)][1]].idx in seenx: continue
                if d<=0 and (drops or not (x in DROP1 or x in DROP2)): bad=True; _pbw[k]=f'{items[x].map}:{items[x].addr:04X} {it.op}'; break
                nd=d-1
            elif it.op=='TXS': continue      # LD SP,...: frames above are discarded anyway
            elif it.op in('RTS','RTI'): continue
        if it.kind=='I' and it.op=='JSR': work.append((x+1,nd)); continue
        for y in succ[x]: work.append((y,nd))
    _popc[k]=bad; return bad
_LRE2=re.compile(r'^L(M|B4|B7c|B7|B5d|B5|A|B6|HZ)_([0-9A-F]{4})$')
def _item_of(lab):
    m=_LRE2.match(lab)
    if not m: return None
    return at[m[1]].get(int(m[2],16))
_SPE=set()
for x_,d_,e_ in stack_pops:
    if x_ in DROP1 or x_ in DROP2: continue
    _SPE.add(e_)
def _far_ok(curlab,t,call):
    """A cross-segment @C (and a tail call) works where the callee pops nothing of its caller's except a
    PLA:PLA return drop (zdrop sees through the far frame); a JMP/branch also needs nothing pushed at the
    jump and no drop at all in the code jumped to."""
    ti=_item_of(t)
    if ti is None: return True
    ci=_item_of(curlab) if curlab else None
    if call or (ci is not None and ci.kind=='I' and ci.op=='JSR'):
        return not _pops_below(ti.idx,False)
    if ci is None: return False
    return _dep.get(ci.idx,{0})<={0} and not _pops_below(ti.idx,True)
_nbj=[0]; _why=[]
for ui,u in enumerate(_units):
    for p in u:
        cl_=None
        for l in p.lines:
            t=l.strip()
            if _LRE2.match(t[:-1]) and t.endswith(':'): cl_=t[:-1]
            if t.startswith('@J') or t.startswith('@C'):
                v=_l2u.get(t.split()[-1])
                if v is not None and v!=ui and not _far_ok(cl_,t.split()[-1],t.startswith('@C')): _bpar[_bf(v)]=_bf(ui); _nbj[0]+=1; _why.append(('stack',ui,v,cl_,t))
                continue
            if not t or t.endswith(':') or t[0] in ';' or '@F' in t or (_KZ4 and t.startswith('ASSERT ')): continue    # (KZ4: an ASSERT names labels, it makes no reference)
            if re.match(r'LD \(.*\),A$',t) and _KLRE.search(t) and not any(m[0]!='O' and m in _l2u for m in _IDR.findall(t[4:t.index(')')])): continue   # standard label, not a hand-written code label's byte (those bind: same segment)
            addr_=('LOW' in t or 'HIGH' in t)
            for m in _IDR.findall(t.split(';')[0]):
                if addr_ and _item_of(m) is not None and _item_of(m).kind=='I': continue   # becomes F_ (any segment)
                v=_l2u.get(m)
                if v is not None and v!=ui: _bpar[_bf(v)]=_bf(ui); _why.append(('ref',ui,v,cl_,t))
# hand-written return drops (POP HL for a PLA:PLA that the override knows drops a near return address) are wrong
# behind a far frame: the caller and the dropper must share a segment.  Such pairs, (dropper, its only caller):
# H_CIRC (60_frame.py) drops CIRCLE's return (B4 &9CF0 calls it), then the PLANET glue's (54_b4y.py binds CIRCLE
# to it with a raw reference).  (Found by a relayout: H_CIRC in another segment returned into the wrong one.)
_KZBINDL=[('LM_27F3','LB4_9CF0')]
for _a,_b in _KZBINDL:
    _ua,_ub=_l2u.get(_a),_l2u.get(_b)
    if _ua is None or _ub is None: print('kzpart: bind label missing',_a,_b); continue
    if _bf(_ua)!=_bf(_ub): _bpar[_bf(_ub)]=_bf(_ua); _why.append(('drop',_ua,_ub,_a,_b))
# a far jump nests a frame until the target returns, so a loop must not cross segments: every control-flow
# cycle of the 6502 code (JSR edges excluded) stays in one unit
def _sccs():
    idx={}; low={}; onst=set(); st=[]; out=[]; n=[0]
    for root in succ:
        if root in idx: continue
        work=[(root,0)]
        while work:
            v,k=work.pop()
            if k==0:
                idx[v]=low[v]=n[0]; n[0]+=1; st.append(v); onst.add(v)
            ss=succ.get(v,[])
            if k<len(ss):
                work.append((v,k+1)); w=ss[k]
                if w not in succ: continue
                if w not in idx: work.append((w,0))
                elif w in onst: low[v]=min(low[v],idx[w])
                continue
            for w in ss:
                if w in succ and w in onst and idx[w]>idx[v]: low[v]=min(low[v],low[w])
            if low[v]==idx[v]:
                c=[]
                while True:
                    w=st.pop(); onst.discard(w); c.append(w)
                    if w==v: break
                out.append(c)
    return out
_nscc=0
for c in _sccs():
    if len(c)<2: continue
    us={_l2u.get(f'L{items[x].map}_{items[x].addr:04X}') for x in c}-{None}
    us=list(us)
    for u in us[1:]:
        if _bf(u)!=_bf(us[0]): _bpar[_bf(u)]=_bf(us[0]); _nscc+=1; _why.append(('loop',us[0],u,'',''))
print('kzpart: loop binds',_nscc)
_bg=_kc.defaultdict(list)
if os.environ.get('KZWHY'):
    _wl=os.environ['KZWHY']; _wr=_bf(_l2u[_wl]) if _wl!='*' else None
    def _un(u): return next((l[:-1] for p in _units[u] for l in p.lines if l.endswith(':')),'?')+'/%d'%sum(p.size for p in _units[u])
    for k,a,b,c,t in _why:
        if _wr is None or _bf(a)==_wr:
            ti=_item_of(t.split()[-1]) if t else None
            print('  why',k,_un(a),_un(b),c,t[:60],_pbw.get((ti.idx,False)) if ti else '',_pbw.get((ti.idx,True)) if ti else '')
for ui in range(len(_units)): _bg[_bf(ui)].append(ui)
_units=[[p for ui in sorted(g) for p in _units[ui]] for g in sorted(_bg.values())]
print('kzpart: bound units',len(_units),'stack binds',_nbj[0],'largest',max(sum(p.size for p in u) for u in _units))
_uof={}; _lab2u={}
for ui,u in enumerate(_units):
    for p in u:
        _uof[id(p)]=ui
        for l in p.lines:
            if l.endswith(':'): _lab2u[l[:-1]]=ui
            elif ' EQU ' in l: _lab2u[l.split()[0]]=ui
_usz=[sum(p.size for p in u) for u in _units]
_useg=[max({p.seg for p in u},key=lambda s:sum(q.size for q in u if q.seg==s)) for u in _units]
_PIN={}         # unit -> 3 (bank 7 only) or -3 (not bank 7)
if _KZ4:
    _sw={}
    if os.path.exists(ROOT+'tools/scrw.txt'):
        for _ln in open(ROOT+'tools/scrw.txt'):
            _q=_ln.split()
            if len(_q)==2 and not _ln.startswith('#'): _sw[_q[0]]=int(_q[1],16)
    _UAREA={'M':0,'B4':0,'B7c':1,'B7':1,'B6':2,'B5':3,'B5d':3,'A':3}
    for _ui,_u in enumerate(_units):
        _f=0
        for _p in _u:
            for _l in _p.lines:
                if _l.endswith(':'): _f|=_sw.get(_l[:-1],0)
                elif 'ZS3' in _l or _l.strip()=='@S3': _f|=0x100     # (step 5: reaches bank 3 at &C000 from banks 4-6)
        if _f&3 and _f&0x100: print('kzpart: KZ4 unit both writes bank 1 and reaches bank 3 at &C000:',_ui)
        if _f&3: _PIN[_ui]=3
        elif _f&0x160: _PIN[_ui]=-3
        _by=_kc.Counter()
        for _p in _u: _by[_UAREA.get(_p.mp,0)]+=_p.size
        _useg[_ui]=_PIN[_ui] if _PIN.get(_ui)==3 else _by.most_common(1)[0][0]
        if _PIN.get(_ui)==-3 and _useg[_ui]==3: _useg[_ui]=2
    print('kzpart: KZ4 pins: bank 7',sum(_usz[u] for u in _PIN if _PIN[u]==3),'bytes, not bank 7',sum(_usz[u] for u in _PIN if _PIN[u]==-3),'bytes')
    for _ui in sorted(_PIN,key=lambda u:-_usz[u]):
        if _usz[_ui]<int(os.environ.get('KZPINV','400')): continue
        _by=_kc.Counter()
        for _p in _units[_ui]: _by[_p.mp]+=_p.size
        _ls=[_l[:-1] for _p in _units[_ui] for _l in _p.lines if _l.endswith(':') and _sw.get(_l[:-1],0)&(3 if _PIN[_ui]==3 else 0x60)]
        print('  pin',_PIN[_ui],_usz[_ui],dict(_by),'by',_ls[:6])
def _pok(u,s):
    p=_PIN.get(u)
    return p is None or (s==3 if p==3 else s!=3)
# KZ4: the units link.py's _fixcode may put in fixed RAM (leaves: no reference to another code unit, no DS/ALIGN/RTX)
# take no bank room here (counted 0; _fixcode measures them and places them after the partition).  Not a unit that
# touches bank 3 only (it reaches bank 3 through &C000 from banks 4-6); a bank-1 one only if every unit naming it
# is pinned to bank 7 (fixed code runs in its caller's configuration: it must be C1/C3).  _FCOK: the units allowed.
_FCOK=set(); _usz0=list(_usz)
# KZ4: bank 7's overflow in fixed RAM (tools/b7x.txt, docs/BANKING.md option (c)): the fall-through runs holding the
# labels listed there stay in segment 3 for the link (their calls in and out are bank 7's: near from bank 7, thunks from
# and to banks 4-6) but link.py's _b7x places them in fixed RAM, where they run with bank 7 and a screen mapped
# (C1/C3) like the rest of bank 7.  Their units are pinned to bank 7; their bytes are not counted in it.
B7XRUNS=[]
if _KZ4 and os.path.exists(ROOT+'tools/b7x.txt'):
    _bxl={_ln.split()[0] for _ln in open(ROOT+'tools/b7x.txt') if _ln.strip() and not _ln.startswith('#')}
    _run=[]; _runs=[]
    for _p in pieces:
        _run.append(_p)
        if _kz_uncond(_p): _runs.append(_run); _run=[]
    if _run: _runs.append(_run)
    _seen=set()
    for _r in _runs:
        _ls={_l[:-1] for _p in _r for _l in _p.lines if _l.endswith(':')}
        if not (_ls&_bxl): continue
        _seen|=_ls&_bxl
        if any(any(re.match(r'\s*(DS |ALIGN |; @rtx)',_l) for _l in _p.lines) for _p in _r): print('kzpart: B7X run with alignment, left in bank 7:',sorted(_ls&_bxl)); continue
        B7XRUNS.append(_r)
        for _p in _r:
            _p.b7x=True; _u=_uof[id(_p)]; _usz[_u]-=_p.size; _PIN[_u]=3
    if _bxl-_seen: print('kzpart: B7X labels not found:',sorted(_bxl-_seen))
    print('kzpart: B7X runs',len(B7XRUNS),sum(_p.size for _r in B7XRUNS for _p in _r),'bytes (bank 7 code for fixed RAM)')
if _KZ4:
    _refby=_kc.defaultdict(set)
    for _ui,_u in enumerate(_units):
        for _p in _u:
            for _l in _p.lines:
                if _l.endswith(':') or ' EQU ' in _l: continue
                for _m in _IDR.findall(_l.split(';')[0]):
                    _v=_lab2u.get(_m)
                    if _v is not None and _v!=_ui: _refby[_v].add(_ui)
    for _ui,_u in enumerate(_units):
        _L=[_l for _p in _u for _l in _p.lines]
        if any(re.match(r'\s*(DS |ALIGN |; @rtx)',_l) for _l in _L): continue
        _own={_l[:-1] for _l in _L if _l.endswith(':')}|{_l.split()[0] for _l in _L if ' EQU ' in _l}
        if any(_lab2u.get(_m) not in (None,_ui) for _l in _L if not (_l.endswith(':') or ' EQU ' in _l) for _m in _IDR.findall(_l.split(';')[0]) if _m not in _own): continue
        if _PIN.get(_ui)==-3 or any(getattr(_p,"b7x",False) for _p in _u): continue
        if _PIN.get(_ui)==3 and not all(_PIN.get(_v)==3 for _v in _refby[_ui]): continue
        if os.environ.get('KZFCODE','0' if _B7AUTO else '1')=='0': continue      # (no fixed code: link.py's _fixcode is off too, the unit keeps its bank bytes)
        _FCOK.add(_ui); _usz[_ui]=0
    for _u in range(len(_units)):
        if _PIN.get(_u)==3: _useg[_u]=3
    print('kzpart: KZ4 fixed-code candidates',len(_FCOK),sum(_usz0[u] for u in _FCOK),'bytes (not counted in the banks)')
# data chunks: which units reference them; always-fixed ones
_dlab={}
for c in data:
    for l in c.lines:
        if l.endswith(':'): _dlab[l[:-1]]=c
_dusers=_kc.defaultdict(set); _dfix=set(); _desc=set()
for ui,u in enumerate(_units):
    for p in u:
        for l in p.lines:
            for m in _KLRE.findall(l):
                c=_dlab.get(m)
                if c is not None:
                    _dusers[id(c)].add(ui)
                    if 'LOW' in l or 'HIGH' in l: _desc.add(id(c))
# a data label stored AS DATA (DW / DB LOW,HIGH in any data chunk, its own included: the ship blueprint table
# B6 &9907/&994B points into its own chunk) is a pointer that 6502 code copies into zero page and reads with
# (zp),Y.  For the zero-page pointers in x6z's SCRZP that goes through zxl, which sends pages &C0-&FF to the
# KZSCR scratch page (a BBC address there is HAZEL/MOS), not to the paged segment: such data must sit in fixed
# low RAM, whichever segment its users end up in.  (Placed in a segment, the blueprints' face-data pointer read
# &DC/&DD as scratch: c1 replay iteration 2691 lost a polygon edge, only in layouts where the chunk fitted.)
for c in data:
    for l in c.lines:
        if ' EQU ' in l: continue
        for m in _KLRE.findall(re.sub(r'^\w+:','',l)):
            o=_dlab.get(m)
            if o is not None: _dfix.add(id(o))
    for a_,n_,nm_ in rg:
        if a_>=LOWTOP and c.mp=='M' and any(l.endswith(':') and l.startswith('LM_') and a_<=int(l[3:7],16)<a_+n_ for l in c.lines): _dfix.add(id(c))
for m in RTREF:
    if m in _dlab: _dfix.add(id(_dlab[m]))
# data whose address is loaded (LOW/HIGH) and stored to a SCRZP pointer is read through zxl: fixed RAM too
# (the same test as link.py's ZXL check)
_SZk=set(SCRZP)|{z+1 for z in SCRZP}
for _u in _units:
    for _p in _u:
        _L=_p.lines
        for _i,_l in enumerate(_L):
            if ('LOW' not in _l and 'HIGH' not in _l) or ' EQU ' in _l: continue
            for _m in _KLRE.findall(re.sub(r'^\w+:','',_l)):
                _c=_dlab.get(_m)
                if _c is None: continue
                for _l2 in _L[_i+1:_i+6]:
                    _m2=re.match(r'\s*LD \((\d+)\),[A-E]$',_l2)
                    if _m2 and int(_m2[1]) in _SZk: _dfix.add(id(_c))
_dby={id(c):c for c in data}
print('kzpart: data with escaping addresses',len(_desc),sum(_dby[k].size for k in _desc),[(_dby[k].mp,hex(_dby[k].addr),_dby[k].size) for k in _desc if _dby[k].size>100])
_udata=_kc.defaultdict(list)
for k,us in _dusers.items():
    for ui in us: _udata[ui].append(k)
# edges between units
_W=_kc.defaultdict(float)
_cw=ROOT+'tools/callw.txt'
if os.path.exists(_cw):
    for ln in open(_cw):
        p_=ln.split()
        if len(p_)!=3: continue
        a_=_lab2u.get(p_[1]); b_=_lab2u.get(p_[2])
        if a_ is None or b_ is None or a_==b_: continue
        _W[(a_,b_)]+=float(p_[0]); _W[(b_,a_)]+=float(p_[0])
# layout experiments: KZJOIN="labA+labB,..." adds a heavy edge (KZJW calls/iter) between two labels' units
for _j in filter(None,os.environ.get('KZJOIN','').split(',')):
    _a,_b=(_lab2u.get(x) for x in _j.split('+'))
    if _a is not None and _b is not None and _a!=_b: _W[(_a,_b)]+=float(os.environ.get('KZJW','50')); _W[(_b,_a)]+=float(os.environ.get('KZJW','50'))
    else: print('kzpart: KZJOIN?',_j)
# the vsync interrupt calls these two back to back (link_tail zirqcall): one segment switch if together
_a,_b=_lab2u.get('LM_2647'),_lab2u.get('LM_2A19')
if _a is not None and _b is not None and _a!=_b: _W[(_a,_b)]+=6.4; _W[(_b,_a)]+=6.4
# a data table of code addresses (DW of routine labels: dispatch tables) gets a global far thunk (fixed RAM, which
# is nearly full: link.py asserts the runtime end) for every target outside the table's own segment: a small edge
# between the table's users and its targets keeps them together where it costs nothing else
KZDW=float(os.environ.get('KZDW','0.2'))
for c in data:
    us=_dusers.get(id(c))
    if not us or KZDW<=0: continue
    ts=set()
    for l in c.lines:
        if 'DW' not in l: continue
        for m in _KLRE.findall(re.sub(r'^\w+:','',l)):
            v=_lab2u.get(m)
            if v is not None: ts.add(v)
    for u in us:
        for v in ts:
            if u!=v: _W[(u,v)]+=KZDW; _W[(v,u)]+=KZDW
_adj=_kc.defaultdict(dict)
for (a_,b_),w_ in _W.items(): _adj[a_][b_]=w_
_NS=4 if _KZ4 else len(segs)
def _kz_fits(fx_list):
    """would these fixed data chunks fit the low-RAM areas? (link.py's fixed_layout: the same placement)"""
    _o,_b,_f=fixed_layout(fx_list)
    if _b and os.environ.get('KZDUMP'): print('  FITFAIL',[(c.mp,hex(c.addr),c.size) for c in _b],'free',sorted((hex(a),b-a) for a,b,_ in _f))
    return not _b
def _kz_fixed():
    code=[0]*_NS
    for ui,s in enumerate(_useg):
        if s is not None: code[s]+=_usz[ui]
    f=list(code); out=[]
    for c in data:
        k=id(c); us=_dusers.get(k)
        ss={_useg[u] for u in us} if us else set()
        if len(ss)==1 and k not in _dfix and None not in ss:
            s=next(iter(ss))
            if not (_B7AUTO and s==3) and f[s]+segpad(f[s],c)+c.size<_sl(s): f[s]+=segpad(f[s],c)+c.size; continue
        out.append(c)
    return out
def _kz_state():
    code=[0]*_NS
    for ui,s in enumerate(_useg):
        if s is not None: code[s]+=_usz[ui]
    f=list(code); priv=[0]*_NS; fx=0
    for c in data:
        k=id(c); us=_dusers.get(k)
        ss={_useg[u] for u in us} if us else set()
        if len(ss)==1 and k not in _dfix and None not in ss:
            s=next(iter(ss))
            if not (_B7AUTO and s==3) and f[s]+segpad(f[s],c)+c.size<_sl(s): f[s]+=segpad(f[s],c)+c.size; priv[s]+=c.size; continue
        fx+=c.size
    return code,priv,fx
def _kz_cut():
    return sum(w for (a_,b_),w in _W.items() if a_<b_ and _useg[a_]!=_useg[b_])
def _kz_fail(msg):
    # no legal layout: say so where gate.sh looks (NO ROOM), leave no stale binaries behind and stop
    print('NO ROOM kzpart: '+msg)
    _o=ROOT+'build/out/'
    if os.path.isdir(_o):
        for _f in os.listdir(_o): os.remove(_o+_f)
    sys.stdout.flush(); sys.exit(3)
def _nm0(u): return next((l[:-1] for p in _units[u] for l in p.lines if l.endswith(':')),'?')
for _u in range(len(_units)):
    if _usz[_u]>max(_kl(s) for s in range(_NS) if _pok(_u,s)): _kz_fail(f'unit {_u} ({_nm0(_u)}, {_usz[_u]} bytes) is larger than a segment it may go in (KZLIM {KZLIM})')
def _kz_att(u,s):
    return sum(w for v,w in _adj[u].items() if v!=u and _useg[v]==s)
def _kz_legalise(perbyte=False):
    """move units out of any segment over KZLIM, cheapest cut first, into segments with room"""
    code=_kz_state()[0]; nmv=0
    while True:
        over=[s for s in range(_NS) if code[s]>_kl(s)]
        if not over: return nmv
        s=max(over,key=lambda x:code[x]-_kl(x)); ex=code[s]-_kl(s); best=None
        for u in range(len(_units)):
            if _useg[u]!=s or not _usz[u]: continue
            a0=_kz_att(u,s)
            for t in range(_NS):
                if t==s or code[t]+_usz[u]>_kl(t) or not _pok(u,t): continue
                # cut added per byte of excess removed; a unit at least as big as the excess finishes the job
                d=a0-_kz_att(u,t)
                k=(0,d,_usz[u]) if _usz[u]>=ex and not perbyte else (1,(d+0.01)/max(1,min(_usz[u],ex)),0)
                if best is None or k<best[0]: best=(k,u,t)
        if best is None:
            # nothing fits anywhere directly: repack everything first-fit decreasing (cut is repaired later)
            code=[0]*_NS
            for u in sorted(range(len(_units)),key=lambda u:-_usz[u]):
                t=min((x for x in range(_NS) if _pok(u,x)),key=lambda x:code[x]-_kl(x))
                if code[t]+_usz[u]>_kl(t): _kz_fail(f'code does not fit {_NS} segments of {KZLIM} bytes (total {sum(_usz)})')
                _useg[u]=t; code[t]+=_usz[u]
            return nmv+len(_units)
        _,u,t=best; _useg[u]=t; code[s]-=_usz[u]; code[t]+=_usz[u]; nmv+=1
_kz_u0=list(_useg)
if _B7AUTO:
    _o,_b,_f=fixed_layout(_kz_fixed())
    _FIXTOT=sum(f_[1]-f_[0] for f_ in _f)+_kz_state()[2]-sum(c.size for c in _b)
    _B7RES=int(os.environ.get('KZFRES','100'))+int(os.environ.get('KZB7M','500'))+sum(p.size for r in B7XRUNS for p in r)
    _b7room(_kz_state()[2])
    print('kzpart: KZB7AUTO fixed areas',_FIXTOT,'reserve',_B7RES,'bank 7 room at the start',_B7ROOM)
print('kzpart: start seg code',_kz_state()[0]); print('kzpart: legalise moves',_kz_legalise(),'seg code',_kz_state()[0])
_code,_priv,_fx0=_kz_state()
_FXCAP=int(os.environ.get('KZFIX','21800'))+sum(c.size for c in data if c.mp=='RT')   # (the runtime's own variables, zcmd, are fixed data outside the cap)
print('kzpart: units',len(_units),'cut before %.1f'%_kz_cut(),'fixed data',_fx0)
KZLAM=float(os.environ.get('KZLAM','0.1'))   # calls/iter that one byte of fixed data over the cap is worth
def _kz_pen(fx): return KZLAM*max(0,fx-_FXCAP)
_kzst=[0]; _KZSTEPS=int(os.environ.get("KZSTEPS","100000"))
def _nm(u): return next((l[:-1] for p in _units[u] for l in p.lines if l.endswith(":")),"?")
# KZTH: moves must also keep every segment's code + private data + far-thunk estimate inside its 16K window
KZTH=int(os.environ.get('KZTH','1'))
def _kz_try(moves,gcut=None):
    """moves: list of (unit,newseg). Applies and returns the total gain (cut + fixed-data penalty) if positive."""
    old=[(u,_useg[u]) for u,_ in moves]
    fx0=_kz_state()[2]; c0=_kz_cut()
    for u,s in moves: _useg[u]=s
    code,priv,fx=_kz_state(); _b7room(fx)
    g=c0-_kz_cut()+_kz_pen(fx0)-_kz_pen(fx)
    if gcut is not None and gcut>=1e5: g=1e6
    if g>0.05 and all(code[s]<=_kl(s) for s in range(_NS)) and all(_pok(u,s) for u,s in moves) and _kzst[0]<_KZSTEPS and (not KZTH or all(x<=_flim(s) for s,x in enumerate(_kz_full()))):
        _kzst[0]+=1
        if _kzst[0]==_KZSTEPS: print("kzpart: last move",[(_nm(u),s) for u,s in moves][:6])
        return g
    for u,s in old: _useg[u]=s
    _b7room(fx0)
    return None
def _kz_gain(G,s):
    gs=set(G); cur=_useg[G[0]]; g=0.0
    for u in G:
        for v,w in _adj[u].items():
            if v in gs: continue
            if _useg[v]==s: g+=w
            elif _useg[v]==cur: g-=w
    return g
def _kz_evict(G,s,force=False):
    """move group G to s, first evicting s's least attached units to the emptiest other segment"""
    code=_kz_state()[0]
    need=code[s]+sum(_usz[u] for u in G)-_kl(s)
    gs=set(G); ev=[]
    for v in range(len(_units)):
        if _useg[v]!=s or v in gs: continue
        att=sum(w for x,w in _adj[v].items() if _useg[x]==s)
        ev.append((att/max(_usz[v],1),v))
    ev.sort()
    t=min((x for x in range(_NS) if x!=s),key=lambda x:code[x]-_kl(x))
    mv=[]; fr=0
    for _,v in ev:
        if fr>=need: break
        if not _pok(v,t): continue
        mv.append(v); fr+=_usz[v]
    if fr<need: return None
    return _kz_try([(u,s) for u in G]+[(v,t) for v in mv],1e6 if force else None)
def _kz_refine(groups,rounds=30):
    for _it in range(rounds):
        imp=0
        order=sorted(range(len(groups)),key=lambda i:-sum(sum(_adj[u].values()) for u in groups[i]))
        for gi in order:
            G=groups[gi]
            if len({_useg[u] for u in G})!=1: continue
            hasd=any(_udata.get(u) for u in G)
            if not any(_adj[u] for u in G) and not hasd: continue
            exc=_kz_state()[2]>_FXCAP
            cur=_useg[G[0]]; best=[]
            for s in range(_NS):
                if s==cur: continue
                g=_kz_gain(G,s)
                if g>0.05 or (exc and hasd): best.append((g,s))
            done=False
            for g,s in sorted(best,reverse=True):
                r=_kz_try([(u,s) for u in G],g)
                if r: imp+=r; done=True; break
            if done or not best: continue
            g,s=max(best)
            if g<=0.05: continue
            cands=[]
            for hi,H in enumerate(groups):
                if hi==gi or len({_useg[u] for u in H})!=1 or _useg[H[0]]!=s: continue
                cross=sum(_W.get((u,v),0) for u in G for v in H)
                g2=g+_kz_gain(H,cur)-2*cross
                if g2>0.05: cands.append((g2,hi))
            done=False
            for g2,hi in sorted(cands,reverse=True)[:12]:
                r=_kz_try([(u,s) for u in G]+[(v,cur) for v in groups[hi]],g2)
                if r: imp+=r; done=True; break
            if done: continue
            r=_kz_evict(G,s)
            if r: imp+=r
        if imp<0.05: break
# heavy-edge clusters, coarse to fine
KZV=os.environ.get('KZV')
def _kz_cl():
    for CL in (12000,9000,6000,4000,2500,1500,0):
        par=list(range(len(_units))); csz=list(_usz)
        def fnd(x):
            while par[x]!=x: par[x]=par[par[x]]; x=par[x]
            return x
        if CL:
            for (a_,b_),w in sorted(_W.items(),key=lambda x:-x[1]):
                if w<0.3: break
                ra,rb=fnd(a_),fnd(b_)
                if ra!=rb and csz[ra]+csz[rb]<=CL: par[rb]=ra; csz[ra]+=csz[rb]
        cl=_kc.defaultdict(list)
        for u in range(len(_units)): cl[fnd(u)].append(u)
        groups=list(cl.values())
        # gather each cluster into the segment holding most of it
        for G in groups:
            if len({_useg[u] for u in G})>1:
                by=_kc.Counter()
                for u in G: by[_useg[u]]+=_usz[u]
                for s,_ in by.most_common():
                    if _kz_try([(u,s) for u in G]) or _kz_evict(G,s): break
        _kz_refine(groups)
        if KZV: print('kzpart: CL',CL,'cut %.1f'%_kz_cut())
def _kz_group_to(G,s):
    """move units G into segment s, evicting s's least attached other units to segments with room.
    Returns the move list (not applied) or None."""
    code=_kz_state()[0]; gs=set(G)
    mv=[(u,s) for u in G if _useg[u]!=s]
    if not mv: return None
    for u,_ in mv: code[_useg[u]]-=_usz[u]
    code[s]+=sum(_usz[u] for u,_ in mv)
    if code[s]>_kl(s):
        ev=sorted((_kz_att(v,s)/max(_usz[v],1),v) for v in range(len(_units)) if _useg[v]==s and v not in gs)
        for _,v in ev:
            if code[s]<=_kl(s): break
            ts=[t for t in range(_NS) if t!=s and code[t]+_usz[v]<=_kl(t) and _pok(v,t)]
            if not ts: continue
            t=max(ts,key=lambda t:(_kz_att(v,t),-code[t]))
            mv.append((v,t)); code[s]-=_usz[v]; code[t]+=_usz[v]
        if code[s]>_kl(s): return None
    return mv
def _kz_fixfit(maxit=60):
    """shrink the shared (fixed low RAM) data until it fits: bring all code users of one shared chunk into
    one segment, choosing the chunk/segment with the most fixed bytes saved per unit of cut added"""
    for _it in range(maxit):
        fx=_kz_fixed()
        if _kz_fits(fx): return True
        fx0=sum(c.size for c in fx); c0=_kz_cut(); best=None
        for c in sorted(fx,key=lambda c:-c.size)[:40]:
            us=_dusers.get(id(c))
            if not us or id(c) in _dfix: continue
            for s in range(_NS):
                mv=_kz_group_to(sorted(us),s)
                if mv is None: continue
                old=[(u,_useg[u]) for u,_ in mv]
                for u,t in mv: _useg[u]=t
                code,priv,fx1=_kz_state()
                if all(x<=_kl(i_) for i_,x in enumerate(code)) and all(_pok(u,t) for u,t in mv) and fx1<fx0:
                    k=(fx0-fx1)/(max(0.0,_kz_cut()-c0)+0.5)
                    if best is None or k>best[0]: best=(k,mv,fx1)
                for u,t in old: _useg[u]=t
        if best is None: return False
        for u,t in best[1]: _useg[u]=t
        print('kzpart: fixfit moved',len(best[1]),'units, fixed data',best[2],'cut %.1f'%_kz_cut())
    return _kz_fits(_kz_fixed())
def _kz_opt():
    global _FXCAP
    _FXCAP=_FXCAP0
    _kz_cl()
    for _r in range(12):
        if _kz_fits(_kz_fixed()): break
        _FXCAP-=300
        _kz_refine([[u] for u in range(len(_units))])
        if KZV: print('kzpart: fixed data does not fit, cap',_FXCAP,'cut %.1f'%_kz_cut())
        if _kz_fixfit():
            # tidy the cut with the fixed data held below what now fits
            _FXCAP=_kz_state()[2]; _kz_refine([[u] for u in range(len(_units))]); _kz_fixfit()
    return (0 if _kz_fits(_kz_fixed()) and all(x<=_kl(i_) for i_,x in enumerate(_kz_state()[0])) else 1,round(_kz_cut(),2))
def _kz_legal_why():
    """'' if the layout in _useg is legal by kzpart's own accounting (as _kz_anneal's legal()), else what is over"""
    _b7room(_kz_state()[2]); w=[]
    if not _kz_fits(_kz_fixed()): w.append('fixed data %d does not pack'%_kz_state()[2])
    w+=['bank %d code %d > %d'%(4+i_,x,_kl(i_)) for i_,x in enumerate(_kz_state()[0]) if x>_kl(i_)]
    w+=['bank %d full %d > %d'%(4+i_,x,_flim(i_)) for i_,x in enumerate(_kz_full()) if x>_flim(i_)]
    return ', '.join(w)
def _kzrd(f):
    r={}
    for _ln in open(f):
        _q=_ln.split()
        if len(_q)==2 and _q[0] in _lab2u: r[_lab2u[_q[0]]]=int(_q[1])
    return r
# several starts (the search is local): the legalised greedy layout two ways, then the best result again
_FXCAP0=_FXCAP
def _kz_search():
    global _kzbest
    _kzbest=None
    if _KZASG and os.environ.get('KZSTARTS')=='0':
        _useg[:]=_kz_u0; _b7room(_kz_state()[2]); print('kzpart: KZASSIGN layout as given, cut %.2f'%_kz_cut(),'fixed data',_kz_state()[2]); return
    # (parity/layout) the seed and KZCANDS's layouts (tools/parity/kzsa.py's annealed candidates) as given first: the
    # best one that is legal by kzpart's own accounting (fixed data packed as link.py packs it) is the search's best so far
    for _cf,_cs in [('tools/kzseed.txt',_KZSEED)]+[(f,_kzrd(f)) for f in os.environ.get('KZCANDS','').split(',') if f]:
        if not _cs: continue
        _useg[:]=_kz_u0
        for _u,_s in _cs.items():
            if _pok(_u,_s): _useg[_u]=_s
        _ok=_kz_legal_why()
        print('kzpart: as given',_cf,'cut %.2f'%_kz_cut(),'legal' if not _ok else 'over: '+_ok)
        if not _ok and (_kzbest is None or _kz_cut()<_kzbest[0][1]): _kzbest=((0,round(_kz_cut(),2)),list(_useg))
    if _KZSEED:
        # (parity/layout) the last linked layout first (tools/kzseed.txt): legalised, tidied by the same moves
        _useg[:]=_kz_u0
        for _u,_s in _KZSEED.items():
            if _pok(_u,_s): _useg[_u]=_s
        _b7room(_kz_state()[2]); _kz_legalise(); _r=_kz_opt()
        print('kzpart: seed layout (tools/kzseed.txt,',len(_KZSEED),'units) result',_r,'fixed data',_kz_state()[2])
        if _kzbest is None or _r<_kzbest[0]: _kzbest=(_r,list(_useg))
    for _st in range(int(os.environ.get('KZSTARTS','12' if _KZSEED else '80'))):
        if _st<2: _useg[:]=_kz_u0; _kz_legalise(_st==1)
        else:
            # iterated local search: kick a few units of the best layout into other segments (seeded, so the
            # build stays reproducible), keeping only legal kicks
            _useg[:]=_kzbest[1]; _rk=random.Random(_st)
            for _k in range(_rk.randint(2,6)):
                _code=_kz_state()[0]; _u=_rk.randrange(len(_units))
                _ts=[t for t in range(_NS) if t!=_useg[_u] and _code[t]+_usz[_u]<=_kl(t) and _pok(_u,t)]
                if _ts: _useg[_u]=_rk.choice(_ts)
        _r=_kz_opt()
        if KZV or _st<2: print('kzpart: start',_st,'result',_r,'fixed data',_kz_state()[2])
        if _kzbest is None or _r<_kzbest[0]: _kzbest=(_r,list(_useg))
    _useg[:]=_kzbest[1]
    _kz_anneal()
def _kz_anneal():
    """(parity/layout) simulated annealing from the search's best layout (KZSA steps, default 60000; 0 = off; seeded:
    the build stays reproducible).  The moves above only take a step that is legal and gains at once, and the far
    thunks' bytes were met by searching again under a lower KZLIM, which threw good layouts away (KZRES7=-700,
    KZRES46=100 and KZFCODE=0 all ended in worse local optima: NOTES.md).  Here one unit changes bank, or two swap,
    judged by the cut plus KZSAL (0.02 calls/iter) for each byte over a limit: code over KZLIM, code + private data +
    far thunks over the bank's window (_kz_full's sum), fixed data over its room.  The best layout with nothing over
    is kept if its cut is below the search's."""
    IT=int(os.environ.get('KZSA','60000'))
    if IT<=0: return
    N=len(_units); rnd=random.Random(12345); LAM=float(os.environ.get('KZSAL','0.02'))
    du=[(c,sorted(_dusers.get(id(c),())),id(c) in _dfix) for c in data]
    kfr=[(ui,_lab2u[t],t,n) for ui,ts in _KFR.items() for t,n in ts.items()]
    fcap=(_FIXTOT-_B7RES) if _FIXTOT is not None else None
    def st():
        code=[0]*_NS
        for u in range(N):
            if _useg[u] is not None: code[_useg[u]]+=_usz[u]
        f=list(code); fx=0
        for c,us,dfx in du:
            if us and not dfx:
                s_=_useg[us[0]]
                if s_ is not None and all(_useg[u]==s_ for u in us):
                    pad=segpad(f[s_],c)
                    if not (_B7AUTO and s_==3) and f[s_]+pad+c.size<_sl(s_): f[s_]+=pad+c.size; continue
            fx+=c.size
        _b7room(fx)
        th=[{} for _ in range(_NS)]; ts=[set() for _ in range(_NS)]
        for ui,tu,t,n in kfr:
            s_=_useg[ui]
            if _useg[tu]!=s_: th[s_][t]=th[s_].get(t,0)+n; ts[s_].add(_useg[tu])
        ov=0
        for s_ in range(_NS):
            full=f[s_]+sum(3 if n==1 else 5 for n in th[s_].values())+8*len(ts[s_])
            ov+=max(0,code[s_]-_kl(s_))+max(0,full-_flim(s_))
        if fcap is not None: ov+=max(0,fx-fcap)
        elif fx>_FXCAP0: ov+=fx-_FXCAP0
        return ov
    def dcut(u,s_):
        d=0.0; cu=_useg[u]
        for v,w in _adj[u].items():
            if _useg[v]==cu: d+=w
            elif _useg[v]==s_: d-=w
        return d
    mov=[u for u in range(N) if _useg[u] is not None and (_usz[u]>0 or _adj.get(u) or _udata.get(u))]
    if not mov: return
    c0=_kz_cut(); c=c0; ov=st(); e=c+LAM*ov; best=None; T0=0.3; T1=0.02
    start=list(_useg)
    for it in range(IT):
        T=T0*(T1/T0)**(it/IT)
        u=rnd.choice(mov)
        ch=[s_ for s_ in range(_NS) if s_!=_useg[u] and _pok(u,s_)]
        if not ch: continue
        s_=rnd.choice(ch); old=[(u,_useg[u])]
        d=dcut(u,s_); _useg[u]=s_
        if rnd.random()<0.35:
            v=rnd.choice(mov)
            if v!=u and _useg[v]==s_ and _pok(v,old[0][1]):
                d+=dcut(v,old[0][1]); old.append((v,s_)); _useg[v]=old[0][1]
        if d>0 and ov==0 and rnd.random()>=math.exp(-d/T):
            for x,sx in old: _useg[x]=sx
            continue
        ov2=st(); e2=c+d+LAM*ov2
        if e2<=e or rnd.random()<math.exp((e-e2)/T):
            e=e2; c+=d; ov=ov2
            if ov==0 and (best is None or c<best[0]-1e-9): best=(c,list(_useg))
        else:
            for x,sx in old: _useg[x]=sx
    # the candidates by kzpart's own accounting (the fixed layout's holes and alignment included)
    def legal():
        _b7room(_kz_state()[2])
        return _kz_fits(_kz_fixed()) and all(x<=_kl(i_) for i_,x in enumerate(_kz_state()[0])) and all(x<=_flim(i_) for i_,x in enumerate(_kz_full()))
    _useg[:]=start; ok0=legal()
    if best is not None:
        _useg[:]=best[1]
        if legal() and (not ok0 or _kz_cut()<c0-0.01):
            print('kzpart: annealing %d steps: cut %.2f -> %.2f'%(IT,c0,_kz_cut()),'(the search\'s layout was over a limit)' if not ok0 else ''); return
    _useg[:]=start; _b7room(_kz_state()[2])
    print('kzpart: annealing %d steps: nothing better than cut %.2f'%(IT,c0))
# far thunks are not in the unit sizes: estimate them and search again with tighter limits if a segment would
# overflow its 16K window.  link_tail.py: a target with one (unconditional) far site in a segment costs 3 bytes more
# at the site (LD HL,t : CALL tail), with more sites a 5-byte G thunk; 8 bytes of shared tail per target segment
_KFR=_kc.defaultdict(_kc.Counter)
_FRE=re.compile(r'^\s*(?:@C\s+(\S+)|@J\s+(?:\w+\s+)?(\S+)|(?:CALL|JP)\s+(?:\w+,)?@F(\w+)@)\s*$')
for _ui,_u in enumerate(_units):
    for _p in _u:
        for _l in _p.lines:
            _m=_FRE.match(_l)
            if _m:
                _t=_m[1] or _m[2] or _m[3]
                if _lab2u.get(_t) is not None and _lab2u[_t]!=_ui: _KFR[_ui][_t]+=1
def _kz_full():
    code=[0]*_NS
    for ui,s in enumerate(_useg):
        if s is not None: code[s]+=_usz[ui]
    f=list(code)
    for c in data:
        k=id(c); us=_dusers.get(k)
        ss={_useg[u] for u in us} if us else set()
        if len(ss)==1 and k not in _dfix and None not in ss:
            s=next(iter(ss))
            if not (_B7AUTO and s==3) and f[s]+segpad(f[s],c)+c.size<_sl(s): f[s]+=segpad(f[s],c)+c.size
    th=[_kc.Counter() for _ in range(_NS)]
    for ui,ts in _KFR.items():
        s=_useg[ui]
        for t,n in ts.items():
            if _useg[_lab2u[t]]!=s: th[s][t]+=n
    return [f[s]+sum(3 if n==1 else 5 for n in th[s].values())+8*len({_useg[_lab2u[t]] for t in th[s]}) for s in range(_NS)]
if os.environ.get('KZJSON'):
    # the partition problem as data (scratch searches: docs/parity/layout.md): units, pins, edges, data chunks, far sites
    import json as _js
    _js.dump({'units':[{'n':_nm0(u),'sz':_usz[u],'pin':_PIN.get(u),'seg0':_kz_u0[u],'labs':[l[:-1] for p in _units[u] for l in p.lines if l.endswith(':')][:400]} for u in range(len(_units))],
        'edges':[(a_,b_,w) for (a_,b_),w in _W.items() if a_<b_],
        'data':[{'mp':c.mp,'addr':c.addr,'sz':c.size,'users':sorted(_dusers.get(id(c),())),'dfix':id(c) in _dfix,'al':bool(isal(c)),'paddr':getattr(c,'paddr',0)} for c in data],
        'kfr':[(ui,_lab2u[t],t,n) for ui,ts in _KFR.items() for t,n in ts.items()],
        'KZRES46':KZRES46,'KZRES7':KZRES7,'KZLIM':KZLIM,'SEGLIM':SEGLIM,'FIXTOT':_FIXTOT,'B7RES':_B7RES,'FXCAP':_FXCAP,'NS':_NS},open(os.environ['KZJSON'],'w'))
if os.environ.get('KZJSON') and os.environ.get('KZSTOP')=='json': print('kzpart: KZSTOP json'); sys.exit(0)
# KZASSIGN=file ("label bank" lines, bank 0-3 = 4-7): those units start in (and, with KZSTARTS=0, stay in) the named
# banks: a layout found outside (scratch search) judged and linked by the same rules
_KZASG={}
if os.environ.get('KZASSIGN'):
    for _ln in open(os.environ['KZASSIGN']):
        _q=_ln.split()
        if len(_q)==2 and _q[0] in _lab2u: _KZASG[_lab2u[_q[0]]]=int(_q[1])
    for _u,_s in _KZASG.items(): _kz_u0[_u]=_s
    print('kzpart: KZASSIGN',len(_KZASG),'units of',len(_units))
# (parity/layout) tools/kzseed.txt ("label bank" lines: link_tail.py writes build/out/kzseed.txt, every unit's first
# label and its bank, and relayout.sh copies it): the search's first start.  The search is local and its own two
# starts end far from the best layouts known (cut 10-15 against 8), so a good layout is carried from link to link and
# improved; units it does not name keep their seed bank.  KZSEED=0: without it.
_KZSEED={}
if os.path.exists(ROOT+'tools/kzseed.txt') and os.environ.get('KZSEED','1')!='0' and _KZ4:
    for _ln in open(ROOT+'tools/kzseed.txt'):
        _q=_ln.split()
        if len(_q)==2 and _q[0] in _lab2u: _KZSEED[_lab2u[_q[0]]]=int(_q[1])
for _try in range(6):
    _kz_search()
    _full=_kz_full(); _ov=max(x-_flim(s) for s,x in enumerate(_full))
    print('kzpart: segment estimate with thunks',_full)
    if _ov<=0: break
    _d=min(_ov+64,min(_kl(s) for s in range(_NS))-max(_usz)-16) if not _KZ4 else _ov+64     # never below the largest unit (the legaliser could not place it)
    if _d<=0: _kz_fail('segments overflow with their far thunks (largest unit %d)'%max(_usz))
    KZLIM-=_d; SEGLIM-=_d
    print('kzpart: a segment would overflow by',_ov,'- searching again with KZLIM',KZLIM)
else: _kz_fail('segments overflow with their far thunks')
if not _kz_fits(_kz_fixed()): _kz_fail('shared data (%d bytes) does not fit the fixed low-RAM areas'%_kz_state()[2])
_code,_priv,_fx=_kz_state()
if any(x>_kl(s) for s,x in enumerate(_code)): _kz_fail(f'segment code over KZLIM: {_code}')
if any(not _pok(u,_useg[u]) for u in range(len(_units))): _kz_fail('a pinned unit is in the wrong bank: '+str([( _nm0(u),_useg[u]) for u in range(len(_units)) if not _pok(u,_useg[u])][:6]))
if _KZ4: print('kzpart: KZ4 banks 4-7 code',_code,'limits',[_kl(s) for s in range(_NS)],'with data and thunks',_kz_full(),'limits',[_flim(s) for s in range(_NS)])
print('kzpart: cut after %.1f'%_kz_cut(),'fixed data',_fx,'seg code',_code,'priv',_priv)
UNIT_OF={id(p):ui for ui,u in enumerate(_units) for p in u}
segs=[[] for _ in range(_NS)]; fill=[0]*_NS
for ui,u in enumerate(_units):
    for p in u:
        p.seg=_useg[ui]; segs[p.seg].append(p); fill[p.seg]+=p.size
print('segs',fill)
def _nm(u): return next((l[:-1] for p in _units[u] for l in p.lines if l.endswith(':')),'?')
_ce=sorted(((w,a_,b_) for (a_,b_),w in _W.items() if a_<b_ and _useg[a_]!=_useg[b_]),reverse=True)[:int(os.environ.get('KZDBG','0'))]
for w,a_,b_ in _ce: print('  cut %.1f'%w,_nm(a_),_useg[a_],_usz[a_],_nm(b_),_useg[b_],_usz[b_])
if os.environ.get('KZPIECES'):
    # the pieces of one unit: size, first label, origin marker
    _u=_lab2u.get(os.environ['KZPIECES'])
    if _u is not None:
        for _p in _units[_u]:
            _o=next((l for l in _p.lines if l.startswith('; @')),'')
            print('  piece',_p.size,next((l[:-1] for l in _p.lines if l.endswith(':')),'?'),_o[:70])
if os.environ.get('KZUNIT'):
    for _l in os.environ['KZUNIT'].split(','):
        _u=_lab2u.get(_l)
        if _u is None: print('  unit?',_l); continue
        print('  unit',_l,_u,'seg',_useg[_u],'size',_usz[_u],'first',_nm(_u),'edges',sorted(((round(w,2),_nm(v),_useg[v]) for v,w in _adj[_u].items()),reverse=True)[:8])
if os.environ.get('KZB7RUNS') and _KZ4:
    # KZB7RUNS=file: every fall-through run (as tools/b7x.txt's: up to an unconditional transfer) with its bank, size,
    # whether b7x.txt may name it (no DS/ALIGN/rtx) and its labels: the list b7x.txt is chosen from (docs/parity/layout.md)
    _run=[]; _rr=[]
    for _p in pieces:
        _run.append(_p)
        if _kz_uncond(_p): _rr.append(_run); _run=[]
    if _run: _rr.append(_run)
    with open(os.environ['KZB7RUNS'],'w') as _f:
        for _r in _rr:
            _ss=sorted({_useg[_uof[id(_p)]] for _p in _r})
            _al=any(any(re.match(r'\s*(DS |ALIGN |; @rtx)',_l) for _l in _p.lines) for _p in _r)
            _f.write('%s %d %s %s %s\n'%(','.join(map(str,_ss)),sum(_p.size for _p in _r),'b7x' if any(getattr(_p,'b7x',False) for _p in _r) else 'aligned' if _al else 'free',
                ','.join(str(_uof[id(_p)]) for _p in _r[:1]),' '.join(_l[:-1] for _p in _r for _l in _p.lines if _l.endswith(':'))))
if os.environ.get('KZDATA'):
    for c in data:
        us=_dusers.get(id(c))
        if c.size>500 and us:
            print('  data',c.mp,hex(c.addr),c.size,'fix' if id(c) in _dfix else '',sorted((_useg[u],_nm(u),_usz[u]) for u in us))
if os.environ.get('KZSTOP'): print('kzpart: KZSTOP (layout experiments: the partition only)'); sys.exit(0)
