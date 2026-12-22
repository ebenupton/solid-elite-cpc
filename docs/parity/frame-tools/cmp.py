import sys,collections
def ld(t):
    d=collections.Counter()
    for l in open('build/fr/%s/lab.tsv'%t):
        p=l.split('\t'); d[p[1]]+=float(p[0])
    return d
a=ld(sys.argv[1]); b=ld(sys.argv[2])
rows=sorted(((b[k]-a[k],k,a[k],b[k]) for k in set(a)|set(b)),key=lambda r:r[0])
th=float(sys.argv[3]) if len(sys.argv)>3 else 4
tot=sum(r[0] for r in rows)
for r in rows:
    if abs(r[0])>=th: print('%8.1f %-16s %8.1f -> %8.1f'%r)
print('total delta',round(tot,1),'sum',round(sum(a.values())),round(sum(b.values())))
