#!/usr/bin/env python3
# sa.py kz.json [seed [iters]]: simulated annealing over kzpart's partition problem (the same accounting as kzpart.py:
# _kz_state, _kz_full, the limits with KZB7AUTO).  Prints the best legal layout's cut and writes it as "label bank"
# lines (KZASSIGN) to OUT (env, default build/scr/asg.txt)
import json,sys,random,math,os,collections
D=json.load(open(sys.argv[1])); seed=int(sys.argv[2]) if len(sys.argv)>2 else 1; IT=int(sys.argv[3]) if len(sys.argv)>3 else 300000
U=D['units']; N=len(U); NS=D['NS']
usz=[u['sz'] for u in U]; pin=[u['pin'] for u in U]
for x in filter(None,os.environ.get('XSZ','').split(',')):      # XSZ=label:+bytes,... (a unit's size changed: what-if)
    l,b=x.split(':'); usz[next(i for i,u in enumerate(U) if l in u['labs'])]+=int(b)
E=D['edges']; adj=collections.defaultdict(list)
for a,b,w in E: adj[a].append((b,w)); adj[b].append((a,w))
DATA=D['data']; KFR=D['kfr']
KZRES46=int(os.environ.get('KZRES46',D['KZRES46'])); KZRES7=int(os.environ.get('KZRES7',D['KZRES7'])); KZLIM=D['KZLIM']; SEGLIM=D['SEGLIM']; FIXTOT=D['FIXTOT']; B7RES=D['B7RES']+int(os.environ.get('XRES','0'))
MARG=int(os.environ.get('MARG','0'))      # extra bytes kept free in every bank
def pok(u,s):
    p=pin[u]; return p is None or (s==3 if p==3 else s!=3)
def state(us):
    code=[0]*NS
    for u in range(N): code[us[u]]+=usz[u]
    f=list(code); fx=0
    # private data needs _sl, which needs _res(3), which needs fx: kzpart uses the _B7ROOM of the last judged layout;
    # here: two passes (room from the first pass's fx)
    room=0
    for _ in (0,1):
        f=list(code); fx=0
        for c in DATA:
            ss={us[u] for u in c['users']}
            if len(ss)==1 and not c['dfix']:
                s=next(iter(ss)); pad=((c['paddr']-(0xC000+f[s]))&255) if c['al'] else 0
                res=KZRES46 if s<3 else KZRES7-room
                if s!=3 and f[s]+pad+c['sz']<SEGLIM-res: f[s]+=pad+c['sz']; continue
            fx+=c['sz']
        room=max(0,FIXTOT-fx-B7RES)
    th=[collections.Counter() for _ in range(NS)]; ts=[set() for _ in range(NS)]
    for ui,tu,t,n in KFR:
        s=us[ui]
        if us[tu]!=s: th[s][t]+=n; ts[s].add(us[tu])
    full=[f[s]+sum(3 if n==1 else 5 for n in th[s].values())+8*len(ts[s]) for s in range(NS)]
    over=0
    for s in range(NS):
        res=KZRES46 if s<3 else KZRES7-room
        over+=max(0,code[s]-(KZLIM-res))+max(0,full[s]+MARG-(16384-64-res))
    over+=max(0,fx+B7RES-FIXTOT)
    return over,code,full,fx,room
def cut(us): return sum(w for a,b,w in E if us[a]!=us[b])
def run(seed):
    rnd=random.Random(seed)
    us=[u['seg0'] for u in U]
    if os.environ.get('START'):
        l2u={l:i for i,u in enumerate(U) for l in u['labs']}
        for ln in open(os.environ['START']):
            q=ln.split()
            if len(q)==2 and q[0] in l2u: us[l2u[q[0]]]=int(q[1])
    LAM=float(os.environ.get('LAM','0.02'))
    ov=state(us)[0]; c=cut(us); e=c+LAM*ov; best=None
    T0=float(os.environ.get('T0','1.5')); T1=0.02
    mov=[u for u in range(N) if usz[u]>0 or adj[u]]
    def dcut(u,s):
        d=0.0; cu=us[u]
        for v,w in adj[u]:
            if us[v]==cu: d+=w
            elif us[v]==s: d-=w
        return d
    for it in range(IT):
        T=T0*(T1/T0)**(it/IT)
        u=rnd.choice(mov)
        ch=[s for s in range(NS) if s!=us[u] and pok(u,s)]
        if not ch: continue
        s=rnd.choice(ch); old=[(u,us[u])]
        d=dcut(u,s); us[u]=s
        if rnd.random()<0.35:
            v=rnd.choice(mov)
            if us[v]==s and pok(v,old[0][1]) and v!=u:
                d+=dcut(v,old[0][1]); old.append((v,s)); us[v]=old[0][1]
        # cheap reject on the cut alone when the penalty cannot help enough
        if d>0 and ov==0 and rnd.random()>=math.exp(-d/T):
            for x,sx in old: us[x]=sx
            continue
        ov2=state(us)[0]; e2=c+d+LAM*ov2
        if e2<=e or rnd.random()<math.exp((e-e2)/T):
            e=e2; c+=d; ov=ov2
            if ov==0 and (best is None or c<best[0]-1e-9): best=(c,list(us))
        else:
            for x,sx in old: us[x]=sx
    return best
best=None
for k in range(int(os.environ.get('RUNS','4'))):
    b=run(seed+k)
    if b: print('seed',seed+k,'cut %.2f'%b[0]); sys.stdout.flush()
    if b and (best is None or b[0]<best[0]): best=b
if best:
    c,us=best; ov,code,full,fx,room=state(us)
    print('best cut %.2f'%c,'code',code,'full',full,'fixed data',fx,'bank 7 room',room)
    for a,b,w in sorted(E,key=lambda x:-x[2]):
        if us[a]!=us[b] and w>=0.05: print('  cut %.2f'%w,U[a]['n'],us[a],usz[a],U[b]['n'],us[b],usz[b])
    with open(os.environ.get('OUT','build/scr/asg.txt'),'w') as f:
        for u in range(N): f.write(f"{U[u]['n']} {us[u]}\n")
