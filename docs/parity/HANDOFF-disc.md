# Handoff: the disc layer (parity round, 22 December 2026)

Branch `worktree-agent-a754418c7f80d9a7f`, from master 52bcaa8.  Area: r_dmb and its row paths
(tools/ovr.d/22_raster3.py) with the strip writers, kept rows, the old-span arrays.  Target: 1,100 NOPs/iter out of
the area.  **Taken so far: 535 by the gate (59,067 -> 58,532), counted 562.**  The write-up of the three changes,
with the reasoning, is docs/parity/disc.md (read it first; its last line, SESSION_REPLAYS, is a placeholder).

## State at handoff

| | |
|---|---|
| Tip builds and links as a stock 6128 (KZ4) | yes |
| Gate POISON=0 on the tip (pass 3) | PASS, 58,532 |
| live+POISON on the tip (pass 3) | PASS (run on a frozen copy of the tip's build: 10,000 iterations, 1,496,582 bytes poisoned, no SCREEN / DIVERGED) |
| farcheck / farcheck --all on the tip (pass 3) | **not run** (0 / 0 on pass 2) |
| The 39 session replays | **not run on any pass** (started twice, stopped each time; none finished) |
| Disc image | not rebuilt (not this role's job; it must be at integration: see trap 1) |

Nothing is finished until the 39 replays are IDENTICAL on the tip: pass 1 moves the arrays' cold readers (rzl1, rz2,
rzp, r_drg, f_discdirty, R_FLARE, R_DISC2, R_RESETBUF), which the gate barely runs, and pass 3 removes tests on the
strength of an invariant the gate cannot prove (below).

## The commits

| commit | change | gate POISON=0 | counted | bank 7 bytes | POISON=0 | live+POISON | farcheck | replays |
|---|---|---|---|---|---|---|---|---|
| 030f6e7 | 1. old-span arrays page-aligned, no row pointer in IX | 59,067 -> 58,810 | -279 | 16,262 -> 16,176 | pass | pass | not run alone | no |
| 65ce90e | 2. tzl: left strip chosen before the first strip; szwt_m / szkt_m | 58,810 -> 58,712 | -97 | 16,228 | pass | pass | 0 / --all 0 | no |
| 1c670f0 | 3. tests that cannot take (tzrf, tzl_1), sz1_ne, tzrf in line | 58,712 -> 58,532 | -186 | 16,192 | pass | pass | owed | no |

The three are WIP commits with short messages; the brief wants each message to give NOPs before -> after (counted
and gate) and bytes by bank, ending with the Co-Authored-By line: reword them (the figures are in this table) once
the checks are in.  Banks 4/5/6 free 554 / 323 / 1,776 -> 575 / 368 / 1,505; bank 7 free 122 -> 192; fixed RAM left
over 22 -> 98 bytes (the four page-aligned chunks split the holes differently; 135 bytes less free in all).

Files touched: tools/ovr.d/22_raster3.py (three blocks appended at its end, each a list of exact-text replacements
on the finished override texts, with asserts on the counts), 61_frame2.py (gz_dd: the frame layer's one reader of
the old spans), 65_gB6B5.py (R_RESETBUF, gbr_bt), 66_gB6S.py (R_FLARE's probes), tools/link.py (two AREAS holes:
the layout agent's file, the change is the appended line only).

## Checks still owed, in order

1. (done: live+POISON passed on the tip's build.  `./gate.sh` repeats it if you want it from a fresh link.)
2. `ELITE_ROOT=$PWD/ STOCKL=1 python3 tools/farcheck.py` and the same with `--all`: both must say 0 findings.
3. The 39 replays (commands below).  All must say IDENTICAL.
4. Fill docs/parity/disc.md's SESSION_REPLAYS line, reword the commit messages.

## The profile (gate, flight only, per iteration, on master 52bcaa8; exec counts hardly move with the changes)

r_dmb runs 0.96 times over 66.6 rows.  Bank-7 disc code ~17.1K NOPs before: the loop's head 1,860; the strip
writers 5,280 (111 strips: szw 61.4 calls, szwx 16.1, szk 18.7, szkx 15.0; 49 of one byte, 36 of two, 26 with a
run); szg + szq's chains + tz2 ~6,400; the one-colour handlers ~2,400; rzp / r_drg / set-up ~600.

| rows | path (label) | NOPs before, excluding strips |
|---|---|---|
| 66.6 | szm_lp head | ~26 a row |
| 8.7 | one colour, unchanged | head only (44, now 40) |
| 8.3 | tzrf: right end alone | ~60 (now ~50) |
| 12.9 | sz1_cf -> tzl: both ends (tzl first half 6.5, tzh_ge 6.4) | ~110 (now ~95) |
| 1.9 | tzl_1: left end alone | |
| 4.6 | sz1_f (2.45 new-empty, now sz1_ne; 2.1 "apart") | |
| 17.1 | szm_nz: two colours, same count (1.4 unchanged; tz_b1 8.0: tz1s 3.4, tz2s 5.0; szm_spc 7.8: szq1c 4.0, szq2c 3.1, szq3c 0.7) | |
| 13.1 | szm_ch (sentinel 0.95; szg 12.1: szg_v 7.4, szg3 2.1, szr 1.2, rzp 0.85, tzoe 0.6) | szg ~120 before the chain |

Only 10 rows an iteration are unchanged, so the compare loop is not the gap; it is a few NOPs on every changed row
and strip.  The Master (elite_master_bp profile.json, cycles / 2): r_dmb 1,057, r_sw 2,271, r_dp2 1,559, r_dpdf
3,341, r_dpr 364, r_dq 371.  Its D1, D2 (both parts), D3 and D4 are all present here (disc.md).

## Tried and dropped

- R_DISCL in place at &1400 / &1700: passed the link, failed the gate's screen from iteration 62 (trap 1).
- IXH / IXL as the two pages: no LD H,IXH exists; no gain over (IX+d).  Taken instead: IXH = R_DISCR's page, IXL =
  the row on demand, R_DISCL's page patched by R_SETBUF.
- Head `CP (HL)` with the old left end loaded in sz1_cf instead: +2 net.
- Carry of the head's ADD A,A kept in AF' for the colour: costs 1 NOP on all 36 one-colour rows; a loss.
- 4-page szqx, strips in line at the call sites, R_WL / R_WR pages adjacent, sz1_cf as the loop's fall-through:
  priced in disc.md, each a loss or outside the area.

## Open ideas, in the order I would do them

1. (~8) tz_d2f trampoline: put tzl_1's block before sz1_cf so JR Z reaches it (1.9 rows x 3), and tz_d1 likewise.
2. (~15) tz2's `OR A : JR Z,tz2_x` (never taken in the gate): needs the proof that a tz2s row always draws a strip.
3. (~30) sz1_f (2.1 rows left, the two "apart" cases): split as sz1_ne was, no szw_b store / szkt reload.
4. (~7) tz1s's `JR Z,tz1s_a / tz1s_b` (x1 = 0): dead only if the window's left edge is never 0; unproved.
5. (~60, ~150 bytes, risky) szg special cases for a count going 0 <-> 1 (5 rows): new WL / WR arithmetic.
6. Beyond that the area needs bytes: the strips' one-byte case in line (~200 for ~500 bytes of bank 7) or the
   4-page szqx in fixed RAM (~220 for 768 bytes, none free).  About 0.6K remains against the Master.

Realistically 50-100 more without bytes.  I did not find the 1,100.

## Commands

Profile (about 10 minutes under load; ticks are T-states, the annotator divides by 4):

    mkdir -p build && POISON=0 ./gate.sh          # builds; note the NOPs/iter figure N
    cd emu && ELITE_ROOT=<tree>/ STOCKL=1 LIVE=/Users/ebenupton/elite_cpc_up/build/live/gate.dead POISON= \
        MAXS=4000 PROF=../build/prof.bin PROFCNT=../build/profc.bin PROFFLIGHT=1 ./cpce > ../build/prof.log 2>&1
    ELITE_ROOT=<tree>/ python3 docs/parity/disc-tools/ann.py build/prof.bin build/profc.bin N > build/ann.txt

ann.txt: NOPs/iter, executions/iter, segment (3 = bank 7), then the listing line.  A branch whose count equals the
next line's is never taken.  The final text of the overrides (after all the layered replacements) is easiest read
with `SZTXT=<dir> ./gate.sh`, which writes each B5 / B5d override's text to <dir> (hook at the end of 22_raster3).

Replays (36 sessions in /Users/ebenupton/elite_cpc_up/sessions/cov with an events.txt, plus regress/s00592, s00629,
s00633; 380,000 iterations; I measured ~10 iterations/s a stream under the load, so about 3.5 hours with three):

    TMPDIR=$PWD/build/tmp sh emu/buildagent.sh          # emu/cpca (mkdir build/tmp first)
    # freeze the build so that later links do not disturb running replays:
    mkdir -p build/snap/build build/snap/emu && cp -R build/out build/snap/build/ && cp emu/cpce emu/cpca build/snap/emu/
    ln -s ../../tools build/snap/tools && ln -s ../../src build/snap/src
    sh docs/parity/disc-tools/replayall.sh $PWD/build/snap $PWD/build/rp/s0 <session dirs...>    # three such, in the background
    cat build/rp/s*/results.txt                           # each line must end IDENTICAL through N iterations

A single session: `ELITE_ROOT=<root>/ STOCKL=1 LIVE=<session>/live.dead tools/replay.sh <session> <out> [iters]`.

## Traps

1. **The starting image.**  cpce (and the disc, through INITDUMP) starts from the BBC's memory below &1F1E
   (ref/gate/init.main); R_INIT never runs on the CPC.  Any raster-private table moved off its BBC address must carry
   its starting contents in its chunk (szsl0/1 are DS 192,255).  The disc must be rebuilt at integration.
2. link.log and gate.sh always print a few "NO ROOM runtime" / "JR out of range" lines from the link's early passes;
   the verdict is the GATE PASS line and the absence of "ASSEMBLER ERRORS".
3. A failed gate writes /tmp/scr1.bin and /tmp/scr3.bin (cpce's own doing).  To find a screen difference: SCRALL=1,
   MEMDUMP=<iter> SCRDIR=<prefix> on cpce, and a baseline tree (git archive of master into build/base, linked there).
4. 22_raster3.py is layers of exact-text replacements with count asserts: add yours at the end (before the SZTXT
   hook), on the final text; do not edit the base strings.  The table block's holes have fixed sizes (a DS and an
   ASSERT): a byte added to code that lives in a hole needs the DS changed (pass 1 does it for hole 2).
5. No `LD H,IXH` / `LD L,IXL` on the Z80: IXH / IXL exchange only with A, B, C, D, E.
6. farcheck needs src/ and tools/ under ELITE_ROOT (hence the links in the snapshot).  Far thunks change HL, AF'
   and BC': pass 1's EX AF,AF' pairs in szq*_go have no call between them.
7. Pass 3's invariant: an empty span is 255, 0 at both ends, new and old.  If the frame layer ever writes an empty
   row in another form, tzrf / tzl_1 / sz1_ne draw it as a strip.  Say so to whoever owns f_discspans.
8. The machine ran at load 130-190: a gate took 10-15 minutes, the link 3-5.  Kill only your own processes
   (`pgrep -x cpce` with `lsof -a -p PID -d cwd`, or `pgrep -P` from your own shell's PID).
