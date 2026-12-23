# Handoff: the frame layer (parity round, 22 December 2026)

Branch `worktree-agent-ac1a5235b15971c62`, from master 52bcaa8.  One code commit, d964dfb; this file and
docs/parity/frame-tools/ come after it.  The tree builds (KZ4 links) and is clean.  docs/parity/frame.md has the
longer account (the table against the Master, each item, what was dropped).

## State of the checks on d964dfb
| check | result |
|---|---|
| POISON=0 gate | PASS, 58,970 NOPs/iter (base 59,067) |
| live+POISON gate | PASS (58,970) |
| farcheck / farcheck --all | 0 findings / 0 findings |
| 39 session replays | **NOT FINISHED: 10 of 39 IDENTICAL, 0 different, 29 not run** (stopped for the handoff) |
Replays done, all IDENTICAL (state + both framebuffers, each session's live.dead): cr2 cr3 cs2 dd1 dj1 dm4 dm5 dm7
dn1 eq2.  Not run: eq1 kc2 kc3 md1 mf1 mk1 mn1 mn2 pb1 pb2 pc1 pl1 pm1 pn1 pn2 pr1 ps1 ps2 pt3 px1 px3 py1 sc1 sv1
sv2 tr1 s00592 s00629 s00633.  **The first thing to do is to run those 29** (commands below) on a build of d964dfb.
The gate is not enough here: a first version of the f_bufpatch change marked the wrong buffer's dirty rows from
fzt_row1 and still passed both gates (it showed only as +100 NOPs of glyph drawing in the profile).

## The area's profile (base build, flight PROF/PROFCNT; NOPs/iter, executions/iter)
Frame layer less the flip wait ~3,950 against the Master's ~2,890 (cycles / 2).  Hot paths:
| path (labels) | NOPs/iter | executions |
|---|---|---|
| flip wait gbf_f2 (not compute: the 25 Hz cap) | 554 | 66.8 loops |
| f_discspans row loops: fzfs (fast) 290, gzs_* (clipped) 350, fzhw 40 | 680 | 5.9 + 6.1 pairs x2 (fast, 0.44 builds); 12.8 pairs (clipped, 0.40 builds) |
| f_discspans glue (LB6_895B, fdk, clamps, fzfast / fzsl, fzrun / fzr, gzd_calc, gzs_disp, gzdc_end) | 520 | 0.86-0.96 a frame |
| f_sight2: preamble 63, R_WR POP scan fzsg_gl 127, row walk fzsg_w8 / wb 100, dirty test 30 | 410 | 4.2 groups; 1.45 walked |
| text: f_text2 fast path LB6_9433 135, f_text1 44, glyphs (fzt_glyph, fzgm) 150 | 406 | 1 a frame; 0.47 glyphs, 3.76 glyph lines |
| F_FRAME itself: keep 81, restore 72, tail 46 + 12, f_lists 49, the calls | 370 | 1 |
| f_ship face loop (gzsh_*, hzsh_*) | 315 | 1.51 faces walked, 0.735 drawn, 2.35 vertices |
| L_REC (fzl_*) | 310 | 1.62 faces, 1.21 dot products |
| R_POLY phase A (hzp_*, gzp_*, hzsc_*) | 309 | 0.735 polygons |
| R_LINE (zly 2.86 px, zlx 1.37 px; ~66 NOPs a pixel) | 295 | 0.03 lines |
| R_POLY phase B rows (zpb0, zpb_s; ~135 a row) | 277 | 2.05 rows |
| f_discs glue (gzds*) 115, gz_dd 31 | 146 | 1 |
| planet hook LM_27F3 / hcpl_9 (game side) | 137 | 0.96 |
| f_proj 76, f_col gzfc 68, f_disc2 + f_lines 71 | 215 | |
Against the Master the excess is glue (f_discspans' +284, the face loop +174, text +142, polygon rows +127,
f_discs +89, R_LINE +80); the loops are level or better.  No single routine carries it.

## Changes so far (all in d964dfb; none has the full replay set yet)
| change | counted | bytes |
|---|---|---|
| f_ship's vertex gather: eight copies, absolute stores, all four bytes a vertex (60_frame `_gzsh_gather`, gzsh_cr..gzsh_d16); 16-bit faces enter R_POLY at gzp_p16 | -80 | bank 6 +183 |
| f_discspans: fdk_chk / fdk_mv in line on registers (fzds_1b) | -36 | -17 |
| f_discspans: R_NDT/R_NDB one word, fast test on registers, fast loops' cx / 2cx+1 in IXL / IXH | -22 | -24 |
| fzslow: cx / 2cx+1 in IXH / IXL (gzt_c2a stays patched), `_fzcl` (fzclamp in line), fzk_md / fzk_f / fzk_s | -29 | +12 |
| f_discs (61_frame2 gzds5, gzdb9z) | -9 | 0 |
| f_bufpatch (LB6_8837) lazy: called from f_text1 (two places), f_sight1, f_flt; not from F_FRAME (62_frame3 hzff5) | -37 | +11 |
| R_POLY phase B: span writer in line (20_raster `_zpb_inl`) | -13 | 0, bank 7 |
| f_text2 fast path: R_WR chain skipped when R_PRWT >= 8r+8 (fzt2_wr / fzt2_w0) | -11 | +12 |
| f_sight2 fzsg_r1: no reload of BC | -4 | -4 |
Counted total 262 (per-label, includes -14 on LB6_873E's ACCCON clear, the layout's variant).  Gate 59,067 ->
58,970 only: kzpart (tools/callw.txt not refreshed on this branch; I did not run relayout) moved R_POLY phase A
(LA_81C8, gzp_*) to bank 7, away from the face loop in bank 6, so gzp_f8 / gzp_p16 are far calls (0.74 an
iteration; kzg2_3_0 +28 counted, more in the thunks), and f_text1 to bank 6.  Free on this link: banks 4/5/6
603/348/1,186, **bank 7 36** (base 554/323/1,776, 122).  A relayout on the merged tree is needed to see the gain.

## Tried and dropped
- F_FRAME's zero-page keep by census (emulator copy with ZPC: per-PC writes / reads of the nine kept words inside
  the frame): five words are written nearly every frame by the circle engine's rows (pz_zrq*, bank 5) and f_discs'
  &0E/&0F; only W6 and W34 are rare and wholly the frame's: under 20 NOPs, K3/K4-style risk.
- L_REC without IX / IY: every alternative saves under 4.
- R_LINE's and zpb0's dirty extents (IX-96 / IX+96): no gain without page-aligned arrays (the disc-layer agent's
  plan); the readers are untouched (zly1 / zly2, zlx_p / zlx_b, zpba / zpbb) so that merge is easy.
- zpb0's colour by row AND 3 (14 a row): needs bank 7 bytes it does not have.
- f_col's finished table (1,152 bytes for ~37): too dear.
- gzd_calc / gzs_disp tighter (~15-20), a fast "centre inside" copy of fzrun in line (~13), fzrun's T / B in
  registers (~3), F_FRAME's f_ysav exit (14, but F_HANGAR calls F_FRAME too): priced, not done.
- f_sight2: narrowing the five groups by R_PRWT / R_PRWB costs what it saves.
- f_text2's dirty chain by R_PRDYT / R_PRDYB: f_discdirty's stale extents forbid it.

## Open ideas, in the order I would do them (estimates, NOPs/iter)
1. Finish the 29 replays on d964dfb (no gain; required).
2. Relayout on the merged tree (the layout agent): ~+165 of the counted 262 is hidden by the partition now.
3. F_FRAME calls f_sight1 only when GSIGHT (LM_22BF) is 0, keeping C = F_BACK as f_sight1 leaves it: ~18.
   f_disc2's two tests in line: ~8.
4. f_sight2's row walk: AND the group's eight R_WL first; a result >= &81 means none is <= &80, skip the walk
   (&80 exactly still walks): ~24, +20 bytes of bank 7 (36 free).
5. gzd_calc / gzs_disp: ~15-20; then a precomputed (threshold, state) list: ~20 more.
6. The clipped state-2 loop (gzs_c1c, 172): the constant L = 2 side as a block fill after the loop: ~17.
7. fzfast's "centre inside the window" case in line (CALL fzfs at a new entry after its register shuffle): ~13.
8. With the disc layer's page-aligned old-span arrays: zpb0 ~10 a row (20), R_LINE ~6 a pixel (25).
All of it together is ~170: the remaining ~600 against the Master is not reachable by this kind of work.

## Commands
Scratch tools are in docs/parity/frame-tools/ (copies; they hard-code this worktree's path: change `R=` / the
paths at the top, and copy them to build/fr/ of your tree).
- Profile + POISON=0 gate in one run (profiling does not change the timing):
  `mkdir -p build/fr && build/fr/run.sh TAG` -> links, runs cpce with PROFFLIGHT=1 PROF/PROFCNT into
  build/fr/TAG/, annotates (ann.py): ann.txt (every listing line: NOPs/iter, executions/iter), lab.tsv, ovr.tsv.
  `python3 build/fr/show.py TAG LABEL [N] [all]` prints the annotated code from a label;
  `python3 build/fr/cmp.py TAGA TAGB [threshold]` the per-label difference (zj* / zq* labels are the linker's,
  renumbered each link: ignore them); `python3 build/fr/mprof.py B6|A|B5|B7` the Master's profile by label.
- Gates: `POISON=0 ./gate.sh`, `./gate.sh`, `python3 tools/farcheck.py`, `python3 tools/farcheck.py --all`.
- Replays: build cpca once (`cd emu && TMPDIR=$PWD/../build/tmp CPCA_OUT=$PWD/../build/fr/cpca sh buildagent.sh`),
  freeze the build (`cp -R build/out/. build/fr/rp/r1/out/`), then for each session S (the 36 of
  /Users/ebenupton/elite_cpc_up/sessions/cov with events.txt and live.dead, and sessions/regress/s00592 s00629
  s00633): `sh build/fr/rp/run1.sh <abs frozen out>/ <abs result dir> S`, e.g. by
  `xargs -P 3 -n 1 sh run1.sh FROZEN/ OUTDIR < list.txt`; one line a session in OUTDIR/results.txt, all must say
  IDENTICAL.  run1.sh runs tools/replay.sh (whose own compare, without masks, always says DIFFERS: ignore it) and
  then `LIVE=S/live.dead python3 tools/cmpagent.py`.

## Traps
- The link's log shows NO ROOM / JR out of range errors from its first pass; it links again by itself.  Only
  errors in build/out/elite.lst count.
- The link is deterministic, but any size change reshuffles the partition: gate deltas of +-150 are placement.
  Judge by cmp.py.
- Paths given to run1.sh must be absolute (replay.sh does cd emu); never edit a shell script a runner is using.
- With the machine loaded a gate takes 10-15 minutes and a session 5-10; cmpagent needs snaps.bin, which run1.sh
  deletes afterwards.
- gzsh_rd's first three bytes (LD A,(HL) : INC HL : INC HL) are patched by 67_gB6F's gbf_pir: keep them.
- gz_mdy has four callers' paths (f_text1 x2, fzt_row1, f_sight1); each must call LB6_8837 first now.
- IX is the span loops' constant pair inside f_discspans; the clipped tail (gzt_go) reuses IXL as its counter after
  the symmetric loop.
