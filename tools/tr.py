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
def nm(a,cfg=0):
    c=cfg&7; pg=(cfg>>3)&7
    seg=0 if a>=0xC000 else ((5 if pg==1 and c==4 else c-3 if 4<=c<=6 else -1) if 0x4000<=a<0x8000 else -1)
    t=T.get(seg,[])
    i=bisect.bisect_right(t,(a,'~'))-1
    return f'{t[i][1]}+{a-t[i][0]}' if i>=0 else '?'
if __name__=='__main__':
    for l in sys.stdin:
        m=re.match(r'T ([0-9a-f]{4}) c([0-9a-f]{2}) (.*)',l)
        if m:
            print(m[1],nm(int(m[1],16),int(m[2],16)).ljust(16),'c'+m[2],m[3])
        else: print(l.rstrip())
