# Parity round: the frame layer (role frame, 22 December 2026, on master 52bcaa8)

Area: F_FRAME and what it calls in the frame's own files (60_frame, 61_frame2, 62_frame3, the frame glue in
67_gB6F, R_POLY and R_LINE in 20_raster's ANDY window), less the flip wait (gbf_f2, the 25 Hz cap).
Target given: 900+ NOPs/iter out.  Result: **262 counted** (gate POISON=0 59,067 -> 58,970 on this branch's own
link; see "The gate figure" below).  The 900 is not there to take by rewriting routines: see "What remains".

## Method
Flight-only PROF/PROFCNT of the gate (PROFFLIGHT=1), every listing line annotated with NOPs/iter and
executions/iter (scratch build/fr/ann.py: per (segment, pc) from elite.lst, by label and by @ovr / @x origin;
cmp.py: per-label difference of two builds), set beside the Master tip's profile
(elite_master_bp build_bp/runs/p_s11/profile.json, by label, cycles / 2; scratch mprof.py takes the labels of the
source files of one bank, since symbols.txt has no bank).

## Where the 0.9K is (CPC NOPs against Master cycles / 2, base build)
| part | CPC | Master / 2 | |
|---|---|---|---|
| F_FRAME itself (head, keep, calls, restore, tail; less the wait) | 370 | 355 | level |
| f_reset, f_lists, f_bufpatch | 85 | 80 | level |
| f_discs' glue (886D) | 146 | 57 | +89 |
| f_discspans: the row loops (fzfs, gzs, fzhw) | 680 | 733 | -53 (the CPC's loops are the better ones) |
| f_discspans: everything round the loops (key, clamps, set-up, dispatch) | 520 | 236 | **+284** |
| f_disc2, f_lines | 71 | 41 | +30 |
| f_ship's face loop (9026) | 315 | 141 | **+174** |
| f_col | 68 | 74 | level |
| text (f_text1, f_text2, glyphs) | 406 | 264 | **+142** |
| sights (f_sight1, f_sight2) | 410 | 421 | level |
| f_proj | 76 | 41 | +35 |
| L_REC | 310 | 314 | level |
| R_POLY phase A (edges) | 309 | 313 | level |
| R_POLY phase B (the rows, zpb) | 277 | 150 | **+127** |
| R_LINE | 295 | 215 | +80 |
The excess is glue, not loops: code the 6502 does with abs,X / abs,Y and zero-page variables in 3-4 cycles an
access, which the port does with LD A,(nn) / LD (nn),A at 4 NOPs each, or with IX+d at 5.  The loops themselves
(disc rows, the sight's POP scan, the 8-bit polygon edges) are at or under the Master's figure.

## Done
| change | counted NOPs/iter | bytes |
|---|---|---|
| f_ship's face loop (60_frame gzsh_cr): the vertices by eight copies with absolute stores, all four bytes of each as the 6502's gather stores them (was a loop on IX storing the low bytes, then a second pass, hzsh_h16, for the high bytes of a face with one not zero, and a third, hzsh_z16, zeroing them after a 16-bit face); n >= 3, so no count test after the first two; a 16-bit face enters R_POLY past its own scan of the high bytes (gzp_p16) | -80 (gzsh_cl 86 + hzsh 53 + gzp_h1/h2 23 -> gzsh_cr 87 less its 10) | bank 6 +183 |
| f_discspans' key (fdk_chk, fdk_mv) in line at fzds_1b, on registers (HL = cy, C = r; was a CALL round two PUSHes, the key read back from fzv_*) | -36 | -17 |
| f_discspans: R_NDT / R_NDB stored as one word; the fast test on registers; the fast loops' cx and 2cx + 1 in IXL / IXH (were six patched immediates a build) | -22 | -24 |
| the clipped build (fzslow): HL = cx on entry; cx and 2cx + 1 in IXH / IXL (were eight patched immediates; the tail's 2cx + 1 stays patched, it counts rows in IXL); fzclamp's usual case in line (_fzcl); the row driver's two entries patched only when the kind of build changes (fzk_md) | -29 | +12 |
| f_discs (61_frame2 gzds5): f_d1 not reloaded; &17F5 written once | -9 | 0 |
| f_bufpatch not called by F_FRAME (62_frame3 hzff5): its two operands (this buffer's dirty pages, f_wcov's) are read by gz_mdy and the flare alone, on rare paths, which now call it first (f_text1's two marking paths, f_sight1, f_flt) | -37 | +11 |
| R_POLY phase B (20_raster _zpb_inl): the span writer in line in the row loop (no other caller: was CALL / RET) | -13 | 0 (bank 7) |
| f_text2's fast path: the row's eight R_WR are not read when R_PRWT >= 8r + 8 (r_wclear's invariant, as f_sight2 uses it; 86% of the gate's frames: the text is row 1) | -11 | +12 |
| f_sight2 (fzsg_r1): BC = F_BACK still, not reloaded | -4 | -4 |
| also counted: LB6_873E's ACCCON clear (the layout's variant for the piece's new segment) | -14 | |
Sum of the labels above: -262 (cmp.py base t4, less the layout's +28 below).

## The gate figure
POISON=0 59,067 -> 58,970 (-97) against 262 counted.  The difference is the partition: kzpart places by
tools/callw.txt's edges, which this branch does not refresh (the layout agent's: no relayout here), and with the
changed unit sizes and one new edge (gzsh_d16 -> gzp_p16, no weight) it moved R_POLY's phase A to bank 7, away from
f_ship's face loop in bank 6: 0.74 far calls an iteration that were near (kzg2_3_0 +28 counted, the rest in the
thunks), and f_text1 to bank 6.  A relayout on the merged tree should give the counted figure back.
Banks 4/5/6 free 603/348/1,186, bank 7 36 on this link (base 554/323/1,776 and 122): the code is +170 bytes, nearly
all of it bank 6's; the rest of the movement is the partition's.

## Tried and dropped
- F_FRAME's zero-page keep, by a census (scratch emuzp: cpce with ZPC, every write and read of the nine kept words
  inside the frame's window by PC and segment, per-frame masks of what was written).  Five of the nine words are
  written in nearly every frame by the circle engine's rows (pz_zrq*, PC_ROWS in bank 5: &10, &12-&15, &20, &26) and
  f_discs' own &0E/&0F; only &06/&07 (22% of frames), &1E/&1F (11%), &22/&23 (11%), &24/&25 (13%) are rare, and
  &1E and &24/&25 have writers in the disc layer's files.  Keeping W6 and W34 only round the calls that write them
  saves 34 x 78% less the tests: under 20, for the risk the K3/K4 story shows.  Left.
- L_REC's IX / IY: the dot product reads three normals by (IX+k) and the face loop steps IX and IY; every
  alternative priced (BC as the pointer, the shadow set) saves under 4.
- R_LINE's dirty extents (CP (IX-96) / (IX+96) a pixel, 21 of its 66 NOPs a pixel): the shadow set with two
  pointers costs the same; page-aligned old-span arrays (the disc layer's plan) would make it ~15.  Not touched: the
  readers stay as they were for that merge (zly1/zly2, zlx_p/zlx_b, zpb0's zpba/zpbb).
- R_POLY phase B's colour by row AND 3 (14 NOPs a row): a ring pointer in HL' needs two more EX AF,AF'; four copies
  of the row loop were 141 bytes of bank 7 (raster R3's trade), which bank 7 does not have.
- f_col's finished table again (gD2 took 1,152 bytes out for ~50 NOPs a face): 37 NOPs/iter for 1,152 bytes of
  bank 6, against the 0.2 NOPs a byte the parity round priced a bank byte at.  Left.
- gzd_calc / gzs_disp (the clipped loops' state dispatch, 67/iter): a tighter one saves ~15-20; a precomputed list
  of (threshold, state) steps ~20 more.  Not done (delicate, small).
- f_sight2's row walk of a group with a bit 7 (1.45 groups a frame, ~70 each: the planet right of the sights):
  no byte-wise combination of R_WL tells "one is <= &80" (AND's bit 7 misses &80 itself); narrowing the five
  groups by R_PRWT / R_PRWB saves 0.6 groups a frame and costs as much to work out.
- f_text2's dirty-extent OR chain by R_PRDYT / R_PRDYB: f_discdirty leaves stale extents outside that range, and
  the sight's guard (fzsg_dc) is about x = 128 only.
- F_FRAME's exit values (f_ysav, A, the flags: 14 NOPs): dead through hframe, but F_HANGAR calls F_FRAME too.

## What remains against the Master (after this round, counted)
f_discspans' glue ~430 against 236 (the T / B clamp, the row driver's set-up and the clipped dispatch are still
memory-variable code: a rewrite holding cx, cy, r, T, B in registers end to end is worth ~100 more); f_ship's face
loop ~235 against 141 (f_col's four rows, the PUSH / POP round each face); text ~395 against 264 (the glyph's mode 1
expansion, 32 NOPs a line, 0.47 glyphs a frame); R_POLY's rows ~264 against 150 and R_LINE 295 against 215 (the
IX+d dirty extents: the disc layer's page-aligned arrays would take ~10 a row and ~6 a pixel off).  About 600 of
the 900 is still there; none of it is one routine.

## Round 2 (frame P2, second agent, from d964dfb)
Replays of d964dfb: 24 of 39 IDENTICAL (cr2 cr3 cs2 dd1 dj1 dm4 dm5 dm7 dn1 eq2 + eq1 kc2 kc3 md1 mf1 mk1 mn1 mn2 pb1
pb2 pc1 pl1 pm1 pn1), none different; the rest were stopped in favour of the full 39 on the round's own build, which
holds d964dfb's changes too.

The far calls are where the frame layer still pays most for little: a kzt call (LD HL / CALL / kzg PUSH, EX (SP),HL /
zfN / zret) is ~46 NOPs and a zd thunk ~31, and the thunks' own time is not in any label of the profile (they sit in
the screen holes: compare gate figures, not the label sums, for these).  Per frame the layer made eight.

| change | gate POISON=0 | counted (labels) | bytes |
|---|---|---|---|
| F_FRAME tests GSIGHT itself before the far call to f_sight1, which returns at once when it is set (nearly always): C = F_BACK as it left it (67_gB6F gbf_sg1) | | -25 (f_sight1) -16 (kzg) + 9 | bank 6 +10 |
| f_flt (61_frame2, bank 7) calls its old body (gzft0) and goes on into f_sight2 itself: one far hop a frame for the two (F_FRAME called each; f_sight2 was its only call by kzt) | | -16 (kzg) -8 + 5 | bank 7 +6, bank 6 -6 |
| (the two above) | 58,970 -> 58,879 (-91) | -40 (the rest is thunk time) | |
| f_disc2's two early tests in F_FRAME (gbf_d2c / gbf_d2s): no CALL / RET on the usual way (no second disc) | | -8 | bank 6 +18 |
| f_discspans' planet entry (LB6_895B): fzv_r not stored (fz38_c reads F_PLR again), cy in HL throughout, the table key compared from a register | | -7 | ~0 |
| the clipped loops' dispatch (gzs_disp -> gzs_dx, after the loops: a JP from the old place, as the loops' JR C reach it): gzd_calc in line by branches, the state picks its loop directly, t in IYL (gzd_calc stays for the tail's gzt_disp) | | -27 | bank 6 +55 |
| (the three above) | 58,879 -> 58,848 (-31) | -37 (and the wait +5) | |
Checks on the round's build: POISON=0 gate PASS 58,848, live+POISON PASS 58,848, farcheck 0 / --all 0, all 39
session replays IDENTICAL (state + both framebuffers).  Banks 4/5/6 free 675/348/1,089 on this link (the partition's).
Round total: gate POISON=0 58,970 -> 58,848 (-122); with d964dfb's 97, 59,067 -> 58,848 (-219).  Pre-wait savings
are partly absorbed by the flip wait (gbf_f2 +18 over the round): light frames wait for the flip anyway.

Tried and priced, not done:
- f_sight2 checking only the rows that hold sight pixels (76-85, 96, 107-116; the BBC checks 76..116): saves ~60, but
  the redraw's T_SPAN extends row 96's written extent, so redrawing in fewer frames than the BBC changes the dirty
  tables (compared state).  The decision must stay the BBC's.
- The state-2 clipped loop (L = CL) without its shadow writes, the left column filled after the loop: the loop needs
  a counter (DEC IYL / JR NZ) and the exit a fix-up of the shadow pointers and count; with LD (HL),A fills it nets
  ~5, with PUSH fills (DI) ~20.  Unrolling it by two needs the count halved across exits to the dispatcher.  Left.
- A precomputed (threshold, loop) list for the dispatch: ~25 a dispatch less, but its set-up at every clipped build
  costs most of it (net ~4) once gzd_calc is in line.
- F_FRAME's keep by POP/PUSH through SP (DI): 7 a word plus ~15 against LD HL,(nn) / PUSH at 9 a word: no gain; the
  nine words are all live (the census and dropaud's K3/K4 story above).
- f_text2's eight dirty bytes by POP: dearer than the OR (HL) chain.  The glyph by a 512-byte expansion table:
  ~26/iter for 512 bytes of bank 7, which has none.
- Joining T_SETBUF and T_STARERASE in one far call: f_text1 sits between them and its rare drawing path needs the
  buffer; moving it changes the order against the star erase.
