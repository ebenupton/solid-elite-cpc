#!/usr/bin/env python3
"""zreach.py [dump | LABEL...]: static reachability over the linked build (build/out/elite.asm of ELITE_ROOT).
Dead-code candidates for tools/ovr.d/99_dead.py and for deleting hand-written bodies.

Roots: the runtime's start (&1F1E), the labels cpce looks up, EQU right-hand sides, and every label used other than as
a direct branch target or as the plain address of a load or store (LD A,(lab+k) / LD (lab+k),A): any address taken
(LD rr,lab, LOW/HIGH, DW/DB, an operand with two labels or arithmetic).  Flow: branch targets, and fall-through except
after an unconditional JP/JR/RET/JP (HL).

    python3 tools/zreach.py dump          unreachable runs: first..last elite.asm line, count, labels
    python3 tools/zreach.py LABEL...      reachable or dead

Not seen, so check every candidate by eye: entries computed back from a root (an unroll entered at label - k*n,
e.g. 22_raster3's szw_l), a JR whose displacement is patched (60_frame's fzgj), alignment padding (NOPs, DB).  A
dropped label that is still used makes link.py fail ('undefined'); an x6z root (a 6502 entry the compiler needs)
shows up the same way or as a hook lookup failing in link_tail."""
import re,sys,os,collections
ROOT=os.environ.get('ELITE_ROOT',os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/')
L=open(ROOT+'build/out/elite.asm').read().split('\n')
args=sys.argv[1:]
deflab={}
for i,l in enumerate(L):
    m=re.match(r'^([A-Za-z_]\w*):',l.split(';')[0])
    if m: deflab[m[1]]=i
ID=re.compile(r'(?<![\w$])([A-Za-z_]\w*)')
REGS={'A','B','C','D','E','H','L','I','R','AF','BC','DE','HL','SP','IX','IY','IXH','IXL','IYH','IYL','NZ','Z','NC','PO','PE',
      'P','M','LOW','HIGH','AND','OR','XOR','MOD','SHL','SHR','NOT'}
roots={'zirq','kzirqc','zirqj','zmotoff','zxl'}
targets=collections.defaultdict(list)
def instr(s):
    s=s.strip(); m=re.match(r'^[A-Za-z_]\w*:\s*(.*)$',s)
    return m[1].strip() if m else s
def ids(x): return [m for m in ID.findall(x) if m.upper() not in REGS]
for i,l in enumerate(L):
    s=instr(l.split(';')[0])
    me=re.match(r'^\w+\s+EQU\s+(.*)$',s)
    if me: roots.update(ids(me[1])); continue
    if not s or s.startswith(('ORG','OUTPUT','ASSERT','ALIGN','DS ')): continue
    op=s.split()[0].upper(); rest=s[len(op):].strip()
    if op in('JP','JR','CALL','DJNZ'):
        t=rest.split(',')[-1].strip()
        if re.match(r'^[A-Za-z_]\w*$',t) and t not in REGS: targets[i].append(t)
        elif not t.startswith('('): roots.update(ids(t))
        continue
    if op=='LD':
        for x in (p.strip() for p in rest.split(',',1)):
            if x.startswith('(') and x.endswith(')'):
                if len(ids(x))>1 or 'LOW' in x or 'HIGH' in x: roots.update(ids(x))
            else: roots.update(ids(x))
        continue
    roots.update(ids(rest))
work=[deflab[r] for r in roots if r in deflab]+[i+1 for i,l in enumerate(L) if l.strip().startswith('ORG 0x1F1E')]
seen=set()
UNC=re.compile(r'^(JP|JR)\s+[^,]+$|^RET$|^RETI$|^RETN$|^HALT$')
while work:
    i=work.pop()
    while i<len(L) and i not in seen:
        seen.add(i)
        if 'OUTPUT' in L[i] or L[i].strip().startswith('ORG'): break
        for t in targets.get(i,()):
            if t in deflab: work.append(deflab[t])
        if UNC.match(instr(L[i].split(';')[0])): break
        i+=1
if args[:1]==['dump']:
    run=[]
    for i,l in enumerate(L):
        s=instr(l.split(';')[0])
        real=s and not s.startswith(('ORG','OUTPUT','ASSERT','ALIGN','DS','DB','DW')) and not re.match(r'^\w+\s+EQU\b',s)
        if real and i not in seen: run.append(i)
        elif (real or s.startswith(('DB','DW','DS'))) and run:
            labs=[L[j].split(':')[0] for j in range(run[0]-3,run[-1]+1) if re.match(r'^[A-Za-z_]\w*:',L[j])]
            print(f'{run[0]+1}-{run[-1]+1} n={len(run)} {labs[:6]}'); run=[]
else:
    for a in args:
        j=deflab.get(a)
        print(a,'undefined' if j is None else 'REACHABLE' if any(k in seen for k in range(j,j+3)) else 'dead')
