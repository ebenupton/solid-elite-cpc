OUT=ROOT+'build/out/'
segbits=lambda k:0xC0|(k<<3)
assert len(segs)<=8, 'more than 8 code segments: segbits(8) wraps onto segment 0'
os.makedirs(OUT,exist_ok=True)
for f in os.listdir(OUT): os.remove(OUT+f)
body=[]
loadmap=[]
for k,sg in enumerate(segs):
    body.append(f' OUTPUT "{OUT}seg{k}.bin"\n ORG 0xC000')
    for p in sg:
        curpiece[0]=p; body+=conv(p.lines,k)
    curpiece[0]=None
    for c in segdata[k]:
        if isal(c): body.append(f' DS ({c.paddr}-$)&255,0')
        body+=conv(c.lines,k)
    # a local thunk pushes the return into zret<k> (which maps segment k back), so no saved config word
    for t_ in sorted(locfar[k]): body+=[f'G{k}_{t_}:',f'  LD HL,zret{k}','  PUSH HL',f'  LD HL,{t_}',f'  JP zfN{owner_of[t_].seg}']
    # zsid: the segment's own config bits at its last byte (the configuration in force = (zsid) | (zxs))
    body+=[' ASSERT $<=0xFFFF',' DS 0xFFFF-$,0',f' DB {segbits(k)}']
    loadmap.append(f'seg{k}.bin {4+4*k+3} 0')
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
_fth=[]
for t in sorted(far):
    o=owner_of[t]
    _fth+= [f'F_{t}:',f'  LD HL,{t}',f'  JP zfarS{o.seg}']
RTLIM=min([st for i,st,c in _pl if i==RTAREA]+[0x2C00])    # the runtime ends below the lowest fixed data in its area
_fx=[f for f in free if RTLIM<f[0] and f[1]<=0x2C00]   # (holes between the data there; below RTLIM is the runtime's)     # cpce: code outside 0x1F1E-0x2BFF and the segments is WILD
_fh=max(_fx,key=lambda f:f[1]-f[0]) if _fx else (0,0)
_nfh=min(len(_fth)//3,(_fh[1]-_fh[0])//6)      # as many as fit the hole (6 bytes each), the rest in the runtime
if _nfh:
    body+=[f' OUTPUT "{OUT}fixT.bin"\n ORG {_fh[0]}']+_fth[:3*_nfh]+[f' ASSERT $<={_fh[1]}']
    loadmap.append(f'fixT.bin {2 if _fh[0]>=0x8000 else 0} {_fh[0]&0x3FFF}')
thunks+=_fth[3*_nfh:]
print('runtime limit',hex(RTLIM)); print('global far thunks',len(_fth)//3,'in a fixed hole',_nfh,hex(_fh[0]),_fh[1]-_fh[0])
# inline zirqcall's body (minus label and RET) at rt.asm's CALL zirqcall: saves CALL+RET in the vsync interrupt
# The interrupted segment's (zsid) is parked in C' (rt.asm's PUSH BC already saves BC'; the callees, zsn and the
# zfN/zret thunks touch only B', leaving it 0x7F) and mapped back with the zxs in force at the end.
def _zirqin():
    t=Lb('M',0x2A19); sg=owner_of[t].seg
    o=['    EXX','    PUSH BC']
    if sg is not None: o+=['  LD A,(zsid)','  LD C,A','  LD A,(zxs)',f'  OR {segbits(sg)}','  LD B,0x7F','  OUT (C),A']
    o+=['    EXX','    LD D,0']+(['  LD B,0'] if sg is not None else [])+[f'  CALL {t}']
    o+=['zirq9:','    EXX']
    if sg is not None: o+=['  LD A,(zxs)','  OR C','  OUT (C),A']
    return o+['    POP BC','    EXX']
_zl=rt.split('\n'); _zi=[i for i,s in enumerate(_zl) if s.split(';')[0].strip()=='CALL zirqcall']
assert len(_zi)==1
_i=_zi[0]
assert [s.split(';')[0].strip() for s in _zl[_i-4:_i+5]]==['EXX','PUSH BC','EXX','LD D,0','CALL zirqcall','zirq9:','EXX','POP BC','EXX']
_zl[_i-4:_i+5]=_zirqin(); rt='\n'.join(_zl)
# local far calls: zfN<s> maps segment s and jumps to (HL); zret<k> (17 bytes each, one page) maps k back
# zfar_call/zfar_ret (rt) share zret<k>'s page: zdrop tells a far frame by that page
_zfr=open(ROOT+'src/zfar.asm').read()
thunks+=[f' IF LOW($)+{14*len(segs)+24}>256',' DS 256-LOW($),0',' ENDIF',_zfr]
# zret<k>/zfN<k>: the hot ones hold the segment's whole config byte as an SMC immediate (EXX : LD BC,0x7F00+cfg :
# OUT (C),C : EXX: 10/12 NOPs instead of 17/19), which kz2ax re-patches whenever zxs changes (rt.asm ;@ZPATCH:
# LD A,L : OR bits : LD (imm),A per segment, + LD (imm),A for its second thunk).  Hot = worth more than the patches:
# calls/iter from tools/callw.txt's edges that this layout cuts (zret<k>: caller in k; zfN<s>: target in s) against
# ZFLIPS X flips per iteration (kz2ax runs).  zret<k> keep a 14-byte stride (zdrop and the ASSERTs rely on it).
_zr=collections.Counter(); _zf=collections.Counter()
if os.path.exists(ROOT+'tools/callw.txt'):
    for _ln in open(ROOT+'tools/callw.txt'):
        _p=_ln.split()
        if len(_p)!=3: continue
        _oa=owner_of.get(_p[1]); _ob=owner_of.get(_p[2])
        if _oa is None or _ob is None or _oa.kind!='code' or _ob.kind!='code': continue
        if _oa.seg is not None and _ob.seg is not None and _oa.seg!=_ob.seg: _zr[_oa.seg]+=float(_p[0]); _zf[_ob.seg]+=float(_p[0])
ZFLIPS=float(os.environ.get('ZFLIPS','5.3'))
ZSMC=set()      # ('r'|'f', k)
for k in range(len(segs)):
    best=(0.5,())
    for opt in (('r',),('f',),('r','f')):
        g=sum(7*(_zr[k] if t=='r' else _zf[k]) for t in opt)-ZFLIPS*(7+4*(len(opt)-1))
        if g>best[0]: best=(g,opt)
    ZSMC|={(t,k) for t in best[1]}
print('ZSMC',sorted(ZSMC),{k:(round(_zr[k],1),round(_zf[k],1)) for k in range(len(segs))})
ZRETS=14
for k in range(len(segs)):
    if ('r',k) in ZSMC: thunks+=[f'zret{k}:','  EXX',f'kzrc{k}: LD BC,0x7F00+{segbits(k)|1}','  OUT (C),C','  EXX','  RET',' DS 6,0']
    else: thunks+=[f'zret{k}:',"  EX AF,AF'",'  LD A,(zxs)',f'  OR {segbits(k)}','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  RET']
_zp=[]
for k in range(len(segs)):
    t_=[f'kzrc{k}+1' for x in 'r' if ('r',k) in ZSMC]+[f'kzfc{k}+1' for x in 'f' if ('f',k) in ZSMC]
    if t_: _zp+=['    LD A,L',f'    OR {segbits(k)}']+[f'    LD ({x}),A' for x in t_]
_zl=rt.split('\n'); _zi=[i for i,s_ in enumerate(_zl) if s_.startswith(';@ZPATCH')]
assert len(_zi)==1
_zl[_zi[0]:_zi[0]+1]=_zp; rt='\n'.join(_zl)
# zw<s>_<k>: store A at (HL) in segment k for code running in segment s (link.py's cross-segment SMC stores), with
# a shared tail per caller segment (kzw<s>). No DI: an interrupt meanwhile maps back whatever segment it found
# ((zsid)), and B' (0x7F) survives it. A, F, BC, DE kept; AF' and B' as after a far call.
for s_ in sorted({s_ for s_,k_ in ZWP}):
    for k_ in sorted(k_ for s2,k_ in ZWP if s2==s_): thunks+=[f'zw{s_}_{k_}:',"  EX AF,AF'",'  LD A,(zxs)',f'  OR {segbits(k_)}',f'  JR kzw{s_}']
    thunks+=[f'kzw{s_}:','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  LD (HL),A',"  EX AF,AF'",'  LD A,(zxs)',f'  OR {segbits(s_)}','  EXX','  OUT (C),A','  EXX',"  EX AF,AF'",'  RET']
thunks+=[f'zrets EQU {ZRETS}']
thunks+=[f'zretn EQU {len(segs)}',f' ASSERT zret{len(segs)-1}-zret0=={ZRETS*(len(segs)-1)}',f' ASSERT HIGH(zret0)==HIGH(zret0+{ZRETS*len(segs)-1})']
for k in range(len(segs)):
    if ('f',k) in ZSMC: thunks+=[f'zfN{k}:','  EXX',f'kzfc{k}: LD BC,0x7F00+{segbits(k)|1}','  OUT (C),C','  EXX','  JP (HL)']
    else: thunks+=[f'zfN{k}:',"  EX AF,AF'",'  LD A,(zxs)',f'  OR {segbits(k)}','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  JP (HL)']
for k in range(len(segs)): thunks+=[f'zfarS{k}:',"  EX AF,AF'",'  LD A,(zsid)','  PUSH AF','  LD A,(zxs)',f'  OR {segbits(k)}',
    '  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  JP zfar_call']
acc=json.load(open(SNAPDIR+'init.regs.json'))['acccon']
rtA=[f' OUTPUT "{OUT}rt.bin"\n ORG 0x1F1E']+[f'{a} EQU {b}' for a,b in eq]+[zv,rt]+thunks+[
 f'zaccv: DB {acc}','zxs: DB 1','zsid EQU 0xFFFF','zspsave: DW zstack','zfws: DB 0','OM_74CD: DB 65']+[f'{x}: DW 0' for x in sorted(RUNO)]+[f'zrtend:',f' ASSERT $<={RTLIM}']
def _xtab():
    L=[f' OUTPUT "{OUT}xt.bin"\n ORG 0x3800']
    c=[0]*256; d=[0]*256
    for h in range(0x40,0x7E):
        r=(h-0x40)>>1
        c[h]=((r&3)*64+(h&1)*32)&255
        d[h]=0x40+(r>>2)
    for h in range(0xC0,0x100): c[h]=KZSCR>>8   # &C000-&FFFF (HAZEL/MOS, stray pointers): a scratch page, not the segment
    rl=[(y>>3)*64&255 for y in range(256)]
    rh=[0x40+(y&7)*8+((y>>3)*64>>8) for y in range(256)]
    for n,t in (('zxc',c),('zxd',d),('zrl',rl),('zrh',rh)):
        L.append(n+':')
        for k in range(0,256,16): L.append(' DB '+','.join(map(str,t[k:k+16])))
    return L
imt=_xtab()+[f' OUTPUT "{OUT}im.bin"\n ORG 0x3E00','zimtab EQU 0x3E00',' ORG 0x3EFF',' DW kzirqc',' DS 0x3F3F-$,0','zirq:','  JP kzirqc','zirqj EQU 0x3EFF']
loadmap.append('rt.bin 0 7966')
loadmap.append('im.bin 0 16127')
loadmap.append('xt.bin 0 14336')
print('thunks',len(far))
src='\n'.join(rtA+bodyA+imt+body+[f' ASSERT LOW({e})==0' for e in sorted(ALIGNCHK)])
src=src.replace('zstack','0x3E00').replace('zswap','0x0300')
open(OUT+'elite.asm','w').write(src+'\n')
open(OUT+'loadmap.txt','w').write('\n'.join(loadmap)+'\n')
r=subprocess.run(['/Users/ebenupton/lander_cpc/tools/bin/sjasmplus','--nologo','--msg=war','--sym='+OUT+'elite.sym','--lst='+OUT+'elite.lst',OUT+'elite.asm'],capture_output=True,text=True)
print((r.stdout+r.stderr)[-900:])
for _l in (r.stdout+r.stderr).split('\n'):
    if PREV and 'error' in _l.lower(): print(' error:',_l)
print([ (l) for l in open(OUT+'elite.asm').read().split('\n') if 'OB4_B705' in l])
for k,v in warn.most_common(50): print(k,v)

print('MULTI',list(MULTI.items())[:30])
sym={}
for ln in open(OUT+'elite.sym'):
    p=ln.split()
    if len(p)>=3: sym[p[0].rstrip(':')]=int(p[2].replace('$','0x').replace('0x','').strip(),16)
def hk(nm,l):
    o=owner_of[l]; return f'{nm} {sym[l]:x} {o.seg if o.seg is not None else -1}'
alt=None
for it in items:
    if it.kind=='I' and it.op=='JSR' and it.val==[a for m,a,_ in P.labels['LL5']][0] and items[it.idx+1].op=='LDA' and items[it.idx+1].val==0x79 and items[it.idx+2].op=='STA' and items[it.idx+2].val==0x0C21:
        alt=f'L{it.map}_{it.addr:04X}'
H=[hk('RDK','LB4_BB77'),hk('DKS5','LB4_BB5F'),hk('NOISE','LM_29C3'),hk('LL5',alt),hk('JOY0','LB4_A4FD'),hk('JOY1','LB4_A507'),hk('MLOOP','LB4_A1B3'),hk('TT100','LB4_A079'),hk('QU5','LB7c_948B'),hk('BAY','LB7c_94C0'),hk('MT26','LB7c_95F4'),hk('SOPR','LM_2A86'),hk('IKNS','LB4_BAC4'),f'ENTRY {sym["zstart"]:x} -1',f'XX21 {sym["LHZ_C000"]:x} -1']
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
