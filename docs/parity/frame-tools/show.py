#!/usr/bin/env python3
# show.py TAG LABEL [N] [all]: annotated listing from LABEL for N printed lines (executed lines + labels; 'all': every line)
import sys,re
tag,lab=sys.argv[1],sys.argv[2]; N=int(sys.argv[3]) if len(sys.argv)>3 else 80; al=len(sys.argv)>4
p=False;n=0
rx=re.compile(r'^\s*(\d+)\+?\s+([0-9A-F]{4})((?: [0-9A-F]{2})*)\s*(.*)$')
for ln in open('/Users/ebenupton/elite_cpc/.claude/worktrees/agent-ac1a5235b15971c62/build/fr/%s/ann.txt'%tag):
    a,b=ln.rstrip('\n').split('|',1)
    m=rx.match(b)
    if not m: continue
    src=m[4]
    if re.match(re.escape(lab)+r':',src): p=True
    if not p: continue
    if a.strip() or re.match(r'[A-Za-z_]\w*:',src) or al:
        if src.startswith('; @'): continue
        print('%s %s %-9s %s'%(a,m[2],m[3].replace(' ','')[:8],src[:150])); n+=1
        if n>=N: break
