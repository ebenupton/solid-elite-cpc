# Frame layer (B6) and polygon window (A) native rewrites.  Label prefix fz.
# B6 lives in one segment: plain JP/CALL inside B6 only.
#
# The frame layer's FZ (the BBC's &D2..&E1) is at &EF..&FC here (frameZP: BBC address + &1B, out of the game's zero
# page; see _hzw below): fz_q &EF, fz_dl &F1, fz_ft &F5, fz_dt &F7, fz_i &F9, fz_n &FA, fz_t &FB, fz_u &FC; f_dots' fz_p &F3.
# R_XL/R_XR (&08/&09) are &E6/&E7.
# Clip window: R_CL &0A, R_CR &0B, R_CT &0C, R_CB &0D.  R_NDISCL &0F00 (page), R_NDISCR _NDR (page, 20_raster.py; the BBC's &1135 is R_PTA only), R_NDT &1133, R_NDB &1134.

_fz_items={(i.map,i.addr) for i in items}
refs['M'].add(0x22D3)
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
# (Grind6 rows) fzfast / fzslow published RWS_FAST (&18FF) for the raster's clip tests; (raster R4) gone with them
# (raster R5) the window is a constant here: f_discspans and its loops run only in f_discs / f_disc2, inside
# F_FRAME after it sets R_CL, R_CR, R_CT, R_CB = 2, 253, 1, 191 (and nothing writes them before f_dots: see fdk_chk),
# so the loops' CL / CR slots hold 2 / 253 from the start (gz_crcl, which patched them when the window changed, gone)
# and the clip tests read immediates
_fzcl='LD A,H\nOR A\nLD A,L\nCALL NZ,fzcl1\n'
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
LD (LB6_8D6A),A
LD DE,LB6_B604
CALL LB6_8D6C
LD HL,(fzv_cy)
LD A,(LB6_80BF)
JR fzds_1b
; (frame P2) the planet's way in: fzv_r not stored (only fz38_c read it back here: it reads F_PLR again), cy in HL
; throughout (was DE, then copied), the table's key compared from a register (fz38_c stores it itself)
LB6_895B:
LD HL,(LB6_80BB)
LD (fzv_cx),HL
LD HL,LB6_B604
LD (fzv_tab),HL
LD HL,(LB6_80BD)
LD (fzv_cy),HL
LD A,(LB6_8D6A)
LD B,A
LD A,(LB6_80BF)
CP B
JR NZ,fz38_c
fzds_1b:
; f_discspans' choice (the BBC's fdk_*: F_DROK &1BBA; the key's note is below): the rows kept, as they are now ->
; return.  (parity) fdk_chk and fdk_mv in line, on registers (HL = cy, C = r; was a CALL around two PUSHes, the key
; read back from fzv_*): Z80 flags and A on return are not the callers' (f_discs and f_disc2 load A next).
LD C,A
LD A,(fdk_y)
CP L
JR NZ,fdk_mv
LD A,(fzv_cx)
LD B,A
LD A,(fdk_x)
CP B
JR NZ,fdk_mv
LD A,(fdk_r)
CP C
JR NZ,fdk_mv
LD A,(0x1BBA)
OR A
JP P,fdk_new
LD A,(fdk_k)
CP H
JR NZ,fdk_new
LD A,(fdk_k+1)
LD B,A
LD A,(fzv_cx+1)
CP B
JR NZ,fdk_new
LD A,(fdk_k+2)
LD B,A
LD A,(fzv_tab+1)
CP B
JR NZ,fdk_new
LD HL,(fdk_t)
LD (0x1133),HL
LD B,0
LD D,B
RET
fdk_new:
LD A,1
LD (fdk_nt),A
JR fzds_bd
fdk_mv:
LD A,L
LD (fdk_y),A
LD A,(fzv_cx)
LD (fdk_x),A
LD A,C
LD (fdk_r),A
XOR A
LD (0x1BBA),A
LD (fdk_nt),A
fzds_bd:
; Grind5: the 6502's leftovers in fz_p/fz_q/fz_t/fz_n (&D2-&E1) are not stored: F_FRAME restores that zero
; page and nothing reads them before (the kept-rows path leaves them unwritten too)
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
LD A,191
JR NZ,fzdx1
CP L
JR NC,fzdx2
fzdx1:
LD L,A
fzdx2:
LD A,D
OR A
LD A,1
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
; (parity) R_NDT / R_NDB as one word; the fast test on registers (C = r still, HL = cx); the fast loops' cx and
; 2cx + 1 in IXL / IXH (were six patched immediates a build; IX is free here: the clipped tail counts in IXL)
LD H,A
LD L,E
LD (0x1133),HL
LD HL,(fzv_cx)
LD A,H
OR A
JR NZ,fzslow
LD A,L
SUB C
JR C,fzslow
CP 2
JR C,fzslow
LD A,L
ADD A,C
JR C,fzslow
CP 253
JR Z,fzfast
JR NC,fzslow
fzfast:
LD A,L
LD IXL,A
SCF
RLA
LD IXH,A
; (parity) the row driver's two loop entries (fzk_sym, fzk_tail) are patched only when the last build was of the
; other kind (fzk_md: 1 fast, 2 clipped; was four stores a build)
LD A,(fzk_md)
DEC A
CALL NZ,fzk_f
CALL fzrun
JP gzdc_end
fzk_f:
LD HL,fzfs
LD (fzk_sym+1),HL
LD HL,fzft
LD (fzk_tail+1),HL
LD A,1
LD (fzk_md),A
RET
fzk_s:
LD HL,gzs_go
LD (fzk_sym+1),HL
LD HL,gzt_go
LD (fzk_tail+1),HL
LD A,2
LD (fzk_md),A
RET
fzk_md:
DB 0
fzds_none:
LD A,1
LD (0x1133),A
XOR A
LD (0x1134),A
JP gzdc_end
fzslow:
fzsl1:
; (parity) HL = cx here (every way in comes from the fast test); the clipped loops' cx in IXH and 2cx + 1 in IXL
; (were eight patched immediates a build; the tail's 2cx + 1, gzt_c2a, stays patched: it counts its rows in IXL);
; fzclamp's usual case (0 <= HL < 256: A = L, carry clear) in line (_fzcl)
LD A,H
INC A
CP 3
JP NC,fzsl_all
LD A,L
LD IXH,A
RLA
LD IXL,A
LD (gzt_c2a+1),A
EX DE,HL
LD HL,2
OR A
SBC HL,DE
{_fzcl}JP C,fzsl_all
LD (gzv_et),A
LD C,253
EX DE,HL
PUSH HL
SBC HL,BC
POP DE
{_fzcl}JP C,fzsl_all
LD HL,gzv_et
CP (HL)
JR C,fzsl2
LD (HL),A
fzsl2:
LD HL,253
OR A
SBC HL,DE
{_fzcl}LD (gzv_bt),A
SBC A,A
LD (gzv_bn),A
LD C,2
LD H,D
LD L,E
OR A
SBC HL,BC
{_fzcl}LD (gzv_lt),A
SBC A,A
LD (gzv_ln),A
LD A,(fzk_md)
CP 2
CALL NZ,fzk_s
CALL fzrun
JP gzdc_end
; ---- f_discspans' key, exactly as the BBC's (gfx-frame.asm): cy, cx (low bytes) and r as at the last build,
; else noted (no rows kept: F_DROK clear); then, with F_DROK bit 7 set, cy and cx high, the half-width table and
; the window as noted -> the rows are kept as R_NDISCL/R hold them NOW (R_DISCROWS' and f_disc2's empty-row fills
; may have overwritten them since: the BBC reuses them all the same, and so must we), R_NDT/R_NDB put back; else
; built and, when not moved, noted (fdk_nt) by gzdc_end with F_DROK = &80.  R_POLY clears F_DROK (_PA, gzsh_dr).
; Z: kept.  NZ: build.
; (raster R5) the window is not in the key: f_discspans runs only in f_discs / f_disc2, inside F_FRAME after it sets
; R_CL..R_CB = 2, 253, 1, 191 and before f_dots, and nothing between writes them (their only writers are F_FRAME,
; R_INIT and F_PDOT, which f_dots calls later; T_GAME puts R_CT, FMLTU's P, back; LL42P leaves &06-&0F alone):
; the key's window always equals the window, so those four compares never failed
; (parity: the check itself is in line at fzds_1b)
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
DS 3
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
; HL signed -> A = max(HL,0) if HL < 256, carry clear; HL >= 256: carry set, A = 0 (_fzcl: H = 0 in line)
fzcl1:
LD A,H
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
JR fzr_b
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
; (raster) the tails shared with fzr_a / fzr_b (JR to them)
EXX
LD A,E
EXX
LD C,A
JR fzr_at
fzr3:
EXX
LD A,D
EXX
LD C,A
JR fzr_bt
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
fzr_at:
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
fzr_bt:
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
ADD A,IXL
LD (HL),A
LD (BC),A
CPL
fzfs_c2:
ADD A,IXH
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
ADD A,IXL
LD (HL),A
LD (BC),A
CPL
fzfs_c4:
ADD A,IXH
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
ADD A,IXL
LD (HL),A
CPL
fzft_c2:
ADD A,IXH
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
JP gzs_dx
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
ADD A,IXH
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
ADD A,IXH
EXX
LD (HL),A
LD (DE),A
DEC L
INC E
EXX
gzs_cr1:
LD A,253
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
ADD A,IXH
LD (HL),A
LD (BC),A
CPL
gzs_c2a:
ADD A,IXL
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
LD (HL),253
gzs_cr4:
LD A,253
LD (BC),A
gzs_cl3:
LD A,2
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
gzs_dx:
; (frame P2) (after the loops: their JR C,gzs_disp reach a JP here) gzd_calc in line, by branches: the state picks its loop directly (no state number decoded after a
; CALL), the exit threshold t in IYL (gzd_calc's gzv_t and IYL state stay the tail's, gzt_disp)
PUSH HL
LD HL,gzv_et
CP (HL)
JR C,gzs_pex
LD IYH,A
LD A,(HL)
LD IYL,A
LD A,(gzv_bn)
OR A
JR NZ,gzs_q0
LD L,LOW(gzv_bt)
LD A,IYH
CP (HL)
JR C,gzs_q0
LD A,(HL)
CP IYL
JR C,$+4
LD IYL,A
LD A,(gzv_ln)
OR A
JR NZ,gzs_r1
LD L,LOW(gzv_lt)
LD A,IYH
CP (HL)
JR C,gzs_r1
LD A,(HL)
CP IYL
JR C,$+4
LD IYL,A
LD A,IYL
LD (gzs_t3+1),A
POP HL
JP gzs_p3
gzs_r1:
LD A,IYL
LD (gzs_t1+1),A
POP HL
LD A,IYH
JP gzs_p1
gzs_q0:
LD A,(gzv_ln)
OR A
JR NZ,gzs_r0
LD L,LOW(gzv_lt)
LD A,IYH
CP (HL)
JR C,gzs_r0
LD A,(HL)
CP IYL
JR C,$+4
LD IYL,A
LD A,IYL
LD (gzs_t2+1),A
POP HL
LD A,2
EXX
LD C,A
EXX
LD A,IYH
JP gzs_p2
gzs_r0:
LD A,IYL
LD (gzs_t0+1),A
POP HL
LD A,IYH
JP gzs_p0
gzs_pex:
POP HL
JP gzs_pe
ASSERT HIGH(gzv_et)==HIGH(gzv_bt) && HIGH(gzv_et)==HIGH(gzv_lt)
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
LD (gzt_d14),A
SUB 0x20
LD (gzt_d20),A
LD (gzt_d24),A
gzt_g3:
POP HL
LD A,(DE)
; (raster) one loop for the four classes: the class body by gzt_j's patched JR (9 bytes a body: 9 * class), the
; class's threshold in gzt_t (was four copies of the loop: ~60 bytes for ~2 NOPs/iter, 0.3 tail rows/iter)
gzt_disp:
PUSH HL
CALL gzd_calc
POP HL
JR C,gzt_pe
LD A,(gzv_t)
LD (gzt_t+1),A
LD A,IYL
ADD A,A
ADD A,A
ADD A,A
ADD A,IYL
LD (gzt_j+1),A
LD A,IYH
JR gzt_j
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
gzt_b:
LD A,(DE)
gzt_t:
CP 0
JR C,gzt_disp
gzt_j:
JR gzt_p0
gzt_p0:
gzt_c1a:
ADD A,IXH
LD (HL),A
CPL
gzt_c2a:
ADD A,0
LD (BC),A
JR gzt_n
gzt_p1:
NEG
gzt_c1b:
ADD A,IXH
LD (BC),A
gzt_cr1:
LD (HL),253
JR gzt_n
gzt_p2:
gzt_c1c:
ADD A,IXH
LD (HL),A
gzt_cl2:
LD A,2
LD (BC),A
NOP
JR gzt_n
gzt_p3:
gzt_cr3:
LD (HL),253
gzt_cl3:
LD A,2
LD (BC),A
gzt_n:
INC DE
gzt_d10:
INC L
gzt_d20:
INC C
DEC IXL
JR NZ,gzt_b
RET
 ASSERT gzt_p1-gzt_p0==9 && gzt_p2-gzt_p1==9 && gzt_p3-gzt_p2==9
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
; the disc's centre, radius and half-width table (f_cx/f_cxh, f_cy, f_r, fpr_ld2+2: fdk_chk's key)
fzv_cx:
DW 0
fzv_cy:
DW 0
fzv_r:
DB 0
fzv_tab:
DW 0
'''
_fzO('B6',0x8915,0x8D64,_DS)

# f_hwbuild: A = r, DE = table: table[d] = x for d = 0..r (x walked down from r while x*x + d*d > r*r).
# e (16-bit) in HL, 2d+1 in DE, 2x-1 in BC; shadow HL' = table pointer, B' = r - d.
# (raster R4) the 6502's leftovers (fz_p &D2, fz_t &E0, Y, A) are not made: its only callers (f_discspans' fzds_go
# and fz38_c) reload A and go on to build the rows (a rebuilt table changes the key: fdk_chk never keeps rows after
# it), and nothing reads &D2-&E1 before F_FRAME restores them (as for the rows' own leftovers, Grind5)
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
LD B,A
LD (HL),A
INC HL
OR A
JR Z,fzhwt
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
EXX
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
; (parity) f_bufpatch here, before gz_mdy (F_FRAME no longer calls it; A C D HL only)
@C LB6_8837
LD A,255
LD (0xE6),A
XOR A
LD (0xE7),A
@C gz_mdy
LD A,(LB6_8000)
LD C,A
LD HL,LB6_825D
ADD HL,BC
LD E,(HL)
@C gz_mdy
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
; (parity) f_bufpatch here too: fzt_row1 marks through gz_mdy
@C LB6_8837
LD A,(LB6_80F5)
LD C,A
fzt11:
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F1)
AND (HL)
JR Z,fzt11n
@C fzt_row1
fzt11n:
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
LD (0xF9),A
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
LD (0xFC),A
ADD A,A
ADD A,A
ADD A,A
LD (0xE6),A
OR 7
LD (0xE7),A
CALL fzt_clipx
JR NC,fzt16
LD A,(0xF9)
ADD A,A
ADD A,A
ADD A,A
LD E,A
fzt13:
; (raster R5) CT = 1, CB = 191: F_FRAME's window (f_text1 runs before f_discs: see fdk_chk)
LD A,E
CP 1
JR C,fzt14
LD A,191
CP E
JR C,fzt16
PUSH DE
LD B,0
CALL gz_mdy
POP DE
fzt14:
INC E
LD A,E
AND 7
JR NZ,fzt13
fzt16:
LD A,(0xFC)
LD E,A
LD A,(0xF9)
LD C,A
LD B,0
LD HL,LB6_8001
ADD HL,BC
LD A,(LB6_80F2)
AND (HL)
JR NZ,fzt17
LD HL,(fzv_rp)
ADD HL,DE
LD (HL),A
fzt17:
DEC E
JP P,fzt12
LD A,(0xF9)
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
LD A,(0xF9)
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
; (raster R6) the clip window is F_FRAME's constant (f_text1 runs only inside F_FRAME, after its window set):
; CL = 2, CR = 253 as immediates (raster R5's (W))
fzt_clipx:
LD HL,0xE6
LD A,(HL)
CP 2
JR NC,fztc1
LD (HL),2
fztc1:
INC L
LD A,(HL)
CP 253
JR C,fztc2
LD A,253
LD (HL),A
fztc2:
DEC L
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
; (parity) R_WR is 0 outside the blocks (R_PRWT AND &F8) .. (R_PRWB OR 7) (r_wclear's invariant, as f_sight2 uses
; it): R_PRWT >= 8r + 8 -> the row's eight R_WR are 0, not read (86% of the gate's frames: the text is row 1)
LD A,(LB5_99D6)
SUB E
JR C,fzt2_wr
CP 8
LD A,0
JR NC,fzt2_w0
fzt2_wr:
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
fzt2_w0:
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
LD A,(LB6_80F2)
LD HL,LB6_80F3
AND (HL)
LD (HL),A
RET
fzt2_w:
LD A,C
LD (0xF9),A
LD (LB6_80F6),A
LD A,E
CALL fzt2d8
JR fzt2e
fzt2_none:
LD A,0xFF
RET
fzt2_gen:
LD A,0xFF
LD (0xF9),A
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
LD A,(0xF9)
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
LD A,(0xF9)
OR A
JP P,fzt2r1
LD A,C
LD (LB6_80F6),A
fzt2r1:
LD A,C
LD (0xF9),A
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
; (raster) the 8 lines ORed by fzt_or8 (0.014 rows/iter: was three unrolled copies, one for row 9 crossing a page)
LD H,0x1D
CALL fzt_or8
LD IXH,A
EX DE,HL
CALL fzt_or8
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
JR Z,$+4
LD H,0x15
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
LD A,(0xF9)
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
fzt_or8:
XOR A
LD B,8
fzt_o8l:
OR (HL)
INC HL
DJNZ fzt_o8l
RET
fzt2x:
LD A,(0xF9)
LD C,A
LD B,0
RET
; (raster R4) an edge column (E = 0 or 31) through gzgu's loop with its font-byte mask fzgm_m patched: the left
; screen byte is the font byte's high nibble doubled, so its AND &33 (column 0) is the font byte AND &3F; the right
; byte's AND &CC (column 31) is the font byte AND &FC (was its own masked copy of the loop, fzgl)
fzgk_x:
LD A,E
OR A
LD A,0x3F
JR Z,$+4
LD A,0xFC
LD (fzv_gm),A
CALL fzgk_y
LD A,0xFF
LD (fzv_gm),A
RET
; f_glyph: A = character, E = column, (fz_i) = text row
fzt_glyph:
LD C,A
LD A,(LM_22CB)
OR A
JP M,fzgk_km
; fast path: not an edge column, all 8 lines inside R_CT..R_CB
; (raster R5) the window is F_FRAME's (CT = 1, CB = 191: f_text2 runs in the frame; see 21_raster2's stars), so a
; text row r (0..23: lines 8r..8r+7) is inside unless r = 0 (line 0 is above CT)
LD A,E
DEC A
CP 30
JR NC,fzgk
LD A,(0xF9)
LD D,A
OR A
JR Z,fzgk_y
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
LD IX,0xFF08
LD B,H
LD C,L
@J  gzgw
fzgk_km:
PUSH BC
PUSH DE
LD A,(0xF9)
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
; (raster R8) the clip with the window's CT = 1, CB = 191 (as the fast path above: f_text2 runs in the frame): rows
; r 1..23 whole (IXH = 0, IXL = 8), row 0 from line 1 (IXH = 1, IXL = 7)
fzgk_y:
LD A,(0xF9)
LD D,A
CP 1
SBC A,A
AND 1
LD IXH,A
LD A,8
SUB IXH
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
LD B,A
LD C,L
LD A,(fzv_gm)
LD IXH,A
; (wr9) the glyph's back-buffer writer, a piece of its own reached by @J (the text map's logic need not sit beside
; the screen, bank 7). BC = the screen byte, DE = the font's line, IXL = lines, IXH = the font-byte mask (fzv_gm,
; &FF, or fzgk_x's edge mask; was the patched AND operand at fzgm_m)
@J  gzgw
gzgw:
LD H,B
LD L,C
fzgm:
gzgu:
LD A,(DE)
INC E
fzgm_m:
AND IXH
JR Z,fzgm3
LD C,A
RRCA
RRCA
RRCA
RRCA
LD B,A
XOR C
AND 0x0F
XOR C
OR (HL)
LD (HL),A
INC L
LD A,B
XOR C
AND 0xF0
XOR C
OR (HL)
LD (HL),A
DEC L
fzgm3:
LD A,H
ADD A,8
LD H,A
DEC IXL
JR NZ,fzgm
RET
; (raster) the usual 8 lines by gzgu's loop too (IXL = 8): was unrolled, ~210 bytes for ~20 NOPs/iter
fzv_gm:
DB 0xFF
fzv_rp:
DW 0
fzv_wl:
DB 0
; (two spare bytes: without them this build's segment partition fails NO ROOM)
fzv_pad:
DS 2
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
# (raster R6) &0E, &11 (COL), &22 and &23 need no keep: a census of the restore (scratch cpce ZPR: per byte, the
# restores that changed the value, then whether anything but the next keep read it, or the live mask kept it, before
# the next write) found none read or live in the gate or any of the 36 cov sessions (the frame's own leftovers there
# -- f_sdot's division, hzp_clc's, the colours -- go unread).  &0F and &10 are: one word at &0F in place of &0E and &10.
_hzw=[0x0F if a==0x0E else a for a in _hzw if a not in (0x10,0x22)]
assert len(_hzw)==15
# (frameZP) The frame's own scratch is out of the game's zero page, in the page-0 tail &E4-&FC that no game code
# reads or writes on the CPC (the BBC's compared zero page ends at &E3; &FD/&FE are the disc code's): R_XL/R_XR
# &08/&09 -> &E6/&E7 (20_raster, 60-61_frame, 65_gB6B5, 66_gB6S), FZ &D4-&E1 -> &EF-&FC (+&1B: fz_q &D4, fz_dl &D6,
# fz_ft &DA, fz_dt &DC, fz_i &DE, fz_n &DF, fz_t &E0, fz_u &E1; 60-61_frame, 66_gB6S, 67_gB6F) and f_dots' &D2 ->
# &F3.  Still page 0, so the H = 0 / L-relative accesses keep working.  The words whose every in-window access was
# the frame's (a cpce census of every zero-page access by PC, in and out of the window, over the gate and all cov
# sessions: no site runs both in and out of it, no read before the frame's first write in a window, no game code
# called from the frame -- LL42P, PTCLS through T_GAME -- touches them) need no keep now.  Not R_COLE/R_COLO &06/&07
# (&E4/&E5 are kept for them): 57_gB4c's k_pre (gk_t1, in the window) reads them too.
_hzw=[a for a in _hzw if a not in (0x08,0xD2,0xD4,0xD6,0xDA,0xDC,0xDE,0xE0)]
assert len(_hzw)==7
# (dropaud) K3 (&14/&15) and K4 (&22/&23) kept again: SHPPT (57_gB4c LB4_A7BF) reads K3+1 and K4 after PROJ even on
# PROJ's overflow exit (czCPS4: A = 0, carry set, K3 or K4 not written), as the 6502 does (PLS6's BCS, ORA K3+1 /
# LDA K4), so a far ship off screen sideways (|x| >= 4z) or vertically (|y| >= 4z) with no game PROJ since the last
# frame (e.g. witchspace: no planet in slot 0) reads the K3/K4 left from before.  The BBC's F_FRAME keeps &06-&27, so
# that is the game's last projection; without the keep the CPC read the frame's leftovers (the flare's &14-&1F,
# gba_eg's &22) and could record a dot / set INWK+31 bit 3 where the BBC does not, or the reverse.  The census that
# dropped them (no read or live byte in the gate or the cov sessions) never took that path.
_hzw=_hzw+[0x14,0x22]
assert len(_hzw)==9
_fzO('B6',0x84D1,0x85C6,''.join(f'LD HL,({a})\nPUSH HL\n' for a in _hzw))
_fzO('B6',0x8649,0x873E,''.join(f'POP HL\nLD ({a}),HL\n' for a in reversed(_hzw)))

# ---- L_REC: face levels for the ship being recorded (B6 &A8AE-&AA00, with l_dot and l_r32)
# Ls[axis] = r32(h(axis) . LLT), h = INWK high bytes / 2 (signed); each visible face: level from n . Ls.
# Dot products by quarter squares (QSL/QSH at LM_7000/LM_7200): fzl_dot sums over (IX+1..3) against the
# patched b, into DE.
for _a in (0x8019,0x8032,0x803E,0x9AE8): refs['B6'].add(_a)
for _a in (0x22C1,0x22C2,0x22C5,0x7000): refs['M'].add(_a)
def _term(k):
    # QSL/QSH (fixed, page aligned, 512 entries each, QSH two pages above QSL) at |a+b| and |a-b| (8-bit, JP P / NEG:
    # &80 -> 128, QS(128) is in the table). (Grind6 had a signed copy, fzl_sql/fzl_sqh: 512 bytes and a page pad
    # for ~30 NOPs/it, dropped for space.) p-lookups lo page then hi page (H ends HIGH+2); m-lookups hi page first
    # (parked in C, the a copy being dead), then lo with the borrow (SBC A,C); H ends HIGH for every k.  p0 has DE =
    # its own lookup.
    hp='LD H,HIGH(LM_7000)\n' if k==0 else ''
    if k==0:
        pa='LD E,(HL)\nINC H\nINC H\nLD D,(HL)\n'
    else:
        pa='LD A,E\nADD A,(HL)\nLD E,A\nINC H\nINC H\nLD A,D\nADC A,(HL)\nLD D,A\n'
    ma='LD C,(HL)\nDEC H\nDEC H\nLD A,E\nSUB (HL)\nLD E,A\nLD A,D\nSBC A,C\nLD D,A\n'
    return f'''LD A,(IX+{k+1})
LD C,A
fzl_p{k}:
ADD A,0
JP P,$+5
NEG
LD L,A
{hp}{pa}LD A,C
fzl_m{k}:
SUB 0
JP P,$+5
NEG
LD L,A
{ma}'''
_qs=[snapbyte('M',0x7000+n)+256*snapbyte('M',0x7200+n) for n in range(129)]
assert all(_qs[n]==n*n//4 for n in range(129)), 'QSL/QSH'
def _setb(src):
    # (raster) the b patches by fzl_sb (HL = the three bytes): 18 bytes less for ~3 NOPs/iter (0.12 L_REC/iter)
    return f'LD HL,{src}\nCALL fzl_sb\n'
_fzlsb='fzl_sb:\n'+'INC HL\n'.join(f'LD A,(HL)\nLD (fzl_p{k}+1),A\nLD (fzl_m{k}+1),A\n' for k in range(3))+'RET\n'
def _axis(ax,off):
    # (size) fzl_ax: the three halved INWK high bytes from HL (stride 2) into fzl_h+1..3, then the dot and r32
    return f'LD HL,{0x9C+off}\nCALL fzl_ax\nLD (fzl_ls+{ax}),A\n'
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
{_fzlsb}fzl_r32:
LD HL,16
ADD HL,DE
ADD HL,HL
ADD HL,HL
ADD HL,HL
LD A,H
RET
fzl_ax:
LD DE,fzl_h+1
LD B,3
fzl_axl:
LD A,(HL)
LD C,A
AND 0x7F
SRL A
BIT 7,C
JR Z,$+4
NEG
LD (DE),A
INC DE
INC HL
INC HL
DJNZ fzl_axl
CALL fzl_dot
JR fzl_r32
fzl_h:
DB 0,0,0,0
fzl_ls:
DB 0,0,0
'''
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
    # (size) rows 76-85 and 107-116 at x byte 32 as four runs down a character row (H += 8 a line, DJNZ; B = 0 after):
    # +5 NOPs a row (2.3 rows/iter), 116 bytes less than 20 straight copies
    t=''
    for n,(y,k) in enumerate(((76,4),(80,6),(107,5),(112,5))):
        assert (y>>3)==((y+k-1)>>3)
        a=0x4000+(y&7)*0x800+(y>>3)*64+32
        t+=f'LD HL,{a}\nLD B,{k}\nhzvarm{n}:\nLD A,(HL)\nAND 0x77\nOR C\nLD (HL),A\nLD A,H\nADD A,8\nLD H,A\nDJNZ hzvarm{n}\n'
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
JR C,fzsg_r1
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
; at row by row (fzsg_wh, back to fzswr; the dirty extents: fzsx_c).  (raster R8) the five groups as one DJNZ loop (B = 5;
; +4 NOPs a group, ~96 bytes less).  R_DIRTYL = R_DIRTYR - &C0 (rows 76..116 of R_DIRTYR: L < &40).
ASSERT LOW(0x12B5+116)<0x40 && HIGH(0x12B5+76)==HIGH(0x12B5+116) && HIGH(0x15B5+76)==HIGH(0x15B5+116)
LD B,5
fzsg_gl:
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
JP M,fzsg_w8
fzswr:
DJNZ fzsg_gl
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
; (parity) BC = F_BACK still (the R_WR scan's DJNZ leaves B = 0 and nothing there writes C)
LD HL,fzsg_dc
ADD HL,BC
LD A,(HL)
INC A
JR Z,fzsg_ds
LD HL,LB5_99CC
ADD HL,BC
LD A,(HL)
CP 76
JR C,fzsg_end
DEC HL
DEC HL
CP (HL)
JR C,fzsg_end
LD A,(HL)
CP 117
JR NC,fzsg_end
fzsg_ds:
LD A,C
OR A
JR NZ,fzsg_b1
LD A,(4885)
CP 108
JR C,fzsx_h0
LD A,(4693)
CP 149
JP C,LB6_9652
fzsx_h0:
LD HL,4865
JR fzsx_c
fzsg_b1:
LD A,(5653)
CP 108
JR C,fzsy_h0
LD A,(5461)
CP 149
JP C,LB6_9652
fzsy_h0:
LD HL,5633
; R_DIRTYR rows 76..116 of the buffer (HL), row by row (a bit 7: R_DIRTYL = R_DIRTYR - &C0 below &81 -> LB6_9652).
; Run less than 0.01 times an iteration: one loop for both buffers, no per-group OR pass (Grind6's form), for size.
fzsx_c:
LD C,41
fzsx_l:
LD A,(HL)
ADD A,A
JR NC,fzsx_n
DEC H
SET 6,L
LD A,(HL)
RES 6,L
INC H
CP 0x81
JP C,LB6_9652
fzsx_n:
INC L
DEC C
JR NZ,fzsx_l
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
LD B,0
JP LB6_9652
; (raster R4) the sight's two spans (row 96, x 108..117 and 139..148) through one copy of the T_SPAN call (A = the
; span's right end, as before)
; (raster R6) &F4 is dead on the CPC (cold R5) and tA (LM_22D3) is written before every read: the non-K path is a
; tail jump to R_SPAN (A, E kept; A and the flags are dead after both calls)
fzsg_spn:
LD E,96
LD HL,LM_22CB
BIT 7,(HL)
JR NZ,fzsg_k
@J  LB5_B0C0
fzsg_k:
@C LM_2331
RET
; (raster R8) the group's first row: SP - 8 (L only matters: fzsg_wh sets H)
fzsg_w8:
LD HL,-8
ADD HL,SP
; R_WL first (a group with a bit 7 is mostly rows right of the sight: R_WL > &80), then R_WR
fzsg_wh:
LD H,0x10
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb0:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb1:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb2:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb3:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb4:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb5:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb6:
INC L
LD A,(HL)
CP 0x81
JR C,fzsg_wc
fzsg_wb7:
JP fzswr
; (size) one R_WR check for the 8 rows (0.12/iter): back to the row's fzsg_wb<K> (6 bytes each), K = (L + 4) AND 7
; (the groups start at L = 8n + 4), by a patched JR
fzsg_wc:
LD H,0x1D
LD A,(HL)
OR A
JP M,fzsg_wrd
LD A,L
ADD A,4
AND 7
LD H,A
ADD A,A
ADD A,H
ADD A,A
ADD A,LOW(fzsg_wb0-fzsg_wj-2)
LD (fzsg_wj+1),A
LD H,0x10
fzsg_wj:
JR $
ASSERT fzsg_wb7-fzsg_wb6==6 && fzsg_wb1-fzsg_wb0==6 && fzsg_wj-fzsg_wb0<120
LB6_9652:
LD A,(LB6_8000)
LD C,A
LD HL,LB6_95BC
ADD HL,BC
LD (HL),255
LD A,(LB6_80C6)
LD (6),A
LD A,108
LD (0xE6),A
LD A,117
LD (0xE7),A
CALL fzsg_spn
LD A,139
LD (0xE6),A
LD A,148
LD (0xE7),A
CALL fzsg_spn
LD A,(LB6_80C6)
AND 0x88
LD C,A
; (wr9) the vertical arms, the sight's only back-buffer writes of its own (its spans go through R_SPAN), are a piece
; of their own at the end, reached by @J (C = the colour mask): the sight's checks need not sit beside the screen
@J  fzsg_arm
fzsg_arm:
'''+_varm()+'''LD C,0
LD D,C
SCF
RET'''
_fzO('B6',0x9618,0x96BB,_SG)
_fzO('B6',0xAE8E,0xAEB1,'')   # f_sgs (frame_cold): the native f_sight2 above checks the rows itself

# ---- f_col (B6 &9017-&90B5): A = ramp (bit 7: fixed colour A AND 3), X = level -> R_COLE, R_COLO, R_COL2, R_COL3
# w = LT_P[ramp][X] + 256 LT_P[ramp][32+X]; a = lo AND 31, c = hi >> 2, b = (hi AND 3) * 8 + lo >> 5;
# row r = ((HL_r[a] EOR HL_r[c]) AND &F0) EOR HL_r[b], HL_r = LT_HL0 + 17r.  HL = HL0+a, IY = HL0+c, IX = HL0+b.
for _a in (0xA7F2,0xA7FB,0xA804,0xA848,0xAA88): refs['B6'].add(_a)
# gD2: f_col for ramps 0-8 from the ramps themselves (was gzct, 1152 bytes of finished results).  At link time the
# bytes of LT_HL0..3 (&A804, 4 x 17) are put in index order, Q[4i+r] = HL_r[i] (LOW(LB6_A804) = 4: the chunk keeps
# its BBC page offset), and LT_P0..8 (&A848, 9 x 64) in a CPC form, two bytes per (ramp, level) at
# &A848 + 64 ramp + 2 level: byte 0 = (c - 6) << 4 | (a + 1), byte 1 = LOW(Q + 4b) (a 0..14, b 1..16, c 6..16
# in the BBC ramps, checked), so a, b and c become pointers into Q in a few instructions.  LT_RL/LT_RH go
# (63_data): the ramps are 64 apart.
def _gzlt():
    m=lambda a: snapbyte('B6',a)
    b6=bytearray(snap['b6'])
    q=[m(0xA804+17*r+i) for i in range(17) for r in range(4)]
    ent=[]
    for ramp in range(9):
        base=m(0xA7F2+ramp)|m(0xA7FB+ramp)<<8
        assert base==0xA848+64*ramp,(ramp,hex(base))
        for x in range(32):
            hi=m(base+32+x); lo=m(base+x)
            a=lo&31; b=((hi&3)<<3)|(lo>>5); c=hi>>2
            assert a<=14 and 0<=b<=16 and 6<=c<=21,(ramp,x,a,b,c)
            ent+=[(c-6)<<4|(a+1),4+4*b]
    b6[0xA804-0x8000:0xA848-0x8000]=bytes(q)
    b6[0xA848-0x8000:0xAA88-0x8000]=bytes(ent)
    snap['b6']=bytes(b6)
_gzlt()
ALIGNCHK.add('LB6_A804-4')
def _crow(r,dst):
    return f'LD A,(IY+{r})\nXOR (HL)\nAND 0xF0\nXOR (IX+{r})\nLD ({dst}),A\n'+('INC HL\n' if r<3 else '')
def _grow(r,dst):
    # B = D = H = HIGH Q; C = c's pointer, L = a's, E = b's
    return f'LD A,(BC)\nXOR (HL)\nAND 0xF0\nEX DE,HL\nXOR (HL)\nEX DE,HL\nLD ({dst}),A\n'+('INC C\nINC E\nINC L\n' if r<3 else '')
# HL = a ramp entry (even address) -> R_COLE, R_COLO, R_COL2, R_COL3; A = R_COL3; BC DE HL clobbered.  (raster) One
# copy, gzfc, CALLed (plain CALL: B6 is one segment) from f_ship's face loop and LB6_922F (+8 NOPs a face, 0.7/iter)
_GZFC='''LD A,(HL)
INC L
LD E,(HL)
LD C,A
AND 15
ADD A,A
ADD A,A
LD L,A
LD A,C
AND 0xF0
RRCA
RRCA
ADD A,LOW(LB6_A804)+24
LD C,A
LD A,HIGH(LB6_A804)
LD B,A
LD D,A
LD H,A
'''+_grow(0,6)+_grow(1,7)+_grow(2,0x0FC9)+_grow(3,0x0FCA)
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
RET
LB6_922F:
OR A
JP M,LB6_921E
PUSH BC
RRCA
RRCA
LD H,A
AND 0xC0
LD L,A
LD A,H
AND 3
LD H,A
LD A,C
ADD A,A
OR L
LD L,A
LD DE,LB6_A848
ADD HL,DE
CALL gzfc
POP BC
RET
; (raster) _GZFC once, called from here and f_ship's face loop (B6: one segment, plain CALL)
gzfc:
{_GZFC.replace('LD A,HIGH(LB6_A804)'+chr(10),'gzfc_h:'+chr(10)+'LD A,HIGH(LB6_A804)'+chr(10),1)}RET
LB6_9249:
; (raster) the hangar's f_col (its own tables, LB6_BC1F/BC21) through gzfc's four rows: a, b, c as low bytes of
; pointers into Q (one page: LB6_A804, 68 bytes), C = c, L = a, E = b (was IX/IY + 4 copies of the row)
LD HL,(OB6_9249)
ADD HL,BC
LD D,(HL)
LD HL,(OB6_9252)
ADD HL,BC
LD E,(HL)
LD A,E
AND 31
ADD A,A
ADD A,A
ADD A,LOW(LB6_A804)
LD L,A
LD A,D
AND 0xFC
ADD A,LOW(LB6_A804)
LD C,A
LD A,E
RLCA
RLCA
RLCA
AND 7
LD E,A
LD A,D
AND 3
ADD A,A
ADD A,A
ADD A,A
OR E
ADD A,A
ADD A,A
ADD A,LOW(LB6_A804)
LD E,A
CALL gzfc_h
LD B,0
LD D,B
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
RET'''
_fzO('B6',0x921E,0x92BC,_COL)
refs['B6'].add(0xBC1F); refs['B6'].add(0xBC21)
_fzO('B6',0xB3E4,0xB3F8,'@C gzcol_hp\n')

# ---- f_ship's face loop (B6 &8E1C-&8EA5): fsh_skip, fsh_face, the vertex gather, fsh_next
# fz_ft &DA (face entry), fz_dl &D6 (levels), f_f, f_nf; vertices XX3 (&100) -> R_PXL/PXH/PYL/PYH (&EC0, 16 apart)
for _a in (0x8FC2,0x8FC3): refs['B6'].add(_a)
refs['M'].add(0x23A7)
def _gzsh_gather():
    t=''
    for i in range(8):
        t+=(f'LD A,(DE)\nINC DE\nLD L,A\nLD A,(HL)\nLD ({0x0EC0+i}),A\nINC L\nLD A,(HL)\nLD ({0x0ED0+i}),A\nINC L\nOR C\nLD C,A\n'
            f'LD A,(HL)\nLD ({0x0EE0+i}),A\nINC L\nLD A,(HL)\nLD ({0x0EF0+i}),A\nOR C\nLD C,A\n')
        if 2<=i<7: t+='DEC B\n'+('JP' if i<3 else 'JR')+' Z,gzsh_g9\n'
    return t
_FSH='''LB6_9031:
LD A,(LB6_8FC2)
OR A
JR Z,gzsh_end
LD B,A
LD HL,(0xF5)
LD DE,(0xF1)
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
gzsh_end:
LD A,(LB6_8FC2)
LD (LB6_8FC3),A
LD D,0
JP LB6_90AC
gzsh_f:
LD (0xFB),A
LD C,A
LD A,(HL)
AND 15
LD (0xFA),A
CP 3
JR C,gzsh_nx
LD (0x0FC8),A
PUSH BC
PUSH DE
PUSH HL
; f_col for ramp v>>4 < 9 (in line, _GZFC) on the entry LB6_A848 + (v>>4)*64 + (C&31)*2
; (shipsB6 R4) gzsh_rd's 3 bytes are patched per ship by 67_gB6F's gbf_pir: CALL gbf_prc for the pirates (their
; faces are their originals' with the face byte from gbf_prt)
gzsh_rd:
LD A,(HL)
INC HL
INC HL
INC HL
INC HL
EX DE,HL
RLCA
RLCA
LD L,A
AND 3
LD H,A
LD A,C
AND 31
ADD A,A
XOR L
AND 0x3F
XOR L
LD L,A
LD BC,LB6_A848
ADD HL,BC
PUSH DE
CALL gzfc
POP DE
gzsh_cr:
LD A,(0xFA)
SUB 2
LD B,A
LD H,1
; (parity) the face's vertices (3..8) by eight copies with absolute stores, all four bytes of each as the 6502's
; gather stores them (was a loop on IX storing the low bytes, +5 NOPs a vertex, with the high bytes stored by a
; second pass, hzsh_h16, when one was not zero and zeroed by a third, hzsh_z16, after a 16-bit face): C = the OR of
; the high bytes.  n >= 3: no count test after the first two (B = n - 2).
LD C,0
'''+_gzsh_gather()+'''gzsh_g9:
LD A,(0xFB)
BIT 6,A
JR NZ,gzsh_wd
gzsh_dr:
XOR A
LD (0x1BBA),A
OR C
JR NZ,gzsh_d16
@C gzp_f8
JR gzsh_pop
; a far face (bit 6 of its level): f_winding first (C kept in gzsh_hi)
gzsh_wd:
LD A,C
LD (gzsh_hi),A
CALL LB6_97B8
JR NC,gzsh_pop
LD A,(gzsh_hi)
LD C,A
JR gzsh_dr
gzsh_hi:
DB 0
; a high byte not zero: R_POLY past its own scan of them (gzp_p16: B = 0, r7_n set)
gzsh_d16:
LD A,(0x0FC8)
LD (LB5_AAC2),A
LD B,0
@C gzp_p16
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
# hzp_clc: the clipped edge's set-up for both chains (0.003/iter: one copy), called from hzp_cl<k> with HL = the
# chain's table base (r_ta &1135, r_tb &0F00); B, C, D, E, IX, IY as there; returns HL = table + ystart as {ctab} made it
_HZCLC='''; hzp_clc: both chains' clipped-edge set-up
hzp_clc:
PUSH BC
PUSH HL
PUSH IX
PUSH IY
LD B,A
LD A,IYL
LD (0x17),A
LD D,A
LD A,B
SUB D
PUSH AF
LD A,C
SUB 0xE0
LD (0x27),A
LD A,E
SUB 0xE0
LD E,A
CALL gzp_e8c
POP HL
LD B,H
POP IY
POP IX
LD D,A
LD A,IYL
POP HL
ADD A,L
LD L,A
LD A,C
OR A
JR NZ,hzp_clc1
LD C,D
LD A,(0x20)
CALL gzp_zl
JR hzp_clcx
hzp_clc1:
LD A,D
LD (gzp_a+1),A
LD A,(0x21)
LD (gzp_d+1),A
LD A,(0x1A)
LD E,A
LD A,(0x20)
CALL gzp_sh1
hzp_clcx:
POP BC
LD IYH,C
RET
'''
def _hzedge(k=''):
    # k = 'A' (forward, r_ta = &1135 + y) or 'B' (backward, r_tb = &0F00 + y).  A = dy > 0, D = y0, E = cur, C = next
    # (size) one copy for both chains (was one each, ~200 bytes): the chain's table base in hzp_tw (&1135 for A,
    # &0F00 for B, set at each chain's start), CALLed; returns Z when the next vertex is at ymax (the chain's end)
    tab='EX AF,AF\'\nLD HL,(hzp_tw)\nLD A,D\nADD A,L\nLD L,A\nEX AF,AF\'\n'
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
RET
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
LD HL,(hzp_tw)
CALL hzp_clc
JP hzp_dn{k}
{_HZCLC}'''
# The polygon code is unrolled for at most 8 vertices (f_ship's gather gzsh_cr, R_POLY's scan hzsc_<k>) and lights
# hue ramps 0-8 only (gzsh_f's inline f_col, LB6_922F): R_PN's writers are f_ship (a face's n), f_itemv (a detail's
# or fin's n, 3 for a fin) and the hangar's fh_rect (4), and f_col's are f_ship (a face's ramp) and f_itemv (a
# detail's colour byte).  Checked here against the BBC's face data (FC_S<t>_F, FC_S<t>_D, from faces.py): a face or
# detail with more vertices, or another ramp, fails the build.
def _fc_check():
    def b(a):
        it=cover['B6'][a]; return it.bytes[a-it.addr]
    def la(n): return [a for m,a,_ in P.labels[n] if m=='B6'][0]
    for t in range(1,34):
        a,d=la(f'FC_S{t}_F'),la(f'FC_S{t}_D')
        while a<d:
            assert b(a)&15<=8 and b(a)>>4<=8,f'FC_S{t}_F face at {a:#x}: n {b(a)&15} ramp {b(a)>>4} (the port handles n <= 8, ramps 0-8)'
            a+=4+(b(a)&15)
        assert a==d,f'FC_S{t}_F: faces end at {a:#x}, not at FC_S{t}_D'
        for _ in range(2):          # fins, then details
            k=b(d); d+=1
            for _ in range(k):
                c,n=b(d+2),b(d+3)
                assert n<=8 and (c<=8 or c>=0x80),f'FC_S{t}_D item at {d:#x}: n {n} colour {c:#x} (the port handles n <= 8, ramps 0-8)'
                d+=4+n
_fc_check()
_PA=f'''XOR A
LD (0x1BBA),A
LD A,(0x0FC8)
OR A
RET Z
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
gzp_p16:
CALL LA_86B7
OR A
RET Z
JP LA_8439
gzp_f8:
LD A,(0x0FC8)
LD (LB5_AAC2),A
LD C,A
; (raster R5) the window is a constant in R_POLY: T_POLY's callers (f_ship's faces, f_item's fins and polygon
; details, the hangar's fh_rect) all run in F_FRAME between its window set-up (CL, CR, CT, CB = 2, 253, 1, 191) and
; f_dots (F_PDOT, which writes R_CT, comes after them; see fdk_chk): B = CL, C = CR + 1 - CL, r_cr1 = CR + 1 and the
; row clamp 1..191 as immediates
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
LD BC,0x02FC
LD IXL,0
; (size) one loop over the vertices n-1 .. 0 (L = &E0 + k: y at &0EE0 + k, x at &0EC0 + k); the first vertex's y
; test changes nothing (D = E = its y, IYL = its index already).  0.2 polygons/iter, ~5 NOPs a vertex more.
hzsc_l:
LD A,(HL)
CP D
JR NC,hzsc_1
LD D,A
LD A,L
LD IYL,A
LD A,D
hzsc_1:
CP E
JR C,hzsc_2
LD E,A
hzsc_2:
RES 5,L
LD A,(HL)
SET 5,L
SUB B
CP C
JR C,hzsc_3
INC IXL
hzsc_3:
LD A,L
DEC L
CP 0xE0
JR NZ,hzsc_l
LD C,IYL
LD A,(LB5_AAC2)
ADD A,0xE0
; entry from f_ship's face loop with the scan done there: D, E, C, IXL as above, A = &E0 + n
gzp_f9:
LD (gzp_w1+1),A
LD (gzp_w2+1),A
LD A,IXL
LD (0x0FCE),A
LD A,254
LD (0x0FCF),A
LD A,E
LD (hzp_ym+1),A
LD A,D
OR A
JR NZ,$+3
INC A
CP E
JR NC,hzp_r0
CP 192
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
CP 191
JR C,$+4
LD A,191
LD (0x0FCC),A
INC A
LD (0x0FCD),A
LD IXH,A
LD A,C
LD (gzp_top+1),A
LD HL,0x1135
LD (hzp_tw),HL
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
CALL hzp_e
JR NZ,gzp_ca
; ---- chain B: backward from the top vertex into r_tb
hzp_cbs:
LD HL,0x0F00
LD (hzp_tw),HL
LD H,0x0E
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
CALL hzp_e
JR NZ,gzp_cb
JP LA_8439
;-
hzp_tw:
DW 0
hzp_e:
{_hzedge()}; A = x0, C = b, d and a patched, B = rows, HL = table + first row; err from 0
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
; quotients 1..7 by unrolled subtraction, >= 8 (so C <= 31) by the restoring division at gzp_dv2 (counted: 1 NOP/iter
; for 57 bytes)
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
PUSH BC
LD B,8
gzp_dv8:
SLA D
RLA
CP C
JR C,$+4
SUB C
INC D
DJNZ gzp_dv8
POP BC
RET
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
; (raster R8) falls into LA_8466 (20_raster's phase B set-up, the next piece: one unit)
'''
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
LD C,2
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
; (raster R8) z80flow: the 6502's DEC L and CP B here (L and the flags) are dead in every caller
LD E,L
LD A,E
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
; (raster R8) falls into LA_851A (the next piece)
'''
_fzO('A',0x8496,0x851A,_PCL)

def _fzloop(p,one):
    # 29 bytes: INWK 0x9C..0xA4 (9: one, then 4 pairs) and XX16.. 0x24..0x37 (20: 10 pairs); DE walks the zero page
    # bytes, BC = 12 (the record stride; B = 0 after)
    return (f'LD C,12\nLD DE,0x9C\n{one}{p}1:\n{one}{one}LD A,E\nCP 0xA5\nJR NZ,{p}1\nLD E,0x24\n'
            f'{p}2:\n{one}{one}LD A,E\nCP 0x38\nJR NZ,{p}2\n')
# ---- f_proj's fpj0 (B6 &9651-&970A): the ship's record (F_RP, MAXSH = 12 apart) into INWK 0-8 and XX16,
# XX4, its levels into XX2, then LL42P through T_GAME
for _a in (0xB479,0x8056,0x8FC1,0x8FC2): refs['B6'].add(_a)
# (size) the 29 record bytes by a loop two a pass (0.11 calls/iter, ~+70 NOPs a call), C reloaded after
_FPJ='CALL LB6_995F\nLD A,(LB6_8FC1)\nLD C,A\nLD B,0\nLD HL,LB6_B479\nADD HL,BC\n'
_FPJ+=_fzloop('fzpj_l','LD A,(HL)\nLD (DE),A\nADD HL,BC\nINC E\n')+'LD A,(LB6_8FC1)\nLD C,A\nLD E,12\n'   # (Y = 12 as before, for fzpj2)
# (raster R8) D = 0 from the loop's LD DE,0x9C: LD E,0x14 for the XX2 copy below
_FPJ+='''LD HL,LB6_8056
ADD HL,BC
LD A,(HL)
LD (0x8D),A
LD A,(LB6_8FC2)
OR A
JR Z,fzpj2
LD C,A
LD HL,(0xF1)
LD E,0x14
LDIR
LD E,A
fzpj2:
LD A,255
LD (0x23),A
XOR A
LD (0xBB),A
LD A,LOW(@FLB4_AE96@)
LD C,HIGH(@FLB4_AE96@)
JP @FLM_240C@'''
_fzO('B6',0x9892,0x995E,_FPJ)

# ---- F_SHIP (B6 &82EE-&8406): record the ship: INWK 0-8, XX16/XX0 into F_RP (12 apart), the levels' list
# pointer F_DLP, type, face count, XX4, XX2 copied to the list, then L_REC and the next list pointer
for _a in (0x81CF,0x8019,0x8062,0x801A,0x8026,0x8032,0x803E,0x8056,0xB479): refs['B6'].add(_a)
refs['HZ'].add(0xD29D)
# (size) as _FPJ: a loop two a pass (0.12 calls/iter), C reloaded from F_NSH after
_FS='LD A,E\nLD (LB6_81CF),A\nLD A,(LB6_8019)\nCP 12\nJP NC,fzfs_9\nLD C,A\nLD B,0\nLD HL,LB6_B479\nADD HL,BC\n'
_FS+=_fzloop('fzfs_l','LD A,(DE)\nLD (HL),A\nADD HL,BC\nINC E\n')+'LD A,(LB6_8019)\nLD C,A\n'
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
# G_PLANET and G_PFHOOK in line (one far call each instead of two; no &F4 write: dead on the CPC, raster R6).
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
JR hcpl_9
hcpl_s:
@C LB6_84A4
hcpl_9:
@C LB7_B806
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
