# Back-porting the CPC port's findings to the BBC Master port

This is a plan for applying the transferable ideas of the CPC 6128 port's speed campaign, and of its later size and
banking work, to the BBC Master port (ebenupton/solid-elite-bbc-master at ac16ec3, the commit the CPC is checked
against). It is written so that a later agent can implement it routine by routine without redoing the review.
Line numbers are in the Master's `1-source-files/main-sources/` at ac16ec3. Cycles are 2 MHz 6502 cycles per flight
iteration of the Master's gate run (120,599 at ac16ec3), unless marked otherwise.

## 1. Summary

- **Reviewed:** all 738 non-merge commits: the 517 of the speed campaign (bdb204c..46479e5; the 72 merges add no
  ideas of their own) and the 221 after it (46479e5..73ea7e4; 82 merges). All were read by subject. About 70 diffs,
  the current overrides in `tools/ovr.d/` that embody the rest, and the relevant NOTES.md sections were read in full.
- **Already in the Master:** many of the campaign's ideas went back to the Master before ac16ec3: the eleven "CPC port's
  findings" in the Master's docs/speedups.md, and the Electron and Model B findings (3a903f3..b9c4645), which repeat CPC
  ideas such as rows with no call in PC_ROWS, STL1 in line with a divide cache, star erase by a store, LL9 logs patched
  once a ship, text steps over rows in use, and PF_HOOK saving four bytes. Section 6 lists what was checked and found
  already done.
- **What transfers:** about 55 ideas, drawn from roughly 90 CPC commits, are new to the Master and worth doing or
  considering (section 2). Most CPC commits do not transfer: about 110 are link, compiler and banking work, and most of
  the remaining "native" rewrites are Z80 register and instruction work (section 4).
- **Estimated total saving on the gate's flight run: about 10,000 to 14,000 cycles/iter (8-12%) is likely.** About
  5,000 of that is high-confidence. If every estimate held, the total would be about 17,000. That figure is not
  additive in practice: some candidates touch the same code, a few depend on frequencies the profile cannot split (how
  often PC_ROWS is called with kept records, how many blips are unchanged), and the code that moves changes page
  crossings by a few hundred cycles either way.
  - The estimates are first-order: executions per iteration from the ac16ec3 gate profile
    (`6-harness/work/profile.json`, attributed per source line), times the cycles saved per execution counted from the
    Master's own instructions. A CPC NOP saving was never used as a 6502 saving.
  - Measure each commit with `profile.mjs` on it and its parent, as speedups.md does.
- **Memory is the binding constraint.** Free bytes at ac16ec3:

  | Region | Free bytes |
  |---|---:|
  | Main RAM below &4000 | 86 |
  | Main RAM below &8000 | 3 |
  | Bank 4 | 156 |
  | HAZEL | 1,223 |
  | Bank 5 disc window | 14 |
  | Bank 5 shared region | 261 |
  | Bank 6 | 937 |
  | Bank 7 (after the meridian window) | 1,251 |
  | ANDY | 30 |

  - Several game-logic candidates want bank 4 bytes. Section 3 orders the work so that the dead code found in bank 4
    (ARCTAN, LASLI2's drawing, SIGHT's tail, ylookup: about 400 bytes) is removed before the candidates that spend
    bank 4.
- **Latent Master bugs (section 5):**
  - **F_DROK keeps emptied disc rows.** Confirmed in the source. The Master draws no sun or planet, or a disc with a
    band missing, until the disc moves. The CPC reproduced the BBC's frame (session s00006 at iteration 447, and
    s00030).
  - **f_discdirty folds stale dirty extents outside the dirty row range.** Probable; a transient artefact.
  - **Two quirks of the original game.** PDESC's 256-entry scan (NRU% = 0), and SHPPT's read of K3+1 and K4 that PROJ's
    overflow exit leaves stale.
  - **A gate blind spot:** the altitude check's stale Q (section 5.5).

### Top ten candidates by estimated saving

| # | Candidate | Cycles/iter | Confidence |
|---|---|---:|---|
| 1 | PC_ROWS moves last call's rows when PF_HOOK kept its records (C1) | ~2,800 (1,500-3,700) | med |
| 2 | Dashboard: skip a bar whose source byte is unchanged (G1) | ~1,400 | med-high |
| 3 | STL1's multiplies through an offset-symmetric quarter-square table (S1) | ~1,150 | med |
| 4 | Disc layer: short paths for one-colour rows by which end moved (D3) | ~1,100 (800-1,400) | med-low |
| 5 | MVS4: one MAD+MULT1 body with the rates patched in (G2) | ~1,050 | med |
| 6 | PC_ROWS: one-pass segment scan (C2) | ~600 | med |
| 7 | lv_mul by quarter squares (G3) | ~550 | med-high |
| 8 | NORM's square root by table (G4) | ~475 | med |
| 9 | f_sight2: settle a bit-7 hit in line, no f_sgs/f_wcov (F1) | ~450 | high (frequency), med (per hit) |
| 10 | r_dmb's row loop reordered with a sentinel end (D2) | ~400 | med |

Four more come close at about 400 each: S3, the YY - BETA*256 add per frame; S5, split stars in R_STARPLOT's fast
path; C4, PC_ROWS reading its record in place; and G5, SCAN's deferred erase.

## 2. Candidates

Columns: the idea; the CPC commits and NOTES section; the Master location; the estimated cycles/iter and how they were
estimated; memory; risk; verification. "Freq" figures are executions per flight iteration from the Master profile. The
verification tools are described in section 3.2.

### 2.1 Circle engine (gfx-merid.asm, gfx-planet7.asm; 25.8k cycles/iter, 21% of the gate)

Profile: PC_ROWS 0.95 calls/iter, 15.0k cycles/iter (about 12.8k a call in the approach phase, 58 rows). pf_hold
keeps the records 0.43/iter (planet7:139) and makes them 0.53/iter (planet7:215). pc_circ 1.05/iter, pm_fdiv
6.1/iter, about 27 k-steps/iter (pr_adv), 5.7 segments/iter (pr_seg).

**C1. PC_ROWS moves last call's rows when the records were kept and moved with the disc.**
- **CPC:** 47e5a87, 55585e1 (the plain hit, re-keyed on a records version); c1fe9ae, 6389217, 2990095 (the moved-rows
  path, with re-clipping and off-window centres); 23a5f1e/b3dfae4/06a3911 (the s00030 fix: rwsarm/rwsstub).
  NOTES "Regression on the new reference" (s00030). The cache is the CPC's invention, not the Master's.
- **Master:** PC_ROWS entry gfx-merid.asm 1554; pf_note gfx-planet7.asm 214 (bump the version); pf_hold's keep path
  planet7 139-191; disarm points gfx-frame.asm fds9 (1036) and fd29 (1821).
- **Estimate:**
  - The CPC gate made 5,697 full builds in 10,000 iterations, so about 0.37/iter were served by the moved path and
    about 0.01/iter by plain hits.
  - 0.37 × (about 12.8k − about 2.8k for the copy) is about 3.7k with the re-clip path, or about 2.8k for the fast
    path alone (the CPC's fast path was about 75% of its gain).
  - **The weak point:** the per-call cost of PC_ROWS on keep frames. Keeps happen in deep space, where the disc may be
    smaller than the approach average. Before building, measure PC_ROWS' cycles on calls where pf_hold kept the
    records (`mscenes.mjs`/`scenes.py` give PF_HOOK per call; add PC_ROWS with `MPWATCH`). Range 1.5k-3.7k.
- **State:**
  - A records version, bumped only when records are made (pf_note), never on a keep.
  - A "kept this call" flag, set on pf_hold's keep path and cleared on its make path. pf_dx and pf_dy exist.
  - From the last PC_ROWS run: MCNT, R_NDT, R_NDB, F_PLX/Y, and the window R_CL..R_CB. The CPC dropped the window key
    after proving it constant (898ea3d); the Master should keep it, for about 30 cycles.
- **Hit condition:**
  - Same version and the kept flag set.
  - MCNT+1 = the stored MCNT: exactly the next iteration (MCNT counts down).
  - Same window.
  - pf_dy in −63..63 and pf_dx's high byte 0 or &FF.
  - R_NDT and R_NDB both equal the old values + dy (16-bit, no wrap).
  - F_PLX/Y moved by exactly (dx, dy). This is implied on the Master (both come from K3/K4 in H_CIRC) but cheap to check.
- **Fast path:** when the disc is clear of both window sides in both frames (cx−r ≥ CL and cx+r ≤ CR, 16-bit), copy
  rows in the direction dy's sign requires: R_NDN[r] = R_NDN[r−dy], and R_NDXi[r] = R_NDXi[r−dy] + dx for i below the
  count. This is exact because stored crossings lie inside the span. dx = dy = 0 is a plain RTS.
- **Re-clip path (6389217):** a moved crossing ≤ NDISCL flips bit 7, and one > NDISCR is dropped. It is exact only if
  the last call's disc was clear of CL when dx > 0 (of CR when dx < 0). Fall back to a full build at 4 crossings.
- **Precondition:** the source rows must have been built from real spans. Do commit B1 (the F_DROK fix) first; after
  it, no disarm is needed. Without it, copy the CPC's rwsarm: disarm at fds9/fd29 and re-arm at the first call that
  finds F_DROK clear. R_NDN/R_NDX are otherwise written only by merid and by R_DISCROWS' zl loop (raster_disc 282),
  which touches only rows outside that frame's NT..NB.
- **Memory:** +180 bytes for the fast path, +350 with re-clip, bank 7 after the meridian window (1,251 free).
- **Risk:** med-high.
- **Verify:** `mfbcmp --frames` build against build (essential); test_raster.py `merid`/`pfhook`/`beachball`;
  sessions with in-system jumps, view changes, and a sun near the planet; profile.

**C2. One-pass segment scan.**
- **CPC:** 13fc8f9 (the flags and the next threshold in one pass), c446d4f/55af154 (masks as immediates).
- **Master:** pr_seg: PR_SIDE ×2 (merid 1450-1471) and the pre2 loop (1821-1838).
- **Idea:** "k ≥ t" in PR_SIDE and "t > ZK" in pre2 are complements, so one CPY per threshold either EORs the mask or
  offers t as a pr_ke candidate. Exact.
- **Estimate:** about 600 (med). PR_SIDE 549 + pre2 1,022 cycles/iter at 5.7 segments/iter, about 275 a segment,
  down to about 150.
- **Memory:** +50 bytes, bank 7. **Risk:** low.
- **Verify:** planet_caps.py through test_raster.py `merid`/`caps`; mfbcmp.

**C3. pm_fdiv: normalise the divisor once for the divisions that share it.**
- **CPC:** 9dfdfee.
- **Master:** pms3-pms5cx (merid 160-250), pcq/pcn (490-517), pm_fdiv (846-).
- **Idea:**
  - Do X2/Q2 first, so that Z2/R2, XY/R2 and Y2/R2 run back to back and the patched pfdh/pfdl operands stay valid.
    Cache ev+5 and V = 0.
  - If the old V was below 2^24 and the new U is at least 2^24, take the full path (XY and Y2 can exceed R2).
  - The two q2 divisions (U's top byte 0, V 17-bit) can always reuse the divisor.
- **Estimate:** about 250 (med). Three reuses a circle × about 95 cycles × 1.05 circles, less about 30 for caching.
- **Memory:** +35 bytes, bank 7. **Risk:** low-med.
- **Verify:** test_raster.py `pmath` (pm_fdiv for random operands of every bit length), make verify.
- **C11 (follow-on, 0e5b070/d5285a6):** build R2 and Q2 straight into the divisor operand. 30-50 cycles.

**C4. PC_ROWS reads its record in place instead of copying it.**
- **CPC:** af4d9c6, e1b0aff.
- **Master:** prc1 (merid 1631-1636, 685 cycles/iter).
- **Idea:**
  - pcr1 already reads PCB in place.
  - The set-up fields (A, K2, K0, S0, L0, C0, F) are read once: read them in place.
  - Copy only YC, M1/M2 and T1/T2, which are read per segment.
  - PCB at &B5BD crosses &B600, so some loads cost +1; consider moving it.
- **Estimate:** about 400 (low-med). **Memory:** about 0. **Risk:** med. **Verify:** as C2.

**C5. pr_adv: skip the high-word add of C += a when |a| < 1.**
- **CPC:** ff75c77, 74ab276.
- **Master:** pra0-pra3 (merid 1949-1965).
- **Idea:** after pra1, a patched 2-byte head: BCC past pra2/pra3 when a's high word is 0, BCS when it is &FFFF, LDY #
  (Y is free there) in the general case.
- **Estimate:** 150-250 (low). 27 steps/iter × about 10 cycles × the share of records with |a| < 1, which was not
  measured. The CPC's fuller version, which keeps the integer centres as INC/DEC'd immediates, might add about 300
  more but must handle wraps.
- **Memory:** +20 bytes. **Risk:** low. **Verify:** mfbcmp, test_raster.py.

**C6. Re-patch a side's row heads only when its flags change.**
- **CPC:** 15eaa8a.
- **Master:** PR_HEADS ×2 (merid 1493-1510, 470 cycles/iter).
- **Estimate:** 100-150 (low). **Memory:** +15. **Risk:** low.

**C7. pf_tilt does pcl1's work itself, so pcv goes.**
- **CPC:** 46de0d2.
- **Master:** planet7 pft4/pft5 (370-389); merid pcl1 (118-147, 293 cycles/iter).
- **Estimate:** about 100 (low-med). **Memory:** −10.

**C8. h = hy·r by pm_mul8 rather than the 16-bit product, and drop the pv_r store.**
- **CPC:** ec04556 (second half), 9b21034.
- **Master:** merid 548-550 and pcm0; the pv_r store at 333.
- **Estimate:** about 50.

**C9. PF_HOOK saves and restores XC, COL, YC and QQ17 only when it makes records.**
- **CPC:** 9b62271, 392abf6.
- **Master:** planet7 47-54, 64-65, 82-89.
- **Estimate:** about 25 (high): 56 cycles × the 0.43/iter keeps. **Memory:** +3.

**C10. Zero pc_a9 only when d = 0.**
- **CPC:** 9b21034. **Master:** pcl3 (merid 328-330). **Estimate:** about 25 (high).

### 2.2 Disc layer and shared rasteriser (gfx-raster_disc.asm, gfx-raster_strips.asm, gfx-raster.asm; ~35k)

Profile (per iteration):
- r_dmb visits 66 rows. 48.6 of them take `ch`: 33 because the left end changed, 13 the right, 2.6 the count.
- Of the 47.5 rows that reach r_dpe: 27.6 are one-colour rows that go to r_dp2, 7.8 keep their count with the span
  moved (encoder), 12 change count (9.5 to the encoder). About 18 rows are unchanged; 8.7 go to r_dq.
- In r_dp2 (28.4 rows): the left end is the same on 8.3, shrinks on 8.2, grows on 6.6. Only the right end moves on
  8.3 rows, only the left on about 2, both on about 13.
- r_sw draws about 104 strips, about 35 of them black.

New code for this area goes in bank 5's shared region (261 free), reached by JMP/JSR from the disc window (14 free),
at about 3-6 cycles a crossing.

**D1. Drop the clip clamps from the disc rows.**
- **CPC:** 35d7776, 68bace7, 898ea3d, d773aa8, 75e2b3c, 6bef534; NOTES "Raster and frame files for size" rounds 4-5
  (invariant W).
- **Master:** r_dp2 (raster_disc 1055-1066) clamps the new span to R_CL/R_CR; r_drg 1274-1284. Keep r_drg's
  empty-span test (1286-1290).
- **Why the invariant holds on the Master's own code:**
  - The fast path (gfx-frame.asm 1265-1282) runs only when cx−r ≥ CL and cx+r ≤ CR.
  - fcs (1515-1668) clamps by thresholds; fpr (1290-1371) clamps per row.
  - Every fill writes the empty span (255, 0): R_DISCROWS 101-143, fds_none, f_disc2's fd25/fd2a.
  - Kept rows carry the window in their key (1163-1169).
  - The window is set at ff5 (719-726). The only writers of R_CL/R_CR are gfx-frame.asm 720/722 and
    gfx-raster_init.asm. f_discs goes f_plrows → f_bounds → T_DISCROWS with no polygon between.
  - r_dp2's only callers are r_dpe, r_dpb, r_dla and r_dlb.
- **After the cut:** `LDA R_NDISCL,X : STA RZ_T2 : STA r_sl,X : LDA R_NDISCR,X : CMP RZ_T2 : BCC emp`, with c1b
  still at `STA RZ_T3`.
- **Audit:** confirm that f_bounds writes nothing to &0A/&0B, and that test_raster.py always passes spans already
  clipped to its own set_clip (`_game_spans` does).
- **Estimate:** about 360 (high). r_dp2 runs 28.4/iter; the clamp lines cost 343 cycles/iter, and r_drg's about 19.
- **Memory:** −20 bytes, disc window. **Risk:** low.
- **Verify:** make verify, test_raster.py, mfbcmp --frames, profile.

**D2. r_dmb's row loop: count and colour first, a sentinel end, dispatch past r_dpe's head.**
- **CPC:** 73bbc91 (the loop ends on a sentinel in R_NDN), 8bbeef0, 5b31323.
- **Master:** r_dmb (raster_disc 300-387), r_dpe (716-734).
- **Today:** the loop compares NDISCL, then NDISCR, then NDN. The 47.5 changed rows then JSR r_dpe, which compares
  NDN against r_bdn again and dispatches (its head costs 1,096 cycles/iter). Every row pays `CPX #end` (132).
- **New loop:**
  - `nx: INX`, then `lp: LDA R_NDN,X : CMP r_bdn,X : BNE df`.
  - `ASL A : BNE nz : BCS colB`.
  - The span compares, then if unchanged `LDA r_dl,X : INC A : BEQ nx` (else the existing r_smx).
  - If the span changed: the dirty test, then `JSR r_dp2` (the colour-B copy calls r_dpb), `LDX RZ_Y`, `BRA nx`.
  - `df:` the end test (`CPX #end : BEQ out`), the dirty test, then r_dpe's `df` code (line 735) entered with
    `STX RZ_Y`.
  - `nz:` the span compares; if changed, enter r_dpe at `sc` (729) with A = 2 × count; else the existing boundary
    compares into r_dq/sm.
- **Sentinel:** at entry, save R_NDN[hi+1] and store `r_bdn[hi+1] EOR #&FF` there; put it back at exit. R_NDN is at
  &0E00, so R_NDN[192] is R_PXL[0], polygon scratch that nothing reads during R_DISCROWS. The end test then runs only
  on the about 12 count-changed rows.
- **Keep every dirty check exactly where it is.**
- **Estimate:** 350-450 (med). Roughly 8 cycles × 27.6 one-colour rows, 7 × 12 count-changed rows, 10 × 7.8
  same-count rows, and 2 × 66 for the end test, less about 35 for the sentinel and about 48 for the end test on the
  df path.
- **Memory:** +20 bytes in the disc window (use D1's bytes, or move smd/gd to the shared region). **Risk:** med.
- **Verify:** mfbcmp --frames; test_raster.py disc, beach-ball and both-disc scenes; profile.

**D3. Short paths for one-colour rows, by which end moved.**
- **CPC:** 765b815 (tzr/tzl), 09b39af, 26956b1, 4c6c47e.
- **Master:** r_dp2 (raster_disc 1040-1232) classifies every row generically: a 91-cycle head copying to RZ_T0..T3,
  74 cycles of classification and strips, 27 of `fin`: about 200 cycles a row, not counting r_sw.
- **Right end moved only (8.3 rows/iter):**
  - Both spans are non-empty (equal left ends with one span empty would make both empty and the rights equal).
  - From r_dmb with X = row: the row pointers (22 cycles); `LDY r_sr,X : LDA R_NDISCR,X : STA r_sr,X : STY RZ_T1 :
    CMP RZ_T1`.
  - If grown: oR+1..nR in the disc colour, R_WR = nR OR 3, R_WL = (oR+1) AND &FC.
  - If shrunk: nR+1..oR black, R_WL = (nR+1) AND &FC, R_WR = oR OR 3.
  - Then the R_PRWT/R_PRWB update exactly as `fin2` does it (`CPX R_PRWT`, `STX R_PRWB`).
  - That is about 100 cycles, against about 210 today.
- **Left end only (about 2 rows):** the mirror image.
- **Both ends, overlapping (about 13 rows):** a direct left-strip then right-strip path. Rows that are apart or empty
  fall back to r_dp2.
- **Estimate:** 800-1,400 (med-low). About 80 per right-only row and about 50 per both-ends row.
- **Memory:** +200-250 bytes, bank 5 shared region (most of its 261). **Risk:** med. R_WL/R_WR/R_PRWT/R_PRWB must
  match r_dp2's exactly: the text overlay and the sights read them.
- **Verify:** mfbcmp --frames, test_raster.py, profile.

**D4. A black copy of r_sw.**
- **CPC:** 8afb619 (szk: old AND NOT mask), 66f48f4, c4e10a0.
- **Master:** r_sw (raster_disc 554-675). Black callers: r_dp2 1145-1146, 1157-1158, 1211-1231; raster_strips 97-98
  and 224-225.
- **Idea:**
  - A black end byte: `LDY r_xo,X : LDA r_lm,X : EOR #&FF : AND (RZ_PA),Y : STA (RZ_PA),Y`: 21 cycles, against 27.
  - A one-byte strip: `LDA r_lm,X : LDX RZ_SA : AND r_rm,X : EOR #&FF : AND (p),Y : STA`: 28, against 34.
  - Runs load `LDA #0`. Callers drop `STZ RZ_COL`.
  - No new tables: the CPC's inverted mask tables would save 2 more a byte but cost 512 bytes.
- **Estimate:** 250-350 (med-low). About 35 black strips × about 1.5 masked bytes × 6, plus about 60 for the dropped
  STZs.
- **Memory:** +110 bytes, shared region (competes with D3). **Risk:** low-med. The run's exit through r_spret stays
  the colour path.
- **Verify:** test_raster.py, mfbcmp.

**D5. R_SETBUF patches the rarely run operands lazily.**
- **CPC:** f3b71a2 (R_DISC2 patches its own operands lazily), e4915d2.
- **Master:** R_SETBUF (gfx-raster.asm 338-428) runs fully every frame because the buffer alternates. It patches 20
  R_DISC2 operands (r_pt500-519; the s2l/s2r groups 414-427 and 396-399/410-413) and 6 of the plain (sun) path
  (r_pt25, 26, 27, 45, 54, 55). Neither group runs in the gate's front-view frames most of the time.
- **Idea:** move them behind a "last buffer patched" key byte (initialised to &FF), at R_DISC2's entry and at
  R_DISCROWS' `.plain`: the pattern r_dbm already uses with r_sbbdb.
- **Estimate:** about 110 (high): 26 STA + 2 LDA. **Memory:** +20. **Risk:** low.
- **Verify:** test_raster.py `disc2` and the sun scenes, make verify, mfbcmp.

**D6. rs_put: only a row's first strip sets r_wmin.**
- **CPC:** bc26b04, 6eac78f.
- **Master:** raster_disc 547-552. Strips come left to right (its own comment), so `CPX r_wmin : BCS` only finds the
  first strip.
- **Idea:** a `STX r_wmin` patched to BIT after the first strip (through Y: A holds the colour); the rows put the
  opcode back where they now set r_wmin = &FF.
- **Estimate:** about 150 (med-low): about 37 later strips × 7, less about 26 first strips × 4. **Memory:** +5.

**D7. fcs's pair loop split by clip state.**
- **CPC:** 8848d25.
- **Master:** gfx-frame.asm 1597-1635.
- **Idea:** the half-width only falls as k rises, so use one loop per state. In the left-clamped state (8 of about 12
  pairs) a pair stores CL and computes R, with no second `LDA F_HW,Y` and three compares fewer.
- **Estimate:** about 100 (low). **Memory:** +60, bank 6.

**D8. Lay the row arrays out to cut page crossings.**
- **CPC:** 10fb0e7, cc73748, bd98ae8.
- **Master:**
  - R_DIRTYL0/L1 (low byte &F5) cross a page for rows ≥ 11, so most `r_dl,X` reads pay +1 (about 67 a frame in r_dmb).
  - R_NDX0 crosses for rows ≥ 72, R_NDX1 for rows ≥ 136.
- **Idea:** start the 4 × 192 block on a page with R_DISCL/R_DIRTYL at low bytes &00/&40, R_DISCR at &80 and R_DIRTYR
  at &C0. The 192-byte r_nfree hole (&17F8) gives the slack.
- **Estimate:** 50-100 (low). **Memory:** 0. **Risk:** med (workspace asserts; f_sight2's R_DIRTYR page rule).

**D9. Disc colour by row parity from an 8-byte table.**
- **CPC:** 5175ac0 (szcol).
- **Master:** r_dp2 1092-1096, 1170-1173, 1201-1204.
- **Idea:** `LDX RZ_PA : LDA tab,X` instead of `TXA : AND #1 : TAX : LDA R_DCE,X`, rebuilt when R_DCE/R_DCO change
  and around r_dpb's swap.
- **Estimate:** about 57 (low). **Memory:** +8, plus about 15.

### 2.3 Stardust and stars (STARS1/STL1 in elite-source.asm, 12.8k; R_STARPLOT/R_STARERASE in gfx-raster.asm, ~4.3k)

Profile (per iteration): STL1 runs about 20 stars. The divide cache misses 1.77 times (91% hits); stl_dvs divides 1.1
times. The renderer plots about 21 records in one frame, and erases about 13.5 store records and 4.7 read-modify
records.

**S1. An offset-symmetric quarter-square table for STL1's five in-line multiplies.**
- **CPC:** 91e8fb2 (mzTL), 90b94df.
- **Master:** the MLU copies (elite-source.asm 14332-14347 and 14389-14404); MLSA 14459-14520; MLS2A 14619-14674;
  MLSB 14745-14881; mlq9/mlr9/mlqr 14232, 14555, 15098-15110.
- **Table:** a private page pair SQL/SQH holding QS(|i−64|) for i = 0..255.
- **Multiplies:**
  - Each multiply reads SQ(64+k),X − SQ(64−k),X with X = m = |A| ≤ 127. k = q ≤ 63 for MLU3 (indices 1..254); k = b
    ≤ 31 for the MULTS copies.
  - Every index stays in one page: no page crossings, and no `CPX Q`/`CPX #b` + BCC test.
  - The slow paths go: mlq9/mlr9 → mlqr → MU11 (10.1/iter at about 68 cycles, against 21); mlar/mlcr/mlbr → JSR
    MULTS (5.4/iter at about 100, against 20).
  - The fast paths need a SEC: C before them comes from unrelated arithmetic.
- **Patching:** stl_pat and the q patching (14287-14296) write the low bytes 64+k and 64−k (the high byte is fixed).
- **Zero tests:** keep the BEQ mlaz/mlcz/mlbz tests. A −0 argument must stay positive, as MU6 makes it.
- **stl_dvs (DELTA ≥ z_hi, 1.1/iter) always gives q ≥ 64,** so the table cannot cover it. Give it its own copy of the
  y-MLU / add / x-MLU / add section using MU11/mlqr, rejoining at `EOR ALP2+1`.
- **Estimate:** about 1,150 (med). 3 cycles × 40 executions plus 47 × 10.1; 2 × 54.5 plus about 85 × 5.4.
- **Memory:** +512 bytes for the tables, −50 for the slow paths, +70 for the rare-path copy. The pages must be visible
  with bank 4 paged: HAZEL (1,223 free) is the natural home. QSL at &7000 cannot simply grow downwards (the screen is
  below it).
- **Risk:** med.
- **Verify:** an exhaustive sweep of q in 1..63, b in 0..31 and A in 0..255 against MU11/MULTS; test_stars.py
  (STARS1 between two builds); make verify; mbench --pin.

**S2. Skip MLSB when the pitch product's high byte is 0.**
- **CPC:** 91e8fb2 (mz_t/_thr, mz6k).
- **Master:** MLSB 14745 to stld 14825; stl_pat.
- **Condition:** |A|·b < 256, i.e. |A| < ceil(256/b). stl_pat patches the threshold into a `CMP #thr` after MLSB's
  `AND #&7F` (thr = 255 for b ≤ 2).
- **Skip path:** store R → SXL,Y and S → SX,Y. If S = &80 and R = 0, store SX = 0 instead: the existing code turns −0
  into +0 through ADD/MU8's tie, and the CPC's mz6k does the same.
- **Estimate:** 250-350 (low-med). About 69 cycles against about 25 on a skipped star, minus 4 on the others; the
  skipped fraction is about 0.45 (mlbr's 0.8/iter implies an average b of about 5). Measure BET1's distribution
  first.
- **Audit:** Q, T and P are no longer written on the skip path (all in the loose mask's exclusions; Q see 5.5).
- **Memory:** +30.

**S3. The YY − BETA*256 add specialised per frame.**
- **CPC:** b1838f9, f91ca77, 51c2bb5.
- **Master:** stld/stpa/stps (14825-14938); MU8K 8944-8981.
- **Idea:** STARS1 patches −BETA's sign and magnitude in as immediates.
  - Same signs (10.9/iter): `LDX R : LDA S : CLC : ADC #|BETA| : ORA #sgn` instead of `STZ P`..stpa.
  - Opposite signs (9.1/iter): MU8K in line with P = 0 known, so X = R and there is no `SEC : SBC P`.
  - BETA = ±0: patch a zero test instead. The result is YY, except that |YY| = 0 takes the term's sign (MU8's tie).
- **Estimate:** about 400 (med): about 20 cycles × 10.9 + about 25 × 9.1.
- **Audit:** P, T and T1 stop being written. **Memory:** +60.

**S4. MU8 in line in MLSA and MLS2A.**
- **Master:** `JSR MU8` at 14503 and 14658 (MU8 at 22628).
- **Idea:** a straight copy of MU8's body; the JSR, RTS and `BRA mlaj`/`mlcj` go.
- **Estimate:** about 280 (high): about 15 cycles × 18.6 calls. **Memory:** +70 (main RAM is full: do S7 first, or
  place STL1's growth with care). **Risk:** low. Overlaps S1 only in placement.

**S5. Split stars plotted in R_STARPLOT's fast path.**
- **CPC:** 72bacc6, 431a6fc (stqs2).
- **Master:** gfx-raster.asm 1401-1404 (`BEQ slow`) → slow/r_strow 1349-1590.
- **Today:** a size-2 star with x AND 3 = 3 has `r_lm AND r_rm+1` = 0, so it goes through r_strow: about 260 cycles,
  about 4 a frame.
- **New fast path:**
  - Byte A takes mask &11, set only if it is all black.
  - Byte B is the address + 8 (with carry into the high byte, matching the r_xo / `CPX #&80` layout), takes mask &88,
    set only if all black.
  - Each byte gets a one-byte store record (bit 7). Still ≤ 2 records a star, so under 48.
  - Type-3 split stars stay on the slow path.
- **Estimate:** about 400 (med): about 100-130 a split star, less about 8 in the erase.
- **Memory:** +45 (bank 5 shared). **Risk:** med. **Verify:** mfbcmp --frames, test_raster.py stars.

**S6. No clip tests in R_STARPLOT for records known to be inside the window.**
- **CPC:** c6113da, 1f71a91, b896cc5, 2bc7327.
- **Master:** gfx-raster.asm 1384-1393; STL1's record tail 14987-15047; KILL1 15068-15086; H_STAR gfx-hooks.asm
  101-113.
- **Why it works:** STL1's own records are inside: R_SY is 1..191 (stm2) and R_SX 9..247 (after the |x| < 120 kill
  test). Every space frame's window is 2/253/1/191 (gfx-frame.asm 719-726), and R_STARPLOT's only callers (ff_stars,
  f_slot) run in that frame.
- **Use a per-record flag, not the CPC's global one** (whose skipped-frame, side-view and GFORCE caveats came from
  being global): bit 7 of R_SS means "clip me".
  - H_STAR always sets it (`LDA #&82`/`#&83`: side views, FLIP, nWq).
  - STL1's KILL1 path sets it when R_SX is outside 2..252: only respawned stars (always type 2, since z ≥ 144), whose
    |x| can reach 127. KILL1 needs its own copy of the record tail, so the main path pays nothing.
- **R_STARPLOT:** `LDA R_SS,X : BEQ snext : BMI slowm` (slowm does `AND #&7F` before `STA RZ_TA`), then no CPX/CPY
  tests. Keep `CPY R_CB` for a size-3 star's second row (y = 191 is possible).
- **Audit:** every R_SS reader. f_slot saves and restores the whole value; r_strow reads RZ_TA; F_INIT/f_direct0 clear
  it. Add an ASSERT, or a per-frame check that the window contains [2,253]×[1,191].
- **Estimate:** about 270 (med): 17 cycles × about 16 stars. **Memory:** +50.

**S7. Remove STL1's dead non-record-mode machinery.**
- **CPC:** dfbeb79, 3c30c17; NOTES "Stardust tail removed".
- **Master:** 14143-14147, 14305, 14941, 14987, stle9/stlm9.
- **Why it is dead:** STARS is reached only from MA66 with QQ11 = 0 (11626-11633), and GFORCE is non-zero only
  inside HFS1 (21027-21056).
- **What goes:**
  - `JSR pxpat` and `LDA hstp : STA stle : STA stlm` (14143-14147). Other passes call pxpat themselves.
  - The `BIT #imm` at stle and stlm.
  - `STA ZZ` at 14305: ZZ is rewritten at 14971 or in KILL1 for every star, so its final value is identical.
  - stle9 and stlm9.
- **Estimate:** about 190 (high). **Memory:** −25 bytes (main RAM). **Risk:** low.

**S8. Two 256-byte tables for the kill, off-screen and screen-coordinate work.**
- **CPC:** da0cdfa, e063540, 91e8fb2 (mzXS/mzYS).
- **Master:** 14952-15047.
- **Tables:**
  - YS[y_hi]: screen y (1..191), &FE for off-screen, or &FF for kill. Kill test: `LDX`/`LDA YS,X`/`CMP #&FF`; after
    the z test, reload and `CMP #&FE : BCS stmo`.
  - XS[x_hi]: screen x, or 0 for kill.
- **Respawned stars** skip the kill tests, so in S6's KILL1 copy both &FE and &FF mean off-screen; that copy keeps the
  old x conversion (XS gives 0 for |x| ≥ 120).
- **Estimate:** about 300 (low-med): about 11 cycles a star for y and 7 for x. **Memory:** +512 (HAZEL, competing
  with S1). **Audit:** T and Y1.

**S9. R_STARERASE: store records in a list of their own.**
- **CPC:** 045063b, 79e05f0, d5c4093.
- **Master:** gfx-raster.asm 1301-1336; record writes 1418-1427 and 1549-1590.
- **Simple version:** store records erased by a self-modified `STZ abs` and a counted-down `DEX : BNE`: about 25
  cycles against about 34, about 120/iter.
- **Larger version** (an extrapolation of 79e05f0, not something the CPC did): the plot writes `STZ abs` operands
  into a per-buffer code list that the erase JSRs to, at 4 cycles a record. The plot pays about +5 a record. About 340
  net, about +300 bytes (outside &3000-&7FFF).
- **Risk:** med.

**S10. Roll steps: same-sign add for a negative argument without the general ADD.**
- **CPC:** 570fccb.
- **Master:** mln/mla6 14560-14583; mlcn/mlc6 14697-14715.
- **Idea:** with a negative argument and S negative: `STA T1 : CLC : LDA R : ADC P : TAX : LDA S : ADC T1 : ORA
  #&80`, which equals the general ADD's result modulo 128.
- **Estimate:** about 70 (med). **Memory:** +20.

**S11. KILL1's three DORNDs in line.**
- **CPC:** 88e9f9b. **Master:** 15068-15080.
- **Estimate:** about 65 (1.85 kills × 3 × 12). Optionally cache stl_dvs's result by z_hi for z_hi ≤ DELTA (23c4540):
  ≤ 100, hit rate unknown.

### 2.4 Game logic, maths, dashboard and lighting (elite-source.asm, gfx-light*.asm)

Bank 4 has 156 bytes free. Do the dead-code commits of section 2.6 first.

**G1. Dashboard: skip a bar whose raw source byte is unchanged.**
- **CPC:** 4189925, d91972d, cce345c, 81b1ee4 (-118 CPC NOPs), 85c4424 (markers and energy banks cached); NOTES
  "Warm flight code for size" round 3.
- **Master:** DIALS (elite-source.asm 8330-8560), DIL 8633-8685, DIL2 8706-8754, PZW 8581-8611, the ADDK calls at
  8355-8364 and 8385-8389.
- **Today:** the dashboard costs about 1,950/iter (DIALS 792, DIL 630, DIL2 142, DSEG 206, PZW 68, DILI 44, two ADDKs
  about 70). DIL finds all 11 bars unchanged nearly every iteration (its `BEQ dil9` = 11/iter).
- **Idea:**
  - Work out the flash state (MCNT AND 8 AND FLH) once an iteration. When it differs from last time, force a full
    pass by making every cache miss.
  - For each bar, cache the raw source byte: DELTA, ENERGY, FSH, ASH, QQ14, CABTMP, GNTMP, ALTIT, and the pairs
    (ALP1, ALP2) and (BET1, BETA) for the markers. `LDA src : CMP cache : BEQ next`; on a miss, store the cache and
    run the existing path.
  - Set SC absolutely per bar instead of chaining `INC SC+1` (skipped bars no longer advance it).
  - TSB/TRB of ACCCON only around an actual draw. DOT does its own.
  - Drop the two ADDK calls and the energy banks' XX15/Q/P leftovers. The CPC found SC, K, T1, R, S, T, Q and XX15
    written before read by COMPAS, TT17 and M% (51_b4dials.py's header). Q needs the policy of 5.5.
- **Why it is exact:** with the same source and the same flash state DIL would see the same length and colour and
  draw nothing. DILQ/DILC are set only at load, and the source caches share that lifecycle: clear them wherever
  DILQ/DILC are cleared, and on any dashboard redraw.
- **Estimate:** 1,300-1,550 (med-high). The fast path is about 150; DSEG stays for about 0.5 marker redraws/iter.
- **Memory:** about +40 net, bank 4. **Risk:** med.
- **Verify:** make verify; mfbcmp --frames (dashboard pixels); mbench --pin; profile.

**G2. MVS4: one MAD+MULT1 body with the rates patched in.**
- **CPC:** f01f5ef, 5394992, a6f9ba2 (czv4/czmad in 50_b4.py).
- **Master:** MVS4 48522-48619; MAD 22606-22752; MULT1 22429-22495.
- **Today:** MVS4+MAD+MULT1 = 5,453 cycles/iter over about 30 MADs, about 181 each.
- **Idea:**
  - Patch |ALPHA|, |BETA| and their signs into immediates once an iteration, after M% sets ALPHA/BETA (`EOR #qs`,
    `ADC #q`, `SBC #q`). That removes, per MAD:
    - `LDX Q : BEQ : CPX #&80 : BEQ`;
    - MULT1's `LDA Q : AND : BEQ : DEC : STA T1`;
    - the inner JSR/RTS;
    - `LDX #0 : CLC`.
  - Inline MU8/add1 exactly, including the |S R| = |A P| case.
  - Keep the vector index in a ZP byte or PHX (QS needs both X and Y).
  - Do the three vectors' alpha MADs, then the beta MADs, in one call.
  - Keep the Master's per-half zero tests, with the −0 nuance.
  - **Keep `STA Q`** (5.5).
- **Estimate:** 1,000-1,100 (med): about 35 a MAD × 30, plus about 100 from merging the three MVS4 calls.
- **Memory:** about +145 (bank 4, or main RAM if it fits). **Risk:** med. Orientation is compared state, so the gate is
  a strong check.
- **Verify:** make verify, mbench --pin, profile.

**G3. lv_mul by quarter squares.**
- **CPC:** 52_b4light.py's header ("two quarter-square products"), 5354907, cd5c94a.
- **Master:** gfx-light.asm lv_mul 334-401 (lv_rot 285-329).
- **Idea:** the 7-bit × 16-bit shift-and-add loop (lvm4-lvm5) becomes m×|v|hi + hi(m×|v|lo) from QSL/QSH, with the same
  truncation towards zero. Use lv_* workspace, not P/Q: L_SUN runs inside G_FRAME. Optionally patch |ALPHA|/|BETA| in
  once per lv_rot.
- **Estimate:** 500-600 (med-high). lv_mul about 1,045/iter over 3.6 calls, about 290 each; a QS version about
  110-120.
- **Memory:** about neutral (bank 4's L_SUN area). **Risk:** low.
- **Verify:** mfbcmp --frames (face colours come from LLT; the gate does not compare LV); test_lrec.py; mlight.mjs +
  lightcheck.py.

**G4. NORM's square root by table.**
- **CPC:** 5131ed2; 50_b4.py `_dzlk` (dzSQT = pis_t).
- **Master:** NORM 41252-41300; LL5 43041-43108. All of LL5's time is NORM's: 1.5 calls/iter at about 390 each.
- **Idea:**
  - Shift (R Q) left two bits at a time until R ≥ 64, counting k.
  - g = floor(sqrt(256·R)) from a 192-byte table: the values of pis_t in bank 7, which NORM cannot see.
  - If g < 255 and (g+1)² ≤ N, add one. (g+1)² is QS(2g+2) from QSL/QSH+256.
  - The result is g >> k. The reviewer checked this exhaustively against isqrt for every N < 65536.
  - Keep LL5 for its rare callers. **Q must still be stored**: DOCKIT reads Q after TA2 falls into NORM (CPC fix
    265cad6).
- **Estimate:** 450-500 (med): about 60 a call against 390.
- **Memory:** a 192-byte table in HAZEL, about +45 code in bank 4. **Risk:** low-med.
- **Verify:** make verify (the compass and TIDY results are state).

**G5. SCAN: deferred erase, so an unchanged blip skips both XORs.**
- **CPC:** a349711, 94d2c12, 92d1cac (50_b4.py czscan_e/czscan_d). The Master has COMPAS's version (cpdot), not
  SCAN's.
- **Master:** SCAN 3531-3696; MVEIT's SCAN calls at 47779 (MV30) and 48317 (MV5); MVD1 48320.
- **Idea:**
  - The MV30 SCAN only records the blip's parameters: the valid flag, dX1, Y1, Y2 and the class.
  - The MV5 SCAN computes the new blip. If it is identical, it skips both XORs and produces only the leftovers the
    Master keeps (Y, C, A = 9, SC).
  - Otherwise it draws the old blip, then the new one.
  - MVD1 (bit 7 or 5 of byte 31 set) draws the pending old blip.
- **Audit:** every MVEIT exit for TYPE ≥ 0 must go through MV5 or MVD1, and the other SCAN callers (10794, 17768,
  32374, outside MVEIT) must still pair correctly.
- **Estimate:** 300-450 (med-low): 1.5 blip draws/iter at about 450 each (SCAN 565 + ddot 244); assumes about 70% of
  blips unchanged, which was not measured.
- **Memory:** +60, bank 4. **Risk:** med.
- **Verify:** mfbcmp --frames (scanner pixels), make verify.

**G6. SPS2's DVID4 by 20 as a 64-byte table.**
- **CPC:** 0f4eb31, 717ddfc.
- **Master:** SPS2 32611-32639 (`JSR DVID4` at 32625).
- **Idea:** `AND #&7F : LSR A : TAX : LDX tab,X`, where tab[i] = floor(2i/10). This equals 2|A| DIV 20 for every |A| <
  128 (checked exhaustively).
- **Audit:** Q, R, P and widget go unwritten; audit COMPAS/SP2 and their callers (and 5.5).
- **Estimate:** about 300 (med-high): 2 calls/iter at about 165 against about 12.
- **Memory:** +64 table (HAZEL), −6 code. **Risk:** low.

**G7. MALW copies back only what MVEIT can change, for the planet and the sun.**
- **CPC:** 38b4024, checked against ac16ec3 with K% compared.
- **Master:** MALW 11717-11735.
- **Idea:** reorder the unrolled copy into entry blocks [27, 28, 32-36], [9-26], [29-31], [0-8].
  - A ship enters at the top.
  - The planet (TYPE < 0, bit 0 clear) enters at [9-26].
  - The sun enters at [0-8], or at [9-26] when TIDY ran this iteration ((MCNT EOR XSAV) AND 15 = 0).
  - INWK+31 AND &A0 ≠ 0 takes the full copy.
- **Why:** between MALC and MALW only MVEIT runs for TYPE < 0 (the BOMB test skips them). MV40/MV45 write +0..8, MVS5
  +9..26, +29/30, and MV5 +31.
- **Estimate:** about 240 (high). **Memory:** +25 (main RAM: tight; S7 frees some). **Risk:** low.

**G8. MV45: z −= DELTA in line.**
- **CPC:** aea537e, d1aa3a0.
- **Master:** MV45 48146-48157; MVT1 48377-48484.
- **Idea:** in line before the JSR:
  - z_sign bit 7 clear: `LDA INWK+6 : SEC : SBC DELTA : STA INWK+6 : BCS done`.
  - z_sign bit 7 set: `CLC : ADC DELTA ... BCC done`.
  - A carry or borrow (about DELTA/256 of calls) goes to a tail that continues MVT1's MV10/add chain on z_hi and
    z_sign. This is exactly MVT1 with (A R) = (&80, DELTA).
- **Audit:** R, S and T stop being written; check their readers.
- **Estimate:** about 200 (med): 3.55 calls/iter at about 85, against about 20. **Memory:** +30.

**G9. ZEKTRAN unrolled** (the Master's own opportunity, not a CPC change).
- **Master:** ZEKTRAN 49934-49955.
- **Idea:** 17 × `STZ JSTY+i`, then `LDA #0 : LDX #0` (exit A = X = 0, Z set, as now).
- **Estimate:** about 105 (high): 162/iter now, about 57 unrolled. **Memory:** +26, bank 4.

**G10. MA26: one test of QQ11 OR VIEW, and HITCH's z_sign exit in line.**
- **CPC:** ec2d687, 0befd9f, 3b7dd20.
- **Master:** MA26 10798-10805; PLUT 49004-49013; HITCH 20286-20293.
- **Idea:** `LDA QQ11 : ORA VIEW : BNE` (the slow path keeps `JSR PLUT`). Then `LDA INWK+8 : BNE MA8` before
  `JSR HITCH`; MA8 does not read C.
- **Estimate:** 90-100 (high): about 3.5 objects/iter. **Memory:** +8, main RAM.

**G11. MV40: skip MULT3 and MVT3 when |ALPHA| or |BETA| is 0.**
- **CPC:** 665e830, 541a89a.
- **Master:** MV40 48753-48985; MVT3 16123-16199.
- **Idea:** MVT3 with a +0 product returns the coordinate exactly (checked on the Master's MVT3), so load K(3 2 1) from
  the coordinate instead.
- **Estimate:** 60-80 (med): MULT3's `BEQ MU5` is taken about 0.9/iter. **Memory:** +20.

**G12. Flight keys: one OR over the eleven key flags.**
- **CPC:** 64cb658.
- **Master:** M% 9984-10148.
- **Idea:** `LDA KY1 : ORA KY2 : ORA KY12 ... KY20 : BEQ MA68` ahead of the eleven tests. Do not derive it from
  FILLKL's fkn: the harness writes the key logger directly.
- **Estimate:** 40-50 (med): the tests cost about 87 with no key down; the OR about 38; pressed iterations pay +36.
- **Memory:** +26, main RAM (tight: optional).

**G13. MALC: INF from malct for slots 0-5.**
- **CPC:** 8ffce08.
- **Master:** MALC 11757-11767.
- **Idea:** `LDY malct,X : BMI slow : STY INF : LDA #>K% : STA INF+1`. LO(K%) = 0 is asserted at 11788.
- **Estimate:** about 40 (high). **Memory:** +2.

**G14. MA15: no `STA (INF),Y` of INWK+35 after LL9.**
- **CPC:** f0d1345.
- **Master:** 10940-10942; the laser path 10859-10903.
- **Idea:** after MALW only the laser-hit path changes INWK+35, so store it there.
- **Estimate:** about 35 (high). **Memory:** 0.

**G15. MVS5: one sign decision per call.**
- **CPC:** df64528.
- **Master:** MVS5 16348-16535.
- **Idea:** t = (x EOR y EOR RAT2) AND &80 decides that one half is an add and the other a magnitude subtract. That
  drops the second half's `LDA T1 : EOR S : BMI`.
- **Estimate:** about 60 (low-med). **Memory:** +40, main RAM.

**G16. MVS5's leftovers: drop `STX Q` (16350) and the K/K+1 copies in mvs5q/mvs5w.**
- **CPC:** 74505a9, e42a7d2, 717ddfc.
- **Idea:** keep K on mvs5a (mvs5x/mvs5r read it).
- **Estimate:** about 50 (med). **Do this only after settling 5.5:** Q is read by the altitude check.

**G17. MVEIT position rotation: skip MVT6 when the rate is 0** (MLTU2 already returns 0).
- **CPC:** 6db2697, 269ac58.
- **Master:** MVEIT 47924-48108.
- **Idea:** rebuild the sign byte as ALP2+1 EOR INWK+2 (or the BET2 form). MVT6 returns A unchanged: the quirk the CPC
  reproduced in czrot0/czrot2.
- **Estimate:** about 40 (med). **Memory:** +30. **Risk:** med (the quirk).

**G18. IRQ1: no ADC read when the joystick is not configured** (the Master's own opportunity).
- **Master:** IRQ1 2919-2936.
- **Idea:** `LDA JSTK : BEQ jvec` before 2919.
- **Caveat:** the frame-layer reviewer judged this low confidence: JOPOS might differ in the compared state. Check that
  JOPOS is in the gate's excluded bytes (6-harness/README says the interrupt's JOPOS is left out) before relying on it.
- **Estimate:** about 100 (med): about 3 timer IRQs/iter × about 35. **Memory:** +5, low RAM.

**G19. Small items, each under 30 cycles/iter:**
- DVID3B2 normalising two bits a step (7eb6dea, 23211-23223).
- TIS2 with Q patched into CMP#/SBC# once per NORM (1609f48).
- LL57S left shifts for shift counts 5-8 (51fd77c, 45876-45888).
- Log Q once per vertex (79dfaaf). The gate projects only about 1 vertex/iter.

### 2.5 Frame layer, polygons, text and glue (gfx-frame.asm and friends; ~9.4k including ff2's 1.0k flip wait)

**F1. f_sight2: settle a bit-7 hit in line, with no f_sgs or f_wcov.**
- **CPC:** 3d68aa4, 45b279a, 3faf003, d831231 (current form: 60_frame.py 1814-1990).
- **Master:** gfx-frame.asm 3014-3047 (f_sight2), 2989-3012 (f_wcov); gfx-frame_cold.asm 457-484 (f_sgs, dead after).
- **Today:** the fsg2 pair-OR loop finds bit 7 in R_WR or DIRTYR about 5.1 times an iteration. Nearly every hit is a
  false alarm (the span lies wholly right of x = 128), and each costs about 125 cycles (f_sgs plus two JSR f_wcov).
- **Idea:** replace `.fsgs JMP f_sgs` with inline code. For row r = 76+Y, then r = 75+Y (skip row 117 when Y = 41):
  - `LDA R_WR+r,Y : BPL a : LDA R_WL+r,Y : CMP #SGX+1 : BCC fsg3`;
  - `a: LDA DR+r,Y : BPL b : LDA DL+r,Y : CMP #SGX+1 : BCC fsg3`;
  - `b:` the other row, then back to fsg8.
  - This is f_wcov's test with A = X = 128 (covered ⇔ WR ≥ 128 and WL ≤ 128).
  - The DIRTYR/DIRTYL bases are high-byte patched: add the DL patch beside fsg_or's two.
- **Estimate:** about 450 (high on frequency, med per hit). Today f_sgs is 243 and about 400 of f_wcov's 444 (11
  calls/iter, 10 from f_sgs); afterwards 5.1 × about 35.
- **Memory:** +40 bank 6, −40 frame_cold. **Risk:** low. The fz_t/fz_u leftovers are FZ scratch the keep restores.
- **Verify:** make verify; mfbcmp --frames; profile.

**F2. f_text2: a fast path for the usual single unchanged row.**
- **CPC:** 155d92d (the CPC also excluded row 9, a CPC-only page matter). The CPC's 48b8d71 skip is already in the
  Master (`LDA f_wr : BEQ ft2x`).
- **Master:** gfx-frame.asm 2710-2812 (ft22..ft24 cost 201 cycles/iter; f_rowptr 45).
- **Case:** f_tlo = f_thi = r, F_TMR[r] ≠ 0, F_TCH[r] AND f_tbit = 0, and (in 90% of frames) f_wr ends at 0.
- **Fast path:**
  - OR R_WR+8r..+7 and this buffer's R_DIRTYR+8r..+7 straight: 16 × `ORA abs,Y`, two copies of the DIRTY ORs selected
    by F_BACK, so nothing needs patching.
  - If the result is 0: `STX fz_i : STX f_thn : LDA f_tany : AND f_obit : STA f_tany : RTS`. That is everything the
    general path would leave (f_tlo and f_thi stay r, r).
  - Otherwise fall into the general walk.
- **Estimate:** about 170 (med-high): about 340 → 140 cycles on 90% of frames; the other 10% pay about 70.
- **Memory:** +90, bank 6. **Risk:** low.

**F3. Shrink F_FRAME's zero-page keep.**
- **CPC:** 2628812, 863f053; the raster R6 census (60_frame.py 1604-1608); 5b4d778 (K3/K4 put back).
- **Master:** gfx-frame.asm 696-710 (keep) and 776-785 (restore); f_zsv at elite-gfx.asm 218.
- **Drop:** the 14 bytes the CPC's censuses found dead once the frame returns: &0A/&0B (SC/SCH), &0C-&0E (P..P+2), &11
  (COL), &16-&1D (K3+2..K3+9).
- **Keep:**
  - &14/&15 and &22/&23: SHPPT reads K3+1 and K4 after PROJ's overflow exit (5b4d778; section 5.4).
  - &D8/&D9: the Master frame writes fz_v3 (FZ+6) in f_glyph, unlike the CPC (5c197a0).
- **Estimate:** about 196 (high): 14 bytes × (3+4+4+3).
- **Memory:** −140 bytes, bank 6.
- **Risk:** med. Both CPC censuses missed a rare path (K3/K4). Audit every game read of each byte reachable from
  hframe's return (TT100 → MLOOP, DEATH's two M% calls, LL9F's jump) before its first write, including PROJ/SHPPT-style
  "read on an exit that did not write". Make a test build that poisons the dropped bytes at ff_stars9, run the gate and
  the session replays, and make sure nothing differs.

**F4. f_sight2 skips whole parts of its scan by the rasteriser's row bounds (on top of F1).**
- **CPC:** bfd5118, b185bc7, 025b21d.
- **(i)** R_WR rows outside the blocks (R_PRWT AND &F8)..(R_PRWB OR 7) are 0 (r_wclear relies on it). So R_PRWB < 72
  means no R_WR test is needed for rows 76-116.
- **(ii)** Skip the DIRTYR scan when rows 76..116 miss R_PRDYT[b]..R_PRDYB[b], **only while no stale extent can be
  there** (section 5.2). Use the CPC's guard: a per-buffer byte equal to F_DCOL[b] when a full DIRTY scan last found
  nothing reaching x = 128; set it to &FF when F_DCOL[b] changes, when the sights are off, or when the redraw path runs.
- **Master snag:** R_PRWT/R_PRWB/R_PRDYT/R_PRDYB live in bank 5 (gfx-raster_lcold.asm 107-114), which bank 6 cannot
  see. Move those 6 bytes to a common area first.
- **Estimate:** (ii) about 170 (low-med); (i) up to about 350 more when R_PRWB < 72 (its frequency on the Master is
  unknown).
- **Memory:** +50 bank 6; 6 bytes moved. **Risk:** med.

**F5. F_FRAME skips empty calls.**
- **CPC:** 686d7c7 (17-30 CPC NOPs per empty call), e43453f.
- **Master:** gfx-frame.asm 751-757.
- **Idea:** `LDA F_NSHIP : BEQ` round `JSR f_ships` (F_NSHIP = 0 in 90% of frames); likewise F_NDOT round f_dots, GLASV
  round f_lasers, `BIT KMODE` round T_KCOMMIT, and f_sec round f_disc2. Leave ff_lin (f_lines) alone: it is
  F_HANGAR's patch slot.
- **Audit:** the fz_i and X left by the skipped routines are unread; k_commit takes no X.
- **Estimate:** about 70 (high). **Memory:** +20, bank 6.

**F6. Trampolines: no tA reload where A is dead.**
- **CPC:** 3e0cdf8, 1db8ba0 (the banking half does not transfer).
- **Master:** gfx-tramp.asm 11-18 and the T_* entries. tback (`STA tA ... LDA tA`, 8 cycles) runs about 6 times an
  iteration, and the file's header says "nothing is returned". Also drop the entry STA/LDA tA in T_STARERASE and
  T_STARPLOT, whose targets do not read A.
- **Audit:** every T_* caller, for A or N/Z read after the return. C, X and Y are unaffected; the &F4 writes must stay.
- **Estimate:** 50-60 (med). **Memory:** −10, glue (main RAM below &3000).

**F7. Delete fast paths the general code covers (a size gain).**
- **CPC:** b63a30d, c28aa4c; NOTES "Ships, frame layer and planet files for size, round 8".
- **(1)** R_LINE's trivial accept and rl_line (gfx-raster_line.asm 66-101, 485-553): rl_gen gives the same set-up for
  in-window lines. It does not write l_x1/l_y1 and must still do rl_lpat's patching.
- **(2)** r7_go8/r7_go8s (gfx-raster_poly.asm about 590-640, and the JMPs at 918 and 1026): the 16-bit stepper gives
  the same x, since its clamps never fire in 2..254.
- **(3)** r7_esgen's k0 = 0 shortcut (abdone, about 1359-1368): mul/div with k = 0 gives q2 = r2 = 0, so kz and kneg
  give the same S and t.
- **Cost:** about 15 + 5 + small cycles/iter (R_LINE runs 0.05/iter; r7_go8 rows about 0.1/iter).
- **Gain:** about −150 / −90 / −20 bytes in **ANDY (30 free)**.
- **Risk:** med for (2): different code routes in the 8-bit path.
- **Verify:** test_raster.py (polygons, lines), mfbcmp, replays.

**F8. Low value, listed so nobody repeats the analysis:**
- Glyph lines through a page-aligned 2 × 256 nibble-doubling pair (c8583bd): about 38 cycles for +512 bytes of bank 6.
- f_ship's gather ORing the high bytes into a flag so R_POLY is entered past its `.hl` scan (403ad07, 1cd10ce): about
  40-60, but every R_PXH/R_PYH must still be zeroed for the 8-bit path (b80e247).
- L_REC's signed quarter-square page pair (dc9ac44): about 30, for 512 bytes of new tables.

### 2.6 Memory: dead code and space the Master can reclaim

These come from the post-campaign size work. They are worth doing first because the bank 4 and main RAM candidates
above need room.

| # | Item | CPC | Master | Bytes freed | Cycles | Audit |
|---|---|---|---|---|---|---|
| M1 | ARCTAN, ARS1 and the ACT table are dead | f028179 | elite-source.asm 23652-23718 (&9579-&95BD); ACT elite-data.asm 5075 | 69 bank 4, 32 HAZEL | 0 | PLS4, the only `JSR ARCTAN` (35903), is `Area: none`. Keep ARSR1's RTS (&95BE): cnt2 (23459) and LASLI2 branch to it. |
| M2 | LASLI2's own drawing is dead | c76aead | LASLI2/las (&95E8-&9628) | ~63 bank 4 | 0 | H_LAS2 drops the frame when QQ11 OR GFORCE = 0; LASLI2 returns if QQ11 ≠ 0; GFORCE is set only inside HFS1 (21027-21056), which never calls LASLI. Leave `JSR H_LAS2 : LDA QQ11 : BNE ARSR1 : RTS`. Grep that `las` has no other caller. |
| M3 | ylookup computed, not stored | 1b40281 | table elite-source.asm 3328; readers LI3 3945, LI15 4703, HL5 6028, PIXEL 6658 | ~240 net, bank 4 | +6 a call, ~0 in flight | Its value is &40 + 2×(Y DIV 8): `TYA : LSR A : LSR A : AND #&FE : ORA #&40` (PIXEL has Y in A already). All four readers overwrite C before reading it and store A only to SC+1. |
| M4 | SIGHT's tail is dead | c76aead | elite-source.asm 49230-49300 (&B9BF) | ~35 bank 4 | 0 | SIGHT is reached only from LOOK1 after TT66 with QQ11 = 0, so H_SIGHT always records and drops the frame. Dead: both TT15 calls, `LDA #10 : STA QQ19+2`, the laser-type ladder, sightcol, the COL store, QQ19+2 = 20. Keep QQ19 and QQ19+1. |
| M5 | BOMBOFF's ten-line loop | f92911e | BOMBOFF 11799 (&3603, main RAM) | ~40 **main RAM** | 0 | Runs only with QQ11 = 0 and GFORCE = 0, so H_LLINE returns at once; the loop writes only XX15 and XX12 (drawing temporaries). Replace with `LDY #10 : SEC`: BOMBON's DORND reads the carry, and the loop exits with Y = 10, C and Z set. Run an energy-bomb scene and compare RAND. |
| M6 | DOVDU19 and VNT3 | 2e3e262 | elite-source.asm 3113-3126; callers 18132, 25074, 25804, 27254, 39296, 49189 | ~6 low pass, 3 bank 4, ~15 bank 7 | −12 a call | The source says nothing reads them; VNT3 is in no compared region. Keep each `LDA #n` whose A is read afterwards (LOOK1 needs A = 0 for TT66). |
| M7 | TT224's repeated gnum set-up | c6d6c0e | just before TT223K (~26312) | 8 bank 7 | 0 | Commented in the source as having no effect. |
| M8 | One shared empty detail list (11 FC_Sn_D lists are `EQUB 0,0`) | ce8d7b0 | gfx-faces.asm via faces.py | 20 bank 6 | 0 | Generator change. |
| M9 | Pirate and hermit face lists shared with their originals (S24/S11, S26/S12, S15/S7) | 1ab7aca, ce09b46 | gfx-faces.asm; f_ship's face loop | ~250 bank 6 | +1-2 | The hue ramps differ, so a per-type table of first bytes is needed. Low priority (bank 6 has room). test_ll9.py, mfbcmp. |
| M10 | Code that runs only with ACCCON X = 1 into shadow &3000-&308F, &3100-&3FFF, &7E00-&7FFF | 7cb4945, 0827fc2 (in spirit) | memory-map.md rule 1 and line 337; elite-layout.asm | up to ~3.9K of bank 4 | 0 | **Speculative, the biggest prize.** Candidates: the X = 1 blocks at bank 4 &8000-&90FF (SCAN/DOT/ddot/bulbs/MSBAR/DIALS and their tables, LOIN, HLOIN, PIX1/PIXEL, TTX66, CLYNS, ylookup). The log tables and ADDK stay (flight code reads them with X = 0). Every entry must already have X = 1 set by its caller. Prove it with a harness trap on any fetch from &3000-&3FFF while X = 0, over the gate and soaks. A design change, not a back-port: decide with the Master's owner. |
| M11 | Huffman-coded text tokens (TKN1 2,887 B in bank 7, RUTOK 644 B in HAZEL) | 56ace21, 094bbda; NOTES "Text tokens compressed" | DETOK/DETOK3 (cold) | net ~500-650 across bank 7 and HAZEL | 0 in flight; docked text about +65% | Not recommended now: both regions have about 1.2K free. Hold it in reserve. A one-byte-per-four-tokens group index alone (+70 B) is a cheap DETOK speed-up for docked screens. |

On census-dead stores generally: most of the CPC's census targets were its own emulated leftovers. The real 6502 ones
cost almost nothing on the Master (for example MLS1's `STX P` at 21728, and LL5's `STZ S` at 43057). F3 (the frame keep)
is the census result that pays.

## 3. The sequence of commits

One idea per commit, highest value and lowest risk first, with prerequisites before the ideas that need them.

### 3.1 Every commit

- Build with `make`.
- `make verify`: the game state against SNG47 at all 10,000 iterations in loose mode, the dock/launch/save/view/pose
  regressions and the sun patch's proofs. About 10 minutes, 5 with the reference cached.
- `node 6-harness/profile.mjs` on the commit and its parent: the cycles per flight iteration and the bytes, as
  speedups.md's "The CPC port's findings" table records them.
- Note the region's free bytes from the build output.

### 3.2 Extra checks, by kind of change

- **Anything that draws (renderer, dashboard, scanner, sights, lighting):**
  - `mfbcmp.mjs --frames` on the parent and the commit, then `--cmp`: every frame of the gate's run must hash the
    same, unless the change is meant to be visible (B1, B2).
  - `test_raster.py` (the `--quick` run is in the gate; run the full one for the disc layer and the circle engine).
  - `test_stars.py` for STL1.
  - `test_ll9.py` for LL9.
  - `test_lrec.py` and `mlight.mjs` + `2-build-files/lightcheck.py` for lighting.
  - `discmem/bench.sh` and `discmem/cmp.py` for the disc layer's posed scenes (planet above the screen, by the
    window's side, sun near the planet, crossing, growing, swapping).
- **Speed:** `mbench.mjs --pin` per scene (flight, combat, beach ball, sun, docking, zone, rear), as well as the gate's
  figure, because the gate's run is dominated by the approach phase.
- **Session replays:** the CPC's 39 coverage sessions (`/Users/ebenupton/elite_cpc_up/sessions/cov`) replay on a Master
  build with the CPC repo's `tools/replay_bbc.mjs` (it runs the Master's `mlib.mjs` against
  `$ELITE_SHARED/solid-elite-bbc-master`).
  - Point ELITE_SHARED at a root holding the modified Master checkout, replay each session on the parent and on the
    commit, and compare `bbc.snaps` and `bbc.screens` byte for byte.
  - Temporaries a change leaves differently need the session's liveness mask (`tools/livemask.mjs`, then
    `cmpagent.py` with LIVE).
  - These sessions reach sun views, in-system jumps, docking computer, missions, disc menus and the equipment screens
    that the gate's run does not.
- **Changes that leave Q differently** (G1, G2, G6, G16, S2, S3): section 5.5 first.

### 3.3 The order

**Phase 0: correctness and room (do these first)**

| Step | Change | Verify |
|---|---|---|
| 0.1 | **B1: `STZ F_DROK` at fds9 and at fd29** (section 5.1). Deliberately visible. | mfbcmp differs only on the frames after a no-disc frame or a second disc's exit; inspect them (`mfbdump.mjs` + `fbdiff.py`); the "sun" posed scene with a one-frame side view |
| 0.2 | M1 ARCTAN/ACT | make verify |
| 0.3 | M2 LASLI2's drawing | make verify (views) |
| 0.4 | M4 SIGHT's tail | make verify with view changes |
| 0.5 | M3 ylookup computed | make verify; mfbcmp on the docked/chart screens (mdocktime.mjs runs them) |
| 0.6 | M5 BOMBOFF loop | make verify; an energy-bomb scene (msunslot.mjs `events`) with RAND compared |
| 0.7 | M6, M7 | make verify |
| 0.8 | Decide the Q policy (section 5.5) and write it into the source at the altitude check. | none |

**Phase 1: high value, low risk**

| Step | Change | Est. |
|---|---|---:|
| 1.1 | D1 disc clamps | 360 |
| 1.2 | F1 f_sight2 inline hit | 450 |
| 1.3 | G7 MALW partial copy back | 240 |
| 1.4 | S7 STL1 dead machinery | 190 |
| 1.5 | G3 lv_mul by quarter squares | 550 |
| 1.6 | D5 R_SETBUF lazy | 110 |
| 1.7 | G9 ZEKTRAN unrolled | 105 |
| 1.8 | G10 MA26 tests | 95 |
| 1.9 | F5 F_FRAME empty calls | 70 |
| 1.10 | G13 MALC from malct; G14 MA15 store (two commits) | 75 |
| 1.11 | F2 f_text2 fast path | 170 |
| 1.12 | S4 MU8 in line in MLSA/MLS2A | 280 |
| 1.13 | C9 PF_HOOK save; C10 pc_a9 (two commits) | 50 |

Phase 1 total: about 2,750.

**Phase 2: high value, medium risk (each needs its audit)**

| Step | Change | Est. | Extra check |
|---|---|---:|---|
| 2.1 | G1 dashboard skip | 1,400 | mfbcmp dashboard; replays (docked → launch, damage, ECM, missiles) |
| 2.2 | G2 MVS4 patched MAD | 1,050 | make verify (orientation is state) |
| 2.3 | G4 NORM table | 475 | make verify; DOCKIT's Q (dockcomp session kc2/kc3) |
| 2.4 | G6 SPS2 table | 300 | make verify; compass in mfbcmp |
| 2.5 | C2 one-pass segment scan | 600 | test_raster.py merid/caps |
| 2.6 | C3 pm_fdiv divisor once (+C11) | 290 | test_raster.py pmath |
| 2.7 | D2 r_dmb reorder | 400 | test_raster.py disc scenes; discmem bench |
| 2.8 | S1 offset QS table (HAZEL) | 1,150 | exhaustive multiply sweep; test_stars.py |
| 2.9 | S3 BETA add per frame | 400 | test_stars.py |
| 2.10 | S6 per-record clip flag | 270 | mfbcmp; side views and the hyperspace sequence |
| 2.11 | F3 frame keep shrink | 196 | poison build; replays |
| 2.12 | G8 MV45 in line | 200 | make verify |

Phase 2 total: about 6,700.

**Phase 3: large but less certain (measure before building)**

| Step | Change | Est. | First measure |
|---|---|---:|---|
| 3.1 | C1 PC_ROWS moved rows (after B1) | 1,500-3,700 | PC_ROWS' cycles on keep calls (mscenes/scenes.py) |
| 3.2 | D3 one-colour short paths | 800-1,400 | discmem/mdprof.mjs's per-call classification |
| 3.3 | G5 SCAN deferred erase | 300-450 | the share of unchanged blips |
| 3.4 | S5 split stars fast path | 400 | split stars a frame |
| 3.5 | S2 MLSB skip | 250-350 | BET1's distribution |
| 3.6 | C4 record read in place | 400 | |
| 3.7 | D4 black r_sw (competes with D3 for the shared region) | 300 | |
| 3.8 | S8 kill/coordinate tables (competes with S1 for HAZEL) | 300 | |
| 3.9 | S9 star erase list | 120-340 | |
| 3.10 | F4 f_sight2 bounds (needs the 6 bytes moved and the guard) | 170-520 | |

Phase 3 total: about 5,000-8,000.

**Phase 4: small items, each its own commit, when there is room**

- C5, C6, C7, C8 (circle engine).
- D6, D7, D8, D9 (disc layer).
- S10, S11 (stardust).
- G11, G12, G15, G16 (after the Q policy), G17, G18, G19.
- F6 (trampolines).
- F7 (ANDY bytes back).
- M8, M9 (face lists).

## 4. What does NOT transfer, and why

By category, so a later reviewer need not redo the analysis. About 110 campaign commits fall in the first two rows
alone.

| Category | Examples (CPC commits) | Why not |
|---|---|---|
| Link, partition and far calls | kzpart, callw/farw, zfar.py, relayout; G/zd/zc/zret thunks in row 31; @J tail jumps; global F_ thunks; zacc_set/clr variants; the stock-6128 banking (48c1c0c..58074dc) | The CPC's 16K segment windows and bank configuration bytes. The Master's passes and stubs are a different, fixed design. |
| Compiler (x6z) | HL reuse across (zp),Y; CPL/SET for logic ops with a live carry; BITN; OPFIX/IMMFIX; the dead-code passes over compiled 6502 ranges | Work on the translation, not on the 6502 code. |
| Z80 registers and instructions | EX/EXX shadow-set chains, IX/IY records, DJNZ, LDI/LDIR/POP copies with interrupts off, 16-bit ADD/SBC HL arithmetic, DE:HL returns, RRCA nibble shifts, A' flags, z80flow peepholes | No 6502 equivalent, or the 6502 already does the equivalent in its own way (abs,X; patched immediates). |
| CPC screen and hardware | zxl/zrl/zrh address translation; the CPC screen layout's +&800 rows; szqx/szyp row-page tables; CRTC rupture; IM2 chaining; the native keyboard/PSG/FDC drivers; zkline's DI; the gate-array config byte; row-31 and dashboard-row holes; NOP rounding | Platform-specific. |
| Tables the 6502 cannot afford or does not need | zsm2 star masks, szilm/szirm inverted masks, szm1t, fzgt font doubling, fzl_sql signed QS pairs, gzct colour cache, dzm24 Horner multipliers, lv_ll's 256-byte table, mzqc stardust q-cache | Either 256-512 bytes for under about 50 cycles/iter on the 6502, or a Z80 workaround for something abs,X already does. |
| Unrolling for the Z80 | R_STARPLOT unrolled for 21 stars (~1.4K for ~270), the 62-pair runs, the glyph 8-line unroll | The Master is short of bytes; its rate is worse than about 5 cycles per byte. |
| Merging the "units" of MA21..MA27 | 9de09a8, 7fe3def, 146bc1a, 0d3b620, 50fc670 | They save Z80 carry saves and EX AF. On the 6502 only the JMPs between blocks go (~40 cycles), a layout matter. |
| Work superseded on the Master | the pre-rebase PC_ROWS rewrites (7135cd3, e1398a1, 1e87ae8, 4ad0b26...), old pc_circ and pm_* natives, the CPC's own versions of the "findings" | Already done differently, or rewritten by 3a903f3 and the Electron/Model B commits. |
| "Write-only" stores that the 6502 reads | 3884357 (pm_m8, pc_t, pc_tb), 31cd0f9 (pv_rc), 1b5c48f (&1D), &F4 (2e3e262, c76aead), getzp (6fd91d8), DOSCLI's copy (cdbd407) | Dead only in the CPC's register maths or platform: on the Master pm_mul8, pc_unit, PMQ and the MOS read them, and &F4 must match ROMSEL. |
| Moving frame scratch to &E4-&FC | d024494 | MOS zero page on the Master. |
| Clip window as constants | 791c475, ae00e1e, 0b8de83, 898ea3d (as constants) | The Master's rasteriser also serves direct mode and the hangar, whose windows differ. D1 takes only the part that holds on the Master (spans already inside the window). |
| Size-only Z80 tricks | the byte-code VM pilot (76bc4e4), Huffman text via screen holes, zixc/zicol inline helpers, shared-sequence subroutines | No gain on the 6502, or worse. Only the Huffman idea is listed (M11), in reserve. |
| Harness and regression tooling | regress.sh, cpca monkey, livemask, coverage reseed | Tools for the CPC. replay_bbc.mjs is reusable for verification (section 3.2). |

## 5. Latent bugs and fragilities in the Master

### 5.1 F_DROK keeps disc rows a frame has emptied (a bug, visible)

- **What:** f_discspans (gfx-frame.asm 1142-1203) reuses R_NDISCL/R for rows fdk_t..fdk_b when its key matches. Its
  comment (1134-1136) assumes "R_DISCROWS and f_disc2 write only the rows outside them". Two paths break that without
  clearing F_DROK:
  - **fds9** (1036-1042, a frame with no disc): sets R_NDT = 1 and R_NDB = 0, then `JMP T_DISCROWS`. R_DISCROWS then
    fills the buffer's whole old range with empty spans (255, 0) (gfx-raster_disc.asm 96-143).
  - **fd29 → fd22** (gfx-frame.asm 1821, 1781-1814): empties the old second disc's rows, which can overlap the kept
    rows. In the buffer's second fd29 frame, fdk_new has set F_DROK again.
- **F_DROK is cleared only by** R_POLY (gfx-raster_poly.asm 283), fdk_mv (gfx-frame.asm 1182) and F_INIT
  (gfx-finit.asm 47). That was checked in the source.
- **Result:**
  - The next frame whose key matches keeps empty rows and draws no disc. After a view change in which no polygon was
    drawn, the sun or planet is missing until the disc moves by a pixel, which for a distant sun when flying straight
    can be many frames.
  - With fd29, a band of the main disc can be missing after a second disc leaves. That case was found by reading the
    code; the sessions confirm only the fds9 case.
- **Evidence:** CPC NOTES "Regression on the new reference": session s00006 at iteration 447 ("the BBC draws no sun on
  the first front frame after a side view, and the port drew one"; the CPC changed itself to match, 1b3d6ad). Session
  s00030 at iterations 1400-1402 had rows kept empty for three frames (06a3911).
- **Origin:** the CPC's original keep ended at every view change. The rule was lost when F_DROK went back to the Master
  (4d5e721).
- **Impact:** the screen only. The gate's game state is unaffected.
- **Fix:** `STZ F_DROK` at fds9 and on the fd29 path: 6 bytes of bank 6, about 0 cycles (about 12 times in the gate).
- **Test:** mfbcmp shows differences exactly on the affected frames. Also a posed sun scene: one frame of a side view
  with no ships, then back to the front; the sun must be drawn on the first front frame.
- C1 depends on this fix.

### 5.2 f_discdirty folds dirty extents outside the dirty row range (probable bug, transient)

Medium confidence: the code path is confirmed; the artefact's length has not been traced.
- **What:** when the layer's colour changes, f_discdirty (gfx-frame.asm 1043-1068, from f_discs 1009-1013) folds the
  old disc into R_DIRTYL/R on all 192 rows. It does not widen R_PRDYT/R_PRDYB (bank 5). The plain path then splits
  lo..hi at R_PRDYA..Z (gfx-raster_disc.asm 149-180). Rows outside that range go through r_dla (963-989), which
  compares spans only and ignores the dirty extents.
- **Result:** pixels of the old layer inside the new disc can stay until that buffer's next r_dmb.
- **Evidence:** CPC 025b21d saw rows 8-10 dirty with R_PRDYT > R_PRDYB at iteration 800. CPC cf4d049 (sessions
  s00252/s00257, a rear → front switch from the planet to the sun) noted that the BBC behaves the same way. The CPC
  matched the BBC in both cases.
- **Fix:** widen the buffer's dirty row range (R_PRDYT/B to 0..191, or the old disc's rows) through the channel f_mark
  and f_text1 use, or force R_PRBMODE for that buffer. The cost falls only on colour-change frames.
- **Test:** mfbcmp --frames on a planet → sun view switch.
- Any skip based on R_PRDY* (F4 (ii)) must guard against this until it is fixed.

### 5.3 PDESC scans 256 entries (the original game's bug, carried by the Master)

- **What:** `NRU% = 0` (elite-source.asm 226) makes PDL1 (23934-23990) scan RUPLA-1..RUPLA+254, through RUGAL and into
  RUTOK's text. A byte there that matches (system, GCNT) sends PD3/DETOK3 to a token past the 26 in the table: garbage
  text or a hang, as the source's own comment says. HAZEL keeps the original order, so the same systems are affected
  as on SNG47.
- **Fix:** `NRU% = 26`. It also saves about 230 loop passes per Data on System.
- **Impact:** the game state changes only at affected systems, docked. It diverges from SNG47, so check whether the
  gate's docked phase reaches one first, and patch the reference as the port's other six patches do if it must be
  kept identical.
- **Evidence:** CPC fb57fa6/af40386, NOTES "Cold code R5".

### 5.4 SHPPT reads K3+1 and K4 that PROJ's overflow exit leaves stale (the original's quirk; a trap for F3)

- **What:** SHPPT (elite-source.asm about 42980) does `JSR PROJ : ORA K3+1`. PLS6's `CPX #4 : BCS PL6` exit (about
  36026) returns A = 0 with C set, so a far ship at a steep angle tests K3+1 and K4 left by the previous PROJ, and can
  record a dot at another object's position.
- **Why the Master matches the original:** only because F_FRAME keeps all of &06-&27. The CPC dropped K3/K4 from its
  keep by census and had to put them back (5b4d778).
- **Advice:** keep &14/&15 and &22/&23 in any keep shrink (F3). A real fix (`BCS` to the no-dot exit after
  `JSR PROJ`, 2 bytes) is a deliberate deviation from SNG47 and needs a reference patch.

### 5.5 The altitude check reads a stale Q (a gate blind spot)

- **What:** lines 11397-11409 compute ALTIT = SQRT(R·256 + Q) with Q as the last routine left it. When R = 0, Q decides
  between ALTIT = 0 (DEATH) and survival. The CPC's census saw this read in the gate (NOTES "Speed headroom": "Q (121)
  by LL5 once in 10000 iterations").
- **Why the gate cannot see it:** the harness sets Q = 0 at this call in both runs (6-harness/README, "The altitude"),
  and loose mode excludes Q. So any speed-up that changes Q's last writer before the check can change gameplay without
  the gate seeing it. The writers include MVS5's `STX Q`, MVS4's `STA Q`, MV40, SPS2's Q = 20, DIALS' energy-bank
  `STA Q` and NORM.
- **Policy, before G1, G2, G6, G16, S2 or S3:**
  - (a) keep every existing Q leftover exactly; or
  - (b) define Q at the check (`STZ Q` before `JSR LL5` there, matching what the harness already forces). That makes
    the game deterministic regardless of the routines before it, and turns the harness's patch into the game's own
    behaviour.
- **Recommendation:** (b). It is one instruction, and it removes a class of invisible divergences.

### 5.6 Fragile flag paths the gate may not cover

These are not bugs at ac16ec3, but they are constraints on any rewrite near them. Each was a CPC regression:
- **Carry handed into DORND** (DORND adds the incoming carry):
  - EE51's RTS into EE55 (a ship turning into an explosion; d7a11a0).
  - WPSHPS's exit carry through RES2, MJP, GTHG and Ze (a mis-jump; f12c7df).
  - TAS1 into TA64, and MA47's zero tests keeping HITCH's carry (56cfe36).
  - BOMBOFF into BOMBL2 (M5 keeps it).
- **Q after NORM:** DOCKIT reads Q after TA2 falls into NORM (265cad6). G4 must leave Q = the root.
- **Gun-vertex sentinel:** LL9's XX3 &FF,&FF marks are read by H_EE31 (c30bdfc).
- **Light vectors:** lv_defh is read through an indexed copy from lv_defl (f92dce6). The Master reads it with indexed
  loads, so it is safe, but a "dead" audit must see that read.
- **Coverage:** profile which of these paths the gate runs. For those it misses, use the CPC's sessions (section 3.2)
  with RAND compared.

### 5.7 Checked and not Master bugs

- **The stardust divide cache at DELTA = 255** (the death loop's M% wraps DELTA to 255, as the original does).
  STARS1's patch turns stlk into BRA when DELTA+1 wraps to 0 (elite-source.asm 14147-14157), and `CMP Q : BCS
  stl_dvs` (14201-14205) then always takes the uncached divide. No tag is written, and the cleared tag 0 never matches.
  The CPC's bug (cc923fa) was in its own translation.
- **R_POLY's 8-bit edge with stale R_PXH/R_PYH** (b80e247): the Master enters the 8-bit path only when every high byte
  is 0 (gfx-raster_poly.asm 294-302) and writes them all (gfx-frame.asm 2171/2175).
- **f_enter ending the planet-rows keep** (0255acd): the Master's F_DROK never did.
- **r_dmb's dirty-split** (1b3d6ad, cf4d049): the Master's r_dmb checks every row's dirty extent.
- **"mn2's POISON=1 difference is master's too"** (65fb369): "master" is the CPC's master branch; the cause was the
  CPC's livemask harness.
- **The DKS5 IRQ race, NEWBRK's stack, the TGINT and F_SR link gaps, zddf, and the three bugs of 2aef252:** CPC-only.
- **Fragility, not a bug:** STLZV at bank 4 &BF00 is right only because bank 4 is always paged when game code runs
  (memory-map rule 3), while STL1 itself is in main RAM.

## 6. Already in the Master (checked against ac16ec3)

So that nobody proposes these again. The CPC commit is in brackets.

- **Circle engine:**
  - a and K2 made in the record (0b93d0b): 83cfe49.
  - Rows with no call, sides switched by head branches, C and rows as operands (2334ef0, 8bdbc38, de50e09, 9314a9d):
    3a903f3.
  - Products in line and squares by direct QS lookup (ca38b4e, 11d58bc): e2c6b2f, pm_sq16.
  - d·hx and d·hy as 16×8 (ec04556's first half): pm_mul16's pmb0 path.
  - PF_HOOK saving four bytes (739f02b): e1a16be.
  - The s-drop test (9e252f2): pr_sls.
  - Thresholds into pc_tu: 29cf11e.
  - pm_fdiv's patched loop and normalisation in line: d913aa2, 2d7434b.
- **Disc layer:**
  - Rows in symmetric pairs and kept rows: speedups.md.
  - Boundary-only moves without the encoder (tz1s/tz2s): r_dq.
  - One-colour rows without the encoder: r_dp2/r_dpb.
  - Rows with no old span drawn segment by segment (tzoe): r_segw.
  - R_SETBUF grouped by value (8a8659e).
  - r_dbm patching only on a buffer change.
  - Dirty repair outside the disc rows by row runs (165e935).
  - Colours read directly.
  - r_wclear 8 rows a pass.
- **Stardust:**
  - The divide cache with DELTA tags (80cd870): aea884f.
  - z_hi ≤ DELTA only on a miss (9e81d48).
  - STL1 one in-line loop with PIX1/PIXEL2/H_STAR in line (dc5ad93, 2e64462): fb3f9b3.
  - Roll = 0 and pitch = 0 paths: d1049b4, 7190f9c.
  - Constants repatched only on change (cfc446c): 1d4fe0c.
  - The positive roll argument's short add.
  - Star erase by a store (d5c4093): 517087e.
  - The type-2-first test (d1d9f39).
  - The Q² add in line.
- **Game:**
  - MVS4's zero-rate skip; MLTU2 Q = 0 (893514a); MVS5's ADDs in line with the common path per half; MVS5's planet
    half steps.
  - DIL's slot from DIALS (b8d8968); COMPAS cpdot (1f655fe).
  - SOINT skip (cd9b5dc); FILLKL's column scan (fkdet).
  - LL9's logs once a ship, LL21T, faces in line (92fdf71, ccd93e3, 0b16733).
  - MALC/MALW unrolled; MAS4 in line; quarter-square MULT1/MULT3/MLTU2/MU11.
  - DVID4's quotient-0 path; DVID3B2's shorter normalisation; LL5 in half steps; TIS2 unrolled.
  - L_REC in line (1103ffc).
- **Frame:**
  - Text steps over rows in use, f_tany (69bea80); the f_wr = 0 skip (48b8d71).
  - f_sight2's pair-OR reading (45b279a, 85c4424).
  - The f_nib glyph table.
  - R_POLY's edge work (f5cfce7, 3d261b3, 90393da, b556f9b) covers most of cf58d9d, 537dff7, 9a21e85 and 010996d.

## 7. Method and sources

- **Master profile:** `6-harness/work/profile.json` of ac16ec3 (the gate's run, 9,937 flight iterations, 120,599
  cycles/iter), attributed per source line through the BeebAsm listing (`/Users/ebenupton/elite_cpc_up/build/
  listing.txt`) and grouped by routine (elite-source.asm's `Name:` headers, gfx-*.asm's top-level labels). Executions
  per iteration came from a line's cycles divided by its instruction's cycles. Where several instructions share a
  source line (macros, gfx-raster), counts are approximate.
- **Already-applied ideas:** the Master's `docs/speedups.md` and its commits 8f903c4..ac16ec3, and the review of those
  commits in the CPC tree (`build/upstream_review.md`).
- **CPC evidence:** commit diffs, `tools/ovr.d/*.py` at 73ea7e4, and NOTES.md (sections cited per candidate).
- **No emulator runs were made for this plan.** Every estimate should be replaced by its commit's measured
  `profile.mjs` figure as the work proceeds. Record those in the Master's speedups.md, as its table of the CPC's
  findings already does.
