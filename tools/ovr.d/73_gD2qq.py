# Standard (recursive) text tokens Huffman-coded (gD2): QQ18 (HZ &D371-&D730, 960 bytes, tokens 0..148 EOR RE)
# and its index QQ18IX go; ex (B4 &97DA-&9847: TT51w, TT49w, TT47, ex, the scan, TT50, TT48) is hand-written
# around a decoder (zqsym) of its own (72_gD2text's zhsym lives in DETOK's segment).  Same coding as there: a
# canonical code with an escape for the rarest characters, groups of 4 tokens byte aligned, zqx = the groups'
# lengths, zqcnt = per code length (cnt, cnt+base), zqs = the symbols; zqsym: Z when the symbol is the
# terminator (_QEND).
# ex's exits as the 6502's: TT50 prints the token's first character whatever it is (no QQ18 token is empty),
# then up to the terminator (see _Q), each through TT27 with V(1 0) and Y (here the decoder's pointer and bit buffer)
# stacked around it, and with the flags the 6502 has there: ex's entry ones for the first character (PHP/PLP),
# then the last TT27's (TT27's digit printers read the carry), kept in AF' while the decoder runs.
# Out: A = 0 with Z set, N and V clear, the carry and X as the last TT27 left them, B = D = 0;
# Y and V(1 0) are the decoder's (the 6502's are a place in QQ18: nothing reads them after ex, V is dead at
# every gate and session snapshot, as the CPC's V already differed from the BBC's: HZ is at &8000).
# TT47: SBC #160 as compiled (its carry reaches TT27 through ex's PHP/PLP).
_RE=0x23
_QGB=2; _QG=1<<_QGB    # tokens per byte-aligned group (2: +50 bytes, ex ~30% faster)
def _qtoks():
    out=[]; cur=[]
    for x in range(0xD371,0xD731):
        v=snapbyte('HZ',x)
        if v==0: out.append(bytes(cur)+b'\0'); cur=[]
        else: cur.append(v^_RE)
    return out
# what TT50 prints for token i: three tokens are empty (128, 147, 148): their terminator is printed as
# 0 EOR RE = '#' and the print runs on into the next token (128 prints '#' and token 129; 147 '#' alone, token
# 148 being empty too; 148, out of ex's reach (its tokens are 0..145), '#' alone)
_Q0=_qtoks()[:149]; assert len(_Q0)==149
_Q=[t if len(t)>1 else (b'#'+_Q0[i+1] if i+1<149 and len(_Q0[i+1])>1 else b'#\0') for i,t in enumerate(_Q0)]
assert [i for i,t in enumerate(_Q0) if len(t)==1]==[128,147,148] and all(len(t)>1 for t in _Q)
# characters decode to any byte, 0 included (a stored &23: TT27's code 0), so the terminator is a symbol of its
# own, _QEND, a byte value no token prints
_free=sorted(set(range(1,256))-set(b''.join(t[:-1] for t in _Q)))
_QEND,_QESC=_free[0],_free[1]
_Q=[t[:-1]+bytes([_QEND]) for t in _Q]
_qcnt=_col.Counter()
for _t in _Q: _qcnt.update(_t)
def _qbuild(th):
    c=_col.Counter({s:v for s,v in _qcnt.items() if v>th})
    e=sum(v for s,v in _qcnt.items() if v<=th)
    if e: c[_QESC]=e
    L=_hlen(c); maxl=max(L.values())
    syms=sorted(L,key=lambda s:(L[s],s)); code={}; cc=0; tab=[]; base=0
    for l in range(1,maxl+1):
        n=[s for s in syms if L[s]==l]
        for s in n: code[s]=(cc,l); cc+=1
        tab+=[len(n),(len(n)+base)&255]; base+=len(n); cc<<=1
    def bits_of(s):
        if s in code: return format(code[s][0],'0%db'%code[s][1])
        return format(code[_QESC][0],'0%db'%code[_QESC][1])+format(s,'08b')
    out=bytearray(); lens=[]
    for g in range(0,len(_Q),_QG):
        bits=''.join(bits_of(s) for t in _Q[g:g+_QG] for s in t)
        bits+='0'*(-len(bits)%8)
        out+=bytes(int(bits[k:k+8],2) for k in range(0,len(bits),8)); lens.append(len(bits)//8)
    return len(out)+len(syms)+len(tab)+len(lens),syms,tab,bytes(out),lens
_qth=min(range(12),key=lambda th:_qbuild(th)[0])
_,_qsyms,_qtab,_qst,_qln=_qbuild(_qth)
assert len(_qsyms)<=256 and max(_qln)<256
def _qd1(buf,bp):
    out=[]
    def gb():
        nonlocal bp
        v=(buf[bp>>3]>>(7-(bp&7)))&1; bp+=1; return v
    while True:
        v=0; k=0
        while True:
            v=2*v+gb(); n=_qtab[2*k]
            if v<n: s=_qsyms[(v+_qtab[2*k+1]-n)&255]; break
            v-=n; k+=1
        if s==_QESC:
            s=0
            for _q in range(8): s=2*s+gb()
        out.append(s)
        if s==_QEND: return bytes(out),bp
for _i,_t in enumerate(_Q):
    _bp=sum(_qln[:_i//_QG])*8
    for _j in range(_i%_QG+1): _o,_bp=_qd1(_qst,_bp)
    assert _o==_t,(_i,_o,_t)
ZQMIN=next(k for k in range(len(_qtab)//2) if _qtab[2*k])   # code lengths 1..ZQMIN have no symbol
print('gD2 QQ18: escape at',_qth,'symbols',len(_qsyms),'stream',len(_qst),'index',len(_qln)-1,'table',len(_qtab)+len(_qsyms))
refs['HZ'].discard(0xD371)
O('HZ',0xD371,0xD731)
OV.pop(('B4',0x9809),None)
# master's hand-written TT27 family (57_gB4b, B4 95BF-9809) carries its own ex (97DA-9809, with TT51 at 9809 and
# TT50 at 9819 for the plain QQ18): cut it at 97DA, where this ex starts, and send its jumps to ex (JR LB4_97EA, a
# label now in another override) through @J
if ('B4',0x95BF) in OV:
    _e,_t=OV[('B4',0x95BF)]; assert _e==0x9809 and 'LB4_97DA:' in _t
    _t=_t[:_t.index('LB4_97DA:')].replace('JR LB4_97EA\n','@J  LB4_97EA\n')
    assert 'LB4_97EA' in _t and 'JR LB4_97EA' not in _t
    OV[('B4',0x95BF)]=(0x97DA,_t)
OV.pop(('B4',0x9819),None)
O('B4',0x97DA,0x9848,'''LB4_97E8:
CCF
SBC A,160
CCF
LB4_97EA:
LD C,A
EX AF,AF'
LD A,C
'''+'RRCA\n'*_QGB+'AND '+str(255>>_QGB)+'''
LD B,A
INC B
LD HL,zqx
LD DE,zqst
JR czqx_s
czqx_l:
LD A,E
ADD A,(HL)
LD E,A
JR NC,czqx_n
INC D
czqx_n:
INC HL
czqx_s:
DJNZ czqx_l
CALL zh1t
LD D,B
LD E,0x80
LD A,C
AND '''+str(_QG-1)+'''
LD C,A
JR Z,czqx_p
czqx_k:
CALL zqsym
JR NZ,czqx_k
DEC C
JR NZ,czqx_k
czqx_p:
CALL zqsym
czqx_u:
LD L,A
EX AF,AF'
LD A,L
PUSH DE
LD HL,(0x3A)
PUSH HL
CALL LB4_9747
POP HL
LD (0x3A),HL
POP DE
EX AF,AF'
CALL zqsym
JR NZ,czqx_u
EX AF,AF'
LD A,1
DEC A
LB4_9833:
RET
zqsym:
LD HL,zqcnt
XOR A
'''+''.join('SLA E\nCALL Z,zh1r\nADC A,A\n' for _k in range(ZQMIN))+'''zq_b:
SLA E
CALL Z,zh1r
ADC A,A
SUB (HL)
INC HL
JR C,zq_f
INC HL
JR zq_b
zq_f:
ADD A,(HL)
LD HL,zqs
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
LD A,(HL)
CP '''+str(_QESC)+'''
JR Z,zq_e
CP '''+str(_QEND)+'''
RET
zq_e:
LD A,1
zq_e1:
SLA E
CALL Z,zh1r
RLA
JR NC,zq_e1
CP '''+str(_QEND)+'''
RET
zqs:
'''+_db(bytes(_qsyms)))
# gV: the stream lives in bank 1's dashboard rows (link.py SCRH1), after DETOK's: zqst is its linear offset there
SCRH1.append(('zqst',bytes(_qst)))
# and the group lengths and the code-length counts in row 31 of block 7 (link.py SCR31), with DETOK's counts
SCR31.append(('zqx',bytes(_qln[:-1]))); SCR31.append(('zqcnt',bytes(_qtab[2*ZQMIN:])))
