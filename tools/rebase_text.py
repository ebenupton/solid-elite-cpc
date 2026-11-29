#!/usr/bin/env python3
"""rebase_text.py TREE: rewrite the 6502 addresses in TREE's override sources (tools/ovr.py, tools/ovr.d/*.py,
src/rt.asm, tools/link.py, tools/link_tail.py, tools/x6z.py, tools/kzpart.py) from the old listing (ELITE_SHARED) to
the new one (NEW_SHARED), using NEW_SHARED/build/addrmap.json (rebase_map.py) and label names as a fallback.
Overrides whose replaced 6502 range changed (NEW_SHARED/build/ovrstat.json, rebase_ovr.py) become OX(...) calls (no-ops).
Prints what it could not resolve: tokens, and bare hex literals in &1F13-&BFFF that name no map (review by hand)."""
import os,sys,re,json,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import model
T=sys.argv[1].rstrip('/')+'/'
OLD=os.environ.get('ELITE_SHARED','/Users/ebenupton/elite_cpc/'); NEW=os.environ['NEW_SHARED']
amap=json.load(open(NEW+'build/addrmap.json'))
def ld(root):
    model.LST=root+'build/listing.txt'; model.SYM=root+'solid-elite-bbc-master/3-assembled-output/symbols.txt'
    return model.load()
Po=ld(OLD); Pn=ld(NEW)
# label fallback: (map, old addr) -> new addr of the same label name in the same map
lfb={}
for nm,v in Po.labels.items():
    nv=[(m,a) for m,a,_ in Pn.labels.get(nm,[])]
    for m,a,_ in v:
        c=[b for mm,b in nv if mm==m and b is not None]
        if a is not None and len(c)==1: lfb.setdefault((m,a),c[0])
MAPS='M|B4|B7c|B7|B5d|B5|A|B6|HZ'
unres=collections.Counter(); fb=collections.Counter()
def rm(mp,a,ctx):
    k=f'{mp}:{a:04X}'
    if k in amap: return int(amap[k].split(':')[1],16)
    if (mp,a) in lfb: fb[k]+=1; return lfb[(mp,a)]
    unres[(k,ctx)]+=1; return None
stat=json.load(open(NEW+'build/ovrstat.json'))
changed={(r['map'],r['start']) for r in stat if r['status']!='clean'}
files=['tools/ovr.py']+sorted('tools/ovr.d/'+f for f in os.listdir(T+'tools/ovr.d') if f.endswith('.py'))+['src/rt.asm','tools/link.py','tools/link_tail.py','tools/x6z.py','tools/kzpart.py']
bare=[]
def lds(p):
    d={}
    for k,v in re.findall(r"'([^']+)':(-?\d+)L?",open(p).read()): d.setdefault(k,int(v))
    return d
so=lds(OLD+'solid-elite-bbc-master/3-assembled-output/symbols.txt'); sn=lds(NEW+'solid-elite-bbc-master/3-assembled-output/symbols.txt')
byv=collections.defaultdict(set)
for k,v in so.items(): byv[v].add(k)
FMAP={'30':['B7','B7c'],'31':['B7','B7c'],'32':['B7','B7c'],'20':['B5','B5d','A'],'21':['B5','B5d','A'],'22':['B5','B5d','A'],
      '40':['M'],'43':['M'],'50':['B4'],'51':['B4'],'52':['B4'],'53':['B4'],'54':['B4'],'60':['B6','A'],'61':['B6','A'],'62':['B6','A']}
def bare_new(v,fn):
    names=byv.get(v,set()); nv={sn.get(x) for x in names}
    if names and len(nv)==1 and None not in nv: return nv.pop()
    ms=FMAP.get(fn[:2],[])
    c={amap[f'{m}:{v:04X}'] for m in ms if f'{m}:{v:04X}' in amap}
    if len(c)==1: return int(c.pop().split(':')[1],16)
    return None
nbare=collections.Counter()
for f in files:
    t=open(T+f).read(); fn=os.path.basename(f)
    # 1. O('map',0xS,0xE  -> disable changed ones
    def o_sub(m):
        mp=m[2]; s=int(m[3],16); e=int(m[4],16)
        name=m[1]
        ns=rm(mp,s,fn); ne=rm(mp,e,fn)
        if ns is None: ns=s
        if ne is None: ne=e
        return f"{name}('{mp}'\x00,0x{ns:04X}\x01,0x{ne:04X}\x01"
    t=re.sub(rf"\b(O|_patch|OV\.pop\(|OW)\(\s*'({MAPS})'\s*,\s*0x([0-9A-Fa-f]{{4}})\s*,\s*0x([0-9A-Fa-f]{{4}})",o_sub,t)
    # 2. 'map',0xA (lab, _o, single-address helpers) and ['map'].add/get(0xA) / at['map'][0xA]
    def one(m):
        mp=m[2]; a=int(m[3],16); n=rm(mp,a,fn)
        nm=amap.get(f'{mp}:{a:04X}',mp+':').split(':')[0] or mp
        pre=m[1].replace(f"'{mp}'",f"'{nm}'",1) if n is not None else m[1]
        return pre+(f'0x{n:04X}\x01' if n is not None else '0x'+m[3]+'\x01')
    t=re.sub(rf"('({MAPS})'\s*,\s*)0x([0-9A-Fa-f]{{4}})",one,t)
    t=re.sub(rf"(\['({MAPS})'\]\s*(?:\.add\(|\.get\(|\[)\s*)0x([0-9A-Fa-f]{{4}})",one,t)
    # 3. labels L<map>_XXXX / O<map>_XXXX (also inside thunk names)
    def lab(m):
        mp=m[2]; a=int(m[3],16); n=rm(mp,a,fn)
        if n is None: return m[0]
        nm=amap.get(f'{mp}:{a:04X}',mp+':').split(':')[0] or mp
        return f'{m[1]}{nm}_{n:04X}'
    t=re.sub(rf"(?<![A-Za-z0-9])([LO])({MAPS})_([0-9A-F]{{4}})(?![0-9A-F])",lab,t)
    t=re.sub(rf"(?<=_)([LO])({MAPS})_([0-9A-F]{{4}})(?![0-9A-F])",lab,t)
    def bsub(m):
        v=int(m[1],16)
        if not 0x1F13<=v<0xC000: return m[0]
        n=bare_new(v,fn)
        if n is None: return m[0]
        nbare['same' if n==v else 'remapped']+=1
        return f'0x{n:04X}\x01'
    if not f.startswith('tools/x6z') and not f.startswith('tools/link') and not f.startswith('tools/kzpart'):
        t=re.sub(r"(?<![\w'])0x([0-9A-Fa-f]{4})(?![0-9A-Fa-f\x01])",bsub,t)
    t=t.replace('\x00','')
    open(T+f,'w').write(t.replace('\x01',''))
    for i,l in enumerate(t.split('\n'),1):
        for m in re.finditer(r"(?<![\w'])0x([0-9A-Fa-f]{4})\b",l):
            v=int(m[1],16)
            if 0x1F13<=v<0xC000 and not l[m.end():m.end()+1]=='\x01' and not re.search(rf"'({MAPS})'\s*,\s*0x{m[1]}|\['({MAPS})'\]",l):
                bare.append(f'{f}:{i}: {l.strip()[:110]}')
off=[]
for r in stat:
    if r['status']=='clean': continue
    n=rm(r['map'],r['start'],'offlist'); off.append([r['map'],n if n is not None else r['start'],r['file'],r['line'],r['status'],f"{r['start']:04X}-{r['end']:04X}"])
json.dump(off,open(T+'build/rebase_candidates.json','w'),indent=0)   # overrides over changed 6502: review each
if not os.path.exists(T+'tools/rebase_off.json'): open(T+'tools/rebase_off.json','w').write('[]\n')
print('disabled overrides',len(off))
print('label-name fallbacks',len(fb)); print('unresolved',len(unres))
for (k,c),n in sorted(unres.items()): print('  UNRES',k,c,n)
print('bare hex literals unresolved',len(bare),dict(nbare))
open(T+'build/rebase_bare.txt','w').write('\n'.join(bare)+'\n')
