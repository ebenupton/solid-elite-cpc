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
def _pops_below(t0):
    if t0 in _popc: return _popc[t0]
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
                if d<=0 and not (x in DROP1 or x in DROP2): bad=('pop',items[x].map,hex(items[x].addr),d); break
                nd=d-1
            elif it.op=='TXS': continue      # LD SP,...: frames above are discarded anyway
            elif it.op in('RTS','RTI'):
                if d!=0: bad=('rts',items[x].map,hex(items[x].addr),d)
                continue
        if it.kind=='I' and it.op=='JSR': work.append((x+1,nd)); continue
        for y in succ[x]: work.append((y,nd))
    _popc[t0]=bad; return bad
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
    """A cross-segment @C (and a tail call) works as before; a JMP/branch only where nothing is pushed."""
    ti=_item_of(t)
    if ti is None: return True
    if ti.idx in _SPE: return False
    if call: return True
    ci=_item_of(curlab) if curlab else None
    if ci is None: return False
    if ci.kind=='I' and ci.op=='JSR': return True
    return _dep.get(ci.idx,{0})<={0}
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
            for m in _IDR.findall(t.split(';')[0]):
                v=_l2u.get(m)
                if v is not None and v!=ui: _bpar[_bf(v)]=_bf(ui)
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
_usz=[sum(p.size for p in u) for u in _units]
_useg=[max({p.seg for p in u},key=lambda s:sum(q.size for q in u if q.seg==s)) for u in _units]
# data chunks: which units reference them; always-fixed ones
_dlab={}
for c in data:
    for l in c.lines:
        if l.endswith(':'): _dlab[l[:-1]]=c
_dusers=_kc.defaultdict(set); _dfix=set()
for ui,u in enumerate(_units):
    for p in u:
        for l in p.lines:
            for m in _KLRE.findall(l):
                c=_dlab.get(m)
                if c is not None: _dusers[id(c)].add(ui)
for c in data:
    for l in c.lines:
        for m in _KLRE.findall(l):
            o=_dlab.get(m)
            if o is not None and o is not c: _dfix.add(id(o))
    for a_,n_,nm_ in rg:
        if a_>=LOWTOP and c.mp=='M' and any(l.endswith(':') and l.startswith('LM_') and a_<=int(l[3:7],16)<a_+n_ for l in c.lines): _dfix.add(id(c))
_dby={id(c):c for c in data}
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
_FXCAP=int(os.environ.get('KZFIX','20000'))
print('kzpart: units',len(_units),'cut before %.1f'%_kz_cut(),'fixed data',_fx0)
KZLAM=float(os.environ.get('KZLAM','0.1'))   # calls/iter that one byte of fixed data over the cap is worth
def _kz_pen(fx): return KZLAM*max(0,fx-_FXCAP)
def _kz_try(moves,gcut):
    """moves: list of (unit,newseg); gcut: cut reduction. Applies and returns the total gain if positive."""
    old=[(u,_useg[u]) for u,_ in moves]
    fx0=_kz_state()[2]
    for u,s in moves: _useg[u]=s
    code,priv,fx=_kz_state()
    g=gcut+_kz_pen(fx0)-_kz_pen(fx)
    if g>0.05 and all(code[s]<=KZLIM for s in range(_NS)): return g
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
            for g2,hi in sorted(cands,reverse=True)[:12]:
                r=_kz_try([(u,s) for u in G]+[(v,cur) for v in groups[hi]],g2)
                if r: imp+=r; break
        if imp<0.05: break
# heavy-edge clusters, coarse to fine
for CL in (6000,3000,1500,0):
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
                if _kz_try([(u,s) for u in G],1e6): break
    _kz_refine(groups)
    print('kzpart: CL',CL,'cut %.1f'%_kz_cut())
_code,_priv,_fx=_kz_state()
print('kzpart: cut after %.1f'%_kz_cut(),'fixed data',_fx,'seg code',_code,'priv',_priv)
segs=[[] for _ in range(_NS)]; fill=[0]*_NS
for ui,u in enumerate(_units):
    for p in u:
        p.seg=_useg[ui]; segs[p.seg].append(p); fill[p.seg]+=p.size
print('segs',fill)
def _nm(u): return next((l[:-1] for p in _units[u] for l in p.lines if l.endswith(':')),'?')
_ce=sorted(((w,a_,b_) for (a_,b_),w in _W.items() if a_<b_ and _useg[a_]!=_useg[b_]),reverse=True)[:int(os.environ.get('KZDBG','0'))]
for w,a_,b_ in _ce: print('  cut %.1f'%w,_nm(a_),_useg[a_],_usz[a_],_nm(b_),_useg[b_],_usz[b_])
