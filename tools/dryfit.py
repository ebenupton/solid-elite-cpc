# dry run of the 128K fit, using link.py's state
import json,re,sys
src=open('link.py').read()
i=src.index('# ---- segments')
exec(src[:i])
hot=json.load(open(ROOT+'build/hot.json'))
def split2(c):
    out=[];cur=[];sz=0;L=c.lines
    for n,l in enumerate(L):
        cur.append(l); sz+=lsize(l); t=l.strip()
        safe=(t=='RET' or t.startswith('@J  ') or (t.startswith('JP ') and ',' not in t)) and n+1<len(L) and L[n+1].endswith(':')
        if safe:
            d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d); cur=[];sz=0
    if cur:
        d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d)
    return out
P2=[p for c in code for p in split2(c)]
tot=sum(p.size for p in P2)
LRE2=re.compile(r'L(?:M|B4|B7c|B7|B5d|B5|A|B6)_([0-9A-F]{4}):')
for p in P2:
    p.t=0
    for l in p.lines:
        m=LRE2.match(l)
        if m: p.t+=hot.get(f'{int(m[1],16):x}',0)
    p.scr=any('zxl' in l or 'zrl' in l or 'zrh' in l for l in p.lines)
print('pieces',len(P2),'code',tot,'data',sum(c.size for c in data))
print('screen pieces',sum(1 for p in P2 if p.scr),sum(p.size for p in P2 if p.scr))
print('never run (bytes)',sum(p.size for p in P2 if p.t==0))
T=sum(p.t for p in P2)
s=sorted(P2,key=lambda p:-p.t/max(p.size,1))
c=0;b=0
for p in s:
    c+=p.t;b+=p.size
    for q in (.9,.95,.99,.999):
        if c-p.t<q*T<=c: print(f'{q*100:.1f}% of ticks in {b} bytes')
import collections
m=collections.Counter()
for p in P2:
    if p.t==0: m[p.mp]+=p.size
print('never-run by map',m.most_common())
PR=json.load(open(SHARED+'solid-elite-bbc-master/6-harness/work/profile.json'))['scenarios']
fl=PR['flight']['pcs']; ot=PR['other']['pcs']
def keymap(d):
    o=collections.Counter()
    for k,v in d.items():
        mp,a=k.split(':'); o[(mp,int(a,16))]+=v
    return o
F=keymap(fl);O_=keymap(ot)
agg=collections.Counter()
for p in P2:
    f=o=0
    for l in p.lines:
        m=LRE2.match(l)
        if m:
            a=int(m[1],16); pm={'B5d':'B5','B7c':'B7'}.get(p.mp,p.mp)
            f+=F.get((pm,a),0); o+=O_.get((pm,a),0)
    p.f=f;p.o=o
    k='both' if f and o else 'flight-only' if f else 'docked-only' if o else 'neither'
    agg[k]+=p.size
print(agg)
agg2=collections.Counter()
for p in P2:
    if p.f==0 and p.o>=0: agg2[p.mp]+=p.size
print('not-in-flight by map',agg2.most_common())
