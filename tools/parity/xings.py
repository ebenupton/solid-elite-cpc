import sys,os,re,array,collections
R=os.environ.get('ELITE_ROOT') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
IT=float(os.environ.get('IT','9937'))
P=os.environ.get('PROFDIR',R+'build/')
a=array.array('I'); a.frombytes(open(P+'prof.bin','rb').read())
c=array.array('I'); c.frombytes(open(P+'profcnt.bin','rb').read())
# row-31 thunk labels (first copy only) from the listing
lab={}
for l in open(R+'build/out/elite.lst',errors='replace'):
    m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+(z(?:ret|fN|c|d|w)\w*):\s*$',l)
    if m and not re.search(r'_b\d$',m[2]): lab[int(m[1],16)]=m[2]
tot=0; cnt=collections.Counter(); tk=collections.Counter()
for seg in range(8):
    for pc in range(0x4000,0x8000):
        if (pc&0x7FF)<0x7C0: continue
        v=a[seg*65536+pc]; n=c[seg*65536+pc]
        if not v and not n: continue
        tk['row31']+=v
        if pc in lab: cnt[lab[pc]]+=n
print('row-31 thunk NOPs/iter',tk['row31']/4/IT)
for k,v in cnt.most_common(40): print(f'{k:16s} {v/IT:7.3f}')
print('entries/iter',sum(cnt.values())/IT)
# G stubs and F thunks
sys.path.insert(0,R+"tools"); os.environ["ELITE_ROOT"]=R; import tr
os.environ['ELITE_ROOT']=R
g=collections.Counter(); gt=0
for seg in range(8):
    for pc in range(65536):
        n=c[seg*65536+pc]; v=a[seg*65536+pc]
        if not n: continue
        nm=tr.nm(pc,seg<<3)
        if re.match(r'(G\d_|F_|zfarS|kzg\d)',nm):
            gt+=v
            if nm.endswith('+0'): g[(seg,nm[:-2])]+=n
print('G/F stub NOPs/iter',gt/4/IT)
for k,v in g.most_common(60): print(k,round(v/IT,3))
