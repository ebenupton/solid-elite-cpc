import array,sys,collections
a=array.array('I'); a.frombytes(open('/tmp/prof.bin','rb').read())
# per seg: sizes of touched code; sort by weight
tot=sum(a)
import os
OUT='/Users/ebenupton/elite_cpc/build/out/'
touched=collections.Counter()
items=[(a[s*65536+pc],s,pc) for s in range(8) for pc in range(65536) if a[s*65536+pc]]
print('touched pcs',len(items))
items.sort(reverse=True)
c=0;n=0
marks=[.5,.75,.9,.95,.98,.99,.995,.999,1.0]
mi=0
for v,s,pc in items:
    c+=v;n+=1
    while mi<len(marks) and c>=marks[mi]*tot:
        print(f'{marks[mi]*100:.1f}% of time in {n} instruction starts'); mi+=1
for k in range(8):
    f=OUT+f'seg{k}.bin'
    if os.path.exists(f):
        print(k,os.path.getsize(f),'touched',sum(1 for pc in range(0xC000,0x10000) if a[k*65536+pc]))
print('fixed touched',sum(1 for pc in range(0,0xC000) if a[pc]))
