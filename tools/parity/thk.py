# thk.py kz.json asg.txt: kzpart's far-thunk estimate per bank for a layout: targets with one site / more, the bytes
import json,collections,sys
D=json.load(open(sys.argv[1])); U=D['units']
asg={l.split()[0]:int(l.split()[1]) for l in open(sys.argv[2])}
us=[asg[u['n']] for u in U]
th=[collections.Counter() for _ in range(4)]; ts=[set() for _ in range(4)]
for ui,tu,t,n in D['kfr']:
    s=us[ui]
    if us[tu]!=s:
        th[s][t]+=n
        ts[s].add(us[tu])
for s in range(4):
    one=sum(1 for n in th[s].values() if n==1); more=sum(1 for n in th[s].values() if n>1)
    print('bank',4+s,'targets with one site',one,'with more',more,'target banks',len(ts[s]),'estimate',3*one+5*more+8*len(ts[s]))
