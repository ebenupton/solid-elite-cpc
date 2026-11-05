#!/usr/bin/env python3
"""Partition non-resident pieces into disc images to minimise swaps, from BBC transition counts.
part.py PIECES.json OUT.json CAP TRANS..."""
import json,sys,array,collections
ps=json.load(open(sys.argv[1])); out=sys.argv[2]; CAP=int(sys.argv[3]); N=len(ps)
W=collections.Counter()
for f in sys.argv[4:]:
    a=array.array('I'); a.frombytes(open(f,'rb').read()); assert len(a)==N*N
    for i,v in enumerate(a):
        if v:
            x,y=divmod(i,N)
            if x!=y: W[(min(x,y),max(x,y))]+=v
free=[i for i,p in enumerate(ps) if p['seg'] not in(0,1,2,-1)]
fs=set(free)
print('pieces',len(free),'bytes',sum(ps[i]['size'] for i in free),'edges',len(W),'total weight',sum(W.values()))
cl={i:i for i in free}; mem={i:[i] for i in free}; sz={i:ps[i]['size'] for i in free}
def f(x):
    while cl[x]!=x: cl[x]=cl[cl[x]]; x=cl[x]
    return x
for (a,b),w in sorted(W.items(),key=lambda e:-e[1]):
    if a not in fs or b not in fs: continue
    ra,rb=f(a),f(b)
    if ra!=rb and sz[ra]+sz[rb]<=CAP*0.6:
        cl[rb]=ra; mem[ra]+=mem.pop(rb); sz[ra]+=sz.pop(rb)
cs=sorted(mem,key=lambda r:-sz[r])
SEGS=[3,6,7,8]
bins={s:[] for s in SEGS}; fill={s:0 for s in SEGS}; where={}
cw=collections.Counter()
for (a,b),w in W.items():
    if a in fs and b in fs and f(a)!=f(b): cw[(f(a),f(b))]+=w; cw[(f(b),f(a))]+=w
for r in cs:
    best=None
    for s in SEGS:
        if fill[s]+sz[r]>CAP: continue
        g=sum(cw[(r,q)] for q in bins[s])
        k=(g,-fill[s])
        if best is None or k>best[0]: best=(k,s)
    if best is None: sys.exit(f'no room for cluster {sz[r]}')
    s=best[1]; bins[s].append(r); fill[s]+=sz[r]; where[r]=s
# refine: move single clusters while it helps
def cut():
    return sum(w for (a,b),w in W.items() if a in fs and b in fs and where[f(a)]!=where[f(b)])
print('fill',fill,'cut',cut())
for _ in range(6):
    moved=False
    for r in cs:
        s0=where[r]
        cur=sum(cw[(r,q)] for q in bins[s0] if q!=r)
        for s in SEGS:
            if s==s0 or fill[s]+sz[r]>CAP: continue
            g=sum(cw[(r,q)] for q in bins[s])
            if g>cur:
                bins[s0].remove(r); bins[s].append(r); fill[s0]-=sz[r]; fill[s]+=sz[r]; where[r]=s; moved=True; break
    if not moved: break
print('fill',fill,'cut',cut())
top=collections.Counter()
for (a,b),w in W.items():
    if a in fs and b in fs and where[f(a)]!=where[f(b)]: top[(ps[a]['first'],ps[b]['first'])]=w
print(top.most_common(14))
json.dump({ps[i]['first']:where[f(i)] for i in free if ps[i]['first']},open(out,'w'))
