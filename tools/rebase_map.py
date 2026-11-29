#!/usr/bin/env python3
"""rebase_map.py: align the 6502 items of the current reference listing (ELITE_SHARED, default the main tree) with a
new one (NEW_SHARED, e.g. /Users/ebenupton/elite_cpc_up/) by source text, per map.  Writes NEW_SHARED/build/addrmap.json:
{"MAP:XXXX": "MAP:YYYY"} for every old item start (and byte inside an unchanged item) whose item is unchanged,
and NEW_SHARED/build/ovrstat.json: per override O(map,start,end) (from tools/ovr.py and tools/ovr.d) whether the
range it replaces is unchanged (same items, contiguous, same end) and its new range."""
import os,sys,json,re,difflib,collections,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import model
OLD=os.environ.get('ELITE_SHARED','/Users/ebenupton/elite_cpc/'); NEW=os.environ['NEW_SHARED']
def ld(root):
    model.LST=root+'build/listing.txt'; model.SYM=root+'solid-elite-bbc-master/3-assembled-output/symbols.txt'
    return model.load()
Po=ld(OLD); Pn=ld(NEW)
def nf(f): return re.sub(r'3-assembled-output/(elite-source|gfx-light)-\w+\.asm',r'\1',f or '')
def key(it): return (nf(it.file),(it.text or '').strip(),it.kind,it.op,len(it.bytes) if it.kind=='I' else None)
amap={}; imap={}
for mp in sorted(set(i.map for i in Po.items)):
    a=[i for i in Po.items if i.map==mp]; b=[i for i in Pn.items if i.map==mp]
    sm=difflib.SequenceMatcher(None,[key(i) for i in a],[key(i) for i in b],autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            x=a[blk.a+k]; y=b[blk.b+k]; imap[x.idx]=y.idx
            for o in range(max(1,len(x.bytes))):
                amap[f'{mp}:{x.addr+o:04X}']=f'{mp}:{y.addr+o:04X}'
    print(mp,len(a),len(b),'matched',sum(1 for i in a if i.idx in imap))
# second pass: blocks that moved (within or across maps), matched by unique windows of W keys among the leftovers
W=3
ro=[i for i in Po.items if i.idx not in imap]; mn=set(imap.values()); rn=[i for i in Pn.items if i.idx not in mn]
kn=[key(i)+(i.map[:2] if False else '',) for i in rn]; ko=[key(i)+('',) for i in ro]
idx=collections.defaultdict(list)
for q in range(len(rn)-W+1): idx[tuple(kn[q:q+W])].append(q)
used=set(); p=0; moved=0
while p<len(ro)-W+1:
    c=[q for q in idx.get(tuple(ko[p:p+W]),[]) if q not in used]
    if len(c)!=1: p+=1; continue
    q=c[0]; n=0
    while p+n<len(ro) and q+n<len(rn) and ko[p+n]==kn[q+n] and (q+n) not in used and (n==0 or ro[p+n].idx==ro[p+n-1].idx+1):
        x=ro[p+n]; y=rn[q+n]; imap[x.idx]=y.idx; used.add(q+n)
        if x.map==y.map:
            for o in range(max(1,len(x.bytes))): amap[f'{x.map}:{x.addr+o:04X}']=f'{y.map}:{y.addr+o:04X}'
        else:
            for o in range(max(1,len(x.bytes))): amap[f'{x.map}:{x.addr+o:04X}']=f'{y.map}:{y.addr+o:04X}'
        n+=1; moved+=1
    p+=max(n,1)
print('second pass matched',moved)
# overrides
OV=[]
def O(mp,a,b,t=''):
    f=sys._getframe(1); OV.append((mp,a,b,os.path.basename(f.f_code.co_filename),f.f_lineno))
src=[os.path.dirname(os.path.abspath(__file__))+'/ovr.py']+sorted(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/ovr.d/*.py'))
at=collections.defaultdict(dict)
for i in Po.items: at[i.map][i.addr]=i
print(len(OV),'(overrides recorded by link.py ovr.json if present)')
json.dump(amap,open(NEW+'build/addrmap.json','w'))
json.dump({str(k):v for k,v in imap.items()},open(NEW+'build/itemmap.json','w'))
