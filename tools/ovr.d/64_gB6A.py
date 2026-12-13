# Polygon window (map A, ANDY): the 16-bit polygon path and the line set-up, by hand (label prefix gba).
# R_POLY's 16-bit path (xok onwards: y scan, row range, the two sides' edge walks), r7_e16 (an edge's row range and
# the choice between the 8-bit stepper and the 16-bit one), r7_go8 (the 8-bit stepper: r_lz / r_lsh), r7_esgen
# (an edge's slope and start), R_LINE (trivial accept), rl_line (the unclipped line's set-up) and rl_gen (the
# clipped line's set-up). Every caller of r7_e16, r7_go8 and the line pieces is here, so they take registers:
#   r7_e16: E = i0, C = i1 (LA_857C/D, r7_i0/i1, now hold the side's table pointer: r_ta &1135 or r_tb &0F00, so
#   the 6502's SMC of r_lz_t / r_lsh_t / r7_x16_t / r7_x16_f and r_exj (OA_82C8, read by nobody) is not needed).
#   r7_esgen (LA_8843, also called by 60_frame's gzp_e8c): Y = E (i0, kept), X = C (i1); writes r7_edy, r7_ea/eq,
#   r7_eb/er (LA_8568/8571/8573, read by gzp_e8c), RZ_SA, RZ_TA as the 6502; the quotient and remainder of
#   eadx / edy always by rp_div32 (the 6502's r_div8 when both are 8-bit gives the same q and r).
# Steppers: x += ea, plus 1 when TA - eb borrows (then TA += edy); the 6502's carry after that add-back is always 1
# (0 <= TA < edy and eb <= edy), which the Z80 loops use.
# R_LINE's callers (f_line8, fit3, fpo1 through T_LINE) read no register after it, so its exits keep none.
# (R6) The clip window (R_CL, R_CR, R_CT, R_CB at &0A-&0D) is 2, 253, 1, 191 wherever this code runs: R_POLY and
# R_LINE are reached only through T_POLY / T_LINE from F_FRAME's drawing (f_ships, ff_lin, f_lines, f_lasers, f_flt),
# which sets it (ff5); nothing else writes it there but F_PDOT, whose R_CT is GPCT = 1 (raster R5's (W)).  So the
# window reads are immediates, and r_cr1 (&0FCF, still stored for 60_frame's fzq) is 254.
for _a in (0x8568,0x8569,0x856A,0x856C,0x856E,0x8570,0x8571,0x8572,0x8573,0x8575,0x8576,0x8577,0x8579,0x857A,0x857B,0x857C):
    refs['A'].add(_a)
for _a in (0x98AF,0x98B1,0x98B3,0x98B5,0x98B7,0x99C9,0x99CA,0x99CC,0xB0E1,0xB0E2,0xB0E3,0xB0E4,0xB0E5,0xB0E6,0xB0E8,
           0xB0EA,0xB0EC,0xB0EE,0xB0F0,0xB0F2,0xB0F4,0xB0F6,0xB0F8,0xB0FA,0xB0FB,0xB0FC,0xB0FE):
    refs['B5'].add(_a)
# carry = signed less, after a high-byte SUB/SBC
_slt='JP PO,$+5\nXOR 0x80\nRLA\n'

# ---- r7_go8s / r7_go8 (A 83CE-842A): the 8-bit stepper. Rows T3..T2-1 (T3 < T2), x from T0 (r7_go8s: = RZ_SA),
# T1 = edy (in E only: (R6) RZ_T1 &21 is not stored, the census finds no read), table pointer at LA_857C.
O('A',0x83CE,0x842A,'''LD A,(0x18)
LD (0x20),A
LA_83D2:
LD A,(LA_8568)
LD E,A
LD A,(0x23)
LD C,A
LD A,(0x22)
SUB C
LD B,A
LD HL,(LA_857C)
LD A,L
ADD A,C
LD L,A
LD A,(LA_8571)
LD C,A
LD A,(LA_8573)
LD D,A
OR A
JR NZ,gba_g8s
LD A,(0x20)
gba_g8z:
LD (HL),A
INC L
ADD A,C
DJNZ gba_g8z
RET
gba_g8s:
LD A,(0x1A)
EX AF,AF'
LD A,(0x20)
gba_g8l:
LD (HL),A
INC L
DEC B
JR Z,gba_g8x
EX AF,AF'
SUB D
JR NC,gba_g8n
ADD A,E
EX AF,AF'
INC A
ADD A,C
JR gba_g8l
gba_g8n:
EX AF,AF'
ADD A,C
JR gba_g8l
gba_g8x:
LD D,B
RET''')

# ---- r7_e16 (A 857E-86B7): E = i0, C = i1
O('A',0x857E,0x86B7,f'''LD IXL,E
LD IXH,C
LD H,0x0E
LD A,C
ADD A,0xE0
LD L,A
LD E,(HL)
SET 4,L
LD D,(HL)
LD A,IXL
ADD A,0xE0
LD L,A
LD A,(HL)
SUB E
SET 4,L
LD A,(HL)
SBC A,D
{_slt}JR NC,gba_eo
LD A,(0x0FCD)
BIT 7,D
JR NZ,gba_eo
INC D
DEC D
JR NZ,gba_e1
CP E
JR C,gba_e1
LD A,E
gba_e1:
LD (0x22),A
LD D,(HL)
RES 4,L
LD E,(HL)
LD A,(0x0FCB)
BIT 7,D
JR NZ,gba_e2
INC D
DEC D
JR NZ,gba_eo
CP E
JR NC,gba_e2
LD A,E
gba_e2:
LD (0x23),A
LD HL,0x22
CP (HL)
JR NC,gba_eo
LD (0x17),A
LD C,IXH
LD E,IXL
@C LA_8843
LD A,(LA_8569)
OR A
JR NZ,gba_eg
LD A,IXL
CALL gba_ck
JR NZ,gba_eg
LD A,IXH
CALL gba_ck
JR NZ,gba_eg
@J  LA_83CE
gba_eo:
LD D,0
RET
; Z if vertex A is inside CL..r_cr1 (x high byte 0)
gba_ck:
ADD A,0xD0
LD L,A
LD H,0x0E
LD A,(HL)
OR A
RET NZ
RES 4,L
LD A,254
CP (HL)
JR C,gba_ck1
LD A,(HL)
CP 2
JR C,gba_ck1
XOR A
RET
gba_ck1:
OR 1
RET
; the 16-bit stepper (gen): Y in E, T4 at &24
gba_eg:
XOR A
LD (0x24),A
LD A,(LA_8569)
OR A
JR NZ,gba_eg1
LD A,IXH
CALL gba_ck
JR NZ,gba_eg1
LD HL,0x24
DEC (HL)
gba_eg1:
LD A,(0x23)
LD E,A
LD D,0
gba_egl:
LD HL,(0x18)
LD A,H
RLA
JR C,gba_eglo
LD A,L
INC H
DEC H
JR NZ,gba_eghi
CP 2
JR C,gba_eglo
CP 254
JR C,gba_egin
gba_eghi:
LD A,(LA_8572)
RLA
LD A,254
JR NC,gba_egf
JR gba_egs
gba_eglo:
LD A,(LA_8572)
RLA
LD A,2
JR C,gba_egf
JR gba_egs
gba_egin:
LD HL,0x24
BIT 7,(HL)
JR NZ,gba_egw
gba_egs:
CALL gba_egp
RET C
PUSH DE
LD HL,(0x1A)
LD DE,(LA_8573)
SBC HL,DE
JR NC,gba_egn
LD DE,(LA_8568)
ADD HL,DE
gba_egn:
LD (0x1A),HL
LD HL,(0x18)
LD DE,(LA_8571)
ADC HL,DE
LD (0x18),HL
POP DE
JR gba_egl
gba_egf:
CALL gba_egp
JR NC,gba_egf
RET
gba_egw:
LD (0x20),A
LD A,E
LD (0x23),A
@J  LA_83D2
; table[Y] = A, Y += 1; carry set when Y reaches T2
gba_egp:
LD C,A
LD HL,(LA_857C)
LD A,L
ADD A,E
LD L,A
LD (HL),C
INC E
LD A,(0x22)
DEC A
CP E
LD A,C
RET''')

# ---- xok .. rl_gen (A 86F5-8D98)
_XOK=f'''PUSH DE
LD HL,0x0EF0
LD D,(HL)
LD B,D
LD L,0xE0
LD E,(HL)
LD C,E
LD A,L
LD IXL,A
LD A,(LA_8575)
DEC A
JR Z,gba_xr
LD IXH,A
gba_xl:
INC L
LD A,(HL)
SUB E
SET 4,L
LD A,(HL)
SBC A,D
{_slt}JR NC,gba_xge
LD D,(HL)
RES 4,L
LD E,(HL)
LD A,L
LD IXL,A
JR gba_xnx
gba_xge:
RES 4,L
LD A,C
SUB (HL)
SET 4,L
LD A,B
SBC A,(HL)
{_slt}JR NC,gba_xn0
LD B,(HL)
RES 4,L
LD C,(HL)
gba_xn0:
RES 4,L
gba_xnx:
DEC IXH
JR NZ,gba_xl
gba_xr:
LD A,IXL
SUB 0xE0
LD (LA_8576),A
LD A,D
OR A
JR NZ,gba_xr1
LD A,191
CP E
JR C,gba_out
LD A,1
CP E
JR NC,gba_xys
LD A,E
JR gba_xys
gba_xr1:
RLA
JR NC,gba_out
LD A,1
gba_xys:
LD (0x0FCB),A
LD A,B
OR A
JR Z,gba_xr2
RLA
JR C,gba_out
LD A,191
JR gba_xyl
gba_xr2:
LD A,(0x0FCB)
CP C
JR NC,gba_out
LD A,C
DEC A
CP 191
JR C,gba_xyl
LD A,191
gba_xyl:
LD (0x0FCC),A
INC A
LD (0x0FCD),A
LD (LA_8579),BC
LD A,254
LD (0x0FCF),A
LD BC,0x0001
LD HL,0x1135
CALL gba_xs
LD C,0xFF
LD HL,0x0F00
CALL gba_xs
XOR A
LD (0x0FCE),A
INC A
POP DE
RET
gba_out:
POP DE
LD B,0
XOR A
RET
; one side: C = step (1 or -1), HL = the table
gba_xs:
LD (LA_857C),HL
LD A,C
LD (LA_8577),A
LD A,(LA_8575)
LD (LA_857B),A
LD A,(LA_8576)
gba_xsl:
LD C,A
ADD A,0xE0
LD L,A
LD H,0x0E
LD A,(LA_8579)
CP (HL)
JR NZ,gba_xs1
SET 4,L
LD A,(LA_857A)
CP (HL)
RET Z
gba_xs1:
LD HL,LA_857B
DEC (HL)
RET M
LD E,C
LD A,(LA_8577)
ADD A,C
LD HL,LA_8575
CP (HL)
JR C,gba_xs2
INC A
LD A,0
JR NZ,gba_xs2
LD A,(HL)
DEC A
gba_xs2:
LD C,A
LD D,0
PUSH BC
@C LA_857E
POP BC
LD A,C
JR gba_xsl
; r7_esgen: Y = E = i0 (kept), X = C = i1
LA_8843:
PUSH DE
LD B,E
LD H,0x0E
LD A,B
ADD A,0xE0
LD L,A
LD E,(HL)
SET 4,L
LD D,(HL)
LD A,C
ADD A,0xE0
LD L,A
LD A,(HL)
SET 4,L
LD H,(HL)
LD L,A
OR A
SBC HL,DE
LD (LA_8568),HL
LD A,(0x17)
LD L,A
LD H,0
OR A
SBC HL,DE
LD (LA_856A),HL
LD H,0x0E
LD A,B
ADD A,0xC0
LD L,A
LD E,(HL)
SET 4,L
LD D,(HL)
LD (LA_856C),DE
LD A,C
ADD A,0xC0
LD L,A
LD A,(HL)
SET 4,L
LD H,(HL)
LD L,A
XOR A
SBC HL,DE
JP P,gba_sp
EX DE,HL
LD H,A
LD L,A
OR A
SBC HL,DE
DEC A
gba_sp:
LD (LA_8570),A
LD (LA_856E),HL
LD (LB5_98AF),HL
LD HL,0
LD (LB5_98B1),HL
LD HL,(LA_8568)
LD (LB5_98B3),HL
@C LB5_98EE
LD HL,(LB5_98AF)
LD DE,(LB5_98B1)
LD A,(LA_8570)
OR A
JR Z,gba_sst
LD A,D
OR E
JR NZ,gba_srn
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
JR gba_sst
gba_srn:
LD A,L
CPL
LD L,A
LD A,H
CPL
LD H,A
PUSH HL
LD HL,(LA_8568)
SBC HL,DE
EX DE,HL
POP HL
gba_sst:
LD (LA_8571),HL
LD (LA_8573),DE
LD HL,(LA_856A)
LD A,H
OR L
JR NZ,gba_sk
LD D,H
LD E,L
JR gba_sk0
gba_sk:
LD (LB5_98B7),HL
LD HL,(LA_856E)
LD (LB5_98B5),HL
@C LB5_98B9
LD HL,(LA_8568)
LD (LB5_98B3),HL
@C LB5_98EE
LD A,(LA_8570)
OR A
JR NZ,gba_skn
LD HL,(LB5_98B1)
LD A,H
OR L
JR Z,gba_skz
EX DE,HL
LD HL,(LA_8568)
SBC HL,DE
SCF
gba_skz:
LD DE,(LB5_98AF)
gba_sk0:
LD (0x1A),HL
LD HL,(LA_856C)
ADC HL,DE
gba_ssa:
LD (0x18),HL
POP DE
LD B,0
RET
gba_skn:
LD HL,(LB5_98B1)
LD (0x1A),HL
LD HL,(LA_856C)
LD DE,(LB5_98AF)
SBC HL,DE
JR gba_ssa
; R_LINE: all four ends inside the window -> rl_line, else rl_gen
LA_8A48:
LD A,(0x0FC1)
LD HL,0x0FC3
OR (HL)
LD L,0xC5
OR (HL)
LD L,0xC7
OR (HL)
JR NZ,gba_lg
LD HL,0xFD02
LD A,(0x0FC0)
CALL gba_lck
JR C,gba_lg
LD A,(0x0FC4)
CALL gba_lck
JR C,gba_lg
LD HL,0xBF01
LD A,(0x0FC2)
CALL gba_lck
JR C,gba_lg
LD A,(0x0FC6)
CALL gba_lck
@J NC LA_8DD2
JR gba_lg
; carry if A is outside L..H
gba_lck:
CP L
RET C
SCF
SBC A,H
CCF
RET
; rl_gen: the clipped line
gba_lg:
LD HL,(0x0FC2)
LD DE,(0x0FC6)
LD A,L
SUB E
LD A,H
SBC A,D
{_slt}JR C,$+3
EX DE,HL
LD A,1
BIT 7,H
JR NZ,gba_lt1
INC H
DEC H
JR NZ,gba_lyn
CP L
JR NC,gba_lt1
LD A,L
gba_lt1:
LD C,A
BIT 7,D
JR NZ,gba_lyn
LD A,191
INC D
DEC D
JR NZ,gba_lb1
CP E
JR C,gba_lb1
LD A,E
gba_lb1:
CP C
JR C,gba_lyn
LD E,A
LD HL,LB5_99CC
LD A,(LB5_99C9)
OR A
JR Z,$+3
INC HL
LD A,E
CP (HL)
JR C,$+3
LD (HL),A
DEC HL
DEC HL
LD A,C
CP (HL)
JR NC,$+3
LD (HL),A
gba_lyn:
LD HL,(0x0FC4)
LD DE,(0x0FC0)
OR A
SBC HL,DE
LD (LB5_B0E2),HL
CALL gba_abs
LD (LB5_B0E6),HL
LD HL,(0x0FC6)
LD DE,(0x0FC2)
OR A
SBC HL,DE
LD (LB5_B0E4),HL
CALL gba_abs
EX DE,HL
LD HL,(LB5_B0E6)
LD (LB5_B0E8),DE
LD BC,0
OR A
SBC HL,DE
JR NC,$+4
LD C,2
LD A,C
LD (LB5_B0FA),A
LD A,(LB5_B0E3)
LD HL,LB5_B0E5
XOR (HL)
LD (LB5_B0FB),A
LD HL,LB5_B0E6
ADD HL,BC
LD E,(HL)
INC HL
LD D,(HL)
LD (LB5_B0EA),DE
SRL D
RR E
LD (LB5_B0EE),DE
LD HL,LB5_B0E8
OR A
SBC HL,BC
LD E,(HL)
INC HL
LD D,(HL)
LD (LB5_B0EC),DE
LD HL,0xFD02
LD DE,0xBF01
INC C
DEC C
JR Z,$+3
EX DE,HL
LD (LB5_B0FC),HL
LD (LB5_B0FE),DE
LD HL,LB5_B0E3
ADD HL,BC
LD A,(HL)
RLA
LD A,C
JR NC,$+4
OR 4
LD E,A
LD D,0
LD HL,0x0FC0
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (LB5_B0F0),HL
LD A,E
XOR 2
LD E,A
LD HL,0x0FC0
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (LB5_B0F2),HL
LD A,C
XOR 2
LD HL,LB5_B0FB
BIT 7,(HL)
JR NZ,$+4
OR 1
LD (0x22),A
LD A,(LB5_B0FC)
LD L,A
LD H,0
LD DE,(LB5_B0F0)
SBC HL,DE
BIT 7,H
JR Z,$+5
LD HL,0
LD (LB5_B0F4),HL
LD HL,(LB5_B0FE)
CALL gba_lmn
@J M gba_le0
JR Z,gba_le0
EX DE,HL
LD HL,(LB5_B0EC)
OR A
SBC HL,DE
@J C gba_lno
LD HL,(LB5_B0EC)
LD DE,(LB5_B0EE)
SCF
SBC HL,DE
LD (LB5_B0F8),HL
@C LB5_9954
LD HL,(LB5_98AF)
LD DE,(LB5_B0F4)
OR A
SBC HL,DE
JR C,gba_le0
ADD HL,DE
LD (LB5_B0F4),HL
gba_le0:
LD A,(LB5_B0FC+1)
LD L,A
LD H,0
LD DE,(LB5_B0F0)
OR A
SBC HL,DE
@J M gba_lno
LD DE,(LB5_B0EA)
EX DE,HL
OR A
SBC HL,DE
ADD HL,DE
JR C,$+3
EX DE,HL
LD (LB5_B0F6),HL
LD HL,(LB5_B0FE)
LD A,L
LD L,H
LD H,A
CALL gba_lmn
@J M gba_lno
LD DE,(LB5_B0EC)
OR A
SBC HL,DE
JR NC,gba_lx0
ADD HL,DE
INC HL
LD (LB5_98B5),HL
LD HL,(LB5_B0EE)
LD A,L
CPL
LD L,A
LD A,H
CPL
LD H,A
LD (LB5_B0F8),HL
@C LB5_9954
LD HL,(LB5_98AF)
LD DE,(LB5_B0F6)
OR A
SBC HL,DE
JR NC,gba_lx0
ADD HL,DE
LD (LB5_B0F6),HL
gba_lx0:
LD HL,(LB5_B0F6)
LD DE,(LB5_B0F4)
OR A
SBC HL,DE
JR C,gba_lno
LD A,D
OR E
JR NZ,gba_lfq
LD (LB5_98AF),DE
LD HL,(LB5_B0EE)
LD (LB5_98B1),HL
JR gba_lqd
gba_lno:
LD D,0
RET
gba_lfq:
LD (LB5_98B5),DE
LD HL,(LB5_B0EC)
LD (LB5_98B7),HL
LD HL,(LB5_B0EE)
LD (LB5_B0F8),HL
LD HL,(LB5_B0EA)
LD (LB5_98B3),HL
@C LB5_9925
gba_lqd:
LD A,(LB5_B0F6)
LD HL,LB5_B0F4
SUB (HL)
INC A
LD (0x1E),A
LD A,(LB5_B0F0)
ADD A,(HL)
LD E,A
LD A,(LB5_B0FB)
RLA
LD A,(LB5_B0F2)
LD HL,LB5_98AF
JR C,$+5
ADD A,(HL)
JR $+3
SUB (HL)
LD D,A
LD A,(LB5_B0FA)
OR A
JR Z,gba_lqe
LD A,D
LD D,E
LD E,A
gba_lqe:
LD (0x18),DE
LD HL,(LB5_98B1)
LD DE,(LB5_B0EA)
SBC HL,DE
LD A,L
LD (0x1C),A
LD A,D
LD D,0
OR A
LD A,H
@J NZ LB5_996F
LD A,(0x18)
LD (0x21),A
LD A,(LB5_B0EC)
LD (0x1F),A
LD A,E
LD (0x20),A
@J  LA_8E46
; HL = |HL|
gba_abs:
BIT 7,H
RET Z
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
RET
; rp_ma = rl_s >= 0 ? L - rl_n0 : rl_n0 - H (16-bit), S/Z from it
gba_lmn:
LD DE,(LB5_B0F2)
LD A,(LB5_B0FB)
RLA
JR C,gba_lmn1
LD H,0
OR A
SBC HL,DE
JR gba_lmn2
gba_lmn1:
LD L,H
LD H,0
EX DE,HL
OR A
SBC HL,DE
gba_lmn2:
LD (LB5_98B5),HL
RET'''
O('A',0x86F5,0x8D98,_XOK)
# rl_lpat (A 8D98-8DD2, 20_raster): its only callers (rl_line, rl_gen) are above and store rl_lbuf themselves
O('A',0x8D98,0x8DD2,'')

# ---- rl_line (A 8DD2-8E46): falls into rl_lgo (LA_8E46, 20_raster).  (R5) rl_b (LB5_B0E1, the line's buffer) is no
# longer stored here or in rl_gen: the native rl_lgo / rl_long never read it (no reference, no read in the cov sessions)
O('A',0x8DD2,0x8E46,'''LD A,(0x0FC0)
LD E,A
LD A,(0x0FC2)
LD D,A
LD A,(0x0FC4)
LD L,A
LD A,(0x0FC6)
LD H,A
SUB D
JR NC,$+4
NEG
LD C,A
LD A,L
SUB E
JR NC,$+4
NEG
LD B,A
CP C
JR NC,gba_rx
LD A,H
CP D
JR NC,$+3
EX DE,HL
LD A,L
CP E
CCF
LD A,0
RLA
JR gba_rg
gba_rx:
LD A,L
CP E
JR NC,$+3
EX DE,HL
LD A,B
LD B,C
LD C,A
LD A,H
CP D
CCF
LD A,1
RLA
gba_rg:
LD (0x22),A
LD (0x18),DE
LD (0x1A),HL
LD A,B
LD (0x1F),A
LD A,C
LD (0x20),A
LD A,E
LD (0x21),A
LD A,C
INC A
LD (0x1E),A
LD A,C
SRL A
SUB C
LD (0x1C),A
LD C,H
LD A,D
CP H
JR C,gba_rm
LD C,D
LD A,H
gba_rm:
LD E,A
LD HL,LB5_99CA
LD A,(LB5_99C9)
OR A
JR Z,$+3
INC HL
LD A,E
CP (HL)
JR NC,$+3
LD (HL),A
INC HL
INC HL
LD A,C
CP (HL)
JR C,$+3
LD (HL),A
LD B,0
LD D,B''')
