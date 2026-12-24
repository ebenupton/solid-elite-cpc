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
O('M',0x345B,0x3523,'')       # MALW: in line in MA21 below
def _mwtail(k,neg):
    # the tests after MALW, PLUT, HITCH's z_sign exit, LL9, MA15/MAC1/MA27; k: label suffix, neg: TYPE < 0
    # (size) the TYPE < 0 copy shares the other's rare exits (zmw_r/3e/scan/15, never run in the gate): it sits
    # right after them (JR range), zmw_neg's copy loops after it
    e='' if neg else k
    # (speed, parity round) TYPE < 0: no close-object test (INWK+31 AND &A0 OR the three high bytes = 0 -> M:3179):
    # that path's two tests send TYPE < 0 to MA65 = MA26, which is the NEWB test below either way (-20 NOPs a
    # planet or sun)
    t=f"""zmw_done{k}:
LD B,0
LD DE,255
"""+("""LD HL,192
""" if neg else f"""LD A,(187)
AND 0xA0
LD HL,157
OR (HL)
LD L,160
OR (HL)
LD L,163
OR (HL)
JR Z,zmw_3e{e}
LD L,192
""")+f"""BIT 7,(HL)
JR NZ,zmw_scan{e}
LD A,(0x877)
LD C,A
LD L,129
OR (HL)
JR NZ,zmw_qv{k}
zmw_hit{k}:
LD A,(164)
OR A
JR NZ,zmw_ll9{k}
{'JP zmw_hc' if neg else 'zmw_hc:'}
{'' if neg else '@C LM_7A09'+chr(10)+'@J NC LM_328F'+chr(10)+'@J LM_322B'}
zmw_qv{k}:
LD A,(HL)
OR A
JR NZ,zmw_15{e}
@C LB4_B901
JR zmw_hit{k}
zmw_ll9{k}:
{'LD A,(133)'+chr(10)+'LD C,A'+chr(10)+'@C LB4_9C99' if neg else '@C LB4_AB77'}
LD HL,187
LD A,(HL)
BIT 7,A
JR NZ,zmw_r{e}
"""
    if not neg:
        # zmw_far / zmw_t: also MA15's (43_logic4 M:3292, nz15m / nz15t: H = 0, A = INWK+31 there too)
        t+=f"""zmw_far{k}:
LD A,224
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
    t+=f"""zmw_t{k}:
LD IX,(56)
LD (IX+31),A
LD E,31
LD L,125
INC (HL)
LD C,(HL)
EX AF,AF'
LD A,C
JP zm1_c
"""
    if not neg: t+=f"""zmw_r{k}:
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
LD L,156
JR zmw_shp
; (speed, parity round) zmw_sh0: MAL2e's exit for a ship with no energy bomb going off (TYPE >= 0 there): no TYPE test
; after MVEIT (8 NOPs a ship)
zmw_sh0:
@C LB4_B59D
EX AF,AF'
LD DE,(56)
LD HL,156
zmw_shp:
{_LDI37}{_mwtail('',False)}{_mwtail('n',True)}zmw_neg:
LD A,(187)
AND 0xA0
JR Z,zmw_n0
LD L,156
LD BC,37
LDIR
JR zmw_donen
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
zmw_pl2:
{_LDI(27)}INC DE
INC DE
LD L,185
{_LDI(3)}JP zmw_donen""")
# ---- MAL1 + MALC as one unit: XSAV = X, TYPE = FRIN(X) (empty -> SUNSC with the entry carry, which reaches
# DORND), INF = UNIV(X) (= K% + malct(X) for slots 0-5, the UNIV table for the rest), INWK = (INF) by LDI. The
# 6502 leaves carry clear after MALC (TXA : ASL A) and MVEIT's planet/sun path does not read it; the ships go
# through MAL2e's ASL A. Exits as MALC: X kept, Y = &FF (or 2*TYPE at MAL2e's XX0 lookup, which sets it).
# The copy: POP HL / LD (nn),HL from INF with interrupts off (8 NOPs for 2 bytes; the last POP reads one byte
# past the slot). TYPE's sign (OR A) rides in S through ADD HL,BC, RLCA/RRCA and the POPs (none of them writes S) to the JP M.
# zm1_c: MA27's entry (XSAV already incremented there, A = X, F in AF').
_MALCPOP=''.join(f'POP HL\nLD ({156+2*k}),HL\n' for k in range(18))
# (speed, parity round) TYPE < 0 (zm1_ng): the sun (TYPE bit 0, slot 1) outside TIDY's iteration ((MCNT EOR XSAV) AND 15 <> 0)
# and with byte 31's bits 7 and 5 clear (E = 1 through the full copy: POP HL leaves E) goes from zm1_neg straight to
# MV40 and back to MALW's nine bytes (zmw_neg's tests are the same three).  The copy in is the full one: a partial copy
# (bytes 0-9, 12-13, 26-36: 9ebf72b, then with 12-13 for INWK+13 at &A9) left the planet's vectors in INWK+10..25, which
# the sessions show live at the snapshot after the sun's pass (cov dm7, dn1, dm4, dd1, dj1: INWK+10..21 differ; screens
# identical; neither gate shows it).
SPOK.append((0x0400,0x420))   # MALC's POP copy reads the ship slots (K% &0400-&07FF, +1 past the last) with SP there
for _k in range(4): SPOK.append((f'mzAT{_k}',256))   # STARS1 fills an alpha's product table by PUSH, interrupts off
O('M',0x3113,0x3122,f'''EX AF,AF'
LD A,C
LD (125),A
LD (zm1_sp+1),SP
zm1_c:
ADD A,0x41
LD L,A
LD H,8
LD A,(HL)
OR A
JR Z,zm1_sun
LD (133),A
JP M,zm1_ng
zm1_sh:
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
JP zm1_inf
zm1_neg:
; (speed, parity round) the planet (TYPE bit 0 clear) with INWK+31 AND &A0 = 0 outside TIDY's iteration: straight to MV40
; (MVEIT's head tests the same three things) and back to MALW's planet copy (zmw_neg's tests again: MVEIT does not
; change them)
LD A,(133)
RRA
JR C,zm1_sg
LD DE,255
LD A,(0xBB)
AND 0xA0
JR NZ,zm1_gen
LD A,(132)
XOR C
AND 15
JR Z,zm1_gen
@C bzmv40
EX AF,AF'
LD DE,(56)
LD HL,156
JP zmw_pl2
zm1_sg:
DEC E
LD DE,255
JR Z,zm1_sf
zm1_gen:
@C LB4_B59D
EX AF,AF'
LD DE,(56)
LD HL,133
JP zmw_neg
zm1_pl:
LD E,0
OR 0x80
JP zm1_sh
zm1_ng:
RRA
JR C,zm1_sn
; the planet in slot 0: INF = K% without the table (S set for zm1_sp's JP M)
INC C
DEC C
JR NZ,zm1_pl
LD HL,0x0400
OR 0x80
JP zm1_inf
zm1_sn:
LD A,C
DEC A
JR NZ,zm1_pl
LD A,(132)
LD HL,125
XOR (HL)
AND 15
JR Z,zm1_pl
LD A,(0x0444)
AND 0xA0
JR NZ,zm1_pl
LD HL,0x0425
LD E,1
OR 0x80
JP zm1_inf
; this sun goes straight to MV40 (MVEIT's head would test INWK+31 AND &A0 = 0, TIDY's iteration and TYPE < 0 again:
; all three known here) and, back from it, to MALW's nine bytes
zm1_sf:
@C bzmv40
EX AF,AF'
LD DE,0x0425
LD HL,156
{_LDI(9)}JP zmw_donen''')
O('M',0x3523,0x35F6,'')        # MALC: in line in MAL1 above (its only caller)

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
OR A
@J P zmw_sh0''')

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
LD L,12
ADD A,(HL)
LD C,A
LD A,(123)
LD L,6
ADC A,(HL)
LD L,124
OR (HL)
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
LD L,122
SUB (HL)
LD C,A
LD A,D
LD D,0
LD L,123
SBC A,(HL)
LD L,124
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
LD (12),A
LD (6),A
LD (124),A
LD A,(122)
LD C,A
LD A,(123)
OR A
RET P
AND 127
JR Z,LM_7F8A
LD A,(123)
OR A
RET''')

# ---- tail of the 7EA4 routine (TAX..RTS of DVL3 divide-by-96): (size) T = sign not stored (dead), T1 = 7-bit quotient built in C
# (inverted: RL C takes the Z80 CP borrow = NOT the 6502 carry; CPL at the end). Unrolled x8; the last
# step needs no subtraction (A is discarded). Exit: A = T1 OR T, Z80 carry = 0 as before; C/H/L dead.
O('M',0x7FE3,0x7FFD,'''LD L,A
AND 128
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

# ---- FMLTU: A = alogh[log(A)+log(Q)]. Exits keep X ((size) the 6502's P = X is not made: dead). Entry carry survives both zero exits, so the
# zero tests use INC/DEC. The FMLA operand slot is gone: the second log lookup is direct.
O('M',0x7E67,0x7E8E,'''LD L,A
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

# (LL38, B4:A845, has no caller in the port: 99_dead.py)

# ---- MVT3: K(1-3) += INWK,X (sign-magnitude). AND/ORA keep the 6502 carry, so bit 7 is set with
# RES/SET, which leave flags alone (T's bit tested by BIT 7,(HL)). Z80 carry is a borrow on the subtract path, hence
# the CCFs.  The sign test goes through RLA (the DEC Ls change S; the add path's clear carry is the 6502's CLC).
# (size) the add and the subtract's low two bytes as loops, DE -> K+1 (Y kept by PUSH/POP DE): not in
# the gate (the docking computer and the mis-jump; ~40K calls in session kc2).
O('M',0x3DD2,0x3E2E,'''PUSH DE
LD A,C
ADD A,156
LD L,A
LD H,0
LD DE,87
LD A,(89)
LD (123),A
AND 128
LD (124),A
INC L
INC L
XOR (HL)
DEC L
DEC L
RLA
JR C,zmv13
LD B,3
zmv1:
LD A,(DE)
ADC A,(HL)
LD (DE),A
INC E
INC L
DJNZ zmv1
RES 7,A
JR zmv4
zmv13:
LD A,(123)
AND 127
LD (123),A
LD B,2
zmv2:
LD A,(HL)
EX DE,HL
SBC A,(HL)
LD (HL),A
EX DE,HL
INC E
INC L
DJNZ zmv2
LD A,(HL)
RES 7,A
LD HL,123
SBC A,(HL)
SET 7,A
LD L,124
BIT 7,(HL)
JR Z,zmv3
RES 7,A
zmv3:
LD (89),A
CCF
JR C,zmv5
LD L,87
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
CCF
zmv4:
LD HL,124
BIT 7,(HL)
JR Z,zmv6
SET 7,A
zmv6:
LD (89),A
zmv5:
POP DE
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
# IX = &0C00+y (IXL = y, the loop count; tables 21 apart: SX -96, SXL -75, SY -54, SYL -33, SZ -12, SZL +9),
# IY = R_SS+y (R_SX at +21).
# The X chain runs in the main registers, the Y chain in the shadow set: Y' (S R) in DE', then YY in DE',
# X' X'' in DE, X''' in HL.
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
# OR ZZ >= 80 (Y1 = SY+1, ZZ = SZ+1; YY+1, the killed star's, is dead).
# (size) No GFORCE exit: STARS1 runs only from STARS with QQ11 = 0 (MA66 and its two port copies test it), and
# GFORCE is non-zero only inside HFS1 (set &FF, drawn, cleared), which never reaches STARS, so record mode always
# holds here: the QQ11 OR GFORCE test, its set-up (mzs_g1: lz_c1 patched into JP lz_fb) and lz_fb / lz_qq are gone.
# The 6502's slow tail (stld..KILL1, M 3B69-3C5B: GFORCE / PIX1 path, reached only from STL1's GFORCE exit) and
# its loop back into STL1 (LM_39AF) are gone with it: M 3B69-3C6D is one empty override below.
# Table pages: at lz_st2 the main H is HIGH mzqc (= HIGH mzTL - 1: the X MAC's INC H); the Y MAC sets its own.
# (parity) The roll's two products m*alpha (m <= 127, alpha <= 31) come from the alpha's own table (mzAT0-3: 128
# words, lo at 2m), one LD/ADD pair a byte instead of two quarter-square lookups: four tables, slot alpha AND 3 (the
# roll jitters between neighbours: 0.15 fills an iteration in the gate, against 0.6 changes), filled by PUSH with
# interrupts off in four windows of 32 words (SPOK).  The pitch term 2*hi(m*beta)^2 is 0, 2, 8 or 18 for beta <= 8:
# thresholds on 2m (mz_t, mz_t2, mz_t3), no product; beta >= 9 takes the general one (mz6g).  x = -0 after the pitch
# (the 6502 makes it +0 when the term is +0) is not tested on the way: the private mzXS has 0 at &80, so it leaves
# by the x kill, where lz_kx puts it right.  x = &8000 is +0 only after a +0 term: a positive x that a nonzero term
# carries into bit 15 (&7Fxx + term = &8000; the 6502's stlp ADC / add1 make the same -0) stays -0, so lz_kx makes
# it +0 only when 2m (m = |y_hi| after the roll, D' there) is below mz_t's threshold: the same test as mz6's.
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
# (HAZEL &DB00/&DC00, the same products, are not emitted: MV40 and czv4 (50_b4) read mzTL, below)
# the stardust's own copies (after mzqc, page aligned): the HAZEL tables are shared with B4 code (50_b4 _TLB),
# which would make them fixed data
_TL='HIGH mzTL'
_XS='HIGH LX_0500'
def _db(b): return ''.join('DB '+','.join(str(x) for x in b[i:i+32])+chr(10) for i in range(0,len(b),32))
# the private mzYS: off = &FE (HAZEL's 0), kill = &FF, so one CP &C0 tests both (valid y is 1..191)
_mzys=bytes(0xFE if _v==0 else _v for _v in _hz[0xDE00-0xC000:0xDF00-0xC000])
# mzXS (LX_0500) and mzYS (+256): a page-aligned XDATA chunk (the link fills its pad; it was an ALIGN 256 in the code)
# (the private mzXS: entry &80, x_hi = -0, is 0 like a kill: lz_kx tells them apart and makes x = -0 the +0 the 6502's
# add of a +0 pitch term leaves, so the hot path has no test for it; a -0 made by a nonzero term's carry stays)
_mzxs=bytearray(_hz[0xDD00-0xC000:0xDE00-0xC000]); assert _mzxs[0x80]==0x80; _mzxs[0x80]=0
XDATA.append((0x0500,['LX_0500:']+['  '+l for l in (_db(_mzxs)+_db(_mzys)).split(chr(10)) if l],False))
# mzqc (the divide cache, run-time) and mzTL (the products, read by MV40/czv4 in B4 too): one page-aligned fixed
# data chunk, seen from every segment, so HAZEL &DB00/&DC00 (the same products) need not be emitted
XDATA.append((0xBC00,['mzqc:',' DS 256,0','mzTL:']+['  '+l for l in _db(_hz[0xDB00-0xC000:0xDD00-0xC000]).split(chr(10)) if l],False))   # (no LX_ label: no users, so fixed data)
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
def _atl(t,sub):
    # DE (+/-)= m*alpha from the alpha's own product table (mzAT0-3: one page an alpha, lo at 2m, hi at 2m+1; H = its
    # page, set by _rot), A = 2m.  After it S = bit 7 of D and A = D, as _accs.
    o1,o2=('SUB (HL)','SBC A,(HL)') if sub else ('ADD A,(HL)','ADC A,(HL)')
    return f'''LD L,A
LD A,E
{o1}
LD E,A
INC L
LD A,D
{o2}
LD D,A'''
def _rot(t,src,s,done,zh=''):
    # sign-magnitude DE (+) (sign src^s, |src|*a), A = src: MLSA's same-sign raw add (sign re-set), MU8's
    # opposite-sign magnitude subtract (larger's sign, the term's on a tie); |src| = 0 adds +0
    # dispatch on the term's sign (the carry of src + src, which leaves A = 2m, the table index; {s}j is JP C or
    # JP NC by the roll's sign) then D's sign; after _atl, S = bit 7 of D and A = D.
    # (parity) m = 0 (the 6502 adds +0: only -0 becomes +0) has no test on the way in: with the table's 0 the same-sign
    # add of a positive D and the subtract from a negative D give that by themselves, the add to a negative D tests
    # A (t+'n'), and the subtract from a positive D meets it only at a zero result (t+'y': L = 1).
    # The q block is last and FALLS THROUGH: every caller must place the {done} label right after _rot.
    return f'''{t}h:
LD H,HIGH mzAT0
ADD A,A
{s}j:
JP C,{t}o
BIT 7,D
JR NZ,{t}m
{_atl(t+'p',False)}
JR {done}
{t}z:
{zh}LD A,D
CP 0x80
JR NZ,{done}
LD A,E
OR A
JR NZ,{done}
LD D,A
JR {done}
{t}o:
BIT 7,D
JR NZ,{t}n
{_atl(t+'r',True)}
JR Z,{t}y
JP P,{done}
{t}f:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
OR 0x80
LD D,A
JR {done}
{t}y:
LD A,E
OR A
JR NZ,{done}
DEC L
JR Z,{done}
LD D,0x80
JR {done}
{t}m:
{_atl(t+'s',True)}
ADD A,A
JR NC,{t}g
OR E
JR NZ,{done}
{t}g:
XOR A
SUB E
LD E,A
SBC A,A
SUB D
AND 0x7F
LD D,A
JR {done}
{t}n:
OR A
JR Z,{t}z
{_atl(t+'q',False)}
SET 7,D'''
refs['M'].add(0x22BE)
_thr=[255,255]+[min(255,2*-(-256//_b)) for _b in range(2,32)]
# the pitch term 2*hi(m*beta)^2 by thresholds on 2m (beta <= 8: hi <= 3, so the term is 0, 2, 8 or 18): mz_t (hi >= 1),
# mz_t2 (hi >= 2), mz_t3 (hi >= 3); 255 = never (2m <= 254).  beta >= 9 takes the general product (mz6g).
_thr2=[255,255]+[min(255,2*-(-512//_b)) for _b in range(2,32)]
_thr3=[255,255]+[min(255,2*-(-768//_b)) for _b in range(2,32)]
_body=f'''lz_body:
LD L,(IX-12)
LD H,HIGH mzqc
LD B,(HL)
SRL B
JR Z,lz_qm
CCF
lz_q2:
LD A,(IX+9)
lz_d4l:
SBC A,0
LD (IX+9),A
LD A,L
lz_d4h:
SBC A,0
LD (IX-12),A
EX AF,AF'
lz_st2:
LD A,B
EXX
LD B,A
LD A,(IX-54)
LD D,A
AND 127
LD C,A
ADD A,B
LD L,A
LD H,{_TL}
LD A,(IX-33)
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
LD A,(IX-96)
LD D,A
AND 127
LD C,A
ADD A,B
LD L,A
INC H
LD A,(IX-75)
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
{_rot('mz4','C','mz_s1','mz4d')}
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
mz6d:
LD (IX-96),D
LD (IX-75),E
lz_c1:
EXX
lz_b1:
BIT 7,D
JP Z,lz_o8
LD A,D
lz_b2:
ADD A,0x80
lz_b3:
OR 0x80
LD (IX-33),E
lz_8d:
EXX
LD C,A
LD L,D
LD H,{_XS}
LD A,(HL)
OR A
JR Z,lz_ksx
lz_8e:
LD E,A
LD (IX-54),C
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
LD L,A
LD H,0x11
LD (HL),B
DEC IYL
DEC IXL
JP NZ,lz_body'''
_exit='''JR lz_xx
mz6t:
mz_t2:
CP 0
JP NC,mz6u
BIT 7,D
JP NZ,mz6m
INC DE
INC DE
JP mz6d
mz6gr:
JP mz6g
lz_kst:
JP lz_ks
lz_ksx:
JP lz_kx
lz_kct:
JP lz_kc
lz_yr:
INC A
JR Z,lz_kst
EX AF,AF'
CP 16
JR C,lz_kct
lz_off:
LD (IY+0),0
DEC IYL
DEC IXL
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
JR mz_a0r
lz_kx:
LD A,L
ADD A,A
JP NZ,lz_ks
LD A,E
OR A
JR NZ,lz_kxn
LD A,(mz_t+1)
LD L,A
EXX
LD A,D
EXX
ADD A,A
CP L
JR NC,lz_kxn
LD (IX-96),E
lz_kxn:
LD A,0x80
JP lz_8e
mz6n:
SCF
SBC HL,DE
INC HL
JP PO,mz6h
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
JP mz6h
mz6g:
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
JP mz6h
mz6u:
mz_t3:
CP 0
LD HL,8
JR C,mz6v
LD HL,18
mz6v:
EX DE,HL
BIT 7,H
JR NZ,mz6n
ADD HL,DE
JP mz6h
mz6m:
EX DE,HL
LD DE,2
JR mz6n
mz6h:
EX DE,HL
JP mz6d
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
LD (IX-54),A
LD C,A
LD A,L
RLA
LD L,A
EX DE,HL
ADC HL,DE
LD A,H
SET 3,A
LD (IX-96),A
LD B,A
LD A,L
RLA
LD L,A
EX DE,HL
ADC HL,DE
LD A,H
OR 0x90
LD (IX-12),A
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
LD L,C
LD H,HIGH(LX_0500+256)
LD A,(HL)
CP 0xC0
JR NC,lz_poff
LD (IY+21),E
LD C,A
LD A,IXL
LD L,A
LD H,0x11
LD (HL),C
LD (IY+0),B
DEC IYL
DEC IXL
JP NZ,lz_body
JP lz_xx
lz_poff:
JP lz_off
lz_dvs:
LD A,C
CP 64
JR NC,lz_vr
ADD A,A
LD L,A
LD H,HIGH mzdc
LD A,(HL)
OR A
JR Z,lz_vm
LD B,A
INC L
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
INC L
LD (HL),A
JR lz_vz
lz_vr:
CALL lz_vd
lz_vz:
LD A,(IX+9)
LD HL,118
SBC A,(HL)
LD (IX+9),A
LD A,C
INC L
SBC A,(HL)
LD (IX-12),A
EX AF,AF'
LD H,HIGH mzqc
LD A,B
CP 64
JP C,lz_st2
LD A,(IX-54)
AND 127
CALL zm3h
LD D,(IX-54)
LD E,(IX-33)
ADD HL,DE
PUSH HL
LD A,(IX-96)
AND 127
CALL zm3h
LD D,(IX-96)
LD E,(IX-75)
ADD HL,DE
EX DE,HL
EXX
POP DE
EXX
JP lz_st4
lz_o8b:
XOR A
SUB E
LD (IX-33),A
lz_b6:
LD A,0
SBC A,D
lz_b7:
XOR 0x80
JP lz_8d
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
JR lz_o8t
lz_o8f:
LD A,D
lz_bf:
SUB 1
lz_bj:
JP C,lz_o8
INC A
lz_o8t:
LD (IX-33),E
EXX
LD C,A
LD L,D
LD H,{_XS}
LD A,(HL)
OR A
JR Z,lz_ksx
LD E,A
LD (IX-54),C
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
LD L,A
LD H,0x11
LD (HL),B
DEC IYL
DEC IXL
JP NZ,lz_body
JR lz_xx
lz_z8:
LD A,D
JR lz_o8t
mzthr:
DB {','.join(map(str,_thr+_thr2+_thr3))}
 ASSERT HIGH(mzqc)+1==HIGH(mzTL)
mzs_bc:
LD (mzl_b+1),A
AND 31
LD (lzm5s+1),A
LD E,A
ADD A,A
LD (mz6b+1),A
LD D,0
LD HL,mzthr
ADD HL,DE
LD A,(HL)
LD (mz_t+1),A
LD A,L
ADD A,32
LD L,A
JR NC,mzs_b3
INC H
mzs_b3:
LD A,(HL)
LD (mz_t2+1),A
LD A,L
ADD A,32
LD L,A
JR NC,mzs_b4
INC H
mzs_b4:
LD A,(HL)
LD (mz_t3+1),A
LD A,E
CP 9
JR C,mzs_b5
LD HL,0x18+256*(mz6gr-mz6t-2)
LD (mz6t),HL
JR mzs_b6
mzs_b5:
LD A,0xFE
LD (mz6t),A
mzs_b6:
LD HL,0x8778
LD A,E
OR A
JR NZ,mzs_b2
LD HL,0x18+256*((mz6k-mz6-2)&255)
mzs_b2:
LD (mz6),HL
LD A,(66)
LD HL,mzl_e+1
CP (HL)
JP Z,mzs_e1
mzs_ec:
LD (mzl_e+1),A
LD (lz_b6+1),A
LD (lz_b9+1),A
XOR 128
LD C,A
LD (lz_b4+1),A
AND 128
LD (lz_b5+1),A
LD (lz_b7+1),A
LD (lz_b10+1),A
LD (lz_b3+1),A
LD A,C
AND 127
JR Z,mzs_cz
INC A
LD (lz_bf+1),A
LD HL,0x7ACB
LD (lz_b1),HL
LD A,C
ADD A,A
SBC A,A
LD B,A
AND 8
XOR 0xC2
LD (lz_b1+2),A
LD A,B
AND 0x28
XOR 0xF2
LD (lz_bj),A
LD HL,lz_o8f
LD (lz_b1+3),HL
LD A,0x7A
LD (lz_b1+5),A
LD H,C
LD L,0xC6
LD (lz_b2),HL
JP mzs_e1
mzs_cz:
LD HL,0x877A
LD (lz_b1),HL
LD HL,0xC2B3
LD (lz_b1+2),HL
LD HL,lz_z8
LD (lz_b1+4),HL
LD HL,0x00E6
LD (lz_b2),HL
JP mzs_e1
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
LD HL,lz_tw+1
LD (mzzk+1),HL
RET
lz_vd:
LD A,C
LD (121),A
PUSH BC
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
mzAT0_a:
ALIGN 256,0
mzAT0:
DS 256,0
RET
mzAT1_a:
ALIGN 256,0
mzAT1:
DS 256,0
RET
mzAT2_a:
ALIGN 256,0
mzAT2:
DS 256,0
RET
mzAT3_a:
ALIGN 256,0
mzAT3:
DS 256,0
; (R7, size) the DVID4 cache: 64 two-byte entries (it was 4 bytes apart, the odd pairs never used); (parity) page
; aligned, after the last alpha table, so lz_dvs indexes it by L alone
mzdc:
DS 128,0
 ASSERT LOW(mzdc)==0
; the alpha slots' tags and pages, in the same page (L = 128 + 4 + slot, RES 2,L for the tag)
mzatg:
DB 0,0,0,0
mzatp:
DB HIGH mzAT0,HIGH mzAT1,HIGH mzAT2,HIGH mzAT3
 ASSERT LOW(mzatp)==132
'''
# BETA = +-0 (lz_c1 patched by STARS1: ADD A,A : OR E : JP NZ,lz_z8): YY - BETA*256 is YY, but for |YY| = 0, which
# takes the term's sign (MU8's tie): AND 0 : OR t in lz_b2/lz_b3.  lz_z8 is LD A,D : JR lz_o8t.
# (R7, size) lz_o8t's block (lz_o8b..lz_o8t) sits right after _exit so its exits reach lz_yr / lz_kst / lz_kct by JR
# (its own copies of them are gone: identical code); lz_z8 was a whole copy of lz_o8t (+3 NOPs a star there, ~2/iter);
# lz_pr's two screen-x cases share one tail (NEG : ADD A,&60 is CPL : ADD A,&61), lz_poff jumps to lz_yr's lz_off.
_o8=_rare[_rare.index('lz_o8b:'):_rare.index('mzthr:')]
_rare=_rare.replace(_o8,'')
# lz_qm (a mzqc miss) takes stlx's DVID4 path when DELTA >= z, as the 6502's CMP Q : BCS stl_dvs: lz_dl holds DELTA
# itself (LD A,DELTA : CP L : JP NC). It held DELTA+1 for a CP, which wraps at DELTA = 255: the speed DEC (KY1 held
# at DELTA 0, as in the death loop, where DEATH zeroes DELTA) wraps the same way on the BBC, which then always divides
# (stlk's BRA), while the port took the log path (session s00036 iter 3051: one star killed too many). lz_lg reads z
# from C (LD L,C, patched in as 0x2669).
# (parity) pxpat (LM_2FA4, 45_hot) is called only when its stores are not already QQ11 = 0's: they are written by pxpat
# alone and always together (LM_283B = &21 with LM_285F = &21 and LB4_8929 = RET, or &C3 with &C3 and NOP), and
# STARS1 runs with QQ11 = 0 only, so LM_283B = &21 means the call would store what is there.
O('M',0x392C,0x3B69,f'''LM_393D:
LD A,(LM_283B)
CP 0x21
CALL NZ,LM_2FA4
LD A,(117)
mzl_d:
CP 0xFF
JR Z,lz_z2
LD (mzl_d+1),A
CALL lz_clr
LD HL,mzdc
LD B,64
lz_dcl:
LD (HL),C
INC L
INC L
DJNZ lz_dcl
LD C,A
LD (lz_dl+1),A
INC A
LD (lz_tw+1),A
LD (mzzc+1),A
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
mzzk:
LD A,(lz_tw+1)
mzzc:
CP 0
CALL NZ,lz_clr
lz_z3:
LD HL,(118)
LD A,L
CPL
LD (lz_d4l+1),A
LD A,H
CPL
LD (lz_d4h+1),A{(_body:=_body.replace('CCF'+chr(10)+'lz_q2:'+chr(10)+'LD A,(IX+9)'+chr(10)+'lz_d4l:'+chr(10)+'SBC A,0','lz_q2:'+chr(10)+'LD A,(IX+9)'+chr(10)+'lz_d4l:'+chr(10)+'ADC A,0xFF',1).replace('lz_d4h:'+chr(10)+'SBC A,0','lz_d4h:'+chr(10)+'ADC A,0xFF',1))[:0]}{'' if _body.count('ADC A,0xFF')==2 and 'CCF' not in _body else 1/0}
LD A,(71)
AND 31
mzl_a:
CP 0xFF
JP Z,mzs_a2
LD C,A
LD A,(mzl_a+1)
OR A
LD A,C
LD (mzl_a+1),A
JR NZ,mzs_an
LD HL,0xD97A
LD (lz_st4),HL
LD A,0x4F
LD (lz_st4+2),A
LD A,C
mzs_an:
OR A
JP Z,mzs_a0
AND 3
OR LOW mzatp
LD L,A
LD H,HIGH mzatp
LD A,(HL)
LD (mz4h+1),A
LD (mz5h+1),A
LD B,A
RES 2,L
LD A,(HL)
CP C
JP Z,mzs_a2
LD (HL),C
LD A,C
NEG
LD E,A
LD D,0xFF
LD H,C
LD L,0
SRL H
RR L
ADD HL,DE
LD A,B
INC A
LD (mzs_w+2),A
XOR A
LD (mzs_w+1),A
LD (mzs_r+1),SP
LD A,4
mzs_w0:
DI
mzs_w:
LD SP,0
LD B,4
mzs_ab:
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
PUSH HL
ADD HL,DE
DJNZ mzs_ab
LD (mzs_w+1),SP
mzs_r:
LD SP,0
EI
DEC A
JR NZ,mzs_w0
JR mzs_a2
mzs_a0:
LD HL,0xC3+(LOW(mz_a0)<<8)
LD (lz_st4),HL
LD A,HIGH(mz_a0)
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
XOR 0xDA
LD (mz_s1j),A
LD A,L
LD (mz_s2a+1),A
ADD A,A
SBC A,A
AND 8
XOR 0xDA
LD (mz_s2j),A
mzs_s1:
LD HL,(66)
LD A,H
mzl_b:
CP 0xFF
JP NZ,mzs_bc
LD A,L
mzl_e:
CP 0xFF
JP NZ,mzs_ec
mzs_e1:
LD A,(227)
LD (0x1100),A
LD E,A
LD D,0
LD IX,0x0C00
ADD IX,DE
LD IY,0x0FD0
ADD IY,DE
JR lz_body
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
LD (mzzk+1),HL
RRA
LD B,A
LD H,HIGH mzqc
JR lz_q2
lz_ff:
LD A,255
JR lz_r
lz_r0:
XOR A
JR lz_r
{_body}
{_exit}
{_o8}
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

# ---- MU5 (K(0 1) = K(2 3) = 0; the compiled code before it falls in) and zm3h (HL = A*B, any A+B; the stardust's rare
# path). MULT3 (7CC2) has no caller in the port: its native body (three inline quarter-square products) is gone.
O('M',0x7CB2,0x7D88,f'''zm3h:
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
# Q = X and (T1 P) = the second term as the 6502 leaves them (used as temporaries here); (size) not K(1 0) = a',
# (S R) = b - |b|/512, nor T (ADD's fallback sign): dead (every session's live masks have them dead at each snapshot,
# and MVEIT's tail / the hangar's LL9 write them before any read).
def _mvsadd(t):
    # HL (+) DE, A bit 7 = term sign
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
JR {t}d
{t}n:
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
{t}d:'''
# One body for ships and the planet (MVS5's only caller is HAL5, the hangar: no gate iteration runs it), for size:
# lzvs and lzvb test TYPE bit 7 themselves (planet: terms |v|/32 and base |v|/4096, upstream's half steps,
# b4c11a0/deb6a50; else |v|/16 and |v|/512), and both ADDs share lzvadd.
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
LD H,(IY+1)
LD L,(IY+0)
CALL lzvs
LD C,A
LD A,H
LD (12),A
LD A,(146)
XOR B
CPL
AND 128
OR C
LD (6),A
LD H,(IX+1)
LD L,(IX+0)
CALL lzvs
LD D,A
LD E,H
LD A,(146)
XOR B
AND 128
LD C,A
LD H,(IY+1)
LD L,(IY+0)
CALL lzvb
LD A,C
CALL lzvadd
LD (IY+0),L
LD (IY+1),H
LD H,(IX+1)
LD L,(IX+0)
CALL lzvb
LD A,(12)
LD E,A
LD A,(6)
LD C,A
AND 127
LD D,A
LD A,C
CALL lzvadd
LD (IX+0),L
LD (IX+1),H
LD A,(121)
LD C,A
LD A,IXL
SUB 156
LD B,0
LD D,B
RET
lzvs:
LD B,H
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,(0x85)
OR A
LD A,B
RES 7,A
JP P,lzvsh
SRL A
JR lzvs1
lzvsh:
ADD HL,HL
lzvs1:
SRL A
SRL A
SRL A
SRL A
RET
lzvb:
LD A,(0x85)
OR A
LD A,H
RES 7,A
JP P,lzvb1
SRL A
SRL A
lzvb1:
SRL A
LD B,A
LD A,L
SUB B
LD L,A
RET NC
DEC H
RET
lzvadd:
{_mvsadd('lzva')}
RET''')

O('M',0x3B69,0x3C6D)            # stld..KILL1, mlbz mlbr mlbk stlb, mlqr: reached only from the 6502 STL1 (native here)
# ---- STARS (the view dispatch): as compiled (X = VIEW-1 for STARS2, carry kept), and the side views clear R_STARPLOT's
# no-clip flag at &1100 (see the stardust notes): their records are not the native loop's.
O('M',0x38DE,0x38F0,'''LD A,250
LD (17),A
LD A,(2167)
LD C,A
INC A
DEC A
JP Z,LM_393D
XOR A
LD (0x1100),A
DEC C
@J NZ LM_7BAB
@J LM_3C80''')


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
CPL
ADC A,97
JR LB4_894E
zpxoff:
SCF
JP LB4_89AF
zpx23:
CP 96
JR NC,zpxoff
CPL
ADD A,97''')

# ---- ZES1 / ZES2: zero-fill (X SC)+Y .. (X SC)+&FF. A whole screen page (SC = Y = 0, the TTX66 clear) is
# 8 CPC lines of 32 bytes (bases as zxl computes them; (size) each line by 4 x 8 stores, 0.02 calls/iter); anything else goes byte by byte through zxl. Exit as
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
LD A,C
SUB 0x40
CP 0x3E
JR NC,zes_g
LD D,A
AND 7
RRCA
RRCA
RRCA
LD E,A
LD A,D
RRCA
RRCA
RRCA
AND 31
ADD A,0x40+ZS3H
LD D,A
PUSH BC
LD B,8
LD C,0
LD H,D
zes_1:
LD L,E
LD D,4
zes_2:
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
DEC D
JR NZ,zes_2
LD A,H
ADD A,8
LD H,A
DJNZ zes_1
POP BC
LD D,B
LD E,B
zes_x:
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
JR zes_x''')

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
# (size) all 8 rows in one loop counted in IXH (cold: no gate iteration prints); W (the 6502's last row, row 0's low
# nibble: it counts Y down) is made first.  RR4 restores X and Y.
O('M',0x2BBA,0x2BE1,'LD HL,(10)\nCALL zxl\nLD DE,(12)\nLD A,(DE)\nAND 0x0F\nLD (128),A\nLD A,(17)\nLD C,A\nLD IXH,8\nzrr_l:\n'+_rrl1_row(1)+'DEC IXH\nJR NZ,zrr_l\nLD B,0\nLD D,B')

# ---- DVID4 (+DVID4z, DVdiv): (P R) = 256*A/Q. A >= Q: 8 restoring-division steps on (A P) = 2A, the
# 6502's 8-bit compares and dropped ROL A carries included, P = quotient; then R from the remainder by
# logs (DVID4z; widget, a dead temporary, is not set). Carry and X on exit follow the 6502 paths.
def _dvstep(last=False):
    return 'CP B\nJR C,$+3\nSUB B\nCCF\nRL L'+('' if last else '\nRLA')
# (size) the 8 steps as a DJNZ loop with Q in C (one RLA too many, undone by RRA): +35 NOPs a call (0.11/iter), -43 bytes
O('B4',0x9407,0x9487,f'''LD HL,121
LD C,(HL)
CP C
JR C,zdvsm
ADD A,A
LD L,A
LD A,0
RLA
LD B,8
zdvl:
CP C
JR C,$+3
SUB C
RL L
RLA
DJNZ zdvl
RRA
LD H,A
LD A,L
CPL
LD (12),A
LD A,H
INC A
DEC A
JR Z,zdvz
LD L,A
zdvnz:
LD H,HIGH(LB4_9100)
LD D,(HL)
INC H
LD A,(HL)
LD L,C
CP (HL)
DEC H
LD A,D
SBC A,(HL)
LD D,B
JR NC,zdvf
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
zdvz:
LD C,A
LD (122),A
RET
zdvf:
LD A,255
LD (122),A
OR A
SCF
RET''')

# ---- MLTU2: (A P+1 P) = (A ~P) * Q (entry -2 sets Q = X first). Leaves X = Q-P-1 and Y = |255-P-Q|,
# the 6502's last TAX/TAY, and the carry of the final ADC #0.
# (no caller in the port: dropped)
O('M',0x7E8E,0x7F10)

# ---- SQUA / SQUA2: (A P) = A^2 = QS(2A), X = 0 ((size) not T = A-1: dead), C clear; A = 0 gives 0 as MU1.
O('M',0x7DD7,0x7DFC,'''LM_7DD9:
LD (12),A
OR A
JR Z,zsq0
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
# (dead: rt.asm's kzhv runs H_VSYNC in the interrupt)
O('M',0x2647,0x267B)

# ---- MAL3e's first test: INWK+31 AND &A0 OR INWK+1 OR INWK+4 OR INWK+7, non-zero -> MA65 (JMP MA26).
# The 6502 AND/ORA keep the carry: F rides in AF' (both exits restore it; LDA follows each).
# (MAL3e's entry has no caller in the port: MA21's unit above has its own copy; dropped)
O('M',0x316D,0x3179)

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
OR A
LD B,4
zbp_a:
LD A,(DE)
ADC A,(HL)
LD (HL),A
DEC L
DEC E
DJNZ zbp_a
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
JR NC,LM_7492''')

