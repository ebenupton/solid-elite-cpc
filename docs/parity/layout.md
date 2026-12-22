# Interrupts, far calls and layout: speed towards the back-ported Master (role layout, 22 December 2026, on master 52bcaa8)

Area: `src/rt.asm`'s interrupt handlers and the CRTC split, the far-call thunks, which code and data sits in which
bank (`tools/kzpart.py`, `tools/link.py`, `tools/link_tail.py`, `tools/relayout.sh`).  Start: gate POISON=0 59,067
NOPs/iter; interrupts 909 NOPs/iter counted in the handlers (the parity notes' 830 was less the acknowledge), far calls
245 (8.9 crossings).  Method: flight-only PROF/PROFCNT, every handler and thunk line by NOPs/iter and executions/iter
(scratch `ann.py`, `xings.py`, `sites.py`).

## 1. Interrupts (commit 1)

A frame has six interrupts whatever the program does (the gate array counts 52 HSYNCs; nothing but more HSYNCs or
a longer DI changes that, and neither is usable), 2.956 frames an iteration.  Per frame, before and after:

| handler | before | after | what changed |
|---|---|---|---|
| three with nothing to do (kz2n2-4) | 3 x 17 | 3 x 16 | A kept in the handler's own `LD A,n` (`LD (kz2aN+1),A`), no `PUSH AF`/`POP AF`; flags untouched as before |
| zirq1 (line 14 of the view) | 76 | 67 | R12's select is the vsync handler's (the address register stays selected along the chain: nothing else writes the CRTC but zvideo at boot and zirqrs); R6 and R7, which only have to stay out of rows 0-23, are written with `OUT (C),B` (&BD: 61 in their 7 bits) |
| zirq5 (dashboard section) | 62 | 54 | R6's select is zirq1's; R7's select is `LD B,&BC : OUT (C),C` (C = 7 from R6's data) |
| vsync (kzirqc, zirqv, H_VSYNC, R12, SOINT test) | 117 | 95 | the vsync case falls through (`JR NC` to the miss path, which moved before the handler); WSCAN's flag (&5C, in no compare, read only as non-zero) is the dispatch byte already in A (no `LD A,(zvscan1)`); `RLA : JR NC` for LM_22B6's sign; the R12 value from the carry RLCA leaves (no RRCA); **SOINT's test is gone** (below) |
| all six | 306 | 264 | |

Counted: 909.4 -> 789.6 NOPs/iter (-119.8); gate POISON=0 59,067 -> 58,959 (-108: the 25 Hz cap hides what is saved in
light iterations).  Runtime -2 bytes, bank of NOISE +6.

**SOINT's test.**  The vsync handler tested SOFLG+0..2 every frame (`LD BC,(nn) : LD A,(nn) : OR B : OR C : JR NZ`, 14
NOPs) to find them 0 on 97% of frames.  Now the handler's two closing POPs (`zirqso: POP BC : POP AF`) are patched:
NOISE (72_gM.py), after setting a channel's flag, writes `JR kzso` over them with one `LD (zirqso),HL` (no interrupt
can see half of it); the slow path, after SOINT has run, puts the POPs back once all three flags are 0.  Order
matters: flag first, then the patch (an interrupt between them at worst starts the sound a frame later; the other
order could close the door on a set flag).  The image starts with the `JR` (the first vsync settles it), so an
image with a sound in progress is handled.  The SOUND bytes are in no compare (excl.json), as before.

**zirqrs fixed.**  The resynchronisation path (eight vsync misses running: the disc code's long DI) wrote R4, R6, then
`&BD0A`/`&BD22` both to R6: R7 was never restored.  It worked from the dashboard setting (R7 = 10) but not from
section A's (R7 = 255: no vsync ever again).  It now selects R7 (`&BC07`) before the 34.

**Display.**  cpce SHOTMS at 60 consecutive vsyncs (120.00-121.18 s of the gate), before and after: the view band
(rows 0-191) shows the same pictures in the same order, each for the same 7-8 vsyncs (the runs differ in phase, the
new build being ~0.2% ahead); the dashboard band (written directly, not flipped) shows the same pictures but for the
single-vsync states caught mid-update, as before; nothing below the dashboard.

**What was priced and left** (the first agent's question: is 17 NOPs the floor, can the split write fewer registers):
- The vector is already the dispatch (zirqj is the IM 2 vector itself, &3EFF; rt.asm's comment said otherwise): each
  handler patches its low byte.  An empty handler needs a store and so a register: `LD (nn),A : LD A,n : LD (nn),A :
  LD A,n : EI : RET` = 16 is the floor without flags (PUSH/POP AF 17, BC 20; AF' is the game's).  IM 1 is out (&38 is
  the game's zero page).
- Fewer interrupts: the gate array raises one every 52 HSYNCs; a longer DI swallows interrupts but nothing can end it
  at the right line; fewer HSYNCs (R2 > R0, R3 = 0) loses the monitor.
- Fewer register writes.  A frame needs R12 twice (two start addresses), and with one 24-row and one 15-row section
  R4, R6 and R7 each need two values: R4 = 14 must hold at row 14 of the dashboard section and not at row 14 of the
  view, likewise R6 at row 7 and R7 at row 10.  Arrangements tried on paper: the view as 2 x 12 rows with a constant
  R7 = 12..14 (the vsync two rows late: the picture 16 lines higher, its top 8 lines above what a monitor shows);
  3 x 8 rows (constant R7 = 10, but two more R12 writes and R6 still twice); a third section for the blank rows (it
  needs R6 or 4K of black memory); equal sections by R5 (R5 twice instead of R4); the dashboard copied into both
  buffers so that no split is needed (bank 1's dashboard rows hold the text streams, and every dashboard write
  doubles).  None has fewer than eight writes.
- Windows of each write (lines of a section; A = view, D = dashboard): R4 = 23 in [A0,A112), R6 off 7 in [D56,A56), R7
  off 10 in [D88,A80), R12 = dashboard in [A0,A192): only the interrupt at A14 is in all four.  R6 = 7 in [A64,D56),
  R7 = 10 in [A88,D80), R4 = 14 in [D0,D112): the one at D30.  The vsync one (D82) is two lines past R7's window and 26
  past R6's, so three working handlers is the minimum.
- `OUT (n),A` (3 NOPs) cannot write the CRTC: A is the port's high byte.  OUTI needs HL saved.  `INC B`/`INC C` between
  writes would save 3 NOPs in zirq1 but touch flags (AF saved: 7).
- Merging the vsync work into zirq5 (D30) would save one handler's overhead (~13/frame) and lose the chain's lock on
  vsync, which is what recovers it after the disc code: left.

Checks of commit 1 (second agent): all 39 session replays IDENTICAL (24 by the first agent, pr1 ps1 ps2 pt3 px1 px3
py1 sc1 sv1 sv2 tr1 pm1 s00592 s00629 s00633 now, each through its events' iterations); the disc boot (cpce BOOT=1 from
mkdsk.py --game, scratch `tools/parity/boot.sh`) reaches the entry with the 55-byte loader tail different, as before,
and the live+POISON gate passes from that boot.

## 2. Far calls and the layout (commit 2)

Result (on bda1e84 + the handoff's WIP 832cc53; profile PROFFLIGHT=1 of the gated build):

| | master 52bcaa8 | WIP 832cc53 | this commit |
|---|---|---|---|
| gate POISON=0 NOPs/iter | 59,067 | 58,930 | **58,723** |
| far-call NOPs/iter (row-31 thunks + G/F stubs) | 245 | 336 | **221.5** (215.5 + 6.0) |
| row-31 thunk entries/iter | 12.5 | 19.7 | **8.9** |
| cut by kzpart (corrected weights) | | 15.1 | **7.64** |
| banks 4/5/6 free, runtime free | 554/323/1,776, 0 | 203/279/844 | **209/520/866**, 55 |

Against the WIP build: far calls -115 counted (crossings: the zd thunks now go to the edges that are hot, the G-stub path
from 15 to 6 NOPs/iter), gate -207.  Against bda1e84 (interrupts only, tables out): -236; against master: -344 (interrupts
-120, Grind5's tables back in bank 7 -195 by the handoff's profile, far calls -23).  The crossings left (kzpart's cut
edges, calls/iter): LM_282B (bank 6, 7,025 bytes, one bound unit) -> LM_2FCF 1.17; the frame layer's two entries
from the game (LM_25C9, LB4_A43B -> LB4_BAD5 in bank 7) 1.0 each, as on the Master (G_FRAME); LB4_99FC -> LB4_A2DE 1.0;
LB6_886D (bank 7) -> LB6_8915 0.96; LM_27D0 -> LB7_B806 0.91; LB5_9813 -> LA_8000 0.34; the rest under 0.25 each.
Each needs room in bank 4 or in bank 7's pool (bank 7 + the fixed RAM its overflow uses), which is what binds.
Checks: POISON=0 gate 58,723, live+POISON pass, farcheck 0 / --all 0, the disc boot (BOOT=1 from mkdsk.py --game: entry reached, the 55-byte loader tail different as before, live+POISON gate pass from the boot), all 39 session replays IDENTICAL (36 cov + s00592 s00629 s00633, each through its events' iterations).

### What was wrong with the layout

- **The weights.**  `tools/zfar.py` took the link's own labels (`zj<n>`, item marks) as callers, which kzpart cannot map
  to a unit, and lost the one-site far form (`LD HL,t : CALL kzt<s>_<k>`) once a call was far: every relayout since the
  `zj` labels dropped hot edges (LB4_BBD5 -> LB4_BC1C 1.9/iter, LB4_9C99 -> LB4_9C56 1.0, dzpl82 -> LB4_9D6A 1.0, ...).
  Fixed in the handoff commit; `tools/callw.txt` and `farw.txt` are now the corrected profile (callw_fixed.txt, gone).
  The handoff's seed, annealed on the broken weights, cut 15.1 calls/iter by the corrected ones.
- **The search.**  kzpart's own search is local (its starts end at cut 10-15) and its embedded annealing (60,000 Python
  steps, T0 0.3) only polishes.  The problem is small (147 bound units, 79 weighted edges, 112 data chunks, 686 far
  sites), so it is now annealed offline in C: `tools/parity/sac.c` (sa.py's accounting = kzpart's `_kz_anneal` st():
  code against KZLIM, code + private data + far-thunk bytes against the 16K window, fixed data against the fixed RAM
  pool with bank 7's overflow), 3,000,000 steps a run in a few seconds, from several starts and seeds
  (`tools/parity/kzsa.py`).  The runs spread (7.0-16 from a poor start), so many are needed.
- **Candidates must be judged by kzpart.**  The C model counts fixed data in bytes; kzpart packs it as link.py does
  (alignment, holes).  kzpart now evaluates its seed and any `KZCANDS` layouts *as given* (no legalising moves), prints
  what is over a limit, and the lowest-cut legal one is the search's best so far (the seed used to be legalised and
  re-optimised first, which turned a 7.05 layout into 8.23).
- **B7X runs measured without the thunk choice.**  link.py chose the row-31 thunks (ZDP/ZCP, from farw.txt) after
  `_b7x` had measured the bank 7 runs it puts in fixed RAM; a far site through a pair thunk (`LD HL,t : CALL
  zc<s>_<k>`) is 3 bytes more than `CALL G<s>_t`, so with the corrected weights (more ZCP sites) runs overflowed their
  holes by 4-19 bytes (`ASSERT $<=...` in fixed RAM).  The choice is now made before `_b7xauto`/`_b7x`.
- **Reserves.**  The cut falls about one call/iter per few hundred bytes of room (annealed: KZRES46 50 7.8, 150 8.7, 300
  9.8; KZRES7 -1400 7.6, -900 8.7, -400 10.7), but the reserves absorb estimate errors that only the link sees: bank 7
  overflowed by 12 bytes at 100/-1100 and at 50/-1400, bank 4's row-31 holes fragmented at KZRES46 0 and 100 (`stock bank
  4 has no room` with 200 bytes free in 3-14 byte pieces).  150/-900 links (banks 4/5/6 free 209/520/866).  They are now
  in `tools/kzres.txt`, which kzpart reads as its defaults, so a plain link takes the same layout.

### How to re-derive the layout (after a merge or any size change)

1. Fresh weights: `tools/relayout.sh` (profile of the current build -> callw.txt, farw.txt, runsz.txt; it gates).
   With a build whose layout is far off, run it twice (the first profile's weights are right, the sizes are not).
2. `tools/kzlayout.sh` (env RES = reserve pairs "KZRES46:KZRES7 ..." tightest first, default "0:-1600 50:-1400
   100:-1100 150:-900"; SEEDS, IT, KEEP, J).  In a scratch root (build/kzl, build/out untouched; one run at a time, a
   lock dir build/kzl.lock): dumps the problem (KZJSON), anneals it under each pair (kzsa.py, starting from
   tools/kzseed.txt), links with that pair and its candidates (KZCANDS), and the first pair that links writes
   tools/kzseed.txt (the linked partition) and tools/kzres.txt.  About 5 minutes a pair at load 150.
3. `POISON=0 ./gate.sh`, `./gate.sh`, farcheck (and --all), `PROFFLIGHT=1 tools/z80flow/profile.sh` then
   `tools/parity/xings.py` for the crossings; the session replays (tools/parity/replayall.sh on a frozen build).
4. If code grew enough that no pair links, try looser pairs (RES="200:-800 250:-700"), or find bytes (b7x.txt runs,
   SZQ4=0's 960 bytes of tables).
To look at a problem by hand: `python3 tools/parity/kzsa.py build/kzl/kz.json OUT [start files]` prints the best cut
and its cut edges; `KZCANDS=a,b KZSTOP=1` on a link prints each candidate's legality (`kzpart: as given ...`).


### Tried and dropped
- Tighter reserves (layouts annealed under them, cut 7.0-7.3): 0/-1600 and 50/-1400 overflow bank 7 (`ASSERT
  $<=0x10000`, by 12 bytes at 100/-1100); 0/-1100, 100/-1100, 150/-1100 and 150/-1000 fail bank 4's packing around its
  row-31 holes (`stock bank 4 has no room` for 17-31 byte items with ~200 bytes free in pieces of 3-14).  150/-900 is
  where the estimates hold; bank 7 ends at &FFAC (84 free) and fixed RAM has 31 bytes left.
- The empty interrupt handlers through the I register (`LD A,n : LD I,A`, 3 NOPs, against `LD (zirqj),A`, 4): each
  handler that changes I needs its next vector already in place at I*256+&FF, and zirq1/zirq5 (BC only) can only write
  a word; the chain closes only with A saved in those two (+2 each).  At most 3 NOPs a frame (9/iter), six vector words
  across page boundaries in bank 0: left.
- zd thunks into bank 7 with the configuration as an immediate (`LD BC,&7Fxx`, 3 NOPs, against `LD BC,(zxs)`, 6): the
  thunk copies live in the caller's bank, which is not mapped when the frame layer changes X: about 8 NOPs/iter, left.

### What remains in this area
- Room for the crossings left: mzqc/mzTL (40_logic.py XDATA at &BC00, 768 bytes, read only by bank 4) as bank 4's own
  data would give bank 7's pool 768 bytes (LB6_8915 with LB6_886D: ~0.96 calls/iter); SZQ4=0 (the disc agent's tables
  out again) frees 960 for the same at the tables' cost (-195): not worth it.  LM_282B (7,025 bytes bound by plain
  references in the logic code) -> LM_2FCF 1.17/iter: an @C/@J at the binding sites would let its hot part move.
- After the merge: run tools/relayout.sh, then tools/kzlayout.sh, then the checks (section 2's recipe).
