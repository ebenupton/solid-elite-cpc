# Hand rewrites of compiled 6502 that runs often in flight (label prefix hk). Written for speed, which here also
# saves bytes: the compiled forms spend INC/DEC pairs on flags, CCF on borrow polarity and a CALL per 6502 JSR.
# Bytes and NOPs before/after: NOTES.md "Hot compiled code by hand".
for _a in (0x2F17,0x2F18,0x2F1A,0x2F1B,0x2F1C): refs['M'].add(_a)
refs['B4'].add(0xBA44)

# ---- RDKEY (and RDKEY-1, whose SED x6z ignores): FILLKL (zfill, the CPC scan; Y saved round it as the 6502's
# TYA:PHA..PLA:TAY), then X = TRTB%(X) -> KL, A = X, N/Z from it, carry as FILLKL left it (AF' keeps it over ADD HL).
# The harness hook is at LB4_BB77 (after FILLKL), where it sets C = KL's key number.
O('B4',0xBB71,0xBB80,'''LB4_BB72:
PUSH DE
LB4_BB74:
@C zfill
POP DE
LB4_BB77:
LD HL,LB4_BA44
EX AF,AF'
ADD HL,BC
EX AF,AF'
LD A,(HL)
LD (195),A
LD C,A
INC A
DEC A
RET''')

# ---- DOKEY .. DK4 (flight controls; DOKEY's only caller is TT17). Hot path: no autopilot, no joystick, none of
# KY3/KY4/KY5/KY6: then JSTX and JSTY are stored back unchanged and Y = KY6 = 0. BUMP2/REDU2 (only called from
# here) are in line as hk_bump/hk_redu. Exit as the 6502's DK4 BNE DK2: X = KL, carry = KL >= &8B, Z clear; A is
# dead (TT17 does TXA or reloads A).  (size) The autopilot's ASL INWK+29 / +30 are not written back (INWK is the docking
# computer's scratch copy: MAL1 reloads it before any read; the sessions' dead-store census).  Hooks: JOY0 at LB4_A4FD, JOY1 at LB4_A507 (before the JOPOS reads).
O('B4',0xA496,0xA54E,'''@C LB4_BB71
LD A,(2161)
OR A
JR Z,LB4_A4F8
LB4_A49E:
@C LB4_9FD3
LD A,0x60
LD (0xAA),A
OR 0x80
LD (0xB2),A
LD (0x85),A
LD A,(0x75)
LD (0xB7),A
@C LM_7886
LD A,(0xB7)
CP 22
JR C,hk_dka
LD A,22
hk_dka:
LD (0x75),A
LD A,(0xB8)
LD E,A
OR A
JR Z,hk_d11
LD HL,0xC3+15
JP M,hk_dkb
LD L,0xC3+11
hk_dkb:
LD (HL),0xFF
hk_d11:
LD A,(0xB9)
ADD A,A
LD C,A
LD A,128
JR Z,hk_d12
LD HL,0xC3+13
JR NC,hk_dkc
INC L
hk_dkc:
BIT 7,C
JR Z,hk_d14
LD A,64
LD (0xC1),A
XOR A
hk_d14:
LD (HL),A
LD A,(0xC1)
hk_d12:
LD (0xC1),A
LD A,(0xBA)
ADD A,A
LD A,128
JR Z,hk_d13
LD HL,0xC3+6
JR C,hk_dkd
LD L,0xC3+8
hk_dkd:
LD (HL),A
LD A,(0xC2)
hk_d13:
LD (0xC2),A
LB4_A4F8:
LD A,(LM_2F1C)
OR A
JR Z,LB4_A521
LB4_A4FD:
LD A,(0x0CA7)
LD HL,LM_2F1B
XOR (HL)
OR 1
LD (0xC1),A
LB4_A507:
LD A,(0x0CA8)
CPL
XOR (HL)
ASSERT HIGH(LM_2F1A)==HIGH(LM_2F1B)
LD L,LOW(LM_2F1A)
XOR (HL)
LD (0xC2),A
JR LB4_A548
hk_dkr:
CCF
RET
hk_bump:
ADD A,C
JR NC,hk_bp1
LD A,255
hk_bp1:
LD C,A
OR A
JP M,hk_bpr
hk_djd:
LD A,(LM_2F17)
OR A
JR NZ,hk_bpr
LD C,128
hk_bpr:
RET
hk_redu:
LD L,A
LD A,C
SUB L
JR NC,hk_rd1
LD A,1
hk_rd1:
LD C,A
OR A
JP M,hk_djd
RET
LB4_A521:
LD HL,0xD0
LD A,(HL)
INC L
OR (HL)
LD L,0xC9
OR (HL)
LD L,0xCB
OR (HL)
LD E,A
JR Z,LB4_A548
LD L,0xC1
LD C,(HL)
LD A,(0xD0)
OR A
LD A,7
CALL NZ,hk_bump
LD A,(0xD1)
OR A
LD A,7
CALL NZ,hk_redu
LD A,C
LD (0xC1),A
LD A,(0xC2)
LD C,A
LD A,(0xC9)
OR A
LD A,14
CALL NZ,hk_redu
LD A,(0xCB)
LD E,A
OR A
LD A,14
CALL NZ,hk_bump
LD A,C
LD (0xC2),A
LB4_A548:
LD A,(0xC3)
LD C,A
CP 0x8B
JR NZ,hk_dkr''')

# ---- MLOOP .. FRCE (A1B3-A1EC), with TT17's flight path (QQ11 = 0: JSR DOKEY : TXA) in line and TT102's
# common case in line: a key outside &80-&89 that is not '@' reaches LABEL_3 on both of TT102's paths (fvw's
# docked tests are f1-f3 and '@'), and a KL below 'D' is none of H, D, F, so HME1, then TT107 (carry clear on
# both sides there: CMP #'F' with KL < 'F', then AND). The rest goes to the compiled TT102 / LABEL_3 / HME1
# tails by CALL (each ends in RTS or a tail jump). FRCE (entered from elsewhere with A = key) calls TT102.
# TT102 and TT17 return nothing FRCE reads.
# (R6) hk_l3 is reached only with QQ11 = 0 (DOKEY does not change it), so LABEL_3's QQ11 AND &C0 test (the chart
# keys' HME1 path, A285) is always clear here and is gone.
O('B4',0xA1B3,0xA1EC,'''LD SP,0x3E00
LD HL,0x0879
LD A,(HL)
OR A
JR Z,hk_ml1
DEC (HL)
hk_ml1:
DEC L
LD A,(HL)
OR A
JR Z,hk_ml2
DEC A
JR Z,hk_ml3
DEC A
hk_ml3:
LD (HL),A
hk_ml2:
LB4_A1CA:
@C LB4_8D0C
LD A,(129)
OR A
JR Z,hk_mlf
LD HL,LM_2F18
AND (HL)
RRA
JR C,hk_ml4
LD E,2
LB4_A1D9:
@C LM_2965
hk_ml4:
LB4_A1DC:
@C LB4_9E15
LB4_A1DF:
@C LB4_A1EC
hk_frce:
LD A,(135)
OR A
LB4_A1E9:
JP Z,LB4_A079
JR LB4_A1B3
hk_mlf:
LB4_9E19:
@C LB4_A496
LD A,C
CP 0x8A
JR NC,hk_l3
CP 0x80
JR NC,LB4_A1DF
CP 0x40
JR Z,LB4_A1DF
hk_l3:
LD A,(195)
CP 0x44
JR NC,hk_l3s
LD (6),A
LD A,(69)
OR A
JR Z,hk_frce
@C LB4_A29F
JR hk_frce
hk_l3s:
@C LB4_A25F
JR hk_frce''')
# TT17's flight half (QQ11 = 0) is in line above; its only call (MLOOP, QQ11 <> 0) goes straight to TT17afterall
O('B4',0x9E15,0x9E1E)

# ---- TIDY's tail (A70A-A715): INWK+9..+23 odd bytes (the matrix low bytes) = 0 by eight stores, not the
# indexed TIL1 loop. TIDY's only caller is MVEIT's MV3 (50_b4), which reloads A, C and the flags at once.
O('B4',0xA70A,0xA715,'XOR A\n'+''.join(f'LD ({0xA5+k}),A\n' for k in range(14,-1,-2))+'RET')

# ---- r_disc t7..go (B5d 808C-80B8; 22_raster3's 80B8 override follows), C = X = R_PRBUF from the head override: the four per-buffer R_PR* stores
# through one pointer (R_PRDYT, R_PRDYB, R_PRDST, R_PRDSB are 2 apart in one page), then R_PRHI < R_PRLO -> stars,
# else RZ_T0 = R_PRHI + 1, X = C = RZ_T0 as the 6502's INX, and A = R_PRNT to pa (LB5d_80BA) when smaller, else the
# fall into 80B8's LD A,(RZ_T0).
for _a in (0x99CA,0x99CC,0x99CE,0x99D0): refs['B5'].add(_a)
O('B5d',0x808C,0x80B8,'''ASSERT LB5_99CC==LB5_99CA+2
ASSERT LB5_99CE==LB5_99CA+4
ASSERT LB5_99D0==LB5_99CA+6
ASSERT HIGH(LB5_99CA)==HIGH(LB5_99D0)
ASSERT LB5_99DD==LB5_99DC+1
LD A,LOW(LB5_99CA)
ADD A,C
LD L,A
LD H,HIGH(LB5_99CA)
LD (HL),255
INC L
INC L
LD (HL),B
INC L
INC L
LD A,(LB5_99DA)
LD (HL),A
INC L
INC L
LD A,(LB5_99DB)
LD (HL),A
LD HL,(LB5_99DC)
LD A,H
CP L
@J C LB5d_814D
INC A
LD (32),A
LD C,A
LD A,(LB5_99DA)
CP C
JP C,LB5d_80BA''')

# ---- M%'s tail from SUNSC (M 32E1-330F): SUNSC/SUNS1 by hand, then the common path through MA18, MA77, MA22,
# MA93/MA29/MA33's tests, MA23, MA16, MA69 and MA66 in one straight run (MCNT kept in L; X = C untouched), each
# rare case jumping into the compiled code at the 6502 instruction it would have reached (none of those reads A or
# the flags first). The compiled MA77..MA66 stay for those paths. Carry is not kept: nothing on these paths reads
# it before setting it, and M%'s callers (H_MFRAME, then TT100/MLOOP) never read it.
O('M',0x32E1,0x330F,'''LD A,(0x0850)
OR A
JR Z,hm_18
LD A,(0x0CF4)
OR A
JP P,hm_18
XOR 0x40
LD (0x0CF4),A
AND 0x40
JR Z,hm_18
LD A,129
LD (0x85),A
LD A,0xCF
LD (0x38),A
LD A,0x0C
LD (0x39),A
LD C,11
LD HL,0x7D
LD (HL),C
LM_3304:
@J LM_3122
hm_18:
LD A,(0x0C5E)
OR A
JP M,LM_330F
LD A,(132)
LD L,A
AND 7
JP Z,LM_3320
LD A,(0x0873)
OR A
JR NZ,hm_23
LD A,L
AND 31
CP 10
JP Z,LM_3393
CP 15
JP Z,LM_33C4
CP 20
JP Z,LM_33D1
hm_23:
LD A,(0x0875)
OR A
JP NZ,LM_3410
LD A,(0x0872)
OR A
JP NZ,LM_3424
LD A,(70)
OR A
JP NZ,LM_342D
LD A,(129)
OR A
RET NZ
@J LM_38DE''')

# ---- pxpat (M 2FA4-2FC2): the SMC opcode stores for the dust plotters; QQ11 OR GFORCE tested without the carry
# (INC/DEC: the compiled code kept it with PUSH AF). Values as x6z's IMMFIX'd compiled form.
refs['M'].add(0x283B); refs['M'].add(0x285F); refs['B4'].add(0x8929)
# (size) GFORCE is not tested: it is non-zero only inside HFS1 (set, the rings drawn by CIRCLE2, cleared), and no
# pass that calls pxpat (STARS1/2/6, nWq, FLIP) runs there
O('M',0x2FA4,0x2FC2,'''LD A,(129)
INC A
DEC A
JR NZ,hpx_n
LD A,201
LD (LB4_8929),A
LD A,33
hpx_2:
LD (LM_283B),A
LD (LM_285F),A
RET
hpx_n:
LD A,0
LD (LB4_8929),A
LD A,195
JR hpx_2''')

# ---- G_FRAME (M 2684-2698): no &F4 writes (R6: dead on the CPC), and gback's A and flags are not wanted here:
# G_FRAME's only caller, hframe, restores the AF it saved; F_FRAME (84C4) does not read A, and is tail-jumped (it
# drops no return address: its stack games save and restore SP).
O('M',0x2684,0x2698,'''LD A,(129)
INC A
DEC A
JR NZ,hgf_1
LM_2688:
@C LB4_BBC3
hgf_1:
LM_2692:
@J  LB6_84C4''')

# ---- rp_mul16 / rp_div32 (B5 98B9-9925, the polygon and long-line 32-bit maths) in registers.
# rp_mul16: rp_m3..m0 = rp_ma * rp_mb (rp_mb left 0, as the 6502's 16 LSRs leave it): the multiplier's bits leave
# BC at the bottom while the product's low word enters at the top (HL = high word, carry from ADD into RR H).
# rp_div32: rp_m3..m0 / rp_v: quotient rp_m1:m0, remainder rp_m3:m2 (a carry out of the 17th bit subtracts, as
# the 6502's BCS sb). Both: X = 0 on exit as the 6502's DEX loop; Y (E) kept; A and the flags are dead (every
# caller loads A next, or CLC/SEC first).
for _a in range(0x98AF,0x98B9): refs['B5'].add(_a)
O('B5',0x98B9,0x9925,'''PUSH DE
LD DE,(LB5_98B5)
LD BC,(LB5_98B7)
LD HL,0
LD (LB5_98B7),HL
LD A,16
hrm_l:
BIT 0,C
JR Z,hrm_0
ADD HL,DE
JR hrm_r
hrm_0:
OR A
hrm_r:
RR H
RR L
RR B
RR C
DEC A
JR NZ,hrm_l
LD (LB5_98AF),BC
LD (LB5_98B1),HL
POP DE
RET
LB5_98EE:
PUSH DE
LD HL,(LB5_98B1)
LD DE,(LB5_98AF)
LD BC,(LB5_98B3)
LD A,16
hrd_l:
SLA E
RL D
ADC HL,HL
JR C,hrd_s
SBC HL,BC
JR NC,hrd_1
ADD HL,BC
JR hrd_n
hrd_s:
OR A
SBC HL,BC
hrd_1:
INC E
hrd_n:
DEC A
JR NZ,hrd_l
LD (LB5_98AF),DE
LD (LB5_98B1),HL
POP DE
LD B,A
LD C,A
RET''')

# ---- f_gkeep / f_gback (B6 995F-9A2A): the 19-byte save and restore of RAND, Q, XX0, INWK+0..8, INWK+31 and
# XX19 round the frame's ship draw, by 16-bit moves where the bytes pair up. Exits as the 6502: A = XX19+1;
# f_gkeep's flags from DEC f_gz (taken without touching carry: INC/DEC test of f_gz bit 7).
for _a in range(0x994B,0x995F): refs['B6'].add(_a)
# (size) Q (&79) is not kept: its restore is never read (the gate's and the sessions' dead-store census)
_gz=[(2,2),(4,2),(0x36,2),(0x9C,9),(0xBB,1),(0xBD,2)]
# (size) INWK+0..8 by LDIR (E is dead at both exits, C at f_gkeep's (f_gback keeps it in A), D is put back to 0), INWK+31 then
# through the pointer LDIR leaves (DE in f_gkeep, HL in f_gback): +16 NOPs a call (0.23 calls/iter), -36 bytes
def _gmv(back):
    t=''; k=0x994B
    for z,n in _gz:
        a,b=(f'LB6_{k:04X}',str(z)) if back else (str(z),f'LB6_{k:04X}')
        if n==9: t+=f'LD HL,{a}\nLD DE,{b}\nLD A,C\nLD BC,9\nLDIR\nLD C,A\n' if back else f'LD HL,{a}\nLD DE,{b}\nLD BC,9\nLDIR\n'
        elif z==0xBB: t+='LD A,(HL)\nLD (187),A\n' if back else 'LD A,(187)\nLD (DE),A\n'
        else: t+=(f'LD HL,({a})\nLD ({b}),HL\n' if n==2 else f'LD A,({a})\nLD ({b}),A\n')
        k+=n
    return t
O('B6',0x995F,0x99C7,'LD HL,LB6_995E\nBIT 7,(HL)\nRET NZ\n'+_gmv(False)+'LD D,B\nLD HL,LB6_995E\nDEC (HL)\nRET')
O('B6',0x99C7,0x9A2A,'XOR A\nLD (LB6_995E),A\n'+_gmv(True)+'RET')

# ---- ls_seed (B4 BC1C-BD26, the light vector from the sun or planet): copy, signs, normalise until a high byte has
# bit 6, s = sum of QS(high bytes), l = 1 + the largest X with QS(X) < s (binary search), then each LVH:LVL =
# (high/2 as 8.8) DIV l, halved, negated for a negative axis. lv_cnt = 0, lv_ok = &C0, LVL/LVH as the 6502;
# (size) the three axes' divides by one loop (IX: LVL/LVH and the sign, IY: the high byte, 3 apart), and (R6) s by a loop over IX;
# the lv_w/lv_sg workspace is B4 data (not compared state) and is kept only where it is used; X = &FF and Y kept
# on the fall into lv_ll (52_b4light), which needs neither. All zero: X = A = 0, Z set, to ls_rot as the BEQ.
refs['M'].add(0x7000); refs['M'].add(0x7200)
for _a in (0xBE44,0xBE45,0xBE46,0xBE47,0xBE48,0xBE49,0xBE4A,0xBE4B,0xBE4E,0xBE50,0xBE53,0xBE56,0xBE57,0xBE58,0xBE59): refs['B4'].add(_a)
# (R7) no same-page assumption on the BE4E..BE61 workspace (fix0 data: a relayout put it across a page): 16-bit
# pointer loads and steps, +5 bytes
O('B4',0xBC1C,0xBD26,'''XOR A
LD (LB4_BE4B),A
LD HL,0x0CCF
LD A,(0x0842)
RLA
JR NC,hls_0
LD HL,0x0425
hls_0:
PUSH DE
LD DE,LB4_BE4E
LD BC,9
LDIR
LD HL,LB4_BE50
LD DE,LB4_BE57
LD B,3
hls_1:
LD A,(HL)
LD (DE),A
AND 0x7F
LD (HL),A
INC DE
INC HL
INC HL
INC HL
DJNZ hls_1
LD HL,LB4_BE4E
XOR A
LD B,9
hls_2:
OR (HL)
INC HL
DJNZ hls_2
JR NZ,hls_4
POP DE
@J LB4_BBE4
hls_4:
LD HL,LB4_BE50
LD A,(HL)
LD HL,LB4_BE53
OR (HL)
LD HL,LB4_BE56
OR (HL)
AND 0x40
JR NZ,hls_5
LD HL,LB4_BE4E
LD B,3
hls_4a:
SLA (HL)
INC HL
RL (HL)
INC HL
RL (HL)
INC HL
DJNZ hls_4a
JR hls_4
hls_5:
LD IX,LB4_BE50
LD DE,0
LD B,3
hls_5l:
LD L,(IX+0)
LD H,HIGH(LM_7000)
LD A,(HL)
ADD A,E
LD E,A
LD H,HIGH(LM_7200)
LD A,(HL)
ADC A,D
LD D,A
INC IX
INC IX
INC IX
DJNZ hls_5l
LD B,0x80
hls_6:
LD A,C
OR B
LD L,A
LD H,HIGH(LM_7000)
LD A,(HL)
SUB E
LD H,HIGH(LM_7200)
LD A,(HL)
SBC A,D
JR NC,hls_7
LD C,L
hls_7:
SRL B
JR NZ,hls_6
INC C
LD IX,LB4_BE46
LD IY,LB4_BE56
LD E,3
hls_8:
LD A,(IY+0)
CALL hls_dv
LD A,(IX+LB4_BE59-LB4_BE46)
CALL hls_ng
LD (IX+0),L
LD (IX+3),H
DEC IX
DEC IY
DEC IY
DEC IY
DEC E
JR NZ,hls_8
POP DE
LD A,0xC0
LD (LB4_BE4A),A
@J LB4_BD26
hls_dv:
SRL A
LD L,0
RR L
LD B,8
hls_d1:
SLA L
RLA
JR C,hls_d2
CP C
JR C,hls_d3
hls_d2:
SUB C
INC L
hls_d3:
DJNZ hls_d1
XOR A
SRL L
RRA
LD H,L
LD L,A
RET
hls_ng:
RLA
RET NC
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
RET''')

# ---- CHPR (M 2B19-2B78 and 2B8A-2BBA; the delete path 2B78-2B8A stays compiled): the printable case in one run.
# Y (E) = the character throughout, as the 6502's TAY; X and Y pushed as the compiled code does (RR4 pops them).
# P = FONT% - 1 + (c >> 5), c << 3 is c * 8 in HL (c < 128). The glyph loop (40_logic) follows at LM_2BBA.
# (R6) SC2 (&0E = SC + 8) is not made: RRL1 draws the whole cell from SC, and &0E is dead at every snapshot of the
# gate and the cov sessions; &0F (SC2+1) is live in the gate's masks, so it stays.
refs['M'].add(0x2F13)
O('M',0x2B19,0x2B78,'''LD (0x14),A
LD H,E
PUSH HL
LD H,C
PUSH HL
LD E,A
LD A,(0x13)
INC A
JP Z,LM_2BE1
CALL zacc_set4
LD A,E
OR A
JP Z,LM_2BE1
JP M,LM_2BE1
CP 11
JP Z,LM_2B11
CP 7
JP Z,LM_2BEC
CP 32
JR NC,hch_r1
CP 10
JR Z,hch_x1
LD HL,16
LD (HL),1
hch_x1:
CP 13
JP Z,LM_2BE1
LD HL,18
INC (HL)
JP LM_2BE1
hch_r1:
LD L,A
LD H,0
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,H
ADD A,0x2B
LD H,A
LD (12),HL
LD A,(LM_2F13)
OR A
JR Z,hch_r5
LD A,E
CP 32
JR NZ,hch_r5
LD A,(16)
CP 17
JP Z,LM_2BE1
hch_r5:
LD A,(16)
ADD A,A
ADD A,A
ADD A,A
LD (10),A
LD A,E
CP 127
LD A,(18)
JP Z,LM_2B78
JP LM_2B8A
; DASC's separators (M 74CF below; CPIR reads them: XSEG in farcheck if a layout ever splits the two)
hds_t:
DB 32,46,58,10,12''')
O('M',0x2B8A,0x2BBA,'''LD HL,16
INC (HL)
CP 24
JR C,hch_r3
@C LM_1F36
CALL zacc_set4
LD A,1
LD (16),A
LD (18),A
JP LM_2BE1
hch_r3:
@C LM_25FB
ADD A,A
LD HL,10
SLA (HL)
ADC A,0x40
LM_2BAB:
LD (11),A
LD (15),A''')

# ---- f_cell (B6 80C8-80F0): F_TM + Y*32 + X (X < 32) into f_tmld's and f_tmst's operand slots, by rotates and
# one 16-bit store each. A = the high byte, N/Z/C from its ADC, as the 6502 leaves them.
refs['B6'].add(0xB8EA); _ftl=lab('B6',0x81CC); _fts=lab('B6',0x81C8)
O('B6',0x80C8,0x80F0,f'''LD A,E
RRCA
RRCA
RRCA
LD L,A
AND 0x1F
LD H,A
LD A,L
AND 0xE0
OR C
ADD A,LOW(LB6_B8EA)
LD L,A
LD A,H
ADC A,HIGH(LB6_B8EA)
LD H,A
LD ({_ftl}),HL
LD ({_fts}),HL
RET''')

# ---- HITCH's tests (M 7A09-7A1C): carry clear on every early return (the 6502's CLC; OR A clears it here, and
# AND/OR keep it clear on the way into the compiled square sum at 7A1C). The PUSH AF pairs the compiled form spent
# keeping that carry over AND/ORA are gone.
O('M',0x7A09,0x7A1C,'''LD A,(164)
OR A
RET NZ
LD A,(133)
OR A
RET M
LD A,(187)
AND 32
LD HL,157
OR (HL)
LD L,160
OR (HL)
RET NZ''')

# ---- TAS3 (M 7F5D-7F79): INWK+Y, +2, +4 reached from E (MULT1 and madq keep E, as the 6502 keeps Y); falls
# into MAD (40_logic) with Q = X = C = INWK+4,Y and A = XX15+2.
O('M',0x7F5D,0x7F79,'''LD A,E
ADD A,0x9C
LD L,A
LD H,0
LD A,(HL)
LD (121),A
LD A,(74)
@C LM_7F53
LD A,E
ADD A,0x9E
LD L,A
LD H,0
LD A,(HL)
LD (121),A
LD A,(75)
@C LM_7F7B
LD (123),A
LD A,C
LD (122),A
LD A,E
ADD A,0xA0
LD L,A
LD H,0
LD A,(HL)
LD (121),A
LD A,(76)''')

# ---- DASC/TT26 head (M 74CF-74F8): SC = X, DTW8 = &FF, DTW2 = &FF after a separator ('.', ':', 10, 12, ' ',
# space tested first) else 0, then CHPR unless DTW4 bit 7 (the buffered path, compiled, from 74F8). X = C is
# unchanged, as the 6502's LDX SC leaves it.
refs['M'].update((0x74C4,0x74C6,0x74C9))
# (R7, size) the separator test by CPIR over hds_t (in CHPR's override, after its JP; C kept by PUSH/POP BC;
# 0.02 calls/iter)
O('M',0x74CF,0x74F8,'''PUSH BC
LD HL,hds_t
LD BC,5
CPIR
POP BC
LD H,A
LD A,0
JR NZ,hds_s
DEC A
hds_s:
LD (LM_74C4),A
LD A,C
LD (10),A
LD A,0xFF
LD (LM_74C9),A
LD A,H
LD HL,LM_74C6
BIT 7,(HL)
@J Z LM_2B19''')

# ---- TIS3 (B4 A766-A785): INWK+10/+16 indexed by X (C) and Y (E) through L (zero page), MAD's result held in AF'
# over the reload of Y = P+2 and Q; falls into DVIDT (54_b4y) with A EOR &80 as the compiled form.
O('B4',0xA766,0xA785,'''LD (14),A
LD A,0xA6
ADD A,C
LD L,A
LD H,0
LD A,(HL)
LD (121),A
LD A,L
ADD A,6
LD L,A
LD A,(HL)
@C LM_7F53
LD A,0xA6
ADD A,E
LD L,A
LD H,0
LD A,(HL)
LD (121),A
LD A,L
ADD A,6
LD L,A
LD A,(HL)
@C LM_7F79
EX AF,AF'
LD A,C
LD (12),A
LD A,(14)
ADD A,0xA6
LD L,A
LD H,0
LD A,(HL)
LD (121),A
EX AF,AF'
XOR 0x80''')

# ---- BPRNT's 4-byte copies (M 7437-7440 tt35: K to XX15; M 7483-748A tt38: XX15 to K) as two 16-bit moves
# each, not the indexed loops. X ends &FF as the loops leave it (the next code sets X and the flags again anyway).
O('M',0x7437,0x7440,'LD HL,(0x56)\nLD (0x4A),HL\nLD HL,(0x58)\nLD (0x4C),HL')
O('M',0x7483,0x748A,'LD HL,(0x4A)\nLD (0x56),HL\nLD HL,(0x4C)\nLD (0x58),HL')
