"""Program model from the annotated BeebAsm listing."""
import re,collections,json
import os
ROOT=os.environ.get('ELITE_ROOT','/Users/ebenupton/elite_cpc/')
SHARED=os.environ.get('ELITE_SHARED','/Users/ebenupton/elite_cpc_up/')
LST=SHARED+'build/listing.txt'
SYM=SHARED+'solid-elite-bbc-master/3-assembled-output/symbols.txt'
insre=re.compile(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} ?)+?)\s*(?:\s([A-Z]{3})\b\s*(.*))?$')
class It:
    __slots__=('idx','kind','line','addr','bytes','op','arg','file','srcline','map','labels','text','stmt','mode','val','tgt','seq')
    def __repr__(s): return f'<{s.kind} {s.map}:{s.addr:04X} {s.op} {s.arg} | {(s.text or "")[:40]}>'
    @property
    def end(s): return s.addr+len(s.bytes)
def sections(lines):
    out=[(0,'CFG')]; seen=[]
    for i,l in enumerate(lines):
        if not l.startswith('@@'): continue
        m=re.match(r'@@ ([^|]*)\|\s*(ORG)\s+(.*)',l)
        if not m: continue
        f,a=m[1],m[3].split('\\')[0].strip()
        if 'elite-layout' in f:
            if a=='CODE%' or a=='&7000': nm='M'
            elif a=='&8000': nm='B7c' if 'B4' in seen else 'B4'
            elif a=='&C000': nm='HZ'
            else: continue
        elif 'elite-gfx' in f:
            if a in('&0E00','&1000'): nm='WS'
            elif a=='&9000' or a.startswith('r_tfree') or a.startswith('R_S2L0'): nm='B5'
            elif a=='&8000':
                nm='B5d' if 'B5d' not in seen else ('A' if 'A' not in seen else 'B6')
            elif a.startswith('COLD_END'): nm='B7'
            else: nm='?'+a
        else: continue
        seen.append(nm); out.append((i,nm))
    return out
def parse_mode(op,arg):
    if arg=='' : return 'imp',None
    if arg=='A': return 'acc',None
    if op in('BCC','BCS','BEQ','BNE','BMI','BPL','BVC','BVS','BRA'): return 'rel',int(arg[1:],16)
    m=re.match(r'^#&([0-9A-F]+)$',arg)
    if m: return 'imm',int(m[1],16)
    m=re.match(r'^&([0-9A-F]+)(,[XY])?$',arg)
    if m:
        z=len(m[1])<=2
        return ('zp' if z else 'abs')+(m[2].lower().replace(',','') if m[2] else ''),int(m[1],16)
    m=re.match(r'^\(&([0-9A-F]+)\),Y$',arg)
    if m: return 'indy',int(m[1],16)
    m=re.match(r'^\(&([0-9A-F]+),X\)$',arg)
    if m: return 'indx',int(m[1],16)
    m=re.match(r'^\(&([0-9A-F]+)\)$',arg)
    if m: return 'ind',int(m[1],16)
    raise Exception('mode? '+op+' '+arg)
class Prog: pass
def load():
    lines=open(LST,errors='replace').read().split('\n')
    secs=sections(lines)
    P=Prog(); P.const=collections.defaultdict(list); P.items=[]; P.labels=collections.defaultdict(list); P.secs=secs
    si=0; pend=[]; src=None;f=None;sl=None;stmt=0;seq=0
    for i,l in enumerate(lines):
        while si+1<len(secs) and secs[si+1][0]<=i: si+=1
        mp=secs[si][1]
        if l.startswith('@@'):
            h,_,t=l.partition('|'); f,_,sl=h[3:].partition(':'); src=t; stmt+=1; continue
        if l.startswith('@='):
            _,nm,v=l.split(' ',2); P.const[nm].append((i,int(v))); continue
        if l.startswith('.'):
            nm,_,ad=l[1:].strip().partition(' ')
            a=int(ad,16) if ad else None
            P.labels[nm].append((mp,a,len(P.items)))
            pend.append((nm,a)); continue
        m=insre.match(l)
        if not m: continue
        it=It(); it.idx=len(P.items); it.kind='I' if m[3] else 'D'; it.line=i; it.addr=int(m[1],16); it.bytes=bytes.fromhex(m[2].replace(' ',''))
        it.op=m[3]; it.arg=(m[4] or '').strip(); it.file=f; it.srcline=sl; it.text=src; it.map=mp; it.stmt=stmt
        it.labels=[n for n,a in pend if a==it.addr]; pend=[]
        if it.kind=='I': it.mode,it.val=parse_mode(it.op,it.arg)
        else: it.mode=None;it.val=None
        it.tgt=None
        P.items.append(it)
    def cval(nm,line):
        c=P.const.get(nm)
        if not c: return None
        v=c[0][1]
        for l,x in c:
            if l<=line: v=x
            else: break
        return v
    P.cval=cval
    P.sym={}
    for m in re.finditer(r"'([^']+)':(-?\d+)L?",open(SYM,errors='replace').read()):
        if m[1] not in P.sym: P.sym[m[1]]=int(m[2])
    return P
if __name__=='__main__':
    P=load(); print(P.secs)
    c=collections.Counter((i.map,i.kind) for i in P.items)
    print(sorted(c.items()))
    print(len(P.labels),len(P.sym))
    print([ (k,v) for k,v in list(P.labels.items())[:5]])
    print(collections.Counter(i.mode for i in P.items))
