# Solid Elite -> CPC 6128 port: working notes

Goal (user): port ebenupton/solid-elite-bbc-master to CPC6128; as fast as original; identical output under
8bitkick/elite-agent. Don't stop until achieved.

Reference numbers: BBC gate flight run 158,594 cycles/iter @2MHz = 12.61 it/s => budget ~79,300 NOPs/iter on CPC.
("identical" = agentplay method: agent plays BBC, port replays every kbd/joystick read in lockstep; compare game
state every MLOOP + framebuffer.)

Tools reused: ~/lander_cpc/test/cpcrun.c (chips CPC, ~/z80_suite/libs/chips), ~/lander_cpc/tools/bin/sjasmplus,
~/lander_cpc/tools/mkdsk.py, ~/lander_cpc/tools/opt, ROMs ~/CLK/ROMImages/AmstradCPC, agentplay in
~/elite-full-lessons/master/tools/agentplay. jsbeeb 1.6.0 in 6-harness/node_modules (NOT ~/jsbeeb, that's 1.3.0).
Patched beebasm: ~/elite_cpc/beebasm (prints @@ file:line|source and label addresses in -v listing).

Design: compiler tools/ (6502 listing -> Z80), low RAM identity mapped (ZP at 0, IM2), A=A X=C Y=E B=D=0, HL scratch,
screens b1/b3 at &4000 via C1/C3 (= ACCCON X), C000=b7 in draw mode, windows b4-6 at &4000 in logic mode.
Initial state = BBC RAM snapshot at game entry. Auto bank linker with thunks. Then profile-driven native rewrite.

## Status log
- Compiled port (tools/x6z.py, link.py, ovr.py, src/rt.asm; emu/cpce.c harness): gate run 10000 iters state+framebuffers
  bit-identical to BBC Solid Elite. Uses emulated 512K RAM expansion for now (must come down to real 128K!). BBC-layout
  screens (not yet CPC layout: display garbage). 3.64 it/s vs 12.61 target. Run: cd emu; ./cpce (MAXS=3000).
  Debug: tools/at.sh ITER [N] differential from an iteration; WLOG=addr; emu/step.sh.
- TODO after speed: real CPC screen layout, keyboard, sound (AY), disc save, fit 128K, DSK loader, agent sessions.
- Real CPC display works: screens CPC layout (zxl translator for BBC-pointer code), CRTC rupture split 192+56, palette. Gate identical.
  Speed lever: BBC spans ~10us/byte (stride 8) vs CPC LD(HL),A:INC L 3us. Native rewrite of r_sw/r_spc/polys is key.

## Status, 5 November 2026

Mainline passes the 10,000-iteration gate (state and both framebuffers) at 189,602 NOPs/iter, 5.27 it/s.
Target was 79,300 NOPs/iter (12.61 it/s). Not met.

Mainline needs paged RAM beyond 128K: the build uses segments in expansion pages at &C000.
Branch `banked-128k-wip` holds the attempt at a stock 6128 layout. Findings:
- Code in regular use is about 53K, plus 14K raster, 27K data, 11K low RAM and runtime, 32K screens: about 137K before cold code.
- With 25K resident, about 28K of warm code competes for one 16K window. Best annealed partition: about 8 image swaps per iteration, so disc overlays cannot work.
- Windows at &4000 share addresses with BBC screen pointers, so zsr/zxl cannot tell a window data pointer from a screen pointer. Suspected, not confirmed, cause of the iter-62 divergence there.
- Stock 128K needs roughly 10-16K less warm code, which also means less Z80 per 6502 instruction.

Not done: bootable .dsk with loader, real-ROM boot, MAME timing cross-check.
Profile: about 16% far-call, bank and pointer-translation overhead; the rest is a flat tail.

## Status, 30 November 2026

Rebased onto upstream ac16ec3 (tools/rebase*.py, build/rebase_notes.md in the rebase worktree) and brought back to speed with
six rounds of parallel native rewrites. The gate (POISON=0) runs at 60,290 NOPs/iter (16.587 it/s) against the BBC Master's
60,300 (16.58 it/s): target met. live+POISON also passes. Still needs the emulated 512K expansion (8 code segments); not done:
bootable .dsk with loader, real-ROM boot, real-hardware/MAME timing check, agent-session replays on the new reference.

## Regression on the new reference, 30 November 2026 (branch regress)
Session pipeline brought up on ac16ec3: the BBC replay's joystick hooks were the old &A544/&A54E (now found from DK15: &A4FD/&A507),
cpca's GSTASH was the old LM_2299 (now from hooks.txt), liveness masks per session (getzp and F_FRAME zero-page copies are not uses).
Port bugs found by sessions and fixed (gate 60290 POISON=0, live+POISON pass, each time):
- disc (11_disc.py): zload / zsave's re-save took the slot from A after LD A,H : OR L; a commander saved once never loaded.
- LL48G (50_b4.py): Y lost in the XX16 transpose; ships firing at us drew no beam (screen diff, session r2 iter 4054).
- f_enter (61_frame2.py): ended the planet-rows keep, which the BBC's F_DROK keeps; first frame after a view change differed.
Open (recorded, not fixed):
- Front-view stardust STL1 (40_logic.py O('M',0x392C,0x3B69)): session t_monkey (CMDR=rich MONKEY=5:10, replayable with
  tools/replay.sh), iteration 3845: DELTA 27 > z_hi 20 for particle 3 (the 6502's stl_dvs DVID4 path), ALPHA &88, BETA &80 (-0);
  the BBC respawns particles 3 and 12 (KILL1, 6 more DORNDs from &3C3B), the port does not (particle 3's z_hi becomes &94), so
  RAND and the stardust diverge. Lead: the port's lz_vd path (DELTA >= z_hi) and what it leaves for the z subtraction (the 6502's
  SBC DELT4 uses the carry from the division path) and for the KILL1 tests.
- First front-view frame after a rear view (sights?): regression session s00006 (sessions/regress/s00006, kept whole; CMDR=brief3 MONKEY=435474034:5:
  military front laser, rear beam bought), iteration 228, the first front-view frame after the rear view (f1 ... f0): buffer 0
  differs in a box round the centre only (y 71-136, x 96-159, 162 bytes, a pixel or two per byte: the sights are y 76-116), state identical throughout (screen differs at 972 of
  12000 iterations, each such view return). Also on the build before the f_enter fix, so not caused by it. Lead: the sights'
  per-buffer state across direct mode (f_sight1/f_sight2, GSIGHT, F_DIRECT/f_enter: 61_frame2.py's f_sight1 override).
