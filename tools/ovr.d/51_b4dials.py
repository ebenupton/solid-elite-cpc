# Native Z80 for B4: the dashboard dials (DIALS, DIL, DIL2, DSEG, PZW; ADDK only for its T/T1 side effects).
# DSEG writes the CPC screen directly (bzcpc from 50_b4.py: BBC SC/SCH + line -> CPC address); SC/SCH are kept
# in BBC layout as the 6502 leaves them.  The DILQ/DILC caches (&8F8F, &8F9F) stay where they are.
# The d* workspace (&0CAD-&0CC4) is not in the compared state; it is written only where read again.
for _a in (0x8D0B,0x8D12,0x8D19,0x8F8F,0x8F9F): refs['B4'].add(_a)
refs['M'].add(0x2F19)
def _sh3(src): return f'LD A,({src})\nSRL A\nSRL A\nSRL A\nCALL bzqdil\n'
_DIALS='''LD A,4
CALL zacc_tsb
LD HL,0x71A0
LD (0x0A),HL
LD C,0x3F
CALL bzqpzw
LD (0x56),A
LD A,C
LD (0x57),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,14
LD (6),A
LD A,28
LD (0x0CC0),A
LD A,(117)
CALL bzqdil
XOR A
LD (0x7A),A
LD (0x0C),A
LD A,8
LD (0x7B),A
LD A,(71)
SRL A
SRL A
LD HL,72
OR (HL)
XOR 0x80
LD (6),A
AND 0x80
LD (0x7C),A
LD A,(71)
SRL A
LD B,A
LD A,(72)
OR A
LD A,15
JP M,bzqdr1
SUB B
JR bzqdr2
bzqdr1:
ADD A,B
bzqdr2:
LD B,0
CALL bzqdil2
LD A,(67)
OR A
LD A,(0x42)
JR Z,bzqdr3
DEC A
bzqdr3:
LD (6),A
AND 0x80
LD (0x7C),A
LD A,(67)
OR A
JR Z,bzqdp1
ADD A,A
DEC A
bzqdp1:
LD B,A
LD A,(0x42)
OR A
LD A,15
JP M,bzqdp2
ADD A,B
JR bzqdp3
bzqdp2:
SUB B
bzqdp3:
LD B,0
CALL bzqdil2
LD C,0x23
CALL bzqpzw
LD (0x57),A
LD A,C
LD (0x56),A
LD A,E
LD (0x0CBF),A
XOR A
LD (0x0CBE),A
LD A,3
LD (6),A
LD A,6
LD (0x0CC0),A
XOR A
LD (0x4A),A
LD (0x4B),A
LD (0x4C),A
LD (0x4D),A
LD HL,0x0CC1
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
LD A,(0xD7)
SRL A
SRL A
LD HL,0x4D
LD B,4
bzqen1:
SUB 16
JR C,bzqen2
LD (HL),16
DEC L
DJNZ bzqen1
JR bzqen3
bzqen2:
ADD A,16
LD (HL),A
bzqen3:
LD (0x79),A
LD A,(0xD7)
SRL A
LD HL,0x0CC4
LD B,4
bzqen4:
SUB 32
JR C,bzqen5
LD (HL),32
DEC L
DJNZ bzqen4
JR bzqen6
bzqen5:
ADD A,32
LD (HL),A
bzqen6:
LD B,0
LD E,B
bzqdl9l:
LD A,E
LD (0x0C),A
ADD A,0xC1
LD L,A
LD H,0x0C
LD A,(HL)
CALL bzqdil
LD A,(0x0C)
INC A
LD E,A
CP 4
JR NZ,bzqdl9l
LD HL,0x7020
LD (0x0A),HL
'''+_sh3(0xD5)+_sh3(0xD6)+'''LD A,0x0F
LD (0x56),A
LD (0x57),A
LD A,2
LD (0x0CBE),A
LD (0x0CBF),A
LD A,(0x0C41)
SRL A
CALL bzqdil
LD C,0x3F
CALL bzqpzw
LD (0x56),A
LD A,C
LD (0x57),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,11
LD (6),A
LD A,22
LD (0x0CC0),A
'''+_sh3(0x0874)+_sh3(0x0879)+'''LD A,240
LD (6),A
LD (0x0CC0),A
LD A,0x0F
LD (0x56),A
LD (0x57),A
LD A,3
LD (0x0CBE),A
LD (0x0CBF),A
'''+_sh3(0x0C21)+'''LD A,4
CALL zacc_trb
@J  LB4_9997
bzqpzw:
LD A,(0x84)
AND 8
LD HL,LM_2F19
AND (HL)
LD E,4
LD A,3
RET Z
LD E,5
LD A,0x0C
RET
bzqdxi:
LD HL,(0x0A)
LD A,H
AND 0x0E
RRCA
BIT 7,L
JR Z,bzqdxi1
OR 8
bzqdxi1:
LD C,A
LD B,0
RET
bzqdil:
CP 33
JR C,bzqdl0
LD A,32
bzqdl0:
LD (0x0CB0),A
LD D,A
CALL bzqdxi
LD A,(0x0CC0)
LD B,A
LD A,D
CP B
LD A,(0x0CBE)
JR NC,bzqdl2
LD A,(0x0CBF)
bzqdl2:
LD B,0
LD HL,LB4_8F9F
ADD HL,BC
CP (HL)
JR Z,bzqdl3
LD (HL),A
XOR A
LD (0x0CAD),A
LD A,8
LD (0x0CAE),A
JR bzqdl4
bzqdl3:
LD HL,LB4_8F8F
ADD HL,BC
LD A,(HL)
CP D
JR Z,bzqdl9
LD E,A
JR C,bzqdq1
ADD A,3
RRCA
RRCA
AND 0x3F
LD (0x0CAE),A
LD A,D
RRCA
RRCA
AND 0x3F
LD (0x0CAD),A
JR bzqdl4
bzqdq1:
RRCA
RRCA
AND 0x3F
LD (0x0CAD),A
LD A,D
ADD A,3
RRCA
RRCA
AND 0x3F
LD (0x0CAE),A
bzqdl4:
LD HL,LB4_8F8F
ADD HL,BC
LD (HL),D
XOR A
LD (0x0CAF),A
LD A,2
LD (0x0CB1),A
LD A,3
LD (0x0CB2),A
LD HL,LB4_8F9F
ADD HL,BC
LD E,(HL)
CALL bzqdseg
bzqdl9:
LD HL,0x0B
INC (HL)
INC (HL)
LD B,0
LD D,0
OR A
RET
bzqdil2:
CP 31
JR C,bzqd20
LD A,30
bzqd20:
LD (0x0CAF),A
LD D,A
ADD A,2
LD (0x0CB0),A
CALL bzqdxi
LD HL,LB4_8F8F
ADD HL,BC
LD A,(HL)
CP 0xFF
JR Z,bzqd23
CP D
JR Z,bzqd29
JR C,bzqd21
ADD A,5
RRCA
RRCA
AND 0x3F
LD (0x0CAE),A
LD A,D
RRCA
RRCA
AND 0x3F
LD (0x0CAD),A
JR bzqd24
bzqd21:
RRCA
RRCA
AND 0x3F
LD (0x0CAD),A
LD A,D
ADD A,5
RRCA
RRCA
AND 0x3F
LD (0x0CAE),A
JR bzqd24
bzqd23:
XOR A
LD (0x0CAD),A
LD A,8
LD (0x0CAE),A
bzqd24:
LD (HL),D
LD A,1
LD (0x0CB1),A
LD A,5
LD (0x0CB2),A
LD E,6
CALL bzqdseg
bzqd29:
LD HL,0x0B
INC (HL)
INC (HL)
LD B,0
LD D,0
SCF
RET
bzqdseg:
LD A,E
LD (0x0CBC),A
LD D,0
LD HL,LB4_8D0B
ADD HL,DE
LD A,(HL)
LD IXL,A
LD HL,LB4_8D12
ADD HL,DE
LD A,(HL)
LD IXH,A
LD A,(0x0CB0)
LD B,A
AND 3
LD E,A
LD HL,LB4_8D19
ADD HL,DE
LD A,(HL)
LD IYL,A
LD A,B
RRCA
RRCA
AND 0x3F
LD IYH,A
LD A,(0x0CAF)
LD B,A
AND 3
LD E,A
LD HL,LB4_8D19
ADD HL,DE
LD A,(HL)
CPL
LD (0x0CB9),A
LD A,B
RRCA
RRCA
AND 0x3F
LD (0x0CB8),A
LD HL,(0x0A)
LD A,(0x0CB1)
CALL bzqcpd
LD A,(0x0CAD)
LD C,A
ADD A,L
LD L,A
bzqdsl:
LD A,(0x0CAE)
LD B,A
LD A,C
CP B
JR NC,bzqds9
LD A,IYH
CP C
LD A,0xFF
JR Z,bzqdsq
JR NC,bzqdsb
XOR A
JR bzqdsb
bzqdsq:
LD A,IYL
bzqdsb:
LD B,A
LD A,(0x0CB8)
CP C
JR C,bzqdsk
LD A,0
JR NZ,bzqdsk0
LD A,(0x0CB9)
AND B
bzqdsk0:
LD B,A
bzqdsk:
LD A,B
AND IXL
LD D,A
LD A,B
AND IXH
XOR D
LD E,A
LD A,(0x0CB2)
LD B,A
LD A,(0x0CB1)
RRCA
LD A,D
JR NC,bzqdsw0
XOR E
bzqdsw0:
PUSH HL
bzqdsw:
LD (HL),A
XOR E
LD D,A
LD A,H
ADD A,8
LD H,A
LD A,D
DJNZ bzqdsw
POP HL
INC L
INC C
JR bzqdsl
bzqds9:
LD A,(0x0CAD)
CP C
JR NC,bzqdsn
LD A,C
DEC A
ADD A,A
ADD A,A
ADD A,A
LD E,A
LD A,(0x0CB1)
OR E
LD E,A
LD A,(0x0CB2)
ADD A,E
LD E,A
JR bzqdsx
bzqdsn:
LD A,(0x0CBC)
LD E,A
bzqdsx:
LD B,0
LD D,0
RET
bzqcpd:
ADD A,A
ADD A,A
ADD A,A
LD B,A
LD A,H
RRCA
RRCA
RRCA
LD H,A
AND 0x1F
ADD A,0x38
ADD A,B
LD B,A
LD A,L
RRCA
RRCA
RRCA
AND 0x1F
LD L,A
LD A,H
AND 0xE0
OR L
LD L,A
LD H,B
LD B,0
RET'''
O('B4',0x8D1D,0x8F8F,_DIALS)
O('B4',0x8FAF,0x9061,'RET')
