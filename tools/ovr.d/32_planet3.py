# Native Z80 for the rest of the planet engine (map B7): pc_circ whole (gfx-merid.asm), with pc_rl, pc_unit,
# pc_off, pc_sgn inline.  Labels here are prefixed vz.  Exec'd after 30_planet.py and 31_planet2.py.
# B7 variables outside pc_circ that are read later: the record (wr, then its PCB slot), pc_tw/pc_tu, PC_N, pc_inv;
# the helpers (pms_core, pc_mul, pc_sq, pm_fdiv) keep their memory interfaces (pv, pm_P, zero page pm_p).
for _k in (0xA3B1,0xA3F8,0xA4EC,0xA68B,0xA6AF,0xA743,0xA7D6): OV.pop(('B7',_k),None)
_v=lambda a:f'LB7_{a:04X}'
for _a in (0xB182,0xB188,0xB18A,0xB18C,0xB18E,0xB194,0xB196,0xB198,0xB19A,0xB19C,0xB1A2,0xB1A4,0xB1A8,0xB1A9,0xB1AA,
           0xB1AD,0xB1B5,0xB1B7,0xB1B8,0xB1B9,0xB1BA,0xB1BB,0xB1BC,0xB1E5,0xB1E6,0xB1E7,0xB1E8,0xB1E9,0xB1EF,0xB1F1,
           0xB1F2,0xB1F4,0xB1F5,0xB1F7,0xB1F8,0xB1FA,0xB1FB,0xB203,0xB204,0xB205,0xB207,0xB208,0xB20A,0xB20E,0xB20F,
           0xB211,0xB212,0xB215,0xB21A,0xB21B,0xB21C,0xB21E,0xB220,0xB221,0xB223,0xB225,0xB227,0xB228,0xB229,0xB22B,
           0xB22D,0xB22F,0xB23B): refs['B7'].add(_a)
PV,PV_HX,PV_HY,PV_D,PV_R,PV_CN,PV_RC,PV_R2,PV_DD=(_v(a) for a in (0xB182,0xB188,0xB18A,0xB18C,0xB18E,0xB194,0xB196,0xB198,0xB19A))
PM_SG,PM_NZ,PM_SX,PM_SY,PM_INV,PM_A32,PM_X2,PM_Y2=(_v(a) for a in (0xB19C,0xB1A2,0xB1A8,0xB1A9,0xB1AA,0xB1AD,0xB1B5,0xB1B9))
PC_T,PC_DNZ,PC_DN,PC_TB,PC_ST,PC_A9,PC_S9,PC_NN=(_v(a) for a in (0xB1E5,0xB1E6,0xB1E7,0xB1E8,0xB1E9,0xB1EF,0xB1F2,0xB1F5))
WR=_v(0xB1FB)
R_K0,R_S0,R_L0,R_C0,R_F,R_M1,R_M2=(_v(0xB1FB+o) for o in (8,12,13,15,19,22,23))
PCB_O,PCN_,PCINV,PCBX,PCR,PCV,PCC,PCNEG,PCN,PCTW,PCTU,PCB_=(_v(a) for a in (0xB215,0xB21A,0xB21B,0xB21C,0xB220,0xB221,0xB227,0xB228,0xB229,0xB22B,0xB22F,0xB23B))
O_D,O_HX,O_HY,O_R,O_T,O_V,O_CN,O_RC=10,6,8,12,14,16,18,20

_t=f'''LD A,({PCN_})
CP 3
RET NC
LD E,0
'''
for _i in range(3):      # pcl1: magnitudes >> 2, signs, non-zero flags
    _t+=f"""LD HL,({PCV}+{2*_i})
LD A,H
LD C,A
AND 0x7F
LD H,A
OR L
JR Z,vzhl{_i}
LD A,0x80
vzhl{_i}:
LD ({PM_NZ}+{2*_i}),A
AND C
LD ({PM_SG}+{2*_i}),A
SRL H
RR L
SRL H
RR L
LD ({PV}+{2*_i}),HL
LD A,H
OR L
OR E
LD E,A
"""
_t+=f'''LD A,E
LD ({PC_T}),A
OR A
RET Z
CALL LB7_A80A
LD HL,{PM_A32}
LD DE,{WR}
LD BC,8
'''+'LDI\n'*8+f'''LD HL,({PCN})
SRL H
RR L
LD ({PV_CN}),HL
XOR A
LD L,A
LD H,A
LD ({PC_A9}),HL
LD ({PC_A9}+2),A
LD A,({PCC})
LD C,A
LD A,({PCR})
LD ({PV_R}),A
CALL LB7_AC3A
LD ({PV_D}),HL
LD A,H
OR L
JP Z,vzd0
LD A,0x80
LD ({PC_DNZ}),A
LD A,({PM_INV})
RRCA
LD HL,{PCNEG}
XOR (HL)
AND 0x80
LD ({PC_DN}),A
LD C,0
CALL vzunit
LD ({PV_HX}),A
LD C,2
CALL vzunit
LD ({PV_HY}),A
LD C,{O_D}
LD E,{O_HX}
CALL LB7_A7E6
LD A,({PM_SX})
LD HL,({PCBX})
CALL vzoff
LD ({R_C0}),HL
LD HL,({PV}+{O_HY})
LD (0x14),HL
CALL LB7_AAFD
LD HL,(0x19)
LD ({PM_Y2}+1),HL
LD A,({PM_SY})
LD HL,({PCBX}+2)
CALL vzoff
LD ({R_C0}+2),HL
LD C,{O_D}
CALL LB7_A7FD
LD HL,(0x1A)
JR vzp5
vzd0:
LD ({PC_DNZ}),A
LD ({PC_DN}),A
LD A,({PM_NZ}+2)
RLCA
AND 1
LD ({PV_HY}),A
LD HL,({PCBX})
LD ({R_C0}),HL
LD HL,({PCBX}+2)
LD ({R_C0}+2),HL
LD HL,0
vzp5:
LD ({PV_DD}),HL
LD A,({PCR})
LD C,A
CALL LB7_AC3A
LD ({PV_R2}),HL
LD DE,({PV_DD})
OR A
SBC HL,DE
LD ({PV_RC}),HL
LD (0x10),HL
LD HL,({PV}+{O_T})
LD (0x14),HL
CALL LB7_AAFD
LD HL,(0x18)
LD ({R_K0}),HL
LD HL,(0x1A)
LD ({R_K0}+2),HL
LD (0x20),HL
CALL LB7_AC73
LD C,A
LD HL,(0x20)
LD A,H
OR A
JR NZ,vzs1
LD A,C
CP L
JR C,vzs1
JR NZ,vzs2
LD A,({R_K0}+1)
CP 0x40
JR C,vzs2
vzs1:
INC C
vzs2:
LD A,C
LD ({R_S0}),A
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,(HL)
LD (LB7_B1CD),A
SUB C
LD E,A
INC H
INC H
LD A,(HL)
SBC A,0
LD H,A
LD L,E
LD ({R_L0}),HL
LD A,({PC_DNZ})
OR A
JP M,vzq
LD HL,({PV_R2})
JP vznm
vzq:
LD A,({PV_HX})
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD E,(HL)
INC H
INC H
LD D,(HL)
LD A,({PV_HY})
LD L,A
LD H,HIGH(LM_7000)/2
ADD HL,HL
LD A,(HL)
LD (LB7_B1CD),A
INC H
INC H
LD H,(HL)
LD L,A
ADD HL,DE
LD ({PM_X2}),HL
LD A,0
ADC A,A
LD ({PM_X2}+2),A
XOR A
LD ({PM_X2}+3),A
LD ({PM_Y2}),A
LD ({PM_Y2}+3),A
LD BC,4
LD DE,0
CALL LB7_A96E
LD HL,(0x19)
LD A,(0x1B)
OR A
LD A,(0x18)
JR Z,vzn1
LD HL,0xFFFF
LD A,L
vzn1:
ADD A,A
ADC HL,HL
LD A,0
ADC A,A
LD ({PC_A9}+2),A
LD ({PC_A9}),HL
LD A,({PC_DN})
LD HL,{PM_SY}
XOR (HL)
JP P,vzn2
LD HL,({PC_A9})
XOR A
SUB L
LD L,A
LD A,0
SBC A,H
LD H,A
LD ({PC_A9}),HL
LD A,({PC_A9}+2)
LD E,A
LD A,0
SBC A,E
LD ({PC_A9}+2),A
vzn2:
LD HL,({PV_DD})
LD ({PM_Y2}),HL
XOR A
LD ({PM_Y2}+2),A
LD BC,4
LD DE,0
CALL LB7_A96E
LD HL,(0x1A)
LD A,H
OR L
JR NZ,vzn3
LD HL,({PV_R2})
LD DE,(0x18)
OR A
SBC HL,DE
JR NC,vznm
vzn3:
LD HL,0
vznm:
LD ({PV_RC}),HL
LD BC,{O_RC}
LD DE,{O_V}
CALL LB7_A7E6
LD HL,(0x1A)
LD (0x20),HL
CALL LB7_AC73
LD C,A
LD HL,(0x20)
LD A,H
OR L
LD HL,(0x18)
OR H
OR L
ADD A,0xFF
LD A,0
ADC A,A
LD ({PC_S9}),A
LD A,C
ADD A,A
LD ({PC_S9}+1),A
LD A,0
ADC A,A
LD ({PC_S9}+2),A
LD BC,{O_HY}
LD DE,{O_R}
CALL LB7_A7E6
LD HL,(0x18)
LD DE,({PV_D})
LD A,({PC_DN})
OR A
JP P,vzm1
OR A
SBC HL,DE
JR NC,vzmQ
XOR A
LD ({PC_TB}),A
INC A
LD ({PC_T}),A
LD A,3
LD ({R_F}),A
LD ({PC_ST}),A
LD A,({PC_DNZ})
OR A
JP P,vzm7
LD A,({PM_SX})
RLCA
AND 1
INC A
LD ({R_M1}),A
JR vzm9
vzm1:
EX DE,HL
OR A
SBC HL,DE
JR C,vzmQ
XOR A
LD ({PC_TB}),A
LD ({PC_T}),A
LD ({R_F}),A
LD ({PC_ST}),A
LD A,({PC_DNZ})
OR A
JP P,vzm7
LD A,({PM_SX})
ADD A,A
SBC A,A
ADD A,2
LD ({R_M1}),A
JR vzm9
vzmQ:
LD A,1
LD ({PC_TB}),A
LD A,({PM_SY})
ADD A,A
SBC A,A
AND 3
LD ({R_F}),A
LD ({PC_ST}),A
AND 1
LD ({PC_T}),A
vzm7:
LD A,({PM_SX})
LD HL,{PM_SY}
XOR (HL)
ADD A,A
SBC A,A
ADD A,2
LD ({R_M1}),A
XOR 3
vzm9:
LD ({R_M2}),A
LD HL,({PC_A9})
LD DE,({PC_S9})
OR A
SBC HL,DE
LD ({PC_NN}),HL
LD A,({PC_A9}+2)
LD C,A
LD HL,{PC_S9}+2
SBC A,(HL)
LD ({PC_NN}+2),A
LD HL,({PC_A9})
ADD HL,DE
LD ({PC_NN}+3),HL
LD A,C
LD HL,{PC_S9}+2
ADC A,(HL)
LD ({PC_NN}+5),A
'''
for _i in range(2):      # pct1: the two thresholds
    _m,_n=f'{R_M1}+{_i}',f'{PC_NN}+{3*_i}'
    _t+=(f"LD A,({PC_ST})\n" if _i==0 else "LD A,C\n")+f"""LD HL,{_m}
XOR (HL)
LD C,A
AND (HL)
ADD A,0xFF
LD HL,({_n})
LD A,L
ADC A,0xFF
LD A,H
ADC A,1
LD L,A
LD A,({_n}+2)
ADC A,0
LD H,A
SRA H
RR L
LD DE,({PCBX}+2)
ADD HL,DE
LD ({PCTW}+{2*_i}),HL
LD A,H
OR A
JP M,vztc0{_i}
JR NZ,vztc1{_i}
LD A,L
CP 193
JR C,vztc2{_i}
vztc1{_i}:
LD A,192
JR vztc2{_i}
vztc0{_i}:
XOR A
vztc2{_i}:
LD ({_v(0xB20F)}+{_i}),A
LD A,({PC_ST})
LD HL,{_m}
XOR (HL)
LD ({PC_ST}),A
"""
_t+=f'''LD A,({R_F})
LD C,A
AND 1
LD HL,{PM_INV}
XOR (HL)
LD HL,{PCINV}
XOR (HL)
LD (HL),A
LD HL,({PC_S9})
LD A,({PC_S9}+2)
OR H
OR L
JR NZ,vzy2
LD A,({R_M1})
LD HL,{R_M2}
XOR (HL)
JR NZ,vzy2
LD A,C
CP 3
JR NZ,vzy2
LD D,0
LD B,D
RET
vzy2:
LD A,({PCN_})
LD L,A
INC A
LD ({PCN_}),A
LD A,L
ADD A,A
ADD A,A
LD C,A
LD B,0
PUSH HL
LD HL,{PCTU}
ADD HL,BC
EX DE,HL
LD HL,{PCTW}
LD BC,4
LDI
LDI
LDI
LDI
POP HL
LD H,B
LD DE,{PCB_O}
ADD HL,DE
LD E,(HL)
LD D,B
LD HL,{PCB_}
ADD HL,DE
EX DE,HL
LD HL,{WR}
LD BC,24
'''+'LDI\n'*24+f'''LD D,B
RET
vzunit:
LD HL,{PM_NZ}
ADD HL,BC
LD A,(HL)
vzunit_a:
PUSH AF
LD DE,{O_CN}
CALL LB7_A7E6
POP DE
LD HL,(0x1A)
LD A,H
OR A
JR NZ,vzu8
OR L
RET NZ
LD A,D
RLCA
AND 1
RET
vzu8:
LD A,255
RET
vzoff:
LD BC,({PC_DN})
XOR C
LD DE,(0x19)
LD C,0
JP P,vzo1
XOR A
SUB E
LD E,A
LD A,0
SBC A,D
LD D,A
SBC A,A
LD C,A
vzo1:
LD A,E
CP 0x80
CCF
LD A,D
ADC A,L
LD L,A
LD A,C
ADC A,H
LD H,A
LD B,0
LD D,B
RET'''
O('B7',0xA3AA,0xA7E6,_t)


# ---- the planet engine's scratch (Elite's &10-&26 on the BBC) moved to pm_zsave, so PF_HOOK need not save
# and restore zero page: every routine PF_HOOK reaches is native (pc_circ, pms_core, pc_mul/pc_sq, the maths,
# pf_tilt), and these are all the zero page references among them
import re as _re
_ZS='LB7_B1CE'
def _rz(t):
    t=_re.sub(r'\(0x(1[0-9A-F]|2[0-6])\)',lambda m:f'({_ZS}+{int(m[1],16)-16})',t)
    return t.replace('LD HL,0x18\n',f'LD HL,{_ZS}+8\n')
for _k in (0xA956,0xA80A,0xA7E6,0xAC73,0xA3AA):
    _e,_tt=OV[('B7',_k)]; OV[('B7',_k)]=(_e,_rz(_tt))
_e,_tt=OV[('B7',0xB484)]
_sv='LD HL,0x10\nLD DE,LB7_B1CE\nLD BC,23\n'+'LDI\n'*23+'LD D,B'
_rs='LD HL,LB7_B1CE\nLD DE,0x10\nLD BC,23\n'+'LDI\n'*23
assert _tt.count(_sv)==1 and _tt.count(_rs)==1
OV[('B7',0xB484)]=(_e,_tt.replace(_sv,'LD B,0\nLD D,B').replace(_rs,''))

# ---- B7c TT54_C (twist the system seeds): QQ15 += 2 words; A, X, Y, C, Z, N as the 6502 leaves them
O('B7c',0x8604,0x8631,'''LD A,B
LD HL,(0x5E)
LD DE,(0x60)
LD BC,(0x62)
ADD HL,DE
ADD HL,BC
EX DE,HL
ADD HL,BC
ADD HL,DE
LD (0x5E),HL
ADD HL,DE
EX DE,HL
LD H,B
LD L,C
ADD HL,DE
LD (0x60),HL
ADD HL,DE
LD (0x62),HL
LD B,A
LD C,E
LD E,D
LD D,0
LD A,H
INC A
DEC A
RET
LB7c_860A:
LD HL,(0x5E)
LD DE,(0x60)
ADD HL,DE
LD (0x5E),DE
LD C,L
LD A,H
LD DE,(0x62)
LD (0x60),DE
ADD HL,DE
LD (0x62),HL
LD E,A
LD D,0
LD A,H
INC A
DEC A
RET''')
