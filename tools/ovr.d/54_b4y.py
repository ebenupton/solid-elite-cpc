# Native Z80 for B4, round 3 (label prefix dz): the compass chain and other leftovers.

# SPS1 (A3F1-A400): K3 = the planet's coordinates (K%+0..8) split into magnitude and sign bytes (SPS3 x3), then
# falls into TAS2.  X and Y are dead (TAS2 rewrites C and E).
O('B4',0xA3F1,0xA400,'''LD HL,(0x401)
LD A,L
LD (0x14),A
LD A,H
AND 0x7F
LD (0x15),A
LD A,H
AND 0x80
LD (0x16),A
LD HL,(0x404)
LD A,L
LD (0x17),A
LD A,H
AND 0x7F
LD (0x18),A
LD A,H
AND 0x80
LD (0x19),A
LD HL,(0x407)
LD A,L
LD (0x1A),A
LD A,H
AND 0x7F
LD (0x1B),A
LD A,H
AND 0x80
LD (0x1C),A''')

# SPS2/SPS4/SP1/SP2 (99A5-99F7): the compass dot position.  SPS2: X = +-(2|A|)/20 by DVID4 (P), Y = 0 or &FF,
# carry = DVID4's.  SPS4 copies the station's coordinates to K3 and jumps to TAS2.
refs['M'].add(0x7ECC)
O('B4',0x99A5,0x99F7,'''ADD A,A
LD E,0
RR E
LD C,A
LD A,20
LD (121),A
LD A,C
@C LM_7ECC
LD A,(12)
LD C,A
BIT 7,E
JR Z,dzsp1
LD E,0xFF
CPL
INC A
LD C,A
RET
dzsp1:
LD E,0
RET
LB4_99C3:
LD HL,0x425
LD DE,0x14
LD BC,9
LDIR
LD C,0xFF
LD D,B
@J  LB4_A400
LB4_99D0:
LD HL,0x425
LD DE,0x14
LD BC,9
LDIR
LD C,0xFF
LD D,B
@C LB4_A400
LB4_99D3:
LD A,(0x4A)
CALL LB4_99A5
LD A,C
ADC A,0xC3
LD (0x0C82),A
LD A,(0x4B)
CALL LB4_99A5
LD A,C
LD (0x7C),A
CCF
LD A,0xCC
SBC A,C
LD (0x0C83),A
LD A,(0x4C)
LD C,A
OR A
LD A,0x0F
JP P,dzsp2
LD A,0x0C
dzsp2:
LD (0x2F00),A''')

# LL9 head (A9DC-A9F7) and EE28/LL14/EE51/LL10/LL13 (AA22-AA97).  The explosion set-up between them (A9F7-AA22)
# stays compiled.  Carry is kept where the 6502 keeps it (BIT/RES/INC/DEC only); X = C and Y = E as the 6502.
refs['M'].add(0x3796)
O('B4',0xA9DC,0xA9F7,'''LD A,(0x85)
LD C,A
OR A
@J M LB4_A9D9
LD HL,LM_3796
ADD HL,BC
LD A,(HL)
LD (0x11),A
LD A,31
LD (0x8D),A
LD E,0
LD A,(0xC0)
OR A
@J M LB4_AA35
LD A,(0xBB)
BIT 5,A
@J NZ LB4_AA22
BIT 7,A
@J Z LB4_AA22
LD A,0x20''')
O('B4',0xAA22,0xAA97,'''LD A,(0xA4)
BIT 7,A
JR Z,LB4_AA43
LB4_AA26:
LD A,(0xBB)
BIT 5,A
JR Z,LB4_AA35
RES 3,A
LD (0xBB),A
INC A
DEC A
@J  LB4_97C8
LB4_AA35:
LD A,(0xBB)
BIT 3,A
JR NZ,dzee1
LD A,8
RET
dzee1:
RES 3,A
LD (0xBB),A
INC A
DEC A
@J  LB4_B173
dzl14:
SCF
JR LB4_AA26
LB4_AA43:
LD A,(0xA3)
CP 192
JR NC,dzl14
LD HL,0xA2
LD A,(0x9C)
CP (HL)
INC L
LD A,(0x9D)
SBC A,(HL)
JR NC,dzl14
DEC L
LD A,(0x9F)
CP (HL)
INC L
LD A,(0xA0)
SBC A,(HL)
JR NC,dzl14
LD E,6
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD C,A
LD L,A
LD H,1
LD (HL),255
INC HL
LD (HL),255
LD HL,(0xA2)
LD A,L
SRL H
RRA
SRL H
RRA
SRL H
RRA
LD (0x7C),A
LD L,A
LD A,H
CP 2
JR NC,dzl13
RRA
LD A,L
RRA
SRL A
SRL A
SRL A
LD (0x8D),A
@J  LB4_AA97
dzl13:
LD E,13
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD HL,0xA3
CP (HL)
@J NC LB4_AA97
LD A,(0xBB)
AND 0x20
@J NZ LB4_AA97
@J  LB4_A806''')
