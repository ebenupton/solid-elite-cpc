# Native Z80 for more of the planet engine (map B7): PF_HOOK with pf_hold, pfo_t, pf_note and pfn_xy (gfx-planet7.asm).
# Labels here are prefixed qz (exec'd after 30_planet.py, whose O ranges inside are dropped).
for _a in (0xB567,0xB5A0,0xB5A1,0xB5A2,0xB5A4,0xB5A6,0xB5B1,0xB5BD,0xBB02,0xBB03,0xBB04,0xBB05,0xBB06,0xBB07,
           0xBB08,0xBB0A,0xBB0C,0xBB0D,0xBB0E,0xBB10,0xBB12): refs['B7'].add(_a)
refs['M'].add(0x22C9)
refs['B7'].add(0xB9B1)
_q=lambda a:f'LB7_{a:04X}'
def _clamp(n):
    return f'''LD A,H
OR A
JP M,qzc0{n}
JR NZ,qzc1{n}
LD A,L
CP 193
JR C,qzc2{n}
qzc1{n}:
LD A,192
JR qzc2{n}
qzc0{n}:
XOR A
qzc2{n}:
'''
# PF_HOOK (upstream ac16ec3): pm_zsave is XC COL YC QQ17; pf_hold keeps the records (moved with the centre) in deep
# space on odd MCNT.  pz_zcver (PC_ROWS' cache) is bumped unless the records are kept unmoved.
O('B7',0xB806,0xB997,f'''PUSH AF
PUSH BC
PUSH DE
LD HL,pz_zcver
INC (HL)
XOR A
LD ({_q(0xB5A0)}),A
LD A,(0x85)
RRCA
AND 1
LD (LM_22C9),A
LD A,(0x57)
OR A
JP NZ,qzh9
LD A,(0x56)
CP 6
JR C,qzh9
LD ({_q(0xB5A6)}),A
LD ({_q(0xBB02)}),A
LD HL,(0x14)
LD ({_q(0xB5A2)}),HL
LD HL,(0x22)
LD ({_q(0xB5A4)}),HL
XOR A
LD ({_q(0xB5A1)}),A
CALL qzhold
JR C,qzh3k
LD HL,(0x10)
LD ({_q(0xB567)}),HL
LD HL,(0x12)
LD ({_q(0xB567)}+2),HL
LD A,(LM_22C9)
OR A
JR NZ,qzh2
INC A
LD ({_q(0xB5A1)}),A
CALL LB7_B997
JR qzh3
qzh2:
CALL LB7_B9B1
qzh3:
LD A,0x80
LD ({_q(0xBB03)}),A
LD A,({_q(0xBB02)})
LD ({_q(0xBB04)}),A
LD A,(0x85)
LD ({_q(0xBB05)}),A
LD A,(0x0877)
LD ({_q(0xBB06)}),A
LD A,(0x84)
LD ({_q(0xBB07)}),A
LD HL,({_q(0xB5A2)})
LD ({_q(0xBB08)}),HL
LD HL,({_q(0xB5A4)})
LD ({_q(0xBB0A)}),HL
LD HL,({_q(0xB5A0)})
LD ({_q(0xBB0C)}),HL
LD A,L
OR H
JR Z,qzh7
LD HL,LM_22C9
SET 7,(HL)
qzh7:
LD HL,({_q(0xB567)})
LD (0x10),HL
LD HL,({_q(0xB567)}+2)
LD (0x12),HL
qzh9:
POP DE
POP BC
POP AF
RET
qzh3k:
LD A,({_q(0xB5A0)})
LD HL,{_q(0xB5A1)}
OR (HL)
JR Z,qzh9
LD HL,LM_22C9
SET 7,(HL)
POP DE
POP BC
POP AF
RET
; (qzhold's no-hold exit: carry clear)
qzo0x:
OR A
RET
qzhold:
LD A,({_q(0xBB03)})
OR A
RET P
LD A,(0x84)
RRCA
JR NC,qzo0x
LD A,(0xA4)
AND 0x7F
CP 2
JR C,qzo0x
LD A,({_q(0xBB02)})
LD HL,{_q(0xBB04)}
CP (HL)
JR NZ,qzo0x
LD A,(0x85)
LD HL,{_q(0xBB05)}
CP (HL)
JR NZ,qzo0x
LD A,(0x0877)
LD HL,{_q(0xBB06)}
CP (HL)
JR NZ,qzo0x
LD A,(0x84)
INC A
LD HL,{_q(0xBB07)}
CP (HL)
JR NZ,qzo0x
DEC A
LD (HL),A
LD HL,({_q(0xB5A2)})
LD DE,({_q(0xBB08)})
SBC HL,DE
LD ({_q(0xBB0E)}),HL
PUSH HL
POP IY
LD HL,({_q(0xB5A4)})
LD DE,({_q(0xBB0A)})
OR A
SBC HL,DE
LD ({_q(0xBB10)}),HL
EX DE,HL
LD HL,pz_zcver
DEC (HL)
LD A,D
OR E
OR IYH
OR IYL
JR Z,qzv1
LD (pz_zmvf),A
qzv1:
LD A,({_q(0xBB0C)})
OR A
JR Z,qzo3
LD B,A
DEC A
LD ({_q(0xBB12)}),A
LD HL,{_q(0xB5B1)}
PUSH DE
EXX
POP BC
LD DE,18
LD HL,{_q(0xB5BD)}+15
EXX
LD A,B
DEC A
CALL Z,qzlast
qzo2:
EXX
LD A,(HL)
ADD A,IYL
LD (HL),A
INC HL
LD A,(HL)
ADC A,IYH
LD (HL),A
INC HL
LD A,(HL)
ADD A,C
LD (HL),A
INC HL
LD A,(HL)
ADC A,B
LD (HL),A
INC HL
INC HL
EXX
LD A,(HL)
ADD A,E
LD C,A
INC HL
LD A,(HL)
ADC A,D
INC HL
JR NZ,qzk1a
LD A,C
CP 193
JR C,qzc2a
qzc1a:
LD A,192
qzc2a:
EXX
LD (HL),A
INC HL
EXX
LD A,(HL)
ADD A,E
LD C,A
INC HL
LD A,(HL)
ADC A,D
INC HL
JR NZ,qzk1b
LD A,C
CP 193
JR C,qzc2b
qzc1b:
LD A,192
qzc2b:
EXX
LD (HL),A
ADD HL,DE
EXX
DEC B
JR Z,qzo3
LD A,B
DEC A
CALL Z,qzlast
JR qzo2
qzlast:
LD A,(vzlast)
OR A
RET Z
EXX
LD HL,LB7_B581+15
EXX
RET
qzo3:
LD A,({_q(0xBB0C)})
LD ({_q(0xB5A0)}),A
LD A,({_q(0xBB0D)})
LD ({_q(0xB5A1)}),A
SCF
RET
qzk1a:
JP P,qzc1a
XOR A
JR qzc2a
qzk1b:
JP P,qzc1b
XOR A
JR qzc2b''')

# (B7c DTL1, 8138-8148, is inside 72_gD2text's 8106-8148 DETOK override, which pops it: its text here went)

# ---- pf_tilt and pft_add: pcv from INWK vectors (registers: IXL f, IXH x, IYH y, IYL k2; r in DE)
for _a in (0xB5A7,0xB5A8,0xB5A9,0xB5AA,0xB5AB,0xB5AC,0xB5AF,0xB5B0,0xBA9A): refs['B7'].add(_a)
def _tilt():
    # pf_tilt also does pc_circ's pcl1 (pf_tilt always runs just before pc_circ, and only pc_circ reads pcv): for each
    # component its magnitude m (pcv's), pm_sg = sign if m else 0, pm_nz = &80 if m else 0, pv = m >> 2; pc_t = the OR
    # of the pv words (A' meanwhile: the caller's AF' is kept); qzvtt = pm_tt as pcl1 leaves it (pc_circ stores it)
    def tail(i,u,acc):
        # m = 0 (never in the gate) takes the same path: HL = 0 stores the same pv and adds nothing
        # to the OR; only pm_sg (0, not the sign C, which is 0 or &80) and pm_nz (0, not &80) differ, by a JR Z
        # (R6) the 6502's leftovers at &20/&21 (the z component's m high byte and m >> 2 low byte) are not made:
        # the dead-store census (cpce DSTORE, gate and all 36 cov sessions) has no read of them (~300K stores)
        if i!=4:
            t=f"""LD A,H
OR L
JR Z,$+4
LD A,0x80
LD (LB7_B543+{i}),A
AND C
LD (LB7_B53D+{i}),A
"""
        else:
            t="""LD A,H
OR L
JR Z,$+3
LD A,C
LD (LB7_B53D+4),A
"""
        t+="""SRL H
RR L
SRL H
RR L
"""+f"""LD (LB7_B523+{i}),HL
"""+("LD A,H\nOR L\nOR E\nLD E,A\n" if acc=='E' else "EX AF,AF'\nOR H\nOR L\nEX AF,AF'\n")+f"""qzE{u}:
"""
        return t
    t=f'''LD IXL,A
LD IXH,C
LD IYH,E
LD L,0
LD A,E
OR A
JR Z,qzt0
INC L
LD A,IXL
AND 12
JR Z,qzt0
INC L
CP 4
JR Z,qzt0
INC L
qzt0:
LD H,0
LD BC,{_q(0xBA9A)}
ADD HL,BC
LD A,(HL)
LD ({_q(0xB5AF)}),A
LD BC,4
ADD HL,BC
LD A,(HL)
LD ({_q(0xB5B0)}),A
ADD HL,BC
LD A,(HL)
LD IYL,A
LD A,IYH
OR A
JP NZ,qzt2
'''
    for i in (4,2,0):
        t+=f'''LD A,IXH
ADD A,{0x9C+i}
LD L,A
LD H,0
LD C,(HL)
INC L
LD A,(HL)
LD B,A
AND 0x7F
SRL A
RR C
LD L,C
LD H,A
LD A,B
AND 0x80
LD C,A
'''+tail(i,f'{i}','E')
    # (R4) y <> 0: the three components' x/y terms by one subroutine qzb (IXH, IYH = the components' addresses,
    # x + &9C + i and y + &9C + i, stepped down by 2 per call), each followed by its own tail
    t+="LD A,E\nLD "+f"({_q(0xB56B)})"+",A\nLD B,0\nLD D,B\nRET\nqzt2:\nEX AF,AF'\nPUSH AF\nXOR A\nEX AF,AF'\n"
    t+="LD A,IXH\nADD A,0xA0\nLD IXH,A\nLD A,IYH\nADD A,0xA0\nLD IYH,A\n"
    for i in (4,2,0):
        t+="CALL qzb\n"+tail(i,f'{i}t','A')
    t+="EX AF,AF'\nLD "+f"({_q(0xB56B)})"+",A\nPOP AF\nEX AF,AF'\nLD B,0\nLD D,B\nRET\n"
    t+='''qzb:
LD A,IXH
LD L,A
LD H,0
LD C,(HL)
INC L
LD A,(HL)
LD B,A
AND 0x7F
SRL A
RR C
LD H,A
LD L,C
LD A,IXL
RRCA
XOR B
RLA
JR C,qzbu
EX DE,HL
JR qzbv
qzbu:
EX DE,HL
LD HL,0
OR A
SBC HL,DE
EX DE,HL
qzbv:
LD A,IYH
LD L,A
LD H,0
LD C,(HL)
INC L
LD A,(HL)
LD B,A
AND 0x7F
LD H,A
LD L,C
LD A,IYL
qzbw:
SRL H
RR L
DEC A
JR NZ,qzbw
LD A,IXL
RRCA
RRCA
XOR B
RLA
JR C,qzbx
ADD HL,DE
JR qzby
qzbx:
EX DE,HL
OR A
SBC HL,DE
qzby:
LD C,0
LD A,H
OR A
JP P,qzbz
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
LD C,0x80
qzbz:
DEC IXH
DEC IXH
DEC IYH
DEC IYH
RET
'''
    return t
O('B7',0xBA01,0xBA9A,_tilt())
O('B7',0xBAA6,0xBB02)      # pft_add (in line in pf_tilt)

# ---- pm_isqrt: A = X = floor(sqrt(pm_tt)), pm_tt = the remainder, Y = 0 (pis_sq inline as a QS lookup)
# (R4: its two callers, pc_circ's, read A = C only: E and D are left as they fall, C = A on every exit; R5: they
# read C, not A: A is left as it falls too)
refs['B7'].add(0xAE32)
O('B7',0xADB5,0xAE32,f'''LD HL,(0x20)
LD A,H
OR L
JR NZ,qzi0
LD C,A
RET
qzi0:
LD A,H
OR A
JR Z,qzs
qzi1:
CP 64
JR NC,qzi3
qzi2:
ADD HL,HL
ADD HL,HL
INC B
LD A,H
CP 64
JR C,qzi2
qzi3:
LD (0x23),HL
ASSERT (HIGH(LM_7000)&1)==0
ADD A,LOW({_q(0xAE32)}-64)
LD E,A
ADC A,HIGH({_q(0xAE32)}-64)
SUB E
LD D,A
LD A,(DE)
CP 255
JR Z,qzi4
INC A
LD C,A
EX DE,HL
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,E
SUB (HL)
INC H
INC H
LD A,D
SBC A,(HL)
LD A,C
JR NC,qzi4
DEC A
qzi4:
INC B
DEC B
JR Z,qzi6
qzi5:
SRL A
DJNZ qzi5
qzi6:
LD C,A
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD E,(HL)
INC H
INC H
LD D,(HL)
LD (0x25),DE
LD HL,(0x20)
SBC HL,DE
LD (0x20),HL
RET
qzs:
LD A,L
CP 64
JR NC,qzs3
qzs2:
ADD A,A
ADD A,A
INC B
CP 64
JR C,qzs2
qzs3:
LD (0x24),A
ADD A,LOW({_q(0xAE32)}-64)
LD E,A
ADC A,HIGH({_q(0xAE32)}-64)
SUB E
LD D,A
LD A,(DE)
RRCA
RRCA
RRCA
RRCA
AND 15
INC B
DEC B
JR Z,qzs6
qzs5:
SRL A
DJNZ qzs5
qzs6:
LD C,A
LD A,L
LD L,C
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD E,(HL)
SUB E
LD (0x20),A
LD D,B
LD (0x25),DE
LD A,B
LD (0x23),A
RET''')

# ---- B7c Ghy: BEQ into the operand of zZ_C's LDA #&60 (an RTS): RET Z
O('B7c',0x8E29,0x8E2E,'LD HL,0x0C61\nLD C,(HL)\nINC C\nDEC C\nRET Z')
