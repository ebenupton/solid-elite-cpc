#!/usr/bin/env python3
# attr.py PROF [N]: attribute profile ticks to 6502 map:routine using the last L<map>_ label before each PC
# (so native overrides count against the routine they replace); runtime code counts as rt:name.
import sys,re,bisect,array,collections,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import tr
from model import load
a=array.array('I'); a.frombytes(open(sys.argv[1],'rb').read()); tot=sum(a)
N=int(sys.argv[2]) if len(sys.argv)>2 else 60
P=load()
bymap=collections.defaultdict(list)
for n,v in P.labels.items():
    for m,a_,_ in v:
        if a_ is not None: bymap[m].append((a_,n))
for k in bymap: bymap[k].sort()
own={}
for seg,t in tr.T.items():
    cur=None; L=[]
    for ad,n in t:
        m=re.match(r'L(M|B4|B7c|B7|B5d|B5|A|B6|HZ)_([0-9A-F]{4})$',n)
        if m:
            mp=m[1]; x=int(m[2],16); B=bymap[mp]; i=bisect.bisect_right(B,(x,'~'))-1
            cur=mp+':'+(B[i][1] if i>=0 else hex(x))
        elif re.match(r'(z|F_|T\d|O)',n) and cur is None: pass
        L.append((ad,cur if cur else 'rt:'+n, n))
    own[seg]=L
agg=collections.Counter(); bm=collections.Counter()
for seg in range(8):
    for pc in range(65536):
        v=a[seg*65536+pc]
        if not v: continue
        s=seg if pc>=0xC000 else -1
        L=own.get(s,[]); i=bisect.bisect_right(L,(pc,'~~','~'))-1
        k=L[i][1] if i>=0 else '?'
        # runtime helpers called from anywhere: name them
        if i>=0 and not k.startswith('rt:') and re.match(r'z(jphl|xl|acc|far|irq|drop)',L[i][2]): k='rt:'+L[i][2]
        agg[k]+=v; bm[k.split(':')[0]]+=v
c=0
for k,v in agg.most_common(N):
    c+=v; print(f'{k:34s}{100*v/tot:6.2f}% cum {100*c/tot:6.2f}%')
print({k:round(100*v/tot,1) for k,v in bm.most_common()})
