OUT=ROOT+'build/out/'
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
    body.append(' ASSERT $<=0x10000')
    loadmap.append(f'seg{k}.bin {4+4*k+3} 0')
bodyA=[]
for n_,A_ in enumerate(AREAS):
    if not A_[2]: continue
    body.append(f' OUTPUT "{OUT}fix{n_}.bin"\n ORG {A_[0]}')
    for st,c in A_[2]:
        body.append(f' DS {st}-$,0'); body+=conv(c.lines,-1)
    loadmap.append(f'fix{n_}.bin {2 if A_[0]>=0x8000 else 0} {A_[0]&0x3FFF}')
rt=open(ROOT+'src/rt.asm').read()
_r=json.load(open(SNAPDIR+'init.regs.json'))
rt=rt.replace("    LD BC,0\n    LD DE,0\n    JP ztt170",f"    LD BC,{_r['x']}\n    LD DE,{_r['y']}\n    LD A,{_r['a']}\n    JP ztt170")
def Lb(mp,a): return f'L{mp}_{a:04X}'
eq=[('ztt170',far_of(Lb('B7c',0x930F),-99))]
# the vsync interrupt's two game calls: map their segment(s) directly instead of two global far calls
def _zirqcall():
    o=['zirqcall:','  LD A,(zcfg)','  PUSH AF']; cur=None
    for t in (Lb('M',0x2618),Lb('M',0x2A24)):
        sg=owner_of[t].seg
        if sg is not None and sg!=cur:
            o+=(['  LD A,(zcfg)'] if len(o)>3 else [])+['  AND 7',f'  OR {segbits(sg)}','  LD (zcfg),A','  LD B,0x7F','  OUT (C),A','  LD B,0']; cur=sg
        o+=[f'  CALL {t}']
    if cur is None: o+=['  POP AF','  RET']
    else: o+=['  POP AF','  LD HL,zcfg','  XOR (HL)','  AND 0xF8','  XOR (HL)','  LD (HL),A','  LD B,0x7F','  OUT (C),A','  RET']
    return o
zv=f'zvscan1 EQU {Lb("M",0x2B0A)}\n'
thunks=[]
segbits=lambda k:0xC0|(k<<3)
for t in sorted(far):
    o=owner_of[t]
    thunks+= [f'F_{t}:',f'  LD HL,{t}',f'  JP zfarS{o.seg}']
# inline zirqcall's body (minus label and RET) at rt.asm's CALL zirqcall: saves CALL+RET in the vsync interrupt
# The caller's zcfg is parked in C' (rt.asm's PUSH BC already saves BC'; the callees, zsn and the zfN/zret thunks
# touch only B', leaving it 0x7F) and is put back whole: low config bits only change through zxs, and the one window
# where zxs!=zcfg&7 (kz2ax) rewrites zcfg and the gate array right after, so the result is the same as the merge.
def _zirqin():
    ts=(Lb('M',0x2618),Lb('M',0x2A24)); sgs=[owner_of[t].seg for t in ts]; seg=any(s is not None for s in sgs)
    o=['    EXX','    PUSH BC']
    if seg: o+=['  LD A,(zcfg)','  LD C,A']
    cur=sgs[0]
    if cur is not None: o+=['  AND 7',f'  OR {segbits(cur)}','  LD (zcfg),A','  LD B,0x7F','  OUT (C),A']
    o+=['    EXX','    LD D,0','    LD A,(zvscan1)','    LD (0x5C),A']+(['  LD B,0'] if cur is not None else [])
    for t,sg in zip(ts,sgs):
        if sg is not None and sg!=cur: o+=['  LD A,(zcfg)','  AND 7',f'  OR {segbits(sg)}','  LD (zcfg),A','  LD B,0x7F','  OUT (C),A','  LD B,0']; cur=sg
        o+=[f'  CALL {t}']
    o+=['zirq9:','    EXX']
    if seg: o+=['  LD A,C','  LD (zcfg),A']+(['  LD B,0x7F'] if sgs[0] is None else [])+['  OUT (C),A']
    return o+['    POP BC','    EXX']
_zl=rt.split('\n'); _zi=[i for i,s in enumerate(_zl) if s.split(';')[0].strip()=='CALL zirqcall']
assert len(_zi)==1
_i=_zi[0]
assert [s.split(';')[0].strip() for s in _zl[_i-6:_i+5]]==['EXX','PUSH BC','EXX','LD D,0','LD A,(zvscan1)','LD (0x5C),A','CALL zirqcall','zirq9:','EXX','POP BC','EXX']
_zl[_i-6:_i+5]=_zirqin(); rt='\n'.join(_zl)
# local far calls: zfN<s> maps segment s and jumps to (HL); zret<k> (17 bytes each, one page) maps k back
thunks+=[f' IF LOW($)+{17*len(segs)}>256',' DS 256-LOW($),0',' ENDIF']
# zret6 (the hot one) holds its config byte as an SMC immediate, patched by kz2ax whenever zxs changes;
# 3 padding bytes keep the 17-byte stride that zdrop and the ASSERTs rely on
_zhot=6
for k in range(len(segs)): thunks+=[f'zret{k}:',"  EX AF,AF'"]+([f'  LD A,{segbits(k)|1}'] if k==_zhot else ['  LD A,(zxs)',f'  OR {segbits(k)}'])+['  LD (zcfg),A','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  RET']+([' DS 3,0'] if k==_zhot else [])
_zk='    LD A,B              ; in between'
assert rt.count(_zk)==1
rt=rt.replace(_zk,f'    OR {segbits(_zhot)}\n    LD (zret{_zhot}+2),A\n'+_zk)
thunks+=[f'zretn EQU {len(segs)}',f' ASSERT zret{len(segs)-1}-zret0=={17*(len(segs)-1)}',f' ASSERT HIGH(zret0)==HIGH(zret0+{17*len(segs)-1})']
for k in range(len(segs)): thunks+=[f'zfN{k}:',"  EX AF,AF'",'  LD A,(zxs)',f'  OR {segbits(k)}','  LD (zcfg),A','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  JP (HL)']
for k in range(len(segs)): thunks+=[f'zfarS{k}:',"  EX AF,AF'",'  LD A,(zcfg)','  PUSH AF','  AND 7',f'  OR {segbits(k)}',
    '  LD (zcfg),A','  EXX','  LD B,0x7F','  OUT (C),A','  EXX',"  EX AF,AF'",'  JP zfar_call']
acc=json.load(open(SNAPDIR+'init.regs.json'))['acccon']
rtA=[f' OUTPUT "{OUT}rt.bin"\n ORG 0x1F13']+[f'{a} EQU {b}' for a,b in eq]+[zv,rt]+thunks+[
 f'zaccv: DB {acc}','zcfg: DB 0xC1','zxs: DB 1','zt0: DB 0','zfnew: DB 0','zspsave: DW zstack','zfws: DB 0','zcmd: DS 80','OM_3EBC: DB 65']+[f'{x}: DW 0' for x in sorted(RUNO)]+[f' ASSERT $<={RTEND}']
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
loadmap.append('rt.bin 0 7955')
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
print([ (l) for l in open(OUT+'elite.asm').read().split('\n') if 'OB4_B2E1' in l])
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
    if it.kind=='I' and it.op=='JSR' and it.val==0xA828 and items[it.idx+1].op=='LDA' and items[it.idx+1].val==0x79 and items[it.idx+2].op=='STA' and items[it.idx+2].val==0x0C21:
        alt=f'L{it.map}_{it.addr:04X}'
H=[hk('RDK','LB4_B753'),hk('DKS5','LB4_B73B'),hk('NOISE','LM_29CE'),hk('LL5',alt),hk('JOY0','LB4_A544'),hk('JOY1','LB4_A54E'),hk('MLOOP','LB4_A206'),hk('TT100','LB4_A0CC'),hk('QU5','LB7c_9335'),hk('BAY','LB7c_936A'),hk('MT26','LB7c_949E'),hk('SOPR','LM_2A91'),hk('IKNS','LB4_B6A0'),f'ENTRY {sym["zstart"]:x} -1',f'XX21 {sym["LHZ_C000"]:x} -1']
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
