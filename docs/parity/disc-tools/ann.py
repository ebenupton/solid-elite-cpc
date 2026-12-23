#!/usr/bin/env python3
# ann.py PROF PROFCNT NOPS_PER_ITER > annotated listing (lines with ticks): nops/iter, exec/iter
import sys,re,array,os
R=os.environ['ELITE_ROOT']
a=array.array('I'); a.frombytes(open(sys.argv[1],'rb').read())
c=array.array('I'); c.frombytes(open(sys.argv[2],'rb').read())
tot=sum(a); iters=tot/4/float(sys.argv[3])
cur=-1
for l in open(R+'build/out/elite.lst',errors='replace'):
    m=re.search(r'OUTPUT "(?:.*/)?(\w+)\.bin"',l)
    if m:
        n=m[1]; cur=int(n[3:]) if n.startswith('seg') else -1; continue
    m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s',l)
    if not m: continue
    pc=int(m[1],16)
    islab=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+([A-Za-z_][A-Za-z0-9_.]*):',l)
    mb=re.match(r'\s*\d+\+?\s+[0-9A-F]{4}\s+((?:[0-9A-F]{2} )+)',l)
    nb=len(mb[1].split()) if mb else 1
    if nb>4: nb=1
    if cur>=0: t=sum(a[cur*65536+pc+i] for i in range(nb)); n=c[cur*65536+pc]
    else: t=sum(a[s*65536+pc+i] for s in range(8) for i in range(nb)); n=sum(c[s*65536+pc] for s in range(8))
    if islab: print(f'{"":8s} {"":8s} {cur:2d} {l.rstrip()[:90]}'); continue
    if not re.match(r'\s*\d+\+?\s+[0-9A-F]{4}\s+[0-9A-F]{2}',l): continue
    print(f'{t/4/iters:8.2f} {n/iters:8.3f} {cur:2d} {l.rstrip()[:90]}')
