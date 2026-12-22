# inb7.py kz.json asg.txt [bank]: the unpinned units a layout puts in a bank (default 3 = bank 7), with their edge weight
import json,collections,sys
D=json.load(open(sys.argv[1])); U=D['units']
asg={l.split()[0]:int(l.split()[1]) for l in open(sys.argv[2])}
B=int(sys.argv[3]) if len(sys.argv)>3 else 3
deg=collections.Counter()
for a,b,w in D['edges']:
    deg[a]+=w
    deg[b]+=w
du=collections.defaultdict(list)
for c in D['data']:
    for u in c['users']: du[u].append((c['mp'],hex(c['addr']),c['sz'],len(c['users']),c['dfix']))
for i,u in enumerate(U):
    if asg[u['n']]==B and u['pin'] is None:
        print(u['n'],u['sz'],'deg %.2f'%deg[i],[x for x in du[i] if not x[4]][:4])
