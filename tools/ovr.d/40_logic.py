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

# ---- Stardust, front view: STARS1 + STL1 + PIX1 + PIXEL2 + H_STAR as one native loop (record mode).
# IX = SX+y (tables 21 apart: SX 0, SXL 21, SY 42, SYL 63, SZ 84, SZL 105), IY = R_SS+y (R_SX at +21).
# Coordinates are 16-bit sign-magnitude words in HL; the 6502's ADD/MU8 is lzadd: same signs add raw
# (sign re-set), opposite signs subtract magnitudes and take the sign of the larger, the term's sign on a
# tie (MU8's -0). Products are exact quarter squares QS(m+k)-QS(|m-k|) (m <= 127, k <= 128), which also
# covers the 6502's |A| < k fallbacks (mlqr, mlar, mlbr); q > 128 (DELTA >= z_hi) uses zm3h. Frame
# constants are patched into immediates by STARS1. Per star only XX, (S R), Q and the tables are stored;
# the other zero-page leftovers (X1 Y1 ZZ T T1 YY P widget) are rebuilt from star 1 at the exit. With
# GFORCE set (pxr NOP, hstp BRA) lz_c1 is patched into JP lz_fb, so each star leaves to the compiled
# PIX1 / kill / PIXEL2 path at &39F4, which loops to LM_3919 (storing the old X1 Y1 ZZ and widget first).
_QS='HIGH(LM_7000)'
_OUT=[]
def _mul(t,k):
    # DE = A*k, A = m in 0..127; k = 'B' or immediate (labels t+'s', t+'a'). Clobbers A C H L.
    s='SUB B' if k=='B' else f'{t}s:\nSUB 0'
    a='ADD A,B' if k=='B' else f'{t}a:\nADD A,0'
    return f'''LD C,A
{s}
JR NC,{t}p
NEG
{t}p:
LD H,{_QS}
LD L,A
LD A,C
{a}
LD C,L
LD D,A
LD L,A
LD A,(HL)
LD L,C
SUB (HL)
LD E,A
INC H
INC H
LD C,(HL)
LD L,D
LD A,(HL)
SBC A,C
LD D,A'''
def _mulhi(t):
    # A = high byte of A*k (immediate k at t+'s', t+'a'). Clobbers B C H L, keeps DE.
    return f'''LD C,A
{t}s:
SUB 0
JR NC,{t}p
NEG
{t}p:
LD H,{_QS}
LD L,A
LD A,C
{t}a:
ADD A,0
LD C,L
LD B,A
LD L,A
LD A,(HL)
LD L,C
CP (HL)
INC H
INC H
LD C,(HL)
LD L,B
LD A,(HL)
SBC A,C'''
def _smadd(t):
    # HL = HL (+) term: DE = magnitude, A bit 7 = sign. DE is lost on the rare |term| >= |HL| path.
    # Same signs: magnitude add, sign kept (a positive overflow into bit 15 stays, as the 6502's).
    _OUT.append(f'''{t}o:
LD A,H
RES 7,H
SBC HL,DE
JR C,{t}f
JR Z,{t}f
AND 128
OR H
LD H,A
JP {t}d
{t}f:
AND 128
XOR 128
LD E,A
XOR A
SUB L
LD L,A
SBC A,A
SUB H
OR E
LD H,A
JP {t}d''')
    return f'''{t}:
XOR H
JP M,{t}o
LD A,H
AND 128
ADD HL,DE
OR H
LD H,A
{t}d:'''
refs['M'].add(0x228F)
_OUT.append('''lz_n7:
RES 7,H
OR A
SBC HL,DE
JR C,lz_f7
JR Z,lz_f7
SET 7,H
JP lz_7d
lz_f7:
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
JP lz_7d
lz_o8:
LD A,L
OR A
JR Z,lz_o8z
LD A,H
lz_b4:
SUB 0
JP P,lz_o8b
lz_o8a:
lz_b5:
XOR 0
LD H,A
JP lz_8d
lz_o8b:
XOR A
SUB L
LD L,A
lz_b6:
LD A,0
SBC A,H
lz_b7:
XOR 0
LD H,A
JP lz_8d
lz_o8z:
LD A,H
lz_b8:
SUB 0
CP 0x81
JR NC,lz_o8a
lz_b9:
LD A,0
SUB H
lz_b10:
XOR 0
LD H,A
JP lz_8d''')
_body=f'''lz_body:
LD C,(IX+84)
lz_dl:
LD A,0
CP C
JP NC,lz_dvs
lz_lg:
LD L,C
LD H,HIGH(LB4_9200)
lz_ll:
LD A,0
CP (HL)
DEC H
ASSERT HIGH(LB4_9100)+1==HIGH(LB4_9200)
lz_lh:
LD A,0
SBC A,(HL)
JR NC,lz_ff
LD L,A
LD H,HIGH(LB4_9300)
LD A,(HL)
lz_r:
SRL A
SRL A
lz_r2:
SET 0,A
LD B,A
CCF
LD A,(IX+105)
lz_d4l:
SBC A,0
LD (IX+105),A
LD A,C
lz_d4h:
SBC A,0
LD (IX+84),A
lz_st2:
LD A,(IX+42)
AND 127
{_mul('lzm1','B')}
LD H,(IX+42)
LD L,(IX+63)
ADD HL,DE
PUSH HL
LD A,(IX+0)
AND 127
{_mul('lzm2','B')}
LD H,(IX+0)
LD L,(IX+21)
ADD HL,DE
LD (60),HL
lz_st4:
LD A,H
lz_s1:
XOR 0
EX AF,AF'
LD A,H
AND 127
JP Z,lz_z4
{_mul('lzm3','i')}
POP HL
EX AF,AF'
{_smadd('lzd1')}
LD (122),HL
LD A,H
lz_s2:
XOR 0
EX AF,AF'
LD A,H
AND 127
LD B,A
JP Z,lz_z5
{_mul('lzm4','i')}
LD HL,(60)
EX AF,AF'
{_smadd('lzd2')}
EX DE,HL
LD A,B
OR A
JP Z,lz_q0
{_mulhi('lzm5')}
ADD A,A
LD L,A
LD H,{_QS}
LD L,(HL)
LD H,0
ADD HL,HL
lz_q1:
EX DE,HL
BIT 7,H
JP NZ,lz_n7
ADD HL,DE
lz_7d:
LD (IX+0),H
LD (IX+21),L
LD B,H
lz_c1:
LD HL,(122)
LD A,H
lz_b1:
XOR 0
JP M,lz_o8
LD A,H
lz_b2:
ADD A,0
lz_b3:
OR 0
LD H,A
lz_8d:
LD (IX+63),L
LD C,H
LD A,B
AND 127
CP 120
JP NC,lz_ks
LD A,C
LD (IX+42),A
AND 127
CP 120
JP NC,lz_ks
LD A,(IX+84)
CP 16
JP C,lz_kc
LD D,A
lz_plot:
LD A,B
OR A
JP P,lz_p1
NEG
JR lz_p2
lz_p1:
XOR 128
lz_p2:
LD E,A
LD A,C
AND 127
CP 96
JP NC,lz_off
BIT 7,C
JR NZ,lz_p3
CPL
ADD A,0x61
JR lz_p4
lz_p3:
CP 1
ADC A,0x60
lz_p4:
LD (IY+21),E
LD C,A
LD A,IYL
SUB 0xD0
LD L,A
LD H,0x11
LD (HL),C
LD A,D
CP 80
LD A,2
ADC A,0
LD (IY+0),A
lz_next:
DEC IY
DEC IX
LD A,IXL
CP 0xA0
JP NZ,lz_body'''
_exit='''CALL lz_qq
LD A,(lz_b2+1)
LD (6),A
LD A,(122)
LD (62),A
XOR A
LD (12),A
LD A,(117)
OR A
JR Z,lz_x4
lz_dvf:
LD A,0
CP 0xA1
JR Z,lz_x4
LD A,(lz_lh+1)
LD (151),A
lz_x4:
LD A,(0x0BA1)
LD (74),A
LD B,A
LD A,(0x0BF5)
LD (130),A
LD D,A
lz_kf:
LD A,0
CP 0xA1
LD A,(0x0BCB)
JR Z,lz_x9
LD (63),A
lz_x9:
LD (75),A
OR A
JP P,lz_x1
AND 127
CP 96
JR NC,lz_x2
NEG
JR lz_x3
lz_x1:
CP 96
JR NC,lz_x2
lz_x3:
LD (124),A
LD C,D
LD A,D
CP 80
JR C,lz_x5
XOR A
LD A,2
SCF
LD B,0
LD DE,0
RET
lz_x5:
XOR A
LD A,3
LD B,0
LD DE,0
RET
lz_x2:
LD A,(lz_b3+1)
LD (124),A
LD A,B
OR A
JP P,lz_x7
NEG
JR lz_x8
lz_x7:
XOR 128
lz_x8:
LD C,A
XOR A
SCF
LD B,0
LD DE,0
RET'''
_rare='''lz_off:
LD (IY+0),0
JP lz_next
lz_ks:
LD A,C
LD (63),A
LD A,IXL
LD (lz_kf+1),A
SUB 0xA0
LD E,A
LD B,0
LD D,B
SCF
JR lz_k
lz_kc:
LD A,C
LD (63),A
LD A,IXL
LD (lz_kf+1),A
SUB 0xA0
LD E,A
LD B,0
LD D,B
OR A
lz_k:
CALL @FLB4_A08E@
SET 2,A
LD (IX+42),A
CALL @FLB4_A08E@
SET 3,A
LD (IX+0),A
CALL @FLB4_A08E@
SET 7,A
SET 4,A
LD (IX+84),A
LD D,A
LD B,(IX+0)
LD C,(IX+42)
JP lz_plot
lz_z4:
LD DE,0
POP HL
XOR A
JP lzd1
lz_z5:
LD DE,0
LD HL,(60)
XOR A
JP lzd2
lz_q0:
LD L,A
LD H,A
JP lz_q1
lz_qq:
LD A,(lzm5s+1)
LD B,A
LD A,(123)
AND 127
JR Z,lz_qz
CALL zm3h
LD A,(123)
lz_s3:
XOR 0
AND 128
OR H
lz_qz:
LD (121),A
RET
lz_fb:
CALL lz_qq
LD A,(122)
LD (62),A
XOR A
LD (12),A
LD A,IXL
SUB 0xA0
LD E,A
LD D,0
LD B,D
LD A,(66)
XOR 128
JP LM_39F4
lz_dvs:
LD A,C
LD (121),A
LD A,IXL
INC A
LD L,A
LD A,(lz_dvf+1)
CP L
JR Z,lz_v1
LD A,(117)
OR A
JR Z,lz_v1
LD A,(lz_lh+1)
LD (151),A
lz_v1:
LD A,IXL
LD (lz_dvf+1),A
PUSH BC
SUB 0xA0
LD E,A
LD D,0
LD B,D
LD A,(117)
CALL LM_7ECC
LD HL,12
SRL (HL)
RRA
SRL (HL)
RRA
POP BC
SET 0,A
LD B,A
CCF
LD A,(IX+105)
LD HL,118
SBC A,(HL)
LD (IX+105),A
LD A,C
INC L
SBC A,(HL)
LD (IX+84),A
LD A,B
CP 129
JP C,lz_st2
LD A,(IX+42)
AND 127
CALL zm3h
EX DE,HL
LD H,(IX+42)
LD L,(IX+63)
ADD HL,DE
PUSH HL
LD A,(IX+0)
AND 127
CALL zm3h
EX DE,HL
LD H,(IX+0)
LD L,(IX+21)
ADD HL,DE
LD (60),HL
JP lz_st4
'''+'\n'.join(_OUT)
O('M',0x38D2,0x39F4,f'''LM_3906:
CALL LM_2FA3
LD A,(117)
LD (lz_dl+1),A
OR A
JR Z,lz_z0
LD L,A
LD H,HIGH(LB4_9100)
LD A,(HL)
LD (lz_lh+1),A
LD H,HIGH(LB4_9200)
LD A,(HL)
LD (lz_ll+1),A
LD HL,0x2669
JR lz_z1
lz_z0:
LD HL,0x18+256*((lz_r0-lz_lg-2)&255)
lz_z1:
LD (lz_lg),HL
LD A,(118)
LD (lz_d4l+1),A
LD A,(119)
LD (lz_d4h+1),A
LD A,(71)
AND 31
LD (lzm3s+1),A
LD (lzm3a+1),A
LD (lzm4s+1),A
LD (lzm4a+1),A
LD A,(67)
AND 31
LD (lzm5s+1),A
LD (lzm5a+1),A
LD A,(73)
LD (lz_s1+1),A
LD A,(72)
LD (lz_s2+1),A
LD A,(116)
LD (lz_s3+1),A
LD A,(66)
LD (lz_b6+1),A
LD (lz_b9+1),A
XOR 128
LD (lz_b1+1),A
LD (lz_b2+1),A
LD (lz_b4+1),A
LD (lz_b8+1),A
AND 128
LD (lz_b3+1),A
LD (lz_b5+1),A
LD (lz_b7+1),A
LD (lz_b10+1),A
XOR A
LD (lz_kf+1),A
LD A,(227)
LD E,A
ADD A,0xA1
LD (lz_dvf+1),A
LD D,0
LD A,(129)
LD HL,LM_228F
OR (HL)
LD HL,0x7A2A
LD A,0
JR Z,lz_m0
LD HL,0xC3+((lz_fb&255)<<8)
LD A,lz_fb>>8
lz_m0:
LD (lz_c1),HL
LD (lz_c1+2),A
JP NZ,LM_3919
LD IX,0x0BA0
ADD IX,DE
LD IY,0x0FD0
ADD IY,DE
JP lz_body
lz_ff:
LD A,255
JR lz_r
lz_r0:
XOR A
JR lz_r
LM_3919:
LD IX,0x0BA0
ADD IX,DE
LD A,(IX+0)
LD (74),A
LD A,(IX+42)
LD (75),A
LD A,(IX+84)
LD (130),A
LD C,A
LD A,(117)
OR A
JR Z,lz_body
CP C
JR NC,lz_body
LD A,(lz_lh+1)
LD (151),A
{_body}
{_exit}
{_rare}''')
def _mulw(t):
    # DE = A*B for any A (sums up to 510 use the upper table half). Clobbers A C H L.
    return f'''LD C,A
SUB B
JR NC,{t}p
NEG
{t}p:
LD E,A
LD A,C
ADD A,B
LD L,A
LD A,{_QS}
ADC A,0
LD H,A
LD C,(HL)
INC H
INC H
LD D,(HL)
LD L,E
LD H,{_QS}
LD A,C
SUB (HL)
LD C,A
INC H
INC H
LD A,D
SBC A,(HL)
LD D,A
LD E,C'''

# ---- MU5 + MULT3: K(3 2 1 0) = (|A| P+1 P) * |Q| with sign (A EOR Q) in K+3; R = A, T = |Q|. Three
# inline quarter-square products with T in B. Exit as the 6502: X = low(P+T), Y kept, A = K+3, carry =
# the carry out of K+1 (the BBC's last add). zm3h (HL = A*B, any A+B) stays for the stardust's rare path.
O('M',0x7B86,0x7C5C,f'''XOR A
LD L,A
LD H,A
LD (86),HL
LD (88),HL
RET
LM_7B96:
LD (122),A
LD L,A
LD A,(121)
AND 127
JR Z,LM_7B86
LD (124),A
LD B,A
LD A,E
LD (zm3y+1),A
LD A,(12)
ADD A,B
LD (zm3x+1),A
LD A,L
AND 127
{_mul('lzt1','B')}
PUSH DE
LD A,(13)
{_mulw('lzt2')}
PUSH DE
LD A,(12)
{_mulw('lzt3')}
LD A,E
LD (86),A
POP HL
LD C,D
LD A,D
ADD A,L
LD (87),A
LD A,H
POP DE
ADC A,E
LD (88),A
LD A,D
ADC A,0
LD D,A
LD A,(122)
LD HL,121
XOR (HL)
AND 128
OR D
LD (89),A
LD A,(87)
CP C
LD A,(89)
zm3x:
LD C,0
zm3y:
LD E,0
LD B,0
LD D,B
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


# ---- MVS5: rotate vectors INWK+X (a) and INWK+Y (b) by 1/16 rad: a' = a - |a|/512 (+) (b EOR RAT2)/16,
# b' = b - |b|/512 (+) -(a EOR RAT2)/16, with ADD's exact sign-magnitude rules (lzvs). IY -> a, IX -> b.
# Leftovers as the 6502: Q = X, (T1 P) = the second term, K(1 0) = a', (S R) = b - |b|/512, and T = the
# term's sign whenever the 6502 fell back to ADD (opposite signs with a result below 256).
def _mvsadd(t):
    # HL (+) DE, A bit 7 = term sign; T is written on ADD's fallback cases
    return f'''XOR H
JP M,{t}o
LD A,H
AND 128
ADD HL,DE
OR H
LD H,A
JR {t}d
{t}o:
LD A,H
RES 7,H
SBC HL,DE
JR C,{t}n
JR Z,{t}n
INC H
DEC H
JR Z,{t}s
AND 128
OR H
LD H,A
JR {t}d
{t}s:
AND 128
LD H,A
XOR 128
LD (124),A
JR {t}d
{t}n:
AND 128
XOR 128
LD (124),A
LD E,A
XOR A
SUB L
LD L,A
SBC A,A
SUB H
OR E
LD H,A
{t}d:'''
def _mvsbase():
    return '''LD A,H
AND 127
RRA
LD B,A
LD A,L
SUB B
LD L,A
JR NC,$+3
DEC H'''
O('M',0x3CA4,0x3DB3,f'''LM_3CD0:
LD IX,0
LD IY,0
LD A,C
LD (121),A
ADD A,156
LD IYL,A
LD A,E
ADD A,156
LD IXL,A
LD H,(IY+1)
LD L,(IY+0)
LD B,H
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,H
LD (12),A
LD A,B
RRCA
RRCA
RRCA
RRCA
AND 7
LD C,A
LD A,(146)
XOR B
CPL
AND 128
OR C
LD (6),A
LD H,(IX+1)
LD L,(IX+0)
LD B,H
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD E,H
LD A,B
RRCA
RRCA
RRCA
RRCA
AND 7
LD D,A
LD A,(146)
XOR B
AND 128
LD C,A
LD H,(IY+1)
LD L,(IY+0)
{_mvsbase()}
LD A,C
{_mvsadd('lzv1')}
LD (IY+0),L
LD (IY+1),H
LD (86),HL
LD H,(IX+1)
LD L,(IX+0)
{_mvsbase()}
LD (122),HL
LD A,(12)
LD E,A
LD A,(6)
LD C,A
AND 127
LD D,A
LD A,C
{_mvsadd('lzv2')}
LD (IX+0),L
LD (IX+1),H
LD A,(121)
LD C,A
LD A,IXL
SUB 156
LD E,A
LD B,0
LD D,B
RET''')

O('M',0x3A22,0x3A42)
O('M',0x3A62,0x3AE4,'LM_3AC0:')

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

# ---- ZES1 / ZES2: zero-fill (X SC)+Y .. (X SC)+&FF. A whole screen page (SC = Y = 0, the TTX66 clear) is
# 8 CPC lines of 32 bytes from the zxc page tables; anything else goes byte by byte through zxl. Exit as
# the 6502: A = 0, Y = 0, Z set, carry kept.
O('M',0x2BF2,0x2BFF,'''LD E,0
LD A,E
LD (10),A
LM_2BF6:
PUSH AF
LD A,C
LD (11),A
LD A,(10)
OR E
JR NZ,zes_g
LD H,HIGH(zxc)+1
LD L,C
LD A,(HL)
OR A
JR Z,zes_g
LD D,A
DEC H
LD E,(HL)
PUSH BC
LD B,8
XOR A
zes_1:
LD H,D
LD L,E
LD C,8
zes_2:
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
LD (HL),A
INC L
DEC C
JR NZ,zes_2
LD H,A
LD A,D
ADD A,8
LD D,A
LD A,H
DJNZ zes_1
POP BC
LD D,B
LD E,B
POP AF
LD A,1
DEC A
RET
zes_g:
LD HL,(10)
LD D,0
ADD HL,DE
CALL zxl
LD (HL),D
INC E
JR NZ,zes_g
POP AF
LD A,1
DEC A
RET''')

# ---- RRL1: draw the 8 glyph rows of a character at (SC), straight into the CPC screen (one zxl for the
# cell). Each nibble is doubled into both pixel planes, AND COL, EOR onto the screen. Leaves W = the low
# nibble of glyph row 0 and Y = &FF, as the 6502 loop does.
O('M',0x2BBA,0x2BE1,'''LD HL,(10)
CALL zxl
LD DE,(12)
LD A,(17)
LD C,A
LD B,8
zrr1:
LD A,(DE)
AND 0xF0
LD IXH,A
RRCA
RRCA
RRCA
RRCA
OR IXH
AND C
XOR (HL)
LD (HL),A
INC L
LD A,(DE)
AND 0x0F
LD IXH,A
RLCA
RLCA
RLCA
RLCA
OR IXH
AND C
XOR (HL)
LD (HL),A
DEC L
INC E
LD A,H
ADD A,8
LD H,A
DJNZ zrr1
LD A,(12)
LD E,A
LD A,(DE)
AND 15
LD (128),A
LD E,255
LD D,0
LD A,(17)
LD C,A''')

# ---- DVID4 (+DVID4z, DVdiv): (P R) = 256*A/Q. A >= Q: 8 restoring-division steps on (A P) = 2A, the
# 6502's 8-bit compares and dropped ROL A carries included, P = quotient; then R from the remainder by
# logs (DVID4z, which also sets widget). Carry and X on exit follow the 6502 paths.
def _dvstep(last=False):
    return 'CP B\nJR C,$+3\nSUB B\nCCF\nRL L'+('' if last else '\nRLA')
O('M',0x7ECC,0x7F4C,f'''LD L,A
XOR A
LD (12),A
LD A,(121)
LD B,A
LD A,L
CP B
JR NC,LM_7EF5
CCF
LM_7ED2:
LD C,A
INC A
DEC A
JR Z,LM_7EED
LD A,(121)
LD B,A
LD L,C
LD H,HIGH(LB4_9100)
LD D,(HL)
LD A,D
LD (151),A
INC H
LD A,(HL)
LD L,B
CP (HL)
DEC H
LD A,D
SBC A,(HL)
LD C,B
LD B,0
LD D,B
JR NC,LM_7EF0
LD L,A
LD H,HIGH(LB4_9300)
LD A,(HL)
LD (122),A
OR A
RET
LM_7EED:
LD (122),A
LD B,0
RET
LM_7EF0:
LD A,255
LD (122),A
OR A
SCF
RET
LM_7EF5:
ADD A,A
LD L,A
LD A,0
RLA
{_dvstep()}
{_dvstep()}
{_dvstep()}
{_dvstep()}
{_dvstep()}
{_dvstep()}
{_dvstep()}
{_dvstep(True)}
LD H,A
LD A,L
LD (12),A
LD A,H
LD B,0
JP LM_7ED2''')

# ---- MLTU2: (A P+1 P) = (A ~P) * Q (entry -2 sets Q = X first). Leaves X = Q-P-1 and Y = |255-P-Q|,
# the 6502's last TAX/TAY, and the carry of the final ADC #0.
O('M',0x7D62,0x7DD8,f'''LD L,A
LD A,C
LD (121),A
LD A,L
LM_7D64:
LD (13),A
LD A,(121)
LD B,A
LD A,(12)
LD L,A
ADD A,B
JR C,zm2a
CPL
JR zm2b
zm2a:
INC A
zm2b:
LD IXL,A
LD A,B
SUB L
DEC A
LD IXH,A
LD A,(13)
{_mulw('lzu1')}
PUSH DE
LD A,(12)
CPL
{_mulw('lzu2')}
LD A,E
LD (12),A
POP HL
LD A,L
ADD A,D
LD (13),A
LD A,H
ADC A,0
LD E,IXL
LD C,IXH
LD B,0
LD D,B
RET''')

# ---- SQUA / SQUA2: (A P) = A^2 = QS(2A), T = A-1, X = 0, C clear; A = 0 gives 0 as MU1.
O('M',0x7CAB,0x7CD0,'''AND 127
LM_7CAD:
LD (12),A
OR A
JR Z,zsq0
DEC A
LD (124),A
INC A
ADD A,A
LD L,A
LD A,HIGH(LM_7000)
ADC A,0
LD H,A
LD A,(HL)
LD (12),A
INC H
INC H
LD A,(HL)
LD C,0
OR A
RET
zsq0:
LD C,A
XOR A
RET''')

# ---- SOINT (interrupt sound update), channels 2..0 with IX -> SOFLG+Y (SOCNT +3, SOVOL +6, SOVCH +9,
# SOPR +12, SOFRCH +15, SOFRQ +18). SOUS1 stays the compiled chip write. IX is saved: this runs in IRQs.
for _a in (0x297F,0x2982,0x2F21,0x2A85): refs['M'].add(_a)
O('M',0x2A24,0x2A85,'''PUSH IX
LD IX,LM_2A85+2
LD E,2
zso8:
LD A,(IX+0)
OR A
JR Z,zso3
JP M,zso4z
LD A,(IX+15)
OR A
JR Z,zso5
JR zso4
zso4z:
XOR A
zso4:
ADD A,(IX+18)
LD (IX+18),A
PUSH AF
ADD A,A
ADD A,A
AND 15
LD HL,LM_297F
ADD HL,DE
OR (HL)
CALL LM_2987
POP AF
SRL A
SRL A
CALL LM_2987
zso5:
LD C,E
LD A,(IX+0)
OR A
JP M,zso6
DEC (IX+3)
JR Z,zsok
LD A,(IX+3)
AND (IX+9)
JR NZ,zso3
DEC (IX+6)
JR NZ,zso1
zsok:
XOR A
LD (IX+0),A
LD (IX+12),A
JR zsou3
zso6:
SRL (IX+0)
zso1:
LD A,(LM_2F21)
ADD A,(IX+6)
zsou3:
LD HL,LM_2982
ADD HL,DE
XOR (HL)
CALL LM_2987
zso3:
DEC IX
DEC E
JP P,zso8
POP IX
RET''')
