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
@C LB4_BAD5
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
# dead (TT17 does TXA or reloads A). Hooks: JOY0 at LB4_A4FD, JOY1 at LB4_A507 (before the JOPOS reads).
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
LD (0xB9),A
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
LD (0xBA),A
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
LD HL,LM_2F1A
XOR (HL)
LD (0xC2),A
JR LB4_A548
hk_dkr:
CCF
RET
hk_bump:
LD (124),A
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
LD A,(124)
RET
hk_redu:
LD (124),A
LD L,A
LD A,C
SUB L
JR NC,hk_rd1
LD A,1
hk_rd1:
LD C,A
OR A
JP M,hk_djd
LD A,L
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
@C LB4_8D0C
LD A,(129)
OR A
JR Z,hk_mlf
LD HL,LM_2F18
AND (HL)
RRA
JR C,hk_ml4
LD E,2
@C LM_2965
hk_ml4:
@C LB4_9E15
LB4_A1DF:
@C LB4_A1EC
hk_frce:
LD A,(135)
OR A
JP Z,LB4_A079
JR LB4_A1B3
hk_mlf:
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
LD A,(129)
AND 0xC0
JR NZ,hk_l3h
LD A,(69)
OR A
JR Z,hk_frce
@C LB4_A29F
JR hk_frce
hk_l3h:
@C LB4_A285
JR hk_frce
hk_l3s:
@C LB4_A25F
JR hk_frce''')
# TT17's flight half (QQ11 = 0) is in line above; its only call (MLOOP, QQ11 <> 0) goes straight to TT17afterall
O('B4',0x9E15,0x9E1E)

# ---- TIDY's tail (A70A-A715): INWK+9..+23 odd bytes (the matrix low bytes) = 0 by eight stores, not the
# indexed TIL1 loop. TIDY's only caller is MVEIT's MV3 (50_b4), which reloads A, C and the flags at once.
O('B4',0xA70A,0xA715,'XOR A\n'+''.join(f'LD ({0xA5+k}),A\n' for k in range(14,-1,-2))+'RET')

# ---- r_disc t7..go (B5d 808C-80BA), C = X = R_PRBUF from the head override: the four per-buffer R_PR* stores
# through one pointer (R_PRDYT, R_PRDYB, R_PRDST, R_PRDSB are 2 apart in one page), then R_PRHI < R_PRLO -> stars,
# else RZ_T0 = R_PRHI + 1 and A = min(R_PRNT, RZ_T0) for pa (X = C = RZ_T0, as the 6502's INX).
for _a in (0x99CA,0x99CC,0x99CE,0x99D0): refs['B5'].add(_a)
O('B5d',0x808C,0x80BA,'''ASSERT LB5_99CC==LB5_99CA+2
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
JR C,hkd_pa
LD A,C
hkd_pa:''')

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
refs['M'].add(0x22BE); refs['M'].add(0x283B); refs['M'].add(0x285F); refs['B4'].add(0x8929)
O('M',0x2FA4,0x2FC2,'''LD A,(LM_22BE)
LD L,A
LD A,(129)
INC A
DEC A
JR NZ,hpx_n
INC L
DEC L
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

# ---- BPRNT's 4-byte copies (M 7437-7440 tt35: K to XX15; M 7481-748A tt38: XX15 to K) as two 16-bit moves
# each, not the indexed loops. X ends &FF as the loops leave it (the next code sets X and the flags again anyway).
O('M',0x7437,0x7440,'LD HL,(0x56)\nLD (0x4A),HL\nLD HL,(0x58)\nLD (0x4C),HL\nLD C,255')
O('M',0x7481,0x748A,'LD HL,(0x4A)\nLD (0x56),HL\nLD HL,(0x4C)\nLD (0x58),HL\nLD C,255')
