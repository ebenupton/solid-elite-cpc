# Parity round, game logic and maths (role logic, 22 December 2026, on master 52bcaa8)

**Status (second agent, same day): verified and committed in steps; see "Second pass" below for the figures and the
checks each commit had.  The sun's partial MALC copy of the first pass failed the session replays (INWK+10..21 live after
the sun's pass) and is gone: the sun takes the full copy and keeps its direct MV40 path.**

Area: the flight loop's logic in bank 4 and main RAM less the stardust (MVEIT / MVS4 / MVS5, TIDY, NORM, the multiplies
and divides, LL9's maths, DIALS, SCAN, the lighting, the MALC / MALW slot copies).  Files: 40_logic 50_b4 52_b4light
53_b4misc.  Target: the back-ported Master (55,358 NOPs/iter); this area was priced at ~13.7K against ~12.7K.

Method: flight-only PROF / PROFCNT (PROFFLIGHT=1) of the gate, every listing line annotated (scratch build/s: ann.py from
the parity role, byovr.py / bylab.py / labs.py / kinds.py: NOPs per override, per label, per instruction shape), set
beside the Master tip's profile by label (elite_master_bp build_bp/runs/p_s11).  Counted = the annotation's sum over
this area's overrides (the stardust's M:392C left out), base against tip.

## Where the area's NOPs are (base, 13,986 NOPs/iter counted)

| part | CPC NOPs/iter | Master cycles/2 | notes |
|---|---|---|---|
| MVS4 (czv4, czmad, czmadd; 2.55 calls, 27.8 MADs) | ~1,900 | 1,604 | 26 NOPs a multiply-add is the floor of two 16-bit table reads; the rest is the sign dispatch (9), CALL/RET (8) and INWK traffic (13-16) |
| MALC + MALW (3.5 slots) | ~1,280 | ~890 + the MAL loop | 4 NOPs a byte in (POP / LD (nn),HL), 5 out (LDI): the floor for a full copy |
| MVS5 (planet 6 pairs, ships 1.5) | ~830 | ~1,120 | ahead |
| MVEIT's moves (MV30, MV40, MVT1/3/6, the 24-bit products) | ~1,750 | ~1,250 + MULT3 660 | ahead |
| LL9's maths, DVID3B2 (3.0 calls), PROJ | ~2,000 | (spread) | ships are drawn 0.12/iter; the divides are the planet's and sun's |
| lighting (lv_rot, lv_ll) | ~550 | 617 | par |
| TAS2 + NORM (compass and TIDY) | ~640 | ~700 | par |
| SCAN (deferred erase pair) | ~510 | 276 | the CPC makes the blip position twice a ship (old and new) to cancel the XORs; the Master does not defer |
| DIALS, compass dot, main loop glue, keys | ~1,500 | | G1's skips are here already |

No routine has a gap that a rewrite closes: the hot code is already register arithmetic over quarter-square tables.  What
is left over the Master is (a) size-driven calls (czmad, czcv5p/s, czmadd: 386 + 1,290 + 1,004 bytes were taken out for
+70 / +136 / +76 NOPs; buying them back costs 5-13 bytes a NOP) and (b) generic paths taken by objects whose kind is
known (the planet and the sun are 2 of the 3.5 slots an iteration and went through every ship test).

## Done

| change | counted NOPs/iter | bytes |
|---|---|---|
| czmadn (MVS4's first MAD of a pair, the negated a): its own same-sign body, the negation is the sign test's other branch (JP P,czmadd), no XOR &80 | -28 (13.9 pairs x 2) | bank 4 +38 |
| czcv5p / czcv5s (MVS5's pair, 7.5 calls): written out instead of cut from the inline text; \|x\|>>k is PUSHed once and POPped where it is used (BC for the subtract with y's sign in A', HL for the add), x' waits in DE (no EX (SP),HL : POP DE); the carry and negative-result tails out of line; the t = &80 half ends RET NC | -68 (9 a call) | ~0 |
| MALW's tail for TYPE < 0 (zmw_donen): no close-object test (INWK+31 AND &A0 OR the three high bytes): M:3179 sends TYPE < 0 to MA65 = MA26 either way | -40 (20 x 2 slots) | -14 |
| MALC saves SP once a pass of the slot loop (at MAL1, into zm1_sp's operand), not at every slot | -15 | 0 |
| LL9 for TYPE < 0: zmw_ll9n calls PLANET (B4:9C99) itself with A = X = TYPE, not LL9's head | -10 | +4 |
| MV40: the dead LD H,HIGH(mzTL) (each dzm24 step loads H) | -4 | -2 |
| TAS2: the shift count on A = OR of the three high bytes (ADD A,A for ADD IX,IX); all three 0: the low bytes move up at once and are shifted alone | ~-25 | ~0 |
| the planet's MV5 (bzMV5p): bit 4 set, then SCAN's TYPE < 0 exit in line (A = &10, X = TYPE, F as czscan_d -> bzscan leaves them), no czscan_d / bzscan | -26 | +20 |
| lv_mul's m * u_hi from the stardust's symmetric table mzTL (m <= 63, u_hi <= 128: no 9-bit index) | -31 (9 x 3.44) | ~-8 |
| the sun (slot 1, outside TIDY's iteration, INWK+31 AND &A0 = 0): calls MV40 itself (MVEIT's head would test the same three things) and comes back to MALW's nine bytes without zmw_neg's tests.  (Its partial MALC copy, bytes 0-9, 12-13 and 26-36, failed the sessions and was replaced by the full copy in the second pass: see below) | ~-30 with the full copy | |
| the planet: INF = K% without the malct lookup; with INWK+31 AND &A0 = 0 outside TIDY's iteration it calls MV40 itself and comes back to MALW's planet copy (zmw_pl2) | ~-20 | +~40 |
| ships: MAL2e's exit calls MVEIT from its own copy of MA21's head (zmw_sh0): no TYPE test after MVEIT | -12 | +14 |

### INWK+13 (&A9): why the sun's partial copy failed the sessions, and the fix

The first version (9ebf72b) left the planet's byte in INWK+13 while the sun was in INWK, passed both gates, and differed
from the BBC in the session replays in that byte alone on the iterations where the liveness mask has it live.  The
reader (replay_bbc.mjs RWATCH=a9 on cs2, iterations 7639-7644) is pc &2A2A, in SOINT: the 6502 skips SOUL4's LDA #0
with EQUB &2C, which makes it BIT &00A9.  Nothing reads the flags (CLC and ADC follow), but the read is a read to the
liveness masks, so INWK+13 is compared at every snapshot after which a sound interrupt takes that path before the next
MALC writes it.  It is not a game dependency; the sessions' IDENTICAL needs the byte all the same, so the sun's copy
takes bytes 12-13 too (one POP pair, 8 NOPs).  Any other partial INWK load has the same trap for &A9 only.

## Second pass (the second agent, 22 December 2026)

Gate (POISON=0) and counted figures, each on the cumulative tree.  "Counted" is the flight profile (PROF/PROFCNT,
PROFFLIGHT=1) of that very build, summed over this area's overrides less the stardust (build/s/kinds.py).

| step | gate POISON=0 | counted | bank 4 free | checks |
|---|---|---|---|---|
| fleet start (master 52bcaa8) | 59,067 | 13,986 | 554 | |
| first pass as handed over (tip 398f231, with the sun's partial MALC) | 58,713 | 13,616 | 592 | both gates, farcheck 0/0; sessions: dj1 dm4 dd1 dm7 dn1 eq1 kc3 mf1 DIFFER (INWK+10..21) |
| the sun's MALC back to the full copy (its direct MV40 path kept) | 58,770 | 13,680 | 643 | POISON=0 gate |
| MV30's rotation in the shadow set; DVID3B2's HL entry for PROJ | 58,654 | 13,571 | 662 | both gates, farcheck 0/0, 11 sessions IDENTICAL (dj1 dm4 dd1 dm7 dn1 among them) |
| lv_rot's middle value in DE; MVT1 in line in MV30's speed step; czscan_e and czv4 in line at their only calls | 58,605 | 13,520 | 605 | both gates, farcheck 0/0 |
| SPS2 (compass, B4:9A32) in line at both of its calls | 58,589 | ~13,509 (*) | 522 | POISON=0 gate |
| lv_rot jumps to lv_ll at both exits (its only caller CALLed it, then JP'd to lv_ll) | 58,609 (**) | ~13,504 (*) | 770 | both gates, farcheck, the 39 sessions: see the commit |

(*) From these two builds on the counted figure moves with code the partitioner places after an override (other roles'
routines are then summed into this area's overrides by the annotation): the two changes are -11 and -5 by their own
lines.  (**) +20 on the gate for a -5 change: kzpart chose another partition on this link (bank 4/5/6 free 522/1,044/756
-> 770/506/1,005); the whole flight profile moved +5.  Relayout noise, kept as a sound change.

### The sun's partial copy, again

With bytes 12-13 added (the &A9 fix of the first pass) the sun's partial MALC still failed eight sessions: at the
snapshot after the sun's pass INWK+10..21 (its orientation vectors) are live, and the partial copy had left the planet's
there.  The gates do not show it.  The sun now takes MALC's full POP copy (zm1_inf, with E = 1 as the marker that
survives the copy) and still goes from zm1_neg straight to MV40 and MALW's nine bytes (zm1_sf): +57 on the gate against
the partial copy, still ~-30 against the generic path.

### What each change does

- **MV30's rotation (ships, 1.45/iter): one EXX each way, the products in DE.**  mu16 (the 16 x 8 product) used to end in
  P (&0D/&0E), MVT6 (bzmt6) read P back, stored its result in P, and every product was wrapped in its own EXX pair.  Now
  the whole rotation runs in the shadow set (C' = q, B' = the term's sign): mu16r leaves (P+2 P+1) in DE, the MVT6 steps
  are in line (same sign: LD HL,(coordinate) : ADD HL,DE; the other sign through bzrn), czrot3 adds DE straight to K2.
  P's intermediate values were dead (each overwritten by the next product or by the end, and read only by this code);
  the end stores P as the 6502 leaves it (x, or the coordinate when ALP1 = 0).  bzmt6 is gone.  ~-100 counted, -19 bytes.
- **DVID3B2's czdvh entry**: PROJ has just stored (P+1 P) from HL; it enters after DVID3B2's LD HL,(12) (PLANET, a
  far-capable @C, keeps the memory entry).  -10.
- **lv_rot**: the middle value waits in DE (bzlvm's products are in the shadow set; main DE is untouched) instead of
  the B4 workspace word BE62 (not compared state).  -8.
- **MV30's speed step (_fml)**: MVT1 in line, the other sign out of line and back by JP; the low byte's address by LD L.
  About -3 a step (both signs), 4.4 steps/iter.
- **czscan_e and czv4 in line** at their only call sites (bzMV30's head, bzMV45b): no CALL/RET; czv4's BETA = 0 exit
  out of line.  ~-10 and ~-20.
- **SPS2 in line** at both calls in the compass (LB4_9A60): -8 a call, +~38 bytes (the routine stays for its label).
- **lv_rot's exits** go to lv_ll by JP (its only caller, B4:BBC3, now jumps to it): -5.

### Tried in this pass and dropped

- MVS4 vector by vector (alpha and beta per vector, BETA's m in the shadow set, the y word kept in DE across the two
  rotations by PUSH / EXX : POP): built and measured, 674 -> 675 counted.  Keeping y in a register saves one 6-NOP load and
  one 6-NOP store a vector, but the PUSH / POP and two EXX cost 9: 3 a vector, eaten by the set-up.  (An earlier estimate
  of 15 a vector counted the y traffic twice.)
- The planet's two MVS5 rotations by component (roofv k is x in both pairs k, so x' stays in DE; the second call through
  a czcv5q entry reading the sign from IXL): measured -20 counted, but +170 bytes with the fallback for a zero counter
  and the duplicated shift head (8.5 bytes a NOP).  Not kept.
- MV40's K2 (148-150) in registers for step 3: the three reloads cost 16, the PUSH / IYH saves cost 14.  ~0.
- dzm24's dispatch reused within an MV40 call (step 1's target patched into step 4's CALL, step 2's into step 3's): the
  m >= 16 entries need A = the target's low byte, so the patch must carry A too; ~-2 a call.  Not made.
- SCAN's bzscan entry without PUSH AF / POP AF (XOR A recreates the entry flags of czscan_d's OR A): -5 for a second
  entry; not made.

## Tried or priced, and left

- MVS4's MADs in line again (12 sites): +490 bytes for ~-70 (the opposite-sign half still calls czmadd): 7 bytes a NOP.
- MVS4 with the target in HL and the table pointer in DE (LD HL,(nn) is 5 NOPs, LD DE,(nn) 6): the subtract of the
  second table entry has no SUB (DE); the two extra moves cost what the loads save.
- MVS4 per vector with SP in INWK (POP the three words, both rotations, PUSH them back, interrupts off): the loop's
  skip to the next vector (9), the two (m, sign) reloads a rotation and the DI / SP set-up leave ~60-100 of the ~280
  the traffic costs, for a new 300-byte routine; with every MAD in line ~250, at +250 bytes.  Not made.
- MVS4 by a per-frame product table for alpha or beta (one read a MAD): ALPHA changes on 60% of the gate's
  iterations and BETA on 15%; a rebuild (128 entries, ~1,000 NOPs) costs more than alpha's reads save, and beta's
  net is ~50 for 256 bytes of RAM.
- A cache of the compass or of the scanner blip keyed on the position's high bytes: the gate rolls on 92% of its
  iterations, so the planet's x_hi / y_hi change nearly every iteration; no hits to speak of.
- SCAN's pair recording the raw position words instead of the blip (one czspar a ship less when the blip is
  unchanged): comparing six bytes costs what czspar costs, and Y2 (&4D) must still be left as SCAN leaves it.
- MALW for the planet by POP from INWK (8 NOPs a word to K%'s fixed addresses): -19 for +79 bytes.
- MALW for ships by PUSH (4.5 a byte): the SP set-up takes the 18 NOPs it saves (as the parity role found).
- DVID3B2 (3 calls, ~200 NOPs each) and NORM's three TIS2 divides by logs or reciprocals: the quotients must be exact
  floors, so each needs a check multiply; nothing left of the ~15 NOPs a divide.
- MALC skipping the planet's and sun's unused words (bytes 32-35): 10 NOPs, and INWK would keep the last ship's
  values there: the &A9 kind of risk for nothing.

## What remains against the Master

Counted ~13.5K (from 13,986) against the Master's ~12.7K (cycles / 2): ~480 of the ~1,300 gap is gone, ~800 left.  The
gate went 59,067 -> 58,609 with this area's changes alone (the other roles' work is on their own branches).  What is
left, as both passes found it:
- the slot copies (MALC / MALW, ~+350): 4 NOPs a byte in by POP, 5 out by LDI, already the floor for a copy;
- MVS4's traffic and calls (~+250): 12 MAD calls of 8 NOPs and 6-NOP word loads / stores; bytes buy it back at 5-7 a
  NOP (in-line MADs), and the vector-by-vector order measured 0 (above);
- SCAN's deferred pair (~+200, which the frame layer's dashboard rows pay back);
- many 5-20 NOP items of the kinds done in the second pass (a CALL / RET at a single call site, a value passed through
  zero page between two hand-written routines).  The candidates left of that kind are listed in HANDOFF-logic.md.
Closing the rest needs ~1.5K bytes of bank 4 for in-line MADs and MVS5 pairs, or a change of representation (INWK as a
pointer, not a copy), which is a redesign of every reader.
