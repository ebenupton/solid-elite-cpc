#!/usr/bin/env python3
"""Phase-1 driver: generate, place, write one sjasmplus file, assemble."""
import sys,subprocess,re,os
sys.argv=['x6z']
from x6z import *
import x6z
import glob
RTX=[]
exec(open(ROOT+'tools/ovr.py').read())
for f_ in sorted(glob.glob(ROOT+'tools/ovr.d/*.py')): exec(open(f_).read())
print('liveness',liveness())
stack_audit()
_u={x for x,d,e in stack_pops}
for x in sorted(_u):
    if items[x].op=='PLA' and items[x+1].op=='PLA' and x+1 in _u and x not in DROP2:
        DROP1.add(x); DROP2.add(x+1)
print('drops',len(DROP1))
NOTAIL.update(e for x,d,e in stack_pops)
rg=json.load(open(SNAPDIR+'regions.json'))
for a,n,nm in rg:
    if a>=LOWTOP:
        mp='M'; refs[mp].add(a); refs[mp].add(a+n)
RUNO={f'O{m}_{a:04X}' for m,a in RUNSLOT}
ORDER=['M','B4','B7c','B7','B5','B5d','A','B6','HZ']
for rnd in range(2):
    joinset.clear(); deflab.clear()
    allc={};emit={}
    for mp in ORDER: allc[mp],emit[mp]=emit_map(mp)
# leftover refs: emit trailing/unlinked gap data
extra=[]
for mp in ORDER:
    miss=sorted(x for x in refs[mp] if x not in emit[mp] and x not in cover[mp])
    runs=[]
    for x in miss:
        if runs and x-runs[-1][1]<=256: runs[-1][1]=x
        else: runs.append([x,x])
    for a,b in runs:
        # extend to the next covered byte, at most +256
        e=b+1
        while e<b+256 and e not in cover[mp] and e not in emit[mp] and e<=MAPRANGES[mp][-1][1]: e+=1
        g=Gen(mp); emit_gap(g,mp,a,e)
        c=Chunk('data',mp,a); c.lines=g.o; allc[mp].append(c); print('extra gap',mp,hex(a),hex(e))
def lsize(l):
    l=l.strip()
    if l.startswith('@J'): return 3
    if l.startswith('@C'): return 3
    if l.startswith('DS '): return 255
    if not l or l.endswith(':') or ' EQU ' in l or l.startswith(';'): return 0
    if l.startswith('DB '): return l.count(',')+1
    if l.startswith('DW '): return 2
    op=l.split()[0]
    if op in('RET','EI','DI','CCF','SCF','EX','PUSH','POP','RLA','RRA','CPL','EXX'): return 1
    if op in('INC','DEC'): return 1
    if op=='CALL' or op=='JP': return 3
    if op in('SLA','SRL','RL','RR','BIT','RES','SET'): return 2
    if op=='LD':
        a=l[3:].replace(' ','')
        if re.match(r'^[ABCDEHL],[ABCDEHL]$',a) or a in('A,(HL)','(HL),A') or re.match(r'^[ABCDEHL],\(HL\)$',a) or re.match(r'^\(HL\),[ABCDEHL]$',a): return 1
        if a.startswith('(HL),'): return 2
        if a.startswith('SP,('): return 4
        if a.startswith('(z') and 'SP' in a: return 4
        if re.match(r'^[ABCDEHL],',a) and not a.startswith('A,(') : return 2
        return 3
    if op=='ADD' and 'HL' in l: return 1
    if l.endswith('(HL)') or re.match(r'^(ADD|ADC|SUB|SBC|AND|OR|XOR|CP) (A,)?[ABCDEHL]$',l): return 1
    return 2
def csize(c):
    cur=c.addr
    for l in c.lines:
        m_=re.match(r'\s*DS \((\d+)-\$\)&255',l)
        if m_: cur+=(int(m_[1])-cur)&255
        else: cur+=lsize(l)
    return cur-c.addr
for mp in ORDER:
    for c in allc[mp]: c.size=csize(c)
code=[c for mp in ORDER for c in allc[mp] if c.kind=='code']
data=[c for mp in ORDER for c in allc[mp] if c.kind=='data']
print('code bytes',sum(c.size for c in code),'data bytes',sum(c.size for c in data),'chunks',len(code),len(data))
big=sorted(data,key=lambda c:-c.size)[:14]
print([(c.mp,hex(c.addr),c.size) for c in big])
# ---- segments: real 6128 map. seg 0 = D (bank 7 at &C000, draw mode C1/C3); 1,2,3 = W (banks 4,5,6 at &4000, C4-C6);
# seg 4.. = overflow (emulated expansion only: reported as bytes over budget). None = fixed (banks 0 and 2).
import json as _j
_PR=_j.load(open(SHARED+'solid-elite-bbc-master/6-harness/work/profile.json'))['scenarios']
def _km(d):
    o={}
    for k,v in d['pcs'].items():
        if ':' not in k: continue
        m_,a_=k.split(':'); o[(m_,int(a_,16))]=o.get((m_,int(a_,16)),0)+v
    return o
HOTF=_km(_PR['flight']); HOTO=_km(_PR['other'])
SEGCAP={0:16200,1:16200,2:16200,3:16200,6:16200,7:16200,8:16200,9:16200}
def split2(c):
    out=[];cur=[];sz=0;L=c.lines
    for n,l in enumerate(L):
        cur.append(l); sz+=lsize(l); t=l.strip()
        safe=(t=='RET' or t.startswith('@J  ') or (t.startswith('JP ') and ',' not in t)) and n+1<len(L) and L[n+1].endswith(':')
        if safe:
            d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d); cur=[];sz=0
    if cur:
        d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d)
    return out
pieces=[p for c in code for p in split2(c)]
# plain branches between pieces cannot cross a bank: keep such pieces together
_BR=re.compile(r'^\s*(?:JR|JP|CALL|DJNZ)\s+(?:(?:NZ|Z|NC|C|PO|PE|P|M),)?([A-Za-z_]\w*)\s*(?:;.*)?$')
_own={}
for i_,p in enumerate(pieces):
    for l in p.lines:
        m=re.match(r'^([A-Za-z_]\w*):',l)
        if m: _own[m[1]]=i_
_par=list(range(len(pieces)))
def _f(x):
    while _par[x]!=x: _par[x]=_par[_par[x]]; x=_par[x]
    return x
for i_,p in enumerate(pieces):
    for l in p.lines:
        m=_BR.match(l)
        if m and m[1] in _own and _own[m[1]]!=i_: _par[_f(i_)]=_f(_own[m[1]])
# a piece that pops what its caller pushed must not be reached through a far frame
_it={}
for it in P.items: _it[(it.map,it.addr)]=it
_lb=re.compile(r'^L(M|B4|B7c|B7|B5d|B5|A|B6|HZ)_([0-9A-F]{4}):')
_tg={it.tgt for it in P.items if getattr(it,'tgt',None) is not None}
def _borrow(p):
    d=0
    for l in p.lines:
        m=_lb.match(l)
        if not m: continue
        it=_it.get((m[1],int(m[2],16)))
        if it is None or not it.op: continue
        o=str(it.op).upper()[:3]
        if o in('PHA','PHX','PHY','PHP'): d+=1
        elif o in('PLA','PLX','PLY','PLP'):
            d-=1
            if d<0: return True
        elif o in('RTS','RTI','JMP','BRA'): d=0
    return False
_bw={i_ for i_,p in enumerate(pieces) if _borrow(p)}
print('borrowers',len(_bw))
_jl=[]
for i_,p in enumerate(pieces):
    for l in p.lines:
        t_=l.strip()
        if t_.startswith('@J'):
            for m in re.findall(r'[A-Za-z_]\w*',t_[2:]):
                if m in _own and _own[m]!=i_: _jl.append((i_,_own[m]))
def _lend(i_,p):
    d=0; rs=False
    for l in p.lines:
        m=_lb.match(l)
        if m:
            if rs: d=0; rs=False
            it=_it.get((m[1],int(m[2],16)))
            if it is None or not it.op: continue
            o=str(it.op).upper()[:3]
            if o in('PHA','PHX','PHY','PHP'): d+=1
            elif o in('PLA','PLX','PLY','PLP'): d-=1
            elif o in('RTS','RTI','JMP','BRA'): rs=True
        t_=l.strip()
        if t_.startswith('@J') and d>0:
            for m2 in re.findall(r'[A-Za-z_]\w*',t_[2:]):
                if m2 in _own and _own[m2]!=i_: _par[_f(i_)]=_f(_own[m2])
for i_,p in enumerate(pieces): _lend(i_,p)
_ch=True
while _ch:
    _ch=False
    _bg={_f(x) for x in _bw}
    for a_,b_ in _jl:
        if _f(b_) in _bg and _f(a_)!=_f(b_):
            _par[_f(a_)]=_f(b_); _ch=True
            _bg={_f(x) for x in _bw}
_g={}
for i_,p in enumerate(pieces): _g.setdefault(_f(i_),[]).append(p)
_m=[]
for r_,ps in sorted(_g.items()):
    d=ps[0]
    for q in ps[1:]: d.lines=d.lines+q.lines; d.size+=q.size
    _m.append(d)
print('pieces',len(pieces),'->',len(_m),'largest',sorted((x.size for x in _m),reverse=True)[:6])
pieces=_m
_LB=re.compile(r'L(?:M|B4|B7c|B7|B5d|B5|A|B6)_([0-9A-F]{4}):')
_SCR=re.compile(r'\bzxl\b|\bzrl\b|\bzrh\b|\bzrun\b|HIGH zrl|zspan')
IRQL={'LM_2618','LM_2A24'}
for p in pieces:
    p.t=0; p.o=0; p.irq=False
    for l in p.lines:
        m=_LB.match(l)
        if m:
            k_=({'B5d':'B5','B7c':'B7'}.get(p.mp,p.mp),int(m[1],16))
            p.t+=HOTF.get(k_,0); p.o+=HOTO.get(k_,0)
            if l[:-1] in IRQL: p.irq=True
    p.scr=any(_SCR.search(l) for l in p.lines)
if RTX:
    for disc_ in (False,True):
        p_=Chunk('code','M',1 if disc_ else 0); p_.lines=[]
        for blk in RTX:
            if ('zdos:' in blk)!=disc_: continue
            for ln in blk.split('\n'):
                if not ln.strip() or ln.strip().startswith(';'): continue
                ln=ln.split(';')[0].rstrip()
                t_=ln.strip()
                p_.lines.append(t_ if (t_.endswith(':') or t_[0]=='@' or ': DB' in t_ or ': DS' in t_) else '  '+t_)
        p_.size=sum(lsize(l) for l in p_.lines)+900; p_.t=0; p_.o=1 if disc_ else 0; p_.scr=False; p_.irq=False; pieces.append(p_)
# everything that reads the maths tables sits with them in window 1
COMMON={('M',0x7000):0x7800,('B4',0x908A):0x7C8A,('B4',0x8A96):0x7696}
_tl=set()
for c in data:
    if (c.mp,c.addr) in COMMON:
        for l in c.lines:
            m=re.match(r'^(\w+):',l)
            if m: _tl.add(m[1])
for p in pieces:
    p.tab=any(m in _tl for l in p.lines for m in re.findall(r'\b(L[A-Za-z0-9]+_[0-9A-F]{4})\b',l) if not l.endswith(':'))
_t2=set()
for c in data:
    if (c.mp,c.addr)==('B7c',0x9861):
        for l in c.lines:
            m=re.match(r'^(\w+):',l)
            if m: _t2.add(m[1])
for p in pieces:
    p.tab2=any(m in _t2 for l in p.lines for m in re.findall(r'\b(L[A-Za-z0-9]+_[0-9A-F]{4})\b',l) if not l.endswith(':'))
print('B7c table users',[(hex(p.addr),p.size,p.t,p.o) for p in pieces if p.tab2][:12])
print('table users',sum(p.size for p in pieces if p.tab),{m:sum(p.size for p in pieces if p.tab and p.mp==m) for m in {p.mp for p in pieces}})
fill={}
segs={}
def put(p,k):
    segs.setdefault(k,[]).append(p); fill[k]=fill.get(k,0)+p.size; p.seg=k
FIXEDCODE=[]
NOROOM0=[]
fixcap=int(os.environ.get('FIXCODE','0'))
fc=0
for p in pieces:
    if p.irq and not p.scr: FIXEDCODE.append(p); p.seg=None; fc+=p.size
# what the 25,000-iteration agent session really ran on the BBC, by mode
_cv=[open(SHARED+f'build/cov_{n}.bin','rb').read() for n in('a2','a3')]
_ck={'M':[0],'A':[2],'B4':[7],'B5':[8],'B5d':[8,2],'B6':[9],'B7':[10],'B7c':[10],'HZ':[1]}
def _cov(mp,a,mode):
    return any(c[(k*2+mode)*65536+a] for c in _cv for k in _ck.get(mp,[]))
for p in pieces:
    cf=cd=0
    for l in p.lines:
        m=_LB.match(l)
        if m:
            a_=int(m[1],16); cf+=_cov(p.mp,a_,1); cd+=_cov(p.mp,a_,0)
    if cf: p.t=max(p.t,1)
    if cd: p.o=max(p.o,1)
_T={}
for p in pieces:
    if p.mp in('A','B5','B5d') or p.irq: continue
    k='B' if p.t and p.o else 'F' if p.t else 'D' if p.o else 'U'
    _T.setdefault(k,[0,0,0]); _T[k][0]+=p.size; _T[k][1]+=p.t; _T[k][2]+=p.o
print('TIERS',_T)
_sm=collections.Counter() if 'collections' in globals() else None
import collections as _c
_sm=_c.Counter()
for p in pieces:
    if p.mp in('A','B5','B5d') or p.irq: continue
    if any(re.match(r'^O\w+ EQU',l.strip()) for l in p.lines):
        k='B' if p.t and p.o else 'F' if p.t else 'D' if p.o else 'U'
        _sm[k]+=p.size; _sm[k+'n']+=1
print('SMC pieces',dict(_sm))
_b=sorted([p for p in pieces if p.t and p.o and p.mp not in('A','B5','B5d')],key=lambda q:q.o/max(q.size,1))
print('both, by other-heat: bytes with o<1000',sum(p.size for p in _b if p.o<1000),'o<100000',sum(p.size for p in _b if p.o<100000),'t<1000',sum(p.size for p in _b if p.t<1000),'t<100000',sum(p.size for p in _b if p.t<100000))
# raster group: bank 7, draw mode.  Everything else reaches the screen through zsr/zsw.
for p in pieces:
    if p.mp in('A','B5','B5d') and not p.irq: put(p,0)
    elif p.scr and not p.irq: W(f'logic piece touches screen natively: {p.mp} {hex(p.addr)}')
for p in pieces:
    if p.addr==0 and p.mp=='M' and not p.irq: put(p,2)
rest=[p for p in pieces if p.mp not in('A','B5','B5d') and not p.irq and not (p.addr==0 and p.mp=='M')]
CODECAP={0:int(os.environ.get("S0CAP","15000")),1:int(os.environ.get('W1CAP','12500')),2:int(os.environ.get('B6CAP','11800')),9:int(os.environ.get('DUPCAP','8500')),3:13400,6:14700,7:14000,8:14700}
for p in rest:
    if p.tab and p.mp not in('A','B5','B5d'): put(p,1)
for p in rest:
    if p.tab2 and not p.tab: put(p,2)
rest=[p for p in rest if not p.tab and not p.tab2]
def tryput(p,pref):
    for k in pref:
        lim=CODECAP[k]-(fill.get(9,0) if k in(3,6) else 0)
        if fill.get(k,0)+p.size<=lim:
            put(p,k); return True
    print('NO ROOM code',p.mp,hex(p.addr),p.size); NOROOM0.append(p); put(p,8); return False
heat=lambda q:-q.t/max(q.size,1)
# self-modified code must never be reloaded from disc
for p in rest:
    p.smc=any(re.match(r'^O\w+ EQU',l.strip()) for l in p.lines)
print('resident SMC bytes',sum(p.size for p in rest if p.smc))
for p in sorted([p for p in rest if p.smc],key=heat):
    tryput(p,(2,1,0) if p.mp=='B6' else (1,2,0))
rest=[p for p in rest if not p.smc]
try: PART=json.load(open(ROOT+'tools/part.json'))
except Exception: PART={}
_first=lambda p:next((l[:-1] for l in p.lines if l.endswith(':')),'')
for p in sorted([p for p in rest if p.t],key=heat):
    both=bool(p.o)
    res=(2,1,0) if p.mp=='B6' else (1,2,0)
    if PART and _first(p) in PART:
        tryput(p,(PART[_first(p)],3,6,7,8)); continue
    tryput(p,res+((9,3,7,8) if both else (3,7,8)))
for p in sorted([p for p in rest if p.o and not p.t],key=lambda q:-q.o/max(q.size,1)):
    tryput(p,((PART[_first(p)],6,8,7,3) if _first(p) in PART else (6,8,7,3)))
for p in [p for p in rest if not p.o and not p.t]:
    tryput(p,((PART[_first(p)],8,7,6,3) if _first(p) in PART else (8,7,6,3)))
_pj=[]
for p in pieces:
    ks=[]
    for l in p.lines:
        m=_LB.match(l)
        if m:
            for k_ in _ck.get(p.mp,[]): ks.append([k_,int(m[1],16)])
    _pj.append({'seg':getattr(p,'seg',None) if not p.irq else -1,'size':p.size,'mp':p.mp,'addr':p.addr,'t':p.t,'o':p.o,'ks':ks,'first':next((l[:-1] for l in p.lines if l.endswith(':')),'')})
json.dump(_pj,open(ROOT+'build/pieces.json','w'))
print('flight ticks by seg',{k:round(100*sum(x.t for x in segs[k])/max(1,sum(y.t for y in pieces)),1) for k in sorted(segs)})
print('segs',{k:fill[k] for k in sorted(fill)},'fixed code',fc)
LRE=re.compile(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ)_[0-9A-F]{4})\b')
owner_of={}
for p in pieces:
    for l in p.lines:
        if l.endswith(':'): owner_of[l[:-1]]=p
        elif ': DB' in l or ': DS' in l: owner_of[l.split(':')[0]]=p
        elif ' EQU ' in l: owner_of[l.split()[0]]=p
for c in data:
    for l in c.lines:
        if l.endswith(':'): owner_of[l[:-1]]=c
for c in data: c.users=set()
for p in pieces:
    for l in p.lines:
        for m in LRE.findall(l):
            o=owner_of.get(m)
            if m=='OM_3EBC' or m in RUNO: continue
            if o is None: W(f'undefined {m}'); continue
            if o.kind=='data': o.users.add(-1 if p.seg is None else p.seg)
            elif m[0]=='O' and o.seg!=p.seg and o.seg is not None: W(f'SMC cross seg {m} written from seg {p.seg} target seg {o.seg}')
for c in data:
    for l in c.lines:
        for m in LRE.findall(l):
            o=owner_of.get(m)
            if o is not None and o.kind=='data' and o is not c: o.users.add(-1)
fixed=[];segdata={k:[] for k in list(segs)+[1,2,3]}
for c in data:
    for a,n,nm in rg:
        if a>=LOWTOP and c.mp=='M' and any(l.endswith(':') and l.startswith('LM_') and a<=int(l[3:7],16)<a+n for l in c.lines): c.users.add(-1)
# read-only tables seen only by window code: the same bytes at the same address in every window
WLIM={0:16330,1:13960,2:16330,3:16330-fill.get(9,0),6:16330-fill.get(9,0),7:16330,8:16330,9:12000}
WSEGS=[k for k in sorted(segs) if k not in(0,9)]
commonc=[]
IMAGES=(3,6,7,8,9)
# mutable data must not live in a disc-backed image: a swap would lose it
_WR=('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR','STZ','TSB','TRB')
_AL={'B5d':'B5','B7c':'B7'}
_wr={}
for it in P.items:
    if it.op and str(it.op).upper()[:3] in _WR and isinstance(it.val,int):
        _wr.setdefault(_AL.get(it.map,it.map),set()).add(it.val)
def mutable(c):
    m=_AL.get(c.mp,c.mp)
    return any(c.addr<=v<c.addr+c.size for k_ in (m,'M') for v in _wr.get(k_,()))
for c in data:
    c_u=list(c.users)
    if (c.mp,c.addr) in COMMON:
        if 0 in c.users: sys.exit(f'FATAL: common table used by draw code {c.mp} {hex(c.addr)}')
        c.caddr=COMMON[(c.mp,c.addr)]; commonc.append(c); c.seg=None; print('common',c.mp,hex(c.addr),sorted(c.users)); continue
    if len(c.users)==1 and -1 not in c.users and c_u[0] in fill and fill[c_u[0]]+c.size<WLIM[c_u[0]] and not (c_u[0] in IMAGES and mutable(c)):
        s_=list(c.users)[0]; segdata[s_].append(c); c.seg=s_; fill[s_]+=c.size
    else: fixed.append(c); c.seg=None
print('fixed data',sum(c.size for c in fixed),'segs',fill)
for c in sorted(fixed,key=lambda c:-c.size):
    print('  F',c.mp,hex(c.addr),c.size,sorted(c.users),'RW' if mutable(c) else 'RO')
for c in sorted(fixed,key=lambda c:-c.size)[:16]: print('  ',c.mp,hex(c.addr),c.size,sorted(c.users))
print('nouser',sum(c.size for c in fixed if not c.users))

AREAS=[[0x8000,0xBF80,[]],[0x2F40,0x3800,[]],[0x0200,0x0400,[]],[0x0D00,0x0E00,[]],[0x2C00,0x2F40,[]],[0x3F44,0x4000,[]],[0x2B40,0x2C00,[]],[0x3C00,0x3D00,[]],[0x1E00,0x1F10,[]],[0x3E00,0x3EFE,[]]]
for A_ in AREAS: A_.append(A_[0])
for e_ in ALIGNCHK:
    for m_ in LRE.findall(e_):
        o_=owner_of.get(m_)
        if o_ is not None and o_.kind=='data': o_.force=True
for c in data:
    c.paddr=c.addr
    if c.mp=='B5' and (c.addr&255)==0xBF and 0xA000<=c.addr<0xB800:
        c.paddr=0x42*(((c.addr>>8)-0xA0)%3); c.runv=True
def isal(c):
    if c.addr in(0xBA38,0x8F40,0xBF40) and not getattr(c,'force',False): return False
    return getattr(c,'force',False) or c.size>=200 or (c.addr&255)==0 or (c.mp in('B5','B5d','A') and c.size>=8)
free=[[A_[0],A_[1],A_] for A_ in AREAS[:4]+AREAS[5:]]
def place(c):
    for f in free:
        lo,hi,A_=f
        st=lo+((c.paddr-lo)&255) if isal(c) else lo
        if st+c.size<=hi:
            A_[2].append((st,c))
            free.remove(f)
            if st>lo: free.append([lo,st,A_])
            if st+c.size<hi: free.append([st+c.size,hi,A_])
            free.sort(key=lambda x:(x[1]-x[0]))
            return True
    return False
def place_top(c):
    best=None
    for f in free:
        lo,hi,A_=f
        st=hi-c.size; st-=(st-c.paddr)&255
        if st>=lo and (best is None or st>best[0]): best=(st,f)
    if best is None: return False
    st,f=best; lo,hi,A_=f
    A_[2].append((st,c)); free.remove(f)
    if st>lo: free.append([lo,st,A_])
    if st+c.size<hi: free.append([st+c.size,hi,A_])
    free.sort(key=lambda x:(x[1]-x[0]))
    return True
NOROOM=[]
fixed.sort(key=lambda c:(0 if getattr(c,'runv',False) else 1 if isal(c) else 2,-c.size))
for c in fixed:
    if c.mp=='M' and c.addr==0x2C00:
        AREAS[4][2].append((0x2C00,c)); continue
    ok_=place(c)
    if not ok_: print('NO ROOM',c.mp,hex(c.addr),c.size,sorted(c.users)); NOROOM.append(c)
for A_ in AREAS: A_[2].sort(key=lambda x:x[0])
print('free',sum(f[1]-f[0] for f in free),sorted([(f[1]-f[0],hex(f[0])) for f in free])[-8:])
far=set()
LOCALSEG=(0,1,2,3,6,7,8,9)
LOCALTH={}
def far_of(t,src):
    o=owner_of.get(t)
    if o is None: W(f'undefined target {t}'); return t
    if o.seg is None or o.seg==src: return t
    if src in LOCALSEG:
        LOCALTH.setdefault(src,set()).add(t); return f'T{src}_{t}'
    far.add(t); return 'F_'+t
cnt=[0]
SEGCFG={0:0xC0,1:0xC4,2:0xC5,3:0xE0,6:0xE1,7:0xE2,8:0xE3,9:0xE4}
curl=[None]
def conv(lines,src):
    out=[]
    skip=[False]
    for li,l in enumerate(lines):
        if skip[0]: skip[0]=False; continue
        if l.endswith(':') and l[0]=='L': curl[0]=l[:-1]
        if l.startswith('@J'):
            p=l.split()
            t=p[-1]; cond=p[1] if len(p)==3 else None
            f=far_of(t,src)
            if f==t:
                j='JP'
                if (cond in('Z','NZ','C','NC',None)) and PREV and curl[0] in PREV and t in PREV and owner_of[t].seg==src and -100<PREV[t]-PREV[curl[0]]<100: j='JR'
                out.append(f'  {j} {cond},{t}' if cond else f'  {j} {t}')
            else:
                if cond:
                    inv={'Z':'NZ','NZ':'Z','C':'NC','NC':'C','M':'P','P':'M','PO':'PE','PE':'PO'}[cond]
                    cnt[0]+=1; k=f'zs_{cnt[0]}'
                    out+= [f'  JP {inv},{k}',f'  CALL {f}','  RET',f'{k}:']
                else: out+=[f'  CALL {f}','  RET']
        elif l.startswith('@C'):
            t=l.split()[1]; out.append(f'  CALL {far_of(t,src)}')
        elif not ' EQU ' in l and (re.match(r'\s*LD \(.*\),A$',l) or re.search(r'\bO[A-Za-z0-9]+_[0-9A-F]{4}',l)) and any((owner_of.get(m) is not None and owner_of[m].seg!=src and owner_of[m].seg is not None and owner_of[m].kind=='code') for m in LRE.findall(l)):
            m_=[m for m in LRE.findall(l) if owner_of.get(m) is not None and owner_of[m].kind=='code'][0]; sb=SEGCFG[owner_of[m_].seg]
            mm=re.match(r'\s*LD \((.*)\),A$',l)
            if mm:
                out+=['  PUSH AF',f'  LD A,{sb}','  LD (zfws),A','  POP AF',f'  LD HL,{mm[1]}','  CALL zfw']
            else:
                m2=re.match(r'\s*LD HL,(.*)$',l)
                n2=lines[li+1].strip() if li+1<len(lines) else ''
                m3=re.match(r'LD \(HL\),([CE])$',n2)
                if m2 and m3:
                    out+=['  PUSH AF',f'  LD A,{sb}','  LD (zfws),A',f'  LD A,{m3[1]}',f'  LD HL,{m2[1]}','  CALL zfw','  POP AF']; skip[0]=True
                else:
                    W('XSEG form: '+l.strip()[:40]+' / '+n2); out.append(l)
        else:
            if '@F' in l:
                l=re.sub(r'@F(\w+)@',lambda m:far_of(m[1],-99),l)
            if 'LOW' in l or 'HIGH' in l or l.lstrip().startswith('DW') or l.lstrip().startswith('DB'):
                def rp(m):
                    t=m[1]; o=owner_of.get(t)
                    if o is not None and o.kind=='code' and t[0]=='L' and o.seg is not None and src!=o.seg:
                        far.add(t); return 'F_'+t
                    return t
                l=re.sub(LRE,rp,l)
            out.append(l)
    return out

if (NOROOM or NOROOM0) and not os.environ.get('ALLOW_NOROOM'): sys.exit('FATAL: fixed data does not fit')
PREV={}
exec(open(ROOT+'tools/link_tail.py').read())
print('pass1 ok')
PREV=dict(sym)
far=set(); cnt[0]=0
exec(open(ROOT+'tools/link_tail.py').read())
