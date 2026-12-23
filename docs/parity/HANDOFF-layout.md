# Handoff: interrupts, far calls and layout (role layout, 22 December 2026)

Branch `worktree-agent-a40db517f5687642d`, on master 52bcaa8.  Two commits: bda1e84 (interrupts, verified but for
15 replays and the disc boot) and the WIP layout commit after it (builds, POISON=0 gate passes at 58,930; nothing
else run on it).  `docs/parity/layout.md` has the interrupt work in full (section 1); its section 2 was never
written: this file is the record for the layout.  No process of mine is left running.

> **Update (second agent, same day):** steps 1-3 of section 5 are done.  bda1e84: the other 15 replays IDENTICAL (39 of
> 39) and BOOT=1 passes (entry reached, the 55-byte loader tail different as before, live+POISON gate pass from the
> boot).  The layout was redone with the corrected weights (`tools/kzlayout.sh`, docs/parity/layout.md section 2):
> gate POISON=0 58,723, far calls 221.5 NOPs/iter, 8.9 thunk entries/iter.  Section 3's trap 4 is partly answered
> (kzlayout.sh tries reserve pairs by linking them; link.py now measures B7X runs after the thunk choice).

## 1. The area's profile (flight-only PROF/PROFCNT, master 52bcaa8, gate 59,067)

Units below are NOPs/iter; 2.956 frames (17.7 interrupts) an iteration.

| path | NOPs/iter | executions/iter |
|---|---|---|
| zirq1 (line 14 of the view: R4, R6, R7, R12) | 225 | 2.956 |
| zirq5 (dashboard section: R4, R6, R7) | 183 | 2.956 |
| vsync (kzirqc, zirqv, H_VSYNC kzhv*, R12, SOINT test) | 343 | 2.956 |
| three empty handlers (kz2n2-4, zirqx) | 151 | 8.87 |
| interrupts, all (the acknowledge not counted) | 909 | 17.7 |
| row-31 thunks (zd*, zfN*, zret*) | 230 | 12.5 entries = 8.9 crossings |
| G/F stubs | 15 | |
| far calls, all | 245 | 8.9 crossings, ~28 NOPs each |

The crossings at 52bcaa8 (sites, executions/iter): seg0 -> seg1 by G stubs 1.09; seg1 -> bank 7 by G stubs 1.04
(G1_LB5d_8150 0.96 of it); zd3_LB6_886D 1.0; zd1_LB5_BABB 1.0; zd0_LB6_84C4 1.0; zd0_LB4_BB71 1.0; zd2_rwsrd 0.96;
zd0_LM_38DE 1.0; seg2 -> bank 7 0.6; bank 7 -> seg2 0.3.  A zd thunk costs 29 NOPs over a near call, the G-stub
path about 39.

## 2. Changes

### bda1e84: interrupts (done)
Counted 909.4 -> 789.6 (-120); gate POISON=0 59,067 -> 58,959; runtime -2 bytes, NOISE's bank +6.
Passed: POISON=0 gate, live+POISON gate, farcheck 0 / --all 0, display shots at 60 consecutive vsyncs (same view
pictures in the same order).  **Replays: 24 of 39 IDENTICAL (cs2 cr3 cr2 dj1 dd1 dm4 dm5 dm7 dn1 eq2 kc2 kc3 eq1 md1
mf1 mk1 mn1 mn2 pb1 pb2 pc1 pn1 pl1 pn2), each through all 12,000 iterations where checked; 15 not run (pr1 ps1 ps2
pt3 px1 px3 py1 sc1 sv1 sv2 tr1, the rest of cov, and s00592 s00629 s00633).  Disc BOOT=1 not run.**  Both must be
done: the change touches the interrupt set-up the loader hands over to, and sc1/sv1/sv2/pc1 are the disc sessions
that exercise zirqrs (whose R7 select I fixed).  Details, and everything priced and left, in layout.md section 1.

### WIP commit: layout (builds; POISON=0 gate 58,930; nothing else run)
What is in it:
- `tools/link.py` `_b7xauto` (KZB7AUTO, default on): after the partition, bank 7 fall-through runs beyond
  b7x.txt's are moved to whatever fixed RAM the fixed data left (runs with DS/ALIGN/rtx/ASSERT lines stay; runs
  joined by a literal JR/DJNZ move as one adjacent block; b7x.txt's runs are placed first).  Fixed code
  (`_fixcode`) is off with it: it spent 2,072 bytes of fixed RAM on leaf units for 0.24 calls/iter.
- `tools/kzpart.py`: bank 7's limit rises by `_B7ROOM` = fixed areas - fixed data - `_B7RES` (KZFRES + KZB7M 500 +
  b7x.txt's bytes), recomputed for every layout judged; data read only by bank 7 code counts as fixed (one pool);
  KZRES46 default 150 (was 640); `tools/runsz.txt` = assembled sizes of runs (hash-checked) instead of lsize;
  `tools/kzseed.txt` = the search's first start (the last layout); an annealing pass after the search (KZSA 60000);
  KZJSON / KZASSIGN / KZSTOP / KZB7RUNS / KZDATA for experiments.
- `tools/link_tail.py` writes build/out/runsz.txt and kzseed.txt; `tools/relayout.sh` copies them and also writes
  farw.txt (it was stale since 8a5ec61).
- `tools/ovr.d/22_raster3.py`: SZQ4 switch (default 1): Grind5's szqx pages 1-3 and szyp back (wr9's form with
  SZQ4=0).  This is the disc agent's file: four small hunks, expect a merge conflict.
- `tools/zfar.py`: fixed, see the trap below.
- `tools/parity/`: my scratch scripts (ann.py, xings.py, sites.py, labcmp.py, sa.py, mkstart.py, replayall.sh,
  replay1.sh, pgate.sh, exp.sh, shotcmp.py, thk.py, fxdata.py, inb7.py) and kz3.json.  They hold this worktree's
  absolute path: edit before use.

The gated build: banks 4/5/6 free 203/279/844, bank 7 fits, runtime ends &22BA.  By the profile, work (total less
the flip wait gbf_f2) went 58,467 -> 58,330 against master: tables -195 (szw_h -123, szk_h -38, szkt_h -20, szwt_h
-15), interrupts -120, and **crossings worse by about +90** (thunk NOPs 245 -> 336, about 12 crossings/iter) because
the partition was made with broken weights (trap 1).  So the layout as committed is not the result; it is the
machinery plus a seed that needs redoing.

## 3. Traps

1. **zfar.py dropped hot edges.**  It took the link's own labels (`zj<n>`, item marks) as the caller, which kzpart
   cannot map to a unit, and lost the one-site far form (`LD HL,t : CALL kzt<s>_<k>`) once a call was far.  Any
   relayout since `zj` labels exist produced weights missing edges (LB4_BBD5 -> LB4_BC1C 1.9/iter, LB4_9C99 ->
   LB4_9C56 1.0, dzpl82 -> LB4_9D6A 1.0, ...).  Fixed in the WIP commit.  **`tools/callw.txt` and `farw.txt` in the
   commit are the broken set the 58,930 build was gated with; `tools/callw_fixed.txt` is the corrected set** (from
   a profile of that build).  `tools/kzseed.txt` was annealed against the broken set.
2. kzpart's own search is local and its starts end at cut 10-15; the good layouts (8.1 at master by its count)
   came from history.  The embedded annealing only helps from a good start, hence the seed file.
3. The gate hides savings in iterations that wait for the flip; judge by the profile (work = total - gbf_f2).
4. kzpart's thunk estimate double-counts far-site bytes once runsz.txt is used, and aligned-data pads are filled
   by the packer: that is what KZRES46 150 absorbs.  With KZRES46 340 and KZB7M 300 bank 7 overflowed by 89
   bytes; the committed values linked with the free bytes above.  Re-derive after any size change: link, read
   "stock bank N free" and whether `ASSERT $<=0x10000` (bank 7) holds, adjust.
5. The first link passes always print JR-range and ASSERT errors; only the last "NO ROOM link" line and errors in
   the final elite.lst count.
6. The machine ran at load 100-150: a gate took 15-20 minutes, a replay about 4 minutes of a slot, 39 replays
   nearly 3 hours at 3 at a time.
7. BSD xargs: `-I{}` with a long command fails ("command line cannot be assembled"); replayall.sh uses `-n 1`.
8. rt.asm's old comment said zirq at &3F3F was the dispatch; the IM 2 vector itself (zirqj, &3EFF) is.

## 4. Tried and dropped

- Interrupts: fewer than eight CRTC writes a frame (2 x 12-row view, 3 x 8, a third section, equal sections by
  R5, dashboard in both buffers), fewer interrupts, IM 1, OUT (n),A, OUTI, merging vsync into zirq5: all in
  layout.md section 1 with the reasons.
- KZFCODE=0 with KZRES7=-2900 under the old search: cut 13.9 (search quality, not capacity).
- The meridian (LB7_AEF2, 3,236 bytes) into bank 7 with the tables: fits by the estimates (cut 6.2-6.3) and
  linked; whether it pays is unknown until the weights are right.
- LB6_886D + LB6_8915 into bank 7 as well: 1,490 bytes the pool does not have.
- Cheaper thunks: EXX : LD BC : OUT : EXX is the floor without a free register pair (B' is not kept: 773 EXX
  sites); bank-7 targets read zxs (+3 NOPs, ~15/iter in all): left.

## 5. Open, in the order I would do them

1. **Finish bda1e84's checks**: the 15 replays and BOOT=1 (rebuild the disc to scratch with mkdsk.py --game).
2. **Redo the layout with the corrected weights** (est. -90 to -160 against the committed build, i.e. gate about
   58,750-58,800): `cp tools/callw_fixed.txt tools/callw.txt; cp tools/callw_fixed.txt tools/farw.txt`; dump the
   problem (`KZSTOP=json KZJSON=...`, or use tools/parity/kz3.json, which is exactly that); anneal offline
   (`START=tools/kzseed.txt T0=0.3 RUNS=2 python3 tools/parity/sa.py kz3.json 91 150000`, and from
   `mkstart.py kz3.json out LB7_AEF2`); put the best in tools/kzseed.txt; gate; profile; check crossings with
   xings.py (target under 7/iter; 8.9 at master).  I was at this step when stopped.
3. Then the checks on the layout: live+POISON, farcheck and --all, all 39 replays, BOOT=1.  Automatic B7X moves
   pinned raster code to fixed RAM: watch cpce's STOCK checks and farcheck.
4. If the tables are not wanted (the disc agent's rewrite may change them), SZQ4=0 frees 960 bytes of the pool
   for LB6_886D/LB6_8915 (about 1.9 crossings, ~53 NOPs).
5. mzqc/mzTL (40_logic.py XDATA at &BC00, 768 bytes, no LX_ label so always fixed): as LX_ data it could be bank
   4's own and give bank 7's pool 768 bytes (est. ~27 NOPs via LB6_886D).  The logic agent's file.
6. Not worth more: interrupts (floor reached short of restructuring the flip variables with the frame agent: the
   LM_22BA store and the LM_22B6/B7/zaccv merge are ~26 NOPs a frame, none compared state).

Against the Master's figures: interrupts 790 vs 244 (the six-a-frame and the eight writes are structural); far
calls 245 vs its trampolines, with perhaps 60-80 more to come from step 2.  My 600 target is not reachable in this
area: about 120 done, 195 from the tables once the layout is right, 60-80 from crossings.

## 6. Commands

Profile (flight only; build/out must be the build profiled):
`PROFFLIGHT=1 tools/z80flow/profile.sh` then `python3 tools/parity/ann.py '^(kz2|zirq|kzirq|kzhv|kzso)'` (lines),
`N=4000 python3 tools/parity/ann.py > lab.txt` (per label; values are T-states, /4 for NOPs),
`python3 tools/parity/labcmp.py labA.txt labB.txt`, `python3 tools/parity/xings.py`, `python3 tools/parity/sites.py`.
A second tree's profile: `ELITE_ROOT=<tree>/ PROFDIR=<dir with prof.bin, profcnt.bin>/`.

Gates: `POISON=0 ./gate.sh`; `tools/parity/pgate.sh` (live+POISON on the build in build/out, then farcheck and
--all, no relink).

Replays: freeze the build (`cp -R emu tools` and `build/out` into a scratch root, `sh emu/buildagent.sh` there with
TMPDIR in the scratchpad), then `tools/parity/replayall.sh <frozen root> <out dir> 3`; each session is
`ELITE_ROOT=<root>/ LIVE=<session>/live.dead tools/replay.sh <session> <out>`; summary.txt has one line a session
(check the iteration count against the events, not only IDENTICAL).  Sessions: every
/Users/ebenupton/elite_cpc_up/sessions/cov/* with events.txt and live.dead (36; s36f has none) and
sessions/regress/s00592 s00629 s00633.

Display: `SHOTMS=120000,120020,... SHOTF=dir/s%d.ppm SHOTSTOP=1` with the gate's LIVE and MAXS, both builds, then
shotcmp.py's idea with the bands view rows 0-191, dashboard 192-247 (the PPM is 768 x 272).

Link experiments without touching build/out: `tools/parity/exp.sh NAME ENV=VAL ...` (a scratch root under
build/exp).
