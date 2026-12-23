# fxdata.py kz.json asg.txt: the data chunks a layout leaves in fixed RAM though they could be a bank's own (not dfix):
# size, the banks of their users
import json,collections,sys
D=json.load(open(sys.argv[1])); U=D['units']
asg={l.split()[0]:int(l.split()[1]) for l in open(sys.argv[2])}
us=[asg[u['n']] for u in U]
tot=collections.Counter()
rows=[]
for c in D['data']:
    if c['dfix'] or not c['users']: tot['dfix' if c['dfix'] else 'nouser']+=c['sz']; continue
    ss=sorted({us[u] for u in c['users']})
    k='one bank '+str(ss[0]) if len(ss)==1 else 'shared'
    tot[k]+=c['sz']
    if c['sz']>=40: rows.append((c['sz'],c['mp'],hex(c['addr']),ss,[(U[u]['n'],us[u],U[u]['sz']) for u in c['users']][:8]))
print(dict(tot))
for r in sorted(rows,reverse=True)[:40]: print(r)
