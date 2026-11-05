#!/usr/bin/env python3
"""Attribute image swaps in a gate log to the far target (labels from elite.lst)."""
import re,collections,sys
L=open(sys.argv[1],errors='replace').read().split('\n')
lst=open('/Users/ebenupton/elite_cpc/build/out/elite.lst',errors='replace').read().split('\n')
sym={};seg=None
for l in lst:
    m=re.search(r'OUTPUT ".*/(\w+)\.bin"',l)
    if m: seg=m[1]
    m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+(L[A-Za-z0-9]+_[0-9A-F]{4}):',l)
    if m: sym.setdefault((seg,int(m[1],16)),m[2])
c=collections.Counter()
for l in L:
    m=re.match(r'IMAGE (\d) -> (\d).*hl=(\w+)',l)
    if not m: continue
    a=int(m[3],16); sg={0:'seg3',1:'seg6',2:'seg7',3:'seg8'}[int(m[2])]
    c[(m[1],m[2],sym.get((sg,a)) or sym.get(('seg3',a)) or hex(a))]+=1
for k,v in c.most_common(int(sys.argv[2]) if len(sys.argv)>2 else 24): print(v,k)
