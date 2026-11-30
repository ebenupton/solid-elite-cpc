from x6z import *
import collections,bisect
# pointer-based screen access: (SC),Y (&0A), (P+2)(&0E), RZ_PA (&10?) etc.
bymap=collections.defaultdict(list)
for n,v in P.labels.items():
    for m,a_,_ in v:
        if a_ is not None: bymap[m].append((a_,n))
for k in bymap: bymap[k].sort()
def rn(it):
    L=bymap[it.map]; i=bisect.bisect_right(L,(it.addr,'~'))-1
    return L[i][1] if i>=0 else '?'
print({k:hex(P.sym[k]) for k in('SC','P') if k in P.sym}, [ (n,P.cval(n,10**9)) for n in('RZ_PA','RZ_PB','RZ_PP')])
c=collections.Counter();rt=collections.defaultdict(collections.Counter)
for it in items:
    if it.kind!='I': continue
    if it.mode in('indy','ind'):
        v=it.val
        if v in(0x0A,0x0E,0x10,0x12,0x14,0x0C):
            c[(it.map,v)]+=1; rt[(it.map,v)][rn(it)]+=1
    elif it.mode in('abs','absx','absy') and it.val is not None and 0x4000<=it.val<0x7E00:
        c[(it.map,'abs')]+=1; rt[(it.map,'abs')][rn(it)]+=1
for k,v in sorted(c.items(),key=str): print(k,v,list(rt[k].most_common(40)))
