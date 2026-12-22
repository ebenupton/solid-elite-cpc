# far-call sites with executions/iter: every JP/CALL to zfN*/zd*/zc*/zw*/zfarS*/F_* in the listing
import sys,os,re,array,collections
R=os.environ.get('ELITE_ROOT') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
IT=float(os.environ.get('IT','9937'))
P=os.environ.get('PROFDIR',R+'build/')
c=array.array('I'); c.frombytes(open(P+'profcnt.bin','rb').read())
cur=-1; lastlab=None; prev=[]; out=[]
for l in open(R+'build/out/elite.lst',errors='replace'):
    m=re.search(r'OUTPUT "(?:.*/)?(\w+)\.bin"',l)
    if m:
        n=m[1]; cur=int(n[3:]) if re.match(r'seg\d+$',n) else -1; continue
    m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+(?:[0-9A-F]{2} )*\s*([A-Za-z_][A-Za-z0-9_]*):\s*$',l)
    if m: lastlab=m[2]; continue
    m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} )+)\s*(.*)$',l)
    if not m: continue
    pc=int(m[1],16); ins=m[3].split(';')[0].strip()
    prev.append(ins); prev=prev[-4:]
    mm=re.match(r'(JP|CALL)\s+(?:\w+,)?\s*(zfN\d|zd\d_\w+|zc\d_\w+|zw\d\w*|zfarS\d|F_\w+|G\d_\w+)$',ins)
    if not mm: continue
    # executions: profile key = bank config index: seg k -> ram config? use all 8 slots summed at this pc for segment code
    if cur>=0:
        n=sum(c[s*65536+pc] for s in range(8)) if False else c[cur*65536+pc]
    else: n=sum(c[s*65536+pc] for s in range(8))
    if n: out.append((n/IT,cur,lastlab,ins,prev[-3] if len(prev)>2 else ''))
out.sort(reverse=True)
for n,cur,lab,ins,p in out[:int(os.environ.get('N','70'))]: print(f'{n:7.3f} seg{cur:2d} {lab:22s} {ins:28s} {p}')
