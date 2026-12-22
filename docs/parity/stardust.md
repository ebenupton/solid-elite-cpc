# Stardust for speed (role parity/stardust, 22 December 2026, on master 52bcaa8)

Area: STARS1 (the front view's native loop, 40_logic M 392C-3B69).  Target given: 1,400 NOPs/iter out of ~6,900
(the back-ported Master's stardust is 5,560).  Reached: **6,928 -> 6,103 counted (-825)**, gate POISON=0
59,067 -> 58,287 (-780).  The loop is ~275 NOPs a star now (345 before; the Master ~278 as cycles / 2), with ~200 NOPs of
set-up, the table fills and the rare paths on top.

Method: flight-only PROF/PROFCNT of each build (PROFFLIGHT=1), annotated per listing line of the override
(scratch build/sd/ann.py: TAG="M:392C-3B69"), and the BBC gate trace (ref/gate/snaps.bin) for what the frame
constants do: 20 stars every iteration (front view throughout), DELTA = 38 in 88% of them (q = 64*DELTA/z is 10..63:
no small-q shortcut), ALP1 changes in 60% of iterations but jitters between neighbours, BET1 is 0..7 and changes in
14%, 1.85 respawns and 1.1 DVID4-path stars an iteration.

## Done
| change | NOPs/iter counted | bytes |
|---|---|---|
| The roll's two products m*alpha from the alpha's own table (mzAT0-3: 128 words, lo at 2m, hi at 2m+1; one LD/ADD pair a byte, 12 NOPs, against two quarter-square lookups, 28).  Four page-aligned tables, slot = alpha AND 3, tag per slot: the gate's 5,984 alpha changes cost 1,472 fills (0.148/iter).  A fill is 128 PUSHes of a running product (ADD HL,DE : PUSH HL, 7 NOPs a word), SP in the table with interrupts off in four windows of 32 words (~250 NOPs each: T_STARERASE's POP read is ~225; SPOK mzAT0-3), ~1,010 NOPs | -545 gross, +150 fills | +1,024 data, +~60 code |
| The table's page is loaded once a rotation (mz4h, mz5h), not in each of the four sign cases: 2 patches an alpha change, not 8 | -14 | -12 |
| The pitch term 2*hi(m*beta)^2: beta <= 8 makes hi <= 3, so the term is 0, 2, 8 or 18 by thresholds on 2m (mz_t, mz_t2, mz_t3, patched per beta from mzthr's three rows); +2 is INC HL : INC HL.  No product (it was two table differences and a square, 32 NOPs, for 6.7 stars an iteration); beta >= 9 keeps the general product (mz6g; never run in the gate) | -160 | +45 |
| The roll's zero-magnitude test (AND 127 : JR Z, both rotations of every star) only where a zero matters: with the table's P[0] = 0 the add to a positive D and the subtract from a negative D give the 6502's result by themselves, the add to a negative D tests A, the subtract from a positive D meets it at a zero result only (mz4y/mz5y: L = 1) | -118 | +6 |
| The roll's sign dispatch on the carry of src + src (ADD A,A : JP C / JP NC patched by the roll's sign), which also leaves the table index 2m: AND 127 : CP src : JP M and the later ADD A,A are gone | -109 | -4 |
| The subtract-from-positive case leaves by JR Z (hi = 0: its own test) : JP P, not JP M : OR E : JR NZ | -18 | +9 |
| x = -0 after a skipped pitch term (the 6502's add of +0 makes it +0): no test on the way (LD A,H : CP &80 : JR NZ for 13 stars an iteration).  The private mzXS (LX_0500) has 0 at &80, so such a star leaves by the x kill, where lz_kx (LD A,L : ADD A,A : JP NZ,lz_ks) puts it right: screen x &80, SX = 0 when SXL = 0.  The pitch skip falls into the store (mz6k : mz6d); the pitch cases are out of line | -60 | +20 |
| IX = &0C00 + y (it was SX + y): IXL is the loop count (DEC IXL : JP NZ; no ADD A,&60 / DEC A, no LD A,IXL : CP &A0 at the off and respawn ends), the six arrays at -96..+9 | -55 | -12 |

Gate POISON=0 59,067 -> 58,611 (the tables with a plain-store fill, the pitch thresholds) -> 58,407 (the PUSH fill,
the zero test, the pitch skip, IX, the subtract's exit) -> 58,287 (the page once a rotation, the carry dispatch); counted
(the override's own NOPs/iter in the flight profile) 6,927.9 -> (not profiled) -> 6,226.2 -> 6,102.7.  The rows above
are path counts times the profile's executions (they sum to ~-910, with +18 for the Y MAC's LD H where a DEC H was);
the profile's -825 is the figure.  Banks 4/5/6 free 554/323/1,776 -> 832/398/314, bank 7 122 -> 170
(the partition moved the stardust from bank 6 to bank 4; the 1,024 bytes of tables are the cost).
live+POISON pass, farcheck 0 / --all 0.  The 39 session replays were started and stopped at the handoff: NOT run.

One line outside the area: tools/link_tail.py `_stkpack` `size()`: an aligned code unit's size, measured between its
markers in the previous pass, held the pad its ALIGN made where that pass put it (up to 255 bytes a unit, 4 units
here), so the second pass saw bank 4 overfull, and its NO ROOM warning fails the link though the later passes fit.
The pad at the previous place ((-start) AND mask) is subtracted for 'run' items: 0 once a unit is placed.
And one in tools/farcheck.py: a thunk body ended at RET or JP only, but a G thunk ends LD HL,t : JR kzg<s>_<k>_<n>,
so the last thunk's body ran on into the routine the link put after it (here LB4_825D), whose CALL dzlg then counted
as an unknown callee reading B': three false ENTRY findings on this layout.  JR ends a body too.

## Tried and dropped, priced and left
- **A private interleaved (or page-aligned) working copy of the six arrays**: read by POP it is 9 NOPs a star against
  30, but the gate compares SX..SZL every iteration, so all 120 bytes go back each iteration: by IX that is the 30 NOPs
  a star saved by the PUSH write-back, by a de-interleaving pass 4.5 NOPs a byte (540).  Nets 0-80.  SP cannot live in
  the arrays (or the star records) with interrupts on either: cpce's WILD check allows a stack trick only with
  interrupts off inside a SPOK range, and the vsync interrupt maps the sound's bank at &4000 and pushes ~25 bytes.
- **Absolute operands (unrolled, or patched per star)**: LD r,(IX+d) is 5 NOPs, LD A,(nn) : LD r,A is 5 too: an
  absolute address only wins when A is the register wanted, ~1 NOP an access for 9K of code.
- **Column passes (HL/DE/BC walking one array each)**: every pass needs its q, its carry-in and the other
  coordinate's high byte from a temporary column (3 NOPs to write, 3 to read) and its own loop end; the z pass alone
  comes out at 40 against 34.  The Y and X chains use both register sets whole.
- **Star records by PUSH** (R_SS/R_SX/R_SY interleaved, SP in the record buffer for the whole loop): 13 NOPs a star
  (195) but SP is outside the stack with interrupts on (WILD), and five files change (20_raster, 21_raster2, 50_b4,
  66_gB6S's LDIR of the R_SS column, 67_gB6F, 72_gM).  R_SY within IY's reach alone is 2 NOPs a star (30).
- **Tables for q*m** (the two MACs, 82 NOPs a star, the largest block left): q is per star (64*DELTA/z: 54 values
  in an iteration at DELTA 38), 256 bytes a q.  The MAC itself (two 16-bit table adds, 26 NOPs) is at its floor: with
  16-bit loads and ADD HL,DE it is 33.
- **A table for the pitch term or for y - beta*256 per beta**: a rebuild is 130-270 NOPs/iter at beta's 0.14
  changes an iteration; the thresholds have no rebuild.
- **More alpha tables**: 8 slots halve the fills (-75) for another 1,024 bytes; 3 slots (alpha MOD 3) give 256 bytes
  back for +55.  mzatp/mzatg and the AND 3 are the only places that know the count.
- **Lazy table entries** (a tag a word): the test is 6 NOPs a lookup, and 60% of iterations start cold.
- R_STARPLOT: the indexed loads are 1 NOP a star over absolute ones (the 20-copy unroll was traded for 1.2K bytes
  in the size rounds); the erase list is already POP-read.  A POP-read of the star records would let an interrupt
  write over them (they are read again by f_slot).

## What remains against the Master's 5,560
~540: the index tax (14 IX/IY accesses a star, 70 NOPs, against the 6502's (abs,Y)), which nothing above removes
while the arrays are compared state in the BBC's layout; the table fills (150) and the alpha set-up (40); the
DVID4-path stars (1.1 an iteration through zm3h, ~120 over the normal path).

## Round 2 (the second agent, from df0e218)
First the predecessor's state: its build replayed IDENTICAL in the 9 sessions run on it before the round was cut
short (cs2 cr3 cr2 dj1 dd1 dm4 dm5 dm7 dn1); the 39 were then run on this round's build, which holds all of it: 39 IDENTICAL.  live+POISON pass, farcheck 0 / --all 0.

Gate POISON=0 58,287 -> 58,181 (-106); counted (the override, flight profile) 6,102.7 -> 6,017.1 (-86), plus pxpat's
body (outside the override, ~23).  Override 1,626 -> 1,636 bytes.
| change | NOPs/iter (path count x executions) | bytes |
|---|---|---|
| y - beta*256 dispatched by BIT 7,D : JP Z/NZ (patched by BETA's sign) instead of LD A,D : XOR n : JP M; for BETA = +-0 the same six bytes hold LD A,D : ADD A,A : OR E : JP NZ,lz_z8 | -20 | -1 |
| the opposite-sign case's usual result (\|y_hi\| > beta) by lz_o8f: LD A,D : SUB beta+1 : JP C / JP P (by BETA's sign) : INC A, falling into the store; the general lz_o8 only when \|y_hi\| <= beta | -18 | +10 |
| set-up: BET1 and BETA by one LD HL,(66) and two compares (their patch blocks out of line, mzs_bc / mzs_ec, one BETA cache for the two old ones); NOSTM stored without the LD A,E | -15 | +5 |
| the q-cache marker check (lz_z2) reads the marker through a patched LD A,(nn) (mzzk; lz_r stores its HL there, lz_clr points it at lz_tw+1) against a patched CP (mzzc) | -10 | -6 |
| alpha set-up: the slot's tag and page from one page (mzatg/mzatp after mzdc: OR 132 / RES 2,L), lz_st4 restored only when the old alpha was 0 | -12 | -5 |
| X stays in DE through the pitch store (no EX DE,HL on the skip path; the rare pitch cases end by mz6h: EX DE,HL) | -6 | +3 |
| DVID4 cache mzdc page aligned after mzAT3 (lookup by L alone, INC L); Q (121) stored only on the DVID4 call path (lz_vd) | -12 | -6 |
| respawn screen y from the private mzYS (one CP &C0 for off) | -8 | -9 |
| pxpat (LM_2FA4) called only when LM_283B is not already &21 (pxpat writes its three stores alone and together; STARS1 runs only with QQ11 = 0) | ~-23 (outside the count) | +3 |
Tried and dropped this round: zm3h in line twice on the DVID4 path (-22) and the fill unrolled to 32 PUSHes a window
(-10): with them (+~100 bytes) the partition moved, the runtime overflowed (KZFRES retry) and the gate came out at
58,604 (+317) though the stardust itself was faster; without them 58,181.  Priced and left: the pitch test on L = 2m+1
(the rare paths pay back the 1 NOP), ALP2+1 = ALP2 XOR &80 (one compare: -7, it holds in the gate but the side views
swap these), fill on second use with a neighbour's table plus m (-27 at best, a second roll variant), 5/6 slots.
The partition at this build: banks 4/5/6 free 552/374/487, runtime 1 byte (the link's own search; the layout's
relayout redoes it).
