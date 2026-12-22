#!/usr/bin/env python3
# kzsa.py KZ.json OUT [START...]: the partition by many annealing runs of sac.c (sa.py's accounting, in C) from each
# START ("label bank" files; '-' = the dump's own layout) and seeds; writes the best legal layout to OUT (kzseed.txt's
# form) and prints its cut edges.  Env: SEEDS (8), IT (2000000), T0 (0.6), LAM (0.02), J (parallel runs, 2),
# KZRES46/KZRES7/MARG override the dump's; KEEP=n writes the n best distinct layouts too (OUT.1..n).
import json,sys,os,subprocess,collections
H=os.path.dirname(os.path.abspath(__file__)); B=os.path.join(os.path.dirname(os.path.dirname(H)),'build','scr')
os.makedirs(B,exist_ok=True)
D=json.load(open(sys.argv[1])); OUT=sys.argv[2]; STARTS=sys.argv[3:] or ['-']
U=D['units']; tl={}
for ui,tu,t,n in D['kfr']: tl.setdefault(t,len(tl))
g=lambda k:int(os.environ.get(k,D.get(k,0)))
fl=os.path.join(B,f'kzsa{os.getpid()}.flat')
with open(fl,'w') as f:
    f.write(' '.join(map(str,[len(U),len(D['edges']),len(D['data']),len(D['kfr']),D['NS'],len(tl),g('KZRES46'),g('KZRES7'),
        D['KZLIM'],D['SEGLIM'],D['FIXTOT'],D['B7RES'],int(os.environ.get('MARG','0'))]))+'\n')
    for u in U: f.write(f"{u['n']} {u['sz']} {u['pin'] or 0} {u['seg0']}\n")
    for a,b,w in D['edges']: f.write(f"{a} {b} {w}\n")
    for c in D['data']: f.write(f"{c['sz']} {int(c['dfix'])} {int(c['al'])} {c['paddr']} {len(c['users'])} {' '.join(map(str,c['users']))}\n")
    for ui,tu,t,n in D['kfr']: f.write(f"{ui} {tu} {tl[t]} {n}\n")
exe=os.path.join(B,'sac')
if not os.path.exists(exe) or os.path.getmtime(exe)<os.path.getmtime(os.path.join(H,'sac.c')):
    subprocess.check_call(['cc','-O2','-o',exe,os.path.join(H,'sac.c'),'-lm'])
SEEDS=int(os.environ.get('SEEDS','8')); IT=os.environ.get('IT','2000000'); T0=os.environ.get('T0','0.6'); LAM=os.environ.get('LAM','0.02')
J=int(os.environ.get('J','2'))
jobs=[(st,sd) for st in STARTS for sd in range(1,SEEDS+1)]; res=[]; run=[]
def reap(p,st,sd,o):
    out=p.communicate()[0]
    if out.startswith('cut'): res.append((float(out.split()[1]),st,sd,o))
    print(f'{st} seed {sd}: {out.strip()}',flush=True)
for k,(st,sd) in enumerate(jobs):
    o=os.path.join(B,f'kzsa{os.getpid()}_{k}.txt')
    run.append((subprocess.Popen([exe,fl,str(sd),IT,T0,LAM,st,o],stdout=subprocess.PIPE,text=True),st,sd,o))
    if len(run)>=J: reap(*run.pop(0))
for r in run: reap(*r)
if not res: sys.exit('kzsa: no legal layout')
c,st,sd,o=min(res); print(f'kzsa: best cut {c:.3f} ({st} seed {sd})')
us={l.split()[0]:int(l.split()[1]) for l in open(o)}
open(OUT,'w').write(''.join(f"{u['n']} {us[u['n']]}\n" for u in U))
idx=[us[u['n']] for u in U]
# KEEP=n: also the n best distinct layouts as OUT.1 .. OUT.n (kzpart's KZCANDS picks the best one its own packing allows)
seen=set(); k=0
for c_,st_,sd_,o_ in sorted(res):
    t_=open(o_).read()
    if t_ in seen or k>=int(os.environ.get('KEEP','0')): continue
    seen.add(t_); k+=1; open(f'{OUT}.{k}','w').write(t_); print(f'kzsa: {OUT}.{k} cut {c_:.3f}')
for a,b,w in sorted(D['edges'],key=lambda e:-e[2]):
    if idx[a]!=idx[b] and w>=0.05: print(f"  cut {w:5.2f} {U[a]['n']} {idx[a]} ({U[a]['sz']}) - {U[b]['n']} {idx[b]} ({U[b]['sz']})")
