#!/usr/bin/env python3
"""mkhot.py PROF: per-6502-address ticks from a cpce profile, using this build's lmap -> build/hot.json"""
import array,json,sys,os,bisect,collections
R=os.environ.get('ELITE_ROOT','/Users/ebenupton/elite_cpc/')
a=array.array('I'); a.frombytes(open(sys.argv[1],'rb').read())
lm=collections.defaultdict(list)
for l in open(R+'build/out/lmap.txt'):
    z,s,b,v=l.split(); z=int(z,16); s=int(s); lm[s if z>=0xC000 else -1].append((z,int(b,16)))
for k in lm: lm[k].sort()
hot=collections.Counter()
for seg in range(8):
    for pc in range(65536):
        v=a[seg*65536+pc]
        if not v: continue
        L=lm[seg if pc>=0xC000 else -1]
        i=bisect.bisect_right(L,(pc,1<<30))-1
        if i>=0: hot[L[i][1]]+=v
json.dump({f'{k:x}':v for k,v in hot.items()},open(R+'build/hot.json','w'))
print(len(hot),sum(hot.values()))
