# Native Z80 for B4: the dashboard dials (DIALS, DIL, DIL2, DSEG, PZW; ADDK only for its T/T1 side effects).
# DSEG writes the CPC screen directly (bzcpc from 50_b4.py: BBC SC/SCH + line -> CPC address); SC/SCH are kept
# in BBC layout as the 6502 leaves them.  The DILQ/DILC caches (&8F8F, &8F9F) stay where they are.
# The d* workspace (&0CAD-&0CC4) is not in the compared state; it is written only where read again.
for _a in (0x8D0B,0x8D12,0x8D19,0x8F8F,0x8F9F): refs['B4'].add(_a)
refs['M'].add(0x2F19)
def _sh3(src): return f'LD A,({src})\nSRL A\nSRL A\nSRL A\nCALL bzqdil\n'
# DIALS: each dial's index into the DILQ/DILC caches is fixed by its position (SC), so the per-dial check of
# an unchanged dial is a colour select and two compares; SC, K, T1, R, S, T end as the 6502 leaves them.
_DIALS='''LD A,4
CALL zacc_tsb
LD C,0x3F
CALL bzqpzw
LD A,(117)
CP 33
JR C,czCQk4
LD A,32
czCQk4:
LD D,A
CP 28
LD A,1
JR C,czCQl3
LD A,E
czCQl3:
LD HL,LB4_8F9F+8
CP (HL)
JR NZ,czCQc2
LD A,(LB4_8F8F+8)
CP D
JR Z,czCQn1
czCQc2:
LD HL,29088
LD (0x0A),HL
LD A,28
LD (0x0CC0),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn1:
LD A,(71)
SRL A
LD B,A
LD A,(72)
OR A
LD A,15
JP M,czCQdr1
SUB B
JR czCQdr2
czCQdr1:
ADD A,B
czCQdr2:
LD B,0
CP 31
JR C,czCQk6
LD A,30
czCQk6:
LD D,A
LD A,(LB4_8F8F+9)
CP D
JR Z,czCQn5
LD HL,29600
LD (0x0A),HL
LD A,D
CALL bzqdil2
czCQn5:
LD A,(67)
OR A
LD A,(0x42)
JR Z,czCQdr3
DEC A
czCQdr3:
AND 0x80
LD (0x7C),A
LD A,(67)
OR A
JR Z,czCQdp1
ADD A,A
DEC A
czCQdp1:
LD B,A
LD A,(0x42)
OR A
LD A,15
JP M,czCQdp2
ADD A,B
JR czCQdp3
czCQdp2:
SUB B
czCQdp3:
LD B,0
CP 31
JR C,czCQk8
LD A,30
czCQk8:
LD D,A
LD A,(LB4_8F8F+10)
CP D
JR Z,czCQn7
LD HL,30112
LD (0x0A),HL
LD A,D
CALL bzqdil2
czCQn7:
LD C,0x23
CALL bzqpzw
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
czCQen1:
SUB 16
JR C,czCQen2
LD (HL),16
DEC L
DJNZ czCQen1
JR czCQen3
czCQen2:
ADD A,16
LD (HL),A
czCQen3:
LD (0x79),A
LD A,(0xD7)
SRL A
LD HL,0x0CC4
LD B,4
czCQen4:
SUB 32
JR C,czCQen5
LD (HL),32
DEC L
DJNZ czCQen4
JR czCQen6
czCQen5:
ADD A,32
LD (HL),A
czCQen6:
LD B,0
LD A,(0x0CC1)
CP 33
JR C,czCQk12
LD A,32
czCQk12:
LD D,A
CP 6
LD A,E
JR C,czCQl11
LD A,0
czCQl11:
LD HL,LB4_8F9F+11
CP (HL)
JR NZ,czCQc10
LD A,(LB4_8F8F+11)
CP D
JR Z,czCQn9
czCQc10:
LD HL,30624
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn9:
LD A,(0x0CC2)
CP 33
JR C,czCQk16
LD A,32
czCQk16:
LD D,A
CP 6
LD A,E
JR C,czCQl15
LD A,0
czCQl15:
LD HL,LB4_8F9F+12
CP (HL)
JR NZ,czCQc14
LD A,(LB4_8F8F+12)
CP D
JR Z,czCQn13
czCQc14:
LD HL,31136
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn13:
LD A,(0x0CC3)
CP 33
JR C,czCQk20
LD A,32
czCQk20:
LD D,A
CP 6
LD A,E
JR C,czCQl19
LD A,0
czCQl19:
LD HL,LB4_8F9F+13
CP (HL)
JR NZ,czCQc18
LD A,(LB4_8F8F+13)
CP D
JR Z,czCQn17
czCQc18:
LD HL,31648
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn17:
LD A,(0x0CC4)
CP 33
JR C,czCQk24
LD A,32
czCQk24:
LD D,A
CP 6
LD A,E
JR C,czCQl23
LD A,0
czCQl23:
LD HL,LB4_8F9F+14
CP (HL)
JR NZ,czCQc22
LD A,(LB4_8F8F+14)
CP D
JR Z,czCQn21
czCQc22:
LD HL,32160
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn21:
LD A,(213)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk28
LD A,32
czCQk28:
LD D,A
CP 6
LD A,E
JR C,czCQl27
LD A,0
czCQl27:
LD HL,LB4_8F9F+0
CP (HL)
JR NZ,czCQc26
LD A,(LB4_8F8F+0)
CP D
JR Z,czCQn25
czCQc26:
LD HL,28704
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn25:
LD A,(214)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk32
LD A,32
czCQk32:
LD D,A
CP 6
LD A,E
JR C,czCQl31
LD A,0
czCQl31:
LD HL,LB4_8F9F+1
CP (HL)
JR NZ,czCQc30
LD A,(LB4_8F8F+1)
CP D
JR Z,czCQn29
czCQc30:
LD HL,29216
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,0
LD (0x0CBE),A
LD A,E
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn29:
LD A,(0x0C41)
SRL A
CP 33
JR C,czCQk36
LD A,32
czCQk36:
LD D,A
LD A,2
LD HL,LB4_8F9F+2
CP (HL)
JR NZ,czCQc34
LD A,(LB4_8F8F+2)
CP D
JR Z,czCQn33
czCQc34:
LD HL,29728
LD (0x0A),HL
LD A,6
LD (0x0CC0),A
LD A,2
LD (0x0CBE),A
LD A,2
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn33:
LD C,0x3F
CALL bzqpzw
LD A,(2164)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk40
LD A,32
czCQk40:
LD D,A
CP 22
LD A,1
JR C,czCQl39
LD A,E
czCQl39:
LD HL,LB4_8F9F+3
CP (HL)
JR NZ,czCQc38
LD A,(LB4_8F8F+3)
CP D
JR Z,czCQn37
czCQc38:
LD HL,30240
LD (0x0A),HL
LD A,22
LD (0x0CC0),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn37:
LD A,(2169)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk44
LD A,32
czCQk44:
LD D,A
CP 22
LD A,1
JR C,czCQl43
LD A,E
czCQl43:
LD HL,LB4_8F9F+4
CP (HL)
JR NZ,czCQc42
LD A,(LB4_8F8F+4)
CP D
JR Z,czCQn41
czCQc42:
LD HL,30752
LD (0x0A),HL
LD A,22
LD (0x0CC0),A
LD A,E
LD (0x0CBE),A
LD A,1
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn41:
LD A,(3105)
SRL A
SRL A
SRL A
CP 33
JR C,czCQk48
LD A,32
czCQk48:
LD D,A
LD A,3
LD HL,LB4_8F9F+5
CP (HL)
JR NZ,czCQc46
LD A,(LB4_8F8F+5)
CP D
JR Z,czCQn45
czCQc46:
LD HL,31264
LD (0x0A),HL
LD A,240
LD (0x0CC0),A
LD A,3
LD (0x0CBE),A
LD A,3
LD (0x0CBF),A
LD A,D
PUSH DE
CALL bzqdil
POP DE
czCQn45:
LD HL,0x7C20
LD (0x0A),HL
LD A,0x0F
LD (0x56),A
LD (0x57),A
LD A,240
LD (6),A
XOR A
LD (0x7A),A
LD A,8
LD (0x7B),A
LD BC,5
LD D,B
LD A,4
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

# COMPAS: the compass dot is XORed away (DOT) and drawn again (SP2's JMP DOT) every frame.  The first DOT is
# deferred: when the dot it would erase is the one cached from the last real draw and the new dot is the same,
# both XORs cancel and only DOT's leftovers are produced (X1 Y1 COL from the triple, SC/SCH X Y AF cached).
# Otherwise the old dot is drawn first (COMX/COMY/COMC briefly put back), then the new one, and the cache updated.
# DOT's X1/Y1 writes before the compass sums are dead (TAS2 rewrites XX15), so the deferral is invisible.
O('B4',0x9997,0x99A5,"@J  czCYcomp")
O('B4',0x99F7,0x99FA,'''LD A,(czCYcfl)
OR A
JR Z,czCYd2
LD HL,(0x0C82)
LD DE,(czCYcxy)
OR A
SBC HL,DE
JR NZ,czCYd1
LD A,(0x2F00)
LD HL,czCYccc
CP (HL)
JR NZ,czCYd1
LD (0x11),A
LD B,A
LD A,(0x0C82)
LD (0x4A),A
LD A,B
CP 0x0F
LD A,(0x0C83)
JR NZ,czCYd0
DEC A
czCYd0:
LD (0x4B),A
LD HL,(czCYcsc)
LD (0x0A),HL
LD A,(czCYcvc)
LD C,A
LD A,(czCYcve)
LD E,A
LD B,0
LD D,B
LD HL,(czCYcaf)
PUSH HL
POP AF
RET
czCYd1:
LD HL,(0x0C82)
PUSH HL
LD A,(0x2F00)
PUSH AF
LD HL,(czCYcxy)
LD (0x0C82),HL
LD A,(czCYccc)
LD (0x2F00),A
LD B,0
LD D,0
@C LB4_89CB
POP AF
LD (0x2F00),A
POP HL
LD (0x0C82),HL
czCYd2:
LD B,0
LD D,0
@C LB4_89CB
PUSH AF
LD A,C
LD (czCYcvc),A
LD A,E
LD (czCYcve),A
POP HL
LD (czCYcaf),HL
PUSH HL
LD HL,(0x0A)
LD (czCYcsc),HL
LD HL,(0x0C82)
LD (czCYcxy),HL
LD A,(0x2F00)
LD (czCYccc),A
LD B,0
LD D,0
POP AF
RET
czCYcomp:
LD HL,(0x0C82)
LD DE,(czCYcxy)
OR A
SBC HL,DE
JR NZ,czCYc1
LD A,(0x2F00)
LD HL,czCYccc
CP (HL)
JR NZ,czCYc1
LD A,1
LD (czCYcfl),A
JR czCYc2
czCYc1:
XOR A
LD (czCYcfl),A
LD B,A
LD D,A
@C LB4_89CB
czCYc2:
LD B,0
LD D,0
LD A,(0x0850)
OR A
@J NZ LB4_99D0
@C LB4_A3F1
@J  LB4_99D3
czCYcxy:
DW 0xFFFF
czCYccc:
DB 0xFF
czCYcfl:
DB 0
czCYcsc:
DW 0
czCYcvc:
DB 0
czCYcve:
DB 0
czCYcaf:
DW 0''')
