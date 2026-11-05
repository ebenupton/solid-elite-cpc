#!/usr/bin/env python3
import struct,sys,collections,re,bisect,array
sys.path.insert(0,'/Users/ebenupton/elite_cpc/tools')
import tr
a=array.array('I'); a.frombytes(open(sys.argv[1] if len(sys.argv)>1 else '/tmp/prof.bin','rb').read())
tot=sum(a)
print('total ticks',tot)
# per 6502 label: nearest z80 label then strip to label name, group by file-level symbol from model
from model import load
P=load()
names=collections.defaultdict(dict)
lst=sorted((x[1],x[0],n) for n,v in P.labels.items() for x in [(m,a_) for m,a_,_ in v] if x[1] is not None)
bymap=collections.defaultdict(list)
for n,v in P.labels.items():
    for m,a_,_ in v:
        if a_ is not None: bymap[m].append((a_,n))
for k in bymap: bymap[k].sort()
agg=collections.Counter(); bmap=collections.Counter()
for seg in range(8):
    for pc in range(65536):
        v=a[seg*65536+pc]
        if not v: continue
        nm=tr.nm(pc,{0:1,1:4,2:5,3:6,5:0xC}.get(seg,1))
        m=re.match(r'L(M|B4|B7c|B7|B5d|B5|A|B6|HZ)_([0-9A-F]{4})',nm)
        if m:
            mp=m[1];ad=int(m[2],16)
            L=bymap[mp]; i=bisect.bisect_right(L,(ad,'~'))-1
            agg[mp+':'+(L[i][1] if i>=0 else hex(ad))]+=v; bmap[mp]+=v
        else:
            agg[nm.split('+')[0]]+=v; bmap['rt']+=v
c=0
N=int(sys.argv[2]) if len(sys.argv)>2 else 60
for k,v in agg.most_common(N):
    c+=v; print(f'{k:26s} {100*v/tot:6.2f}% cum {100*c/tot:6.2f}%')
print({k:round(100*v/tot,1) for k,v in bmap.most_common()})
