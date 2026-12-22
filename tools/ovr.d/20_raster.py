# Native Z80 rasteriser: spans, polygon rows, lines, pixels (see HACKING.md).
# Exec'd by link.py after ovr.py.  All of this must stay in one segment: plain CALL/JP only.
# R_NDX0..3 moved from &18B8.. (BBC) to page-aligned &1800, &1900, &1A00 (and &1AC0) in the free r_nfree + NDX area:
# only native code (raster, planet) reads or writes them.
_NDXT=[0x1800,0x1900,0x1A00,0x1AC0]
# (Grind6 rows) R_NDISCR moved from &1135 (BBC; R_PTA, the polygon's edge table A, stays there) to a page-aligned
# table in bank 7's free space (B7 &BF00, a 256-byte gap chunk the link puts in fixed RAM, page-aligned): every
# disc reader/writer indexes it with L = row (native code; the compiled readers in B5 through OPFIX)
refs['B7'].add(0xBF00)
_NDR='LB7_BF00'      # (spelt out in 22_raster3's fill and 61_frame2's f_disc2, plain strings)
for _a in (0xAAD3,0xBB37,0xBB59,0xBB74,0xBB97,0xBB9F,0xBBA4,0xBC0A): OPFIX[('B5',_a)]=_NDR
def _A(n,mp):
    return [a for m,a,_ in P.labels[n] if m==mp][0]
for _a in (0x9E00,0x9F00): refs['B5'].add(_a)
_LM='HIGH(LB5_9E00)'; _RM='HIGH(LB5_9F00)'
_DL0=0x11F5; _DL1=0x14F5      # R_DIRTYL0/1; R_DIRTYR = +&C0
_DM=96                        # IX = R_DIRTYL + row + _DM: (IX-96) = L, (IX+96) = R
assert (_DL0+_DM)&255==(_DL1+_DM)&255   # (one LD H for the second buffer)
def _dum(*ls): return ''.join(f'{l}:\n' for l in ls)+'DW 0\n'

# ---- the span core: pixels C..E of row L (D = colour), keeps nothing; exits B = D = 0
# zspan: row from RZ_Y, colour A
_RUN='LD (HL),D\nINC L\n'*62
_SPAN=f'''
zspan_1:
LD A,(BC)
DEC B
LD C,E
LD E,A
LD A,(BC)
AND E
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
LD B,0
LD D,B
RET
zspan:
LD D,A
LD A,(23)
LD L,A
zspan_y:
LD A,C
RRCA
RRCA
AND 63
LD H,HIGH zrl
OR (HL)
INC H
LD H,(HL)
LD L,A
LD B,{_LM}
LD A,C
OR 3
SUB E
JR NC,zspan_1
AND 0xFC
RRCA
SUB 2
LD (zspan_j+1),A
LD A,(BC)
LD C,A
LD A,D
XOR (HL)
AND C
XOR (HL)
LD (HL),A
INC L
zspan_j:
JR $
{_RUN}
DEC B
LD C,E
LD A,(BC)
LD B,A
LD A,D
XOR (HL)
AND B
XOR (HL)
LD (HL),A
LD B,0
LD D,B
RET
'''
# zspan (r_spc) and zpb_s are cold-ish (0.3-0.4 calls/it, under 1 middle byte/it in the gate): their middle bytes by
# a DJNZ loop (4 NOPs/byte and 11 NOPs/call slower, 112 bytes smaller each) instead of the 62-pair jump-in run; rzs,
# the hot copy, keeps its run.  B = n + 1 (n = middle bytes, 0..62) patched into the LD B; the right mask page set after.
def _spanloop(t,j):
    a=f'AND 0xFC\nRRCA\nSUB 2\nLD ({j}+1),A\n'
    b=f'{j}:\nJR $\n{_RUN}\nDEC B\n'
    assert t.count(a)==1 and t.count(b)==1,j
    t=t.replace(a,f'AND 0xFC\nRRCA\nRRCA\nCPL\nAND 63\nINC A\nLD ({j}+1),A\n')
    return t.replace(b,f'{j}:\nLD B,1\nJR {j}t\n{j}l:\nLD (HL),D\nINC L\n{j}t:\nDJNZ {j}l\nLD B,{_RM}\n')
# r_spc: X = xl, R_XR, RZ_COL, RZ_Y
O('B5',0x9762,0x9813,f'''LD A,(0xE7)
LD E,A
LD A,(22)
JP zspan
{_spanloop(_SPAN,'zspan_j')}''')
# r_sbpoly: phase B reads R_PRBUF itself
O('B5',0x9813,0x9840)        # (no caller left)

# ---- R_POLY phase B
O('A',0x8466,0x8496,f'''INC C
DEC C
LD HL,0x1135
LD DE,0x0F00
JR Z,zpb_or
EX DE,HL
zpb_or:
LD (OA_8122),HL
LD (OA_8125),DE''')
# (raster) one row loop, the colour by row AND 3 from zpbt (was four copies, one per phase: ~110 bytes for ~18
# NOPs/iter, 2 rows/iter)
_PB='''zpbx:
LD B,0
LD D,B
RET
zpb0:
EXX
LD A,(DE)
INC E
EXX
LD E,A
EXX
LD A,(BC)
INC C
EXX
LD C,A
CP E
JR NC,zpbs
CP (IX-96)
JR NC,zpba
LD (IX-96),A
zpba:
DEC E
LD A,E
CP (IX+96)
JR C,zpbb
LD (IX+96),A
zpbb:
LD A,IYH
AND 3
OR LOW(zpbt)
LD L,A
LD H,HIGH(zpbt)
LD D,(HL)
LD A,IYH
LD L,A
CALL zpb_s
zpbs:
INC IX
INC IYH
DEC IYL
JR NZ,zpb0
JR zpbx
ALIGN 4
zpbt:
DB 0,0,0,0
'''
O('A',0x851A,0x8562,f'''LD A,(0xFCB)
LD E,A
LD HL,(OA_8122)
ADD HL,DE
PUSH HL
LD HL,(OA_8125)
ADD HL,DE
PUSH HL
LD A,(LB5_99C9)
OR A
LD HL,{_DL0+_DM}
JR Z,zpb_d
LD H,HIGH({_DL1+_DM})
zpb_d:
ADD HL,DE
PUSH HL
POP IX
LD A,(0xFCD)
SUB E
LD IYL,A
LD IYH,E
POP DE
POP BC
@J  zpb_in
OA_8122:
DW 0
OA_8125:
DW 0''')
refs['B5'].add(0x99C9)
# phase B's own copy of the span core (21's rzs, which is the disc window's): a CALL rzs bound the whole ANDY
# window code (about 3.3K) into the disc unit (kzpart: one segment); with its own copy it is a unit of its own
_ZPBS=_SPAN.replace('LD B,0\nLD D,B\nRET','RET')
_ZPBS=_ZPBS[_ZPBS.index('zspan_1:'):]
_ZPBS=_ZPBS.replace('zspan:\nLD D,A\nLD A,(23)\nLD L,A\n','')
for _a,_b in (('zspan_1','zpb_s1'),('zspan_y','zpb_s'),('zspan_j','zpb_sj')): _ZPBS=_ZPBS.replace(_a,_b)
assert 'zspan' not in _ZPBS
_ZPBS=_spanloop(_ZPBS,'zpb_sj')
# (parity) the span writer in line in the row loop (it has no other caller: was CALL zpb_s / RET, 8 NOPs a row):
# the row falls into it and it falls into the loop's tail; the one-byte case (zpb_s1) sits after the loop and jumps
# back.  The empty row's skip goes by zpbsk (the tail is out of a JR's reach now).
def _zpb_inl():
    k=_ZPBS.index('zpb_s:\n')
    s1,mn=_ZPBS[:k],_ZPBS[k:]
    assert s1.rstrip().endswith('RET') and mn.rstrip().endswith('RET') and s1.count('RET')==1 and mn.count('RET')==1
    s1=s1.rstrip()[:-3]+'JR zpbs\n'
    mn=mn.rstrip()[:-3]
    t=_PB
    for a,b in (('CALL zpb_s\nzpbs:\n',mn+'zpbs:\n'),('JR NZ,zpb0\nJR zpbx\n','JP NZ,zpb0\nLD B,0\nLD D,B\nRET\n'+s1),
                ('JR NC,zpbs\n','JR NC,zpbsk\n'),('zpbx:\nLD B,0\nLD D,B\nRET\n','zpbsk:\nJP zpbs\n')):
        assert t.count(a)==1,a
        t=t.replace(a,b)
    return t
# (wr9) phase B (the row loop, its colour table and the span writer) is entered from phase A's set-up (LA_851A) by
# @J zpb_in with the edge pointers in BC / DE (zpb_in moves them to BC' / DE' and copies the four colours into
# zpbt itself), and the edge tables' base words OA_8122 / OA_8125 live with phase A: no plain reference joins phase
# A (edges, clipping: ~2K, no screen access) to the back-buffer writer, so only phase B need sit beside the screen
O('A',0x8000,0x81C8,'''; zrl via zspan
zpb_in:
PUSH BC
PUSH DE
EXX
POP DE
POP BC
EXX
LD A,(6)
LD (zpbt),A
LD A,(7)
LD (zpbt+1),A
LD A,(0xFC9)
LD (zpbt+2),A
LD A,(0xFCA)
LD (zpbt+3),A
JR zpb0
'''+_zpb_inl())

# ---- lines
O('A',_A('rl_lpat','A'),_A('rl_line','A'),'LD A,C\nLD (LB5_B0E1),A\nRET')
refs['B5'].add(0xB0E1)
# (raster) the four line loops as two: x major up/down (zlx) and y major left/right (zly), the direction's bytes
# patched per line (0.03 lines/iter): zly's INC/DEC IYL, RRC/RLC D, INC/DEC L; zlx's INC/DEC IX, the row step +-8,
# the wrap test (CP 0: down's AND 0x38 has set Z already; CP 0x38 up) and the 64-byte wrap as L + (+-64), then
# H + carry + (&C0 down: -&40; &3F up: +&40 - 1)
_LX='''zlx:
LD A,(0x21)
ADD A,B
LD (zlx_p+1),A
zlx_row:
zlx_p:
LD A,0
SUB B
CP (IX-96)
JR NC,zlx_lp
LD (IX-96),A
zlx_lp:
LD A,C
XOR (HL)
AND D
XOR (HL)
LD (HL),A
DJNZ zlx_nx
LD A,(zlx_p+1)
DEC A
SUB B
CP (IX+96)
JR C,zl_end
LD (IX+96),A
JR zl_end
zlx_nx:
LD A,E
zlx_a:
ADD A,0
LD E,A
JR C,zlx_y
RRC D
JR NC,zlx_lp
INC L
JR zlx_lp
zlx_y:
zlx_b:
SUB 0
LD E,A
LD A,(zlx_p+1)
DEC A
SUB B
CP (IX+96)
JR C,zlx_q
LD (IX+96),A
zlx_q:
LD A,C
zlx_x:
XOR 0
LD C,A
zlx_ix:
INC IX
LD A,H
zlx_s8:
ADD A,8
LD H,A
AND 0x38
zlx_cp:
CP 0
JR NZ,zlx_r
LD A,L
zlx_ls:
ADD A,64
LD L,A
LD A,H
zlx_hs:
ADC A,0xC0
LD H,A
zlx_r:
RRC D
JR NC,zlx_row
INC L
JR zlx_row
'''
_LY='''zly:
LD A,(0x21)
LD IYL,A
zly_lp:
LD A,C
XOR (HL)
AND D
XOR (HL)
LD (HL),A
LD A,IYL
CP (IX-96)
JR NC,zly1
LD (IX-96),A
zly1:
CP (IX+96)
JR C,zly2
LD (IX+96),A
zly2:
DJNZ zly_nx
JR zl_end
zly_nx:
INC IX
LD A,H
ADD A,8
LD H,A
AND 0x38
JR NZ,zly_r
LD A,H
SUB 0x40
LD H,A
LD A,L
ADD A,64
LD L,A
JR NC,zly_r
INC H
zly_r:
LD A,C
zly_x:
XOR 0
LD C,A
LD A,E
zly_a:
ADD A,0
LD E,A
JR NC,zly_lp
zly_b:
SUB 0
LD E,A
zly_i:
INC IYL
zly_rr:
RRC D
JR NC,zly_lp
zly_l:
INC L
JR zly_lp
'''
_smc='LD (zlx_a+1),A\nLD (zly_a+1),A\n'
_smcb='LD (zlx_b+1),A\nLD (zly_b+1),A\n'
_smcx='LD (zlx_x+1),A\nLD (zly_x+1),A\n'
O('A',_A('rl_lgo','A'),0x8FE2,f'''LD A,(0x19)
LD E,A
LD A,(LB5_99C9)
OR A
LD HL,{_DL0+_DM}
JR Z,zl_d
LD H,HIGH({_DL1+_DM})
zl_d:
ADD HL,DE
PUSH HL
POP IX
LD A,(0x1F)
{_smc}LD A,(0x20)
{_smcb}LD A,(6)
LD HL,7
XOR (HL)
{_smcx}LD L,E
LD H,HIGH zrl
LD B,(HL)
INC H
LD H,(HL)
LD A,(0x21)
LD C,A
RRCA
RRCA
AND 63
OR B
LD L,A
LD B,{_LM}
LD A,(BC)
DEC B
LD D,A
LD A,(BC)
AND D
LD D,A
LD A,E
RRCA
LD A,(6)
JR NC,zl_c
LD A,(7)
zl_c:
LD C,A
LD A,(0x1C)
LD E,A
LD A,(0x1E)
LD B,A
LD A,(0x22)
CP 2
JR NC,zl_23
DEC A
LD A,0x0A
JR Z,zl_01a
LD A,0x02
zl_01a:
LD (zly_rr+1),A
LD A,0x2C
JR Z,zl_01b
INC A
zl_01b:
LD (zly_i+1),A
LD (zly_l),A
JR zly
zl_23:
SUB 3
LD E,A
AND 0x08
XOR 0x23
LD (zlx_ix+1),A
LD A,E
AND 0xF0
XOR 0x08
LD (zlx_s8+1),A
LD A,E
AND 0x38
LD (zlx_cp+1),A
LD A,E
AND 0x80
XOR 0x40
LD (zlx_ls+1),A
LD A,E
XOR 0xC0
LD (zlx_hs+1),A
LD A,(0x1C)
LD E,A
JR zlx
zl_end:
LD D,B
RET
{_LY}{_LX}''')

# ---- two-colour discs: r_dmb, r_dq, r_dpe, strips, r_dpst.  C = row, B = 0.  IX = sr ptr + 96: (IX-96) = R_DISCR[row],
# (IX+96) = R_DISCL[row].  IYL, IYH = r_wmin, r_wmax of the row (zput, zdq, r_dpst).
_ND=_NDXT[:3]; _BD=[0x9240,0x90C0,0x9180]
for _a in _BD+[0x9000,0xAAC4,0x9639,0x9600,0xB5C0,0xAAD2,0xADB6,0xADB7,0xABC7,0xABC8]: refs['B5'].add(_a)
_rc=lambda mp,a:None
def _reload(): return 'LD A,(23)\nLD C,A\n'
_DMB=f'''LD (zdm_e+1),A
LD A,C
LD (zdm_st+1),A
DB 0x21
OB5d_8253:
DW 0x13D5
ADD HL,BC
PUSH HL
POP IX
zdm_lp:
LD H,0x0F
LD L,C
LD A,(HL)
CP (IX+96)
JR NZ,zdm_ch
LD H,HIGH({_NDR})
LD L,C
LD A,(HL)
CP (IX-96)
JR NZ,zdm_ch
LD H,0x0E
LD L,C
LD A,(HL)
OB5d_825B:
LD H,HIGH(LB5_9000)
CP (HL)
JR NZ,zdm_ch
ADD A,A
JR NZ,zdm_nz
zdm_sm:
DB 0x21
OB5d_8263:
DW 0x11F5
ADD HL,BC
LD A,(HL)
INC A
JP NZ,LB5_AAD2
zdm_nx:
INC C
INC IX
zdm_e:
LD A,0
CP C
JP NZ,zdm_lp
DEC C
LD A,(LB5_99D7)
CP C
JR Z,zdm_w
JR NC,zdm_w1
zdm_w:
LD A,C
LD (LB5_99D7),A
zdm_w1:
zdm_st:
LD A,0
LD C,A
LD HL,LB5_99D6
CP (HL)
RET NC
LD (HL),A
RET
zdm_ch:
DB 0x21
OB5d_8287:
DW 0x11F5
ADD HL,BC
LD A,(HL)
INC A
JR NZ,LB5d_82C2
CALL zdpe
{_reload()}JP zdm_nx
zdm_nz:
LD E,A
LD H,{_ND[0]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_8298:
DW LB5_9240
ADD HL,BC
CP (HL)
JR NZ,zdm_chb
LD A,E
CP 4
JR C,zdm_sm
LD H,{_ND[1]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_82A4:
DW LB5_90C0
ADD HL,BC
CP (HL)
JR NZ,zdm_chb
LD A,E
CP 6
JR C,zdm_sm
LD H,{_ND[2]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_82B0:
DW LB5_9180
ADD HL,BC
CP (HL)
JP Z,zdm_sm
zdm_chb:
DB 0x21
OB5d_82B5:
DW 0x11F5
ADD HL,BC
LD A,(HL)
INC A
JR NZ,LB5d_82C2
CALL zdq
{_reload()}LD D,0
JP zdm_nx
LB5d_82C2:
LD E,C
LD H,0x0F
LD L,C
LD A,(HL)
AND (IX+96)
INC A
JR NZ,zdm_gg
LB5d_82CD:
LD E,C
XOR A
LD (LB5_AAC4),A
CALL LB5_B5C0
{_reload()}JP zdm_nx
zdm_gg:
CALL LB5d_8A02
{_reload()}JP zdm_nx
'''
# zcols: bit 7 of A: colour B at the left end; row C -> zc0, zc1 (keeps C)
_COLS='''zcols:
LD E,A
BIT 0,C
JR NZ,zcols1
LD A,(14)
LD D,A
LD A,(0x17F6)
JR zcols2
zcols1:
LD A,(15)
LD D,A
LD A,(0x17F7)
zcols2:
BIT 7,E
JR NZ,zcols3
LD (zc1),A
LD A,D
LD (zc0),A
LD D,0
RET
zcols3:
LD (zc0),A
LD A,D
LD (zc1),A
LD D,0
RET
zc0:
DB 0
zc1:
DB 0
zput:
LD D,A
LD A,C
CP IYL
JR NC,zput1
LD IYL,C
zput1:
LD IYH,E
LD A,(23)
LD L,A
JP zspan_y
'''
def _dqb(i,last):
    # boundary i of r_dq; old in (HL)
    nd=_ND[i]; nx=f'zdq_n{i}'
    rs={0:0x8321,1:0x836A,2:0x83BD}[i]
    t=f'''LD HL,{nd}
ADD HL,BC
LD A,(HL)
DB 0x21
OB5d_{rs:04X}:
DW LB5_{_BD[i]:04X}
ADD HL,BC
CP (HL)
JP Z,{nx}
LD E,(HL)
LD (HL),A
JR C,zdq_l{i}
'''
    # right: A = new > old = E
    if i==0:
        t+=f'''DEC A
LD C,E
LD E,A
LD A,(zc0)
CALL zput
{_reload()}JP {nx}
'''
    else:
        t+=f'''DEC A
LD D,A
LD H,{_ND[i-1]>>8}
LD L,C
LD A,E
CP (HL)
JR NC,zdq_k{i}
LD A,(HL)
zdq_k{i}:
LD E,D
LD D,0
INC E
CP E
JP NC,{nx}
DEC E
LD C,A
LD A,({'zc1' if i==1 else 'zc0'})
CALL zput
{_reload()}JP {nx}
'''
    t+=f'zdq_l{i}:\n'
    # left: A = new < old = E
    if i<2:
        t+=f'''LD D,A
LD A,(zdq_cn)
CP {4+2*i}
LD A,E
JR C,zdq_m{i}
LD H,{_ND[i+1]>>8}
LD L,C
CP (HL)
JR C,zdq_m{i}
LD A,(HL)
zdq_m{i}:
CP D
LD C,D
LD D,0
JP Z,zdq_x{i}
DEC A
LD E,A
LD A,({'zc1' if i==0 else 'zc0'})
CALL zput
zdq_x{i}:
{_reload()}{nx}:
'''
    else:
        t+=f'''LD C,A
DEC E
LD A,(zc1)
CALL zput
{_reload()}{nx}:
'''
    return t
_DQ=f'''zdq:
LD A,C
LD (23),A
LD A,E
LD (zdq_cn),A
LD IY,0x00FF
LD H,0x0E
LD L,C
LD A,(HL)
CALL zcols
{_dqb(0,False)}LD A,(zdq_cn)
CP 4
JP C,zdq_f
{_dqb(1,False)}LD A,(zdq_cn)
CP 6
JP C,zdq_f
{_dqb(2,True)}zdq_f:
LD A,IYH
OR A
RET Z
LD L,C
LD H,0x1D
LD (HL),A
LD H,0x10
LD A,IYL
LD (HL),A
RET
zdq_cn:
DB 0
'''
O('B5d',0x8242,0x8411,'; zrl via zspan\n'+_DMB+_DQ)
O('B5d',0x8411,0x84EC,'; zrl via zspan\n'+_COLS+'''LB5d_8491:
LD (22),A
LB5d_8493:
LD A,(22)
JP zspan
''')
def _edge(i,cr,cl):
    # cr: colour moving right, cl: moving left; 'N' none = black
    Oi=f'zeo+{i}'; Ni=f'zen+{i}'; nx=f'zst_e{i+1}'
    c=lambda x:'XOR A' if x is None else f'LD A,({x})'
    t=f'''zst_e{i}:
LD A,({Ni})
LD HL,{Oi}
CP (HL)
JR Z,{nx}
JR C,zst_l{i}
'''
    if i==0:
        t+=f'''DEC A
LD E,A
LD C,(HL)
{c(cr)}
CALL zput
JR {nx}
'''
    else:
        t+=f'''LD E,A
DEC E
LD A,(HL)
LD HL,zen+{i-1}
CP (HL)
JR NC,zst_k{i}
LD A,(HL)
zst_k{i}:
LD C,A
LD A,E
CP C
JR C,{nx}
{c(cr)}
CALL zput
JR {nx}
'''
    t+=f'zst_l{i}:\n'
    if i==4:
        t+=f'''LD C,A
LD A,(HL)
DEC A
LD E,A
XOR A
CALL zput
'''
    else:
        t+=f'''LD A,(HL)
LD HL,zen+{i+1}
CP (HL)
JR C,zst_m{i}
LD A,(HL)
zst_m{i}:
LD HL,{Ni}
CP (HL)
JR Z,{nx}
DEC A
LD E,A
LD C,(HL)
{c(cl)}
CALL zput
'''
    return t
_DPE=f'''zdpe:
LD A,C
LD (23),A
LD H,0x0E
LD L,C
LD A,(HL)
OB5d_850C:
LD H,HIGH(LB5_9000)
CP (HL)
JP NZ,zdpe_df
ADD A,A
JP NZ,zdpe_sc
JP C,LB5d_84EC
JP LB5d_88B4
zdpe_sc:
SRL A
LD (zok),A
LD (znk),A
CALL zld
LD H,0x0E
LD L,C
LD A,(HL)
JP zdpe_cs
zdpe_df:
OB5d_8529:
LD H,HIGH(LB5_9000)
LD A,(HL)
CP 0x40
JP Z,zdpe_rp
LD H,0x0F
LD A,(HL)
CP 0xFF
JP Z,zdpe_ne
LD H,0x0E
LD A,(HL)
AND 7
CP 4
JP NC,zdpe_rp
LD (znk),A
OB5d_8543:
LD H,HIGH(LB5_9000)
LD A,(HL)
AND 3
LD (zok),A
LD A,(IX+96)
CP 0xFF
JP Z,zdpe_oe
CALL zld
LD H,0x0E
LD L,C
LD E,(HL)
OB5d_8558:
LD H,HIGH(LB5_9000)
LD A,E
XOR (HL)
ADD A,A
LD A,E
JP NC,zdpe_cs
LD D,A
LD A,(zok)
LD HL,znk
CP (HL)
JR C,zdpe_il
LD A,(HL)
CP 3
JR NZ,zdpe_in
LD D,0
zdpe_rp:
LD A,(23)
LD E,A
JP LB5d_8A02
zdpe_in:
INC (HL)
LD A,(zen+2)
LD (zen+3),A
LD A,(zen+1)
LD (zen+2),A
LD A,(zen)
LD (zen+1),A
LD A,D
XOR 0x80
JP zdpe_cs
zdpe_il:
LD HL,zok
INC (HL)
LD A,(zeo+2)
LD (zeo+3),A
LD A,(zeo+1)
LD (zeo+2),A
LD A,(zeo)
LD (zeo+1),A
LD A,D
zdpe_cs:
CALL zcols
LD A,(zeo+4)
LD E,A
LD A,(zok)
CP 3
JR Z,zdpe_o3
LD HL,zeo+3
LD (HL),E
CP 2
JR Z,zdpe_o3
DEC HL
LD (HL),E
CP 1
JR Z,zdpe_o3
DEC HL
LD (HL),E
zdpe_o3:
LD A,(zen+4)
LD E,A
LD A,(znk)
CP 3
JR Z,zdpe_q3
LD HL,zen+3
LD (HL),E
CP 2
JR Z,zdpe_q3
DEC HL
LD (HL),E
CP 1
JR Z,zdpe_q3
DEC HL
LD (HL),E
zdpe_q3:
{_edge(0,None,'zc0')}{_edge(1,'zc0','zc1')}{_edge(2,'zc1','zc0')}{_edge(3,'zc0','zc1')}{_edge(4,'zc1',None)}zst_e5:
zdpst:
LD A,(23)
LD C,A
LD H,0x0F
LD L,C
LD A,(HL)
LD (IX+96),A
LD H,HIGH({_NDR})
LD L,C
LD A,(HL)
LD (IX-96),A
LD H,0x0E
LD L,C
LD A,(HL)
OB5d_8759:
LD H,HIGH(LB5_9000)
CP (HL)
JR NZ,zdpst5
AND 3
JR Z,zdpst6
LD D,A
LD H,{_ND[0]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_8761:
DW LB5_9240
ADD HL,BC
LD (HL),A
DEC D
JR Z,zdpst6
LD H,{_ND[1]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_8767:
DW LB5_90C0
ADD HL,BC
LD (HL),A
DEC D
JR Z,zdpst6
LD H,{_ND[2]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_876D:
DW LB5_9180
ADD HL,BC
LD (HL),A
JR zdpst6
zdpst5:
LD E,C
CALL LB5_9639
zdpst6:
LD D,0
LD A,IYH
OR A
RET Z
LD L,C
LD H,0x1D
LD (HL),A
LD H,0x10
LD A,IYL
LD (HL),A
RET
zdpe_ne:
CALL LB5d_88B4
LD A,(23)
LD E,A
JP LB5_9639
zdpe_oe:
LD E,C
CALL LB5_9600
CALL LB5_B4D2
LD H,0x0F
LD L,E
LD A,(HL)
LD (LB5_ABC8),A
LD H,HIGH({_NDR})
LD L,E
LD A,(HL)
LD (LB5_ABC9),A
LD A,255
LD (LB5_ABCC),A
XOR A
LD (LB5_ABCD),A
CALL LB5d_8784
LD A,(LB5_ABCC)
LD IYL,A
LD A,(LB5_ABCD)
LD IYH,A
JP zdpst
zld:
LD IY,0x00FF
LD A,(IX+96)
LD (zeo),A
LD A,(zok)
OR A
JR Z,zld_a
LD D,A
DB 0x21
OB5d_8597:
DW LB5_9240
ADD HL,BC
LD A,(HL)
LD (zeo+1),A
DEC D
JR Z,zld_a
DB 0x21
OB5d_859C:
DW LB5_90C0
ADD HL,BC
LD A,(HL)
LD (zeo+2),A
DEC D
JR Z,zld_a
DB 0x21
OB5d_85A1:
DW LB5_9180
ADD HL,BC
LD A,(HL)
LD (zeo+3),A
zld_a:
LD A,(IX-96)
INC A
LD (zeo+4),A
LD H,0x0F
LD L,C
LD A,(HL)
LD (zen),A
LD A,(znk)
OR A
JR Z,zld_b
LD D,A
LD H,{_ND[0]>>8}
LD L,C
LD A,(HL)
LD (zen+1),A
DEC D
JR Z,zld_b
LD H,{_ND[1]>>8}
LD L,C
LD A,(HL)
LD (zen+2),A
DEC D
JR Z,zld_b
LD H,{_ND[2]>>8}
LD L,C
LD A,(HL)
LD (zen+3),A
zld_b:
LD D,0
LD H,HIGH({_NDR})
LD L,C
LD A,(HL)
INC A
LD (zen+4),A
RET
zok:
DB 0
znk:
DB 0
zeo:
DS 5
zen:
DS 5
'''
O('B5d',0x8507,0x8784,'; zrl via zspan\n'+_DPE)

# ---- stars: records (CPC address lo, hi, inverse mask, inverse mask of the next byte or &FF), per buffer
_SS=0x0FD0; _SX=0xFE5; _SY=0x1100; _SN=0x1BB8; _SCOL=0x1BB9
for _a in (0x99C9,0x99D2): refs['B5'].add(_a)
# (raster R6) R_SK[buffer] is not zeroed after the read: its only reader is this erase, and R_STARPLOT writes it
# (stw_kp / rzsp_x, every path) in the same frame, for the same buffer, before the next erase reads it (F_FRAME calls
# the erase at 860F and the plot at 863E or through f_slot's T_STARPLOT, unconditionally)
_STAR=f'''LD A,(LB5_99C9)
LD E,A
LD HL,LB5_99D2
ADD HL,DE
LD B,(HL)
LD HL,zsrec0
OR A
JR Z,zse_0
LD HL,zsrec1
zse_0:
; the records POP-read (SP = the list, interrupts off: SPOK zsrec0; at most 2 records a star, ~45 * 5 NOPs)
LD E,C
XOR A
DI
LD (zse_sp+1),SP
LD SP,HL
SRL B
JR NC,zse_e
POP DE
LD (DE),A
zse_e:
SRL B
JR NC,zse_f
POP DE
LD (DE),A
POP DE
LD (DE),A
zse_f:
INC B
DEC B
JR Z,zse_x
zse_l:
POP DE
LD (DE),A
POP DE
LD (DE),A
POP DE
LD (DE),A
POP DE
LD (DE),A
DJNZ zse_l
zse_x:
zse_sp:
LD SP,0
EI
RET
LB5_B866:
LD A,(10)
LD (zsp_cl+1),A
LD (zsw_cl+1),A
LD A,(11)
LD (zsp_cr+1),A
LD A,(12)
LD (zsp_ct+1),A
LD A,(13)
LD (zsp_c3+1),A
INC A
LD (zsp_cb+1),A
XOR A
LD (zsp_k),A
LD A,(LB5_99C9)
OR A
LD HL,zsrec0
JR Z,zsp_0
LD HL,zsrec1
zsp_0:
LD (zsp_r),HL
LD C,0
LD A,({_SN})
OR A
JP Z,zsp_x
LD (zsp_n+1),A
zsp_l:
LD HL,{_SS}
ADD HL,BC
LD A,(HL)
OR A
JP Z,zsp_nx
LD D,A
LD HL,{_SX}
ADD HL,BC
LD E,(HL)
LD H,0x11
LD L,C
LD L,(HL)
LD A,E
zsp_cl:
CP 0
JP C,zsp_sl
zsp_cr:
CP 0
JP NC,zsp_sl
LD A,L
zsp_ct:
CP 0
JP C,zsp_sl
zsp_cb:
CP 0
JP NC,zsp_sl
LD A,D
CP 2
JR Z,zsp_2
JR C,zsp_1
LD A,L
zsp_c3:
CP 0
JP NC,zsp_sl
zsp_2:
LD A,C
LD (zsp_i+1),A
LD C,E
LD B,{_LM}
LD A,(BC)
LD H,A
INC C
LD B,{_RM}
LD A,(BC)
AND H
LD B,0
JP NZ,zsp_m
LD A,(zsp_i+1)
LD C,A
JP zsp_sl
zsp_1:
LD A,C
LD (zsp_i+1),A
LD C,E
LD B,{_LM}
LD A,(BC)
LD H,A
DEC B
LD A,(BC)
AND H
LD B,0
zsp_m:
LD (zsp_mk+1),A
zsp_row:
LD H,HIGH zrl
LD B,(HL)
INC H
LD H,(HL)
LD A,E
RRCA
RRCA
AND 63
OR B
LD B,L
LD L,A
LD A,(HL)
OR A
JR NZ,zsp_nb
LD A,({_SCOL})
zsp_mk:
LD C,0
AND C
LD (HL),A
PUSH DE
EX DE,HL
LD HL,zsp_k
INC (HL)
LD HL,(zsp_r)
LD (HL),E
INC HL
LD (HL),D
INC HL
LD A,C
CPL
LD (HL),A
INC HL
LD (HL),0xFF
INC HL
LD (zsp_r),HL
POP DE
zsp_nb:
LD L,B
LD B,0
LD A,D
CP 3
JR NZ,zsp_ni
LD D,0
INC L
JP zsp_row
zsp_ni:
zsp_i:
LD C,0
zsp_nx:
INC C
LD A,C
zsp_n:
CP 0
JP C,zsp_l
zsp_x:
LD A,(LB5_99C9)
LD E,A
LD D,0
LD HL,LB5_99D2
ADD HL,DE
LD A,(zsp_k)
LD (HL),A
RET
zsp_sl:
LD A,C
LD (zsp_i+1),A
LD A,E
LD (zsw_x),A
LD A,L
LD (zsw_y),A
LD A,D
LD (zsw_z),A
CALL zstrow
LD A,(zsw_z)
CP 3
JR C,zsp_s9
LD HL,zsw_y
INC (HL)
JR Z,zsp_s9
CALL zstrow
zsp_s9:
LD B,0
LD D,0
JP zsp_ni
zstrow:
; (raster R6) the window is F_FRAME's constant 2, 253, 1, 191 here (raster R5's (W): the stars run only at F_FRAME's
; end): immediates, not the &0A-&0D loads (B and L, which held CT and y, are dead at every exit)
LD A,(zsw_y)
OR A
RET Z
CP 192
RET NC
LD A,(zsw_x)
LD C,A
LD D,0
LD A,(zsw_z)
CP 2
JR NC,zsw_two
LD A,C
zsw_cl:
CP 2
RET C
CP 254
RET NC
CALL zsw_px
JR zsw_set
zsw_two:
LD A,C
CP 2
JR C,zsw_clip
CP 253
JR NC,zsw_clip
AND 3
CP 3
JR Z,zsw_split
LD B,{_LM}
LD A,(BC)
LD E,A
INC C
LD B,{_RM}
LD A,(BC)
DEC C
AND E
JR zsw_set
zsw_split:
LD D,0x88
LD A,0x11
JR zsw_set
zsw_clip:
LD E,0
LD A,C
CP 2
JR C,zsw_c2
CP 254
JR NC,zsw_c2
CALL zsw_px
LD E,A
zsw_c2:
INC C
JR Z,zsw_c4
LD A,C
CP 2
JR C,zsw_c4
CP 254
JR NC,zsw_c4
CALL zsw_px
LD B,A
LD A,C
AND 3
LD A,B
JR Z,zsw_c5
OR E
LD E,A
JR zsw_c4
zsw_c5:
LD D,A
zsw_c4:
LD A,(zsw_x)
LD C,A
LD A,E
OR D
RET Z
LD A,E
zsw_set:
LD E,A
LD A,(zsp_k)
CP 95
RET NC
LD A,(zsw_y)
LD L,A
LD H,HIGH zrl
LD B,(HL)
INC H
LD H,(HL)
LD A,C
RRCA
RRCA
AND 63
OR B
LD L,A
LD B,0xFF
LD C,0xFF
LD A,E
OR A
JR Z,zsw_ba
LD A,(HL)
OR A
JR NZ,zsw_ba
LD A,({_SCOL})
AND E
LD (HL),A
LD A,E
CPL
LD B,A
zsw_ba:
LD A,D
OR A
JR Z,zsw_bb
INC L
LD A,(HL)
OR A
JR NZ,zsw_bf
LD A,({_SCOL})
AND D
LD (HL),A
LD A,D
CPL
LD C,A
zsw_bf:
DEC L
zsw_bb:
EX DE,HL
LD HL,(zsp_r)
INC B
JR Z,zsw_b1
LD (HL),E
INC L
LD (HL),D
INC HL
LD A,(zsp_k)
INC A
LD (zsp_k),A
zsw_b1:
INC C
JR Z,zsw_b2
INC E
LD (HL),E
INC L
LD (HL),D
INC HL
LD A,(zsp_k)
INC A
LD (zsp_k),A
zsw_b2:
LD (zsp_r),HL
RET
zsw_px:
LD B,{_LM}
LD A,(BC)
LD H,A
DEC B
LD A,(BC)
AND H
RET
zsp_r:
DW 0
zsp_k:
DB 0
zsw_x:
DB 0
zsw_y:
DB 0
zsw_z:
DB 0
zsrec0:
DS 192
zsrec1:
DS 192
'''
O('B5',0xB800,0xBABB,_STAR)
SPOK.append(('LX_0240',194)); SPOK.append(('LX_0300',194))   # T_STARERASE POP-reads the record lists (zsrec0/zsrec1: 21_raster2's XDATA LX_0240 / LX_0300)

# ---- r_dp2: one-colour disc row, X = row (returns X = RZ_Y)
_DP2='''LD A,C
LD (23),A
LB5d_88B4:
DB 0x21
OB5d_88C3:
DW 0x1435
ADD HL,BC
LD A,(HL)
LD (zd_ol),A
PUSH HL
DB 0x21
OB5d_88C8:
DW 0x1375
ADD HL,BC
LD E,(HL)
LD A,E
LD (zd_or),A
PUSH HL
LD H,0x0F
LD L,C
LD A,(HL)
LD HL,10
CP (HL)
JR NC,zd_a
LD A,(HL)
zd_a:
LD D,A
LD H,HIGH({_NDR})
LD L,C
LD A,(HL)
LD HL,11
CP (HL)
JR C,zd_b
LD A,(HL)
zd_b:
CP D
JP C,zd_emp
LD (zd_nr),A
POP HL
LD (HL),A
POP HL
LD (HL),D
LD A,D
LD (zd_nl),A
LD D,0
LD A,E
LD HL,zd_ol
CP (HL)
JP C,zd_onew0
LD HL,zd_nl
CP (HL)
JP C,zd_both
LD A,(HL)
LD HL,zd_ol
CP (HL)
JP Z,zd_req
JP NC,zd_lsh
LD E,(HL)
DEC E
LD A,(zd_nr)
LD D,A
LD A,E
CP D
LD D,0
JP NC,zd_both
LD A,(zd_nl)
LD B,A
AND 0xFC
LD (zd_wm),A
LD A,E
OR 3
LD H,0x1D
LD L,C
LD (HL),A
LD C,B
LD B,0
CALL zd_col
CALL zspan
zd_right:
LD A,(zd_nr)
LD HL,zd_or
CP (HL)
JP Z,zd_fin
JP NC,zd_rgr
INC A
LD C,A
zd_rshr2:
LD A,(zd_or)
LD E,A
XOR A
CALL zspan
LD A,(23)
LD C,A
LD A,(zd_or)
OR 3
zd_wr:
LD H,0x1D
LD L,C
LD (HL),A
zd_fin2:
LD H,0x10
LD L,C
LD A,(zd_wm)
LD (HL),A
LD HL,LB5_99D6
LD A,C
CP (HL)
JR NC,zd_c
LD (HL),A
zd_c:
LD (LB5_99D7),A
RET
zd_fin:
LD A,(23)
LD C,A
JP zd_fin2
zd_lsh:
DEC A
LD E,A
OR 3
LD H,0x1D
LD L,C
LD (HL),A
LD A,(zd_ol)
LD C,A
AND 0xFC
LD (zd_wm),A
XOR A
CALL zspan
JP zd_right
zd_rgr:
LD E,A
OR 3
LD H,0x1D
LD C,A
LD A,(23)
LD L,A
LD (HL),C
LD A,(zd_or)
INC A
LD C,A
CALL zd_col
CALL zspan
JP zd_fin
zd_req:
LD A,(zd_nr)
LD HL,zd_or
CP (HL)
RET Z
JR C,zd_rqs
LD A,(HL)
INC A
AND 0xFC
LD (zd_wm),A
LD A,(zd_nr)
JP zd_rgr
zd_rqs:
INC A
zd_rqs1:
LD C,A
AND 0xFC
LD (zd_wm),A
JP zd_rshr2
zd_emp:
POP HL
LD (HL),0
POP HL
LD (HL),255
LD D,0
LD A,255
LD (zd_nl),A
XOR A
LD (zd_nr),A
LD A,E
LD HL,zd_ol
CP (HL)
JR C,zd_onew0
LD A,(HL)
JP zd_rqs1
zd_onew0:
LD A,255
LD (zd_wm),A
XOR A
LD (zd_wx),A
JP zd_onew
zd_both:
LD A,255
LD (zd_wm),A
XOR A
LD (zd_wx),A
LD A,(zd_ol)
LD C,A
LD A,(zd_or)
LD E,A
XOR A
CALL zd_put
zd_onew:
LD A,(23)
LD C,A
LD A,(zd_nr)
LD HL,zd_nl
CP (HL)
RET C
LD E,A
LD C,(HL)
CALL zd_col
CALL zd_put
LD A,(23)
LD C,A
LD A,(zd_wx)
JP zd_wr
zd_put:
LD D,A
LD A,C
AND 0xFC
LD HL,zd_wm
CP (HL)
JR NC,zd_p1
LD (HL),A
zd_p1:
LD A,E
OR 3
LD HL,zd_wx
CP (HL)
JR C,zd_p2
LD (HL),A
zd_p2:
LD A,(23)
LD L,A
JP zspan_y
zd_col:
LD A,(23)
RRCA
LD A,(14)
RET NC
LD A,(15)
RET
zd_ol:
DB 0
zd_or:
DB 0
zd_nl:
DB 0
zd_nr:
DB 0
zd_wm:
DB 0
zd_wx:
DB 0
'''
O('B5d',0x88B2,0x8A02,'; zrl via zspan\n'+_DP2)

# ---- r7_rowrep's fast row: black row bytes, Y = E; run of black through a jump into straight code
_FROW=f'''LD E,C
DB 0x21
OB5d_8D58:
DW 0x12B5
ADD HL,DE
LD A,(HL)
OR A
JR Z,LB5d_8DA4
CP 252
JR NC,LB5d_8DAC
OR 3
LD C,A
LD H,0x1D
LD L,E
LD (HL),A
DB 0x21
OB5d_8D6C:
DW 0x11F5
ADD HL,DE
LD A,(HL)
AND 0xFC
JR Z,LB5d_8DAC
LD (HL),255
LD H,0x10
LD L,E
LD (HL),A
DB 0x21
OB5d_8D7C:
DW 0x12B5
ADD HL,DE
LD (HL),0
PUSH DE
LD L,E
LD E,C
LD C,A
CALL rzs
LD B,0
POP DE
LB5d_8DA4:
LD C,E
INC C
LD E,C
LD A,C
LD HL,0x1E
CP (HL)
DB 0xDA
OB5d_8DA7:
DW LB5d_8D58
RET
LB5d_8DAC:
CALL zrow1
JR LB5d_8DA4
'''
# upstream (513f3d0) frow loops on X (= C here; E kept equal), krow (compiled) joins at frow/fnx with X; row1 is
# no longer a subroutine (it leaves through r_xw to the caller's loop): native here as zrow1, a subroutine, and
# k_rows native too.  r_xw (&8000) is never taken by native code: r7_rowrep's and r_xwr's stores to it are dropped.
O('B5d',0x8D58,0x8DB0,'; zrl via zspan\n'+_FROW+_dum('OB5d_8D79'))
# row1 (fh, flg: r_ftail's long paths; row1; e0/e63/edge0/edge63/eg): row E (Y) of the disc layer's black
# repair: R_WR/R_WL from the dirty extents, the extents reset, columns L>>2..R>>2 cleared (columns 0 and 63 masked)
refs['B5'].add(0x9E00); refs['B5'].add(0x9F00)
O('B5d',0x8DE5,0x8EC2,f'''JP zbadcall
; (raster R8) one rzs call for the whole row: pixels L'..R' cleared, exact (L / R) in columns 0 and 63, whole bytes
; (L AND &FC / R OR 3) in the others -- what the edge masks (columns 0 and 63 by szm1t) and the middle run did
; separately; nothing when L' > R' (as before: empty masks, no middle columns)
zrow1:
PUSH BC
LD HL,(OB5d_8D58)
ADD HL,DE
LD A,(HL)
LD (HL),0
LD (zr1_r),A
OR 3
LD H,0x1D
LD L,E
LD (HL),A
LD HL,(OB5d_8D6C)
ADD HL,DE
LD A,(HL)
LD (HL),255
LD C,A
AND 0xFC
LD H,0x10
LD L,E
LD (HL),A
JR Z,zr1_a
CP 252
JR Z,zr1_a
LD C,A
zr1_a:
LD A,(zr1_r)
CP 252
JR NC,zr1_b
CP 4
JR C,zr1_b
OR 3
zr1_b:
CP C
JR C,zr1_x
PUSH DE
LD L,E
LD E,A
LD D,0
CALL rzs
POP DE
zr1_x:
POP BC
LD B,0
LD D,B
RET
zr1_r:
DB 0
'''+_dum('OB5d_8E05','OB5d_8E0F','OB5d_8E1C','OB5d_8E21'))
# k_rows: A..X rows whose KF has bit 7 repaired (row1), KF[row] &= k_mask for every marked row
O('B5d',0x8EC6,0x8EF7,'''LD (LB5d_8F2F),A
LD E,A
LD A,C
LD (LB5d_8F30),A
zkr_lp:
LD H,0x1C
LD L,E
LD A,(HL)
OR A
JR Z,zkr_nx
JP P,zkr_m1
CALL zrow1
LD H,0x1C
LD L,E
LD A,(HL)
zkr_m1:
LD HL,LB5d_8F31
AND (HL)
LD H,0x1C
LD L,E
LD (HL),A
zkr_nx:
LD A,E
LD HL,LB5d_8F30
CP (HL)
INC E
JR C,zkr_lp
LD C,E
RET''')
for _a in (0x8F2F,0x8F30,0x8F31): refs['B5d'].add(_a)
# r_xwr: puts r_xw back (only run exits use it: none natively)
O('B5d',0x8E51,0x8E5C,'RET')
# r_xwd / r_spl / r_fgl: the runs' exit and the long rows' returns (never reached natively)
O('B5d',0x8000,0x8019,'JP zbadcall\n'+_dum('OB5d_8000'))

# ---- r_pset: X = x, Y = y, keeps X, Y (the pixel's mask to RZ_T6); r_psetm: the mask in RZ_T6 (upstream f9ca9f0);
# r_pdr: A against r_dr[Y] (R_DOT's two-pixel byte)
O('B5',0xAFC0,0xB000,f'''LD B,{_LM}
LD A,(BC)
DEC B
LD L,A
LD A,(BC)
AND L
LD (0x26),A
LB5_AFC8:
LD L,E
LD H,HIGH zrl
LD B,(HL)
INC H
LD H,(HL)
LD A,C
RRCA
RRCA
AND 63
OR B
LD L,A
LD A,(0x26)
LD D,A
LD A,E
RRCA
LD A,(6)
JR NC,zps_a
LD A,(7)
zps_a:
XOR (HL)
AND D
XOR (HL)
LD (HL),A
LD D,0
LD A,(LB5_99C9)
LD H,A
ADD A,A
ADD A,H
ADD A,0x11
LD H,A
LD L,0xF5
ADD HL,DE
LD A,C
CP (HL)
JR NC,LB5_AFF6
LD (HL),A
LB5_AFF6:
LD B,A
LD A,(LB5_99C9)
LD H,A
ADD A,A
ADD A,H
ADD A,0x12
LD H,A
LD L,0xB5
ADD HL,DE
LD A,B
LD B,0
CP (HL)
RET C
LD (HL),A
RET
''')
# r_dl / r_dr (this buffer's dirty extents, R_DIRTYL0/R0 + &300 x buffer) from R_PRBUF, not R_SETBUF-patched
# operands: R_MARKDIRTY and r_dp1 are rare, and their slots were cross-segment stores (zfw) from R_SETBUF.
refs['B5'].add(0x99CA); refs['B5'].add(0x99CC)
O('B5',0xB2C0,0xB2E9,'''LD A,(LB5_99C9)
LD C,A
ADD A,A
ADD A,C
LD B,A
ADD A,0x11
LD H,A
LD L,0xF5
ADD HL,DE
LD A,(0xE6)
CP (HL)
JR NC,zmd_1
LD (HL),A
zmd_1:
LD A,0x12
ADD A,B
LD B,0
LD H,A
LD L,0xB5
ADD HL,DE
LD A,(0xE7)
CP (HL)
JR C,zmd_2
LD (HL),A
zmd_2:
LD HL,LB5_99CA
ADD HL,BC
LD A,E
CP (HL)
JR NC,zmd_3
LD (HL),A
zmd_3:
LD HL,LB5_99CC
ADD HL,BC
CP (HL)
RET C
LD (HL),A
RET
''')
O('B5',0xB5C5,0xB5DF,'''LD A,(LB5_99C9)
LD B,A
ADD A,A
ADD A,B
LD B,A
ADD A,0x11
LD H,A
LD L,0xF5
ADD HL,DE
LD A,(HL)
LD (HL),0xFF
LD (0xE6),A
LD H,0x10
LD L,E
LD (HL),A
LD A,0x12
ADD A,B
LD B,0
LD H,A
LD L,0xB5
ADD HL,DE
LD A,(HL)
LD (HL),B
LD (0xE7),A
LD H,0x1D
LD L,E
LD (HL),A
''')

# ---- R_SETBUF and r_dbm's patching: only the operands that still exist
_DEAD={('B5d',a) for a in (0x824B,0x82C7,0x832A,0x8338,0x83F1,0x8373,0x838E,0x83F7,0x83C6,0x83E1,0x83FD,0x854B,0x8591,0x85A6,0x874D,0x8753,0x88D8,0x88EA)}
_DEAD|={('B5',a) for a in (0xB813,0xB818,0xB821,0xB826,0xB83B,0xB8D7,0xB8DE,0xB8E8,0xB9DF,0xB9EA,0xB9EF,0xB9F4,0xAFF3,0xAFFB)}
def _patch(mp,a0,a1):
    t=[];cur=None
    for it in P.items:
        if it.map!=mp or not a0<=it.addr<a1 or it.kind!='I': continue
        if it.op=='LDA': cur=it.val
        elif it.op=='STA':
            a=it.val-2; m='B5d' if a<0x9000 else 'B5'
            if (m,a) in _DEAD or it.val==0x99C9: continue
            smc_targets[(m,a)]=at[m][a]
            if cur is not None:
                t.append(f'LD HL,LB5_{cur:04X}\nADD HL,BC\nLD A,(HL)'); cur=None
            t.append(f'LD (O{m}_{a:04X}+1),A')
    return '\n'.join(t)+'\n'
O('B5',0x9660,0x9762,'AND 1\nLD HL,LB5_99C9\nCP (HL)\nRET Z\nLD (HL),A\nLD C,A\n'+_patch('B5',0x9668,0x975F)+'JP LB5_9813')
O('B5d',0x815B,0x81CD,_patch('B5d',0x815B,0x81CD))

# ---- row set-up: nothing uses the BBC row pointers any more; only RZ_Y
O('B5',0x9600,0x9620,'LD A,E\nLD (23),A\nRET')
# (B5 BD44-BD53: inside 65_gB6B5's R_DISC2 override)
# ---- r_bstore: Y = row (keeps X, Y)
O('B5',0x9639,0x9660,f'''LD H,0x0E
LD L,E
LD A,(HL)
ADD A,A
CP 8
JR NC,zbs_u
LD A,(HL)
OB5_9644:
LD H,HIGH(LB5_9000)
LD (HL),A
LD H,{_ND[0]>>8}
LD L,E
LD A,(HL)
DB 0x21
OB5_964A:
DW LB5_9240
ADD HL,DE
LD (HL),A
LD H,{_ND[1]>>8}
LD L,E
LD A,(HL)
DB 0x21
OB5_9650:
DW LB5_90C0
ADD HL,DE
LD (HL),A
LD H,{_ND[2]>>8}
LD L,E
LD A,(HL)
DB 0x21
OB5_9656:
DW LB5_9180
ADD HL,DE
LD (HL),A
RET
zbs_u:
OB5_965C:
LD H,HIGH(LB5_9000)
LD (HL),0x40
RET
''')
# ---- r_wclear: R_WR[PRWT AND &F8 .. PRWB OR 7] = 0.  Only r_disc's head (below) uses it, in line: the routine
# itself (B5d &880F) has no caller and is dropped
# (raster R8) the rows by 16 (two entries: B = ceil(m/2) for m = rows/8, the odd m entering at the second half), not
# by 32 with four entries (one DJNZ a 16 rows; the gate clears ~76 rows/iter: ~+8 NOPs/iter), 56 bytes less
_wcl='LD A,(LB5_99D7)\nLD HL,LB5_99D6\nCP (HL)\nRET C\nOR 7\nLD E,A\nLD A,(HL)\nAND 0xF8\nLD B,A\nLD A,E\nSUB B\nLD L,E\nLD H,0x1D\nRRCA\nRRCA\nRRCA\nAND 31\nINC A\nINC A\nRRA\nLD B,A\nLD A,0\nJR NC,zwc_h\nzwc_l:\n'+'LD (HL),A\nDEC L\n'*8+'zwc_h:\n'+'LD (HL),A\nDEC L\n'*8+'DJNZ zwc_l\nRET'
O('B5d',0x880F,0x8846)
# ---- r_dstars (B5d:8137): r_cwb5 (B5 &B7D1) in line: R_PRWB = max(R_PRWB, R_PRCWB), the 6502 carry of its CMP
O('B5d',0x814D,0x8150,'''LD A,(LB5_99E0)
LD HL,LB5_99D7
CP (HL)
CCF
RET NC
LD (HL),A
RET''')
# ---- r_disc head (B5d:8000-8070): r_wclear inlined (no far-call thunk), PRNT/PRNB kept in C/D, R_PR* tables walked with L
for _a in (0x99C9,0x99BB,0x99D7,0x99DA,0x99DB,0x99DC,0x99C2,0x99C3,0x99DF,0x99C5): refs['B5'].add(_a)
assert _wcl.endswith('\nRET') and _wcl.count('\nRET C\n')==1
_wcl=_wcl[:-4].replace('zwc_','zwd_').replace('\nRET C\n','\nJR C,zwd_x\n')
assert 'RET' not in _wcl
# (frameZP) the window as immediates (R_CT = 1, R_CB = 191: F_FRAME's ff5 sets them and in the window nothing else
# writes &0D, and &0C only T_GAME putting back what it kept; R_DISCROWS runs only in the window -- cpce census over the
# gate and all cov sessions), as R_POLY's and R_DOT's clips: no frame code reads &0C/&0D now
O('B5d',0x8019,0x808C,'''@J C LB5_BABB
LD A,(4403)
CP 1
JR NC,dsc_t1
LD A,1
dsc_t1:
LD C,A
LD A,(4404)
CP 191
JR C,dsc_t2
LD A,191
dsc_t2:
CP C
JR NC,dsc_t3
LD C,255
XOR A
dsc_t3:
LD D,A
LD H,A
LD L,C
LD (LB5_99DA),HL
'''+_wcl+'''
zwd_x:
LD HL,0x00FF
LD (LB5_99D6),HL
LD HL,LB5_99C9
LD A,(HL)
INC L
ADD A,L
LD L,A
LD A,(HL)
LD (LB5_99DE),A
INC L
INC L
INC L
INC L
CP (HL)
JR C,dsc_t4
LD A,(HL)
dsc_t4:
CP C
JR C,dsc_t5
LD A,C
dsc_t5:
LD (LB5_99DC),A
INC L
INC L
LD A,(HL)
DEC L
DEC L
DEC L
DEC L
CP (HL)
JR NC,dsc_t6
LD A,(HL)
dsc_t6:
CP D
JR NC,dsc_t7
LD A,D
dsc_t7:
LD (LB5_99DD),A
LD A,(HL)
LD (LB5_99DF),A
LD D,0
; r_crep5 (B5 &B7BF) in line: R_PRCWB = 0, r7_crep if R_PRDYZ >= R_PRDYA, X = R_PRBUF
LD HL,LB5_99E0
LD (HL),D
LD L,LOW(LB5_99DE)
CP (HL)
JR C,dsc_c4
@C LB5d_8C3F
dsc_c4:
LD A,(LB5_99C9)
LD C,A
LD B,0
ASSERT HIGH(LB5_99E0)==HIGH(LB5_99DE)
ASSERT HIGH(LB5_99C9)==HIGH(LB5_99C9+8)
ASSERT LB5_99DB==LB5_99DA+1
ASSERT LB5_99D7==LB5_99D6+1
''')
