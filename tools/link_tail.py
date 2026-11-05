SEGBLK={0:7,1:4,2:5,3:6,6:-1,7:-2,8:-3,9:-4}
OUT=ROOT+'build/out/'
os.makedirs(OUT,exist_ok=True)
for f in os.listdir(OUT): os.remove(OUT+f)
body=[]
loadmap=[]
_doneC=set()
SEGBASE={0:0xC000}
for k in sorted(segs):
    if k==9: continue
    sg=segs[k]
    body.append(f' OUTPUT "{OUT}seg{k}.bin"\n ORG {0xC000 if k==0 else 0x4000}')
    if k==3 and 9 in segs:
        for p in segs[9]: body+=conv(p.lines,9)
        for c in segdata.get(9,[]):
            if isal(c): body.append(f' DS ({c.paddr}-$)&255,0')
            body+=conv(c.lines,9)
        for t_ in sorted(LOCALTH.get(9,())):
            body+=[f'T9_{t_}:',f'  LD HL,{t_}',f'  JP zfarS{owner_of[t_].seg}']
        body.append('zdupend:')
    if k==6 and 9 in segs: body.append(' DS zdupend-0x4000,0')
    for p in sg: body+=conv(p.lines,k)
    for c in segdata.get(k,[]):
        if isal(c): body.append(f' DS ({c.paddr}-$)&255,0')
        body+=conv(c.lines,k)
    for t_ in sorted(LOCALTH.get(k,())):
        body+=[f'T{k}_{t_}:',f'  LD HL,{t_}',f'  JP zfarS{owner_of[t_].seg}']
    if k!=0:
        for c in sorted(commonc,key=lambda c:c.caddr):
            if not (k in c.users or (k in(3,6) and 9 in c.users)): continue
            body.append(f' ASSERT $<={c.caddr}'); body.append(f' DS {c.caddr}-$,0')
            ls=conv(c.lines,k)
            if id(c) in _doneC: ls=[re.sub(r'^\s*\w+:\s*$','',l) if l.endswith(':') else re.sub(r'^\w+:\s*','  ',l) for l in ls]
            _doneC.add(id(c))
            body+=ls
    body.append(' ASSERT ($&0xFFFF)<=0x8000 || $>=0xC000')
    if SEGBLK[k]>=0: loadmap.append(f'seg{k}.bin {SEGBLK[k]} 0')
bodyA=[]
for n_,A_ in enumerate(AREAS):
    if not A_[2]: continue
    body.append(f' OUTPUT "{OUT}fix{n_}.bin"\n ORG {A_[0]}')
    for st,c in A_[2]:
        body.append(f' DS {st}-$,0'); body+=conv(c.lines,-1)
    loadmap.append(f'fix{n_}.bin {2 if A_[0]>=0x8000 else 0} {A_[0]&0x3FFF}')
rt=open(ROOT+'src/rt.asm').read()
fxl=[]
for p in FIXEDCODE: fxl+=conv(p.lines,-1)
_r=json.load(open(SNAPDIR+'init.regs.json'))
rt=rt.replace("    LD BC,0\n    LD DE,0\n    JP ztt170",f"    LD BC,{_r['x']}\n    LD DE,{_r['y']}\n    LD A,{_r['a']}\n    JP ztt170")
def Lb(mp,a): return f'L{mp}_{a:04X}'
eq=[('zhvsync',far_of(Lb('M',0x2618),-99)),('zsoint',far_of(Lb('M',0x2A24),-99)),('ztt170',far_of(Lb('B7c',0x930F),-99))]
zv=f'zvscan1 EQU {Lb("M",0x2B09)}+1\n'
thunks=[]
segbits=lambda k:SEGCFG[k]
for t in sorted(far):
    o=owner_of[t]
    thunks+= [f'F_{t}:',f'  LD HL,{t}',f'  JP zfarS{o.seg}']
for k in sorted(segs): thunks+=[f'zfarS{k}:',"  EX AF,AF'",f'  LD A,{segbits(k)}','  JP zfar_common']
acc=json.load(open(SNAPDIR+'init.regs.json'))['acccon']
rtA=[f' OUTPUT "{OUT}rt.bin"\n ORG 0x1F13']+[f'{a} EQU {b}' for a,b in eq]+[zv,rt]+fxl+thunks+[
 f'zaccv: DB {acc}','zseg: DB 0xC0','zscr: DB 1','zt0: DB 0','zfnew: DB 0','zspsave: DW zstack','ZIMGT EQU 21','zfws: DB 0','zcmd: DS 80','OM_3EBC: DB 65']+[f'{x}: DW 0' for x in sorted(RUNO)]+['zrtend:',' ASSERT $<=0x2B40']
def _xtab():
    L=[f' OUTPUT "{OUT}xt.bin"\n ORG 0x3800']
    c=[0]*256; d=[0]*256
    for h in range(0x40,0x7E):
        r=(h-0x40)>>1
        c[h]=((r&3)*64+(h&1)*32)&255
        d[h]=0x40+(r>>2)
    rl=[(y>>3)*64&255 for y in range(256)]
    rh=[0x40+(y&7)*8+((y>>3)*64>>8) for y in range(256)]
    for n,t in (('zxc',c),('zxd',d),('zrl',rl),('zrh',rh)):
        L.append(n+':')
        for k in range(0,256,16): L.append(' DB '+','.join(map(str,t[k:k+16])))
    return L
imt=_xtab()+[f' OUTPUT "{OUT}im.bin"\n ORG 0x3E00','zimtab EQU 0x3E00',' ORG 0x3EFF',' DB 0x3F,0x3F',' DS 0x3F3F-$,0','  JP zirq']
loadmap.append('rt.bin 0 7955')
loadmap.append('im.bin 0 16127')
loadmap.append('xt.bin 0 14336')
print('thunks',len(far))
src='\n'.join(rtA+bodyA+imt+body+[f' ASSERT LOW({e})==0' for e in sorted(ALIGNCHK)])
src=src.replace('zstack','0x3E00').replace('zswap','0x0300')
open(OUT+'elite.asm','w').write(src+'\n')
open(OUT+'loadmap.txt','w').write('\n'.join(loadmap)+'\n')
r=subprocess.run(['/Users/ebenupton/lander_cpc/tools/bin/sjasmplus','--nologo','--msg=war','--sym='+OUT+'elite.sym','--lst='+OUT+'elite.lst',OUT+'elite.asm'],capture_output=True,text=True)
_o=r.stdout+r.stderr
_e=[l for l in _o.split('\n') if ' error' in l or 'error:' in l]
print('\n'.join(_e[:12]))
if _e and PREV: sys.exit(f'FATAL: {len(_e)} assembler errors')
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
H=[hk('RDK','LB4_B753'),hk('DKS5','LB4_B73B'),hk('NOISE','LM_29CE'),hk('LL5',alt),hk('JOY0','LB4_A544'),hk('JOY1','LB4_A54E'),hk('MLOOP','LB4_A206'),hk('TT100','LB4_A0CC'),hk('QU5','LB7c_9335'),hk('BAY','LB7c_936A'),hk('MT26','LB7c_949E'),hk('SOPR','LM_2A91'),hk('IKNS','LB4_B6A0'),f'ZDUP {sym.get("zdupend",0x4000):x} -1',f'ZFAST {sym["zfast"]:x} -1',f'ZIMG {sym["zimg"]:x} -1',f'ZIM1 {sym["zimg0"]:x} -1',f'ENTRY {sym["zstart"]:x} -1',f'XX21 {sym["LHZ_C000"]:x} -1']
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
open(OUT+'zirq.txt','w').write(f"{sym['zirq']:x} {sym['zirq9']+12:x}\n")
