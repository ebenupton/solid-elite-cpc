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

# DOT / ddot (89CB-8A96): the compass dot XORed straight into the CPC screen (bzcpc from SCAN), SC/SCH kept in
# BBC layout as the 6502 leaves them.  ddot: A = screen row, X = C = the dt* column index; ends Y = E = the last
# row (mod 8), ddn = 0, carry = that row's bit 0.  dot9 recomputes the carry of the 6502's CMP #214.
refs['B4'].add(0x8ADE)
O('B4',0x89CB,0x8A96,'''LD A,4
CALL zacc_tsb
LD A,(0x0C82)
LD (0x4A),A
CP 186
JR NC,dzdt1
LD A,186
dzdt1:
CP 205
JR C,dzdt2
LD A,204
dzdt2:
LD (0x0CC5),A
AND 3
LD C,A
LD A,(0x0C83)
LD (0x4B),A
CP 195
JR NC,dzdt3
LD A,195
dzdt3:
CP 214
JR C,dzdt4
LD A,213
dzdt4:
LD (0x0CB4),A
LD A,(0x2F00)
LD (0x11),A
OR A
JR Z,dzdt9
CP 0x0F
JR NZ,dzdt5
LD A,C
OR 0x1C
LD C,A
LD A,2
LD (0x0CB5),A
LD HL,0x4B
DEC (HL)
JR dzdt6
dzdt5:
LD A,C
OR 0x20
LD C,A
LD A,1
LD (0x0CB5),A
dzdt6:
LD A,(0x0CB4)
CALL LB4_8A2A
LD A,4
CALL zacc_trb
LD A,9
RET
dzdt9:
LD A,(0x0C83)
CP 195
JR NC,dzdt7
LD A,195
dzdt7:
CP 214
CCF
LD A,4
CALL zacc_trb
LD A,9
RET
LB4_8A2A:
LD E,A
RRCA
RRCA
AND 0x3E
OR 0x40
LD H,A
LD A,(0x0CC5)
AND 0xFC
ADD A,A
LD L,A
JR NC,dzdd0
INC H
dzdd0:
LD (0x0A),HL
LD A,E
AND 7
LD E,A
CALL dzcpc
LD IX,LB4_8ADE
ADD IX,BC
LD A,(0x0CB5)
LD D,A
dzddl:
BIT 0,E
JR NZ,dzddo
LD A,(IX-0x48)
XOR (HL)
LD (HL),A
LD A,(IX+0)
JR dzddn
dzddo:
LD A,(IX-0x24)
XOR (HL)
LD (HL),A
LD A,(IX+0x24)
dzddn:
OR A
JR Z,dzddz
LD (0x0CAC),A
INC L
XOR (HL)
LD (HL),A
DEC L
dzddz:
DEC D
JR Z,dzdd9
DEC E
JP P,dzddu
LD E,7
LD A,(0x0B)
SUB 2
LD (0x0B),A
LD A,L
SUB 64
LD L,A
LD A,H
SBC A,0
ADD A,0x38
LD H,A
JR dzddl
dzddu:
LD A,H
SUB 8
LD H,A
JR dzddl
dzdd9:
XOR A
LD (0x0CB5),A
LD A,E
RRA
RET
dzcpc:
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
RET''')

# cntr/cnt2/BUMP/REDU (94B5-94CC): carry kept (the 6502 code never touches it).
O('B4',0x94B5,0x94CC,'''LD A,(0x0871)
INC A
DEC A
JR NZ,LB4_94BF
LD A,(0x2F16)
INC A
DEC A
RET NZ
LB4_94BF:
LD A,C
BIT 7,A
JR Z,LB4_94C5
DEC C
@J M LB4_9537
LB4_94C5:
INC C
RET
LB4_94C8:
DEC C
JR Z,LB4_94C5
LB4_94CB:
RET''')

# DVIDT (A7CC-A7F3): (P+1 P) = (A P) / |Q| by 16 restoring steps (the dividend's sign bit dropped, as the 6502's
# ASL P/ROL P+1 does); the quotient bits go in inverted (carry after CP/SUB) and are complemented at the end.
# A = P OR T, X = 0, carry 0; Q = |Q| and T stored.
O('B4',0xA7CC,0xA7F3,'''LD (13),A
LD HL,121
XOR (HL)
AND 0x80
LD (124),A
LD C,A
LD A,(HL)
AND 0x7F
LD (HL),A
LD B,A
LD HL,(12)
ADD HL,HL
XOR A
'''+'RLA\nCP B\nJR C,$+3\nSUB B\nADC HL,HL\n'*16+'''LD A,L
CPL
LD L,A
LD A,H
CPL
LD H,A
LD (12),HL
LD A,L
OR C
LD BC,0
RET''')

# LL41/EE29/LL90 (AACA-AB07): XX2 all visible for an exploding ship, else XX20 and the XX18 scaling loop with
# XX18+3/4, +0/1 and +6 in HL, DE, B (XX18+7 is not written back, as the 6502).  Carry as the 6502 leaves it.
O('B4',0xAACA,0xAB07,'''LD A,255
LD (0x23),A
LD E,12
LD A,(0xBB)
BIT 5,A
JR Z,dzee29
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
SRL A
SRL A
LD C,A
LD B,A
INC B
LD HL,0x14
dzee30:
LD (HL),255
INC L
DJNZ dzee30
LD C,B
LD HL,0x8D
LD (HL),B
LD A,255
@J  LB4_AC5E
dzee29:
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
INC A
DEC A
@J Z LB4_AC5E
LD (0x8E),A
LD E,18
LD HL,(0x36)
ADD HL,DE
LD C,(HL)
LD E,0
LD A,(0x6B)
INC A
DEC A
JR Z,LB4_AB07
LD HL,(0x6A)
LD B,L
LD HL,(0x67)
LD DE,(0x64)
dzl90:
INC C
SRL H
RR L
SRL D
RR E
SRL A
RR B
INC A
DEC A
JR NZ,dzl90
LD (0x67),HL
LD (0x64),DE
LD A,B
LD (0x6A),A
LD A,0
LD B,A
LD D,A
LD E,A''')
