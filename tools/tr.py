import sys,re,bisect,pickle,os
import os
OUT=os.environ.get('ELITE_ROOT','/Users/ebenupton/elite_cpc/')+'build/out/'
def load():
    tabs={}
    cur='fix'
    for l in open(OUT+'elite.lst',errors='replace'):
        m=re.search(r'OUTPUT "(?:.*/)?(\w+)\.bin"',l)
        if m:
            n=m[1]; cur=int(n[3:]) if n.startswith('seg') else -1
            continue
        m=re.match(r'\s*\d+\+?\s+([0-9A-F]{4})\s+(?:[0-9A-F ]+)?([A-Za-z_][A-Za-z0-9_]*):\s*$',l)
        if m:
            tabs.setdefault(cur,[]).append((int(m[1],16),m[2]))
    for k in tabs: tabs[k].sort()
    return tabs
T=load()
STOCK=os.path.exists(OUT+'stock.txt')     # (docs/BANKING.md: segments 0-2 = banks 4-6 at &4000, 3 = bank 7 at &C000)
def nm(a,cfg=0):
    # cfg: a gate-array configuration (a trace's c..), or a profile key's segment << 3 (zprof)
    if not STOCK: seg=(cfg>>3)&7 if a>=0xC000 else -1
    elif cfg&7: k=cfg&7; seg=k-4 if 4<=k<=6 and 0x4000<=a<0x8000 else 3 if k in (1,3) and a>=0xC000 else -1
    else: s_=(cfg>>3)&7; seg=s_ if (0x4000<=a<0x8000 if s_<3 else a>=0xC000) else -1
    t=T.get(seg,[])
    i=bisect.bisect_right(t,(a,'~'))-1
    return f'{t[i][1]}+{a-t[i][0]}' if i>=0 else '?'
if __name__=='__main__':
    for l in sys.stdin:
        m=re.match(r'T ([0-9a-f]{4}) c([0-9a-f]{2}) (.*)',l)
        if m:
            print(m[1],nm(int(m[1],16),int(m[2],16)).ljust(16),'c'+m[2],m[3])
        else: print(l.rstrip())
