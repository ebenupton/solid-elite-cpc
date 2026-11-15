# Native Z80 for B4 lighting (gfx-light-4.asm): lv_ll, lv_rot and lv_mul (BD44-BE68).
# lv_mul's 7-bit x 16-bit shift-and-add becomes two quarter-square products: (m*|u|)>>8 = m*uhi + hi(m*ulo).
# The lv_* workspace (&BE6A-&BE81) is B4 data, not compared state; only LVL/LVH/lv_k2 persist.
for _a in (0xBE62,0xBE63,0xBE64,0xBE65,0xBE66,0xBE67,0xBE80): refs['B4'].add(_a)
refs['M'].add(0x2298)
O('B4',0xBD44,0xBE68,f'''LD HL,LB4_BE67
LD IX,LM_2298
LD C,2
bzll1:
LD A,(HL)
SRA A
LD B,A
SRA A
SRA A
LD D,A
SRA A
SRA A
SRA A
ADD A,D
ADD A,B
LD (IX+0),A
DEC HL
DEC IX
DEC C
JP P,bzll1
LD B,0
LD D,0
RET
LB4_BD70:
LD A,(0x86)
LD HL,0x42
OR (HL)
AND 0x7F
RET Z
LD A,(LB4_BE62)
LD L,A
LD A,(LB4_BE65)
LD H,A
LD A,(0x86)
XOR 0x80
CALL bzlvm
LD A,(LB4_BE63)
ADD A,L
LD L,A
LD A,(LB4_BE66)
ADC A,H
LD H,A
LD (LB4_BE80),HL
LD A,(0x42)
CALL bzlvm
LD A,(LB4_BE64)
ADD A,L
LD (LB4_BE64),A
LD L,A
LD A,(LB4_BE67)
ADC A,H
LD (LB4_BE67),A
LD H,A
LD A,(0x42)
XOR 0x80
CALL bzlvm
LD A,(LB4_BE80)
ADD A,L
LD (LB4_BE63),A
LD L,A
LD A,(LB4_BE80+1)
ADC A,H
LD (LB4_BE66),A
LD H,A
LD A,(0x86)
CALL bzlvm
LD A,(LB4_BE62)
ADD A,L
LD (LB4_BE62),A
LD A,(LB4_BE65)
ADC A,H
LD (LB4_BE65),A
LD C,H
LD B,0
LD D,0
RET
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
LD A,L
EXX
{m8('')}
LD B,A
EXX
LD A,H
EXX
{m8('LD IYL,A')}
LD H,A
LD A,IYL
ADD A,B
LD L,A
JR NC,bzlv2
INC H
bzlv2:
PUSH HL
EXX
POP HL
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
