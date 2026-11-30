# Native Z80 for the rest of the planet engine (map B7): pc_circ whole (gfx-merid.asm), with pc_rl, pc_unit,
# pc_off, pc_sgn inline.  Labels here are prefixed vz.  Exec'd after 30_planet.py and 31_planet2.py.
# B7 variables outside pc_circ that are read later: the record (wr, then its PCB slot), pc_tw/pc_tu, PC_N, pc_inv;
# the helpers (pms_core, pc_mul, pc_sq, pm_fdiv) keep their memory interfaces (pv, pm_P, zero page pm_p).
for _k in (0xA514,0xA3F8,0xA7A4,0xA94B,0xA96F,0xAA05,0xA7D6): OV.pop(('B7',_k),None)
_v=lambda a:_PRIV.get(a,f'LB7_{a:04X}')
for _a in (0xB523,0xB529,0xB52B,0xB52D,0xB52F,0xB535,0xB537,0xB539,0xB53B,0xB53D,0xB543,0xB545,0xB549,0xB54A,0xB54B,
           0xB1AD,0xB54E,0xB550,0xB551,0xB552,0xB553,0xB554,0xB555,0xB56B,0xB56C,0xB56D,0xB56E,0xB56F,0xB575,0xB577,
           0xB578,0xB57A,0xB57B,0xB57D,0xB57E,0xB580,0xB581,0xB589,0xB58A,0xB58B,0xB58D,0xB58E,0xB590,0xB594,0xB595,
           0xB597,0xB598,0xB59B,0xB5A0,0xB5A1,0xB5A2,0xB5A4,0xB5A6,0xB5A7,0xB5A9,0xB5AB,0xB5AD,0xB5AE,0xB5AF,0xB22B,
           0xB22D,0xB5B1,0xB5BD):
    if _a not in _PRIV: refs['B7'].add(_a)
PV,PV_HX,PV_HY,PV_D,PV_R,PV_CN,PV_RC,PV_R2,PV_DD=(_v(a) for a in (0xB523,0xB529,0xB52B,0xB52D,0xB52F,0xB535,0xB537,0xB539,0xB53B))
PM_SG,PM_NZ,PM_SX,PM_SY,PM_INV,PM_A32,PM_X2,PM_Y2=(_v(a) for a in (0xB53D,0xB543,0xB549,0xB54A,0xB54B,0xB1AD,0xB54E,0xB552))
PC_T,PC_DNZ,PC_DN,PC_TB,PC_ST,PC_A9,PC_S9,PC_NN=(_v(a) for a in (0xB56B,0xB56C,0xB56D,0xB56E,0xB56F,0xB575,0xB578,0xB57B))
WR=_v(0xB581)
R_K0,R_S0,R_L0,R_C0,R_F,R_M1,R_M2=(_v(0xB581+o) for o in (8,12,13,15,19,22,23))
PCB_O,PCN_,PCINV,PCBX,PCR,PCV,PCC,PCNEG,PCN,PCTW,PCTU,PCB_=(_v(a) for a in (0xB59B,0xB5A0,0xB5A1,0xB5A2,0xB5A6,0xB5A7,0xB5AD,0xB5AE,0xB5AF,0xB22B,0xB5B1,0xB5BD))
O_D,O_HX,O_HY,O_R,O_T,O_V,O_CN,O_RC=10,6,8,12,14,16,18,20

_t=f'''LD A,({PCN_})
CP 3
RET NC
LD HL,0x1D
LD (HL),0x70
LD L,0x1F
LD (HL),0x72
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
{'LD A,H' if _i==2 else ''}
{'LD (0x21),A' if _i==2 else ''}
SRL H
RR L
SRL H
RR L
{'LD A,L' if _i==2 else ''}
{'LD (0x20),A' if _i==2 else ''}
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
CALL pz_pmscore
LD BC,0
LD HL,({PCN})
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
CALL LB7_AD7C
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
LD A,({PM_NZ})
LD HL,({PV})
CALL vzunit
LD ({PV_HX}),A
LD A,({PM_NZ}+2)
LD HL,({PV}+2)
CALL vzunit
LD ({PV_HY}),A
LD IX,({PV_D})
LD A,({PV}+{O_HX})
LD C,A
CALL vm168
LD A,({PM_SX})
LD HL,({PCBX})
CALL vzoff
LD ({R_C0}),HL
LD A,({PV}+{O_HY})
LD C,A
CALL vm168
LD ({PM_Y2}+1),DE
LD A,({PM_SY})
LD HL,({PCBX}+2)
CALL vzoff
LD ({R_C0}+2),HL
LD BC,({PV_D})
CALL pc_abdfq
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
CALL LB7_AD7C
LD ({PV_R2}),HL
LD DE,({PV_DD})
OR A
SBC HL,DE
LD ({PV_RC}),HL
LD (0x10),HL
LD HL,({PV}+{O_T})
LD (0x14),HL
CALL LB7_AC45
LD HL,(0x18)
LD ({R_K0}),HL
LD HL,(0x1A)
LD ({R_K0}+2),HL
LD (0x20),HL
CALL LB7_ADB5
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
LD (LB7_B566),A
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
LD (LB7_B566),A
INC H
INC H
LD H,(HL)
LD L,A
ADD HL,DE
LD A,0
ADC A,A
LD C,A
LD A,({PM_Y2}+2)
LD B,A
LD A,({PM_Y2}+1)
LD D,A
LD E,0
CALL pz_zfas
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
XOR A
LD DE,(pzv_vs)
LD BC,(pzv_vs+2)
CALL pz_zfuu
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
LD HL,({PV}+{O_RC})
LD (0x10),HL
LD A,L
LD HL,({PV}+{O_V})
LD (0x14),HL
LD C,L
CALL pc_aafdq
LD HL,(0x1A)
LD (0x20),HL
CALL LB7_ADB5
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
LD A,({PV}+{O_HY})
LD C,A
LD A,({PCR})
CALL LB7_AD7C
LD A,({PCR})
LD (0x1E),A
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
LD ({_v(0xB595)}+{_i}),A
"""
_t+=f'''LD A,C
LD ({PC_ST}),A
LD A,({R_F})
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
LD HL,{PCN_}
LD A,(HL)
INC (HL)
LD C,A
LD HL,{PCB_O}
ADD HL,BC
LD E,(HL)
LD D,B
LD HL,{PCB_}
ADD HL,DE
EX DE,HL
LD HL,{WR}
LD BC,28
'''+'LDI\n'*24+f'''ASSERT HIGH({PCTU})==HIGH({PCTU}+11)
ADD A,A
ADD A,A
ADD A,LOW({PCTU})
LD E,A
LD D,HIGH({PCTU})
LD HL,{PCTW}
LDI
LDI
LDI
LDI
LD D,B
RET
vzunit:
PUSH AF
LD (0x10),HL
LD A,L
LD HL,({PV_CN})
LD (0x14),HL
LD C,L
CALL pc_aafdq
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
LD C,A
LD A,({PC_DN})
XOR C
JP M,vzo1
RL E
LD E,D
LD D,B
ADC HL,DE
RET
vzo1:
LD A,0x80
SUB E
LD A,B
SBC A,D
LD E,A
SBC A,A
LD D,A
ADD HL,DE
LD D,B
RET
vm168:
LD A,IXL
LD E,A
SUB C
JR NC,vm1a
NEG
vm1a:
LD L,A
LD A,E
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
CP (HL)
INC D
INC D
INC H
INC H
LD A,(DE)
SBC A,(HL)
LD IYL,A
LD A,IXH
LD E,A
SUB C
JR NC,vm1b
NEG
vm1b:
LD L,A
LD A,E
ADD A,C
LD E,A
LD A,HIGH(LM_7000)
LD H,A
ADC A,0
LD D,A
LD A,(DE)
SUB (HL)
LD C,A
INC D
INC D
INC H
INC H
LD A,(DE)
SBC A,(HL)
LD D,A
LD A,IYL
ADD A,C
LD E,A
RET NC
INC D
RET'''
O('B7',0xA500,0xAA87,_t+'\n'+_PMS)   # pc_circ through pms_stp (pms_core is in line upstream: native here)


# ---- the planet engine's scratch (Elite's &10-&26 on the BBC) moved to pm_zsave, so PF_HOOK need not save
# and restore zero page: every routine PF_HOOK reaches is native (pc_circ, pms_core, pc_mul/pc_sq, the maths,
# pf_tilt), and these are all the zero page references among them
import re as _re
_ZS='pzv_zs'      # (upstream's pm_zsave is now 4 bytes, PF_HOOK's own: the engine's scratch is private)
def _rz(t):
    t=_re.sub(r'\(0x(1[0-9A-F]|2[0-6])\)',lambda m:f'({_ZS}+{int(m[1],16)-16})',t)
    return t.replace('LD HL,0x18\n',f'LD HL,{_ZS}+8\n')
# (rebase: pc_circ is compiled from the new 6502, which keeps its scratch in zero page as the BBC does: the native
# maths it calls stay on zero page too; _rz is not applied)

# (PF_HOOK: compiled from the new 6502, see 31)

# ---- B7c TT54_C (twist the system seeds): QQ15 += 2 words; A, X, Y, C, Z, N as the 6502 leaves them
O('B7c',0x86EB,0x8718,'''LD A,B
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
LB7c_86F1:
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

# (PF_HOOK's pfh3: the native pc_circ stores the BBC's quarter-square pages in pm_ql+1/pm_qh+1 itself)
