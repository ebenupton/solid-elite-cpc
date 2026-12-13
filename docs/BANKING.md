# Banking plan for a stock CPC 6128, after BBC Master Elite (design, 13 December 2026, on master a152069)

The port runs today on an emulated 512K expansion, with six code segments paged one at a time at `&C000` (link.log
`segs [7424, 14557, 15294, 9492, 5702, 11553]`, 64,022 bytes). A stock 6128 has 64K of extra RAM, banks 4-7,
and only bank 7 can appear at `&C000`. This document maps the BBC Master build's own arrangement (which code and
data lives in which bank, and which bank is paged when) onto the 6128, measures the port's code against it, and
gives the cost and a step-by-step plan. Nothing here changes game code or the link. The one code change on this branch
is a new audit in `emu/cpce.c` (`SCRPC`, below), used for the measurements.

Sources: `solid-elite-bbc-master/docs/memory-map.md`, `renderer.md`, `master-memory.md`, `3-assembled-output/flow.txt`
and the binaries' sizes. For the port: this tree's link (`build/link.log`, `elite.lst`), a gate profile (POISON=0:
58,821 NOPs/iter, the same as a152069's commit message), and the new screen-access audit over the gate and six docked/UI
cov sessions (cs2, eq1, md1, mk1, pn1, px1, 4,000 iterations each, all IDENTICAL).

## 1. How the Master banks its content

| Region | Addresses | Visible | What lives there | Bytes |
|---|---|---|---|---:|
| Zero page, stack, `K%`, `WP` | `&0000-&0CF5` | always | game workspace, dashboard variables (`DASHV`), parked sun | |
| Shared workspace | main `&0E00-&1DE3` | always | the renderer's shared state: per-call inputs, dirty extents, disc rows, stars, text-map flags, `DOSCLI`'s stash | ~4K |
| Glue area | main `&1F42-&295D` | always | the port's code: `to7`/`to4`, 38 stubs into the cold pass and 57 out of it, `TTX66M`, 16 `G_` stubs, 13 `T_` trampolines, text and IRQ hooks | 2,588 |
| Low pass | main `&295E-&2F7B` | always | Elite code that must run with any bank or with shadow RAM paged: IRQ and sound, `CHPR` and its font, `cls`, `WSCAN`, `DELAY`, `NEWBRK` | 1,566 |
| Hot pass, containers 1-2 | main `&2F7C-&3FFF`, `&7400-&7FFF` | only with ACCCON X = 0 | hot game code that never runs while drawing (main loop, `MALW/MALC`, stardust, `TACTICS`, `DOCKIT`, maths) | 4,142 + 3,069 |
| Quarter squares | main `&7000-&73FF` | X = 0 | `QSL`/`QSH` | 1,024 |
| Bank 4, Elite's home | `&8000-&BFFF` | paged whenever game code runs | first the ACCCON X blocks (Master's drawing: `LOIN`, `PIX1`, `TTX66`, `CLYNS`; the CMYK dashboard: `SCAN`, `DOT`, bulbs, `MSBAR`, `DIALS`; `ADDK`; log tables), then the rest of the hot pass (text printers, planet and sun, main game loop, ships), then `L_SUN` | 16,384 (hot3 15,299) |
| HAZEL | `&C000-&DEFF` | always | the game data only (blueprints, `QQ18`, `SNE`, `ACT`, `RUPLA`/`RUGAL`/`RUTOK`) | 6,713 |
| Bank 7 | `&8000-&BFFF` | paged by stubs | the cold pass (docked screens, `DETOK`, charts, market, equipment, save/load, launch, dock, hyperspace, missions, `TKN1`), then the meridian window (circle engine, planet styles, kept rows' polygon part) | 9,471 + 5,662 |
| Bank 5 (+ ANDY at ROMSEL `&85`) | `&8000-&BFFF` | paged by `T_` | the rasteriser: disc window, shared region, polygon window (`R_POLY`, `R_LINE`) in ANDY | 15,931 + 4,066 |
| Bank 6 | `&8000-&BFFF` | paged by `G_` | the frame layer: `F_FRAME`, faces, lighting, flare, hangar, records, text map | 15,447 |
| Screens | main `&4000-&6FFF` buffer 0, shadow `&4000-&6FFF` buffer 1, shadow `&7000-&7DFF` dashboard | X picks what the CPU sees, D what is shown | | |

The rules (memory-map.md "The rules the layout follows"):

1. **ACCCON X hides main `&3000-&7FFF`.** Code that runs with X set (all of Master's drawing, the dashboard, `CHPR`,
   the frame layer) and the data it reads must be below `&3000` or in a sideways bank. The X-code of the hot pass goes
   first in bank 4, "which X does not hide".
2. **Interrupts and MOS vectors** arrive with any bank and either X: their handlers are below `&3000` and reach banked
   code only through stubs. No interrupt handler pages a bank.
3. **One sideways bank at a time; bank 4 is paged whenever game code runs.** Main RAM, HAZEL and bank 4 call each other
   directly (the hot side). The cold pass (bank 7) is the other side: each routine called across has its own stub in
   the glue area (`JSR to7 : JSR X_C : JMP to4`, 85 cycles; generic far calls had cost 171). The cold pass calls the
   low pass directly. Fall-throughs across the line become seams. Which side a routine is on was chosen by measured
   crossings: the text printers moved hot. Gate: 0.015 crossings per flight iteration, 3,738 off flight.
4. **The renderer** is entered only through stubs: `G_` from game code (page bank 6, page bank 4 back), `T_` from the
   frame layer (page ANDY/bank 5/the meridian window, page bank 6 back). Nothing calls between the two bank-5 windows;
   the renderer reads main RAM only below `&3000` (the shared workspace).
5. **HAZEL holds game data only**, visible whatever is paged.

Flight versus docked. In flight ("record mode") the game logic runs in bank 4 with X = 0; its drawing routines'
hooks only record. At the end of each iteration `H_MFRAME` -> `G_FRAME` runs `L_SUN` in bank 4, pages bank 6 for
`F_FRAME`, which sets X for the back buffer (two frames old), calls the rasteriser through `T_`, and requests a flip
at the next vsync. The dashboard is updated by the game logic's X-code in bank 4 (shadow `&7000`). Docked ("direct
mode") the hooks return at once and Master's drawing writes shadow RAM, which is on show; the cold code in bank 7
calls bank 4's drawing through `x4_` stubs; nothing flips.

## 2. The same arrangement on the stock 6128

The gate array's RAM configurations on a 6128:

| Config | `&0000` | `&4000` | `&8000` | `&C000` | Use |
|---|---|---|---|---|---|
| C0 | 0 | 1 | 2 | 3 | (not used) |
| C1 | 0 | 1 | 2 | **7** | frame drawing into buffer 0 (bank 1) |
| C2 | 4 | 5 | 6 | 7 | never (no bank 0: no stack, IRQ, runtime) |
| C3 | 0 | 3 | 2 | **7** | frame drawing into buffer 1 (bank 3) |
| C4 | 0 | **4** | 2 | 3 | game logic, home |
| C5 | 0 | **5** | 2 | 3 | cold code, meridian, overflow |
| C6 | 0 | **6** | 2 | 3 | frame layer, overflow |
| C7 | 0 | 7 | 2 | 3 | (not used: bank 7 is linked at `&C000`) |

Banks 0 and 2 are in every configuration used (C1, C3-C6). Bank 7 is at `&C000` exactly when a screen is at `&4000`;
banks 4-6 can only be at `&4000`, and then bank 3 is at `&C000`.

### The correspondence

The Master's rule 1 carries over with the windows' roles rotated:

* Master: **ACCCON X hides main `&3000-&7FFF`**, so drawing code lives in bank 4 or below `&3000`.
  6128: **a screen at `&4000` hides banks 4-6**, so code that draws into the back buffer lives in bank 7 (at `&C000`,
  present in C1/C3) or in banks 0/2.
* Master: bank 4 is visible with X set, so the dashboard and Master's drawing (X-code, all writing shadow RAM) sit in
  the home bank. 6128: with bank 4, 5 or 6 at `&4000`, **bank 3 is at `&C000`**. Bank 3 is the buffer that direct mode
  draws and the only one holding the dashboard (zirq1: R12 = &33). So the X-code can stay in the game's banks and write
  bank 3 through `&C000` (screen address + `&8000`), with no paging at all.

The audit confirms the second point. `SCRPC` (new in `emu/cpce.c`: per instruction, which screen bank it wrote or read)
over the gate and the six docked sessions:

| Code (Master area) | Writes bank 1 | Writes bank 3 only | Bytes of code |
|---|---|---|---:|
| B4 (dashboard: `bzmt6n` SCAN, `bzqdseg` DIALS, bulbs `gc_*`, `LB4_89AF`; LOIN `LB4_825D`/`dzLstpy`) | no | yes | 1,718 + 136 fixed |
| M (`LM_2B0D`, CHPR's glyph writer) | no | yes | 399 |
| B7c (cold) | no | no (draws only through B4/M) | 0 |
| B5, B5d, A (rasteriser) | yes | yes | 4,303 + 733 fixed |
| B6 (text map `fzt2`, stars `fzsw`, hangar `gbf`, briefing ship) | yes | yes | 2,066 |

So every Master "ACCCON X" routine writes bank 3 only, and only the renderer writes the back buffer.

### Where everything goes

| Master | 6128 | Config while it runs |
|---|---|---|
| Main below `&3000`: glue (stubs, trampolines), low pass (IRQ, sound, `CHPR`'s entry), shared workspace | **bank 0** `&0000-&3FFF`: BBC image, runtime (`rt.asm`), far-call thunks, IRQ, zrl/zrh, stack, as now | all |
| HAZEL: game data | **bank 2** `&8000-&BFFF`: fixed data and fixed code units, as now | all |
| Bank 4, Elite's home (hot pass), with main RAM's hot containers 1-2 | **bank 4** at `&4000`: the hottest game logic (B4, M, platform RTX) | C4 |
| Bank 4's ACCCON X blocks (dashboard, `LOIN`, `PIX1`, `TTX66`, `CLYNS`) and `CHPR`'s glyph writes | stay with the game code in banks 4-6, writing bank 3 at `&C000` | C4-C6 |
| Bank 7, cold pass | **bank 5** at `&4000` | C5 |
| Bank 7, meridian window | **bank 5** (with the cold pass, as on the Master) | C5 |
| Bank 6, frame layer | **bank 6** at `&4000`, less its back-buffer writers | C6 |
| Bank 5 + ANDY, rasteriser; the frame layer's own writers | **bank 7** at `&C000` | C1 or C3 (by the back buffer) |
| Main buffer 0 / shadow buffer 1 + dashboard | bank 1 / bank 3 (rows 24-30 dashboard), as now | |
| `L_SUN` (renderer code run in game context, end of bank 4) | with the game code (B4 area) | C4 |

Game logic overflow: the hot game code (B4 + M + RTX, 19.6K executed at least 0.1 times an iteration) is larger than
one 16K bank (the Master's hot side had main RAM's 7.2K of hot containers besides bank 4; the 6128's banks 0 and 2 are
already full). The partition below spills ~5K of the cooler game code into banks 5 and 6, as the Master spills its
cold code into bank 7.

### Calls across, under the real configurations

The Master's stub discipline (a stub knows its caller's and callee's bank; registers and flags pass both ways) maps onto
the port's existing thunks with three changes:

1. **The configuration in force** becomes one byte at `&7FFF` of every bank that maps at `&4000`: `&C1` in bank 1,
   `&C3` in bank 3, `&C4`/`&C5`/`&C6` in banks 4-6 (`LD A,(&7FFF)` reads it in any configuration). This replaces
   `zsid` at `&FFFF` of each segment ORed with `zxs`: the 6128 has no per-segment `&FFFF` (in C4-C6 `&FFFF` is bank 3).
   Bank 1's and 3's `&7FFF` is the last byte of row 31 block 7 (the `SCR31` data: 59 of 64 bytes used).
2. **The local thunks** (`zfN<k>`, `zret<k>`, the `zd`/`zc` row-31 thunks) already sit at the same addresses in banks 1 and
   3, so whichever screen is at `&4000` holds the copy for its X. On the 6128 the same addresses are also reserved in
   banks 4, 5 and 6 (`&47C0-&47FF`, `&4FC0-&4FFF`, ... the blocks the thunks use; ~320 bytes a bank today). A thunk
   started in one bank's copy continues in the target's copy after its `OUT`, so the bytes after the `OUT` must be
   identical in every copy; the bytes before it may differ. Targets and returns in banks 4-6 are constants (C4-C6) in
   every copy. Targets and returns to bank 7 depend on X: banks 1/3's copies hold `&C1`/`&C3` as now, the copies in
   banks 4-6 read X (`LD A,(zxs) : OR &C0`, about 3 NOPs more).
3. **The global `F_` thunks, `zfar`, `zw`/`zfw`, `zh1r`** stay in bank 0 and restore the configuration from the `&7FFF`
   byte. The IRQ (`zirq`) does the same around `SOINT` (`LM_2A19`, 111 bytes, today in a segment), or `SOINT` moves to
   fixed RAM as the Master's low pass has it (rule 2).

Per-bank `G<k>_` thunk tables stay inside each bank, as now. `kzpart`'s partitioning, `farcheck`'s rules and the
thunk forms are otherwise unchanged: a far call costs what it costs today (281 NOPs/iter in thunks for ~10
crossings/iter, ~28 NOPs a crossing).

### Drawing into the back buffer with code paged at `&4000`

* Code at `&4000` (banks 4-6) can never see the back buffer. Every back-buffer writer, i.e. the rasteriser (B5, B5d, A)
  and the frame layer's own writers (text-map glyphs, stars, hangar back, briefing ship), goes in bank 7 or banks 0/2,
  and runs in C1/C3. The frame layer's other code (projection, faces, lighting, records, flare step: B6) runs in bank 6
  (C6) and reaches the rasteriser through thunks: the Master's `T_` trampolines exactly.
* The direct-mode and dashboard writers (Master's X-code; B4/M above) write bank 3 through `&C000`: their screen
  addresses get `+&8000` (a second row-base high table, `zrh | &80`, 256 bytes; or `OR &80` where they form an address;
  `zxl`'s result likewise when called from banks 4-6).
* ACCCON X (`zacc_*`): in C1/C3 an X flip is an `OUT` as now; in C4-C6 it only records X (`zaccv`/`zxs`), since `&4000`
  holds code. The next switch to C1/C3 uses it.
* Reads of the screen follow the same split (the stars' black-byte test is a frame writer, in bank 7).
* `zh1r` (Huffman streams in bank 1's dashboard rows) maps C1 for one `LD` and restores from `&7FFF`; it runs from bank 0
  and its callers may be in any bank.

## 3. Measured sizes

Code in this tree's link, by the Master area its label comes from (link.py maps: M main, B4, B7c cold, B7 meridian, B5,
B5d, A, B6, RTX = the port's platform code), with the gate's heat (executions per flight iteration of the piece's
busiest instruction):

| Area (Master home) | In segments | In fixed RAM | Hot (>=0.1/it) | Warm | Cool | Never in gate | NOPs/iter |
|---|---:|---:|---:|---:|---:|---:|---:|
| M (main hot/low) | 9,293 | 864 | 6,667 | 887 | 210 | 1,529 | 9,873 |
| B4 (bank 4) | 15,781 | 783 | 12,315 | 1,904 | 1,126 | 436 | 10,995 |
| RTX (CPC platform, MOS's role) | 1,260 | 0 | 603 | 0 | 0 | 657 | 309 |
| B7c (bank 7 cold) | 6,336 | 115 | 275 | 557 | 1,525 | 3,979 | 12 |
| B7 (bank 7 meridian) | 6,753 | 0 | 6,181 | 0 | 40 | 532 | 11,095 |
| B5 (bank 5 shared) | 2,758 | 490 | 1,509 | 469 | 0 | 780 | 2,057 |
| B5d (bank 5 disc window) | 9,535 | 0 | 8,896 | 237 | 151 | 251 | 18,114 |
| A (ANDY) | 2,632 | 468 | 2,348 | 284 | 0 | 0 | 1,038 |
| B6 (bank 6) | 8,923 | 420 | 6,340 | 634 | 400 | 1,549 | 4,152 |
| all | 63,271 | 3,140 | 45,134 | 4,972 | 3,452 | 9,713 | 57,645 |

(The segment code is 63,271 bytes; with the per-segment thunk tables and the little data left in segments it is the
64,022 of link.log's `segs`. Fixed data: 19,025 bytes in banks 0 and 2, which hold 93 free bytes.)

Side by side with the Master (6502 bytes): rasteriser 20.0K (bank 5 + ANDY) vs 15.4K Z80 (B5 + B5d + A, 14.9K
banked); frame layer 15.4K vs 9.3K; cold + meridian 15.1K vs 13.2K; hot game 23.6K (main 7.2K + bank 4) vs 27.0K
(M + B4 + RTX, 25.4K banked).

### The partition into banks 4-7

A partition model (`scratchpad/bank_m/part.py`, not committed: units = the link's pieces grouped by fall-through,
writers of bank 1 pinned to bank 7, fixed code fixed, flight edges from the gate profile; seeded with the Master
mapping above, then improved by moves and swaps). Reserved per bank: 200 bytes in bank 7 (thunk tables), 520 in each
of banks 4-6 (thunk tables + the ~320-byte thunk copies + the `&7FFF` byte).

| Bank | Config | Content (Z80 bytes, by Master area) | Fill | Slack |
|---|---|---|---:|---:|
| 7 at `&C000` | C1/C3 | B5d 9,072, B6 writers 2,648, A 2,632, B5 1,813 | 16,171 | 13 |
| 4 at `&4000` | C4 | B4 10,648, M 4,303, RTX 699, B6 179 | 15,829 | 35 |
| 5 at `&4000` | C5 | B7 (meridian) 6,753, B7c (cold) 5,221, B4 2,062, M 1,278, B5 386 | 15,700 | 164 |
| 6 at `&4000` | C6 | B6 (frame layer) 6,096, M 3,706, B4 3,071, B7c 1,115, RTX 561, B5 559, B5d 463 | 15,571 | 293 |
| total | | 63,271 + 1,760 reserved | 65,031 | 505 |

It fits, by about 500 bytes. Bank 7 is the binding constraint: the code that must see the back buffer (the
rasteriser's writers and the frame layer's writers, plus the hot compute they call every row) is 16.2K. Under the
link's current unit binding (kzpart's binds by plain reference, stack depth and loops) bank 7 would be 2.9K over:
unit 108 (9,167 bytes: B5d's disc writers bound to B5/B7) and unit 3 (5,233 bytes: B6's text-map writer `LB6_9433`
bound to B4/M/RTX code) must be split by hand (plain `CALL`s that become `@C`), which is part of step 4 below.

## 4. Cost

* **Crossings.** The model counts 10.25 crossings per flight iteration for today's layout and 13.6 for the 6128
  partition (mainly frame layer -> rasteriser, 4.4: the Master's `T_` trampolines; cold-side game code -> bank 4, 2.5;
  bank 6 -> a fixed writer, 1.0). At the measured ~28 NOPs a crossing: **+95 NOPs/iter**.
* **X-dependent configurations** on calls into and returns to bank 7 from banks 4-6 (~5.3/iter, ~3 NOPs each): **+16**.
* `+&8000` screen addresses for the bank-3 writers: none if done in their tables (one more `OR &80` where an address
  is formed: a few NOPs/iter in SCAN/DIALS). X flips in C4-C6 lose their `OUT`: a few NOPs saved.
* **Estimate: +110 to +150 NOPs/iter**, gate 58,821 -> about 58,950, against the Master's 60,300 (1,479 of headroom).
  A relayout alone moves the gate by +-100, so measure by annotation (profile ticks in thunks) as well.
* Docked: the cold code (bank 5) calls bank-4 drawing through C5->C4->C5 thunks per character/line (the Master's
  `x4_` stubs; it made 3,738 crossings off flight in its gate after moving the text printers hot). The same choice applies:
  keep the text printers with the drawing in bank 4.
* Bytes: ~1.8K for thunk copies, thunk tables and the `&7FFF` bytes (in the 2.3K between 63,271 and 65,536), plus a 256-byte
  `zrh|&80` table if used (fixed RAM: no room today, see risks).

### Risks

1. **Bank 7 has no slack** (13 bytes in the model). Any growth of the rasteriser or the frame's writers breaks the fit.
   Relief, in order: move bank 7's never/cool parts out (`R_INIT`, `R_RESETBUF`, hangar and briefing writers called
   once: ~1K, at a crossing each); trade fixed RAM: move fixed data read only by banks 4-6 code into those banks and put
   bank-7 code in the room it frees. Moving hot non-writing B5d compute out costs crossings per row: avoid.
2. **Total slack ~500 bytes** for all four banks, against layout fragmentation (aligned tables, 64-byte thunk holes in
   banks 4-6 splitting code) not modelled. The grind must continue (or disc overlays for the never-run cold code:
   B7c has 3,979 bytes never run in the gate).
3. **Address-range assumptions** (`&C000+` = paged code) are spread through the tools: cpce (WILD, profiling keys
   `seg<<16|pc`, CODEWRITE, ZXLHI), link.py/link_tail.py (segbits, zsid, ZXL checks, loadmap), kzpart, farcheck (PTR:
   "segment addresses are `&C000-&FFFF`"), zdrop (`AND &C7 = &47` row-31 page test), zfar/coverage. Banks 4-6 at `&4000`
   share addresses with the screens, so a BBC-layout screen pointer and a pointer into banked data now collide: `zxl`
   must never see a pointer into banks 4-6 (the same rule as `&C000` today, a new address range).
4. **Data shared between bank 7 and banks 4-6 must be in fixed RAM** (as today between segments), which is full.
   Data that only the frame layer and the rasteriser read today sits in fixed RAM (B6 tables 6.1K, B5 2.1K); if the
   new split makes more of it shared, fixed RAM must give up something else.
5. **Interrupts.** In C4-C6 `&4000` is code: interrupt code must not touch `&4000-&7FFF` (it does not today, by the
   audit), and the IRQ's `SOINT` call must restore the configuration from `&7FFF`.
6. **Emulator fidelity.** cpce must model a stock 6128 (no 512K): configs with page bits set must stop the run.

## 5. Implementation plan

Each step ends with: `./gate.sh` (live+POISON) and `POISON=0 ./gate.sh` (speed), `tools/farcheck.py` and
`--all` (0 findings), and all 36 cov sessions IDENTICAL (`tools/coverage.py reseed` or the replay loop), plus
the step's own check. Commit each step separately.

1. **Audit tools in place.** Commit `SCRPC` (this branch). Add a cpce check `STOCK=1`: stop on any gate-array RAM
   config other than C1/C3/C4/C5/C6 (and page bits 0), and on any fetch from `&4000-&7FFF` outside row-31 thunks while a
   screen is mapped. Check: gate unchanged (new checks off by default).
2. **Configuration identity at `&7FFF`.** Put `&C1`/`&C3` at `&7FFF` of banks 1/3 (row 31 block 7's last byte), make the
   runtime, IRQ, `zfw`, `zh1r`, `zacc_*`, `zfar` read the configuration from there, still on the 512K layout (segments'
   `zsid` kept as a check). Check: gate, cov IDENTICAL, NOPs within noise.
3. **Thunk copies independent of the screen.** Generalise link_tail's row-31 thunk emission to N banks that map at
   `&4000`, the bytes after each `OUT` identical across copies, the bank-7 forms reading X. Still 512K. Check: farcheck,
   gate.
4. **Bank classes in the partitioner.** kzpart gets four bins with capacities (bank 7 at `&C000`; three at `&4000`) and
   the pinning rules: SCRPC's bank-1 writers to bank 7, and fixed code that writes bank 1 counted as a crossing from
   banks 4-6. Unbind units 108 and 3 by hand (plain `CALL`s to `@C`, checked by farcheck --all). On the 512K emulation,
   link banks 4-6 content at `&C000` still, but partitioned as it will be. Check: gate POISON=0 shows the crossing cost
   (expected +95), cov IDENTICAL.
5. **Bank-3 writers through `&C000`.** In the dashboard (SCAN, DIALS, bulbs, MSBAR), LOIN/PIX1/TTX66/CLYNS and CHPR's
   glyph writer, form screen addresses with `+&8000`; `zacc_*` from banks 4-6 records X without an `OUT`. These only
   work once their code runs at `&4000` with bank 3 at `&C000`, so this step is written now and verified in step 6.
   Check (after step 6): SCRPC shows no `&4000-&7FFF` writes from them; HOLEWRITE/ROW31WRITE clean; the dashboard and
   docked screens IDENTICAL in the cov sessions.
6. **Relink banks 4-6 at `&4000`, bank 7 at `&C000`, stock configs.** link.py/link_tail.py: ORG per bank, the 64-byte thunk
   holes and `&7FFF` reserved in banks 4-6, loadmap to banks 4-7, segbits -> config bytes C4/C5/C6 and C1|C3. cpce:
   model 128K, profiling key by (bank, pc) for `&4000` code too; update WILD/CODEWRITE/ZXLHI, farcheck's PTR range, zdrop's
   frame test, coverage/zfar's segment parsing. Check: `STOCK=1` gate both modes, farcheck 0 / --all 0, all 36 cov
   sessions IDENTICAL, s00592/s00629/s00633, and a run of the regression driver.
7. **Spend the slack.** Measure the real fill per bank and the gate cost against the estimate; move SOINT to fixed RAM
   if room; tune bank 7 (risk 1). Update HACKING.md (memory map, far calls, screens) and NOTES.md.

## 6. What does not map cleanly, and the options

1. **The renderer's room that sees the screen.** The Master's renderer has three sideways banks plus ANDY that all
   coexist with the screen. On the 6128 only bank 7 does (16K), so the rasteriser and the frame layer's writers fill it
   to within bytes. Options: (a) as planned, bank 7 for writers only, frame layer compute in bank 6 via `T_`-style thunks;
   (b) move rarely drawn writers (hangar, briefing ship, `R_INIT`) out at a crossing each; (c) put more renderer code in
   fixed RAM by moving fixed data out into banks 4-6 (data read only by game code).
2. **No fixed home for hot game code.** The Master's hot side is main RAM (7.2K hot containers) + bank 4 + HAZEL; the
   6128's is bank 4 alone, its banks 0/2 being full of data. ~5K of cooler game code shares banks 5/6 with the cold
   pass, the meridian window and the frame layer, at ~3.5 crossings/iter. Option: move fixed data that is read only by
   bank-4 code into bank 4, and hot game code into fixed RAM in exchange.
3. **ACCCON X does not exist as a separate window.** On the Master X swaps main/shadow under `&3000-&7FFF` independently
   of the sideways bank; on the 6128 the screen and banks 4-6 compete for `&4000`. The plan uses bank 3 at `&C000` for
   all direct drawing (it is the only buffer direct mode and the dashboard use). If any direct drawing ever targets bank 1
   (not seen in the gate or the six docked sessions), it would need bank 7 or a thunk.
4. **`DOSCLI`'s HAZEL stash and the MOS's HAZEL bytes** have no 6128 counterpart (the port's disc code is its own RTX);
   nothing to map.
5. **The meridian window shares the Master's bank 7 with the cold pass;** on the 6128 it shares bank 5 the same way
   (B7 6.8K + B7c 5.2K), so frame -> meridian calls are crossings exactly as the Master's `T_CAPS`/`G_PFHOOK`.
6. **Fit margin.** ~500 bytes overall and ~0 in bank 7. If the grind cannot buy ~2K more, the user's planned disc overlays
   (cold code never run in flight: B7c 3,979 bytes never in the gate) are the next lever.
