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

## 2. Far calls and the layout (commit 2)

(see below: filled in with the final numbers)
