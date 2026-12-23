import hashlib,sys
W='/Users/ebenupton/elite_cpc/.claude/worktrees/agent-a40db517f5687642d/build/scr/'
N=int(sys.argv[3]) if len(sys.argv)>3 else 60
def load(f):
    d=open(f,'rb').read(); p=d.split(b'\n',3); w,h=map(int,p[1].split()); return w,h,p[3]
def rows(d):
    out=[]
    for i in range(N):
        w,h,px=load(W+d+'/s%d.ppm'%(120000+20*i)); out.append([px[y*w*3:(y+1)*w*3] for y in range(h)])
    return out,w,h
a,w,h=rows(sys.argv[1]); b,_,_=rows(sys.argv[2])
blank=bytes(w*3)
R=max(y for s in a for y in range(h) if s[y]!=blank)
T=min(y for s in a+b for y in range(h) if s[y]!=blank)
print('size',w,h,'bottom row',R,'top row',T)
# the chips frame may be line-doubled: scale
k=2 if h>400 else 1
dt=R-56*k+1; vt=R-248*k+1
def hs(s,lo,hi): return hashlib.md5(b''.join(s[lo:hi])).hexdigest()[:6]
def dd(x):
    o=[]
    for v in x:
        if not o or o[-1]!=v: o.append(v)
    return o
for nm,lo,hi in (('view',vt,dt),('dash',dt,R+1),('outside',0,vt),('below',R+1,h)):
    sa=dd([hs(s,lo,hi) for s in a]); sb=dd([hs(s,lo,hi) for s in b])
    # longest common contiguous alignment: sb should be sa shifted
    print(nm,len(sa),len(sb)); print('  ',' '.join(sa)); print('  ',' '.join(sb))
