# Compiled M code rewritten by hand (December 2026): tactics, launch, escape pod, docking computer, missiles,
# hyperspace rings and the rest of the main BBC code. Label prefix gm. Rules as in 70_cold.py (HACKING.md "Cold code
# rewritten for size"); the carry is kept exact wherever a callee reads it: DORND (ROL A), OOPS (SBC), NWSHP's exit
# (SFS1, ESCAPE), MAD/SQUA2's (HITCH). Bytes before/after: NOTES.md "M by hand".
refs['M'].add(0x3808)      # UNIV
refs['M'].add(0x22BE)      # GFORCE
refs['HZ'].add(0xC042)     # E%

# ---- BELL, ESCAPE, hang0/hangf/hall9 (M 7599-75EF)
O('M',0x7599,0x75EF,'''LD A,7
LM_759B:
@J  LM_2B19
LM_759E:
@C LM_1F80
LD C,11
LD A,C
LD (0x85),A
@C LM_7A4A
JR C,gmes1
LD C,24
@C LM_7A4A
gmes1:
LD A,8
LD (0xB7),A
LD A,194
LD (0xBA),A
LD A,97
LD (0xBC),A
gmesl1:
@C LB4_B59D
LD A,(0x81)
LD HL,0x877
OR (HL)
JR NZ,gmes2
@C LB4_A8E6
gmes2:
LD HL,0xBC
DEC (HL)
JR NZ,gmesl1
@C LB4_8101
XOR A
LD HL,0x0C4B
LD B,17
gmesl2:
LD (HL),A
INC HL
DJNZ gmesl2
LD (0x0C68),A
LD (0x0C62),A
LD A,70
LD (0x0C41),A
LD C,255
@J  LM_31EB''')      # (hang0/hangf/hall9's JMPs: 70_cold calls G_HANG0/G_HANGAR/G_HLL9 itself)

# ---- TA352 .. TACTICS .. DOCKIT (M 75EF-78A9; 78A9 is 56_dockit's). Carry into each DORND as the 6502's (TA64's is
# VCSUB's, kept in AF' over the K3 test).
O('M',0x75EF,0x78A9,'''CALL gmtz
JR NZ,gmt872
SCF
LD A,80
@C LB4_9B00
gmt872:
LD C,4
JR gmt353
gmt34:
XOR A
@C LB4_A2EB
@J NZ gmtn4
@C gmt873
@C LB4_BBB9
LD A,250
@J  LB4_9B00
gmt18:
LD A,(0x46)
OR A
JR NZ,LM_75EF
LD A,(0xBC)
ADD A,A
@J M gmt34
SRL A
LD C,A
LD HL,LM_3808
ADD HL,BC
LD A,(HL)
LD (0x3A),A
INC HL
LD A,(HL)
LM_7628:
@C LM_794B
EX AF,AF'
LD A,(0x16)
LD L,LOW(0x19)
OR (HL)
LD L,0x1C
OR (HL)
AND 0x7F
LD L,0x15
OR (HL)
LD L,0x18
OR (HL)
LD L,0x1B
OR (HL)
JR NZ,gmt64
LD A,(0xBC)
CP 0x82
JR Z,LM_75EF
LD E,31
LD HL,(0x3A)
ADD HL,DE
BIT 5,(HL)
JR NZ,gmt35
SET 7,(HL)
gmt35:
CALL gmtz
JR NZ,gmt87
LD A,(0xBC)
CP 0x82
CCF
LD A,80
@C LB4_9B00
gmt87:
LD A,(0xBC)
AND 0x7F
SRL A
LD C,A
gmt353:
@C LB4_BB9C
gmt873:
LD HL,0xBB
SLA (HL)
SCF
RR (HL)
RET
gmtz:
LD A,(0x9C)
LD HL,0x9F
OR (HL)
LD L,0xA2
OR (HL)
RET
gmt64:
EX AF,AF'
@C LB4_A03B
CP 16
JR NC,gmt19s
LD E,32
LD HL,(0x3A)
ADD HL,DE
LD A,(HL)
SRL A
@J C LB4_8B5D
gmt19s:
@J  gmt19
LM_767E:
LD HL,0x0403
LD (0x91),HL
LD A,22
LD (0x8B),A
LD A,C
CP 1
@J Z gmt18
CP 2
JR NZ,gmt13
LD A,(0xC0)
AND 4
JR NZ,gmtn5
LD A,(0x0858)
OR A
RET NZ
SCF
LM_769D:
@C LB4_A03B
CP 253
RET C
AND 1
ADD A,9
LD C,A
JR gmtn6
gmtn5:
SCF
LM_76AB:
@C LB4_A03B
CP 240
RET C
LD A,(0x085E)
CP 6
RET NC
LD C,16
gmtn6:
LD A,0xF1
@J  LM_7AD4
gmt13:
CP 15
JR NZ,gmt17
SCF
LM_76C4:
@C LB4_A03B
CP 200
RET C
LD L,LOW(0xBC)
LD (HL),0
LD L,0xC0
LD (HL),0x24
AND 3
ADD A,0x12
LD C,A
@C gmtn6
XOR A
LD (0xBC),A
RET
gmt17:
LD E,14
LD HL,(0x36)
ADD HL,DE
LD A,(0xBF)
CP (HL)
JR NC,gmt21
INC A
LD (0xBF),A
gmt21:
LD A,C
CP 30
CCF
JR NZ,gmt14
LD A,(0x086B)
INC A
DEC A
JR NZ,gmt14
LD HL,0xBC
SRL (HL)
SLA (HL)
LD L,0xB7
SRL (HL)
RET
gmt14:
LM_76FA:
@C LB4_A03B
LD A,(0xC0)
SRL A
JR NC,gmtn1
LD L,A
LD A,C
CP 50
RET NC
LD A,L
gmtn1:
SRL A
JR NC,gmtn2
LD L,A
LD A,(0x0C68)
CP 40
LD A,L
JR C,gmtn2
LD HL,0xC0
SET 2,(HL)
LD A,(HL)
SRL A
SRL A
gmtn2:
SRL A
JR C,gmtn3
SRL A
SRL A
JR NC,gmopl
LM_771F:
@J  LM_7886
gmopl:
LM_7722:
@C LB4_A3AA
LM_7725:
@J  LM_7876
gmtn3:
SRL A
JR NC,gmtn4
LD A,(0x0850)
OR A
JR Z,gmtn4
LD A,(0xBC)
AND 0x81
LD (0xBC),A
gmtn4:
LD HL,0x9C
LD DE,0x14
LD BC,9
LDIR
gmt19:
@C LB4_A3B9
LD E,10
@C LM_7F5D
LD (0x8A),A
LD A,(0x85)
CP 1
@J Z gmt20
CP 14
CCF
JR NZ,gmtn7
LM_7756:
@C LB4_A03B
CP 200
CCF
JR NC,gmtn7
LM_775D:
@C LB4_A03B
LD C,0x17
CP 100
JR NC,gmtx
LD C,0x11
gmtx:
@J  gmtn6
gmtn7:
LM_776B:
@C LB4_A03B
CP 250
CCF
JR NC,gmt7
LM_7772:
@C LB4_A03B
OR 104
LD (0xB9),A
gmt7:
LD E,14
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
SRL A
LD HL,0xBF
CP (HL)
JR C,gmTA3
SRL A
SRL A
CP (HL)
JR C,gmta3z
SCF
LM_7788:
@C LB4_A03B
CP 230
JR C,gmta3z
LD A,(0x85)
LD C,A
LD HL,LHZ_C042-1
ADD HL,BC
LD A,(HL)
OR A
@J P gmta3s
LD A,(0xC0)
AND 0xF0
LD (0xC0),A
LD E,36
LD HL,(0x38)
ADD HL,DE
LD (HL),A
XOR A
LD (0xBC),A
@J  LM_7AD0
gmta3s:
SCF
JR gmta3
gmta3z:
OR A
gmta3:
EX AF,AF'
LD A,(0xBB)
AND 7
JR Z,gmTA3
LD (0x7C),A
EX AF,AF'
LM_77AF:
@C LB4_A03B
AND 31
LD L,LOW(0x7C)
CP (HL)
JR NC,gmTA3
LD A,(0x46)
OR A
JR NZ,gmTA3
LD L,0xBB
DEC (HL)
LD A,(0x85)
CP 0x1D
JR NZ,gmt16
LD C,0x1E
LD A,(0xBC)
@J  LM_7AD4
gmt16:
@J  LB4_BB8A
gmTA3:
XOR A
LM_77D0:
@C LB4_A2EB
AND 0xE0
JR NZ,gmt4
LD A,(0x8A)
LD C,A
CP 0xA0
JR C,gmt4
LD E,19
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
AND 0xF8
JR Z,gmt4
LD HL,0xBB
SET 6,(HL)
LD A,C
CP 0xA3
JR C,gmt4
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
SRL A
LM_77F2:
@C LB4_9B00
LD HL,0xB8
DEC (HL)
LD A,(0x46)
OR A
RET NZ
LM_77FB:
@C LM_29B3
gmt4:
LD A,(0xA3)
CP 3
CCF
JR C,gmt5
LD A,(0x9D)
LD HL,0xA0
OR (HL)
AND 0xFE
JR Z,gmt15
gmt5:
LM_780C:
@C LB4_A03B
OR 0x80
LD L,LOW(0xBC)
CP (HL)
JR NC,gmt15
gmt20:
LM_7815:
@C LM_799F
LD A,(0x8A)
XOR 0x80
gmt152:
LD (0x8A),A
gmt15:
LD E,16
LM_7820:
@C LM_7F5D
LD C,A
XOR 0x80
AND 0x80
LD (0xBA),A
LD A,C
ADD A,A
LD HL,0x92
CP (HL)
JR C,gmt11
LD A,(0x91)
LD L,0xBA
OR (HL)
LD (HL),A
gmt11:
LD A,(0xB9)
ADD A,A
CP 32
JR NC,gmt6
LD E,22
LM_783F:
@C LM_7F5D
LD C,A
LD HL,0xBA
XOR (HL)
AND 0x80
XOR 0x80
LD (0xB9),A
LD A,C
ADD A,A
LD L,0x92
CP (HL)
JR C,gmt6
LD A,(0x91)
LD L,0xB9
OR (HL)
LD (HL),A
gmt6:
LD A,(0x8A)
OR A
@J M gmt9
LD L,LOW(0x8B)
CP (HL)
JR C,gmt9
LD A,3
LD (0xB8),A
RET
gmt9:
AND 0x7F
CP 18
RET C
LD A,(0x85)
LD C,A
CP 1
LD A,0xFF
JR NZ,gmt9a
DEC A
gmt9a:
LD (0xB8),A
RET
LM_7876:
LD E,10
LM_7878:
@C LM_7F5D
CP 0x98
JR C,gmt152
LD HL,0x92
LD (HL),0
JR gmt152
gmopls:
@J  gmopl
LM_7886:
LD HL,0x0603
LD (0x91),HL
LD A,29
LD (0x8B),A
LD A,(0x0850)
OR A
JR Z,gmopls
LM_7899:
@C LM_7945
LD A,(0x16)
LD L,LOW(0x19)
OR (HL)
LD L,0x1C
OR (HL)
AND 0x7F
JR NZ,gmopls
LM_78A6:
@C LB4_A3DC''')

# ---- docking computer PH1/PH2/PH3, VCSU1/VCSUB/TAS1 (exit carry MVT3's: TA18's TA64 hands it to DORND), TAS4, TAS6,
# DCS1/TAS7 (M 78AD-7A09)
# TAS7's JP M,gmts71 is plain, not @J: gmts71 takes HL = &16+C from TAS7, and the RET before it is a split point, so
# an @J there became a far jump (HL = the target) in the density merge's layout (session dm7: the docking computer's
# speed, DELTA, wrong at iteration 1055). The plain reference keeps both in one segment (kzpart binds them).
# gmph1 calls gmdcs1 by plain CALL for the same reason: TAS7 reads H (= 0, LD L,LOW &16) from the caller (farcheck
# --all: gmdcs1 is in fixed code in this layout, in a segment in others).
O('M',0x78AD,0x7A09,'''@C LB4_A3B9
LD E,10
LM_78B2:
@C LM_797D
@J M gmph1
CP 35
JR C,gmph1
@C LM_7F5D
CP 0xA2
JR NC,gmph3
LD A,(0x56)
CP 157
JR C,gmph2
LD A,(0x85)
OR A
@J M gmph3
gmph2:
@C LM_799F
LM_78D1:
@C LM_7876
gmph22:
LD HL,0x0001
LD (0xB7),HL
LD C,L
RET
gmph1:
@C LM_7945
CALL gmdcs1
CALL gmdcs1
@C LB4_A3B9
@C LM_799F
LM_78EB:
@J  LM_7876
gmtn11:
LD HL,0xB8
INC (HL)
LD A,0x7F
LD (0xB9),A
JR gmtn13
gmph3:
LD C,0
XOR A
LD (0x92),A
LD (0xBA),A
LD A,(0x85)
OR A
@J P gmph32
LD HL,0x4A
XOR (HL)
INC L
XOR (HL)
ADD A,A
LD A,2
RRA
LD (0xB9),A
LD A,(0x4A)
ADD A,A
CP 12
JR NC,gmph22
LD A,(0x4B)
ADD A,A
LD A,2
RRA
LD (0xBA),A
LD A,(0x4B)
ADD A,A
CP 12
JR NC,gmph22
gmph32:
LD A,C
LD (0xB9),A
LD A,(0xB2)
LD (0x4A),A
LD A,(0xB4)
LD (0x4B),A
LD A,(0xB6)
LD (0x4C),A
LD E,16
@C LM_797D
ADD A,A
CP 66
JR NC,gmtn11
@C gmph22
gmtn13:
LD A,(0x1E)
OR A
RET NZ
LD L,LOW(0xC0)
SLA (HL)
SCF
RR (HL)
RET
LM_7945:
LD A,0x25
LD (0x3A),A
LD A,4
LM_794B:
LD (0x3B),A
LD E,2
CALL gmtas1
LD E,5
CALL gmtas1
LD E,8
gmtas1:
LD HL,(0x3A)
ADD HL,DE
LD A,(HL)
XOR 0x80
LD (0x59),A
DEC HL
LD A,(HL)
DEC HL
LD L,(HL)
LD H,A
LD (0x57),HL
DEC E
DEC E
LD A,E
LD (0x78),A
LD C,E
LM_796D:
@C LM_3DD2
EX AF,AF'
LD A,(0x78)
LD E,A
LD L,LOW(0x16)
ADD HL,BC
EX AF,AF'
LD (HL),A
DEC L
LD A,(0x58)
LD (HL),A
DEC L
LD A,(0x57)
LD (HL),A
RET
LM_797D:
LD HL,0x0425
ADD HL,DE
LD A,(HL)
LD (0x79),A
LD A,(0x4A)
LM_7984:
@C LM_7F53
LD HL,0x0427
ADD HL,DE
LD A,(HL)
LD (0x79),A
LD A,(0x4B)
LM_798E:
@C LM_7F79
LD H,A
LD L,C
LD (0x7A),HL
LD HL,0x0429
ADD HL,DE
LD A,(HL)
LD (0x79),A
LD A,(0x4C)
LM_799C:
@J  LM_7F79
LM_799F:
LD HL,0x4A
LD B,3
gmtas6:
LD A,(HL)
XOR 0x80
LD (HL),A
INC L
DJNZ gmtas6
RET
gmdcs1:
CALL gmdcs1b
gmdcs1b:
LD A,(0x042F)
LD C,0
CALL gmtas7
LD A,(0x0431)
LD C,3
CALL gmtas7
LD A,(0x0433)
LD C,6
gmtas7:
ADD A,A
LD (0x7A),A
LD A,0
RRA
XOR 0x80
LD L,LOW(0x16)
ADD HL,BC
XOR (HL)
JP M,gmts71
DEC L
DEC L
LD A,(0x7A)
ADD A,(HL)
LD (HL),A
RET NC
INC L
INC (HL)
RET
gmts71:
DEC L
DEC L
LD A,(0x7A)
LD D,A
LD A,(HL)
SUB D
LD (HL),A
INC L
LD A,(HL)
SBC A,0
LD (HL),A
LD D,0
RET NC
DEC L
XOR A
SUB (HL)
LD (HL),A
INC L
LD A,0
SBC A,(HL)
LD (HL),A
INC L
LD A,(HL)
XOR 0x80
LD (HL),A
RET''')

# ---- HITCH's square sum (M 7A1C, carry clear on entry from 45_hot's tests), FRS1, fq1, FRMIS, ANGRY, AN2, FR1,
# SESCP/SFS1, SFS2, HFS2/HFS1/HFL5/HFL1/HFL2 (M 7A1C-7BAB)
O('M',0x7A1C,0x7BAB,'''LD A,(0x9C)
@C LM_7DD9
LD H,A
LD A,(0x0C)
LD L,A
LD (0x7A),HL
LD A,(0x9F)
LM_7A29:
@C LM_7DD9
LD C,A
LD A,(0x0C)
LD HL,0x7A
ADC A,(HL)
LD (HL),A
LD A,C
INC L
ADC A,(HL)
JR C,gmtn10
LD (HL),A
LD E,2
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD HL,0x7B
CP (HL)
JR NZ,gmhi1
DEC E
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD HL,0x7A
CP (HL)
gmhi1:
gmtn10:
CCF
RET
LM_7A4A:
@C LB4_9FD3
LD A,28
LD (0x9F),A
LD HL,0x0E80
LD (0xA1),HL
LD A,(0x5B)
ADD A,A
SET 7,A
LD (0xBC),A
LM_7A5F:
LD A,0x60
LD (0xAA),A
LD A,0xE0
LD (0xB2),A
LD A,(0x75)
RLA
LD (0xB7),A
LD A,C
@J  LB4_9BA2
LM_7A70:
LD C,1
@C LM_7A4A
JR NC,gmfr1
LD A,(0x5B)
LD C,A
LM_7A79:
@C LB4_9629
LD HL,0x0841
ADD HL,BC
LD A,(HL)
@C LM_7A8F
LD E,0
LM_7A84:
@C LB4_9C43
LD HL,0x0C67
DEC (HL)
LD E,8
LM_7A8C:
@C LM_29C3
LM_7A8F:
CP 2
JR Z,gman2c
CCF
EX AF,AF'
LD IX,(0x38)
BIT 5,(IX+36)
JR Z,gman1
LD HL,0x0449
SET 2,(HL)
gman1:
LD E,32
LD A,(IX+32)
OR A
JR NZ,gman1b
EX AF,AF'
LD A,0
RET
gman1b:
OR 0x80
LD (IX+32),A
LD (IX+28),2
LD (IX+30),4
LD E,30
LD A,(0x85)
CP 11
CCF
RET NC
LD E,36
SET 2,(IX+36)
LD A,(IX+36)
SCF
RET
gman2c:
SCF
LD HL,0x0449
SET 2,(HL)
LD A,(HL)
RET
gmfr1:
LD A,201
@J  LB4_A5DC
LM_7AD0:
LD C,3
LM_7AD2:
LD A,0xFE
LM_7AD4:
LD (0x06),A
LD A,C
PUSH BC
LD HL,(0x36)
PUSH HL
LD HL,(0x38)
PUSH HL
LD HL,0x9C
LD DE,0x100
LD BC,37
LDIR
LD HL,(0x38)
LD DE,0x9C
LD C,37
LDIR
LD C,A
LD E,0xFF
LD A,(0x85)
CP 2
JR NZ,gmrx
PUSH BC
LD A,32
LD (0xB7),A
LD C,0
LD A,(0xA6)
@C gmsfs2
LD C,3
LD A,(0xA8)
@C gmsfs2
LD C,6
LD A,(0xAA)
@C gmsfs2
POP BC
gmrx:
LD A,(0x06)
LD (0xBC),A
LD HL,0xB9
SRL (HL)
SLA (HL)
LD A,C
CP 9
JR NC,gmnoil
CP 4
JR C,gmnoil
PUSH AF
SCF
LM_7B29:
@C LB4_A03B
ADD A,A
LD (0xBA),A
LD A,0xFF
RRA
LD (0xB9),A
LD A,C
AND 0x0F
LD (0xB7),A
POP AF
gmnoil:
@C LB4_9BA2
POP HL
LD (0x38),HL
PUSH DE
LD HL,0x100
LD DE,0x9C
LD C,LOW(37)
LDIR
POP DE
POP HL
LD (0x36),HL
POP BC
LD A,C
RET
gmsfs2:
ADD A,A
LD (0x7A),A
LD A,0
RRA
@J  LB4_B749
LM_7B5F:
LD (0x8C),A
LD A,(0x81)
PUSH AF
LD A,0
LM_7B66:
@C LB4_B9FB
POP AF
LD (0x81),A
LM_7B6C:
LD HL,LM_22BE
LD (HL),0xFF
LD HL,0x0080
LD (0x14),HL
LD L,0x60
LD (0x22),HL
XOR A
LD (0x8D),A
gmhfl5:
@C gmhfl1
LD HL,0x8D
INC (HL)
LD C,(HL)
LD L,A
LD A,C
CP 8
CCF
LD A,L
JR NZ,gmhfl5
LD HL,LM_22BE
LD (HL),0
RET
gmhfl1:
LD A,(0x8D)
AND 7
ADD A,8
LD (0x56),A
gmhfl2:
LD A,1
LD (0x5D),A
LM_7B9D:
@C LB4_9D0D
LD HL,0x56
SLA (HL)
RET C
LD A,(HL)
CP 160
JR C,gmhfl2
RET''')

# ---- STARS2 (side-view stardust, M 7BAB-7CB2). ST2 keeps PIXEL2's carry (M%'s exit carry reaches the main loop's DORND at
# B4 A092 when MCNT wraps). IX = SX+Y for the star's table bytes, set once per star (none of the callees touches IX);
# its table stores keep the flags (KILL2/ST5/STF1 chain DORND's carry from one call to the next, as the 6502 does)
O('M',0x7BAB,0x7CB2,"""@C LM_2FA4
LD A,C
CP 2
CCF
LD A,0
RRA
LD L,A
XOR 0x80
LD H,A
LD (0x91),HL
@C gmst2
LD A,(0xE3)
LD E,A
gmstl2:
LD IX,0x0BA0
ADD IX,DE
LD A,(IX+84)
LD (0x82),A
SRL A
SRL A
SRL A
LM_7BC6:
@C LB4_9403
LD A,(0x0C)
LD (0x9B),A
LD HL,0x92
XOR (HL)
LD (0x7B),A
LD A,(IX+21)
LD (0x0C),A
LD A,(IX+0)
LD (0x4A),A
LM_7BDB:
@C LM_7FB3
LD H,A
LD L,C
LD (0x7A),HL
LD A,(IX+42)
LD (0x4B),A
LD HL,0x73
XOR (HL)
LD L,0x43
LD C,(HL)
LM_7BEB:
@C LM_7D92
@C LM_7FB3
LD H,A
LD L,C
LD (0x3C),HL
LD A,H
LD C,(IX+63)
LD HL,(0x4A)
LD L,C
LD (0x7A),HL
LD HL,0x74
XOR (HL)
LD L,0x43
LD C,(HL)
@C LM_7D92
@C LM_7FB3
LD H,A
LD L,C
LD (0x3E),HL
LD A,H
LD HL,0x47
LD C,(HL)
INC L
XOR (HL)
@C LM_7D92
LD (0x79),A
LD HL,(0x3C)
LD (0x7A),HL
LD A,H
XOR 0x80
LM_7C1F:
@C LM_7F79
LD (0x3D),A
LD (IX+21),C
LD HL,(0x3E)
LD (0x7A),HL
LD A,H
@C LM_7F79
LD H,A
LD L,C
LD (0x7A),HL
XOR A
LD (0x0C),A
LD A,(0x86)
LM_7C3D:
@C LB4_890B
LD A,(0x3D)
LD (IX+0),A
LD (0x4A),A
AND 0x7F
XOR 0x7F
LD HL,0x9B
CP (HL)
CCF
JR NC,gmk2
JR Z,gmk2
LD A,(0x3F)
LD (IX+42),A
LD (0x4B),A
AND 0x7F
CP 116
JR NC,gmst5
gmstc2:
LM_7C5E:
@C LB4_892A
DEC E
JR Z,gmst2
@J  gmstl2
gmst2:
PUSH AF
LD HL,0x91
LD A,(0x86)
XOR (HL)
LD (0x86),A
LD A,(0x48)
XOR (HL)
LD (0x48),A
XOR 0x80
LD (0x49),A
LD A,(0x73)
XOR (HL)
LD (0x73),A
XOR 0x80
LD (0x74),A
POP HL
LD H,A
PUSH HL
POP AF
RET
gmk2:
@C LB4_A03B
LD (0x4B),A
LD (IX+42),A
EX AF,AF'
LD A,(0x91)
OR 115
LD (0x4A),A
LD (IX+0),A
EX AF,AF'
JR gmstf1
gmst5:
SCF
@C LB4_A03B
LD (0x4A),A
LD (IX+0),A
EX AF,AF'
LD A,(0x49)
OR 110
LD (0x4B),A
LD (IX+42),A
EX AF,AF'
gmstf1:
@C LB4_A03B
OR 8
LD (0x82),A
LD (IX+84),A
JR gmstc2""")

# ---- STARS6 (rear-view stardust, M 3C80-3D82). MLU1/MLU2 return the 6502 carry clear (MU11's CLC), so the SBC
# chains after them start with SCF (Z80 borrow); IY = SX+Y for the star's table bytes (no callee touches IY).
# (R6) the 6502's YY = (A R) (3E/3F) and ZZ = old SZ stores in the head are dead: LM_3CD7 rewrites YY as a word before
# any read, and both paths to the plot (gmstc6) set ZZ; nothing between reads them (dead-store census: none read).
O('M',0x3C80,0x3D82,"""@C LM_2FA4
LD A,(0xE3)
LD E,A
gmstl6:
LD IY,0x0BA0
ADD IY,DE
@C LB4_9400
LD A,(0x7A)
LD HL,0x0C
SRL (HL)
RRA
SRL (HL)
RRA
OR 1
LD (0x79),A
LD A,(IY+0)
LD (0x4A),A
LM_3C99:
@C LM_7E06
LD (0x3D),A
LD A,(IY+21)
LD HL,0x0C
SCF
SBC A,(HL)
LD (0x3C),A
LD A,(0x4A)
LD L,0x3D
SBC A,(HL)
LD (HL),A
@C LM_7E01
LD (0x3F),A
LD A,(IY+63)
LD HL,0x0C
SCF
SBC A,(HL)
LD (0x7A),A
LD A,(0x4B)
LD L,0x3F
SBC A,(HL)
LD (0x7B),A
CCF
LD A,(IY+105)
LD L,0x76
ADC A,(HL)
LD (IY+105),A
LD A,(IY+84)
INC L
ADC A,(HL)
LD (IY+84),A
LD A,(0x3D)
LD L,LOW(0x48)
XOR (HL)
LM_3CD7:
@C LM_7D90
@C LM_7FB3
LD H,A
LD L,C
LD (0x3E),HL
LD A,H
LD HL,0x49
XOR (HL)
@C LM_7D88
@C LM_7FB3
LD H,A
LD L,C
LD (0x3C),HL
LD A,(0x3F)
LD HL,0x74
XOR (HL)
LD L,0x43
LD C,(HL)
@C LM_7D92
LD (0x79),A
LD A,(0x3D)
LD (0x7B),A
XOR 0x80
LM_3CFE:
@C LM_7F10
LD HL,0x0C
SLA (HL)
RLA
LD (0x7C),A
LD A,0
RRA
LD L,0x7C
OR (HL)
@C LM_7FB3
LD (0x3D),A
LD (IY+21),C
LD HL,(0x3E)
LD (0x7A),HL
XOR A
LD (0x0C),A
LD A,(0x42)
LM_3D22:
@C LB4_890B
LD A,(0x3D)
LD (0x4A),A
LD (IY+0),A
LD A,(0x3F)
LD (IY+42),A
LD (0x4B),A
AND 0x7F
CP 110
JR NC,gmk6
LD A,(IY+84)
CP 160
JR NC,gmk6
LD (0x82),A
gmstc6:
LM_3D42:
@C LB4_892A
DEC E
RET Z
@J  gmstl6
gmk6:
SCF
@C LB4_A03B
RES 7,A
ADC A,10
LD (IY+84),A
LD (0x82),A
SRL A
JR C,gmst4
SRL A
LD A,252
RRA
LD (0x4A),A
LD (IY+0),A
@C LB4_A03B
LD (0x4B),A
LD (IY+42),A
JR gmstc6
gmst4:
@C LB4_A03B
LD (0x4A),A
LD (IY+0),A
SRL A
LD A,230
RRA
LD (0x4B),A
LD (IY+42),A
JR gmstc6""")

# ---- MAS1 (Z and the carry as the 6502: RES/INC/DEC for its AND), m/MAS2 (no caller reads their carry), MAS3
# (M 3D82-3DD2)
O('M',0x3D82,0x3DD2,"""LD HL,0x9C
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
ADD HL,HL
LD (0x57),HL
LD A,0
RRA
LD (0x59),A
LD IY,0x9C
ADD IY,BC
LM_3D93:
@C LM_3DD2
LD (IY+2),A
LD HL,(0x57)
LD (IY+0),L
LD (IY+1),H
LD E,H
RES 7,A
INC A
DEC A
RET
LM_3DA3:
XOR A
LM_3DA5:
LD HL,0x0402
ADD HL,DE
OR (HL)
INC HL
INC HL
INC HL
OR (HL)
INC HL
INC HL
INC HL
OR (HL)
AND 0x7F
RET
LM_3DB1:
LD HL,0x0401
ADD HL,DE
LD A,(HL)
@C LM_7DD9
LD (0x7A),A
LD HL,0x0404
ADD HL,DE
LD A,(HL)
@C LM_7DD9
LD HL,0x7A
ADC A,(HL)
JR C,gmma30
LD (HL),A
LD HL,0x0407
ADD HL,DE
LD A,(HL)
@C LM_7DD9
LD HL,0x7A
ADC A,(HL)
RET NC
gmma30:
LD A,0xFF
RET""")

# ---- MLS2/MLS1/MULTS (M 7D88-7DD7): A = (A&127)*(X&31) by quarter squares, sign from T; Y (E) untouched, X = the
# QS index as the 6502 leaves it. Only the stardust calls these, and reads neither flags nor X afterwards.
# (R6) no P = X at MLS1 (7D92): every exit writes P (gmml1/gmml0's low byte, gmmu6's P = 0) before any read.
O('M',0x7D88,0x7DD7,"""LD HL,(0x3C)
LD (0x7A),HL
LM_7D90:
LD HL,0x47
LD C,(HL)
LM_7D92:
LM_7D94:
LD (0x7C),A
AND 0x7F
JR Z,gmmu6
LD B,A
LD A,C
AND 31
LD D,A
ADD A,B
LD L,A
LD A,B
SUB D
JR Z,gmml0
JR NC,gmml1
NEG
gmml1:
LD H,HIGH(LM_7000)
LD B,(HL)
LD D,L
LD L,A
LD A,B
SUB (HL)
LD (0x0C),A
LD B,L
LD L,D
LD H,HIGH(LM_7200)
LD A,(HL)
LD L,B
SBC A,(HL)
JR gmml5
gmml0:
LD H,HIGH(LM_7000)
LD A,(HL)
LD (0x0C),A
LD H,HIGH(LM_7200)
LD A,(HL)
gmml5:
LD B,0
LD D,B
LD HL,0x7C
BIT 7,(HL)
RET Z
OR 0x80
RET
gmmu6:
LD H,A
LD L,A
LD (0x0C),HL
RET""")

# ---- MU1, MLU1/MLU2/MLU3, MULTU/MU11 (M 7DFC-7E5D): P*Q by quarter squares, X = P+T+1 as the 6502 (T = Q-1;
# MLU2 with Q = 0 gives the 6502's QS(256+P)-QS(P)). (R6) MLU2 (7E0B) does not store P = A AND &7F: MU11 keeps it
# in B and writes P (the product's low byte) before returning. Exit A = high byte, P = low, X = 0, Y kept, carry clear,
# Z set (CP A). mu7's Y slot is not written (mlqh, its only other reader, is dead).
O('M',0x7DFC,0x7E5D,"""LD A,C
LD (0x0C),A
OR A
RET
LM_7E01:
LD HL,0x0BCA
ADD HL,DE
LD A,(HL)
LD (0x4B),A
LM_7E06:
LD HL,0x79
LD C,(HL)
DEC C
LD L,0x7C
LD (HL),C
LM_7E0B:
AND 0x7F
JR gmmu11
LM_7E11:
LD A,(0x79)
LD C,A
OR A
JR Z,LM_7DFC
DEC A
LD (0x7C),A
LD A,(0x0C)
gmmu11:
LD B,A
LD A,(0x7C)
SCF
ADC A,B
LD C,A
LD A,B
LD B,HIGH(LM_7000)
JR NC,gmmu4a
INC B
gmmu4a:
LD HL,0x79
SUB (HL)
JR NC,gmmu4
NEG
gmmu4:
LD L,A
LD H,HIGH(LM_7000)
LD A,(BC)
SUB (HL)
LD (0x0C),A
INC B
INC B
INC H
INC H
LD A,(BC)
SBC A,(HL)
LD BC,0
LD D,B
CP A
RET
ASSERT LM_7200==LM_7000+512""")

# ---- FMLTU2 (M 7E5D-7E67): falls into FMLTU (40_logic). Its AND clears the carry the 6502 keeps: both callers
# (CIRCLE2) have it clear or dead there.
O('M',0x7E5D,0x7E67,"""AND 0x1F
LD C,A
LD HL,LHZ_D731
ADD HL,BC
LD A,(HL)
LD (0x79),A
LD A,(0x56)""")
refs['HZ'].add(0xD731)

# ---- MUT1, MULT12, TIS1 (M 7F10-7F14, 7F53-7F5D, 7FDC-7FE3)
O('M',0x7F10,0x7F14,"""LD HL,0x3C
LD C,(HL)
LD L,0x7A
LD (HL),C""")
O('M',0x7F53,0x7F5D,"""@C LM_7F14
LD H,A
LD A,(0x0C)
LD L,A
LD (0x7A),HL
RET""")
O('M',0x7FDC,0x7FE3,"""LD HL,0x79
LD (HL),C
XOR 0x80
@C LM_7F79""")

# ---- M%'s rare tails MA77..MA66 (45_hot's straight run jumps in at LM_3320/3393/33C4/33D1/3410/3424/342D) and
# SPIN/SPIN2 (M 330F-345B). Carry: MAS3's into BCS and EOR/ADC, FAROF2's into BCC; SPIN hands its caller's carry to
# DORND untouched and returns DORND's (or SFS1's), as the 6502: BURN's SPIN chain reads each one.
O('M',0x330F,0x345B,"""@C LM_3639
LD HL,0x0C5E
SLA (HL)
@J M gmma77
@C LM_3603
gmma77:
LD A,(0x84)
AND 7
JR NZ,gmma22
LM_3320:
LD A,(0xD7)
LD C,A
OR A
@J P gmb
LD A,(0xD6)
LD C,A
LM_3326:
@C LB4_9A09
LD A,C
LD (0xD6),A
LD A,(0xD5)
LD C,A
LM_332D:
@C LB4_9A09
LD A,C
LD (0xD5),A
gmb:
LD A,(0x0C5F)
LD HL,0xD7
SCF
ADC A,(HL)
JR C,gmpaen1
LD (HL),A
gmpaen1:
LD A,(0x0873)
OR A
JR NZ,gmma23s
LD A,(0x84)
AND 31
JR NZ,gmma93
LD A,(0x0850)
OR A
JR NZ,gmma23s
LD E,A
LM_334D:
@C LM_3DA5
JR NZ,gmma23s
LD HL,0x0400
LD DE,0x9C
LD BC,29
LDIR
LD E,9
LM_335F:
@C LM_3D82
JR NZ,gmma23s
LD C,3
LD E,11
@C LM_3D82
JR NZ,gmma23s
LD C,6
LD E,13
@C LM_3D82
JR NZ,gmma23s
LD A,192
LM_3378:
@C LB4_A2E0
JR NC,gmma23s
LM_337D:
@C LB4_9B4A
LM_3380:
@C LB4_9B5B
gmma23s:
@J  gmma23
gmma22:
LD A,(0x0873)
OR A
JR NZ,gmma23s
LD A,(0x84)
AND 31
gmma93:
CP 10
JR NZ,gmma29
LM_3393:
LD A,50
LD HL,0xD7
CP (HL)
JR C,gmm1
ADD A,A
LM_339A:
@C LB4_A5DC
gmm1:
LD A,0xFF
LD (0x0C21),A
LD E,0
LM_33A3:
@C LM_3DA3
JR NZ,gmma23
LM_33A8:
@C LM_3DB1
JR C,gmma23
SCF
SBC A,36
JR C,gmma28
LD (0x7A),A
LM_33B3:
@C LB4_A7E1
LD A,(0x79)
LD (0x0C21),A
OR A
JR NZ,gmma23
gmma28:
@J  LB4_A2F2
gmma29:
CP 15
JR NZ,gmma33
LM_33C4:
LD A,(0x0871)
OR A
JR Z,gmma23
LD A,123
JR gmma34
gmma33:
CP 20
JR NZ,gmma23
LM_33D1:
LD A,30
LD (0x0874),A
LD A,(0x0850)
OR A
JR NZ,gmma23
LD E,0x25
LM_33DD:
@C LM_3DA5
JR NZ,gmma23
LM_33E2:
@C LM_3DB1
CPL
ADC A,30
LD (0x0874),A
JR C,gmma28
CP 224
JR C,gmma23
LD A,(0x0C5D)
OR A
JR Z,gmma23
LD A,(0x77)
SRL A
LD HL,0x0C41
ADC A,(HL)
CP 70
JR C,gmm2
LD A,70
gmm2:
LD (HL),A
LD A,160
gmma34:
LM_3408:
@C LB4_A5DC
gmma23:
LD A,(0x0875)
OR A
JR Z,gmma16
LM_3410:
LD A,(0x0878)
CP 8
JR NC,gmma16
LM_3417:
@C LB4_95E1
XOR A
LD (0x0875),A
gmma16:
LD A,(0x0872)
OR A
JR Z,gmma69
LM_3424:
@C LB4_9A0C
JR Z,gmma70
gmma69:
LD A,(0x46)
OR A
JR Z,gmma66
LM_342D:
LD E,7
@C LM_29C3
LD HL,0x46
DEC (HL)
JR NZ,gmma66
gmma70:
LM_3436:
@C LB4_BB80
gmma66:
LD A,(0x81)
INC A
DEC A
RET NZ
LM_343D:
@J  LM_38DE
LM_3440:
@C LB4_A03B
INC A
DEC A
RET P
PUSH AF
LD A,E
LD C,A
LD E,0
LD HL,(0x36)
AND (HL)
AND 15
LD L,A
POP AF
LD A,L
LM_344D:
LD (0x8A),A
INC A
DEC A
RET Z
gmspl:
XOR A
LM_3453:
@C LM_7AD4
LD HL,0x8A
DEC (HL)
JR NZ,gmspl
RET""")

# ---- BOMBOFF, BOMBEFF2/BOMBEFF/BOMBON (M 3603-366D), MT14/MT15 (M 368B-3698). DORND's carry in BOMBL2 is the
# 6502's (CPY #10 clear on the loop branch); BOMBOFF keeps the carry it was given when QQ11 is set (INC/DEC) and
# leaves it set after its loop, as the 6502.
# (R6) BOMBOFF's line loop (BOMBL1: XX12 -> X1/Y1, the table's point -> X2/Y2 and XX12, LOIN through H_LL's
# QQ11 OR GFORCE hook LM_2953) drew nothing on the CPC: BOMBOFF goes on only with QQ11 = 0, and GFORCE is non-zero only
# inside HFS1 (set, CIRCLE2's rings, cleared), which never calls it, so the hook always returned at once and the
# lightning is the frame layer's (F_BOMB through LM_2948).  Its stores were all dead (X1..Y2 at every snapshot, in
# the gate's and the cov sessions' dead-store census; XX12 read only by the loop's own next call).  The loop and the
# hook are gone; the exit is the loop's: A = Y = 10, Z set (CPY #10), carry set (BOMBL2's DORND reads it).
for _a in (0x3677,0x3680,0x3681,0x366D,0x74C6,0x74C7): refs['M'].add(_a)
O('M',0x3603,0x366D,"""CALL zicol
DB 0xFF
LD A,(0x81)
INC A
DEC A
RET NZ
LM_360B:
@C LM_2948
LD E,10
LD A,E
CP A
SCF
RET
LM_3639:
CALL gmbe2
gmbe2:
CALL LM_363F
LM_363F:
LD E,6
LM_3641:
@C LM_29C3
@C LM_3603
LM_3647:
LD E,0
gmbl2:
@C LB4_A03B
RES 7,A
ADC A,3
LD HL,LM_3681
ADD HL,DE
LD (HL),A
LD A,C
AND 31
LD HL,LM_366D
ADD HL,DE
ADD A,(HL)
LD HL,LM_3677
ADD HL,DE
LD (HL),A
INC E
LD A,E
CP 10
CCF
JR NC,gmbl2
LD HL,LM_3680
LD (HL),0
LD C,0xFF
LD HL,LM_3677
LD (HL),C
@J  LM_3603""")
O('M',0x368B,0x3698,"""LD A,0x80
JR gmmt
LM_368E:
XOR A
gmmt:
LD (LM_74C6),A
ADD A,A
LD (LM_74C7),A
RET""")

# ---- HLOIN2 (RTS: no caller, dropped), BLINE (the entry carry feeds ADC K4; every path reaches BL7 with the 6502 carry clear, so its
# ADC STP is an ADD; CLIP2 is entered with A = XX15+5 = K6+1, as CLIP leaves it for its second entry), FLIP (M 3822-38DE); pxpatd (M 2FA0-2FA4, falls into 45_hot's pxpat)
O('M',0x3822,0x38DE,"""LM_3823:
LD HL,(0x66)
LD (0x4C),HL
LD A,C
LD HL,0x22
ADC A,(HL)
LD (0x50),A
LD (0x66),A
LD A,(0x23)
LD L,0x7C
ADC A,(HL)
LD (0x51),A
LD (0x67),A
LD HL,(0x64)
LD (0x4A),HL
LD HL,(0x68)
LD (0x64),HL
LD (0x4E),HL
LD A,H
LD HL,0x89
BIT 7,(HL)
JR Z,gmbl1x
INC (HL)
gmbl5:
LD A,(0x5D)
LD E,A
LD HL,0x097D
ADD HL,DE
LD A,(HL)
INC A
JR Z,gmbl7
INC HL
LD (HL),0xFF
LD HL,0x5D
INC (HL)
JR NZ,gmbl7
gmbl1x:
LD HL,0x0C22
LD (HL),0
LM_3868:
@C LB4_B477
JR C,gmbl5
LD A,(0x0C22)
OR A
JR NZ,gmbl12
gmbl9:
LD A,(0x5D)
LD E,A
LD HL,0x097D
ADD HL,DE
LD A,(HL)
INC A
JR NZ,gmbl8
LD HL,0x087E
ADD HL,DE
LD A,(0x4A)
LD (HL),A
INC H
LD A,(0x4B)
LD (HL),A
INC E
gmbl8:
LD HL,0x087E
ADD HL,DE
LD A,(0x4C)
LD (HL),A
INC H
LD A,(0x4D)
LD (HL),A
INC E
LD A,E
LD (0x5D),A
LD A,(0x81)
LD HL,LM_22BE
OR (HL)
JR NZ,gmbl10
gmbl11:
LD A,(0x83)
OR A
JR NZ,gmbl5
gmbl7:
LD A,(0x8A)
LD HL,0x8C
ADD A,(HL)
LD (0x8A),A
RET
gmbl10:
LM_38A4:
@C LB4_823F
JR gmbl11
gmbl12:
LD HL,(0x4A)
PUSH HL
LD HL,(0x4C)
LD (0x4A),HL
POP HL
LD (0x4C),HL
JR gmbl9
LM_38BC:
@C LM_2FA0
LD A,(0xE3)
LD E,A
gmfll1:
LD IX,0x0BA0
ADD IX,DE
LD C,(IX+42)
LD A,(IX+0)
LD (0x4B),A
LD (IX+42),A
LD A,C
LD (0x4A),A
LD (IX+0),A
LD A,(IX+84)
LD (0x82),A
LM_38D7:
@C LB4_892A
DEC E
JR NZ,gmfll1
RET""")
O('M',0x2FA0,0x2FA4,"LD A,250\nLD (17),A")

# ---- bank trampolines (43_logic4's _nztr/_nztk forms): T_LINE, T_INIT; T_DOT, T_GAME, T_FLARE by hand
# (M 234C-237F, 23BA-2440, 2453-2466)
for _a in (0x22BB,0x22BC,0x22BD,0x22CC,0x22CD,0x22CE,0x22CF,0x22D0,0x22D1,0x22D2,0x2466,0x2467,0x2551,0x25C4,0x25C6): refs['M'].add(_a)
_nztk(0x23BA,0x23D5,0x85,'LM_247F','LA_8A48')
O('M',0x2453,0x2466)        # (no caller left)
O('M',0x23D5,0x240C,"""LD HL,LM_22CB
BIT 7,(HL)
JR Z,gmtd1
LD (LM_22D3),A
LD A,E
CP 192
JR NC,gmtd0
PUSH BC
PUSH DE
INC A
CP 192
JR C,gmtd2
DEC A
gmtd2:
LD C,A
LD A,E
LM_23FA:
@C LB5d_8F15
POP DE
POP BC
gmtd0:
LD A,(LM_22D3)
gmtd1:
LM_2406:
@C LB5_B3C0
@J  LM_22D4""")
# (R7) T_GAME's ACCCON X bit (GPX) by AND 4 without keeping the carry: neither callee reads it (PTCLR 98B9 loads
# and RRCAs first; LL42P's bzxt16 / XOR A), so the PUSH AF : LD L,A : POP AF : LD A,L dance is gone
# (frameZP) GPCT (&22BC) no longer keeps R_CT (&0C) round the game call: no frame code reads &0C (R_DISCROWS, R_POLY,
# R_DOT clip with immediates), and the cpce census over the gate and all cov sessions saw no in-window access to &0C
# but ff5's write and this keep; F_FRAME does not keep &0C either (dead at MLOOP)
O('M',0x240C,0x2440,"""LD L,A
LD H,C
LD (gmtgm+1),HL
LD A,(zaccv)
AND 4
LD (LM_22BB),A
CALL zacc_trb
LD HL,LM_22BD
DEC (HL)
gmtgm:
CALL zbadcall
LD HL,LM_22BD
INC (HL)
LD A,(LM_22BB)
CALL zacc_tsb
@J  LM_22D4""")
# (R7) T_FLARE's LD A,6 (GFXBANK) gone: R_FLARE (B6 AF5F) starts LD A,E, so it reads no A
O('M',0x234C,0x237F,"""LM_2353:
@C LB6_AF5F
JR NC,gmtfl9
LD A,5
LD HL,LM_22D3
LD (HL),C
ASSERT HIGH(LM_22CB)==HIGH(LM_22D3)
LD L,LOW(LM_22CB)
BIT 7,(HL)
JR Z,gmtfl1
PUSH DE
@C LB5d_8F22
POP DE
gmtfl1:
LD HL,LM_22D3
LD L,(HL)
LD H,A
LD A,E
CP L
LD A,H
JR Z,gmtfl2
CCF
JR C,gmtfl9
gmtfl2:
@C LB5_B2C0
LD HL,LM_22D3
LD E,(HL)
@C LB5_B2C0
gmtfl9:
@J  LM_22D4""")

# ---- tk_y, tk_line, T_KFRAME (M 2468-2551); T_KOFF, T_KCOMMIT, T_KROWS, T_KPRE, k_setbuf7 (M 2553-25C4).
# A at each exit as the 6502 leaves it (T_KFRAME's tkf3 paths hand it on); tX/tY by PUSH (dead bytes). k_setbuf7
# writes two words: 57_gB4c's k_pre reads its seven k_pd operands as two (gc_kdl, gc_kdr; asserted), and its one
# caller (T_KFRAME) reads no flag after it.
O('M',0x2468,0x2551,"""LD HL,LM_22CB
BIT 7,(HL)
RET Z
PUSH BC
PUSH DE
LD A,E
LD C,A
LM_2475:
@C LB5d_8F15
POP DE
POP BC
RET
LM_247F:
LD C,0
LD A,(0x0FC2)
LD HL,0x0FC6
CP (HL)
LD A,(0x0FC3)
LD L,0xC7
SBC A,(HL)
JP PO,gmtk0
XOR 0x80
gmtk0:
JP M,gmtkl1
LD C,4
gmtkl1:
LD L,LOW(0x0FC3)
ADD HL,BC
LD A,(HL)
INC A
DEC A
JP M,gmtkl2
JR NZ,gmtkl8
DEC HL
LD A,(HL)
CP 192
JR NC,gmtkl8
JR gmtkl3
gmtkl2:
XOR A
gmtkl3:
LD (LM_2467),A
LD A,C
XOR 4
LD C,A
LD HL,0x0FC3
ADD HL,BC
LD A,(HL)
INC A
DEC A
JP M,gmtkl8
JR NZ,gmtkl4
DEC HL
LD A,(HL)
CP 192
JR C,gmtkl5
gmtkl4:
LD A,191
gmtkl5:
LD C,A
LD A,(LM_2467)
LM_24C9:
@C LB5d_8F15
gmtkl8:
LD A,0x85
RET
LM_24D4:
LD (LM_22D3),A
LD A,(0x0850)
OR A
@J Z LM_2553
LD HL,LB6_8019
LD C,(HL)
gmtkf1:
DEC C
@J M LM_2553
LD HL,LB6_801A
ADD HL,BC
LD A,(HL)
CP 2
JR Z,gmtkf2
CP 33
JR NZ,gmtkf1
gmtkf2:
LD HL,LB6_B4CD
ADD HL,BC
LD A,(HL)
SUB 2
JR NC,gmtkf1
LD HL,LM_22D2
LD A,(HL)
OR A
JR Z,gmtkf4
DEC (HL)
@J  LM_2553
gmtkf4:
ASSERT HIGH(LM_22CB)==HIGH(LM_22D2) && HIGH(LM_22D1)==HIGH(LM_22CB)
LD L,LOW(LM_22CB)
BIT 7,(HL)
JR Z,gmtkf6
LD A,(LM_22D1)
CP 3
JR C,gmtkf5
LD A,(LM_22D0)
CP 16
JR NC,gmtkf7
LD A,4
LD (LM_22D2),A
@J  LM_2553
gmtkf6:
LD (LM_22D1),A
gmtkf5:
LD L,LOW(LM_22D1)
INC (HL)
gmtkf7:
XOR A
LD (LM_22D0),A
LD A,(LM_22D3)
LM_2530:
@C LM_25A7
LD A,(LM_22D3)
LD C,A
LD HL,LM_2551
ADD HL,BC
LD A,(HL)
LD (LM_22CC),A
CPL
LD (LM_22CD),A
LD A,0xFF
LD (LM_22CE),A
XOR A
LD (LM_22CF),A
LD A,0x80
LD (LM_22CB),A
@J  LM_22D4""")
# (R6) T_KPRE's two &F4 stores (LM_2595/259C) gone, as the others in R5: &F4 is never read on the CPC
# (R7) T_KOFF's and T_KCOMMIT's LD A,5 (RASTBANK) gone: k_clear (B5d 8F22) and k_commit (8EF7) read no A and
# leave it (XOR A; LD A,L = &FF) for tback
_kpd=[lab('B7',a) for a in (0xB673,0xB6DF,0xB771,0xB680,0xB754,0xB776,0xB702)]
O('M',0x2553,0x25C4,f"""LD HL,LM_22CB
BIT 7,(HL)
RET Z
LD (HL),0
LM_2562:
@C LB5d_8F22
@J  LM_22D4
LM_2569:
LD HL,LM_22CB
BIT 7,(HL)
RET Z
LM_2575:
@C LB5d_8EF7
@J  LM_22D4
LM_257B:
LD HL,LM_22CB
BIT 7,(HL)
RET Z
PUSH DE
LM_258C:
@C LB5d_8F15
POP DE
@J  LM_22D4
LM_2595:
LM_259C:
@C LB7_B605
LD C,0x85
RET
LM_25A7:
ASSERT ({_kpd[0]})==({_kpd[1]}) && ({_kpd[0]})==({_kpd[2]}) && ({_kpd[3]})==({_kpd[4]}) && ({_kpd[3]})==({_kpd[5]}) && ({_kpd[3]})==({_kpd[6]})
ASSERT LM_25C6==LM_25C4+2
LD C,A
LD HL,LM_25C4
ADD HL,BC
LD A,(HL)
LD ({_kpd[0]}),A
; (bankimpl) HL afresh: the store above is a cross-segment SMC store (link.py: LD HL,t : CALL zw<s>_<k>, HL lost)
; when the partition puts k_pre (bank 7) elsewhere, as the stock 6128's four banks do
LD HL,LM_25C4+2
ADD HL,BC
LD A,(HL)
LD ({_kpd[3]}),A
RET""")

# ---- MA (M 3141-315D: BOMB's kill test before MA21, falls into it)
O('M',0x3141,0x315D,"""LD A,E
CP 4
@J Z LM_315D
CP 0x3A
@J Z LM_315D
CP 0x3E
@J NC LM_315D
LD A,(0xBB)
AND 0x20
@J NZ LM_315D
LD HL,0xBB
SET 7,(HL)
LD A,(0x85)
LD C,A
LM_315A:
@C LB4_BB9C""")

# ---- MA ISDK/scoop/collision (M 3179-3223; falls into 50_b4's PLUT test). OOPS's carry: bit 0 of INWK+35 on the
# MA58 path, clear on MA67's; the scoop's ADCs take tnpr1's (clear) carry.  (R8) The INWK+0/3/6 sign OR is TACTICS'
# gmtz (by @C: H is not trusted after it).
O('M',0x3179,0x3223,"""@C gmtz
JP M,gmma65
LD L,A
LD A,(0x85)
LD C,A
OR A
JP M,gmma65
LD A,C
CP 2
LD A,L
JR Z,gmisdk
AND 0xC0
JR NZ,gmma65
LD A,C
CP 1
JR Z,gmma65
LD A,(0x0C5D)
LD HL,0xA1
AND (HL)
JP P,gmma58
LD A,C
CP 5
JR Z,gmoily
LD E,0
LD HL,(0x36)
LD A,(HL)
SRL A
SRL A
SRL A
SRL A
JR Z,gmma58
ADC A,1
JR gmslvy2
gmoily:
SCF
LM_31AA:
@C LB4_A03B
AND 7
gmslvy2:
LM_31AF:
@C LB7c_86B0
JR C,gmma59
LD L,A
LD A,(0x0C95)
LD E,A
LD A,L
LD HL,0x0C4B
ADD HL,DE
ADC A,(HL)
LD (HL),A
LD A,E
ADC A,0xD0
LM_31C2:
@C LB4_A5DC
LD HL,0xC0
SET 7,(HL)
gmma65:
JR gmma26
gmisdk:
LD A,(0x0449)
AND 4
JR NZ,gmma62
LD A,(0xAA)
CP 0xD6
JR C,gmma62
LM_31DA:
@C LB4_A3AA
LD A,(0x4C)
CP 89
JR C,gmma62
LD A,(0xAC)
AND 0x7F
CP 80
JR C,gmma62
LM_31EB:
@J  LB7c_8084
gmma62:
LD A,(0x75)
CP 5
JR C,gmma67
@J  LB4_A2F2
gmma59:
LM_31F7:
@C LB4_BBB9
LD HL,0xBB
SET 7,(HL)
JR gmma26
gmma67:
LD A,1
LD (0x75),A
LD A,5
OR A
JR gmma63
gmma58:
LD HL,0xBB
SLA (HL)
SCF
RR (HL)
LD A,(0xBF)
SCF
RRA
gmma63:
LM_3212:
@C LB4_9B00
@C LB4_BBB9
gmma26:
LD A,(0xC0)
OR A
JP P,gmma26b
LM_321C:
@C LB4_8101
gmma26b:
LD A,(0x81)
OR A
@J NZ LM_3292""")

# ---- MA (M 3229-3292: HITCH's verdict, missile lock, laser hits, BURN; falls into 43_logic4's MA15). The SPIN
# chain's carries are the 6502's (CCF after each CP that feeds it).
O('M',0x3229,0x3292,"""@J NC LM_328F
LM_322B:
LD A,(0x0876)
INC A
DEC A
JR Z,gmma47
LM_3230:
@C LM_2970
LD A,(0x7D)
LD C,A
LD E,3
LM_3237:
@C LB4_9C45
gmma47:
LD A,(0x5A)
INC A
DEC A
JR Z,LM_328F
LD C,15
LM_3240:
@C LB4_BBBE
LD A,(0x85)
CP 2
JR Z,gmma14b
CP 0x1F
JR C,gmburn
LD A,(0x5A)
CP 0x17
JR NZ,gmma14b
LD HL,0x5A
SRL (HL)
SRL (HL)
gmburn:
LD A,(0xBF)
LD HL,0x5A
SUB (HL)
JR NC,gmma14
LD L,LOW(0xBB)
SET 7,(HL)
LD A,(0x85)
CP 7
CCF
JR NZ,gmnosp
LD A,(0x5A)
CP 0x32
CCF
JR NZ,gmnosp
LM_326F:
@C LB4_A03B
LD C,8
PUSH AF
AND 3
LD L,A
POP AF
LD A,L
LM_3276:
@C LM_344D
gmnosp:
LD E,4
LM_327B:
@C LM_3440
LD E,5
LM_3280:
@C LM_3440
LD A,(0x85)
LD C,A
LM_3285:
@C LB4_BB9C
gmma14:
LD (0xBF),A
gmma14b:
LD A,(0x85)
LM_328C:
@C LM_7A8F
LM_328F:
@C LB4_AB77""")

# ---- MAC1's kill bookkeeping (M 32A0-32CC): FIST, bounty (MCASH), MESS, KS1S
O('M',0x32A0,0x32CC,"""AND 0x20
@J Z LM_32CC
LD A,(0xC0)
AND 0x40
LD HL,0x0C68
OR (HL)
LD (HL),A
LD A,(0x087C)
LD HL,0x0873
OR (HL)
JR NZ,LM_32C9
LD E,10
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
OR A
JR Z,LM_32C9
LD C,A
INC HL
LD E,(HL)
LM_32C1:
@C LB7c_912C
LD A,0
LM_32C6:
@C LB4_A5DC
LM_32C9:
@J  LB4_9E7D""")

# ---- pr2/TT11/BPRNT/TT30, TT35's shift (M 7400-7437, 7440-7454), TT37's tail (M 748A-74C3). BPRNT's PHP (PUSH AF)
# is popped once, at XX17 = 0: the jumps inside that loop are plain JP (they bind the pieces: a far @J frame would
# sit on top of the pushed flags). The 5-byte K:S doubling (TT35's three ASL/ROL runs, two in these ranges) is one
# subroutine, gmk2x (plain CALL; its carry out is dead at both sites: ASL or SLA next).
O('M',0x7400,0x7437,"""LD A,3
LM_7402:
LD E,0
LM_7404:
LD (0x78),A
LD HL,0
LD (0x56),HL
LD H,C
LD L,E
LD (0x58),HL
LD A,C
LM_7410:
LD HL,0x7C
LD (HL),11
PUSH AF
JR NC,gmtt30
DEC (HL)
LD L,0x78
DEC (HL)
gmtt30:
LD A,11
LD (0x7F),A
LD HL,0x78
SUB (HL)
LD (HL),A
INC (HL)
LD E,0
XOR A
LD (0x7B),A
JR LM_746C
gmk2x:
LD HL,0x59
SLA (HL)
DEC L
RL (HL)
DEC L
RL (HL)
DEC L
RL (HL)
LD L,0x7B
RL (HL)
RET
LM_742D:
CALL gmk2x""")
O('M',0x7440,0x7454,"""LD A,(0x7B)
LD (0x4E),A
CALL gmk2x
LD L,0x59
SLA (HL)
DEC L
RL (HL)
DEC L
RL (HL)""")
O('M',0x748A,0x74C3,"""LD A,(0x4E)
LD (0x7B),A
INC E
JR LM_746C
LM_7492:
LD A,E
INC A
DEC A
JR NZ,gmtt32
LD A,(0x7C)
INC A
DEC A
JR Z,gmtt32
LD HL,0x78
DEC (HL)
JP P,gmtt34
LD A,0x20
JR gmtt34b
gmtt32:
LD E,0
LD HL,0x7C
LD (HL),0
ADD A,0x30
gmtt34b:
LM_74A8:
@C LM_74CF
gmtt34:
LD HL,0x7C
DEC (HL)
JP P,gmtt34c
INC (HL)
gmtt34c:
LD L,0x7F
DEC (HL)
RET M
JR NZ,gmtt35j
POP AF
JR NC,gmtt35j
LD A,0x2E
LM_74BC:
@C LM_74CF
gmtt35j:
JP LM_742D""")

# ---- TT26's buffered path (M 74F8-7598, after 45_hot's head): BUF, word wrap (DA1..DAL4), DAS1, DA6; DA7 is
# BELL's override's LM_759B. Plain JR/JP/CALL inside the pushed X/Y region (see above).
O('M',0x74F8,0x7598,"""LD HL,LM_74C6
BIT 6,(HL)
JR NZ,gmda0
CP 12
JR Z,LM_750E
gmda0:
LD L,A
LD A,(LM_74C7)
LD C,A
LD A,L
LD HL,0x0B46
ADD HL,BC
LD (HL),A
LD HL,0x0A
LD C,(HL)
LD HL,LM_74C7
INC (HL)
SCF
CCF
RET
LM_750E:
PUSH BC
PUSH DE
gmda5:
LD A,(LM_74C7)
LD C,A
OR A
JP Z,gmda6b
CP 0x1F
JP C,gmda6
LD HL,0x0B
SRL (HL)
gmda11:
LD A,(0x0B)
OR A
JP M,gmda11b
LD A,0x40
LD (0x0B),A
gmda11b:
LD E,0x1D
gmdal1:
LD A,(0x0B64)
CP 0x20
JR Z,gmda2
gmdal2:
DEC E
JP M,gmda11
JR Z,gmda11
LD HL,0x0B46
ADD HL,DE
LD A,(HL)
CP 0x20
JR NZ,gmdal2
LD HL,0x0B
SLA (HL)
JP M,gmdal2
LD A,E
LD (0x0A),A
LD A,(LM_74C7)
LD E,A
gmdal6:
LD HL,0x0B46
ADD HL,DE
LD B,(HL)
INC HL
LD (HL),B
DEC E
LD A,E
LD HL,0x0A
CP (HL)
JR NC,gmdal6
LD A,B
LD B,0
LD HL,LM_74C7
INC (HL)
gmdal3:
LD HL,0x0B46
ADD HL,DE
CP (HL)
JR NZ,gmdal1
DEC E
JP P,gmdal3
JR gmda11
gmda2:
LD C,0x1E
CALL gmdas1
LD A,12
LM_7562:
@C LM_2B19
LD A,(LM_74C7)
CCF
SBC A,0x1E
LD (LM_74C7),A
LD C,A
JR Z,gmda6b
INC C
LD HL,0x0B65
LD DE,0x0B46
LDIR
LD D,B
JP gmda5
gmdas1:
LD E,0
gmdal5:
LD HL,0x0B46
ADD HL,DE
LD A,(HL)
LM_7584:
@C LM_2B19
INC E
DEC C
JR NZ,gmdal5
RET
gmda6:
CALL gmdas1
gmda6b:
LD A,C
LD (LM_74C7),A
POP DE
POP BC
LD A,12
@J  LM_759B""")

# ---- frame-layer glue (M 2838-2974): H_STAR/hst9 and H_STAROFF/hso8 with their opcode slots (LM_283B, LM_285F:
# DB &21 / DW target, patched to JP by pxpat and copied by STARS1), H_LL42/H_EE31, the QQ11|GFORCE hooks (gmqg:
# A = QQ11 OR GFORCE, N/Z from it, carry kept, as the 6502's ORA; PLA:PLA = CALL zdrop), WSCAN/DELL1K, DELAY,
# BOOP, BEEP. R_SX/R_SY/R_SS are indexed by L (Y <= NOST = 20: no page crossing).
# (R8) gmqgd is a hook's CALL gmqg : RET NZ : CALL zdrop in one plain call: with NZ its POP HL : RET is the hook's
# RET NZ (flags as gmqg left them); with Z, JP zdrop drops the hook's return address under gmqgd's own (zdrop sees
# the same stack as the hook's CALL zdrop did, and keeps AF)
for _a in (0x22B6,0x22BD,0x22BF,0x22C0,0x22C1,0x25C8): refs['M'].add(_a)
O('M',0x2838,0x2974,"""LD H,0x11
LD L,E
LD (HL),A
LM_283B:
DB 0x21
DW gmhst9
LD A,0xE5
ADD A,E
LD L,A
LD H,0x0F
LD (HL),C
LD A,(0x82)
LD C,A
LD A,0xD0
ADD A,E
LD L,A
LD A,C
CP 80
CCF
LD A,2
JR C,gmhs1
INC A
gmhs1:
LD (HL),A
RET
gmhst9:
LD H,0x11
LD L,E
LD A,(HL)
LD (LM_25C8),A
SCF
LM_2856:
@C LB6_AE65
LD A,(LM_25C8)
LM_285C:
@J  LB4_8951
LM_285F:
DB 0x21
DW gmhso8
LD HL,0x0FD0
EX AF,AF'
ADD HL,DE
EX AF,AF'
LD A,0
INC A
DEC A
LD (HL),A
RET
gmhso8:
OR A
@J  LB6_AE65
LM_286B:
LD A,(0xBB)
AND 0x20
RET NZ
LD E,12
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
SRL A
SRL A
LD (LM_22C1),A
LM_287A:
@C LB4_B2C2
CALL zdrop
LD HL,0xBB
BIT 6,(HL)
JR Z,LM_288E
LD E,6
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LM_2887:
@C LB6_9A2A
LM_288A:
@J  LB4_A992
LM_288E:
LD HL,LM_22BD
BIT 7,(HL)
RET NZ
LD E,9
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD (0x8E),A
LD HL,0xBB
SET 3,(HL)
BIT 6,(HL)
JR Z,gmhee9
RES 6,(HL)
LD E,6
LD HL,(0x36)
ADD HL,DE
LD E,(HL)
LD HL,0x100
ADD HL,DE
LD C,(HL)
LD A,C
LD (0x4A),A
INC C
JR Z,gmhee9
INC HL
LD C,(HL)
LD A,C
LD (0x4B),A
INC C
JR Z,gmhee9
INC HL
LD A,(HL)
LD (0x4C),A
INC HL
LD C,(HL)
LD A,C
LD (0x4D),A
LD HL,0
LD (0x4E),HL
LD A,(0xA2)
LD L,A
LD (0x50),HL
LD A,(0x9E)
OR A
JP P,gmhee1
LD L,0x4E
DEC (HL)
gmhee1:
LM_28DB:
@C LB4_B470
JR C,gmhee9
LM_28E0:
@C LB6_9A5C
gmhee9:
LD E,5
LD HL,(0x36)
ADD HL,DE
LD A,(HL)
LD (0x8A),A
LD A,1
LD E,0
INC E
DEC E
SCF
RET
gmqgd:
CALL gmqg
JP Z,zdrop
POP HL
RET
gmqg:
LD A,(0x81)
LD HL,LM_22BE
PUSH AF
OR (HL)
LD L,A
POP AF
LD A,L
INC A
DEC A
RET
LM_28EF:
CALL gmqgd
LD A,0xFF
LD (LM_22C0),A
RET
LM_28FF:
CALL gmqgd
RET
LM_290A:
@C LB6_AC4F
CALL gmqgd
XOR A
LD C,A
LD E,A
RET
LM_291C:
CALL gmqgd
LD A,(0x0877)
LD E,A
LD HL,0x0C44
ADD HL,DE
LD A,(HL)
LD (LM_22BF),A
LD A,10
LD (0x6F),A
LD A,0x18
LD (0x72),A
LD E,1
OR A
RET
LM_293B:
CALL gmqg
RET NZ
PUSH AF
LM_2943:
@C LB6_8469
POP AF
LD A,4
RET
LM_2948:
CALL gmqg
RET NZ
@J  LB6_9A46
LM_295E:
LD HL,0x5C
LD (HL),0
LM_2960:
LD A,(HL)
INC A
DEC A
JR Z,LM_2960
RET
LM_2965:
CALL LM_295E
DEC E
JR NZ,LM_2965
RET
LM_296C:
LD E,0
@J  LM_29C3
LM_2970:
LD E,1
@J  LM_29C3""")

# ---- G_ trampolines (M 2698-2738, 274B-2758, 2765-27BB, 27D0-27E7) and gback (M 267B-2683).
# (R7) All gone (gback too, and rt.asm's gmg6/gmg6a/gmgb): every caller now calls F_ itself.  A trampoline was CALL
# gmg6 : @J fn (A kept, or A = 6 by gmg6a), returning gback's A = 4 with N/Z from it and fn's carry; going direct
# keeps A in and the carry out, and changes only A and S/Z out, which no reader sees (each traced to a write first):
#   G_SHIP (2698, LALIAS): S_SHIP B2D9 reloads A and CPs; B2D0's tail returns into H_LL42 (LM_287A), which drops
#     its frame (the 6502's PLA leaves A = a return-address byte there), BITs, and either reloads A (LL48G) or
#     reaches H_EE31, whose early RET (GPRJ set: only inside T_GAME, which never runs H_LL42) passes that A on
#     unexact already, else gmhee9 sets A and the flags;
#   G_PDOT (26D1, LALIAS): PIXEL's dot path, only with QQ11 = 0: of PIXEL's callers only PTCLR's (B4 9932, gbdb)
#     runs then (TT22 and hst9 have QQ11 <> 0), and DEC (HL) / LD A follow it;
#   G_SHPPT (2725, LALIAS): SHPPT's SET 3 then LSCLR (LD A,1 ...) returns into LL9's callers, which all reload A
#     and set Z/S before reading them (zmw_ll9/zmw_ll9n, LM_328F, LM_27AE's POP AF, LL9F's gmes2 DEC (HL) / hframe
#     -> LB4_A8EC -> B59D's AND, czbr*, TITLE's cztl2 DEC (HL); MT23's tail returns flags through DETOK's dispatch, which
#     never matched the 6502's TAY flags);
#   G_CLOUD (26E4): F_CLOUD reads no A (JR NC, then loads); H_PTCLSE returns into DOEXP's gbd1 (LD A : CP); H_PTCLS
#     drops its frame into LL9's callers (above; the 6502 had A = &98 from its PLA there);
#   G_DIRECT (26F1): TTX66's next is ZES1 (LD E,0 : LD A,E, then CPs; the 6502 reads no A or flags there); F_DIRECT
#     reads no A (the old LD A,6 was dead); its GMODE exit (A = 9, carry clear) stays;
#   G_PLANET (2712): H_SUN's caller reads A: A = 4 is loaded after the flags are popped (below);
#   G_DSTAR (2765): F_DSTAR reads no A (JR NC, then LD A,E); hst9 reloads A and PIXEL sets Z first; hso8 runs only
#     with QQ11 <> 0 (pxpat), from PIXEL2's PXOFF, whose callers there (FLIP, nWq; STARS runs only with QQ11 = 0)
#     reload A and set the flags;
#   G_HANGAR (27D0): HALL's only caller (B7c 80xx) does LD E,44 : DELAY (WSCAN loads A) and then LD A : BIT;
#     F_HANGAR reads no A (the LD A,6 was dead).
for _a,_t in ((0x2698,'LB6_8305'),(0x26D1,'LB6_842D'),(0x2725,'LB6_9AC6')): LALIAS[f'LM_{_a:04X}']=_t
O('M',0x267B,0x2683)
O('M',0x2698,0x2738,'''LM_26F1:
@C LB6_AC5E
LD HL,LM_22B6
BIT 7,(HL)
RET Z
CALL zdrop
LD A,9
OR A
RET
''')
# (R6) G_BOMB (274B): its one caller, H_BOMB (LM_2948, BOMBOFF's), jumps to F_BOMB (B6 9A46) itself: F_BOMB reads
# no A (the trampoline's A = 6) and BOMBOFF sets A, Y and the flags after it, so gback's A = 4 return is unread
O('M',0x274B,0x2758)
refs['M'].add(0x27BB)
# (R6) G_HANGAR (2772) gone: its one caller (HALL, 70_cold) calls F_HANGAR (B6 B3C8) itself (it reads no A; its exit
# carry is clear either way, from f_direct's XOR A; DORND, next, reads only that carry)
O('M',0x2765,0x27BB,'''LM_277F:
LD A,(0x85)
PUSH AF
LD HL,(0x36)
PUSH HL
LD DE,(0x36)
LD HL,LHZ_C000
LD C,0
gmghl1:
INC C
INC C
LD A,(HL)
INC HL
CP E
LD A,(HL)
INC HL
JR NZ,gmghl1
CP D
JR NZ,gmghl1
LD A,C
SRL A
LD E,A
LD D,0
LD HL,LM_27BB-1
ADD HL,DE
LD A,(HL)
LD (0x85),A
ADD A,A
LD C,A
LD HL,LHZ_C000-2
ADD HL,BC
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0x36),HL
LM_27AE:
@C LB4_AB77
POP HL
LD (0x36),HL
POP AF
LD (0x85),A
RET''')
O('M',0x27D0,0x27E7,'''LD A,(0x81)
INC A
DEC A
JR NZ,gmgh1
LM_27D4:
@C LB4_BBC3
gmgh1:
LM_27DE:
@J  LB6_B3B3
LM_27E4:
@C LM_2FCF''')

# ---- G_CHAR/G_DELCHAR/G_CLRTEXT/gtxt, H_CHAR, H_DEL (M 25C9-2647)
O('M',0x25C9,0x2647,'''LM_25FB:
LD (LM_25C8),A
@C LB6_AC04
LD A,(0x81)
LD HL,LM_22BE
OR (HL)
JR Z,gmhcr
ASSERT HIGH(LM_22B6)==HIGH(LM_22BE)
LD L,LOW(LM_22B6)
BIT 7,(HL)
JR Z,gmhcd
gmhcr:
CALL zdrop
LD A,(LM_25C8)
ADD A,A
LD HL,10
SLA (HL)
ADC A,64
LD (11),A
LD HL,(10)
LD A,L
ADD A,8
LD L,A
LD (14),HL
LD HL,(12)
LD A,(HL)
AND 15
LD (128),A
@J  LM_2BE1
gmhcd:
LD A,(LM_25C8)
SCF
CCF
RET
LM_2634:
PUSH AF
@C LB6_AC45
LD A,(129)
LD HL,LM_22BE
OR (HL)
JR NZ,gmhdl9
POP HL
LD A,H
CALL zdrop
@J  LM_2BE1
gmhdl9:
POP AF
RET''')

# ---- ELASNO, LASNO, NOISE (M 29B3-2A19; the VIA writes are the sound layer's, 10_platform), SOUR1 (M 2992)
# (NOISE, a channel's SOFLG set: the vsync interrupt's way into SOINT opened, rt.asm zirqso: the flag first, then the
# two code bytes in one LD (nn),HL; SOINT's side closes it when all three flags are 0)
for _a in (0x2F15,0x2A7A,0x2A7D,0x2A80,0x2A83,0x2A86,0x2A89,0x2A8C,0x2A8F,0x2A9B,0x2AA7,0x2AB3): refs['M'].add(_a)
O('M',0x2992,0x2993)        # (SOUR1's RTS: 10_platform's SOUS1 tail-jumps to zsn)
O('M',0x29B3,0x2A19,'''LD E,9
CALL LM_29C3
LD E,5
JR LM_29C3
LM_29BC:
LD E,3
CALL LM_29C3
LD E,5
LM_29C3:
LD A,(LM_2F15)
INC A
DEC A
RET NZ
LD HL,LM_2A9B
ADD HL,DE
LD A,(HL)
SRL A
CALL zclv
LD C,0
JR C,gmsous4
INC C
LD A,(LM_2A86+1)
LD HL,LM_2A86+2
CP (HL)
JR C,gmsous4
INC C
gmsous4:
LD HL,LM_2A8F
ADD HL,DE
LD A,(HL)
LD HL,LM_2A86
ADD HL,BC
CP (HL)
CCF
RET NC
LD (HL),A
SRL A
AND 7
LD HL,LM_2A80
ADD HL,BC
LD (HL),A
LD HL,LM_2AB3
ADD HL,DE
LD A,(HL)
LD HL,LM_2A83
ADD HL,BC
LD (HL),A
LD HL,LM_2A9B
ADD HL,DE
LD A,(HL)
LD HL,LM_2A7D
ADD HL,BC
LD (HL),A
AND 0x0F
SRL A
LD HL,LM_2A89
ADD HL,BC
LD (HL),A
LD HL,LM_2AA7
ADD HL,DE
LD A,(HL)
LD HL,LM_2A8C
ADD HL,BC
LD (HL),A
LD HL,LM_2A7A
ADD HL,BC
LD (HL),0x80
LD HL,zirqson
LD (zirqso),HL
LD A,0x80
OR A
SCF
RET''')

# ---- (DOVDU19: VNT3+1, the BBC IRQ's dashboard palette, is read by nothing on the CPC and is in no snapshot: its
# calls are gone, R5), cls, TT67K (M 2B0D-2B19), CHPR's DEL path (M 2B78-2B8A), RR4/R5 (M 2BE1-2BF2)
refs['M'].add(0x2B0B)
O('M',0x2B0D,0x2B19,'''LM_2B11:
@C LM_1F36
@J  LM_2BE1
LM_2B17:
LD A,12''')
O('M',0x2B78,0x2B8A,'''LD HL,16
DEC (HL)
@C LM_2634
ADD A,A
LD HL,10
SLA (HL)
ADC A,63
LD C,A
LD E,240
@C LM_2BF6
@J Z LM_2BE1''')
O('M',0x2BE1,0x2BF2,'''@ACC clr 4 -
POP HL
LD C,H
POP HL
LD E,H
LD A,(20)
OR A
RET
LM_2BEC:
@C LM_2970
JR LM_2BE1''')

# ---- H_PTCLS/H_PTCLSE/H_DOT (M 2F22-2F54), NEWBRK/BRBRLOOP (M 2F56-2F79, falls into 11_disc's @JX), and the
# single instructions between overrides: RTS at M 282A, MA3's LDX #0 (M 3111), MAL2e (M 312C), FEED/MT16 (M 74CA,
# MT16's operand is x6z's OM_74CD byte)
refs['M'].update((0x2F13,))
O('M',0x2F22,0x2F54,'''CALL gmqgd
SCF
LM_2F2A:
@J  LB6_9A7B
LM_2F30:
CALL gmqg
JR NZ,gmhp1
OR A
@J  LB6_9A7B
gmhp1:
@J  LB4_98B9''')
# (R6) NEWBRK no longer calls getzp (gone: 70_cold), nor loads A = 4 for it (XOR A follows)
O('M',0x2F56,0x2F79,'''LD SP,(zspsave)
LM_2F61:
LM_2F64:
XOR A
LD (LM_2F13),A
LD E,A
LD A,7
gmbrl:
@C LM_2B19
INC E
LD HL,(253)
ADD HL,DE
LD A,(HL)
OR A
JR NZ,gmbrl
LM_2F76:
@C LB4_A5BA''')
O('M',0x282A,0x282B,'RET')
O('M',0x3111,0x3113,'LD C,0')
O('M',0x312C,0x3130,'LD A,(133)\nOR A\n@J M LM_315D')
O('M',0x74CA,0x74CF,'LD A,12\nJR LM_74CF\nLM_74CD:\nLD A,(OM_74CD)')

# ---- to7/to4 (the ROM-bank byte &F4, A and flags kept), TTX66M, and the bank stubs STUBS7 (M 1F1E-2097: to7, a B7c
# routine, to4) and STUBS4 (M 209D-22B6: to4, a B4/M routine, to7). JAMESON's and TT170's stubs (2064, 2091) have no
# caller left (70_cold calls the B7c routines directly): not emitted.
# A calling stub is CALL gmto<bk>x : @J t (6 bytes, was @C to<bk> : @C t : @J to<other>, 9): gmto<bk>x maps bank bk and
# leaves the other bank's setter (to4/to7) as t's return address, so t's RET maps it back and returns to the stub's
# caller (A, F, BC, DE kept throughout; a t that drops its return address skips the remap, as the 6502's would).
def _stub(a,t,bk,j=False):
    if j: return f"LM_{a:04X}:\nCALL zto4\n@J  {t}\n"      # (only FRCE's, bk 4, is left: to4 is rt's zto4)
    return f"LM_{a:04X}:\nCALL gmto{bk}x\n@J  {t}\n"
_s7=[(0x1F4A,'LB7c_8040'),(0x1F53,'LB7c_993B'),(0x1F5C,'LB7c_96B7'),(0x1F65,'LB7c_86B0'),(0x1F6E,'LB7c_8084'),
     (0x1F77,'LB7c_912C'),(0x1F80,'LB7c_9412'),(0x1F89,'LB7c_86F1'),(0x1F92,'LB7c_86D5'),(0x1F9B,'LB7c_8FD9'),
     (0x1FA4,'LB7c_8311'),(0x1FAD,'LB7c_8842'),(0x1FB6,'LB7c_8C33'),(0x1FBF,'LB7c_8D18'),(0x1FC8,'LB7c_8746'),
     (0x1FD1,'LB7c_8B69'),(0x1FDA,'LB7c_8F2C'),(0x1FE3,'LB7c_9058'),(0x1FEC,'LB7c_915D'),(0x1FF5,'LB7c_8968'),
     (0x1FFE,'LB7c_948B'),(0x2007,'LB7c_94C0',1),(0x200D,'LB7c_8A95'),(0x2016,'LB7c_8DC3'),(0x201F,'LB7c_83DD'),
     (0x2028,'LB7c_8BB5'),(0x2031,'LB7c_867C'),(0x203A,'LB7c_8B8C'),(0x2043,'LB7c_901A'),(0x204C,'LB7c_932F'),
     (0x2055,'LB7c_8718'),(0x205E,'LB7c_946B',1),(0x206D,'LB7c_9866'),(0x2076,'LB7c_88A1'),(0x207F,'LB7c_8201'),
     (0x2088,'LB7c_8F0D')]
_s4=[(0x209D,'LB4_9747'),(0x20A6,'LM_74CF'),(0x20AF,'LB4_A03B'),(0x20B8,'LB4_B9FB'),(0x20C1,'LM_368B'),
     (0x20CA,'LM_368E'),(0x20D3,'LM_74CD'),(0x20DC,'LB4_8CB3'),(0x20E5,'LB4_8851'),(0x20EE,'LB4_973C'),
     (0x20F7,'LB4_96B2'),(0x2100,'LB4_A2BA'),(0x2109,'LM_2772'),(0x2112,'LM_27D0'),(0x211B,'LB4_9FD3'),
     (0x2124,'LM_3E62'),(0x212D,'LB4_A7E1'),(0x2136,'LB4_A68F'),(0x213F,'LM_277F'),(0x2148,'LM_7B5F'),
     (0x2151,'LB4_9BA2'),(0x215A,'LB4_A8EC'),(0x2163,'LB4_B59D'),(0x216C,'LB4_BB72'),(0x2175,'LB4_9742'),
     (0x217E,'LM_7400'),(0x2187,'LB4_8951'),(0x2190,'LB4_823F'),(0x2199,'LB4_9D0D'),(0x21A2,'LB4_963B'),
     (0x21AB,'LB4_A1DF',1),(0x21B1,'LB4_A5B8'),(0x21BA,'LB4_9637'),(0x21C3,'LM_7404'),(0x21CC,'LB4_9713'),
    (0x21DE,'LB4_9CE4'),(0x21E7,'LM_7DD9'),(0x21F0,'LB4_9640'),(0x21F9,'LB4_BB4C'),
     (0x2202,'LB4_96A0'),(0x220B,'LB4_A5DC'),(0x2214,'LM_7402'),(0x221D,'LB4_A019'),(0x2226,'LB4_B99D'),
     (0x222F,'LB4_8C49'),(0x2238,'LB4_A2D2'),(0x2241,'LM_7B6C'),(0x224A,'LB4_9B5B'),(0x2253,'LM_7E11'),
     (0x225C,'LB4_9FE8'),(0x2265,'LB4_A5BA'),(0x226E,'LB4_8B7C'),(0x2277,'LB4_BB80'),(0x2280,'LB4_99C2'),
     (0x2289,'LB4_BB67'),(0x2292,'LB4_A8E6'),(0x229B,'LM_74CA'),(0x22A4,'LM_7599'),(0x22AD,'LB4_9998')]
# cold: B7c code never reads &F4 but through the save/restore pairs, and it reaches the main loop only through FRCE's
# stub (to4) or a STUBS7 stub's return (to4): to7 is dead. A calling stub leaves to4 as t's return address and jumps
# on (gmto7x); the jump stubs into B7c (BAY 2007, 946B 205E), getzp's and DOSNMI's (NEWBRK: &F4 is 4 there already)
# and DOXC's (TT27 does its LD (XC),A and to4 in line) are not emitted.
_s7gone={0x1F4A,0x1F53,0x1F6E,0x1F77,0x1F89,0x1F92,0x1FA4,0x1FAD,0x1FB6,0x1FC8,0x1FD1,0x1FDA,0x1FE3,0x1FEC,0x1FF5,0x1FFE,0x200D,0x2016,0x201F,0x2031,0x2043,0x2055,0x207F,0x1F65,0x1F9B,0x1FBF,0x203A,0x204C,0x206D,0x2028,0x2076}   # sites inlined: CALL gmto7x : @J t (tail sites), @C t : CALL zto4 (leaf t, no return drop)
# R5: &F4 is not in any snapshot (ref/gate regions.json: ZP is &00-&E3) and its only readers were the save/restore
# pairs here and in G_CHAR/G_DELCHAR/G_CLRTEXT, whose A on exit no caller reads: every &F4 write is dead. TTX66M
# (1F36) is LB4_8C49 itself (LALIAS); the RES2 (1F80) and 8F0D (2088) stubs are their targets; SVE's (1F5C) keeps its
# frame (NEWBRK returns through it, 11_disc's @JX).
_s7keep={0x1F5C}
for _a,_t,*_x in _s7:
    if not _x and _a not in _s7gone and _a not in _s7keep: LALIAS[f'LM_{_a:04X}']=_t
LALIAS['LM_1F36']='LB4_8C49'
O('M',0x1F1E,0x2097,''.join(_stub(a,t,7,*x) for a,t,*x in _s7 if a in _s7keep))
# cold (role cold): the B7c callers (70_cold) call the B4/M routines straight, without to4/to7: &F4 is read only by
# the save/restore pairs (G_CHAR/G_DELCHAR/G_CLRTEXT, TTX66M), B7c code is entered only through STUBS7 (whose to4
# rewrites &F4 on the way out) and no main-loop snapshot falls inside a B7c call. Only FRCE's jump stub is left.
O('M',0x209D,0x22B6)
for _a,_t,*_x in _s4:      # (DETOK's JMTB entries, DW data, name some of them; FRCE's jump stub 21AB too, R5)
    LALIAS[f'LM_{_a:04X}']=_t
