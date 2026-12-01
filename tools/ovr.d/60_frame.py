# Frame layer (B6) and polygon window (A) native rewrites.  Label prefix fz.
# B6 lives in one segment: plain JP/CALL inside B6 only.
#
# Zero page used by the frame layer (FZ = &D2..&E1): fz_p &D2, fz_q &D4, fz_n &DF, fz_t &E0, fz_u &E1.
# Clip window: R_CL &0A, R_CR &0B, R_CT &0C, R_CB &0D.  R_NDISCL &0F00 (page), R_NDISCR _NDR (page, 20_raster.py; the BBC's &1135 is R_PTA only), R_NDT &1133, R_NDB &1134.

_fz_items={(i.map,i.addr) for i in items}
# hz: a T_ trampoline's target called straight (one far hop, not two), leaving tA (= the routine's A) and &F4
# (= GFXBANK) as tback does; carry kept on the way in, N/Z from A on the way out (as tback's LDA)
refs['M'].add(0x22D3)
def _hzT(bank,target,save=True):
    t=('LD (LM_22D3),A\n' if save else '')+f'LD A,{bank}\nLD (0xF4),A\n'+('LD A,(LM_22D3)\n' if save else '')
    return t+f'@C {target}\nLD (LM_22D3),A\nLD A,6\nLD (0xF4),A\nLD A,(LM_22D3)\nINC A\nDEC A\n'
# a trampoline that tests KMODE first (T_SPAN, T_MARKDIRTY): K mode goes through it, else straight
_hzk=[0]
def _hzTk(stub,target):
    _hzk[0]+=1; k=_hzk[0]
    return f'''LD (LM_22D3),A
LD A,(LM_22CB)
OR A
JP P,hztk{k}a
LD A,(LM_22D3)
@C {stub}
JR hztk{k}b
hztk{k}a:
LD A,5
LD (0xF4),A
LD A,(LM_22D3)
@C {target}
LD (LM_22D3),A
LD A,6
LD (0xF4),A
LD A,(LM_22D3)
INC A
DEC A
hztk{k}b:
'''
def _fzO(mp,a,b,t=''):
    if (mp,a) in _OFF: return
    if not ((mp,a) in _fz_items and (mp,b) in _fz_items): print('REBASE-OFF wrapper bounds',mp,hex(a),hex(b)); return
    O(mp,a,b,t)
for _a in (0xB604,0xB704,0x80BB,0x80BD,0x80BF,0x8D6A,0x8D6B): refs['B6'].add(_a)
refs['M'].add(0x22C4)
refs['B6'].add(0xB804)   # hz: the planet rows' keep flag (was gzdc_v, a code-segment byte written from other segments)

# ---- f_sunrows / f_plrows / f_discspans / f_hwbuild
# Rows R_NDT..R_NDB of a disc (centre cx16, cy16, radius r) into R_NDISCL/R.  n(k) = HW[k] (k = |row - cy|).
# Rows cy-k and cy+k share n, so k runs once for both (the symmetric loop) and then once more for the rows
# on one side only (the tail loop).  The 6502's "slow" path (the disc crosses the window's side) reduces to
# thresholds on n: row empty if n < ET; R = CR if n >= BT else cx+n; L = CL if n >= LT else cx-n.
# Main set in the symmetric loop: DE = &HW[k], H = HIGH(R_NDISCR) (Grind6: page-aligned), B = cy-k, C = cy+k;
# shadow: H' = &0F, D' = cy-k, E' = cy+k, B' = count.  Tail loop: DE, HL = R_NDISCR+y, BC = R_NDISCL+y.
# (Grind6 rows) fzfast / fzslow publish RWS_FAST (&18FF, 22_raster3.py): 1 = the rows are inside CL..CR
_DS=f'''LD HL,(7647)
LD DE,(7649)
LD A,(LM_22C4)
LD BC,LB6_8D6B
EXX
LD DE,LB6_B704
fzds_go:
LD (fzv_tab),DE
EXX
LD (fzv_cx),HL
LD (fzv_cy),DE
LD (fzv_r),A
LD H,B
LD L,C
CP (HL)
JR Z,fzds_1
LD (HL),A
LD DE,(fzv_tab)
CALL LB6_8D6C
fzds_1:
LD HL,(fzv_cy)
LD A,(fzv_r)
JR fzds_1b
fz38_c:
LD (HL),A
LD DE,LB6_B604
CALL LB6_8D6C
LD HL,(fzv_cy)
LD A,(fzv_r)
JR fzds_1b
LB6_895B:
LD HL,(LB6_80BB)
LD (fzv_cx),HL
LD DE,(LB6_80BD)
LD (fzv_cy),DE
LD HL,LB6_B604
LD (fzv_tab),HL
LD A,(LB6_80BF)
LD (fzv_r),A
LD HL,LB6_8D6A
CP (HL)
JR NZ,fz38_c
LD H,D
LD L,E
fzds_1b:
; f_discspans' choice (the BBC's fdk_*: F_DROK &1BBA, fdk_chk below): the rows kept, as they are now -> return
PUSH HL
PUSH AF
CALL fdk_chk
JR NZ,fzds_bd
POP AF
POP HL
LD A,(fdk_b)
LD B,0
LD D,B
RET
fzds_bd:
POP AF
POP HL
; Grind5: the 6502's leftovers in fz_p/fz_q/fz_t/fz_n (&D2-&E1) are not stored: F_FRAME restores that zero
; page and nothing reads them before (the kept-rows path leaves them unwritten too)
LD C,A
LD B,0
OR A
SBC HL,BC
EX DE,HL
LD H,D
LD L,E
ADD HL,BC
ADD HL,BC
LD A,H
OR A
JP M,fzds_none
LD A,(0x0D)
JR NZ,fzdx1
CP L
JR NC,fzdx2
fzdx1:
LD L,A
fzdx2:
LD A,D
OR A
LD A,(0x0C)
JP M,fzdx3
JR NZ,fzds_none
CP E
JR C,fzdx4
fzdx3:
LD E,A
fzdx4:
LD A,L
CP E
JR C,fzds_none
LD (0x1134),A
LD A,E
LD (0x1133),A
LD A,(fzv_cx+1)
OR A
JR NZ,fzslow
LD HL,fzv_r
LD A,(fzv_cx)
SUB (HL)
JR C,fzslow
LD HL,0x0A
CP (HL)
JR C,fzslow
LD HL,fzv_r
LD A,(fzv_cx)
ADD A,(HL)
JR C,fzslow
LD HL,0x0B
CP (HL)
JR Z,fzfast
JR NC,fzslow
fzfast:
LD A,1
LD (0x18FF),A
LD A,(fzv_cx)
LD (fzfs_c1+1),A
LD (fzfs_c3+1),A
LD (fzft_c1+1),A
SCF
RLA
LD (fzfs_c2+1),A
LD (fzfs_c4+1),A
LD (fzft_c2+1),A
LD HL,fzfs
LD (fzk_sym+1),HL
LD HL,fzft
LD (fzk_tail+1),HL
CALL fzrun
JP gzdc_end
fzds_none:
LD A,1
LD (0x1133),A
XOR A
LD (0x1134),A
JP gzdc_end
fzslow:
XOR A
LD (0x18FF),A
fzsl1:
LD HL,(fzv_cx)
LD A,H
INC A
CP 3
JP NC,fzsl_all
LD A,L
; cx low byte -> the clipped loops' cx and 2cx+1 slots
LD (gzs_c1a+1),A
LD (gzs_c1b+1),A
LD (gzs_c1c+1),A
LD (gzt_c1a+1),A
LD (gzt_c1b+1),A
LD (gzt_c1c+1),A
SCF
RLA
LD (gzs_c2a+1),A
LD (gzt_c2a+1),A
CALL gz_crcl
LD DE,(fzv_cx)
LD A,(0x0A)
LD L,A
LD H,0
OR A
SBC HL,DE
CALL fzclamp
JP C,fzsl_all
LD (gzv_et),A
LD A,(0x0B)
LD C,A
LD B,0
EX DE,HL
PUSH HL
OR A
SBC HL,BC
POP DE
CALL fzclamp
JP C,fzsl_all
LD HL,gzv_et
CP (HL)
JR C,fzsl2
LD (HL),A
fzsl2:
LD A,(0x0B)
LD L,A
LD H,0
OR A
SBC HL,DE
CALL fzclamp
LD (gzv_bt),A
SBC A,A
LD (gzv_bn),A
LD A,(0x0A)
LD C,A
LD B,0
LD H,D
LD L,E
OR A
SBC HL,BC
CALL fzclamp
LD (gzv_lt),A
SBC A,A
LD (gzv_ln),A
LD HL,gzs_go
LD (fzk_sym+1),HL
LD HL,gzt_go
LD (fzk_tail+1),HL
CALL fzrun
JP gzdc_end
; ---- f_discspans' key, exactly as the BBC's (gfx-frame.asm): cy, cx (low bytes) and r as at the last build,
; else noted (no rows kept: F_DROK clear); then, with F_DROK bit 7 set, cy and cx high, the half-width table and
; the window as noted -> the rows are kept as R_NDISCL/R hold them NOW (R_DISCROWS' and f_disc2's empty-row fills
; may have overwritten them since: the BBC reuses them all the same, and so must we), R_NDT/R_NDB put back; else
; built and, when not moved, noted (fdk_nt) by gzdc_end with F_DROK = &80.  R_POLY clears F_DROK (_PA, gzsh_dr).
; Z: kept.  NZ: build.
fdk_chk:
LD HL,fdk_y
LD A,(fzv_cy)
CP (HL)
JR NZ,fdk_mv
INC HL
LD A,(fzv_cx)
CP (HL)
JR NZ,fdk_mv
INC HL
LD A,(fzv_r)
CP (HL)
JR NZ,fdk_mv
LD A,(0x1BBA)
OR A
JP P,fdk_new
INC HL
LD A,(fzv_cy+1)
CP (HL)
JR NZ,fdk_new
INC HL
LD A,(fzv_cx+1)
CP (HL)
JR NZ,fdk_new
INC HL
LD A,(fzv_tab+1)
CP (HL)
JR NZ,fdk_new
INC HL
LD A,(0x0A)
CP (HL)
JR NZ,fdk_new
INC HL
LD A,(0x0B)
CP (HL)
JR NZ,fdk_new
INC HL
LD A,(0x0C)
CP (HL)
JR NZ,fdk_new
INC HL
LD A,(0x0D)
CP (HL)
JR NZ,fdk_new
LD HL,(fdk_t)
LD (0x1133),HL
RET
fdk_mv:
LD A,(fzv_cy)
LD (fdk_y),A
LD A,(fzv_cx)
LD (fdk_x),A
LD A,(fzv_r)
LD (fdk_r),A
XOR A
LD (0x1BBA),A
LD (fdk_nt),A
INC A
RET
fdk_new:
LD A,1
LD (fdk_nt),A
OR A
RET
gzdc_end:
LD A,(fdk_nt)
OR A
JR Z,gzdc_e9
XOR A
LD (fdk_nt),A
LD A,(fzv_cy+1)
LD (fdk_k),A
LD A,(fzv_cx+1)
LD (fdk_k+1),A
LD A,(fzv_tab+1)
LD (fdk_k+2),A
LD HL,(0x0A)
LD (fdk_k+3),HL
LD HL,(0x0C)
LD (fdk_k+5),HL
LD HL,(0x1133)
LD (fdk_t),HL
LD A,0x80
LD (0x1BBA),A
gzdc_e9:
LD B,0
LD D,B
RET
fdk_y:
DB 0
fdk_x:
DB 0
fdk_r:
DB 0
fdk_k:
DS 7
fdk_t:
DB 0
fdk_b:
DB 0
fdk_nt:
DB 0
fzsl_all:
LD A,(0x1133)
LD C,A
LD B,0x0F
LD A,(0x1134)
SUB C
INC A
LD E,A
LD L,C
LD H,HIGH({_NDR})
fzsla1:
LD (HL),0
LD A,255
LD (BC),A
INC L
INC C
DEC E
JR NZ,fzsla1
JP gzdc_end
; HL signed -> A = max(HL,0) if HL < 256, carry clear; HL >= 256: carry set, A = 0
fzclamp:
LD A,H
OR A
JR NZ,fzcl1
LD A,L
RET
fzcl1:
RLA
CCF
LD A,0
RET
; ---- the row driver: T, B, cy16, table -> symmetric and tail loops (via fzk_sym, fzk_tail)
fzrun:
LD HL,(fzv_tab)
LD A,(fzv_cy+1)
OR A
JR Z,fzr1
JP M,fzr_a
JP fzr_b
fzr1:
LD A,(0x1133)
LD C,A
LD A,(fzv_cy)
CP C
JR C,fzr_a
LD B,A
LD A,(0x1134)
CP B
JR C,fzr_b
SUB B
LD E,A
LD A,B
SUB C
LD D,A
CP E
JR C,fzr2
LD A,E
fzr2:
INC A
PUSH DE
EX DE,HL
LD H,HIGH({_NDR})
LD C,B
LD L,B
EXX
LD H,0x0F
LD D,A
LD A,(fzv_cy)
LD E,A
LD B,D
LD D,A
CALL fzk_sym
EXX
POP HL
LD A,L
SUB H
RET Z
JR C,fzr3
EXX
LD A,E
EXX
LD C,A
LD A,(0x1134)
INC A
LD (fzgt_e+1),A
LD (fzft_e+1),A
LD A,0x2C
CALL fzt_dir
LD A,C
JR fzt_go
fzr3:
EXX
LD A,D
EXX
LD C,A
LD A,(0x1133)
DEC A
LD (fzgt_e+1),A
LD (fzft_e+1),A
LD A,0x2D
CALL fzt_dir
LD A,C
JR fzt_go
fzr_a:
LD A,(0x1133)
LD C,A
LD A,(fzv_cy)
LD B,A
LD A,C
SUB B
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
EX DE,HL
LD A,(0x1134)
INC A
LD (fzgt_e+1),A
LD (fzft_e+1),A
LD A,0x2C
CALL fzt_dir
LD A,C
JR fzt_go
fzr_b:
LD A,(0x1134)
LD C,A
LD A,(fzv_cy)
SUB C
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
EX DE,HL
LD A,(0x1133)
DEC A
LD (fzgt_e+1),A
LD (fzft_e+1),A
LD A,0x2D
CALL fzt_dir
LD A,C
fzt_go:
LD C,A
LD L,A
LD H,HIGH({_NDR})
LD B,0x0F
fzk_tail:
JP 0
fzk_sym:
JP 0
fzt_dir:
LD HL,fzv_tdir
CP (HL)
RET Z
LD (HL),A
LD (fzgt_d1),A
LD (fzft_d1),A
SUB 0x20
LD (fzgt_d2),A
LD (fzft_d2),A
RET
fzv_tdir:
DB 0
; ---- fast loops (no clipping): R = cx + n, L = (2cx + 1) + NOT R
fzfs:
EXX
LD L,B
LD B,H
EXX
LD L,D
LD D,H
; unrolled by two (an odd count enters at the second copy); the table never crosses a page here (k <= 128)
SRL B
JR C,fzfs_o
fzfs_x:
EXX
LD A,(DE)
fzfs_c1:
ADD A,0
LD (HL),A
LD (BC),A
CPL
fzfs_c2:
ADD A,0
INC E
DEC L
INC C
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
fzfs_y:
EXX
LD A,(DE)
fzfs_c3:
ADD A,0
LD (HL),A
LD (BC),A
CPL
fzfs_c4:
ADD A,0
INC E
DEC L
INC C
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
DJNZ fzfs_x
LD D,L
RET
fzfs_o:
INC B
JR fzfs_y
fzft:
LD A,(DE)
fzft_c1:
ADD A,0
LD (HL),A
CPL
fzft_c2:
ADD A,0
LD (BC),A
INC DE
fzft_d1:
INC L
fzft_d2:
INC C
LD A,C
fzft_e:
CP 0
JR NZ,fzft
RET
; ---- clipped loops: n = HW[k] falls as k grows, so the clip state (R = CR when n >= BT, L = CL when
; n >= LT, empty when n < ET) only moves forward: one loop per state, left when n drops below its threshold
; (gzd_calc picks the next state and its threshold).  gzv_bn/gzv_ln nonzero: that side never clips.
; A = n -> carry: empty; else IYL = state (bit 0 R clipped, bit 1 L clipped), gzv_t = exit threshold, A = n
gzd_calc:
LD HL,gzv_et
CP (HL)
RET C
LD IYH,A
LD A,(HL)
LD (gzv_t),A
LD IYL,0
LD A,(gzv_bn)
OR A
JR NZ,gzd_c1
LD HL,gzv_bt
LD A,IYH
CP (HL)
JR C,gzd_c1
INC IYL
LD A,(gzv_t)
CP (HL)
JR NC,gzd_c1
LD A,(HL)
LD (gzv_t),A
gzd_c1:
LD A,(gzv_ln)
OR A
JR NZ,gzd_c2
LD HL,gzv_lt
LD A,IYH
CP (HL)
JR C,gzd_c2
INC IYL
INC IYL
LD A,(gzv_t)
CP (HL)
JR NC,gzd_c2
LD A,(HL)
LD (gzv_t),A
gzd_c2:
LD A,IYH
OR A
RET
; CR and CL into the clipped loops (when changed)
gz_crcl:
LD A,(0x0B)
LD HL,gzv_lcr
CP (HL)
JR Z,gzcc1
LD (HL),A
LD (gzs_cr1+1),A
LD (gzs_cr3+1),A
LD (gzs_cr4+1),A
LD (gzt_cr1+1),A
LD (gzt_cr3+1),A
gzcc1:
LD A,(0x0A)
INC HL
CP (HL)
RET Z
LD (HL),A
LD (gzs_cl2+1),A
LD (gzs_cl3+1),A
LD (gzt_cl2+1),A
LD (gzt_cl3+1),A
RET
; gzs loops: main set DE = &HW[k], HL = R_NDISCR+cy-k, BC = R_NDISCR+cy+k (H = B = its page);
; shadow HL = &0F00+cy-k, DE = &0F00+cy+k, B = count, C = CL in gzs_b2.  D' restored from L' on return.
gzs_go:
LD L,D
LD D,H
EXX
LD L,B
LD B,H
LD A,(DE)
gzs_disp:
PUSH HL
CALL gzd_calc
POP HL
JR C,gzs_pe
LD A,IYL
DEC A
JR Z,gzs_d1
DEC A
JR Z,gzs_d2
DEC A
JR Z,gzs_d3
LD A,(gzv_t)
LD (gzs_t0+1),A
LD A,IYH
JP gzs_p0
gzs_d1:
LD A,(gzv_t)
LD (gzs_t1+1),A
LD A,IYH
JP gzs_p1
gzs_d2:
LD A,(gzv_t)
LD (gzs_t2+1),A
gzs_cl2:
LD A,0
EXX
LD C,A
EXX
LD A,IYH
JP gzs_p2
gzs_d3:
LD A,(gzv_t)
LD (gzs_t3+1),A
LD A,IYH
JP gzs_p3
gzs_be:
EXX
gzs_pe:
XOR A
LD (HL),A
LD (BC),A
DEC A
DEC L
INC C
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
DJNZ gzs_be
LD D,L
RET
gzs_b2:
EXX
LD A,(DE)
gzs_t2:
CP 0
JR C,gzs_disp
gzs_p2:
gzs_c1c:
ADD A,0
LD (HL),A
LD (BC),A
INC E
DEC L
INC C
EXX
LD (HL),C
LD A,C
LD (DE),A
DEC L
INC E
DJNZ gzs_b2
LD D,L
RET
gzs_b1:
EXX
LD A,(DE)
gzs_t1:
CP 0
JR C,gzs_disp
gzs_p1:
NEG
gzs_c1b:
ADD A,0
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
EXX
gzs_cr1:
LD A,0
LD (HL),A
LD (BC),A
INC E
DEC L
INC C
EXX
DJNZ gzs_b1
LD D,L
RET
gzs_b0:
EXX
LD A,(DE)
gzs_t0:
CP 0
JP C,gzs_disp
gzs_p0:
gzs_c1a:
ADD A,0
LD (HL),A
LD (BC),A
CPL
gzs_c2a:
ADD A,0
INC E
DEC L
INC C
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
DJNZ gzs_b0
LD D,L
RET
gzs_b3:
EXX
LD A,(DE)
gzs_t3:
CP 0
JP C,gzs_disp
gzs_p3:
gzs_cr3:
LD (HL),0
gzs_cr4:
LD A,0
LD (BC),A
gzs_cl3:
LD A,0
INC E
DEC L
INC C
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
DJNZ gzs_b3
LD D,L
RET
; tail: DE = &HW[k], HL = R_NDISCR + y, BC = R_NDISCL + y, C = first row; rows to fzgt_e (direction fzgt_d1)
gzt_go:
LD A,(fzgt_d1)
CP 0x2C
LD A,(fzgt_e+1)
JR Z,gzt_g1
SUB C
NEG
JR gzt_g2
gzt_g1:
SUB C
gzt_g2:
LD IXL,A
LD A,(fzgt_d1)
PUSH HL
LD HL,gzv_dir
CP (HL)
JR Z,gzt_g3
LD (HL),A

LD (gzt_d10),A
LD (gzt_d11),A
LD (gzt_d12),A
LD (gzt_d13),A
LD (gzt_d14),A
SUB 0x20
LD (gzt_d20),A
LD (gzt_d21),A
LD (gzt_d22),A
LD (gzt_d23),A
LD (gzt_d24),A
gzt_g3:
POP HL
LD A,(DE)
gzt_disp:
PUSH HL
CALL gzd_calc
POP HL
JR C,gzt_pe
LD A,IYL
DEC A
JR Z,gzt_d1
DEC A
JR Z,gzt_d2
DEC A
JR Z,gzt_d3
LD A,(gzv_t)
LD (gzt_t0+1),A
LD A,IYH
JP gzt_p0
gzt_d1:
LD A,(gzv_t)
LD (gzt_t1+1),A
LD A,IYH
JP gzt_p1
gzt_d2:
LD A,(gzv_t)
LD (gzt_t2+1),A
LD A,IYH
JP gzt_p2
gzt_d3:
LD A,(gzv_t)
LD (gzt_t3+1),A
LD A,IYH
JP gzt_p3
gzt_pe:
XOR A
LD (HL),A
DEC A
LD (BC),A
gzt_d14:
INC L
gzt_d24:
INC C
DEC IXL
JR NZ,gzt_pe
RET
gzt_b0:
LD A,(DE)
gzt_t0:
CP 0
JP C,gzt_disp
gzt_p0:
gzt_c1a:
ADD A,0
LD (HL),A
CPL
gzt_c2a:
ADD A,0
LD (BC),A
INC DE
gzt_d10:
INC L
gzt_d20:
INC C
DEC IXL
JR NZ,gzt_b0
RET
gzt_b1:
LD A,(DE)
gzt_t1:
CP 0
JP C,gzt_disp
gzt_p1:
NEG
gzt_c1b:
ADD A,0
LD (BC),A
gzt_cr1:
LD (HL),0
INC DE
gzt_d11:
INC L
gzt_d21:
INC C
DEC IXL
JR NZ,gzt_b1
RET
gzt_b2:
LD A,(DE)
gzt_t2:
CP 0
JP C,gzt_disp
gzt_p2:
gzt_c1c:
ADD A,0
LD (HL),A
gzt_cl2:
LD A,0
LD (BC),A
INC DE
gzt_d12:
INC L
gzt_d22:
INC C
DEC IXL
JR NZ,gzt_b2
RET
gzt_b3:
LD A,(DE)
gzt_t3:
CP 0
JP C,gzt_disp
gzt_p3:
gzt_cr3:
LD (HL),0
gzt_cl3:
LD A,0
LD (BC),A
INC DE
gzt_d13:
INC L
gzt_d23:
INC C
DEC IXL
JR NZ,gzt_b3
RET
fzgt_e:
DW 0
fzgt_d1:
DB 0
fzgt_d2:
DB 0
gzv_et:
DB 0
gzv_bt:
DB 0
gzv_lt:
DB 0
gzv_bn:
DB 0
gzv_ln:
DB 0
gzv_t:
DB 0
gzv_dir:
DB 0
gzv_lcr:
DB 0,0
; the disc's centre, radius and half-width table (f_cx/f_cxh, f_cy, f_r, fpr_ld2+2: fdk_chk's key)
fzv_cx:
DW 0
fzv_cy:
DW 0
fzv_r:
DB 0
fzv_tab:
DW 0
; (layout: never executed; these references keep this build's segment partition, which matters only because
; the stardust's stq table code is layout sensitive on this base: other partitions put it across a page and
; iteration 0 fails or iteration 62 hangs in stqcy9/rzsp_ps; grind5/platform fixes that)
LD HL,(LB6_80BB)
LD HL,(LB6_80BD)
LD A,(LB6_80BF)
LD (0xD2),HL
LD (0xD4),HL
LD (0xE0),HL
LD (0xDF),A
DS 110
'''
_fzO('B6',0x8915,0x8D64,_DS)

# f_hwbuild: A = r, DE = table: table[d] = x for d = 0..r (x walked down from r while x*x + d*d > r*r).
# e (16-bit) in HL, 2d+1 in DE, 2x-1 in BC; shadow HL' = table pointer, D' = x, B' = r - d, C' = last step
# (0 d, 1 x, 2 none) for the fz_t/fz_u the 6502 leaves.
_fzO('B6',0x8D6C,0x8DC1,'''PUSH DE
LD L,A
LD H,0
ADD HL,HL
DEC HL
LD B,H
LD C,L
LD HL,0
LD DE,0xFFFF
EXX
POP HL
LD D,A
LD B,A
LD C,2
LD (HL),D
INC HL
OR A
JR Z,fzhwz
LD C,0
fzhw6:
EXX
ADD HL,DE
DEC DE
DEC DE
JR NC,fzhw2
fzhw1:
EXX
LD (HL),A
INC HL
DJNZ fzhw6
JR fzhwt
fzhw2:
ADD HL,BC
DEC BC
DEC BC
DEC A
JR NC,fzhw2
EXX
LD (HL),A
INC HL
DJNZ fzhw6
fzhwt:
LD D,A
DEC HL
DEC HL
CP (HL)
INC HL
INC HL
JR Z,fzhw0
INC C
EXX
LD (0xD2),HL
LD HL,2
ADD HL,BC
LD (0xE0),HL
XOR A
SUB E
LD E,A
LD B,0
LD D,B
RET
fzhw0:
EXX
LD A,L
LD (0xD2),HL
LD HL,0xFFFD
OR A
SBC HL,DE
LD (0xE0),HL
LD E,A
LD B,0
LD D,B
RET
fzhwz:
EXX
LD (0xD2),HL
LD E,1
LD B,0
LD D,B
RET''')

# ---- text overlay: f_rowptr, f_text1, f_clipx, f_text2, f_glyph (B6 &9149-&9367)
# F_TCH (24 bytes, bit 1 / 2 per buffer: changed), F_TMR (row has characters), F_TM (24 x 32 cells).
# The screen is written in CPC layout directly: line l of text row r, column c = &4000 + l*&800 + r*64 + 2c.
for _a in (0x8000,0x8001,0x81E3,0xB5D5,0xB8EA,0x825B,0x825D,0x80F1,0x80F2,0x8198): refs['B6'].add(_a)
refs['M'].add(0x22CB); refs['M'].add(0x2C00); refs['M'].add(0x22D3)
_TX=f'''LB6_9368:
LD A,(LB6_8000)
LD C,A
LD HL,LB6_825B
ADD HL,BC
LD A,(HL)
CP 192
JR NC,fzt10
LD E,A
LD A,255
LD (8),A
XOR A
LD (9),A
DEC A
CALL gz_mdy
LD A,(LB6_8000)
LD C,A
LD HL,LB6_825D
ADD HL,BC
LD E,(HL)
CALL gz_mdy
LD A,(LB6_8000)
LD C,A
LD HL,LB6_825B
ADD HL,BC
LD (HL),255
LD HL,LB6_825D
ADD HL,BC
LD (HL),0
fzt10:
XOR A
LD (LB6_81B3),A
INC C
LD A,C
LD (LB6_80F1),A
XOR 3
LD (LB6_80F2),A
LD A,(LB6_80F3)
AND C
RET Z
LD A,(LB6_80F5)
LD C,A
fzt11:
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F1)
AND (HL)
CALL NZ,fzt_row1
LD A,(LB6_80F4)
CP C
JR Z,fzt11x
DEC C
JP P,fzt11
fzt11x:
LD B,0
LD D,B
RET
fzt_row1:
LD A,C
LD (0xDE),A
CALL fzt_rowp
LD E,31
fzt12:
LD HL,(fzv_rp)
LD D,0
ADD HL,DE
LD A,(HL)
OR A
JP P,fzt17
LD A,E
LD (0xE1),A
ADD A,A
ADD A,A
ADD A,A
LD (8),A
OR 7
LD (9),A
CALL fzt_clipx
JR NC,fzt16
LD A,(0xDE)
ADD A,A
ADD A,A
ADD A,A
LD E,A
fzt13:
LD A,E
LD HL,0x0C
CP (HL)
JR C,fzt14
INC L
LD A,(HL)
CP E
JR C,fzt16
PUSH DE
LD B,0
LD D,B
CALL gz_mdy
POP DE
fzt14:
INC E
LD A,E
AND 7
JR NZ,fzt13
fzt16:
LD A,(0xE1)
LD E,A
LD A,(0xDE)
LD C,A
LD B,0
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F2)
AND (HL)
JR NZ,fzt17
LD HL,(fzv_rp)
LD D,0
ADD HL,DE
LD (HL),A
fzt17:
DEC E
JP P,fzt12
LD A,(0xDE)
LD C,A
LD B,0
LD HL,LB6_B5D5
ADD HL,BC
LD A,(HL)
OR A
RET NZ
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F1)
XOR (HL)
LD (HL),A
RET
fzt_rowp:
LD A,(0xDE)
LD L,A
LD H,0
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD DE,LB6_B8EA
ADD HL,DE
LD (fzv_rp),HL
RET
fzt_clipx:
LD A,(8)
LD HL,0x0A
CP (HL)
JR NC,fztc1
LD A,(HL)
LD (8),A
fztc1:
LD A,(9)
INC L
CP (HL)
JR C,fztc2
LD A,(HL)
LD (9),A
fztc2:
LD HL,8
CP (HL)
CCF
RET
LB6_9433:
; Grind6: the usual case, one row r = f_tlo = f_thi with characters, unchanged for this buffer (F_TCH), r <> 9
; (its dirty extents cross a page): R_WR and this buffer's R_DIRTYR over its 8 lines ORed straight; nothing
; written -> only f_tany's bookkeeping (f_tlo/f_thi would be set to r, r again); written -> the row's columns
; (fzt2d8, as fzt_row2 would reach it) then the bookkeeping (fzt2e).  Anything else: the general walk.
LD A,(LB6_80F4)
OR A
JP M,fzt2_none
LD C,A
LD HL,LB6_80F5
CP (HL)
JR NZ,fzt2_gen
CP 9
JR Z,fzt2_gen
LD HL,LB6_B5D5
ADD HL,BC
LD A,(HL)
OR A
JR Z,fzt2_gen
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F1)
AND (HL)
JR NZ,fzt2_gen
LD A,C
ADD A,A
ADD A,A
ADD A,A
LD L,A
LD E,A
LD H,0x1D
LD A,(HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
LD IXH,A
LD A,(LB6_8000)
OR A
LD H,0x12
JR Z,$+4
LD H,0x15
LD A,E
ADD A,0xB5
LD L,A
JR NC,$+3
INC H
LD A,(HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
LD E,A
OR IXH
JR NZ,fzt2_w
LD A,C
LD (0xDE),A
LD A,(LB6_80F2)
LD HL,LB6_80F3
AND (HL)
LD (HL),A
RET
fzt2_w:
LD A,C
LD (0xDE),A
LD (LB6_80F6),A
LD A,E
CALL fzt2d8
JP fzt2e
fzt2_none:
LD A,0xFF
LD (0xDE),A
RET
fzt2_gen:
LD A,0xFF
LD (0xDE),A
LD A,(LB6_80F4)
; rows f_thi..f_tlo with characters (F_TMR <> 0), top down
ASSERT HIGH(LB6_B5D5)==HIGH(LB6_B5D5+23)
ADD A,LOW(LB6_B5D5)
LD E,A
LD A,(LB6_80F5)
ADD A,LOW(LB6_B5D5)
LD L,A
LD H,HIGH(LB6_B5D5)
fzt2s:
LD A,(HL)
OR A
JR NZ,fzt2r
fzt2t:
LD A,L
CP E
JR Z,fzt2e
DEC L
JR fzt2s
fzt2r:
PUSH HL
PUSH DE
LD A,L
SUB LOW(LB6_B5D5)
LD C,A
CALL fzt_row2
POP DE
POP HL
JR fzt2t
fzt2e:
LD A,(LB6_80F2)
LD HL,LB6_80F3
AND (HL)
LD (HL),A
LD D,0
RET NZ
; no row changed for either buffer: the rows looked at become those with characters (none: &FF, 0);
; f_thn (the first row found) was noted on the way
LD A,(0xDE)
LD (LB6_80F4),A
OR A
LD A,0
JP M,fzt2n9
LD A,(LB6_80F6)
fzt2n9:
LD (LB6_80F5),A
RET
; row C (B = 0): fz_i = C (the first row found is f_thn)
fzt_row2:
LD A,(0xDE)
OR A
JP P,fzt2r1
LD A,C
LD (LB6_80F6),A
fzt2r1:
LD A,C
LD (0xDE),A
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F1)
AND (HL)
JR Z,fzt2w
XOR (HL)
LD (HL),A
LD DE,31
JP fzt27
; R_WR and this buffer's R_DIRTYR over the row's 8 lines: HL = R_WR + 8r, DE = R_DIRTYR + 8r
fzt2w:
LD A,(LB6_8000)
OR A
LD A,0x12
JR Z,$+4
LD A,0x15
LD D,A
LD A,C
ADD A,A
ADD A,A
ADD A,A
LD L,A
ADD A,0xB5
LD E,A
JR NC,$+3
INC D
LD H,0x1D
LD A,(HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
LD IXH,A
EX DE,HL
ASSERT LOW(0x12B5)==LOW(0x15B5)
LD A,C
CP 9
JP Z,fzt2d9
LD A,(HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
INC L
OR (HL)
fzt2d8:
LD IXL,A
OR IXH
JP Z,fzt2x
; something written in the row: the columns from the lowest left to the highest right edge (D = max, E = min)
LD A,C
ADD A,A
ADD A,A
ADD A,A
LD C,A
LD DE,0x00FF
LD A,IXH
OR A
JR Z,fzt2v
LD L,C
LD H,0x1D
LD B,8
fzt2u:
LD A,(HL)
OR A
JR Z,fzt2u1
CP D
JR C,$+3
LD D,A
LD H,0x10
LD A,(HL)
LD H,0x1D
CP E
JR NC,$+3
LD E,A
fzt2u1:
INC L
DJNZ fzt2u
fzt2v:
LD A,IXL
OR A
JR Z,fzt2k
; dirty: R_DIRTYL = R_DIRTYR - &C0
LD A,(LB6_8000)
OR A
LD HL,0x12B5
JR Z,$+5
LD HL,0x15B5
ADD HL,BC
LD B,8
fzt2v1:
LD A,(HL)
OR A
JR Z,fzt2v2
CP D
JR C,$+3
LD D,A
PUSH BC
LD BC,0xFF40
ADD HL,BC
LD A,(HL)
LD BC,0x00C0
ADD HL,BC
POP BC
CP E
JR NC,$+3
LD E,A
fzt2v2:
INC HL
DJNZ fzt2v1
fzt2k:
LD B,0
LD A,D
RRCA
RRCA
RRCA
AND 31
LD L,A
LD A,E
RRCA
RRCA
RRCA
AND 31
LD D,A
LD E,L
fzt27:
; columns E down to D: (F_TM + 32r) + E, E wrapping as the 6502's Y does
LD A,(0xDE)
RRCA
RRCA
RRCA
LD H,A
AND 0xE0
LD L,A
XOR H
LD H,A
PUSH DE
LD D,0
ADD HL,DE
LD DE,LB6_B8EA
ADD HL,DE
POP DE
JR fzt27b
fzt28:
LD A,D
CP E
JR Z,fzt2x
DEC E
JR NC,fzt27
DEC HL
fzt27b:
LD A,(HL)
OR A
JR Z,fzt28
JP M,fzt28
PUSH HL
PUSH DE
CALL fzt_glyph
POP DE
POP HL
JR fzt28
fzt2d9:
LD A,(HL)
INC HL
OR (HL)
INC HL
OR (HL)
INC HL
OR (HL)
INC HL
OR (HL)
INC HL
OR (HL)
INC HL
OR (HL)
INC HL
OR (HL)
JP fzt2d8
fzt2x:
LD A,(0xDE)
LD C,A
LD B,0
LD D,B
RET
fzt_padc:
NOP
NOP
NOP
NOP
NOP
NOP
fzgk_x:
LD A,E
OR A
LD A,0xFF
JR NZ,$+4
LD A,0x33
LD (fzgl_lm+1),A
LD A,E
CP 31
LD A,0xFF
JR NZ,$+4
LD A,0xCC
LD (fzgl_rm+1),A
LD A,0x3E
LD (fzgj),A
CALL fzgk_y
LD A,0x18
LD (fzgj),A
RET
; f_glyph: A = character, E = column, (fz_i) = text row
fzt_glyph:
LD C,A
LD A,(LM_22CB)
OR A
JP M,fzgk_km
; fast path: not an edge column, all 8 lines inside R_CT..R_CB
LD A,E
DEC A
CP 30
JR NC,fzgk
LD A,(0xDE)
LD D,A
ADD A,A
ADD A,A
ADD A,A
LD HL,(0x0C)
CP L
JR C,fzgk_y
LD B,A
LD A,H
SUB B
CP 7
JR C,fzgk_y
; screen &4000 + (row >> 2) * 256 + (row AND 3) * 64 + 2 * column, font &2C00 + (char - 32) * 8
LD A,D
RRCA
RRCA
LD D,A
AND 0x3F
ADD A,0x40
LD H,A
LD A,D
AND 0xC0
LD L,A
LD A,E
ADD A,A
ADD A,L
LD L,A
LD A,C
SUB 32
RLCA
RLCA
RLCA
LD C,A
AND 7
ADD A,HIGH(LM_2C00)
LD D,A
LD A,C
AND 0xF8
LD E,A
JP gzgu_8
fzgk_km:
PUSH BC
PUSH DE
LD A,(0xDE)
ADD A,A
ADD A,A
ADD A,A
LD L,A
ADD A,7
LD C,A
LD A,L
LD B,0
LD D,B
CALL @FLM_257B@
POP DE
POP BC
fzgk:
LD A,E
DEC A
CP 30
SBC A,A
JP Z,fzgk_x
fzgk_y:
LD A,(0xDE)
LD D,A
ADD A,A
ADD A,A
ADD A,A
LD B,A
LD HL,(0x0C)
LD A,L
SUB B
JR NC,$+3
XOR A
LD IXH,A
LD A,H
SUB B
RET C
CP 7
JR C,$+4
LD A,7
INC A
SUB IXH
RET Z
RET C
LD IXL,A
LD A,C
SUB 32
RLCA
RLCA
RLCA
LD L,A
AND 7
ADD A,HIGH(LM_2C00)
LD H,A
LD A,L
AND 0xF8
ADD A,IXH
LD L,A
EX DE,HL
LD A,L
LD L,0
SRL H
RR L
SRL H
RR L
ADD A,A
ADD A,L
LD L,A
LD A,IXH
ADD A,A
ADD A,A
ADD A,A
ADD A,0x40
ADD A,H
LD H,A
LD B,HIGH(fzgt_l)
fzgj:
JR gzgu
fzgl:
LD A,(DE)
INC E
OR A
JR Z,fzgl3
LD C,A
LD A,(BC)
fzgl_lm:
AND 0xFF
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
fzgl_rm:
AND 0xFF
OR (HL)
LD (HL),A
DEC L
DEC B
fzgl3:
LD A,H
ADD A,8
LD H,A
DEC IXL
JR NZ,fzgl
LD B,0
LD D,B
RET
fzgm:
gzgu:
LD A,(DE)
INC E
OR A
JR Z,fzgm3
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
fzgm3:
LD A,H
ADD A,8
LD H,A
DEC IXL
JR NZ,fzgm
LD B,0
LD D,B
RET
; Grind4: the usual 8 lines unrolled
gzgu_8:
LD B,HIGH(fzgt_l)
LD A,(DE)
INC E
OR A
JR Z,gzg8_0
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_0:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_1
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_1:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_2
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_2:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_3
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_3:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_4
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_4:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_5
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_5:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_6
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_6:
LD A,H
ADD A,8
LD H,A
LD A,(DE)
INC E
OR A
JR Z,gzg8_7
LD C,A
LD A,(BC)
OR (HL)
LD (HL),A
INC L
INC B
LD A,(BC)
OR (HL)
LD (HL),A
DEC L
DEC B
gzg8_7:
LD B,0
LD D,B
RET
fzv_gm:
DB 0
fzv_rp:
DW 0
fzv_wl:
DB 0
; (two spare bytes: without them this build's segment partition fails NO ROOM)
fzv_pad:
DS 2
; Grind6: font byte -> the left / right screen byte of a glyph line (each nibble's pixels doubled), page aligned
ALIGN 256,0
fzgt_l:
DB 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,17,17,17,17,17,17,17,17,17,17,17,17,17,17,17,17
DB 34,34,34,34,34,34,34,34,34,34,34,34,34,34,34,34,51,51,51,51,51,51,51,51,51,51,51,51,51,51,51,51
DB 68,68,68,68,68,68,68,68,68,68,68,68,68,68,68,68,85,85,85,85,85,85,85,85,85,85,85,85,85,85,85,85
DB 102,102,102,102,102,102,102,102,102,102,102,102,102,102,102,102,119,119,119,119,119,119,119,119,119,119,119,119,119,119,119,119
DB 136,136,136,136,136,136,136,136,136,136,136,136,136,136,136,136,153,153,153,153,153,153,153,153,153,153,153,153,153,153,153,153
DB 170,170,170,170,170,170,170,170,170,170,170,170,170,170,170,170,187,187,187,187,187,187,187,187,187,187,187,187,187,187,187,187
DB 204,204,204,204,204,204,204,204,204,204,204,204,204,204,204,204,221,221,221,221,221,221,221,221,221,221,221,221,221,221,221,221
DB 238,238,238,238,238,238,238,238,238,238,238,238,238,238,238,238,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255
fzgt_r:
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
DB 0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0,17,34,51,68,85,102,119,136,153,170,187,204,221,238,255
 ASSERT LOW(fzgt_l)==0 && fzgt_r==fzgt_l+256
'''
_fzO('B6',0x9350,0x95AB,_TX)

# ---- F_FRAME's keep of the zero page (&06-&27, &D2-&E1) in f_zsv: LDI chains
refs['B6'].add(0xB804)
# kept on the Z80 stack instead (LD HL,(zp) / PUSH HL; POP HL / LD (zp),HL): F_FRAME's body between is balanced.
# Not kept: SC/SCH &0A, P &0C and K3 &14-&1D, dead at MLOOP in the gate and the c1 session and not read on the way
# there (checked by leaving a constant in them instead: the gate and c1 still pass).  &D2 (KY1/KY13) is dead at
# MLOOP too but must be kept: the gate fails at iteration 5009 without it.
# (The dropped words used to be skipped by a JR: the shrunk layout let the ship blueprints into segment data,
# out of zxl's reach, and c1 failed at iteration 2691. link.py now keeps such data in fixed RAM.)
# Grind4: &D8/&D9 (fz_v3) are never written by the CPC frame (checked by logging every zero-page write between
# the keep and the restore over the gate run): not kept either.
_hzx=(0x0A,0x0C,0x14,0x16,0x18,0x1A,0x1C,0xD8)
_hzw=[a for a in list(range(6,0x28,2))+list(range(0xD2,0xE2,2)) if a not in _hzx]
_fzO('B6',0x84D1,0x85C6,''.join(f'LD HL,({a})\nPUSH HL\n' for a in _hzw))
_fzO('B6',0x8649,0x873E,''.join(f'POP HL\nLD ({a}),HL\n' for a in reversed(_hzw)))

# ---- L_REC: face levels for the ship being recorded (B6 &A8AE-&AA00, with l_dot and l_r32)
# Ls[axis] = r32(h(axis) . LLT), h = INWK high bytes / 2 (signed); each visible face: level from n . Ls.
# Dot products by quarter squares (QSL/QSH at LM_7000/LM_7200): fzl_dot sums over (IX+1..3) against the
# patched b, into DE.
for _a in (0x8019,0x8032,0x803E,0x9AE8): refs['B6'].add(_a)
for _a in (0x22C1,0x22C2,0x22C5,0x7000): refs['M'].add(_a)
def _term(k):
    # Grind6: signed quarter squares fzl_sql/fzl_sqh (adjacent pages, index = the 8-bit a+b or a-b as the old
    # JP P / NEG made it: |signed| with &80 -> 128): no abs, one INC H / DEC H.  p-lookups lo page then hi page
    # (H ends HIGH+1); m-lookups hi page first (parked in C, the a copy being dead), then lo with the borrow
    # (SBC A,C); H ends HIGH for every k.  p0 has DE = its own lookup.
    hp='LD H,HIGH(fzl_sql)\n' if k==0 else ''
    if k==0:
        pa='LD E,(HL)\nINC H\nLD D,(HL)\n'
    else:
        pa='LD A,E\nADD A,(HL)\nLD E,A\nINC H\nLD A,D\nADC A,(HL)\nLD D,A\n'
    ma='LD C,(HL)\nDEC H\nLD A,E\nSUB (HL)\nLD E,A\nLD A,D\nSBC A,C\nLD D,A\n'
    return f'''LD A,(IX+{k+1})
LD C,A
fzl_p{k}:
ADD A,0
LD L,A
{hp}{pa}LD A,C
fzl_m{k}:
SUB 0
LD L,A
{ma}'''
_qs=[snapbyte('M',0x7000+n)+256*snapbyte('M',0x7200+n) for n in range(129)]
assert all(_qs[n]==n*n//4 for n in range(129)), 'QSL/QSH'
_sq=[_qs[(v if v<128 else 256-v) if v!=128 else 128] for v in range(256)]
_sqtab='ALIGN 256,0\nfzl_sql:\n'+''.join('DB '+','.join(str(x&255) for x in _sq[i:i+32])+'\n' for i in range(0,256,32))+'fzl_sqh:\n'+''.join('DB '+','.join(str(x>>8) for x in _sq[i:i+32])+'\n' for i in range(0,256,32))+' ASSERT LOW(fzl_sql)==0 && fzl_sqh==fzl_sql+256\n'
def _setb(src):
    return ''.join(f'LD A,({src}+{k})\nLD (fzl_p{k}+1),A\nLD (fzl_m{k}+1),A\n' for k in range(3))
def _axis(ax,off):
    t=''
    for i in range(3):
        t+=f'LD A,({0x9C+off+2*i})\nLD C,A\nAND 0x7F\nSRL A\nBIT 7,C\nJR Z,$+4\nNEG\nLD (fzl_h+{i+1}),A\n'
    return t+f'CALL fzl_dot\nCALL fzl_r32\nLD (fzl_ls+{ax}),A\n'
_LREC=f'''LD A,(LM_22C1)
OR A
RET Z
PUSH BC
PUSH DE
{_setb('LM_22C5')}LD IX,fzl_h
{_axis(2,10)}{_axis(1,16)}{_axis(0,22)}{_setb('fzl_ls')}LD A,(LB6_8019)
LD C,A
LD B,0
LD HL,LB6_8032
ADD HL,BC
LD E,(HL)
LD HL,LB6_803E
ADD HL,BC
LD D,(HL)
PUSH DE
POP IY
LD A,(LM_22C2)
ADD A,A
LD L,A
LD H,B
LD BC,LB6_9AE8
ADD HL,BC
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
PUSH HL
POP IX
LD A,(LM_22C1)
LD B,A
fzl_f:
LD A,(IY+0)
OR A
JR Z,fzl_f9
INC A
JR Z,fzl_fx
CALL fzl_dot
BIT 7,D
JR NZ,fzl_fn
LD HL,16
ADD HL,DE
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,H
LD C,A
RRCA
RRCA
RRCA
RRCA
AND 15
SCF
ADC A,C
INC A
JP M,fzl_fc
RRCA
RRCA
AND 0x1F
OR 0x80
fzl_f5:
LD (IY+0),A
fzl_f9:
LD A,(IX+0)
AND 15
ADD A,4
LD E,A
LD D,0
ADD IX,DE
INC IY
DJNZ fzl_f
POP DE
POP BC
RET
fzl_fn:
LD A,0x80
JR fzl_f5
fzl_fc:
LD A,0x9F
JR fzl_f5
fzl_fx:
CALL fzl_dot
BIT 7,D
LD A,0
JR NZ,fzl_g4
CALL fzl_r32
LD C,A
RRCA
RRCA
RRCA
RRCA
AND 15
SCF
ADC A,C
INC A
SRL A
SRL A
CP 32
JR C,$+4
LD A,31
fzl_g4:
OR 0x80
LD HL,0x1DD6
OR (HL)
JR fzl_f5
fzl_dot:
{_term(0)}{_term(1)}{_term(2)}RET
fzl_r32:
LD HL,16
ADD HL,DE
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,H
RET
fzl_h:
DB 0,0,0,0
fzl_ls:
DB 0,0,0
'''+_sqtab
_fzO('B6',0xAA8F,0xAC04,_LREC)

# ---- f_sight2 (B6 &93D4-&947B): overwritten? (bit 7 of R_WR or this buffer's R_DIRTYR on rows 76..117),
# else redraw: two spans (T_SPAN) and the vertical arms, pixel 0 of byte column 32, in CPC layout.
# f_sgs (frame_cold) comes back to fsg8 (Y = pair) or fsg3.
for _a in (0x8000,0x95BC,0x80C6): refs['B6'].add(_a)
for _a in (0x22BF,0x2331): refs['M'].add(_a)
for _a in (0x99CA,0x99CC,0x99D6,0x99D7): refs['B5'].add(_a)
refs['B6'].add(0xB601)
SPOK.append((7500,40))   # f_sight2 POP-reads R_WR rows 76..115
def _varm():
    t=''
    for y in list(range(76,86))+list(range(107,117)):
        a=0x4000+(y&7)*0x800+(y>>3)*64+32
        t+=f'LD HL,{a}\nLD A,(HL)\nAND 0x77\nOR C\nLD (HL),A\n'
    return t
_SG=f'''LD A,(LM_22BF)
OR A
JP Z,fzsg_off
LD A,(LB6_8000)
LD C,A
LD HL,LB6_95BC
ADD HL,BC
LD A,(HL)
OR A
JP Z,fzsg_new
; fzsg_dc[b]: F_DCOL[b] when a whole scan of rows 76..116 last found no dirty extent reaching x = 128, else &FF.
; f_discdirty (the only writer of dirty extents outside R_PRDYT..R_PRDYB: it folds the old disc spans into every
; row, and runs only when F_DCOL[b] changes) may have left stale ones: a change since then voids it.  Frames of b
; without this check (no sights, sights not drawn in b) void it too.
LD HL,LB6_B601
ADD HL,BC
LD A,(HL)
LD HL,fzsg_dc
ADD HL,BC
CP (HL)
JR Z,$+4
LD (HL),0xFF
; Grind6: R_WR rows outside the blocks (R_PRWT AND &F8) .. (R_PRWB OR 7) are 0 (r_wclear's invariant): R_PRWB < 72
; (none: R_PRWB = 0 too) -> no block of rows 76..116 inside, no R_WR test at all (R_PRWT >= 120 is too rare to test)
LD A,(LB5_99D7)
CP 72
JP C,fzsg_r1
; row SGY (96) from x SGX-SGOUT to SGX+SGOUT (f_wcov's test, inline; its fz_t/fz_u are dead too)
LD A,(0x1D00+96)
CP 108
JR C,fzsg_h0
LD A,(0x1000+96)
CP 149
JP C,LB6_9652
fzsg_h0:
; Grind6: rows 76..115 of R_WR POP-read (interrupts off, SP in R_WR; fzsg_wh uses no stack)
DI
LD (fzsg_sp),SP
LD SP,7500
; rows SGY-SGOUT..SGY+SGOUT (76..116): one covers x = SGX (f_wcov with A = X = SGX: R_WR >= &80 and R_WL <= &80,
; or this buffer's R_DIRTYR >= &80 and R_DIRTYL <= &80) -> redraw (fsg3).  The 6502's pair walk and f_sgs reach
; the same answer; their fz_t/fz_u (&E0/&E1) are dead here.
; Grind4: rows 76..115 read two at a time (LD HL,(nn)), eight rows ORed per test; a group with a bit 7 is looked
; at row by row (fzsg_wh/fzsg_dh, back through IY).  R_DIRTYL = R_DIRTYR - &C0 (rows 76..116 of R_DIRTYR: L < &40).
ASSERT LOW(0x12B5+116)<0x40 && HIGH(0x12B5+76)==HIGH(0x12B5+116) && HIGH(0x15B5+76)==HIGH(0x15B5+116)
POP HL
LD A,L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
JP M,fzsw0
fzswr0:
POP HL
LD A,L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
JP M,fzsw1
fzswr1:
POP HL
LD A,L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
JP M,fzsw2
fzswr2:
POP HL
LD A,L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
JP M,fzsw3
fzswr3:
POP HL
LD A,L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
POP HL
OR L
OR H
JP M,fzsw4
fzswr4:
LD SP,(fzsg_sp)
EI
LD A,(0x1D00+116)
ADD A,A
JR NC,fzsg_r1
LD A,(0x1000+116)
CP 0x81
JP C,LB6_9652
fzsg_r1:
; Grind6: this buffer's dirty extents are empty outside R_PRDYT..R_PRDYB (R_DISCROWS empties the rows it takes
; and starts the range afresh; every later mark widens it) but for f_discdirty's stale ones (fzsg_dc above):
; none of rows 76..116 inside -> no R_DIRTYR test
LD A,(LB6_8000)
LD C,A
LD HL,fzsg_dc
ADD HL,BC
LD A,(HL)
INC A
JR Z,fzsg_ds
LD HL,LB5_99CC
ADD HL,BC
LD A,(HL)
CP 76
JP C,fzsg_end
DEC HL
DEC HL
CP (HL)
JP C,fzsg_end
LD A,(HL)
CP 117
JP NC,fzsg_end
fzsg_ds:
LD A,C
OR A
JP NZ,fzsg_b1
LD A,(4885)
CP 108
JR C,fzsx_h0
LD A,(4693)
CP 149
JP C,LB6_9652
fzsx_h0:
LD HL,(4865)
LD A,L
OR H
LD HL,(4867)
OR L
OR H
LD HL,(4869)
OR L
OR H
LD HL,(4871)
OR L
OR H
JP M,fzsx0
fzsxr0:
LD HL,(4873)
LD A,L
OR H
LD HL,(4875)
OR L
OR H
LD HL,(4877)
OR L
OR H
LD HL,(4879)
OR L
OR H
JP M,fzsx1
fzsxr1:
LD HL,(4881)
LD A,L
OR H
LD HL,(4883)
OR L
OR H
LD HL,(4885)
OR L
OR H
LD HL,(4887)
OR L
OR H
JP M,fzsx2
fzsxr2:
LD HL,(4889)
LD A,L
OR H
LD HL,(4891)
OR L
OR H
LD HL,(4893)
OR L
OR H
LD HL,(4895)
OR L
OR H
JP M,fzsx3
fzsxr3:
LD HL,(4897)
LD A,L
OR H
LD HL,(4899)
OR L
OR H
LD HL,(4901)
OR L
OR H
LD HL,(4903)
OR L
OR H
JP M,fzsx4
fzsxr4:
LD A,(0x12B5+116)
ADD A,A
JP NC,fzsg_rec
LD A,(0x12B5+116-0xC0)
CP 0x81
JP C,LB6_9652
JP fzsg_rec
fzsg_b1:
LD A,(5653)
CP 108
JR C,fzsy_h0
LD A,(5461)
CP 149
JP C,LB6_9652
fzsy_h0:
LD HL,(5633)
LD A,L
OR H
LD HL,(5635)
OR L
OR H
LD HL,(5637)
OR L
OR H
LD HL,(5639)
OR L
OR H
JP M,fzsy0
fzsyr0:
LD HL,(5641)
LD A,L
OR H
LD HL,(5643)
OR L
OR H
LD HL,(5645)
OR L
OR H
LD HL,(5647)
OR L
OR H
JP M,fzsy1
fzsyr1:
LD HL,(5649)
LD A,L
OR H
LD HL,(5651)
OR L
OR H
LD HL,(5653)
OR L
OR H
LD HL,(5655)
OR L
OR H
JP M,fzsy2
fzsyr2:
LD HL,(5657)
LD A,L
OR H
LD HL,(5659)
OR L
OR H
LD HL,(5661)
OR L
OR H
LD HL,(5663)
OR L
OR H
JP M,fzsy3
fzsyr3:
LD HL,(5665)
LD A,L
OR H
LD HL,(5667)
OR L
OR H
LD HL,(5669)
OR L
OR H
LD HL,(5671)
OR L
OR H
JP M,fzsy4
fzsyr4:
LD A,(0x15B5+116)
ADD A,A
JR NC,fzsg_rec
LD A,(0x15B5+116-0xC0)
CP 0x81
JP C,LB6_9652
; the whole scan found nothing reaching x = 128: no stale extent does either (same value when it was not needed)
fzsg_rec:
LD A,(LB6_8000)
LD C,A
LD HL,LB6_B601
ADD HL,BC
LD A,(HL)
LD HL,fzsg_dc
ADD HL,BC
LD (HL),A
fzsg_end:
LD D,0
XOR A
RET
fzsg_off:
DEC A
LD (fzsg_dc),A
LD (fzsg_dc+1),A
INC A
RET
fzsg_new:
LD HL,fzsg_dc
ADD HL,BC
LD (HL),0xFF
JP LB6_9652
fzsg_dc:
DB 0xFF,0xFF
fzsg_sp:
DW 0
fzsg_wrd:
LD SP,(fzsg_sp)
EI
JP LB6_9652
fzsw0:
LD HL,7500
LD IY,fzswr0
JP fzsg_wh
fzsw1:
LD HL,7508
LD IY,fzswr1
JP fzsg_wh
fzsw2:
LD HL,7516
LD IY,fzswr2
JP fzsg_wh
fzsw3:
LD HL,7524
LD IY,fzswr3
JP fzsg_wh
fzsw4:
LD HL,7532
LD IY,fzswr4
JP fzsg_wh
fzsx0:
LD HL,4865
LD IY,fzsxr0
JP fzsg_dh
fzsx1:
LD HL,4873
LD IY,fzsxr1
JP fzsg_dh
fzsx2:
LD HL,4881
LD IY,fzsxr2
JP fzsg_dh
fzsx3:
LD HL,4889
LD IY,fzsxr3
JP fzsg_dh
fzsx4:
LD HL,4897
LD IY,fzsxr4
JP fzsg_dh
fzsy0:
LD HL,5633
LD IY,fzsyr0
JP fzsg_dh
fzsy1:
LD HL,5641
LD IY,fzsyr1
JP fzsg_dh
fzsy2:
LD HL,5649
LD IY,fzsyr2
JP fzsg_dh
fzsy3:
LD HL,5657
LD IY,fzsyr3
JP fzsg_dh
fzsy4:
LD HL,5665
LD IY,fzsyr4
JP fzsg_dh
; R_WL first (a group with a bit 7 is mostly rows right of the sight: R_WL > &80), then R_WR
fzsg_wh:
LD H,0x10
LD A,(HL)
CP 0x81
JR C,fzsg_wc0
fzsg_wb0:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc1
fzsg_wb1:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc2
fzsg_wb2:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc3
fzsg_wb3:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc4
fzsg_wb4:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc5
fzsg_wb5:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc6
fzsg_wb6:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc7
fzsg_wb7:
JP (IY)
fzsg_wc0:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb0
fzsg_wc1:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb1
fzsg_wc2:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb2
fzsg_wc3:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb3
fzsg_wc4:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb4
fzsg_wc5:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb5
fzsg_wc6:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb6
fzsg_wc7:
LD H,0x1D
LD A,(HL)
LD H,0x10
OR A
JP M,fzsg_wrd
JR fzsg_wb7
fzsg_dh:
LD C,8
fzsg_dh1:
LD A,(HL)
ADD A,A
JR NC,fzsg_dh2
DEC H
SET 6,L
LD A,(HL)
RES 6,L
INC H
CP 0x81
JP C,LB6_9652
fzsg_dh2:
INC L
DEC C
JR NZ,fzsg_dh1
JP (IY)
LB6_9652:
LD A,(LB6_8000)
LD C,A
LD HL,LB6_95BC
ADD HL,BC
LD (HL),255
LD A,(LB6_80C6)
LD (6),A
LD (7),A
LD A,108
LD (8),A
LD A,117
LD (9),A
LD E,96
'''+_hzTk('LM_2331','LB5_B0C0')+'''LD A,139
LD (8),A
LD A,148
LD (9),A
LD E,96
'''+_hzTk('LM_2331','LB5_B0C0')+'''LD A,(LB6_80C6)
AND 0x88
LD C,A
'''+_varm()+'''LD C,0
LD D,C
SCF
RET'''
_fzO('B6',0x9618,0x96BB,_SG)
_fzO('B6',0xAE8E,0xAEB1,'')   # f_sgs (frame_cold): the native f_sight2 above checks the rows itself

# ---- f_col (B6 &9017-&90B5): A = ramp (bit 7: fixed colour A AND 3), X = level -> R_COLE, R_COLO, R_COL2, R_COL3
# w = LT_P[ramp][X] + 256 LT_P[ramp][32+X]; a = lo AND 31, c = hi >> 2, b = (hi AND 3) * 8 + lo >> 5;
# row r = ((HL_r[a] EOR HL_r[c]) AND &F0) EOR HL_r[b], HL_r = LT_HL0 + 17r.  HL = HL0+a, IY = HL0+c, IX = HL0+b.
for _a in (0xA7F2,0xA7FB,0xA804,0xAA88): refs['B6'].add(_a)
def _crow(r,dst):
    return f'LD A,(IY+{17*r})\nXOR (HL)\nAND 0xF0\nXOR (IX+{17*r})\nLD ({dst}),A\n'+('ADD HL,BC\n' if r<3 else '')
def _gzct():
    # f_col for ramps 0-8, levels 0-31 from the constant LT_ tables: 4 bytes (R_COLE, R_COLO, R_COL2, R_COL3)
    m=lambda a: snapbyte('B6',a)
    out=[]
    for ramp in range(9):
        base=m(0xA7F2+ramp)|m(0xA7FB+ramp)<<8
        for x in range(32):
            hi=m(base+32+x); lo=m(base+x)
            y1=hi>>2; x1=lo&31; y2=((hi&3)<<3)|(lo>>5)
            out+=[m(0xA804+17*r+y2)^((m(0xA804+17*r+x1)^m(0xA804+17*r+y1))&0xF0) for r in range(4)]
    return '\n'.join('DB '+','.join(str(v) for v in out[i:i+16]) for i in range(0,len(out),16))
_COL=f'''AND 3
LD L,A
LD H,0
LD BC,LB6_AA88
ADD HL,BC
LD A,(HL)
LD (6),A
LD (7),A
LD (0x0FC9),A
LD (0x0FCA),A
LD B,0
RET
LB6_922F:
OR A
JP M,LB6_921E
CP 9
JP NC,gzcol_s
LD H,A
LD A,C
ADD A,A
ADD A,A
SRL H
JR NC,$+4
OR 0x80
LD L,A
LD DE,gzct
ADD HL,DE
LD A,(HL)
LD (6),A
INC HL
LD A,(HL)
LD (7),A
INC HL
LD A,(HL)
LD (0x0FC9),A
INC HL
LD A,(HL)
LD (0x0FCA),A
LD D,B
RET
gzct:
{_gzct()}
gzcol_s:
LD L,A
LD H,0
LD DE,LB6_A7F2
ADD HL,DE
LD E,(HL)
LD A,L
ADD A,9
LD L,A
ADC A,H
SUB L
LD H,A
LD D,(HL)
LD (OB6_9252),DE
LD HL,32
ADD HL,DE
LD (OB6_9249),HL
LB6_9249:
LD HL,(OB6_9249)
ADD HL,BC
LD D,(HL)
LD HL,(OB6_9252)
ADD HL,BC
LD E,(HL)
LD A,D
RRCA
RRCA
AND 0x3F
LD C,A
LD IY,LB6_A804
ADD IY,BC
LD A,E
RLCA
RLCA
RLCA
AND 7
LD C,A
LD A,D
AND 3
ADD A,A
ADD A,A
ADD A,A
OR C
LD C,A
LD IX,LB6_A804
ADD IX,BC
LD A,E
AND 31
LD C,A
LD HL,LB6_A804
ADD HL,BC
LD C,17
{_crow(0,6)}{_crow(1,7)}{_crow(2,0x0FC9)}{_crow(3,0x0FCA)}LD D,B
RET
OB6_9249:
DW 0
OB6_9252:
DW 0
; f_hback's (the hangar's) table pointers, set here: no store into this segment from another one
gzcol_hp:
LD HL,LB6_BC1F
LD (OB6_9252),HL
LD HL,LB6_BC21
LD (OB6_9249),HL
LD A,HIGH(LB6_BC21)
RET'''
_fzO('B6',0x921E,0x92BC,_COL)
refs['B6'].add(0xBC1F); refs['B6'].add(0xBC21)
_fzO('B6',0xB3E4,0xB3F8,'@C gzcol_hp\n')

# ---- f_ship's face loop (B6 &8E1C-&8EA5): fsh_skip, fsh_face, the vertex gather, fsh_next
# fz_ft &DA (face entry), fz_dl &D6 (levels), f_f, f_nf; vertices XX3 (&100) -> R_PXL/PXH/PYL/PYH (&EC0, 16 apart)
for _a in (0x8FC2,0x8FC3): refs['B6'].add(_a)
refs['M'].add(0x23A7)
_FSH='''JP LB6_9031
LB6_9031:
LD A,(LB6_8FC2)
OR A
JR Z,gzsh_end
LD B,A
LD HL,(0xDA)
LD DE,(0xD6)
gzsh_lp:
LD A,(DE)
OR A
JR NZ,gzsh_f
gzsh_nx:
LD A,(HL)
AND 15
ADD A,4
ADD A,L
LD L,A
JR NC,$+3
INC H
INC DE
DJNZ gzsh_lp
LD (0xDA),HL
gzsh_end:
LD A,(LB6_8FC2)
LD (LB6_8FC3),A
LD D,0
JP LB6_90AC
; colour index >= 9 (never seen in the gate): the generic LB6_922F call
gzsh_cs:
LD A,C
AND 31
LD C,A
LD B,0
LD A,(HL)
RRCA
RRCA
RRCA
RRCA
AND 15
CALL LB6_922F
POP HL
PUSH HL
INC HL
INC HL
INC HL
INC HL
EX DE,HL
JP gzsh_cr
gzsh_f:
LD (0xE0),A
LD C,A
LD A,(HL)
AND 15
LD (0xDF),A
CP 3
JR C,gzsh_nx
LD (0x0FC8),A
PUSH BC
PUSH DE
PUSH HL
; LB6_922F inlined for index v>>4 < 9: HL = gzct + (v>>4)*128 + (C&31)*4
LD A,(HL)
CP 0x90
JR NC,gzsh_cs
INC HL
INC HL
INC HL
INC HL
EX DE,HL
RLCA
RLCA
RLCA
LD L,A
AND 7
LD H,A
LD A,C
AND 31
ADD A,A
ADD A,A
XOR L
AND 0x7F
XOR L
LD L,A
LD BC,gzct
ADD HL,BC
LD A,(HL)
LD (6),A
INC HL
LD A,(HL)
LD (7),A
INC HL
LD A,(HL)
LD (0x0FC9),A
INC HL
LD A,(HL)
LD (0x0FCA),A
gzsh_cr:
LD A,(0xDF)
LD B,A
LD H,1
; the high bytes are only ORed here (stored by hzsh_h16 if any is not zero)
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3776),A
INC L
LD C,(HL)
INC L
LD A,(HL)
LD (3808),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3777),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3809),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3778),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3810),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3779),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3811),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3780),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3812),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3781),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3813),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3782),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3814),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3783),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3815),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3784),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3816),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3785),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3817),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3786),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3818),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3787),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3819),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3788),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3820),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3789),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3821),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3790),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3822),A
INC L
LD A,C
OR (HL)
LD C,A
DEC B
JP Z,gzsh_g9
LD A,(DE)
INC DE
LD L,A
LD A,(HL)
LD (3791),A
INC L
LD A,C
OR (HL)
LD C,A
INC L
LD A,(HL)
LD (3823),A
INC L
LD A,C
OR (HL)
LD C,A
gzsh_g9:
LD A,C
LD (gzsh_hi),A
OR A
CALL NZ,hzsh_h16
LD A,(hzsh_m)
OR A
CALL NZ,hzsh_z16
LD D,0
LD A,(0xE0)
BIT 6,A
JR Z,gzsh_dr
CALL LB6_97B8
JR NC,gzsh_pop
gzsh_dr:
XOR A
LD (0x1BBA),A
LD A,(gzsh_hi)
OR A
JR NZ,gzsh_d16
@C gzp_f8
JR gzsh_pop
gzsh_hi:
DB 0
hzsh_m:
DB 0
; an 8-bit face after a 16-bit one: its high bytes zeroed as the 6502's gather leaves them
hzsh_z16:
LD A,(gzsh_hi)
OR A
RET NZ
LD A,(0xDF)
LD B,A
LD HL,hzsh_m
CP (HL)
JR C,$+4
LD (HL),0
LD HL,0x0ED0
XOR A
hzsh_z1:
LD (HL),A
SET 5,L
LD (HL),A
RES 5,L
INC L
DJNZ hzsh_z1
RET
hzsh_h16:
LD A,(0xDF)
LD HL,hzsh_m
CP (HL)
JR C,$+3
LD (HL),A
POP BC
POP HL
PUSH HL
PUSH BC
INC HL
INC HL
INC HL
INC HL
EX DE,HL
LD A,(0xDF)
LD B,A
LD C,0xD0
hzsh_h1:
LD A,(DE)
INC DE
LD L,A
LD H,1
INC L
LD A,(HL)
EX AF,AF'
INC L
INC L
LD A,(HL)
LD H,0x0E
LD L,C
SET 5,L
LD (HL),A
RES 5,L
EX AF,AF'
LD (HL),A
INC C
DJNZ hzsh_h1
RET
gzsh_d16:
@C LA_81C8
gzsh_pop:
POP HL
POP DE
POP BC
JP gzsh_nx'''
_fzO('B6',0x9026,0x90AC,_FSH)

# ==== A: R_POLY's 8-bit phase A (A:8000-810E), r_e8 (A:823D-82E7), r_pcbd's left/right choice (A:810E-813B)
# and its clip, trim, dirty rows and K mode call (A:816B-81EF).  Phase B (20_raster) follows at A:81EF.
# Vertices R_PXL &EC0, R_PXH &ED0, R_PYL &EE0, R_PYH &EF0.  Edge tables r_ta = &1135 (chain A), r_tb = &0F00.
# r_ystart &FCB, r_ylast &FCC, r_yend &FCD, r_xclip &FCE, r_cr1 &FCF.  The 16-bit path (r7_pf16) is unchanged.
# hz: the chains walk with C = vertex (&E0+i), D = its y, H = &0E; each edge is inline (IXH = yend, IYL = ystart,
# IYH keeps C): rows min(y1, yend) - y0 from y0 (>= ystart; else r7_e8c's set-up), x0 + ceil(k dx / dy) by the
# 6502's DDA: steep edges (a = 0 / -1) with x in D, d in E, c in C, the error in A; the rest by gzp_sh / gzp_zl.
# The 6502's step count guard is dead (a forward or backward walk from the top meets ymax within n - 1 steps).
for _a in (0xAAC2,0x99C9,0x99CA,0x99CC): refs['B5'].add(_a)
refs['M'].add(0x2595); refs['M'].add(0x22CB)
_dv8='SLA D\nRLA\nCP C\nJR C,$+4\nSUB C\nINC D\n'*8
def _hzedge(k):
    # k = 'A' (forward, r_ta = &1135 + y) or 'B' (backward, r_tb = &0F00 + y).  A = dy > 0, D = y0, E = cur, C = next
    if k=='A': tab='EX AF,AF\'\nLD A,D\nADD A,0x35\nLD L,A\nLD H,0x11\nEX AF,AF\'\n'
    else: tab='LD L,D\nLD H,0x0F\n'
    ctab='ADD A,0x35\nLD L,A\nLD H,0x11\n' if k=='A' else 'LD L,A\nLD H,0x0F\n'
    nxt='gzp_ca' if k=='A' else 'gzp_cb'
    fin='hzp_cbs' if k=='A' else 'LA_8439'
    return f'''LD B,A
LD A,D
CP IYL
JP C,hzp_cl{k}
LD A,IXH
SUB D
JR Z,hzp_na{k}
JR C,hzp_na{k}
CP B
JR C,$+3
LD A,B
LD L,E
RES 5,L
LD E,(HL)
LD L,C
RES 5,L
LD L,(HL)
LD IYH,C
LD C,B
LD B,A
LD A,L
SUB E
{tab}JR C,hzp_ng{k}
CP C
JR NC,hzp_pd{k}
LD D,E
OR A
JR Z,hzp_v{k}
LD E,C
LD C,A
XOR A
hzp_l0{k}:
LD (HL),D
INC L
SUB C
JR NC,$+4
ADD A,E
INC D
DJNZ hzp_l0{k}
hzp_dn{k}:
LD C,IYH
LD H,0x0E
LD L,C
LD D,(HL)
LD A,D
hzp_ym{k}:
CP 0
JP NZ,{nxt}
JP {fin}
hzp_na{k}:
LD A,D
ADD A,B
LD D,A
JR hzp_ym{k}
hzp_v{k}:
LD (HL),D
INC L
DJNZ hzp_v{k}
JR hzp_dn{k}
hzp_ng{k}:
NEG
CP C
JR NC,hzp_nd{k}
LD D,E
LD E,C
SUB C
NEG
LD C,A
XOR A
hzp_lf{k}:
LD (HL),D
INC L
SUB C
JR NC,hzp_lg{k}
ADD A,E
DJNZ hzp_lf{k}
JR hzp_dn{k}
hzp_lg{k}:
DEC D
DJNZ hzp_lf{k}
JR hzp_dn{k}
hzp_pd{k}:
CALL gzp_div
OR A
JR Z,hzp_pz{k}
LD IXL,A
LD A,C
LD (gzp_d+1),A
LD A,D
LD (gzp_a+1),A
LD C,IXL
LD A,E
CALL gzp_sh
JR hzp_dn{k}
hzp_pz{k}:
LD C,D
LD A,E
CALL gzp_zl
JR hzp_dn{k}
hzp_nd{k}:
CALL gzp_div
OR A
JR NZ,hzp_nr{k}
SUB D
LD C,A
LD A,E
CALL gzp_zl
JR hzp_dn{k}
hzp_nr{k}:
NEG
ADD A,C
LD IXL,A
LD A,C
LD (gzp_d+1),A
LD A,D
CPL
LD (gzp_a+1),A
LD C,IXL
LD A,E
CALL gzp_sh
JR hzp_dn{k}
; the edge starts above the window (B = dy): r7_e8c's set-up from row ystart
hzp_cl{k}:
LD A,D
ADD A,B
CP IXH
JR C,$+4
LD A,IXH
CP IYL
JR Z,hzp_na{k}
JR C,hzp_na{k}
PUSH BC
PUSH IX
PUSH IY
LD B,A
LD A,IYL
LD (0x17),A
LD (0x23),A
LD D,A
LD A,B
LD (0x22),A
SUB D
PUSH AF
LD A,C
SUB 0xE0
LD (0x27),A
LD A,E
SUB 0xE0
LD E,A
LD B,0
LD D,B
CALL gzp_e8c
POP HL
LD B,H
POP IY
POP IX
LD D,A
LD A,IYL
{ctab}LD A,C
OR A
JR NZ,hzp_c1{k}
LD C,D
LD A,(0x20)
CALL gzp_zl
JR hzp_cx{k}
hzp_c1{k}:
LD A,D
LD (gzp_a+1),A
LD A,(0x21)
LD (gzp_d+1),A
LD A,(0x1A)
LD E,A
LD A,(0x20)
CALL gzp_sh1
hzp_cx{k}:
POP BC
LD IYH,C
JP hzp_dn{k}
'''
_PA=f'''XOR A
LD (0x1BBA),A
LD A,(0x0FC8)
OR A
RET Z
CP 17
JR C,$+4
LD A,16
LD (LB5_AAC2),A
LD B,A
LD C,A
LD HL,0x0ED0
XOR A
gzp_h1:
OR (HL)
INC L
DJNZ gzp_h1
LD L,0xF0
LD B,C
gzp_h2:
OR (HL)
INC L
DJNZ gzp_h2
OR A
JR Z,gzp_8
CALL LA_86B7
OR A
RET Z
JP LA_8439
gzp_f8:
LD A,(0x0FC8)
LD (LB5_AAC2),A
LD C,A
; the scan (C = n), unrolled (entered at vertex n - 1, downwards): D = ymin, E = ymax, C = top (the last of the
; minima), IXL = vertices outside CL..CR (B = CL, C = CR + 1 - CL or 0)
gzp_8:
LD A,C
ADD A,0xDF
LD IYL,A
LD L,A
LD H,0x0E
LD D,(HL)
LD E,D
LD A,C
ADD A,A
ADD A,LOW (hzsc_t-2)
LD L,A
ADC A,HIGH (hzsc_t-2)
SUB L
LD H,A
LD A,(HL)
INC HL
LD H,(HL)
LD L,A
LD A,(0x0A)
LD B,A
LD A,(0x0B)
INC A
SUB B
JR NC,$+3
XOR A
LD C,A
LD IXL,0
JP (HL)
hzsc_xo:
INC IXL
RET
hzsc_t:
; entries skip the y min/max test of the first vertex (14 bytes: LD A,(nn) CP D JR NC LD D,A LD IYL,n CP E JR C LD E,A):
; gzp_8 already set D = E = its y and IYL = its index, so that test changes nothing
DW hzsc_0+14
DW hzsc_1+14
DW hzsc_2+14
DW hzsc_3+14
DW hzsc_4+14
DW hzsc_5+14
DW hzsc_6+14
DW hzsc_7+14
DW hzsc_8+14
DW hzsc_9+14
DW hzsc_10+14
DW hzsc_11+14
DW hzsc_12+14
DW hzsc_13+14
DW hzsc_14+14
DW hzsc_15+14
hzsc_15:
LD A,(3823)
CP D
JR NC,$+6
LD D,A
LD IYL,239
CP E
JR C,$+3
LD E,A
LD A,(3791)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_14:
LD A,(3822)
CP D
JR NC,$+6
LD D,A
LD IYL,238
CP E
JR C,$+3
LD E,A
LD A,(3790)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_13:
LD A,(3821)
CP D
JR NC,$+6
LD D,A
LD IYL,237
CP E
JR C,$+3
LD E,A
LD A,(3789)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_12:
LD A,(3820)
CP D
JR NC,$+6
LD D,A
LD IYL,236
CP E
JR C,$+3
LD E,A
LD A,(3788)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_11:
LD A,(3819)
CP D
JR NC,$+6
LD D,A
LD IYL,235
CP E
JR C,$+3
LD E,A
LD A,(3787)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_10:
LD A,(3818)
CP D
JR NC,$+6
LD D,A
LD IYL,234
CP E
JR C,$+3
LD E,A
LD A,(3786)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_9:
LD A,(3817)
CP D
JR NC,$+6
LD D,A
LD IYL,233
CP E
JR C,$+3
LD E,A
LD A,(3785)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_8:
LD A,(3816)
CP D
JR NC,$+6
LD D,A
LD IYL,232
CP E
JR C,$+3
LD E,A
LD A,(3784)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_7:
LD A,(3815)
CP D
JR NC,$+6
LD D,A
LD IYL,231
CP E
JR C,$+3
LD E,A
LD A,(3783)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_6:
LD A,(3814)
CP D
JR NC,$+6
LD D,A
LD IYL,230
CP E
JR C,$+3
LD E,A
LD A,(3782)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_5:
LD A,(3813)
CP D
JR NC,$+6
LD D,A
LD IYL,229
CP E
JR C,$+3
LD E,A
LD A,(3781)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_4:
LD A,(3812)
CP D
JR NC,$+6
LD D,A
LD IYL,228
CP E
JR C,$+3
LD E,A
LD A,(3780)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_3:
LD A,(3811)
CP D
JR NC,$+6
LD D,A
LD IYL,227
CP E
JR C,$+3
LD E,A
LD A,(3779)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_2:
LD A,(3810)
CP D
JR NC,$+6
LD D,A
LD IYL,226
CP E
JR C,$+3
LD E,A
LD A,(3778)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_1:
LD A,(3809)
CP D
JR NC,$+6
LD D,A
LD IYL,225
CP E
JR C,$+3
LD E,A
LD A,(3777)
SUB B
CP C
CALL NC,hzsc_xo
hzsc_0:
LD A,(3808)
CP D
JR NC,$+6
LD D,A
LD IYL,224
CP E
JR C,$+3
LD E,A
LD A,(3776)
SUB B
CP C
CALL NC,hzsc_xo
LD C,IYL
LD A,(LB5_AAC2)
ADD A,0xE0
; entry from f_ship's face loop with the scan done there: D, E, C, IXL as above, A = &E0 + n
gzp_f9:
LD (gzp_w1+1),A
LD (gzp_w2+1),A
LD A,IXL
LD (0x0FCE),A
LD A,(0x0B)
INC A
LD (0x0FCF),A
LD A,E
LD (hzp_ymA+1),A
LD (hzp_ymB+1),A
LD A,D
LD HL,0x0C
CP (HL)
JR NC,$+3
LD A,(HL)
CP E
JR NC,hzp_r0
INC L
CP (HL)
JR Z,gzp_y2
JR C,gzp_y2
; no rows in the window: B = D = 0 on the way out (f_item's compiled fit8 adds DE as Y)
hzp_r0:
LD B,0
LD D,B
RET
gzp_y2:
LD (0x0FCB),A
LD IYL,A
LD A,E
DEC A
CP (HL)
JR C,$+3
LD A,(HL)
LD (0x0FCC),A
INC A
LD (0x0FCD),A
LD IXH,A
LD A,C
LD (gzp_top+1),A
LD H,0x0E
; ---- chain A: forward from the top vertex to the first at ymax into r_ta
gzp_ca:
LD A,C
INC A
gzp_w1:
CP 0
JR NZ,$+4
LD A,0xE0
LD E,C
LD C,A
LD L,A
LD A,(HL)
SUB D
JR Z,gzp_ca
JR NC,hzp_eA
ADD A,D
LD D,A
JR gzp_ca
hzp_eA:
{_hzedge('A')}; ---- chain B: backward from the top vertex into r_tb
hzp_cbs:
gzp_top:
LD C,0
LD L,C
LD D,(HL)
gzp_cb:
LD A,C
CP 0xE0
JR NZ,gzp_cb1
gzp_w2:
LD A,0
gzp_cb1:
DEC A
LD E,C
LD C,A
LD L,A
LD A,(HL)
SUB D
JR Z,gzp_cb
JR NC,hzp_eB
ADD A,D
LD D,A
JR gzp_cb
hzp_eB:
{_hzedge('B')}; A = x0, C = b, d and a patched, B = rows, HL = table + first row; err from 0
gzp_sh:
LD E,0
gzp_sh1:
LD (HL),A
INC L
LD D,A
LD A,E
SUB C
JR NC,gzp_sh2
gzp_d:
ADD A,0
gzp_sh2:
LD E,A
LD A,D
gzp_a:
ADC A,0
DJNZ gzp_sh1
RET
; A = x0, C = step
gzp_zl:
LD (HL),A
INC L
ADD A,C
DJNZ gzp_zl
RET
gzp_dq1:
ADD A,C
LD D,1
RET
gzp_dq2:
ADD A,C
LD D,2
RET
gzp_dq3:
ADD A,C
LD D,3
RET
gzp_dq4:
ADD A,C
LD D,4
RET
gzp_dq5:
ADD A,C
LD D,5
RET
gzp_dq6:
ADD A,C
LD D,6
RET
gzp_dq7:
ADD A,C
LD D,7
RET
; A / C -> D = quotient, A = remainder (A >= C > 0); keeps B, E, HL
; quotients 1..7 by unrolled subtraction, >= 8 (so C <= 31) by the restoring division at gzp_dv2
gzp_div:
LD D,A
SUB C
SUB C
JR C,gzp_dq1
SUB C
JR C,gzp_dq2
SUB C
JR C,gzp_dq3
SUB C
JR C,gzp_dq4
SUB C
JR C,gzp_dq5
SUB C
JR C,gzp_dq6
SUB C
JR C,gzp_dq7
gzp_dv2:
XOR A
{_dv8}RET
; the old r7_e8c (gone upstream: its code is r_e8's clipped path): an edge starting above the window,
; Y = i0, X = RZ_T7 (= i1): r7_esgen, then T0 = S, T1 = dy, A = ea, X = eb. (r7_esgen is 16-bit: it reads R_PXH and
; R_PYH, which the native vertex set-up of an 8-bit polygon leaves as they were. zesg (src/rt.asm) zeroes those of
; i0 and i1 first, as the BBC has them, and loads A as LD A,(0x27) did: session mn2, iter 2665, a vertex at y 0)
gzp_e8c:
CALL zesg
LD C,A
CALL LA_8843
LD A,(0x18)
LD (0x20),A
LD A,(LA_8568)
LD (0x21),A
LD A,(LA_8573)
LD C,A
LD A,(LA_8571)
RET'''
for _a in (0x8568,0x8571,0x8573): refs['A'].add(_a)
_fzO('A',0x81C8,0x82C5,_PA)
# r_ex/r_exj/r_exr: only the 16-bit path (compiled r7_*, through r7_go8 and the compiled r_lz/r_lsh) reaches them,
# with r_exj's target r_exr (RTS) always; the 8-bit path is native
O('A',0x82C5,0x82CC,'LA_82CB:\nRET\nOA_82C8:\nDB 0,0')
# e_ch, ca, r_e8, e_sel, the steep loops, r_prnz, clipped: the 8-bit path's (native above): dead
O('A',0x82CC,0x83CE,'JP zbadcall')
O('B5',0x9861,0x98AF,'JP zbadcall')     # r_pdiv: r_e8's only
def _tcmp(r):   # Z/C from r_ta[r] - r_tb[r], r in E
    return 'LD A,E\nADD A,0x35\nLD L,A\nLD H,0x11\nLD A,(HL)\nLD H,0x0F\nLD L,E\nCP (HL)\n'
_PCB=f'''LD A,(0x0FCB)
LD B,A
LD A,(0x0FCC)
ADD A,B
RRA
LD E,A
{_tcmp('E')}JR C,fzq_al
JR NZ,fzq_bl
LD A,(0x0FCD)
LD D,A
LD E,B
fzq_os:
{_tcmp('E')}JR C,fzq_al
JR NZ,fzq_bl
INC E
LD A,E
CP D
JR C,fzq_os
LD B,0
LD D,B
RET
fzq_al:
LD C,0
JR fzq_go
fzq_bl:
LD C,2
fzq_go:
LD B,0
LD D,B
JP LA_8466'''
_fzO('A',0x8439,0x8466,_PCB)
def _clamp(lab):
    return f'''{lab}:
LD A,(HL)
CP C
JR NC,$+3
LD A,C
CP D
JR C,$+3
LD A,D
LD (HL),A
INC L
DJNZ {lab}
'''
_PCL=f'''LD A,(0x0FCE)
OR A
JR Z,fzq_nocl
LD A,(0x0FCB)
LD E,A
LD A,(0x0FCD)
SUB E
LD B,A
PUSH BC
LD A,(0x0A)
LD C,A
LD A,(0x0FCF)
LD D,A
LD A,E
ADD A,0x35
LD L,A
LD H,0x11
{_clamp('fzq_c1')}POP BC
LD L,E
LD H,0x0F
{_clamp('fzq_c2')}fzq_nocl:
LD A,(0x0FCD)
LD B,A
LD A,(0x0FCB)
LD L,A
ADD A,0x35
LD E,A
LD H,0x0F
LD D,0x11
fzq_tt:
LD A,(DE)
CP (HL)
JR NZ,fzq_tt1
INC L
INC E
LD A,L
CP B
JR C,fzq_tt
LD E,L
DEC L
LD A,E
CP B
LD B,0
LD D,B
RET
fzq_tt1:
LD A,L
LD (0x0FCB),A
LD A,(0x0FCC)
LD L,A
ADD A,0x35
LD E,A
fzq_tb:
LD A,(DE)
CP (HL)
JR NZ,fzq_tb1
DEC L
DEC E
JR fzq_tb
fzq_tb1:
LD A,L
LD (0x0FCC),A
INC A
LD (0x0FCD),A
LD A,(LB5_99C9)
LD C,A
LD B,0
LD HL,LB5_99CA
ADD HL,BC
LD A,(0x0FCB)
CP (HL)
JR NC,$+3
LD (HL),A
LD HL,LB5_99CC
ADD HL,BC
LD A,(0x0FCC)
CP (HL)
JR C,$+3
LD (HL),A
LD D,0
LD A,(LM_22CB)
OR A
JP P,LA_851A
LD A,(OA_8122)
CALL @FLM_2595@
JP LA_851A'''
_fzO('A',0x8496,0x851A,_PCL)

# ---- f_proj's fpj0 (B6 &9651-&970A): the ship's record (F_RP, MAXSH = 12 apart) into INWK 0-8 and XX16,
# XX4, its levels into XX2, then LL42P through T_GAME
for _a in (0xB479,0x8056,0x8FC1,0x8FC2): refs['B6'].add(_a)
_FPJ='CALL LB6_995F\nLD A,(LB6_8FC1)\nLD C,A\nLD B,0\nLD HL,LB6_B479\nADD HL,BC\nLD DE,12\n'
_FPJ+=''.join(f'LD A,(HL)\nLD ({0x9C+k}),A\nADD HL,DE\n' for k in range(9))
_FPJ+=''.join(f'LD A,(HL)\nLD ({0x24+k}),A\n'+('ADD HL,DE\n' if k<19 else '') for k in range(20))
_FPJ+='''LD HL,LB6_8056
ADD HL,BC
LD A,(HL)
LD (0x8D),A
LD A,(LB6_8FC2)
OR A
JR Z,fzpj2
LD C,A
LD HL,(0xD6)
LD DE,0x14
LDIR
LD E,A
fzpj2:
LD A,255
LD (0x23),A
XOR A
LD (0xBB),A
LD A,LOW(@FLB4_AE96@)
LD C,HIGH(@FLB4_AE96@)
CALL @FLM_240C@
RET'''
_fzO('B6',0x9892,0x995E,_FPJ)

# ---- F_SHIP (B6 &82EE-&8406): record the ship: INWK 0-8, XX16/XX0 into F_RP (12 apart), the levels' list
# pointer F_DLP, type, face count, XX4, XX2 copied to the list, then L_REC and the next list pointer
for _a in (0x81CF,0x8019,0x8062,0x801A,0x8026,0x8032,0x803E,0x8056,0xB479): refs['B6'].add(_a)
refs['HZ'].add(0xD29D)
_FS='LD A,E\nLD (LB6_81CF),A\nLD A,(LB6_8019)\nCP 12\nJP NC,fzfs_9\nLD C,A\nLD B,0\nLD HL,LB6_B479\nADD HL,BC\nLD DE,12\n'
_FS+=''.join(f'LD A,({0x9C+k})\nLD (HL),A\nADD HL,DE\n' for k in range(9))
_FS+=''.join(f'LD A,({0x24+k})\nLD (HL),A\n'+('ADD HL,DE\n' if k<19 else '') for k in range(20))
_FS+=f'''LD DE,(LB6_8062)
LD HL,LB6_8032
ADD HL,BC
LD (HL),E
LD HL,LB6_803E
ADD HL,BC
LD (HL),D
LD A,(0x85)
CP 2
JR NZ,fzfs_0
; (38d6769) docking: the station recorded with no face visible (inside it) -> no stars this frame (ff_stars' count 0)
LD A,(LM_22C1)
LD IXL,A
LD HL,0x13
ADD A,L
LD L,A
fzfs_i1:
LD A,(HL)
OR A
JR NZ,fzfs_i8
DEC HL
DEC IXL
JR NZ,fzfs_i1
LD ({lab('B6',0x862E)}),A
fzfs_i8:
LD HL,(0x36)
LD A,L
CP LOW(LHZ_D29D)
LD A,2
JR NZ,fzfs_0
LD A,H
CP HIGH(LHZ_D29D)
LD A,2
JR NZ,fzfs_0
LD A,33
fzfs_0:
LD (LM_22C2),A
LD HL,LB6_801A
ADD HL,BC
LD (HL),A
LD A,(LM_22C1)
LD HL,LB6_8026
ADD HL,BC
LD (HL),A
LD A,(0x8D)
LD HL,LB6_8056
ADD HL,BC
LD (HL),A
LD A,(LM_22C1)
OR A
JR Z,fzfs_3
PUSH DE
LD C,A
LD HL,0x14
LDIR
POP DE
LD A,(LM_22C2)
CP 4
JR NZ,fzfs_3
LD A,1
LD (DE),A
fzfs_3:
PUSH DE
CALL LB6_AA8F
POP HL
LD A,(LM_22C1)
LD E,A
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
LD (LB6_8062),HL
LD HL,LB6_8019
INC (HL)
fzfs_9:
LD A,(LB6_81CF)
LD E,A
LD B,0
LD D,B
RET'''
_fzO('B6',0x8305,0x842D,_FS)

# ---- H_CIRC (M &27C7-&27FF), only called (near) from CIRCLE (B4 &9D1D), and CIRCLE only (near) from the
# B4 &9B82 override: both PLA:PLA drop a constant near return address (CIRCLE+3, then the return into the
# 9B82 code), never a far frame, so each is POP HL instead of CALL zdrop.  X = K, Y = CNT value, A = STP value.
# G_PLANET and G_PFHOOK in line (one far call each instead of two; gback's &F4 = 4 once, at the end).
O('M',0x27F3,0x282A,'''LD A,(129)
LD HL,LM_22BE
OR (HL)
RET NZ
POP HL
@C LB4_9DB3
RET C
; Grind4: gA and the intermediate &F4 values are dead (gA is written before it is read; &F4 is read only by
; G_CHAR/G_DELCHAR/G_CLRTEXT/TTX66M, never inside F_PLANET or PF_HOOK); PF_HOOK keeps A and F itself
; Grind6 rows: F_PLANET's planet case in line (no far call): its stores are all fixed RAM (F_PLZH/L moved to
; &18FD/&18FE, 61_frame2.py); the sun's case still calls B6's LB6_84A4
LD A,(0x85)
RRA
JR C,hcpl_s
LD HL,(0x14)
LD (LB6_80BB),HL
LD HL,(0x22)
LD (LB6_80BD),HL
LD A,(0x56)
LD (LB6_80BF),A
LD A,(0x85)
LD (LB6_80C0),A
LD HL,(0xA3)
LD A,H
OR A
JR Z,$+4
LD A,0xFF
OR L
LD (0x18FD),A
LD A,(0xA2)
LD (0x18FE),A
LD A,0xFF
LD (LB6_80BA),A
OR A
JR hcpl_9
hcpl_s:
@C LB6_84A4
hcpl_9:
@C LB7_B806
LD A,4
LD (0xF4),A
XOR A
LD (2174),A
LD A,(86)
LD C,A
CP 8
LD A,8
LD E,72
JR C,hcz_1
LD A,C
CP 60
LD A,4
LD E,68
JR C,hcz_1
LD A,2
LD E,66
hcz_1:
LD (140),A
LD HL,138
LD (HL),E
POP HL''')
