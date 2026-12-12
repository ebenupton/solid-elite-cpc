# Extended text tokens Huffman-coded (gD2): TKN1 (B7c &99B7-&A4FE, 2888 bytes) and RUTOK (HZ &D7B5-&DA38,
# 644 bytes) become one canonical Huffman stream read by a hand-written decoder (zhsym) in DETOK; QQ18 (73_gD2qq's
# ex) is coded with the same code and decoder.
#
# The tables are built here at link time from the BBC bytes (EOR VE undone): a token X (1..255 in TKN1,
# 1..26 in RUTOK: what DETOK / DETOK3 print, the text after the X-th delimiter) is its characters followed by
# the delimiter (symbol _XEND, below).  Every 4 tokens (index i = X-1, group i DIV 4) start on a byte boundary; zhxt /
# zhxr hold the table's stream address then each group's length in bytes, so DETOK adds up i DIV 4 lengths and
# decodes (i MOD 4) tokens to skip, instead of the 6502's scan from the table start (CPIR over ~730 bytes).
#
# zxsk (DETOK's and ex's, 73_gD2qq): DE += the B-1 group lengths at HL (the group's linear offset), V = its address
# (zh1t), E = the bit buffer's sentinel, then C AND 3 tokens skipped (C = their count left = 0).
# zhsym: one symbol.  E is the bit buffer (bits left-aligned, then a 1 sentinel; E = 0 after a shift: the
# sentinel went out, load the next byte from V(1 0)).  Canonical code, per length L a pair (cnt_L,
# cnt_L + base_L): v = 2v + bit; v < cnt_L is symbol zhs[base_L + v], else v -= cnt_L and on to L+1.
# Out: A = the symbol, Z when it is the delimiter (CP _XEND); HL used; B, C, D kept.  Between characters the stream state
# is V(1 0) and E (Y), which DETOK2 keeps (the 6502's DTL2 loop relies on that too), and an inner DETOK
# (recursive tokens, DT6) stacks and restores both.  V and Y are restored at DTEX as before; X is 0 for an
# empty token and DETOK2's otherwise; the exit carry is the entry one (empty token) or the last DETOK2's, via
# AF' as before (the decoder does not touch AF').
import heapq as _hq, collections as _col
_VE=0x57
def _tks(mp,a,b):
    out=[]; cur=[]
    for x in range(a,b):
        v=snapbyte(mp,x)^_VE
        if v==0: out.append(bytes(cur)); cur=[]
        else: cur.append(v)
    return out
_t1=_tks('B7c',0x99B7,0xA4FF); assert len(_t1)==256 and _t1[0]==b''
_ru=_tks('HZ',0xD7B5,0xDA39); assert len(_ru)>=27
# QQ18 (the standard tokens, 73_gD2qq's ex) shares the code: one symbol table (zhs), one count table (zhcnt) and
# one decoder (zhsym) for both.  QQ18 token i is what TT50 prints (three tokens are empty: 128, 147, 148; their
# terminator is printed as 0 EOR RE = '#' and the print runs on into the next token: 128 prints '#' and token
# 129, 147 '#' alone, token 148 being empty too; 148, out of ex's reach (its tokens are 0..145), '#' alone).
# QQ18 characters decode to any byte, 0 included (a stored &23: TT27's code 0), so every token, TKN1's too, ends
# in a symbol of its own, _XEND, a byte value no token prints; zhsym's Z flag is CP _XEND.
_RE=0x23
_QGB=2; _QG=1<<_QGB    # QQ18 tokens per byte-aligned group (2: +50 bytes, ex ~30% faster)
def _qtoks():
    out=[]; cur=[]
    for x in range(0xD371,0xD731):
        v=snapbyte('HZ',x)
        if v==0: out.append(bytes(cur)); cur=[]
        else: cur.append(v^_RE)
    return out
_Q0=_qtoks()[:149]; assert len(_Q0)==149
_Q=[t if t else (b'#'+_Q0[i+1] if i+1<149 and _Q0[i+1] else b'#') for i,t in enumerate(_Q0)]
assert [i for i,t in enumerate(_Q0) if not t]==[128,147,148] and all(_Q)
_T1=[_t1[x] for x in range(1,256)]          # i = X-1, X = 1..255
_RU=[_ru[x] for x in range(1,27)]           # X = 1..26
_XEND,_ESC=sorted(set(range(1,256))-set(b''.join(_T1+_RU+_Q)))[:2]
_T1=[t+bytes([_XEND]) for t in _T1]; _RU=[t+bytes([_XEND]) for t in _RU]; _Q=[t+bytes([_XEND]) for t in _Q]
_cnt=_col.Counter()
for _t in _T1+_RU+_Q: _cnt.update(_t)
def _hlen(cnt):
    h=[(c,i,(s,)) for i,(s,c) in enumerate(sorted(cnt.items()))]; _hq.heapify(h); L=_col.Counter(); k=len(h)
    while len(h)>1:
        a=_hq.heappop(h); b=_hq.heappop(h)
        for s in a[2]+b[2]: L[s]+=1
        k+=1; _hq.heappush(h,(a[0]+b[0],k,a[2]+b[2]))
    return L
# symbols seen at most _th times are sent as the escape symbol (_ESC) and then their 8 bits; _th is the one that
# makes the symbol table smallest while the streams still fit bank 1's hole (3584 bytes) and the count and symbol
# tables row 31 of block 7 (64 bytes)
def _build(th):
    c=_col.Counter({s:v for s,v in _cnt.items() if v>th})
    e=sum(v for s,v in _cnt.items() if v<=th)
    if e: c[_ESC]=e
    L=_hlen(c); maxl=max(L.values())
    syms=sorted(L,key=lambda s:(L[s],s)); code={}; cc=0; tab=[]; base=0
    for l in range(1,maxl+1):
        n=[s for s in syms if L[s]==l]
        for s in n: code[s]=(cc,l); cc+=1
        tab+=[len(n),(len(n)+base)&255]; base+=len(n); cc<<=1
    def bits_of(s):
        if s in code: return format(code[s][0],'0%db'%code[s][1])
        return format(code[_ESC][0],'0%db'%code[_ESC][1])+format(s,'08b')
    def stream(toks,g):
        """byte-aligned groups of g tokens: (bytes, [group lengths])"""
        out=bytearray(); lens=[]
        for k in range(0,len(toks),g):
            bits=''.join(bits_of(s) for t in toks[k:k+g] for s in t)
            bits+='0'*(-len(bits)%8)
            out+=bytes(int(bits[j:j+8],2) for j in range(0,len(bits),8)); lens.append(len(bits)//8)
        return bytes(out),lens
    st1,ln1=stream(_T1,4); sru,lnr=stream(_RU,4); sq,lq=stream(_Q,_QG)
    zmin=next(k for k in range(len(tab)//2) if tab[2*k])
    fits=len(st1)+len(sru)+len(sq)<=8*448 and len(tab)-2*zmin+len(syms)<=64 and max(lq)<256
    return (0 if fits else 1,len(syms),len(st1)+len(sru)+len(sq)),syms,tab,maxl,st1,ln1,sru,lnr,sq,lq
_th=min(range(40),key=lambda th:_build(th)[0])
_,_syms,_tab,_maxl,_st1,_ln1,_sru,_lnr,_qst,_qln=_build(_th)
assert _[0]==0 and len(_syms)<=256 and _maxl<=24 and max(_ln1+_lnr)<512
# one stream: TKN1's 64 groups (the last holds i = 252..254), then RUTOK's from group 64 (DETOK3: i = X-1 + 256)
assert len(_ln1)==64
_st1=_st1+_sru; _ln1=_ln1+_lnr
# group lengths are bytes mod 256; the TKN1 groups of 256 bytes or more get their 256 back by a test on the
# group number
_big=[g for g,n in enumerate(_ln1) if n>=256]
_bigt=''.join(f'CP {g+1}\nJR C,czdk_b{k}\nINC D\n' for k,g in enumerate(_big))+''.join(f'czdk_b{k}:\n' for k in range(len(_big)))
_ln1=[n&255 for n in _ln1]
# self-check: decode every token back with the decoder's algorithm
def _d1(buf,bp):
    out=[]
    def gb():
        nonlocal bp
        v=(buf[bp>>3]>>(7-(bp&7)))&1; bp+=1; return v
    while True:
        v=0; k=0
        while True:
            v=2*v+gb(); n=_tab[2*k]
            if v<n: s=_syms[(v+_tab[2*k+1]-n)&255]; break
            v-=n; k+=1
        if s==_ESC:
            s=0
            for _q in range(8): s=2*s+gb()
        out.append(s)
        if s==_XEND: return bytes(out),bp
for _toks,_g0 in ((_T1,0),(_RU,64)):
    for _i,_t in enumerate(_toks):
        _bitpos=sum(_ln1[:_g0+_i//4]+[256*(g<_g0+_i//4) for g in _big])*8
        for _j in range(_i%4+1): _o,_bitpos=_d1(_st1,_bitpos)
        assert _o==_t,(_i,_o,_t)
for _i,_t in enumerate(_Q):
    _bp=sum(_qln[:_i//_QG])*8
    for _j in range(_i%_QG+1): _o,_bp=_d1(_qst,_bp)
    assert _o==_t,(_i,_o,_t)
ZHMIN=next(k for k in range(len(_tab)//2) if _tab[2*k])   # code lengths 1..ZHMIN have no symbol
def _db(b):
    return ''.join('DB '+','.join(str(x) for x in b[k:k+32])+'\n' for k in range(0,len(b),32))
_zhdata=('zhx:\n'+_db(bytes(_ln1[:-1])))
# gV: the stream lives in bank 1's dashboard rows (link.py SCRH1): zhst is its linear offset there, zh1t makes the
# group's address from it, zh1r reads it
SCRH1.append(('zhst',bytes(_st1)))
SCR31.append(('zhcnt',bytes(_tab[2*ZHMIN:])))     # (in row 31 of block 7: link.py SCR31)
SCR31.append(('zhs',bytes(_syms)))                # (the symbols there too: any segment reads them, as zhcnt)
print('gD2 text: escape at',_th,'symbols',len(_syms),'maxlen',_maxl,'streams',len(_st1),len(_sru),len(_qst),'index',len(_ln1)-1,len(_qln)-1,'table',len(_tab)+len(_syms))

# the tables are gone (their only reader was DETOK's scan)
refs['B7c'].discard(0x99B7); refs['HZ'].discard(0xD7B5)
O('B7c',0x99B7,0xA4FF)
O('HZ',0xD7B5,0xDA39)
# DETOK entries (MT27, MT28, DETOK3, DETOK), the group sum and the skip; 8138-8148 (DTL1) is inside it now
OV.pop(('B7c',0x8138),None)
O('B7c',0x8106,0x8148,'''LD A,217
JR czdk0
LB7c_810A:
LD A,220
czdk0:
LD HL,0x0C43
ADD A,(HL)
JR LB7c_8124
LB7c_8112:
LD H,64
JR czdk1
LB7c_8124:
LD H,0
czdk1:
PUSH AF
PUSH DE
LD DE,(0x3A)
PUSH DE
LD DE,zhst
LD C,A
EX AF,AF'
LD A,C
DEC A
LD C,A
RRCA
RRCA
AND 0x3F
ADD A,H
LD B,A
LD HL,zhx
'''+_bigt+'''INC B
CALL zxsk_s
JR czdk_a
zxsk_l:
LD A,E
ADD A,(HL)
LD E,A
JR NC,zxsk_n
INC D
zxsk_n:
INC HL
zxsk_s:
DJNZ zxsk_l
CALL zh1t
LD D,B
LD E,0x80
LD A,C
AND 3
LD C,A
RET Z
zxsk_k:
CALL zhsym
JR NZ,zxsk_k
DEC C
JR NZ,zxsk_k
RET
zhsym:
LD HL,zhcnt
XOR A
'''+''.join('SLA E\nCALL Z,zh1r\nADC A,A\n' for _k in range(ZHMIN))+'''zh_b:
SLA E
CALL Z,zh1r
ADC A,A
SUB (HL)
INC HL
JR C,zh_f
INC HL
JR zh_b
zh_f:
ADD A,(HL)
LD HL,zhs
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
LD A,(HL)
CP '''+str(_ESC)+'''
JR Z,zh_e
CP '''+str(_XEND)+'''
RET
zh_e:
LD A,1
zh_e1:
SLA E
CALL Z,zh1r
RLA
JR NC,zh_e1
CP '''+str(_XEND)+'''
RET
''')
# DTL2: the next character from the decoder
_e,_t=OV[('B7c',0x8148)]
_old='''EX AF,AF'
INC E
JR NZ,czdk2
LD HL,0x3B
INC (HL)
czdk2:
LD HL,(0x3A)
ADD HL,DE
LD A,(HL)
XOR 0x57
JR Z,czdk3
'''
assert _t.startswith(_old)
# (the tables after the override's last table, VOWEL's, out of the JRs' way)
OV[('B7c',0x8148)]=(_e,'''EX AF,AF'
czdk_a:
CALL zhsym
JR Z,czdk3
'''+_t[len(_old):].rstrip()+'\n'+_zhdata)
