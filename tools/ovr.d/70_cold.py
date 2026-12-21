# Cold compiled ranges rewritten by hand for size (December 2026). Cold = under 0.01 executions per gate iteration
# (build/fit cnt.bin, cf4d049) and modest in the cov session replays. Each block keeps the 6502's A, X (C), Y (E),
# carry and memory at every entry, exit and call it makes; S/Z are exact where a later branch reads them (the
# callees here read no flags on entry). Bytes before (compiled) and after are in NOTES.md.
# (R6) 6502 leftovers not made where nothing reads them (live masks dead at every snapshot, and no reader in the
# dead-store census, cpce DSTORE with every iteration counted, over the gate and all 36 cov sessions; read by hand):
# GC2's P (9150: X and Y carry the result), TT16's QQ19 / QQ19+1 (TT103 rewrites both before drawing), TT182's K+1
# (the chart circle takes K alone), SVE's K..K+3 (the 6502's checksum bytes: A carries the chain, the two TT67 calls
# print newlines), the title loop's first LM_2F1C = 0 (stored again before any read), TT111's S, LCASH's T1.

refs['M'].add(0x2F1A)      # JSTGY (RESET)
refs['B7c'].add(0x9886)    # QQ23_C (TT210)

# ---- B7c TT22 (galactic chart), TT15 (cross-hairs), TT126/TT14/TT128 (range circle), 8842-8968
# (TT22's tail, QQ19 from QQ9/QQ10 and COL = GREEN before TT15, is TT103's: TT66 left QQ11 = 64, so TT103's BMI
# TT105 is not taken there; the gnum set-up TT224 did before its JSR gnum is gnum's own first five instructions)
O('B7c',0x8842,0x8968,'''LD A,64
@C LB4_B9FB
CALL zicol
DB 255
CALL zixc
DB 7
@C LB7c_8D0D
LD A,199
@C LB4_9747
@C LB7c_82D9
LD A,0x99
@C LB7c_82DB
@C LB7c_891F
LD C,0
cz22a:
LD A,C
LD (0x7D),A
LD HL,(0x61)
LD C,L
LD E,H
LD A,H
OR 0x50
LD (0x82),A
CALL zicol
DB 15
LD A,(0x5F)
SRL A
ADD A,0x18
@C LB4_8951
@C LB7c_86EB
LD A,(0x7D)
INC A
LD C,A
JR NZ,cz22a
@J  LB7c_8BB5
LB7c_88A1:
LD HL,129
LD C,(HL)
LD A,24
BIT 7,C
JR Z,cz15a
XOR A
cz15a:
LD (0x72),A
LD L,0x6D
LD A,(HL)
LD L,0x6F
SUB (HL)
BIT 7,C
JR NZ,cz15b
JR C,cz15c
CP 2
JR NC,cz15b
cz15c:
LD A,2
cz15b:
LD (0x4A),A
LD L,0x6D
LD A,(HL)
LD L,0x6F
ADD A,(HL)
JR C,cz15d
CP 254
JR C,cz15e
cz15d:
LD A,254
cz15e:
LD (0x4C),A
LD A,(0x6E)
LD L,0x72
ADD A,(HL)
LD (0x4B),A
@C LB4_8851
LD HL,0x6E
LD A,(HL)
INC L
SUB (HL)
JR NC,cz15f
XOR A
cz15f:
LD L,0x72
ADD A,(HL)
LD (0x4B),A
LD L,0x6E
LD A,(HL)
INC L
ADD A,(HL)
LD L,0x72
ADC A,(HL)
CP 152
JR C,cz15g
LD L,129
LD C,(HL)
BIT 7,C
JR NZ,cz15g
LD A,152
cz15g:
LD H,A
LD A,(0x6D)
LD L,A
LD (0x4C),HL
LD (0x4A),A
@J LB4_823F
LB7c_8901:
LD HL,0x5A68
LD (0x6D),HL
LD A,16
LD (0x6F),A
CALL zicol
DB 0xAF
@C LB7c_88A1
LD A,(0x0C41)
LD (0x56),A
JR cz14t
LB7c_891F:
LD A,(0x81)
RLCA
JR C,LB7c_8901
LD A,(0x0C41)
SRL A
SRL A
LD (0x56),A
LD HL,(0x0C35)
LD A,L
LD (0x6D),A
SRL H
LD L,H
LD H,7
LD (0x6E),HL
CALL zicol
DB 255
@C LB7c_88A1
LD A,(0x6E)
ADD A,24
LD (0x6E),A
cz14t:
LD HL,(0x6D)
LD A,H
LD H,0
LD (0x14),HL
LD L,A
LD (0x22),HL
LD C,1
LD A,C
LD (0x5D),A
INC C
LD A,C
LD (0x8C),A
CALL zicol
DB 0xF0
@J LB4_9D0D''')

# ---- B7c TT16 (move the cross-hairs), TT103, TT123, TT105 (short-range chart cross-hairs), TT23 (short-range
# chart), 8B8C-8C62 (falls into TT182)
O('B7c',0x8B8C,0x8C62,'''LD A,C
PUSH AF
DEC E
LD A,E
CPL
PUSH AF
@C LM_295E
@C LB7c_8BB5
POP AF
LD (0x70),A
LD A,(0xE2)
@C LB7c_8BD2
LD A,(0x71)
LD (0xE2),A
POP AF
LD (0x70),A
LD A,(0xE1)
@C LB7c_8BD2
LD A,(0x71)
LD (0xE1),A
LB7c_8BB5:
CALL zicol
DB 0xAF
LD A,(0x81)
RLCA
JR C,cz105
LD HL,(0xE1)
LD A,L
LD (0x6D),A
SRL H
LD L,H
LD H,4
LD (0x6E),HL
@J LB7c_88A1
LB7c_8BD2:
LD (0x71),A
LD HL,0x70
ADD A,(HL)
LD C,(HL)
INC C
DEC C
@J P cz123p
RET NC
LD (0x71),A
RET
cz123p:
RET C
LD (0x71),A
RET
cz105:
LD A,(0xE1)
LD HL,0x0C35
SUB (HL)
JR NC,cz105a
NEG
cz105a:
CP 29
CCF
RET C
LD A,(0xE1)
SUB (HL)
@J P cz105b
CP 233
CCF
RET NC
cz105b:
ADD A,A
ADD A,A
ADD A,104
LD (0x6D),A
LD A,(0xE2)
LD L,LOW(0x0C36)
SUB (HL)
JR NC,cz105c
NEG
cz105c:
CP 35
CCF
RET C
LD A,(0xE2)
SUB (HL)
ADD A,A
ADD A,90
LD L,A
LD H,8
LD (0x6E),HL
CALL zicol
DB 0xAF
@J LB7c_88A1
LB7c_8C33:
LD A,128
@C LB4_B9FB
CALL zicol
DB 255
CALL zixc
DB 7
LD A,190
@C LB7c_82D2
@C LB7c_891F
@C LB7c_8BB5
@C LB7c_8D0D
CALL zicol
DB 255
XOR A
LD (0x8E),A
LD HL,0xB4
LD C,24
cz23l:
LD (HL),A
DEC L
DEC C
@J P cz23l''')

# ---- B7c TT146 (distance), TT60/TTX69/spc (print helpers), TT25 (data on a system), 8718-8842 (to PDESC)
# (TT27 and TT68 read the carry: it is kept as the 6502 has it at each call)
O('B7c',0x8718,0x8842,'''LD HL,(0xDF)
LD A,L
INC H
DEC H
JR NZ,cz146a
INC A
DEC A
JR NZ,cz146a
LD L,LOW(0x12)
INC (HL)
RET
cz146a:
LD A,191
@C LB4_9742
LD HL,(0xDF)
LD C,L
LD E,H
SCF
@C LB7c_8E7E
LD A,195
LB7c_8730:
@C LB4_9747
LB7c_8733:
LD HL,0x12
INC (HL)
@J LB4_9637
LB7c_8740:
@C LB4_9747
@J LB7c_8F0D
LB7c_8746:
CALL czhd
DB 1,9
LD A,163
@C LB7c_82D2
@C LB7c_8733
@C LB7c_8718
LD A,194
@C LB4_9742
LD A,(0xD8)
INC A
SRL A
CP 2
JR Z,cz25a
LD A,(0xD8)
JR C,cz25b
SUB 5
cz25b:
ADD A,170
@C LB4_9747
cz25c:
LD A,(0xD8)
SRL A
SRL A
ADD A,168
@C LB7c_8730
LD A,162
@C LB4_9742
LD A,(0xD9)
ADD A,177
@C LB7c_8730
LD A,196
@C LB4_9742
LD HL,0xDA
LD C,(HL)
INC C
OR A
@C LM_7400
@C LB7c_8733
LD A,192
@C LB4_9742
LD HL,0xDB
LD C,(HL)
SCF
@C LM_7400
LD A,198
@C LB7c_8730
LD A,0x28
@C LB4_9747
LD A,(0x62)
BIT 7,A
JR NZ,cz25d
LD A,188
@C LB4_9747
JR cz25e
cz25a:
LD A,173
@C LB4_9747
JR cz25c
cz25d:
LD A,(0x63)
SRL A
SRL A
PUSH AF
AND 7
CP 3
JR NC,cz25f
ADD A,227
@C LB7c_8740
cz25f:
POP AF
SRL A
SRL A
SRL A
CP 6
JR NC,cz25g
ADD A,230
@C LB7c_8740
cz25g:
LD A,(0x61)
LD HL,0x5F
XOR (HL)
AND 7
LD (0x6D),A
CP 6
JR NC,cz25h
ADD A,236
@C LB7c_8740
cz25h:
LD A,(0x63)
AND 3
LD HL,0x6D
ADD A,(HL)
AND 7
ADD A,242
@C LB4_9747
cz25e:
LD A,0x53
@C LB4_9747
LD A,0x29
@C LB7c_8730
LD A,193
@C LB4_9742
LD HL,(0xDD)
LD C,L
LD E,H
@C LB7c_8E7D
@C LB7c_8F0D
LD HL,0x13
LD (HL),0
LD A,0x4D
@C LB4_9747
LD A,226
@C LB7c_8730
LD A,250
@C LB4_9742
LD A,(0x61)
LD C,A
LD A,(0x63)
AND 15
ADD A,11
LD E,A
@C LB7c_8E7E
@C LB7c_8F0D
LD A,0x6B
@C LM_74CF
LD A,0x6D
@C LM_74CF
@C LB7c_8733
@J LB7c_853C''')

# ---- B7c TT219 (buy cargo), gnum (number entry: returns A = R, Z and the carry as the 6502), TT208/TT210 (sell,
# inventory), TT213, 8968-8B8C. A SBC whose carry is read is done as CPL : SCF : ADC (the 6502's carry polarity).
O('B7c',0x8968,0x8B8C,'''LD A,2
@C LB7c_86DB
@C LB7c_8F23
LD A,0x80
LD (0x13),A
XOR A
LD (0x0C95),A
cz220:
@C LB7c_8E8F
LD A,(0x0C93)
OR A
JR NZ,cz224
JR cz222
cz4:
LD E,176
czc:
@C LB7c_8F0D
LD A,E
@C LB7c_8E85
@C LB7c_92C4
cz224:
@C LB4_8CB3
LD A,204
@C LB4_9747
LD A,(0x0C95)
ADD A,208
@C LB4_9747
LD A,0x2F
@C LB4_9747
@C LB7c_8F00
LD A,0x3F
@C LB4_9747
@C LB4_963B
@C LB7c_8A16
JR C,cz4
LD (0x0C),A
@C LB7c_86B5
LD E,206
LD A,(0x7A)
INC A
DEC A
JR Z,cz219a
JR C,czc
cz219a:
@C LB7c_914D
@C LB7c_9105
LD E,197
JR NC,czc
LD A,(0x0C95)
LD E,A
LD HL,0x0C4B
ADD HL,DE
LD A,(0x7A)
ADD A,(HL)
LD (HL),A
LD HL,0x0C69
ADD HL,DE
LD A,(0x7A)
CPL
SCF
ADC A,(HL)
LD (HL),A
LD A,(0x7A)
OR A
JR Z,cz222
@C LB7c_92BC
cz222:
LD A,(0x0C95)
ADD A,5
LD (0x12),A
XOR A
LD (0x10),A
LD HL,0x0C95
INC (HL)
LD A,(HL)
CP 17
JP C,cz220
LB7c_8A11:
LD A,0x89
@J LM_21AB
LB7c_8A16:
CALL zicol
DB 0xF0
LD HL,0x7A
LD (HL),0
LD C,12
LD L,6
LD (HL),C
czg3:
@C LB4_A5B8
LD HL,0x7A
LD C,(HL)
INC C
DEC C
JR NZ,czg2
CP 0x59
JR Z,czg1
CP 0x4E
JR Z,czg3n
czg2:
LD (0x79),A
SUB 0x30
CCF
JR NC,czgout
CP 10
JR NC,LB7c_8A11
LD (0x7B),A
LD A,(0x7A)
CP 26
JR NC,czgk
ADD A,A
LD (0x7C),A
ADD A,A
ADD A,A
LD L,LOW(0x7C)
ADD A,(HL)
DEC L
ADD A,(HL)
JR C,czgk
LD (0x7A),A
LD HL,0x0C93
CP (HL)
JR Z,czg6
JR NC,czgk
czg6:
LD A,(0x79)
@C LM_74CF
LD HL,6
DEC (HL)
JR NZ,czg3
czgout:
CALL zicol
DB 255
LD A,(0x7A)
INC A
DEC A
RET
czg1:
@C LM_74CF
LD A,(0x0C93)
LD (0x7A),A
JR czgout
czg3n:
@C LM_74CF
LD HL,0x7A
LD (HL),0
JR czgout
czgk:
LD A,(0x79)
@C LM_74CF
SCF
JR czgout
cz2v4:
@C LB4_963B
LD A,176
@C LB7c_8E85
@C LB7c_92C4
LD A,(0x0C95)
LD E,A
JR cz2xx
LB7c_8A95:
CALL czhd
DB 4,10
LD A,205
@C LB4_9747
LD A,206
@C LB7c_82D2
@C LB4_963B
LB7c_8AAB:
LD E,0
cz211:
LD A,E
LD (0x0C95),A
cz2xx:
LD HL,0x0C4B
ADD HL,DE
LD C,(HL)
INC C
DEC C
JR Z,cz212
LD A,E
ADD A,A
ADD A,A
LD E,A
LD HL,0+(LB7c_9886+1)
ADD HL,DE
LD A,(HL)
LD (0x6E),A
LD A,C
PUSH AF
@C LB4_9637
LD A,(0x0C95)
ADD A,208
@C LB4_9747
CALL zixc
DB 14
POP HL
LD A,H
LD C,A
LD (0x0C93),A
OR A
@C LM_7400
@C LB7c_8F00
LD A,(0x81)
CP 4
JR NZ,cz212
LD A,205
@C LB4_9747
LD A,206
@C LB7c_8124
@C LB7c_8A16
JR Z,cz212
JR C,cz2v4
LD A,(0x0C95)
LD C,255
LD HL,0x13
LD (HL),C
@C LB7c_8E8F
LD A,(0x0C95)
LD E,A
LD HL,0x0C4B
ADD HL,DE
LD A,(0x7A)
CPL
SCF
ADC A,(HL)
LD (HL),A
LD A,(0x7A)
LD (0x0C),A
@C LB7c_914D
@C LB7c_912C
XOR A
LD (0x13),A
cz212:
LD A,(0x0C95)
INC A
LD E,A
CP 17
JP C,cz211
LD A,(0x81)
CP 4
JR NZ,cz212b
SCF
@C LB7c_92C4
@J  LB7c_8A11
cz212b:
@C LB4_9637
LD HL,(0x0C64)
LD A,L
INC H
DEC H
JR NZ,cz212c
INC A
DEC A
JR NZ,cz212c
RET
cz212c:
LD C,L
LD E,H
XOR A
@C LM_7404
@C LB4_A03B
AND 3
ADD A,111
@C LB7c_8124
LD A,198
@C LB7c_8124
LD A,(0x0C65)
INC A
DEC A
JR NZ,cz212d
LD HL,0x0C64
LD C,(HL)
DEC C
RET Z
cz212d:
LD A,0x73
@J LM_74CF
LB7c_8B69:
CALL czhd
DB 8,11
LD A,164
@C LB7c_8730
@C LB7c_82D5
@C LB4_9713
LD A,(0x0C4A)
CP 26
@J C LB7c_8AAB
LD A,107
@C LB4_9747
@J  LB7c_8AAB''')

# ---- B7c SOS1, SOLAR (new system: tribbles, sun and planet), YESNO, RESET, RES2 (reset the flight state),
# 9383-9465. The carry is kept where NWSHP/NWSTARS/SPBLB... may read it (AND under a live carry: PUSH AF ... POP AF).
O('B7c',0x9383,0x9465,'''@C LB4_9FE8
LD HL,0x7F7F
LD (0xB9),HL
LD A,(0x0C97)
AND 2
OR 0x80
@J LB4_9BA2
LB7c_9396:
LD A,(0x0C64)
INC A
DEC A
JR Z,cz9nb
LD A,0
LD (0x0C4B),A
LD (0x0C51),A
@C LB4_A03B
PUSH AF
AND 15
LD L,A
POP AF
LD A,L
LD HL,0x0C64
ADC A,(HL)
SET 2,A
RLA
LD (HL),A
INC HL
RL (HL)
@J P cz9nb
RR (HL)
cz9nb:
LD HL,0x0C68
SRL (HL)
@C LB4_9FD3
LD A,(0x5F)
PUSH AF
AND 3
LD L,A
POP AF
LD A,L
ADC A,3
LD (0xA4),A
RRA
LD (0x9E),A
LD (0xA1),A
@C LB7c_9383
LD A,(0x61)
PUSH AF
AND 7
OR 0x81
LD L,A
POP AF
LD A,L
LD (0xA4),A
LD A,(0x63)
AND 3
LD H,A
LD L,A
LD (0x9D),HL
LD HL,0
LD (0xB9),HL
LD A,0x81
@C LB4_9BA2
@J LB4_9998
LB7c_93ED:
@C LB4_A5BA
CP 0x59
JR NZ,czyn1
SCF
RET
czyn1:
CP 0x4E
JR NZ,LB7c_93ED
RET
LB7c_93FB:
@C LB7c_9653
LD HL,0x42
LD B,7
czrs1:
LD (HL),A
INC L
DJNZ czrs1
LD C,255
LD A,C
LD (LM_2F1A),A
LD (0x87),A
LD L,0xD5
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
LB7c_9412:
LD A,20
LD (0xE3),A
LD C,255
LD A,C
LD (0x087E),A
LD (0x097E),A
LD (0x5B),A
LD HL,0x0080
LD (0x48),HL
LD (0x73),HL
LD A,L
LD (0xC2),A
LD L,H
LD (0x42),HL
ADD A,A
LD (0x84),A
LD A,3
LD (0x75),A
LD (0x86),A
LD (0x47),A
LD H,HIGH(0xBF00)
LD (0x98),HL
LD A,(0x0850)
INC A
DEC A
JR Z,czrs2
@C LB4_8B7C
czrs2:
LD A,(0x46)
INC A
DEC A
JR Z,czrs3
@C LB4_BB80
czrs3:
@C LB4_99C2
@C LB7c_9653
LD HL,0x0800
LD (0x0C98),HL
@J LB4_9FD3''')

# ---- B7c FLKB, NLIN3/NLIN4/NLIN/NLIN5 (title underline), STATUS (status screen), plf2, 82D1-83DD. The equipment
# flags are tested in line (R9: by OR A: TT27 with A >= 10 reads no entry flags -- they go to AF' and CP 10 sets
# its own -- so plf's carry in is dead for every token here; czq took HL across a far @C);
# czp2 (plf's TT27 and XC = 6) is called by plain CALL NZ where a flag picks it (it binds into STATUS's segment).
O('B7c',0x82D1,0x83DD,'''RET
LB7c_82D2:
@C LB4_9747
LB7c_82D5:
LD A,19
JR cznl2
LB7c_82D9:
LD A,23
LB7c_82DB:
LD HL,0x12
INC (HL)
cznl2:
LD H,A
LD L,2
LD (0x4A),HL
LD C,254
LD A,C
LD (0x4C),A
CALL zicol
DB 15
@C LB4_8851
CALL zicol
DB 255
RET
czdk:
LD A,205
@C LB7c_8124
@C LM_2B17
JR cz33b
czs4:
LD C,9
CP 25
JR NC,czs3
DEC C
CP 10
JR NC,czs3
DEC C
CP 2
JR NC,czs3
DEC C
JR czs3
LB7c_8311:
LD A,8
@C LB7c_86DB
@C LB7c_8D18
CALL zixc
DB 7
LD A,126
@C LB7c_82D2
LD A,(0x87)
LD E,A
INC E
DEC E
JR NZ,czdk
LD A,(0x0870)
LD E,A
LD HL,0x0843
ADD HL,DE
LD C,(HL)
INC C
DEC C
LD A,230
JR Z,czst6
LD A,(0xD7)
LD E,A
RLA
LD A,230
ADC A,1
czst6:
@C LB4_973C
cz33b:
LD A,125
@C LB7c_8740
LD A,(0x0C68)
LD E,A
OR A
LD A,19
JR Z,czst5
LD A,E
CP 50
CCF
LD A,19
ADC A,1
czst5:
@C LB4_973C
LD A,16
@C LB7c_8740
LD A,(0x0C7C)
OR A
JR NZ,czs4
LD C,A
LD A,(0x0C7B)
SRL A
SRL A
czt:
INC C
SRL A
JR NZ,czt
czs3:
LD A,C
ADD A,21
@C LB4_973C
LD A,18
@C czp2
LD A,(0x0C62)
OR A
LD A,112
CALL NZ,czp2
czqT1:
LD A,(0x0C5D)
OR A
LD A,111
CALL NZ,czp2
czqT2:
LD A,(0x0C5C)
OR A
LD A,108
CALL NZ,czp2
czqT3:
LD A,113
LD (0x8D),A
czqv:
LD E,A
LD HL,0x0BED
ADD HL,DE
LD C,(HL)
INC C
DEC C
CALL NZ,czp2
czqv1:
LD HL,0x8D
INC (HL)
LD A,(HL)
CP 117
JR C,czqv
LD C,0
czst:
LD L,LOW(0x8A)
LD (HL),C
LD HL,0x0C44
ADD HL,BC
LD E,(HL)
INC E
DEC E
JR Z,czst1
LD A,C
ADD A,96
@C LB7c_8740
LD A,(0x8A)
LD C,A
LD HL,0x0C44
ADD HL,BC
LD E,(HL)
LD A,E
LD L,104
CP 0x8F
JR Z,czl
LD L,117
CP 0x97
JR Z,czl
LD L,118
CP 0x32
JR Z,czl
LD L,103
czl:
LD A,L
@C czp2
czst1:
LD HL,0x8A
LD C,(HL)
INC C
BIT 2,C
JR Z,czst
CP A
SCF
RET
LB7c_83D5:
czp2:
@C LB4_973C
CALL zixc
DB 6
RET''')

# ---- B7c HALL (hangar ships), HAS1, LL164 (hyperspace noise), LAUN, 8459-853C
refs['M'].add(0x2FC2)      # HANGFLAG
O('B7c',0x8459,0x853C,'''LD A,0
@C LB4_B9FB
@C LB6_B3C8
@C LB4_A03B
@J P czha7
AND 3
LD (0x7C),A
ADD A,A
ADD A,A
ADD A,A
LD L,LOW(0x7C)
ADD A,(HL)
LD C,A
LD E,3
LD L,0x8B
LD (HL),E
czh8:
EX AF,AF'
LD HL,0+(LB7c_8435)
ADD HL,BC
EX AF,AF'
LD A,(HL)
LD (0x4C),A
INC HL
LD A,(HL)
LD (0x4B),A
INC HL
LD A,(HL)
LD (0x4A),A
INC C
INC C
INC C
LD A,C
PUSH AF
@C LB7c_84B0
POP HL
LD A,H
LD C,A
LD HL,0x8B
DEC (HL)
JR NZ,czh8
LD E,128
JR czha9
czha7:
SRL A
LD (0x4B),A
@C LB4_A03B
LD (0x4A),A
@C LB4_A03B
PUSH AF
AND 3
LD L,A
POP AF
LD A,L
ADC A,17
LD (0x4C),A
@C LB7c_84B0
LD E,0
czha9:
LD HL,LM_2FC2
LD (HL),E
@J LM_27D0
LB7c_84B0:
@C LB4_9FD3
LD A,(0x4A)
LD (0xA2),A
SRL A
LD L,LOW(0x9E)
RR (HL)
LD A,(0x4B)
LD (0x9C),A
SRL A
LD A,1
ADC A,0
LD (0xA3),A
LD A,128
LD (0xA1),A
LD (0x92),A
LD A,11
LD (0xBE),A
@C LB4_A03B
LD (0x7D),A
czh5:
LD C,21
LD E,9
@C LM_3E62
LD C,23
LD E,11
@C LM_3E62
LD C,25
LD E,13
@C LM_3E62
LD HL,0x7D
DEC (HL)
JR NZ,czh5
LD L,0x4C
LD E,(HL)
INC E
DEC E
RET Z
LD A,E
ADD A,A
LD C,A
LD HL,0+(LHZ_C000-2)
ADD HL,BC
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0x36),HL
LD A,H
OR A
RET Z
LD E,1
INC HL
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0x79),HL
LD A,H
@C LB4_A7E1
CCF
LD A,100
LD HL,0x79
SBC A,(HL)
SRL A
LD (0x9F),A
@C LB4_A68F
@J LM_277F
LB7c_851C:
LD E,10
@C LM_29C3
LD E,11
@C LM_29C3
LD A,4
LD (0x087A),A
@C LM_7B5F
LD HL,0x087A
LD (HL),0
RET
LB7c_8532:
LD E,8
@C LM_29C3
LD A,8
@J LM_7B5F''')

# ---- B7c galactic hyperspace tail (G1: the galaxy seeds rotated by RLC), zZ, jmp, pr6/pr5, prq, TT151 (one market
# line), TT152 (units), TT162, TT163, TT167 (market prices), var, 8E2E-8F75
O('B7c',0x8E2E,0x8F75,'''INC C
LD A,C
LD (0x0C61),A
LD (0x0C68),A
LD A,2
@C LB7c_8E1B
LD HL,0x0C43
INC (HL)
LD A,(HL)
AND 0xF7
LD (HL),A
LD L,LOW(0x0C3C)
LD B,6
czg1l:
RLC (HL)
DEC HL
DJNZ czg1l
LD HL,0x6060
LD (0xE1),HL
@C LB7c_9058
@C LB7c_8D18
LD A,E
LD HL,0x5E
LD DE,0x0CA0
LD BC,6
LDIR
LD E,A
LD D,B
LD HL,0
LD (0xDF),HL
LD A,116
@C LB4_A5DC
LB7c_8E72:
LD HL,(0xE1)
LD (0x0C35),HL
LD A,H
RET
LB7c_8E7D:
OR A
LB7c_8E7E:
LD A,5
@J LM_7404
LB7c_8E83:
LD A,202
LB7c_8E85:
@C LB4_9747
LD A,0x3F
@J  czt27
LB7c_8E8F:
PUSH AF
LD (0x71),A
ADD A,A
ADD A,A
LD (0x6D),A
LD A,(0x0873)
INC A
DEC A
JR Z,czt151
POP HL
RET
czt151:
CALL zixc
DB 1
POP HL
LD A,H
ADC A,208
@C LB4_9747
CALL zixc
DB 14
LD A,(0x6D)
LD C,A
LD HL,0+(LB7c_9886)
ADD HL,BC
INC HL
LD A,(HL)
LD (0x6E),A
INC HL
INC HL
LD A,(0x0C7A)
AND (HL)
DEC HL
DEC HL
DEC HL
ADD A,(HL)
LD (0x0C92),A
@C LB7c_8F00
@C LB7c_8F5E
LD A,(0x6E)
BIT 7,A
LD A,(0x0C92)
LD HL,0x70
JR NZ,czt155
ADC A,(HL)
JR czt156
czt155:
SUB (HL)
czt156:
LD (0x0C92),A
LD (0x0C),A
LD A,0
@C LB7c_9150
SCF
@C LB7c_8E7E
LD A,(0x71)
LD E,A
LD HL,0x0C69
ADD HL,DE
LD C,(HL)
LD A,C
LD (0x0C93),A
LD A,5
OR A
INC C
DEC C
JR Z,czt172
@C LM_7402
JR LB7c_8F00
czt172:
CALL zixc
DB 25
LD A,0x2D
JR czt27
LB7c_8F00:
LD A,(0x6E)
BIT 6,A
JR NZ,czt52a
BIT 5,A
JR Z,czt160
SCF
JR czt161
czt52a:
SCF
@C czt16a
LB7c_8F0D:
LD A,0x20
czt27:
@J LB4_9747
czt160:
LD A,0x74
@C LM_74CF
JR NC,LB7c_8F0D
czt161:
LD A,0x6B
@C LM_74CF
czt16a:
LD A,0x67
@J LM_74CF
LB7c_8F23:
CALL zixc
DB 17
LD A,255
JR czt27
LB7c_8F2C:
CALL czhd
DB 16,5
LD A,167
@C LB7c_82D2
LD A,3
LD (0x12),A
@C LB7c_8F23
LD A,6
LD (0x12),A
XOR A
LD (0x0C95),A
czt168:
LD C,0x80
LD HL,0x13
LD (HL),C
@C LB7c_8E8F
LD HL,0x12
INC (HL)
LD HL,0x0C95
INC (HL)
LD A,(HL)
CP 17
JR C,czt168
CCF
RET
LB7c_8F5E:
LD A,(0x6E)
AND 31
LD (0x6F),A
LD A,(0x0C94)
LD E,A
XOR A
LD (0x0C79),A
LD HL,0x6F
czt153:
DEC E
@J M LB7c_8F75
ADC A,(HL)
JR czt153''')

# ---- B7c TITLE (title screen), 94F1-9597. LDA VIA+&40 reads &38 on the CPC (x6z's hw()), so AND #&10 is never zero:
# TL3 (DEC JSTK : RTS) is unreachable and the key loop always calls RDKEY with A = &10.
refs['M'].add(0x2F18); refs['M'].add(0x2F1C)      # PATG, JSTK
O('B7c',0x94F1,0x9597,'''LD HL,0x0C29
LD (HL),E
PUSH AF
LD HL,0x85
LD (HL),C
@C LB7c_93FB
@C LB4_BB67
@C LB4_9FD3
LD A,13
@C LB4_B9FB
CALL zicol
DB 240
XOR A
LD (0x81),A
LD A,96
LD (0xAA),A
LD (0xA3),A
LD HL,0x7F7F
LD (0xB9),HL
LD C,128
LD A,C
LD (0x13),A
LD A,(0x85)
@C LB4_9BA2
CALL zixc
DB 6
LD A,30
@C LB4_973C
LD A,10
@C LM_74CF
CALL zixc
DB 6
LD A,(LM_2F18)
OR A
JR Z,cztla
LD A,13
@C LB7c_8124
cztla:
LD E,0
LD HL,0x75
LD (HL),E
LD A,20
LD (0x12),A
CALL zixc
DB 1
POP HL
LD A,H
@C LB7c_8124
CALL zixc
DB 7
LD A,12
@C LB7c_8124
LD A,12
LD (0x8B),A
LD A,5
LD (0x84),A
LD HL,LM_2F1C
LD (HL),0
cztl2:
LD A,(0xA3)
CP 1
JR Z,cztl1
LD HL,0xA3
DEC (HL)
cztl1:
@C LB4_B59D
LD A,(0x0C29)
LD C,A
LD (0xA2),A
LD A,0
LD (0x9C),A
LD (0x9F),A
@C LB4_A8E6
LD HL,0x84
DEC (HL)
@C LB4_BB72
JR Z,cztl2
RET''')

# ---- B7c CHECK (commander checksum: a pointer walk), JAMESON/TRNME/TR1/GTNME (name copies by LDIR, which keeps the
# carry; Y, X and the last byte loaded restored as the 6502 leaves them), 9597-95F4
refs['M'].add(0x36F7); refs['M'].add(0x375C); refs['M'].add(0x36F2)
refs['B7c'].add(0x976B); refs['B7c'].add(0x976C); refs['B7c'].add(0x9645)
O('B7c',0x9597,0x95F4,'''LD C,73
LD A,C
OR A
LD HL,0+(LM_36F7+80)
czck1:
ADC A,(HL)
INC HL
LD B,(HL)
PUSH AF
XOR B
LD B,A
POP AF
LD A,B
DEC HL
DEC HL
DEC C
JR NZ,czck1
LD B,0
RET
LB7c_95A5:
LD HL,0+(LM_375C)
LD DE,0+(LM_36F7)
LD C,97
LDIR
LD D,B
LD E,7
LD HL,0+(LB7c_976C)
LD (HL),E
INC E
DEC E
RET
LB7c_95B6:
LD A,(LB7c_976B)
LD (LB7c_976C),A
LD A,E
LD HL,0xA1
LD DE,0+(LM_36F7)
LD BC,8
LDIR
LD E,A
czgtr1:
LD A,E
LD HL,0+(LM_36F7)
LD DE,0xA1
LD BC,8
LDIR
LD E,A
LD D,B
LD A,(LM_36F7)
DEC C
RET
LB7c_95D1:
LD A,E
LD HL,0+(LM_36F7-5)
LD DE,0x9C
LD C,LOW(5)
LDIR
LD E,A
LD D,B
DEC C
LD A,7
LD (0+(LB7c_9645+2)),A
LD A,8
@C LB7c_8124
@C LB7c_95F4
LD A,9
LD (0+(LB7c_9645+2)),A
LD A,E
INC A
DEC A
JR Z,czgtr1
LD HL,0+(LB7c_976B)
LD (HL),E
RET''')

# ---- B7c DOENTRY (docking: hangar, then the mission checks), 8084-8106. BAY/BRIEF* read the carry: a CMP's carry
# reaches BAY through czen4c (CCF).  (R9) The BRIEF* paths print a non-empty TKN1 token (DETOK 11, 222, 223, 15, 10)
# before BAY, so BAY's carry there is DETOK's last character's, and 85AA's SCF is gone.
O('B7c',0x8084,0x8106,'''@C LB7c_9412
@C LB7c_8532
LD A,0
LD (0x75),A
LD (0x0879),A
LD (0x45),A
LD HL,0xFFFF
LD (0xD5),HL
LD (0xD6),HL
@C LB7c_8459
LD E,44
@C LM_2965
LD A,(0x0C34)
BIT 0,A
JR NZ,czen1
BIT 1,A
JR NZ,czen1
LD A,(0x0C7C)
INC A
DEC A
JR Z,czen4
LD A,(0x0C43)
SRL A
JR NZ,czen4
@J  LB7c_85CF
czen1:
AND 3
CP 3
JR NZ,czen2
@J  LB7c_85BE
czen2:
LD A,(0x0C43)
CP 2
JR NZ,czen4c
LD A,(0x0C34)
AND 15
CP 2
JR NZ,czen3
LD A,(0x0C7C)
CP 5
CCF
JR NC,czen4
@J  LB7c_8588
czen3:
CP 6
JR NZ,czen5
LD HL,(0x0C35)
LD A,L
CP 215
JR NZ,czen4c
LD A,H
CP 84
JR NZ,czen4c
@J  LB7c_859C
czen5:
CP 10
JR NZ,czen4c
LD HL,(0x0C35)
LD A,L
CP 63
JR NZ,czen4c
LD A,H
CP 72
JR NZ,czen4c
@J  LB7c_85AA
czen4c:
CCF
czen4:
@J  LB7c_94C0''')

# ---- B7c wfile / rfile (save and load commander: buffer copies by LDIR, a shared name copier czfn), 97F5-9866
# (czfn takes HL across @C: the @J before it has one space and czfn leaves by JR to the block's last RET, so there is
# no split point and wfile, czfn and rfile stay one piece: the @C is a plain CALL; a far call's thunk would load HL)
# (R6) rfile keeps no X over its copy (getzp's X = &F0 is gone; X is reloaded at both of LOD's exits) and sets no Y =
# 255 (LOD's paths reload Y before reading it: LD DE,&FF / DETOK's own, then RDKEY's)
refs['B7c'].add(0x97BE); refs['B7c'].add(0x97DE)
O('B7c',0x97F5,0x9866,'''LD HL,0+(LM_36F7+8)
LD DE,0x087E
LD BC,77
LDIR
LD HL,0x08CA
LD (HL),B
LD DE,0x08CB
LD C,LOW(179)
LDIR
LD HL,0+(LM_36F7)
LD DE,0+(LB7c_97BE+10)
LD B,7
CALL czfn
LD C,LOW(LB7c_97BE)
LD E,HIGH(LB7c_97BE)
JP LB7c_98E7
czfn:
LD A,(HL)
CP 13
JR Z,czfn4
LD (DE),A
INC HL
INC DE
DJNZ czfn
czfn4:
LD A,B
OR A
JR NZ,czfn5
INC B
czfn5:
LD A,0x20
czfn6:
LD (DE),A
INC DE
DJNZ czfn6
LD DE,7
JR czfnr
LB7c_9832:
LD HL,0xA1
LD DE,0+(LB7c_97DE+10)
LD B,7
CALL czfn
LD C,LOW(LB7c_97DE)
LD E,HIGH(LB7c_97DE)
CALL LB7c_98E7
LD HL,0x087E
LD DE,0x0791
LD BC,77
LDIR
LD D,B
czfnr:
RET''')

# ---- B7c TT182 (short-range chart loop), TT81, TT111 (nearest system: warm, 0.2/iter in the gate, kept tight),
# readdistnce, dockEd, hyp, TTX111, wW/wW2, TTX110, 8C62-8E29. FLFLLS (LDA #0 : LDY #&FF) and SCALEY2 (RTS) in line.
# (R6) TT111's loop keeps |dx|/2 in C only: the 6502's S was read by nothing (LL5 writes its own S).
O('B7c',0x8C62,0x8E29,'''LD A,(0x61)
LD HL,0x0C35
SUB (HL)
JR NC,cz182a
NEG
cz182a:
CP 29
@J NC LB7c_8D02
LD A,(0x5F)
INC L
SUB (HL)
JR NC,cz182b
NEG
cz182b:
CP 40
@J NC LB7c_8D02
LD A,(0x61)
DEC L
SUB (HL)
ADD A,A
ADD A,A
ADC A,104
LD (0x50),A
RRCA
RRCA
RRCA
AND 31
INC A
LD (0x10),A
LD A,(0x5F)
INC L
SUB (HL)
ADD A,A
ADC A,90
LD (0x22),A
SRL A
SRL A
SRL A
PUSH AF
LD E,A
ADD A,0x9C
LD L,A
LD H,B
LD C,(HL)
INC C
DEC C
JR Z,cz182p
INC E
INC L
LD C,(HL)
INC C
DEC C
JR Z,cz182p
DEC E
DEC E
DEC L
DEC L
LD C,(HL)
POP AF
INC C
DEC C
JR NZ,LB7c_8CE1
JR cz182e
cz182p:
POP AF
cz182e:
LD A,E
LD (0x12),A
CP 3
JR C,LB7c_8D02
CP 21
JR NC,LB7c_8D02
PUSH DE
LD A,(0x61)
@C LB7c_8D6B
POP DE
LD A,(0xE0)
OR A
JR NZ,LB7c_8D02
LD A,(0xDF)
CP 70
JR NC,LB7c_8D02
LD A,E
ADD A,0x9C
LD L,A
LD H,B
LD (HL),0xFF
LD A,0x80
LD (0x13),A
@C LB4_96B2
LB7c_8CE1:
LD A,B
LD (0x15),A
LD (0x23),A
LD A,(0x50)
LD (0x14),A
LD A,(0x63)
PUSH AF
AND 1
LD L,A
POP AF
LD A,L
ADC A,2
LD (0x56),A
LD A,B
LD E,0xFF
@C LB4_9CE4
LD E,0xFF
CALL zicol
DB 0xFF
LB7c_8D02:
@C LB7c_86EB
LD HL,0x8E
INC (HL)
@J NZ LB7c_8C62
RET
LB7c_8D0D:
PUSH DE
LD HL,0x0C37
LD DE,0x5E
LD BC,6
LDIR
POP DE
DEC C
RET
LB7c_8D18:
@C LB7c_8D0D
LD E,127
LD A,E
LD (0x7C),A
LD A,B
LD (0x78),A
LB7c_8D23:
LD A,(0x61)
LD HL,0xE1
SUB (HL)
JR NC,cz111a
NEG
cz111a:
SRL A
LD C,A
LD A,(0x5F)
INC L
SUB (HL)
JR NC,cz111b
NEG
cz111b:
SRL A
ADD A,C
LD L,LOW(0x7C)
CP (HL)
JR NC,LB7c_8D53
LD (HL),A
LD L,LOW(0x5E)
LD DE,0x6D
LD C,LOW(6)
LDIR
LD A,(0x78)
LD (0x82),A
LB7c_8D53:
@C LB7c_86EB
LD HL,0x78
INC (HL)
JR NZ,LB7c_8D23
LD L,LOW(0x6D)
LD E,LOW(0x5E)
LD C,LOW(6)
LDIR
LD A,(0x5F)
LD H,A
LD A,(0x61)
LD L,A
LD (0xE1),HL
LB7c_8D6B:
LD HL,0x0C35
SUB (HL)
JR NC,cz111c
NEG
cz111c:
@C LM_7DD9
LD H,A
LD A,(0x0C)
LD L,A
LD (0x56),HL
LD A,(0x5F)
LD HL,0x0C36
SUB (HL)
JR NC,cz111d
NEG
cz111d:
SRL A
@C LM_7DD9
LD H,A
LD A,(0x0C)
LD L,A
LD DE,(0x56)
ADD HL,DE
JR NC,cz111e
LD H,0xFF
cz111e:
LD (0x79),HL
LD A,H
LD D,B
@C LB4_A7E1
LD A,(0x79)
LD L,A
LD H,B
ADD HL,HL
ADD HL,HL
LD (0xDF),HL
@J LB4_9640
LB7c_8DB3:
@C LB4_8CB3
LD HL,0xF00F
LD (0x10),HL
LD A,205
@J LB7c_8124
LB7c_8DC3:
LD A,(0x87)
INC A
DEC A
JR NZ,LB7c_8DB3
LD A,(0x45)
INC A
DEC A
RET NZ
CALL zicol
DB 0xFF
@C LB4_BB4C
@J M LB7c_8E29
LD A,(0x81)
INC A
DEC A
JR Z,LB7c_8E23
PUSH AF
AND 0xC0
LD L,A
POP AF
LD A,L
INC L
DEC L
RET Z
@C LB7c_932F
LB7c_8DE1:
LD A,(0xDF)
INC A
DEC A
JR NZ,cz111f
LD A,(0xE0)
INC A
DEC A
RET Z
cz111f:
PUSH DE
LD HL,0x5E
LD DE,0x0CA0
LD BC,6
LDIR
POP DE
CALL zixc
DB 7
LD HL,0x0016
LD (0x12),HL
LD A,189
@C LB4_9747
LD A,(0xE0)
INC A
DEC A
JR NZ,cz111g
LD A,(0x0C41)
LD HL,0xDF
CP (HL)
CCF
JR C,cz111h
cz111g:
@J LB7c_8E83
cz111h:
LD A,0x2D
@C LB4_9747
@C LB4_96B2
LB7c_8E19:
LD A,15
LB7c_8E1B:
LD L,A
LD H,A
LD (0x44),HL
LD C,A
@J LB4_96A0
LB7c_8E23:
@C LB7c_8D18
JR LB7c_8DE1''')

# ---- B7c TT154 (var's tail), hyp1/TT112/GVL/hy9 (new system's market), GTHG, ptg/MJP (mis-jump), TT18
# (hyperspace arrival), TT110 (launch), TT114, SUNLAU, LCASH/MCASH, GCASH/GC2, bay, 8F75-915D. DORND reads the
# carry (ROL), so the carry is kept exact on every path that can reach it.  (R6) GC2 (914D) loads A = QQ29 and Q = A
# itself: both callers (TT219's buy, TT210's sell) did, the same two instructions.
# (R6) LCASH (9105) does not store T1 = Y: it subtracts E (Y) itself and nothing reads T1 after (census: none).
O('B7c',0x8F75,0x915D,'''LD (0x70),A
RET
LB7c_8F78:
@C LB7c_8E72
@C czqq3
LB7c_8F99:
@C LB4_A03B
LD (0x0C7A),A
LD C,B
XOR A
LD (0x8D),A
cz154a:
LD HL,LB7c_9886+1
ADD HL,BC
LD A,(HL)
LD (0x6E),A
@C LB7c_8F5E
LD HL,LB7c_9886+3
ADD HL,BC
LD A,(0x0C7A)
AND (HL)
DEC HL
ADD A,(HL)
LD HL,0x6E
BIT 7,(HL)
LD L,0x70
JR NZ,cz154b
SUB (HL)
JR cz154c
cz154b:
ADD A,(HL)
cz154c:
JP P,cz154d
XOR A
cz154d:
AND 0x3F
LD L,0x8D
LD E,(HL)
LD HL,0x0C69
ADD HL,DE
LD (HL),A
INC E
LD A,E
LD (0x8D),A
ADD A,A
ADD A,A
LD C,A
CP 63
JR C,cz154a
RET
LB7c_8FD9:
@C LB4_A019
LD A,0xFF
LD (0xBC),A
LD A,0x1D
@C LB4_9BA2
LD A,0x1E
@J LB4_9BA2
LB7c_8FEA:
LD HL,0x0C42
SET 0,(HL)
OR A
LB7c_8FF1:
LD A,3
@C LB4_B9FB
@C LB7c_851C
@C LB7c_9412
LD HL,0x0873
LD (HL),E
LB7c_8FFF:
@C LB7c_8FD9
LD A,2
LD HL,0x086B
CP (HL)
CCF
JR C,LB7c_8FFF
LD (0xE3),A
LD C,B
@C LB4_B99D
LD A,(0x0C36)
XOR 0x1F
LD (0x0C36),A
RET
LB7c_901A:
LD A,(0x0C41)
LD HL,0xDF
SUB (HL)
CCF
JR C,cz18a
XOR A
cz18a:
LD (0x0C41),A
LD A,(0x81)
INC A
DEC A
JR NZ,cz18b
@C LB4_B9FB
@C LB7c_851C
cz18b:
@C LB4_BB4C
BIT 7,A
JR Z,cz18c
LD HL,LM_2F18
BIT 7,(HL)
JR NZ,LB7c_8FEA
cz18c:
@C LB4_A03B
CP 253
CCF
JR C,LB7c_8FF1
@C LB7c_8F78
@C LB7c_9412
@C LB7c_9396
LD A,(0x81)
PUSH AF
AND 0x3F
LD L,A
POP AF
LD A,L
INC L
DEC L
RET NZ
@C LB4_8C49
LD A,(0x81)
INC A
DEC A
JR NZ,cz18t
LD HL,0x81
INC (HL)
LB7c_9058:
LD HL,0x87
LD C,(HL)
INC C
DEC C
JR Z,LB7c_9087
@C LB7c_8532
@C LB7c_9412
@C LB7c_8D18
LD HL,0xA4
INC (HL)
@C LB7c_9383
LD A,0x80
LD (0xA4),A
LD HL,0xA3
INC (HL)
@C LB7c_9096
LD A,12
LD (0x75),A
@C LB4_A2D2
LD HL,0x0C68
PUSH AF
OR (HL)
LD (HL),A
POP AF
LD A,0xFF
LD (0x81),A
@C LM_7B6C
LB7c_9087:
LD C,B
LD HL,0x87
LD (HL),B
@J LB4_B99D
cz18t:
@J P LB7c_8842
@J LB7c_8C33
LB7c_9096:
@C LB4_9B5B
@C LB4_9FD3
LD A,(0x0C9F)
AND 3
LD (0x9D),A
LD A,(0x0C9B)
AND 3
ADD A,3
SRL A
LD (0x9E),A
LD A,(0x9D)
LD L,LOW(0x9E)
SUB (HL)
JR NC,cz9096b
CPL
LD C,A
XOR A
DEC L
SUB (HL)
LD (HL),A
LD A,C
JR NZ,cz9096a
INC A
cz9096a:
OR 0x80
cz9096b:
LD (0x9E),A
LD A,(0x0C9B)
AND 3
ADD A,2
LD (0x7C),A
LD A,(0x0C9D)
AND 7
OR 1
LD L,LOW(0x7C)
ADD A,(HL)
OR 0x80
LD (0xA4),A
LD A,(0x0C97)
AND 2
OR 0x80
LD E,A
LD HL,LHZ_C042-1
ADD HL,DE
LD A,(HL)
LD HL,LHZ_C042+128
OR (HL)
AND 0x6F
LD (0xC0),A
PUSH DE
LD HL,0x9C
LD DE,0x0CCF
LD C,LOW(37)
LDIR
POP DE
DEC C
LD A,0x80
LD (0x0CF4),A
RET
LB7c_9105:
LD HL,0x0C40
LD A,(HL)
SUB C
LD (HL),A
DEC HL
LD A,(HL)
SBC A,E
LD (HL),A
DEC HL
LD A,(HL)
SBC A,B
LD (HL),A
DEC HL
LD A,(HL)
SBC A,B
LD (HL),A
CCF
RET C
LB7c_912C:
LD HL,0x0C40
LD A,C
ADD A,(HL)
LD (HL),A
DEC HL
LD A,E
ADC A,(HL)
LD (HL),A
DEC HL
LD A,B
ADC A,(HL)
LD (HL),A
DEC HL
LD A,B
ADC A,(HL)
LD (HL),A
OR A
RET
LB7c_914D:
LD A,(0x0C92)
LD (0x79),A
@C LM_7E11
LB7c_9150:
LD H,A
LD A,(0x0C)
LD L,A
ADD HL,HL
ADD HL,HL
LD C,L
LD A,H
LD E,A
RET''')      # (915A, JMP BAY: no caller)

# ---- B7c EQSHP (equip ship: the list, the purchase cascade et0..et11, pres/err), dn/dn2, eq, prx, qv (pick a
# view), hm, refund, 915D-9367
# et5..etB (items 6-11: BST, ESCP, BOMB, ENGY, DKCMP, GHYP) by one loop over czett (the flag's new value, its address
# in page &0C): Y = 111 + item - 6 for pres, X = the flag (0, or &7F for the bomb) and Y = 118 into dn as the 6502.
# (R8) qv (92E9) and refund (933B) run only as the laser items' JSR qv : LDA #type : JSR refund: one routine, A =
# the laser type on entry (kept on the stack over qv's menu), falling into refund with X = the view; its flags on
# entry to refund were qv's OR A (carry clear), now the site's (each an equal CP or an XOR: carry clear too; refund
# can pass the carry on through INC A : DEC A).  (R9) No site reads refund's exit carry (et3/et4 CP next, et9 XOR 13,
# et10 TT162: TT27 with A >= 10 reads no entry flags), and czref1 starts ADD A,A: the carry is not kept over its ADD HL
refs['B7c'].add(0x9367)    # PRXS_C
O('B7c',0x915D,0x9367,'''CALL czhd
DB 32,12
LD A,207
@C LB7c_8740
LD A,185
@C LB7c_82D2
LD A,0x80
LD (0x13),A
LD HL,0x12
INC (HL)
LD A,(0x0C97)
ADD A,3
CP 12
JR C,czeq1
LD A,14
czeq1:
LD (0x79),A
LD (0x0C93),A
LD L,LOW(0x79)
INC (HL)
LD A,70
LD HL,0x0C41
SUB (HL)
ADD A,A
LD (LB7c_9367),A
LD C,1
czeql1:
LD A,C
LD (0x83),A
@C LB4_963B
LD A,(0x83)
LD C,A
OR A
@C LM_7400
@C LB7c_8F0D
LD A,(0x83)
ADD A,104
@C LB4_9747
LD A,(0x83)
@C LB7c_92DC
SCF
CALL zixc
DB 25
LD A,6
@C LM_7404
LD A,(0x83)
INC A
LD C,A
LD HL,0x79
CP (HL)
JR C,czeql1
@C LB4_8CB3
LD A,127
@C LB7c_8E85
@C LB7c_8A16
@J Z LB7c_94C0
@J C LB7c_94C0
DEC A
PUSH AF
CALL zixc
DB 2
LD HL,0x12
INC (HL)
POP AF
PUSH AF
@C LB7c_92CC
POP AF
JR NZ,czet0
LD C,70
LD HL,0x0C41
LD (HL),C
czet0:
CP 1
JR NZ,czet1
LD HL,0x0C67
LD C,(HL)
INC C
LD E,124
LD A,C
CP 5
LD A,1
JR NC,czpres
LD (HL),C
@C LB4_9FE8
LD A,1
czet1:
LD E,107
CP 2
JR NZ,czet2
LD C,37
LD HL,0x0C4A
LD A,(HL)
CP C
LD A,2
JR Z,czpres
LD (HL),C
czet2:
CP 3
JR NZ,czet3
INC E
LD HL,0x0C5C
LD C,(HL)
INC C
DEC C
JR NZ,czpres
DEC (HL)
czet3:
CP 4
JR NZ,czet4
LD A,0x0F
@C LB7c_92E9
LD A,4
czet4:
CP 5
JR NZ,czet5
LD A,0x8F
@C LB7c_92E9
czet5:
LD E,111
PUSH BC
LD HL,czett
LD BC,0x0606
czetl:
CP C
JR Z,czetm
INC HL
INC HL
INC E
INC C
DJNZ czetl
POP BC
JR czet9
czpres:
LD HL,0x56
LD (HL),E
@C LB7c_92DF
@C LB7c_912C
LD A,(0x56)
@C LB7c_8740
LD A,31
@C LB4_9747
LB7c_9250:
@C LB7c_92C4
@J LB7c_94C0
czett:
DB 0xFF,0x5D,0xFF,0x62,0x7F,0x5E,0x01,0x5F,0xFF,0x60,0xFF,0x61
czetm:
POP BC
LD C,(HL)
INC HL
LD L,(HL)
LD H,0x0C
INC (HL)
DEC (HL)
JR NZ,czpres
LD (HL),C
CP 8
JR Z,czetn
LD C,B
czetn:
LD E,118
OR A
JR czet11
czet9:
CP 12
JR NZ,czet10
LD A,0x97
@C LB7c_92E9
czet10:
INC E
XOR 13
JR NZ,czet11
LD A,0x32
@C LB7c_92E9
czet11:
@C LB7c_92BC
@J LB7c_915D
LB7c_92BC:
@C LB7c_8F0D
LD A,119
@C LB7c_8740
LB7c_92C4:
@C LM_2970
LD E,25
@J LM_2965
LB7c_92CC:
@C LB7c_92DF
@C LB7c_9105
RET C
LD A,197
@C LB7c_8E85
@J LB7c_9250
LB7c_92DC:
DEC A
LB7c_92DF:
ADD A,A
LD E,A
LD HL,LB7c_9367
ADD HL,DE
LD C,(HL)
INC HL
LD E,(HL)
LD A,E
RET
LB7c_932F:
@C LB7c_8BB5
@C LB7c_8D18
@C LB7c_8BB5
@J LB4_8CB3
LB7c_92E9:
PUSH AF
LD A,(0x0C97)
CP 8
JR C,czqvz
LD A,32
@C LB4_B9FB
czqvz:
LD A,16
LD E,A
LD (0x12),A
czqvl:
CALL zixc
DB 12
LD A,E
ADD A,0x20
@C LB7c_8740
LD A,(0x12)
ADD A,80
@C LB4_9747
LD HL,0x12
INC (HL)
LD E,(HL)
LD A,E
CP 20
JR C,czqvl
@C LB4_8CB3
LB7c_9318:
LD A,175
@C LB7c_8E85
@C LB4_A5B8
SUB 0x30
CP 4
JR C,czqvt
@C LB4_8CB3
JR LB7c_9318
czqvt:
LD C,A
POP AF
LD (0x06),A
LD HL,0x0C44
ADD HL,BC
LD A,(HL)
OR A
JR Z,czref3
LD E,4
CP 0x0F
JR Z,czref1
LD E,5
CP 0x8F
JR Z,czref1
LD E,12
CP 0x97
JR Z,czref1
LD E,13
czref1:
LD A,C
LD (0x82),A
LD A,E
@C LB7c_92DF
@C LB7c_912C
LD A,(0x82)
LD C,A
LD L,LOW(0x0C44)
ADD HL,BC
czref3:
LD A,(0x06)
LD (HL),A
RET''')

for _a in (0x9645,0x976B,0x976C,0x97A6,0x97AC,0x97BE,0x97DE): refs['B7c'].add(_a)
for _a in (0x2F1E,0x2F13,0x2F55,0x374A,0x3749): refs['M'].add(_a)

# ---- B7c MT26 (read a line: OSW0L..OSW06; the BIT-skip bytes become jumps), 95F4-9645 (RLINE's data stays)
O('B7c',0x95F4,0x9645,'''LD A,(0x11)
PUSH AF
CALL zicol
DB 0xF0
LD E,8
@C LM_2965
@C LB7c_82D1
cz26l:
@C LB4_A5B8
CP 13
JR Z,cz26cr
CP 27
JR Z,cz26esc
CP 127
JR Z,cz26del
LD D,A
LD A,E
LD HL,LB7c_9645+2
CP (HL)
LD A,D
JR NC,cz26bel
INC HL
CP (HL)
JR C,cz26bel
INC HL
CP (HL)
JR NC,cz26bel
LD D,B
LD HL,0xA1
ADD HL,DE
LD (HL),A
INC E
JR cz26pr
cz26del:
LD A,E
OR A
JR Z,cz26bel
DEC E
LD A,127
JR cz26pr
cz26bel:
LD D,B
LD A,7
cz26pr:
@C LM_2B19
JR NC,cz26l
cz26cr:
LD HL,0xA1
ADD HL,DE
LD (HL),A
LD A,12
@C LM_2B19
JR cz26x
cz26esc:
SCF
cz26x:
POP HL
LD A,H
LD (17),A
RET''')

# ---- B7c FILEPR, ZERO, CATS (catalogue), DELT (delete), SVE (disc menu), loading, SV1 (save), SVEX, 964A-976B.
# The 6502's equal-compare paths leave the carry set (CMP).  (R9) No SCF for it: the next reader would be DETOK, whose
# entry flags reach its exit only for an empty token (TKN1 4, 25, 111-114, 198, 199, 214: AF' at DTEX), and these
# print non-empty ones (2, 8, 224) before any other flag reader
O('B7c',0x964A,0x976B,'''LD A,(LM_2F1E)
ADD A,3
@J LB7c_8124
LB7c_9653:
LD HL,0x087D
LD C,60
cz96z:
LD (HL),B
DEC HL
DEC C
JP P,cz96z
LD A,B
RET
LB7c_965E:
@C LB7c_976D
RET C
LD (LB7c_97A6+4),A
LD (OM_74CD),A
LD A,3
@C LB7c_8124
LD A,1
LD (LM_2F13),A
LD (0x10),A
LD C,LOW(LB7c_97A6)
LD E,HIGH(LB7c_97A6)
CALL LB7c_98E7
LD HL,LM_2F13
LD (HL),B
OR A
RET
LB7c_9687:
@C LB7c_965E
JR C,LB7c_96B7
LD A,(LB7c_97A6+4)
LD (LB7c_97AC+8),A
LD A,8
@C LB7c_8124
@C LB7c_95F4
LD A,E
INC A
DEC A
JR Z,LB7c_96B7
LD HL,0xA1
LD DE,LB7c_97AC+10
LD BC,9
LDIR
LD D,B
LD C,LOW(LB7c_97AC)
LD E,HIGH(LB7c_97AC)
CALL LB7c_98E7
LB7c_96B7:
LD (zspsave),SP
@C LB7c_86E1
LD A,1
@C LB7c_8124
@C LB4_A5BA
CP 0x31
JR Z,cz96ld
CP 0x32
JR Z,cz96sv
CP 0x33
JR Z,cz96ct
CP 0x34
JR NZ,cz96j18
@C LB7c_9687
JR LB7c_96B7
cz96j18:
CP 0x35
JR NZ,cz96f13
LD A,224
@C LB7c_8124
@C LB7c_93ED
JR NC,cz96f13
@C LB7c_95A5
@J LB7c_94C9
cz96f13:
OR A
RET
cz96ct:
@C LB7c_965E
@C LB4_A5BA
JR LB7c_96B7
cz96ld:
@C LB7c_95D1
@C LB7c_976D
RET C
LD (LB7c_97DE+6),A
@C LB7c_9786
@C LB7c_95B6
SCF
RET
cz96sv:
@C LB7c_95D1
@C LB7c_95B6
LD HL,0x0C7D
SRL (HL)
LD A,4
@C LB7c_8124
LD HL,0x0C34
LD DE,LM_36F7+8
LD BC,77
LDIR
LD D,B
@C LB7c_9597
LD (LM_374A),A
XOR 0xA9
LD (LM_3749),A
XOR 0xA9
OR 0x80
LD HL,0x0C42
XOR (HL)
LD L,0x3F
XOR (HL)
XOR 0x5A
LD L,0x7C
XOR (HL)
@C LB4_963B
@C LB4_963B
PUSH BC
LD HL,LM_36F7+8
LD DE,0x0791
LD BC,77
LDIR
POP BC
LD DE,0x00FF
@C LB7c_976D
JR C,cz96x9
LD (LB7c_97BE+6),A
@C LB7c_97F5
cz96x9:
@C LB7c_94C9
OR A
RET
; (warm, merge fix) DOSCLI (LB7c_98E7) is reached by plain CALL/JP: it reads the OSCLI string through (E C), an
; address in its callers' segment (the LB7c_97A6.. blocks), so all of them must share one segment; with far calls it
; read another segment's bytes there whenever the layout split them (sc1: LOAD failed, 'not a commander file', an
; extra RDKEY).  (R6) No getzp around it (czosc gone): see getzp below''')

# ---- B7c GTDRV (drive number), LOD, LOR, ELT2F, 976D-97A6
O('B7c',0x976D,0x97A6,'''LD A,2
@C LB7c_8124
@C LB4_A5BA
OR 0x10
@C LM_2B19
PUSH AF
@C LM_74CA
POP HL
LD A,H
CP 0x30
JR C,LB7c_9799
CP 0x34
CCF
RET
LB7c_9786:
@C LB7c_9832
LD A,(0x0791)
BIT 7,A
JR Z,cz97l
LB7c_979B:
LD A,9
@C LB7c_8124
@C LB4_A5BA
@J LB7c_96B7
cz97l:
PUSH BC
LD HL,0x0791
LD DE,LM_36F7+8
LD C,77
LDIR
POP BC
LD DE,0x00FF
LB7c_9799:
SCF
RET''')

# ---- B7c DETOK: MT27, MT28, DETOK3 (RUTOK), DETOK (TKN1), DTEN, 8106-8138 (falls into 31_planet2's DTL1).
# Y and V on the stack (PUSH DE, PUSH HL), A as PUSH AF: balanced at DTEX.
refs['B7c'].add(0x99B7); refs['B7c'].add(0x8291); refs['B7c'].add(0x8687); refs['HZ'].add(0xD7B5)
for _a in (0x3698,0x74C3,0x74C4,0x74C5,0x74C7,0x74C8,0x74C9): refs['M'].add(_a)
O('B7c',0x8106,0x8138,'''LD A,217
JR czdk0
LB7c_810A:
LD A,220
czdk0:
LD HL,0x0C43
ADD A,(HL)
JR LB7c_8124
LB7c_8112:
LD HL,LHZ_D7B5
JR czdk1
LB7c_8124:
LD HL,LB7c_99B7
czdk1:
PUSH AF
LD C,A
PUSH DE
EX DE,HL
LD HL,(0x3A)
PUSH HL
LD (0x3A),DE
LD D,B
LD E,B''')

# ---- B7c DTL2 (print the token's characters; the carry from the last character survives in AF' to DTEX),
# DTEX, DETOK2/DT8/DTS/DT10/DT5/DT9 (one character or token), DT3/DTM/DT7 (the MT jump table: CALL via JP (HL),
# no self-modified CALL), DT6 (random token), MT1/MT2/MT8/MT9/MT13/MT6/MT5/MT17/MT18/MT19, VOWEL (CPIR on a table),
# 8148-8291
O('B7c',0x8148,0x8291,'''EX AF,AF'
INC E
JR NZ,czdk2
LD HL,0x3B
INC (HL)
czdk2:
LD HL,(0x3A)
ADD HL,DE
LD A,(HL)
XOR 0x57
JR Z,czdk3
@C LB7c_8163
JR LB7c_8148
czdk3:
EX AF,AF'
LB7c_8159:
POP HL
LD (0x3A),HL
POP DE
POP HL
LD A,H
INC A
DEC A
RET
LB7c_8163:
CP 32
JR C,LB7c_81AF
LD HL,LM_74C5
BIT 7,(HL)
JR Z,LB7c_817C
LD C,A
PUSH DE
LD HL,(0x3A)
PUSH HL
LD A,C
@C LB4_9747
JR LB7c_81CC
LB7c_817C:
CP 0x5B
JR C,LB7c_8198
CP 0x81
JR C,LB7c_81D5
CP 0xD7
CCF
@J NC LB7c_8124
SUB 0xD7
ADD A,A
LD C,A
PUSH BC
LD HL,LM_3698
ADD HL,BC
LD A,(HL)
@C LB7c_8198
POP BC
LD HL,LM_3698+1
ADD HL,BC
LD A,(HL)
LB7c_8198:
ASSERT HIGH(LM_74C3)==HIGH(LM_74C9)
CP 0x41
JR C,czdk9
LD HL,LM_74C8
BIT 7,(HL)
JR NZ,czdk10
LD L,LOW(LM_74C4)
BIT 7,(HL)
JR NZ,czdk5
czdk10:
LD L,LOW(LM_74C3)
OR (HL)
czdk5:
LD L,LOW(LM_74C9)
AND (HL)
czdk9:
@J LM_74CF
LB7c_81AF:
LD C,A
PUSH DE
LD HL,(0x3A)
PUSH HL
LD A,C
ADD A,A
LD C,A
LD HL,LB7c_8291-2
ADD HL,BC
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD A,C
SRL A
CALL czdkj
LB7c_81CC:
POP HL
LD (0x3A),HL
POP DE
RET
czdkj:
JP (HL)
LB7c_81D5:
LD (0x0A),A
PUSH DE
LD HL,(0x3A)
PUSH HL
OR A
@C LB4_A03B
LD E,0xFF
czdk6:
INC E
SUB 51
JR NC,czdk6
LD A,E
CP 5
JR C,czdk7
DEC E
czdk7:
LD A,(0x0A)
LD C,A
LD HL,LB7c_8687-91
ADD HL,BC
LD A,E
ADD A,(HL)
@C LB7c_8124
JR LB7c_81CC
LB7c_81FE:
LD A,B
JR czdkm2
LB7c_8201:
LD A,0x20
czdkm2:
LD (LM_74C3),A
LD A,B
LD (LM_74C8),A
RET
LB7c_820C:
CALL zixc
DB 6
LD A,0xFF
LD (LM_74C4),A
RET
LB7c_8217:
CALL zixc
DB 1
@J LB4_B9FB
LB7c_821E:
LD A,0x80
LD (LM_74C8),A
LD A,0x20
LD (LM_74C3),A
RET
LB7c_8229:
LD A,0x80
LD (0x13),A
LD A,0xFF
JR czdkm5
LB7c_8230:
LD A,B
czdkm5:
LD (LM_74C5),A
RET
LB7c_8236:
LD HL,0x13
RES 6,(HL)
LD A,3
@C LB4_9747
LD HL,LM_74C7
LD C,(HL)
LD HL,0x0B45
ADD HL,BC
LD A,(HL)
@C LB7c_8279
JR NC,czdk171
LD HL,LM_74C7
DEC (HL)
czdk171:
LD A,153
@J LB7c_8124
LB7c_8254:
@C LB7c_8273
@C LB4_A03B
PUSH AF
AND 3
LD E,A
POP AF
czdk18:
@C LB4_A03B
AND 0x3E
LD C,A
LD HL,LM_3698+2
ADD HL,BC
LD A,(HL)
@C LB7c_8198
LD HL,LM_3698+3
ADD HL,BC
LD A,(HL)
@C LB7c_8198
DEC E
JP P,czdk18
RET
LB7c_8273:
LD A,0xDF
LD (LM_74C9),A
RET
LB7c_8279:
OR 0x20
LD HL,czdkv
LD BC,5
CPIR
SCF
RET Z
CCF
RET
czdkv:
DB 0x61,0x65,0x69,0x6F,0x75''')

# ---- B7c PDESC (system description, PDL1 over the 256 RUPLA entries as the 6502 does), PD3, PD1, BRIEF2/BRP/
# BRIEF3/DEBRIEF2/DEBRIEF/BRIEF (missions: the Constrictor fly-by BRL1/BRL2), BRIS, PAUSE, MT23, MT29, PAS1,
# PAUSE2, ping, 853C-8687. LL9B reads the carry: kept exact into it.
# (R5) NRU% = 0 makes the 6502's PDL1 scan Y = 0, 255..1 over RUPLA-1/RUGAL-1, i.e. 256 bytes of BBC memory past the
# 26-entry tables (RUTOK's text): reading the CPC's own bytes there gave spurious matches the BBC never has. Of the BBC's
# bytes (ref init.hazel &D780-&D899), the entries past 26 that can match (RUGAL AND &7F < 8) share no (system, galaxy)
# with entries 1-26, so a match there either prints an out-of-table RUTOK token on the BBC (bit 7 set, or TP bit 0 set:
# the source's documented NRU% bug, garbage or a freeze) or falls to PD1 exactly as no match does. Scanning 26..1 is
# therefore exact wherever the BBC itself is well defined.
refs['HZ'].add(0xD781); refs['HZ'].add(0xD79B)
O('B7c',0x853C,0x8687,'''LD HL,(0xDF)
LD A,H
OR L
JR NZ,LB7c_857A
LD A,(0x87)
OR A
JP P,LB7c_857A
LD E,26
czpd1:
LD HL,LHZ_D781-1
ADD HL,DE
LD A,(0x82)
CP (HL)
JR NZ,czpd2
LD HL,LHZ_D79B-1
ADD HL,DE
LD C,(HL)
LD A,C
AND 0x7F
LD HL,0x0C43
CP (HL)
JR NZ,czpd2
OR C
JP M,LB7c_856A
LD A,(0x0C34)
SRL A
JR NC,LB7c_857A
@C LM_368B
LD A,1
JR czpd3
LB7c_856A:
LD A,176
czpd3:
@C LB7c_8163
LD A,E
@C LB7c_8112
LD A,177
JR LB7c_8585
czpd2:
DEC E
JR NZ,czpd1
LB7c_857A:
LD HL,(0x60)
LD (0x02),HL
LD HL,(0x62)
LD (0x04),HL
LD A,5
LB7c_8585:
@J LB7c_8124
LB7c_8588:
LD HL,0x0C34
SET 2,(HL)
LD A,11
LB7c_8592:
LD HL,0x11
LD (HL),0xFF
@C LB7c_8124
@J LB7c_94C0
LB7c_859C:
LD A,(0x0C34)
AND 0xF0
OR 0x0A
LD (0x0C34),A
LD A,222
JR LB7c_8592
LB7c_85AA:
LD HL,0x0C34
SET 2,(HL)
LD A,2
LD (0x0C5F),A
LD L,LOW(0x0C7C)
INC (HL)
LD A,223
JR LB7c_8592
LB7c_85BE:
LD HL,0x0C34
RES 0,(HL)
LD C,0x50
LD E,0xC3
@C LB7c_912C
LD A,15
JR LB7c_8592
LB7c_85CF:
LD HL,0x0C34
SET 0,(HL)
@C LB7c_862C
@C LB4_9FD3
LD A,0x1F
LD (0x85),A
@C LB4_9BA2
CALL zixc
DB 1
LD (0xA3),A
LD A,13
@C LB4_B9FB
LD A,64
LD (0x84),A
czbrl1:
LD C,0x7F
LD HL,0x7F7F
LD (0xB9),HL
@C LB4_A8EC
@C LB4_B59D
LD HL,0x84
DEC (HL)
JR NZ,czbrl1
czbrl2:
LD L,LOW(0x9C)
SRL (HL)
LD L,0xA2
INC (HL)
JR Z,czbr2
INC (HL)
JR Z,czbr2
LD L,0x9F
LD C,(HL)
INC C
LD A,C
CP 120
CCF
JR NC,czbrs
LD C,120
czbrs:
LD (HL),C
@C LB4_A8EC
@C LB4_B59D
LD HL,0x84
DEC (HL)
JR czbrl2
czbr2:
LD L,LOW(0xA3)
INC (HL)
@C LB7c_865A
LD A,10
JP LB7c_8592
LB7c_862C:
LD A,216
@C LB7c_8124
LD E,100
@J LM_2965
LB7c_8636:
@C LB7c_865A
JR NZ,LB7c_8636
czpal1:
@C LB7c_865A
JR Z,czpal1
LD A,B
LD (0xBB),A
LD A,1
@C LB4_B9FB
@C LB4_A8EC
LB7c_864C:
LD A,10
JR czmt29
LB7c_864F:
LD A,6
czmt29:
LD (0x12),A
CALL zicol
DB 0xFF
@J LB7c_821E
LB7c_865A:
LD A,120
LD (0x9F),A
LD A,B
LD (0x9C),A
LD (0xA2),A
LD A,2
LD (0xA3),A
@C LB4_A8EC
@C LB4_B59D
@J LB4_BB72
LB7c_8671:
@C LB4_BB72
JR NZ,LB7c_8671
@C LB4_BB72
JR Z,LB7c_8671
RET
LB7c_867C:
LD HL,(0x0C35)
LD (0xE1),HL
LD A,L
LD C,B
DEC C
RET''')

# ---- B7c TT170 (start), DEATH2, BR1, QU5, likeTT112 (as hyp1's TT112: shared czqq2), BAY, DFAULT (CMP CHK's
# result is dead: the 6502 NOPs out its branch), tZ, 9465-94F1
O('B7c',0x9465,0x94F1,'''LD SP,0x3E00
@C LB7c_93FB
LB7c_946B:
LD SP,0x3E00
@C LB7c_9412
@C LB4_BB67
CALL zixc
DB 3
LD C,11
LD A,6
LD E,200
@C LB7c_94F1
LD A,C
CP 0x59
JR NZ,LB7c_948B
@C LB7c_94C9
@C LB7c_96B7
LB7c_948B:
@C LB7c_94C9
@C LB4_9FE8
LD A,7
LD C,0x20
LD E,100
@C LB7c_94F1
@C LB7c_867C
@C LB7c_8D18
@C LB7c_8E72
@C czqq2
LB7c_94C0:
LD A,0xFF
LD (0x87),A
LD A,0x88
INC A
DEC A
@J LM_21AB
czqq3:
LD HL,0x0CA0
DB 0x01
czqq2:
LD HL,0x5E
PUSH DE
LD DE,0x0C9A
LD BC,6
LDIR
POP DE
LD A,B
LD (0x087B),A
LD HL,(0xD9)
LD (0x0C96),HL
LD A,(0xD8)
LD (0x0C94),A
RET
LB7c_94C9:
PUSH DE
LD HL,LM_36F7
LD DE,0x0C2C
LD BC,84
LDIR
POP DE
LD HL,0x81
LD (HL),C
@C LB7c_9597
XOR 0xA9
LD C,A
LD HL,LM_3749
CP (HL)
CCF
LD A,(0x0C42)
JR Z,cz170z
SET 7,A
cz170z:
SET 3,A
LD (0x0C42),A
INC A
DEC A
RET''')

# ---- B7c HME2 (find a system by name: HME3/HME4 compare, zero-page wrap of INWK+5,X kept), HME6, HME5, 83DD-8435
O('B7c',0x83DD,0x8435,'''CALL zicol
DB 0xFF
LD A,14
@C LB7c_8124
@C LB7c_8BB5
@C LB7c_8D0D
LD A,B
LD (0x8E),A
czhm3:
@C LM_368B
@C LB4_96B2
LD HL,LM_74C7
LD C,(HL)
LD A,C
ADD A,0xA1
LD L,A
LD H,B
LD A,(HL)
CP 13
JR NZ,czhm6
czhm4:
DEC C
LD A,C
ADD A,0xA1
LD L,A
LD H,B
LD A,(HL)
OR 0x20
LD HL,0x0B46
ADD HL,BC
CP (HL)
JR Z,czhm4
BIT 7,C
JR NZ,czhm5
czhm6:
@C LB7c_86EB
LD HL,0x8E
INC (HL)
JR NZ,czhm3
@C LB7c_8D18
@C LB7c_8BB5
@C LM_296C
LD A,215
@J LB7c_8124
czhm5:
LD A,(0x5F)
LD H,A
LD A,(0x61)
LD L,A
LD (0xE1),HL
@C LB7c_8D18
@C LB7c_8BB5
@C LM_368E
@J LB4_A2BA''')

# ---- B7c DKS3 (toggle a game option), 9866-9886
refs['B7c'].add(0x805E); refs['M'].add(0x2F16)
O('B7c',0x9866,0x9886,'''LD A,C
LD HL,LB7c_805E
ADD HL,DE
CP (HL)
RET NZ
LD HL,LM_2F16
ADD HL,DE
LD A,(HL)
CPL
LD (HL),A
BIT 7,A
JR Z,czdks3
@C LM_7599
czdks3:
@C LM_7599
PUSH DE
LD E,20
@C LM_2965
POP DE
LD A,E
INC A
DEC A
RET''')

# ---- B7c getzp (swap zero page &90-&EF with a copy at &0300), 8040-805E: gone (R6).  The BBC swaps because the MOS
# and DFS use &90-&EF during a disc command; the CPC's native disc code (11_disc) uses none of it, and nothing that
# runs between the two swaps (DOSCLI, zdos, zcat's CHPR / F_CHAR / glyph calls) writes or reads &90-&EF (checked by
# hand, and by a write/read watch on &90-&EF between the swaps over all 36 cov sessions: none).  So the pair is the
# identity on the game's zero page.  Exit registers: A = 9, X = &F0 are dead at all four DOSCLI sites and in NEWBRK
# (each reloads A and C before reading them); the carry (set) is kept by DOSCLI's exit SCF; Y was the BBC MOS's &EF
# byte (not reproducible: unread).  &0390-&03EF stops being swapped, which also ends a latent hazard: link.py puts
# fixed code and data there (57_gB4c's PLUT gc_pu*, 50_b4's B83A in this layout), and the swap overwrote them for the
# length of every disc command.
O('B7c',0x8040,0x805E)

# ---- B7c SCALEY/SCALEY2/SCALEX, tnpr1/tnpr/Tml/kg (cargo room: A kept in D while summing), DOXC, DOYC,
# TRADEMODE/TRADEMODE2, 86AD-86EB (DOXC/DOYC, a bare STA, are done in line by their callers)
# (SCALEY is SRL A and SCALEY2/SCALEX a bare RET: their callers do the SRL A in line or nothing, and they are gone;
# one kept H across a call, farcheck --all)
O('B7c',0x86AD,0x86EB,'''LB7c_86B0:
LD (0x0C95),A
LD A,1
LB7c_86B5:
PUSH AF
LD D,A
LD C,12
LD A,(0x0C95)
CP 13
JR NC,cztnkg
LD A,D
LD HL,0x0C57
cztnl:
ADC A,(HL)
DEC HL
DEC C
JP P,cztnl
LD HL,0x0C65
ADC A,(HL)
LD L,LOW(0x0C4A)
LD D,B
CP (HL)
cztnx:
CCF
POP HL
LD A,H
INC A
DEC A
RET
cztnkg:
LD E,A
LD A,D
LD D,B
LD HL,0x0C4B
ADD HL,DE
ADD A,(HL)
CP 200
JR cztnx
LB7c_86DB:
@C LB4_B9FB
@C LB7c_82D1
LB7c_86E1:
CALL zicol
DB 0xFF
RET
;- czhd (R5): CALL czhd : DB m, x = LD A,m : @C TT66 : CALL zixc : DB x (five screens' heads); zixc reads x
;- at the return address czhd pushed back. A plain CALL: the bytes are read from the caller's segment. (HL is set
;- before zixc only for farcheck: zixc's EX (SP),HL passes the caller's HL through, which it counts as a read.)
czhd:
POP HL
LD A,(HL)
INC HL
PUSH HL
@C LB7c_86DB
LD L,A
LD H,A
JP zixc''')

# ==== B5d (the disc window): r_disc's tail, the row-replot setup and the K-mode (dirty row) code
# ---- pf5/plain/s1/s2/alla/tail (the rows to redraw: DYA/DYZ clipped to PRLO/PRHI in H,L), 80FB-814D (falls
# into 20_raster's r_dstars)
refs['B5'].add(0x99D8); refs['B5'].add(0x99DE); refs['B5'].add(0x99DD)
O('B5d',0x80FB,0x814D,'''LD A,(LB5_99C9)
LD C,A
LD HL,LB5_99D8
ADD HL,BC
LD A,(0x17F5)
OR (HL)
@J NZ LB5d_8150
LD HL,(LB5_99DE)
LD A,H
CP L
JR C,czpf5a
LD A,(LB5_99DD)
LD C,A
LD A,(LB5_99DC)
CP L
JR C,czpf5b
LD L,A
czpf5b:
LD A,H
CP C
JR C,czpf5c
LD H,C
czpf5c:
LD (LB5_99DE),HL
LD A,(LB5_99DC)
LD C,A
LD A,L
@C LB5d_8846
LD A,(LB5_99DE)
LD C,A
LD A,(LB5_99DF)
INC A
@C LB5d_8870
LD A,(LB5_99DF)
LD C,A
INC C
JR czpf5t
czpf5a:
LD A,(LB5_99DC)
LD C,A
czpf5t:
LD A,(LB5_99DD)
INC A
@C LB5d_8846''')

# ---- r_dbm (new buffer: falls into 22_raster3's operand patching), 8150-815B
refs['B5'].add(0xAAC3)
O('B5d',0x8150,0x815B,'''LD A,(LB5_99C9)
LD C,A
LD HL,LB5_AAC3
CP (HL)
@J Z LB5d_81CD
LD (HL),C''')

# ---- pt/m0 (r_bdn cleared by LDDR; its page is patched through OB5d_81D7+1 as before), 81CD-81E2
O('B5d',0x81CD,0x81E2,'''ASSERT LOW(LB5_9000)==0
LD A,(LB5_99C9)
LD C,A
LD HL,LB5_99D8
ADD HL,BC
LD A,(HL)
OR A
JR NZ,LB5d_81E2
DB 0x21
OB5d_81D7:
DW LB5_9000+191
LD (HL),A
LD D,H
LD E,L
DEC E
LD BC,191
LDDR
LD D,B
LD HL,LB5_99C9
LD C,(HL)''')

# ---- z9 (r_dmb over PRLO..PRHI, r_bon = 0, then r_dstars in line), 8232-8242
refs['B5'].add(0xAACB)
O('B5d',0x8232,0x8242,'''LD HL,(LB5_99DC)
LD C,L
LD A,H
INC A
@C LB5d_8242
LD HL,LB5_AACB
LD (HL),B
LD A,(LB5_99E0)
LD HL,LB5_99D7
CP (HL)
CCF
RET NC
LD (HL),A
RET''')

# ---- r7_crep (row replot over the band c_BT..c_BB; the R_PRCWB = 0 and DYZ >= DYA test are done by its one
# caller, 20_raster's r_disc head), b1/b2/band/k1/k9/p1/p2/p3/nar/n1..n5, rep, r7_rowrep (dlh/drh into frow's
# three live operands; the 6502's other five (r_ftail's 8E05..8E21, 8D79, krow's two) are 20_raster's dummy words or
# read from frow's, and are not written), fnb (was ovr.py's 8D3B-8D51), 8D51 (X = Y, krow if K mode), 8C3F-8D58
refs['B5d'].add(0x8EC2); refs['B5d'].add(0x8EC4)
for _a in (0x99CE,0x99D0,0x99D6,0x99E0): refs['B5'].add(_a)
for _a in (0x22CB,0x22CC,0x22CD,0x22CE,0x22CF,0x22D0): refs['M'].add(_a)
O('B5d',0x8C3F,0x8D58,'''LD A,(LB5_99C9)
LD C,A
LD HL,LB5_99CE
ADD HL,BC
LD A,(HL)
LD HL,LB5_99DA
CP (HL)
JR C,czcr1
LD A,(HL)
czcr1:
LD (0x24),A
LD HL,LB5_99D0
ADD HL,BC
LD A,(HL)
LD HL,LB5_99DB
CP (HL)
JR NC,czcr2
LD A,(HL)
czcr2:
LD (0x25),A
LD HL,LB5_99DE
LD E,(HL)
LD HL,0x24
CP (HL)
JR NC,czcr3
LD A,(LB5_99DF)
@C LB5d_8D06
LD HL,0x00FF
LD (LB5_99DC),HL
RET
czcr3:
LD A,(LM_22CB)
OR A
JP P,czcr5
LD A,(0x24)
LD C,A
czcr4:
LD HL,0x1C00
ADD HL,BC
LD A,(LM_22CD)
AND (HL)
LD (HL),A
LD A,C
LD HL,0x25
CP (HL)
INC C
JR C,czcr4
LD A,(LB5_99DE)
LD E,A
czcr5:
LD A,E
LD L,LOW(0x24)
CP (HL)
JR NC,czcr6
LD A,(HL)
DEC A
LD HL,LB5_99DF
CP (HL)
JR C,czcr7
LD A,(HL)
czcr7:
@C LB5d_8D06
czcr6:
LD A,(0x25)
INC A
JR Z,czcr8
LD E,A
LD HL,LB5_99DE
CP (HL)
JR NC,czcr9
LD E,(HL)
czcr9:
LD A,E
LD (0x1A),A
LD A,(LB5_99DF)
CP E
CALL NC,LB5d_8D06
czcr8:
LD HL,(LB5_99DC)
LD DE,(0x24)
LD A,L
CP E
JR NC,czcn1
LD L,E
czcn1:
LD A,H
CP D
JR C,czcn2
LD H,D
czcn2:
LD (LB5_99DC),HL
LD DE,(LB5_99DE)
LD A,E
CP L
JR NC,czcn3
LD E,L
czcn3:
LD A,D
CP H
JR C,czcn4
LD D,H
czcn4:
LD A,D
CP E
JR NC,czcn5
LD DE,0x00FF
czcn5:
LD (LB5_99DE),DE
LD D,B
RET
LB5d_8D06:
LD (LB5_99E0),A
INC A
LD (0x1E),A
LD HL,LB5_99D6
LD A,E
CP (HL)
JR NC,czrp1
LD (HL),E
czrp1:
LD A,(LB5_99C9)
LD C,A
LD HL,LB5d_8EC2
ADD HL,BC
LD A,(HL)
LD (OB5d_8D6C+1),A
LD HL,LB5d_8EC4
ADD HL,BC
LD A,(HL)
LD (OB5d_8D58+1),A
LD (OB5d_8D7C+1),A
LD HL,LB5d_8D58
LD A,(LM_22CB)
OR A
JP P,czfnb0
LD HL,LB5d_8DB0
czfnb0:
LD (OB5d_8DA7),HL
LD C,E
LD A,E
@J M LB5d_8DB0''')

# ---- krow/kp/r_kd3/r_kd1/kp1 (K mode: mark the row dirty; it reads frow's operand words OB5d_8D58 / OB5d_8D6C, which
# rep patches, instead of two slots of its own), 8DB0-8DE5
O('B5d',0x8DB0,0x8DE5,'''LD HL,0x1C00
ADD HL,BC
LD A,(LM_22CC)
AND (HL)
@J Z LB5d_8D58
XOR (HL)
OR 0x80
LD (HL),A
LD HL,LM_22D0
INC (HL)
LD HL,(OB5d_8D58)
ADD HL,BC
LD A,(HL)
OR 3
LD HL,0x1D00
ADD HL,BC
LD (HL),A
LD HL,(OB5d_8D6C)
ADD HL,BC
LD A,(HL)
AND 0xFC
LD HL,0x1000
ADD HL,BC
LD (HL),A
LD HL,LM_22CE
LD A,C
CP (HL)
JR NC,czkp1
LD (HL),C
czkp1:
ASSERT HIGH(LM_22CF)==HIGH(LM_22CE)
LD L,LOW(LM_22CF)
CP (HL)
@J C LB5d_8DA4
LD (HL),C
@J LB5d_8DA4''')

# ---- k_commit/go/none, k_kill, k_clear/kcl1 (LDIR), 8EF7-8F2F
O('B5d',0x8EF7,0x8F2F,'''ASSERT LM_22CF==LM_22CE+1
LD A,0x7F
LD (LB5d_8F31),A
LD HL,(LM_22CE)
LD A,L
CP H
JR Z,czkc1
JR NC,czkc2
czkc1:
LD C,H
@C LB5d_8EC6
czkc2:
LD HL,0x00FF
LD (LM_22CE),HL
LD A,L
RET
LB5d_8F15:
PUSH AF
LD A,(LM_22CD)
AND 0x7F
LD (LB5d_8F31),A
POP AF
@J LB5d_8EC6
LB5d_8F22:
PUSH BC
LD HL,0x1C00
LD (HL),B
LD DE,0x1C01
LD BC,191
LDIR
POP BC
LD DE,0x00FF
XOR A
SCF
RET''')

# ---- B7c 8028 (setints' RTS: the last compiled instruction in B7c; no caller, tools/zreach.py)
O('B7c',0x8028,0x8029)
