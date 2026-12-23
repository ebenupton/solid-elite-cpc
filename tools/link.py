#!/usr/bin/env python3
"""Phase-1 driver: generate, place, write one sjasmplus file, assemble."""
import sys,subprocess,re,os
sys.argv=['x6z']
from x6z import *
import x6z
import glob
RTX=[]
# origin markers for tools/z80flow (comments only): where each override / RTX block was defined
def _ovsite():
    f=sys._getframe(2); inner=outer=None
    while f is not None:
        fn=f.f_code.co_filename
        if '/ovr.d/' in fn or fn.endswith('/ovr.py'):
            if inner is None and not (fn.endswith('/ovr.py') and f.f_code.co_name=='O'): inner=(os.path.basename(fn),f.f_lineno)
            outer=(os.path.basename(fn),f.f_lineno)
        f=f.f_back
    return inner or outer or ('?',0),outer or ('?',0)
OVSITE={}
class _OVRec(dict):
    def __setitem__(s,k,v):
        OVSITE[k]=_ovsite(); dict.__setitem__(s,k,v)
OV=x6z.OV=_OVRec(OV)
RTXSITE=[]
class _RTXRec(list):
    def append(s,v):
        RTXSITE.append(_ovsite()[0]); list.append(s,v)
RTX=_RTXRec()
# stack-pointer tricks (e.g. POP-reading a table): an override may declare SPOK.append((label, length)): cpce's WILD
# check then accepts SP in [label, label+length] while interrupts are disabled (outside the normal stack &3000-&3E00)
SPOK=[]
# CPC-only data chunks from overrides (gD2): XDATA.append((addr, lines, force)) makes a data chunk of map X at addr
# (any unique number: its low byte is the page offset the chunk keeps when it is aligned: isal, or force=True); its
# labels must be LX_nnnn (the users scan, here and in kzpart, sees only [LO]<map>_nnnn labels).  The link then places
# it like BBC data: with its users' segment, or in fixed RAM, its alignment pad filled by unaligned chunks.
XDATA=[]
# Screen-bank holes (gV): bank 1's rows 24-30 (offset &600-&7BF of each 2K block at &4000: the dashboard rows of
# buffer 0, never displayed, compared, written or read: the dashboard is shown from bank 3 only, as the BBC shows it
# from shadow RAM only). Read-only data an override hands in as SCRH1.append((label, bytes)) is laid out there end to
# end, in one linear space of 8*448 bytes (offset o = block o DIV 448, byte o MOD 448), each label an EQU of its
# linear offset; the runtime's zh1t turns a linear offset into an address and zh1r reads a byte with bank 1 mapped,
# stepping from one block's hole to the next (link_tail.py)
SCRH1=[]
# Row 31 of block 7 (&7FC0-&7FFF, both screen banks; blocks 0-6 hold the far-call thunks): read-only data handed in
# as SCR31.append((label, bytes)) is placed there once per bank, at the same address (link_tail.py), so it reads the
# same with either bank at &4000 (64 bytes)
SCR31=[]
# STOCKL: the stock 6128 layout (docs/BANKING.md: banks 4-6 at &4000, bank 7 at &C000; implies kzpart's KZ4); 0 = the 512K
# layout.  Overrides may read it (the bank-3 writers' screen addresses, step 5: ZS3 = &80 on the stock layout)
STOCKL=int(os.environ.get('STOCKL','1'))
if STOCKL: os.environ['KZ4']='1'
ZS3=0x80 if STOCKL else 0
exec(compile(open(ROOT+'tools/ovr.py').read(),ROOT+'tools/ovr.py','exec'))
_skip=set(open(ROOT+'tools/rebase_skip.txt').read().split()) if os.path.exists(ROOT+'tools/rebase_skip.txt') else set()
for f_ in sorted(glob.glob(ROOT+'tools/ovr.d/*.py')):
    if os.path.basename(f_) in _skip: continue      # rebase: whole files against changed upstream code, off until rewritten
    exec(compile(open(f_).read(),f_,'exec'))
# layout robustness testing: KZPAD="B5:B800:600,M:2644:-1" pads override (map,start) with n never-executed bytes
for _n,_s in enumerate(filter(None,os.environ.get('KZPAD','').split(','))):
    _m,_a,_k=_s.split(':'); _a=int(_a,16); _k=int(_k)
    _b,_t=OV[(_m,_a)]
    OV[(_m,_a)]=(_b,f'JP kz2pad{_n}\n'+''.join('DB '+','.join(['0']*min(16,_k-i))+'\n' for i in range(0,_k,16))+f'kz2pad{_n}:\n'+_t)
    print('KZPAD',_m,hex(_a),_k)
print('liveness',liveness())
stack_audit()
_u={x for x,d,e in stack_pops}
for x in sorted(_u):
    if items[x].op=='PLA' and items[x+1].op=='PLA' and x+1 in _u and x not in DROP2:
        DROP1.add(x); DROP2.add(x+1)
print('drops',len(DROP1))
NOTAIL.update(e for x,d,e in stack_pops)
rg=json.load(open(SNAPDIR+'regions.json'))
for a,n,nm in rg:
    if a>=LOWTOP:
        mp='M'; refs[mp].add(a); refs[mp].add(a+n)
refs["M"].add(0x2B0A)   # VSCAN+1, read by the vsync interrupt (zvscan1)
RTREF={'LM_2B0A','LM_22B6','LM_22B7','LM_22B8','LM_22B9','LM_22BA','LM_2A7A'}         # data read by the runtime (any segment mapped): must be in fixed RAM
RUNO={f'O{m}_{a:04X}' for m,a in RUNSLOT}
ORDER=['M','B4','B7c','B7','B5','B5d','A','B6','HZ']
for rnd in range(2):
    joinset.clear(); deflab.clear()
    allc={};emit={}
    for mp in ORDER: allc[mp],emit[mp]=emit_map(mp)
# z80flow origin markers (comments, no code): after an override's labels '; @ovr file:line map:start-end',
# after other labels inside compiled code '; @x map:addr' (so a piece split at any label keeps its origin)
_LBL=re.compile(r'^L(M|B4|B7c|B7|B5d|B5|A|B6|HZ)_([0-9A-F]{4}):$')
for mp in ORDER:
    for c_ in allc[mp]:
        if c_.kind!='code': continue
        o_=[]; cur_=None
        for l_ in c_.lines:
            o_.append(l_)
            if not l_.endswith(':') or l_.startswith(' '): continue
            m_=_LBL.match(l_)
            if m_:
                k_=(m_[1],int(m_[2],16))
                if k_ in OV:
                    (f1,n1),(f2,n2)=OVSITE.get(k_,(('?',0),('?',0)))
                    cur_=('ovr',f'; @ovr {f1}:{n1} {k_[0]}:{k_[1]:04X}-{OV[k_][0]:04X} top {f2}:{n2}',k_[0],k_[1],OV[k_][0])
                    o_.append(cur_[1]); continue
                if cur_ and cur_[0]=='ovr' and cur_[2]==k_[0] and cur_[3]<=k_[1]<cur_[4]:
                    o_.append(cur_[1]); continue
                cur_=('x',f'; @x {k_[0]}:{k_[1]:04X}'); continue
            if cur_: o_.append(cur_[1])
        c_.lines=o_
# leftover refs: emit trailing/unlinked gap data
extra=[]
# a gap ends at the next BBC label past its last reference (the BBC's own extent: F_SLV is 52 bytes, lv_k2 2, not
# the +256 the rule below would give)
_GLAB=collections.defaultdict(list)
for _n,_v in P.labels.items():
    for _m,_a,_ in _v:
        if _a is not None: _GLAB[_m].append(_a)
for _m in _GLAB: _GLAB[_m].sort()
import bisect as _bis
for mp in ORDER:
    miss=sorted(x for x in refs[mp] if x not in emit[mp] and x not in cover[mp] and (mp,x) not in GAPDROP)
    runs=[]
    for x in miss:
        if runs and x-runs[-1][1]<=256: runs[-1][1]=x
        else: runs.append([x,x])
    for a,b in runs:
        # extend to the next covered byte, at most +256
        e=b+1
        _k=_bis.bisect_right(_GLAB[mp],b); _nl=_GLAB[mp][_k] if _k<len(_GLAB[mp]) else 1<<20
        while e<b+256 and e<_nl and e not in cover[mp] and e not in emit[mp] and (mp,e) not in GAPDROP and e<=MAPRANGES[mp][-1][1]: e+=1
        g=Gen(mp); emit_gap(g,mp,a,e)
        c=Chunk('data',mp,a); c.lines=g.o; allc[mp].append(c); print('extra gap',mp,hex(a),hex(e))
def lsize(l):
    l=l.strip()
    if l.startswith('@JX'): return 6
    if l.startswith('@J'): return 3
    if l.startswith('@C'): return 3
    if l.startswith('@ACC'): return 16
    if l.startswith('ALIGN ') and int(l.split()[1].split(',')[0],0)<=16: return int(l.split()[1].split(',')[0],0)-1
    m_=re.match(r'DS (\d+)(,\s*\d+)?$',l)
    if m_: return int(m_[1])
    if l.startswith('DS '): return 255
    if not l or l.endswith(':') or ' EQU ' in l or l.startswith(';'): return 0
    if l.startswith('DB '): return l.count(',')+1
    if l.startswith('DW '): return 2
    op=l.split()[0]
    if op in('RET','EI','DI','CCF','SCF','EX','PUSH','POP','RLA','RRA','CPL','EXX'): return 1
    if op in('INC','DEC'): return 1
    if op=='CALL' or op=='JP': return 3
    if op in('SLA','SRL','RL','RR','BIT','RES','SET'): return 2
    if op=='LD':
        a=l[3:].replace(' ','')
        if re.match(r'^[ABCDEHL],[ABCDEHL]$',a) or a in('A,(HL)','(HL),A') or re.match(r'^[ABCDEHL],\(HL\)$',a) or re.match(r'^\(HL\),[ABCDEHL]$',a): return 1
        if a.startswith('(HL),'): return 2
        if a.startswith('SP,('): return 4
        if a.startswith('(z') and 'SP' in a: return 4
        if re.match(r'^[ABCDEHL],',a) and not a.startswith('A,(') : return 2
        return 3
    if op=='ADD' and 'HL' in l: return 1
    if l.endswith('(HL)') or re.match(r'^(ADD|ADC|SUB|SBC|AND|OR|XOR|CP) (A,)?[ABCDEHL]$',l): return 1
    return 2
def csize(c):
    cur=c.addr
    for l in c.lines:
        m_=re.match(r'\s*DS \((\d+)-\$\)&255',l)
        if m_: cur+=(int(m_[1])-cur)&255
        else: cur+=lsize(l)
    return cur-c.addr
# (gW) a data chunk's room for BBC bytes that code covers (x6z emit_gap: ' DS n,0' with no label on it) holds
# nothing: a chunk that starts with one starts after it, and one with such a run of 8 or more inside is cut in two
# there (each part keeps its labels' page offsets when aligned: paddr = addr).  Not for chunks the link places by
# address rules (isal/runv/fixed_layout special cases), M (the compared regions must stay contiguous), X or RT.
_DSR=re.compile(r'\s*DS (\d+),0$')
def _dssplit(c):
    if c.kind!='data' or c.mp in ('M','X','RT','HZ'): return [c]
    if (c.mp,c.addr) in (('B6',0x9AE8),('B7c',0x99B7)) or c.addr in (0xBA38,0x8a96,0x8f40): return [c]
    if c.mp=='B5' and (c.addr&255) in (0xBF,0xC0) and 0xA000<=c.addr<0xB800: return [c]
    out=[]; cur=[]; a0=c.addr; off=0; L=c.lines; cut=False
    for i,l in enumerate(L):
        m_=_DSR.match(l)
        if m_ and int(m_[1])>=(1 if not cur else 8) and not (i>0 and L[i-1].endswith(':')):
            if cur:
                d=Chunk('data',c.mp,a0); d.lines=cur; out.append(d)
            off+=int(m_[1]); a0=c.addr+off; cur=[]; cut=True; continue
        cur.append(l); off+=lsize(l)
    if not cut: return [c]
    if cur:
        d=Chunk('data',c.mp,a0); d.lines=cur; out.append(d)
    if len(out)>1 or out and out[0].addr!=c.addr:
        for d in out:      # (every BBC label in a part must sit at its own address: else leave the chunk whole)
            o_=0
            for l in d.lines:
                m2=re.match(r'L'+c.mp+r'_([0-9A-F]{4}):$',l)
                if m2 and int(m2[1],16)!=d.addr+o_: return [c]
                o_+=lsize(l)
    for d in out:
        for k in ('force','runv'):
            if hasattr(c,k): setattr(d,k,getattr(c,k))
    return out if out else [c]
_dsn=0
for mp in ORDER:
    _n=[]
    for c in allc[mp]:
        _s=_dssplit(c); _n+=_s
        if len(_s)!=1 or _s[0] is not c: _dsn+=1; print('DS cut',mp,hex(c.addr),[(hex(d.addr),sum(lsize(l) for l in d.lines)) for d in _s])
    allc[mp]=_n
# LALIAS (ovr.d): a label's uses (not its definition) become another's: identical data emitted once
if LALIAS:
    _lar=re.compile(r'\b('+'|'.join(map(re.escape,LALIAS))+r')\b')
    for mp in ORDER:
        for c in allc[mp]: c.lines=[l if l.endswith(':') else _lar.sub(lambda m_:LALIAS[m_[1]],l) for l in c.lines]
for mp in ORDER:
    for c in allc[mp]: c.size=csize(c)
code=[c for mp in ORDER for c in allc[mp] if c.kind=='code']
data=[c for mp in ORDER for c in allc[mp] if c.kind=='data']
# (R9: the runtime's one such variable, DOSCLI's 80-byte copy zcmd, is gone: zdos reads the command in place, 11_disc)
for _xa,_xl,_xf in XDATA:
    _xc=Chunk('data','X',_xa); _xc.lines=list(_xl); _xc.size=csize(_xc); data.append(_xc)
    if _xf: _xc.force=True
print('code bytes',sum(c.size for c in code),'data bytes',sum(c.size for c in data),'chunks',len(code),len(data))
print('screen hole bank 1: bytes',sum(len(b_) for l_,b_ in SCRH1),'of',8*448)
print('screen row 31 block 7: bytes',sum(len(b_) for l_,b_ in SCR31),'of 64')
big=sorted(data,key=lambda c:-c.size)[:14]
print([(c.mp,hex(c.addr),c.size) for c in big])
# ---- segments
CAP=12400
PIECEMIN=int(os.environ.get('KZPIECE','30'))   # small pieces: finer units, a much lower cut (300: 20.7, 30: 12.5 far calls/iter)
def split(c):
    out=[];cur=[];sz=0
    L=c.lines
    # relative jumps (JR/DJNZ in hand-written text) must not cross a split point
    pos={l[:-1]:n for n,l in enumerate(L) if l.endswith(':')}
    nos=[0]*(len(L)+1)
    for n,l in enumerate(L):
        m_=re.match(r'\s*(?:JR|DJNZ)\s+(?:\w+,)?(\w+)\s*$',l)
        if m_ and m_[1] in pos:
            a_,b_=sorted((n,pos[m_[1]])); nos[a_]+=1; nos[b_]-=1
    acc=0
    for n in range(len(L)): acc+=nos[n]; nos[n]=acc
    for n,l in enumerate(L):
        cur.append(l); sz+=lsize(l)
        t=l.strip()
        safe=nos[n]==0 and (t=='RET' or t.startswith('@J  ') or (t.startswith('JP ') and ',' not in t)) and n+1<len(L) and L[n+1].endswith(':')
        if safe and sz>=PIECEMIN:
            d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d); cur=[];sz=0
    if cur:
        d=Chunk('code',c.mp,c.addr); d.lines=cur; d.size=sz; out.append(d)
    return out
GROUPS=[['M','B4'],['B7c','B7'],['B5','B5d','A'],['B6']]
CAP=15000
pieces=[];segs=[];fill=[]
for grp in GROUPS:
    segs.append([]);fill.append(0)
    for c in code:
        if c.mp not in grp: continue
        for p in split(c):
            if fill[-1]+p.size>CAP: segs.append([]);fill.append(0)
            segs[-1].append(p);fill[-1]+=p.size;p.seg=len(segs)-1;pieces.append(p)
# at most 8 segments (segbits: k<<3 in the gate array's bank bits; a 9th wraps onto segment 0's RAM): this greedy
# start is only kzpart's seed, so fold the smallest seed segments together until 8 remain
NSEGMAX=8
while len(segs)>NSEGMAX:
    _o=sorted(range(len(segs)),key=lambda k:fill[k]); _a,_b=sorted(_o[:2])
    segs[_a]+=segs[_b]; fill[_a]+=fill[_b]; del segs[_b]; del fill[_b]
    for _k,_s in enumerate(segs):
        for p in _s: p.seg=_k
# platform code (keyboard, sound, disc...): one piece per RTX block, each first in the emptiest segment (kzpart
# then places it by its call edges)
def _rtxsize(l):
    t=l.strip()
    m_=re.match(r'\w+:\s*DS\s+(\d+)',t)
    if m_: return int(m_[1])
    m_=re.match(r'\w+:\s*DB\s+(.*)$',t)
    if m_: return m_[1].count(',')+1
    return lsize(l)
for blk,(sf_,sl_) in zip(RTX,RTXSITE):
    p_=Chunk('code','M',0); p_.lines=[f'; @rtx {sf_}:{sl_}']
    for ln in blk.split('\n'):
        if not ln.strip() or ln.strip().startswith(';'): continue
        ln=ln.split(';')[0].rstrip()
        t_=ln.strip()
        p_.lines.append(t_ if (t_.endswith(':') or t_[0]=='@' or ': DB' in t_ or ': DS' in t_ or ' EQU ' in t_) else '  '+t_)
    p_.size=sum(_rtxsize(l) for l in p_.lines)+16
    k_=fill.index(min(fill)); p_.seg=k_; segs[k_].append(p_); fill[k_]+=p_.size; pieces.append(p_)
print('segs',fill)
LRE=re.compile(r'\b([LO](?:M|B4|B7c|B7|B5d|B5|A|B6|HZ|X)_[0-9A-F]{4})\b')
owner_of={}
for p in pieces:
    for l in p.lines:
        if l.endswith(':'): owner_of[l[:-1]]=p
        elif ': DB' in l or ': DS' in l: owner_of[l.split(':')[0]]=p
        elif ' EQU ' in l: owner_of[l.split()[0]]=p
for c in data:
    for l in c.lines:
        if l.endswith(':'): owner_of[l[:-1]]=c
for e_ in ALIGNCHK:
    for m_ in LRE.findall(e_):
        o_=owner_of.get(m_)
        if o_ is not None and o_.kind=='data': o_.force=True
for c in data:
    c.paddr=c.addr
    if c.mp=='B5' and (c.addr&255)==0xBF and 0xA000<=c.addr<0xB800:
        c.paddr=0x42*(((c.addr>>8)-0xA0)%3); c.runv=True
def isal(c):
    # (R_S2R0 B5d &8F40 and R_S2R1 B5 &BF40, the second disc's right ends per buffer, are aligned: R_SETBUF patches only
    # the high byte of their users, so the two must share a low byte.  Left unaligned they matched by luck until the
    # fixed layout moved: buffer 1's second disc was drawn from the wrong bytes, gate iteration 0)
    if c.addr in(0xBA38,) and not getattr(c,'force',False): return False
    if c.mp=="B5" and 0xA0C0<=c.addr<=0xA9C0 and (c.addr&255)==0xC0 and not getattr(c,"force",False): return False   # rebase: star tables r_s0y..r_s1b, compiled users only for now
    if (c.mp,c.addr)==("B6",0x9AE8) and not getattr(c,"force",False): return False   # FC_ face tables: compiled code only, no page arithmetic
    if (c.mp,c.addr)==("B7c",0x99B7) and not getattr(c,"force",False): return False   # TKN1: read only by DETOK's compiled (V),Y (16-bit adds): its BBC page offset buys nothing (was up to 255 bytes of pad)
    return getattr(c,'force',False) or (c.size>=200 and c.addr not in(0x8a96,0x8f40)) or (c.addr&255)==0 or (c.mp in('B5','B5d','A') and c.size>=8)
def segpad(f,c):
    return ((c.paddr-(0xC000+f))&255) if isal(c) else 0
SEGLIM=16050
RTMIN=0x2300     # (gW: was &2480; the runtime ends near &2250, so 176 bytes of margin) the runtime (+ global far thunks + code-store thunks + variables) is guaranteed at least up to here:
                 # fixed data fills the low area [RTMIN,&2C00] top-down and last, and the runtime may use whatever
                 # the data left (RTLIM, link_tail.py: the lowest fixed data address there; asserted)
STKFLOOR=0x3D40  # (gW) the stack (from &3E00 down) never goes below this; the 64 bytes under it are fixed RAM
KZSCR=0xBF00     # scratch page: zxl sends BBC &C000-&FFFF pointers here (fixed bank 2, never code)
RTAREA=6         # AREAS index of the low code area (runtime below, data top-down above)
AREAS=[[0x8000,0xC000,[]],[0x2F40,0x3A00,[]],[0x0200,0x0400,[]],[0x0D00,0x0E00,[]],[0x2C00,0x2F40,[]],[0x3F42,0x4000,[]],[RTMIN,0x2C00,[]],[0x3C00,STKFLOOR,[]],[0x3E00,0x3EFE,[]]]   # (rebase: &1E00-&1EFF is STLZT, live BBC state)
# gW (fixed RAM audit, cpce RPROF/WPROF over the gate and all sessions/cov): more fixed areas, data or code
#  - the KZSCR page (&BF00): zxl sends &C000+ pointers there, which never happens in a good run (cpce ZXLHI is a gate
#    failure), so the page is fixed data like the rest of bank 2 (above: AREAS[0] runs to &C000)
#  - the stack page below STKFLOOR (AREAS[7] above runs to it): the deepest stack seen is &3D74 (SP starts at &3E00);
#    cpce's WILD check stops a run whose SP goes below STKFLOOR (build/out/stack.txt)
#  - &3F01-&3F3E (between the IM 2 vector at &3EFF and zirq's JP at &3F3F) and &3F42-&3F43 (above)
#  - BBC low RAM that the CPC never reads or writes, outside the compared regions (ZP 0-&E3, K% &400-&7FF,
#    WP &841-&CA9, SUNPK &CCF-&CF4): the 6502 stack page above XX3's largest heap (37 vertices x 4 = &94 bytes: the
#    Transporter), the MOS workspace &800-&840, VEC (the BBC's IRQ1V copy) &CF5-&CFF, DFSIN and the free bytes
#    after it, DFSST/DFSST2 (the DFS's HAZEL bytes, put back by the BBC's DOSCLI), the shared workspace's free
#    gaps (&111B-&1132, WS_KGAP &1BBB-&1BFF, &1DE4-&1DFF, WS_GAP &1F00-&1F1D) and the tails of the CPC's own
#    192-row NDX tables (20_raster.py: &1800, &1900, &1A00, &1AC0) in the BBC's R_NDX0-3 room
AREAS+=[[0x3F01,0x3F3F,[]],[0x0194,0x0200,[]],[0x0800,0x0841,[]],[0x0CF5,0x0D00,[]],[0x0FFA,0x1000,[]],
    [0x10C0,0x1100,[]],[0x111B,0x1133,[]],[0x18C0,0x18FD,[]],[0x19C0,0x1A00,[]],[0x1B80,0x1BB8,[]],[0x1BBB,0x1C00,[]],
    [0x1CC0,0x1D00,[]],[0x1DE4,0x1E00,[]],[0x1F00,0x1F1E,[]]]
# (parity, disc) the old-span arrays are page-aligned fixed chunks (22_raster3: szsl0/1, szsr0/1): the bytes they
# left after each buffer's dirty-extent tables (&11F5 / &14F5, 384 bytes each)
AREAS+=[[0x1375,0x14F5,[]],[0x1675,0x17F5,[]]]
def fixed_key(c):
    return (0 if getattr(c,'runv',False) else 1 if isal(c) and c.size>=256 else 2 if c.size>=1024 else 3 if isal(c) else 4,-c.size)
def _fitin(c,lo,hi,top):
    """start of chunk c in the hole [lo,hi) (top: as high as possible), or None"""
    if top:
        st=hi-c.size
        if isal(c): st-=(st-c.paddr)&255
        if (c.mp,c.addr)==('M',0x7000) and (st>>8)&1: st-=256     # QSL/QSH: the planet maths assume an even page
        return st if st>=lo else None
    st=lo+((c.paddr-lo)&255) if isal(c) else lo
    if (c.mp,c.addr)==('M',0x7000) and (st>>8)&1: st+=256
    return st if st+c.size<=hi else None
def fixed_layout(fx,compact=False):
    """place the fixed (low RAM) data chunks: the one placement both kzpart (does it fit?) and the link use.
    Best fit; in the low code area (RTAREA) from the top down, so that what is left there sits just above the
    runtime.  compact (the link): then raise the runtime's limit (_rtcompact).
    Returns ([(area index, start, chunk)], [chunks that did not fit], free holes [lo,hi,area])."""
    ai=[0,1,2,3]+list(range(5,len(AREAS)))
    fkey=lambda x:x[1]-x[0]
    free_=[[AREAS[i][0],AREAS[i][1],i] for i in ai]; out=[]; bad=[]
    free_.sort(key=fkey)
    for c in sorted(fx,key=fixed_key):
        if c.mp=='M' and c.addr==0x2C00: out.append((4,0x2C00,c)); continue
        ok=False
        for f in free_:
            lo,hi,i=f
            st=_fitin(c,lo,hi,i==RTAREA)
            if st is not None:
                out.append((i,st,c)); free_.remove(f)
                if st>lo: free_.append([lo,st,i])
                if st+c.size<hi: free_.append([st+c.size,hi,i])
                free_.sort(key=fkey); ok=True; break
        if not ok: bad.append(c)
    if compact and not bad: _rtcompact(out,free_)
    return out,bad,free_
def _rtcompact(out,free_):
    """raise the runtime's limit: data in the low code area that fits a hole elsewhere goes there (largest first),
    the rest is repacked from the top (kept only if no worse), then the lowest chunk there moves to a hole elsewhere or
    higher up, while one can"""
    def take(f,st,c):
        free_.remove(f); lo,hi,i=f
        if st>lo: free_.append([lo,st,i])
        if st+c.size<hi: free_.append([st+c.size,hi,i])
    def give(i,st,c):
        lo,hi=st,st+c.size
        for f in [f for f in free_ if f[2]==i and (f[1]==lo or f[0]==hi)]:
            free_.remove(f); lo=min(lo,f[0]); hi=max(hi,f[1])
        free_.append([lo,hi,i])
    for k in sorted([k for k,(i,st,c) in enumerate(out) if i==RTAREA],key=lambda k:-out[k][2].size):
        i,st0,c=out[k]; best=None
        for f in free_:
            if f[2]==RTAREA: continue
            s2=_fitin(c,f[0],f[1],False)
            if s2 is not None and (best is None or f[1]-f[0]<best[0]): best=(f[1]-f[0],f,s2)
        if best: take(best[1],best[2],c); give(RTAREA,st0,c); out[k]=(best[1][2],best[2],c)
    rk=[k for k,(i,st,c) in enumerate(out) if i==RTAREA]
    fr=[[AREAS[RTAREA][0],AREAS[RTAREA][1],RTAREA]]; new={}; ok=True
    for k in sorted(rk,key=lambda k:fixed_key(out[k][2])):
        c=out[k][2]
        for f in sorted(fr,key=lambda f:f[1]-f[0]):
            s2=_fitin(c,f[0],f[1],True)
            if s2 is not None:
                fr.remove(f)
                if s2>f[0]: fr.append([f[0],s2,RTAREA])
                if s2+c.size<f[1]: fr.append([s2+c.size,f[1],RTAREA])
                new[k]=s2; break
        else: ok=False; break
    if ok and min(list(new.values())+[0x2C00])>=min([out[k][1] for k in rk]+[0x2C00]):
        for k,s2 in new.items(): out[k]=(RTAREA,s2,out[k][2])
        free_[:]=[f for f in free_ if f[2]!=RTAREA]+fr
    while True:
        low=[(st,k) for k,(i,st,c) in enumerate(out) if i==RTAREA]
        if not low: return
        st0,k=min(low); c=out[k][2]; best=None
        for f in free_:
            if f[2]==RTAREA and f[0]<st0: continue
            s2=_fitin(c,f[0],f[1],f[2]==RTAREA)
            if s2 is None or (f[2]==RTAREA and s2<=st0): continue
            sc=(f[2]==RTAREA,f[1]-f[0])
            if best is None or sc<best[0]: best=(sc,f,s2)
        if best is None: return
        _,f,s2=best
        take(f,s2,c); give(RTAREA,st0,c); out[k]=(f[2],s2,c)
exec(open(ROOT+'tools/kzpart.py').read())
# ---- fixed code (gW): whole partition units that call no other code unit (leaves) go to the holes the fixed data
# leaves (the runtime area from the top down, bank 2, low RAM), out of the segments: every segment then calls them
# near (no G thunk, no far call), and their segment bytes are freed.  Leaves only: a call or tail jump out of fixed
# code into a segment would be a global far call (CALL F_t), which nests a frame; and no private data (it would
# have to become fixed data too, after the data layout is made).  Order: units with cross-segment calls into them
# first (most calls/iter per byte), then the largest; each in the smallest hole it fits.
# KZFCODE=0 turns it off; KZFCODEX = labels of units to leave out (comma-separated)
FIXCODE=[]; FCPL=[]     # pieces; placements (area index, start, [pieces of one unit])
def _fixcode(free_):
    if os.environ.get('KZFCODE','1')=='0': return
    _fcx={_lab2u.get(x) for x in os.environ.get('KZFCODEX','').split(',') if x}
    _inw=collections.Counter()
    if os.path.exists(ROOT+'tools/callw.txt'):
        for ln in open(ROOT+'tools/callw.txt'):
            q_=ln.split()
            if len(q_)!=3: continue
            a_=_lab2u.get(q_[1]); b_=_lab2u.get(q_[2])
            if a_ is None or b_ is None or a_==b_: continue
            if _useg[a_]!=_useg[b_]: _inw[b_]+=float(q_[0])
    _cand=[]
    for ui,u in enumerate(_units):
        if ui in _fcx: continue
        if _KZ4 and ui not in _FCOK: continue        # (kzpart: screen writers only where their callers' configuration allows)
        L=[l for p_ in u for l in p_.lines]
        if any(re.match(r'\s*(DS |ALIGN |; @rtx)',l) for l in L): continue
        own={l[:-1] for l in L if l.endswith(':')}|{l.split()[0] for l in L if ' EQU ' in l}
        ok=True
        for l in L:
            if l.endswith(':') or ' EQU ' in l: continue
            for m in _IDR.findall(l.split(';')[0]):
                if m in own: continue
                v=_lab2u.get(m)
                if v is not None and v!=ui: ok=False; break      # another code unit: a call, jump, store or address
                o=owner_of.get(m)
                if o is not None and o.kind=='data' and o.seg is not None: ok=False; break   # segment data
            if not ok: break
        if ok: _cand.append((ui,_usz0[ui],_inw[ui]))
    # exact sizes (the lsize estimates are rough for IX/IY and some forms): assemble every candidate alone at 0
    # (two rounds, as the link's two passes: all @J as JP, then JR where the first round's distances allow, with
    # the candidates' pieces marked fixed meanwhile, so the sizes are those of the final pass)
    global PREV
    _far0=set(far); _sg0={id(p_):p_.seg for ui,sz,w in _cand for p_ in _units[ui]}
    for ui,sz,w in _cand:
        for p_ in _units[ui]: p_.seg=None
    import tempfile
    _td=tempfile.mkdtemp(prefix='kzfc')
    for _round in (0,1):
        _jn[0]=0; _tl=[]
        for ui,sz,w in _cand:
            _tl+=[' ORG 0',f'zfcS{ui}:']
            for p_ in _units[ui]: _tl+=conv(p_.lines,-1)
            _tl+=[f'zfcE{ui}:']
        open(_td+'/fc.asm','w').write('\n'.join(_tl)+'\n')
        subprocess.run([os.environ.get('SJASMPLUS','/Users/ebenupton/lander_cpc/tools/bin/sjasmplus'),'--nologo','--msg=none','--sym='+_td+'/fc.sym',_td+'/fc.asm'],capture_output=True,text=True)
        _fs={}
        for ln in open(_td+'/fc.sym'):
            q_=ln.split()
            if len(q_)>=3: _fs[q_[0].rstrip(':')]=int(q_[2],16)
        PREV=_fs
    PREV={}; _jn[0]=0
    for ui,sz,w in _cand:
        for p_ in _units[ui]: p_.seg=_sg0[id(p_)]
    far.clear(); far.update(_far0)
    for f_ in os.listdir(_td): os.remove(_td+'/'+f_)
    os.rmdir(_td)
    _cand=[(ui,_fs[f'zfcE{ui}']-_fs[f'zfcS{ui}'],w) for ui,sz,w in _cand]
    _usx={ui:sz for ui,sz,w in _cand}
    _hot=sorted([x for x in _cand if x[2]>0],key=lambda x:-x[2]/max(1,x[1]))
    _cold=sorted([x for x in _cand if x[2]<=0],key=lambda x:-x[1])
    _sel=[]
    for ui,sz,w in _hot+_cold:
        best=None
        for f in free_:
            if f[1]-f[0]>=sz and (best is None or f[1]-f[0]<best[1]-best[0]): best=f
        if best is None: continue
        lo,hi,ai=best; free_.remove(best)
        st=hi-sz if ai==RTAREA else lo      # (the runtime area from the top: what is left sits above the runtime)
        if st>lo: free_.append([lo,st,ai])
        if st+sz<hi: free_.append([st+sz,hi,ai])
        _sel.append(ui); FCPL.append((ai,st,_units[ui],sz))
        for p_ in _units[ui]:
            segs[p_.seg].remove(p_); fill[p_.seg]-=p_.size; p_.seg=None; FIXCODE.append(p_)
    print('fixed code: %d units, %d bytes (%d with cross-segment calls in, %.2f calls/iter); candidates %d (%d bytes)'%(
        len(_sel),sum(_usx[u] for u in _sel),sum(1 for x in _hot if x[0] in _sel),sum(x[2] for x in _hot if x[0] in _sel),len(_cand),sum(x[1] for x in _cand)))
    print('fixed code units',[(_nm(ui),_usx[ui],hex(st)) for (ai,st,u,s_),ui in zip(FCPL,_sel)])
    print('segs',fill)
for c in data: c.users=set()
for p in pieces:
    for l in p.lines:
        for m in LRE.findall(l):
            o=owner_of.get(m)
            if m=='OM_74CD' or m in RUNO: continue
            if o is None: W(f'undefined {m}'); continue
            if o.kind=='data': o.users.add(p.seg if p.seg is not None else -1)
            elif m[0]=='O' and o.seg!=p.seg: W(f'SMC cross seg {m} written from seg {p.seg} target seg {o.seg}')
for c in data:
    for l in c.lines:
        if ' EQU ' in l: continue
        for m in LRE.findall(re.sub(r'^\w+:','',l)):
            o=owner_of.get(m)
            # an address stored as data, its own chunk's included: fixed RAM (zxl, see kzpart.py)
            if o is not None and o.kind=='data': o.users.add(-1)
for m in RTREF:
    o=owner_of.get(m)
    if o is not None and o.kind=='data': o.users.add(-1)
# data whose address is loaded (LOW/HIGH) and stored to a SCRZP pointer is read through zxl: fixed RAM (as kzpart)
_SZ0=set(SCRZP)|{z+1 for z in SCRZP}
for p in pieces:
    for i,l in enumerate(p.lines):
        if ('LOW' not in l and 'HIGH' not in l) or ' EQU ' in l: continue
        for m in LRE.findall(re.sub(r'^\w+:','',l)):
            o=owner_of.get(m)
            if o is None or o.kind!='data': continue
            for l2 in p.lines[i+1:i+6]:
                m2=re.match(r'\s*LD \((\d+)\),[A-E]$',l2)
                if m2 and int(m2[1]) in _SZ0: o.users.add(-1)
fixed=[];segdata=[[] for _ in segs]
for c in data:
    for a,n,nm in rg:
        if a>=LOWTOP and c.mp=='M' and any(l.endswith(':') and l.startswith('LM_') and a<=int(l[3:7],16)<a+n for l in c.lines): c.users.add(-1)
for c in data:
    if len(c.users)==1 and -1 not in c.users and fill[list(c.users)[0]]+segpad(fill[list(c.users)[0]],c)+c.size<_sl(list(c.users)[0]):
        s_=list(c.users)[0]; segdata[s_].append(c); c.seg=s_; fill[s_]+=segpad(fill[s_],c)+c.size
    else: fixed.append(c); c.seg=None
print('fixed data',sum(c.size for c in fixed),'segs',fill)
# segment data must never be reached through zxl (x6z: (zp),Y on a SCRZP pointer): zxl sends pages &C0-&FF to the
# KZSCR scratch page, so a pointer to data in the paged window reads scratch.  Checked here: a segment-data label
# stored as data (DW / DB LOW,HIGH), or loaded as LOW/HIGH and stored to a SCRZP pointer within a few instructions.
_SZ=set(SCRZP)|{z+1 for z in SCRZP}
_segd={id(c) for c in data if c.seg is not None}
def _zxlchk(lines,where):
    for i,l in enumerate(lines):
        if ' EQU ' in l: continue
        for m in LRE.findall(re.sub(r'^\w+:','',l)):
            o=owner_of.get(m)
            if o is None or id(o) not in _segd: continue
            if where=='data': W(f'ZXL segment data {m} (seg {o.seg}) has its address stored as data'); continue
            if 'LOW' not in l and 'HIGH' not in l: continue
            if l.strip().startswith('LD H,HIGH') and i+2<len(lines) and lines[i+2].strip().startswith('LD A,(HL)'): continue   # a table lookup, not a pointer
            for l2 in lines[i+1:i+6]:
                m2=re.match(r'\s*LD \((\d+)\),[A-E]$',l2)
                if m2 and int(m2[1]) in _SZ: W(f'ZXL segment data {m} (seg {o.seg}) stored to SCRZP pointer {int(m2[1]):#x}')
for c in data: _zxlchk(c.lines,'data')
for p in pieces: _zxlchk(p.lines,'code')
for k in warn:
    if k.startswith('ZXL'): print(k)
for c in sorted(fixed,key=lambda c:-c.size)[:int(os.environ.get('KZFXN','16'))]: print('  ',c.mp,hex(c.addr),c.size,sorted(c.users))
print('nouser',sum(c.size for c in fixed if not c.users),sorted([(c.mp,hex(c.addr),c.size) for c in fixed if not c.users],key=lambda x:-x[2])[:24])

_kzfx={id(c) for c in _kz_fixed()}; _lkfx={id(c) for c in fixed}
if _kzfx!=_lkfx:
    print('LAYOUT kzpart/link fixed data disagree: link only',[(c.mp,hex(c.addr),c.size,sorted(c.users)) for c in fixed if id(c) not in _kzfx][:8],
        'kzpart only',[(c.mp,hex(c.addr),c.size) for c in data if id(c) in _kzfx and id(c) not in _lkfx][:8])
_pl,_bad,free=fixed_layout(fixed,True)
for i_,st_,c_ in _pl: AREAS[i_][2].append((st_,c_))
for c in _bad: print('NO ROOM',c.mp,hex(c.addr),c.size); W('NO ROOM data')
# ---- segment data into what fixed holes are left (gW): a segment's private data chunks, largest first, each in the
# smallest hole it fits (its page offset kept when aligned), out of the segment.  KZDSPILL=0 turns it off.
def _dataspill(free_):
    if os.environ.get('KZDSPILL','1')=='0': return
    n=0; b=0
    for c in sorted([c for k in range(len(segdata)) for c in segdata[k]],key=lambda c:-c.size):
        if c.size==0: continue
        # (data role) not a table of segment code addresses (a DW of a code label): in fixed RAM each entry would
        # become a global far thunk (6 bytes in the runtime: B7c &8291's 29 entries overflowed it once)
        if any(o_ is not None and o_.kind=='code' and o_.seg is not None for l in c.lines if not l.endswith(':') for o_ in map(owner_of.get,LRE.findall(l))): continue
        best=None
        for f in free_:
            st=_fitin(c,f[0],f[1],f[2]==RTAREA)
            if st is not None and (best is None or f[1]-f[0]<best[0][1]-best[0][0]): best=(f,st)
        if best is None: continue
        (lo,hi,ai),st=best; free_.remove(best[0])
        if st>lo: free_.append([lo,st,ai])
        if st+c.size<hi: free_.append([st+c.size,hi,ai])
        segdata[c.seg].remove(c); fill[c.seg]-=c.size; c.seg=None; AREAS[ai][2].append((st,c)); n+=1; b+=c.size
    print('segment data into fixed holes: %d chunks, %d bytes; segs'%(n,b),fill)
for A_ in AREAS: A_[2].sort(key=lambda x:(x[0],x[1].size>0))   # (an empty chunk, e.g. labels only after a DROP, before a full one at its address)
print('free',sum(f[1]-f[0] for f in free),sorted([(f[1]-f[0],hex(f[0])) for f in free])[-8:])
far=set()
def _isfar(t,src):
    o=owner_of.get(t)
    if o is None: W(f'undefined target {t}'); return False
    return not (o.seg is None or o.seg==src)
def far_of(t,src):
    if not _isfar(t,src): return t
    far.add(t); return 'F_'+t
curpiece=[None]
def is_entry(t):
    m_=re.match(r'L(M|B4|B7c|B7|B5d|B5|A|B6|HZ)_([0-9A-F]{4})$',t)
    if not m_: return False
    it_=at[m_[1]].get(int(m_[2],16))
    return it_ is not None and it_.kind=='I'
locfar=collections.defaultdict(set)
ZWP=set()       # (caller seg, target seg) pairs with cross-segment code stores
def far_loc(t,src):
    # a direct call/jump site: its thunk lives in the caller's own segment
    if src<0: return far_of(t,src)
    if not _isfar(t,src): return t
    locfar[src].add(t); return f'G{src}_{t}'
cnt=[0]
curl=[None]
# the labels an SMC store can target: L/O labels, and (for LD (label...),A) any override label: a store to a code
# label in another segment must go through zfw, else it writes whatever segment is paged in at that address
_SMCST=re.compile(r'\s*LD \(([A-Za-z_]\w*)(?:[+-][^)]*)?\),A$')
def _smclabs(l):
    m=_SMCST.match(l)
    return LRE.findall(l)+([m[1]] if m and not LRE.match(m[1]) else [])
_SMC16=re.compile(r'\s*LD \(([A-Za-z_]\w*)(?:[+-][^)]*)?\),(HL|DE|BC|SP|IX|IY)$')
def _zwhl(lines,li):
    """(bankimpl) a cross-segment SMC store becomes LD HL,t : CALL zw..: HL is lost.  ZWHL (a link failure): code after
    it reads HL (H, L, (HL)) before writing it (k_setbuf7's INC HL : INC HL after one, under the four-bank partition)"""
    for l in lines[li+1:li+12]:
        t=l.split(';')[0].strip()
        if not t or t.endswith(':'): continue
        if re.match(r'(LD HL,|LD H,[^(]|POP HL|EX DE,HL|LD L,[^(].*\n?LD H,)',t) and not re.match(r'LD H,L|LD H,H',t): return
        if re.match(r'(RET|JP|JR|CALL|@|DJNZ)',t): return
        if re.search(r'\bHL\b|\(HL\)|\bH\b|\bL\b',t): W(f'ZWHL {t} after a cross-segment code store (HL lost)'); return
def conv(lines,src):
    out=[]; curl[0]=None
    skip=[False]
    _s3=STOCKL and src is not None and 0<=src<3     # (step 5) code in banks 4-6 reaches bank 3 (the dashboard,
    for li,l in enumerate(lines):                     # direct-mode drawing) at &C000: '@S3' = SET 7,H there;
        if skip[0]: skip[0]=False; continue           # ZS3A / ZS3H = &8000 / &80 there, else 0
        if l.strip()=='@S3':
            if _s3: out.append('  SET 7,H')
            continue
        if 'ZS3' in l: l=l.replace('ZS3A','0x8000' if _s3 else '0').replace('ZS3H','0x80' if _s3 else '0')
        if l.endswith(':') and l[0]=='L': curl[0]=l[:-1]
        _m16=_SMC16.match(l)
        if _m16 and src is not None and src>=-1:
            _o=owner_of.get(_m16[1])
            if _o is not None and _o.kind=='code' and _o.seg is not None and _o.seg!=src: W(f'SMC16 cross seg {_m16[1]} written from seg {src} target seg {_o.seg}'); SMC16BAD.append(l.strip())
        if l.startswith('@JX '):
            # a far jump that pushes nothing: maps the target's segment and jumps (zfN<k>). For a 6502 JMP after a TXS
            # (NEWBRK): the return address the stack now holds belongs to whatever segment pushed it, not to this one,
            # so @J's zret<src> (which returns with src mapped) would return into the wrong segment
            t=l.split()[-1]; o_=owner_of.get(t)
            if o_ is None or o_.seg is None or o_.seg==src: out.append(f'  JP {t}')
            else: out+=[f'  LD HL,{t}',f'  JP zfN{o_.seg}']
        elif l.startswith('@J'):
            p=l.split()
            t=p[-1]; cond=p[1] if len(p)==3 else None
            f=far_loc(t,src)
            if f==t:
                # JR when the previous pass (same run) had the target within reach of this very site: zj<n> marks
                # each near @J (numbered in conversion order, the same every pass); the code only shrinks from one
                # pass to the next (JPs become JRs), and a JR that still fails to assemble is a JP next pass (ZJNO)
                _jn[0]+=1; jl=f'zj{_jn[0]}'; out.append(jl+':')
                j='JP'
                if (cond in('Z','NZ','C','NC',None)) and jl in PREV and jl not in ZJNO and t in PREV and t in owner_of and (owner_of[t].seg==src or (src==-1 and owner_of[t].seg is None and owner_of[t].kind=='code')) and -110<PREV[t]-PREV[jl]-2<110: j='JR'
                out.append(f'  {j} {cond},{t}' if cond else f'  {j} {t}')
            elif src>=0 and (src,t) in ZDP:
                out.append(f'  JP {cond},{ZDP[(src,t)]}' if cond else f'  JP {ZDP[(src,t)]}')
            elif src>=0 and (src,owner_of[t].seg) in ZCP:
                # a far tail jump through the pair thunk: it returns to whoever called this routine, segment src mapped
                zc=ZCP[(src,owner_of[t].seg)]
                if cond:
                    inv={'Z':'NZ','NZ':'Z','C':'NC','NC':'C','M':'P','P':'M','PO':'PE','PE':'PO'}[cond]
                    cnt[0]+=1; k=f'zs_{cnt[0]}'
                    out+=[f'  JP {inv},{k}',f'  LD HL,{t}',f'  JP {zc}',f'{k}:']
                else: out+=[f'  LD HL,{t}',f'  JP {zc}']
            elif src>=0:
                # a far tail jump: straight into the caller's own thunk (it pushes zret<src>, which returns to
                # whoever called this routine with segment src mapped: right for a local or a far caller), not
                # CALL thunk : RET (5 NOPs and a stack slot more)
                out.append(f'  JP {cond},{f}' if cond else f'  JP {f}')
            else:
                if cond:
                    inv={'Z':'NZ','NZ':'Z','C':'NC','NC':'C','M':'P','P':'M','PO':'PE','PE':'PO'}[cond]
                    cnt[0]+=1; k=f'zs_{cnt[0]}'
                    out+= [f'  JP {inv},{k}',f'  CALL {f}','  RET',f'{k}:']
                else: out+=[f'  CALL {f}','  RET']
        elif re.match(r'\s*(CALL|JP)\s+(?:\w+,)?zacc_(set|clr)\d+\s*$',l):
            # ACCCON TSB/TRB with a constant mask (x6z, or hand-written): the variant for this segment (link_tail.py)
            m_=re.match(r'\s*(CALL|JP)\s+((?:\w+,)?)zacc_(set|clr)(\d+)\s*$',l)
            # (one variant for every segment, through zacc_tsb/trb: the per-segment ones (constant config byte, no
            # (zsid) read) cost 88 bytes of runtime for 1.5 NOPs/iter)
            k_=-1
            ZACCV.add((m_[3],int(m_[4]),k_))
            out.append(f'  {m_[1]} {m_[2]}zacc_{m_[3]}{m_[4]}_{k_ if k_>=0 else "x"}')
        elif l.startswith('@ACC'):
            # ACCCON bits in line (hand-written code, or x6z's ACCINL sites): '@ACC set|clr m R', R = what the site
            # gives up: A (A ends = m, compiled LDA #m semantics), - (A dead after), BC (B and C dead after; A kept),
            # K (nothing: A, BC kept).  A and - leave B = 0 (they need B = 0 or dead at the site).
            # HL clobbered, F and the shadow registers kept; zaccv / zxs / gate array as zacc_set<m>/zacc_clr<m>
            # (zxs first: an interrupt in between maps (zsid)|(zxs), the new X early, which the OUT repeats).
            _p=l.split(); op_,m_,r_=_p[1],int(_p[2]),_p[3]
            if src is None or src<0:
                out.append(f'  CALL zacc_{op_}{m_}_x'); ZACCV.add((op_,m_,-1))
                if r_=='A': out.append(f'  LD A,{m_}')
            else:
                out.append('  LD HL,zaccv')
                out+=[f'  {"SET" if op_=="set" else "RES"} {b},(HL)' for b in range(8) if m_>>b&1]
                if m_&4:
                    zx_=0xC3 if op_=='set' else 0xC1
                    out+=['  INC HL',f'  LD (HL),{zx_}']
                    if STOCKL and src<3: pass       # (banks 4-6 at &4000: X is only recorded; the next switch to bank 7 uses it)
                    elif r_=='BC': out+=[f'  LD BC,0x7F00+{segbits(src)|zx_ if not STOCKL else zx_}','  OUT (C),C']
                    elif r_=='K': out+=['  PUSH BC',f'  LD BC,0x7F00+{segbits(src)|zx_ if not STOCKL else zx_}','  OUT (C),C','  POP BC']
                    else: out+=['  LD B,0x7F',f'  LD A,{segbits(src)|zx_ if not STOCKL else zx_}','  OUT (C),A','  LD B,0']
                if r_=='A': out.append(f'  LD A,{m_}')
        elif l.startswith('@C'):
            t=l.split()[1]
            if src>=0 and _isfar(t,src) and (src,t) in ZDP: out.append(f'  CALL {ZDP[(src,t)]}')
            elif src>=0 and _isfar(t,src) and (src,owner_of[t].seg) in ZCP: out+=[f'  LD HL,{t}',f'  CALL {ZCP[(src,owner_of[t].seg)]}']
            else:
                f_=far_loc(t,src)
                # ;@Cn marks a near @C (a comment: the binaries are unchanged) for tools/farcheck.py --all, which checks
                # every @C/@J site as if a layout made it far (near @J sites carry their zj<n> label)
                out+=([';@Cn'] if f_==t else [])+[f'  CALL {f_}']
        elif not ' EQU ' in l and not l.lstrip().startswith('ASSERT') and (re.match(r'\s*LD \(.*\),A$',l) or re.search(r'\bO[A-Za-z0-9]+_[0-9A-F]{4}',l)) and any((owner_of.get(m) is not None and owner_of[m].seg!=src and owner_of[m].seg is not None and owner_of[m].kind=='code') for m in _smclabs(l)):
            m_=[m for m in _smclabs(l) if owner_of.get(m) is not None and owner_of[m].kind=='code'][0]; sb=0xC0|(owner_of[m_].seg<<3)
            if STOCKL: sb=0 if owner_of[m_].seg==3 else 0xC4+owner_of[m_].seg
            mm=re.match(r'\s*LD \((.*)\),A$',l)
            if mm:
                if src>=0: ZWP.add((src,owner_of[m_].seg)); out+=[f'  LD HL,{mm[1]}',f'  CALL zw{src}_{owner_of[m_].seg}']; _zwhl(lines,li)
                else: out+=['  PUSH AF',f'  LD A,{sb}','  LD (zfws),A','  POP AF',f'  LD HL,{mm[1]}','  CALL zfw']
            else:
                m2=re.match(r'\s*LD HL,(.*)$',l)
                n2=lines[li+1].strip() if li+1<len(lines) else ''
                m3=re.match(r'LD \(HL\),([CE])$',n2)
                if m2 and m3:
                    if src>=0: ZWP.add((src,owner_of[m_].seg)); out+=['  PUSH AF',f'  LD A,{m3[1]}',f'  LD HL,{m2[1]}',f'  CALL zw{src}_{owner_of[m_].seg}','  POP AF']; skip[0]=True; _zwhl(lines,li+1)
                    else: out+=['  PUSH AF',f'  LD A,{sb}','  LD (zfws),A',f'  LD A,{m3[1]}',f'  LD HL,{m2[1]}','  CALL zfw','  POP AF']; skip[0]=True
                else:
                    W('XSEG form: '+l.strip()[:40]+' / '+n2); out.append(l)
        else:
            if '@F' in l:
                # a direct CALL/JP of a far-capable target: plain call in the same segment, the caller's own
                # thunk otherwise; an address taken (LOW/HIGH, DW) still needs the global thunk
                dc=re.match(r'\s*(CALL|JP)\s+(?:\w+,)?@F\w+@\s*$',l) and src>=0
                l=re.sub(r'@F(\w+)@',lambda m:far_loc(m[1],src) if dc else far_of(m[1],-99),l)
            if 'LOW' in l or 'HIGH' in l or l.lstrip().startswith('DW') or l.lstrip().startswith('DB'):
                def rp(m):
                    t=m[1]; o=owner_of.get(t)
                    # a routine address loaded as an immediate (LOW/HIGH) escapes to wherever it is called from:
                    # the global thunk, unless it stays inside the same partition unit (a self-patching routine)
                    esc=('LOW' in l or 'HIGH' in l) and is_entry(t) and UNIT_OF.get(id(curpiece[0]),-1)!=UNIT_OF.get(id(o),-2)
                    if o is not None and o.kind=='code' and t[0]=='L' and o.seg is not None and (src!=o.seg or esc):
                        far.add(t); return 'F_'+t
                    return t
                l=re.sub(LRE,rp,l)
            out.append(l)
    return out

# fixed code and segment data into the fixed holes (gW: _fixcode, _dataspill above), before the row-31 thunk
# weights, which see only segment code
PREV={}; ZJNO=set(); _jn=[0]; ZDP={}; ZCP={}; ZACCV=set(); SMC16BAD=[]
# (STOCKL: defined before kzpart, below ovr.d)
# (shipsB6) room for the runtime's growth: the global far thunks F_<t> (6 bytes each, link_tail.py) go into the largest
# hole left in [RTLIM, &2C00], else into the runtime, which must end by RTLIM.  Their number depends on the partition
# (which segments a DW table's code targets land in) and is known only after link_tail's first pass, but _fixcode and
# _dataspill below fill every hole they can: a partition that needed more thunks than the runtime's spare bytes failed
# with NO ROOM runtime.  KZFRES = bytes kept free at the bottom of the low code area (just above the runtime, so RTLIM
# rises by them); 0 normally, set by the retry at the end of this file (link.py re-runs itself with the overflow added).
_FRES=int(os.environ.get('KZFRES','0'))
if _FRES:
    _rf=[f for f in free if f[2]==RTAREA and f[0]==AREAS[RTAREA][0]]
    if _rf and _rf[0][1]-_rf[0][0]>=_FRES: _rf[0][0]+=_FRES
    else: print('KZFRES: no hole at the bottom of the low code area for',_FRES,'bytes')
    print('KZFRES: kept',_FRES,'bytes above the runtime')
B7XPL=[]      # (start, [pieces of one run], size): bank 7 code in fixed RAM (kzpart B7XRUNS)
def _b7x(free_):
    """(KZ4) place kzpart's B7X runs in the fixed holes, largest first, each measured by assembling it alone (converted
    as segment 3's code, two rounds as _fixcode); a run that does not fit is a link failure (bank 7 has no room for it)"""
    if not B7XRUNS: return
    global PREV
    import tempfile
    _td=tempfile.mkdtemp(prefix='kzbx'); _far0=set(far); _loc0={k_:set(v_) for k_,v_ in locfar.items()}
    for _round in (0,1):
        _jn[0]=0; _tl=[]
        for n_,r_ in enumerate(B7XRUNS):
            _tl+=[' ORG 0',f'zbxS{n_}:']
            for p_ in r_: _tl+=conv(p_.lines,3)
            _tl+=[f'zbxE{n_}:']
        open(_td+'/bx.asm','w').write('\n'.join(_tl)+'\n')
        subprocess.run([os.environ.get('SJASMPLUS','/Users/ebenupton/lander_cpc/tools/bin/sjasmplus'),'--nologo','--msg=none','--sym='+_td+'/bx.sym',_td+'/bx.asm'],capture_output=True,text=True)
        _fs={}
        for ln in open(_td+'/bx.sym'):
            q_=ln.split()
            if len(q_)>=3: _fs[q_[0].rstrip(':')]=int(q_[2],16)
        PREV=_fs
    PREV={}; _jn[0]=0; far.clear(); far.update(_far0); locfar.clear(); locfar.update(_loc0)
    for f_ in os.listdir(_td): os.remove(_td+'/'+f_)
    os.rmdir(_td)
    for n_,r_ in sorted(enumerate(B7XRUNS),key=lambda x:(id(x[1]) in _B7XAUTO,-(_fs[f'zbxE{x[0]}']-_fs[f'zbxS{x[0]}']))):    # (b7x.txt's runs first: kzpart has taken them off bank 7)
        sz=_fs[f'zbxE{n_}']-_fs[f'zbxS{n_}']+2      # (+2: a JP may not become a JR in the final pass)
        best=None
        for f in free_:
            if f[1]-f[0]>=sz and (best is None or f[1]-f[0]<best[1]-best[0]): best=f
        if best is None:
            if id(r_) in _B7XAUTO: continue      # (an automatic run that does not fit stays in bank 7)
            print('NO ROOM B7X run',next(l for p_ in r_ for l in p_.lines if l.endswith(':')),sz); W('NO ROOM B7X'); continue
        lo,hi,ai=best; free_.remove(best)
        st=hi-sz if ai==RTAREA else lo
        if st>lo: free_.append([lo,st,ai])
        if st+sz<hi: free_.append([st+sz,hi,ai])
        B7XPL.append((st,r_,sz))
        for p_ in r_: segs[3].remove(p_); fill[3]-=p_.size
    print('B7X: %d runs, %d bytes of bank 7 code in fixed RAM'%(len(B7XPL),sum(x[2] for x in B7XPL)),[(hex(st),sz) for st,r_,sz in B7XPL][:12])
    print('B7X automatic:',sum(1 for st,r_,sz in B7XPL if id(r_) in _B7XAUTO),'runs',sum(sz for st,r_,sz in B7XPL if id(r_) in _B7XAUTO),'bytes',' '.join(sorted(next(l[:-1] for p_ in r_ for l in p_.lines if l.endswith(':')) for st,r_,sz in B7XPL if id(r_) in _B7XAUTO)))
# (parity/layout) KZB7AUTO (default 1 with KZ4): fixed RAM left after the fixed data is bank 7's overflow.  After the
# partition, more of bank 7's fall-through runs are offered to _b7x besides tools/b7x.txt's (which kzpart knows and has
# taken off its units): any run of segment 3 with no DS/ALIGN/rtx line, taken with every run it shares a literal
# JR/DJNZ with (the group must be adjacent in the bank's order, and moves as one block), largest first while the
# holes have room by the size estimates; _b7x then measures each and leaves in bank 7 what does not fit.  Code in
# fixed RAM runs as bank 7's (same thunks, same calls), at the same speed, so which runs go does not matter: kzpart's
# KZRES7 counts on the room (kzpart.py).  KZB7XNO = labels whose runs must stay (comma-separated); KZB7XKEEP = bytes
# of holes left alone.
_B7XAUTO=set()
def _b7xauto(free_):
    if not _KZ4 or os.environ.get('KZB7AUTO','1')=='0': return
    L=segs[3]; runs=[]; cur=[]
    for p_ in L:
        cur.append(p_)
        if _kz_uncond(p_): runs.append(cur); cur=[]
    if cur: runs.append(cur)
    no={x for x in os.environ.get('KZB7XNO','').split(',') if x}
    lab={}; bad=set()
    for i_,r_ in enumerate(runs):
        for p_ in r_:
            if getattr(p_,'b7x',False): bad.add(i_)
            for l in p_.lines:
                if l.endswith(':'):
                    lab[l[:-1]]=i_
                    if l[:-1] in no: bad.add(i_)
                elif ' EQU ' in l: lab[l.split()[0]]=i_
                elif re.match(r'\s*(DS |ALIGN |; @rtx|ASSERT )',l): bad.add(i_)
    par=list(range(len(runs)))
    def fnd(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    _jr=re.compile(r'\s*(?:JR|DJNZ)\s+(?:\w+\s*,\s*)?([A-Za-z_]\w*)\s*$')
    for i_,r_ in enumerate(runs):
        for p_ in r_:
            for l in p_.lines:
                m_=_jr.match(l.split(';')[0])
                if not m_: continue
                j_=lab.get(m_[1])
                if j_ is None: bad.add(i_)            # (a relative jump out of bank 7's runs: never)
                elif j_!=i_: par[fnd(i_)]=fnd(j_)
    grp=collections.defaultdict(list)
    for i_ in range(len(runs)): grp[fnd(i_)].append(i_)
    cand=[]
    for g_ in grp.values():
        if any(i_ in bad for i_ in g_) or g_[-1]-g_[0]+1!=len(g_): continue
        ps=[p_ for i_ in g_ for p_ in runs[i_]]
        if not any(l.endswith(':') for p_ in ps for l in p_.lines): continue
        cand.append((sum(p_.size for p_ in ps),g_[0],ps))
    room=sorted((f[1]-f[0] for f in free_),reverse=True); keep=int(os.environ.get('KZB7XKEEP','0'))
    for r_ in B7XRUNS:        # (b7x.txt's runs come first: the same best fit as _b7x, by the estimates)
        sz=sum(p_.size for p_ in r_)+2; k_=[x for x in room if x>=sz]
        if k_: room.remove(min(k_)); room.append(min(k_)-sz)
    n=0; b=0
    for sz,_,ps in sorted(cand,key=lambda x:(-x[0],x[1])):
        k_=[x for x in room if x>=sz+2+keep]
        if not k_: continue
        room.remove(min(k_)); room.append(min(k_)-sz-2)
        B7XRUNS.append(ps); _B7XAUTO.add(id(ps)); n+=1; b+=sz
        for p_ in ps: p_.b7x=True
    print('B7X automatic: offered',n,'runs',b,'bytes of',len(cand),'candidates',sum(x[0] for x in cand),'bytes')
# (parity/layout) chosen before _b7x measures its runs: a far site's size depends on it (LD HL,t : CALL zc<s>_<k> is 3
# bytes more than CALL G<s>_t), and runs measured without it overflowed their fixed holes by 4-19 bytes
# row-31 thunks (link_tail.py, in the screen banks' holes) for the busiest cross-segment calls by tools/callw.txt:
#  direct zd<s>_<t> for a hot (caller segment, target) pair: a far @C/@J site is CALL/JP zd<s>_<t>, which maps the
#   target's segment, CALLs it, maps s back and returns (32 NOPs for a call: 11 less than CALL G<s>_<t>);
#  pair zc<s>_<k> for the remaining busy (caller segment, target segment) pairs: LD HL,t : CALL/JP zc<s>_<k>
#   (maps k, CALL zjphl, maps s back: 36 NOPs)
# Grind6: the weights come from tools/farw.txt when it exists (a fresh tools/zfar.py profile of the current code, no
# max-merge: callw.txt keeps stale edges, which steer the partition well enough but took thunk slots for calls that no
# longer exist), else from callw.txt
_zcw=collections.Counter(); _zdw=collections.Counter()
_ZWF=ROOT+('tools/farw.txt' if os.path.exists(ROOT+'tools/farw.txt') else 'tools/callw.txt')
if os.path.exists(_ZWF):
    for _ln in open(_ZWF):
        _p=_ln.split()
        if len(_p)!=3: continue
        _oa=owner_of.get(_p[1]); _ob=owner_of.get(_p[2])
        if _oa is None or _ob is None or _oa.kind!='code' or _ob.kind!='code': continue
        if _oa.seg is not None and _ob.seg is not None and _oa.seg!=_ob.seg:
            _zdw[(_oa.seg,_p[2])]+=float(_p[0])
ZTN=int(os.environ.get('ZTN','15'))     # thunks that fit the holes (3 to a hole, blocks 2-6)
ZDMIN=float(os.environ.get('ZDMIN','0.15' if _ZWF.endswith('farw.txt') else '0.7'))
ZDP={}; ZCP={}
for (s_,t_),w_ in _zdw.most_common():
    if w_>=ZDMIN and len(ZDP)<ZTN: ZDP[(s_,t_)]=f'zd{s_}_{t_}'
    else: _zcw[(s_,owner_of[t_].seg)]+=w_
for sk,w in _zcw.most_common():
    if w>=0.25 and len(ZDP)+len(ZCP)<ZTN: ZCP[sk]=f'zc{sk[0]}_{sk[1]}'
print('ZDP',{v:round(_zdw[k],2) for k,v in ZDP.items()}); print('ZCP',{v:round(_zcw[k],2) for k,v in ZCP.items()})
_b7xauto(free)
_b7x(free)
_fixcode(free)
_dataspill(free)
for A_ in AREAS: A_[2].sort(key=lambda x:(x[0],x[1].size>0))
print('free after fixed code and data',sum(f[1]-f[0] for f in free),sorted([(f[1]-f[0],hex(f[0])) for f in free])[-8:])
PREV={}
ZGBAD=set(); ZJNO=set(); _jn=[0]; _JRT=re.compile(r'^\s*(?:JR|DJNZ)\s+(?:\w+,)?(\w+)\s*$')
SMC16BAD=[]
ZACCV=set()
exec(open(ROOT+'tools/link_tail.py').read())
print('pass1 ok')
PREV=dict(sym)
far=set(); cnt[0]=0; locfar.clear(); ZWP.clear(); SMC16BAD.clear()
exec(open(ROOT+'tools/link_tail.py').read())
for _zp in range(6 if STOCKL else 3):
    if not ZGRETRY and not (STOCKL and STKBAD[0]): break
    print('pass again (ZGBAD)'); PREV=dict(sym)
    far=set(); cnt[0]=0; locfar.clear(); ZWP.clear(); SMC16BAD.clear()
    exec(open(ROOT+'tools/link_tail.py').read())
# fail loudly: the gate must not run on a partial layout
_bad=[l for l in open(OUT+'elite.lst') if 'error' in l]
# (shipsB6) the runtime overflowed (NO ROOM runtime, e.g. a partition needing more global far thunks than it had room
# for): link again with that many more bytes kept free above it (KZFRES, before _fixcode above), at most 3 times
if 'zrtend' in sym and sym['zrtend']>RTLIM and int(os.environ.get('KZFRESN','0'))<3:
    os.environ['KZFRES']=str(_FRES+sym['zrtend']-RTLIM)
    os.environ['KZFRESN']=str(int(os.environ.get('KZFRESN','0'))+1)
    print('runtime overflow by',sym['zrtend']-RTLIM,'bytes: linking again with KZFRES',os.environ['KZFRES']); sys.stdout.flush()
    os.execv(sys.executable,[sys.executable,os.path.abspath(__file__)])   # (link.py takes no arguments; sys.argv is x6z's)
if SMC16BAD: print('SMC16 cross-segment 16-bit code stores (no zfw for them):',SMC16BAD[:5])
if _bad or SMC16BAD or any(k.startswith('ZWHL') for k in warn) or any(k.startswith('undefined') or k.startswith('NO ROOM') or (k.startswith('ZXL') and not os.environ.get('ZXLOK')) for k in warn):
    print('NO ROOM link: %d assembler errors%s'%(len(_bad),', undefined labels' if any(k.startswith('undefined') for k in warn) else ''))
    sys.exit(2)
