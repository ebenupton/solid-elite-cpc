# Native Z80 for B4 lighting (gfx-light-4.asm): lv_ll, lv_rot and lv_mul (BD44-BE68).
# lv_mul's 7-bit x 16-bit shift-and-add becomes two quarter-square products: (m*|u|)>>8 = m*uhi + hi(m*ulo).
# The lv_* workspace (&BE6A-&BE81) is B4 data, not compared state; only LVL/LVH/lv_k2 persist.
for _a in (0xBE44,0xBE45,0xBE46,0xBE47,0xBE48,0xBE49,0xBE62): refs['B4'].add(_a)
refs['M'].add(0x22C7); refs['M'].add(0x22C6); refs['M'].add(0x22C5)
# lv_ll: LLT(X) = (LVH(X) ASR 1) + (ASR 3) + (ASR 6), by a 256-byte table (dzllt).  X ends &FF, A the last value.
_dzllt='dzllt:\n'+''.join('DB '+','.join(str(v) for v in [0, 0, 1, 1, 2, 2, 3, 3, 5, 5, 6, 6, 7, 7, 8, 8, 10, 10, 11, 11, 12, 12, 13, 13, 15, 15, 16, 16, 17, 17, 18, 18, 20, 20, 21, 21, 22, 22, 23, 23, 25, 25, 26, 26, 27, 27, 28, 28, 30, 30, 31, 31, 32, 32, 33, 33, 35, 35, 36, 36, 37, 37, 38, 38, 41, 41, 42, 42, 43, 43, 44, 44, 46, 46, 47, 47, 48, 48, 49, 49, 51, 51, 52, 52, 53, 53, 54, 54, 56, 56, 57, 57, 58, 58, 59, 59, 61, 61, 62, 62, 63, 63, 64, 64, 66, 66, 67, 67, 68, 68, 69, 69, 71, 71, 72, 72, 73, 73, 74, 74, 76, 76, 77, 77, 78, 78, 79, 79, 174, 174, 175, 175, 176, 176, 177, 177, 179, 179, 180, 180, 181, 181, 182, 182, 184, 184, 185, 185, 186, 186, 187, 187, 189, 189, 190, 190, 191, 191, 192, 192, 194, 194, 195, 195, 196, 196, 197, 197, 199, 199, 200, 200, 201, 201, 202, 202, 204, 204, 205, 205, 206, 206, 207, 207, 209, 209, 210, 210, 211, 211, 212, 212, 215, 215, 216, 216, 217, 217, 218, 218, 220, 220, 221, 221, 222, 222, 223, 223, 225, 225, 226, 226, 227, 227, 228, 228, 230, 230, 231, 231, 232, 232, 233, 233, 235, 235, 236, 236, 237, 237, 238, 238, 240, 240, 241, 241, 242, 242, 243, 243, 245, 245, 246, 246, 247, 247, 248, 248, 250, 250, 251, 251, 252, 252, 253, 253][i:i+16])+'\n' for i in range(0,256,16))
O('B4',0xBD26,0xBE4A,f'''LD DE,dzllt
LD A,(LB4_BE49)
ADD A,E
LD L,A
ADC A,D
SUB L
LD H,A
LD A,(HL)
LD (LM_22C7),A
LD A,(LB4_BE48)
ADD A,E
LD L,A
ADC A,D
SUB L
LD H,A
LD A,(HL)
LD (LM_22C6),A
LD A,(LB4_BE47)
ADD A,E
LD L,A
ADC A,D
SUB L
LD H,A
LD A,(HL)
LD (LM_22C5),A
LD BC,0x00FF
LD D,B
RET
LB4_BD52:
LD A,(0x86)
LD HL,0x42
OR (HL)
AND 0x7F
RET Z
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
LD (LB4_BE44),HL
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
LD A,(LB4_BE44)
ADD A,L
LD (LB4_BE45),A
LD L,A
LD A,(LB4_BE44+1)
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
LD A,H
EXX
{m8('LD B,A')}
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
'''+_MVBODY+chr(10)+_dzllt)
if ('B4',0xBD26) not in OV:     # lighting compiled: the MVEIT body moves into MVEIT's own override
    _e,_tt=OV[('B4',0xB59D)]; OV[('B4',0xB59D)]=(_e,_tt+'\n'+_MVBODY+chr(10)+_dzllt)
