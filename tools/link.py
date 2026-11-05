#!/usr/bin/env python3
"""Phase-1 driver: generate, place, write one sjasmplus file, assemble."""
import sys,subprocess,re,os
sys.argv=['x6z']
exec(open('/Users/ebenupton/elite_cpc/tools/x6z.py').read().split("if __name__=='__main__':")[0]) if False else None
from x6z import *
import x6z
exec(open(ROOT+'tools/ovr.py').read())
print('liveness',liveness())
stack_audit()
_u={x for x,d,e in stack_pops}
for x in sorted(_u):
    if items[x].op=='PLA' and items[x+1].op=='PLA' and x+1 in _u and x not in DROP2:
        DROP1.add(x); DROP2.add(x+1)
print('drops',len(DROP1))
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
for mp in ORDER:
    for c in allc[mp]: c.size=sum(lsize(l) for l in c.lines)
code=[c for mp in ORDER for c in allc[mp] if c.kind=='code']
data=[c for mp in ORDER for c in allc[mp] if c.kind=='data']
print('code bytes',sum(c.size for c in code),'data bytes',sum(c.size for c in data),'chunks',len(code),len(data))
big=sorted(data,key=lambda c:-c.size)[:14]
print([(c.mp,hex(c.addr),c.size) for c in big])
# ---- segments
CAP=12400
def split(c):
    out=[];cur=[];sz=0
    L=c.lines
    for n,l in enumerate(L):
        cur.append(l); sz+=lsize(l)
        t=l.strip()
        safe=(t=='RET' or t.startswith('@J  ') or (t.startswith('JP ') and ',' not in t)) and n+1<len(L) and L[n+1].endswith(':')
        if safe and sz>=2000:
            d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d); cur=[];sz=0
    if cur:
        d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d)
    return out
GROUPS=[['M','B4'],['B7c'],['B7'],['B5','B5d','A'],['B6']]
CAP=15000
pieces=[];segs=[];fill=[]
for grp in GROUPS:
    segs.append([]);fill.append(0)
    for c in code:
        if c.mp not in grp: continue
        for p in split(c):
            if fill[-1]+p.size>(15950 if grp==['B5'] else CAP): segs.append([]);fill.append(0)
            segs[-1].append(p);fill[-1]+=p.size;p.seg=len(segs)-1;pieces.append(p)
print('segs',fill)
LRE=re.compile(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ)_[0-9A-F]{4})\b')
owner_of={}
for p in pieces:
    for l in p.lines:
        if l.endswith(':'): owner_of[l[:-1]]=p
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
            if o.kind=='data': o.users.add(p.seg)
            elif m[0]=='O' and o.seg!=p.seg: W(f'SMC cross seg {m} written from seg {p.seg} target seg {o.seg}')
for c in data:
    for l in c.lines:
        for m in LRE.findall(l):
            o=owner_of.get(m)
            if o is not None and o.kind=='data' and o is not c: o.users.add(-1)
fixed=[];segdata=[[] for _ in segs]
for c in data:
    for a,n,nm in rg:
        if a>=LOWTOP and c.mp=='M' and any(l.endswith(':') and l.startswith('LM_') and a<=int(l[3:7],16)<a+n for l in c.lines): c.users.add(-1)
for c in data:
    if len(c.users)==1 and -1 not in c.users and fill[list(c.users)[0]]+c.size<16050:
        s_=list(c.users)[0]; segdata[s_].append(c); c.seg=s_; fill[s_]+=c.size
    else: fixed.append(c); c.seg=None
print('fixed data',sum(c.size for c in fixed),'segs',fill)
for c in sorted(fixed,key=lambda c:-c.size)[:16]: print('  ',c.mp,hex(c.addr),c.size,sorted(c.users))
print('nouser',sum(c.size for c in fixed if not c.users))

AREAS=[[0x8000,0xBF80,[]],[0x2F40,0x3C00,[]],[0x0200,0x0400,[]],[0x0D00,0x0E00,[]],[0x2C00,0x2F40,[]]]
for A_ in AREAS: A_.append(A_[0])
def isal(c): return c.size>=200 or (c.addr&255)==0 or (c.mp in('B5','B5d','A') and c.size>=8)
free=[[A_[0],A_[1],A_] for A_ in AREAS[:4]]
def place(c):
    for f in free:
        lo,hi,A_=f
        st=lo+((c.addr-lo)&255) if isal(c) else lo
        if st+c.size<=hi:
            A_[2].append((st,c))
            free.remove(f)
            if st>lo: free.append([lo,st,A_])
            if st+c.size<hi: free.append([st+c.size,hi,A_])
            free.sort(key=lambda x:(x[1]-x[0]))
            return True
    return False
fixed.sort(key=lambda c:(-(isal(c)),-c.size))
for c in fixed:
    if c.mp=='M' and c.addr==0x2C00:
        AREAS[4][2].append((0x2C00,c)); continue
    if not place(c): print('NO ROOM',c.mp,hex(c.addr),c.size)
for A_ in AREAS: A_[2].sort(key=lambda x:x[0])
print('free',sum(f[1]-f[0] for f in free))
far=set()
def far_of(t,src):
    o=owner_of.get(t)
    if o is None: W(f'undefined target {t}'); return t
    if o.seg is None or o.seg==src: return t
    far.add(t); return 'F_'+t
cnt=[0]
def conv(lines,src):
    out=[]
    skip=[False]
    for li,l in enumerate(lines):
        if skip[0]: skip[0]=False; continue
        if l.startswith('@J'):
            p=l.split()
            t=p[-1]; cond=p[1] if len(p)==3 else None
            f=far_of(t,src)
            if f==t:
                out.append(f'  JP {cond},{t}' if cond else f'  JP {t}')
            else:
                if cond:
                    inv={'Z':'NZ','NZ':'Z','C':'NC','NC':'C','M':'P','P':'M','PO':'PE','PE':'PO'}[cond]
                    cnt[0]+=1; k=f'zs_{cnt[0]}'
                    out+= [f'  JP {inv},{k}',f'  CALL {f}','  RET',f'{k}:']
                else: out+=[f'  CALL {f}','  RET']
        elif l.startswith('@C'):
            t=l.split()[1]; out.append(f'  CALL {far_of(t,src)}')
        elif not ' EQU ' in l and (re.match(r'\s*LD \(.*\),A$',l) or re.search(r'\bO[A-Za-z0-9]+_[0-9A-F]{4}',l)) and any((owner_of.get(m) is not None and owner_of[m].seg!=src and owner_of[m].seg is not None and owner_of[m].kind=='code') for m in LRE.findall(l)):
            m_=[m for m in LRE.findall(l) if owner_of.get(m) is not None and owner_of[m].kind=='code'][0]; sb=0xC0|(owner_of[m_].seg<<3)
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
OUT=ROOT+'build/out/'
os.makedirs(OUT,exist_ok=True)
for f in os.listdir(OUT): os.remove(OUT+f)
body=[]
loadmap=[]
for k,sg in enumerate(segs):
    body.append(f' OUTPUT "{OUT}seg{k}.bin"\n ORG 0xC000')
    for p in sg: body+=conv(p.lines,k)
    for c in segdata[k]:
        if isal(c): body.append(f' DS ({c.addr}-$)&255,0')
        body+=conv(c.lines,k)
    body.append(' ASSERT $<=0x10000')
    loadmap.append(f'seg{k}.bin {4+4*k+3} 0')
bodyA=[]
for n_,A_ in enumerate(AREAS):
    body.append(f' OUTPUT "{OUT}fix{n_}.bin"\n ORG {A_[0]}')
    for st,c in A_[2]:
        body.append(f' DS {st}-$,0'); body+=conv(c.lines,-1)
    loadmap.append(f'fix{n_}.bin {2 if A_[0]>=0x8000 else 0} {A_[0]&0x3FFF}')
rt=open(ROOT+'src/rt.asm').read()
_r=json.load(open(SNAPDIR+'init.regs.json'))
rt=rt.replace("    LD BC,0\n    LD DE,0\n    JP ztt170",f"    LD BC,{_r['x']}\n    LD DE,{_r['y']}\n    LD A,{_r['a']}\n    JP ztt170")
def Lb(mp,a): return f'L{mp}_{a:04X}'
eq=[('zhvsync',far_of(Lb('M',0x2618),-99)),('zsoint',far_of(Lb('M',0x2A24),-99)),('ztt170',far_of(Lb('B7c',0x930F),-99))]
zv=f'zvscan1 EQU {Lb("M",0x2B0A)}\n'
thunks=[]
segbits=lambda k:0xC0|(k<<3)
for t in sorted(far):
    o=owner_of[t]
    thunks+= [f'F_{t}:',f'  LD HL,{t}',f'  JP zfarS{o.seg}']
for k in range(len(segs)): thunks+=[f'zfarS{k}:',"  EX AF,AF'",f'  LD A,{segbits(k)}','  JP zfar_common']
acc=json.load(open(SNAPDIR+'init.regs.json'))['acccon']
rtA=[f' OUTPUT "{OUT}rt.bin"\n ORG 0x1F13']+[f'{a} EQU {b}' for a,b in eq]+[zv,rt]+thunks+[
 f'zaccv: DB {acc}','zseg: DB 0xC0','zscr: DB 1','zt0: DB 0','zfnew: DB 0','zspsave: DW zstack','zfws: DB 0','zswap: DS 256','OM_3EBC: DB 65']+[f'{x}: DW 0' for x in sorted(RUNO)]
imt=[f' OUTPUT "{OUT}im.bin"\n ORG 0x3E00','zimtab: DS 257,0x3F',' DS 0x3F3F-$,0','  JP zirq']
loadmap.append('rt.bin 0 7955')
loadmap.append('im.bin 0 15872')
print('thunks',len(far))
src='\n'.join(rtA+bodyA+imt+body)
src=src.replace('zstack','0x3E00')
open(OUT+'elite.asm','w').write(src+'\n')
open(OUT+'loadmap.txt','w').write('\n'.join(loadmap)+'\n')
r=subprocess.run(['/Users/ebenupton/lander_cpc/tools/bin/sjasmplus','--nologo','--msg=war','--sym='+OUT+'elite.sym','--lst='+OUT+'elite.lst',OUT+'elite.asm'],capture_output=True,text=True)
print((r.stdout+r.stderr)[-900:])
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
H=[hk('RDK','LB4_B753'),hk('DKS5','LB4_B73B'),hk('NOISE','LM_29CE'),hk('LL5',alt),hk('MLOOP','LB4_A206'),hk('TT100','LB4_A0CC'),hk('QU5','LB7c_9335'),hk('BAY','LB7c_936A'),hk('MT26','LB7c_949E'),hk('SOPR','LM_2A91'),hk('IKNS','LB4_B6A0'),f'ENTRY {sym["zstart"]:x} -1']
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
