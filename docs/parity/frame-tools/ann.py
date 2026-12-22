#!/usr/bin/env python3
# ann.py PROFDIR [iters] [listing]: annotate build/out/elite.lst with NOPs/iter and execs/iter from PROFDIR/prof.bin,
# profcnt.bin; writes PROFDIR/ann.txt (every line), PROFDIR/lab.tsv (per label), PROFDIR/ovr.tsv (per @ovr file)
import sys,re,array,collections,os
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
D=sys.argv[1]; IT=float(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2]!='-' else None
lst=sys.argv[3] if len(sys.argv)>3 else R+'build/out/elite.lst'
t=array.array('I'); t.frombytes(open(D+'/prof.bin','rb').read())
c=array.array('I'); c.frombytes(open(D+'/profcnt.bin','rb').read())
if IT is None:
    m=re.search(r'flight: (\d+) iters',open(D+'/prof.log',errors='replace').read()); IT=float(m[1])
seg=0; lab=None; ovr='?'
rx=re.compile(r'^\s*(\d+)\+?\s+([0-9A-F]{4})((?: [0-9A-F]{2})*)\s*(.*)$')
lines=open(lst,errors='replace').read().split('\n')
out=[]
for ln in lines:
    m=rx.match(ln)
    if not m: out.append((None,ln)); continue
    a=int(m[2],16); by=m[3].split(); src=m[4]
    mo=re.search(r'OUTPUT ".*/(seg|fix)(\d+)\.bin"',src)
    if mo: seg=int(mo[2]) if mo[1]=='seg' else None
    elif 'OUTPUT "' in src: seg=None
    mo=re.match(r'; @ovr (\S+?):',src)
    if mo: ovr=mo[1]
    mo=re.match(r'([A-Za-z_][A-Za-z0-9_]*):',src)
    if mo: lab=mo[1]
    if by and src and not ((0x4000<=a<0x8000 or a>=0xC000) and seg is None) and not re.match(r'\s*(DB|DW|DS|DEFB|DEFW|BYTE|WORD)\b',src):
        sg=seg if (0x4000<=a<0x8000 or a>=0xC000) else 0
        tk=sum(t[sg*65536+((a+o)&0xFFFF)] for o in range(len(by)))
        cn=c[sg*65536+a]
        out.append(((tk/4/IT,cn/IT,lab,ovr),ln))
    else: out.append((None,ln))
L=collections.Counter(); O=collections.Counter(); LO={}
with open(D+'/ann.txt','w') as f:
    for k,ln in out:
        if k and k[1]>0:
            f.write('%8.2f %7.3f | %s\n'%(k[0],k[1],ln)); L[k[2]]+=k[0]; O[k[3]]+=k[0]; LO[k[2]]=k[3]
        else: f.write('%8s %7s | %s\n'%('','',ln))
with open(D+'/lab.tsv','w') as f:
    for k,v in L.most_common(): f.write('%9.2f\t%s\t%s\n'%(v,k,LO[k]))
with open(D+'/ovr.tsv','w') as f:
    for k,v in O.most_common(): f.write('%9.2f\t%s\n'%(v,k))
print('total',sum(O.values()),'of',sum(t)/4/IT)
