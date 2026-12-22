# HANDOFF: stardust (STARS1, tools/ovr.d/40_logic.py M 392C-3B69), 22 December 2026

Branch worktree-agent-af3797ee8dc2b80ec, from master 52bcaa8.  Read docs/parity/stardust.md beside this (the full
account of each change and of what was priced and left).

## State
The tree builds and links as a stock 6128.  On the tip's code: **POISON=0 gate PASS 58,287** (59,067 at the start),
**live+POISON PASS**, **farcheck 0 / --all 0**.  **The 39 session replays have NOT been run**: they were started and
stopped at the handoff with none finished.  They are the one check outstanding, and they matter here: two changes
alter how a -0 / zero-magnitude case is reached (see Traps), which the gate may not exercise.

## Profile of the area (flight-only, NOPs/iter, 9,937 iterations; 20 stars every iteration)
Base 6,927.9 -> tip 6,102.7 (Master: 5,560).  At the tip, per star on the usual path (~276 NOPs):
| part | NOPs/star | executions/iter |
|---|---|---|
| z: cache lookup (mzqc), 16-bit step, 4 IX accesses | 34 | 18.9 (1.1 take lz_qm -> lz_dvs, DVID4 + zm3h, ~230 each) |
| Y MAC (q * \|y_hi\|, quarter squares) with its 2 loads | 43 | 18.9 |
| X MAC | 40 | 18.9 |
| roll, two rotations (table mzAT, 4 sign cases each) | 2 x ~30 | 18.2 (1.8 with alpha = 0: mz_a0) |
| pitch term | 7 (skip) / ~20 (mz6t) | 13.3 / 6.7 |
| tail: stores (4 IX), y - beta*256, mzXS/mzYS, kill tests, type, record (2 IY + HL) , loop | 92 | 15.1 plotted, 3.5 off, 1.85 respawned (lz_k ~130) |
Per iteration on top: set-up ~140 always, alpha change (0.6/iter) ~40, table fill 0.148/iter x ~1,010 = 150, beta
change 0.14/iter.  Gate facts: DELTA = 38 in 88% of iterations (q 10..63), ALP1 jitters between neighbours, BET1 0..7.

## Changes (all in 40_logic.py unless said)
| commit | what | gate POISON=0 | counted | checks |
|---|---|---|---|---|
| 7a2ae70 (WIP 1) "alpha product tables, pitch thresholds" | roll products from per-alpha tables (4 slots, alpha AND 3); pitch term by thresholds; link_tail.py size fix | 59,067 -> 58,611 | n/p | POISON=0 gate |
| 4c4f099 (WIP 2) "batch 2" | table fill by PUSH (DI, 4 windows, SPOK); zero-magnitude test only where needed; x = -0 found by mzXS[&80] = 0 on the kill path (lz_kx); pitch skip falls into the store; IX = &0C00+y; subtract exit JR Z : JP P | 58,407 | 6,226.2 | POISON=0, live+POISON |
| d342622 (WIP 3) "batch 3" | table page loaded once a rotation (mz4h/mz5h); sign dispatch on ADD A,A's carry (JP C / JP NC patched) | 58,287 | 6,102.7 | POISON=0, live+POISON, farcheck 0 / --all 0 (with the farcheck fix) |
| tip (this handoff) | farcheck.py thunk-body fix, notes | same code | | |
Bytes: banks 4/5/6 free 554/323/1,776 -> 832/398/314, bank 7 122 -> 170: 1,061 used (1,024 are the four tables).
Per-item NOPs and bytes: the table in stardust.md (path counts; the profile's -825 is the figure).

Two tool fixes outside the area, both needed by this layout (flag them at the merge):
- tools/link_tail.py `_stkpack.size()`: an aligned code unit's measured size held its first-pass ALIGN pad; the
  second pass then saw the bank overfull and its NO ROOM warning failed the link.
- tools/farcheck.py: thunk bodies end at JR too (a G thunk ends LD HL,t : JR kzg..); without it three false ENTRY
  findings (LB4_825D's CALL dzlg "unknown callee").

## Tried and dropped
See stardust.md "Tried and dropped, priced and left".  In short: a private interleaved copy (the mirror writes eat
it), absolute operands (no better than IX unless A is the register), column passes, star records by PUSH (SP outside
the stack with interrupts on is a WILD stop; five other files), tables for q*m, tables per beta, lazy table entries,
small-q shortcuts (q is 10..63 in the gate), R_STARPLOT's loads.

## Open, in the order I would do them
1. **Run the 39 replays on the tip** (below).  If one differs, suspect first lz_kx (x = -0), then the roll's m = 0
   cases (mz4n's OR A : JR Z, mz4y/mz5y), then the beta >= 9 path (mz6g via mz6gr: never run in the gate).
2. y - beta*256: BIT 7,D : JP Z/NZ (patched) instead of XOR n : JP M, saving the LD A,D reload: ~20.  Touches the
   mzs_c1/mzs_cz patch code.
3. Set-up: one 16-bit compare for BETA/BET1 (LD HL,(66)) instead of three 8-bit ones: ~13.
4. lz_dvs (1.1 stars/iter): zm3h in line twice, the mzdc lookup by a page-aligned table: ~40.
5. R_SY within IY's reach (R_SS+42): 2 NOPs a star, ~30, but 20_raster, 21_raster2, 50_b4, 66_gB6S, 72_gM change.
6. 8 alpha tables: -75 for another 1,024 bytes (not at this budget); or 3 tables: +55, 256 bytes back.
Beyond these the gap to the Master (~540) is the index tax (14 IX/IY accesses a star) and I found no way round it.

## Commands
All from the worktree root R=/Users/ebenupton/elite_cpc/.claude/worktrees/agent-af3797ee8dc2b80ec/ .
- Speed gate: `POISON=0 ./gate.sh`; live+POISON on the same build without relinking:
  `cd emu && ELITE_ROOT=$R LIVE=/Users/ebenupton/elite_cpc_up/build/live/gate.dead POISON=1 MAXS=4000 ./cpce > ../build/gateP.log 2>&1`
  (pass = "STOP iter 10000" and no SCREEN / DIVERGED / ZXLHI / WILD line).
- Profile: `cd emu && ELITE_ROOT=$R PROFFLIGHT=1 PROF=../build/prof/x.prof PROFCNT=../build/prof/x.cnt LIVE=/Users/ebenupton/elite_cpc_up/build/live/gate.dead MAXS=4000 ./cpce > ../build/prof/x.log 2>&1`
  (copy build/out/elite.lst beside it first), then
  `TAG="M:392C-3B69" python3 build/sd/ann.py build/prof/x.lst build/prof/x.prof build/prof/x.cnt x x SEG`
  (SEG = bank - 4 of the stardust: 2 on master, 0 on this branch; the right one shows lz_body at 20 executions).
  build/ is not committed: ann.py is ~35 lines (per listing line: ticks / 4 / 9937 and M1 fetches / 9937, lines kept
  while the last "; @ovr" comment holds the tag, the tag dropped at every label line).
- farcheck: `ELITE_ROOT=$R python3 tools/farcheck.py` and `... --all`.
- Replays: `cd emu && sh ./buildagent.sh` once (cpca), then per session S (the 36 dirs of
  /Users/ebenupton/elite_cpc_up/sessions/cov that have bbc.snaps, and sessions/regress/s00592 s00629 s00633):
  `ELITE_ROOT=$R LIVE=$S/live.dead sh tools/replay.sh $S build/rep/$(basename $S)`; the last line must say IDENTICAL.
  Three at a time (xargs -P 3 -n 1 with a small wrapper script; macOS xargs -I fails on long commands).

## Traps
- **ELITE_ROOT**: link.py, cpce and cpca default to /Users/ebenupton/elite_cpc/ (the main checkout).  A bare
  `python3 tools/link.py` or `./cpce` from the worktree reads and writes the MAIN checkout's build/out.  I did this
  once (a bare link.py at ~12:14-12:22): it rebuilt main's build/out from main's own sources, so it is a valid main
  build, but say so if anyone asks why its timestamp moved.  gate.sh sets ELITE_ROOT itself.
- Do not edit ovr.d while a gate links: link.py may re-exec itself (KZFRES retry) and pick the edit up.
- JR ranges in this override are tight (the two tail copies reach the relays lz_kst/lz_ksx/lz_kct/lz_yr in _exit):
  an assembler "JR out of range" shows only as LINK FAILED; grep error build/out/elite.lst.
- The tables are in the stardust's own bank (code units starting ALIGN 256,0, each ended by a RET so the splitter
  makes them separate pieces).  SP may be in them only with interrupts off (the vsync interrupt maps another bank at
  &4000), hence the DI windows.
- The private mzXS (LX_0500) differs from HAZEL's copy at &80 (0); nothing else reads it.
- The machine was at load 100-160: a gate took 10-20 minutes, a replay rather more.
