#!/usr/bin/env python3
# align.py ITER N: compare Z80 6502-label stream with BBC trace_ITER from that iteration
import sys,re,subprocess,os
sys.path.insert(0,'/Users/ebenupton/elite_cpc/tools')
it=sys.argv[1]; N=int(sys.argv[2])
env=dict(os.environ,TRACEIT=it,TRACEN=str(N),MAXS=str(int(int(it)*0.4)+60))
p=subprocess.run(['/Users/ebenupton/elite_cpc/emu/cpce'],cwd='/Users/ebenupton/elite_cpc/emu',env=env,capture_output=True,text=True)
lm={}
for l in open('/Users/ebenupton/elite_cpc/build/out/lmap.txt'):
    a,s,b,v=l.split(); lm.setdefault((int(a,16),int(s) if int(a,16)>=0xC000 else -1),int(b,16))
z=[]
for l in p.stderr.split('\n'):
    m=re.match(r'T ([0-9a-f]{4}) c([0-9a-f]{2}) a(..) f(..) bc(....) de(....) hl(....) sp(....)',l)
    if m:
        pc=int(m[1],16);seg=(int(m[2],16)>>3)&7 if pc>=0xC000 else -1
        b=lm.get((pc,seg))
        if b and not (0x2618<=b<=0x2653 or 0x2987<=b<=0x29A0 or 0x2A24<=b<=0x2A84): z.append((b,m[3],m[5][2:],m[6][2:]))
d=open(f'/Users/ebenupton/elite_cpc/build/trace_{it}.bin','rb').read()
bb=[(d[i]|d[i+1]<<8,d[i+2],d[i+3],d[i+4]) for i in range(0,min(len(d),6*(N+20000)),6)]
i=j=0;skip=0
while i<len(z) and j<len(bb):
    if z[i][0]==bb[j][0]: i+=1;j+=1;continue
    # resync: try z skip or bbc skip small
    if i+1<len(z) and j+1<len(bb) and z[i+1][0]==bb[j+1][0]: i+=1;j+=1;skip+=1;continue
    for k in range(1,600):
        if j+k<len(bb) and bb[j+k][0]==z[i][0]: j+=k;break
        if i+k<len(z) and z[i+k][0]==bb[j][0]: i+=k;break
    else:
        print('LOST at z',i,hex(z[i][0]),'bbc',j,hex(bb[j][0])); 
        print('z',[hex(x[0]) for x in z[i-12:i+6]]); print('b',[hex(x[0]) for x in bb[j-12:j+6]]); break
    skip+=1
print('done',i,j,skip,len(z),len(bb))
