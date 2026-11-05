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
