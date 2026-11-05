import array,re,collections,sys
sys.path.insert(0,'.')
import tr
a=array.array('I'); a.frombytes(open('/tmp/prof.bin','rb').read())
tot=sum(a)
c=collections.Counter()
for pc in range(0x4000):
    v=a[pc]
    if v:
        n=tr.nm(pc,0)
        if n.startswith('_L'): c[n.split('+')[0]]+=v
s=sum(c.values()); print('thunk ticks %.2f%%'%(100*s/tot), 'each thunk call ~ 6 NOP entry')
for k,v in c.most_common(30): print(k,'%.2f%%'%(100*v/tot), int(v/24/9887),'calls/iter')
