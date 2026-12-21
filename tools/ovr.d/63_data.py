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
           ('B7',0xB572,0xB575),   # pad
           ('B6',0x8D64,0x8D67),   # f_cxh
           # (cold R9) whole fixed chunks no code names (link.log "nouser"), each its own chunk, so no neighbouring
           # label's block read can reach it (chunks are placed apart); their 6502 readers are all replaced:
           ('M',0x2F54,0x2F56),    # hdA, stackpt (H_DOT's copy of A, SVE's stack byte: R6, unread)
           ('M',0x2683,0x2684),    # gA (gback's, gone in R7)
           ('M',0x3C7D,0x3C80),    # fkn, fki, fkrb (the BBC's FILLKL/fkdet column scan: native zfill)
           ('B4',0x9992,0x9998),   # exlook, coltabl (DOEXP's: the cloud is native, COL not set per particle)
           ('B4',0x9AF9,0x9B00),   # cpox .. cpsc (COMPAS's old-dot cache: the native COMPAS XORs its dot away)
           ('B4',0xA7AC,0xA7AE)):  # buf (KTRAN's head: a key logger left over from the 6502SP version)
    DROP(*_r)
# (regfix2) lv_defh (B4 &BC19-&BC1B) is NOT unread: L_SUN's ls_r0 (54_b4y, LB4_BBE4) copies LVL/LVH's defaults by one
# 6-byte LDIR from LB4_BC16 (lv_defl), so lv_defh is read through lv_defl's label.  ls_r0 runs only when LV is not
# set up (lv_ok bit 7 clear, after ls_fix) and slot 1 holds neither the sun nor the station with the sun parked
# (witchspace, the safe zone from the start): never in the gate or the cov sessions the drop was checked on.  With
# it dropped, LVH took whatever the layout put after lv_defl, the light vector was wrong until the next reseed from
# the sun, and ships' face levels (renderer state, not compared) differed: SCREEN differs in 17 late career sessions.
# The two must stay one block.
refs['B4'].add(0xBC19)
XASSERT.append('LB4_BC19==LB4_BC16+3')
# (dropaud) fl_htab (B6 &B33D-&B371, the flare's half-width tables fl_h3 .. fl_h18) is read with H = HIGH(LB6_B33D) and L
# from gbs_disc's LOW() table (66_gB6S), d = 0..r: the BBC asserts it in one page, the port did not (its chunk, from
# fl_dk &B2FB, is not aligned and sat at &3500 by luck).  The dropped fl_ml .. fl_lev after it (&B372-&B37A) are not
# read: fl_rad,X and fl_hl,X pick the radius and its own table, so d never passes &B371.
XASSERT.append('HIGH(LB6_B33D)==HIGH(LB6_B35F+18)')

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

# (shipsB6 R5) The planet engine's B7 workspace (&B522-&B604, fixed data) is read and written by native code only
# (30/31/32_planet), by name or from the bases B523 (pv), B53D/B543 (pm_sg/pm_nz), B54E (pm_ scratch, indexed by
# pz_fdiv16 up to B54E+19), B567, B575, B578, B581 (the 24-byte record), B59B (pcb_o), B5B1 (pc_tu) and B5BD (PCB):
# these bytes have no reference (elite.asm, with offsets) and no read in the cov sessions' RPROF: B522; pv_cn B535,
# pv_rc B537 (32_planet3 names them, no code uses them); not pv_r B52F, unused too but inside pv's block (pc_circ
# reads LB7_B523+14 / +16: label offsets assume the BBC layout, checked for every dropped byte); pm_nz's third word B547 (pf_tilt's third tail
# does not write it, pms_core reads the first two); B566; pc_tb B56E; B570-B571; B57B-B580 (the old
# pct1's sums: 32_planet3's pct1 keeps them in registers); pcv B5A7-B5AC (pf_tilt writes pv / pm_sg / pm_nz directly)
for _r in ((0xB522,0xB523),(0xB535,0xB539),(0xB547,0xB549),(0xB566,0xB567),(0xB56E,0xB56F),
           (0xB570,0xB572),(0xB57B,0xB581),(0xB5A7,0xB5AD)):
    DROP('B7',*_r)
# (shipsB6 R5) k_tab (B7 &B800, EQUW r_ta, r_tb, r_ta: gfx-kept7's side-table pointers): 57_gB4c's native k_pre/zone
# (B605-B7F8) take the tables by name; no reference, no read in the cov sessions
DROP('B7',0xB800,0xB806)
# (shipsB6 R5) B6 frame workspace with no reference (elite.asm, neighbours' word accesses checked) and no read in the
# cov sessions: f_ysav2, fc_lo/fc_hi, fmk_kb (f_mark's masks are immediates), f_cy/f_r, F_PLZH/F_PLZL (61_frame2's OPFIX
# reads &18FD/&18FE).  Not f_behind's copies fb_x .. f_bdx and f_gy (&9795-&979C, &95AB): no reference either, but
# they sit in the 256 bytes from LHZ_D781-1 (RUPLA) that PDESC's scan reads (70_cold's czpd1: NRU% = 0, so Y runs
# 0, 255 .. 1, as on the BBC), so the gate and kc3/pt3/px3 read them; that scan sees this layout's bytes, not the
# BBC's, whatever is dropped here
for _r in ((0xAE5C,0xAE5D),(0x92BC,0x92BE),(0x8259,0x825B),(0x8D67,0x8D6A),
           (0x84A2,0x84A4)):
    DROP('B6',*_r)
# (shipsB6 R5) r7_yminH (A &8578): no reference in the port (64_gB6A's R_POLY), no read in the cov sessions
DROP('A',0x8578,0x8579)
# (shipsB6 R5) rl_b (B5 &B0E1): its stores went with its last reader (64_gB6A)
DROP('B5',0xB0E1,0xB0E2)
# (shipsB6 R8) f_behind's copies fb_x .. f_bdx and f_gy (B6 &9795-&979C, &95AB), again (R6 took them out on its merge
# only for the packing): no reference in the port, nothing reads them since cold R5's PDESC fix (czpd1 scans
# RUPLA/RUGAL 26..1).  In this layout the drop packs better (segs after packing -206)
DROP('B6',0x9795,0x979D)
DROP('B6',0x95AB,0x95AC)

# (bankimpl, docs/BANKING.md step 4) PC_ROWS' cache key bytes (30_planet: pz_zcver, pz_zmvf) and the meridian's last-unit
# flag (32_planet3: vzlast), once inside their code: the planet's kept-row writer (31_planet2 LB7_B806, which must sit in
# bank 7 beside the screens on the stock 6128) reads and writes them too, so they are fixed data (no LX_ label: no users,
# so fixed RAM), and the writer no longer binds the whole meridian window to bank 7
XDATA.append((0xEF10,['pz_zcver:',' DB 0','pz_zmvf:',' DB 0','vzlast:',' DB 0'],False))
# (dropaud) vzlast is set by 32_planet3's LD HL,vzlast : LD (HL),H (the flag is its own address's high byte), so it
# must not be placed in page 0
XASSERT.append('HIGH(vzlast)!=0')
