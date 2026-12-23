OUT=ROOT+'build/out/'
_jn[0]=0      # zj<n> site labels of near @J (link.py conv): numbered afresh every pass
segbits=lambda k:0xC0|(k<<3)
# _cfgA(k): A = segment k's configuration with the X in force (512K: (zxs) | page bits; stock: C4-C6 for banks 4-6,
# (zxs) = C1/C3 for bank 7).  Flags changed.
def _cfgA(k):
    if not STOCKL: return ['  LD A,(zxs)',f'  OR {segbits(k)}']
    return ['  LD A,(zxs)'] if k==3 else [f'  LD A,{0xC4+k}']
assert len(segs)<=8, 'more than 8 code segments: segbits(8) wraps onto segment 0'
os.makedirs(OUT,exist_ok=True)
for f in os.listdir(OUT): os.remove(OUT+f)
body=[]
loadmap=[]
class _AU:
    """(data role) a code unit that starts with an alignment (its first line DS (-$)&255,0 or ALIGN 64,0: 22_raster3's
    table block, 50_b4's dzm24t (ALIGN 256: link.py sizes it as 2, not as a DS's 255)): placed by _dorder like aligned data, where its pad is least (the pad filled as theirs)"""
    def __init__(s,size,pieces,amask): s.size=size; s.pieces=pieces; s.paddr=0; s.amask=amask
def _dorder(cs,us=(),au=()):
    """segment data first, from &C000 (page aligned): each page-offset aligned chunk where its pad is smallest, the pad
    filled with unaligned chunks (largest first that fit), then with whole code units (us: (size estimate, pieces),
    largest first that fit), the remaining unaligned chunks after.  Sizes are csize's (exact for data); the DS before
    each aligned chunk still makes the alignment whatever they are.  Returns (order, units placed)."""
    al=[c for c in cs if isal(c)]+list(au); un=sorted([c for c in cs if not isal(c)],key=lambda c:-c.size)
    uf=sorted(us,key=lambda u:-u[0]); used=[]
    out=[]; pos=0
    while al:
        c=min(al,key=lambda c:((c.paddr-pos)&getattr(c,'amask',255),-c.size)); al.remove(c)
        gap=(c.paddr-pos)&getattr(c,'amask',255)
        for u in list(un):
            if u.size<=gap: out.append(u); un.remove(u); gap-=u.size; pos+=u.size
        for u in list(uf):
            if u[0]<=gap: out.append(u[1]); uf.remove(u); used.append(id(u[1])); gap-=u[0]; pos+=u[0]
        pos+=gap; out.append(c); pos+=c.size
    return out+un,used
def _units_of(sg):
    """whole partition units of a segment's pieces, in order: (size estimate with room for far-call growth, pieces);
    and the units that start aligned (_AU)"""
    us=[]
    def _al(p):     # a piece whose first instruction is an alignment
        t=[l.strip() for l in p.lines if l.strip() and not l.strip().endswith(':') and not l.strip().startswith(';')][:1]
        return bool(t) and t[0] in ('DS (-$)&255,0','ALIGN 64,0','ALIGN 256,0')
    for p in sg:
        # (an aligned piece after an unconditional end starts its own unit, which ends at its own first unconditional end)
        cut=us and _kz_uncond(us[-1][1][-1]) and (_al(p) or _al(us[-1][1][0]))
        if us and not cut and UNIT_OF.get(id(p))==UNIT_OF.get(id(us[-1][1][-1])) and UNIT_OF.get(id(p)) is not None: us[-1][1].append(p)
        else: us.append([0,[p]])
    out=[]; au=[]
    for u in us:
        L=[l for p in u[1] for l in p.lines]
        t0=[l.strip() for l in L if l.strip() and not l.strip().endswith(':') and not l.strip().startswith(';')][:1]
        if t0 and t0[0] in ('DS (-$)&255,0','ALIGN 64,0','ALIGN 256,0') and not any(re.match(r'\s*(ALIGN |DS \(-)',l) for l in L[L.index(next(l for l in L if l.strip()==t0[0]))+1:]):
            au.append(_AU(sum(p.size for p in u[1])+3*sum(1 for l in L if l.startswith('@'))+4-lsize(t0[0]),u[1],63 if t0[0]=='ALIGN 64,0' else 255)); continue
        if any(re.match(r'\s*(DS |ALIGN )',l) for l in L): continue      # (alignment inside: keep it where it is)
        out.append((sum(p.size for p in u[1])+3*sum(1 for l in L if l.startswith('@'))+4,u[1]))
    return out,au
# (STOCKL, docs/BANKING.md step 6) the stock 6128: segments 0-2 are banks 4-6 at &4000, segment 3 bank 7 at &C000.
# Banks 4-6 hold the row-31 thunk copies at &x7C0-&x7FF of each 2K block (link_tail COPYB), so their code and data are
# packed into the eight windows [&4000+b*&800, +&7C0): _stkpack.  Items: fall-through runs of pieces (split at a piece
# boundary with a JP when a run is longer than a window), aligned code units (_AU), data chunks, the thunk table.  Each
# item's size is measured between its markers in the previous pass (zqS/zqE<k>_<n>), estimated generously before.
STKBAD=[False]
STKCHK=[]
def _segbase(k): return (0x4000 if k<3 else 0xC000) if STOCKL else 0xC000
def _stkwin(k):
    return [[0x4000+b*0x800,0x4000+b*0x800+0x7C0] for b in range(8)]
def _stkest(L):
    n=0
    for l in L:
        for x in str(l).split('\n'): n+=lsize(x)
    return n
def _stkpack(k,items):
    """items: dicts with lines, amask (None, 63, 255), paddr; returns [(addr, item)] in address order"""
    free_=_stkwin(k); slack=int(os.environ.get('STKSLACK','0')); out=[]
    def size(it):
        a,b=f'zqS{k}_{it["n"]}',f'zqE{k}_{it["n"]}'
        # (an aligned code unit's markers hold the pad its ALIGN made where the last pass put it: none once it is placed)
        if a in PREV and b in PREV and not it.get('inal'): return PREV[b]-PREV[a]-(((-PREV[a])&it['amask']) if it.get('kind')=='run' and it['amask'] else 0)+slack
        return int(_stkest(it['lines'])*1.15)+16+(it['amask'] or 0)*0 + (255 if it.get('inal') else 0)
    for it in sorted([i for i in items if i['amask']],key=lambda i:-size(i))+sorted([i for i in items if not i['amask']],key=lambda i:-size(i)):
        sz=size(it); best=None
        for f in free_:
            if it['amask']:
                a=f[0]+((it['paddr']-f[0])&it['amask'])
            else: a=f[0]
            if a+sz<=f[1]:
                w=(f[1]-f[0]) if not it['amask'] else (a-f[0])
                if best is None or w<best[0]: best=(w,f,a)
        if best is None:
            print(' error: stock bank',4+k,'has no room for',it['name'],sz,'free',sorted(f_[1]-f_[0] for f_ in free_)); STKBAD[0]=True; W('NO ROOM stock bank'); continue
        _,f,a=best; free_.remove(f)
        if a>f[0]: free_.append([f[0],a])
        if a+sz<f[1]: free_.append([a+sz,f[1]])
        out.append((a,it))
    print('stock bank',4+k,'items',len(out),'free',sum(f_[1]-f_[0] for f_ in free_),'largest',max([f_[1]-f_[0] for f_ in free_]+[0]))
    return sorted(out,key=lambda x:x[0])
for k,sg in enumerate(segs):
    body.append(f' OUTPUT "{OUT}seg{k}.bin"\n ORG {_segbase(k)}')
    _b0=len(body)
    _STK=STOCKL and k<3
    if _STK:
        # items in a fixed creation order (conv numbers zj labels in conversion order: the same every pass)
        _its=[]; _run=[]
        def _flush():
            if _run: _its.append(dict(kind='run',pieces=list(_run))); _run.clear()
        for p in sg:
            _run.append(p)
            if _kz_uncond(p): _flush()
        _flush()
        for c in segdata[k]: _its.append(dict(kind='data',chunk=c))
        _bo=[]
        for n_,it in enumerate(_its):
            it['n']=n_; it['amask']=None; it['paddr']=0
            if it['kind']=='data':
                c=it['chunk']; it['name']=f'{c.mp}:{c.addr:x}'
                it['lines']=conv(c.lines,k)
                if isal(c): it['amask']=255; it['paddr']=c.paddr
            else:
                L=[]
                for p in it['pieces']: curpiece[0]=p; L+=conv(p.lines,k)
                curpiece[0]=None
                it['name']=next((l[:-1] for l in L if l.endswith(':')),'?')
                t0=[l.strip() for l in L if l.strip() and not l.strip().endswith(':') and not l.strip().startswith(';')][:1]
                if t0 and t0[0] in ('DS (-$)&255,0','ALIGN 256,0'): it['amask']=255
                elif t0 and t0[0]=='ALIGN 64,0': it['amask']=63
                if any(re.match(r'\s*(DS \(|ALIGN )',l) for l in L[1:] if l.strip()!=(t0[0] if t0 else '')): it['inal']=True
                it['lines']=L
            it['b0']=len(body); body+=it['lines']; it['b1']=len(body)
    else:
     # code units may fill the pads before page-aligned data (one unit = pieces that fall through into each other)
     _us,_au=_units_of(sg); _ord,_uused=_dorder(segdata[k],_us,_au)
     for c in _ord:
        if isinstance(c,list):
            for p in c: curpiece[0]=p; body+=conv(p.lines,k)
            continue
        if isinstance(c,_AU):
            for p in c.pieces: curpiece[0]=p; body+=conv(p.lines,k)
            continue
        if isal(c): body.append(f' DS ({c.paddr}-$)&255,0')
        body+=conv(c.lines,k)
     _uset={id(p) for u in _us if id(u[1]) in _uused for p in u[1]}|{id(p) for a in _au for p in a.pieces}
     for p in sg:
        if id(p) in _uset: continue
        curpiece[0]=p; body+=conv(p.lines,k)
    curpiece[0]=None
    # (KZ4) bank 7's code in fixed RAM (link.py B7XPL) is segment 3's: converted here, so its G3_ sites get thunks
    if k==3:
        _B7XTXT=[]
        for _st,_r,_sz in B7XPL:
            _t=[]
            for p in _r: curpiece[0]=p; _t+=conv(p.lines,3)
            _B7XTXT.append(_t)
        curpiece[0]=None
        _bxall=[l_ for t_ in _B7XTXT for l_ in t_]
    else: _bxall=[]
    # a local thunk pushes the return into zret<k> (which maps segment k back), so no saved config word
    # Busy ones (farw/callw weight >= ZGHOT calls/iter: 5 bytes buy 9 NOPs a call back, worth it at r = 5 bytes/NOP
    # above ~0.1 calls/iter) in full (10 bytes, 13 NOPs); the rest (most: cold code's far
    # calls) are LD HL,t : JR to a tail shared by the thunks for one target segment (5 bytes, 22 NOPs), the tail in the
    # middle of a run of at most 40 thunks so every JR reaches it.
    _gh=float(os.environ.get('ZGHOT','0.1'))
    _gc=collections.defaultdict(list)
    # (only the thunks something calls: a site the conversion asked for may have gone since, e.g. an override's
    # far @J that became a JR, so locfar can hold targets nothing in the segment uses)
    _gn=collections.Counter(re.findall(rf'\bG{k}_(\w+)',' '.join(body[_b0:]+_bxall)))
    # a cold target with one far site in this segment, a plain CALL or JP: LD HL,t : CALL/JP kzt<k>_<s> at the
    # site (6 bytes, not 3 + a 5-byte thunk; 3 NOPs faster, no JR)
    # (not between a JR/DJNZ and its target where an earlier pass found the JR out of range: ZGBAD, link.py)
    _gre=re.compile(rf'^\s*(CALL|JP)\s+G{k}_(\w+)\s*$'); _kzt=set()
    _lix={body[i_][:-1]:i_ for i_ in range(_b0,len(body)) if body[i_].endswith(':') and not body[i_].startswith(' ')}
    _noin=set(); _pl_=None
    for i_ in range(_b0,len(body)):
        if body[i_].endswith(':') and not body[i_].startswith(' '): _pl_=body[i_][:-1]; continue
        m_=_JRT.match(body[i_])
        if m_ and (m_[1],_pl_) in ZGBAD and m_[1] in _lix:
            a_,b_=sorted((i_,_lix[m_[1]])); _noin.update(range(a_,b_+1))
    for i_ in range(_b0,len(body)):
        m_=_gre.match(body[i_])
        if m_ and i_ not in _noin and _gn[m_[2]]==1 and _zdw.get((k,m_[2]),0)<float(os.environ.get('ZGHOT','0.1')) and not os.environ.get('ZGNOINL'):
            s_=owner_of[m_[2]].seg; _kzt.add(s_); body[i_]=f'  LD HL,{m_[2]}\n  {m_[1]} kzt{k}_{s_}'; del _gn[m_[2]]
    _gu=set(_gn)
    for t_ in sorted(t_ for t_ in locfar[k] if t_ in _gu):
        if _zdw.get((k,t_),0)>=_gh: body+=[f'G{k}_{t_}:',f'  LD HL,zret{k}','  PUSH HL',f'  LD HL,{t_}',f'  JP zfN{owner_of[t_].seg}']
        else: _gc[owner_of[t_].seg].append(t_)
    for s_ in sorted(_gc):
        _l=_gc[s_]
        for j_ in range(0,len(_l),40):
            _r=_l[j_:j_+40]; _tl=f'kzg{k}_{s_}_{j_}'
            for i_,t_ in enumerate(_r):
                if i_==(len(_r)+1)//2: body+=([f'kzt{k}_{s_}:'] if j_==0 and s_ in _kzt else [])+[f'{_tl}:','  PUSH HL',f'  LD HL,zret{k}','  EX (SP),HL',f'  JP zfN{s_}']
                body+=[f'G{k}_{t_}:',f'  LD HL,{t_}',f'  JR {_tl}']
            if len(_r)==1: body+=([f'kzt{k}_{s_}:'] if j_==0 and s_ in _kzt else [])+[f'{_tl}:','  PUSH HL',f'  LD HL,zret{k}','  EX (SP),HL',f'  JP zfN{s_}']
    for s_ in sorted(_kzt-set(_gc)): body+=[f'kzt{k}_{s_}:','  PUSH HL',f'  LD HL,zret{k}','  EX (SP),HL',f'  JP zfN{s_}']
    if not STOCKL:
        # zsid: the segment's own config bits at its last byte (the configuration in force = (zsid) | (zxs))
        body+=[' ASSERT $<=0xFFFF',' DS 0xFFFF-$,0',f' DB {segbits(k)}']
        loadmap.append(f'seg{k}.bin {4+4*k+3} 0')
    elif not _STK:
        body+=[' ASSERT $<=0x10000']; loadmap.append(f'seg{k}.bin 7 0')      # bank 7 at &C000
    else:
        _thk=body[_its[-1]['b1'] if _its else _b0:]
        _its.append(dict(kind='thunks',n=len(_its),amask=None,paddr=0,name=f'thunks{k}',lines=_thk))
        _seq=[]
        for it in _its[:-1]: _seq.append(body[it['b0']:it['b1']])      # (lines after the thunk logic's in-place edits)
        for it,L in zip(_its[:-1],_seq): it['lines']=L
        # runs longer than a window: split at a piece boundary (each piece starts with a label) with a JP
        _maxw=0x7C0-16; _its2=[]
        for it in _its:
            if it['kind']=='run' and (f'zqS{k}_{it["n"]}' not in PREV) and _stkest(it['lines'])*1.15+16>_maxw or \
               it['kind']=='run' and f'zqS{k}_{it["n"]}' in PREV and PREV[f'zqE{k}_{it["n"]}']-PREV[f'zqS{k}_{it["n"]}']>_maxw:
                L=it['lines']; cut=[]; acc=0; last=0
                for i_,l in enumerate(L):
                    if i_>last and l.endswith(':') and not l.startswith(' ') and acc>_maxw*0.6: cut.append(i_); acc=0; last=i_
                    acc+=_stkest([l])
                pts=[0]+cut+[len(L)]
                for j_ in range(len(pts)-1):
                    seg_=L[pts[j_]:pts[j_+1]]+([f'  JP {L[pts[j_+1]][:-1]}'] if j_<len(pts)-2 else [])
                    _its2.append(dict(it,n=f'{it["n"]}s{j_}',lines=seg_,amask=it['amask'] if j_==0 else None))
            else: _its2.append(it)
        if PREV: _pl=_stkpack(k,_its2)
        else:       # (first pass: no sizes yet: one after another, measured, and another pass)
            _pl=[]; STKBAD[0]=True
            for it in _its2: _pl.append((None,it))
        del body[_b0:]
        for a,it in _pl:
            body+=([f' DS {a}-$,0'] if a is not None else [])+[f'zqS{k}_{it["n"]}:']+it['lines']+[f'zqE{k}_{it["n"]}:']
            # (integration) an item that grew since the pass that measured it may run into the window's row 31 (its
            # end is padded to the next window, so no DS goes negative): check its end against the window's
            if a is not None: _we=0x4000+((a-0x4000)//0x800)*0x800+0x7C0; body.append(f' ASSERT zqE{k}_{it["n"]}<={_we}'); STKCHK.append((f'zqE{k}_{it["n"]}',_we))
        if PREV: body+=[' ASSERT $<=0x7FC0']
        loadmap.append(f'seg{k}.bin {4+k} 0')
bodyA=[]
for n_,A_ in enumerate(AREAS):
    if not A_[2]: continue
    o_=A_[2][0][0]      # from the first chunk: no padding over what lies below it (the runtime, in RTAREA)
    body.append(f' OUTPUT "{OUT}fix{n_}.bin"\n ORG {o_}')
    for st,c in A_[2]:
        body.append(f' DS {st}-$,0'); body+=conv(c.lines,-1)
    loadmap.append(f'fix{n_}.bin {2 if o_>=0x8000 else 0} {o_&0x3FFF}')
rt=open(ROOT+'src/rt.asm').read()
_r=json.load(open(SNAPDIR+'init.regs.json'))
rt=rt.replace("    LD BC,0\n    LD DE,0\n    JP ztt170",f"    LD BC,{_r['x']}\n    LD DE,{_r['y']}\n    LD A,{_r['a']}\n    JP ztt170")
def Lb(mp,a): return f'L{mp}_{a:04X}'
eq=[('ztt170',far_of(Lb('B7c',0x9465),-99))]
zv=f'zvscan1 EQU {Lb("M",0x2B0A)}\n'
thunks=[]
# global far thunks (6 bytes each, their number depends on the layout): in the largest hole the fixed data left,
# not in the runtime (which must end by RTLIM)
_fcode=[]      # fixed code (link.py FIXCODE/FCPL): each unit in its own block at its place in a fixed hole
for _n,(_ai,_st,_u,_sz) in enumerate(FCPL):
    _fcode.append(f' OUTPUT "{OUT}fc{_n}.bin"\n ORG {_st}')
    for p in _u: curpiece[0]=p; _fcode+=conv(p.lines,-1)
    if PREV: _fcode.append(f' ASSERT $<={_st+_sz}')     # (sizes measured as the last pass makes them: the first pass's JPs overrun)
    loadmap.append(f'fc{_n}.bin {2 if _st>=0x8000 else 0} {_st&0x3FFF}')
for _n,(_st,_r,_sz) in enumerate(B7XPL):      # (KZ4) bank 7 code in fixed RAM (converted in the segment loop)
    _fcode.append(f' OUTPUT "{OUT}bx{_n}.bin"\n ORG {_st}')
    _fcode+=_B7XTXT[_n]
    if PREV: _fcode.append(f' ASSERT $<={_st+_sz}')
    loadmap.append(f'bx{_n}.bin {2 if _st>=0x8000 else 0} {_st&0x3FFF}')
curpiece[0]=None
open(OUT+'stack.txt','w').write(f'{STKFLOOR:x}\n')
open(OUT+'b7xr.txt','w').write(''.join(f'{_st:x} {_st+_sz:x}\n' for _st,_r,_sz in B7XPL))   # (z80flow: segment 3's code in fixed RAM)
if STOCKL: open(OUT+'stock.txt','w').write('stock 6128 layout: banks 4-6 at &4000, bank 7 at &C000 (cpce runs it with STOCK=1)\n')
open(OUT+'lowfix.txt','w').write(''.join(f'{a_[0]:x} {a_[1]:x}\n' for a_ in AREAS if a_[1]<=0x1F1E))   # (fixed RAM inside the BBC image: cpce CMP ignores CPC writes there)
open(OUT+'fcode.txt','w').write(''.join(f'{_st:x} {_st+_sz:x}\n' for _ai,_st,_u,_sz in FCPL)+''.join(f'{_st:x} {_st+_sz:x}\n' for _st,_r,_sz in B7XPL))
_fth=[]
for t in sorted(far):
    o=owner_of[t]
    _fth+= [f'F_{t}:',f'  LD HL,{t}',f'  JP zfarS{o.seg}']
RTLIM=min([st for st,c in AREAS[RTAREA][2]]+[st for i,st,u,s in FCPL if i==RTAREA]+[0x2C00])    # the runtime ends below the lowest fixed data in its area
_fx=[f for f in free if RTLIM<f[0] and f[1]<=0x2C00]   # (holes between the data there; below RTLIM is the runtime's)     # cpce: code outside 0x1F1E-0x2BFF and the segments is WILD
_fh=max(_fx,key=lambda f:f[1]-f[0]) if _fx else (0,0)
_nfh=min(len(_fth)//3,(_fh[1]-_fh[0])//6)      # as many as fit the hole (6 bytes each), the rest in the runtime
if _nfh:
    body+=[f' OUTPUT "{OUT}fixT.bin"\n ORG {_fh[0]}']+_fth[:3*_nfh]+[f' ASSERT $<={_fh[1]}']
    loadmap.append(f'fixT.bin {2 if _fh[0]>=0x8000 else 0} {_fh[0]&0x3FFF}')
thunks+=_fth[3*_nfh:]
print('runtime limit',hex(RTLIM)); print('global far thunks',len(_fth)//3,'in a fixed hole',_nfh,hex(_fh[0]),_fh[1]-_fh[0])
# inline zirqcall's body (minus label and RET) at rt.asm's CALL zirqcall: saves CALL+RET in the vsync interrupt
# The interrupted segment's (zsid) is parked in C' (rt.asm's PUSH BC already saves BC'; the callees and zsn touch
# only B', leaving it 0x7F) and mapped back with the zxs in force at the end.  The zfN/zret thunks load all of BC'
# (C' = their config byte), so nothing the interrupt runs may make a far call: tools/farcheck.py reports one (C'
# read after the return), and 10_platform's SOINT -> zsn call is a plain CALL for that reason.
def _zirqin():
    t=Lb('M',0x2A19); sg=owner_of[t].seg
    o=['    EXX','    PUSH BC']
    # C' = the configuration in force (&7FFF, with the segment's page bits on the 512K layout): mapped back as it was
    # (the interrupt changes no X)
    if sg is not None: o+=(['  LD A,(zsid)','  LD C,A','  LD A,(0x7FFF)','  OR C','  LD C,A'] if not STOCKL else ['  LD A,(0x7FFF)','  LD C,A'])+_cfgA(sg)+['  LD B,0x7F','  OUT (C),A']
    o+=['    EXX','    LD D,0']+(['  LD B,0'] if sg is not None else [])+[f'  CALL {t}']
    o+=['zirq9:','    EXX']
    if sg is not None: o+=['  OUT (C),C']
    return o+['    POP BC','    EXX']
_zl=rt.split('\n'); _zi=[i for i,s in enumerate(_zl) if s.split(';')[0].strip()=='CALL zirqcall']
assert len(_zi)==1
_i=_zi[0]
assert [s.split(';')[0].strip() for s in _zl[_i-4:_i+5]]==['EXX','PUSH BC','EXX','LD D,0','CALL zirqcall','zirq9:','EXX','POP BC','EXX']
_zl[_i-4:_i+5]=_zirqin(); rt='\n'.join(_zl)
# local far calls: zfN<s> maps segment s and jumps to (HL); zret<k> maps k back.  They sit in row 31 of the screen
# banks (offset &7C0-&7FF of a character row's 2K block: never displayed, never compared, never written), once in
# bank 1 and once in bank 3 at the same address: the copy at &4000 is always the one for the X bit in force (zxs bit 1
# = bank 3 at &4000), so each holds its segment's whole config byte as a constant (EXX : LD BC,&7F00+cfg :
# OUT (C),C : EXX: 10/12 NOPs) and nothing patches them when X flips.  zret<k> stride 8 in one page (zdrop).
# cpce allows code in these holes (WILD check).
_zfr=open(ROOT+'src/zfar.asm').read()
thunks+=[_zfr]
ZRETS=8
ZRA,ZFA=0x47C0,0x4FC0           # the two holes: zret<k>, zfN<k> (block 0 and 1 of the screen banks)
assert len(segs)*8<=64
# (step 3, docs/BANKING.md) one copy of every row-31 thunk in each bank that maps at &4000 (COPYB): the screens 1 and 3,
# and on the stock layout banks 4-6.  A thunk started in one copy goes on in the copy of the bank its OUT maps, so the
# bytes after an OUT that changes the bank at &4000 must be the same in every copy.  _tcfg(k,b): the LD BC that loads
# B = &7F and C = segment k's configuration, in the copy in bank b.  512K: a constant per copy (segment k's page bits
# and bank b's X: the OUT never changes the bank at &4000).  Stock: banks 4-6 a constant (C4-C6); bank 7 (segment 3)
# the X in force, LD BC,(zxs): every copy is the same bytes (asserted below).
COPYB=[1,3,4,5,6] if STOCKL else [1,3]
def _tcfg(k,b):
    if not STOCKL: return f'  LD BC,0x7F00+{segbits(k)|b}'
    return '  LD BC,(zxs)' if k==3 else f'  LD BC,0x7F00+{0xC4+k}'
def _sxb(b): return '' if b==COPYB[0] else f'_b{b}'
_r31f=[]       # (name, [file per copy]) of the row-31 images: identical across copies on the stock layout
for _b in COPYB:
    _sx=_sxb(_b)
    body.append(f' OUTPUT "{OUT}zr{_b}.bin"\n ORG {ZRA}')
    for k in range(len(segs)): body+=[f'zret{k}{_sx}:','  EXX',_tcfg(k,_b),'  OUT (C),C','  EXX','  RET']
    body.append(f' ASSERT $<={ZRA+64}')
    body.append(f' OUTPUT "{OUT}zf{_b}.bin"\n ORG {ZFA}')
    for k in range(len(segs)): body+=[f'zfN{k}{_sx}:','  EXX',_tcfg(k,_b),'  OUT (C),C','  EXX','  JP (HL)']
    body.append(f' ASSERT $<={ZFA+64}')
    if _sx: body+=[f' ASSERT zret{k}{_sx}==zret{k}' for k in range(len(segs))]+[f' ASSERT zfN{k}{_sx}==zfN{k}' for k in range(len(segs))]
    loadmap+=[f'zr{_b}.bin {_b} {ZRA&0x3FFF}',f'zf{_b}.bin {_b} {ZFA&0x3FFF}']
_r31f+=[('zr',[f'zr{_b}.bin' for _b in COPYB]),('zf',[f'zf{_b}.bin' for _b in COPYB])]
# row-31 call thunks (link.py ZDP direct, ZCP pair), three to a hole (18 bytes each, 19 with a bank-7 side on the stock
# layout) in blocks 2-6, again one copy per bank
_zcl=[(n_,s_,owner_of[t_].seg,t_) for (s_,t_),n_ in sorted(ZDP.items(),key=lambda x:x[1])]+[(n_,s_,k_,'zjphl') for (s_,k_),n_ in sorted(ZCP.items(),key=lambda x:x[1])]
assert len(_zcl)<=15
for _h in range(5):
    _g=_zcl[3*_h:3*_h+3]
    if not _g: break
    _ha=0x4000+(_h+2)*0x800+0x7C0
    for _b in COPYB:
        _sx=_sxb(_b)
        body.append(f' OUTPUT "{OUT}zc{_h}_{_b}.bin"\n ORG {_ha}')
        for n_,s_,k_,t_ in _g: body+=[f'{n_}{_sx}:','  EXX',_tcfg(k_,_b),'  OUT (C),C','  EXX',f'  CALL {t_}','  EXX',_tcfg(s_,_b),'  OUT (C),C','  EXX','  RET']
        body.append(f' ASSERT $<={_ha+64}')
        if _sx: body+=[f' ASSERT {g_[0]}{_sx}=={g_[0]}' for g_ in _g]
        loadmap.append(f'zc{_h}_{_b}.bin {_b} {_ha&0x3FFF}')
    _r31f.append((f'zc{_h}',[f'zc{_h}_{_b}.bin' for _b in COPYB]))
# bank 1's dashboard rows (link.py SCRH1): read-only data, linear offset o at &4600 + (o DIV 448)*&800 + o MOD 448
_h1=b''.join(b_ for l_,b_ in SCRH1); _o=0
assert len(_h1)<=8*448, 'SCRH1 overflows bank 1\'s dashboard rows'
for l_,b_ in SCRH1: thunks.append(f'{l_} EQU {_o}'); _o+=len(b_)
for _k in range(0,len(_h1),448):
    _ha=0x4600+(_k//448)*0x800; _c=_h1[_k:_k+448]
    body.append(f' OUTPUT "{OUT}h1_{_k//448}.bin"\n ORG {_ha}')
    body+=[' DB '+','.join(str(x) for x in _c[j:j+32]) for j in range(0,len(_c),32)]
    loadmap.append(f'h1_{_k//448}.bin 1 {_ha&0x3FFF}')
print('screen hole bank 1 used',len(_h1),'of',8*448)
# row 31 of block 7 (&7FC0-&7FFF, link.py SCR31): read-only data, one copy per screen bank like the thunks, so it reads
# the same whichever bank is at &4000
# Its last byte, &7FFF, is the configuration byte (rt.asm): &C1 in bank 1, &C3 in bank 3
_r31=b''.join(b_ for l_,b_ in SCR31)
assert len(_r31)<=63, 'SCR31 overflows row 31 of block 7 (63 bytes: &7FFF is the configuration byte)'
if True:
    for _b in COPYB:
        _sx=_sxb(_b)
        body.append(f' OUTPUT "{OUT}r31_{_b}.bin"\n ORG 0x7FC0')
        for l_,b_ in SCR31: body+=[f'{l_}{_sx}:']+[' DB '+','.join(str(x) for x in b_[j:j+32]) for j in range(0,len(b_),32)]
        body+=[' DS 0x7FFF-$,0',f' DB {0xC0|_b}',' ASSERT $==0x8000']
        if _sx: body+=[f' ASSERT {l_}{_sx}=={l_}' for l_,b_ in SCR31]
        loadmap.append(f'r31_{_b}.bin {_b} {0x7FC0&0x3FFF}')
print('screen row 31 block 7 used',len(_r31),'of 63 (+ the configuration byte)')
_zl=rt.split('\n'); _zi=[i for i,s_ in enumerate(_zl) if s_.startswith(';@ZPATCH')]
assert len(_zi)==1
del _zl[_zi[0]]; rt='\n'.join(_zl)
# zw<s>_<k>: store A at (HL) in segment k for code running in segment s (link.py's cross-segment SMC stores), with
# a shared tail per caller segment (kzw<s>). No DI: an interrupt meanwhile maps back whatever segment it found
# ((zsid)), and B' (0x7F) survives it. A, F, BC, DE kept; AF' and B' as after a far call.
for s_ in sorted({s_ for s_,k_ in ZWP}):
    for k_ in sorted(k_ for s2,k_ in ZWP if s2==s_): thunks+=[f'zw{s_}_{k_}:',"  EX AF,AF'"]+_cfgA(k_)+[f'  JR kzw{s_}']
    thunks+=[f'kzw{s_}:','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  LD (HL),A',"  EX AF,AF'"]+_cfgA(s_)+['  EXX','  OUT (C),A','  EXX',"  EX AF,AF'",'  RET']
# zacc_set<m>_<k> / zacc_clr<m>_<k> (link.py): ACCCON |= m / &= ~m for code in segment k; with X (bit 2) in m, zxs and
# the gate array too, with the segment's constant config byte (entry: PUSH BC : LD BC,&7F00+cfg : JR to a tail shared
# by the mask; B and C saved, C' may be live).  A, F kept.  _x: any segment (fixed code), through zacc_tsb/trb.
_zaccx=[]
for op_,m_ in sorted({(o,m) for o,m,k in ZACCV}):
    ks=sorted(k for o,m,k in ZACCV if (o,m)==(op_,m_))
    t_=f'kzac_{op_}{m_}'
    for k_ in ks:
        n_=f'zacc_{op_}{m_}_{k_ if k_>=0 else "x"}'
        if k_<0: _zaccx+=[f'{n_}:','  PUSH AF',f'  LD A,{m_}',f'  JR kzat{"sb" if op_=="set" else "rb"}']    # (zacc_tsb/trb after their PUSH AF: rt.asm ;@ZACCX)
        elif m_&4 and STOCKL: raise Exception('per-segment zacc variants are not made on the stock layout')
        elif m_&4: thunks+=[f'{n_}:','  PUSH BC',f'  LD BC,0x7F00+{segbits(k_)|(3 if op_=="set" else 1)}',f'  JR {t_}']
        else: thunks+=[f'{n_}:',f'  JR {t_}']
    if any(k>=0 for k in ks):
        thunks+=[f'{t_}:','  LD HL,zaccv']+[f'  {"SET" if op_=="set" else "RES"} {b},(HL)' for b in range(8) if m_>>b&1]
        if m_&4: thunks+=['  INC HL',f'  LD (HL),{0xC3 if op_=="set" else 0xC1}','  OUT (C),C','  POP BC']
        thunks+=['  RET']
assert rt.count(';@ZACCX')==1; rt=rt.replace(';@ZACCX','\n'.join(_zaccx))
thunks+=[f'zrets EQU {ZRETS}']
thunks+=[f'zretn EQU {len(segs)}']
body+=[f' ASSERT zret{len(segs)-1}-zret0=={ZRETS*(len(segs)-1)}',f' ASSERT HIGH(zret0)==HIGH(zret0+{ZRETS*len(segs)-1})']
# zfarS<k> only for the segments some global far thunk F_<t> enters (pushes the configuration in force: rt.asm)
# (HL = the target: C' is the scratch, B' C' being changed by any far call)
for k in sorted({owner_of[t].seg for t in far}): thunks+=[f'zfarS{k}:',"  EX AF,AF'",'  EXX']+(['  LD A,(zsid)','  LD C,A','  LD A,(0x7FFF)','  OR C'] if not STOCKL else ['  LD A,(0x7FFF)'])+['  PUSH AF']+_cfgA(k)+[
    '  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  JP zfar_call']
# runtime routines that only some builds call (zfw: a cross-segment code store from fixed code; zacc_sta: x6z's
# STA &FE34; zoscli: x6z's JSR OSCLI): dropped from rt.asm when nothing calls them
def _rtdrop(rt,lab,txt):
    if re.search(r'\b'+lab+r'\b',txt): return rt
    L=rt.split('\n'); i=L.index(lab+':'); j=i+1
    while L[j].split(';')[0].strip() not in ('RET',) and not re.match(r'JR \w+$|JP \w+$',L[j].split(';')[0].strip()): j+=1
    del L[i:j+1]; return '\n'.join(L)
_alltxt='\n'.join(body+bodyA+thunks+_fth+_fcode)
for _l in ('zfw','zacc_sta','zoscli'): rt=_rtdrop(rt,_l,_alltxt)
acc=json.load(open(SNAPDIR+'init.regs.json'))['acccon']
rtA=[f' OUTPUT "{OUT}rt.bin"\n ORG 0x1F1E',f'ZSTOCK EQU {1 if STOCKL else 0}']+[f'{a} EQU {b}' for a,b in eq]+[zv,rt]+thunks+[
 f'zaccv: DB {acc}','zxs: DB 0xC1,0x7F','zsid EQU 0xFFFF','zspsave: DW zstack','zfws: DB 0','OM_74CD: DB 65']+[f'{x}: DW 0' for x in sorted(RUNO)]+[f'zrtend:',f' ASSERT $<={RTLIM}']
def _xtab():
    assert KZSCR==0xBF00   # (rt.asm zxl: LD H,0xBF)
    # (data role) zxc/zxd (zxl's page tables, &3800/&3900) are computed in zxl now: &3800-&39FF is fixed RAM (AREAS)
    L=[f' OUTPUT "{OUT}xt.bin"\n ORG 0x3A00']
    rl=[(y>>3)*64&255 for y in range(256)]
    rh=[0x40+(y&7)*8+((y>>3)*64>>8) for y in range(256)]
    for n,t in (('zrl',rl),('zrh',rh)):
        L.append(n+':')
        for k in range(0,256,16): L.append(' DB '+','.join(map(str,t[k:k+16])))
    return L
# (the vector at &3EFF and zirq's JP at &3F3F as two blocks: &3F01-&3F3E between them is fixed RAM, AREAS)
imt=_xtab()+[f' OUTPUT "{OUT}im.bin"\n ORG 0x3E00','zimtab EQU 0x3E00',' ORG 0x3EFF',' DW kzirqc',f' OUTPUT "{OUT}im2.bin"\n ORG 0x3F3F','zirq:','  JP kzirqc','zirqj EQU 0x3EFF']
loadmap.append('rt.bin 0 7966')
loadmap.append('im.bin 0 16127')
loadmap.append('im2.bin 0 16191')
loadmap.append('xt.bin 0 14848')
print('thunks',len(far))
src='\n'.join(rtA+bodyA+imt+body+_fcode+[f' ASSERT LOW({e})==0' for e in sorted(ALIGNCHK)]+[f' ASSERT {e}' for e in XASSERT])
src=src.replace('zstack','0x3E00').replace('zswap','0x0300')
open(OUT+'elite.asm','w').write(src+'\n')
open(OUT+'loadmap.txt','w').write('\n'.join(loadmap)+'\n')
r=subprocess.run([os.environ.get('SJASMPLUS','/Users/ebenupton/lander_cpc/tools/bin/sjasmplus'),'--nologo','--msg=war','--sym='+OUT+'elite.sym','--lst='+OUT+'elite.lst',OUT+'elite.asm'],capture_output=True,text=True)
print((r.stdout+r.stderr)[-900:])
# (step 3) row-31 thunk copies: on the stock layout every copy is the same bytes (a thunk goes on in the copy of the bank
# its OUT maps at &4000); on the 512K layout the copies differ only in the configuration constants
if STOCKL and not any('error' in l_.lower() for l_ in (r.stdout+r.stderr).split('\n')):
    for _n,_fs in _r31f:
        _bs=[open(OUT+f_,'rb').read() for f_ in _fs if os.path.exists(OUT+f_)]
        if any(b_!=_bs[0] for b_ in _bs): print(' error: row-31 thunk copies differ:',_n,_fs); W('ROW31 copies differ')
if 'Negative BLOCK' in r.stdout+r.stderr:
    if STOCKL: print(' stock layout: an item outgrew its place (sizes of the previous pass): pass again'); STKBAD[0]=True
    else: print(' error: a DS moved the PC backwards (overlapping chunks: the binary no longer matches the listing)'); sys.exit(1)
# JR/DJNZ out of range (an inlined far site, LD HL,t : CALL kzt, grew the code under it): note (target, the label
# before the JR) in ZGBAD so that the next pass keeps G thunks there, and ask link.py for another pass
ZGRETRY=False
_srcl=src.split('\n')
for _l in (r.stdout+r.stderr).split('\n'):
    _m=re.search(r'elite\.asm\((\d+)\): error: \[(?:JR|DJNZ)\]',_l)
    if not _m: continue
    _n=int(_m[1])-1; _mm=_JRT.match(_srcl[_n]); _j=_n-1
    _zj=re.match(r'(zj\d+):$',_srcl[_n-1])
    if _zj:
        if _zj[1] not in ZJNO: ZJNO.add(_zj[1]); ZGRETRY=True
        continue
    while _j>=0 and not (_srcl[_j].endswith(':') and not _srcl[_j].startswith(' ')): _j-=1
    if _mm and _j>=0 and (_mm[1],_srcl[_j][:-1]) not in ZGBAD: ZGBAD.add((_mm[1],_srcl[_j][:-1])); ZGRETRY=True
if ZGRETRY: print('ZGBAD',sorted(ZGBAD),'ZJNO',sorted(ZJNO))
for _l in (r.stdout+r.stderr).split('\n'):
    if PREV and 'error' in _l.lower(): print(' error:',_l)
print([ (l) for l in open(OUT+'elite.asm').read().split('\n') if 'OB4_B705' in l])
for k,v in warn.most_common(50): print(k,v)

print('MULTI',list(MULTI.items())[:30])
sym={}
for ln in open(OUT+'elite.sym'):
    p=ln.split()
    if len(p)>=3: sym[p[0].rstrip(':')]=int(p[2].replace('$','0x').replace('0x','').strip(),16)
for _e,_we in STKCHK:
    if _e in sym and sym[_e]>_we: print(' stock layout: item',_e,'runs into row 31 (%#x > %#x): pass again'%(sym[_e],_we)); STKBAD[0]=True
if 'zrtend' in sym: print('runtime end %#x limit %#x (%d bytes free)'%(sym['zrtend'],RTLIM,RTLIM-sym['zrtend'])+('' if sym['zrtend']<=RTLIM else '  NO ROOM runtime'))
def hk(nm,l):
    # (a segment's code that the link moved to fixed RAM, a B7X run, is hooked at its fixed address: cpce's hookfix)
    o=owner_of[l]; s_=o.seg if o.seg is not None and _segbase(o.seg)<=sym[l]<_segbase(o.seg)+0x4000 else -1
    return f'{nm} {sym[l]:x} {s_}'
alt=None
for it in items:
    if it.kind=='I' and it.op=='JSR' and it.val==[a for m,a,_ in P.labels['LL5']][0] and items[it.idx+1].op=='LDA' and items[it.idx+1].val==0x79 and items[it.idx+2].op=='STA' and items[it.idx+2].val==0x0C21:
        alt=f'L{it.map}_{it.addr:04X}'
H=[hk('RDK','LB4_BB77'),hk('DKS5','LB4_BB5F'),hk('NOISE','LM_29C3'),hk('LL5',alt),hk('JOY0','LB4_A4FD'),hk('JOY1','LB4_A507'),hk('MLOOP','LB4_A1B3'),hk('TT100','LB4_A079'),hk('QU5','LB7c_948B'),hk('BAY','LB7c_94C0'),hk('MT26','LB7c_95F4'),hk('SOPR','LM_2A86'),hk('IKNS','LB4_BAC4'),f'ENTRY {sym["zstart"]:x} -1',f'XX21 {sym["LHZ_C000"]:x} -1']
_g=[a for m,a,_ in P.labels.get('GSTASH',[])]
if _g: H.append(f'GSTASH {(_g[0] if _g[0]<LOWTOP else sym[f"LM_{_g[0]:04X}"]):x} -1')   # (cpca: buffer 0 stashed)
open(OUT+'hooks.txt','w').write('\n'.join(H)+'\n')
R=[]
for a,n,nm in rg:
    if a<LOWTOP: z=a
    else:
        z=sym[f'LM_{a:04X}']; e=sym.get(f'LM_{a+n:04X}')
        if e is not None and e-z!=n: print('region not contiguous',nm,hex(a),n,e-z)
    R.append(f'{nm[:7]} {a:x} {n:x} {z:x}')
open(OUT+'regions.txt','w').write('\n'.join(R)+'\n')
print(open(OUT+'hooks.txt').read())
print(open(OUT+'regions.txt').read())

# label map for the differential debugger
TAINT={}
for it in items:
    if it.kind=='I' and it.mode=='imm':
        ie=imm_expr(it)
        if not ie.lstrip('-').isdigit():
            TAINT[it.idx+1]=TAINT.get(it.idx+1,0)|{'LDX':0x20,'LDY':0x40}.get(it.op,0x10)
SY2=collections.defaultdict(set)
for m_,a_ in SYMD: SY2[m_].add(a_)
for it in items:
    if it.kind=='I' and it.op in('LDA','LDX','LDY') and it.mode in('abs','absx','absy') and it.val and it.val>=LOWTOP:
        mp_=owner(it,it.val)
        if mp_ and any((it.val+k) in SY2[mp_] for k in (range(0,256) if it.mode!='abs' else [0])):
            TAINT[it.idx+1]=TAINT.get(it.idx+1,0)|{'LDA':0x10,'LDX':0x20,'LDY':0x40}[it.op]
for (m_,a_),v_ in IMMFIX.items():
    t=at[m_].get(a_)
    if t is not None: TAINT[t.idx+1]=TAINT.get(t.idx+1,0)|{'LDX':0x20,'LDY':0x40}.get(t.op,0x10)
PTRZP={0x0C,0x0D,0x3A,0x3B,0x36,0x37,0x0A,0x0B}
for it in items:
    if it.kind=='I' and it.op in('LDA','LDX','LDY') and it.mode=='zp' and it.val in PTRZP:
        TAINT[it.idx+1]=TAINT.get(it.idx+1,0)|{'LDA':0x10,'LDX':0x20,'LDY':0x40}[it.op]
for ln in open(ROOT+'tools/ign.txt'):
    if ln.startswith('#') or not ln.strip(): continue
    a,b=ln.split(); mp_,ad=a.split(':')
    t=at[mp_].get(int(ad,16))
    if t is not None: TAINT[t.idx]=TAINT.get(t.idx,0)|int(b,16)
lm=[]
for mp in ORDER:
    for it in maps[mp]:
        if it.kind!='I': continue
        l=f'L{mp}_{it.addr:04X}'
        if (mp=='B6' and 0x85DD<=it.addr<=0x85E1) or (mp=='M' and 0x2969<=it.addr<=0x296F): continue
        if l in sym and l in owner_of and (mp,it.addr) not in OV and it.op not in('SED','CLD','NOP','CLC','SEC','SEI','CLI','CLV') and it.idx not in SKIPIT:
            o=owner_of[l]
            lv=(live_in[it.idx]&7)|TAINT.get(it.idx,0)
            lm.append(f'{sym[l]:x} {o.seg if o.seg is not None else -1} {it.addr:x} {lv:x}')
open(OUT+'lmap.txt','w').write('\n'.join(lm)+'\n')
print('zirq',hex(sym['zirq']),hex(sym['zirq9']))
open(OUT+'zirq.txt','w').write(f"{sym['zirq']:x} {sym['zirqr']+1:x}\n")
# SP ranges allowed with interrupts off (link.py SPOK): 'lo hi' hex, for cpce's WILD check
open(OUT+'spok.txt','w').write(''.join(f'{a_:x} {a_+n_:x}\n' for a_,n_ in ((l_ if isinstance(l_,int) else sym[l_],n_) for l_,n_ in SPOK if isinstance(l_,int) or l_ in sym)))   # label or fixed address
# (parity/layout) build/out/runsz.txt: each fall-through run's size as assembled ("first label, bytes, hash of its text,
# the estimate"), for kzpart.py, which reads tools/runsz.txt (tools/relayout.sh copies it there with the call weights):
# the partition's lsize estimates ran 130-900 bytes a bank over the assembled code (IX/IY forms, @J as JR), room the
# partition could not use.  From the labels' addresses (first to last, the tail after the last label by lsize); not for
# a run with DS/ALIGN/rtx lines, labels out of order (a run split over two row-31 windows) or a size far from the estimate.
import hashlib as _hl
def _runsz():
    out=[]; run=[]
    def flush():
        if not run: return
        L=[l for p_ in run for l in p_.lines]
        ix=[i for i,l in enumerate(L) if l.endswith(':')]
        est=sum(getattr(p_,'size0',p_.size) for p_ in run)
        if ix and all(L[i][:-1] in sym for i in ix) and not any(re.match(r'\s*(DS |ALIGN |; @rtx)',l) for l in L):
            ad=[sym[L[i][:-1]] for i in ix]
            if all(a<=b for a,b in zip(ad,ad[1:])):
                m=ad[-1]-ad[0]+sum(lsize(l) for l in L[ix[-1]+1:])+sum(lsize(l) for l in L[:ix[0]])
                if est*0.5<=m<=est*1.25+8: out.append(f"{L[ix[0]][:-1]} {m} {_hl.md5(chr(10).join(L).encode()).hexdigest()[:12]} {est}")
        run.clear()
    for p_ in pieces:
        run.append(p_)
        if _kz_uncond(p_): flush()
    flush()
    open(OUT+'runsz.txt','w').write('\n'.join(out)+'\n')
_runsz()
# (parity/layout) build/out/kzseed.txt: this link's partition (each unit's first label and bank), kzpart's first start
# next time once relayout.sh has copied it to tools/kzseed.txt
if STOCKL: open(OUT+'kzseed.txt','w').write(''.join(f'{_nm0(u)} {_useg[u]}\n' for u in range(len(_units)) if _useg[u] is not None and _nm0(u)!='?'))

