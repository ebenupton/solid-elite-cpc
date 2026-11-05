import json,sys,collections,bisect
from listing import *
P=json.load(open(R+'6-harness/work/profile.json'))
scen=sys.argv[1] if len(sys.argv)>1 else 'flight'
pcs=P['scenarios'][scen]['pcs']; tot=sum(pcs.values())
items=parse()
# landmark line numbers from earlier grep => mapping
marks=[(0,'M'),(7335,'B4'),(16909,'B7'),(28435,'HZ'),(40827,'B5'),(47745,'B7'),(50586,'A'),(52620,'B6'),(61455,'X')]
# walk: assign each instr a mapping by address range + order: collect labels per mapping
labs=collections.defaultdict(list)
cur=None
def mp(line,addr):
    if addr<0x8000: return 'M'
    k=[m for l,m in marks if l<=line][-1]
    return k
pend=[]
for it in items:
    if it[0]=='L': pend.append(it[2]); continue
    if pend:
        m=mp(it[1],it[2]); m={'B7c':'B7'}.get(m,m)
        for p in pend: labs[m].append((it[2],p))
        pend=[]
for k in labs: labs[k].sort()
agg=collections.Counter(); cnt=collections.Counter()
for k,v in pcs.items():
    m,a=k.split(':'); a=int(a,16) if not a.isdigit() or True else int(a)
    L=labs.get(m,[]); i=bisect.bisect_right(L,(a,'~'))-1
    name=(m+':'+L[i][1]) if i>=0 else k
    agg[name]+=v; cnt[name]+=1
c=0
N=int(sys.argv[2]) if len(sys.argv)>2 else 70
for n,v in agg.most_common(N):
    c+=v; print(f'{n:28s} {100*v/tot:6.2f}% cum {100*c/tot:6.2f}%  pcs {cnt[n]}')
print(len(agg))
