# Data space (fit to a stock 6128): tables the port no longer needs, or reads in a cheaper form.

# ylookup (B4 &8000, 256 bytes of fixed RAM: &40 + 2*(y DIV 8)) read only by HL5 and PIXEL (cold: hyperspace
# lines and dots): computed in line instead.  Both sites go on to ASL A before any carry test, so the carry that
# AND / ADD clear is dead; S,Z come from A as the 6502's LDA sets them.
# (HL5's and PIXEL's ylookup sites are now inside 57_gB4c's native HLOIN and PIXEL)
O('B4',0x8000,0x8100)       # the table itself (a BBC data item is emitted whether or not anything reads it)

# r_xo and r_jm (B5 &9C00-&9DFF, the BBC rasteriser's edge-offset and run-entry tables): the port's native
# rasteriser reads neither (no reference in the linked build, no read in the gate or the cov sessions); r_lm and
# r_rm, after them, stay page aligned.
O('B5',0x9C00,0x9E00)

# LL21T (B4 &AA74, 256 bytes: 256*A/197, LL9's orientation scaling): the native LL9 does not read it; its only
# user was LL21I, which builds it and which nothing calls.  Both go.
O('B4',0xAA61,0xAB74)

# The lighting ramps' pointers LT_RL/LT_RH (&A7F2-&A803): f_col (60_frame, gD2) indexes LT_P0..8 (&A848, 64 apart,
# rewritten at link time into its own form, as LT_HL0..3 at &A804) directly; nothing reads the pointers.
O('B6',0xA7F2,0xA804)

# The dashboard dot tables dt0E .. dtsO (B4 &8A85-&8B5C, 216 bytes of fixed data): SCAN (50_b4's bzdt, 30 bytes) and
# DOT (54_b4y's dzdt_t, 32 bytes) carry what they read in their own segments.
O('B4',0x8A85,0x8B5D)


# R_SETBUF's patch table r_sbh_* (B5 &B4C0-&B4D1): the native R_SETBUF (22_raster3) reads only r_sbh_dl (&B4C0/1);
# the other groups' operands are gone with the compiled star code, and their HIGH(r_s0a ..) bytes were all that kept
# the BBC star records r_s0x .. r_s1b (64 bytes each, the run pages' tails) in the build.
DROP('B5',0xB4C2,0xB4D2)
# The star records themselves (SKIP 48 at &xxC0 of run pages 0-9, 12, 13, with the page's 16 bytes of ALIGN pad):
# the port's stars are R_SS/R_SX/R_SY (21_raster2's R_STARPLOT); none of these bytes is read or written (no label
# use, no read in the gate or the cov sessions).  Page 0's r_dsz .. r_si (R_DOT's and the star loop's) and page 8's
# r_sbd (R_SETBUF's delta) went with their compiled users; page 8's r_m0/r_v0 (&A8F0/1, r_div8) stay.
for _p in (0xA0,0xA1,0xA2,0xA3,0xA4,0xA5,0xA6,0xA7,0xA9,0xAC,0xAD): DROP('B5',_p*256+0xC0,_p*256+0x100)
DROP('B5',0xA8C0,0xA8F0); DROP('B5',0xA8F2,0xA900)

# F_SR's last 60 bytes (B6 &B8AE-&B8E9, after F_INIT's code on the BBC): F_SR's 180 bytes are the chunk at &B836
# with 61_frame2's DATAPAD (F_INIT itself is empty, 99_dead), so these bytes were emitted a second time for nothing.
DROP('B6',0xB8AE,0xB8EA)

# FC_DETTAB's empty detail lists (2 bytes each, 0 fins, 0 details): eleven ship types have one; FC_S3_D's serves all
# (read only through FC_DETTAB's DW, which LALIAS points at it).
_fcd=[_a for _n in ('FC_S3_D','FC_S4_D','FC_S5_D','FC_S6_D','FC_S7_D','FC_S8_D','FC_S13_D','FC_S14_D','FC_S15_D','FC_S23_D','FC_S30_D')
      for _m,_a,_x in P.labels[_n] if _m=='B6']
assert all(snapbyte('B6',_a)==0 and snapbyte('B6',_a+1)==0 for _a in _fcd)
for _a in _fcd[1:]:
    DROP('B6',_a,_a+2); LALIAS[f'LB6_{_a:04X}']=f'LB6_{_fcd[0]:04X}'

# BBC bytes the port neither reads nor writes (no use of any label inside, no read in the gate or any cov session,
# no write in the gate): DROP, for workspace (SKIP) and data items alike (a dropped item's label goes too).
for _r in (('B6',0xB804,0xB836),   # f_zsv: F_FRAME's keep of &06-&27 and FZ's &D2-&E1 (the native F_FRAME keeps none)
           ('B5',0xABE7,0xAC00),   # r_ov's unused tail and page pad
           ('B5',0xB4E9,0xB500),   # page pad after r_bcols' code
           ('B4',0xA7AE,0xA7BF),   # KTRAN (the BBC's key translation; the port's keyboard is zkmap/zkinv)
           ('B6',0x95AC,0x95BC),   # f_nib (n * &11: the glyph code doubles nibbles in registers)
           ('B5',0xB2E9,0xB2EF),('B5',0xB2F1,0xB300),   # r_sbh_bdx1/2, r_sbh_bdn and pad (r_sbh_bdx0 &B2EF is read: 20_raster)
           ('B5',0xA8F3,0xA900),('B5',0xAAF4,0xAB00),('B5',0xB5F4,0xB600),('B5',0xAEF5,0xAF00),('B5',0xA0F5,0xA100),
           ('B5',0xB3FC,0xB400),('B5',0xB1FC,0xB200),   # run and code page pads
           ('M',0x2FC3,0x2FCF),    # SPMASK (sound channel masks: the port's sound is its own)
           ('B6',0xB372,0xB37B),   # pad
           ('B4',0x89B2,0x89BA),   # PXCL (pixel colours: native PIXEL)
           ('A',0x8562,0x8568),    # otab (edge table pointers: native R_POLY)
           ('B4',0x9C51,0x9C56),   # msbpars (sound parameters)
           ('B4',0x8255,0x8259),   # TWOS (pixel masks: native code)
           ('M',0x3FA6,0x3FAA),    # TENS (BPRNT's constant: native number printing)
           ('B6',0x92BE,0x92C2),   # pad
           ('B6',0xAA8C,0xAA8F),   # l7_off
           ('B4',0xBC19,0xBC1C),   # lv_defh
           ('B7',0xB572,0xB575),   # pad
           ('B6',0x8D64,0x8D67)):  # f_cxh
    DROP(*_r)

# R_SETBUF patches the high bytes only: each per-buffer pair shares its low byte (link.py's isal keeps R_S2R0/R_S2R1
# aligned; this checks the result)
XASSERT.append('LOW(LB5d_8F40)==LOW(LB5_BF40)')
# (shipsB6) R_S2L0 / R_S2L1 (B5 &9A40 / &9B40) are read only through 65_gB6B5's gbr_bt words (R_DISC2), so they need
# not share a low byte or be 256 apart: the free 64 bytes between them (&9B00-&9B3F, emitted as zeros) go, and R_S2L1
# with them (it is 65_gB6B5's XDATA gbr_s2l1 now: dropping only the gap would shift LB5_9B40 off its BBC address,
# and link.py's _dssplit then keeps the whole chunk from &99C9 uncut, DS runs and all: +186 data bytes).  The BBC
# R_DISC2's high-byte table (&BDF1-&BDF4: r_s2l's and r_s2r's pages per buffer) has no reader in the port.
DROP('B5',0x9B00,0x9C00)
DROP('B5',0xBDF1,0xBDF5)

# (gW) LB7_BF00 (B7 &BF00, a 256-byte gap chunk: R_NDISCR, 20_raster.py) is indexed by disc row, 0..191: its last 64
# bytes are never read or written (cpce RPROF/WPROF, gate and all sessions/cov), so they are not emitted
DROP('B7',0xBFC0,0xC000)
