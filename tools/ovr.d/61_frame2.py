# Frame layer (B6) native rewrites, round 2.  Label prefix gz.
_gz_items={(i.map,i.addr) for i in items}
def _gzO(mp,a,b,t=''):
    if (mp,a) in _OFF: return
    if not ((mp,a) in _gz_items and (mp,b) in _gz_items): print('REBASE-OFF wrapper bounds',mp,hex(a),hex(b)); return
    O(mp,a,b,t)
for _a in (0x801A,0x80BB,0x80BD,0x80C0,0x847B,0x84A3,0xA7AE,0xA7D0,0xB479,0x8000,0x8019,0x8062,0x8064,0x8095,0x80BA,0x80BF,0x81CF,0x8865,0x88D2,0x88F6,0x9A5B,0xB416,0xB836):
    refs['B6'].add(_a)
for _a in (0x22C0,0x22C3,0x22C4): refs['M'].add(_a)
# F_SR (B6 &B836) holds F_SRN (180) bytes of ship records, but its SKIP is &22: on the BBC the rest overlays F_INIT
# (&B858, run once before the first frame). The port compiles F_INIT elsewhere, so the data chunk ending at &B858
# reserves the rest: link.py packed other data there (LB6_8865, f_wcov's dirty pages, once the relayout of 8a5ec61
# put it at A460), and a frame with many faces recorded wrote over it.
_fsr=P.cval('F_SRN',10**9); assert _fsr and 0xB858-0xB836<_fsr<=256, _fsr
DATAPAD[('B6',0xB858)]=_fsr-(0xB858-0xB836)

# ---- f_lists (B6 &8744-&8769): empty the frame's lists; exits Y = f_ysav, A = HI(F_SR)
_gzO('B6',0x8767,0x878C,'''XOR A
LD (LM_22C0),A
LD (LB6_9A5B),A
LD (LB6_8019),A
LD (LB6_8064),A
LD (LB6_8095),A
LD (LB6_80BA),A
LD (LM_22C3),A
LD HL,LB6_B836
LD (LB6_8062),HL
LD A,(LB6_81CF)
LD E,A
INC E
DEC E
LD A,HIGH LB6_B836
RET''')

# ---- f_bufpatch (B6 &8814-&8842): f_wcov's (native) operands; f_discdirty and the
# text overlay are native and look at F_BACK themselves.
_gzO('B6',0x8837,0x8865,f'''LD A,(LB6_8000)
LD C,A
LD HL,LB6_8865
ADD HL,BC
LD A,(HL)
INC HL
INC HL
LD D,(HL)
; plain references (LD HL,label), not LD (label),A: kzpart then keeps f_wcov in this segment
LD HL,gzwc_dl+2
LD (HL),A
LD HL,gzwc_dr+2
LD (HL),D
LD D,B
RET''')

# ---- f_wcov (B6 &93AE-&93D4): A = top, X = x, Y = row -> carry: covered (R_WR/R_WL, or this buffer's dirty span)
# (raster) no caller in the port at all (f_sight's two uses are native in 60_frame's fzsg): only its two operand
# words are left, this buffer's R_DIRTYR / R_DIRTYL bases (f_bufpatch writes their high bytes; gz_mdy and f_flt read
# them at gzwc_dr+1 / gzwc_dl+1), overlapped: gzwc_dl = gzwc_dr + 2
_gzO('B6',0x95F2,0x9618,'''gzwc_dr:
DB 0,0xB5
gzwc_dl:
DB 0x12
DW 0x11F5''')

# ---- f_flt (B6 &B190-&B1C8): the sun's flare in any view (T_FLARE with this buffer's dirty tables), then f_text2
# (frame P2) and f_sight2 after it: F_FRAME calls the two one after the other, so one far hop a frame does both (was
# one each; f_sight2 was F_FRAME's only call through kzt) while they share a bank
_gzO('B6',0xB37B,0xB3B3,'''CALL gzft0
@J  LB6_9618
gzft0:
LD A,(LM_22C3)
OR A
@J Z LB6_9433
; the sun's centre on the screen (x 1..255, y 0..191), in any view: F_SUX / F_SUY are the projection in the view
; being drawn (F_PLANET from SUN's K3 / K4), and the probes, f_sec and the dirty extents are this frame's whatever
; the view (the Master's f_flt had LDA VIEW here: a front-view flare only)
LD HL,0x1DE0
LD A,(HL)
LD L,0xE2
OR (HL)
JR NZ,gzft9
LD A,(0x1DDF)
OR A
JR Z,gzft9
XOR 0x80
LD (0x10),A
LD A,(0x1DE1)
CP 0xC0
JR NC,gzft9
SUB 0x60
LD (0x11),A
; (parity) f_bufpatch here (F_FRAME no longer calls it)
@C LB6_8837
LD A,(gzwc_dl+2)
LD C,A
LD A,(gzwc_dr+2)
LD E,A
LD A,(LB6_88F6)
SRL A
RRA
LD (0x1DE3),A
@C LM_234C
gzft9:
@J  LB6_9433''')

# ---- F_PLANET (B6 &8442-&849C): record the planet (TYPE even) or the sun.  (Grind6 rows) F_PLZH/L live at
# &18FD/&18FE (free low RAM; the compiled readers in f_bounds through OPFIX) so H_CIRC can do this in line
OPFIX[('B6',0x96FA)]='0x18FD'; OPFIX[('B6',0x9700)]='0x18FE'
# (raster) F_PLANET's planet case is dead here: H_CIRC (60_frame) records the planet in line, and the only caller
# left, G_PLANET (M &2712), comes from H_SUN, reached from SUN in the space view only (QQ11 = 0), and SUN only from
# PLANET's JMP SUN for TYPE 129 (odd) or from the short-range chart (QQ11 <> 0: H_SUN skips): always the sun's case
_gzO('B6',0x8469,0x84A2,'''; (raster R8) falls into LB6_84A4 (the next piece)''')
_gzO('B6',0x84A4,0x84C4,f'''LD HL,(0x14)
LD (0x1DDF),HL
LD HL,(0x22)
LD (0x1DE1),HL
LD A,(0x56)
LD (LM_22C4),A
LD A,({lab('B6',0x862E)})
LD (LM_22C3),A
OR A
SCF
RET''')   # (38d6769) GSUNON = the star count at ff_stars (0 inside the station)

# ---- f_sdot (B6 &8D2D-&8DB7): ship X as a dot: x = 128 +- 256 F_RP0/Z, y = 96 -+ 256 F_RP3/Z (fsd_div: HL / DE)
_gzO('B6',0x8F37,0x8FC1,'''LD IX,LB6_B479
ADD IX,BC
LD E,(IX+72)
LD D,(IX+84)
LD (0x20),DE
LD L,(IX+0)
LD H,(IX+12)
CALL gzsd_div
BIT 7,(IX+24)
JR NZ,gzsq1
XOR 0x80
JP P,gzsq9
JR gzsq2
gzsq1:
CPL
ADD A,0x81
JR NC,gzsq9
gzsq2:
LD (0x25),A
LD L,(IX+36)
LD H,(IX+48)
CALL gzsd_div
BIT 7,(IX+60)
JR NZ,gzsq3
CPL
ADD A,0x61
JR NC,gzsq9
JR gzsq4
gzsq3:
ADD A,0x60
JR C,gzsq9
CP 0xBE
JR NC,gzsq9
gzsq4:
LD (0x24),A
LD D,0
LD HL,LB6_801A
ADD HL,BC
LD E,(HL)
LD HL,LB6_A7AE
ADD HL,DE
LD A,(HL)
LD (6),A
LD HL,LB6_A7D0
ADD HL,DE
LD A,(HL)
LD (7),A
LD A,(0x25)
LD C,A
LD A,(0x24)
LD E,A
LD A,3
@J  LM_23D5
gzsq9:
LB6_8F75:
LD D,0
RET
; HL / DE -> A = 8-bit quotient (the 6502's restoring loop with a sentinel bit); B kept (0).  (raster R6) the
; 6502's leftovers (0x22) = remainder low, (0x24) = A are not made: nothing reads them before they are written again
; or F_FRAME's restore puts them back (gzsq4 writes (0x24); the dead-store census: no reader in the gate or any session)
gzsd_div:
LD A,1
gzsd1:
ADD HL,HL
JR C,gzsd3
SBC HL,DE
JR NC,gzsd2
ADD HL,DE
OR A
RLA
JR NC,gzsd1
RET
gzsd3:
OR A
SBC HL,DE
gzsd2:
SCF
RLA
JR NC,gzsd1
RET''')

# ---- f_discs (B6 &884A-&88D2) and f_discdirty (B6 &88D4-&88F2)
_gzO('B6',0x886D,0x88F5,'''LD A,(LM_22C3)
OR A
JR Z,gzds_ns
LD A,(LB6_80BA)
OR A
LD HL,0x0001
JR Z,gzds4
LD A,(LM_22C4)
LD HL,LB6_80BF
CP (HL)
LD HL,0x0201
JR NC,gzds4
LD HL,0x0102
JR gzds4
gzds_ns:
LD A,(LB6_80BA)
OR A
LD HL,0
JR Z,gzds4
LD L,2
gzds4:
LD (LB6_88F5),HL
LD A,(LB6_8000)
LD C,A
LD A,L
LD HL,LB6_B601
ADD HL,BC
CP (HL)
JR Z,gzds5
LD (HL),A
CALL gz_dd
LD A,(LB6_88F5)
; (parity) A = f_d1 still on the usual way in (was reloaded)
gzds5:
OR A
JR Z,gzds9
DEC A
JR Z,gzds6
LD HL,0x5A05
LD (0x0E),HL
@C LB6_895B
; Grind5: f_bounds inline (was a far call to the compiled one); A is dead at R_DISCROWS
; (parity) &17F5 written once (0 at gzdb9z, 1 here; was cleared first)
LD A,(0x1133)
LD HL,0x1134
CP (HL)
JR Z,gzdb1
JR NC,gzdb9z
gzdb1:
LD HL,LM_22C9
BIT 7,(HL)
JR Z,gzdb9z
LD A,1
LD (0x17F5),A
LD HL,0xAF5F
LD (0x17F6),HL
LD A,H
@C rwsrd
INC A
DEC A
RET
gzdb9z:
XOR A
LD (0x17F5),A
; (raster R4) one T_DISCROWS call (carry clear) for the three ways out
gzdb9:
OR A
@C LB5d_8019
INC A
DEC A
RET
gzds6:
LD A,0xFF
LD (0x0E),A
LD A,0xFA
LD (0x0F),A
@C LB6_8915
XOR A
LD (0x17F5),A
JR gzdb9
gzds9:
LD A,(zrwst)
OR A
JR NZ,gzds9a
@C rwsarm
gzds9a:
LD A,1
LD (0x1133),A
XOR A
LD (0x1134),A
JR gzdb9''')
_gzO('B6',0x88F7,0x8915,'''gz_dd:
LD A,(LB6_8000)
LD HL,LB6_8865
ADD A,L
LD L,A
ADC A,H
SUB L
LD H,A
LD D,(HL)
INC HL
INC HL
LD C,(HL)
INC HL
INC HL
LD A,(HL)
INC HL
INC HL
LD B,(HL)
PUSH BC
; (parity, disc: 22_raster3's page-aligned old-span arrays) R_DISCL is szsl0 / szsl1 (it was the table's page &14 /
; &17 with low byte &35) and R_DISCR is szsr0 / szsr1 (the table's page &13 / &16 with low byte &75)
LD A,(LB6_8000)
OR A
LD H,HIGH(szsl0)
JR Z,$+4
LD H,HIGH(szsl1)
LD L,0
LD E,0xF5
LD B,192
gzdd1:
LD A,(HL)
EX DE,HL
CP (HL)
JR NC,gzdd2
LD (HL),A
gzdd2:
EX DE,HL
INC HL
INC DE
DJNZ gzdd1
POP BC
LD A,(LB6_8000)
OR A
LD H,HIGH(szsr0)
JR Z,$+4
LD H,HIGH(szsr1)
LD L,0
LD D,C
LD E,0xB5
LD B,192
gzdd3:
LD A,(HL)
EX DE,HL
CP (HL)
JR C,gzdd4
LD (HL),A
gzdd4:
EX DE,HL
INC HL
INC DE
DJNZ gzdd3
LD A,(LB6_8000)
INC A
LD HL,zddf
OR (HL)
LD (HL),A
LD E,0xFF
RET''')

# ---- f_disc2 (B6 &8BB7-&8C37): the second disc, then empty the rows the last frame's second disc had
# (R_S2T..R_S2B of this buffer) outside the new one; T_DISCROWS with carry set.  Emptying rows ends the
# planet rows' keep (LB6_B804).
_gzO('B6',0x8DC1,0x8E41,'''LD A,(LB6_88F6)
OR A
JR Z,gzd29
DEC A
JR Z,gzd21
LD A,5
LD (6),A
LD A,0x5A
LD (7),A
@C LB6_895B
JR gzd22
gzd21:
LD A,0xFF
LD (6),A
LD A,0xFA
LD (7),A
@C LB6_8915
gzd22:
LD A,(LB6_8000)
LD C,A
LD HL,0x1117
ADD HL,BC
LD A,(HL)
LD HL,0x1134
CP (HL)
JR NC,$+3
LD A,(HL)
LD D,A
LD HL,0x1115
ADD HL,BC
LD E,(HL)
LD A,(0x1133)
CP E
JR NC,$+3
LD E,A
gzd24:
LD A,E
LD HL,0x1133
CP (HL)
JR NC,gzd26
LD A,D
CP E
JR C,gzd27
LD H,0x0F
LD L,E
LD (HL),0xFF
LD H,HIGH(LB7_BF00)
LD (HL),0
INC E
JR NZ,gzd24
gzd26:
LD A,(0x1134)
LD E,A
gzd2a:
LD A,E
CP D
JR NC,gzd27
INC E
LD H,0x0F
LD L,E
LD (HL),0xFF
LD H,HIGH(LB7_BF00)
LD (HL),0
JR gzd2a
gzd27:
LD D,0
SCF
@C LB5d_8019
INC A
DEC A
RET
gzd29:
LD A,(LB6_8000)
LD C,A
LD HL,0x1115
ADD HL,BC
LD A,(HL)
INC A
RET Z
LD A,(zrwst)
OR A
JR NZ,gzd29a
@C rwsarm
gzd29a:
LD A,0xFF
LD (0x1133),A
XOR A
LD (0x1134),A
JR gzd22''')
# (f_enter does not end the planet rows' keep: the BBC's F_DROK lives on through direct mode, and f_discspans reuses its rows when the key matches; clearing it here made the port rebuild them, and the first frame after a view change differed: session t_monkey iter 278)
# (B6 878C-878E, f_enter's head: now in 67_gB6F's 878C-8837)

# R_POLY writes its edge tables over R_NDISCL/R_NDISCR: the planet rows' keep ends at every polygon
_gzpi=''
# (B6 920A-920D, f_fins' T_POLY call: now inside 67_gB6F's 90AC-921E)
# (B6 ACA5/ACDB, f_poly2's T_POLY calls: now in 67_gB6F's AC09-AD66)
_gzO('B6',0xB473,0xB476,'LD (0x0FC8),A\n'+_gzpi)

# ---- f_sight1 (B6 &937A-&93AE): the sight is gone (GSIGHT clear) and was drawn in this buffer: mark its box dirty
for _a in (0x95BC,): refs['B6'].add(_a)
refs['M'].add(0x22BF)
_gzO('B6',0x95BE,0x95F2,'''LD A,(LB6_8000)
LD C,A
LD HL,LB6_95BC
ADD HL,BC
LD A,(HL)
OR A
RET Z
LD A,(LM_22BF)
OR A
RET NZ
LD (HL),A
; (parity) f_bufpatch here, before gz_mdy (F_FRAME no longer calls it)
@C LB6_8837
LD A,0x6C
LD (0xE6),A
LD A,0x94
LD (0xE7),A
LD E,0x60
CALL gz_mdy
LD A,0x80
LD (0xE6),A
LD (0xE7),A
LD E,0x4C
gzsg1:
LD A,E
LD (0xF9),A
CALL gz_mdy
LD A,(0xF9)
INC A
LD E,A
CP 0x75
JR C,gzsg1
RET
; T_MARKDIRTY inline (Y = E, B = D = 0): this buffer's dirty span of row Y takes in R_XL..R_XR, and the row
; range R_PRDYT/R_PRDYB of R_PRBUF takes in Y.  (raster R6) not the trampoline's leftovers (tA = Y, &F4): tA is
; written before every read, &F4 is dead on the CPC, and every caller loads A after the call.
; K mode records too: through the trampoline.
gz_mdy:
LD A,(LM_22CB)
OR A
JP M,gz_mdk
LD HL,(gzwc_dl+1)
ADD HL,DE
LD A,(0xE6)
CP (HL)
JR NC,$+3
LD (HL),A
LD HL,(gzwc_dr+1)
ADD HL,DE
LD A,(0xE7)
CP (HL)
JR C,$+3
LD (HL),A
LD A,(LB5_99C9)
LD C,A
LD HL,LB5_99CA
ADD HL,BC
LD A,E
CP (HL)
JR NC,$+3
LD (HL),A
INC HL
INC HL
CP (HL)
JR C,$+3
LD (HL),A
RET
gz_mdk:
@J  LM_237F''')

# ---- ff_stars9 (B6 &861E-&8626): f_gback when f_gz is set
refs['B6'].add(0x995E)
_gzO('B6',0x8641,0x8649,'''LD A,(LB6_995E)
OR A
JP P,gzfs9
@C LB6_99C7
gzfs9:''')

# ---- T_KCOMMIT (B6 &85FB) only in K mode.  (f_lines inline at ff_lin diverged after the round-2 runtime merge:
# left compiled.)
_gzO('B6',0x861E,0x8621,'''LD A,(LM_22CB)
OR A
JP P,gzkc9
@C LM_2569
gzkc9:''')

# ---- Grind6: f_ships, f_dots and f_lasers called only when they have something to draw (F_NSHIP, F_NDOT, GLASV
# not 0).  Skipped, they would leave fz_i (&DE) = 0 and X = 0 (f_ships, f_dots) and A = 0, Z (f_lasers): fz_i is
# set again by f_dots / f_text2 before it is read (f_flt and the K mode T_KCOMMIT between do not read it, nor X),
# and F_FRAME's restore rewrites &DE; OR A leaves A = 0, Z for the skipped f_lasers.
refs['B6'].add(0x8019); refs['B6'].add(0x8095); refs['M'].add(0x22C0)
_gzO('B6',0x861B,0x861E,'''LD A,(LB6_8019)
OR A
CALL NZ,LB6_8F21''')
_gzO('B6',0x8621,0x8627,'''LD A,(LB6_8095)
OR A
CALL NZ,LB6_92C2
LD A,(LM_22C0)
OR A
CALL NZ,LB6_931F''')
