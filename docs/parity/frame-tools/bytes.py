import re,sys,collections
def sz(t):
    rx=re.compile(r'^\s*(\d+)\+?\s+([0-9A-F]{4})((?: [0-9A-F]{2})*)\s*(.*)$')
    seg=None; ovr=None; S=collections.Counter(); prev=None
    lines=open('build/fr/%s/elite.lst'%t,errors='replace').read().split('\n')
    addr=[]
    for ln in lines:
        m=rx.match(ln)
        if not m: continue
        src=m[4]; a=int(m[2],16)
        mo=re.search(r'OUTPUT ".*/(seg|fix)(\d+)\.bin"',src)
        if mo: seg=mo[1]+mo[2]
        elif 'OUTPUT "' in src: seg='other'
        mo=re.search(r'; @ovr (\S+?):(\d+) (\w+):([0-9A-F]+)-([0-9A-F]+)',src)
        if mo: ovr=(mo[1],mo[3]+':'+mo[4])
        else:
            mo=re.search(r'; @x (\w+):',src)
            if mo: ovr=('compiled','')
            mo=re.search(r'; @rtx',src)
            if mo: ovr=('rtx','')
        addr.append((a,seg,ovr,src))
    for i in range(len(addr)-1):
        a,seg,ovr,src=addr[i]; b=addr[i+1][0]
        if addr[i+1][1]!=seg or 'ORG ' in src or 'ORG ' in addr[i+1][3]: continue
        d=b-a
        if 0<d<4096 and ovr and not re.match(r'\s*DS ',src) and 'ALIGN' not in src: S[(ovr,seg)]+=d
    return S
a=sz(sys.argv[1]); b=sz(sys.argv[2])
F=collections.Counter(); G=collections.Counter()
for k in set(a)|set(b):
    (ov,seg)=k; F[ov]+=b[k]-a[k]
for k,v in sorted(F.items(),key=lambda x:-abs(x[1])):
    if v: print('%6d %s %s'%(v,k[0],k[1]))
print('total',sum(F.values()))
