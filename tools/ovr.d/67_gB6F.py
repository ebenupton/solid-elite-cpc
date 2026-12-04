# Frame layer (B6) compiled ranges by hand (gB6 grind, 4 Dec 2026).  Label prefix gbf.
# B6 private variables (f_si &8FC1, f_nf, f_f, f_x4, f_cnt, f_k, f_pj ...) are not in the compared state; the frame's
# zero page &D2-&E1 is kept and restored by F_FRAME (60_frame _hzw), so its temporaries (fz_i, fz_t, fz_u, fz_n,
# fz_p, fz_q) need only be right where frame code reads them.  Pointers fz_ft/fz_dt/fz_dl/fz_q/fz_p hold Z80
# addresses (zxl is the identity for them, as 60_frame's gzsh uses them).  Ship tables 12 apart (MAXSH):
# F_STYP &801A, F_SNF +12, F_SPL +24, F_SPH +36, F_ORD +48, F_SX4 +60; F_SZL &B4C1, F_SZH +12.
for _a in (0x8019,0x801A,0x8026,0x8032,0x803E,0x804A,0x8056,0x8064,0x8065,0x8071,0x807D,0x8089,0x80BA,0x80BB,
           0x80BD,0x80BF,0x80C1,0x84A2,0x84A3,0x8FC1,0x8FC2,0x8FC3,0x8FC4,0x8FC5,0x8FC6,0x9856,0x9AE8,0x9B2C,
           0xA76A,0xA78C,0xB4C1,0xB4CD,0xB5ED,0xB5F7,0xB604,0x9A5B):
    refs['B6'].add(_a)
_gbfA='''ASSERT LB6_8026-LB6_801A==12 && LB6_8032-LB6_801A==24 && LB6_803E-LB6_801A==36 && LB6_8056-LB6_801A==60
ASSERT LB6_B4CD-LB6_B4C1==12 && LB6_B5F7-LB6_B5ED==10 && LB6_8071-LB6_8065==12 && LB6_807D-LB6_8065==24 && LB6_8089-LB6_8065==36
'''

# ---- f_setcol (8E41): X = A, R_COLE = R_COLO = F_CPE,X (F_CPO is the same table); f_line8 (8E4D): the line
# (fz_t, fz_u) - (X, Y), high bytes 0, through T_LINE with A = 0
O('B6',0x8E41,0x8E6E,'''LD C,A
LD HL,LB6_80C1
ADD HL,BC
LD A,(HL)
LD (6),A
LD (7),A
RET
LB6_8E4D:
LD HL,(0xE0)
LD A,H
LD H,B
LD (0x0FC0),HL
LD L,A
LD (0x0FC2),HL
LD L,C
LD (0x0FC4),HL
LD L,E
LD (0x0FC6),HL
XOR A
@J LM_23BA''')

# ---- f_lines after the bomb test (8E73-8E9A), fln3.. (the explosion lines), f_sort (insertion sort of F_ORD by
# F_SZ, larger first; equal keys keep their order) then f_proj0, f_ships (8EC9-8F37)
O('B6',0x8E73,0x8F37,_gbfA+'''LD A,3
@C LB6_8E41
XOR A
LD (0xDE),A
gbf_l2:
LD A,(0xDE)
LD C,A
LD IX,LB6_B5ED
ADD IX,BC
LD A,(IX+0)
LD (0xE0),A
LD A,(IX+10)
LD (0xE1),A
LD E,(IX+11)
LD C,(IX+1)
@C LB6_8E4D
LD HL,0xDE
INC (HL)
LD A,(HL)
CP 9
JR C,gbf_l2
LB6_8E9A:
LD A,(LB6_8064)
OR A
RET Z
LD A,2
@C LB6_8E41
XOR A
LD (0xDE),A
gbf_l1:
LD A,(0xDE)
LD C,A
LD IX,LB6_8065
ADD IX,BC
LD A,(IX+0)
LD (0xE0),A
LD A,(IX+12)
LD (0xE1),A
LD E,(IX+36)
LD C,(IX+24)
@C LB6_8E4D
LD HL,0xDE
INC (HL)
LD A,(LB6_8064)
CP (HL)
JR Z,$+4
JR NC,gbf_l1
RET
LB6_8EC9:
LD A,(LB6_8019)
LD B,A
LD HL,LB6_804A
XOR A
gbf_o1:
LD (HL),A
INC HL
INC A
CP B
JR C,gbf_o1
LD C,1
gbf_o2:
LD A,C
CP B
JR NC,gbf_o6
PUSH BC
LD B,0
LD HL,LB6_804A
ADD HL,BC
LD A,(HL)
LD (0xE0),A
EXX
CALL gbf_key
LD B,D
LD C,E
EXX
gbf_o3:
LD A,C
OR A
JR Z,gbf_o5
DEC HL
LD A,(HL)
EXX
CALL gbf_key
EX DE,HL
OR A
SBC HL,BC
EXX
JR NC,gbf_o4
INC HL
LD (HL),A
DEC HL
DEC C
JR gbf_o3
gbf_key:
LD IX,LB6_B4C1
LD E,A
LD D,0
ADD IX,DE
LD E,(IX+0)
LD D,(IX+12)
RET
gbf_o4:
INC HL
gbf_o5:
LD A,(0xE0)
LD (HL),A
POP BC
INC C
JR gbf_o2
gbf_o6:
LD B,0
@J LB6_9857
LB6_8F21:
XOR A
LD (0xDE),A
gbf_s8:
LD A,(0xDE)
LD C,A
LD A,(LB6_8019)
CP C
RET Z
RET C
LD HL,LB6_804A
ADD HL,BC
LD A,(HL)
LB6_8F2F:
@C LB6_8FC7
LD HL,0xDE
INC (HL)
JR gbf_s8''')

# ---- f_ship up to the face loop (8FC7-9026): A = the slot; far (> FC_MINVIS) -> f_sdot; the face and detail tables,
# levels pointer and face count; f_proj, f_behind (carry: hidden -> return); a dot as well when F_SZH >= FC_DOTZ;
# f_f = 0 and on into fsh_face (60_frame: 9026 jumps to 9031)
O('B6',0x8FC7,0x9026,'''LD C,A
LD (LB6_8FC1),A
LD IX,LB6_801A
ADD IX,BC
LD E,(IX+0)
LD A,(IX+60)
LD (LB6_8FC4),A
LD HL,LB6_A76A
ADD HL,DE
CP (HL)
JR Z,gbf_s1
@J NC LB6_8F37
gbf_s1:
SLA E
LD HL,LB6_9AE8
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0xDA),HL
LD HL,LB6_9B2C
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0xDC),HL
LD L,(IX+24)
LD H,(IX+36)
LD (0xD6),HL
LD A,(IX+12)
LD (LB6_8FC2),A
LB6_9005:
@C LB6_9884
LB6_9008:
@C LB6_96E8
RET C
LD A,(LB6_8FC1)
LD C,A
LD HL,LB6_801A
ADD HL,BC
LD E,(HL)
LD HL,LB6_B4CD
ADD HL,BC
LD A,(HL)
LD HL,LB6_A78C
ADD HL,DE
CP (HL)
JR C,gbf_s2
@C LB6_8F37
gbf_s2:
XOR A
LD (LB6_8FC3),A''')

# ---- f_proj0 (9857): the nearest ship's projection ahead of time; f_proj (9884): skip when f_si = f_pj (done
# already: f_pj = &FF), else on into fpj0 (60_frame's 9892 override)
O('B6',0x9857,0x9892,'''LD A,(LB6_804A)
LD C,A
LD IX,LB6_801A
ADD IX,BC
LD E,(IX+0)
LD A,(IX+60)
LD HL,LB6_A76A
ADD HL,DE
CP (HL)
JR Z,$+3
RET NC
LD A,C
LD (LB6_8FC1),A
LD L,(IX+24)
LD H,(IX+36)
LD (0xD6),HL
LD A,(IX+12)
LD (LB6_8FC2),A
@C LB6_9884
LD A,(LB6_8FC1)
LD (LB6_9856),A
RET
LB6_9884:
LD A,(LB6_8FC1)
LD HL,LB6_9856
CP (HL)
@J NZ LB6_9892
LD (HL),0xFF
RET''')

# ---- fsh_done .. ffi8 (90AC-921E, with 61_frame2's T_POLY call at 920A): the detail items (lines, polygons,
# wound polygons) and the two fin passes.  Item: [0] distance limit, [1] two face nibbles, [2] colour, [3] n,
# [4..] vertex offsets into XX3.  Entered from fsh_face with B = D = 0.
O('B6',0x90AC,0x921E,'''LD HL,(0xDC)
LD A,(HL)
LD C,A
ADD A,A
ADD A,A
ADD A,A
SUB C
SCF
ADC A,L
LD L,A
JR NC,$+3
INC H
LD A,(HL)
OR A
JR Z,gbf_d8
LD (LB6_8FC5),A
INC HL
LD (0xD4),HL
LB6_90D2:
CALL gbf_it
LD HL,LB6_8FC5
DEC (HL)
JR NZ,LB6_90D2
gbf_d8:
LD HL,(0xDC)
LD A,(HL)
OR A
RET Z
LD A,1
CALL gbf_fi
LD A,2
gbf_fi:
LD (LB6_8FC6),A
LD HL,(0xDC)
LD A,(HL)
LD (LB6_8FC5),A
INC HL
LD (0xD4),HL
gbf_f1:
LD A,(LB6_8FC4)
LD C,A
LD A,(HL)
CP C
JR C,gbf_f8
CALL gbf_lo
LD C,0
JR Z,$+3
INC C
CALL gbf_hi
JR Z,$+3
INC C
LD A,(LB6_8FC6)
CP C
JR NZ,gbf_f8
CALL gbf_iv
LD A,3
LD (0x0FC8),A
@C LM_23A7
gbf_f8:
LD HL,(0xD4)
LD BC,7
ADD HL,BC
LD (0xD4),HL
LD A,(LB6_8FC5)
DEC A
LD (LB6_8FC5),A
JR NZ,gbf_f1
RET
gbf_lo:
LD HL,(0xD4)
INC HL
LD A,(HL)
AND 15
JR gbf_lv
gbf_hi:
LD HL,(0xD4)
INC HL
LD A,(HL)
RRCA
RRCA
RRCA
RRCA
AND 15
gbf_lv:
LD HL,(0xD6)
ADD A,L
LD L,A
JR NC,$+3
INC H
LD A,(HL)
OR A
RET
gbf_it:
LD HL,(0xD4)
LD A,(LB6_8FC4)
LD C,A
LD A,(HL)
CP C
JR C,gbf_i8
CALL gbf_lo
JR NZ,gbf_i1
CALL gbf_hi
JR Z,gbf_i8
gbf_i1:
LD (0xE0),A
CALL gbf_iv
LD A,(0xDF)
CP 3
JR C,gbf_i3
LD (0x0FC8),A
LD A,(0xE0)
AND 0x40
JR Z,gbf_i2
@C LB6_97B8
JR NC,gbf_i8
gbf_i2:
@C LB6_AC94
JR gbf_i8
gbf_i3:
LD DE,0x0FC0
LD HL,0x0EC0
gbf_i4:
LD A,(HL)
LD (DE),A
INC E
SET 4,L
LD A,(HL)
LD (DE),A
INC E
RES 4,L
LD A,L
XOR 0x20
LD L,A
AND 0x20
JR NZ,gbf_i4
INC L
BIT 1,L
JR Z,gbf_i4
LD D,B
@C LM_23BA
gbf_i8:
LD HL,(0xD4)
PUSH HL
INC HL
INC HL
INC HL
LD A,(HL)
ADD A,4
POP HL
ADD A,L
LD L,A
JR NC,$+3
INC H
LD (0xD4),HL
RET
LB6_916B:
gbf_iv:
CALL gbf_lo
AND 31
LD C,A
CALL gbf_hi
AND 31
CP C
JR NC,$+3
LD A,C
LD C,A
LD HL,(0xD4)
INC HL
INC HL
LD A,(HL)
PUSH HL
@C LB6_922F
POP HL
INC HL
LD A,(HL)
LD (0xDF),A
LD B,A
OR A
JR NZ,$+3
INC B
INC HL
LD DE,0x0EC0
gbf_v1:
LD A,(HL)
INC HL
PUSH HL
LD L,A
LD H,1
LD A,(HL)
LD (DE),A
INC L
LD A,(HL)
SET 4,E
LD (DE),A
INC L
LD A,(HL)
RES 4,E
SET 5,E
LD (DE),A
INC L
LD A,(HL)
SET 4,E
LD (DE),A
LD A,E
SUB 0x2F
LD E,A
POP HL
DJNZ gbf_v1
LD D,B
RET''')
