# Standard (recursive) text tokens Huffman-coded (gD2): QQ18 (HZ &D371-&D730, 960 bytes, tokens 0..148 EOR RE)
# and its index QQ18IX go; ex (B4 &97DA-&9847: TT51w, TT49w, TT47, ex, the scan, TT50, TT48) is hand-written
# around 72_gD2text's decoder (zhsym, by plain CALL: one code, symbol table and count table for TKN1, RUTOK and
# QQ18, built there).  Groups of _QG tokens byte aligned, zqx = the groups' lengths; zhsym: Z when the symbol is
# the terminator (_XEND).
# ex's exits as the 6502's: TT50 prints the token's first character whatever it is (no QQ18 token is empty),
# then up to the terminator (see _Q), each through TT27 with V(1 0) and Y (here the decoder's pointer and bit buffer)
# stacked around it, and with the flags the 6502 has there: ex's entry ones for the first character (PHP/PLP),
# then the last TT27's (TT27's digit printers read the carry), kept in AF' while the decoder runs.
# Out: A = 0 with Z set, N and V clear, the carry and X as the last TT27 left them, B = D = 0;
# Y and V(1 0) are the decoder's (the 6502's are a place in QQ18: nothing reads them after ex, V is dead at
# every gate and session snapshot, as the CPC's V already differed from the BBC's: HZ is at &8000).
# TT47 (SBC #160) has no caller left (TT27 jumps to 97EA itself): dropped.
# (the tokens and their code: 72_gD2text's _Q, _qst, _qln, built with TKN1's)
print('gD2 QQ18: stream',len(_qst),'index',len(_qln)-1)
assert _QG==4      # (zxsk skips C AND 3 tokens, as DETOK's groups of 4)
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
O('B4',0x97DA,0x9848,'''LB4_97EA:
LD C,A
EX AF,AF'
LD A,C
'''+'RRCA\n'*_QGB+'AND '+str(255>>_QGB)+'''
LD B,A
INC B
LD HL,zqx
LD DE,zqst
CALL zxsk_s
czqx_p:
CALL zhsym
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
CALL zhsym
JR NZ,czqx_u
EX AF,AF'
LD A,1
DEC A
LB4_9833:
RET
''')
# gV: the stream lives in bank 1's dashboard rows (link.py SCRH1), after DETOK's: zqst is its linear offset there
SCRH1.append(('zqst',bytes(_qst)))
# and the group lengths and the code-length counts in row 31 of block 7 (link.py SCR31), with DETOK's counts
SCR31.append(('zqx',bytes(_qln[:-1])))
