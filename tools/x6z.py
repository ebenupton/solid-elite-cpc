#!/usr/bin/env python3
"""6502 -> Z80 whole-program compiler for Solid Elite (listing in, sjasmplus source out).
Register map: A=A, X=C (B=0), Y=E (D=0), HL scratch.  Carry polarity tracked: cs in 'N','I',0,1."""
import re,sys,collections,json,os
from model import *
FA,FX,FY,FC,FZ,FN,FV=1,2,4,8,16,32,64
ALLF=63
LOWTOP=0x1F1E
SNAPDIR=SHARED+'ref/gate/'
class Ctx: pass
P=load()
items=P.items
byidx={}
maps=collections.defaultdict(list)
for it in items: maps[it.map].append(it)
at=collections.defaultdict(dict)      # at[map][addr] -> item
cover=collections.defaultdict(dict)   # any byte in an item
for it in items:
    at[it.map].setdefault(it.addr,it)
    for k in range(len(it.bytes)): cover[it.map][it.addr+k]=it
VIS={'M':['M','HZ','B4','B7c','B7','B5','B5d','A','B6'],
     'B4':['B4','M','HZ','B7c','B7','B5','B5d','A','B6'],
     'B7c':['B7c','B7','M','HZ','B4','B5','B5d','A','B6'],
     'B7':['B7','B7c','M','HZ','B4','B5','B5d','A','B6'],
     'B5':['B5','B5d','A','M','HZ','B6','B7','B4','B7c'],
     'B5d':['B5d','B5','M','HZ','A','B6','B7','B4','B7c'],
     'A':['A','B5','M','HZ','B5d','B6','B7','B4','B7c'],
     'B6':['B6','M','HZ','B5','B5d','A','B7','B4','B7c'],
     'HZ':['HZ','M','B4','B7c','B7','B5','B5d','A','B6'],
     'WS':['M','HZ','B4','B7c','B7','B5','B5d','A','B6'],'CFG':['M','HZ','B4','B7c','B7','B5','B5d','A','B6']}
RANGE={}
for mp,l in maps.items():
    RANGE[mp]=(min(i.addr for i in l),max(i.end for i in l))
snap={}
for n in 'main andy hazel shadow b4 b5 b6 b7'.split():
    snap[n]=open(SNAPDIR+'init.'+n,'rb').read()
def snapbyte(mp,a):
    if mp in('M','WS','CFG'): return snap['main'][a]
    if mp=='HZ': return snap['hazel'][a-0xC000]
    if mp=='B4': return snap['b4'][a-0x8000]
    if mp in('B5','B5d'): return snap['b5'][a-0x8000]
    if mp=='A': return snap['andy'][a-0x8000]
    if mp=='B6': return snap['b6'][a-0x8000]
    if mp in('B7','B7c'): return snap['b7'][a-0x8000]
    raise Exception(mp)
# ---------- expression handling
KW={'LO','HI','DIV','MOD','AND','OR','EOR','NOT','SQR','INT','ABS','SGN','SIN','COS','TAN','LEN','ASC','VAL','MID$','STR$','TRUE','FALSE','P%'}
tok=re.compile(r"&[0-9A-Fa-f]+|%[01]+|\d+\.?\d*|'.'|\"[^\"]*\"|[A-Za-z_][A-Za-z0-9_]*[%$]?|<<|>>|<=|>=|<>|[-+*/()<>=,#^]|\s+|.")
def stmt_operand(it):
    t=it.text or ''; out='';q=False
    for ch in t:
        if ch=='"': q=not q
        if not q and ch in '\\;:': break
        out+=ch
    return out.strip()
def ident_labels(s):
    return [t for t in tok.findall(s) if re.match(r'[A-Za-z_]',t) and t not in KW]
def choose_label(name,want=None,it=None):
    """candidates (map,addr,idx): same bank first, then the one nearest the operand's value, then nearest in source"""
    c=P.labels.get(name)
    if not c: return None
    if len(c)==1: return c[0]
    if it is not None:
        v=it.val if (it.kind=='I' and it.val is not None and it.mode not in('imm',)) else None
        grp={'B5':('B5','B5d','A'),'B5d':('B5','B5d','A'),'A':('B5','B5d','A'),'B7':('B7','B7c'),'B7c':('B7','B7c')}.get(it.map,(it.map,))
        def key(x):
            return (0 if x[0]==it.map else 1 if x[0] in grp else 2,
                    abs(x[1]-v) if (v is not None and x[1] is not None) else 0, abs(x[2]-it.idx))
        return min(c,key=key)
    return c[0]
def reloc(mp,a):
    if a is None: return False
    if mp in('CFG','WS'): return False
    if a<LOWTOP: return False
    return True
refs=collections.defaultdict(set)
smc_targets={}     # (map,addr) -> item
smc_writes=[]
warn=collections.Counter()
def W(s,n=1): warn[s]+=n
def lab(mp,a,it=None):
    """z80 label expression for byte a of map mp"""
    t=cover[mp].get(a)
    if t is not None and t.kind=='I' and a!=t.addr:
        smc_targets[(mp,t.addr)]=t
        return f'O{mp}_{t.addr:04X}+{a-t.addr-1}' if a-t.addr>1 else f'O{mp}_{t.addr:04X}'
    if t is not None and t.kind=='I': return f'L{mp}_{a:04X}'
    refs[mp].add(a)
    return f'L{mp}_{a:04X}'
MAPRANGES={'M':[(0x1F1E,0x3FFF),(0x7000,0x7FFF)],'HZ':[(0xC000,0xDFFF)],'B4':[(0x8000,0xBFFF)],'B7c':[(0x8000,0xA4FE)],'B7':[(0xA4FF,0xBFFF)],
 'B5':[(0x9000,0xBFFF)],'B5d':[(0x8000,0x8FFF)],'A':[(0x8000,0x8FFF)],'B6':[(0x8000,0xBFFF)]}
BT={}
def load_bt():
    try: d=json.load(open(SHARED+'build/banktrace.json'))
    except Exception: print('no banktrace'); return
    for k in d:
        pc=k&0xFFFF; rs=k>>16
        if pc<0x8000 or pc>=0xC000: mp=[('M',pc)]
        elif pc<0x9000 and rs&0x80: mp=[('A',pc)]
        else:
            b=rs&15
            mp={4:['B4'],5:['B5d','B5'],6:['B6'],7:['B7c','B7']}.get(b,[])
            mp=[(m,pc) for m in mp]
        for m,a in mp:
            t=at[m].get(a)
            if t is not None and t.kind=='I': BT.setdefault(t.idx,set()).add(rs)
load_bt()
def bank_owner(rs,v):
    b=rs&15
    if 0x8000<=v<0x9000:
        if rs&0x80: return 'A'
        return {4:'B4',5:'B5d',6:'B6',7:'B7c'}.get(b)
    if 0x9000<=v<0xC000:
        if b==7: return 'B7c' if v<0xA4FF else 'B7'
        return {4:'B4',5:'B5',6:'B6'}.get(b)
    return None
MULTI=collections.Counter()
def owner(it,v):
    r=BT.get(it.idx)
    if r and 0x8000<=v<0xC000:
        os_={bank_owner(x,v) for x in r}-{None}
        if len(os_)==1: return os_.pop()
        if len(os_)>1: MULTI[f'{it.map}:{it.addr:04X} {it.op} {it.arg} {sorted(os_)}']+=1
    order=VIS[it.map]
    if it.map=='M' and it.file and 'gfx' in it.file: order=['B6','B5','B5d','A','B7']+[x for x in order if x not in('B6','B5','B5d','A','B7')]
    for mp in order:
        for lo,hi in MAPRANGES[mp]:
            if lo<=v<=hi: return mp
    return None
def locate(it,v):
    """find a Z80 expression for numeric 6502 address v as seen from it"""
    if v<LOWTOP: return f'{v}'
    if 0x4000<=v<0x7000: return f'{v}'
    mp=owner(it,v)
    if mp: return lab(mp,v,it)
    return f'{v}'
def zexpr(it,s,addr_ctx=False):
    """BeebAsm expr -> sjasmplus expr. returns (expr, isreloc)"""
    out=[];isr=False
    for t in tok.findall(s):
        if t.isspace(): continue
        if t.startswith('&'): out.append(str(int(t[1:],16)))
        elif t.startswith('%') and len(t)>1: out.append(str(int(t[1:],2)))
        elif t=='LO': out.append('LOW')
        elif t=='HI': out.append('HIGH')
        elif t=='DIV': out.append('/')
        elif t=='MOD': out.append('%')
        elif t=='AND': out.append('&')
        elif t=='OR': out.append('|')
        elif t=='EOR': out.append('^')
        elif t=='P%': out.append(str(it.addr))
        elif re.match(r'[A-Za-z_]',t) and t not in KW:
            c=choose_label(t,it=it)
            if t in NOREL: out.append(str(c[1]))
            elif c and reloc(c[0],c[1]):
                out.append(lab(c[0],c[1],it)); isr=True
            elif c: out.append(str(c[1]))
            elif P.cval(t,it.line) is not None:
                v=P.cval(t,it.line)
                if v>=LOWTOP and not (0x4000<=v<0x7000) and v<0xFC00 and addr_ctx:
                    e=locate(it,v); out.append(e); isr=not e.isdigit()
                else: out.append(str(v))
            elif t in P.sym: out.append(str(P.sym[t]))
            else: return None,False
        else: out.append(t)
    return ' '.join(out),isr

# ---------- control flow
def code_target(it):
    """item index of the branch/jump/call target or None"""
    v=it.val
    op=stmt_operand(it)[3:].strip()
    ids=ident_labels(op)
    for n in ids:
        c=P.labels.get(n)
        if c:
            cc=[x for x in c if x[1] is not None]
            best=min(cc,key=lambda x:(abs(x[1]-v)>16,abs(x[2]-it.idx)))
            t=at[best[0]].get(v)
            if t is not None and t.kind=='I': return t
    for mp in VIS[it.map]:
        t=at[mp].get(v)
        if t is not None and t.kind=='I': return t
    return None
def next_code(i):
    return items[i+1] if i+1<len(items) else None
UNCOND={'JMP','RTS','RTI','BRA','BRK'}
BR={'BCC','BCS','BEQ','BNE','BMI','BPL','BVC','BVS','BRA'}
succ={}; calls={}; bad_fall=[]
skipbyte=set()
for i,it in enumerate(items):
    if it.kind=='D' and len(it.bytes)==1 and it.bytes[0] in(0x2C,0x24) and 0<i<len(items)-1 and items[i-1].kind=='I' and items[i+1].kind=='I' and items[i-1].map==it.map and items[i-1].end==it.addr:
        skipbyte.add(i)
for i,it in enumerate(items):
    if it.kind!='I' and i not in skipbyte: continue
    s=[]
    if i in skipbyte:
        s=[i+2]
    elif it.op in BR or it.op=='JMP' or it.op=='JSR':
        t=code_target(it)
        it.tgt=t.idx if t else None
        if t is None: W(f'unresolved {it.op} {it.arg} at {it.map}:{it.addr:04X} {stmt_operand(it)}')
        if it.op=='JSR':
            calls[i]=it.tgt; s=[]
        else:
            if t: s.append(t.idx)
    if it.op not in UNCOND and i not in skipbyte:
        n=i+1
        if n<len(items) and (items[n].kind=='I' or n in skipbyte) and items[n].map==it.map:
            if it.op=='JSR': pass
            s.append(n)
        else: bad_fall.append(it)
    succ[i]=s
# address-taken code labels
addr_taken=set()
def scan_taken():
    for it in items:
        if it.kind=='I' and it.mode in('imm',):
            op=stmt_operand(it)[3:].strip().lstrip('#')
            for n in ident_labels(op):
                c=P.labels.get(n)
                if c and reloc(c[0][0],c[0][1]):
                    t=at[c[0][0]].get(c[0][1])
                    if t is not None and t.kind=='I': addr_taken.add(t.idx)
        if it.kind=='D':
            op=stmt_operand(it)
            if op.startswith('EQU'):
                for n in ident_labels(op[4:]):
                    c=P.labels.get(n)
                    if c and reloc(c[0][0],c[0][1]):
                        t=at[c[0][0]].get(c[0][1])
                        if t is not None and t.kind=='I': addr_taken.add(t.idx)
scan_taken()
# routines: entries = call targets + address-taken
entries=set(t for t in calls.values() if t is not None)|addr_taken
rts_of={}
def reach(e):
    seen={e};st=[e];r=[]
    while st:
        x=st.pop()
        if x not in succ: continue
        if items[x].op in('RTS','RTI'): r.append(x)
        for y in succ[x]:
            if y not in seen: seen.add(y);st.append(y)
    return r
ret_sites=collections.defaultdict(list)
for c,t in calls.items():
    if t is not None and c+1<len(items): ret_sites[t].append(c+1)
rts_entries=collections.defaultdict(set)
for e in entries:
    for r in reach(e): rts_entries[r].add(e)
# ---------- use/def
def usedef(it):
    op=it.op;m=it.mode
    u=0;d=0
    if m in('absx','zpx','indx'): u|=FX
    if m in('absy','zpy','indy'): u|=FY
    if op=='LDA': d|=FA|FZ|FN
    elif op=='LDX': d|=FX|FZ|FN
    elif op=='LDY': d|=FY|FZ|FN
    elif op=='STA': u|=FA
    elif op=='STX': u|=FX
    elif op=='STY': u|=FY
    elif op=='STZ': pass
    elif op in('ADC','SBC'): u|=FA|FC; d|=FA|FC|FZ|FN|FV
    elif op=='CMP': u|=FA; d|=FC|FZ|FN
    elif op=='CPX': u|=FX; d|=FC|FZ|FN
    elif op=='CPY': u|=FY; d|=FC|FZ|FN
    elif op in('AND','ORA','EOR'): u|=FA; d|=FA|FZ|FN
    elif op in('ASL','LSR'):
        d|=FC|FZ|FN
        if m=='acc': u|=FA;d|=FA
    elif op in('ROL','ROR'):
        u|=FC;d|=FC|FZ|FN
        if m=='acc': u|=FA;d|=FA
    elif op in('INC','DEC'):
        d|=FZ|FN
        if m=='acc': u|=FA;d|=FA
    elif op in('INX','DEX'): u|=FX;d|=FX|FZ|FN
    elif op in('INY','DEY'): u|=FY;d|=FY|FZ|FN
    elif op=='BIT':
        u|=FA;d|=FZ
        if m!='imm': d|=FN|FV
    elif op=='TAX': u|=FA;d|=FX|FZ|FN
    elif op=='TAY': u|=FA;d|=FY|FZ|FN
    elif op=='TXA': u|=FX;d|=FA|FZ|FN
    elif op=='TYA': u|=FY;d|=FA|FZ|FN
    elif op=='TSX': d|=FX|FZ|FN
    elif op=='TXS': u|=FX
    elif op=='PHA': u|=FA
    elif op=='PLA': d|=FA|FZ|FN
    elif op=='PHX': u|=FX
    elif op=='PLX': d|=FX|FZ|FN
    elif op=='PHY': u|=FY
    elif op=='PLY': d|=FY|FZ|FN
    elif op=='PHP': u|=FC|FZ|FN|FV
    elif op=='PLP': d|=FC|FZ|FN|FV
    elif op in('CLC','SEC'): d|=FC
    elif op=='CLV': d|=FV
    elif op in('BCC','BCS'): u|=FC
    elif op in('BEQ','BNE'): u|=FZ
    elif op in('BMI','BPL'): u|=FN
    elif op in('BVC','BVS'): u|=FV
    elif op in('TSB','TRB'): u|=FA;d|=FZ
    return u,d
UD={}
for i,it in enumerate(items):
    if it.kind=='I': UD[i]=usedef(it)
live_in=[0]*len(items)
live_out=[0]*len(items)
unknown_call=set(i for i,t in calls.items() if t is None)
rts_all=set()
for r,es in rts_entries.items():
    if es&addr_taken: rts_all.add(r)
for i,it in enumerate(items):
    if i in succ and it.op in('RTS','RTI') and not rts_entries.get(i): rts_all.add(i)
def liveness():
    order=sorted(succ.keys(),reverse=True)
    changed=True;n=0
    while changed:
        changed=False;n+=1
        for i in order:
            it=items[i]
            out=0
            if it.kind=='I' and it.op=='JSR':
                t=it.tgt
                if t is None: out=ALLF
                else: out=live_in[t]
            elif it.kind=='I' and it.op in('RTS','RTI'):
                if i in rts_all: out=ALLF
                for e in rts_entries.get(i,()):
                    for rs in ret_sites.get(e,()): out|=live_in[rs]
            else:
                for s in succ[i]: out|=live_in[s]
                if it.kind=='I' and it.op=='JMP' and it.tgt is None: out=ALLF
            if it.kind=='I':
                u,d=UD[i]
                if it.op=='JSR':
                    inn=out
                    if t is not None:
                        pass
                else: inn=u|(out&~d)
            else: inn=out
            if inn!=live_in[i] or out!=live_out[i]:
                live_in[i]=inn;live_out[i]=out;changed=True
    return n

# ---------- stack depth audit
stack_pops=[]   # PLA-family executing at depth<=0: popping a return address
stack_rts=[]    # RTS with depth>0
def stack_audit():
    PUSH={'PHA','PHX','PHY','PHP'};POP={'PLA','PLX','PLY','PLP'}
    for e in entries:
        seen={}
        work=[(e,0)]
        while work:
            x,d=work.pop()
            if x in seen or x not in succ: continue
            seen[x]=d
            it=items[x]; nd=d
            if it.kind=='I':
                if it.op in PUSH: nd=d+1
                elif it.op in POP:
                    nd=d-1
                    if d<=0: stack_pops.append((x,d,e))
                elif it.op=='RTS' and d!=0: stack_rts.append((x,d,e))
            if it.kind=='I' and it.op=='JSR':
                work.append((x+1,nd)); continue
            for y in succ[x]: work.append((y,nd))
# ---------- code generation
OV={}          # (map,addr) -> (endaddr, text)
# (map,addr) -> n: a 6502 buffer that runs on over the code after it (the BBC's F_SR overlays F_INIT, run once):
# the data that ends at addr gets n zero bytes more, so link.py packs nothing there (see emit_gap)
DATAPAD={}
# (map,addr) of BBC bytes in gaps (SKIP workspace, padding) that nothing in the port reads or writes: never emitted
# (emit_gap and the leftover-refs pass skip them; a label still used there fails the assembly). ovr.d: DROP(mp,a,b)
GAPDROP=set()
# data chunks written by overrides (mp, addr, text): link.py makes each a data chunk of its own (addr's low byte = its
# page offset, as for BBC data: 0 = page aligned); with no L/O label users it is fixed data, seen by every segment
XDATA=[]
LALIAS={}   # label -> label (link.py rewrites every use)
XASSERT=[]  # assembler ASSERT expressions appended to the build (ovr.d)
def DROP(mp,a,b):
    for x in range(a,b): GAPDROP.add((mp,x))
BITN=set()     # (map,addr) of BIT abs/zp items whose Z and V the overrides declare dead (x6z then tests N only, no zbit)
ACCINL=set()   # (map,addr) of LDA #m : TSB/TRB &FE34 TSB/TRB items to compile in line (link.py @ACC), hot sites only
HWOPS=[]
def is_hw(v): return v is not None and 0xFC00<=v<0xFF00
_INDKEEP=re.compile(r"^(LD A,\(HL\)|LD \(HL\),[A-E]|(ADD A,|ADC A,|SUB |SBC A,|AND |OR |XOR |CP )(\(HL\)|\d+|[A-E])|INC A|DEC A|CPL|CCF|SCF|PUSH AF|POP AF|EX AF,AF'|(RL|RR|SLA|SRL|INC|DEC) \(HL\))$")
class Gen:
    def __init__(g,mp):
        g.mp=mp; g.o=[]; g.cs='N'; g.dead=False; g.hk=None; g.hv=None; g.ind=None
    def E(g,*l):
        for x in l:
            g.o.append('  '+x)
            # (zp),Y / (zp) address in HL (g.ind): kept only across instructions that leave HL, D and E alone
            if g.ind is not None and not _INDKEEP.match(x): g.ind=None
            # HL value tracking
            t=x.split()[0]
            if t in('CALL','RET','JP','JR','DJNZ','EXX','POP') or x in('EX DE,HL',):
                if t!='JP' or True: g.hk=None; g.hv=None; g.ind=None
            elif x.startswith('LD HL,') or x.startswith('ADD HL') or x.startswith('LD H,') or x.startswith('INC HL') or x.startswith('DEC HL') or x.startswith('LD SP') :
                g.hk=None; g.hv=None; g.ind=None
            elif x.startswith('LD L,') or x.startswith('INC L') or x.startswith('DEC L'):
                g.hv=None
            elif re.match(r'LD \((?:0\+\()?[LO][A-Z0-9]*_[0-9A-F]{4}.*\),[A-E]$',x):
                # a store to a code-or-data label: link.py turns it into LD HL,x : CALL zw.. when x is code in another segment
                g.hk=None; g.hv=None; g.ind=None
    def lab(g,n): g.o.append(n+':'); g.hk=None; g.hv=None; g.ind=None
    def ldhl(g,e,num=None):
        """HL := address e (num = its value when low RAM)"""
        if num is not None and num<256:
            if g.hv==num: return
            if g.hk==0: g.E(f'LD L,{num}')
            else: g.E(f'LD HL,{num}')
            g.hk=0; g.hv=num
        else:
            if g.hv==e: return
            g.E(f'LD HL,{e}'); g.hv=e
def ccur(it):
    """operand value effective from snapshot (init-time SMC)"""
    return it.val
def operand_expr(it,addr_ctx=True):
    """Z80 expr for the address operand of it"""
    v=it.val
    if (it.map,it.addr) in OPFIX: return OPFIX[(it.map,it.addr)]
    if v<LOWTOP and not smc_operand_changed(it): return str(v)
    txt=stmt_operand(it)[3:].strip()
    # strip mode syntax
    t=txt
    t=re.sub(r'\s*,\s*[XYxy]\s*$','',t)
    if it.mode in('indy','indx','ind'):
        t=re.sub(r'^\(','',t); t=re.sub(r'\)\s*(,\s*[Yy])?$','',t); t=re.sub(r',\s*[Xx]$','',t)
    if smc_operand_changed(it): return locate(it,v_snap(it))
    ids=ident_labels(t)
    best=None
    for n in ids:
        cc=P.labels.get(n)
        if not cc: continue
        for c in cc:
            if c[1] is None or not reloc(c[0],c[1]): continue
            d=v-c[1]
            if -300<=d<=4200:
                k=(0 if c[0]==it.map else 1,abs(d))
                if best is None or k<best[0]: best=(k,c,d)
    if best:
        _,c,d=best
        tt=cover[c[0]].get(v)
        if tt is not None and tt.kind=='I' and v!=tt.addr and 0<=d<=3: return lab(c[0],v,it)
        return f'0+({lab(c[0],c[1],it)}{d:+d})'
    return locate(it,v)
def smc_operand_changed(it):
    if it.map in('WS','CFG'): return False
    b=[snapbyte(it.map,it.addr+k) for k in range(len(it.bytes))]
    return bytes(b)!=it.bytes
def v_snap(it):
    b=[snapbyte(it.map,it.addr+k) for k in range(len(it.bytes))]
    return b[1]|(b[2]<<8) if len(b)==3 else b[1]
def bbc_eval(it,ex):
    t=ex
    out=[]
    for k in tok.findall(t):
        if k.isspace(): continue
        if k.startswith('&'): out.append(str(int(k[1:],16)))
        elif k.startswith('%') and len(k)>1: out.append(str(int(k[1:],2)))
        elif k=='LO': out.append('lo_')
        elif k=='HI': out.append('hi_')
        elif k=='DIV': out.append('//')
        elif k=='MOD': out.append('%')
        elif k=='AND': out.append('&')
        elif k=='OR': out.append('|')
        elif k=='EOR': out.append('^')
        elif k=='P%': out.append(str(it.addr))
        elif re.match(r'[A-Za-z_]',k) and k not in KW:
            c=choose_label(k,it=it)
            if c: out.append(str(c[1]))
            elif P.cval(k,it.line) is not None: out.append(str(P.cval(k,it.line)))
            elif k in P.sym: out.append(str(P.sym[k]))
            else: return None
        else: out.append(k)
    try: return eval(' '.join(out),{'lo_':lambda x:x&255,'hi_':lambda x:(x>>8)&255})
    except Exception: return None
def imm_expr(it):
    v=it.val
    if (it.map,it.addr) in IMMFIX: return str(IMMFIX[(it.map,it.addr)])
    if smc_operand_changed(it): return str(v_snap(it))
    t=stmt_operand(it)[3:].strip().lstrip('#').strip()
    ids=ident_labels(t)
    if ids and re.search(r'LO\(|HI\(|MOD 256|DIV 256',t):
        rl=[n for n in ids if (choose_label(n,it=it) and reloc(*choose_label(n,it=it)[:2]))]
        if len(rl)==1 or (not rl):
            e,isr=zexpr(it,t,True)
            if e is not None and isr:
                bv=bbc_eval(it,t)
                if bv is None or (bv&255)!=v: W(f'IMM UNVERIFIED {it.map}:{it.addr:04X} {t} = {bv} want {v}')
                return e
        elif len(rl)>1: W(f'imm multi-label: {it.map}:{it.addr:04X} {t}')
    return str(v)
def opmark(g,it):
    """if it is an SMC target, define the operand label to the next emitted Z80 instruction's operand"""
    if (it.map,it.addr) in smc_targets:
        g.o.append(f'O{it.map}_{it.addr:04X} EQU $+1')
SCRZP={0x0A,0x0E,0x10,0x12,0x14,0xDC,0xDE,0xD2,0xD4,0xD6,0xD8,0xDA,0x19,0x21,0x16,0x1A}
ALIGNCHK=set()
def e_ok_aligned(it,e):
    return e.isdigit() or True
def scrabs(it):
    return it.mode in('abs','absx','absy') and it.val is not None and 0x4000<=it.val<0x7000 and operand_expr(it).isdigit()
def hl_addr(g,it,guard):
    hl_addr0(g,it,guard)
    if scrabs(it): g.E('CALL zxl')
def hl_addr0(g,it,guard):
    m=it.mode
    e=operand_expr(it)
    if m in('abs','zp'):
        if (it.map,it.addr) in smc_targets: opmark(g,it); g.E(f'LD HL,{e}')
        else: g.ldhl(e,int(e) if e.isdigit() else None)
    elif m in('absx','absy') and (it.val&255)==0 and (it.map,it.addr) not in smc_targets and e_ok_aligned(it,e) and not scrabs(it):
        rr='C' if m.endswith('x') else 'E'
        hi=(it.val>>8) if e.isdigit() else f'HIGH({e})'
        if g.hk!=hi: g.E(f'LD H,{hi}'); g.hk=hi; g.hv=None
        g.E(f'LD L,{rr}'); g.hv=None
        if not e.isdigit(): ALIGNCHK.add(e)
    elif m in('absx','zpx','absy','zpy'):
        r='BC' if m.endswith('x') else 'DE'
        k=(m,e)
        if g.ind==k and (it.map,it.addr) not in smc_targets: return    # same base and index as just before (LDA t,X : ADC : STA t,X)
        if guard: g.E("EX AF,AF'")
        opmark(g,it); g.E(f'LD HL,{e}',f'ADD HL,{r}')
        if m in('zpx','zpy'): g.E('LD H,0')
        if guard: g.E("EX AF,AF'")
        if (it.map,it.addr) not in smc_targets: g.ind=k
    elif m in('indy','ind'):
        # the same pointer (and Y) as the instruction before, HL untouched since (EOR (SC),Y : STA (SC),Y): reuse HL
        k=(m,e)
        if g.ind==k and (it.map,it.addr) not in smc_targets: return
        if m=='indy':
            if guard: g.E("EX AF,AF'")
            opmark(g,it); g.E(f'LD HL,({e})','ADD HL,DE')
            if guard: g.E("EX AF,AF'")
        else: opmark(g,it); g.E(f'LD HL,({e})')
        if it.val in SCRZP: g.E('CALL zxl')
        g.ind=k
    else: raise Exception(it)
def carry_alive(g,i):
    return g.cs in('N','I') and bool(live_out[i]&FC)
def needs_guard(g,it,i):
    """address calc clobbers Z80 carry: must we save it?"""
    if it.mode not in('absx','zpx','absy','zpy','indy'): return False
    if it.mode in('absx','absy') and (it.val&255)==0 and (it.map,it.addr) not in smc_targets: return False
    u,d=UD[i]
    if g.cs not in('N','I'): return False
    if u&FC: return True
    if d&FC: return False
    return bool(live_out[i]&FC)
def mat(g,i,need,live_nz):
    """make the Z80 carry hold the 6502 carry ('N') or its inverse ('I')"""
    if g.cs==need: return
    if g.cs in('N','I'): g.E('CCF'); g.cs=need; return
    want=g.cs if need=='N' else 1-g.cs
    if want: g.E('SCF')
    else:
        if live_nz: g.E('SCF','CCF')
        else: g.E('OR A')
    g.cs=need
def nztest(g,i,reg='A'):
    lo=live_out[i]
    if not lo&(FZ|FN): return
    if reg=='A':
        if carry_alive(g,i): g.E('INC A','DEC A')
        else: g.E('OR A')
    else: g.E(f'INC {reg}',f'DEC {reg}')
def fail(it,msg): W(f'{msg}: {it.map}:{it.addr:04X} {it.op} {it.arg}')
def memop(g,i,it,z):
    """ALU op with memory or imm: z like 'ADC A,' / 'AND ' """
    if it.mode=='imm':
        opmark(g,it); g.E(f'{z}{imm_expr(it)}')
    else:
        hl_addr(g,it,needs_guard(g,it,i)); g.E(f'{z}(HL)')
def gen(g,i,it):
    op=it.op;m=it.mode;lo=live_out[i]
    nzl=bool(lo&(FZ|FN))
    if m in('abs','absx','absy') and is_hw(it.val):
        return hw(g,i,it)
    if op=='LDA':
        if (it.map,it.addr) in OPVAR: g.E(f'LD A,(O{it.map}_{it.addr:04X})')
        elif m=='imm': opmark(g,it); g.E(f'LD A,{imm_expr(it)}')
        elif m in('abs','zp') and not scrabs(it): opmark(g,it); g.E(f'LD A,({operand_expr(it)})')
        else: hl_addr(g,it,needs_guard(g,it,i)); g.E('LD A,(HL)')
        nztest(g,i)
    elif op in('LDX','LDY'):
        r='C' if op=='LDX' else 'E'
        if m=='imm': opmark(g,it); g.E(f'LD {r},{imm_expr(it)}')
        else: hl_addr(g,it,needs_guard(g,it,i)); g.E(f'LD {r},(HL)')
        nztest(g,i,r)
    elif op=='STA' and m=='ind' and it.val==0x14 and items[i-1].op=='LDA' and items[i-1].mode=='imm' and items[i-1].val in(0x60,0x99): pass
    elif op=='STA':
        if m in('abs','zp') and not scrabs(it): opmark(g,it); g.E(f'LD ({operand_expr(it)}),A')
        else: hl_addr(g,it,needs_guard(g,it,i)); g.E('LD (HL),A')
    elif op in('STX','STY'):
        r='C' if op=='STX' else 'E'
        hl_addr(g,it,needs_guard(g,it,i)); g.E(f'LD (HL),{r}')
    elif op=='STZ':
        hl_addr(g,it,needs_guard(g,it,i)); g.E('LD (HL),0')
    elif op=='ADC':
        if m not in('imm',): 
            hl_addr(g,it,needs_guard(g,it,i))
        if g.cs==0: z='ADD A,'
        else:
            if g.cs!='N': mat(g,i,'N',False)
            z='ADC A,'
        if m=='imm': opmark(g,it); g.E(f'{z}{imm_expr(it)}')
        else: g.E(f'{z}(HL)')
        g.cs='N'
    elif op=='SBC':
        if m!='imm': hl_addr(g,it,needs_guard(g,it,i))
        if g.cs==1: z='SUB '
        else:
            if g.cs!='I': mat(g,i,'I',False)
            z='SBC A,'
        if m=='imm': opmark(g,it); g.E(f'{z}{imm_expr(it)}')
        else: g.E(f'{z}(HL)')
        g.cs='I'
    elif op=='CMP':
        memop(g,i,it,'CP '); g.cs='I'
    elif op in('CPX','CPY'):
        r='C' if op=='CPX' else 'E'
        adead=not lo&FA
        if m=='imm':
            if adead: g.E(f'LD A,{r}'); opmark(g,it); g.E(f'CP {imm_expr(it)}')
            else: g.E('LD L,A',f'LD A,{r}'); opmark(g,it); g.E(f'CP {imm_expr(it)}','LD A,L')
        else:
            hl_addr(g,it,False)
            if adead: g.E(f'LD A,{r}','CP (HL)')
            else: g.E('LD L,(HL)','LD H,A',f'LD A,{r}','CP L','LD A,H')
        g.cs='I'
    elif op in('AND','ORA','EOR'):
        z={'AND':'AND ','ORA':'OR ','EOR':'XOR '}[op]
        if carry_alive(g,i):
            # preserve 6502 carry across the logic op
            ie=imm_expr(it) if m=='imm' and (it.map,it.addr) not in smc_targets else None
            kv=int(ie) if ie is not None and ie.isdigit() else None
            if kv is not None and op=='AND': nb=[b for b in range(8) if not kv>>b&1]
            elif kv is not None and op=='ORA': nb=[b for b in range(8) if kv>>b&1]
            else: nb=None
            # carry-safe forms: CPL (EOR #&FF) and SET/RES n,A leave the carry (and V) alone; INC A : DEC A then
            # sets S and Z (and P/V: only where the 6502 V is dead)
            if kv is not None and ((op=='EOR' and kv==255) or (nb is not None and len(nb)<=2)) and not (nzl and lo&FV):
                if op=='EOR': g.E('CPL')
                else: g.E(*[('RES' if op=='AND' else 'SET')+f' {b},A' for b in nb])
            elif m=='imm':
                g.E('PUSH AF'); opmark(g,it); g.E(f'{z}{imm_expr(it)}','LD L,A','POP AF','LD A,L')
            else:
                hl_addr(g,it,needs_guard(g,it,i)); g.E('LD L,(HL)','PUSH AF',f'{z}L','LD L,A','POP AF','LD A,L')
            if nzl: g.E('INC A','DEC A')
        elif op=='EOR' and m=='imm' and not nzl and (it.map,it.addr) not in smc_targets and imm_expr(it)=='255': g.E('CPL')
        else:
            memop(g,i,it,z)
    elif op in('ASL','LSR'):
        if m=='acc': g.E('ADD A,A' if op=='ASL' else 'SRL A')
        else:
            hl_addr(g,it,False); g.E('SLA (HL)' if op=='ASL' else 'SRL (HL)')
        g.cs='N'
    elif op in('ROL','ROR'):
        if m!='acc': hl_addr(g,it,needs_guard(g,it,i))
        mat(g,i,'N',False)
        if m=='acc':
            if nzl: g.E('RL A' if op=='ROL' else 'RR A')
            else: g.E('RLA' if op=='ROL' else 'RRA')
        else: g.E(('RL' if op=='ROL' else 'RR')+' (HL)')
        g.cs='N'
    elif op in('INC','DEC'):
        if m=='acc': g.E(f'{op} A')
        else:
            hl_addr(g,it,needs_guard(g,it,i)); g.E(f'{op} (HL)')
    elif op=='INX': g.E('INC C')
    elif op=='DEX': g.E('DEC C')
    elif op=='INY': g.E('INC E')
    elif op=='DEY': g.E('DEC E')
    elif op=='TAX': g.E('LD C,A'); nztest(g,i)
    elif op=='TAY': g.E('LD E,A'); nztest(g,i)
    elif op=='TXA': g.E('LD A,C'); nztest(g,i)
    elif op=='TYA': g.E('LD A,E'); nztest(g,i)
    elif op=='BIT':
        if m=='imm':
            if lo&FC and g.cs in('N','I'): g.E('LD L,A',"EX AF,AF'",'LD A,L'); opmark(g,it); g.E(f'AND {imm_expr(it)}','LD A,L',"EX AF,AF'",'LD A,L'); fail(it,'BIT# carry')
            else: g.E('LD L,A'); opmark(g,it); g.E(f'AND {imm_expr(it)}','LD A,L')
            return
        want=lo&(FZ|FN|FV)
        if (it.map,it.addr) in BITN: want&=FN     # an override asserts: only N is read after this BIT
        if want==0: return
        if want==FN and m in('abs','zp') and not (is_hw(it.val)):
            hl_addr(g,it,False); g.E('LD L,(HL)','INC L','DEC L')
            return
        hl_addr(g,it,needs_guard(g,it,i)); g.E('CALL zbit')
    elif op=='PHA': g.E('PUSH AF')
    elif op=='PLA' and i in DROP1: g.E('CALL zdrop')
    elif op=='PLA' and i in DROP2: pass
    elif op=='PLA':
        if lo&FC and g.cs in('N','I') or (lo&(FV)):
            g.E('POP HL','LD A,H'); nztest(g,i)
        else:
            g.E('POP AF')
            if nzl: g.E('OR A')
    elif op=='PHX': g.E('LD H,C','PUSH HL')
    elif op=='PHY': g.E('LD H,E','PUSH HL')
    elif op=='PLX': g.E('POP HL','LD C,H'); nztest(g,i,'C')
    elif op=='PLY': g.E('POP HL','LD E,H'); nztest(g,i,'E')
    elif op=='PHP':
        mat(g,i,'N',True); g.E('PUSH AF')
    elif op=='PLP':
        g.E('LD H,A','POP AF','LD A,H'); g.cs='N'
    elif op=='CLC': g.cs=0
    elif op=='SEC': g.cs=1
    elif op=='CLV':
        if lo&FV: g.E('CALL zclv')
    elif op=='CLD': pass
    elif op=='SEI': g.E('DI')
    elif op=='CLI': g.E('EI')
    elif op=='NOP': pass
    elif op in BR: branch(g,i,it)
    elif op=='JMP' and (it.map,it.addr) in RUNSLOT:
        g.E(f'LD HL,(O{it.map}_{it.addr:04X})','JP zrun')
    elif op=='JMP':
        if it.tgt is None and it.val==0xFFFF:
            opmark(g,it); g.E('JP '+(operand_expr(it) if smc_operand_changed(it) else '0'))
        else:
            tl=items[it.tgt] if it.tgt is not None else None
            if tl is not None and live_in[it.tgt]&FC: mat(g,i,'N',True)
            if tl is None: fail(it,'JMP unknown'); g.E('JP 0')
            else:
                if (it.map,it.addr) in smc_targets:
                    opmark(g,it); g.E(f'JP {zfar_expr(tl,it)}')
                else: g.o.append(f'@J  {zlabel(tl)}')
    elif op in('JSR','JMP') and (it.map,it.addr) in RUNSLOT:
        g.E(f'LD HL,(O{it.map}_{it.addr:04X})',('CALL' if op=='JSR' else 'JP')+' zrun')
    elif op=='JSR' and it.tgt is not None and items[i+1].kind=='I' and items[i+1].op=='RTS' and it.tgt not in NOTAIL and (it.map,it.addr) not in smc_targets:
        tl=items[it.tgt]
        mat(g,i,'N',True) if (live_in[it.tgt]&FC or live_out[i+1]&FC) else None
        g.o.append(f'@J  {zlabel(tl)}'); g.hk=None; g.hv=None; g.ind=None
    elif op=='JSR':
        tl=items[it.tgt] if it.tgt is not None else None
        if tl is None or live_in[it.tgt]&FC: mat(g,i,'N',True)
        if (it.map,it.addr) in smc_targets or tl is None:
            opmark(g,it)
            if tl is None and it.val==0xFFF7: g.E('CALL zoscli')
            elif tl is None: g.E('CALL '+(operand_expr(it) if smc_operand_changed(it) else 'zbadcall'))
            else: g.E(f'CALL {zfar_expr(tl,it)}')
        else:
            g.o.append(f'@C {zlabel(tl)}'); g.hk=None; g.hv=None; g.ind=None
        g.cs='N'
    elif op=='RTS':
        if lo&FC: mat(g,i,'N',True)
        g.E('RET')
    elif op=='RTI':
        g.E('RET')
    elif op in('TSB','TRB'):
        if lo&FZ: fail(it,'TSB Z live')
        hl_addr(g,it,False)
        if op=='TSB': g.E('PUSH AF','OR (HL)','LD (HL),A','POP AF')
        else: g.E('PUSH AF','CPL','AND (HL)','LD (HL),A','POP AF')
    elif op=='TSX': g.E('LD (zspsave),SP')
    elif op=='TXS':
        p=items[i-1]
        if p.op=='LDX' and p.mode=='imm' and p.val==0xFF: g.E('LD SP,zstack')
        else: g.E('LD SP,(zspsave)')
    elif op=='SED': pass
    else: fail(it,'unhandled '+op)
def zlabel(t): return f'L{t.map}_{t.addr:04X}'
def after_branch(g): pass
def branch(g,i,it):
    op=it.op
    t=items[it.tgt] if it.tgt is not None else None
    if t is None: fail(it,'branch unknown'); return
    tc=bool(live_in[it.tgt]&FC)
    L=zlabel(t)
    lo=live_out[i]
    if op=='BRA':
        if tc: mat(g,i,'N',True)
        g.o.append(f'@J  {L}'); return
    if op in('BEQ','BNE','BMI','BPL','BVC','BVS'):
        if tc and g.cs!='N': mat(g,i,'N',True)
        c={'BEQ':'Z','BNE':'NZ','BMI':'M','BPL':'P','BVC':'PO','BVS':'PE'}[op]
        g.o.append(f'@J {c} {L}')
        return
    # carry branches
    if g.cs in(0,1):
        take=(g.cs==1)==(op=='BCS')
        if take:
            if tc: mat(g,i,'N',True)
            g.o.append(f'@J  {L}')
        return
    if tc and g.cs!='N': mat(g,i,'N',True)
    c={('BCC','N'):'NC',('BCS','N'):'C',('BCC','I'):'C',('BCS','I'):'NC'}[(op,g.cs)]
    if (it.map,it.addr) in BRSLOT:
        g.o.append(f'O{it.map}_{it.addr:04X} EQU $+1'); g.E(f'JP {c},{L}'); return
    g.o.append(f'@J {c} {L}')
HWLOG=collections.Counter()
_JT=[]
def _jtgts():
    # items reached other than by falling through from the item before
    if not _JT: _JT.append({y for x,ys in succ.items() for y in ys if y!=x+1})
    return _JT[0]
def hw(g,i,it):
    v=it.val;op=it.op
    if v==0xFE30: return
    if v==0xFE34:
        # LDA #m : TSB/TRB &FE34 with no other way in: CALL zacc_set<m>/zacc_clr<m>, which link.py makes per segment
        # (constant config byte, A and F kept): 16 NOPs less on an X flip
        xm=op in('TSB','TRB') and i>0 and items[i-1].kind=='I' and items[i-1].op=='LDA' and items[i-1].mode=='imm' \
            and i not in _jtgts()
        if xm and (it.map,it.addr) in ACCINL and items[i-1].val&4:
            # hot site (ACCINL, from the overrides): in line (link.py @ACC: A ends = m as the 6502 leaves it)
            g.hk=None; g.hv=None; g.ind=None; g.o.append(f"@ACC {'set' if op=='TSB' else 'clr'} {items[i-1].val} A")
        elif xm: g.E(f"CALL zacc_{'set' if op=='TSB' else 'clr'}{items[i-1].val}")
        elif op=='TSB': g.E('CALL zacc_tsb')
        elif op=='TRB': g.E('CALL zacc_trb')
        elif op=='STA': g.E('CALL zacc_sta')
        elif op=='LDA': g.E('LD A,(zaccv)'); nztest(g,i)
        else: fail(it,'acccon')
        return
    HWLOG[f'{op} &{v:04X} {it.map}:{it.addr:04X}']+=1
    if op=='LDA':
        g.E(f'LD A,{0x38 if v==0xFE40 else 0}'); nztest(g,i)
    elif op=='LDX': g.E('LD C,0')

def zfar_expr(t,it): return '@F'+zlabel(t)+'@'
joinset=set()
NOTAIL=set()
BRT={it.tgt for it in items if it.kind=='I' and it.tgt is not None}
DROP1=set();DROP2=set()
BRSLOT={('B5d',0x8DA7)}
OPVAR={('M',0x74CD)}
RUNSLOT=set()   # (rebase: the old JSR-into-run sites are gone upstream; every run user is native)
SKIPIT=set()
NOREL={'r_run0'}
# opcode slots: address -> (kind)
JSLOT={('M',0x283B),('M',0x285F),('B6',0x8AF1),('B6',0x8B08),('M',0x3BCB),('M',0x3BEE)}   # (+ stle, stlm: STARS1 copies hstp's opcode into them)
IMMFIX={}   # (map,addr) -> z80 value
def imfix(mp,a,v): IMMFIX[(mp,a)]=v
for a,v in ((0x2FAB,0x00),(0x2FB4,0xC9)): imfix('M',a,v)            # pxr: NOP / RET
for a,v in ((0x2FB0,0xC3),(0x2FB9,0x21)): imfix('M',a,v)            # hstp,hsop: JP / LD HL,nn
for a,v in ((0x8AB5,0x0D),(0x8AF9,0x0E),(0x89E5,0xC3),(0x8A06,0x21),(0x8A11,0x0C),(0x8A1C,0x0D),(0x8A7E,0x0C),(0x8AC0,0x0C),(0x8AE7,0x0C),(0x8B08,0x0D),(0x8B0D,0x2E),(0x8B15,0xC9)): imfix('B6',a,v)
OPFIX={('B7c',0x8032):'zswap',('B7c',0x8049):'zswap',('B7c',0x804E):'zswap'}
class Chunk:
    def __init__(c,kind,mp,addr): c.kind=kind;c.mp=mp;c.addr=addr;c.lines=[];c.size=0;c.end=addr;c.seg=None;c.org=None
def emit_map(mp):
    g=Gen(mp); L=maps[mp]; chunks=[]
    cur=[None]
    emitted=set()
    def start(kind,addr):
        if cur[0] is None or cur[0].kind!=kind:
            flush()
            cur[0]=Chunk(kind,mp,addr)
    def flush():
        if cur[0] is not None:
            cur[0].lines=g.o; g.o=[]
            chunks.append(cur[0]); cur[0]=None
    prev_end=None;k=0;prevk=None
    while k<len(L):
        it=L[k]; i=it.idx
        if k>0: prevk=L[k-1].kind
        if i in SKIPIT:
            if prev_end is not None and it.addr>prev_end:
                start('data',prev_end); emit_gap(g,mp,prev_end,it.addr)
                for x in range(prev_end,it.addr): emitted.add(x)
            flush(); prev_end=it.end; k+=1; continue
        ov=OV.get((mp,it.addr))
        if ov is not None:
            # data in a gap before an override is emitted as before a compiled item (it was dropped: TGINT_C's
            # keys, B7c 805F-8066, went when S% at 8067 became an empty override, and DKS3 toggled the wrong options)
            if prev_end is not None and it.addr>prev_end and not (mp=='M' and prev_end<0x4000 and it.addr>=0x7000):
                gap=[x for x in range(prev_end,it.addr) if x in refs[mp]]
                if gap or it.addr-prev_end>=256 or prevk=='D':
                    start('data',prev_end); emit_gap(g,mp,prev_end,it.addr)
                    for x in range(prev_end,it.addr): emitted.add(x)
            endaddr,text=ov
            start('code',it.addr)
            g.lab(f'L{mp}_{it.addr:04X}')
            for ln in text.split('\n'):
                if ln.strip(): g.o.append(ln.strip() if (ln.strip().endswith(':') or ln.strip()[0]=='@') else '  '+ln.strip())
            # (to the first item at or past the end: an override may end where data or a gap follows, ovr.py's _okr)
            while k<len(L) and L[k].addr<endaddr: k+=1
            g.cs='N'; g.dead=False; g.hk=None; g.hv=None; g.ind=None
            prev_end=endaddr
            continue
        if prev_end is not None and it.addr>prev_end:
            gap=[x for x in range(prev_end,it.addr) if x in refs[mp]]
            if mp=='M' and prev_end<0x4000 and it.addr>=0x7000: gap=[]; prev_end=it.addr; flush()
            # (a gap between code and data that nothing references is the BBC's alignment padding, e.g. B4 &907D-&90FF
            # before log: not emitted; a reference into it, even log-1,X's, puts its address in refs)
            padonly=not gap and prevk=='I' and it.kind=='D' and it.addr-prev_end<256 and (mp,it.addr) not in DATAPAD
            if (gap or it.addr-prev_end>=256 or it.kind=='D' or prevk=='D') and not padonly:
                start('data',prev_end); emit_gap(g,mp,prev_end,it.addr)
                for x in range(prev_end,it.addr): emitted.add(x)
        if it.kind=='D' and all((mp,x) in GAPDROP for x in range(it.addr,it.end)):
            # a dropped data item: no bytes and no label (a use left anywhere fails the assembly)
            for x in range(it.addr,it.end): emitted.add(x)
            prev_end=it.end; k+=1; continue
        if it.kind=='D' and i not in skipbyte:
            start('data',it.addr)
            emit_data(g,mp,it)
            for x in range(it.addr,it.end): emitted.add(x)
            g.cs='N'; prev_end=it.end; k+=1
            continue
        start('code',it.addr)
        isjoin=bool(it.labels) or i in addr_taken or i in joinset or i in BRT
        slot=(mp,it.addr) in JSLOT
        if isjoin:
            if live_in[i]&FC and g.cs!='N' and not g.dead: mat(g,i,'N',True)
            g.cs='N'
        if it.op=='RTS' and (live_out[i]&FC): mat(g,i,'N',True)
        if isjoin: g.lab(f'L{mp}_{it.addr:04X}')
        else: g.o.append(f'L{mp}_{it.addr:04X}:')
        if i in skipbyte:
            n=items[i+1]
            g.o.append(f'@J  L{mp}_{n.end:04X}'); joinset.add(i+2)
        elif slot:
            if it.op=='BRA': tgt=it.val; op0=0xC3
            else: tgt=it.addr+2+(it.val if it.val<128 else it.val-256); op0=0x21
            joinset.add(at[mp][tgt].idx)
            if live_in[at[mp][tgt].idx]&FC: mat(g,i,'N',True)
            if snapbyte(mp,it.addr)==0x80: op0=0xC3
            elif snapbyte(mp,it.addr)==0x89: op0=0x21
            else: W(f'slot {mp}:{it.addr:04X} {snapbyte(mp,it.addr):02X}')
            g.E(f'DB {op0}',f'DW L{mp}_{tgt:04X}')
        else:
            gen(g,i,it)
        g.dead=it.op in UNCOND if it.kind=='I' else False
        prev_end=it.end; k+=1
    flush()
    return chunks,emitted
deflab=set()
SYMD=set()
def emit_gap(g,mp,a,b):
    run=[]
    def fl():
        nonlocal run
        if run: g.E('DB '+','.join(map(str,run))); run=[]
    wasc=False
    def pad(x):
        if (mp,x) in DATAPAD and x>a and x-1 not in cover[mp]:
            fl()
            for k in range(0,DATAPAD[(mp,x)],32): g.E('DB '+','.join(['0']*min(32,DATAPAD[(mp,x)]-k)))
    nskip=0
    for x in range(a,b):
        pad(x)
        # bytes covered by code elsewhere keep their room (zeros), relative to the chunk: a DS to the BBC page
        # offset (as before) padded up to 255 bytes when the chunk itself is not page-offset aligned
        if x in cover[mp]: fl(); nskip+=1; continue
        if (mp,x) in GAPDROP:
            fl()
            if nskip: g.o.append(f' DS {nskip},0'); nskip=0
            continue
        if nskip: g.o.append(f' DS {nskip},0'); nskip=0
        if (x in refs[mp] or x==a) and (mp,x) not in deflab:
            fl(); deflab.add((mp,x)); g.lab(f'L{mp}_{x:04X}')
        run.append(snapbyte(mp,x))
        if len(run)>=32: fl()
    fl(); pad(b)
PTRDATA={('B4',0xA37D):'LHZ_C143'}
def split_args(t):
    out=[];d=0;c=''
    for ch in t:
        if ch=='(': d+=1
        if ch==')': d-=1
        if ch==',' and d==0: out.append(c);c=''
        else: c+=ch
    out.append(c)
    return [x.strip() for x in out]
_sp={}
def stmtpos(it):
    if not _sp:
        last=None;n=0
        for x in items:
            if x.kind=='D':
                if x.stmt!=last: last=x.stmt;n=0
                _sp[x.idx]=n;n+=1
    return _sp.get(it.idx,0)
def emit_data(g,mp,it):
    op=stmt_operand(it)
    if it.addr in refs[mp] or it.labels: g.lab(f'L{mp}_{it.addr:04X}')
    if (mp,it.addr) in PTRDATA:
        refs['HZ'].add(0xC143)
        if len(it.bytes)==2: g.E(f'DW {PTRDATA[(mp,it.addr)]}')
        else: g.E(f'DB LOW({PTRDATA[(mp,it.addr)]})')
        return
    if (mp,it.addr-1) in PTRDATA:
        g.E(f'DB HIGH({PTRDATA[(mp,it.addr-1)]})'); return
    b=[snapbyte(mp,it.addr+k) for k in range(len(it.bytes))]
    for x in range(it.addr+1,it.end):
        pass
    args=None
    if (op.startswith('EQUW') or op.startswith('EQUB')) and ident_labels(op[4:]):
        args=split_args(op[4:])
        pos=stmtpos(it)
        if pos<len(args):
            ex=args[pos]
            if op.startswith('EQUW') and len(it.bytes)==2:
                e,isr=zexpr(it,ex,True)
                if isr and bytes(b)==it.bytes:
                    bv=bbc_eval(it,ex)
                    if bv is None or (bv&0xFFFF)!=(b[0]|b[1]<<8): W(f'DW UNVERIFIED {mp}:{it.addr:04X} {ex} = {bv}')
                    else:
                        SYMD.add((mp,it.addr)); SYMD.add((mp,it.addr+1)); g.E(f'DW {e}'); return
            if op.startswith('EQUB') and len(it.bytes)==1 and re.search(r'LO\(|HI\(|MOD 256|DIV 256',ex) and not re.search(r'\b[a-z]\b',ex):   # (a FOR variable is not a label)
                e,isr=zexpr(it,ex,True)
                if isr and bytes(b)==it.bytes:
                    bv=bbc_eval(it,ex)
                    if bv is None or (bv&255)!=b[0]: W(f'DB UNVERIFIED {mp}:{it.addr:04X} {ex} = {bv}')
                    else:
                        SYMD.add((mp,it.addr)); g.E(f'DB {e}'); return
    # refs inside a multi-byte item
    for x in range(len(b)):
        if it.addr+x in refs[mp] and x>0: g.lab(f'L{mp}_{it.addr+x:04X}')
        g.E(f'DB {b[x]}')
    if (mp,it.addr)==('B4',0xA8AC): g.E('DB 0xA5,0x79')   # ll51yt's last read runs into the next instruction
