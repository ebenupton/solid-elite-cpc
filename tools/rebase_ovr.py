import json,re,sys,os,collections
sys.path.insert(0,'.'); import model
NEW=os.environ['NEW_SHARED']
amap=json.load(open(NEW+'build/addrmap.json'))
Po=model.load()
byaddr=collections.defaultdict(dict)
for i in Po.items: byaddr[i.map][i.addr]=i
ovs=set()
for l in open(os.environ.get('OVR_ASM','/Users/ebenupton/elite_cpc/build/out/elite.asm')):
    m=re.match(r'; @ovr (\S+):(\d+) (\w+):([0-9A-F]+)-([0-9A-F]+)',l)
    if m: ovs.add((m[1],int(m[2]),m[3],int(m[4],16),int(m[5],16)))
res=[]; st=collections.Counter()
for f,ln,mp,s,e in sorted(ovs):
    its=[i for a,i in byaddr[mp].items() if s<=a<e]
    its.sort(key=lambda i:i.addr)
    miss=[i for i in its if f'{mp}:{i.addr:04X}' not in amap]
    ns=amap.get(f'{mp}:{s:04X}'); ne=amap.get(f'{mp}:{e:04X}')
    ok=not miss and ns and ne
    if ok:
        # contiguity: new addresses increasing and span equal
        nsa=int(ns.split(':')[1],16); nea=int(ne.split(':')[1],16)
        ok = (nea-nsa)==(e-s)
    stat='clean' if ok else ('changed' if miss else 'moved')
    st[stat]+=1
    res.append(dict(file=f,line=ln,map=mp,start=s,end=e,new_start=ns,new_end=ne,status=stat,n=len(its),missing=len(miss),
        miss_src=sorted(set(f'{i.file}:{i.srcline}' for i in miss))[:6]))
json.dump(res,open(NEW+'build/ovrstat.json','w'),indent=0)
print(st, len(res))
for r in res:
    if r['status']!='clean': print(r['status'],r['file'],r['line'],f"{r['map']}:{r['start']:04X}-{r['end']:04X}",r['n'],r['missing'],r['miss_src'][:2])
