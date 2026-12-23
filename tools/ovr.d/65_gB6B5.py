# Shared raster (map B5): the last compiled ranges, by hand (gB6 grind).  Label prefix gbr.
# Cold code (R_DISC2, R_INIT, R_RESETBUF, the long line) is written for size; R_SPAN, r_bcols, the dots, r_div8,
# r_smx and r_dp1's tail (0.05-0.3 calls/iter) for size and speed.  X = C (B = 0), Y = E (D = 0) at every entry
# and exit used; B and D are 0 again before every call out and return.
for _a in (0xABC0,0xABC1,0xABC2,0xABC3,0xABD2,0xABD3,0x9A40,0xBF40,0x99C9,0x99CA,0x99D6,0x99D7,0x9000,0x9300,
           0x9E00,0xA8F0,0xA8F1,0xAAC4,0xABE3,0xABE4,0xA0F0,0x98AF,0x98B1,0x98B3,0x98B7,0xB0EA,0xB0EC,0xB0F8,0xB0F9,
           0xB0FA,0xB0FB):
    refs['B5'].add(_a)
refs['B5d'].add(0x8F40); refs['B7'].add(0xBF00); refs['M'].add(0x22CB)

# ---- R_DISC2 (BABB-BDF1; was 22_raster3's operand-patching head + compiled body, and 20_raster's empty BD44-BD53).
# The buffer's span tables (r_s2l, r_s2r: the second disc's; r_sl, r_sr: the disc layer's R_DISCL/R) are four words
# copied from gbr_bt at entry (the 6502 patched 20 operands; the old head did so when the buffer changed) and read
# as LD HL,(base) : ADD HL,BC.  R_NDISCL page &0F, R_NDISCR LB7_BF00 (page), R_WL &1000, R_WR &1D00.
# Nothing is live at its exits (its only caller, f_disc2's gzd27, does INC A : DEC A : RET into ff, whose next
# call f_lines loads A).  zp: d_a1 &20, d_b1 &21, d_a0 &24, d_b0 &25, d_L &1D, d_R &1F, d_p &26, d_q &1A,
# d_mn &23, d_mx &1E; d_c..d_t in the workspace (LB5_ABC0..).
# (R6) a strip's R_XL (&08) is not stored: both strip writers take xl in C / E (cpce DSTORE: no read in the cov sessions).
O('B5',0xBABB,0xBDF1,'''ASSERT LB5_99D7==LB5_99D6+1
LD A,(LB5_99C9)
LD C,A
LD HL,gbr_bt
OR A
JR Z,gbr_d0
LD HL,gbr_bt+8
gbr_d0:
LD DE,gbr_s2l
PUSH BC
LD BC,8
LDIR
POP BC
LD D,B
XOR A
LD (LB5_ABD2),A
LD A,(6)
LD HL,0x1119
ADD HL,BC
CP (HL)
JR Z,gbr_c1
LD E,(HL)
LD (HL),A
LD HL,LB5_ABD2
DEC (HL)
INC E
DEC E
JR NZ,gbr_c1
PUSH BC
LD HL,(gbr_s2l)
LD A,0xFF
CALL gbr_f192
LD HL,(gbr_s2r)
XOR A
CALL gbr_f192
POP BC
gbr_c1:
LD A,(0x1133)
LD HL,0x1115
ADD HL,BC
LD E,(HL)
LD (HL),A
CP E
JR NC,gbr_c3
LD E,A
gbr_c3:
LD A,E
LD (LB5_ABC2),A
LD A,(0x1134)
INC L
INC L
LD E,(HL)
LD (HL),A
CP E
JR C,gbr_c4
LD E,A
gbr_c4:
LD A,E
LD (LB5_ABC3),A
LD HL,LB5_ABC2
CP (HL)
RET C
LD A,(HL)
LD HL,LB5_99D6
CP (HL)
JR NC,gbr_c6
LD (HL),A
gbr_c6:
INC HL
LD A,E
CP (HL)
JR C,gbr_c7
LD (HL),A
gbr_c7:
CALL gbr_cy
gbr_lp:
LD H,0x0F
LD L,C
LD A,(HL)
LD HL,(gbr_s2l)
ADD HL,BC
CP (HL)
JR NZ,gbr_ch
LD H,HIGH(LB7_BF00)
LD L,C
LD A,(HL)
LD HL,(gbr_s2r)
ADD HL,BC
CP (HL)
JR NZ,gbr_ch
LD H,0x1D
LD L,C
LD A,(HL)
LD HL,LB5_ABD2
OR (HL)
JR NZ,gbr_wo
gbr_nx:
LD A,C
LD HL,LB5_ABC3
CP (HL)
INC C
JR C,gbr_lp
RET
gbr_ch:
LD H,0x0F
LD L,C
LD A,(HL)
LD HL,(gbr_sl)
ADD HL,BC
CP (HL)
JR C,gbr_cr
LD HL,(gbr_sr)
ADD HL,BC
LD A,(HL)
LD H,HIGH(LB7_BF00)
LD L,C
CP (HL)
JR C,gbr_cr
LD HL,(gbr_s2l)
ADD HL,BC
LD A,(HL)
LD HL,(gbr_sl)
ADD HL,BC
CP (HL)
JR C,gbr_cr
LD HL,(gbr_sr)
ADD HL,BC
LD A,(HL)
LD HL,(gbr_s2r)
ADD HL,BC
CP (HL)
JR C,gbr_cr
LD H,0x0F
LD L,C
LD A,(HL)
LD HL,(gbr_s2l)
ADD HL,BC
LD (HL),A
LD H,HIGH(LB7_BF00)
LD L,C
LD A,(HL)
LD HL,(gbr_s2r)
ADD HL,BC
LD (HL),A
JR gbr_nx
gbr_cr:
LD A,C
LD (LB5_ABC2),A
CALL gbr_row
gbr_ny:
CALL gbr_cy
JR gbr_nx
gbr_wo:
LD A,(LB5_ABD2)
OR A
JP M,gbr_ch
LD H,0x0F
LD L,C
LD A,(HL)
LD HL,(gbr_sl)
ADD HL,BC
CP (HL)
JR C,gbr_w0
LD HL,(gbr_sr)
ADD HL,BC
LD A,(HL)
LD H,HIGH(LB7_BF00)
LD L,C
CP (HL)
JR NC,gbr_nx
gbr_w0:
LD H,0x1D
LD L,C
LD A,(HL)
LD H,HIGH(LB7_BF00)
CP (HL)
JR C,gbr_w1
LD A,(HL)
gbr_w1:
LD (0x21),A
LD H,0x10
LD A,(HL)
LD H,0x0F
CP (HL)
JR NC,gbr_w2
LD A,(HL)
gbr_w2:
LD HL,0x21
CP (HL)
JR Z,gbr_w3
JP NC,gbr_nx
gbr_w3:
LD L,0x20
LD (HL),A
LD A,C
LD (LB5_ABC2),A
CALL gbr_lay
LD A,(0x20)
LD HL,0x1D
CP (HL)
JR C,gbr_w4
LD A,(0x1F)
LD L,0x21
CP (HL)
JR NC,gbr_ny
gbr_w4:
CALL gbr_d2s
LD A,(0x21)
LD C,A
LD A,(0x20)
CALL gbr_put
CALL gbr_fin
JR gbr_ny
gbr_f192:
LD B,192
gbr_f1:
LD (HL),A
INC HL
DJNZ gbr_f1
RET
gbr_row:
LD H,0x0F
LD L,C
LD E,(HL)
LD HL,(gbr_s2l)
ADD HL,BC
LD A,(HL)
LD (HL),E
LD (0x24),A
LD A,E
LD (0x20),A
LD H,HIGH(LB7_BF00)
LD L,C
LD E,(HL)
LD HL,(gbr_s2r)
ADD HL,BC
LD A,(HL)
LD (HL),E
LD (0x25),A
LD A,E
LD (0x21),A
CALL gbr_lay
CALL gbr_d2s
LD A,(LB5_ABD2)
OR A
JP M,gbr_all
LD A,(0x21)
LD HL,0x20
CP (HL)
JR C,gbr_all
LD A,(0x25)
LD L,0x24
CP (HL)
JR C,gbr_all
LD L,0x20
CP (HL)
JR C,gbr_all
LD A,(0x21)
LD L,0x24
CP (HL)
JR C,gbr_all
LD A,(0x1D)
INC A
JR NZ,gbr_gn
LD H,0x1D
LD L,C
LD A,(HL)
OR A
JR NZ,gbr_gn
CALL gbr_k20
JR Z,gbr_q2
JR C,gbr_q1
DEC A
LD E,A
LD C,(HL)
XOR A
JR gbr_q3
gbr_q1:
LD C,A
LD A,(HL)
DEC A
LD E,A
LD A,(LB5_ABC1)
gbr_q3:
LD L,0x23
LD (HL),C
LD L,0x1E
LD (HL),E
@C LB5d_8491
gbr_q2:
LD A,(0x21)
LD HL,0x25
CP (HL)
JR Z,gbr_q6
JR C,gbr_q4
LD E,A
LD C,(HL)
INC C
LD A,(LB5_ABC1)
JR gbr_q5
gbr_q4:
LD C,A
INC C
LD E,(HL)
XOR A
gbr_q5:
LD L,0x1E
LD (HL),E
LD L,0x23
LD D,A
LD A,C
CP (HL)
JR NC,gbr_q7
LD (HL),C
gbr_q7:
LD A,D
@C LB5d_8491
gbr_q6:
CALL gbr_cy
LD A,(0x23)
LD H,0x10
LD L,C
LD (HL),A
LD A,(0x1E)
LD H,0x1D
LD (HL),A
RET
gbr_all:
XOR A
LD (LB5_ABC0),A
LD A,(0x25)
LD C,A
LD A,(0x24)
CALL gbr_put
LD A,(LB5_ABC1)
LD (LB5_ABC0),A
LD A,(0x21)
LD C,A
LD A,(0x20)
JP gbr_wn
gbr_gn:
XOR A
LD (LB5_ABC0),A
CALL gbr_k20
JR Z,gbr_b2
JR C,gbr_b2
DEC A
LD C,A
LD A,(HL)
CALL gbr_put
gbr_b2:
CALL gbr_k25
JR Z,gbr_b3
JR C,gbr_b3
LD C,A
LD A,(HL)
INC A
CALL gbr_put
gbr_b3:
LD A,(LB5_ABC1)
LD (LB5_ABC0),A
CALL gbr_cy
LD H,0x1D
LD L,C
LD A,(HL)
OR A
JR Z,gbr_h0
LD HL,0x21
CP (HL)
JR C,gbr_g4
LD A,(HL)
gbr_g4:
LD (LB5_ABD3),A
LD H,0x10
LD L,C
LD A,(HL)
LD HL,0x20
CP (HL)
JR NC,gbr_g5
LD A,(HL)
gbr_g5:
LD HL,LB5_ABD3
CP (HL)
JR Z,gbr_g6
JR C,gbr_g6
gbr_h0:
CALL gbr_k20
JR NC,gbr_h1
LD C,(HL)
DEC C
CALL gbr_put
gbr_h1:
CALL gbr_k25
JR NC,gbr_fin
INC A
LD C,(HL)
CALL gbr_put
JR gbr_fin
gbr_g6:
LD (0x26),A
CALL gbr_k20
JR NC,gbr_g7
LD (0x26),A
LD A,(HL)
DEC A
LD HL,LB5_ABD3
CP (HL)
JR C,gbr_g7
LD (HL),A
gbr_g7:
CALL gbr_k25
JR NC,gbr_g9
INC A
LD L,0x26
CP (HL)
JR NC,gbr_g8
LD (HL),A
gbr_g8:
LD A,(0x21)
LD (LB5_ABD3),A
gbr_g9:
LD A,(LB5_ABD3)
LD C,A
LD A,(0x26)
gbr_wn:
CALL gbr_put
gbr_fin:
LD A,(0x1E)
OR A
RET Z
CALL gbr_cy
LD H,0x1D
LD L,C
LD A,(HL)
OR A
JR NZ,gbr_f2
DEC A
LD H,0x10
LD (HL),A
LD H,0x1D
gbr_f2:
LD A,(0x1E)
CP (HL)
JR C,gbr_f3
LD (HL),A
gbr_f3:
LD A,(0x23)
LD H,0x10
CP (HL)
RET NC
LD (HL),A
RET
gbr_lay:
LD HL,(gbr_sr)
ADD HL,BC
LD E,(HL)
LD HL,(gbr_sl)
ADD HL,BC
LD A,(HL)
LD (0x1D),A
INC A
JR NZ,gbr_l1
LD E,0xFF
gbr_l1:
LD A,E
LD (0x1F),A
RET
gbr_d2s:
LD A,(LM_22CB)
OR A
JP P,gbr_s1
CALL gbr_cy
@C LB5d_8F15
gbr_s1:
CALL gbr_cy
LD (0x17),A
RRA
LD A,(6)
JR NC,gbr_s2
LD A,(7)
gbr_s2:
LD (LB5_ABC1),A
LD (LB5_ABC0),A
LD A,0xFF
LD (0x23),A
XOR A
LD (0x1E),A
RET
gbr_put:
LD (0x26),A
LD E,A
LD A,C
LD (0x1A),A
CP E
RET C
LD A,(0x1D)
INC A
LD A,E
JR Z,gbr_wr
LD HL,0x1D
CP (HL)
JR NC,gbr_rt
LD A,(HL)
DEC A
CP C
JR C,gbr_pl1
LD A,C
gbr_pl1:
LD C,A
LD A,E
CALL gbr_wr
gbr_rt:
LD A,(0x1F)
LD HL,0x1A
CP (HL)
RET NC
INC A
LD L,0x26
CP (HL)
JR NC,gbr_r1
LD A,(HL)
gbr_r1:
LD L,0x1A
LD C,(HL)
gbr_wr:
LD HL,0x23
CP (HL)
JR NC,gbr_wr1
LD (HL),A
gbr_wr1:
LD E,A
LD A,C
LD L,0x1E
CP (HL)
JR C,gbr_wr2
LD (HL),A
gbr_wr2:
LD A,C
LD (0xE7),A
LD (LB5_ABD3),A
SUB E
CP 16
LD A,C
LD C,E
LD E,A
LD A,(LB5_ABC0)
LB5_BDC7:
@J C LB5d_8491
LD (0x16),A
LB5_BDBE:
@J  LB5_9762
; d_a1 (A) against d_a0 (HL = &24); d_b0 against d_b1 (HL = &21); C = d_y (A too)
gbr_k20:
LD A,(0x20)
LD HL,0x24
CP (HL)
RET
gbr_k25:
LD A,(0x25)
LD HL,0x21
CP (HL)
RET
gbr_cy:
LD A,(LB5_ABC2)
LD C,A
RET
gbr_bt:
DW LB5_9A40,LB5d_8F40,szsl0,szsr0,gbr_s2l1,LB5_BF40,szsl1,szsr1
gbr_s2l:
DW 0
gbr_s2r:
DW 0
gbr_sl:
DW 0
gbr_sr:
DW 0''')

# R_S2L1 (buffer 1's second-disc left ends, 192 bytes; BBC B5 &9B40, dropped in 63_data): fixed data, read only
# through gbr_bt above.  (The XDATA number is only an identity: low byte 7, size < 200, so not page-aligned.)
XDATA.append((0x0B07,['gbr_s2l1:','  DS 192,0'],False))

# ---- R_RESETBUF (99E1-9A3B): this buffer's R_DIRTYL/R_DIRTYR (two 192-byte tables at &11F5 + &300 x buffer: FF, 0),
# R_DISCR (szsr0 / szsr1: 0) and R_DISCL (szsl0 / szsl1: FF), page-aligned chunks (22_raster3: the old-span arrays), and
# R_BDN; then r7_reset1's per-buffer bytes.  Exit X = buffer
# (callers: R_INIT, which pops A next, and T_RESETBUF, which calls k_clear next: Y and A are reloaded).
O('B5',0x99E1,0x9A3B,'''ASSERT HIGH(LB5_99CA)==HIGH(LB5_99CA+15)
LD A,(LB5_99C9)
LD C,A
LD HL,0x11F5
LD DE,LB5_9000
OR A
JR Z,gbr_rb0
LD H,0x14
LD DE,LB5_9300
gbr_rb0:
LD A,0xFF
LD B,192
gbr_rb1:
LD (HL),A
INC HL
DJNZ gbr_rb1
XOR A
LD B,192
gbr_rb2:
LD (HL),A
INC HL
LD (DE),A
INC DE
DJNZ gbr_rb2
ASSERT LOW(szsr0)==0 && LOW(szsr1)==0 && LOW(szsl0)==0 && LOW(szsl1)==0
LD HL,szsl0
LD DE,szsr0
BIT 0,C
JR Z,$+6
LD H,HIGH(szsl1)
LD D,HIGH(szsr1)
LD B,192
gbr_rb3:
LD (HL),0xFF
INC L
LD (DE),A
INC E
DJNZ gbr_rb3
DEC A
LD D,B
LD HL,LB5_99CA
ADD HL,BC
LD (HL),A
INC L
INC L
LD (HL),B
INC L
INC L
LD (HL),A
INC L
INC L
LD (HL),B
INC L
INC L
LD (HL),B
INC L
INC L
LD (HL),B
INC L
INC L
INC L
INC L
LD (HL),B
LD HL,0x1115
ADD HL,BC
LD (HL),A
INC L
INC L
LD (HL),B
INC L
INC L
LD (HL),B
RET''')

# ---- R_INIT (BDF5-BE3B): exit A = &FF, X = 0, Y = &FF (k_clear's), carry set, as the 6502 (T_INIT's tback
# passes A and the carry on).  The override ends at BE3A, its RTS: the emitter's skip to the end address would
# swallow the 9925.. block that follows BE3B in the source (another ORG), so the code falls into that RET.
O('B5',0xBDF5,0xBE3A,'''LD HL,0xFE01
LD (0x0A),HL
LD H,0xBF
LD (0x0C),HL
LD A,0xFF
LD (0x1BB9),A
LD (0x1133),A
LD (LB5_99D6),A
XOR A
LD (0x1134),A
LD (0x17F5),A
LD (0x1BB8),A
LD (0x0FC8),A
LD (LB5_99D7),A
INC A
gbr_ib:
PUSH AF
@C LB5_9660
@C LB5_99E1
POP AF
DEC A
JP P,gbr_ib
@C LB5d_8F22
LD HL,0x10BF
LD BC,0xC0FF
gbr_il:
LD (HL),C
LD H,0x1D
LD (HL),D
LD H,0x10
DEC L
DJNZ gbr_il
LD A,C
LD C,B
SCF''')

# ---- rl_mdq / rl_mdqa / rl_long (9925-99C9: the long line's 32-bit step and its plot loop; cold).
# rl_mdq: rp_mul16, then rp_m3..m0 += rl_t sign-extended, then rp_div32 (X = 0 on exit, Y kept).
# rl_long: X = rl_mo / 2 (0: x major, 1: y major) indexes l_x0/l_y0 (&18/&19).
O('B5',0x9925,0x99C9,'''@C LB5_98B9
PUSH DE
LD DE,(LB5_B0F8)
LD A,D
RLA
SBC A,A
LD C,A
LD B,A
LD HL,(LB5_98AF)
ADD HL,DE
LD (LB5_98AF),HL
LD HL,(LB5_98B1)
ADC HL,BC
LD (LB5_98B1),HL
POP DE
LD B,0
LB5_9951:
@J  LB5_98EE
LB5_9954:
LD HL,(LB5_B0EA)
LD (LB5_98B7),HL
LD HL,(LB5_B0EC)
LD (LB5_98B3),HL
JR LB5_9925
LB5_996F:
LD (LB5_B0F9),A
LD A,(0x1C)
LD (LB5_B0F8),A
LD A,(LB5_B0FA)
SRL A
LD C,A
gbr_ll:
LD D,B
LD A,(0x19)
LD E,A
LD A,(0x18)
PUSH BC
LD C,A
@C LB5_AFC0
POP BC
LD HL,0x1E
DEC (HL)
RET Z
LD A,0x18
ADD A,C
LD L,A
INC (HL)
LD HL,(LB5_B0F8)
LD DE,(LB5_B0EC)
ADD HL,DE
LD (LB5_B0F8),HL
BIT 7,H
JR NZ,gbr_ll
LD DE,(LB5_B0EA)
OR A
SBC HL,DE
LD (LB5_B0F8),HL
LD A,C
XOR 1
ADD A,0x18
LD L,A
LD H,B
LD A,(LB5_B0FB)
RLA
JR C,gbr_lmd
INC (HL)
JR gbr_ll
gbr_lmd:
DEC (HL)
JR gbr_ll''')

# ---- R_DOT (B3C0-B3FC) with r_dotg, r_pclip and r_pm in it: their only callers were each other (R_DOT -> r_pclip,
# r_pm, r_dotg; r_dotg -> r_pclip), so B1C0-B1FC and AEC0-AEF5 are left empty.  A = size (1-3), X, Y; nothing is
# live at the exits (T_DOT's callers f_dots, f_sdot, F_PDOT reload).  r_dotg's r_dsz/r_dx/r_dy (written before
# every read) are not kept: the size stays in RZ_T5 (R_DOT's own store), X and Y in C and E (r_psetm keeps them).
# (R4) r_dotg's fast path (both pixels of a row in one byte and the dot inside the window: one masked write a row)
# gone: every pixel by r_pclip (the same bytes, extents and exits; 0.07 dots/iter)
# (R6) the window as immediates (2, 253, 1, 191): T_DOT runs only in F_FRAME (f_dots, f_sdot, and F_PDOT inside
# T_GAME's PTCLS, which writes P = R_CT only: F_PDOT puts back GPCT = 1); the exits' carry kept (PTCLS's DORND)
O('B5',0xB3C0,0xB3FC,'''ASSERT HIGH(LB5_99CA)==HIGH(LB5_99CA+3)
LD (0x25),A
CP 2
JR C,gbr_pc
gbr_gen:
CALL gbr_pc
LD A,(0x25)
CP 2
RET C
INC C
CALL NZ,gbr_pc
DEC C
LD A,(0x25)
CP 3
RET C
INC E
RET Z
CALL gbr_pc
INC C
RET Z
gbr_pc:
LD A,C
CP 2
RET C
LD A,253
CP C
RET C
LD A,E
CP 1
RET C
LD A,191
CP E
RET C
LD B,HIGH(LB5_9E00)
LD A,(BC)
DEC B
LD L,A
LD A,(BC)
LD B,0
AND L
LD (0x26),A
gbr_pm:
LD A,(LB5_99C9)
ADD A,LOW(LB5_99CA)
LD L,A
LD H,HIGH(LB5_99CA)
LD A,E
CP (HL)
JR NC,gbr_pm1
LD (HL),A
gbr_pm1:
INC L
INC L
CP (HL)
JR C,gbr_pm2
LD (HL),A
gbr_pm2:
LB5_AEF1:
@J  LB5_AFC8''')
O('B5',0xB1C0,0xB1FC,'')     # r_dotg: in R_DOT above
O('B5',0xAEC0,0xAEF5,'')     # r_pclip, r_pm: in R_DOT above

# ---- r_div8 (9840-9861): RZ_T6 = A / r_v0 (8 steps), remainder in A (its caller stores it), r_m0 = RZ_T6,
# RZ_T7 = r_v0; Y kept.  (X, the 6502's quotient copy, is dead at the only caller, A &88D5.)
O('B5',0x9840,0x9861)        # (no caller left: A &88D5 is hand-written)

# ---- r_smx (AAD2-AAF4): entered from 22_raster3's rzm1 (JP NZ) with A = r_dl[X]; r_dr's page is r_dl's + 1
# (the operand OB5d_8287 holds r_dl), its low byte &B5.  Exits as the 6502: r_dmgd with r_dsub+1, or r_gd1 with
# A = Y = X.
O('B5',0xAAD2,0xAAF4,'''DEC A
LD H,HIGH(LB7_BF00)
LD L,C
CP (HL)
JR Z,gbr_sms
JR NC,gbr_smf
LD A,(OB5d_8287+1)
INC A
LD H,A
LD L,0xB5
ADD HL,BC
LD A,(HL)
LD H,0x0F
LD L,C
CP (HL)
JR C,gbr_smf
gbr_sms:
LD HL,LB5_AAC4
INC (HL)
LB5_AAEC:
@J  LB5d_82C2
gbr_smf:
LD A,C
LD E,A
LB5_AAF1:
@J  LB5d_82CD''')

# ---- R_SPAN (B0C0-B0D9): r_rowset (RZ_Y = Y) in line; exits are dead (the sights' hztk and T_SPAN's tback reload).
O('B5',0xB0C0,0xB0D9,'''LD HL,0xE6
LD A,(0xE7)
CP (HL)
RET C
LD A,E
LD (0x17),A
RRA
LD A,(6)
JR NC,gbr_sp1
LD A,(7)
gbr_sp1:
LD (0x16),A
LD C,(HL)
LB5_B0D5:
@J  LB5_9762''')

# ---- r_bcols (B4D2-B4E9): RRA for LSR (A is reloaded), carry = Y bit 0 on exit as the 6502.
O('B5',0xB4D2,0xB4E9,'''LD A,E
RRA
LD A,(14)
JR NC,LB5_B4DA
LD A,(15)
LB5_B4DA:
LD (LB5_ABE3),A
LD A,(0x17F6)
JR NC,LB5_B4E5
LD A,(0x17F7)
LB5_B4E5:
LD (LB5_ABE4),A
RET''')

# ---- r_dp1 (B5C0-B5C5, then 20_raster's B5C5 override, then B5DF-B5F4): RZ_Y = Y, RZ_COL = 0; the rows' extent.
O('B5',0xB5C0,0xB5C5,'''LD A,E
LD (0x17),A
XOR A
LD (0x16),A''')
O('B5',0xB5DF,0xB5F4,'''LD HL,LB5_99D6
LD A,E
CP (HL)
JR NC,gbr_dp1
LD (HL),E
gbr_dp1:
INC HL
CP (HL)
JR C,gbr_dp2
LD (HL),E
gbr_dp2:
LD A,(0xE6)
LD C,A
LB5_B5F1:
@J  LB5_9762''')
