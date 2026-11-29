# Native Z80 rasteriser: spans, polygon rows, lines, pixels (see HACKING.md).
# Exec'd by link.py after ovr.py.  All of this must stay in one segment: plain CALL/JP only.
# R_NDX0..3 moved from &18B8.. (BBC) to page-aligned &1800, &1900, &1A00 (and &1AC0) in the free r_nfree + NDX area:
# only native code (raster, planet) reads or writes them.
_NDXT=[0x1800,0x1900,0x1A00,0x1AC0]
def _A(n,mp):
    return [a for m,a,_ in P.labels[n] if m==mp][0]
for _a in (0x9E00,0x9F00): refs['B5'].add(_a)
_LM='HIGH(LB5_9E00)'; _RM='HIGH(LB5_9F00)'
_DL0=0x11F5; _DL1=0x14F5      # R_DIRTYL0/1; R_DIRTYR = +&C0
_DM=96                        # IX = R_DIRTYL + row + _DM: (IX-96) = L, (IX+96) = R
def _dum(*ls): return ''.join(f'{l}:\n' for l in ls)+'DW 0\n'

# ---- the span core: pixels C..E of row L (D = colour), keeps nothing; exits B = D = 0
# zspan: row from RZ_Y, colour A
_RUN='LD (HL),D\nINC L\n'*62
_SPAN=f'''
zspan_1:
LD A,(BC)
INC B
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
INC B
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
# r_spc: X = xl, R_XR, RZ_COL, RZ_Y
O('B5',0x976A,0x97FE,f'''LD A,(9)
LD E,A
LD A,(22)
JP zspan
{_SPAN.replace('SUB 2'+chr(10)+'LD (zspan_j+1),A','LD (zspan_j+1),A',1).replace('zspan_j:'+chr(10)+'JR $','zspan_j:'+chr(10)+'JR $'+chr(10)+'DW 0',1)}''')
# r_sbpoly: phase B reads R_PRBUF itself
O('B5',0x97FE,0x982B,'LD A,5\nLD (0xF4),A\nRET')

# ---- R_POLY phase B
O('A',0x813B,0x816B,f'''INC C
DEC C
LD HL,0x1135
LD DE,0x0F00
JR Z,zpb_or
EX DE,HL
zpb_or:
LD (OA_8388),HL
LD (OA_838B),DE
LD D,0''')
def _pbk(k):
    n=(k+1)&3
    pre='zpbx:\nLD B,0\nLD D,B\nRET\n' if k==0 else ''
    ex='JR Z,zpbx' if k==0 else ('JR Z,zpb_end' if k<3 else 'JP NZ,zpb0')
    return f'''{pre}zpb{k}:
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
JR NC,zpbs{k}
CP (IX-96)
JR NC,zpba{k}
LD (IX-96),A
zpba{k}:
DEC E
LD A,E
CP (IX+96)
JR C,zpbb{k}
LD (IX+96),A
zpbb{k}:
zpbc{k}:
LD D,0
LD A,IYH
LD L,A
CALL rzs
zpbs{k}:
INC IX
INC IYH
DEC IYL
{ex}
'''
O('A',0x81EF,0x8237,f'''LD A,(0xFCB)
LD E,A
LD HL,(OA_8388)
ADD HL,DE
PUSH HL
LD HL,(OA_838B)
ADD HL,DE
PUSH HL
LD A,(LB5_99AE)
OR A
LD HL,{_DL0+_DM}
JR Z,zpb_d
LD HL,{_DL1+_DM}
zpb_d:
ADD HL,DE
PUSH HL
POP IX
EXX
POP DE
POP BC
EXX
LD A,(0xFCD)
SUB E
LD IYL,A
LD IYH,E
LD A,(6)
LD (zpbc0+1),A
LD A,(7)
LD (zpbc1+1),A
LD A,(0xFC9)
LD (zpbc2+1),A
LD A,(0xFCA)
LD (zpbc3+1),A
LD A,E
AND 3
JP Z,zpb0
DEC A
JP Z,zpb1
DEC A
JP Z,zpb2
JP zpb3''')
refs['B5'].add(0x99AE)
O('A',0x8330,0x8503,'; zrl via zspan\n'+''.join(_pbk(k) for k in range(4))+'''zpb_end:
LD B,0
LD D,0
RET
OA_8388:
DW 0
OA_838B:
DW 0
''')

# ---- lines
O('A',_A('rl_lpat','A'),_A('rl_line','A'),'LD A,C\nLD (LB5_B0E0),A\nRET')
refs['B5'].add(0xB0E0)
def _lx(n,up):
    # x major, x increasing; up: rows decrease
    step=f'''DEC IX
LD A,H
SUB 8
LD H,A
AND 0x38
CP 0x38
JR NZ,zl{n}r
LD A,H
ADD A,0x40
LD H,A
LD A,L
SUB 64
LD L,A
JR NC,zl{n}r
DEC H
''' if up else f'''INC IX
LD A,H
ADD A,8
LD H,A
AND 0x38
JR NZ,zl{n}r
LD A,H
SUB 0x40
LD H,A
LD A,L
ADD A,64
LD L,A
JR NC,zl{n}r
INC H
'''
    return f'''zl{n}:
LD A,(0x21)
ADD A,B
LD (zl{n}p+1),A
zl{n}row:
zl{n}p:
LD A,0
SUB B
CP (IX-96)
JR NC,zl{n}lp
LD (IX-96),A
zl{n}lp:
LD A,C
XOR (HL)
AND D
XOR (HL)
LD (HL),A
DJNZ zl{n}nx
LD A,(zl{n}p+1)
DEC A
SUB B
CP (IX+96)
JP C,zl_end
LD (IX+96),A
JP zl_end
zl{n}nx:
LD A,E
zl{n}a:
ADD A,0
LD E,A
JR C,zl{n}y
RRC D
JR NC,zl{n}lp
INC L
JP zl{n}lp
zl{n}y:
zl{n}b:
SUB 0
LD E,A
LD A,(zl{n}p+1)
DEC A
SUB B
CP (IX+96)
JR C,zl{n}q
LD (IX+96),A
zl{n}q:
LD A,C
zl{n}x:
XOR 0
LD C,A
{step}zl{n}r:
RRC D
JP NC,zl{n}row
INC L
JP zl{n}row
'''
def _ly(n,left):
    return f'''zl{n}:
LD A,(0x21)
LD IYL,A
zl{n}lp:
LD A,C
XOR (HL)
AND D
XOR (HL)
LD (HL),A
LD A,IYL
CP (IX-96)
JR NC,zl{n}1
LD (IX-96),A
zl{n}1:
CP (IX+96)
JR C,zl{n}2
LD (IX+96),A
zl{n}2:
DJNZ zl{n}nx
JP zl_end
zl{n}nx:
INC IX
LD A,H
ADD A,8
LD H,A
AND 0x38
JR NZ,zl{n}r
LD A,H
SUB 0x40
LD H,A
LD A,L
ADD A,64
LD L,A
JR NC,zl{n}r
INC H
zl{n}r:
LD A,C
zl{n}x:
XOR 0
LD C,A
LD A,E
zl{n}a:
ADD A,0
LD E,A
JR NC,zl{n}lp
zl{n}b:
SUB 0
LD E,A
{'DEC IYL' if left else 'INC IYL'}
{'RLC D' if left else 'RRC D'}
JR NC,zl{n}lp
{'DEC L' if left else 'INC L'}
JP zl{n}lp
'''
_smc=''
for n in range(4):
    _smc+=f'LD (zl{n}a+1),A\n'
_smcb=''.join(f'LD (zl{n}b+1),A\n' for n in range(4))
_smcx=''.join(f'LD (zl{n}x+1),A\n' for n in range(4))
O('A',_A('rl_lgo','A'),0x8FDB,f'''LD A,(0x19)
LD E,A
LD A,(LB5_99AE)
OR A
LD HL,{_DL0+_DM}
JR Z,zl_d
LD HL,{_DL1+_DM}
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
INC B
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
OR A
JP Z,zl0
DEC A
JP Z,zl1
DEC A
JP Z,zl2
JP zl3
zl_end:
LD B,0
LD D,B
RET
{_ly(0,True)}{_ly(1,False)}{_lx(2,True)}{_lx(3,False)}''')

# ---- two-colour discs: r_dmb, r_dq, r_dpe, strips, r_dpst.  C = row, B = 0.  IX = sr ptr + 96: (IX-96) = R_DISCR[row],
# (IX+96) = R_DISCL[row].  IYL, IYH = r_wmin, r_wmax of the row (zput, zdq, r_dpst).
_ND=_NDXT[:3]; _BD=[0x9240,0x90C0,0x9180]
for _a in _BD+[0x9000,0xAAC3,0x963B,0x9600,0xB5BF,0xAAD3,0xABCB,0xABCC,0xABC7,0xABC8]: refs['B5'].add(_a)
_rc=lambda mp,a:None
def _reload(): return 'LD A,(23)\nLD C,A\n'
_DMB=f'''LD (zdm_e+1),A
LD A,C
LD (zdm_st+1),A
DB 0x21
OB5d_8240:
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
LD HL,0x1135
ADD HL,BC
LD A,(HL)
CP (IX-96)
JR NZ,zdm_ch
LD H,0x0E
LD L,C
LD A,(HL)
OB5d_8248:
LD H,HIGH(LB5_9000)
CP (HL)
JR NZ,zdm_ch
ADD A,A
JR NZ,zdm_nz
zdm_sm:
DB 0x21
OB5d_8250:
DW 0x11F5
ADD HL,BC
LD A,(HL)
INC A
JP NZ,LB5_AAD3
zdm_nx:
INC C
INC IX
zdm_e:
LD A,0
CP C
JP NZ,zdm_lp
DEC C
LD A,(LB5_99BC)
CP C
JR Z,zdm_w
JR NC,zdm_w1
zdm_w:
LD A,C
LD (LB5_99BC),A
zdm_w1:
zdm_st:
LD A,0
LD C,A
LD HL,LB5_99BB
CP (HL)
RET NC
LD (HL),A
RET
zdm_ch:
DB 0x21
OB5d_8274:
DW 0x11F5
ADD HL,BC
LD A,(HL)
INC A
JR NZ,LB5d_82AF
CALL zdpe
{_reload()}JP zdm_nx
zdm_nz:
LD E,A
LD H,{_ND[0]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_8285:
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
OB5d_8291:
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
OB5d_829D:
DW LB5_9180
ADD HL,BC
CP (HL)
JP Z,zdm_sm
zdm_chb:
DB 0x21
OB5d_82A2:
DW 0x11F5
ADD HL,BC
LD A,(HL)
INC A
JR NZ,LB5d_82AF
CALL zdq
{_reload()}LD D,0
JP zdm_nx
LB5d_82AF:
LD E,C
LD H,0x0F
LD L,C
LD A,(HL)
AND (IX+96)
INC A
JR NZ,zdm_gg
LB5d_82BA:
LD E,C
XOR A
LD (LB5_AAC3),A
CALL LB5_B5BF
{_reload()}JP zdm_nx
zdm_gg:
CALL LB5d_89FF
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
    rs={0:0x830E,1:0x8357,2:0x83AA}[i]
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
O('B5d',0x822F,0x83FE,'; zrl via zspan\n'+_DMB+_DQ)
O('B5d',0x83FE,0x84E6,'; zrl via zspan\n'+_COLS+'''LB5d_8434:
LD (22),A
LB5d_8436:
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
OB5d_8506:
LD H,HIGH(LB5_9000)
CP (HL)
JP NZ,zdpe_df
ADD A,A
JP NZ,zdpe_sc
JP C,LB5d_84E6
JP LB5d_88B1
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
OB5d_8526:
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
OB5d_8540:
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
OB5d_8555:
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
JP LB5d_89FF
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
LD HL,0x1135
ADD HL,BC
LD A,(HL)
LD (IX-96),A
LD H,0x0E
LD L,C
LD A,(HL)
OB5d_8756:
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
OB5d_875E:
DW LB5_9240
ADD HL,BC
LD (HL),A
DEC D
JR Z,zdpst6
LD H,{_ND[1]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_8764:
DW LB5_90C0
ADD HL,BC
LD (HL),A
DEC D
JR Z,zdpst6
LD H,{_ND[2]>>8}
LD L,C
LD A,(HL)
DB 0x21
OB5d_876A:
DW LB5_9180
ADD HL,BC
LD (HL),A
JR zdpst6
zdpst5:
LD E,C
CALL LB5_963B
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
CALL LB5d_88B1
LD A,(23)
LD E,A
JP LB5_963B
zdpe_oe:
LD E,C
CALL LB5_9600
CALL LB5d_8C3C
LD H,0x0F
LD L,E
LD A,(HL)
LD (LB5_ABC7),A
LD HL,0x1135
ADD HL,DE
LD A,(HL)
LD (LB5_ABC8),A
LD A,255
LD (LB5_ABCB),A
XOR A
LD (LB5_ABCC),A
CALL LB5d_8781
LD A,(LB5_ABCB)
LD IYL,A
LD A,(LB5_ABCC)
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
OB5d_8594:
DW LB5_9240
ADD HL,BC
LD A,(HL)
LD (zeo+1),A
DEC D
JR Z,zld_a
DB 0x21
OB5d_8599:
DW LB5_90C0
ADD HL,BC
LD A,(HL)
LD (zeo+2),A
DEC D
JR Z,zld_a
DB 0x21
OB5d_859E:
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
LD HL,0x1135
ADD HL,BC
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
O('B5d',0x8501,0x8781,'; zrl via zspan\n'+_DPE)

# ---- stars: records (CPC address lo, hi, inverse mask, inverse mask of the next byte or &FF), per buffer
_SS=0x0FD0; _SX=0xFE5; _SY=0x1100; _SN=0x1BB8; _SCOL=0x1BB9
for _a in (0x99AE,0x99B7): refs['B5'].add(_a)
_STAR=f'''LD A,(LB5_99AE)
LD E,A
LD HL,LB5_99B7
ADD HL,DE
LD B,(HL)
LD (HL),0
LD HL,zsrec0
OR A
JR Z,zse_0
LD HL,zsrec1
zse_0:
LD E,C
XOR A
SRL B
JR NC,zse_e
LD E,(HL)
INC L
LD D,(HL)
INC HL
LD (DE),A
zse_e:
INC B
DEC B
JR Z,zse_x
zse_l:
LD E,(HL)
INC L
LD D,(HL)
INC HL
LD (DE),A
LD E,(HL)
INC L
LD D,(HL)
INC HL
LD (DE),A
DJNZ zse_l
zse_x:
LD D,B
RET
LB5_B869:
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
LD A,(LB5_99AE)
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
INC B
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
LD A,(LB5_99AE)
LD E,A
LD D,0
LD HL,LB5_99B7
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
LD A,(zsw_y)
LD L,A
LD A,(12)
LD B,A
LD A,L
CP B
RET C
LD A,(13)
CP L
RET C
LD A,(zsw_x)
LD C,A
LD D,0
LD A,(zsw_z)
CP 2
JR NC,zsw_two
LD A,C
zsw_cl:
CP 0
RET C
LD A,(11)
CP C
RET C
CALL zsw_px
JR zsw_set
zsw_two:
LD A,C
LD HL,10
CP (HL)
JR C,zsw_clip
INC L
CP (HL)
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
LD HL,10
CP (HL)
JR C,zsw_c2
LD A,(11)
CP C
JR C,zsw_c2
CALL zsw_px
LD E,A
zsw_c2:
INC C
JR Z,zsw_c4
LD A,C
LD HL,10
CP (HL)
JR C,zsw_c4
LD A,(11)
CP C
JR C,zsw_c4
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
INC B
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
O('B5',0xB800,0xBBBE,_STAR)

# ---- r_dp2: one-colour disc row, X = row (returns X = RZ_Y)
_DP2='''LD A,C
LD (23),A
LB5d_88B1:
DB 0x21
OB5d_88C0:
DW 0x1435
ADD HL,BC
LD A,(HL)
LD (zd_ol),A
PUSH HL
DB 0x21
OB5d_88C5:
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
LD HL,0x1135
ADD HL,BC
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
LD HL,LB5_99BB
LD A,C
CP (HL)
JR NC,zd_c
LD (HL),A
zd_c:
LD (LB5_99BC),A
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
O('B5d',0x88AF,0x89FF,'; zrl via zspan\n'+_DP2)

# ---- r7_rowrep's fast row: black row bytes, Y = E; run of black through a jump into straight code
_FROW=f'''DB 0x21
OB5d_8D63:
DW 0x12B5
ADD HL,DE
LD A,(HL)
OR A
JP Z,LB5d_8DA8
CP 252
JP NC,LB5d_8DAE
OR 3
LD C,A
LD H,0x1D
LD L,E
LD (HL),A
DB 0x21
OB5d_8D77:
DW 0x11F5
ADD HL,DE
LD A,(HL)
AND 0xFC
JR Z,LB5d_8DAE
LD (HL),255
LD H,0x10
LD L,E
LD (HL),A
DB 0x21
OB5d_8D9E:
DW 0x12B5
ADD HL,DE
LD (HL),0
PUSH DE
LD L,E
LD E,C
LD C,A
CALL zspan_y
POP DE
LB5d_8DA8:
INC E
LD A,E
LD HL,0x1E
CP (HL)
DB 0xDA
OB5d_8DAB:
DW LB5d_8D63
RET
LB5d_8DAE:
CALL LB5d_8DE8
JP LB5d_8DA8
'''
O('B5d',0x8D63,0x8DB3,'; zrl via zspan\n'+_FROW+_dum('OB5d_8D8A'))

# ---- r_pset: X = x, Y = y, keeps X, Y
O('B5',0xAFBF,0xB000,f'''LD L,E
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
LD B,{_LM}
LD A,(BC)
LD D,A
INC B
LD A,(BC)
AND D
LD D,A
LD B,0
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
LD A,C
DB 0x21
OB5_AFED:
DW 0x11F5
ADD HL,DE
CP (HL)
JR NC,zps_b
LD (HL),A
zps_b:
DB 0x21
OB5_AFF5:
DW 0x12B5
ADD HL,DE
CP (HL)
RET C
LD (HL),A
RET
''')

# ---- R_SETBUF and r_dbm's patching: only the operands that still exist
_DEAD={('B5d',a) for a in (0x8238,0x82B4,0x8317,0x8325,0x83DE,0x8360,0x837B,0x83E4,0x83B3,0x83CE,0x83EA,0x8548,0x858E,0x85A3,0x874A,0x8750,0x88D5,0x88E7)}
_DEAD|={('B5',a) for a in (0xB813,0xB818,0xB821,0xB826,0xB83B,0xB8DA,0xB8E1,0xB8E8,0xB9E9,0xB9F4,0xB9F9,0xB9FE,0xAFF2,0xAFFA)}
def _patch(mp,a0,a1):
    t=[];cur=None
    for it in P.items:
        if it.map!=mp or not a0<=it.addr<a1 or it.kind!='I': continue
        if it.op=='LDA': cur=it.val
        elif it.op=='STA':
            a=it.val-2; m='B5d' if a<0x9000 else 'B5'
            if (m,a) in _DEAD or it.val==0x99AE: continue
            smc_targets[(m,a)]=at[m][a]
            if cur is not None:
                t.append(f'LD HL,LB5_{cur:04X}\nADD HL,BC\nLD A,(HL)'); cur=None
            t.append(f'LD (O{m}_{a:04X}+1),A')
    return '\n'.join(t)+'\n'
O('B5',0x9662,0x976A,'AND 1\nLD HL,LB5_99AE\nCP (HL)\nRET Z\nLD (HL),A\nLD C,A\n'+_patch('B5',0x966A,0x9767)+'JP LB5_97FE')
O('B5d',0x8148,0x81BA,_patch('B5d',0x8148,0x81BA))

# ---- row set-up: nothing uses the BBC row pointers any more; only RZ_Y
O('B5',0x9600,0x9622,'LD A,E\nLD (23),A\nRET')
O('B5',0xBE47,0xBE56)
# ---- r_bstore: Y = row (keeps X, Y)
O('B5',0x963B,0x9662,f'''LD H,0x0E
LD L,E
LD A,(HL)
ADD A,A
CP 8
JR NC,zbs_u
LD A,(HL)
OB5_9646:
LD H,HIGH(LB5_9000)
LD (HL),A
LD H,{_ND[0]>>8}
LD L,E
LD A,(HL)
DB 0x21
OB5_964C:
DW LB5_9240
ADD HL,DE
LD (HL),A
LD H,{_ND[1]>>8}
LD L,E
LD A,(HL)
DB 0x21
OB5_9652:
DW LB5_90C0
ADD HL,DE
LD (HL),A
LD H,{_ND[2]>>8}
LD L,E
LD A,(HL)
DB 0x21
OB5_9658:
DW LB5_9180
ADD HL,DE
LD (HL),A
RET
zbs_u:
OB5_965E:
LD H,HIGH(LB5_9000)
LD (HL),0x40
RET
''')
# ---- r_wclear: R_WR[PRWT AND &F8 .. PRWB OR 7] = 0
O('B5d',0x880C,0x8843,'LD A,(LB5_99BC)\nLD HL,LB5_99BB\nCP (HL)\nRET C\nOR 7\nLD E,A\nLD A,(HL)\nAND 0xF8\nLD B,A\nLD A,E\nSUB B\nLD L,E\nLD H,0x1D\nRRCA\nRRCA\nRRCA\nRRCA\nJR C,zwc_o\nRRCA\nJR C,zwc_2\nAND 7\nINC A\nLD B,A\nXOR A\nJR zwc_g3\nzwc_2:\nAND 7\nINC A\nLD B,A\nXOR A\nJR zwc_g1\nzwc_o:\nRRCA\nJR C,zwc_3\nAND 7\nINC A\nLD B,A\nXOR A\nJR zwc_g2\nzwc_3:\nAND 7\nINC A\nLD B,A\nXOR A\nzwc_l:\n'+'LD (HL),A\nDEC L\n'*8+'zwc_g1:\n'+'LD (HL),A\nDEC L\n'*8+'zwc_g2:\n'+'LD (HL),A\nDEC L\n'*8+'zwc_g3:\n'+'LD (HL),A\nDEC L\n'*8+'DJNZ zwc_l\nRET')
# ---- r_dstars (B5d:8137): r_cwb5 (B5 &B7D1) in line: R_PRWB = max(R_PRWB, R_PRCWB), the 6502 carry of its CMP
O('B5d',0x8137,0x813A,'''LD A,(LB5_99C5)
LD HL,LB5_99BC
CP (HL)
CCF
RET NC
LD (HL),A
RET''')
# ---- r_disc head (B5d:8000-8070): r_wclear inlined (no far-call thunk), PRNT/PRNB kept in C/D, R_PR* tables walked with L
for _a in (0x99AE,0x99BB,0x99BC,0x99BF,0x99C0,0x99C1,0x99C2,0x99C3,0x99C4,0x99C5): refs['B5'].add(_a)
_wcl=OV[('B5d',0x880C)][1]
assert _wcl.endswith('\nRET') and _wcl.count('\nRET C\n')==1
_wcl=_wcl[:-4].replace('zwc_','zwd_').replace('\nRET C\n','\nJR C,zwd_x\n')
assert 'RET' not in _wcl
O('B5d',0x8000,0x8073,'''@J C LB5_BBBE
LD HL,12
LD A,(4403)
CP (HL)
JR NC,dsc_t1
LD A,(HL)
dsc_t1:
LD C,A
INC L
LD A,(4404)
CP (HL)
JR C,dsc_t2
LD A,(HL)
dsc_t2:
CP C
JR NC,dsc_t3
LD C,255
XOR A
dsc_t3:
LD D,A
LD H,A
LD L,C
LD (LB5_99BF),HL
'''+_wcl+'''
zwd_x:
LD HL,0x00FF
LD (LB5_99BB),HL
LD HL,LB5_99AE
LD A,(HL)
INC L
ADD A,L
LD L,A
LD A,(HL)
LD (LB5_99C3),A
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
LD (LB5_99C1),A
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
LD (LB5_99C2),A
LD A,(HL)
LD (LB5_99C4),A
LD D,0
; r_crep5 (B5 &B7BF) in line: R_PRCWB = 0, r7_crep if R_PRDYZ >= R_PRDYA, X = R_PRBUF
LD HL,LB5_99C5
LD (HL),D
LD L,LOW(LB5_99C3)
CP (HL)
JR C,dsc_c4
@C LB5d_8C53
dsc_c4:
LD A,(LB5_99AE)
LD C,A
LD B,0
ASSERT HIGH(LB5_99C5)==HIGH(LB5_99C3)
ASSERT HIGH(LB5_99AE)==HIGH(LB5_99AE+8)
ASSERT LB5_99C0==LB5_99BF+1
ASSERT LB5_99BC==LB5_99BB+1
''')
