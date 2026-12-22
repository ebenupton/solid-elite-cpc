#!/usr/bin/env python3
# ann.py [label-regex]: NOPs/iter and executions/iter per label from build/prof.bin, build/profcnt.bin (PROFFLIGHT=1)
import sys,os,re,array,collections
R=os.environ.get('ELITE_ROOT') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
os.environ['ELITE_ROOT']=R
sys.path.insert(0,R+'tools')
import tr
for _k in tr.T: tr.T[_k]=[x for x in tr.T[_k] if not re.match(r"(zq[SE]\d|zj\d|kzg\d|kzt\d|zb[xc][SE]|zfc[SE])",x[1])]
IT=float(os.environ.get('IT','9937'))
P=os.environ.get('PROFDIR',R+'build/')
a=array.array('I'); a.frombytes(open(P+'prof.bin','rb').read())
c=array.array('I'); c.frombytes(open(P+'profcnt.bin','rb').read())
pat=re.compile(sys.argv[1]) if len(sys.argv)>1 else None
agg=collections.Counter(); ex=collections.Counter(); det=[]
for seg in range(8):
    b=seg*65536
    for pc in range(65536):
        v=a[b+pc]; n=c[b+pc]
        if not v and not n: continue
        nm=tr.nm(pc,seg<<3); l=nm.split('+')[0]
        agg[l]+=v; ex[l]=max(ex[l],n)
        if pat and pat.match(l): det.append((seg,pc,nm,v/IT,n/IT))
if pat:
    t=0
    for seg,pc,nm,v,n in det: print(f'{seg} {pc:04x} {nm:24s} {v:8.2f} {n:7.3f}'); t+=v
    print('total',round(t,1))
else:
    for l,v in agg.most_common(int(os.environ.get('N','80'))): print(f'{l:24s} {v/IT:9.1f} {ex[l]/IT:8.2f}')
    print('total',sum(agg.values())/IT)
