# Game logic and maths overrides (stardust, multiply/divide, ship copy).
#
# Routines are optimised in place, one copy each: no per-segment duplicates (the 128K fit counts every
# byte). Override text is emitted indented, so the linker's @J/@C far conversion does NOT apply to it:
# a raw JP/CALL here only works if its target lands in the same segment.

# ---- MALW / MALC: 37-byte INWK <-> K% copies for slots 0-5, LDI instead of 37 unrolled LDA/STA.
# LDI keeps carry but writes P/V, and the source requires C and V to survive MALW: F rides in AF'.
# MALC's ASL leaves carry clear and V alone, hence the restored F plus SCF/CCF on both of its exits.
refs['M'].add(0x35CC)
_LDI37='LDI\n'*37
O('M',0x3431,0x34F9,f'''EX AF,AF'
LD A,(125)
LD C,A
LD HL,LM_35CC
ADD HL,BC
LD A,(HL)
LD E,A
OR A
JP P,zmalw1
EX AF,AF'
JP LM_3162
zmalw1:
LD D,4
LD HL,156
PUSH BC
{_LDI37}POP BC
LD DE,255
EX AF,AF'
JP LM_316C''')
O('M',0x34F9,0x35CC,f'''EX AF,AF'
LD A,C
ADD A,A
LD E,A
LD HL,LM_37DE
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (56),HL
LD HL,LM_35CC
ADD HL,BC
LD A,(HL)
LD E,A
OR A
JP P,zmalc1
EX AF,AF'
SCF
CCF
JP LM_3121
zmalc1:
LD H,4
LD L,E
LD DE,156
PUSH BC
{_LDI37}POP BC
LD DE,255
EX AF,AF'
SCF
CCF
JP LM_312B''')

# ---- Multiplies by quarter squares: a*b = QS[a+b] - QS[a-b]. QSL at &7000 (512 bytes), QSH at +&200.
# zm1b: A = q (1-127), L = raw multiplicand. Sets P, returns hi|T in A with carry clear. B, D scratch.
# X is dead at MULT1's exits, so unlike the 6502 it is not zeroed. MAD skips the T1 = q-1 store because
# it overwrites T1 straight after.
O('M',0x7DDC,0x7E1B,'''LD L,A
LD A,(121)
LD H,A
XOR L
AND 128
LD (124),A
LD A,H
AND 127
JR Z,zmu10
LD H,A
DEC A
LD (6),A
LD A,H
zm1b:
LD H,A
LD A,L
AND 127
LD L,A
ADD A,H
LD B,A
LD A,L
SUB H
JR NC,zm1c
NEG
zm1c:
LD D,A
LD L,B
LD H,HIGH(LM_7000)
LD A,(HL)
LD L,D
SUB (HL)
LD (12),A
INC H
INC H
LD L,B
LD A,(HL)
LD L,D
SBC A,(HL)
LD HL,124
OR (HL)
LD B,0
LD D,B
RET
zmu10:
LD A,L
RRCA
LD A,0
LD (12),A
RET''')

# ---- MAD, madq, MU8, ADD. madq's only caller has just done STX Q, so it is the same entry as MAD.
# Exits return 6502 carry: ORA/EOR clear the Z80 carry, so it is re-set on the paths that need it.
O('M',0x7E41,0x7EA4,'''LM_7E43:
LD L,A
LD A,(121)
LD H,A
AND 127
JR Z,zmad2
LD C,A
LD A,H
XOR L
AND 128
LD (124),A
LD A,C
CALL zm1b
LD (6),A
LD HL,123
XOR (HL)
JP M,LM_7E52
zadd1:
LD A,(122)
LD HL,12
ADD A,(HL)
LD C,A
LD A,(123)
LD L,6
ADC A,(HL)
LD L,124
JR C,zadd1c
OR (HL)
RET
zadd1c:
OR (HL)
SCF
RET
LM_7E52:
LD A,(122)
LD HL,12
SUB (HL)
LD C,A
JR Z,zmu8z
LD A,(123)
LD L,6
SBC A,(HL)
JP P,zmu8b
zmu8a:
LD L,124
XOR (HL)
RET
zmu8z:
LD A,(123)
LD L,6
SBC A,(HL)
CP 129
JR NC,zmu8a
zmu8b:
LD A,(6)
XOR 128
LD D,A
LD A,(12)
LD HL,122
SUB (HL)
LD C,A
LD A,D
LD D,0
LD L,123
SBC A,(HL)
LD L,124
JR C,zmu8c
XOR (HL)
SCF
RET
zmu8c:
XOR (HL)
RET
LM_7E7B:
LD (6),A
AND 128
LD (124),A
LD HL,123
XOR (HL)
JP M,LM_7E52
JR zadd1
zmad2:
XOR A
LD (12),A
LD (6),A
LD (124),A
LD A,(122)
LD C,A
LD A,(123)
OR A
RET P
AND 127
JP Z,LM_7E52
LD A,(123)
OR A
RET''')

# ---- MU5 + MULT3: 24-bit K = (P+1:P) * q, sign from R^Q. Only X and Y are live at the exit, and X must
# end as low(P+T), the last TAX. zm3h: HL = A * B through the tables, s>=256 using the upper pages.
O('M',0x7B86,0x7C5C,'''XOR A
LD L,A
LD H,A
LD (86),HL
LD (88),HL
RET
LM_7B96:
LD (122),A
LD A,(121)
AND 127
JR Z,LM_7B86
LD (124),A
LD B,A
LD A,(122)
AND 127
LD HL,0
CALL NZ,zm3h
LD (88),HL
LD A,(13)
CALL zm3h
LD A,L
LD (87),A
LD A,H
LD HL,(88)
ADD A,L
LD L,A
JR NC,zm3e
INC H
zm3e:
LD (88),HL
LD A,(12)
CALL zm3h
LD A,L
LD (86),A
LD A,H
LD HL,87
ADD A,(HL)
LD (HL),A
JR NC,zm3b
LD HL,(88)
INC HL
LD (88),HL
zm3b:
LD A,(12)
ADD A,B
LD C,A
LD B,0
LD D,B
LD A,(122)
LD HL,121
XOR (HL)
AND 128
LD L,89
OR (HL)
LD (HL),A
RET
zm3h:
LD D,A
ADD A,B
LD L,A
LD H,HIGH(LM_7000)
JR NC,zm3a
INC H
zm3a:
LD A,D
SUB B
JR NC,zm3c
NEG
zm3c:
LD D,A
LD C,(HL)
INC H
INC H
LD A,(HL)
LD L,D
LD H,HIGH(LM_7000)
LD D,A
LD A,C
SUB (HL)
LD C,A
INC H
INC H
LD A,D
SBC A,(HL)
LD H,A
LD L,C
RET''')

# ---- FMLTU: A = alogh[log(A)+log(Q)]. Exits keep X = P. Entry carry survives both zero exits, so the
# zero tests use INC/DEC. The FMLA operand slot is gone: the second log lookup is direct.
O('M',0x7D3B,0x7D62,'''LD L,A
LD A,C
LD (12),A
LD A,L
INC L
DEC L
RET Z
LD A,(121)
LD D,A
INC A
DEC A
RET Z
LD H,HIGH(LB4_9200)
LD A,(HL)
LD B,L
LD L,D
ADD A,(HL)
LD H,HIGH(LB4_9100)
LD A,(HL)
LD L,B
ADC A,(HL)
LD B,0
LD D,B
JR NC,zfm0
LD L,A
LD H,HIGH(LB4_9300)
LD A,(HL)
RET
zfm0:
XOR A
RET''')

# ---- LL28: R = 256*A/Q by logs. Only X and Y are live at the exits; X follows the 6502 on each path.
O('B4',0xA862,0xA88C,'''LD HL,121
CP (HL)
JR NC,zll2
LD (151),A
LD C,A
OR A
JR Z,zllf
LD D,(HL)
LD L,A
LD H,HIGH(LB4_9200)
LD A,(HL)
LD L,D
SUB (HL)
LD H,HIGH(LB4_9100)
LD L,C
LD A,(HL)
LD L,D
SBC A,(HL)
LD C,D
LD D,0
JR NC,zll2
LD C,A
LD L,A
LD H,HIGH(LB4_9300)
LD A,(HL)
zllf:
LD (122),A
RET
zll2:
LD A,255
LD (122),A
RET''')

# ---- LL38: signed S.R + A sign. Carry is the ADC's on the add path, clear on both subtract paths.
O('B4',0xA88C,0xA8AC,'''LD HL,123
XOR (HL)
JP M,zll39
LD A,(121)
LD L,122
ADD A,(HL)
RET
zll39:
LD A,(122)
LD L,121
SUB (HL)
RET NC
NEG
LD B,A
LD L,123
LD A,(HL)
XOR 128
LD (HL),A
LD A,B
LD B,0
RET''')

# ---- MVT3: K(1-3) += INWK,X (sign-magnitude). AND/ORA keep the 6502 carry, so bit 7 is set with
# RES/SET, which leave flags alone. Z80 carry is a borrow on the subtract path, hence SCF/CCF on exit.
O('M',0x3C48,0x3CA4,'''LD A,C
ADD A,156
LD L,A
LD H,0
LD A,(89)
LD (123),A
LD D,A
AND 128
LD (124),A
LD B,A
INC L
INC L
XOR (HL)
JP M,zmv13
DEC L
DEC L
LD A,(87)
ADD A,(HL)
LD (87),A
INC L
LD A,(88)
ADC A,(HL)
LD (88),A
INC L
LD A,D
ADC A,(HL)
RES 7,A
INC B
DEC B
JR Z,zmv1
SET 7,A
zmv1:
LD (89),A
LD B,0
LD D,B
RET
zmv13:
DEC L
DEC L
LD A,D
AND 127
LD (123),A
LD A,(87)
LD D,A
LD A,(HL)
SUB D
LD (87),A
INC L
LD A,(88)
LD D,A
LD A,(HL)
SBC A,D
LD (88),A
INC L
LD A,(123)
LD D,A
LD A,(HL)
RES 7,A
SBC A,D
SET 7,A
INC B
DEC B
JR Z,zmv2
RES 7,A
zmv2:
LD (89),A
JR C,zmv3
SCF
LD B,0
LD D,B
RET
zmv3:
LD HL,87
XOR A
SUB (HL)
LD (HL),A
INC L
LD A,0
SBC A,(HL)
LD (HL),A
INC L
LD A,0
SBC A,(HL)
RES 7,A
INC B
DEC B
JR Z,zmv4
SET 7,A
zmv4:
LD (HL),A
CCF
LD B,0
LD D,B
RET''')

# ---- Stardust, front/rear view: STL1 to the PIX1 call, native. IX = SX+Y; the six star tables are 21
# apart (SX 0, SXL 21, SY 42, SYL 63, SZ 84, SZL 105). MLUQ, MLSA and MLSB's table lookups are all
# x*q, so zm3h replaces the mlq and mla/mlb operand templates: stl_pat just stores two immediates.
# The carry into SBC DELT4 is whatever the preceding LSR/ROR left, a 6502 quirk that must be kept:
# ORA #1 is SET 0,A (no flags), then CCF turns it into a Z80 borrow. PIX1 stays a compiled far JSR.
O('M',0x38D2,0x3906,'''LM_38E3:
AND 31
INC C
DEC C
JR NZ,zpatA
LD (zbeta1+1),A
RET
zpatA:
LD (zalpha1+1),A
RET''')
O('M',0x3919,0x39F4,'''LD IX,0x0BA0
ADD IX,DE
LD A,(IX+84)
LD (121),A
LD B,A
LD A,(117)
CP B
JP NC,zstldv
OR A
JR Z,zstlr
LD L,A
LD H,HIGH(LB4_9100)
LD A,(HL)
LD (151),A
LD D,A
LD H,HIGH(LB4_9200)
LD A,(HL)
LD L,B
CP (HL)
LD H,HIGH(LB4_9100)
LD A,D
SBC A,(HL)
JR NC,zstlff
LD L,A
LD H,HIGH(LB4_9300)
LD A,(HL)
zstlr:
LD (122),A
SRL A
SRL A
zstldr:
SET 0,A
LD (121),A
LD B,A
CCF
LD A,(IX+105)
LD HL,118
SBC A,(HL)
LD (IX+105),A
LD A,(IX+84)
LD (130),A
INC L
SBC A,(HL)
LD (IX+84),A
LD A,(IX+42)
LD (75),A
AND 127
CALL zm3h
LD A,L
LD (12),A
ADD A,(IX+63)
LD (122),A
LD A,H
LD HL,75
ADC A,(HL)
LD (123),A
LD A,(IX+0)
LD (74),A
AND 127
CALL zm3h
LD A,L
LD (12),A
ADD A,(IX+21)
LD (60),A
LD A,H
LD HL,74
ADC A,(HL)
LD (61),A
LD L,73
XOR (HL)
CALL zMLSA
LD (63),A
LD L,A
LD A,C
LD (62),A
LD A,L
LD HL,72
XOR (HL)
LD HL,(60)
LD (122),HL
CALL zMLSA
LD (123),A
LD A,C
LD (122),A
LD A,(63)
LD HL,116
XOR (HL)
LD (124),A
AND 127
JR Z,zmlbz
LD C,A
zbeta1:
LD B,0
CP B
JR C,zmlbr
CALL zm3h
LD A,L
LD (12),A
LD A,H
LD HL,124
BIT 7,(HL)
JR Z,zmlb6
OR 128
zmlb6:
LD (121),A
ADD A,A
LD L,A
LD H,HIGH(LM_7000)
LD A,(HL)
ADD A,A
JR C,zstlb
LD B,A
LD A,(123)
LD C,A
OR A
LD A,B
JP P,zstlp
DEC C
JP P,zstlb
CPL
SCF
zstlp:
LD HL,122
ADC A,(HL)
LD (IX+21),A
LD A,C
ADC A,0
LD (IX+0),A
zstld:
LD HL,(62)
LD (122),HL
XOR A
LD B,A
LD D,A
LD (12),A
LD A,(66)
XOR 128
JP LM_39F4
zstlb:
LD (12),A
LD A,0
RLA
CALL LM_7E7B
LD (IX+0),A
LD A,C
LD (IX+21),A
JR zstld
zmlbz:
LD (12),A
LD (13),A
JR zmlb6
zmlbr:
LD B,0
LD D,B
LD A,(124)
LD HL,67
LD C,(HL)
CALL LM_7C68
JR zmlb6
zstlff:
LD A,255
JR zstlr
zstldv:
LD B,0
CALL LM_7ECC
LD HL,12
SRL (HL)
RRA
SRL (HL)
RRA
JP zstldr''')
O('M',0x3A22,0x3A42)
O('M',0x3A62,0x3AE4,'''zMLSA:
LD (124),A
AND 127
JR Z,zmlaz
LD C,A
zalpha1:
LD B,0
CP B
JR C,zmlar
CALL zm3h
LD A,L
LD (12),A
LD A,H
LD HL,124
BIT 7,(HL)
JR Z,zmla6
OR 128
LM_3AC0:
zmla6:
LD (6),A
AND 128
LD (124),A
LD HL,123
XOR (HL)
LD B,0
LD D,B
JP M,LM_7E52
JP zadd1
zmlaz:
LD (12),A
LD (13),A
JR zmla6
zmlar:
LD B,0
LD D,B
LD A,(124)
LD HL,71
LD C,(HL)
CALL LM_7C68
JR zmla6''')

# ---- Stardust tail after PIX1. KILL1 goes straight to DORND, which reads carry, so each exit hands it
# the 6502 value: set after the two BCS, clear after the BCC. X is dead at STC1 and KILL1.
O('M',0x39F7,0x3A18,'''LD HL,0x0BA0
ADD HL,DE
LD A,(HL)
LD (74),A
AND 127
CP 120
JR NC,zstk1
LD A,(63)
LD BC,42
ADD HL,BC
LD (HL),A
LD (75),A
AND 127
CP 120
JR NC,zstk1
ADD HL,BC
LD A,(HL)
CP 16
JR C,zstk0
LD (130),A
JP LM_3A18
zstk1:
SCF
JP LM_3A42
zstk0:
OR A
JP LM_3A42''')

# ---- PIX1 / PIXEL2 in place. The JSR MU8K and JMP H_STAR stay compiled so the linker routes them, and
# the pxr RET/NOP slot at &893A stays between the two overrides. Only Y is live at pxr. In PX22 the
# negative path's ADD A,1 carries out when the value is 0, and the ADC after it must see that.
O('B4',0x891C,0x8926,'''LD (6),A
AND 128
LD (124),A
LD HL,123
XOR (HL)
JP P,LB4_892B''')
O('B4',0x892B,0x893A,'''LD A,(122)
LD C,A
LD A,(123)
LD HL,6
ADD A,(HL)
LD L,124
OR (HL)
LB4_8934:
LD (63),A
LD A,C
LD HL,0x0BDF
ADD HL,DE
LD (HL),A''')
O('B4',0x893B,0x895F,'''LD A,(74)
OR A
JP P,zpx21
XOR 127
INC A
zpx21:
XOR 128
LD C,A
LD A,(75)
OR A
JP P,zpx23
AND 127
CP 96
JR NC,zpxoff
CPL
ADD A,1
LD (124),A
CPL
ADC A,97
JP LB4_895F
zpxoff:
SCF
JP LB4_89C0
zpx23:
CP 96
JR NC,zpxoff
LD (124),A
CPL
ADD A,97''')
