# Native Z80 for B4 lighting (gfx-light-4.asm): lv_ll, lv_rot and lv_mul (BD44-BE68).
# lv_mul's 7-bit x 16-bit shift-and-add becomes two quarter-square products: (m*|u|)>>8 = m*uhi + hi(m*ulo).
# The lv_* workspace (&BE6A-&BE81) is B4 data, not compared state; only LVL/LVH/lv_k2 persist.
for _a in (0xBE44,0xBE45,0xBE46,0xBE47,0xBE48,0xBE49,0xBE62): refs['B4'].add(_a)
refs['M'].add(0x22C7); refs['M'].add(0x22C6); refs['M'].add(0x22C5)
# lv_ll: LLT(X) = (LVH(X) ASR 1) + (ASR 3) + (ASR 6), computed (a 256-byte table, dzllt, was 9 NOPs a value
# faster: ~27 NOPs/it for 229 bytes).  X ends &FF, A the last value.
O('B4',0xBD26,0xBE4A,f'''LD A,(LB4_BE49)
SRA A
LD L,A
SRA A
SRA A
LD H,A
SRA A
SRA A
SRA A
ADD A,H
ADD A,L
LD (LM_22C7),A
LD A,(LB4_BE48)
SRA A
LD L,A
SRA A
SRA A
LD H,A
SRA A
SRA A
SRA A
ADD A,H
ADD A,L
LD (LM_22C6),A
LD A,(LB4_BE47)
SRA A
LD L,A
SRA A
SRA A
LD H,A
SRA A
SRA A
SRA A
ADD A,H
ADD A,L
LD (LM_22C5),A
LD BC,0x00FF
LD D,B
RET
; (speed) lv_rot's only caller (54_b4y's B4:BBC3) went on to lv_ll by JP after the CALL: it jumps here, and both exits
; go to lv_ll (no CALL/RET: 5 NOPs)
LB4_BD52:
LD A,(0x86)
LD HL,0x42
OR (HL)
AND 0x7F
JP Z,LB4_BD26
LD A,(LB4_BE44)
LD L,A
LD A,(LB4_BE47)
LD H,A
LD A,(0x86)
XOR 0x80
CALL bzlvm
LD A,(LB4_BE45)
ADD A,L
LD L,A
LD A,(LB4_BE48)
ADC A,H
LD H,A
; (speed) the middle value waits in DE (bzlvm keeps the main DE: its products are in the shadow set), not in BE62
LD D,H
LD E,L
LD A,(0x42)
CALL bzlvm
LD A,(LB4_BE46)
ADD A,L
LD (LB4_BE46),A
LD L,A
LD A,(LB4_BE49)
ADC A,H
LD (LB4_BE49),A
LD H,A
LD A,(0x42)
XOR 0x80
CALL bzlvm
LD A,E
ADD A,L
LD (LB4_BE45),A
LD L,A
LD A,D
ADC A,H
LD (LB4_BE48),A
LD H,A
LD A,(0x86)
CALL bzlvm
LD A,(LB4_BE44)
ADD A,L
LD (LB4_BE44),A
LD A,(LB4_BE47)
ADC A,H
LD (LB4_BE47),A
JP LB4_BD26
bzlvm:
LD B,A
XOR H
LD C,A
BIT 7,H
JR Z,bzlv1
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
bzlv1:
LD A,B
AND 0x7F
JR Z,bzlvz
EXX
LD C,A
EXX
LD A,H
EXX
; (speed, parity round) m * u_hi from the stardust's symmetric table (mzTL: m = |ALPHA| or |BETA| <= 63, u_hi <= 128,
; so m + u_hi <= 191 and u_hi - m >= -63): no 9-bit index, 9 NOPs a product less than m8
LD E,A
ADD A,C
LD L,A
LD H,HIGH(mzTL)
LD A,E
SUB C
LD E,A
LD D,H
LD A,(HL)
EX DE,HL
SUB (HL)
LD B,A
INC H
INC D
LD A,(DE)
SBC A,(HL)
EXX
LD H,A
LD A,L
EXX
{m8('')}
ADD A,B
EXX
LD L,A
JR NC,bzlv2
INC H
bzlv2:
BIT 7,C
RET Z
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
RET
bzlvz:
LD H,A
LD L,A
RET
'''+_MVBODY)
if ('B4',0xBD26) not in OV:     # lighting compiled: the MVEIT body moves into MVEIT's own override
    _e,_tt=OV[('B4',0xB59D)]; OV[('B4',0xB59D)]=(_e,_tt+'\n'+_MVBODY)
