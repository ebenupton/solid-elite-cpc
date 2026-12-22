# Speed towards the back-ported Master: the disc layer (role parity/disc, 22 December 2026, on master 52bcaa8)

Area: r_dmb and its row paths (tools/ovr.d/22_raster3.py) with the strip writers, the kept rows and the old-span
arrays.  Target for the area: 1,100 NOPs/iter out of ~18.5K (the Master's ~17.4K).  Taken: 535 by the gate
(counted 562); the area stands at ~18.0K, ~0.6K over the Master's figure.

| | gate POISON=0 | counted | bank 7 |
|---|---|---|---|
| start (52bcaa8) | 59,067 | | 16,262 of 16,384 (122 free) |
| 1. the old-span arrays page-aligned, no row pointer in IX | 58,810 (-257) | -279 | 16,176 (208 free) |
| 2. tzl: the left end's strip chosen before the first strip; szwt_m | 58,712 (-98) | -97 | 16,228 (156 free) |
| 3. tests that cannot take (tzrf as the Master's r_dpr, tzl_1), the new-empty row's own path, tzrf in line | 58,532 (-180) | -186 | 16,192 (192 free) |

Tip: live+POISON gate pass, farcheck 0 findings / --all 0, KZ4 links.  Banks 4/5/6 free 554 / 323 / 1,776 ->
575 / 368 / 1,505, bank 7 122 -> 192: 135 bytes less free in all.  The arrays are the same 768 bytes of fixed RAM,
but the four page-aligned chunks split the fixed holes differently: the fixed-code units are 1,998 bytes (were
2,072), no segment data found a fixed hole (was 31 bytes) and 98 bytes of fixed RAM are left over (were 22); the
hand-written code itself is 14 bytes less (step 1 -30, step 2 +52, step 3 -36).  Session replays: see the end.

## The profile (PROF / PROFCNT, PROFFLIGHT=1, the gate's 9,937 flight iterations, per iteration)

r_dmb runs 0.96 times an iteration over 66.6 rows:

| rows | path | |
|---|---|---|
| 36.3 | one colour, the same count (0) and colour | 8.7 unchanged, 8.3 the right end alone (tzrf), 19.3 the left end moved (sz1_cf: tzl 12.9 both ends, tzl_1 1.9, sz1 4.6) |
| 17.1 | two colours, the same count and colour (szm_nz) | 1.4 unchanged, 8.0 a boundary alone (tz_b1: tz1s 3.4, tz2s 5.0), 7.8 an end moved (szq1c 4.0, szq2c 3.1, szq3c 0.7) |
| 13.1 | the count or the colour changed (szm_ch) | 0.95 the sentinel, szg 12.1 (szg_v 7.4 to szq's chains, szg3 2.1, szr 1.2, rzp 0.85, tzoe 0.6) |

Only 10 rows an iteration are unchanged: the disc moves every frame, so the cost is the changed rows' handlers and
their 111 strips (szw 61.4 calls, szwx 16.1, szk 18.7, szkx 15.0; 49 of one byte, 36 of two, 26 with a run), not the
compare loop.  By NOPs (bank 7, before): the loop's head 1,860, the strip writers 5,280, szg and szq's chains with
tz2 ~6,400, the one-colour handlers ~2,400, the rest (rzp, r_drg, set-up) ~600.  The Master's row loop costs 22.5
NOP-equivalents for an unchanged row against the CPC's 44 (now 40), but with so few unchanged rows that is not where
the area's +1.1K was: it is a few NOPs on every row and every strip.

The Master's D1 (no window clamps), D2 (the sentinel row; r_dpe's head in line) and D3 (the right end alone:
r_dpr) are all here in full: the clamps went in raster R4, the loop ends on a sentinel (szm_go / szm_ch), the
one-colour row with an unchanged count goes straight to its handler from the loop, and tzrf is r_dpr (a row whose
right end alone moved: one strip, no row-base store, no CALL).  D4 (a black strip writer) is szk / szkx.

## 1. The old-span arrays page-aligned (-257 gate, -279 counted)

R_DISCL / R_DISCR (each buffer's rows' old ends) were the BBC's layout: 192-byte tables 192 apart at &1375 / &1435
(+ &300 for buffer 1), reached as (IX-&60) / (IX+&60) with IX = R_DISCR + &60 + row and an INC IX every row.  They
are now four page-aligned 192-byte fixed chunks (XDATA szsl0 / szsl1 = R_DISCL, 255s; szsr0 / szsr1 = R_DISCR, 0s),
so an entry is page:row:

- IXH = this buffer's R_DISCR page for the whole of r_dmb / r_dla (set from R_CUR at their heads; no R_SETBUF slot).
- IXL = the row, set (LD IXL,C, 2 NOPs) only by the paths that need it: (IX+0) = R_DISCR[row] where no register
  holds the row (szq's chains after a strip, the cold handlers), and the row itself after a strip (LD C,IXL: it was
  LD A,IXL : SUB &D4 : LD C,A).  szq's own copy of the row (szqrow, a patched LD C,n) is gone.
- R_DISCL through its page: patched by R_SETBUF in eight hot sites (szpl0..7: LD H,page or LD B,page) and through
  the per-buffer variable szv_sl elsewhere.  The two pages are wherever the link puts the chunks, not 3 apart as
  R_SETBUF's other slots are, so they have their own run of stores at its end (8 NOPs + 4 a site).
- The row loop: no INC IX (3 NOPs x 66.6 rows), the old left end LD H,page : LD B,(HL) (4, was 5), szm_nz's two
  compares 1 NOP less each; sz1_f takes the old left end from B (the loop loaded it) instead of reading it again.
- The dirty-row loops (rzm1, rzl1) set IXL at every row, so rzp, rz2 and r_drg find (IX+0) valid as before; r_drg
  (tzdg) reads its row's four entries each from its own table (it walked the four tables by + &C0).

What changed outside 22_raster3.py (the arrays' other readers; each a few lines, commented at the site):

| file | routine | change |
|---|---|---|
| 61_frame2.py | gz_dd (f_discdirty: the old disc folded into the dirty extents) | the two pages from szsl0/1 and szsr0/1 by F_BACK, low byte 0 (it took them from the table LB6_8865 with low bytes &35 / &75; the table's last four bytes are now unread) |
| 65_gB6B5.py | R_RESETBUF | fills the two dirty tables as before, then R_DISCL = 255 / R_DISCR = 0 in their chunks |
| 65_gB6B5.py | gbr_bt (R_DISC2's per-buffer bases) | szsl0, szsr0, szsl1, szsr1 |
| 66_gB6S.py | R_FLARE (gbs_pl / gbs_pr) | the probes' operands from the chunks |
| link.py | AREAS | the bytes the arrays left (&1375-&14F4, &1675-&17F4) are fixed-data holes |

**The frame layer's interface**: gz_dd is the only frame-layer reader of the old spans.  Any new reader takes
R_DISCL[row] at szsl0 + row (buffer 0) or szsl1 + row and R_DISCR[row] at szsr0 / szsr1 + row; LOW of all four is 0;
the dirty-extent tables (&11F5 / &12B5, + &300) did not move.

**The starting image**: cpce starts the gate from the BBC's memory at the game's entry (ref/gate/init.main below
&1F1E), which held the arrays initialised at their BBC addresses; R_INIT does not run on the CPC.  The chunks
therefore carry their starting contents (DS 192,255 / DS 192,0), and so does the disc's image (mkdsk takes cpce's
INITDUMP): the disc must be rebuilt at integration.  (A first version kept R_DISCL in place at &1400 / &1700: the
image's bytes there were the old R_DISCR's zeros, and row 0 of buffer 0, never written before the first disc, was
read as a span 0..0: the gate's screen differed from iteration 62.)

link.py's AREAS is the layout agent's file: the change is the two holes only (appended, with a comment).  If the
integration drops it the build still links only if 768 bytes of fixed RAM are found elsewhere.

## 2. tzl: a one-colour row with both ends moved (-98 gate, -97 counted)

12.9 rows an iteration draw a strip at each end.  The left end's strip (colour nl..ol-1 when nl < ol, else black
ol..nl-1) was decided after the first strip, from ol and nl kept in IYL / IYH; it is known before (the WL test is the
same compare), so each of the four cases (right end black or colour x left end colour or black) keeps its own
second strip's ends and goes straight to its tail.  The second strip finds the row's base in HL as the first left
it (a strip moves L inside the row's 64 bytes and keeps H): szwt_m / szkt_m mask L back (LD A,L : AND &C0 : LD L,A,
4 NOPs) in place of a PUSH / POP of the base (7); szwt / szkt (4.5 strips an iteration) pass through the mask too.
Bank 7 +52 bytes for the two extra copies of the strip's set-up.

## 3. Tests that cannot take; the new-empty row; tzrf in line (-180 gate, -186 counted)

An empty span is 255, 0 at both ends, new (R_NDISCL / R_NDISCR: f_discspans' rows, R_DISCROWS' and f_disc2's fills;
raster R4 took the clamps out on the same ground) and old (every store of R_DISCL / R_DISCR is a new span as it
stood, or 255, 0).  So a row with one end the same and the other not has neither span empty, and the two overlap.

- tzrf (the left end the same, 8.3 rows/iter) tested old-right < new-left and new-empty (8 NOPs a row) before its
  strip.  The Master's r_dpr (D3) has neither ("both spans are then not empty, as an empty span is 255, 0 at both
  ends"): gone here too (-67).  Its grown / shrunk test is the loop's own CP E, still in the flags (-8).  The block
  now follows the loop's test where it was a JP away (-25).
- tzl_1 (the right end the same, 1.9 rows): no new-empty or new-right < old-left test (-15).
- The new span empty (2.4 rows: reached only from sz1_cf, the left end changed, so the old span is there) went
  through sz1_f (the row's base stored for szw, both old ends read again), sz1_emp (an old-empty test) and szkt (the
  base loaded back).  It has its own path from sz1_cf (sz1_ne: the two stores, WR, then tzrf's black tail with the
  old span as the strip): -61.  sz1_f, now reached only from tzl's two "apart" exits, loses its new-empty test (-10).

None of the removed tests took once in the gate's 9,937 iterations (PROFCNT).  They rest on the frame layer keeping
empty rows as 255, 0: a span written with left > right in any other form would now be drawn as a strip.

## Tried or priced, and left

- R_DISCL in place at &1400 / &1700 with ordinary + 3 slots: needs the image's bytes there changed (above); the
  chunks cost 8 NOPs/iter more in R_SETBUF and nothing else.
- IXH / IXL as the two pages (LD B,IXH : LD A,(BC), the form NOTES priced at ~300): there is no LD H,IXH, so the
  loop's reads would be 5 NOPs each (no gain over (IX+d)), and szq's chains have no register for the row after a
  strip.  The form taken (one page in IXH, the row in IXL on demand, the other page patched) gives the 3 NOPs a row
  and the cheaper row after a strip.
- The 4-page szqx (Grind5: the strip's first byte by one lookup, 2 NOPs a strip, ~220): 768 bytes of bank 7; wr9
  and the parity round both measured it a loss at ~0.2 NOPs a byte of evicted code.  It would pay only in fixed
  RAM, which has none.
- The strip writers' CALL / RET (74 called strips an iteration, 8 NOPs each, ~590): in-line copies of the one-byte
  case at the ~30 sites would cost ~500 bytes for ~200; a continuation in IY costs more than the CALL.
- R_WL / R_WR (the rows' written extents, 12 NOPs a changed row): the frame layer's sight and text tests compare
  the rounded values (CP &81), so the OR 3 / AND &FC stay; the two pages adjacent would save 1 NOP a row (56) and
  touch every reader in the frame layer.
- The loop's head with the row in L only (LD H,&0E : LD A,(HL) for LD B,&0E : LD A,(BC) : LD L,C, 1 NOP a row):
  every handler takes the row in C.
- szg (12.1 rows, ~120 NOPs before the chain): special cases for a count going 0 <-> 1 would save ~60 a row on
  ~5 rows; ~150 bytes and new WL / WR arithmetic that only the framebuffers check.  Left.
- sz1_cf as the loop's fall-through (JR Z over it: 1 NOP for 19.3 rows): moves szm_nz out of JR range.

## What remains against the Master

The area is ~18.0K against the Master's ~17.4K.  What is left is structural: the Z80 pays a row-base store and
load, a CALL / RET and a mask lookup per strip where the 6502's strip writer is entered with (zp),Y set up once
per row; and the row loop's three compares cost 31-40 NOPs against 22.5.  The remaining items above that are sound
come to ~100-150; beyond that the port would need bytes in bank 7 (the strips in line) or fixed RAM (the 4-page
table), about 200 NOPs each.

## 4. Pass 4 (this session): -149 gate (58,532 -> 58,383), ~148 counted

From a fresh profile of the pass-3 tip (PROFFLIGHT=1; build/ann3.txt):

| change | rows or calls / iter | NOPs saved each | counted |
|---|---|---|---|
| The old right end's page patched (szpr0 in the loop's one-colour test, `LD H,page` for `LD A,IXH : LD H,A`; szpr1 in sz1_cf, `LD H,page : LD H,(HL)` for `LD H,(IX+0)`, L = the row there); R_SETBUF stores both from the Z its szpl run leaves (+~13 once) | 17.0 + 19.3 | 1 | ~23 |
| tzl_1 moved into its trampoline's place (sz1_cf's `JR Z` reaches it; tz_d2f's JP gone) | 1.9 | 3 | ~6 |
| sz1_f (the "apart" exits): the row's base found at the strip into HL for szwt_h, not stored in szw_b and loaded back by szwt with its mask; the rare overlapping case stores it on its own way | 2.1 | 14 | ~30 |
| The strips' right byte: r_rm's page is r_lm's less one (asserted), so where B still holds r_lm's page (the left mask taken into C, as rzs does) it is `DEC B` for `LD B,HIGH(LB5_9F00)`: szw_m, szwx_m, szk_m, szkx_m, szw_l, szk_l | ~30 two-byte + ~29 runs | 1 | ~58 |
| The sentinel row planted as a count of its own (&40, or &C0 where the old row holds &40: szpt non-zero, never the old value) instead of the old value's complement: it goes on to szg_x like the rare special counts, where the end test now is; szm_ch's `LD A,C : CP end : RET Z` is gone from the 13.1 changed rows.  The room in szpt's hole 1 is szg's old variables (szgok..szgN, 17 bytes, never read) and szv_ix (unread since pass 1) | 13.1 (- 3.3 at szg_x, - the sentinel's szg head) | 5 | ~31 |

Bytes: bank 7 code +12 (KZ4 seg code 16,667 -> 16,679); banks 4/5/6 free 575/368/1,505 -> 585/369/1,513 (the
layout's own shuffle).  Checks: POISON=0 gate 58,383 PASS; live+POISON PASS (10,000 iterations, 1,496,582 bytes
poisoned, no SCREEN / DIVERGED); farcheck 0 findings, --all 0 findings; KZ4 links.

The sentinel's invariant: a real count byte is 0..4, &40, &80..&84 or &C0 (szpt's note); the planted one is &40 or
&C0 and differs from the old byte, so the loop's compare always fails there and szpt sends it to szg_x, which
tests the row against the end before anything else (szg_x is reached only from szg, szg only from szm_ch).

Tried and priced this pass, left:
- Inverted (keep) masks: `LD A,(HL) : XOR D : AND K : XOR D` is 1 NOP less than the set-mask form, and the black
  writer loses its CPL: ~160 NOPs/iter over 173 masked bytes, but r_lm / r_rm are shared with the polygon code
  (zspan, zsw, zpb; not this area) and the two extra pages (512 bytes) have no home (fixed RAM 98 bytes free; bank 7
  at ~0.2 NOPs a byte costs ~100).  Inverting only the one-byte pages needs page 0 (r_lm) too: 256 bytes for ~49.
- Specialising szq1c for an unchanged boundary: the boundary moves on 95% of those rows (szq1c_n0 / szq1cB_n0).
- szm_spc's dispatch by count, szq_wr's row hand-over, the tz2 `OR A` test (provable only if a strip at x = 0 can
  not occur), the tz_d1 trampoline as JP C (a loss: +1 on 28 not-taken for 3 on 2.1).
- R_SETBUF (~150 NOPs/iter of stores): the buffer alternates every frame, so the Master's lazy D5 saves nothing here
  (r_dmb runs 0.96 times an iteration).

## Checks

- Gate POISON=0 59,067 -> 58,532 (passes 1-3) -> 58,383 (pass 4); live+POISON pass; farcheck 0 findings, --all 0 findings (pass-3 tip and pass-4 tip).
- Session replays: all 39 (regress s00592, s00629, s00633 and the 36 cov sessions with events.txt) IDENTICAL on the pass-4 tip (state + both framebuffers, each through its full length), from a frozen copy of its build (build/snap4).  (8 of them had also passed on the pass-3 tip before that run was stopped for this one.)
