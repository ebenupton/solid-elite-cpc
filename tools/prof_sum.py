import json,re,sys,collections
R='/Users/ebenupton/elite_cpc/solid-elite-bbc-master/'
P=json.load(open(R+'6-harness/work/profile.json'))
print(list(P.keys())[:12])
sc=P.get('scenarios',P)
print(list(sc.keys())[:12])
fl=sc['flight']; print({k:(v if not isinstance(v,(dict,list)) else type(v).__name__+str(len(v))) for k,v in fl.items()})
pcs=fl.get('pcs') or fl.get('cycles')
tot=sum(pcs.values()); print('total',tot)
print(collections.Counter(k.split(':')[0] for k in pcs))
agg=collections.Counter()
for k,v in pcs.items(): agg[k.split(':')[0]]+=v
for k,v in agg.most_common(): print(k,v,'%.1f%%'%(100*v/tot))
s=sorted(pcs.values(),reverse=True); c=0
for i,v in enumerate(s):
    c+=v
    if i+1 in(100,250,500,1000,2000,3000,4000,6000,8000,10000,len(s)): print(i+1,'instrs: %.1f%%'%(100*c/tot))
