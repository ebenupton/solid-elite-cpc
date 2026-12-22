# Parity round, game logic and maths (role logic, 22 December 2026, on master 52bcaa8)

**Status: work in progress, handed off (see HANDOFF-logic.md).  Only the POISON=0 gate has been run, and not on the last
three edits; the live+POISON gate, farcheck and the 39 session replays have not been run on any of this.  The "counted"
figures below are instruction counts times the base profile's execution counts, not a tip profile.**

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
| MALC for the sun (slot 1, outside TIDY's iteration, INWK+31 AND &A0 = 0): bytes 0-9, 12-13 and 26-36 only (the reverted 9ebf72b, with bytes 12-13 added: see below); that sun then calls MV40 itself (MVEIT's head would test the same three things) and comes back to MALW's nine bytes without zmw_neg's tests | ~-80 | bank 4 +~100 |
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

This area would be ~13.6K (estimated, once the changes are verified) against the Master's ~12.7K (cycles / 2).  The rest of the gap is the slot copies
(MALC / MALW, ~+350: the Z80 has no 3-cycle zero-page store to set against LDI's 5 NOPs a byte and the copy is already
POP-driven one way), MVS4's traffic and calls (~+250: bytes buy it back at 5-13 a NOP), and SCAN's deferred pair
(~+200, which pays for itself in the frame layer's dashboard rows, not here).  None of it is a routine written badly;
closing it needs either ~1.5K bytes of bank 4 for the in-line MADs and MVS5 pairs, or a change of representation
(INWK as a pointer, not a copy), which is a redesign of every reader.
