#!/usr/bin/env python3
"""Anneal the non-resident pieces into K images. part2.py PIECES OUT CAP K TRANS..."""
import json,sys,array,collections,random,math
ps=json.load(open(sys.argv[1])); out=sys.argv[2]; CAP=int(sys.argv[3]); K=int(sys.argv[4]); N=len(ps)
W=collections.Counter()
for f in sys.argv[5:]:
    a=array.array('I'); a.frombytes(open(f,'rb').read())
    for i,v in enumerate(a):
        if v:
            x,y=divmod(i,N)
            if x!=y: W[(min(x,y),max(x,y))]+=v
free=[i for i,p in enumerate(ps) if p['seg'] not in(0,1,2,-1)]
fs=set(free)
adj=collections.defaultdict(list)
for (a,b),w in W.items():
    if a in fs and b in fs: adj[a].append((b,w)); adj[b].append((a,w))
act=[i for i in free if adj[i]]
print('active bytes',sum(ps[i]['size'] for i in act),'idle',sum(ps[i]['size'] for i in free if not adj[i]))
best=None
for seed in range(4):
    random.seed(seed)
    img={}; fill=[0]*K
    for i in sorted(act,key=lambda i:-ps[i]['size']):
        k=min(range(K),key=lambda k:fill[k]); img[i]=k; fill[k]+=ps[i]['size']
    cut=sum(w for (a,b),w in W.items() if a in img and b in img and img[a]!=img[b])
    T=3000.0
    for it in range(1500000):
        i=random.choice(act); k=random.randrange(K); s=ps[i]['size']; o=img[i]
        if k==o or fill[k]+s>CAP: continue
        d=0
        for j,w in adj[i]:
            if j in img:
                if img[j]==o: d+=w
                elif img[j]==k: d-=w
        if d<=0 or random.random()<math.exp(-d/T):
            img[i]=k; fill[o]-=s; fill[k]+=s; cut+=d
        T=max(0.05,T*0.999993)
    print(seed,'cut',cut,fill)
    if best is None or cut<best[0]: best=(cut,dict(img),fill[:])
cut,img,fill=best
top=sorted(((w,ps[a]['first'],ps[b]['first']) for (a,b),w in W.items() if a in img and b in img and img[a]!=img[b]),reverse=True)[:12]
print(cut,top)
SEGS=[3,6,7,8]
json.dump({ps[i]['first']:SEGS[k] for i,k in img.items() if ps[i]['first']},open(out,'w'))
