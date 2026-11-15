# kzpart.py: profile-weighted partition of code pieces into the paged segments (exec'd by link.py after the
# initial greedy placement). Edges come from tools/callw.txt (tools/zfar.py makes it from a profile).
# Moves pieces between segments to minimise the per-iteration count of cross-segment calls/jumps, keeping each
# segment's code + private data within KZLIM and the data shared between segments (which must sit in fixed
# low RAM) no larger than with the greedy placement.
import collections as _kc
_KLRE=re.compile(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ)_[0-9A-F]{4})\b')
KZLIM=int(os.environ.get('KZLIM','15200'))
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
# a cross-segment @J becomes CALL thunk + RET: that adds a frame, so it is only safe where the 6502 stack depth is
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
_popc={}
def _pops_below(t0,drops):
    """does code from item t0 (until RTS) pop below its own level? drops: count PLA:PLA return drops too"""
    k=(t0,drops)
    if k in _popc: return _popc[k]
    seen=set(); work=[(t0,0)]; bad=False
    while work and not bad:
        x,d=work.pop()
        if (x,d) in seen or x not in succ: continue
        seen.add((x,d))
        if len(seen)>20000: bad=True; break
        it=items[x]; nd=d
        if it.kind=='I':
            if it.op in _PUSH: nd=d+1
            elif it.op in _POP:
                if d<=0 and (drops or not (x in DROP1 or x in DROP2)): bad=True; break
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
_nbj=[0]
for ui,u in enumerate(_units):
    for p in u:
        cl_=None
        for l in p.lines:
            t=l.strip()
            if _LRE2.match(t[:-1]) and t.endswith(':'): cl_=t[:-1]
            if t.startswith('@J') or t.startswith('@C'):
                v=_l2u.get(t.split()[-1])
                if v is not None and v!=ui and not _far_ok(cl_,t.split()[-1],t.startswith('@C')): _bpar[_bf(v)]=_bf(ui); _nbj[0]+=1
                continue
            if not t or t.endswith(':') or t[0] in ';' or '@F' in t: continue
            if re.match(r'LD \(.*\),A$',t): continue
            addr_=('LOW' in t or 'HIGH' in t)
            for m in _IDR.findall(t.split(';')[0]):
                if addr_ and _item_of(m) is not None and _item_of(m).kind=='I': continue   # becomes F_ (any segment)
                v=_l2u.get(m)
                if v is not None and v!=ui: _bpar[_bf(v)]=_bf(ui)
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
        if _bf(u)!=_bf(us[0]): _bpar[_bf(u)]=_bf(us[0]); _nscc+=1
print('kzpart: loop binds',_nscc)
_bg=_kc.defaultdict(list)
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
for c in data:
    for l in c.lines:
        for m in _KLRE.findall(l):
            o=_dlab.get(m)
            if o is not None and o is not c: _dfix.add(id(o))
    for a_,n_,nm_ in rg:
        if a_>=LOWTOP and c.mp=='M' and any(l.endswith(':') and l.startswith('LM_') and a_<=int(l[3:7],16)<a_+n_ for l in c.lines): _dfix.add(id(c))
for m in RTREF:
    if m in _dlab: _dfix.add(id(_dlab[m]))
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
_adj=_kc.defaultdict(dict)
for (a_,b_),w_ in _W.items(): _adj[a_][b_]=w_
_NS=len(segs)
def _kz_fits(fx_list):
    """would these fixed data chunks fit the low-RAM areas (same placement as link.py)?"""
    fr=[[A_[0],A_[1]] for A_ in AREAS[:4]+AREAS[5:]]
    for c in sorted(fx_list,key=lambda c:(0 if getattr(c,'runv',False) else 1 if isal(c) else 2,-c.size)):
        if c.mp=='M' and c.addr==0x2C00: continue
        ok=False
        for f in fr:
            lo,hi=f
            st=lo+((c.paddr-lo)&255) if isal(c) else lo
            if st+c.size<=hi:
                fr.remove(f)
                if st>lo: fr.append([lo,st])
                if st+c.size<hi: fr.append([st+c.size,hi])
                fr.sort(key=lambda x:(x[1]-x[0])); ok=True; break
        if not ok: return False
    return True
def _kz_fixed():
    code=[0]*_NS
    for ui,s in enumerate(_useg): code[s]+=_usz[ui]
    f=list(code); out=[]
    for c in data:
        k=id(c); us=_dusers.get(k)
        ss={_useg[u] for u in us} if us else set()
        if len(ss)==1 and k not in _dfix:
            s=next(iter(ss))
            if f[s]+segpad(f[s],c)+c.size<SEGLIM: f[s]+=segpad(f[s],c)+c.size; continue
        out.append(c)
    return out
def _kz_state():
    code=[0]*_NS
    for ui,s in enumerate(_useg): code[s]+=_usz[ui]
    f=list(code); priv=[0]*_NS; fx=0
    for c in data:
        k=id(c); us=_dusers.get(k)
        ss={_useg[u] for u in us} if us else set()
        if len(ss)==1 and k not in _dfix:
            s=next(iter(ss))
            if f[s]+segpad(f[s],c)+c.size<SEGLIM: f[s]+=segpad(f[s],c)+c.size; priv[s]+=c.size; continue
        fx+=c.size
    return code,priv,fx
def _kz_cut():
    return sum(w for (a_,b_),w in _W.items() if a_<b_ and _useg[a_]!=_useg[b_])
_code,_priv,_fx0=_kz_state()
_FXCAP=int(os.environ.get('KZFIX','21800'))
print('kzpart: units',len(_units),'cut before %.1f'%_kz_cut(),'fixed data',_fx0)
KZLAM=float(os.environ.get('KZLAM','0.1'))   # calls/iter that one byte of fixed data over the cap is worth
def _kz_pen(fx): return KZLAM*max(0,fx-_FXCAP)
_kzst=[0]; _KZSTEPS=int(os.environ.get("KZSTEPS","100000"))
def _nm(u): return next((l[:-1] for p in _units[u] for l in p.lines if l.endswith(":")),"?")
def _kz_try(moves,gcut=None):
    """moves: list of (unit,newseg). Applies and returns the total gain (cut + fixed-data penalty) if positive."""
    old=[(u,_useg[u]) for u,_ in moves]
    fx0=_kz_state()[2]; c0=_kz_cut()
    for u,s in moves: _useg[u]=s
    code,priv,fx=_kz_state()
    g=c0-_kz_cut()+_kz_pen(fx0)-_kz_pen(fx)
    if gcut is not None and gcut>=1e5: g=1e6
    if g>0.05 and all(code[s]<=KZLIM for s in range(_NS)) and _kzst[0]<_KZSTEPS:
        _kzst[0]+=1
        if _kzst[0]==_KZSTEPS: print("kzpart: last move",[(_nm(u),s) for u,s in moves][:6])
        return g
    for u,s in old: _useg[u]=s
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
    need=code[s]+sum(_usz[u] for u in G)-KZLIM
    gs=set(G); ev=[]
    for v in range(len(_units)):
        if _useg[v]!=s or v in gs: continue
        att=sum(w for x,w in _adj[v].items() if _useg[x]==s)
        ev.append((att/max(_usz[v],1),v))
    ev.sort()
    t=min((x for x in range(_NS) if x!=s),key=lambda x:code[x])
    mv=[]; fr=0
    for _,v in ev:
        if fr>=need: break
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
    print('kzpart: CL',CL,'cut %.1f'%_kz_cut())
for _r in range(12):
    if _kz_fits(_kz_fixed()): break
    _FXCAP-=300
    _kz_refine([[u] for u in range(len(_units))])
    print('kzpart: fixed data does not fit, cap',_FXCAP,'cut %.1f'%_kz_cut())
_code,_priv,_fx=_kz_state()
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
if os.environ.get('KZDATA'):
    for c in data:
        us=_dusers.get(id(c))
        if c.size>500 and us:
            print('  data',c.mp,hex(c.addr),c.size,'fix' if id(c) in _dfix else '',sorted((_useg[u],_nm(u),_usz[u]) for u in us))
