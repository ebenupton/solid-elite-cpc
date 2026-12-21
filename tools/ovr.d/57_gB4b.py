# gB4 grind, part B (December 2026): compiled B4 ranges 9400-9DA7 rewritten by hand (size; TT27/TT50/PL2/CIRCLE also
# for speed). Exact 6502 A, X (C), Y (E) and carry at every entry, exit and call where a reader needs them; local
# labels gb*. Bytes before/after: NOTES.md "gB4 part B".
refs['M'].add(0x36B2)      # QQ16 (digrams)
refs['M'].add(0x3808)      # UNIV
refs['B4'].add(0x9834)     # QQ18IX
refs['B4'].add(0x9994)     # coltabl
refs['B4'].add(0xA37D)     # spasto
refs['HZ'].add(0xC000)     # XX21
refs['HZ'].add(0xC042)     # E%
refs['HZ'].add(0xD371)     # QQ18

# ---- DV42 / DV41 (fall into DVID4's override at 9407)
O('B4',0x9400,0x9407,'''LD HL,0x0BF4
ADD HL,DE
LD A,(HL)
LB4_9403:
LD (0x79),A
LD A,(0x75)''')

# ---- ARCTAN (9579-95BF): no caller left (the planet code is native; AR1's and ARS1's far thunks are dead)
O('B4',0x9579,0x95BF,'')

# ---- LASLI .. TT24, the text dispatcher TT27 and its leaves, ex (95BF-9809). Carry is kept exact through the text
# routines (callers chain TT27 calls; pr2/BPRNT take it); TT27's common case (A >= 10) skips the DEX chain.
# (R6) LASLI / LASLI2 (95E1) draw nothing themselves: H_LASLI / H_LASLI2 record the lines and drop the frame unless
# QQ11 OR GFORCE is non-zero, and the 6502's own drawing after them runs only for QQ11 = 0, i.e. GFORCE <> 0, which
# is set only inside HFS1 (no laser there).  The RET after the hook is the NZ path's.
O('B4',0x95BF,0x9809,'''@C gblr
ADC A,0x5C
LD (0x0C1F),A
@C gblr
ADC A,0x7C
LD (0x0C1E),A
LD HL,0x0879
LD A,(HL)
ADC A,8
LD (HL),A
@C LB4_9A0C
@C LM_28EF
LB4_95E1:
@C LM_28FF
RET
gblr:
@C LB4_A03B
PUSH AF
AND 7
LD L,A
POP AF
LD A,L
RET
LB4_9640:
LD A,(0x5F)
AND 7
LD (0xD8),A
LD A,(0x60)
RRCA
RRCA
RRCA
AND 7
LD (0xD9),A
SRL A
JR NZ,gbt1
LD HL,0xD8
SET 1,(HL)
gbt1:
LD A,(0xD8)
XOR 7
LD (0xDA),A
LD A,(0x61)
AND 3
LD HL,0xDA
ADD A,(HL)
LD (HL),A
LD A,(0xD9)
SRL A
ADC A,(HL)
LD (HL),A
ADD A,A
ADD A,A
LD L,0xD8
ADC A,(HL)
INC L
ADC A,(HL)
ADC A,1
LD (0xDB),A
LD A,(0xD8)
XOR 7
ADD A,3
LD (0x0C),A
LD A,(0xD9)
ADD A,4
LD (0x79),A
@C LM_7E11
LD A,(0xDB)
LD (0x79),A
@C LM_7E11
LD HL,0x0C
SLA (HL)
RLA
SLA (HL)
RLA
SLA (HL)
RLA
LD (0xDE),A
LD A,(HL)
LD (0xDD),A
RET
LB4_96A0:
CALL zicol
DB 0xF0
CALL zixc
DB 1
LD (0x12),A
LD E,0
LD A,3
OR A
@J LM_7404
LB4_96F0:
LD A,(0x0873)
BIT 7,A
RET NZ
@C LB4_96FB
@C LB4_96B2
LB4_96FB:
EX AF,AF'
LD C,6
gbt2:
LD HL,0x5D
ADD HL,BC
LD E,(HL)
PUSH HL
LD HL,0x0C99
ADD HL,BC
LD A,(HL)
LD (HL),E
POP HL
LD (HL),A
DEC C
JR NZ,gbt2
DEC C
LD L,A
EX AF,AF'
LD A,E
LD E,L
RET
LB4_96E0:
LD E,0
gbc1:
LD HL,0x0C2C
ADD HL,DE
LD A,(HL)
CP 13
JR Z,gbc2
@C LM_74CF
INC E
JR gbc1
gbc2:
SCF
RET
LB4_96B2:
LD HL,0x5E
LD DE,0x6D
LD BC,6
LDIR
LD E,3
LD A,(0x5E)
BIT 6,A
JR NZ,gbp1
DEC E
gbp1:
LD A,E
LD (0x7C),A
gbp2:
LD A,(0x63)
AND 0x1F
JR Z,gbp3
OR 0x80
@C LB4_9747
gbp3:
@C LB7c_86F1
LD HL,0x7C
DEC (HL)
JP P,gbp2
PUSH DE
LD HL,0x72
LD DE,0x63
LD BC,6
LDDR
POP DE
DEC C
RET
LB4_970B:
LD A,(0x0C43)
LD C,A
INC C
OR A
@J LM_7400
LB4_9713:
LD A,105
@C LB4_9742
LD A,(0x0C41)
LD C,A
SCF
@C LM_7400
LD A,195
@C LB4_973C
LD A,119
JR LB4_9747
LB4_9637:
CALL gb80
JR LB4_963B
LB4_9728:
LD HL,(0x0C3D)
LD (0x56),HL
LD HL,(0x0C3F)
LD (0x58),HL
LD A,9
LD (0x78),A
SCF
@C LM_7410
LD A,226
LB4_973C:
@C LB4_9747
LB4_963B:
LD A,12
JR LB4_9747
LB4_9742:
@C LB4_9747
LB4_9745:
LD A,0x3A
LB4_9747:
LD C,A
EX AF,AF'
LD A,C
CP 10
JR NC,gbx1
EX AF,AF'
INC C
DEC C
JR Z,LB4_9728
DEC C
JR Z,LB4_970B
DEC C
@J Z LB4_96F0
DEC C
@J Z LB4_96B2
DEC C
@J Z LB4_96E0
DEC C
JR Z,LB4_9713
DEC C
JR NZ,gbx7
gb80:
LD A,0x80
LD (19),A
RET
gbx7:
DEC C
DEC C
JR NZ,gbx9
LD HL,19
LD (HL),C
RET
gbx9:
DEC C
JR NZ,LB4_977C
LD A,21
LD (0x10),A
JR LB4_9745
gbx1:
CP 96
JR NC,gbx2
CP 14
JR C,LB4_977C
CP 32
JR NC,LB4_977C
ADD A,114
JR LB4_97EA
gbx2:
BIT 7,A
JR NZ,LB4_97C2
SCF
JR LB4_97EA
LB4_977C:
LD HL,19
LD C,(HL)
INC C
DEC C
JR Z,gbx26
JP P,gbx40
BIT 6,(HL)
JR NZ,gbx45
CP 0x41
JR C,gbx26
SET 6,(HL)
JR gbx26
gbx45:
INC C
JR Z,gbxff
DEC C
CP 0x41
JR NC,gbx42
JR gbx46
gbx40:
BIT 6,(HL)
JR NZ,gbx46
gbx42:
CP 0x41
JR C,gbx26
CP 0x5B
JR NC,gbx26
ADD A,32
JR gbx26
gbx46:
RES 6,(HL)
gbx26:
LB4_9790:
@J LM_74CF
gbxff:
DEC C
gbxsc:
SCF
RET
LB4_97C2:
CP 160
JR NC,gbx47
AND 127
ADD A,A
LD E,A
LD HL,LM_36B2
ADD HL,DE
LD A,(HL)
@C LB4_9747
LD HL,LM_36B2+1
ADD HL,DE
LD A,(HL)
CP 0x3F
JR Z,gbxsc
@J LB4_9747
gbx47:
SUB 160
SCF
JR LB4_97EA
LB4_97DA:
LD HL,59
INC (HL)
LD HL,OB4_9809+1
INC (HL)
@J LB4_9809
LB4_97E1:
LD HL,59
INC (HL)
LD HL,OB4_9809+1
INC (HL)
@J LB4_9816
LB4_97EA:
LD C,A
LD A,LOW LHZ_D371
LD (58),A
PUSH AF
LD A,C
RRCA
RRCA
RRCA
RRCA
AND 15
LD E,A
LD HL,LB4_9834
ADD HL,DE
LD A,(HL)
LD (59),A
LD (OB4_9809+1),A
LD E,10
ADD HL,DE
LD E,(HL)
LD A,C
AND 15
LD C,A
POP AF
LD A,C
INC C
DEC C
@J Z LB4_9819''')

# ---- TT50 (the token's characters, recursing into TT27): V is restored whole (ex only ever stores LO(QQ18) in V)
O('B4',0x9819,0x9834,'''LD HL,(58)
PUSH HL
PUSH DE
ADD HL,DE
LD A,(HL)
XOR 0x23
LB4_9822:
@C LB4_9747
POP DE
POP HL
INC E
JR NZ,gbu1
INC H
gbu1:
LD (58),HL
ADD HL,DE
LD A,(HL)
INC A
DEC A
JR NZ,LB4_9819
LB4_9833:
RET''')

# ---- EX2, DOEXP, PTCLS/PTCLR (explosion cloud), EXS1.  (R9) frump (&CA6, the cloud counter's copy) is not stored: no code reads it (the
# BBC source: "the number is never actually used"; it is not in the commander file). The cloud's random steps call DORND (its body is the
# 6502's in-line copy) after clearing the carry.  (size) COL from coltabl is not set per particle: the cloud is only
# drawn in record mode (QQ11 = 0 in flight), where PIXEL's H_DOT hook takes the dot to the frame layer and COL is
# not read (the sessions' dead-store census: 33,110 stores, none read).
O('B4',0x9848,0x9992,'''LD HL,0xBB
LD A,(HL)
OR 0xA0
LD (HL),A
SCF
RET
LB4_984F:
LD A,(0xBB)
AND 0x40
JR Z,gbd1
@C LM_2F30
gbd1:
LD A,(0xA3)
CP 32
JR C,gbd2
LD A,0xFE
CCF
JR gbd3
gbd2:
LD HL,(0xA2)
ADD HL,HL
ADD HL,HL
LD A,H
SCF
RLA
gbd3:
LD (0x79),A
LD HL,(0xBD)
INC HL
LD A,(HL)
ADC A,4
JR C,LB4_9848
LD (HL),A
LD E,1
@C LB4_9407
LD A,(0x0C)
CP 0x1C
JR C,gbd4
LD A,0xFE
JR gbd5
gbd4:
LD HL,0x7A
SLA (HL)
RLA
SLA (HL)
RLA
SLA (HL)
RLA
gbd5:
LD HL,(0xBD)
LD (HL),A
LD HL,0xBB
LD A,(HL)
AND 0xBF
LD (HL),A
AND 8
RET Z
LD HL,(0xBD)
INC HL
INC HL
LD E,(HL)
LD A,E
SUB 6
LD C,A
LD HL,(0xBD)
ADD HL,DE
PUSH HL
LD HL,0xF9
ADD HL,DE
POP DE
LDDR
LD D,B
LD E,6
LD HL,0xBB
SET 6,(HL)
LB4_98B6:
@C LM_2F22
LB4_98B9:
LD HL,(0xBD)
LD A,(HL)
LD (0x79),A
INC HL
LD A,(HL)
BIT 7,A
JR Z,gbd6
CPL
gbd6:
RRCA
RRCA
RRCA
RRCA
AND 0x0F
OR 1
LD (0x78),A
INC HL
LD A,(HL)
LD (0x88),A
LD A,(0x03)
PUSH AF
LD E,6
gbd7:
LD HL,(0xBD)
ADD HL,DE
LD C,0x18
gbd8:
INC HL
INC E
LD A,(HL)
DEC C
LD (BC),A
LD A,C
CP 0x14
JR NZ,gbd8
LD A,E
LD (0x8A),A
LD B,A
LD HL,(0xBD)
LD DE,3
ADD HL,DE
LD E,2
LD C,4
gbd9:
LD A,(HL)
XOR B
LD (DE),A
INC HL
INC E
DEC C
JR NZ,gbd9
LD B,C
LD A,(0x78)
LD (0x8B),A
LD E,A
gbda:
OR A
@C LB4_A03B
LD (0x82),A
LD A,(0x15)
LD (0x7A),A
LD A,(0x14)
@C gbds
JR NZ,gbdc
LD A,C
CP 0xBF
JR NC,gbdc
LD (0x4B),A
LD A,(0x17)
LD (0x7A),A
LD A,(0x16)
@C gbds
JR NZ,gbdb
LD A,(0x4B)
@C LB4_8951
gbdb:
LD HL,0x8B
DEC (HL)
JP P,gbda
LD A,(0x8A)
LD E,A
LD L,LOW(0x88)
CP (HL)
JR C,gbd7
POP AF
LD (0x03),A
LD A,(0x0406)
LD (0x05),A
SCF
RET
gbdc:
OR A
@C LB4_A03B
JR gbdb
gbds:
LD (0x7B),A
OR A
@C LB4_A03B
RLA
JR C,gbdt
@C LM_7E67
LD HL,0x7A
ADC A,(HL)
LD C,A
LD A,(0x7B)
ADC A,0
RET
gbdt:
@C LM_7E67
LD C,A
LD A,(0x7A)
CCF
SBC A,C
LD C,A
LD A,(0x7B)
SBC A,0
RET''')

# ---- NWSTARS, WPSHPS, FLFLLS, DET1 (the CRTC blank is not needed), SHD, DENGY. NWSTARS keeps the carry DORND
# chains through from its caller (INC/DEC for the QQ11 test, SET 3 for ORA #8; IX for the three star tables). SHD falls into DENGY.
# WPSHPS keeps the carry too (INC/DEC for the slot test, ADD HL and the AND #&A7 inside EX AF,AF'): RES2 -> WPSHPS
# -> ZERO -> ZINF hands it on, and the mis-jump's MJP -> GTHG -> Ze -> DORND reads it (session kc2).
O('B4',0x9998,0x9A15,'''LD A,(0x81)
INC A
DEC A
JR NZ,LB4_99C2
LB4_999C:
@C LM_2FA0
LD A,(0xE3)
LD E,A
gbn1:
EX AF,AF'
LD IX,0x0BA0
ADD IX,DE
EX AF,AF'
@C LB4_A03B
SET 3,A
LD (IX+0x54),A
LD (0x82),A
@C LB4_A03B
LD (IX+0),A
LD (0x4A),A
@C LB4_A03B
LD (IX+0x2A),A
LD (0x4B),A
@C LB4_892A
DEC E
JR NZ,gbn1
LB4_99C2:
LD C,0
gbn2:
LD HL,0x0841
EX AF,AF'
ADD HL,BC
EX AF,AF'
LD A,(HL)
INC A
DEC A
JR Z,gbn4
JP M,gbn3
LD (0x85),A
@C LB4_9629
LD A,C
LD (0x7D),A
LD HL,(0x38)
LD DE,0x9C
LD BC,32
LDIR
LD E,0xFF
@C LB4_8101
LD A,(0x7D)
LD C,A
LD HL,(0x38)
LD DE,31
EX AF,AF'
ADD HL,DE
LD A,(HL)
AND 0xA7
LD (HL),A
EX AF,AF'
gbn3:
INC C
JR NZ,gbn2
gbn4:
LD C,0
LD A,C
LD (0x5D),A
DEC C
LD A,C
LD (0x087E),A
LD (0x097E),A
LB4_99F7:
LD A,0
LD E,0xFF
RET
LB4_99FC:
LD A,6
RET
gbn5:
DEC C
RET
LB4_9A09:
INC C
JR Z,gbn5
LB4_9A0C:
LD HL,0xD7
DEC (HL)
RET NZ
LD (HL),1
RET''')

# ---- OOPS (shields, then energy; 6502 SBC by CCF : SBC).  (R7, size) the fore/aft shield (FSH/ASH) through HL
O('B4',0x9B00,0x9B37,'''LD (0x7C),A
LD C,0
LD E,8
LD HL,(0x38)
EX AF,AF'
ADD HL,DE
EX AF,AF'
BIT 7,(HL)
LD HL,0xD5
JR Z,gbo1
INC L
gbo1:
LD A,(HL)
CCF
PUSH HL
LD HL,0x7C
SBC A,(HL)
POP HL
JR C,gbo2
LD (HL),A
RET
gbo2:
LD (HL),C
gbo3:
LD L,LOW(0xD7)
ADD A,(HL)
LD (HL),A
JR Z,gbo4
JR C,gbo6
gbo4:
@J LB4_A2F2
gbo6:
@C LB4_BBB9
@J LB4_A638''')

# ---- SUNUP, NWSPS, NWSHP, NwS1 (in line), ABORT/ABORT2
O('B4',0x9B4A,0x9C51,'''PUSH DE
LD HL,0x0425
LD DE,0x0CCF
LD BC,37
LDIR
POP DE
LD A,0x80
LD (0x0CF4),A
RET
LB4_9B5B:
@C LB4_8B7C
LD A,0x81
LD (0xBC),A
XOR A
LD (0xBA),A
LD (0xC0),A
LD (0x0842),A
DEC A
LD (0xB9),A
LD HL,0xA6
LD C,3
gbw1:
LD A,(HL)
XOR 0x80
LD (HL),A
INC L
INC L
DEC C
JR NZ,gbw1
LD HL,(LB4_A37D)
LD (LHZ_C000+2),HL
LD A,(0x0C97)
CP 10
JR C,gbw2
LD HL,(LHZ_C000+0x40)
LD (LHZ_C000+2),HL
gbw2:
LD HL,0x0A7E
LD (0xBD),HL
LD A,2
LB4_9BA2:
LD (0x7C),A
LD C,0
gbw3:
LD HL,0x0841
ADD HL,BC
LD A,(HL)
OR A
JR Z,gbw4
INC C
LD A,C
CP 12
JR C,gbw3
RET
gbwc:
CCF
RET
gbw4:
@C LB4_9629
LD A,(0x7C)
OR A
JP M,gbw7
ADD A,A
LD E,A
LD HL,LHZ_C000-1
ADD HL,DE
LD A,(HL)
OR A
RET Z
LD (0x37),A
DEC HL
LD A,(HL)
LD (0x36),A
LD A,E
CP 4
JR Z,gbw6
LD HL,(0x36)
LD E,5
ADD HL,DE
LD A,(HL)
LD (0x06),A
LD E,A
LD HL,(0x0C98)
OR A
SBC HL,DE
LD (0xBD),HL
LD DE,(0x38)
OR A
SBC HL,DE
LD D,0
JR C,gbwc
LD A,H
OR A
JR NZ,gbw5
LD A,L
CP 0x25
JR C,gbwc
gbw5:
LD HL,(0xBD)
LD (0x0C98),HL
gbw6:
LD HL,(0x36)
LD E,14
ADD HL,DE
LD A,(HL)
LD (0xBF),A
LD E,5
ADD HL,DE
LD A,(HL)
AND 7
LD (0xBB),A
LD A,(0x7C)
gbw7:
LD HL,0x0841
ADD HL,BC
LD (HL),A
LD C,A
OR A
JP M,gbw9
CP 15
JR Z,gbw8
CP 3
JR C,gbwa
CP 11
JR NC,gbwa
gbw8:
LD HL,0x0870
INC (HL)
gbwa:
LD HL,0x084E
ADD HL,BC
INC (HL)
gbw9:
LD A,(0x7C)
LD E,A
LD HL,LHZ_C042-1
ADD HL,DE
LD A,(HL)
AND 0x6F
LD HL,0xC0
OR (HL)
LD (HL),A
PUSH BC
LD DE,(0x38)
LD L,LOW(0x9C)
LD BC,37
LDIR
POP BC
LD D,B
SCF
RET
LB4_9C43:
LD C,0xFF
LB4_9C45:
LD A,C
LD (0x5B),A
LD A,(0x0C67)
LD C,A
@C LB4_8BBD
LD A,E
LD (0x0876),A
RET''')

# ---- PL2 (TYPE odd: WPLS is an RTS)
O('B4',0x9C8E,0x9C99,'''LD A,(133)
SRL A
RET C
@J LB4_9D6A''')

# ---- PLF3M3 (JMP WPLS = RTS), SUN
O('B4',0x9CE1,0x9CEC,'''LB4_9CE4:
@C LB4_9DB3
RET C
@J LM_293B''')

# ---- RTS2, CIRCLE (H_CIRC in flight drops its return: bound to LB4_9CF0 in kzpart), CIRCLE2/PLL3 (BLINE's carry
# in is 0 on both sides; FMLTU2's first carry in is dead: CPX #33 overwrites it on every path)
O('B4',0x9CEF,0x9D6A,'''LB4_9CF0:
@C LM_27F3
@C LB4_9DB3
RET C
XOR A
LD (0x087E),A
LD A,(0x56)
LD L,8
CP 8
JR C,gbk1
LD L,4
CP 60
JR C,gbk1
LD L,2
gbk1:
LD A,L
LD (0x8C),A
LB4_9D0D:
LD A,0xFF
LD (0x89),A
INC A
LD (0x8A),A
LB4_9D14:
LD A,(0x8A)
LB4_9D16:
@C LM_7E5D
LD C,A
LD A,(0x8A)
CP 33
LD A,C
LD C,0
JR C,gbk2
NEG
JR Z,gbk2
DEC C
gbk2:
LD HL,0x14
ADD A,(HL)
LD (0x68),A
INC L
LD A,C
ADC A,(HL)
LD (0x69),A
LD A,(0x8A)
ADD A,16
LB4_9D3F:
@C LM_7E5D
LD C,A
LD A,(0x8A)
ADC A,15
AND 63
CP 33
LD HL,0x7C
LD (HL),0
JR C,gbk3
LD A,C
NEG
LD C,A
JR Z,gbk3
DEC (HL)
gbk3:
AND A
LB4_9D5E:
@C LM_3823
CP 65
JR C,LB4_9D14
RET''')

# ---- WPLS2's line list redraw (non-space views): LSX2/LSY2 pairs, &FF = pen up
O('B4',0x9D6D,0x9DA7,'''LD A,(0x087E)
LD E,A
INC A
DEC A
@J NZ LB4_9DA7
gbl1:
LD A,E
LD HL,0x5D
CP (HL)
JR NC,gbl9
LD HL,0x097E
ADD HL,DE
LD A,(HL)
CP 0xFF
JR Z,gbl2
LD (0x4D),A
DEC H
LD A,(HL)
LD (0x4C),A
@C LB4_823F
INC E
LD A,(0x0C22)
OR A
JR NZ,gbl1
LD HL,(0x4C)
LD (0x4A),HL
JR gbl1
gbl2:
INC E
LD HL,0x087E
ADD HL,DE
LD A,(HL)
LD (0x4A),A
INC H
LD A,(HL)
LD (0x4B),A
INC E
JR gbl1
gbl9:
SCF
@J LB4_9DA7''')

