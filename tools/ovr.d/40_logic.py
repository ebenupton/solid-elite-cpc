# Game logic and maths overrides (stardust, multiply/divide, ship copy).
#
# Routines are optimised in place, one copy each: no per-segment duplicates (the 128K fit counts every
# byte). Override text is emitted indented, so the linker's @J/@C far conversion does NOT apply to it:
# a raw JP/CALL here only works if its target lands in the same segment.

# ---- MALW / MALC: 37-byte INWK <-> K% copies for slots 0-5, LDI instead of 37 unrolled LDA/STA.
# LDI keeps carry but writes P/V, and the source requires C and V to survive MALW: F rides in AF'.
# MALC's ASL leaves carry clear and V alone, hence the restored F plus SCF/CCF on both of its exits.
refs['M'].add(0x35F6)
_LDI37='LDI\n'*37
# The destination is INF for every slot: MALC set it to UNIV(X) (= K% + malct(X) for slots 0-5) and nothing
# between changes it (MAL3s, the 6502's own path for the other slots, stores through it too).
# Planet and sun (TYPE < 0, INWK+31 AND &A0 = 0: MVEIT never clears those bits, so the test can wait for MALW):
# between MALC and MALW only MVEIT runs (MAL2e's BOMB test skips them); it goes MV40 / MV45 and writes INWK+0..8,
# TIDY's +9..26 (when MCNT EOR XSAV AND 15 = 0), and for the planet (TYPE bit 0 clear) MVS4/MVS5's +9..26, the
# counters +29/+30 and +31 (SCAN returns at once for TYPE < 0). Only those bytes are copied back: the others
# still equal the slot's.  The sun (TYPE bit 0 set, MV45 returns) without TIDY: +0..8 only.
_LDI=lambda n:'LDI\n'*n
# MA21 + MALW + MAL3e's first test + MA26's NEWB and QQ11 tests as one unit (MALW's only entry is MA21's JMP;
# MAL3e and MA26 keep their own copies for the other entries). The tail is made twice (_mwtail), for TYPE >= 0
# (FAROF) and TYPE < 0 (straight to MA27), so TYPE is not tested again after LL9. F rides in AF' from MVEIT's return to the
# PLUT test (M:3223, a copy of 50_b4's override: VIEW = 0 needs no call), whose OR A ends the carry's life;
# then HITCH's z_sign exit (as the M:3226 override) and LL9, then MA15/MAC1/MA27 as the M:3292 override but
# without its INWK+35 store: off the laser path (M:322B, which ends in that override) nothing has changed
# INWK+35 since MALW, which copied it (or, for the planet and sun, left the equal slot byte), and MA15's NEWB
# bit 7 test is the one made before LL9 (only SOLAR, TACTICS, NWSHP, the scooping and docking code write NEWB).  X = XSAV is made only on the exits that need it
# (PLUT's path sets X = VIEW).
O('M',0x345B,0x3523,'RET')       # MALW: in line in MA21 below
def _mwtail(k,neg):
    # the tests after MALW, PLUT, HITCH's z_sign exit, LL9, MA15/MAC1/MA27; k: label suffix, neg: TYPE < 0
    t=f"""zmw_done{k}:
LD B,0
LD DE,255
LD A,(187)
AND 0xA0
LD HL,157
OR (HL)
LD L,160
OR (HL)
LD L,163
OR (HL)
JR Z,zmw_3e{k}
LD L,192
BIT 7,(HL)
JR NZ,zmw_scan{k}
LD A,(0x877)
LD C,A
LD L,129
OR (HL)
JR NZ,zmw_qv{k}
zmw_hit{k}:
LD A,(164)
OR A
JR NZ,zmw_ll9{k}
@C LM_7A09
@J NC LM_328F
@J LM_322B
zmw_qv{k}:
LD A,(HL)
OR A
JR NZ,zmw_15{k}
@C LB4_B901
JR zmw_hit{k}
zmw_ll9{k}:
@C LB4_AB77
LD HL,187
LD A,(HL)
BIT 7,A
JR NZ,zmw_r{k}
"""
    if not neg:
        t+=f"""LD A,224
LD L,157
CP (HL)
JR C,zmw_f{k}
LD L,160
CP (HL)
JR C,zmw_f{k}
LD L,163
CP (HL)
CCF
@J NC LM_32C9
LD A,(187)
"""
    t+=f"""LD IX,(56)
LD (IX+31),A
LD E,31
LD L,125
INC (HL)
LD C,(HL)
EX AF,AF'
LD A,C
JP zm1_c
zmw_r{k}:
LD IX,(56)
@J LM_32A0
zmw_3e{k}:
LD A,(125)
LD C,A
EX AF,AF'
JP LM_3179
zmw_scan{k}:
LD A,(125)
LD C,A
EX AF,AF'
LD A,(192)
INC A
DEC A
JP LM_321C
zmw_15{k}:
LD A,(125)
LD C,A
EX AF,AF'
JP LM_3292
"""
    if not neg: t+=f"""zmw_f{k}:
@J LM_32C9
"""
    return t
O('M',0x315D,0x3163,f"""@C LB4_B59D
EX AF,AF'
LD DE,(56)
LD HL,133
BIT 7,(HL)
JP NZ,zmw_neg
LD HL,156
{_LDI37}{_mwtail('',False)}zmw_neg:
LD A,(187)
AND 0xA0
JR Z,zmw_n0
LD HL,156
LD BC,37
LDIR
JP zmw_donen
zmw_n0:
BIT 0,(HL)
JR Z,zmw_pl
LD A,(132)
LD L,125
XOR (HL)
AND 15
JR Z,zmw_pl
LD L,156
{_LDI(9)}JP zmw_donen
zmw_pl:
LD L,156
{_LDI(27)}INC DE
INC DE
LD L,185
{_LDI(3)}{_mwtail('n',True)}""")
# ---- MAL1 + MALC as one unit: XSAV = X, TYPE = FRIN(X) (empty -> SUNSC with the entry carry, which reaches
# DORND), INF = UNIV(X) (= K% + malct(X) for slots 0-5, the UNIV table for the rest), INWK = (INF) by LDI. The
# 6502 leaves carry clear after MALC (TXA : ASL A) and MVEIT's planet/sun path does not read it; the ships go
# through MAL2e's ASL A. Exits as MALC: X kept, Y = &FF (or 2*TYPE at MAL2e's XX0 lookup, which sets it).
# The copy: POP HL / LD (nn),HL from INF with interrupts off (8 NOPs for 2 bytes; the last POP reads one byte
# past the slot). TYPE's sign (OR A) rides in S through ADD HL,BC, RLCA/RRCA and the POPs (none of them writes S) to the JP M.
# zm1_c: MA27's entry (XSAV already incremented there, A = X, F in AF').
_MALCPOP=''.join(f'POP HL\nLD ({156+2*k}),HL\n' for k in range(18))
SPOK.append((0x0400,0x420))   # MALC's POP copy reads the ship slots (K% &0400-&07FF, +1 past the last) with SP there
O('M',0x3113,0x3122,f'''EX AF,AF'
LD A,C
LD (125),A
zm1_c:
ADD A,0x41
LD L,A
LD H,8
LD A,(HL)
OR A
JR Z,zm1_sun
LD (133),A
LD HL,LM_35F6
ADD HL,BC
LD A,(HL)
RLCA
JR C,zm1_far
RRCA
LD L,A
LD H,4
zm1_inf:
LD (56),HL
DI
LD (zm1_sp+1),SP
LD SP,HL
{_MALCPOP}POP HL
LD A,L
LD (192),A
zm1_sp:
LD SP,0
EI
JP M,zm1_neg
LD A,(133)
LD D,B
JP LM_3130
zm1_neg:
LD DE,255
JP LM_315D
zm1_sun:
EX AF,AF'
@J LM_32E1
zm1_far:
LD A,C
ADD A,A
LD E,A
LD D,0
LD HL,LM_3808
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD A,(133)
OR A
JP zm1_inf''')
O('M',0x3523,0x35F6,'RET')        # MALC: in line in MAL1 above (its only caller)

# ---- MAL1g/MAL2: INWK = (INF) 37 bytes (slots 6+ and the parked sun's extra pass) as one LDIR. Exit as the
# 6502 loop: Y = &FF, X kept, carry kept (F rides in AF'); A is reloaded at MAL2e.
O('M',0x3122,0x312C,'''EX AF,AF'
LD A,C
LD HL,(56)
LD DE,156
LD BC,37
LDIR
LD C,A
LD DE,255
EX AF,AF\'''')
# ---- M:312F-3140: XX0 = XX21[2*TYPE-2] as one 16-bit store, no EX AF,AF' wrapping (carry is 0 throughout:
# ADD A,A of TYPE 0..127, ADD HL,DE cannot overflow). BOMB's INC/DEC give the same S,Z,H,V,N,C as before.
refs['HZ'].add(0xC000)
O('M',0x3130,0x3141,'''ADD A,A
LD E,A
LD HL,LHZ_C000-2
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (54),HL
LD A,(0x0C5E)
INC A
DEC A
@J P LM_315D''')

# ---- Multiplies by quarter squares: a*b = QS[a+b] - QS[a-b]. QSL at &7000 (512 bytes), QSH at +&200.
# zm1b: A = q (1-127), L = raw multiplicand. Sets P, returns hi|T in A with carry clear. B, D scratch.
# X is dead at MULT1's exits, so unlike the 6502 it is not zeroed. MAD skips the T1 = q-1 store because
# it overwrites T1 straight after.
O('M',0x7F14,0x7F53,'''LD L,A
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
O('M',0x7F79,0x7FDC,'''LM_7F7B:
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
JP M,LM_7F8A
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
LM_7F8A:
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
LM_7FB3:
LD (6),A
AND 128
LD (124),A
LD HL,123
XOR (HL)
JP M,LM_7F8A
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
JP Z,LM_7F8A
LD A,(123)
OR A
RET''')

# ---- tail of the 7EA4 routine (TAX..RTS of DVL3 divide-by-96): T = sign, T1 = 7-bit quotient built in C
# (inverted: RL C takes the Z80 CP borrow = NOT the 6502 carry; CPL at the end). Unrolled x8; the last
# step needs no subtraction (A is discarded). Exit: A = T1 OR T, Z80 carry = 0 as before; C/H/L dead.
O('M',0x7FE3,0x7FFD,'''LD L,A
AND 128
LD (124),A
LD H,A
LD A,L
ADD A,A
CP 96
JR C,zdvl3_1
SUB 96
zdvl3_1:
RL C
ADD A,A
CP 96
JR C,zdvl3_2
SUB 96
zdvl3_2:
RL C
ADD A,A
CP 96
JR C,zdvl3_3
SUB 96
zdvl3_3:
RL C
ADD A,A
CP 96
JR C,zdvl3_4
SUB 96
zdvl3_4:
RL C
ADD A,A
CP 96
JR C,zdvl3_5
SUB 96
zdvl3_5:
RL C
ADD A,A
CP 96
JR C,zdvl3_6
SUB 96
zdvl3_6:
RL C
ADD A,A
CP 96
JR C,zdvl3_7
SUB 96
zdvl3_7:
RL C
ADD A,A
CP 96
RL C
LD A,C
CPL
LD (6),A
OR H
RET''')

# ---- FMLTU: A = alogh[log(A)+log(Q)]. Exits keep X = P. Entry carry survives both zero exits, so the
# zero tests use INC/DEC. The FMLA operand slot is gone: the second log lookup is direct.
O('M',0x7E67,0x7E8E,'''LD L,A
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
O('B4',0xA81B,0xA845,'''LD HL,121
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
O('B4',0xA845,0xA865,'''LD HL,123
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
O('M',0x3DD2,0x3E2E,'''LD A,C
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
# ---- Stardust, front view: STARS1 + STL1 + PIX1 + PIXEL2 + H_STAR as one native loop (record mode).
# IX = SX+y (tables 21 apart: SX 0, SXL 21, SY 42, SYL 63, SZ 84, SZL 105), IY = R_SS+y (R_SX at +21).
# The X chain runs in the main registers, the Y chain in the shadow set: Y' (S R) in DE', then YY in DE'
# (left there for lz_fb, the GFORCE exit, whose compiled PIX1 reads R S), X' X'' in DE, X''' in HL.
# Coordinates are 16-bit sign-magnitude words. Products m*k (m <= 127, k <= 63) come from mzTL/mzTH, a
# symmetric quarter-square table (QS(i), and QS(256-i) for i >= 193, so m-k may be negative) accumulated
# straight into the word: raw adds (the 6502's MLUQ, and MLSA's same-sign add, whose sign bit is re-set),
# or magnitude subtracts taking the sign of the larger, the term's sign on a tie (MU8's -0). q >= 64
# (DELTA >= z_hi) uses zm3h. alpha = 0 (patched JP mz_a0) skips the two roll products, and a pitch product
# below 256 (m < mz_t's threshold) adds nothing. mzXS/mzYS map X/Y high bytes to the screen bytes, 0 = kill
# (X), &FE = off (Y), &FF = kill (Y). Frame constants are patched in by STARS1. Per star only the tables and
# R_SS/R_SX/R_SY are stored; the 6502's zero-page leftovers (XX X1 Y1 ZZ T T1 YY P Q R S widget) are dead
# after STARS (TT100, then MLOOP, rewrite them before reading) and are not made.  Of the exit's registers only
# the carry is live (hframe and TT100 keep it into DORND when MCNT wraps): PIXEL2's for star 1, C = |Y1| >= 96
# OR ZZ >= 80 (Y1 = SY+1, ZZ = SZ+1; YY+1, the killed star's, is dead). With GFORCE set (pxr NOP, hstp BRA) lz_c1 is patched into JP lz_fb, so each star
# leaves to the compiled PIX1 / kill / PIXEL2 path at &39F4, which loops to LM_39AF.
# Table pages carried between stars: at lz_st2 the main H is HIGH mzqc (= HIGH mzTL - 1: the X MAC's INC H) and
# H' is HIGH mzTL + 1 (the Y MAC's DEC H): mz4's products leave it there, mz4z / mz_a0 step it from the Y MAC's
# HIGH mzTL, lz_vz (no Y MAC) sets HIGH mzTL, the loop entries set it.
# R_SY+0 (&1100: star 0 does not exist, so no producer or reader uses it) is a CPC-private flag for R_STARPLOT
# (21_raster2): set (NOSTM) by the native loop's entry: every R_SY is in 1..191 and every R_SX in 2..252, except
# a respawned star's whose x byte is outside 2..252: that star's R_SS is &83 (type 2 + &81, R_STARPLOT's "clip me";
# R_SS is CPC-internal, read only by R_STARPLOT and f_slot's nonzero tests).
_hz=bytearray(snap['hazel'])
def _qs4(i): return (i*i)//4
for _i in range(256):
    _v=_qs4(_i) if _i<=192 else _qs4(256-_i)
    _hz[0xDB00-0xC000+_i]=_v&255; _hz[0xDC00-0xC000+_i]=_v>>8
    _m=_i&127
    _hz[0xDD00-0xC000+_i]=0 if _m>=120 else (_i^128 if _i<128 else (-_i)&255)
    _hz[0xDE00-0xC000+_i]=0xFF if _m>=120 else 0 if _m>=96 else ((0x60-_i)&255 if _i<128 else _m+0x60+(1 if _m==0 else 0))
snap['hazel']=bytes(_hz)
for _a in (0xDB00,0xDC00,0xDD00,0xDE00): refs['HZ'].add(_a)
# the stardust's own copies (after mzqc, page aligned): the HAZEL tables are shared with B4 code (50_b4 _TLB),
# which would make them fixed data
_TL='HIGH mzTL'
_XS='HIGH mzXS'
def _db(b): return ''.join('DB '+','.join(str(x) for x in b[i:i+32])+chr(10) for i in range(0,len(b),32))
# the private mzYS: off = &FE (HAZEL's 0), kill = &FF, so one CP &C0 tests both (valid y is 1..191)
_mzys=bytes(0xFE if _v==0 else _v for _v in _hz[0xDE00-0xC000:0xDF00-0xC000])
_mzdat='mzTL:'+chr(10)+_db(_hz[0xDB00-0xC000:0xDD00-0xC000])+'mzXS:'+chr(10)+_db(_hz[0xDD00-0xC000:0xDE00-0xC000])+_db(_mzys)
assert _qs4(192)<0x10000
def _mac(t):
    # DE += A*B (A = m 0..127, B = k 0..63) from the symmetric table. Clobbers A C H L.
    return f'''LD C,A
ADD A,B
LD L,A
LD H,{_TL}
LD A,E
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A
LD A,C
SUB B
LD L,A
LD C,(HL)
DEC H
LD A,E
SUB (HL)
LD E,A
LD A,D
SBC A,C
LD D,A'''
def _acc(t):
    # DE += m*a raw, L = m, a patched: t+'a' SUB a, t+'b' ADD A,2a
    return f'''LD A,L
{t}a:
SUB 0
LD L,A
LD H,{_TL}
LD A,E
SUB (HL)
LD E,A
INC H
LD A,D
SBC A,(HL)
LD D,A
LD A,L
{t}b:
ADD A,0
LD L,A
DEC H
LD A,E
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A'''
def _opp(t,sr,s,done):
    # DE = |DE| - m*a (L = m), then sign: larger's, the term's on a tie. sr holds the sign source byte,
    # t+'s3' XOR gives NOT term sign, t+'s4' XOR the term sign.
    return f'''{t}o:
LD A,L
{t}c:
ADD A,0
LD L,A
LD H,{_TL}
RES 7,D
LD A,E
SUB (HL)
LD E,A
INC H
LD A,D
SBC A,(HL)
LD D,A
LD A,L
{t}e:
SUB 0
LD L,A
DEC H
LD A,E
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A
OR A
JP M,{t}on
OR E
JR Z,{t}on
LD A,{sr}
{s}c:
XOR 0
AND 128
OR D
LD D,A
JP {done}
{t}on:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
LD D,A
LD A,{sr}
{s}d:
XOR 0
AND 128
OR D
LD D,A
JP {done}
{t}z:
LD A,D
CP 0x80
JP NZ,{done}
LD A,E
OR A
JP NZ,{done}
LD D,A
JP {done}'''
def _accs(t,sub):
    # DE (+/-)= m*a raw, L = m; immediates t+'a' (a) and t+'b' (2a). add: -T[m-a] +T[m+a];
    # subtract: -T[m+a] +T[m-a]
    o1,o2=('ADD A,0','SUB 0') if sub else ('SUB 0','ADD A,0')
    return f'''{t}a:
{o1}
LD L,A
LD H,{_TL}
LD A,E
SUB (HL)
LD E,A
INC H
LD A,D
SBC A,(HL)
LD D,A
LD A,L
{t}b:
{o2}
LD L,A
DEC H
LD A,E
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A'''
def _rot(t,src,s,done,zh=''):
    # sign-magnitude DE (+) (sign src^s, |src|*a), A = src: MLSA's same-sign raw add (sign re-set), MU8's
    # opposite-sign magnitude subtract (larger's sign, the term's on a tie); |src| = 0 adds +0
    # dispatch on the term's sign (S after CP src: m-src = 0 or 0x80) then D's sign; A = m = |src| on entry
    # to _accs; after _accs, S = bit 7 of D and A = D.
    # The q block is last and FALLS THROUGH: every caller must place the {done} label right after _rot.
    return f'''AND 127
JR Z,{t}z
CP {src}
{s}j:
JP M,{t}o
BIT 7,D
JR NZ,{t}m
{_accs(t+'p',False)}
JP {done}
{t}z:
{zh}LD A,D
CP 0x80
JP NZ,{done}
LD A,E
OR A
JP NZ,{done}
LD D,A
JP {done}
{t}o:
BIT 7,D
JR NZ,{t}n
{_accs(t+'r',True)}
JP M,{t}f
OR E
JP NZ,{done}
{t}f:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
OR 0x80
LD D,A
JP {done}
{t}m:
{_accs(t+'s',True)}
ADD A,A
JR NC,{t}g
OR E
JP NZ,{done}
{t}g:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
AND 0x7F
LD D,A
JP {done}
{t}n:
{_accs(t+'q',False)}
SET 7,D'''
refs['M'].add(0x22BE)
_thr=[255,255]+[min(255,2*-(-256//_b)) for _b in range(2,32)]
_body=f'''lz_body:
LD A,(IX+84)
LD L,A
LD H,HIGH mzqc
LD B,(HL)
SRL B
JR Z,lz_qm
CCF
lz_q2:
LD A,(IX+105)
lz_d4l:
SBC A,0
LD (IX+105),A
LD A,L
lz_d4h:
SBC A,0
LD (IX+84),A
EX AF,AF'
lz_st2:
LD A,B
EXX
LD B,A
LD A,(IX+42)
LD D,A
AND 127
LD C,A
ADD A,B
LD L,A
DEC H
LD A,(IX+63)
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A
LD A,C
SUB B
LD L,A
LD C,(HL)
DEC H
LD A,E
SUB (HL)
LD E,A
LD A,D
SBC A,C
LD D,A
EXX
LD A,(IX+0)
LD D,A
AND 127
LD C,A
ADD A,B
LD L,A
INC H
LD A,(IX+21)
ADD A,(HL)
LD E,A
INC H
LD A,D
ADC A,(HL)
LD D,A
LD A,C
SUB B
LD L,A
LD C,(HL)
DEC H
LD A,E
SUB (HL)
LD E,A
LD A,D
SBC A,C
LD D,A
lz_st4:
LD A,D
EXX
LD C,A
{_rot('mz4','C','mz_s1','mz4d','INC H'+chr(10))}
mz4d:
LD A,D
EXX
LD B,A
{_rot('mz5','B','mz_s2','mz6')}
mz6:
LD A,B
ADD A,A
mz_t:
CP 0
JR NC,mz6t
mz6k:
EX DE,HL
LD A,H
CP 0x80
JR NZ,mz6d
LD A,L
OR A
JR NZ,mz6d
LD H,A
JR mz6d
mz6n:
SCF
SBC HL,DE
INC HL
JP PO,mz6d
mz6f:
LD A,H
XOR 0x80
LD H,A
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
JR mz6d
mz6t:
RRA
lzm5s:
SUB 0
LD C,A
mz6b:
ADD A,0
LD B,A
LD L,A
LD H,{_TL}
LD A,(HL)
LD L,C
CP (HL)
INC H
LD C,(HL)
LD L,B
LD A,(HL)
SBC A,C
ADD A,A
LD L,A
DEC H
LD A,(HL)
LD L,A
LD H,0
ADD HL,HL
EX DE,HL
BIT 7,H
JR NZ,mz6n
ADD HL,DE
mz6d:
LD (IX+0),H
LD (IX+21),L
lz_c1:
EXX
LD A,D
lz_b1:
XOR 0x80
JP M,lz_o8
LD A,D
lz_b2:
ADD A,0x80
lz_b3:
OR 0x80
LD (IX+63),E
lz_8d:
EXX
LD C,A
LD L,H
LD H,{_XS}
LD A,(HL)
OR A
JR Z,lz_kst
LD E,A
LD (IX+42),C
INC H
LD L,C
LD A,(HL)
LD B,A
CP 0xC0
JR NC,lz_yr
EX AF,AF'
CP 16
JR C,lz_kct
ADD A,176
SBC A,A
ADD A,3
LD (IY+0),A
LD (IY+21),E
LD A,IXL
ADD A,0x60
LD L,A
LD H,0x11
LD (HL),B
DEC IYL
DEC IXL
DEC A
JP NZ,lz_body'''
_exit='''JR lz_xx
lz_next:
DEC IYL
DEC IXL
LD A,IXL
CP 0xA0
JP NZ,lz_body
JR lz_xx
lz_kst:
JP lz_ks
lz_kct:
JP lz_kc
lz_yr:
INC A
JR Z,lz_kst
EX AF,AF'
CP 16
JR C,lz_kct
LD (IY+0),0
DEC IYL
DEC IXL
LD A,IXL
CP 0xA0
JP NZ,lz_body
lz_xx:
LD A,(0x0BCB)
AND 127
CP 96
CCF
JR C,lz_xr
LD A,(0x0BF5)
CP 80
CCF
lz_xr:
LD B,0
LD DE,0
RET'''
_rare=f'''mz_a0:
LD A,D
EXX
INC H
LD C,A
LD A,D
ADD A,A
OR E
JR Z,mz_a0y
mz_a0r:
LD A,D
EXX
LD B,A
LD A,D
ADD A,A
OR E
JP NZ,mz6
LD A,B
AND 127
JR Z,mz_a0x1
LD A,B
mz_s2a:
XOR 0
AND 128
mz_a0x1:
LD D,A
JP mz6
mz_a0y:
LD A,C
AND 127
JR Z,mz_a0y1
LD A,C
mz_s1a:
XOR 0
AND 128
mz_a0y1:
LD D,A
JP mz_a0r
lz_off:
LD (IY+0),0
JP lz_next
lz_kc:
OR A
JR lz_kk
lz_ks:
SCF
lz_kk:
lz_k:
LD HL,(4)
EX DE,HL
LD HL,(2)
LD A,L
RLA
LD L,A
EX DE,HL
ADC HL,DE
LD A,H
SET 2,A
LD (IX+42),A
LD C,A
LD A,L
RLA
LD L,A
EX DE,HL
ADC HL,DE
LD A,H
SET 3,A
LD (IX+0),A
LD B,A
LD A,L
RLA
LD L,A
EX DE,HL
ADC HL,DE
LD A,H
OR 0x90
LD (IX+84),A
LD (2),HL
EX DE,HL
LD (4),HL
LD D,A
LD A,B
OR A
JP P,lz_p1
NEG
JR lz_p2
lz_p1:
XOR 128
lz_p2:
LD E,A
LD B,2
CP 2
JR C,lz_pq
CP 253
JR C,lz_pr
lz_pq:
LD B,0x83
lz_pr:
LD A,C
AND 127
CP 96
JP NC,lz_poff
BIT 7,C
JR NZ,lz_p3
CPL
ADD A,0x61
LD (IY+21),E
LD C,A
LD A,IYL
SUB 0xD0
LD L,A
LD H,0x11
LD (HL),C
LD (IY+0),B
DEC IYL
DEC IXL
LD A,IXL
CP 0xA0
JP NZ,lz_body
JP lz_xx
lz_p3:
ADD A,0x60
LD (IY+21),E
LD C,A
LD A,IYL
SUB 0xD0
LD L,A
LD H,0x11
LD (HL),C
LD (IY+0),B
DEC IYL
DEC IXL
LD A,IXL
CP 0xA0
JP NZ,lz_body
JP lz_xx
lz_poff:
LD (IY+0),0
DEC IYL
DEC IXL
LD A,IXL
CP 0xA0
JP NZ,lz_body
JP lz_xx
lz_qq:
LD A,(123)
AND 127
JR Z,lz_qz
LD C,A
LD A,(lzm5s+1)
LD B,A
LD A,C
SUB B
LD E,A
ADD A,B
ADD A,B
LD D,A
LD L,A
LD H,{_TL}
LD A,(HL)
LD L,E
CP (HL)
INC H
LD C,(HL)
LD L,D
LD A,(HL)
SBC A,C
LD C,A
LD A,(123)
lz_s3:
XOR 0
AND 128
OR C
lz_qz:
LD (121),A
RET
lz_fb:
EXX
LD (122),DE
LD (62),DE
EXX
CALL lz_qq
LD A,IXL
SUB 0xA0
LD E,A
LD D,0
LD B,D
JP LM_3B69
lz_dvs:
LD A,C
LD (121),A
CP 64
JR NC,lz_vr
ADD A,A
ADD A,A
LD L,A
LD H,0
LD DE,mzdc
ADD HL,DE
LD A,(HL)
OR A
JR Z,lz_vm
LD B,A
INC HL
INC HL
LD A,(HL)
ADD A,A
JR lz_vz
lz_vm:
PUSH HL
CALL lz_vd
POP HL
SBC A,A
INC D
DEC D
JR Z,lz_vz
LD (HL),B
INC HL
INC HL
LD (HL),A
JR lz_vz
lz_vr:
CALL lz_vd
lz_vz:
LD A,(IX+105)
LD HL,118
SBC A,(HL)
LD (IX+105),A
LD A,C
INC L
SBC A,(HL)
LD (IX+84),A
EX AF,AF'
LD H,HIGH mzqc
LD A,B
CP 64
JP C,lz_st2
LD A,(IX+42)
AND 127
CALL zm3h
LD D,(IX+42)
LD E,(IX+63)
ADD HL,DE
PUSH HL
LD A,(IX+0)
AND 127
CALL zm3h
LD D,(IX+0)
LD E,(IX+21)
ADD HL,DE
EX DE,HL
EXX
POP DE
LD H,{_TL}
EXX
JP lz_st4
lz_o8b:
XOR A
SUB E
LD (IX+63),A
lz_b6:
LD A,0
SBC A,D
lz_b7:
XOR 0x80
JP lz_8d
lz_b8:
SUB 0x80 ; unreachable: SMC slot kept only because mzs patches lz_b8+1
lz_b9:
LD A,0
SUB D
lz_b10:
XOR 0x80
JR lz_o8t
lz_o8:
LD A,D
lz_b4:
SUB 0x80
CP 0x81
JR NC,lz_o8a
INC E
DEC E
JR Z,lz_b9
CP 0x80
JR NZ,lz_o8b
lz_o8a:
lz_b5:
XOR 0x80
lz_o8t:
LD (IX+63),E
EXX
LD C,A
LD L,H
LD H,{_XS}
LD A,(HL)
OR A
JR Z,lz_ksto
LD E,A
LD (IX+42),C
INC H
LD L,C
LD A,(HL)
LD B,A
CP 0xC0
JR NC,lz_yro
EX AF,AF'
CP 16
JR C,lz_kcto
ADD A,176
SBC A,A
ADD A,3
LD (IY+0),A
LD (IY+21),E
LD A,IXL
ADD A,0x60
LD L,A
LD H,0x11
LD (HL),B
DEC IYL
DEC IXL
DEC A
JP NZ,lz_body
JP lz_xx
lz_yro:
INC A
JR Z,lz_ksto
EX AF,AF'
CP 16
JR C,lz_kcto
LD (IY+0),0
DEC IYL
DEC IXL
LD A,IXL
CP 0xA0
JP NZ,lz_body
JP lz_xx
lz_ksto:
JP lz_ks
lz_kcto:
JP lz_kc
mzthr:
DB {','.join(map(str,_thr))}
lz_clr:
LD HL,mzqc
LD B,32
LD C,0
lz_qcl:
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
DJNZ lz_qcl
LD HL,mz_za
LD (HL),C
RET
mz_za:
DB 0
lz_vd:
PUSH BC
LD A,IXL
SUB 0xA0
LD E,A
LD D,0
LD B,D
LD A,(117)
CALL LB4_9407
LD D,A
LD HL,12
SRL (HL)
RRA
SRL (HL)
RRA
POP BC
SET 0,A
LD B,A
CCF
RET
mzdc:
DS 256,0
ALIGN 256,0
mzqc:
DS 256,0
 ASSERT HIGH(mzqc)+1==HIGH(mzTL)
'''+_mzdat
# BETA = +-0 (lz_c1 patched by STARS1: ADD A,A : OR E : JP NZ,lz_z8): YY - BETA*256 is YY, but for |YY| = 0, which
# takes the term's sign (MU8's tie): AND 0 : OR t in lz_b2/lz_b3.  lz_z8 is lz_o8t's copy with A = D.
_z8=_rare[_rare.index('lz_o8t:'):_rare.index('mzthr:')]
# lz_qm (a mzqc miss) takes stlx's DVID4 path when DELTA >= z, as the 6502's CMP Q : BCS stl_dvs: lz_dl holds DELTA
# itself (LD A,DELTA : CP L : JP NC). It held DELTA+1 for a CP, which wraps at DELTA = 255: the speed DEC (KY1 held
# at DELTA 0, as in the death loop, where DEATH zeroes DELTA) wraps the same way on the BBC, which then always divides
# (stlk's BRA), while the port took the log path (session s00036 iter 3051: one star killed too many). lz_lg reads z
# from C (LD L,C, patched in as 0x2669).
_z8=_z8.replace('lz_o8t:','lz_z8:\nLD A,D').replace('lz_ksto','lz_kstz').replace('lz_yro','lz_yrz').replace('lz_kcto','lz_kctz')
O('M',0x392C,0x3B69,f'''LM_393D:
CALL LM_2FA4
LD A,(117)
mzl_d:
CP 0xFF
JR Z,lz_z2
LD (mzl_d+1),A
CALL lz_clr
LD HL,mzdc
LD DE,4
LD B,64
lz_dcl:
LD (HL),C
ADD HL,DE
DJNZ lz_dcl
LD C,A
LD (lz_dl+1),A
INC A
LD (lz_tw+1),A
LD A,C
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
lz_z2:
LD A,(mz_za)
OR A
JR Z,lz_z3
LD L,A
LD H,0x1E
LD A,(lz_tw+1)
CP (HL)
CALL NZ,lz_clr
lz_z3:
LD HL,(118)
LD A,L
CPL
LD (lz_d4l+1),A
LD A,H
CPL
LD (lz_d4h+1),A{(_body:=_body.replace('CCF'+chr(10)+'lz_q2:'+chr(10)+'LD A,(IX+105)'+chr(10)+'lz_d4l:'+chr(10)+'SBC A,0','lz_q2:'+chr(10)+'LD A,(IX+105)'+chr(10)+'lz_d4l:'+chr(10)+'ADC A,0xFF',1).replace('lz_d4h:'+chr(10)+'SBC A,0','lz_d4h:'+chr(10)+'ADC A,0xFF',1))[:0]}{'' if _body.count('ADC A,0xFF')==2 and 'CCF' not in _body else 1/0}
LD A,(71)
AND 31
mzl_a:
CP 0xFF
JR Z,mzs_a2
LD (mzl_a+1),A
OR A
JR Z,mzs_a0
LD (mz4pa+1),A
LD (mz4qa+1),A
LD (mz4ra+1),A
LD (mz4sa+1),A
LD (mz5pa+1),A
LD (mz5qa+1),A
LD (mz5ra+1),A
LD (mz5sa+1),A
ADD A,A
LD (mz4pb+1),A
LD (mz4qb+1),A
LD (mz4rb+1),A
LD (mz4sb+1),A
LD (mz5pb+1),A
LD (mz5qb+1),A
LD (mz5rb+1),A
LD (mz5sb+1),A
LD HL,0xD97A
LD A,0x4F
JR mzs_a1
mzs_a0:
LD HL,0xC3+(LOW(mz_a0)<<8)
LD A,HIGH(mz_a0)
mzs_a1:
LD (lz_st4),HL
LD (lz_st4+2),A
mzs_a2:
LD HL,(72)
LD A,L
mzl_s2:
CP 1
JR NZ,mzs_s0
LD A,H
mzl_s1:
CP 1
JR Z,mzs_s1
mzs_s0:
LD (mzl_s2+1),HL
LD A,H
LD (mzl_s1+1),A
LD (mz_s1a+1),A
ADD A,A
SBC A,A
AND 8
XOR 0xFA
LD (mz_s1j),A
LD A,L
LD (mz_s2a+1),A
ADD A,A
SBC A,A
AND 8
XOR 0xFA
LD (mz_s2j),A
mzs_s1:
LD A,(67)
AND 31
mzl_b:
CP 0xFF
JR Z,mzs_b1
LD (mzl_b+1),A
LD (lzm5s+1),A
LD E,A
ADD A,A
LD (mz6b+1),A
LD D,0
LD HL,mzthr
ADD HL,DE
LD A,(HL)
LD (mz_t+1),A
LD HL,0x8778
LD A,E
OR A
JR NZ,mzs_b2
LD HL,0x18+256*((mz6k-mz6-2)&255)
mzs_b2:
LD (mz6),HL
mzs_b1:
LD A,(66)
mzl_e:
CP 0
JR Z,mzs_e1
LD (mzl_e+1),A
LD (lz_b6+1),A
LD (lz_b9+1),A
XOR 128
LD (lz_b4+1),A
LD (lz_b8+1),A
AND 128
LD (lz_b5+1),A
LD (lz_b7+1),A
LD (lz_b10+1),A
mzs_e1:
LD A,(227)
LD E,A
LD D,0
LD A,(129)
LD HL,LM_22BE
OR (HL)
JP NZ,mzs_g1
LD A,(66)
mzl_c:
CP 0
JR NZ,mzs_c1
mzl_g:
JR mzs_g2
mzs_c1:
LD (mzl_c+1),A
LD A,mzs_g2-mzl_g-2
LD (mzl_g+1),A
LD HL,0x7AD9
LD (lz_c1),HL
LD A,(66)
XOR 128
LD C,A
AND 127
JR Z,mzs_cz
LD H,C
LD L,0xEE
LD (lz_b1),HL
LD A,0xFA
LD HL,lz_o8
LD (lz_b1+2),A
LD (lz_b1+3),HL
LD H,C
LD L,0xC6
LD (lz_b2),HL
LD A,C
AND 128
LD (lz_b3+1),A
JR mzs_g2
mzs_cz:
LD HL,0xB387
LD (lz_b1),HL
LD A,0xC2
LD HL,lz_z8
LD (lz_b1+2),A
LD (lz_b1+3),HL
LD HL,0x00E6
LD (lz_b2),HL
LD A,C
AND 128
LD (lz_b3+1),A
mzs_g2:
LD A,E
LD (0x1100),A
LD IX,0x0BA0
ADD IX,DE
LD IY,0x0FD0
ADD IY,DE
EXX
LD H,{_TL}+1
EXX
JP lz_body
lz_qm:
LD C,L
lz_dl:
LD A,0
CP L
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
OR 2
LD L,C
LD H,HIGH mzqc
LD (HL),A
LD H,0x1E
lz_tw:
LD (HL),0
LD B,A
LD A,L
LD (mz_za),A
LD A,B
RRA
LD B,A
LD H,HIGH mzqc
JP lz_q2
lz_ff:
LD A,255
JR lz_r
lz_r0:
XOR A
JR lz_r
mzs_g1:
XOR A
LD (0x1100),A
LD A,(116)
LD (lz_s3+1),A
LD HL,0xC3+((lz_fb&255)<<8)
LD A,lz_fb>>8
LD (lz_c1),HL
LD (lz_c1+2),A
XOR A
LD (mzl_g+1),A
LD A,(LM_283B)
LD (LM_3BCB),A
LD (LM_3BEE),A
LM_39AF:
EXX
LD H,{_TL}+1
EXX
LD IX,0x0BA0
ADD IX,DE
LD A,(IX+0)
LD (74),A
LD A,(IX+42)
LD (75),A
LD A,(IX+84)
LD (130),A
{_body}
{_exit}
{_rare}
{_z8}''')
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
O('M',0x7CB2,0x7D88,f'''XOR A
LD L,A
LD H,A
LD (86),HL
LD (88),HL
RET
LM_7CC2:
LD (122),A
LD L,A
LD A,(121)
AND 127
JR Z,LM_7CB2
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
def _mvsbase(pl=False):
    # (H L) -= |H| >> 1 (planet, TYPE bit 7: >> 3), never borrowing through the sign
    sh='AND 0x78\nRRCA\nRRCA\nRRCA' if pl else 'AND 127\nRRA'
    return f'''LD A,H
{sh}
LD B,A
LD A,L
SUB B
LD L,A
JR NC,$+3
DEC H'''
def _mvsbody(pl):
    # terms |v|/16 (planet |v|/32: upstream's half steps, b4c11a0/deb6a50)
    t='p' if pl else ''
    sl='ADD HL,HL\nADD HL,HL\nADD HL,HL' if pl else 'ADD HL,HL\nADD HL,HL\nADD HL,HL\nADD HL,HL'
    sh='RLCA\nRLCA\nRLCA\nAND 3' if pl else 'RRCA\nRRCA\nRRCA\nRRCA\nAND 7'
    return f'''LD H,(IY+1)
LD L,(IY+0)
LD B,H
{sl}
LD A,H
LD (12),A
LD A,B
{sh}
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
{sl}
LD E,H
LD A,B
{sh}
LD D,A
LD A,(146)
XOR B
AND 128
LD C,A
LD H,(IY+1)
LD L,(IY+0)
{_mvsbase(pl)}
LD A,C
{_mvsadd('lzv1'+t)}
LD (IY+0),L
LD (IY+1),H
LD (86),HL
LD H,(IX+1)
LD L,(IX+0)
{_mvsbase(pl)}
LD (122),HL
LD A,(12)
LD E,A
LD A,(6)
LD C,A
AND 127
LD D,A
LD A,C
{_mvsadd('lzv2'+t)}
LD (IX+0),L
LD (IX+1),H
LD A,(121)
LD C,A
LD A,IXL
SUB 156
LD E,A
LD B,0
LD D,B
RET'''
O('M',0x3E2E,0x3F6E,f'''LM_3E62:
LD IX,0
LD IY,0
LD A,C
LD (121),A
ADD A,156
LD IYL,A
LD A,E
ADD A,156
LD IXL,A
LD A,(0x85)
OR A
JP M,lzvpl
{_mvsbody(False)}
lzvpl:
{_mvsbody(True)}''')

O('M',0x3B8B,0x3BBC)            # mlbz mlbr mlbk stlb: reached only from the native STL1
# ---- STARS (the view dispatch): as compiled (X = VIEW-1 for STARS2, carry kept), and the side views clear R_STARPLOT's
# no-clip flag at &1100 (see the stardust notes): their records are not the native loop's.
O('M',0x38DE,0x38F0,'''LD A,250
LD (17),A
LD A,(2167)
LD C,A
INC A
DEC A
JP Z,LM_393D
LD A,0
LD (0x1100),A
DEC C
@J NZ LM_7BAB
@J LM_3C80''')
O('M',0x3C5B,0x3C6D)            # mlqr: likewise (to its last JMP: the key buffer that follows is no item)

# ---- Stardust tail after PIX1. KILL1 goes straight to DORND, which reads carry, so each exit hands it
# the 6502 value: set after the two BCS, clear after the BCC. X is dead at STC1 and KILL1.
O('M',0x3BCD,0x3BEE,'''LD HL,0x0BA0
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
JP LM_3BEE
zstk1:
SCF
JP LM_3C3B
zstk0:
OR A
JP LM_3C3B''')

# ---- PIX1 / PIXEL2 in place. The JSR MU8K and JMP H_STAR stay compiled so the linker routes them, and
# the pxr RET/NOP slot at &893A stays between the two overrides. Only Y is live at pxr. In PX22 the
# negative path's ADD A,1 carries out when the value is 0, and the ADC after it must see that.
O('B4',0x890B,0x8915,'''LD (6),A
AND 128
LD (124),A
LD HL,123
XOR (HL)
JP P,LB4_891A''')
O('B4',0x891A,0x8929,'''LD A,(122)
LD C,A
LD A,(123)
LD HL,6
ADD A,(HL)
LD L,124
OR (HL)
LB4_8923:
LD (63),A
LD A,C
LD HL,0x0BDF
ADD HL,DE
LD (HL),A''')
O('B4',0x892A,0x894E,'''LD A,(74)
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
JP LB4_894E
zpxoff:
SCF
JP LB4_89AF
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
LD C,0
LD H,D
zes_1:
LD L,E
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
INC L
LD (HL),C
LD A,H
ADD A,8
LD H,A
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
def _rrl1_row(i):
    # row i of the glyph: B is the nibble temp (no loop counter needed); row 0 stores W = its low nibble;
    # row 7 keeps the original's IXH = low nibble of the last row and skips the dead pointer steps.
    t = 'IXH' if i == 7 else 'B'
    s = 'LD A,(DE)\nAND 0xF0\nLD B,A\nRRCA\nRRCA\nRRCA\nRRCA\nOR B\nAND C\nXOR (HL)\nLD (HL),A\nINC L\n'
    s += 'LD A,(DE)\nAND 0x0F\n'
    if i == 0:
        s += 'LD (128),A\n'
    s += f'LD {t},A\nRLCA\nRLCA\nRLCA\nRLCA\nOR {t}\nAND C\nXOR (HL)\nLD (HL),A\n'
    if i < 7:
        s += 'DEC L\nINC E\nLD A,H\nADD A,8\nLD H,A\n'
    return s
O('M',0x2BBA,0x2BE1,'LD HL,(10)\nCALL zxl\nLD DE,(12)\nLD A,(17)\nLD C,A\n'+''.join(_rrl1_row(i) for i in range(8))+'LD B,0\nLD E,255\nLD D,B\nLD A,C')

# ---- DVID4 (+DVID4z, DVdiv): (P R) = 256*A/Q. A >= Q: 8 restoring-division steps on (A P) = 2A, the
# 6502's 8-bit compares and dropped ROL A carries included, P = quotient; then R from the remainder by
# logs (DVID4z; widget, a dead temporary, is not set). Carry and X on exit follow the 6502 paths.
def _dvstep(last=False):
    return 'CP B\nJR C,$+3\nSUB B\nCCF\nRL L'+('' if last else '\nRLA')
O('B4',0x9407,0x9487,f'''LD HL,121
LD B,(HL)
CP B
JR C,zdvsm
LB4_9430:
ADD A,A
LD L,A
LD A,0
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
RLA
CP B
JR C,$+3
SUB B
RL L
LD H,A
LD A,L
CPL
LD (12),A
LD A,H
LB4_940D:
INC A
DEC A
JR Z,LB4_9428
LD L,A
zdvnz:
LD H,HIGH(LB4_9100)
LD D,(HL)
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
JR NC,LB4_942B
LD L,A
LD H,HIGH(LB4_9300)
LD A,(HL)
LD (122),A
OR A
RET
zdvsm:
LD L,A
XOR A
LD (12),A
OR L
JR NZ,zdvnz
LB4_9428:
LD C,A
LD (122),A
LD B,A
RET
LB4_942B:
LD A,255
LD (122),A
OR A
SCF
RET''')

# ---- MLTU2: (A P+1 P) = (A ~P) * Q (entry -2 sets Q = X first). Leaves X = Q-P-1 and Y = |255-P-Q|,
# the 6502's last TAX/TAY, and the carry of the final ADC #0.
O('M',0x7E8E,0x7F10,f'''LD L,A
LD A,C
LD (121),A
LD A,L
LM_7E90:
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
O('M',0x7DD7,0x7DFC,'''AND 127
LM_7DD9:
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
for _a in (0x2974,0x2977,0x2F21,0x2A7A): refs['M'].add(_a)
O('M',0x2A19,0x2A7A,'''LD HL,(LM_2A7A)
LD A,(LM_2A7A+2)
OR H
OR L
RET Z
PUSH IX
LD IX,LM_2A7A+2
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
LD HL,LM_2974
ADD HL,DE
OR (HL)
CALL LM_297C
POP AF
SRL A
SRL A
CALL LM_297C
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
LD HL,LM_2977
ADD HL,DE
XOR (HL)
CALL LM_297C
zso3:
DEC IX
DEC E
JP P,zso8
POP IX
RET''')

# ---- H_VSYNC (each vsync interrupt): the frame flip bookkeeping, then GFRONT bit 0 into ACCCON bit 0
# (zaccv only: the X bit, the one that pages memory, does not change, so zacc_go would not OUT).
for _a in range(0x22B6,0x22BB): refs['M'].add(_a)
O('M',0x2647,0x267B,'''LD A,(LM_22B8)
OR A
JR NZ,zhvf
zhv3:
LD (LM_22BA),A
zhv0:
LD A,(LM_22B6)
OR A
JP M,zhv1
LD A,1
LD (LM_22B7),A
LD HL,zaccv
SET 0,(HL)
RET
zhvf:
LD A,(LM_22BA)
OR A
LD A,0
JR NZ,zhv3
LD A,(LM_22B9)
LD (LM_22B7),A
XOR A
LD (LM_22B8),A
DEC A
LD (LM_22BA),A
JR zhv0
zhv1:
LD HL,zaccv
LD A,(LM_22B7)
RRA
JR NC,zhv2
SET 0,(HL)
RET
zhv2:
RES 0,(HL)
RET''')

# ---- MAL3e's first test: INWK+31 AND &A0 OR INWK+1 OR INWK+4 OR INWK+7, non-zero -> MA65 (JMP MA26).
# The 6502 AND/ORA keep the carry: F rides in AF' (both exits restore it; LDA follows each).
O('M',0x316D,0x3179,'''EX AF,AF'
LD A,(187)
AND 160
LD HL,157
OR (HL)
LD L,160
OR (HL)
LD L,163
OR (HL)
JR Z,zmal3x
EX AF,AF'
JP LM_3218
zmal3x:
EX AF,AF\'''')

# ---- M%: the roll and pitch from the joystick, between the cntr calls. ALP2/ALP2+1, BET2+1/BET2 are
# the signs; ALP1 = |X EOR &80| / 4 (/8 below 8), BET1 = (|..| + 4 + C) / 16 (/32 below 3): the 6502's
# final carry (CMP's, or LSR's bit 0) is rebuilt on each path; the pitch ADC #4 takes cntr's carry.
# (the roll and pitch code moved into the whole-M% override in 43_logic4.py)
# ---- BPRNT tt36/tt37 (M:3E43-3E71): ROL K/S, K += XX15 (5 bytes), Y=0, then XX15 = K - 10^10
# unrolled.  TENS (&3DEB = 48 76 E8 00, never written) folded into immediates; BC=&004D is the
# XX15 pointer (B stays 0), then C is set to the 6502's X (&FF on the BCC exit, 3 on fall-through).
O('M',0x7454,0x7483,'''LD HL,86
RL (HL)
LD L,123
RL (HL)
LD DE,77
LD L,89
LD A,(DE)
ADD A,(HL)
LD (HL),A
DEC L
DEC E
LD A,(DE)
ADC A,(HL)
LD (HL),A
DEC L
DEC E
LD A,(DE)
ADC A,(HL)
LD (HL),A
DEC L
DEC E
LD A,(DE)
ADC A,(HL)
LD (HL),A
LD E,78
LD L,123
LD A,(DE)
ADC A,(HL)
LD (HL),A
LD E,0
LM_746C:
LD HL,89
LD BC,77
LD A,(HL)
LD (BC),A
DEC L
DEC C
LD A,(HL)
SUB 232
LD (BC),A
DEC L
DEC C
LD A,(HL)
SBC A,118
LD (BC),A
DEC L
DEC C
LD A,(HL)
SBC A,72
LD (BC),A
LD A,(123)
SBC A,23
LD (78),A
LD C,255
CCF
JR NC,LM_7492
LD C,3''')

