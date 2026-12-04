# dupseq.py: find repeated instruction sequences in the linked code (build/out/elite.lst), rank them by the bytes a
# shared helper would save, with exec counts (PROFCNT file) so hot ones can be priced by the 5*c rule.
#   python3 tools/dupseq.py [LST] [CNT] [--min 6] [--top 80] [--maxlen 40] [--iters 9937]
# A sequence is a run of whole instructions with no label inside it (a label at its start is fine); relative jumps
# must land inside the run (or on its end). CALL/JP compare by target name with far-thunk prefixes removed, so
# 'CALL G1_LB4_A2BA' and 'CALL LB4_A2BA' in two segments match. Saving (k copies, L bytes):
#   ends in RET / unconditional JP:  (k-1)*L - 3*k        (each copy becomes JP helper)
#   otherwise:                       (k-1)*L - 3*k - 1    (each copy becomes CALL helper, helper adds RET)
# Cost: CALL+RET = 8 NOPs per execution (JP 3) summed over copies -> NOPs/iter; 'r' = bytes saved per NOP.
import re,sys,array,collections,os
opt={}; a=[]; _v=sys.argv[1:]
while _v:
    x=_v.pop(0)
    if x.startswith('--'): opt[x[2:]]=_v.pop(0)
    else: a.append(x)
LST=a[0] if a else os.path.dirname(os.path.abspath(__file__))+'/../build/out/elite.lst'
CNT=a[1] if len(a)>1 else None
MINB=int(opt.get('min',6)); TOP=int(opt.get('top',80)); MAXN=int(opt.get('maxlen',40)); IT=float(opt.get('iters',9937))
cn=None
if CNT:
    cn=array.array('I'); cn.frombytes(open(CNT,'rb').read())
LR=re.compile(r'^\s*(\d+)\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} ?)*)\s*(.*)$')
OV=re.compile(r'; @ovr (\S+) (\S+)')
THK=re.compile(r'\b(?:G\d+_|zd\d+_|zc\d+_)')
ins=[]   # dict per instruction
seg=None; lab=None; ovr='-'; brk=True
for l in open(LST,errors='replace'):
    if 'OUTPUT "' in l:
        seg=re.search(r'/(\w+)\.bin"',l)[1]; brk=True; continue
    m=LR.match(l)
    if not m: continue
    ad=int(m[2],16); bs=m[3].split(); t=m[4].split(';')[0].strip()
    mo=OV.search(m[4])
    if mo: ovr=mo[1]+' '+mo[2]
    if not t: continue
    if t.endswith(':') or re.match(r'^\w+\s+EQU\b',t) or re.match(r'^\w+:$',t):
        lab=t.rstrip(':').split()[0]; brk=True; continue
    if not bs: continue
    if re.match(r'(DB|DW|DS|DEFB|DEFW|BLOCK|ALIGN|ASSERT|ORG)\b',t): brk=True; continue
    if ins and ins[-1]['seg']==seg and ins[-1]['ln']==int(m[1]):   # continuation line
        ins[-1]['b']+=bs; continue
    op=t.split()[0].upper()
    ins.append(dict(seg=seg,ad=ad,b=bs,t=t,op=op,lab=lab,ovr=ovr,brk=brk,ln=int(m[1])))
    brk=False
def cnt(i):
    if cn is None: return 0
    s=i['seg']
    if s.startswith('seg'): return cn[int(s[3:])*65536+i['ad']]
    return sum(cn[k*65536+i['ad']] for k in range(8))
for i in ins:
    i['n']=len(i['b'])
    if i['op'] in ('JR','DJNZ'):
        i['key']=('R',' '.join(i['b']))                    # relative: same bytes = same offset
    elif i['op'] in ('JP','CALL','LD','RST') and re.search(r'[A-Za-z_]\w*_[0-9A-F]{4}|\bG\d|\bz',i['t']) and i['op']!='LD':
        i['key']=('T',THK.sub('',re.sub(r'\s+',' ',i['t'])))
    else:
        i['key']=('B',' '.join(i['b']),i['op'] in ('JP','CALL') and i['t'] or '')
    i['c']=cnt(i)
def relok(j,n):
    """relative jumps in ins[j:j+n] land inside the window (start..end inclusive)"""
    lo=ins[j]['ad']; hi=ins[j+n-1]['ad']+ins[j+n-1]['n']
    for i in ins[j:j+n]:
        if i['op'] in ('JR','DJNZ'):
            o=int(i['b'][-1],16); o=o-256 if o>127 else o
            tg=i['ad']+i['n']+o
            if not (lo<=tg<=hi): return False
    return True
def okw(w):
    d=0
    for x in w[:-1]:
        if x['op']=='RET' or (x['op']=='JP' and ',' in x['t']) or x['t'].startswith('JP ('): return False
    for x in w:
        if x['op'] in ('RET','RETI') and x['t']!='RET': return False
        if x['op']=='JP' and ',' in x['t']: return False
        if x['op']=='PUSH': d+=1
        elif x['op']=='POP':
            d-=1
            if d<0: return False
        elif 'SP' in x['t'] and x['op'] not in ('INC','DEC') or x['op'] in ('EXX',): return False
    return d==0
def uncond(i): return i['t']=='RET' or (i['op'] in ('JP','JR') and ',' not in i['t']) or i['t'].startswith('JP (')
# label -> file that defines it (ovr.d, rt.asm, link tools)
_R=os.path.dirname(os.path.abspath(__file__))+'/'
lf={}
import glob
for fn in glob.glob(_R+'ovr.d/*.py')+[_R+'../src/rt.asm',_R+'link_tail.py',_R+'link.py',_R+'ovr.py']:
    for m_ in re.finditer(r'^\s*([A-Za-z_]\w*):',open(fn).read(),re.M): lf.setdefault(m_[1],os.path.basename(fn))
for i in ins:
    i['ovr']=lf.get(i['lab'],i['ovr'].split()[0] if i['lab'] and re.match(r'L\w+_[0-9A-F]{4}$',i['lab']) else '?')
N=len(ins)
best={}   # key tuple -> (saving, ...)
res=[]
for n in range(2,MAXN+1):
    g=collections.defaultdict(list)
    for j in range(N-n+1):
        w=ins[j:j+n]
        if any(x['brk'] for x in w[1:]) or w[0]['seg']!=w[-1]['seg']: continue
        L=sum(x['n'] for x in w)
        if L<MINB: continue
        if not okw(w): continue
        g[tuple(x['key'] for x in w)].append(j)
    for k,js in g.items():
        if len(js)<2: continue
        # non-overlapping occurrences
        occ=[]; last=-1
        for j in js:
            if j>=last and relok(j,n): occ.append(j); last=j+n
        if len(occ)<2: continue
        w=ins[occ[0]:occ[0]+n]; L=sum(x['n'] for x in w)
        tail=uncond(w[-1])
        sv=(len(occ)-1)*L-3*len(occ)-(0 if tail else 1)
        if sv<=0: continue
        ex=sum(ins[j]['c'] for j in occ)/IT
        res.append((sv,n,L,occ,tail,ex))
# drop windows contained in a better/equal one with the same occurrence starts shifted
res.sort(key=lambda r:-r[0])
cover=set(); out=[]
for r in res:
    sv,n,L,occ,tail,ex=r
    ks=frozenset((j+d) for j in occ for d in range(n))
    if len(ks & cover)>=len(ks)//2: continue
    cover|=ks; out.append(r)
R5=float(opt.get('r',5))
out.sort(key=lambda r:-(r[0]-R5*r[5]*(3 if r[4] else 8)))
tot=0
print('ranked by save - r*NOP/it, r =',R5)
print(f'{"save":>5} {"k":>3} {"L":>3} {"ex/it":>8} {"NOP/it":>7} {"B/NOP":>6}  sequence ; sites')
for sv,n,L,occ,tail,ex in out[:TOP]:
    nop=ex*(3 if tail else 8)
    r=sv/nop if nop else float('inf')
    if sv-R5*nop<=0: continue
    tot+=sv
    w=ins[occ[0]:occ[0]+n]
    print(f'{sv:5d} {len(occ):3d} {L:3d} {ex:8.3f} {nop:7.2f} {r:6.1f}  '+' : '.join(x['t'] for x in w))
    for j in occ:
        x=ins[j]; print(f'{"":36s}{x["seg"]}:{x["ad"]:04X} {x["lab"]} [{x["ovr"]}] c={x["c"]/IT:.3f}')
print('total of listed',tot,'of all',sum(r[0] for r in out),'in',len(out),'sequences')

# --fuzzy N: near-identical runs of >= N instructions whose instructions match with operands wildcarded; prints how many
# instructions differ between the copies (parameters a merged routine would need).
if 'fuzzy' in opt:
    FN=int(opt['fuzzy'])
    def sk(i):
        t=re.sub(r'\b(0x[0-9A-Fa-f]+|\d+|[A-Za-z_]\w*_[0-9A-F]{4}\w*|[a-z]\w*\d\w*)\b','#',i['t'])
        return t
    for i in ins: i['sk']=sk(i)
    g=collections.defaultdict(list)
    for j in range(N-FN+1):
        w=ins[j:j+FN]
        if w[0]['seg']!=w[-1]['seg']: continue
        g[tuple(x['sk'] for x in w)].append(j)
    seen=set(); found=[]
    for k,js in g.items():
        if len(js)<2: continue
        occ=[];last=-1
        for j in js:
            if j>=last: occ.append(j); last=j+FN
        if len(occ)<2 or occ[0] in seen: continue
        n=FN
        def ok(n):
            for i_,o in enumerate(occ):
                if o+n>=N: return False
                if i_+1<len(occ) and o+n>=occ[i_+1]: return False
            return len({ins[o+n]['sk'] for o in occ})==1
        while ok(n): n+=1
        for o in occ:
            for d in range(n): seen.add(o+d)
        L=sum(x['n'] for x in ins[occ[0]:occ[0]+n])
        diff=sum(1 for d in range(n) if len({ins[o+d]['t'] for o in occ})>1)
        ex=sum(ins[o]['c'] for o in occ)/IT
        found.append(((len(occ)-1)*L,L,n,diff,occ,ex))
    found.sort(key=lambda r:-r[0])
    print('\nnear-identical runs (copies-1)*L, L bytes, n ins, differing ins, ex/it')
    for v,L,n,diff,occ,ex in found[:TOP]:
        print(f'{v:5d} L={L:4d} n={n:3d} diff={diff:3d} ex={ex:.3f}  '+' | '.join(f"{ins[o]['seg']}:{ins[o]['ad']:04X} {ins[o]['lab']} [{ins[o]['ovr']}]" for o in occ))
