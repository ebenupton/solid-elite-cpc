# Cold B6 frame-layer code by hand for size (December 2026, gB6 grind; label prefix gbs): the lens flare (R_FLARE and
# its discs/rings, B6 AF5F-B193 + B1C7-B2FB), f_slot, F_DSTAR, the hangar's back wall (f_hback/fh_rect), F_HANGAR/F_HANG0,
# f_abs16/f_winding/f_smul, F_PDOT, F_GUN/F_BOMB; F_INIT (no caller in the port) empty.  None of it runs in the gate's
# flight (f_winding and f_abs16 run for a few ship faces, f_slot under docked/hyperspace star slots).  Rules as
# 70_cold.py: A, X (C), Y (E), carry and memory as the 6502 leaves them at every exit a caller reads; the flare's own
# zero-page temporaries (&0E-&27) are the renderer's scratch and are not all kept as the 6502 leaves them.

for _a in (0xB193,0xB19B,0xB1A3,0xB1AB,0xB1AF,0xB2FB,0xB303,0xB307,0xB30B,0xB30F,0xB318,0xB321,0xB32B,0xB33D,
           0xAF46,0xAF48,0xAF4A,0xBC23,0xBC14,0xB3D6,0xBBFF,0xBBEA,0xB5ED,0xB5F7,0x9A5B):
    refs['B6'].add(_a)
for _a in (0x22C4,0x22BC,0x22BB,0x25C8,0x3677,0x3681,0x22C5):
    refs['M'].add(_a)

# ---- R_FLARE (B6 AF5F): X = this buffer's R_DIRTYL page, Y = its R_DIRTYR page; fl_dx &10, fl_dy &11.  Nine probes of
# the back buffer (CPC layout through zrl/zrh: the 6502's (fl_sp),Y went through zxl to the same byte), then up to 8
# ghosts (discs by rows, dotted rings by points) ORed into it.  Out: C clear (no probe in sight; Y = 0, X = &FF) or C
# set, Y = first row, X = last row, R_XL = 255, R_XR = 0.  The rows' dirty extents through the patched gbs_dl/gbs_dr.
O('B6',0xAF5F,0xB193,'''LD A,E
LD (gbs_dr+2),A
LD A,C
LD (gbs_dl+2),A
CP 0x11
LD A,HIGH(szsl0)
LD H,HIGH(szsr0)
JR Z,$+6
LD A,HIGH(szsl1)
LD H,HIGH(szsr1)
LD (gbs_pl+2),A
LD A,H
LD (gbs_pr+2),A
LD A,(LM_22C4)
CP 128
JR C,$+4
LD A,127
SRL A
LD H,A
SRL A
SRL A
LD L,A
SRL A
LD E,A
LD A,H
ADD A,L
LD (0x13),A
NEG
LD (0x16),A
LD A,H
SUB E
LD (0x14),A
NEG
LD (0x15),A
XOR A
LD (0x12),A
LD (0x17),A
LD B,9
gbs_v1:
LD E,B
LD HL,LB6_B30F-1
ADD HL,DE
LD A,(HL)
ADD A,0x12
LD L,A
LD H,D
LD A,(0x10)
ADD A,(HL)
JP PE,gbs_v8
XOR 0x80
CP 2
JR C,gbs_v8
CP 254
JR NC,gbs_v8
LD C,A
LD HL,LB6_B318-1
ADD HL,DE
LD A,(HL)
ADD A,0x12
LD L,A
LD H,D
LD A,(0x11)
ADD A,(HL)
JP PE,gbs_v8
ADD A,95
CP 191
JR NC,gbs_v8
INC A
LD E,A
LD A,(0x1DE3)
RLA
JR NC,gbs_v2
LD A,C
gbs_pl:
LD HL,szsl0
ADD HL,DE
CP (HL)
JR C,gbs_v2
gbs_pr:
LD HL,szsr0
ADD HL,DE
LD A,(HL)
CP C
JR NC,gbs_v8
gbs_v2:
LD L,E
LD H,HIGH zrl
LD A,C
RRCA
RRCA
AND 63
ADD A,(HL)
INC H
LD H,(HL)
LD L,A
LD A,E
RRCA
EX DE,HL
@C gbs_rd
LD D,0
CPL
JR NC,$+4
XOR 5
LD E,A
LD A,C
AND 3
LD HL,LB6_B30B
CALL gbs_tb
AND E
JR NZ,gbs_v8
LD HL,0x17
INC (HL)
gbs_v8:
DJNZ gbs_v1
LD A,(0x17)
OR A
JR NZ,gbs_fs
LD E,A
LD C,0xFF
RET
gbs_fs:
LD E,A
LD HL,LB6_B321
ADD HL,DE
LD C,(HL)
LD A,(0x10)
CALL gbs_abs
LD L,A
LD A,(0x11)
CALL gbs_abs
ADD A,L
CP 96
JR C,gbs_m2
DEC C
CP 192
JR C,gbs_m2
DEC C
gbs_m2:
LD A,C
LD (gbs_lev),A
LD HL,0x00FF
LD (0x14),HL
LD A,(0x10)
CALL gbs_mi
LD (gbs_sx),DE
LD (gbs_mx),HL
LD A,(0x11)
CALL gbs_mi
LD (gbs_sy),DE
LD (gbs_my),HL
XOR A
LD (0x13),A
gbs_m3:
LD HL,0x13
LD A,(HL)
CP 8
JR NC,gbs_m9
INC (HL)
LD C,A
OR A
JR NZ,gbs_m8
LD A,(LM_22C4)
CP 27
JR NC,gbs_m3
JR gbs_m4
gbs_m9:
LD HL,0x00FF
LD (0xE6),HL
LD A,L
LD HL,(0x14)
LD E,L
LD C,H
LD B,0
LD D,B
SCF
RET
gbs_m8:
LD HL,LB6_B2FB
ADD HL,BC
LD B,(HL)
gbs_m8a:
LD HL,(gbs_sx)
LD DE,(gbs_mx)
OR A
SBC HL,DE
LD (gbs_sx),HL
LD HL,(gbs_sy)
LD DE,(gbs_my)
OR A
SBC HL,DE
LD (gbs_sy),HL
DJNZ gbs_m8a
gbs_m4:
LD D,B
LD HL,LB6_B1A3
ADD HL,BC
LD A,(HL)
LD E,A
AND 0x7F
LD HL,gbs_lev
ADD A,(HL)
JR Z,gbs_m3
JP M,gbs_m3
LD (0x20),A
LD A,(gbs_sx+1)
XOR 0x80
LD (0x16),A
LD A,(gbs_sy+1)
ADD A,96
LD (0x17),A
LD HL,LB6_B19B
ADD HL,BC
LD A,(HL)
LD (0x12),A
LD HL,gbs_m3
PUSH HL
LD HL,LB6_B193
ADD HL,BC
LD A,(HL)
LD (0x0E),A
BIT 7,E
JR Z,gbs_disc
; ---- fl_dots: a dotted ring (fl_ring's points, scale fl_rad), step 2 (index >= 3) or 4
LD E,2
LD A,(0x20)
CP 3
JR NC,$+4
LD E,4
LD A,E
LD (0x18),A
LD A,0xFF
LD (0x20),A
XOR A
LD (0x23),A
LD C,A
gbs_r1:
LD A,C
LD (0x1F),A
LD HL,LB6_B32B
ADD HL,BC
LD E,(HL)
INC HL
LD D,(HL)
LD A,(0x0E)
OR A
JR Z,$+6
SLA E
SLA D
LD (0x19),DE
LD D,B
LD A,(0x16)
ADD A,E
CALL NC,gbs_dcol
LD A,(0x19)
OR A
JR Z,gbs_r2
LD A,(0x16)
LD HL,0x19
SUB (HL)
CALL NC,gbs_dcol
gbs_r2:
LD A,(0x1F)
LD HL,0x18
ADD A,(HL)
LD C,A
CP 18
JR C,gbs_r1
RET
; ---- fl_disc: radius, half-width table, the four row masks, the rows' range, then d = r..0 (fsd0)
gbs_disc:
LD (0x18),A
LD HL,LB6_B1AB
ADD HL,BC
LD L,(HL)
LD H,HIGH(LB6_B33D)
LD (0x19),HL
LD A,(0x20)
ADD A,A
ADD A,A
LD HL,LB6_B1AF
CALL gbs_tbp
LD B,4
gbs_d6:
LD A,B
ADD A,C
NEG
AND 3
ADD A,0x1B
LD E,A
LD A,(0x12)
AND (HL)
LD (DE),A
INC HL
DJNZ gbs_d6
LD HL,0x17
LD A,(HL)
INC L
ADD A,(HL)
CP 192
JR C,$+4
LD A,191
LD L,0x15
CP (HL)
JR C,$+3
LD (HL),A
LD L,0x17
LD A,(HL)
INC L
SUB (HL)
JR C,$+4
JR NZ,$+4
LD A,1
LD L,0x14
CP (HL)
JR NC,$+3
LD (HL),A
LD L,0x18
LD A,(HL)
LD L,0x1F
LD (HL),A
gbs_sd1:
LD A,(0x17)
SUB (HL)
CALL gbs_pat
JR NZ,gbs_sd5
LD A,(0x1F)
LD L,0x17
ADD A,(HL)
CALL gbs_pat
JR Z,gbs_sd8
gbs_sd5:
LD HL,(0x19)
LD A,(0x1F)
ADD A,L
LD L,A
LD A,(HL)
LD C,A
CPL
SCF
LD HL,0x16
ADC A,(HL)
JR C,$+3
XOR A
CP 2
JR NC,$+4
LD A,2
LD (0xE6),A
LD A,C
ADD A,(HL)
JR C,$+6
CP 254
JR C,$+4
LD A,253
LD (0xE7),A
LD L,0xE6
CP (HL)
JR C,gbs_sd8
AND 3
LD HL,LB6_B307
CALL gbs_tb
LD (0x07),A
LD A,(0xE6)
AND 3
LD HL,LB6_B303
CALL gbs_tb
LD (0x06),A
LD A,(0xE6)
CALL gbs_col
LD C,A
LD A,(0xE7)
RRCA
RRCA
AND 63
SUB C
LD (0x23),A
JR NZ,gbs_sd2
LD A,(0x07)
LD HL,0x06
AND (HL)
LD (HL),A
gbs_sd2:
LD A,(0x17)
LD HL,0x1F
SUB (HL)
JR C,gbs_sd3
CALL NZ,gbs_row
gbs_sd3:
LD A,(0x1F)
OR A
JR Z,gbs_sd8
LD HL,0x17
ADD A,(HL)
CP 192
CALL C,gbs_row
gbs_sd8:
LD HL,0x1F
DEC (HL)
JP P,gbs_sd1
RET
; fl_dcol: a ring's column A (2..253): rows gy + dy and gy - dy, one pixel (fl_n = 0, fl_m = &FF)
gbs_dcol:
CP 2
RET C
CP 254
RET NC
LD L,A
LD H,A
LD (0xE6),HL
LD E,A
CALL gbs_col
LD A,E
AND 3
LD HL,LB6_B30B
CALL gbs_tb
LD HL,0x12
AND (HL)
LD (0x06),A
LD A,(0x17)
LD L,0x1A
ADD A,(HL)
CALL gbs_drow
LD A,(0x1A)
OR A
RET Z
LD A,(0x17)
LD HL,0x1A
SUB (HL)
RET C
gbs_drow:
CP 1
RET C
CP 192
RET NC
LD L,0x15
CP (HL)
JR C,$+3
LD (HL),A
DEC L
CP (HL)
JR NC,gbs_row1
LD (HL),A
JR gbs_row1
; fl_row: row A if its mask (fl_pat) is not zero; fl_row1: row A with mask fl_m (&20): dirty extents, then the
; span's bytes: column (&27) .. + n (&23), last with fl_rq AND m, middle with m, first with fl_lq AND m (n = 0: one
; byte, fl_lq AND m).  Leaves B = D = 0.
gbs_row:
LD E,A
CALL gbs_pat
RET Z
LD (0x20),A
LD A,E
gbs_row1:
LD E,A
LD A,(0xE6)
gbs_dl:
LD HL,0x11F5
ADD HL,DE
CP (HL)
JR NC,$+3
LD (HL),A
LD A,(0xE7)
gbs_dr:
LD HL,0x12B5
ADD HL,DE
CP (HL)
JR C,$+3
LD (HL),A
; (wr9) the flare's back-buffer accesses are one piece, gbs_rd (a probe's byte, DE = its address) and gbs_wr (a
; row's span ORed in), reached only by @C / @J: the rest of R_FLARE need not sit beside the screen (bank 7)
@J  gbs_wr
gbs_rd:
LD A,(DE)
RET
gbs_wr:
LD L,E
LD H,HIGH zrl
LD A,(0x27)
ADD A,(HL)
INC H
LD H,(HL)
LD L,A
LD A,(0x20)
LD C,A
LD A,(0x23)
OR A
JR Z,gbs_o9
LD B,A
ADD A,L
LD L,A
LD A,(0x07)
AND C
OR (HL)
LD (HL),A
JR gbs_o3
gbs_o2:
LD A,(HL)
OR C
LD (HL),A
gbs_o3:
DEC L
DJNZ gbs_o2
gbs_o9:
LD A,(0x06)
AND C
OR (HL)
LD (HL),A
RET
; A = the byte column of pixel A, also in &27
gbs_col:
RRCA
RRCA
AND 63
LD (0x27),A
RET
; A = fl_pat[A AND 3], Z from it
gbs_pat:
AND 3
ADD A,0x1B
LD L,A
LD H,0
LD A,(HL)
OR A
RET
; A = (HL + A); gbs_tbp: HL = HL + A
gbs_tb:
CALL gbs_tbp
LD A,(HL)
RET
gbs_tbp:
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
RET
gbs_abs:
OR A
RET P
NEG
RET
; DE = A * 256, HL = A * 32 (signed)
gbs_mi:
LD D,A
LD E,0
LD L,A
RLA
SBC A,A
LD H,A
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
RET
gbs_sx:
DW 0
gbs_sy:
DW 0
gbs_mx:
DW 0
gbs_my:
DW 0
gbs_lev:
DB 0''')
O('B6',0xB1C7,0xB2FB,'')

# ---- f_slot (B6 AEB1): the box round F_SLV's 4 vertices (x: F_SLV+0..3 / +16..19 high, y: +32..35 / +48..51 high,
# clamped to 0..255; min - 1 when not 0) in r_sbb; the stars inside it are hidden (R_SS = 0) for T_STARPLOT, then put
# back from r_ssv.  Out: X = &FF; Y and carry as T_STARPLOT leaves them.
O('B6',0xAEB1,0xAF46,'''LD IX,LB6_BC23+32
CALL gbs_sv
LD (LB6_AF48),HL
LD IX,LB6_BC23
CALL gbs_sv
LD (LB6_AF46),HL
LD A,(0x1BB8)
LD C,A
gbs_s1:
DEC C
JP M,gbs_s3
LD HL,0x0FD0
ADD HL,BC
LD A,(HL)
LD HL,LB6_AF4A
ADD HL,BC
LD (HL),A
OR A
JR Z,gbs_s1
LD HL,0x0FE5
ADD HL,BC
LD A,(HL)
LD HL,LB6_AF46
CALL gbs_in
JR C,gbs_s1
LD HL,0x1100
ADD HL,BC
LD A,(HL)
LD HL,LB6_AF48
CALL gbs_in
JR C,gbs_s1
LD HL,0x0FD0
ADD HL,BC
LD (HL),B
JR gbs_s1
gbs_s3:
@C LM_2440
LD A,(0x1BB8)
LD C,A
INC C
DEC C
JR Z,gbs_s4
PUSH DE
LD HL,LB6_AF4A
LD DE,0x0FD0
LDIR
POP DE
gbs_s4:
LD C,0xFF
RET
; C clear if (HL) <= A <= (HL+1)
gbs_in:
CP (HL)
RET C
INC HL
CP (HL)
RET Z
CCF
RET
; L = min - 1 (0 stays 0), H = max of the 4 clamped values at IX (+16: high bytes)
gbs_sv:
LD DE,0xFF00
LD B,4
gbs_sv1:
LD A,(IX+16)
OR A
JR Z,gbs_sv2
RLA
LD A,0xFF
ADC A,0
JR gbs_sv3
gbs_sv2:
LD A,(IX+0)
gbs_sv3:
CP D
JR NC,$+3
LD D,A
CP E
JR C,$+3
LD E,A
INC IX
DJNZ gbs_sv1
LD A,D
SUB 1
ADC A,0
LD L,A
LD H,E
LD D,B
RET''')

# ---- F_DSTAR (B6 AE65): C set: record dust star Y (< 21) at (X, hA) with size 2 (ZZ >= 80, carry set) or 3; C clear:
# clear star Y's size; carry set.  (Y >= 21: nothing, carry set.)
O('B6',0xAE65,0xAE8E,'''JR NC,gbs_dz0
LD A,E
CP 21
CCF
RET C
LD HL,LB6_BBFF
ADD HL,DE
LD A,(LM_25C8)
LD (HL),A
LD HL,LB6_BBEA
ADD HL,DE
LD (HL),C
LD A,(0x82)
LD HL,0x1DC0
ADD HL,DE
CP 80
CCF
LD A,2
JR C,$+3
INC A
LD (HL),A
RET
gbs_dz0:
LD A,E
CP 21
JR NC,gbs_dz2
LD HL,0x1DC0
ADD HL,DE
LD (HL),0
gbs_dz2:
SCF
RET''')

# ---- f_hback (B6 B3D9, the hangar's back wall through ff_lin): high bytes of 4 vertices zeroed, then (60_frame's
# B3E4 override) the colour tables; B3F8: the two wall rectangles, the 11 black floor rows, the 30 lines, f_lines.
O('B6',0xB3D9,0xB3E4,'''LD HL,0
LD (0x0ED0),HL
LD (0x0ED2),HL
LD (0x0EF0),HL
LD (0x0EF2),HL''')
O('B6',0xB3F8,0xB473,'''LD HL,0xFF00
LD (0xFB),HL
LD C,0
@C LB6_9249
LD A,(LB6_BC14)
LD E,A
LD A,16
CALL gbs_rect
LD C,1
@C LB6_9249
LD A,(LB6_BC14)
LD E,192
CALL gbs_rect
XOR A
@C LB6_8E41
LD (0x0FCA),A
LD (0x0FC9),A
LD HL,0xFE02
LD (0xFB),HL
LD C,10
gbs_hb2:
LD HL,LB6_BC14
ADD HL,BC
LD A,(HL)
LD E,A
INC E
PUSH BC
CALL gbs_rect
POP BC
DEC C
JP P,gbs_hb2
LD A,16
LD (0xFC),A
LD A,248
gbs_hb3:
LD (0xFB),A
LD C,A
LD A,(LB6_BC14)
LD E,A
@C LB6_8E4D
LD A,(0xFB)
SUB 8
JR NZ,gbs_hb3
@J  LB6_8E6E
; fh_rect: the polygon (fz_t, A), (fz_u, A), (fz_u, Y), (fz_t, Y), on into B473's R_PN = 4 and T_POLY
gbs_rect:
LD H,A
LD L,A
LD (0x0EE0),HL
LD H,E
LD L,E
LD (0x0EE2),HL
LD HL,(0xFB)
LD (0x0EC0),HL
LD A,L
LD (0x0EC3),A
LD A,H
LD (0x0EC2),A
LD A,4''')
O('B6',0xB476,0xB479,'@J LM_23A7')

# ---- F_HANGAR (B6 B3B3): ff_lin's call (B6 8618, a far-able address) is f_hback for one F_FRAME, then f_lines again.
# F_HANG0 (B3C8): LLT = fhlt (3 bytes), X = &FF, on to f_reset.
O('B6',0xB3B3,0xB3D6,'''LD HL,LOW(LB6_B3D9)+256*HIGH(LB6_B3D9)
CALL gbs_hp
@C LB6_84C4
LD HL,LOW(LB6_8E6E)+256*HIGH(LB6_8E6E)
gbs_hp:
LD ('''+lab('B6',0x8619)+'''),HL
RET
LB6_B3C8:
PUSH DE
LD HL,LB6_B3D6
LD DE,LM_22C5
LD BC,3
LDIR
POP DE
LD C,0xFF
@J LB6_875D''')

# ---- F_INIT (B6 B858): no caller in the port (the CPC's start-up does its work); F_SR's pad (61_frame2) stays
# (empty: master's 99_dead.py lists it too)

# ---- f_abs16 (B6 979D): A = high byte (sign), fz_t = low: C clear and A = |value| when it is < 256, else C set and
# A = the high byte of |value| (fz_t its low byte, fz_u = the high byte complemented, when negative).
# f_winding (97B8): C set when the face's first three vertices turn the way bit 5 of fz_t says (the cross product
# (x1-x0)(y2-y0) - (y1-y0)(x2-x0), signed 8 x 8 products: never overflows 16 bits), C clear when it is 0 or the other way.
# (f_abs16, 979D-97B8: no caller since 67_gB6F's f_behind does its own test)
O('B6',0x979D,0x97B8,'')
O('B6',0x97B8,0x984E,'''PUSH DE
LD HL,(0x0EC1)
LD A,(0x0EC0)
LD C,A
LD A,L
SUB C
LD B,A
LD A,H
SUB C
LD C,A
LD HL,(0x0EE1)
LD A,(0x0EE0)
LD E,A
LD A,H
SUB E
LD D,A
LD A,L
SUB E
LD H,A
LD L,C
PUSH HL
LD H,B
LD L,D
CALL gbs_smul
EX (SP),HL
CALL gbs_smul
POP DE
EX DE,HL
OR A
SBC HL,DE
POP DE
RET Z
LD A,(0xFB)
ADD A,A
ADD A,A
XOR H
RLA
CCF
RET
; HL = H * L, signed
gbs_smul:
LD C,H
LD E,L
LD A,L
RLA
SBC A,A
LD D,A
LD HL,0
LD B,8
gbs_sm1:
ADD HL,HL
RLC C
JR NC,gbs_sm2
ADD HL,DE
gbs_sm2:
DJNZ gbs_sm1
BIT 7,C
RET Z
LD A,H
SUB E
LD H,A
RET''')

# ---- F_PDOT (B6 842D): particle dot X, Y (A = Y on entry), white, top R_CT = GPCT, ACCCON | GPX, size 3 (ZZ < 80) or 2;
# K3..K3+3 kept.  Out: A = K3, X, Y, carry as T_DOT leaves them.
# (R6) R_CT is not set from GPCT: R_DOT's clip is immediates now (65_gB6B5), so nothing reads it before T_GAME
# puts P back (cpce DSTORE over the cov sessions: 122,695 stores, none read)
O('B6',0x842D,0x8469,'''LD E,A
LD HL,(0x14)
PUSH HL
LD HL,(0x16)
PUSH HL
LD HL,0xFFFF
LD (0x06),HL
LD A,(LM_22BB)
CALL zacc_tsb
LD A,(0x82)
CP 80
LD A,3
JR C,$+3
DEC A
@C LM_23D5
CALL zacc_clr4
POP HL
LD (0x16),HL
POP HL
LD (0x14),HL
LD A,L
RET''')

# ---- F_GUN (B6 9A2A): CNT = A, Y = A + A/2, XX20 = Y + 6, V = XX0 + 20 (carry from its high byte), A = Y.
# F_BOMB (9A46): F_BX/F_BY = BOMBTBX/BOMBTBY (10 + 10 bytes, both pairs adjacent), X = f_bomb = &FF.
O('B6',0x9A2A,0x9A5B,'''LD (0x8A),A
LD L,A
SRL A
ADD A,L
LD E,A
ADD A,6
LD (0x8E),A
LD HL,(0x36)
LD A,E
LD E,20
ADD HL,DE
LD E,A
LD (0x3A),HL
RET
LB6_9A46:
PUSH DE
LD HL,LM_3677
LD DE,LB6_B5ED
LD BC,20
LDIR
POP DE
LD C,0xFF
LD A,C
LD (LB6_9A5B),A
RET
 ASSERT LM_3681 == LM_3677+10 && LB6_B5F7 == LB6_B5ED+10''')
