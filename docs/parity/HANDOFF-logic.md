# Handoff: parity round, game logic and maths (role logic)

Branch `worktree-agent-aa58e26effc897ee6`, from master 52bcaa8.  Files touched: tools/ovr.d/40_logic.py, 50_b4.py,
52_b4light.py, 53_b4misc.py.  Analysis and the per-change table: docs/parity/logic.md (read it with this file).

## State at handoff

Everything is in ONE work-in-progress commit (the tip).  Nothing is split by change.

| check | state |
|---|---|
| POISON=0 gate | PASS at 58,746 (base 59,067) for every change EXCEPT the last three edits (below) |
| last three edits | NOT linked: the planet's direct path (zm1_ng planet branch, zm1_neg's MV40 call, zmw_pl2), zm1_far moved up to just after zm1_sun, ships' zmw_sh0.  The first link with the planet path failed (JR C,zm1_far out of range, +156); the zm1_far move is the fix, by a hand count of bytes (JR ~107), not yet assembled.  The gate that would have tested them was killed in its link stage for the handoff |
| live+POISON gate (./gate.sh) | NOT run on any change |
| farcheck.py, farcheck.py --all | NOT run.  New far-capable sites to look at: `@C bzmv40` (twice) and `@C LB4_9C99`, `@C LB4_B59D` in 40_logic's M:3113 and M:315D overrides, each followed by EX AF,AF' as the old code was |
| 39 session replays | NOT run |
| tip profile (counted NOPs) | NOT made; build/s/prof2.bin / cnt2.bin do not exist |

Gate (POISON=0) history, each on the cumulative tree: 59,067 base -> 58,838 (czmadn, czcv5, zmw_donen, SP once, LL9
direct, MV40's LD H, TAS2, bzMV5p) -> 58,804 (+ lv_mul by mzTL) -> 58,801 (+ the sun's partial MALC; the layout moved
~1.1K bytes between banks 5 and 6 on this link, so the figure is noise) -> 58,746 (+ the sun straight to MV40 and to
MALW's nine bytes).  Bank free at that build: 4/5/6 = 652/436/1,345 (base 554/323/1,776: kzpart moves pieces as the
bytes change; link.py relinks itself with KZFRES 80 on "runtime overflow by 1 bytes", which is normal).

First thing to do: `POISON=0 ./gate.sh`.  If the link fails on a JR, the three last edits are the suspects (all in
40_logic.py: search "parity round").  If it must be cut back, the 58,746 state is the tip minus: the zm1_ng planet
branch (JR C,zm1_sn .. JP zm1_inf), zm1_neg's planet test block (back to LD DE,255 : @C LB4_B59D : EX AF,AF' :
LD DE,(56) : LD HL,133 : JP zmw_neg), the zmw_pl2 label, zmw_sh0 (and M:3130's @J P back to LM_315D); zm1_far's place
does not matter then.

## Profile of the area (base 52bcaa8, flight only; 13,986 NOPs/iter counted less the stardust)

Executions an iteration: 3.55 slots (planet 1.0, sun 1.0, ships 1.55); MVS4 2.55 calls (planet + ships), 27.8 MADs
(13.7 same sign, 14.1 opposite); MVS5 pairs 6.0 planet + 1.5 ships; DVID3B2 3.0; NORM 1.5; TAS2 1.08; lv_mul 3.6;
SCAN draws 0.49; ships drawn by LL9 0.12.

| label(s) | NOPs/iter | exec/iter |
|---|---|---|
| czmad (+czmadn 28) | 606 | 27.8 |
| czmadd + czg20 | 599 | 14.1 |
| czv4 + czv4b (MVS4's loads, calls, stores) | 632 | 2.55 |
| zm1_c / zm1_inf / zm1_sp (MALC) | 732 | 3.5-4.55 |
| LM_315D.. (MVEIT call, MALW's LDIs: ships 37, planet 30, sun 9) | 366 + 170 + 70 | 3.55 |
| zmw_done / zmw_donen / zmw_t.. (tests after MALW, LL9 call, loop) | ~400 | 1.55 / 2.0 |
| czcv5p + czCV* (planet MVS5) ; bzNZp185/186 (its call sites) | ~720 ; 211 | 6.0 ; 1.0 |
| czcv5s (ships) | ~120 | 1.5 |
| bzmv40 .. czz17 (MV40: planet and sun) | ~600 | 2.0 |
| bzMV30 .. bzm14 (ships' MV30 and rotation moves) | ~1,000 | 1.55 |
| LB4_949F (DVID3B2) | 597 | 3.0 |
| LB4_A3F1 (NORM, three TIS2) ; bzta0-2 (TAS2) | 463 ; 175 | 1.5 ; 1.08 |
| LB4_BD52 + bzlvm (lv_rot) ; LB4_BD26 (lv_ll) | 470 ; 79 | 0.97 / 3.6 ; 1.0 |
| SCAN: czscan_e, czscan_d, czspar, bzscan, czsdf.. | ~510 | 1.55-3.0 |
| DIALS (B4:8D0C) + compass dot (9A84) | 415 + 126 | 1.0 |
| LB4_B59D (MVEIT's head) | 130 | 3.55 |
| M% head (M:2FCF, 3028) | 233 | 1.0 |

By instruction shape: LD A,(nn) 1,095 NOPs (280 an iteration), LD (nn),A 568, CALL 556 (113), LD (nn),HL 525, LDI 488.
Master by label for comparison: build/s/master.lab (from mprof.py); its MVS4 is 1,604, MALW+MALC ~890, SCAN 276.

## The changes (all in the one WIP commit)

See docs/parity/logic.md "Done" for what each does.  Counted = instructions removed x the base profile's count
(estimates until a tip profile is made).  Checks: G0 = POISON=0 gate passed with it in the tree.

| change | file | counted | bytes | checks |
|---|---|---|---|---|
| czmadn's own body (JP P,czmadd) | 50_b4 | -28 | +38 | G0 |
| czcv5p / czcv5s rewritten (_cv5s) | 50_b4 | -68 | ~0 | G0 |
| zmw_donen without the close-object test | 40_logic | -40 | -14 | G0 |
| SP saved once at LM_3113 | 40_logic | -15 | 0 | G0 |
| zmw_ll9n calls LB4_9C99 | 40_logic | -10 | +4 | G0 |
| bzmv40's dead LD H | 50_b4 | -4 | -2 | G0 |
| TAS2's count on A, byte move | 53_b4misc | ~-25 | ~0 | G0 |
| bzMV5p (planet's MV5) | 50_b4 | -26 | +20 | G0 |
| lv_mul's m * u_hi by mzTL | 52_b4light | -31 | ~-8 | G0 |
| sun: partial MALC (bytes 0-9, 12-13, 26-36), then MV40 and nine LDIs direct | 40_logic | ~-80 | ~+100 | G0 |
| planet: INF = K% direct, MV40 direct, zmw_pl2 | 40_logic | ~-20 | ~+40 | none (not linked) |
| zm1_far moved after zm1_sun | 40_logic | 0 | 0 | none (not linked) |
| ships: zmw_sh0 | 40_logic | -12 | +14 | none (not linked) |

Gate total so far 59,067 -> 58,746 (-321) before the last three; expected ~-350 with them.

Points a reviewer should check by eye, since only the replays would show them:
- SP once a pass: every jump to zm1_c / zm1_inf must be at the stack depth of the last LM_3113 (the loop's own
  jumps: zmw_t, zmw_tn, nz15m; LB4_9E7D enters at LM_3113 itself).  The sun's path restores with LD SP,(zm1_sp+1).
- zmw_donen: TYPE < 0 never needs M:3179 (gmma65 is JR gmma26, the NEWB test the tail goes on to).
- The direct MV40 calls assume, as 40_logic's own comment does, that MVEIT does not change INWK+31's bits 7 and 5
  for the planet or sun, and that MCNT and XSAV do not change inside it.
- bzMV5p assumes TYPE < 0 (it follows JP P,bzhsp9) and sends a pending erase (never expected) on to czscan_d1.
- The planet branch assumes nothing about the slot: C <> 0 takes the table path.
- zmw_ll9n keeps A = X = TYPE at PLANET's entry (farcheck --why LB4_9C99 C reports a conservative read of C deep in
  LOIN, so C is still loaded).

## INWK+13 (&A9)

The sessions compare INWK+13 because the BBC's SOINT executes BIT &00A9 (EQUB &2C skipping SOUL4's LDA #0, pc &2A2A):
a dummy read the liveness masks count.  Found with
`cd tools && RWATCH=a9:7639:7644 node replay_bbc.mjs ../build/s/cs2 7646` on a directory of symlinks to
sessions/cov/cs2 (the replay unlinks and rewrites bbc.snaps / bbc.screens there, so never point it at the shared
session).  Any partial load of INWK must keep byte 13 as the BBC has it; that is why the sun copies bytes 12-13.

## Tried or priced and dropped

In docs/parity/logic.md, "Tried or priced, and left" (MADs in line, HL as MVS4's target, SP-in-INWK MVS4, product
tables per frame, compass / blip caches, SCAN recording raw words, POP-driven MALW, log divides, skipping MALC words).
None of these was built; they were priced from the profile.  Also measured: ALPHA changes on 6,002 of the gate's
10,000 iterations and BETA on 1,498 (ref/gate/snaps.bin, ZP &86 and &42, 2,671 bytes a snapshot), |ALPHA| mostly
8-13, |BETA| 3-5: caches keyed on roll do not hit.

## Open ideas, in the order I would do them

1. Verify what is here (gates, farcheck, replays): ~350.
2. MVS5 planet pairs ordered by component (roll pair k then pitch pair k) so x' stays in DE between the two calls:
   ~-20 to -35, needs the second sign in IXL or a second entry.
3. The planet's MALC as its own POP block from K% with the planet tail after it (no re-test of TYPE at zm1_neg, no
   JP M): ~-10, +80 bytes.  Low value.
4. MVEIT's entry for ships skipping what MAL2e knows: little (the AI / TACTICS tests are needed).
5. MVS4's MADs in line or per-vector with SP in INWK: 70-250 for 250-500 bytes; only if bank 4 bytes are found.
6. lv_mul's low product (u_lo 0..255) cannot use mzTL without the +128m split: ~0.
Beyond these the area is at its floor for this representation (see the last section of logic.md): the brief's 1,000
is not in reach here; ~350 is.

## Commands

    cd <worktree>; mkdir -p build/s build/tmp
    POISON=0 ./gate.sh                      # speed; 6-20 minutes when the machine is loaded (load was 120-190)
    ./gate.sh                               # live+POISON
    python3 tools/farcheck.py; python3 tools/farcheck.py --all
    # profile and gate in one run (the env passes through gate.sh to cpce):
    PROF=$PWD/build/s/prof2.bin PROFCNT=$PWD/build/s/cnt2.bin PROFFLIGHT=1 POISON=0 ./gate.sh
    export ELITE_ROOT=$PWD/
    python3 build/s/ann.py build/s/prof2.bin build/s/cnt2.bin build/s/ann2.txt    # annotated listing + .lab
    python3 build/s/byovr.py build/s/ann2.txt 400 '^(4|5[0-9]|x|7)'               # NOPs per override
    python3 build/s/bylab.py build/s/ann2.txt '^x B4:B6BC' 8                      # per label in matching overrides
    python3 build/s/kinds.py build/s/ann2.txt | head -1                           # the area's counted total (base 13,986)
    sh build/s/v.sh FROM TO                                                       # compact view of ann.txt lines
    sh build/s/replayall.sh                 # the 39 sessions, 3 at a time, summary in build/replays/summary.txt

build/ is not in git: the scratch tools are in this worktree's build/s (ann.py, v.sh, replayall.sh came from
/Users/ebenupton/elite_cpc/.claude/worktrees/agent-a4553472480c01747/build/s; replayall.sh has the worktree path
written into it).  The base annotated listing is build/s/ann.txt.

Traps:
- link.log always shows JR-out-of-range errors and "NO ROOM runtime" from link.py's first passes; only
  "LINK FAILED" / "NO ROOM link: n assembler errors" at the end is a failure (then grep error build/out/elite.lst).
- A link failure costs a whole cycle: count JR distances by hand when adding bytes between a JR and its target
  (the MALC POP block is 72 bytes inside two JRs' ranges).
- Do not edit tools/ovr.d while gate.sh is in its link stage (link.py may link itself again and read the files);
  wait for the "gate mode:" line in the log.
- The replays read build/out and emu/cpca of this tree: no gate or link while they run.
- Gate deltas move ~+-100 with the layout (see 58,804 -> 58,801 above); judge by the counted figure.
- Foreground commands are moved to the background after ~3 minutes; wait with an until-loop on the log and kill the
  waiters afterwards.
