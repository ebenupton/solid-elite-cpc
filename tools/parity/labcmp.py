# labcmp.py labA.txt labB.txt: per-label NOPs/iter of two ann.py listings (N=all), the largest differences
import sys
def rd(f):
    d={}
    for l in open(f):
        q=l.split()
        if len(q)==3:
            try: d[q[0]]=float(q[1])/4
            except ValueError: pass
    return d
a=rd(sys.argv[1]); b=rd(sys.argv[2])
ks=set(a)|set(b)
ta=sum(a.values()); tb=sum(b.values())
print('listed totals %.0f -> %.0f (%.0f)'%(ta,tb,tb-ta))
w='gbf_f2'
print('flip wait %.0f -> %.0f; work %.0f -> %.0f (%.0f)'%(a.get(w,0),b.get(w,0),ta-a.get(w,0),tb-b.get(w,0),(tb-b.get(w,0))-(ta-a.get(w,0))))
for k in sorted(ks,key=lambda k:-abs(b.get(k,0)-a.get(k,0)))[:int(sys.argv[3]) if len(sys.argv)>3 else 40]:
    print('%-22s %8.1f %8.1f %+8.1f'%(k,a.get(k,0),b.get(k,0),b.get(k,0)-a.get(k,0)))
