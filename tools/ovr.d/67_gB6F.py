# Frame layer (B6) compiled ranges by hand (gB6 grind, 4 Dec 2026).  Label prefix gbf.
# B6 private variables (f_si &8FC1, f_nf, f_f, f_x4, f_cnt, f_k, f_pj ...) are not in the compared state; the frame's
# zero page &D2-&E1 is at &EF-&FC here (frameZP: BBC address + &1B; fz_p &F3), out of the game's zero page (60_frame
# _hzw), so its temporaries (fz_i, fz_t, fz_u, fz_n, fz_p, fz_q) need only be right where frame code reads them.  Pointers fz_ft/fz_dt/fz_dl/fz_q/fz_p hold Z80
# addresses (zxl is the identity for them, as 60_frame's gzsh uses them).  Ship tables 12 apart (MAXSH):
# F_STYP &801A, F_SNF +12, F_SPL +24, F_SPH +36, F_ORD +48, F_SX4 +60; F_SZL &B4C1, F_SZH +12.
for _a in (0x8019,0x801A,0x8026,0x8032,0x803E,0x804A,0x8056,0x8064,0x8065,0x8071,0x807D,0x8089,0x80BA,0x80BB,
           0x80BD,0x80BF,0x80C1,0x8FC1,0x8FC2,0x8FC3,0x8FC4,0x8FC5,0x8FC6,0x9856,0x9AE8,0x9B2C,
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
LD HL,(0xFB)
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
LD (0xF9),A
gbf_l2:
LD A,(0xF9)
LD C,A
LD IX,LB6_B5ED
ADD IX,BC
LD A,(IX+0)
LD (0xFB),A
LD A,(IX+10)
LD (0xFC),A
LD E,(IX+11)
LD C,(IX+1)
@C LB6_8E4D
LD HL,0xF9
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
LD (0xF9),A
gbf_l1:
LD A,(0xF9)
LD C,A
LD IX,LB6_8065
ADD IX,BC
LD A,(IX+0)
LD (0xFB),A
LD A,(IX+12)
LD (0xFC),A
LD E,(IX+36)
LD C,(IX+24)
@C LB6_8E4D
LD HL,0xF9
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
LD (0xFB),A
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
LD A,(0xFB)
LD (HL),A
POP BC
INC C
JR gbf_o2
gbf_o6:
LD B,0
@J  LB6_9857
LB6_8F21:
XOR A
LD (0xF9),A
gbf_s8:
LD A,(0xF9)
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
LD HL,0xF9
INC (HL)
JR gbf_s8''')

# ---- f_ship up to the face loop (8FC7-9026): A = the slot; far (> FC_MINVIS) -> f_sdot; the face and detail tables,
# levels pointer and face count; f_proj, f_behind (carry: hidden -> return); a dot as well when F_SZH >= FC_DOTZ;
# on into fsh_face (60_frame: 9026 jumps to 9031, which loads A: (R9) the 6502's A = 0 is not kept); (R6) f_f (B6 8FC3) is not stored: nothing reads it (the face loop counts in registers)
O('B6',0x8FC7,0x9026,'''LD (LB6_8FC1),A
CALL gbf_sh
LD (LB6_8FC4),A
JR Z,gbf_s1
@J NC LB6_8F37
gbf_s1:
CALL gbf_pir
SLA E
LD HL,LB6_9AE8
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0xF5),HL
LD HL,LB6_9B2C
ADD HL,DE
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD (0xF7),HL
LD L,(IX+24)
LD H,(IX+36)
LD (0xF1),HL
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
gbf_s2:''')

# ---- (shipsB6 R4) the pirates' face lists: FC_S24_F (Cobra Mk III pirate), FC_S26_F (Python pirate) and FC_S15_F
# (Rock hermit) are their originals' (FC_S11_F, FC_S12_F, FC_S7_F: the asteroid) but for each face's first byte
# (n + 16 * hue ramp; the ramps differ and are not a function of the original's).  The three lists go (LALIAS to
# the originals, 292 bytes); their first bytes are gbf_prt (40).  The ramp's only reader is the face loop's gzsh_rd (60_frame: LD A,(HL) : INC HL : INC HL); L_REC
# and f_behind read n and the normals, which are the same.  gbf_pir (f_ship's set-up, E = the type) patches gzsh_rd
# to CALL gbf_prc for one of those (B = the faces left, nf - f: gbf_prt[B - 1 + 0 / 13 / 26], reversed lists), else
# back to the three bytes.  The plain CALL and the code-label references keep all three in one segment.
def _gbfpl(n):
    return [_a for _m,_a,_x in P.labels[n] if _m=='B6'][0]
_gbfprt=[]
for _o,_p,_nf in ((11,24,13),(12,26,13),(7,15,14)):
    _a,_b,_e=_gbfpl(f'FC_S{_o}_F'),_gbfpl(f'FC_S{_p}_F'),_gbfpl(f'FC_S{_p}_D')
    assert _gbfpl(f'FC_S{_o}_D')-_a==_e-_b
    _fb=[]; _k=0
    while _k<_e-_b:
        _n=snapbyte('B6',_b+_k)&15
        assert snapbyte('B6',_a+_k)&15==_n
        assert all(snapbyte('B6',_a+_k+j)==snapbyte('B6',_b+_k+j) for j in range(1,4+_n)),(_p,_k)
        _fb.append(snapbyte('B6',_b+_k)); _k+=4+_n
    assert len(_fb)==_nf,(_p,len(_fb))
    _gbfprt+=list(reversed(_fb))
    DROP('B6',_b,_e); LALIAS[f'LB6_{_b:04X}']=f'LB6_{_a:04X}'
# The Cobra pirate's details (FC_S24_D) are the Cobra's (FC_S11_D) with colour 3 as 8: FC_S11_D serves both, gbf_iv's
# CP at gbf_ivj (patched by gbf_pir to type - 21: 3 for type 24 only) turns 3 into 8.  Checked: no other type's fin or
# detail colour equals its type - 21.
def _gbfdl(t):
    d=_gbfpl(f'FC_S{t}_D'); out=[]; p=d
    for _ in range(2):
        k=snapbyte('B6',p); p+=1
        for _ in range(k):
            n=snapbyte('B6',p+3); out.append(p+2); p+=4+n
    return d,p,out
_a,_ae,_ac=_gbfdl(11); _b,_be,_bc=_gbfdl(24)
assert _ae-_a==_be-_b
for _k in range(_be-_b):
    _x,_y=snapbyte('B6',_a+_k),snapbyte('B6',_b+_k)
    assert _x==_y or (_a+_k in _ac and _x==3 and _y==8),(_k,_x,_y)
for _t in range(1,34):
    if _t!=24: assert all(snapbyte('B6',_c)!=(_t-21)&255 for _c in _gbfdl(_t)[2]),_t
DROP('B6',_b,_be); LALIAS[f'LB6_{_b:04X}']=f'LB6_{_a:04X}'
_gbfpir=f'''gbf_pir:
LD A,E
ADD A,235
LD (gbf_ivj+1),A
LD HL,0x2323
LD A,E
CP 15
LD A,26
JR Z,gbf_pr1
LD A,E
SUB 24
JR Z,gbf_pr1
CP 2
LD A,0x7E
JR NZ,gbf_pr2
LD A,13
gbf_pr1:
LD (gbf_prx+1),A
LD HL,gbf_prc
LD A,0xCD
gbf_pr2:
LD (gzsh_rd),A
LD (gzsh_rd+1),HL
RET
gbf_prc:
PUSH HL
LD A,B
gbf_prx:
ADD A,0
LD E,A
LD D,0
LD HL,gbf_prt-1
ADD HL,DE
LD A,(HL)
POP HL
INC HL
INC HL
RET
gbf_prt:
DB {",".join(str(x) for x in _gbfprt)}
'''

# ---- f_proj0 (9857): the nearest ship's projection ahead of time; f_proj (9884): skip when f_si = f_pj (done
# already: f_pj = &FF), else on into fpj0 (60_frame's 9892 override)
O('B6',0x9857,0x9892,'''LD A,(LB6_804A)
CALL gbf_sh
JR Z,$+3
RET NC
LD A,C
LD (LB6_8FC1),A
LD L,(IX+24)
LD H,(IX+36)
LD (0xF1),HL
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
RET
; (R9) f_ship's and f_proj0's head: A = the slot -> C, IX = F_STYP + slot, E = the type, A = F_SX4[slot], flags of
; its compare with FC_MINVIS[type]
gbf_sh:
LD C,A
LD IX,LB6_801A
ADD IX,BC
LD E,(IX+0)
LD A,(IX+60)
LD HL,LB6_A76A
ADD HL,DE
CP (HL)
RET
'''+_gbfpir)

# ---- fsh_done .. ffi8 (90AC-921E, with 61_frame2's T_POLY call at 920A): the detail items (lines, polygons,
# wound polygons) and the two fin passes.  Item: [0] distance limit, [1] two face nibbles, [2] colour, [3] n,
# [4..] vertex offsets into XX3.  Entered from fsh_face with B = D = 0.
O('B6',0x90AC,0x921E,'''LD HL,(0xF7)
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
LD (0xEF),HL
LB6_90D2:
CALL gbf_it
LD HL,LB6_8FC5
DEC (HL)
JR NZ,LB6_90D2
gbf_d8:
LD HL,(0xF7)
LD A,(HL)
OR A
RET Z
LD A,1
CALL gbf_fi
LD A,2
gbf_fi:
LD (LB6_8FC6),A
LD HL,(0xF7)
LD A,(HL)
LD (LB6_8FC5),A
INC HL
LD (0xEF),HL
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
LD HL,(0xEF)
LD BC,7
ADD HL,BC
LD (0xEF),HL
LD A,(LB6_8FC5)
DEC A
LD (LB6_8FC5),A
JR NZ,gbf_f1
RET
gbf_hi:
LD HL,(0xEF)
INC HL
LD A,(HL)
RRCA
RRCA
RRCA
RRCA
JR gbf_lv
gbf_lo:
LD HL,(0xEF)
INC HL
LD A,(HL)
gbf_lv:
AND 15
LD HL,(0xF1)
ADD A,L
LD L,A
JR NC,$+3
INC H
LD A,(HL)
OR A
RET
gbf_it:
LD HL,(0xEF)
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
LD (0xFB),A
CALL gbf_iv
LD A,(0xFA)
CP 3
JR C,gbf_i3
LD (0x0FC8),A
LD A,(0xFB)
AND 0x40
JR Z,gbf_i2
@C LB6_97B8
JR NC,gbf_i8
gbf_i2:
@C LB6_AC94
JR gbf_i8
gbf_i3:
; vertex 0's and then 1's four bytes (&0EC0+k, +&10, +&20, +&30) to R_X0.. by fpo_ld
LD DE,0x0FC0
XOR A
@C LB6_ACDE
LD A,1
@C LB6_ACDE
LD D,B
@C LM_23BA
gbf_i8:
LD HL,(0xEF)
INC HL
INC HL
INC HL
LD A,(HL)
INC HL
ADD A,L
LD L,A
JR NC,$+3
INC H
LD (0xEF),HL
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
LD HL,(0xEF)
INC HL
INC HL
LD A,(HL)
gbf_ivj:
CP 0
JR NZ,$+4
LD A,8
PUSH HL
@C LB6_922F
POP HL
INC HL
LD A,(HL)
LD (0xFA),A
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
; XX3's four bytes to &0EC0+k, +&10, +&20, +&30 (E steps by 16 until it wraps to k; then &C0 + k + 1)
gbf_v2:
LD A,(HL)
LD (DE),A
INC L
LD A,E
ADD A,16
LD E,A
JR NC,gbf_v2
ADD A,0xC1
LD E,A
POP HL
DJNZ gbf_v1
LD D,B
RET''')

# ==== step 2: the text map, F_CHAR/F_DELCHAR/F_CLRTEXT/F_DIRECT, f_drule, f_enter, f_b0new, f_unstar, f_dots,
# f_lasers, F_LINE/F_CLOUD/F_SHPPT, f_poly2, the F_FRAME glue
for _a in (0x8000,0x8001,0x80F0,0x80F3,0x80F4,0x80F5,0xB603,0x81CF,0x81D0,0xB5D5,0x81B3,0x81B4,0x81B8,0x81BC,0x81C0,
           0x8865,0x8866,0x825B,0x825C,0x825D,0x825E,0x825F,0xB8EA,0xAD66,0xAD67,0xAD68,0xAD6B,0xAD6E,0x8D6A,0x8D6B,
           0xBC23,0x95BC,0x95BD,0xB601,0xB602,0xBBEA,0xBBFF,0xAE5D,0xAE61,0xA7AE,0xA7D0,0x8095,0x8096,0x80A2,0x80AE,
           0xB704):
    refs['B6'].add(_a)
for _a in (0x22B6,0x22B7,0x22B8,0x22BE,0x22BF,0x22C0,0x22C8,0x22CA): refs['M'].add(_a)

# ---- f_tchs (80F7): row X changed (F_TCH = 3, f_tany, f_tlo/f_thi widened); X kept, carry = X >= f_thi as the
# 6502's CPX leaves it (A is dead after it).  f_char1 (8110): character A into the cell at column X, row Y (EOR
# semantics: the same character again removes it; f_eor's ring of replaced cells).  f_eor (8163): C set = keep
O('B6',0x80F7,0x81B3,'''ASSERT LB6_80F5-LB6_80F4==1 && LB6_81B8-LB6_81B4==4 && LB6_81BC-LB6_81B4==8
LD A,3
LD HL,LB6_8001
ADD HL,BC
LD (HL),A
LD (LB6_80F3),A
LD HL,LB6_80F4
LD A,C
CP (HL)
JR NC,$+3
LD (HL),C
INC HL
CP (HL)
CCF
RET NC
LD (HL),C
RET
LB6_8110:
LD L,A
LD A,E
CP 24
CCF
RET C
LD A,C
CP 32
CCF
RET C
LD A,C
LD (LB6_B603),A
LD A,L
LD (LB6_81D0),A
CALL gbf_cl
JR Z,gbf_c1
JP M,gbf_c3
LD HL,LB6_81D0
CP (HL)
JR Z,gbf_c2
CALL gbf_eor
JR C,gbf_c8
@C LB6_81D1
JR gbf_c4
gbf_c3:
AND 0x7F
LD HL,LB6_81D0
CP (HL)
JR Z,gbf_c1
@C LB6_81D1
gbf_c1:
LD A,(LB6_80F0)
LD C,A
LD HL,LB6_B5D5
ADD HL,BC
INC (HL)
gbf_c4:
LD A,(LB6_81D0)
@C LB6_81C7
JR gbf_c8
gbf_c2:
@C LB6_81C1
LD A,(LB6_80F0)
LD C,A
LD HL,LB6_B5D5
ADD HL,BC
DEC (HL)
gbf_c8:
LD A,(LB6_80F0)
LD C,A
JR LB6_80F7
gbf_eor:
LD (LB6_81C0),A
LD A,(LB6_81B3)
CP 5
JR C,$+4
LD A,4
LD C,A
gbf_e1:
DEC C
JP M,gbf_e4
LD IX,LB6_81B4
ADD IX,BC
LD A,(LB6_80F0)
CP (IX+0)
JR NZ,gbf_e1
LD A,(LB6_B603)
CP (IX+4)
JR NZ,gbf_e1
LD A,(LB6_81D0)
CP (IX+8)
JR NZ,gbf_e1
LD (IX+0),0xFF
SCF
RET
gbf_e4:
LD HL,LB6_81B3
LD A,(HL)
INC (HL)
JR NZ,$+3
DEC (HL)
AND 3
LD C,A
LD IX,LB6_81B4
ADD IX,BC
LD A,(LB6_80F0)
LD (IX+0),A
LD A,(LB6_B603)
LD (IX+4),A
LD A,(LB6_81C0)
LD (IX+8),A
OR A
RET
; f_row = Y, then f_cell (column X, row Y) and f_tmget: X = the cell, Z and N from it
gbf_cl:
LD A,E
LD (LB6_80F0),A
@C LB6_80C8
@J  LB6_81CB''')

# ---- f_tmclr (81C1): the cell remembers its character (bit 7 set; X = the old content); f_tmst (81C7): A into the
# cell; f_tmget (81CB): X = the cell, Z and N from it (A too: dead in every caller).  f_cell (45_hot) patches the
# two operand slots OB6_81C7 / OB6_81CB (16-bit stores), written here as DB opcode : label : DW operand
O('B6',0x81C1,0x81CF,'''CALL LB6_81CB
OR 0x80
LB6_81C7:
DB 0x32
OB6_81C7:
DW LB6_B8EA
RET
LB6_81CB:
DB 0x3A
OB6_81CB:
DW LB6_B8EA
LD C,A
OR A
RET''')

# ---- f_mark (81D1): the cell f_tcol, f_row into buffer 0's (and, f_mk0 clear, buffer 1's) dirty extents
# (x 8c..8c+7 clipped to 2..253, its pixel rows, row 0 skipped), its KF bit cleared (fmk_kb: &FE, &FD), f_mrt/f_mrb
# widened.  R_DIRTYLb = HI(fbp_dl,b) : &F5, R_DIRTYRb = HI(fbp_dr,b) : &B5 (the tables' low bytes are equal)
O('B6',0x81D1,0x8259,'''LD A,(LB6_B603)
ADD A,A
ADD A,A
ADD A,A
LD L,A
CP 2
JR NC,$+4
LD A,2
LD (gbf_ml+1),A
LD A,L
OR 7
CP 254
JR C,$+4
LD A,253
LD (gbf_mr+1),A
LD A,(LB6_80F0)
ADD A,A
ADD A,A
ADD A,A
LD L,A
ADD A,8
LD (gbf_me+1),A
LD A,L
OR A
JR NZ,$+3
INC A
LD (gbf_my+1),A
LD HL,LB6_8865
LD IX,LB6_825B
LD A,0xFE
CALL gbf_mk
LD A,(LB6_825F)
OR A
RET NZ
LD HL,LB6_8866
LD IX,LB6_825C
LD A,0xFD
gbf_mk:
LD (gbf_mkk+1),A
LD D,(HL)
INC HL
INC HL
LD E,(HL)
gbf_my:
LD A,0
CP (IX+0)
JR NC,$+5
LD (IX+0),A
LD C,A
ADD A,0xB5
LD L,A
LD A,E
ADC A,0
LD H,A
PUSH HL
LD A,C
ADD A,0xF5
LD L,A
LD A,D
ADC A,0
LD H,A
POP DE
LD B,0x1C
gbf_m1:
gbf_ml:
LD A,0
CP (HL)
JR NC,$+3
LD (HL),A
EX DE,HL
gbf_mr:
LD A,0
CP (HL)
JR C,$+3
LD (HL),A
EX DE,HL
LD A,(BC)
gbf_mkk:
AND 0
LD (BC),A
INC HL
INC DE
INC C
LD A,C
gbf_me:
CP 0
JR C,gbf_m1
DEC A
CP (IX+2)
JR C,$+5
LD (IX+2),A
LD B,0
LD D,B
RET''')

# ---- f_delchar0 (8260): clear the cell at column X, row Y (Y kept); f_clrtext0 (8288): rows X..Y remember their
# characters (Y kept, C set on return as the 6502's compares leave it); f_direct0 (82D8): direct mode, text map
# cleared, R_SS and F_DSS cleared (A = 0, X = &FF, Y = 23, C set: f_clrtext0's)
O('B6',0x8260,0x8305,'''LD A,E
LD (LB6_81CF),A
CP 24
RET NC
LD A,C
CP 32
RET NC
@C gbf_cl
RET Z
RET M
@J  gbf_c2
LB6_8288:
LD A,E
LD (LB6_81CF),A
LD (LB6_81D0),A
gbf_ct1:
LD A,C
LD (LB6_80F0),A
LD HL,LB6_B5D5
ADD HL,BC
LD A,(HL)
OR A
JR Z,gbf_ct6
LD (HL),B
LD L,C
LD H,B
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD DE,LB6_B8EA
ADD HL,DE
LD B,32
gbf_ct3:
LD A,(HL)
OR A
JR Z,$+5
OR 0x80
LD (HL),A
INC HL
DJNZ gbf_ct3
LD D,B
@C LB6_80F7
gbf_ct6:
INC C
LD A,C
CP 24
JR NC,gbf_ct9
LD A,(LB6_81D0)
CP C
JR NC,gbf_ct1
gbf_ct9:
LD A,(LB6_81CF)
LD E,A
SCF
RET
LB6_82D8:
DI
XOR A
LD (LM_22B6),A
LD (LM_22B8),A
LD (LM_22BF),A
LD (LM_22C0),A
INC A
LD (LM_22B7),A
CALL zacc_set1
EI
LD C,0
LD E,23
@C LB6_8288
LD HL,0x0FD0
CALL gbf_di0
LD HL,0x1DC0
gbf_di0:
LD B,21
gbf_di1:
LD (HL),0
INC HL
DJNZ gbf_di1
LD A,B
LD C,0xFF
RET''')

# ---- f_enter (878C, 61_frame2 head taken in; zacc_set4/clr4 clobber HL): the border (byte columns 0 and 63 of every line, all of
# line 0) copied from buffer 1 to buffer 0 through F_HW/F_HW2 as the 6502 does (the same bytes end there: they are
# rebuilt after, f_hwr), then buffer 1's state reset.  CPC layout: line y = 8r + l at &4000 + l*&800 + r*64
O('B6',0x878C,0x8837,'''ASSERT LB6_B604+448<=LB6_B704+256
CALL zacc_set4
LD BC,0x127E
CALL gbf_nb
CALL zacc_clr4
LD BC,0x771A
CALL gbf_nb
LD D,B
LD C,B
LD A,1
LD (LB6_8000),A
DEC A
LD (LB6_95BD),A
INC A
@C LM_22E2
@C LM_22F5
LD A,0xFF
LD (LB6_B602),A
LD (LB6_825C),A
XOR A
LD (LB6_825E),A
LD (LB6_8000),A
LD (LM_22B8),A
LD A,0x80
LD (LM_22B6),A
RET
; gbf_nb: line 0 (64 bytes), then byte columns 0 and 63 of every line 1..191 (and 0 again), between the screen at
; &4000 and F_HW/F_HW2 (448 bytes from B604), the direction by gbf_nx's two opcodes in BC
gbf_nb:
LD (gbf_nx),BC
LD DE,LB6_B604
LD HL,0x4000
LD B,64
gbf_n7:
CALL gbf_nx
INC L
DJNZ gbf_n7
LD L,B
gbf_n1:
LD A,H
AND 7
CP 6
JR NC,gbf_n3
CALL gbf_nx
LD A,L
OR 63
LD L,A
CALL gbf_nx
INC HL
JR gbf_n4
gbf_n3:
LD C,64
ADD HL,BC
gbf_n4:
BIT 7,H
JR Z,gbf_n1
RET
gbf_nx:
LD A,(HL)
LD (DE),A
INC DE
RET''')

# ---- F_CHAR after its GMODE test (AC09; 62_frame3's AC04 jumps to fch_r = LB6_AC10 in space mode), F_DELCHAR,
# F_CLRTEXT (X, Y kept), F_DIRECT, f_poly2 (with 61_frame2's two T_POLY calls at ACA5 and ACDB taken in), fpo_ld,
# f_enter2, f_sync / fsy1, f_dflush, fdl0.  ZP: XC &10, YC &12, K3 &14, QQ11 &81.  The register contracts are the
# BBC source's (gfx-frame_cold.asm): F_CHAR keeps none, f_sync/f_dflush/fdl0 keep X and Y; F_DIRECT's in-system
# path returns A = 1, X = Y = 0, C set (f_clrtext0's).
O('B6',0xAC09,0xAD66,'''ASSERT LB6_AD6B-LB6_AD68==3 && LB6_AD6E-LB6_AD68==6
LD A,(0x81)
LD HL,LM_22BE
OR (HL)
JR NZ,gbf_hd
LB6_AC10:
CALL gbf_sy1
CALL gbf_xy
@J  LB6_8110
gbf_hd:
LD A,(LB6_AD66)
CP 3
JR NC,gbf_hd2
LD C,A
LD IX,LB6_AD68
ADD IX,BC
LD A,(0x10)
DEC A
LD (IX+0),A
LD A,(0x12)
LD (IX+3),A
LD A,(0x14)
LD (IX+6),A
LD HL,LB6_AD66
INC (HL)
RET
gbf_hd2:
CALL gbf_dfl
CALL gbf_xy
@J  LB6_AD71
; C = XC - 1, E = YC, A = K3
gbf_xy:
LD A,(0x10)
DEC A
LD C,A
LD A,(0x12)
LD E,A
LD A,(0x14)
RET
LB6_AC45:
LD A,(0x10)
LD C,A
LD A,(0x12)
LD E,A
CALL gbf_sync
@J  LB6_8260
LB6_AC4F:
PUSH BC
PUSH DE
CALL gbf_sync
LD C,21
LD E,23
@C LB6_8288
POP DE
POP BC
RET
LB6_AC5E:
LD HL,LM_22CA
SLA (HL)
JR NC,gbf_dr1
LD A,(LM_22B6)
OR A
JP P,gbf_dr1
XOR A
LD (LM_22BF),A
CALL gbf_sync
LD C,0
LD E,23
@C LB6_8288
LD C,0
LD E,0
LD A,1
LD (0x10),A
LD (0x12),A
RET
gbf_dr1:
CALL gbf_dfl
@C LB6_82D8
LD A,E
LD (LB6_81CF),A
XOR A
LD (LB6_AD66),A
LD A,0x80
LD (LB6_BC23+16),A
@J  LB6_8767
LB6_AC94:
LD HL,(0xEF)
INC HL
INC HL
LD A,(HL)
OR A
@J P LM_23A7
RRCA
RRCA
AND 31
LD HL,LB6_8FC4
CP (HL)
LD A,1
JR C,gbf_po2
@C LM_23A7
LD HL,0x0EC0
LD DE,LB6_BC23
LD BC,52
LDIR
LD D,B
LD A,(0xFA)
gbf_po2:
PUSH AF
LD A,1
@C LB6_8E41
POP AF
gbf_po1:
LD (0xFC),A
DEC A
LD DE,0x0FC0
CALL gbf_pl
LD A,(0xFC)
LD HL,0xFA
CP (HL)
JR C,$+3
XOR A
LD DE,0x0FC4
CALL gbf_pl
LD D,B
@C LM_23BA
LD HL,0xFC
DEC (HL)
LD A,(HL)
JR NZ,gbf_po1
RET
LB6_ACDE:
gbf_pl:
ADD A,0xC0
LD L,A
LD H,0x0E
gbf_pl1:
LD A,(HL)
LD (DE),A
INC E
LD A,L
ADD A,16
LD L,A
JR NC,gbf_pl1
RET
LB6_ACF0:
@C LB6_ADF0
LD A,(LM_22C8)
OR A
JP P,gbf_e2a
@C LB6_ADB7
gbf_e2a:
@C LB6_878C
XOR A
LD (LB6_8D6A),A
LD (LB6_8D6B),A
LB6_AD04:
gbf_sync:
LD A,(LM_22B6)
OR A
JP M,gbf_sy1
LD A,(0x81)
LD HL,LM_22BE
OR (HL)
JR NZ,gbf_dfl
gbf_sy1:
LD A,(LB6_AD66)
OR A
RET Z
CP 4
JR NC,gbf_sy8
LD HL,LB6_825F
DEC (HL)
OR A
CALL gbf_dl0
XOR A
LD (LB6_825F),A
gbf_sy8:
XOR A
LD (LB6_AD66),A
RET
LB6_AD27:
gbf_dfl:
LD A,(LB6_AD66)
CP 4
RET NC
CALL gbf_dl0
LD A,4
LD (LB6_AD66),A
RET
gbf_dl0:
PUSH BC
PUSH DE
LD HL,LB6_AD67
RR (HL)
LD C,0
gbf_dl1:
LD A,(LB6_AD66)
CP C
JR Z,gbf_dl8
JR C,gbf_dl8
PUSH BC
LD IX,LB6_AD68
ADD IX,BC
LD E,(IX+3)
LD A,(IX+6)
LD C,(IX+0)
LD HL,LB6_AD67
BIT 7,(HL)
JR Z,gbf_dl2
@C LB6_AD71
JR gbf_dl3
gbf_dl2:
@C LB6_8110
gbf_dl3:
POP BC
INC C
JR gbf_dl1
gbf_dl8:
POP DE
POP BC
RET''')

# ---- f_drule (AD71): character A drawn directly at column X, row Y (cells 0 / &80 left alone; A or &80+A toggled;
# another becomes &80); f_b0new (ADB7): buffer 0 cleared (&4000-&6FFF BBC: lines 0-191, &600 bytes of each 2K
# line block) and its state forgotten (Y = &70 as the 6502 leaves it into T_SETBUF); f_unstar (ADF0): the stars
# drawn directly (F_DSS sizes 1-3 at F_DSX/F_DSY) EORed off buffer 1 (Y ends &FF)
O('B6',0xAD71,0xAE5C,'''ASSERT LB6_BBFF-LB6_BBEA==21
LD L,A
LD A,E
CP 24
RET NC
LD A,C
CP 32
RET NC
LD A,L
LD (LB6_81D0),A
@C gbf_cl
LD (LB6_81CF),A
AND 0x7F
RET Z
LD HL,LB6_81D0
CP (HL)
LD A,(LB6_80F0)
LD C,A
LD HL,LB6_B5D5
ADD HL,BC
JR NZ,gbf_rl2
LD A,(LB6_81CF)
XOR 0x80
JP M,gbf_rl1
INC (HL)
JR gbf_rl4
gbf_rl1:
DEC (HL)
JR gbf_rl4
gbf_rl2:
LD A,(LB6_81CF)
OR A
LD A,0x80
JP M,gbf_rl4
DEC (HL)
gbf_rl4:
@C LB6_81C7
@J  LB6_80F7
LB6_ADB7:
XOR A
LD (LM_22C8),A
CALL zacc_clr4
LD HL,0x4000
gbf_bn1:
LD D,H
LD E,1
LD (HL),A
LD BC,0x05FF
LDIR
LD L,B
LD A,H
AND 0xF8
ADD A,8
LD H,A
CP 0x80
LD A,B
JR NZ,gbf_bn1
LD (LB6_95BC),A
LD D,A
LD E,0x70
DEC A
LD (LB6_B601),A
XOR A
@C LM_22E2
@C LM_22F5
LD A,0xFF
LD (LB6_825B),A
XOR A
LD (LB6_825D),A
RET
LB6_ADF0:
CALL zacc_set4
LD E,20
gbf_u1:
LD HL,0x1DC0
ADD HL,DE
LD A,(HL)
OR A
JR Z,gbf_u9
LD (HL),D
LD C,A
PUSH DE
LD IX,LB6_BBEA
ADD IX,DE
LD L,(IX+21)
LD H,HIGH zrl
LD D,(HL)
INC H
LD H,(HL)
LD A,(IX+0)
LD B,A
RRCA
RRCA
AND 63
ADD A,D
LD L,A
LD A,B
AND 3
LD E,A
LD D,0
LD B,D
LD A,C
CP 2
LD IX,LB6_AE5D
JR C,$+6
LD IX,LB6_AE61
ADD IX,DE
LD A,(HL)
XOR (IX+0)
LD (HL),A
LD A,C
CP 3
JR C,gbf_u8
LD A,H
AND 0x38
LD A,H
JR Z,$+4
SUB 16
ADD A,8
LD H,A
LD A,(HL)
XOR (IX+0)
LD (HL),A
gbf_u8:
POP DE
gbf_u9:
DEC E
JP P,gbf_u1
JP zacc_clr4''')

# ---- f_dots (92C2): the frame's dots (F_DC bit 7: a distant ship, T_DOT in its hue) and explosion clouds (a live
# FRIN slot whose ship has bit 5 of byte 31 set: PTCLR through T_GAME with the game's zero page kept, f_gkeep);
# f_lasers (931F): LASLI's four lines from (LASX, LASY) to the bottom
O('B6',0x92C2,0x9350,'''XOR A
LD (0xF9),A
gbf_t2:
LD A,(0xF9)
LD C,A
LD A,(LB6_8095)
CP C
RET Z
RET C
LD IX,LB6_8096
ADD IX,BC
LD A,(IX+24)
OR A
JP P,gbf_t5
AND 0x7F
LD E,A
LD HL,LB6_A7AE
ADD HL,DE
LD A,(HL)
LD (6),A
LD HL,LB6_A7D0
ADD HL,DE
LD A,(HL)
LD (7),A
LD E,(IX+12)
LD C,(IX+0)
LD A,3
@C LM_23D5
gbf_t4:
LD HL,0xF9
INC (HL)
JR gbf_t2
gbf_t5:
LD E,A
LD HL,0x0841
ADD HL,DE
LD A,(HL)
OR A
JR Z,gbf_t4
LD L,(IX+0)
LD H,(IX+12)
LD (0xF3),HL
LD E,31
ADD HL,DE
BIT 5,(HL)
JR Z,gbf_t4
@C LB6_995F
LD HL,(0xF3)
LD E,33
ADD HL,DE
LD A,(HL)
LD (0xBD),A
INC HL
LD A,(HL)
LD (0xBE),A
LD E,34
LD A,LOW(@FLB4_98B9@)
LD C,HIGH(@FLB4_98B9@)
@C LM_240C
JR gbf_t4
LB6_931F:
LD A,(LM_22C0)
OR A
RET Z
LD A,1
@C LB6_8E41
LD HL,(0x0C1E)
LD (0xFB),HL
LD HL,gbf_lt
gbf_la:
LD C,(HL)
INC HL
PUSH HL
LD E,191
@C LB6_8E4D
POP HL
LD A,(HL)
OR A
JR NZ,gbf_la
RET
;-
gbf_lt:
DB 32,224,48,208,0''')

# ---- F_LINE (9A5C): record an enemy laser line (X = the old count, C = full, as the 6502's CPX leaves them;
# Y kept); F_CLOUD (9A7B): C set: record the cloud as a dot; then PTCLS's set-up (Q, U, TGT, CNT, RAND+3, CNT2;
# A = K%+6, X = &FF, Y = 2, C set); F_SHPPT (9AC6): record a distant ship's dot (X, Y kept)
O('B6',0x9A5C,0x9AE8,'''ASSERT LB6_80A2-LB6_8096==12 && LB6_80AE-LB6_8096==24
LD A,(LB6_8064)
LD C,A
CP 12
CCF
RET C
LD IX,LB6_8065
ADD IX,BC
LD HL,(0x4A)
LD (IX+0),L
LD (IX+12),H
LD HL,(0x4C)
LD (IX+24),L
LD (IX+36),H
LD HL,LB6_8064
INC (HL)
RET
LB6_9A7B:
JR NC,gbf_cd1
LD A,(LB6_8095)
CP 12
JR NC,gbf_cd1
LD C,A
LD IX,LB6_8096
ADD IX,BC
LD HL,(0x38)
LD (IX+0),L
LD (IX+12),H
LD A,(0x7D)
LD (IX+24),A
LD HL,LB6_8095
INC (HL)
gbf_cd1:
LD HL,(0xBD)
LD A,(HL)
LD (0x79),A
INC HL
LD A,(HL)
OR A
JP P,$+4
CPL
RRCA
RRCA
RRCA
RRCA
AND 15
OR 1
LD (0x78),A
INC HL
LD A,(HL)
LD (0x88),A
LD C,A
LD A,10
gbf_cd2:
CP C
JR NC,gbf_cd3
ADD A,4
JR NC,gbf_cd2
gbf_cd3:
LD (0x8A),A
LD A,(0x0406)
LD (0x05),A
LD C,0xFF
LD E,2
LD HL,0x8B
LD (HL),C
SCF
RET
LB6_9AC6:
LD A,(LB6_8095)
CP 12
CCF
RET C
LD IX,LB6_8096
PUSH BC
LD C,A
ADD IX,BC
POP BC
LD A,(0x14)
LD (IX+0),A
LD A,(0x22)
LD (IX+12),A
LD A,(0x85)
OR 0x80
LD (IX+24),A
LD HL,LB6_8095
INC (HL)
RET''')

# ---- F_FRAME's glue: its head (84C4: Y kept in f_ysav; outside space view T_KOFF then f_reset), the buffer's
# F_BACK for T_SETBUF (85E7), f_text1 .. the wait for the flip and ACCCON X (85ED), f_discs, f_disc2 and ff_lin's
# CALL f_lines (its operand OB6_8618 is F_HANGAR's patch slot), f_flt, f_sight2 and ff_stars (its LD A,n operand
# OB6_862D is f_reset's and the station code's), f_reset's head (875D)
O('B6',0x84C4,0x84D1,'''LD A,E
LD (LB6_81CF),A
LD A,(0x81)
OR A
JR Z,gbf_ff1
@C LM_2553
@J  LB6_875D
gbf_ff1:''')
O('B6',0x85E7,0x85EA,'LD A,(LB6_8000)')
O('B6',0x85ED,0x860F,'''@C LB6_9368
; (frame P2) f_sight1 returns at once when GSIGHT is on (as it is nearly always): tested here, not by a far call
; into it; C = F_BACK as it leaves it
LD A,(LM_22BF)
OR A
LD A,(LB6_8000)
LD C,A
JR NZ,gbf_sg1
@C LB6_95BE
gbf_sg1:
LD A,(LB6_8019)
OR A
JR Z,gbf_f2
LD A,0xFF
LD (LB6_9856),A
@C LB6_8EC9
gbf_f2:
LD A,(LM_22B8)
OR A
JR NZ,gbf_f2
LD A,(LB6_8000)
OR A
JR Z,gbf_f3
@ACC set 4 A
gbf_f3:''')
O('B6',0x8612,0x861B,'''@C LB6_886D
; (frame P2) f_disc2's two early tests in line (no second disc now, nor its old rows in this buffer: it returns at
; once, A = 0, Z, C = F_BACK, HL = &1115 + C, as here); B = 0 here, as f_disc2 needs it
LD A,(LB6_88F6)
OR A
JR NZ,gbf_d2c
LD A,(LB6_8000)
LD C,A
LD HL,0x1115
ADD HL,BC
LD A,(HL)
INC A
JR Z,gbf_d2s
gbf_d2c:
@C LB6_8DC1
gbf_d2s:
LB6_8618:
DB 0xCD
OB6_8618:
DW LB6_8E6E''')
O('B6',0x8627,0x863E,'''@C LB6_B37B
; (frame P2) f_flt goes on into f_sight2 itself (61_frame2): one far hop for the two
LB6_862D:
DB 0x3E
OB6_862D:
DB 21
LD (0x1BB8),A
LD A,(LB6_BC23+16)
CP 0x80
JR Z,gbf_f4
@C LB6_AEB1
@J  LB6_8641
gbf_f4:''')
O('B6',0x875D,0x8767,'''LD A,0x80
LD (LB6_BC23+16),A
LD A,21
LD (OB6_862D),A''')

# ---- f_behind (96E8, with f_bdisc: no other caller, so F_HW and the planet's F_PLX/F_PLY/F_PLR are read in place
# of the 6502's fb_* copies and SMC; F_PLZH/F_PLZL live at &18FD/&18FE, 61_frame2's OPFIX): C set = ship f_si is behind the planet: nearer than the ship, and the first
# vertex of its first visible face within the planet's half-width at that row.  f_abs16's test in line.
for _a in (0x80BD,0x80BF): refs['B6'].add(_a)
O('B6',0x96E8,0x9795,'''LD A,(LB6_80BA)
OR A
RET Z
LD A,(LB6_8FC1)
LD C,A
LD IX,LB6_B4C1
ADD IX,BC
LD A,(0x18FE)
SUB (IX+0)
LD A,(0x18FD)
SBC A,(IX+12)
JR NC,gbf_b8
LD A,(LB6_8FC2)
OR A
JR Z,gbf_b8
LD B,A
LD HL,(0xF5)
LD DE,(0xF1)
gbf_b1:
LD A,(DE)
OR A
JR NZ,gbf_b2
LD A,(HL)
AND 15
ADD A,4
ADD A,L
LD L,A
JR NC,$+3
INC H
INC DE
DJNZ gbf_b1
gbf_b8:
LD B,0
LD D,B
OR A
RET
gbf_b2:
INC HL
INC HL
INC HL
INC HL
LD L,(HL)
LD H,1
LD E,(HL)
INC L
LD D,(HL)
INC L
PUSH HL
LD HL,(LB6_80BB)
EX DE,HL
SBC HL,DE
CALL gbf_abs
POP HL
JR C,gbf_b8
LD C,A
LD E,(HL)
INC L
LD D,(HL)
LD HL,(LB6_80BD)
EX DE,HL
SBC HL,DE
CALL gbf_abs
JR C,gbf_b8
LD HL,LB6_80BF
CP (HL)
JR Z,$+4
JR NC,gbf_b8
LD E,A
LD D,0
LD HL,LB6_B604
ADD HL,DE
LD A,(HL)
CP C
JR C,gbf_b8
LD B,0
SCF
RET
gbf_abs:
BIT 7,H
JR Z,gbf_ab1
XOR A
SUB L
LD L,A
SBC A,A
SUB H
LD H,A
gbf_ab1:
LD A,H
ADD A,255
LD A,L
RET''')
